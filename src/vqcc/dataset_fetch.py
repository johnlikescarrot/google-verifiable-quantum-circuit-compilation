"""Fetch *named* public datasets (circuit atlases) with explicit budget control.

``vqcc.kaggle_client`` only downloads the datasets that the ten highest-scoring
kernels happen to reference, under a 1.5 GiB per-source cap and a 3-minute
timeout — so the large public circuit portfolios (several GB, dozens of
candidate ``invsqrt``/``dqi``/``dfthcsos`` families each) were always skipped as
``skipped_budget`` / ``skipped_time_budget`` before any verifier saw them.

This module is the narrow, auditable path for those sources: give it dataset
refs, and it downloads exactly those into ``downloads/datasets/<ref>`` using the
same retry/backoff client, then writes a JSON receipt that the portfolio search
can be reproduced from.  It never claims a score.
"""

from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Sequence

from vqcc.kaggle_client import (
    DEFAULT_MAX_TOTAL_BYTES,
    KaggleClient,
)


def _is_complete(receipt: dict, requested: Sequence[str]) -> bool:
    ok_statuses = {"ok", "partial"}
    done = 0
    for ds in receipt.get("datasets", []):
        if ds.get("status") in ok_statuses:
            done += 1
    return done >= len(requested)


def fetch(
    refs: Sequence[str],
    *,
    work_dir: Path | str = ".",
    output_dir: Path | str = "downloads",
    max_source_bytes: int,
    max_total_bytes: int,
    max_seconds: float,
    attempts: int = 3,
    sleep_fn=time.sleep,
    client: KaggleClient | None = None,
) -> dict:
    """Download ``refs`` and return a receipt describing what landed on disk.

    Kaggle answers ``429`` in bursts and several repository sessions can share one
    API token, so a whole pass is retried with exponential backoff until every
    requested dataset reports a usable status (or ``attempts`` is exhausted).
    """
    cleaned = [r.strip() for r in refs if r and r.strip()]
    client = client or KaggleClient(
        work_dir=work_dir,
        max_source_bytes=max_source_bytes,
        max_total_bytes=max_total_bytes,
    )
    entries = [
        {"ref": f"@{index}", "data_sources": {"datasets": [ref], "kernels": []}}
        for index, ref in enumerate(cleaned)
    ]
    result: dict = {"datasets": [], "kernels": []}
    for attempt in range(1, max(1, int(attempts)) + 1):
        result = client.download_auxiliary_sources(
            entries,
            output_dir=output_dir,
            max_aux_seconds=max_seconds,
            max_aux_kernels=0,
            max_aux_datasets=len(cleaned),
            aux_spacing_s=1.0,
        )
        partial = {
            "datasets": [d for d in result.get("datasets", []) if d.get("status") not in {"ok", "partial"}],
        }
        if _is_complete(result, cleaned) or attempt == attempts:
            break
        if partial["datasets"]:
            print(f"dataset pass {attempt}/{attempts} left {len(partial['datasets'])} source(s) unfinished; retrying")
        sleep_fn(min(60.0, 5.0 * 2 ** (attempt - 1)))
    receipt = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "requested": cleaned,
        "max_source_bytes": max_source_bytes,
        "max_total_bytes": max_total_bytes,
        "max_seconds": max_seconds,
        "downloaded_bytes": client.budget.downloaded_bytes,
        "datasets": result.get("datasets", []),
        "kernels": result.get("kernels", []),
    }
    return receipt


def refs_from_harvest_report(report_path: Path | str) -> list[str]:
    """Extract deduplicated dataset refs discovered across harvested kernel metadata."""
    p = Path(report_path)
    if not p.is_file():
        return []
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return []
    seen: set[str] = set()
    ordered: list[str] = []
    for entry in data.get("entries") or data.get("kernels") or []:
        if not isinstance(entry, dict):
            continue
        ds_list = (entry.get("data_sources") or {}).get("datasets") or []
        for ref in ds_list:
            s = str(ref or "").strip()
            if s and "/" in s and s not in seen:
                seen.add(s)
                ordered.append(s)
    return ordered


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Download named public circuit datasets")
    ap.add_argument("--work-dir", default=".")
    ap.add_argument("--output-dir", default="downloads")
    ap.add_argument("--datasets", default="", help="Comma-separated dataset refs (owner/slug)")
    ap.add_argument(
        "--from-harvest-report",
        default="",
        help="Optional harvest_report.json path to also fetch datasets referenced by harvested kernels",
    )
    ap.add_argument("--max-source-gb", type=float, default=8.0, help="Per-dataset size cap in GiB")
    ap.add_argument("--max-total-gb", type=float, default=12.0, help="Total download cap in GiB")
    ap.add_argument("--max-seconds", type=float, default=3600.0)
    ap.add_argument("--out", default="analysis/DATASET_FETCH.json")
    args = ap.parse_args(list(argv) if argv is not None else None)

    refs = [r.strip() for r in (args.datasets or "").split(",") if r.strip()]
    if args.from_harvest_report:
        hr_path = Path(args.from_harvest_report)
        if not hr_path.is_absolute():
            hr_path = Path(args.work_dir) / hr_path
        for ref in refs_from_harvest_report(hr_path):
            if ref not in refs:
                refs.append(ref)
    if not refs:
        ap.error("Provide --datasets or --from-harvest-report with at least one dataset ref")
    max_source = int(args.max_source_gb * 1024**3)
    max_total = max(int(args.max_total_gb * 1024**3), DEFAULT_MAX_TOTAL_BYTES if max_source > DEFAULT_MAX_TOTAL_BYTES else 0)
    receipt = fetch(
        refs,
        work_dir=args.work_dir,
        output_dir=args.output_dir,
        max_source_bytes=max_source,
        max_total_bytes=max_total,
        max_seconds=args.max_seconds,
    )
    out = Path(args.out)
    if not out.is_absolute():
        out = Path(args.work_dir) / out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    print(json.dumps({k: receipt[k] for k in ("requested", "downloaded_bytes")}, indent=2))
    for ds in receipt["datasets"]:
        print(f" - {ds.get('ref')}: {ds.get('status')} {ds.get('reason') or ''}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
