#!/usr/bin/env python3
"""
Surgical, anonymous-safe Step 2 downloader for VQCC:
1. Uses Kaggle web session + kagglesdk/kagglehub (works with or without Kaggle auth, never calls KaggleApi.authenticate()).
2. Discovers and pulls upstream compiler/generator Kaggle notebooks (.ipynb + .log + metadata).
3. Uses list_tree_dataset_files BEFORE downloading any dataset file so multi-GB datasets never fill disk.
4. Extracts exact 33.62344 frontier components:
   - invsqrt.kmb (19ac00a3, 300 KB) + dfthcsos/angle_k_0..14.kmb + Aaron's submission.npz from aaronflouro/vqcc-33-62172-bundle
   - goodpjw2008's 27ee56ef submission.npz from ozertuu/quantum-sim-linalg-cache
   - dqi_3fb3bafb.kmb.xz (45 MB) split into 23 MB chunks (<25 MB/file for clean git sync)
   - Latest syed3000/vqcc-own-circuit-portfolio source code & upstream dataset manifests.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

TEMP_KAGGLE_CACHE = Path("/tmp/kh_cache_step2")
TEMP_KAGGLE_CACHE.mkdir(parents=True, exist_ok=True)
os.environ["KAGGLEHUB_CACHE"] = str(TEMP_KAGGLE_CACHE)

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))
from kaggle_auth_helper import setup_kaggle_credentials
from kaggle_download_top10 import (
    COMP_ID,
    create_web_session,
    normalize_ref_from_web_kernel,
    pull_kernel_version,
)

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
        subprocess.run(["git", "add", "downloads/"], cwd=str(REPO_ROOT), check=False)
        diff_rc = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=str(REPO_ROOT)).returncode
        if diff_rc != 0:
            subprocess.run(["git", "commit", "-m", f"{commit_msg} [skip ci]"], cwd=str(REPO_ROOT), check=False)
            for _ in range(3):
                r1 = subprocess.run(["git", "pull", "--rebase", "origin", branch], cwd=str(REPO_ROOT), check=False)
                r2 = subprocess.run(["git", "push", "origin", f"HEAD:{branch}"], cwd=str(REPO_ROOT), check=False)
                if r1.returncode == 0 and r2.returncode == 0:
                    print(f"[git-checkpoint] pushed '{commit_msg}'", flush=True)
                    break
    except Exception as e:
        print(f"[git-checkpoint] warning: {e}", flush=True)


def web_search_kernels(sess, xsrf: str, search: str = "", sort_by: str = "SCORE_DESCENDING", page_size: int = 40):
    url = "https://www.kaggle.com/api/i/kernels.KernelsService/ListKernels"
    headers = {"X-XSRF-TOKEN": xsrf, "Content-Type": "application/json"} if xsrf else {}
    payload = {
        "kernelFilterCriteria": {
            "search": search,
            "listRequest": {
                "competitionId": COMP_ID,
                "sortBy": sort_by,
                "pageSize": page_size,
                "page": 1,
            },
        },
        "detailFilterCriteria": {
            "deletedAccessBehavior": "RETURN_NOTHING",
            "unauthorizedAccessBehavior": "RETURN_NOTHING",
            "excludeResultsFilesOutputs": True,
            "wantOutputFiles": False,
        },
    }
    try:
        r = sess.post(url, headers=headers, json=payload, timeout=30)
        if r.status_code == 200:
            data = r.json()
            return data.get("kernels") or data.get("results") or []
    except Exception as e:
        print(f"[web_search_kernels] search={search!r} sort={sort_by} err: {e}", flush=True)
    return []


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


def main():
    auth_diag = setup_kaggle_credentials()
    print(f"[Step 2] Auth diagnostics: is_authenticated={auth_diag.get('is_authenticated')}", flush=True)
    from kaggle.api.kaggle_api_extended import KaggleApi

    # Do NOT call api.authenticate() because kaggle==2.2.5 sys.exit(1)s when anonymous!
    api = KaggleApi()
    sess, xsrf = create_web_session()

    OUT_UPSTREAM_NB.mkdir(parents=True, exist_ok=True)
    OUT_FRONTIER.mkdir(parents=True, exist_ok=True)
    OUT_DS_META.mkdir(parents=True, exist_ok=True)

    print(f"[Step 2A] Free disk at start: {free_disk_bytes() / 1e9:.2f} GB", flush=True)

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
    key_authors = {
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
    }
    discovered_refs = set(explicit_kernels)
    search_catalog = []

    for term in ["maoxin123", "36-qubit", "35-qubit", "invsqrt", "tonylica", "rithvik", "ruijie", "aaronflouro", "goodpjw2008", "loader", "hankel"]:
        wks = web_search_kernels(sess, xsrf, search=term, sort_by="SCORE_DESCENDING", page_size=30)
        for wk in wks:
            ref = normalize_ref_from_web_kernel(wk)
            title = wk.get("title", "")
            score = wk.get("bestPublicScore")
            if ref:
                search_catalog.append({"term": term, "ref": ref, "title": title, "score": score})
                if ref.split("/")[0] in key_authors:
                    discovered_refs.add(ref)

    for sort_by in ["SCORE_DESCENDING", "DATE_RUN", "VOTE_COUNT"]:
        wks = web_search_kernels(sess, xsrf, search="", sort_by=sort_by, page_size=50)
        for wk in wks:
            ref = normalize_ref_from_web_kernel(wk)
            title = wk.get("title", "")
            score = wk.get("bestPublicScore")
            if ref:
                search_catalog.append({"sort_by": sort_by, "ref": ref, "title": title, "score": score})
                if ref.split("/")[0] in key_authors or (score is not None and float(score) > 33.62344):
                    discovered_refs.add(ref)

    (OUT_UPSTREAM_NB / "search_catalog.json").write_text(json.dumps(search_catalog, indent=2))
    print(f"[Step 2A] Pulling {len(discovered_refs)} upstream compiler notebooks (code + logs only)...", flush=True)

    for ref in sorted(discovered_refs):
        if "/" not in ref:
            continue
        owner, slug = ref.split("/", 1)
        slug_dir = OUT_UPSTREAM_NB / f"{owner}__{slug}"
        print(f"  -> pulling kernel {ref}", flush=True)
        try:
            pull_kernel_version(
                api=api,
                sess=sess,
                xsrf=xsrf,
                owner=owner,
                slug=slug,
                version_num=None,
                dest_dir=slug_dir,
                script_version_id=None,
                download_outputs=False,
            )
        except Exception as e:
            print(f"     pull warning {ref}: {e}", flush=True)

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

    # 2A. Download ALL files <= 20 MB from syed3000/vqcc-own-circuit-portfolio (latest generator source!)
    if "files" in ds_trees.get("syed3000/vqcc-own-circuit-portfolio", {}):
        syed_dest = OUT_DS_META / "syed3000__vqcc-own-circuit-portfolio"
        syed_dest.mkdir(parents=True, exist_ok=True)
        for f in ds_trees["syed3000/vqcc-own-circuit-portfolio"]["files"]:
            rel, sz = f["path"], f["size"]
            low = rel.lower()
            if sz <= 20 * 1024 * 1024 and not (low.endswith((".kmb", ".kmx")) and sz > 2 * 1024 * 1024):
                try:
                    p = download_single_dataset_file("syed3000/vqcc-own-circuit-portfolio", rel)
                    dst = syed_dest / rel
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(p, dst)
                    clean_temp_cache()
                except Exception as e:
                    print(f"  syed file {rel} err: {e}", flush=True)
                    clean_temp_cache()

    # 2B. Extract invsqrt.kmb (19ac00a3) + dfthcsos/* from aaronflouro/vqcc-33-62172-bundle
    if "files" in ds_trees.get("aaronflouro/vqcc-33-62172-bundle", {}):
        aaron_meta_dest = OUT_DS_META / "aaronflouro__vqcc-33-62172-bundle"
        aaron_meta_dest.mkdir(parents=True, exist_ok=True)
        for f in ds_trees["aaronflouro/vqcc-33-62172-bundle"]["files"]:
            rel, sz = f["path"], f["size"]
            print(f"  aaron bundle file: {rel} ({sz} B)", flush=True)
            if sz <= 95 * 1024 * 1024:
                try:
                    p = download_single_dataset_file("aaronflouro/vqcc-33-62172-bundle", rel)
                    if sz <= 5 * 1024 * 1024 and not rel.endswith((".bin", ".zip", ".kmb")):
                        dst = aaron_meta_dest / rel
                        dst.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(p, dst)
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

    # 2C. Extract goodpjw2008's exact 33.62344 submission.npz (27ee56ef) from ozertuu/quantum-sim-linalg-cache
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
