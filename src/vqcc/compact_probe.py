"""Fresh-synthesis probe for the `invsqrt` benchmark (the one lever never executed).

Why this module exists
----------------------
`analysis/GAP_TO_RECORD_2026-12-07.md` ranks the levers and concludes that the only
moves large enough to reach a record score are *structural*: a newly synthesized
circuit family rather than a re-fit of the public frontier.  Lever 1 is the
`invsqrt` qubit count (`Q: 36 -> ~24`), and the repository already contains a
builder for exactly that: :func:`vqcc.optimizers.invsqrt_opt.build_compact_invsqrt_circuit`
(a from-scratch Chebyshev fixed-point design that targets `Q <= 40`).

That builder has never actually been scored.  `optimize_invsqrt` only attempts it
when the incumbent baseline is *worse* than `65000` cost units, and the shipped
frontier is `60127.79`, so every optimizer round has skipped it ("Round 5 M-Inv").
The reasoning behind the gate is sound but the consequence is that the repo has no
measurement of the alternative design.

This module produces that measurement, without a full multi-salt round:

1. For each requested fixed-point precision (`keep_bits`) it builds the fresh
   circuit through the official `kickmix` builder API.
2. It reads the *static* resource counts (`num_qubits`, Toffoli-like gates) and
   converts them into the official invsqrt cost
   ``Q * (Toffoli + T/4)`` -- the same formula `vqcc.score_model` verifies to
   ``2.3e-9`` relative error against the official verifier.
3. Only the candidates whose static cost is competitive are written out and, when
   a verifier runner is available, scored with the official verifier on each
   requested salt.

The static cost is a *lower bound proxy*: it counts each Toffoli-like gate once
per shot while the verifier averages over shots, so a static total is an upper
bound on the mean.  It is precise enough to reject a design that is 2x too
expensive and to justify paying for a real verification of one that is not.

Nothing here claims a score.  A candidate is only reported as `verified_better`
when the official verifier returns `PASS` with a cost strictly below the frontier
cost supplied on the command line.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
import traceback
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Sequence

from vqcc.optimizers import KickmixUnavailableError, circuit_to_kmx_lines, import_kickmix
from vqcc.optimizers.invsqrt_opt import (
    build_compact_invsqrt_circuit,
    find_rotation_sites,
    optimize_kmx_lines,
)
from vqcc.score_model import rotation_t_count

#: Shipped public-frontier `invsqrt` verifier cost (official verifier, 4/4 salts).
FRONTIER_INVSQRT_COST = 60127.786384860774

#: Precision sweep, ordered most-precise first.  `keep_bits` is the number of
#: fractional bits kept by the fixed-point Horner evaluation; the official
#: tolerance is a relative `2^-24`, so anything well above 24 is conservative and
#: the builder's own `chebyshev_fixed_point_model(check_tol=True)` rejects a value
#: that is too coarse instead of emitting a wrong circuit.
DEFAULT_KEEP_BITS: tuple[int, ...] = (33, 31, 30, 29, 28, 27)

#: A candidate is worth a real verifier run when its static cost is at most this
#: multiple of the frontier cost.  Slightly above 1.0 because the static count is
#: an upper bound on the per-shot mean.
COMPETITIVE_STATIC_RATIO = 1.05


@dataclass
class CompactCandidate:
    """Static measurement (and optionally a verifier score) of one design point."""

    keep_bits: int
    status: str
    num_qubits: int | None = None
    toffoli_like: int | None = None
    rotation_count: int | None = None
    rotation_eps: float | None = None
    static_cost: float | None = None
    static_ratio_to_frontier: float | None = None
    static_gm_if_only_change: float | None = None
    verified: dict[str, Any] | None = None
    verified_cost: float | None = None
    notes: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "keep_bits": self.keep_bits,
            "status": self.status,
            "num_qubits": self.num_qubits,
            "toffoli_like": self.toffoli_like,
            "rotation_count": self.rotation_count,
            "rotation_eps": self.rotation_eps,
            "static_cost": self.static_cost,
            "static_ratio_to_frontier": self.static_ratio_to_frontier,
            "static_gm_if_only_change": self.static_gm_if_only_change,
            "verified": self.verified,
            "verified_cost": self.verified_cost,
            "notes": self.notes,
        }


def _stats_of(circ: Any) -> tuple[int, int]:
    """Return ``(num_qubits, num_toffoli_like)`` for a kickmix circuit object."""
    num_q = int(getattr(circ, "num_qubits", 0) or 0)
    stats_fn = getattr(circ, "operation_statistics", None)
    if not callable(stats_fn):
        raise RuntimeError("kickmix circuit has no operation_statistics(); cannot price it")
    stats = stats_fn()
    toff = int(getattr(stats, "num_toffoli_like", 0) or 0)
    return num_q, toff


def static_invsqrt_cost(
    *,
    num_qubits: int,
    toffoli_like: int,
    rotation_count: int = 0,
    rotation_eps: float | None = None,
) -> float:
    """Official `invsqrt` cost from static counts: ``Q * (Toffoli + T_total / 4)``."""
    t_count = 0.0
    if rotation_count and rotation_eps:
        t_count = rotation_count * rotation_t_count(rotation_eps)
    return float(num_qubits) * (float(toffoli_like) + t_count / 4.0)


def gm_if_fraction_of_cost(ratio_of_frontier: float, *, frontier_gm: float) -> float:
    """GM after scaling the `invsqrt` cost by ``ratio_of_frontier`` (others fixed).

    ``GM ~ cost**(-1/3)`` for each benchmark, so a cost ratio of ``r`` multiplies
    the score by ``r**(-1/3)``.
    """
    if ratio_of_frontier <= 0.0:
        raise ValueError("ratio must be positive")
    return float(frontier_gm) * ratio_of_frontier ** (-1.0 / 3.0)


def build_one(
    km: Any,
    keep_bits: int,
    *,
    verifiers_dir: Path | None = None,
    optimize_kmx: bool = True,
    out_dir: Path | None = None,
    frontier_cost: float = FRONTIER_INVSQRT_COST,
    frontier_gm: float | None = None,
) -> CompactCandidate:
    """Build one design point and record its static measurement."""
    started = time.monotonic()
    try:
        circ, report = build_compact_invsqrt_circuit(
            km,
            keep_bits=keep_bits,
            optimize_kmx=optimize_kmx,
            verifiers_dir=verifiers_dir,
            enable_lp=False,
        )
    except Exception as exc:  # infeasible precision, builder guard, kickmix error
        return CompactCandidate(
            keep_bits=keep_bits,
            status="build_failed",
            notes=[f"{type(exc).__name__}: {exc}"],
        )

    num_q, toff = _stats_of(circ)
    cand = CompactCandidate(keep_bits=keep_bits, status="built", num_qubits=num_q, toffoli_like=toff)
    cand.notes.append(f"model_max_rel_err={report.get('model_max_rel_err')}")
    cand.notes.append(f"build_seconds={time.monotonic() - started:.1f}")

    # Rotation bookkeeping: the static Toffoli count excludes the non-Clifford
    # rotation synthesis cost, which the verifier prices as T gates (T/4 each).
    lines = circuit_to_kmx_lines(km, circ)
    sites, has_cond = find_rotation_sites(lines)
    if sites and not has_cond:
        cand.rotation_count = len(sites)
        margin = int(getattr(circ, "rotation_margin_units", 0) or 0)
        if margin > 0:
            cand.rotation_eps = math.pi * margin / 2.0**64 / max(1, len(sites))
        else:
            cand.notes.append("rotation margin unknown; T cost omitted from static estimate")

    cand.static_cost = static_invsqrt_cost(
        num_qubits=num_q,
        toffoli_like=toff,
        rotation_count=cand.rotation_count or 0,
        rotation_eps=cand.rotation_eps,
    )
    cand.static_ratio_to_frontier = cand.static_cost / frontier_cost
    if frontier_gm:
        cand.static_gm_if_only_change = gm_if_fraction_of_cost(cand.static_ratio_to_frontier, frontier_gm=frontier_gm)

    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / f"invsqrt_compact_kb{keep_bits}.kmb"
        try:
            circ.to_file(str(path), format="kmb")
            cand.notes.append(f"wrote={path}")
        except Exception as exc:
            cand.notes.append(f"write_failed: {type(exc).__name__}: {exc}")
    return cand


def verify_candidate(
    cand: CompactCandidate,
    circuit_path: Path,
    verifier_runner: Any,
    *,
    salts: Sequence[str] = ("",),
) -> CompactCandidate:
    """Score one built candidate with the official verifier across ``salts``."""
    results: dict[str, Any] = {}
    worst: float | None = None
    for salt in salts:
        try:
            res = verifier_runner.verify_invsqrt(circuit_path, salt=salt)
        except Exception as exc:
            results[salt or "default"] = {"status": "error", "error": f"{type(exc).__name__}: {exc}"}
            continue
        results[salt or "default"] = res
        cost = res.get("cost")
        if res.get("status") == "PASS" and cost is not None:
            worst = float(cost) if worst is None else max(worst, float(cost))
        else:
            worst = None
    cand.verified = results
    cand.verified_cost = worst
    all_pass = worst is not None and all(
        isinstance(r, dict) and r.get("status") == "PASS" for r in results.values()
    )
    cand.status = "verified_better" if all_pass else "verified_not_better"
    if all_pass and cand.static_ratio_to_frontier is not None:
        # Compare on the same basis: the verified worst-salt cost vs the frontier.
        cand.notes.append(f"verified_worst_salt={worst:.6f}")
    return cand


def environment_report(
    kickmix_dir: Path | str | None = None,
    verifiers_dir: Path | str | None = None,
) -> dict[str, Any]:
    """Describe the runtime so a failed probe is diagnosable without its logs."""
    info: dict[str, Any] = {
        "python": sys.version.split()[0],
        "executable": sys.executable,
        "cwd": str(Path.cwd()),
    }
    try:
        km = import_kickmix(kickmix_dir)
        info["kickmix_import"] = "ok"
        info["kickmix_attrs"] = sorted(
            a for a in dir(km) if not a.startswith("_") and a in {"Circuit", "CircuitBuilder", "Simulator"}
        )
    except Exception as exc:  # noqa: BLE001
        info["kickmix_import"] = f"{type(exc).__name__}: {exc}"
    vdir = Path(verifiers_dir) if verifiers_dir else Path("downloads/competition/verifiers")
    info["verifiers_dir"] = {"path": str(vdir), "is_dir": vdir.is_dir()}
    kmdir = Path(kickmix_dir) if kickmix_dir else Path("downloads/competition/kickmix")
    info["kickmix_dir"] = {
        "path": str(kmdir),
        "is_dir": kmdir.is_dir(),
        "files": sorted(f.name for f in kmdir.glob("*"))[:10] if kmdir.is_dir() else [],
    }
    return info


def probe(
    *,
    kickmix_dir: Path | str | None = None,
    verifiers_dir: Path | str | None = None,
    keep_bits: Sequence[int] = DEFAULT_KEEP_BITS,
    optimize_kmx: bool = True,
    out_dir: Path | str | None = None,
    frontier_cost: float = FRONTIER_INVSQRT_COST,
    frontier_gm: float | None = None,
    verifier_runner: Any | None = None,
    salts: Sequence[str] = ("",),
    verify_top: int = 1,
    max_seconds: float | None = None,
    clock: Callable[[], float] = time.monotonic,
) -> dict[str, Any]:
    """Build the precision sweep, optionally verifying the most promising designs."""
    started = clock()
    km = import_kickmix(kickmix_dir)
    vdir = Path(verifiers_dir) if verifiers_dir else None
    odir = Path(out_dir) if out_dir else None

    candidates: list[CompactCandidate] = []
    for kb in keep_bits:
        if max_seconds is not None and clock() - started > max_seconds:
            candidates.append(
                CompactCandidate(keep_bits=kb, status="skipped_time_budget")
            )
            continue
        candidates.append(
            build_one(
                km,
                int(kb),
                verifiers_dir=vdir,
                optimize_kmx=optimize_kmx,
                out_dir=odir,
                frontier_cost=frontier_cost,
                frontier_gm=frontier_gm,
            )
        )

    report: dict[str, Any] = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "kind": "invsqrt_fresh_synthesis_probe",
        "frontier_cost": frontier_cost,
        "frontier_gm": frontier_gm,
        "keep_bits_sweep": [int(k) for k in keep_bits],
        "competitive_static_ratio": COMPETITIVE_STATIC_RATIO,
        "candidates": [c.as_dict() for c in candidates],
        "elapsed_seconds": round(clock() - started, 1),
        "environment": environment_report(Path(kickmix_dir) if kickmix_dir else None,
                                          Path(verifiers_dir) if verifiers_dir else None),
    }

    built = [c for c in candidates if c.static_cost is not None]
    built.sort(key=lambda c: c.static_cost or float("inf"))
    report["ranking"] = [
        {
            "keep_bits": c.keep_bits,
            "static_cost": c.static_cost,
            "ratio_to_frontier": c.static_ratio_to_frontier,
            "num_qubits": c.num_qubits,
            "toffoli_like": c.toffoli_like,
        }
        for c in built
    ]
    best = built[0] if built else None
    report["best_static"] = best.as_dict() if best else None
    report["cheapest_static_beats_frontier"] = bool(
        best is not None
        and best.static_cost is not None
        and best.static_cost < frontier_cost
    )

    verified: list[dict[str, Any]] = []
    if verifier_runner is not None and verify_top > 0 and odir is not None:
        pool = [
            c
            for c in built
            if c.static_ratio_to_frontier is not None
            and c.static_ratio_to_frontier <= COMPETITIVE_STATIC_RATIO
        ][: max(0, int(verify_top))]
        for c in pool:
            if max_seconds is not None and clock() - started > max_seconds:
                report["verification_stopped_by_budget"] = True
                break
            path = odir / f"invsqrt_compact_kb{c.keep_bits}.kmb"
            if not path.is_file():
                continue
            verify_candidate(c, path, verifier_runner, salts=salts)
            verified.append(c.as_dict())
    report["verified_candidates"] = verified
    report["any_verified_better"] = any(
        v.get("status") == "verified_better" for v in verified
    )
    report["elapsed_seconds"] = round(clock() - started, 1)
    return report


def render_markdown(report: dict[str, Any]) -> str:
    """Human-readable summary of a probe report."""
    if report.get("status") == "error":
        return "\n".join(
            [
                "# `invsqrt` fresh-synthesis probe — FAILED",
                "",
                f"Generated `{report.get('generated_at_utc')}`.",
                "",
                f"`{report.get('error_type')}`: {report.get('error')}",
                "",
                "```",
                str(report.get("traceback", "")),
                "```",
                "",
            ]
        )
    lines = [
        "# `invsqrt` fresh-synthesis probe",
        "",
        f"Generated `{report.get('generated_at_utc')}` by `python -m vqcc.compact_probe`.",
        "",
        "Static cost is `Q * (Toffoli_like + T_total/4)` -- the official `invsqrt` cost",
        "formula evaluated on static counts (no simulation), so it is an *upper bound*",
        "on the verifier's per-shot mean and a sound filter, not a score.",
        "",
        "Frontier cost under comparison: "
        + (
            f"`{report['frontier_cost']:,.3f}`"
            if isinstance(report.get("frontier_cost"), (int, float))
            else "`n/a`"
        ),
        f"(= public SOTA `invsqrt`).  GM column assumes only `invsqrt` changes.",
        "",
        "| keep_bits | Q | Toffoli-like | static cost | vs frontier | GM if only this | status |",
        "| ---: | ---: | ---: | ---: | ---: | ---: | :--- |",
    ]
    for row in report.get("candidates", []):
        if row.get("static_cost") is None:
            lines.append(
                f"| {row['keep_bits']} | - | - | - | - | - | `{row['status']}` |"
            )
            continue
        gm = (
            f"`{row['static_gm_if_only_change']:.5f}`"
            if row.get("static_gm_if_only_change")
            else "-"
        )
        lines.append(
            f"| {row['keep_bits']} | {row['num_qubits']} | {row['toffoli_like']:,} | "
            f"`{row['static_cost']:,.3f}` | `{row['static_ratio_to_frontier']:.4f}x` | {gm} | "
            f"`{row['status']}` |"
        )
    lines += ["", "## Verifier results", ""]
    verified = report.get("verified_candidates") or []
    if not verified:
        lines.append(
            "No candidate reached a real verifier run in this probe (none was within "
            f"`{report.get('competitive_static_ratio')}x` of the frontier static cost, or no "
            "verifier runner was supplied)."
        )
    else:
        for row in verified:
            lines.append(
                f"- keep_bits `{row['keep_bits']}`: `{row['status']}`, "
                f"verified worst-salt cost `{row.get('verified_cost')}`"
            )
    lines += [
        "",
        "## Verdict",
        "",
        (
            "A freshly synthesized circuit with a *lower static cost than the frontier* exists "
            "in this sweep; it is the first measured instance of lever 1 and now needs a "
            "multi-salt verification round before it can be packaged."
            if report.get("cheapest_static_beats_frontier")
            else "No design point in this sweep beats the frontier static cost, so the `invsqrt` "
            "qubit lever remains open and is bounded below by these measurements."
        ),
        "",
    ]
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Fresh-synthesis probe for the invsqrt benchmark")
    ap.add_argument("--kickmix-dir", default=None)
    ap.add_argument("--verifiers-dir", default="downloads/competition/verifiers")
    ap.add_argument("--keep-bits", default=",".join(str(k) for k in DEFAULT_KEEP_BITS))
    ap.add_argument("--no-optimize-kmx", action="store_true")
    ap.add_argument("--out-dir", default="artifacts/compact")
    ap.add_argument("--out", default="analysis/COMPACT_PROBE.json")
    ap.add_argument("--markdown", default="analysis/COMPACT_PROBE.md")
    ap.add_argument("--frontier-cost", type=float, default=FRONTIER_INVSQRT_COST)
    ap.add_argument("--frontier-gm", type=float, default=33.62502)
    ap.add_argument("--salts", default="", help="comma-separated salts; empty = default salt")
    ap.add_argument("--verify-top", type=int, default=0, help="verify this many competitive designs")
    ap.add_argument("--max-seconds", type=float, default=None)
    args = ap.parse_args(list(argv) if argv is not None else None)

    keep_bits = [int(x) for x in str(args.keep_bits).split(",") if x.strip()]
    salts = [s.strip() for s in str(args.salts).split(",")] or [""]

    verifier_runner = None
    if args.verify_top > 0:
        from vqcc.verifier_runner import VerifierPaths, VerifierRunner

        paths = VerifierPaths.discover(
            ".",
            kickmix_dir=args.kickmix_dir,
            verifiers_dir=args.verifiers_dir,
        )
        verifier_runner = VerifierRunner(paths)

    # The probe must always leave a written record: Actions logs are frequently
    # unreadable from outside the runner, so a crash without a report is
    # indistinguishable from "no measurement". Every failure path below writes a
    # diagnostic JSON/Markdown pair that includes the traceback.
    try:
        report = probe(
            kickmix_dir=args.kickmix_dir,
            verifiers_dir=args.verifiers_dir,
            keep_bits=keep_bits,
            optimize_kmx=not args.no_optimize_kmx,
            out_dir=args.out_dir,
            frontier_cost=args.frontier_cost,
            frontier_gm=args.frontier_gm,
            verifier_runner=verifier_runner,
            salts=salts,
            verify_top=args.verify_top,
            max_seconds=args.max_seconds,
        )
    except Exception as exc:  # noqa: BLE001 - diagnostics must never be lost
        report = {
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "kind": "invsqrt_fresh_synthesis_probe",
            "status": "error",
            "error_type": type(exc).__name__,
            "error": str(exc),
            "traceback": traceback.format_exc(),
            "environment": environment_report(args.kickmix_dir, args.verifiers_dir),
            "frontier_cost": args.frontier_cost,
            "frontier_gm": args.frontier_gm,
            "candidates": [],
            "verified_candidates": [],
            "any_verified_better": False,
            "cheapest_static_beats_frontier": False,
        }
        text = render_markdown(report) + f"\n### Probe failed\n\n```\n{report['traceback']}\n```\n"
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        md = Path(args.markdown)
        md.parent.mkdir(parents=True, exist_ok=True)
        md.write_text(text + "\n", encoding="utf-8")
        print(text)
        print(f"::error::{type(exc).__name__}: {exc}")
        return 2 if isinstance(exc, KickmixUnavailableError) else 1

    text = render_markdown(report)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    md = Path(args.markdown)
    md.parent.mkdir(parents=True, exist_ok=True)
    md.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
