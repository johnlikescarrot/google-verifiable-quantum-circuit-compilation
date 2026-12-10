"""Certificate-driven portfolio ranking and Kaggle submission for VQCC.

The competition score is the geometric mean of the three reference/submission
cost ratios.  This module turns *already verified* verification summaries into
a ranked shortlist, and exposes a tiny, auditable submit path so that the
best-scoring ``submission.zip`` is always the one that gets sent to Kaggle.

Nothing here re-implements the guard in :mod:`vqcc.submission_guard`; it feeds it
with a *better ordered* list of candidates (including harvested SOTA archives)
so that quota is spent only on the strongest certificate.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from vqcc import REF_COST
from vqcc.verifier_runner import compute_gm_score

DEFAULT_CERT_DIR = "artifacts/certificates"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _f(value: Any) -> float | None:
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if math.isfinite(out) else None


def summary_metrics(summary: Mapping[str, Any]) -> dict[str, Any]:
    """Extract comparable, salt-aware metrics from a verification summary."""
    ds = summary.get("default_salt") or {}
    per_salt = summary.get("per_salt") or {}
    worst = _f(summary.get("worst_salt_gm_score"))
    default_gm = _f(ds.get("gm_score"))
    if default_gm is None:
        default_gm = _f((per_salt.get("") or {}).get("gm_score"))

    tasks: dict[str, Any] = {}
    for task in ("invsqrt", "dqi", "dfthcsos"):
        entry = ds.get(task) or {}
        tasks[task] = {
            "status": entry.get("status"),
            "cost": _f(entry.get("cost")),
            "ratio": _f(entry.get("ratio")),
            "num_qubits": entry.get("num_qubits"),
        }

    all_pass = bool(summary.get("all_salts_pass"))
    worst_ok = worst if worst is not None else (default_gm if all_pass else 0.0)
    return {
        "all_salts_pass": all_pass,
        "salts_tested": summary.get("salts_tested") or [],
        "default_salt_gm": default_gm or 0.0,
        "worst_salt_gm": worst_ok or 0.0,
        "submission_zip_sha256": summary.get("submission_zip_sha256"),
        "submission_zip_bytes": summary.get("submission_zip_bytes"),
        "tasks": tasks,
        "rank_score": (worst_ok or 0.0) if all_pass else 0.0,
    }


@dataclass(frozen=True)
class Certificate:
    """One verified submission archive candidate."""

    sha256: str
    zip_path: Path | None
    summary_path: Path
    label: str
    metrics: dict[str, Any]

    @property
    def rank_score(self) -> float:
        return float(self.metrics.get("rank_score") or 0.0)

    @property
    def all_pass(self) -> bool:
        return bool(self.metrics.get("all_salts_pass"))

    @property
    def zip_bytes(self) -> int:
        value = self.metrics.get("submission_zip_bytes")
        return int(value) if isinstance(value, (int, float)) else 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "label": self.label,
            "sha256": self.sha256,
            "zip_path": str(self.zip_path) if self.zip_path else None,
            "summary_path": str(self.summary_path),
            "metrics": self.metrics,
        }


def load_certificate(summary_path: Path | str, *, label: str | None = None) -> Certificate:
    """Load one ``verification_summary.json`` into a :class:`Certificate`."""
    p = Path(summary_path)
    summary = json.loads(p.read_text(encoding="utf-8"))
    metrics = summary_metrics(summary)
    zip_path = None
    raw_zip = summary.get("submission_zip_path")
    if raw_zip:
        candidate = Path(str(raw_zip))
        # verifier_runner records workspace-relative paths (artifacts/...),
        # while portable certificates may use summary-relative paths. Do not
        # prepend the certificate directory to an already valid workspace path.
        options = [candidate] if candidate.is_absolute() else [candidate, p.parent / candidate]
        zip_path = next((path for path in options if path.is_file()), None)
    return Certificate(
        sha256=str(metrics.get("submission_zip_sha256") or ""),
        zip_path=zip_path,
        summary_path=p,
        label=label or p.parent.name or p.stem,
        metrics=metrics,
    )


def discover_certificates(
    cert_dir: Path | str = DEFAULT_CERT_DIR,
    extra_summaries: Iterable[Path | str] = (),
) -> list[Certificate]:
    """Find every ``*/verification_summary.json`` under ``cert_dir`` plus extras."""
    root = Path(cert_dir)
    found: list[Certificate] = []
    if root.is_dir():
        for summary in sorted(root.glob("*/verification_summary.json")):
            try:
                found.append(load_certificate(summary, label=summary.parent.name))
            except Exception:
                continue
    for extra in extra_summaries:
        p = Path(extra)
        if p.is_file():
            try:
                found.append(load_certificate(p))
            except Exception:
                continue
    return found


def rank_certificates(certs: Sequence[Certificate]) -> list[Certificate]:
    """Rank by (all salts pass, worst-salt GM, default GM, smaller archive)."""
    def key(c: Certificate) -> tuple[int, float, float, int]:
        return (
            1 if c.all_pass else 0,
            c.rank_score,
            float(c.metrics.get("default_salt_gm") or 0.0),
            -c.zip_bytes,
        )

    return sorted(certs, key=key, reverse=True)


def default_rank(certs: Sequence[Certificate]) -> Certificate | None:
    """The single best archive that is fully verified *and* still on disk."""
    ranked = rank_certificates(certs)
    for cert in ranked:
        if cert.all_pass and cert.zip_path is not None and cert.zip_path.is_file():
            return cert
    return None


def write_rank_report(certs: Sequence[Certificate], out: Path | str) -> dict[str, Any]:
    ranked = rank_certificates(certs)
    payload = {
        "generated_at_utc": _now(),
        "ref_cost": REF_COST,
        "count": len(ranked),
        "ranked": [
            {
                **c.to_dict(),
                "rank": idx + 1,
                "gm_product_ratio": (
                    math.prod(
                        (REF_COST[t] / c.metrics["tasks"][t]["cost"])
                        for t in REF_COST
                        if _f(c.metrics["tasks"][t]["cost"]) not in (None, 0.0)
                    )
                    if all(_f(c.metrics["tasks"][t]["cost"]) for t in REF_COST)
                    else None
                ),
            }
            for idx, c in enumerate(ranked)
        ],
    }
    dest = Path(out)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, dest)
    return payload


def best_certificate(certs: Sequence[Certificate]) -> Certificate | None:
    return default_rank(certs)


def build_scoreboard_row(label: str, summary: Mapping[str, Any]) -> dict[str, Any]:
    """Human-readable row for job summaries / analysis reports."""
    m = summary_metrics(summary)
    row = {
        "label": label,
        "worst_salt_gm": round(m["worst_salt_gm"], 5),
        "default_salt_gm": round(m["default_salt_gm"], 5),
        "all_salts_pass": m["all_salts_pass"],
        "sha256_12": (m["submission_zip_sha256"] or "-")[:12],
    }
    for task, entry in m["tasks"].items():
        row[f"{task}_cost"] = entry["cost"]
        row[f"{task}_ratio"] = round(entry["ratio"], 4) if entry["ratio"] is not None else None
        row[f"{task}_qubits"] = entry["num_qubits"]
    return row


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Rank verified VQCC submission certificates")
    parser.add_argument("--cert-dir", default=DEFAULT_CERT_DIR)
    parser.add_argument("--summary", action="append", default=[], help="extra verification_summary.json")
    parser.add_argument("--out", default="artifacts/rank_report.json")
    parser.add_argument("--print-best-zip", action="store_true")
    args = parser.parse_args(list(argv) if argv is not None else None)

    certs = discover_certificates(args.cert_dir, args.summary)
    if not certs:
        print("No certificates found.", file=sys.stderr)
        return 1
    payload = write_rank_report(certs, args.out)
    best = default_rank(certs)
    for idx, row in enumerate(payload["ranked"], start=1):
        m = row["metrics"]
        print(
            f"{idx:>2}. {row['label'][:38]:<38} worst={m['worst_salt_gm']:.5f} "
            f"default={m['default_salt_gm']:.5f} pass={m['all_salts_pass']} sha={row['sha256'][:12]}"
        )
    if best is None:
        print("No fully passing certificate.", file=sys.stderr)
        return 1
    if args.print_best_zip:
        print(str(best.zip_path))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
