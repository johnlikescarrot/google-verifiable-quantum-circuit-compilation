"""Focused fixed-word DF-THC ANGLE-loader sweep.

The public frontier's chemistry circuit is already feasible; the open lever is
the ``ANGLE_k`` loader family.  This module keeps ``submission.npz`` weights and
word values fixed while trying the repository's reference-QROM and bilinear-ANF
loader builders.  It then packages the best verified loader with the archive's
original ``invsqrt`` and ``dqi`` circuits and re-verifies the exact ZIP across all
four Stage-B salts.

Only a strictly improved, all-salts-passing archive is marked ``published``.
The module never uploads to Kaggle; the workflow owns quota and Release policy.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import stat
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any, Mapping, Sequence

from vqcc.build_submission import pack_submission_zip, stage_submission_dir
from vqcc.optimizers.dfthcsos_opt import optimize_dfthcsos
from vqcc.verifier_runner import VerifierRunner, write_verification_summary

DEFAULT_SALTS = ("", "private-1", "private-2", "private-3")
DEFAULT_FAST_SALTS = ("", "private-1")
DEFAULT_INCUMBENT_GM = 33.62501924877879


class LoaderSweepError(RuntimeError):
    """Raised when the input archive or baseline evidence is unusable."""


def sha256_file(path: Path | str) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(4 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def extract_submission_zip(zip_path: Path | str, destination: Path | str) -> dict[str, Path]:
    """Safely extract a submission archive and return its three task paths."""
    source = Path(zip_path).resolve()
    dest = Path(destination).resolve()
    if not source.is_file():
        raise FileNotFoundError(f"submission archive not found: {source}")
    if dest.exists() and any(dest.iterdir()):
        raise LoaderSweepError(f"refusing to extract into non-empty directory: {dest}")
    dest.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(source, "r") as archive:
        for info in archive.infolist():
            if info.is_dir():
                continue
            rel = PurePosixPath(info.filename.replace("\\", "/"))
            if rel.is_absolute() or ".." in rel.parts or not rel.parts:
                raise LoaderSweepError(f"unsafe zip entry path: {info.filename}")
            mode = info.external_attr >> 16
            if stat.S_ISLNK(mode):
                raise LoaderSweepError(f"symlink zip entry is not allowed: {info.filename}")
            target = dest.joinpath(*rel.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(info, "r") as src, target.open("wb") as dst:
                shutil.copyfileobj(src, dst, length=4 * 1024 * 1024)

    paths = {
        "invsqrt": dest / "invsqrt.kmb",
        "dqi": dest / "dqi.kmb",
        "dfthcsos": dest / "dfthcsos",
    }
    missing = [name for name in ("invsqrt", "dqi") if not paths[name].is_file()]
    if missing:
        raise LoaderSweepError(f"submission archive is missing: {missing}")
    if not paths["dfthcsos"].is_dir():
        raise LoaderSweepError("submission archive is missing dfthcsos/")
    if not (paths["dfthcsos"] / "submission.npz").is_file():
        raise LoaderSweepError("submission archive is missing dfthcsos/submission.npz")
    if not list(paths["dfthcsos"].glob("angle_k_*")):
        raise LoaderSweepError("submission archive has no dfthcsos/angle_k_* circuits")
    return paths


def baseline_dfthcsos_cost(summary: Mapping[str, Any]) -> float:
    """Return the worst measured DF-THC cost from a verification summary."""
    costs: list[float] = []
    for salt, entry in (summary.get("per_salt") or {}).items():
        if not isinstance(entry, Mapping):
            continue
        value = entry.get("dfthcsos_cost")
        if value is None:
            continue
        try:
            cost = float(value)
        except (TypeError, ValueError) as exc:
            raise LoaderSweepError(f"invalid dfthcsos_cost for salt {salt!r}: {value!r}") from exc
        if cost > 0.0:
            costs.append(cost)
    if not costs:
        raise LoaderSweepError("baseline summary has no positive per-salt dfthcsos_cost")
    return max(costs)


def _json_default(value: Any) -> Any:
    if hasattr(value, "tolist"):
        return value.tolist()
    if hasattr(value, "item"):
        return value.item()
    raise TypeError(f"not JSON serialisable: {type(value).__name__}")


def _write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, default=_json_default) + "\n",
        encoding="utf-8",
    )


def run_loader_sweep(
    work_dir: Path | str,
    archive_path: Path | str,
    baseline_summary_path: Path | str,
    out_dir: Path | str,
    *,
    verifier_runner: VerifierRunner | None = None,
    salts: Sequence[str] = DEFAULT_SALTS,
    fast_salts: Sequence[str] = DEFAULT_FAST_SALTS,
    max_seconds: float = 3600.0,
    verify_budget_s: float = 7200.0,
    incumbent_gm: float = DEFAULT_INCUMBENT_GM,
    brot_candidates: Sequence[int] = (),
) -> dict[str, Any]:
    """Run the fixed-word loader sweep and verify the resulting full archive.

    ``brot_candidates`` opts into the word-width re-quantization sweep, which is
    the only remaining lever whose *arithmetic* closes the gap to the leaderboard
    top (`analysis/LOADER_FRONTIER.md`: ``brot`` 7→5 is `34.4503` alone and
    `36.0719` combined with a `dqi` width cut). It is off by default because it
    changes the stored angle table rather than just the loader family — the
    weights are gauge/refit'ed at the coarser precision and the candidate is only
    usable if the official verifier still reports `error_2 < 0.020`.
    """
    root = Path(work_dir).resolve()
    archive = Path(archive_path)
    if not archive.is_absolute():
        archive = root / archive
    baseline_summary = Path(baseline_summary_path)
    if not baseline_summary.is_absolute():
        baseline_summary = root / baseline_summary
    out = Path(out_dir)
    if not out.is_absolute():
        out = root / out
    out = out.resolve()
    if out.exists() and any(out.iterdir()):
        raise LoaderSweepError(f"output directory must be empty: {out}")
    out.mkdir(parents=True, exist_ok=True)

    baseline = json.loads(baseline_summary.read_text(encoding="utf-8"))
    baseline_cost = baseline_dfthcsos_cost(baseline)
    source_paths = extract_submission_zip(archive, out / "source")
    runner = verifier_runner or VerifierRunner(paths=None, work_dir=root)

    optimized_dir = out / "dfthcsos_optimized"
    optimizer_result = optimize_dfthcsos(
        source_paths["dfthcsos"],
        optimized_dir,
        verifier_runner=runner,
        kickmix_dir=runner.paths.kickmix_dir,
        verifiers_dir=runner.paths.verifiers_dir,
        verify_salts=fast_salts,
        run_gauge=False,
        run_refit=False,
        run_loader_cleanup=False,
        run_compact_refactor=False,
        run_anf_compiler=True,
        run_loader_jsweep=True,
        run_brot_sweep=bool(brot_candidates),
        run_collapse_sweep=False,
        brot_candidates=tuple(int(b) for b in brot_candidates) or (6, 5),
        jsweep_js=(1, 2, 3, 4, 5, 6, 7, 8),
        max_seconds=max_seconds,
        baseline_cost=baseline_cost,
    )

    staging_dir = out / "staging"
    stage_submission_dir(
        staging_dir,
        invsqrt_path=source_paths["invsqrt"],
        dqi_path=source_paths["dqi"],
        dfthcsos_dir=optimized_dir,
        kickmix_dir=runner.paths.kickmix_dir,
    )
    submission_zip = pack_submission_zip(staging_dir, out / "submission.zip")
    summary = runner.verify_submission_zip(
        submission_zip,
        salts=salts,
        stage="B",
        total_budget_s=verify_budget_s,
        strict_margins=True,
        require_dqi_zero_failures=True,
        candidate_provenance={
            "invsqrt": "unchanged from baseline archive",
            "dqi": "unchanged from baseline archive",
            "dfthcsos": "fixed-word reference/ANF loader sweep",
        },
        display_zip_path=str(submission_zip),
    )
    candidate_gm = float(summary.get("worst_salt_gm_score") or 0.0)
    published = bool(summary.get("all_salts_pass") and candidate_gm > float(incumbent_gm))
    summary["loader_sweep"] = {
        "baseline_dfthcsos_cost": baseline_cost,
        "optimizer_improved": bool(optimizer_result.improved),
        "optimizer_baseline_cost": optimizer_result.baseline_cost,
        "optimizer_optimized_cost": optimizer_result.optimized_cost,
        "optimizer_metrics": optimizer_result.metrics,
        "input_archive_sha256": sha256_file(archive),
        "fixed_words": not bool(brot_candidates),
        "brot_candidates": [int(b) for b in brot_candidates],
    }
    summary["monotonic_gate"] = {
        "incumbent_worst_salt_gm": float(incumbent_gm),
        "candidate_worst_salt_gm": candidate_gm,
        "passed": published,
    }
    summary["published"] = published
    summary_path = out / "verification_summary.json"
    write_verification_summary(summary, summary_path)

    report = {
        "schema": 1,
        "input_archive": str(archive),
        "input_archive_sha256": sha256_file(archive),
        "baseline_dfthcsos_cost": baseline_cost,
        "optimizer_improved": bool(optimizer_result.improved),
        "optimizer_baseline_cost": optimizer_result.baseline_cost,
        "optimizer_optimized_cost": optimizer_result.optimized_cost,
        "optimizer_metrics": optimizer_result.metrics,
        "fixed_words": not bool(brot_candidates),
        "brot_candidates": [int(b) for b in brot_candidates],
        "submission_zip": str(submission_zip),
        "submission_zip_sha256": summary.get("submission_zip_sha256"),
        "submission_zip_bytes": summary.get("submission_zip_bytes"),
        "all_salts_pass": bool(summary.get("all_salts_pass")),
        "worst_salt_gm_score": candidate_gm,
        "incumbent_worst_salt_gm": float(incumbent_gm),
        "published": published,
        "verification_summary": str(summary_path),
    }
    _write_json(out / "loader_sweep_report.json", report)
    return report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work-dir", type=Path, default=Path("."))
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--baseline-summary", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, default=Path("artifacts/loader_sweep"))
    parser.add_argument("--salts", default=",".join(DEFAULT_SALTS))
    parser.add_argument("--fast-salts", default=",".join(DEFAULT_FAST_SALTS))
    parser.add_argument("--max-seconds", type=float, default=3600.0)
    parser.add_argument("--verify-budget-seconds", type=float, default=7200.0)
    parser.add_argument("--incumbent-gm", type=float, default=DEFAULT_INCUMBENT_GM)
    parser.add_argument(
        "--brot-candidates",
        default="",
        help=(
            "Comma-separated coarser rotation word widths to attempt (e.g. '6,5'). "
            "Empty keeps the words fixed, which is the default fixed-word contract."
        ),
    )
    return parser


def _split_salts(value: str) -> list[str]:
    return [item.strip() for item in value.split(",")]


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(list(argv) if argv is not None else None)
    report = run_loader_sweep(
        args.work_dir,
        args.archive,
        args.baseline_summary,
        args.out_dir,
        salts=_split_salts(args.salts),
        fast_salts=_split_salts(args.fast_salts),
        max_seconds=args.max_seconds,
        verify_budget_s=args.verify_budget_seconds,
        incumbent_gm=args.incumbent_gm,
        brot_candidates=tuple(int(b) for b in _split_salts(args.brot_candidates) if b),
    )
    print(json.dumps(report, indent=2, default=_json_default))
    return 0 if report["published"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
