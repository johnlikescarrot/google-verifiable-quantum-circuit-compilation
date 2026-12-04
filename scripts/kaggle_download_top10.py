#!/usr/bin/env python3
"""
Download competition files and top-10 highest-scoring public kernels (source,
metadata, outputs, logs, and accessible input datasets) for:
  google-verifiable-quantum-circuit-compilation (competitionId=161954)

Requires Kaggle API credentials via environment variables:
  - KAGGLE_API_TOKEN
  OR
  - KAGGLE_USERNAME and KAGGLE_KEY
"""

import csv
import io
import json
import os
import pathlib
import subprocess
import sys
import zipfile
import requests

COMP_SLUG = "google-verifiable-quantum-circuit-compilation"
COMP_ID = 161954
BASE_DIR = pathlib.Path("kaggle_data")


def configure_auth():
    token = os.environ.get("KAGGLE_API_TOKEN") or os.environ.get("KAGGLE_TOKEN")
    user = os.environ.get("KAGGLE_USERNAME")
    key = os.environ.get("KAGGLE_KEY")

    kaggle_dir = pathlib.Path.home() / ".kaggle"
    kaggle_dir.mkdir(parents=True, exist_ok=True)

    if token:
        (kaggle_dir / "access_token").write_text(token.strip())
        os.chmod(kaggle_dir / "access_token", 0o600)
        os.environ["KAGGLE_API_TOKEN"] = token.strip()
        return {"mode": "access_token"}

    if user and key:
        (kaggle_dir / "kaggle.json").write_text(
            json.dumps({"username": user.strip(), "key": key.strip()})
        )
        os.chmod(kaggle_dir / "kaggle.json", 0o600)
        return {"mode": "legacy_key", "username": user.strip(), "key": key.strip()}

    return None


def run_cmd(cmd, check=True):
    print(f"+ {' '.join(cmd)}")
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.stdout:
        print(p.stdout[:4000])
    if p.stderr:
        print(p.stderr[:4000], file=sys.stderr)
    if check and p.returncode != 0:
        raise RuntimeError(f"Command failed ({p.returncode}): {' '.join(cmd)}")
    return p


def download_competition_files():
    comp_dir = BASE_DIR / "competition"
    comp_dir.mkdir(parents=True, exist_ok=True)
    run_cmd(["kaggle", "competitions", "files", "-c", COMP_SLUG, "--csv"], check=False)
    run_cmd(["kaggle", "competitions", "download", "-c", COMP_SLUG, "-p", str(comp_dir)], check=True)
    for zpath in comp_dir.glob("*.zip"):
        extract_dir = comp_dir / zpath.stem
        extract_dir.mkdir(exist_ok=True)
        with zipfile.ZipFile(zpath, "r") as zf:
            zf.extractall(extract_dir)
        print(f"Extracted {zpath} -> {extract_dir}")


def list_top_kernels(auth, limit=10):
    kernels = []
    # Try v1 API directly first for full JSON fields (including score if returned)
    headers = {}
    basic_auth = None
    if auth["mode"] == "access_token":
        headers["Authorization"] = f"Bearer {os.environ['KAGGLE_API_TOKEN']}"
    else:
        basic_auth = (auth["username"], auth["key"])

    url = f"https://www.kaggle.com/api/v1/kernels/list?competition={COMP_SLUG}&sortBy=scoreDescending&pageSize=30"
    r = requests.get(url, headers=headers, auth=basic_auth, timeout=30)
    print(f"GET /api/v1/kernels/list -> {r.status_code}")
    if r.status_code == 200:
        data = r.json()
        (BASE_DIR / "kernels_list_raw.json").write_text(json.dumps(data, indent=2))
        kernels = data[:limit]
        return kernels

    # Fallback to CLI CSV
    p = run_cmd([
        "kaggle", "kernels", "list",
        "--competition", COMP_SLUG,
        "--sort-by", "scoreDescending",
        "--page-size", str(limit),
        "--csv",
    ])
    (BASE_DIR / "kernels_list.csv").write_text(p.stdout)
    reader = csv.DictReader(io.StringIO(p.stdout))
    for row in reader:
        kernels.append(row)
    return kernels[:limit]


def download_kernels_and_sources(kernels):
    kernels_dir = BASE_DIR / "top10_kernels"
    kernels_dir.mkdir(parents=True, exist_ok=True)
    seen_datasets = set()

    for idx, k in enumerate(kernels, start=1):
        ref = k.get("ref") or k.get("id")
        if not ref:
            continue
        safe_name = f"{idx:02d}__{ref.replace('/', '__')}"
        kdir = kernels_dir / safe_name
        kdir.mkdir(parents=True, exist_ok=True)
        (kdir / "listing_entry.json").write_text(json.dumps(k, indent=2))

        print(f"\n=== [{idx}/{len(kernels)}] Pulling kernel: {ref} ===")
        run_cmd(["kaggle", "kernels", "status", ref], check=False)
        run_cmd(["kaggle", "kernels", "pull", ref, "-p", str(kdir / "source"), "-m"], check=False)
        run_cmd(["kaggle", "kernels", "output", ref, "-p", str(kdir / "output")], check=False)

        meta_path = kdir / "source" / "kernel-metadata.json"
        if meta_path.exists():
            meta = json.loads(meta_path.read_text())
            for ds in meta.get("dataset_sources", []):
                if ds not in seen_datasets:
                    seen_datasets.add(ds)
                    ds_dir = BASE_DIR / "datasets" / ds.replace("/", "__")
                    ds_dir.mkdir(parents=True, exist_ok=True)
                    print(f"Downloading referenced dataset: {ds}")
                    run_cmd(["kaggle", "datasets", "metadata", ds, "-p", str(ds_dir)], check=False)
                    run_cmd(["kaggle", "datasets", "download", ds, "-p", str(ds_dir), "--unzip"], check=False)


def main():
    BASE_DIR.mkdir(parents=True, exist_ok=True)
    auth = configure_auth()
    if not auth:
        print(
            "ERROR: No Kaggle credentials found.\n"
            "Please configure repository Actions secrets:\n"
            "  - KAGGLE_API_TOKEN (recommended), OR\n"
            "  - KAGGLE_USERNAME and KAGGLE_KEY\n"
            "Also ensure the Kaggle account has joined the competition and accepted its rules:\n"
            f"  https://www.kaggle.com/competitions/{COMP_SLUG}/rules",
            file=sys.stderr,
        )
        sys.exit(2)

    download_competition_files()
    kernels = list_top_kernels(auth, limit=10)
    download_kernels_and_sources(kernels)
    print("Done downloading competition data and top-10 kernels.")


if __name__ == "__main__":
    main()
