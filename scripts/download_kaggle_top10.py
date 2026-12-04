#!/usr/bin/env python3
"""Download top 10 public kernels (code, metadata, outputs, logs, datasources) for
google-verifiable-quantum-circuit-compilation from Kaggle.
"""
import json
import os
import re
import subprocess
import sys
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


def run_cmd(cmd, cwd=None):
    print(f"+ {' '.join(cmd)}", flush=True)
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if proc.stdout:
        print(proc.stdout[:2000], flush=True)
    if proc.stderr:
        print(proc.stderr[:2000], file=sys.stderr, flush=True)
    return proc


def has_kaggle_auth():
    return (
        (os.environ.get("KAGGLE_USERNAME") and os.environ.get("KAGGLE_KEY"))
        or os.environ.get("KAGGLE_API_TOKEN")
        or Path("~/.kaggle/kaggle.json").expanduser().exists()
    )


def fetch_top10_refs():
    # Try Kaggle v1 API first (if auth available or even unauth)
    session = requests.Session()
    session.headers.update({"User-Agent": "Mozilla/5.0"})
    refs = []
    try:
        # Try Kaggle internal web RPC or kernels list API
        url = (
            f"https://www.kaggle.com/api/v1/kernels/list"
            f"?competition={COMPETITION}&sortBy=scoreDescending&pageSize=20"
        )
        r = session.get(url, timeout=30)
        print(f"API kernels/list status: {r.status_code}", flush=True)
        if r.status_code == 200:
            data = r.json()
            for item in data:
                ref = item.get("ref")
                if ref:
                    refs.append(ref)
            if len(refs) >= 10:
                return refs[:10]
    except Exception as e:
        print(f"API kernels/list error: {e}", flush=True)

    # Fallback: parse HTML page
    try:
        page_url = (
            f"https://www.kaggle.com/competitions/{COMPETITION}/code"
            f"?competitionId={COMPETITION_ID}&sortBy=scoreDescending&excludeNonAccessedDatasources=true"
        )
        r = session.get(page_url, timeout=30)
        print(f"HTML code page status: {r.status_code}, len={len(r.text)}", flush=True)
        # Look for /code/<user>/<slug> links
        matches = re.findall(r'"url":"/code/([a-zA-Z0-9_-]+/[a-zA-Z0-9_-]+)"', r.text)
        if not matches:
            matches = re.findall(r'https://www\.kaggle\.com/code/([a-zA-Z0-9_-]+/[a-zA-Z0-9_-]+)', r.text)
        seen = set()
        for m in matches:
            if m.endswith("/comments"):
                continue
            if m not in seen:
                seen.add(m)
                refs.append(m)
        if len(refs) >= 10:
            return refs[:10]
    except Exception as e:
        print(f"HTML parse error: {e}", flush=True)

    print("Using fallback top-10 list from competition code page.", flush=True)
    return FALLBACK_TOP10[:10]


def download_kernel_via_http(ref, kdir):
    """Attempt public HTTP download of kernel source, metadata, and output files via Kaggle public API/web."""
    user, slug = ref.split("/", 1)
    session = requests.Session()
    session.headers.update({"User-Agent": "Mozilla/5.0"})

    # 1. Try /api/v1/kernels/pull (often works publicly for public kernels!)
    pull_url = f"https://www.kaggle.com/api/v1/kernels/pull?userName={user}&kernelSlug={slug}"
    r = session.get(pull_url, timeout=60)
    print(f"HTTP pull {ref}: {r.status_code}", flush=True)
    if r.status_code == 200:
        try:
            data = r.json()
            (kdir / "pull_response.json").write_text(json.dumps(data, indent=2))
            meta = data.get("metadata", {})
            (kdir / "kernel-metadata.json").write_text(json.dumps(meta, indent=2))
            blob = data.get("blob", {})
            source = blob.get("source")
            if source is not None:
                lang = meta.get("language", "python")
                ktype = meta.get("kernelType", "notebook")
                ext = ".ipynb" if ktype == "notebook" else ".py"
                (kdir / f"{slug}{ext}").write_text(source)
                print(f"  Saved {slug}{ext} ({len(source)} bytes)", flush=True)
        except Exception as e:
            print(f"  Failed parsing pull JSON: {e}", flush=True)

    # 2. Fetch kernel webpage to extract Kaggle.State / scriptVersionId / output files / log URLs
    page_url = f"https://www.kaggle.com/code/{ref}"
    rp = session.get(page_url, timeout=60)
    print(f"HTTP page {ref}: {rp.status_code}, len={len(rp.text)}", flush=True)
    if rp.status_code == 200:
        (kdir / "kernel_page.html").write_text(rp.text[:500000])
        # Extract Kaggle.State.push({...})
        m = re.search(r"Kaggle\.State\.push\((\{.*?\})\);\s*</script>", rp.text, re.DOTALL)
        if m:
            try:
                state = json.loads(m.group(1))
                (kdir / "kaggle_state.json").write_text(json.dumps(state, indent=2))
                kinfo = state.get("kernel", {})
                svid = (
                    kinfo.get("currentVersionNumber")
                    or state.get("kernelRun", {}).get("scriptVersionId")
                    or kinfo.get("bestPublicScoreVersionId")
                )
                print(f"  Parsed Kaggle.State, keys={list(state.keys())[:10]}", flush=True)
            except Exception as e:
                print(f"  State JSON parse err: {e}", flush=True)

    # 3. Try /api/v1/kernels/output?userName=...&kernelSlug=...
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
                    dest = out_dir / fname
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    rf = session.get(furl, timeout=120, stream=True)
                    if rf.status_code == 200:
                        with open(dest, "wb") as fp:
                            for chunk in rf.iter_content(chunk_size=1024 * 1024):
                                fp.write(chunk)
                        print(f"  Downloaded output file {fname} ({dest.stat().st_size} bytes)", flush=True)
        except Exception as e:
            print(f"  Failed parsing output JSON: {e}", flush=True)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    auth = has_kaggle_auth()
    print(f"Kaggle auth available: {auth}", flush=True)

    refs = fetch_top10_refs()
    print("Top 10 kernels:", json.dumps(refs, indent=2), flush=True)
    (OUT_DIR / "top10_refs.json").write_text(json.dumps(refs, indent=2))

    all_datasets = {"sohier/verifiable-circuit-compilation-starter-kit"}
    all_kernels = {"metric/google-quantum-ai-metric"}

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

        # Also try HTTP method to capture logs/state/anything missed
        download_kernel_via_http(ref, kdir)

        meta_path = kdir / "kernel-metadata.json"
        if meta_path.exists():
            try:
                meta = json.loads(meta_path.read_text())
                for ds in meta.get("dataset_sources", []) or meta.get("datasetSources", []) or []:
                    all_datasets.add(ds)
                for ks in meta.get("kernel_sources", []) or meta.get("kernelSources", []) or []:
                    all_kernels.add(ks)
            except Exception as e:
                print(f"Metadata parse err for {ref}: {e}")

    print(f"\nReferenced datasets: {sorted(all_datasets)}", flush=True)
    print(f"Referenced kernels: {sorted(all_kernels)}", flush=True)
    (OUT_DIR / "referenced_sources.json").write_text(
        json.dumps({"datasets": sorted(all_datasets), "kernels": sorted(all_kernels)}, indent=2)
    )

    if auth:
        comp_dir = OUT_DIR / "competition_data"
        comp_dir.mkdir(parents=True, exist_ok=True)
        run_cmd(["kaggle", "competitions", "download", "-c", COMPETITION, "-p", str(comp_dir)])

        for ds in sorted(all_datasets):
            ds_dir = OUT_DIR / "datasets" / ds.replace("/", "__")
            ds_dir.mkdir(parents=True, exist_ok=True)
            run_cmd(["kaggle", "datasets", "download", "-d", ds, "-p", str(ds_dir), "--unzip"])

        for ks in sorted(all_kernels):
            ks_dir = OUT_DIR / "referenced_kernels" / ks.replace("/", "__")
            ks_dir.mkdir(parents=True, exist_ok=True)
            run_cmd(["kaggle", "kernels", "pull", "-p", str(ks_dir), "-m", ks])
            (ks_dir / "output").mkdir(parents=True, exist_ok=True)
            run_cmd(["kaggle", "kernels", "output", "-p", str(ks_dir / "output"), ks])


if __name__ == "__main__":
    main()
