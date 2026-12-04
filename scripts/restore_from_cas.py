#!/usr/bin/env python3
"""Materialize files and submission zips from `kaggle_archive` + `kaggle_archive/cas`."""

from __future__ import annotations

import gzip
import json
import shutil
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
ARCHIVE_DIR = REPO_ROOT / "kaggle_archive"


def decompress_cas(cas_rel: str, dest_path: Path) -> None:
    cas_path = ARCHIVE_DIR / cas_rel
    if not cas_path.exists():
        raise FileNotFoundError(f"Missing CAS object: {cas_path}")
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(cas_path, "rb") as src, dest_path.open("wb") as dst:
        shutil.copyfileobj(src, dst)


def restore_manifest_dir(manifest_dir: Path, out_dir: Path) -> None:
    mf = manifest_dir / "files_manifest.json"
    if not mf.exists():
        raise FileNotFoundError(f"No files_manifest.json in {manifest_dir}")
    entries = json.loads(mf.read_text(encoding="utf-8"))
    out_dir.mkdir(parents=True, exist_ok=True)
    for item in entries:
        rel = item["rel_path"]
        if item.get("archived_at"):
            src = ARCHIVE_DIR / item["archived_at"]
            dst = out_dir / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        elif item.get("cas_file"):
            decompress_cas(item["cas_file"], out_dir / rel)
        elif item.get("zip_members"):
            z_out = out_dir / f"{rel}__unpacked"
            for zm in item["zip_members"]:
                mrel = zm["member"]
                if zm.get("archived_at"):
                    src = ARCHIVE_DIR / zm["archived_at"]
                    dst = z_out / mrel
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src, dst)
                elif zm.get("cas_file"):
                    decompress_cas(zm["cas_file"], z_out / mrel)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: restore_from_cas.py <manifest_dir> <out_dir>")
        sys.exit(1)
    restore_manifest_dir(Path(sys.argv[1]), Path(sys.argv[2]))
    print(f"Restored {sys.argv[1]} -> {sys.argv[2]}")
