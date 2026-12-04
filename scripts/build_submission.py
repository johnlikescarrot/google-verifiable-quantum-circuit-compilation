#!/usr/bin/env python3
"""Placeholder for the evidence-gated submission builder.

The real builder will be added after the authenticated top-10 collection and
source/circuit analysis are available. It must never fabricate a score.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--collection", type=Path, default=Path("work/collection"))
    ap.add_argument("--reports", type=Path, default=Path("reports"))
    ap.add_argument("--out", type=Path, default=Path("work/candidate"))
    args = ap.parse_args()
    args.reports.mkdir(parents=True, exist_ok=True)
    (args.reports / "build_status.json").write_text(json.dumps({
        "status": "not_implemented",
        "reason": "Awaiting authenticated top-10 collection and circuit analysis before building submission.zip.",
    }, indent=2) + "\n")
    print("Submission builder not yet implemented; no submission.zip was fabricated.", flush=True)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
