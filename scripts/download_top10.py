#!/usr/bin/env python3
"""Download the 10 highest-scoring public notebooks for the competition.

Uses the Kaggle API (requires KAGGLE_USERNAME / KAGGLE_KEY env vars or
~/.kaggle/kaggle.json). For each of the top-10 kernels sorted by
scoreDescending it downloads:
  - source code + metadata (kernels_pull)
  - output files incl. submission.zip and logs (kernels_output)
  - file list (kernels_list_files)

It also downloads:
  - competition data (verifiers, kickmix, sample_submission)
  - starter-kit dataset (sohier/verifiable-circuit-compilation-starter-kit)
  - any additional datasets referenced by the top-10 kernels' metadata

Usage:
  python scripts/download_top10.py --competition google-verifiable-quantum-circuit-compilation --top-n 10 --out-dir ./downloaded
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

COMPETITION = "google-verifiable-quantum-circuit-compilation"
STARTER_KIT = "sohier/verifiable-circuit-compilation-starter-kit"


def get_api():
    try:
        from kaggle.api.kaggle_api_extended import KaggleApi
    except ImportError:
        print("ERROR: kaggle package not installed. pip install kaggle", file=sys.stderr)
        sys.exit(1)
    api = KaggleApi()
    try:
        api.authenticate()
    except Exception as e:
        print(f"ERROR: Kaggle authentication failed: {e}", file=sys.stderr)
        print("Set KAGGLE_USERNAME and KAGGLE_KEY env vars, or place kaggle.json in ~/.kaggle/", file=sys.stderr)
        print("Get them from https://www.kaggle.com/settings/api", file=sys.stderr)
        sys.exit(1)
    return api


def safe_slug(ref: str) -> str:
    return ref.replace("/", "__").replace(" ", "_")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--competition", default=COMPETITION)
    ap.add_argument("--top-n", type=int, default=10)
    ap.add_argument("--out-dir", default="./downloaded")
    args = ap.parse_args()

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "kernels").mkdir(exist_ok=True)
    (out / "outputs").mkdir(exist_ok=True)
    (out / "datasets").mkdir(exist_ok=True)

    api = get_api()

    print(f"Listing kernels for competition={args.competition} sort_by=scoreDescending page_size={args.top_n} ...")
    kernels = api.kernels_list(
        competition=args.competition,
        sort_by="scoreDescending",
        page_size=args.top_n,
        page=1,
    )
    if not kernels:
        print("ERROR: No kernels returned. Check competition slug and credentials.", file=sys.stderr)
        sys.exit(1)

    print(f"Found {len(kernels)} kernels:")
    manifest = []
    for i, k in enumerate(kernels, 1):
        # k is ApiKernelMetadata with .ref, .title, .author, .slug, etc.
        ref = getattr(k, "ref", None) or f"{getattr(k,'author','?')}/{getattr(k,'slug','?')}"
        title = getattr(k, "title", "")
        print(f"  {i}. {ref} :: {title}")
        manifest.append({
            "rank": i,
            "ref": ref,
            "title": title,
            "author": getattr(k, "author", ""),
            "slug": getattr(k, "slug", ""),
            "total_votes": getattr(k, "total_votes", None),
            "language": getattr(k, "language", ""),
            "kernel_type": getattr(k, "kernel_type", ""),
            "competition_data_sources": list(getattr(k, "competition_data_sources", []) or []),
            "dataset_data_sources": list(getattr(k, "dataset_data_sources", []) or []),
            "kernel_data_sources": list(getattr(k, "kernel_data_sources", []) or []),
        })

    (out / "kernels_list.json").write_text(json.dumps(manifest, indent=2))
    print(f"Wrote {out / 'kernels_list.json'}")

    # Download each kernel: code + output (incl. logs)
    for entry in manifest:
        ref = entry["ref"]
        slug = safe_slug(ref)
        print(f"\n=== [{entry['rank']}] {ref} ===")
        # Pull source
        try:
            code_dir = out / "kernels" / slug
            api.kernels_pull(ref, path=str(code_dir), metadata=True, quiet=False)
            print(f"  pulled code -> {code_dir}")
        except Exception as e:
            print(f"  WARNING: kernels_pull failed for {ref}: {e}", file=sys.stderr)
        # Output (submission.zip, logs, etc.)
        try:
            out_dir = out / "outputs" / slug
            out_dir.mkdir(parents=True, exist_ok=True)
            files, _token = api.kernels_output(ref, path=str(out_dir), force=True, quiet=False)
            print(f"  downloaded {len(files)} output files -> {out_dir}")
            for f in files:
                print(f"    - {f}")
        except Exception as e:
            print(f"  WARNING: kernels_output failed for {ref}: {e}", file=sys.stderr)
        # File list (for logs / inputs inventory)
        try:
            fl = api.kernels_list_files(ref, page_size=100)
            files = getattr(fl, "files", []) or []
            print(f"  kernel files: {len(files)}")
            for f in files:
                print(f"    - {getattr(f,'name','?')} ({getattr(f,'size','?')} bytes)")
        except Exception as e:
            print(f"  WARNING: kernels_list_files failed for {ref}: {e}", file=sys.stderr)
        time.sleep(1)

    # Competition data
    print(f"\n=== Downloading competition data: {args.competition} ===")
    try:
        api.competition_download_files(args.competition, path=str(out / "competition_data"), force=True, quiet=False)
        print(f"  competition data -> {out / 'competition_data'}")
    except Exception as e:
        print(f"  WARNING: competition download failed: {e}", file=sys.stderr)
        print("  Hint: accept competition rules at https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation", file=sys.stderr)

    # Starter kit + referenced datasets
    datasets = set([STARTER_KIT])
    for entry in manifest:
        for d in entry.get("dataset_data_sources", []):
            if d:
                datasets.add(d)
    print(f"\n=== Downloading datasets ({len(datasets)}) ===")
    for ds in sorted(datasets):
        print(f"  - {ds}")
        try:
            api.dataset_download_files(ds, path=str(out / "datasets" / safe_slug(ds)), force=True, quiet=False, unzip=True)
        except Exception as e:
            print(f"    WARNING: dataset download failed for {ds}: {e}", file=sys.stderr)
        time.sleep(1)

    print("\nDone. Inventory:")
    for p in sorted(out.rglob("*")):
        if p.is_file():
            print(f"  {p} ({p.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
