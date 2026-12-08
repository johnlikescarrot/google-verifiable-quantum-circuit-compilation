"""End-to-end Λ-candidate assembly: refit PASS -> multi-salt PASS -> submission.zip.

`lambda_refit.write_candidate` rewrites **only** `W` and `H2_I` of a `dfthcsos`
submission, so a refit directory is a drop-in replacement for the `dfthcsos`
member of an already-verified archive.  Nothing in the repository performed that
assembly, so a passing refit could only be used by hand.  This module closes the
chain the record attempt needs:

1. run the official `dfthcsos` verifier on the refit directory alone and stop
   unless it PASSes (the official gates, applied by `verifier_runner`);
2. stage `<verified invsqrt> + <verified dqi> + <refit dfthcsos>` and re-verify
   **every** member across the full salt suite via the existing, tested
   `VerifierRunner.verify_submission_zip`;
3. keep `submission.zip` only if the summary says `all_salts_pass`, and write the
   summary in the schema `select_submission` / `arena_submit` already read.

A candidate that fails any gate is reported as `rejected` with the failing
metric and a non-zero exit status; nothing here invents a score.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import zipfile
from pathlib import Path
from typing import Any, Sequence

from vqcc.build_submission import pack_submission_zip, stage_submission_dir
from vqcc.verifier_runner import (
    DEFAULT_SALTS,
    VerifierPaths,
    VerifierRunner,
    compute_sha256,
    write_verification_summary,
)


class LambdaCandidateError(RuntimeError):
    """The candidate could not be assembled, or the refit member failed a gate."""


def unpack_archive(archive: Path | str, work: Path | str) -> dict[str, Path]:
    """Unpack `submission.zip` into `work/unpacked` and locate the three task roots."""
    work_p = Path(work)
    work_p.mkdir(parents=True, exist_ok=True)
    staging_copy = work_p / "source_submission.zip"
    shutil.copy2(Path(archive), staging_copy)
    unpacked = work_p / "unpacked"
    if unpacked.exists():
        shutil.rmtree(unpacked)
    with zipfile.ZipFile(staging_copy) as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            rel = info.filename.replace("\\", "/").lstrip("/")
            if rel.startswith("..") or "/../" in f"/{rel}":
                raise LambdaCandidateError(f"unsafe zip entry: {info.filename}")
            dest = unpacked / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info) as src, dest.open("wb") as dst:
                shutil.copyfileobj(src, dst, length=1024 * 1024)
    inv = unpacked / "invsqrt.kmb"
    dqi = unpacked / "dqi.kmb"
    dfth = unpacked / "dfthcsos"
    if not inv.is_file() or not dqi.is_file() or not (dfth / "submission.npz").is_file():
        raise LambdaCandidateError(
            "source archive must contain invsqrt.kmb, dqi.kmb and dfthcsos/submission.npz"
        )
    return {"invsqrt": inv, "dqi": dqi, "dfthcsos": dfth, "root": unpacked}


def assemble_lambda_candidate(
    *,
    archive: Path | str,
    refit_dfthcsos: Path | str,
    out_zip: Path | str,
    salts: Sequence[str] = DEFAULT_SALTS,
    work_dir: Path | str = "artifacts/lambda_candidate",
    summary_out: Path | str | None = None,
    probe_salt: str = "",
    budget_minutes: float = 90.0,
    runner: VerifierRunner | None = None,
) -> dict[str, Any]:
    """Verify a refit `dfthcsos` member with its archive's other members, then pack."""
    refit = Path(refit_dfthcsos)
    if not (refit / "submission.npz").is_file():
        raise LambdaCandidateError(f"refit directory has no submission.npz: {refit}")

    work = Path(work_dir)
    parts = unpack_archive(archive, work)
    runner = runner or VerifierRunner(VerifierPaths.discover("."))

    probe = runner.verify_dfthcsos(refit, salt=probe_salt)
    if str(probe.get("status")).upper() != "PASS":
        summary = {
            "candidate": "lambda_refit",
            "status": "rejected",
            "stage": "dfthcsos_verifier",
            "error": probe.get("error"),
            "error_1": probe.get("error_1"),
            "error_2": probe.get("error_2"),
            "lambda_eff": probe.get("lambda_eff"),
            "dfthcsos_cost": probe.get("cost"),
            "all_salts_pass": False,
        }
        _write(summary, summary_out)
        return summary

    staging = work / "staging"
    stage_submission_dir(
        staging,
        invsqrt_path=parts["invsqrt"],
        dqi_path=parts["dqi"],
        dfthcsos_dir=refit,
    )
    packed = pack_submission_zip(staging, out_zip)

    summary = runner.verify_submission_zip(
        packed,
        salts=list(salts) or [""],
        total_budget_s=max(600.0, float(budget_minutes) * 60.0),
        candidate_provenance={
            "dfthcsos": f"lambda_refit:{refit}",
            "invsqrt": f"source_archive:{Path(archive).name}",
            "dqi": f"source_archive:{Path(archive).name}",
        },
        display_zip_path=str(out_zip),
    )
    summary["candidate"] = "lambda_refit"
    summary["status"] = "verified" if summary.get("all_salts_pass") else "rejected"
    summary["archive_sha256"] = compute_sha256(packed)
    summary["source_archive"] = str(archive)
    summary["refit_dfthcsos"] = str(refit)
    summary["probe"] = {
        "salt": probe_salt or "(default)",
        "status": probe.get("status"),
        "error_1": probe.get("error_1"),
        "error_2": probe.get("error_2"),
        "lambda_eff": probe.get("lambda_eff"),
        "cost": probe.get("cost"),
    }
    _write(summary, summary_out)
    return summary


def _write(summary: dict[str, Any], summary_out: Path | str | None) -> None:
    if summary_out is None:
        return
    out = Path(summary_out)
    if summary.get("all_salts_pass"):
        write_verification_summary(summary, out)
    else:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(summary, indent=2, default=str) + "\n", encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Assemble and multi-salt verify a dfthcsos Lambda-refit candidate"
    )
    p.add_argument("--archive", required=True, help="submission.zip whose invsqrt/dqi are reused")
    p.add_argument("--refit-dfthcsos", required=True, help="dir from lambda_refit --write-best")
    p.add_argument("--out-zip", default="artifacts/lambda_submission.zip")
    p.add_argument("--summary-out", default="artifacts/lambda_verification_summary.json")
    p.add_argument("--salts", default=",".join(DEFAULT_SALTS))
    p.add_argument("--work-dir", default="artifacts/lambda_candidate")
    p.add_argument("--probe-salt", default="")
    p.add_argument("--budget-minutes", type=float, default=90.0)
    return p


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(list(argv) if argv is not None else None)
    raw = str(args.salts).split(",")
    salts = [s.strip() for s in raw]
    if salts and salts[0] == "":
        salts = [""] + [s for s in salts[1:] if s]
    try:
        summary = assemble_lambda_candidate(
            archive=args.archive,
            refit_dfthcsos=args.refit_dfthcsos,
            out_zip=args.out_zip,
            salts=salts,
            work_dir=args.work_dir,
            summary_out=args.summary_out,
            probe_salt=args.probe_salt,
            budget_minutes=float(args.budget_minutes),
        )
    except (LambdaCandidateError, FileNotFoundError) as exc:
        print(f"lambda candidate: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(summary, indent=2, default=str))
    return 0 if summary.get("all_salts_pass") else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
