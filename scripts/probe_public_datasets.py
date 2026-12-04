#!/usr/bin/env python3
"""Download and inventory public Kaggle datasets one at a time (cleaning cache after each)."""
from __future__ import annotations

import json
import shutil
from pathlib import Path
import kagglehub

OUT_ROOT = Path("data/public_datasets")
OUT_ROOT.mkdir(parents=True, exist_ok=True)
CACHE_DIR = Path.home() / ".cache" / "kagglehub"

DATASETS = [
    "sohier/verifiable-circuit-compilation-starter-kit",
    "ozertuu/quantum-sim-linalg-cache",
    "alexchilton/qcc-schur-dqi-rebuild",
    "mrmeows/qcc-1375-open-circuits",
    "konradbhopenottaken/qcc-light-mu-selector-dqi",
    "maoxin123/qcc-dqi-392k-toffoli-decoder",
    "aaronflouro/vqcc-33-62172-bundle",
]

MAX_SYNC_BYTES = 1_500_000
TEXT_EXTS = {".py", ".md", ".txt", ".json", ".yaml", ".yml", ".toml", ".c", ".h", ".cpp", ".sh", ".csv"}

report = {}

for ds in DATASETS:
    slug_dir = OUT_ROOT / ds.replace("/", "__")
    slug_dir.mkdir(parents=True, exist_ok=True)
    entry = {"dataset": ds}
    try:
        local_path = Path(kagglehub.dataset_download(ds))
        entry["ok"] = True
        files = []
        for p in sorted(local_path.rglob("*")):
            if p.is_file():
                rel = p.relative_to(local_path).as_posix()
                sz = p.stat().st_size
                files.append({"path": rel, "size": sz})
                if sz <= MAX_SYNC_BYTES and (p.suffix.lower() in TEXT_EXTS or sz <= 200_000):
                    dst = slug_dir / rel
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(p, dst)
        entry["num_files"] = len(files)
        entry["total_bytes"] = sum(f["size"] for f in files)
        entry["files"] = files
    except Exception as exc:
        entry["ok"] = False
        entry["error"] = f"{type(exc).__name__}: {exc}"
    finally:
        if CACHE_DIR.exists():
            shutil.rmtree(CACHE_DIR, ignore_errors=True)
    report[ds] = entry
    print(f"{ds}: ok={entry['ok']} files={entry.get('num_files')} bytes={entry.get('total_bytes')}", flush=True)

(OUT_ROOT / "datasets_inventory.json").write_text(json.dumps(report, indent=2))
print("Wrote data/public_datasets/datasets_inventory.json")
