#!/usr/bin/env python3
"""
Surgical, disk-safe Step 2 downloader for VQCC:
1. Pulls upstream compiler/generator Kaggle notebooks (.ipynb + .log + metadata) by slug & author search.
2. Uses list_tree_dataset_files BEFORE downloading any dataset file so multi-GB datasets never fill disk.
3. Extracts exact 33.62344 frontier components:
   - invsqrt.kmb (19ac00a3, 300 KB) + dfthcsos/angle_k_0..14.kmb + Aaron's submission.npz from aaronflouro/vqcc-33-62172-bundle
   - goodpjw2008's 27ee56ef submission.npz from ozertuu/quantum-sim-linalg-cache (or reconstructs from Rank 08)
   - dqi_3fb3bafb.kmb.xz (45 MB) split into 23 MB chunks (<25 MB/file for clean git sync)
   - Latest syed3000/vqcc-own-circuit-portfolio source code & upstream dataset manifests.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import traceback
import zipfile
from functools import partial
from pathlib import Path

TEMP_KAGGLE_CACHE = Path("/tmp/kh_cache_step2")
TEMP_KAGGLE_CACHE.mkdir(parents=True, exist_ok=True)
os.environ["KAGGLEHUB_CACHE"] = str(TEMP_KAGGLE_CACHE)

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))
from kaggle_auth_helper import setup_kaggle_credentials

COMP_ID = "google-verifiable-quantum-circuit-compilation"
OUT_UPSTREAM_NB = REPO_ROOT / "downloads" / "upstream_compilers"
OUT_FRONTIER = REPO_ROOT / "downloads" / "frontier_33_62344"
OUT_DS_META = REPO_ROOT / "downloads" / "datasets_code_and_meta"


def clean_temp_cache():
    shutil.rmtree(TEMP_KAGGLE_CACHE, ignore_errors=True)
    TEMP_KAGGLE_CACHE.mkdir(parents=True, exist_ok=True)


def free_disk_bytes(path: Path = Path("/")) -> int:
    return shutil.disk_usage(str(path)).free


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def git_checkpoint_push(commit_msg: str):
    branch = os.environ.get("GITHUB_REF_NAME", "").strip()
    if not branch:
        return
    try:
        subprocess.run(["git", "config", "user.name", "github-actions[bot]"], cwd=str(REPO_ROOT), check=False)
        subprocess.run(
            ["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"],
            cwd=str(REPO_ROOT),
            check=False,
        )
        subprocess.run(["git", "add", "-A"], cwd=str(REPO_ROOT), check=False)
        diff_rc = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=str(REPO_ROOT)).returncode
        if diff_rc != 0:
            subprocess.run(["git", "commit", "-m", f"{commit_msg} [skip ci]"], cwd=str(REPO_ROOT), check=False)
            subprocess.run(["git", "pull", "--rebase", "origin", branch], cwd=str(REPO_ROOT), check=False)
            rc = subprocess.run(["git", "push", "origin", f"HEAD:{branch}"], cwd=str(REPO_ROOT)).returncode
            print(f"[git-checkpoint] pushed '{commit_msg}' rc={rc}", flush=True)
    except Exception as e:
        print(f"[git-checkpoint] warning: {e}", flush=True)


def list_dataset_tree(ds_ref: str):
    """List all files and sizes in a Kaggle dataset without downloading any archive."""
    from kagglehub.clients import build_kaggle_client
    from kagglehub.handle import parse_dataset_handle
    from kagglehub.http_resolver import _get_current_version
    from kagglesdk.datasets.types.dataset_api_service import ApiListTreeDatasetFilesRequest

    h = parse_dataset_handle(ds_ref)
    files_out = []
    with build_kaggle_client() as api_client:
        if not h.is_versioned():
            ver = _get_current_version(api_client, h)
            h = h.with_version(ver)
        pending = [""]
        seen_dirs = {""}
        while pending:
            d = pending.pop()
            page_token = ""
            while True:
                req = ApiListTreeDatasetFilesRequest()
                req.owner_slug = h.owner
                req.dataset_slug = h.dataset
                req.dataset_version_number = h.version
                req.path = d
                req.page_size = 200
                if page_token:
                    req.page_token = page_token
                resp = api_client.datasets.dataset_api_client.list_tree_dataset_files(req)
                for f in resp.files or []:
                    rel = getattr(f, "relative_url", None) or getattr(f, "name", "")
                    sz = getattr(f, "total_bytes", None)
                    if sz is None:
                        sz = getattr(f, "size", 0)
                    files_out.append({"path": rel, "size": int(sz or 0)})
                for ch in resp.directories or []:
                    cpath = getattr(ch, "relative_url", None) or getattr(ch, "name", "")
                    if cpath and cpath not in seen_dirs:
                        seen_dirs.add(cpath)
                        pending.append(cpath)
                page_token = getattr(resp, "next_page_token", "") or ""
                if not page_token:
                    break
    return h.version, sorted(files_out, key=lambda x: x["path"])


def download_single_dataset_file(ds_ref: str, rel_path: str) -> Path:
    import kagglehub
    p = kagglehub.dataset_download(ds_ref, path=rel_path)
    return Path(p)


def pull_kernel_lightweight(api, ref: str, dest: Path):
    """Pull only .ipynb, metadata, and .log (never multi-GB .kmb outputs)."""
    dest.mkdir(parents=True, exist_ok=True)
    info = {"ref": ref}
    try:
        api.kernels_pull(ref, path=str(dest), metadata=True)
        info["pulled_code"] = True
    except Exception as e:
        info["pull_error"] = str(e)
    # Also try small log files via notebook_output_download ONLY if total output is small?
    # Better: api.kernels_output pulls small log files, Wait: kernels_output downloads ALL output files!
    # Instead, check output file list via kagglesdk first!
    try:
        from kagglehub.clients import build_kaggle_client
        from kagglesdk.kernels.types.kernels_api_service import ApiListKernelSessionOutputRequest
        owner, slug = ref.split("/", 1)
        with build_kaggle_client() as kc:
            req = ApiListKernelSessionOutputRequest()
            req.user_name = owner
            req.kernel_slug = slug
            resp = kc.kernels.kernels_api_client.list_kernel_session_output(req)
            info["log_url_present"] = bool(getattr(resp, "log", None))
            log_text = getattr(resp, "log", None)
            if log_text:
                (dest / "session_log.json").write_text(
                    log_text if isinstance(log_text, str) else json.dumps(log_text, default=str)
                )
            out_files = []
            for f in (getattr(resp, "files", None) or []):
                fname = getattr(f, "file_name", "") or getattr(f, "url", "")
                furl = getattr(f, "url", "")
                out_files.append({"file_name": fname})
                # Download small json/txt/log/py/md files directly if URL is signed
                low = fname.lower()
                if furl and low.endswith((".log", ".json", ".txt", ".md", ".py", ".csv")) and not low.endswith(".kmb"):
                    import requests
                    r = requests.get(furl, timeout=30)
                    if r.ok and len(r.content) < 5 * 1024 * 1024:
                        safe_p = dest / "outputs" / fname
                        safe_p.parent.mkdir(parents=True, exist_ok=True)
                        safe_p.write_bytes(r.content)
            info["output_files"] = out_files
    except Exception as e:
        info["session_output_note"] = str(e)
    (dest / "info.json").write_text(json.dumps(info, indent=2, default=str))
    return info


def main():
    setup_kaggle_credentials()
    from kaggle.api.kaggle_api_extended import KaggleApi

    api = KaggleApi()
    api.authenticate()

    OUT_UPSTREAM_NB.mkdir(parents=True, exist_ok=True)
    OUT_FRONTIER.mkdir(parents=True, exist_ok=True)
    OUT_DS_META.mkdir(parents=True, exist_ok=True)

    print(f"[Step 2A] Free disk at start: {free_disk_bytes() / 1e9:.2f} GB", flush=True)

    # 1. Discover & pull key compiler/generator notebooks
    explicit_kernels = [
        "aaronflouro/pushing-the-limits-bundle-apache-2-0",
        "b05204047elias/vqcc-33-40-sota-deferred-phase-repair",
        "b05204047elias/when-fewer-qubits-cost-less",
        "manwithacat/vqcc-invsqrt-the-square-root-stage-opened-up",
        "manwithacat/vqcc-hedge-wizardry-notebook",
        "konradbhopenottaken/qcc-best-per-task-merge-lb-33-31051",
        "goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-62285",
        "atakanaldemir/qcc-cost-surface-and-phase-checks",
        "syed3000/vqcc-own-circuit-portfolio",
        "varianceofx/vqcc-three-t-phase-compiler",
        "evgendvorkin/google-quantum-ai-deep-eda-with-analogies",
        "alexchilton/24-94-lb-verified-three-task-portfolio",
        "kozykappa/vqcc-shorter-loaders-verified-post-processing",
    ]
    # Also search competition kernels by key authors / terms
    search_terms = [
        "maoxin123",
        "36-qubit",
        "35-qubit",
        "invsqrt",
        "tonylica",
        "rithvik",
        "ruijie",
        "aaronflouro",
        "goodpjw2008",
        "loader",
        "hankel",
        "dqi",
    ]
    discovered_refs = set(explicit_kernels)
    search_catalog = []
    for term in search_terms:
        try:
            ks = api.kernels_list(competition=COMP_ID, search=term, page_size=25)
            for k in ks:
                ref = getattr(k, "ref", "")
                title = getattr(k, "title", "")
                author = ref.split("/")[0] if "/" in ref else ""
                search_catalog.append({"term": term, "ref": ref, "title": title})
                if author in {
                    "maoxin123",
                    "tonylica",
                    "rithvikredrouthu",
                    "ruijiezhao666",
                    "aaronflouro",
                    "goodpjw2008",
                    "b05204047elias",
                    "manwithacat",
                    "konradbhopenottaken",
                    "syed3000",
                    "atakanaldemir",
                    "evgendvorkin",
                    "varianceofx",
                    "somejoint",
                    "logiclab",
                }:
                    discovered_refs.add(ref)
        except Exception as e:
            print(f"Search '{term}' warning: {e}", flush=True)

    # Also list newest top-50 competition kernels by dateRun & scoreDescending just in case new kernels appeared!
    for sort_by in ["scoreDescending", "dateRun", "voteCount"]:
        try:
            ks = api.kernels_list(competition=COMP_ID, sort_by=sort_by, page_size=40)
            for k in ks:
                ref = getattr(k, "ref", "")
                title = getattr(k, "title", "")
                search_catalog.append({"sort_by": sort_by, "ref": ref, "title": title})
                author = ref.split("/")[0] if "/" in ref else ""
                if author in {
                    "maoxin123",
                    "tonylica",
                    "rithvikredrouthu",
                    "ruijiezhao666",
                    "aaronflouro",
                    "goodpjw2008",
                    "b05204047elias",
                    "manwithacat",
                    "konradbhopenottaken",
                    "syed3000",
                }:
                    discovered_refs.add(ref)
        except Exception as e:
            print(f"Sort '{sort_by}' warning: {e}", flush=True)

    (OUT_UPSTREAM_NB / "search_catalog.json").write_text(json.dumps(search_catalog, indent=2))
    print(f"[Step 2A] Pulling {len(discovered_refs)} upstream compiler notebooks (code + logs only)...", flush=True)

    for ref in sorted(discovered_refs):
        slug_dir = OUT_UPSTREAM_NB / ref.replace("/", "__")
        print(f"  -> pulling kernel {ref}", flush=True)
        pull_kernel_lightweight(api, ref, slug_dir)

    git_checkpoint_push("chore(ci): sync upstream compiler notebooks and search catalog")

    # 2. Inspect dataset trees safely (0 disk used!) and pull source code + frontier 33.62344 components
    target_datasets = [
        "syed3000/vqcc-own-circuit-portfolio",
        "aaronflouro/vqcc-33-62172-bundle",
        "konradbhopenottaken/qcc-light-mu-selector-dqi",
        "ozertuu/quantum-sim-linalg-cache",
        "prvsiyan/vqcc-frontier-components",
        "alexchilton/qcc-schur-dqi-rebuild",
        "evgendvorkin/proba-2",
    ]
    ds_trees = {}
    for ds_ref in target_datasets:
        try:
            ver, tree = list_dataset_tree(ds_ref)
            total_sz = sum(x["size"] for x in tree)
            ds_trees[ds_ref] = {"version": ver, "total_bytes": total_sz, "num_files": len(tree), "files": tree}
            print(f"[Dataset tree] {ds_ref} v{ver}: {len(tree)} files, {total_sz / 1e6:.2f} MB", flush=True)
        except Exception as e:
            ds_trees[ds_ref] = {"error": str(e)}
            print(f"[Dataset tree] {ds_ref} error: {e}", flush=True)

    (OUT_DS_META / "dataset_trees.json").write_text(json.dumps(ds_trees, indent=2))

    # 2A. Download ALL files <= 15 MB from syed3000/vqcc-own-circuit-portfolio (latest generator source!)
    if "files" in ds_trees.get("syed3000/vqcc-own-circuit-portfolio", {}):
        syed_dest = OUT_DS_META / "syed3000__vqcc-own-circuit-portfolio"
        syed_dest.mkdir(parents=True, exist_ok=True)
        for f in ds_trees["syed3000/vqcc-own-circuit-portfolio"]["files"]:
            rel = f["path"]
            sz = f["size"]
            low = rel.lower()
            # Skip huge compiled .kmb binaries (>5 MB), keep all source code / zip / tar / py / md / npz <= 20 MB
            if sz <= 20 * 1024 * 1024 and not (low.endswith((".kmb", ".kmx")) and sz > 2 * 1024 * 1024):
                try:
                    p = download_single_dataset_file("syed3000/vqcc-own-circuit-portfolio", rel)
                    dst = syed_dest / rel
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(p, dst)
                    clean_temp_cache()
                except Exception as e:
                    print(f"  syed file {rel} err: {e}", flush=True)

    # 2B. Extract invsqrt.kmb (19ac00a3) + dfthcsos/* from aaronflouro/vqcc-33-62172-bundle
    if "files" in ds_trees.get("aaronflouro/vqcc-33-62172-bundle", {}):
        aaron_meta_dest = OUT_DS_META / "aaronflouro__vqcc-33-62172-bundle"
        aaron_meta_dest.mkdir(parents=True, exist_ok=True)
        for f in ds_trees["aaronflouro/vqcc-33-62172-bundle"]["files"]:
            rel = f["path"]
            sz = f["size"]
            print(f"  aaron bundle file: {rel} ({sz} B)", flush=True)
            if sz <= 90 * 1024 * 1024:
                try:
                    p = download_single_dataset_file("aaronflouro/vqcc-33-62172-bundle", rel)
                    if sz <= 5 * 1024 * 1024 and not rel.endswith((".bin", ".zip", ".kmb")):
                        dst = aaron_meta_dest / rel
                        dst.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(p, dst)
                    # Check if it's the 78MB zip archive (submission_zip.bin or .zip)
                    if zipfile.is_zipfile(p):
                        with zipfile.ZipFile(p, "r") as zf:
                            for member in zf.namelist():
                                if member == "invsqrt.kmb" or member.startswith("dfthcsos/"):
                                    data = zf.read(member)
                                    out_p = OUT_FRONTIER / (
                                        "aaron_submission.npz" if member == "dfthcsos/submission.npz" else member
                                    )
                                    out_p.parent.mkdir(parents=True, exist_ok=True)
                                    out_p.write_bytes(data)
                                    print(f"    extracted {out_p.relative_to(REPO_ROOT)} ({len(data)} B, sha={sha256_bytes(data)[:8]})", flush=True)
                    clean_temp_cache()
                except Exception as e:
                    print(f"  aaron file {rel} err: {e}", flush=True)
                    clean_temp_cache()

    # 2C. Reconstruct goodpjw2008's exact 33.62344 submission.npz (v4 27ee56ef AND v6 zero-kick)
    # First check ozertuu/quantum-sim-linalg-cache for small files or submission.zip
    if "files" in ds_trees.get("ozertuu/quantum-sim-linalg-cache", {}):
        for f in ds_trees["ozertuu/quantum-sim-linalg-cache"]["files"]:
            rel, sz = f["path"], f["size"]
            print(f"  ozertuu file: {rel} ({sz} B)", flush=True)
            if rel.endswith(".npz") and sz <= 10 * 1024 * 1024:
                try:
                    p = download_single_dataset_file("ozertuu/quantum-sim-linalg-cache", rel)
                    data = p.read_bytes()
                    h8 = sha256_bytes(data)[:8]
                    (OUT_FRONTIER / f"ozertuu_{h8}_{Path(rel).name}").write_bytes(data)
                    clean_temp_cache()
                except Exception as e:
                    print(f"  ozertuu {rel} err: {e}", flush=True)
                    clean_temp_cache()
            elif sz <= 165 * 1024 * 1024 and (rel.endswith(".zip") or "submission" in rel.lower()):
                try:
                    p = download_single_dataset_file("ozertuu/quantum-sim-linalg-cache", rel)
                    if zipfile.is_zipfile(p):
                        with zipfile.ZipFile(p, "r") as zf:
                            if "dfthcsos/submission.npz" in zf.namelist():
                                data = zf.read("dfthcsos/submission.npz")
                                h8 = sha256_bytes(data)[:8]
                                (OUT_FRONTIER / "dfthcsos").mkdir(parents=True, exist_ok=True)
                                (OUT_FRONTIER / "dfthcsos" / "submission.npz").write_bytes(data)
                                print(f"    extracted dfthcsos/submission.npz sha={h8}", flush=True)
                    clean_temp_cache()
                except Exception as e:
                    print(f"  ozertuu zip {rel} err: {e}", flush=True)
                    clean_temp_cache()

    # 2D. Download small source/metadata files from prvsiyan/vqcc-frontier-components & alexchilton/qcc-schur-dqi-rebuild
    for ds_ref in ["prvsiyan/vqcc-frontier-components", "alexchilton/qcc-schur-dqi-rebuild"]:
        if "files" in ds_trees.get(ds_ref, {}):
            sub_d = OUT_DS_META / ds_ref.replace("/", "__")
            sub_d.mkdir(parents=True, exist_ok=True)
            for f in ds_trees[ds_ref]["files"]:
                rel, sz = f["path"], f["size"]
                low = rel.lower()
                if sz <= 5 * 1024 * 1024 and low.endswith((".py", ".md", ".txt", ".json", ".npz", ".yaml", ".sh", ".c", ".cpp")):
                    try:
                        p = download_single_dataset_file(ds_ref, rel)
                        dst = sub_d / rel
                        dst.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(p, dst)
                        clean_temp_cache()
                    except Exception as e:
                        print(f"  {ds_ref}:{rel} err: {e}", flush=True)
                        clean_temp_cache()

    # 2E. Download konradbhopenottaken/qcc-light-mu-selector-dqi (45 MB dqi_3fb3bafb.kmb.xz + docs)
    if "files" in ds_trees.get("konradbhopenottaken/qcc-light-mu-selector-dqi", {}):
        konrad_meta = OUT_DS_META / "konradbhopenottaken__qcc-light-mu-selector-dqi"
        konrad_meta.mkdir(parents=True, exist_ok=True)
        for f in ds_trees["konradbhopenottaken/qcc-light-mu-selector-dqi"]["files"]:
            rel, sz = f["path"], f["size"]
            print(f"  konrad file: {rel} ({sz} B)", flush=True)
            if sz <= 60 * 1024 * 1024:
                try:
                    p = download_single_dataset_file("konradbhopenottaken/qcc-light-mu-selector-dqi", rel)
                    if sz <= 5 * 1024 * 1024:
                        dst = konrad_meta / rel
                        dst.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(p, dst)
                    elif "3fb3bafb" in rel or rel.endswith(".xz"):
                        # Split into 23 MiB chunks so every git file is < 25 MiB
                        raw = p.read_bytes()
                        h = sha256_bytes(raw)
                        chunk_sz = 23 * 1024 * 1024
                        parts = []
                        for idx, off in enumerate(range(0, len(raw), chunk_sz)):
                            part_name = f"dqi_3fb3bafb.kmb.xz.part{idx:02d}"
                            (OUT_FRONTIER / part_name).write_bytes(raw[off : off + chunk_sz])
                            parts.append(part_name)
                        (OUT_FRONTIER / "dqi_3fb3bafb_manifest.json").write_text(
                            json.dumps({"orig_name": rel, "size": len(raw), "sha256": h, "parts": parts}, indent=2)
                        )
                        print(f"    saved split dqi_3fb3bafb.kmb.xz ({len(raw)} B, sha={h[:8]}) -> {parts}", flush=True)
                    clean_temp_cache()
                except Exception as e:
                    print(f"  konrad {rel} err: {e}", flush=True)
                    clean_temp_cache()

    print(f"[Step 2 Done] Free disk at end: {free_disk_bytes() / 1e9:.2f} GB", flush=True)
    git_checkpoint_push("chore(ci): sync 33.62344 frontier circuits, dataset trees, and generator source")


if __name__ == "__main__":
    main()
