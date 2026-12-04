#!/usr/bin/env python3
"""Reconstructs the complete downloaded Kaggle tree (including deduplicated .zst blobs)
into .cache/materials_unpacked/ without bloating the git workspace."""

import json
import os
import shutil
import sys
from pathlib import Path
import zstandard as zstd


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    materials_dir = repo_root / "materials"
    manifest_path = materials_dir / "MANIFEST.json"
    out_root = Path(sys.argv[1]) if len(sys.argv) > 1 else (repo_root / ".cache" / "materials_unpacked")

    if not manifest_path.exists():
        raise FileNotFoundError(f"Manifest not found at {manifest_path}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    out_root.mkdir(parents=True, exist_ok=True)
    dctx = zstd.ZstdDecompressor()

    restored = 0
    missing_blobs = 0
    for entry in manifest.get("files", []):
        rel_path = entry["rel_path"]
        dest = out_root / rel_path
        dest.parent.mkdir(parents=True, exist_ok=True)

        direct_rel = entry.get("stored_direct")
        blob_rel = entry.get("stored_blob")

        if direct_rel:
            src = repo_root / direct_rel
            if src.exists():
                shutil.copy2(src, dest)
                restored += 1
                continue

        if blob_rel:
            blob_path = repo_root / blob_rel
            if blob_path.exists():
                with open(blob_path, "rb") as fh_in, open(dest, "wb") as fh_out:
                    dctx.copy_stream(fh_in, fh_out)
                restored += 1
                continue

        missing_blobs += 1

    print(f"Unpacked {restored} files into {out_root} (skipped/unbundled large files: {missing_blobs})")


if __name__ == "__main__":
    main()
