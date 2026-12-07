"""CI helper: download the competition package and print a summary (used by research.yml)."""

from __future__ import annotations

import sys
from pathlib import Path


def main() -> int:
    sys.path.insert(0, "src")
    from vqcc.kaggle_client import KaggleClient

    client = KaggleClient(work_dir=".")
    files = client.download_competition_files(output_dir="downloads")
    print(f"downloaded {len(files)} competition files", flush=True)
    required = [
        Path("downloads/competition/kickmix/kickmix.so"),
        Path("downloads/competition/verifiers/dfthcsos/FeMoCo76o113e.fcidump"),
        Path("downloads/competition/verifiers/invsqrt/verify_submission_invsqrt.py"),
        Path("downloads/competition/verifiers/dqi/verify_submission_dqi.py"),
        Path("downloads/competition/verifiers/dfthcsos/verify.py"),
    ]
    missing = [str(p) for p in required if not p.is_file()]
    for path in required:
        print(f"{'OK ' if path.is_file() else 'MISSING'} {path} "
              f"{path.stat().st_size if path.is_file() else 0} bytes", flush=True)
    if missing:
        print("MISSING FILES: " + ", ".join(missing), flush=True)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
