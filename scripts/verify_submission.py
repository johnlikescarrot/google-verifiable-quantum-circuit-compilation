#!/usr/bin/env python3
"""Placeholder for official-verifier gating.

Will run the competition verifiers on the exact candidate bytes and record
PASS/FAIL, costs, hashes, and salt sensitivity before any submission is allowed.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidate", type=Path, default=Path("work/candidate"))
    ap.add_argument("--collection", type=Path, default=Path("work/collection"))
    ap.add_argument("--reports", type=Path, default=Path("reports"))
    args = ap.parse_args()
    args.reports.mkdir(parents=True, exist_ok=True)
    (args.reports / "verification_status.json").write_text(json.dumps({
        "status": "not_implemented",
        "reason": "Awaiting candidate submission.zip and official competition verifiers.",
    }, indent=2) + "\n")
    print("Verifier gate not yet implemented; no candidate was marked verified.", flush=True)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
