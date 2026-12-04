#!/usr/bin/env python3
"""Verify a submission at multiple salts (private-split robustness) and report cost per salt."""
import argparse
import json
import pathlib
import sys
import traceback

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import score_local as sl

SALTS = [
    "local-eval-salt-0123456789abcdef0123456789abcdef",
    "alt-salt-1-abcdefghijklmnopqrstuvwxyz0123456789",
    "private-probe-salt-9f8e7d6c5b4a3210fedcba9876543210",
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--comp-data", required=True)
    ap.add_argument("--submission", required=True)
    ap.add_argument("--shot-divisor", type=int, default=16)
    ap.add_argument("--out", default="reports/multisalt.json")
    args = ap.parse_args()
    comp_data = pathlib.Path(args.comp_data)
    km = sl.setup_paths(comp_data)
    sub = pathlib.Path(args.submission)
    if sub.suffix == ".zip":
        import tempfile
        sub = sl.unpack(sub, tempfile.mkdtemp(prefix="ms_"))
    results = {}
    for salt in SALTS:
        try:
            r = sl.score_submission(comp_data, sub, km, args.shot_divisor, salt)
            results[salt] = {b: r[b]["cost"] for b in r}
            print(f"SALT {salt[:16]}... PASS costs={results[salt]}", flush=True)
        except Exception as e:
            results[salt] = {"error": str(e)}
            print(f"SALT {salt[:16]}... FAIL {e}", flush=True)
            traceback.print_exc()
    pathlib.Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(args.out).write_text(json.dumps(results, indent=2))
    print(json.dumps(results, indent=2), flush=True)


if __name__ == "__main__":
    main()
