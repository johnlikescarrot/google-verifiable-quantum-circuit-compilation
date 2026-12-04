#!/usr/bin/env python3
"""Write a manifest (size, sha256, member table) for a submission zip.

Usage: python scripts/zip_manifest.py submission.zip out.json [--note TEXT]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import zipfile
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("zip")
    ap.add_argument("out")
    ap.add_argument("--note", default="")
    args = ap.parse_args()
    z = zipfile.ZipFile(args.zip)
    data = Path(args.zip).read_bytes()
    doc = {
        "zip": args.zip,
        "zip_bytes": len(data),
        "zip_sha256": hashlib.sha256(data).hexdigest(),
        "members": [{"name": i.filename, "bytes": i.file_size, "crc": i.CRC} for i in z.infolist()],
        "note": args.note,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, indent=2) + "\n")
    print(f"{doc['zip_sha256']}  {doc['zip_bytes']:>12,}  {len(doc['members'])} members -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
