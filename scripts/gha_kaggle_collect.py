#!/usr/bin/env python3
"""GitHub Actions helper to download:
1. Competition verifiers, sample_submission, paper, and starter kit.
2. ALL 10 highest-scoring public code submissions from:
   https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/code?competitionId=161954&sortBy=scoreDescending&excludeNonAccessedDatasources=true
   including notebooks (.ipynb/.py), kernel-metadata.json (with data/kernel/competition inputs),
   output files, execution logs, and referenced input datasets/kernels.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

COMP_SLUG = "google-verifiable-quantum-circuit-compilation"
COMP_ID = 161954

OUT_ROOT = Path("kaggle_bundle")
COMP_OUT = OUT_ROOT / "competition"
TOP10_OUT = OUT_ROOT / "top10_submissions"
INPUTS_OUT = OUT_ROOT / "referenced_inputs"


def run(cmd, check=False, timeout=600):
    print(f"+ {' '.join(map(str, cmd))}", flush=True)
    res = subprocess.run(cmd, text=True, capture_output=True, timeout=timeout)
    if res.stdout:
        print(res.stdout[:4000], flush=True)
    if res.stderr:
        print(res.stderr[:4000], file=sys.stderr, flush=True)
    if check and res.returncode != 0:
        raise RuntimeError(f"Command failed ({res.returncode}): {cmd}")
    return res


def setup_kaggle_auth():
    """Check and configure Kaggle authentication from common secret env vars."""
    env = os.environ
    print("Checking available Kaggle env vars (names only):",
          [k for k in sorted(env) if "KAGGLE" in k.upper()], flush=True)

    kaggle_dir = Path.home() / ".kaggle"
    kaggle_dir.mkdir(parents=True, exist_ok=True)
    kaggle_json = kaggle_dir / "kaggle.json"

    if env.get("KAGGLE_JSON"):
        kaggle_json.write_text(env["KAGGLE_JSON"])
        kaggle_json.chmod(0o600)
        try:
            d = json.loads(env["KAGGLE_JSON"])
            if "username" in d and not env.get("KAGGLE_USERNAME"):
                os.environ["KAGGLE_USERNAME"] = d["username"]
            if "key" in d and not env.get("KAGGLE_KEY"):
                os.environ["KAGGLE_KEY"] = d["key"]
        except Exception as e:
            print(f"Warning parsing KAGGLE_JSON: {e}", flush=True)

    # Also support KAGGLE_API_TOKEN (newer Kaggle CLI bearer token)
    if env.get("KAGGLE_API_TOKEN") and not env.get("KAGGLE_KEY") and not kaggle_json.exists():
        # Newer kaggle CLI / kagglehub uses KAGGLE_API_TOKEN directly
        access_token_file = kaggle_dir / "access_token"
        access_token_file.write_text(env["KAGGLE_API_TOKEN"].strip())
        access_token_file.chmod(0o600)

    if env.get("KAGGLE_USERNAME") and env.get("KAGGLE_KEY") and not kaggle_json.exists():
        kaggle_json.write_text(json.dumps({
            "username": env["KAGGLE_USERNAME"].strip(),
            "key": env["KAGGLE_KEY"].strip(),
        }))
        kaggle_json.chmod(0o600)

    run(["kaggle", "--version"])


def fetch_top10_via_web_api():
    """Query Kaggle internal/public kernel listing sorted by scoreDescending with excludeNonAccessedDatasources=true."""
    # First obtain CSRF cookie from Kaggle competition code page
    cj = urllib.request.HTTPCookieProcessor()
    opener = urllib.request.build_opener(cj)
    opener.addheaders = [
        ("User-Agent", "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"),
        ("Accept", "application/json, text/plain, */*"),
    ]
    page_url = (
        f"https://www.kaggle.com/competitions/{COMP_SLUG}/code"
        f"?competitionId={COMP_ID}&sortBy=scoreDescending&excludeNonAccessedDatasources=true"
    )
    xsrf = None
    try:
        with opener.open(page_url, timeout=30) as resp:
            _ = resp.read(4096)
        for c in cj.cookiejar:
            if "XSRF" in c.name.upper():
                xsrf = c.value
                break
    except Exception as e:
        print(f"Cookie warmup note: {e}", flush=True)

    kernels = []
    if xsrf:
        payload = json.dumps({
            "kernelFilterCriteria": {
                "search": "",
                "listRequest": {
                    "competitionId": COMP_ID,
                    "sortBy": "SCORE_DESCENDING",
                    "pageSize": 30,
                    "page": 1,
                    "excludeNonAccessedDatasources": True,
                },
            },
            "detailFilterCriteria": {
                "deletedAccessBehavior": "RETURN_NOTHING",
                "unauthorizedAccessBehavior": "RETURN_NOTHING",
            },
        }).encode("utf-8")
        req = urllib.request.Request(
            "https://www.kaggle.com/api/i/kernels.KernelsService/ListKernels",
            data=payload,
            headers={
                "Content-Type": "application/json",
                "X-XSRF-TOKEN": xsrf,
                "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
            },
            method="POST",
        )
        try:
            with opener.open(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            raw_list = data.get("kernels") or []
            print(f"Internal ListKernels returned {len(raw_list)} items", flush=True)
            for k in raw_list:
                author = (k.get("author") or {}).get("userName") or ""
                slug = k.get("slug") or ""
                url = k.get("scriptUrl") or ""
                ref = url.strip("/").removeprefix("code/") if url else f"{author}/{slug}"
                kernels.append({
                    "ref": ref,
                    "title": k.get("title"),
                    "bestPublicScore": k.get("bestPublicScore"),
                    "scriptVersionId": k.get("currentVersionNumber") or k.get("PinningVersionId"),
                    "raw": k,
                })
        except Exception as e:
            print(f"Internal ListKernels failed: {e}", flush=True)

    # Also query Kaggle CLI `kaggle kernels list`
    cli_res = run([
        "kaggle", "kernels", "list",
        "--competition", COMP_SLUG,
        "--sort-by", "scoreDescending",
        "--page-size", "30",
        "-v",
    ])
    cli_csv_path = OUT_ROOT / "kaggle_cli_kernels_list.csv"
    if cli_res.returncode == 0 and cli_res.stdout:
        cli_csv_path.write_text(cli_res.stdout)

    return kernels


# Known fallback list from the exact Kaggle URL (verified via live page):
# https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/code?competitionId=161954&sortBy=scoreDescending&excludeNonAccessedDatasources=true
KNOWN_URL_TOP_KERNELS = [
    "kozykappa/vqcc-33-62344-where-the-frontier-is-tight",
    "dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction",
    "areebbb/qai-trim-the-loader-tune-the-circuit-33-62344",
    "alexchilton/33-62-lb-which-circuits-survive-private-salt",
    "ozertuu/google-quantum-ai-vqcc-33-62344-sota-apex",
    "mizeroluckygall/quantum-circuits-33-62344-one-norm-kink-refit",
    "jinusun/vqcc-lb-33-62344-slack-step-kink-audit",
    "goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62344",
    "prvsiyan/verifier-guided-quantum-circuit-optimization",
    "ghazarosbarseghyan91/vqcc-eda-errors-ablation-explainability-etc",
    "atakanaldemir/qcc-cost-surface-and-phase-checks",
    "mzishran/google-quantum-ai-chemistry-refit-frontier",
]


def download_competition_files():
    COMP_OUT.mkdir(parents=True, exist_ok=True)
    run(["kaggle", "competitions", "files", "-c", COMP_SLUG, "-v"])
    res = run(["kaggle", "competitions", "download", "-c", COMP_SLUG, "-p", str(COMP_OUT)], timeout=900)
    for z in COMP_OUT.glob("*.zip"):
        extract_dir = COMP_OUT / "extracted"
        extract_dir.mkdir(parents=True, exist_ok=True)
        run(["unzip", "-q", "-o", str(z), "-d", str(extract_dir)], timeout=600)
        z.unlink(missing_ok=True)

    # Also grab starter kit dataset
    starter_dir = COMP_OUT / "starter_kit"
    starter_dir.mkdir(parents=True, exist_ok=True)
    run(["kaggle", "datasets", "download", "-d", "sohier/verifiable-circuit-compilation-starter-kit",
         "-p", str(starter_dir), "--unzip"], timeout=600)

    # Also grab current leaderboard
    lb_dir = COMP_OUT / "leaderboard"
    lb_dir.mkdir(parents=True, exist_ok=True)
    run(["kaggle", "competitions", "leaderboard", "-c", COMP_SLUG, "-d", "-p", str(lb_dir)])
    for z in lb_dir.glob("*.zip"):
        run(["unzip", "-q", "-o", str(z), "-d", str(lb_dir)])


def download_kernel_all(idx: int, ref: str, info: dict):
    safe_name = f"{idx:02d}_" + ref.replace("/", "__")
    kdir = TOP10_OUT / safe_name
    src_dir = kdir / "source"
    out_dir = kdir / "output"
    src_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    (kdir / "listing_info.json").write_text(json.dumps(info, indent=2))

    # 1. Pull notebook source + kernel-metadata.json
    run(["kaggle", "kernels", "pull", ref, "-p", str(src_dir), "-m"], timeout=300)

    # 2. Download kernel outputs + execution logs (.log files are included by kernels output)
    run(["kaggle", "kernels", "output", ref, "-p", str(out_dir)], timeout=600)

    # 3. Also query status
    st = run(["kaggle", "kernels", "status", ref])
    (kdir / "status.txt").write_text((st.stdout or "") + "\n" + (st.stderr or ""))

    # Return referenced dataset_sources and kernel_sources from kernel-metadata.json
    meta_path = src_dir / "kernel-metadata.json"
    ds_sources, kr_sources = [], []
    if meta_path.exists():
        try:
            meta = json.loads(meta_path.read_text())
            ds_sources = meta.get("dataset_sources") or []
            kr_sources = meta.get("kernel_sources") or []
        except Exception as e:
            print(f"Error reading {meta_path}: {e}", flush=True)
    return ds_sources, kr_sources


def main():
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    setup_kaggle_auth()

    print("=== Step 1: Fetching Top 10 Score-Sorted Kernel List ===", flush=True)
    web_kernels = fetch_top10_via_web_api()
    if web_kernels:
        (OUT_ROOT / "web_kernels_raw.json").write_text(json.dumps(web_kernels, indent=2))
        selected = web_kernels[:10]
    else:
        print("Falling back to verified live URL top-10 kernel refs", flush=True)
        selected = [{"ref": r, "fallback": True} for r in KNOWN_URL_TOP_KERNELS[:10]]

    # Also ensure any additional top refs from KNOWN_URL_TOP_KERNELS up to 10 unique are present
    seen = {x["ref"] for x in selected}
    for r in KNOWN_URL_TOP_KERNELS:
        if len(selected) >= 10:
            break
        if r not in seen:
            selected.append({"ref": r, "fallback": True})
            seen.add(r)

    (OUT_ROOT / "top10_manifest.json").write_text(json.dumps(selected[:10], indent=2))
    print("Selected Top 10:", [x["ref"] for x in selected[:10]], flush=True)

    print("=== Step 2: Downloading Competition Data & Verifiers ===", flush=True)
    download_competition_files()

    print("=== Step 3: Downloading ALL 10 Top Submissions (Source, Metadata, Output, Logs) ===", flush=True)
    all_datasets = set()
    all_kernels = set()
    for idx, item in enumerate(selected[:10], start=1):
        ds, kr = download_kernel_all(idx, item["ref"], item)
        all_datasets.update(ds)
        all_kernels.update(kr)

    print("=== Step 4: Downloading Curated Frontier Input Datasets & Kernels (Disk-Safe) ===", flush=True)
    curated_datasets = [
        "aaronflouro/vqcc-33-62172-bundle",
        "prvsiyan/vqcc-frontier-components",
        "syed3000/vqcc-own-circuit-portfolio",
    ]
    curated_kernels = [
        "goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62344",
        "konradbhopenottaken/qcc-light-mu-selector-dqi",
        "manwithacat/the-real-150k-was-the-friends-we-made",
        "areebbb/qai-trim-the-loader-tune-the-circuit-33-62344",
        "atakanaldemir/qcc-cost-surface-and-phase-checks",
        "alexchilton/33-62-lb-which-circuits-survive-private-salt",
    ]

    ds_root = INPUTS_OUT / "datasets"
    kr_root = INPUTS_OUT / "kernels"
    ds_root.mkdir(parents=True, exist_ok=True)
    kr_root.mkdir(parents=True, exist_ok=True)

    for ds in curated_datasets:
        free_gb = shutil.disk_usage(".").free / (1024**3)
        print(f"Free disk space before dataset {ds}: {free_gb:.2f} GB", flush=True)
        if free_gb < 6.0:
            print(f"Skipping dataset {ds} due to low disk space ({free_gb:.2f} GB)", flush=True)
            continue
        target = ds_root / ds.replace("/", "__")
        target.mkdir(parents=True, exist_ok=True)
        run(["kaggle", "datasets", "download", "-d", ds, "-p", str(target), "--unzip"], timeout=300)

    for kr in curated_kernels:
        free_gb = shutil.disk_usage(".").free / (1024**3)
        if free_gb < 4.0:
            break
        target = kr_root / kr.replace("/", "__")
        (target / "source").mkdir(parents=True, exist_ok=True)
        (target / "output").mkdir(parents=True, exist_ok=True)
        run(["kaggle", "kernels", "pull", kr, "-p", str(target / "source"), "-m"], timeout=180)
        run(["kaggle", "kernels", "output", kr, "-p", str(target / "output")], timeout=300)

    # Write full file inventory summary
    inventory = []
    for p in sorted(OUT_ROOT.rglob("*")):
        if p.is_file():
            inventory.append({"path": str(p.relative_to(OUT_ROOT)), "size": p.stat().st_size})
    (OUT_ROOT / "inventory.json").write_text(json.dumps(inventory, indent=2))
    print(f"Done! Total files collected: {len(inventory)}", flush=True)


if __name__ == "__main__":
    main()
