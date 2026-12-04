#!/usr/bin/env python3
"""Download top 10 public kernels (code, metadata, outputs, logs, datasources),
metric kernel, and public datasets for google-verifiable-quantum-circuit-compilation.
"""
import json
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path
import requests

COMPETITION = "google-verifiable-quantum-circuit-compilation"
COMPETITION_ID = 161954
OUT_DIR = Path("kaggle_downloads")

FALLBACK_TOP10 = [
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
]

PRIORITY_KERNELS = [
    "metric/google-quantum-ai-metric",
    "syed3000/vqcc-own-circuit-portfolio-notebook",
    "aaronflouro/pushing-the-limits-bundle-apache-2-0",
    "konradbhopenottaken/qcc-best-per-task-merge-lb-33-31051",
    "atakanaldemir/qcc-cost-surface-and-phase-checks",
    "manwithacat/vqcc-hedge-wizardry-notebook",
    "maoxin123/qcc-33-328-36-qubit-invsqrt-at-60-566",
    "maoxin123/qcc-33-314-37-qubit-invsqrt-at-60-639",
    "maoxin123/qcc-v27-a-44-qubit-invsqrt-on-the-28-09-frontier",
    "boristown/vqcc-33-102-lb-dag-splicing-visual-guide",
    "tonylica/quantum-ai-32-85306-ready",
    "b05204047elias/vqcc-33-40-sota-deferred-phase-repair",
    "marculera/df-thc-10x-compact-groups-from-the-hamiltonian",
    "rithvikredrouthu/shut-up-and-calculate-vqcc-32-86114",
]

PRIORITY_DATASETS = [
    "sohier/verifiable-circuit-compilation-starter-kit",
    "ozertuu/quantum-sim-linalg-cache",
    "aaronflouro/vqcc-33-62172-bundle",
    "konradbhopenottaken/qcc-light-mu-selector-dqi",
    "syed3000/vqcc-own-circuit-portfolio",
    "prvsiyan/vqcc-verified-best-of-circuits-1106a",
    "tonylica/quantum-ai-32-85306-task-generators",
    "rupam2020/qcc-no-bodies-milestone",
    "rithvikredrouthu/qcc-milestone-set",
]


def run_cmd(cmd, cwd=None):
    print(f"+ {' '.join(cmd)}", flush=True)
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if proc.stdout:
        print(proc.stdout[:2000], flush=True)
    if proc.stderr:
        print(proc.stderr[:2000], file=sys.stderr, flush=True)
    return proc


def auth_status():
    return {
        "has_username": bool(os.environ.get("KAGGLE_USERNAME")),
        "has_key": bool(os.environ.get("KAGGLE_KEY")),
        "has_api_token": bool(os.environ.get("KAGGLE_API_TOKEN")),
        "has_kaggle_json": Path("~/.kaggle/kaggle.json").expanduser().exists(),
    }


def fetch_top10_refs():
    session = requests.Session()
    session.headers.update({"User-Agent": "Mozilla/5.0"})
    refs = []
    try:
        url = (
            f"https://www.kaggle.com/api/v1/kernels/list"
            f"?competition={COMPETITION}&sortBy=scoreDescending&pageSize=20"
        )
        r = session.get(url, timeout=30)
        print(f"API kernels/list status: {r.status_code}", flush=True)
        if r.status_code == 200:
            for item in r.json():
                ref = item.get("ref")
                if ref:
                    refs.append(ref)
            if len(refs) >= 10:
                return refs[:10]
    except Exception as e:
        print(f"API kernels/list error: {e}", flush=True)

    return FALLBACK_TOP10[:10]


def download_kernel_via_http(ref, kdir, download_outputs=True):
    user, slug = ref.split("/", 1)
    session = requests.Session()
    session.headers.update({"User-Agent": "Mozilla/5.0"})

    pull_url = f"https://www.kaggle.com/api/v1/kernels/pull?userName={user}&kernelSlug={slug}"
    r = session.get(pull_url, timeout=60)
    print(f"HTTP pull {ref}: {r.status_code}", flush=True)
    if r.status_code == 200:
        try:
            data = r.json()
            meta = data.get("metadata", {})
            (kdir / "kernel-metadata.json").write_text(json.dumps(meta, indent=2))
            blob = data.get("blob", {})
            source = blob.get("source")
            if source is not None:
                ktype = meta.get("kernelType", "notebook")
                ext = ".ipynb" if ktype == "notebook" else ".py"
                (kdir / f"{slug}{ext}").write_text(source)
                print(f"  Saved {slug}{ext} ({len(source)} bytes)", flush=True)
        except Exception as e:
            print(f"  Failed parsing pull JSON: {e}", flush=True)

    if not download_outputs:
        return

    out_url = f"https://www.kaggle.com/api/v1/kernels/output?userName={user}&kernelSlug={slug}"
    ro = session.get(out_url, timeout=60)
    print(f"HTTP output {ref}: {ro.status_code}", flush=True)
    if ro.status_code == 200:
        try:
            odata = ro.json()
            (kdir / "output_manifest.json").write_text(json.dumps(odata, indent=2))
            out_dir = kdir / "output"
            out_dir.mkdir(parents=True, exist_ok=True)
            if odata.get("log"):
                (out_dir / "kernel.log").write_text(odata["log"])
            for f in odata.get("files", []):
                fname = f.get("fileName") or f.get("name")
                furl = f.get("url")
                if fname and furl:
                    # Skip huge 1GB dqi.kmb duplicates unless needed
                    dest = out_dir / fname
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    rf = session.get(furl, timeout=180, stream=True)
                    if rf.status_code == 200:
                        with open(dest, "wb") as fp:
                            for chunk in rf.iter_content(chunk_size=1024 * 1024):
                                fp.write(chunk)
                        print(f"  Downloaded output file {fname} ({dest.stat().st_size} bytes)", flush=True)
        except Exception as e:
            print(f"  Failed parsing output JSON: {e}", flush=True)


def try_http_dataset(ds, ds_dir):
    owner, slug = ds.split("/", 1)
    url = f"https://www.kaggle.com/api/v1/datasets/download/{owner}/{slug}"
    session = requests.Session()
    session.headers.update({"User-Agent": "Mozilla/5.0"})
    r = session.get(url, timeout=120, stream=True, allow_redirects=True)
    print(f"HTTP dataset {ds}: {r.status_code}", flush=True)
    if r.status_code == 200:
        zpath = ds_dir / f"{slug}.zip"
        with open(zpath, "wb") as fp:
            for chunk in r.iter_content(chunk_size=1024 * 1024):
                fp.write(chunk)
        print(f"  Saved {zpath} ({zpath.stat().st_size} bytes)", flush=True)
        try:
            with zipfile.ZipFile(zpath, "r") as zf:
                zf.extractall(ds_dir / "extracted")
            zpath.unlink()
        except Exception as e:
            print(f"  Dataset unzip error: {e}", flush=True)
        return True
    return False


def try_http_competition_probe(comp_dir):
    session = requests.Session()
    session.headers.update({"User-Agent": "Mozilla/5.0"})
    url = f"https://www.kaggle.com/api/v1/competitions/data/list/{COMPETITION}"
    r = session.get(url, timeout=30)
    print(f"HTTP competition data list: {r.status_code} {r.text[:300]}", flush=True)
    (comp_dir / "probe_data_list.txt").write_text(f"{r.status_code}\n{r.text[:2000]}\n")


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    astat = auth_status()
    print("Kaggle auth status:", json.dumps(astat), flush=True)
    (OUT_DIR / "kaggle_auth_status.json").write_text(json.dumps(astat, indent=2))
    auth = (astat["has_username"] and astat["has_key"]) or astat["has_api_token"] or astat["has_kaggle_json"]

    refs = fetch_top10_refs()
    print("Top 10 kernels:", json.dumps(refs, indent=2), flush=True)
    (OUT_DIR / "top10_refs.json").write_text(json.dumps(refs, indent=2))

    all_datasets = set(PRIORITY_DATASETS)
    all_kernels = set(PRIORITY_KERNELS)

    for idx, ref in enumerate(refs, 1):
        safe_name = f"{idx:02d}_" + ref.replace("/", "__")
        kdir = OUT_DIR / "kernels" / safe_name
        kdir.mkdir(parents=True, exist_ok=True)
        print(f"\n=== [{idx}/10] {ref} ===", flush=True)

        if auth:
            run_cmd(["kaggle", "kernels", "pull", "-p", str(kdir), "-m", ref])
            out_dir = kdir / "output"
            out_dir.mkdir(parents=True, exist_ok=True)
            run_cmd(["kaggle", "kernels", "output", "-p", str(out_dir), ref])

        download_kernel_via_http(ref, kdir, download_outputs=True)

        meta_path = kdir / "kernel-metadata.json"
        if meta_path.exists():
            try:
                meta = json.loads(meta_path.read_text())
                for key in ("dataset_sources", "datasetSources", "datasetDataSources"):
                    for ds in meta.get(key) or []:
                        all_datasets.add(ds)
                for key in ("kernel_sources", "kernelSources", "kernelDataSources"):
                    for ks in meta.get(key) or []:
                        all_kernels.add(ks)
            except Exception as e:
                print(f"Metadata parse err for {ref}: {e}")

    (OUT_DIR / "referenced_sources.json").write_text(
        json.dumps({"datasets": sorted(all_datasets), "kernels": sorted(all_kernels)}, indent=2)
    )

    # Download priority/referenced kernels (source/metadata only for non-top10, plus output for metric)
    for ks in sorted(all_kernels):
        if ks in refs:
            continue
        ks_dir = OUT_DIR / "referenced_kernels" / ks.replace("/", "__")
        ks_dir.mkdir(parents=True, exist_ok=True)
        is_metric = ks.startswith("metric/")
        download_kernel_via_http(ks, ks_dir, download_outputs=is_metric)

    # Probe competition data & priority datasets
    comp_dir = OUT_DIR / "competition_data"
    comp_dir.mkdir(parents=True, exist_ok=True)
    if auth:
        run_cmd(["kaggle", "competitions", "download", "-c", COMPETITION, "-p", str(comp_dir)])
    try_http_competition_probe(comp_dir)

    for ds in sorted(PRIORITY_DATASETS):
        ds_dir = OUT_DIR / "datasets" / ds.replace("/", "__")
        ds_dir.mkdir(parents=True, exist_ok=True)
        if auth:
            run_cmd(["kaggle", "datasets", "download", "-d", ds, "-p", str(ds_dir), "--unzip"])
        else:
            try_http_dataset(ds, ds_dir)


if __name__ == "__main__":
    main()
