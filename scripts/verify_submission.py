#!/usr/bin/env python3
"""Verify a submission.zip with the official verifiers.

Fast mode (default): checks archive structure + chemistry verifier only
(~1 min). Full mode: also runs invsqrt + dqi verifiers (up to ~45 min,
needs ~9GB RAM for dqi).

Usage:
  python scripts/verify_submission.py --submission ./submission.zip --competition-data ./competition_data/unzipped --fast
  python scripts/verify_submission.py --submission ./submission.zip --competition-data ./competition_data/unzipped --full
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path


def find_verifiers(comp_data: Path):
    # comp_data may be the unzipped competition root or contain verifiers/
    for cand in [comp_data / "verifiers", comp_data, Path("./competition_data/unzipped/verifiers"), Path("/tmp/test_run/verifiers")]:
        if (cand / "dfthcsos" / "verify.py").exists():
            return cand
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--submission", default="./submission.zip")
    ap.add_argument("--competition-data", default="./competition_data/unzipped")
    ap.add_argument("--fast", action="store_true", default=True)
    ap.add_argument("--full", action="store_true", default=False)
    args = ap.parse_args()

    sub = Path(args.submission)
    if not sub.exists():
        print(f"ERROR: {sub} not found", file=sys.stderr)
        sys.exit(1)

    # Structure check
    with zipfile.ZipFile(sub) as z:
        names = sorted(z.namelist())
        print(f"Archive members ({len(names)}):")
        for n in names:
            print(f"  {n}")
        assert any(n in ("invsqrt.kmb", "invsqrt.kmx") for n in names), "missing invsqrt"
        assert any(n in ("dqi.kmb", "dqi.kmx") for n in names), "missing dqi"
        assert any(n == "dfthcsos/submission.npz" for n in names), "missing dfthcsos/submission.npz"
        angles = [n for n in names if n.startswith("dfthcsos/angle_k_")]
        assert len(angles) >= 1, "missing angle circuits"
        print(f"Structure OK: {len(angles)} angle circuits")

    ver = find_verifiers(Path(args.competition_data))
    if ver is None:
        print("WARNING: verifiers not found; skipping verifier runs (structure check passed).", file=sys.stderr)
        return

    print(f"Verifiers at {ver}")
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        with zipfile.ZipFile(sub) as z:
            z.extractall(td)
        # Chemistry (always)
        print("\n=== dfthcsos (chemistry) ===")
        r = subprocess.run(
            [sys.executable, str(ver / "dfthcsos" / "verify.py"), str(td / "dfthcsos")],
            capture_output=True, text=True, timeout=600,
        )
        print(r.stdout[-4000:] if r.stdout else "")
        print(r.stderr[-2000:] if r.stderr else "", file=sys.stderr)
        if r.returncode != 0:
            print("Chemistry verifier FAILED", file=sys.stderr)
            sys.exit(1)
        try:
            chem = json.loads(r.stdout)
            print(f"Chemistry PASS score={chem.get('score')} lambda_eff={chem.get('lambda_eff')} T={chem.get('toffoli_count')} Q={chem.get('num_qubits')}")
        except Exception:
            pass

        if args.full:
            print("\n=== invsqrt (full, shots-per-x 1 for speed) ===")
            r = subprocess.run(
                [sys.executable, str(ver / "invsqrt" / "verify_submission_invsqrt.py"),
                 str(td / "invsqrt.kmb"), "--shots-per-x", "1", "--batch-size", "12"],
                capture_output=True, text=True, timeout=3600,
            )
            print(r.stdout[-4000:] if r.stdout else "")
            print(r.stderr[-2000:] if r.stderr else "", file=sys.stderr)
            if r.returncode != 0:
                print("invsqrt verifier FAILED", file=sys.stderr)
                sys.exit(1)
            print("\n=== dqi (full, 102400 shots) ===")
            r = subprocess.run(
                [sys.executable, str(ver / "dqi" / "verify_submission_dqi.py"),
                 str(td / "dqi.kmb")],
                capture_output=True, text=True, timeout=3600,
            )
            print(r.stdout[-4000:] if r.stdout else "")
            print(r.stderr[-2000:] if r.stderr else "", file=sys.stderr)
            if r.returncode != 0:
                print("dqi verifier FAILED", file=sys.stderr)
                sys.exit(1)
        else:
            print("\nFast mode: skipped invsqrt/dqi full verification (use --full for complete check).")


if __name__ == "__main__":
    main()
