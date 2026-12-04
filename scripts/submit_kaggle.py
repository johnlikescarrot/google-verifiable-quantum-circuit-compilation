#!/usr/bin/env python3
"""Guarded Kaggle submission step.

Requires CONFIRM_SUBMISSION=SUBMIT, a verified candidate artifact, and a
verification report whose status is PASS. It never submits an unverified or
placeholder package.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reports", type=Path, default=Path("reports"))
    ap.add_argument("--candidate", type=Path, default=Path("work/verified"))
    ap.add_argument("--candidate-fallback", type=Path, default=Path("work/candidate"))
    args = ap.parse_args()
    args.reports.mkdir(parents=True, exist_ok=True)

    if os.environ.get("CONFIRM_SUBMISSION") != "SUBMIT":
        (args.reports / "submission_status.json").write_text(json.dumps({
            "status": "blocked", "reason": "CONFIRM_SUBMISSION is not SUBMIT",
        }, indent=2) + "\n")
        print("Submission blocked: explicit CONFIRM_SUBMISSION=SUBMIT is required.", file=sys.stderr)
        return 2

    zip_path = args.candidate / "submission.zip"
    if not zip_path.exists():
        zip_path = args.candidate_fallback / "submission.zip"
    if not zip_path.exists():
        (args.reports / "submission_status.json").write_text(json.dumps({
            "status": "blocked", "reason": "submission.zip not found",
        }, indent=2) + "\n")
        print("Submission blocked: submission.zip not found.", file=sys.stderr)
        return 2

    verification = args.reports / "verification_status.json"
    if not verification.exists():
        print("Submission blocked: missing verification_status.json.", file=sys.stderr)
        return 2
    v = json.loads(verification.read_text())
    if v.get("status") != "PASS":
        print(f"Submission blocked: verification status is {v.get('status')!r}, not PASS.", file=sys.stderr)
        return 2

    cmd = [
        "kaggle", "competitions", "submit",
        "google-verifiable-quantum-circuit-compilation",
        "-f", str(zip_path),
        "-m", "VQCC verified candidate from GitHub Actions pipeline",
    ]
    print("+ " + " ".join(cmd), flush=True)
    proc = subprocess.run(cmd, capture_output=True, text=True)
    (args.reports / "kaggle_submit.log").write_text(proc.stdout + "\n" + proc.stderr, encoding="utf-8")
    print(proc.stdout, flush=True)
    print(proc.stderr, file=sys.stderr, flush=True)
    (args.reports / "submission_status.json").write_text(json.dumps({
        "status": "submitted" if proc.returncode == 0 else "failed",
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
    }, indent=2) + "\n")
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
