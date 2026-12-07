"""CI helper: download the ten highest-scoring Kaggle code entries and their outputs."""

from __future__ import annotations

import sys
from pathlib import Path


def main() -> int:
    sys.path.insert(0, "src")
    from vqcc.kaggle_client import KaggleClient

    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    client = KaggleClient(work_dir=".")
    client.run_download(
        output_dir="downloads",
        manifest_path="reports/harvest_manifest.json",
        limit=limit,
        download_competition=False,
        download_aux_sources=False,
    )
    print(f"harvest complete (limit={limit})", flush=True)
    top = sorted(Path("downloads/top10").glob("*")) if Path("downloads/top10").is_dir() else []
    for path in top:
        size = sum(f.stat().st_size for f in path.rglob("*") if f.is_file())
        print(f"{path} {size/1e6:.1f} MB", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
