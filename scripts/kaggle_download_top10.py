#!/usr/bin/env python3
"""
Download ALL 10 highest-scoring source code submissions (notebooks, input/output data,
logs, metadata, upstream kernels, datasets, competition data & verifiers) from:
https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/code?competitionId=161954&sortBy=scoreDescending&excludeNonAccessedDatasources=true
"""
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import zipfile
from typing import Any, Dict, List, Optional, Set, Tuple

import requests

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
sys.path.insert(0, str(SCRIPT_DIR))

from kaggle_auth_helper import get_kaggle_api_and_status  # noqa: E402

COMP_SLUG = "google-verifiable-quantum-circuit-compilation"
COMP_ID = 161954
WORK_ROOT = pathlib.Path("/tmp/kaggle_work")
CACHE_COMPACT = pathlib.Path("/tmp/kaggle_cache_compact")
DOWNLOADS_DIR = REPO_ROOT / "downloads"
MAX_GIT_PAYLOAD_BYTES = 50 * 1024 * 1024  # Strict 50 MB cap for git-tracked binary bundles
MIN_FREE_DISK_BYTES = 8 * 1024 * 1024 * 1024  # Keep >= 8 GB free on runner at all times

# Ensure kagglehub writes to /tmp/kh_cache so we can clean archives immediately
os.environ["KAGGLEHUB_CACHE"] = "/tmp/kh_cache"


def free_disk_gb() -> float:
    return shutil.disk_usage("/tmp").free / (1024 ** 3)


def clean_kh_cache() -> None:
    shutil.rmtree("/tmp/kh_cache", ignore_errors=True)


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def safe_json_dump(obj: Any, path: pathlib.Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, sort_keys=False, default=str), encoding="utf-8")


def git_checkpoint_push(message: str) -> None:
    """Incrementally push downloads/ progress to the PR branch so progress is never lost."""
    branch = os.environ.get("GITHUB_REF_NAME", "")
    if not branch:
        return
    try:
        subprocess.run(["git", "config", "user.name", "github-actions[bot]"], cwd=REPO_ROOT, check=False)
        subprocess.run(
            ["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"],
            cwd=REPO_ROOT,
            check=False,
        )
        subprocess.run(["git", "add", "downloads/"], cwd=REPO_ROOT, check=False)
        diff = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=REPO_ROOT)
        if diff.returncode != 0:
            subprocess.run(["git", "commit", "-m", f"{message} [skip ci]"], cwd=REPO_ROOT, check=True)
            for _ in range(3):
                r1 = subprocess.run(["git", "pull", "--rebase", "origin", branch], cwd=REPO_ROOT)
                r2 = subprocess.run(["git", "push", "origin", f"HEAD:{branch}"], cwd=REPO_ROOT)
                if r1.returncode == 0 and r2.returncode == 0:
                    print(f"[git-sync] Pushed checkpoint: {message}")
                    break
    except Exception as exc:
        print(f"[git-sync] Checkpoint warning: {exc}")


def create_web_session() -> Tuple[requests.Session, str]:
    sess = requests.Session()
    sess.headers.update(
        {
            "User-Agent": (
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            ),
            "Accept": "application/json, text/plain, */*",
        }
    )
    resp = sess.get(f"https://www.kaggle.com/competitions/{COMP_SLUG}/code", timeout=30)
    xsrf = sess.cookies.get("XSRF-TOKEN", "")
    print(f"[web] Initial GET status={resp.status_code}, has_xsrf={bool(xsrf)}, free_disk={free_disk_gb():.1f}GB")
    return sess, xsrf


def fetch_web_leaderboard(sess: requests.Session, xsrf: str) -> List[Dict[str, Any]]:
    headers = {"X-XSRF-TOKEN": xsrf, "Content-Type": "application/json"} if xsrf else {}
    for ep, payload in [
        (
            "https://www.kaggle.com/api/i/competitions.LeaderboardService/GetLeaderboard",
            {"competitionId": COMP_ID, "leaderboardMode": "DEFAULT", "limit": 100},
        ),
        (
            "https://www.kaggle.com/api/i/competitions.CompetitionsService/GetLeaderboard",
            {"competitionId": COMP_ID},
        ),
    ]:
        try:
            r = sess.post(ep, headers=headers, json=payload, timeout=30)
            print(f"[web-lb] {ep.split('/')[-1]} status={r.status_code}")
            if r.status_code == 200:
                d = r.json()
                rows = d.get("teams") or d.get("submissions") or d.get("leaderboard") or d.get("entries") or []
                if rows:
                    return rows
                return [d]
        except Exception as exc:
            print(f"[web-lb] {ep.split('/')[-1]} err: {exc}")
    return []


def fetch_web_top_kernels(sess: requests.Session, xsrf: str) -> List[Dict[str, Any]]:
    url = "https://www.kaggle.com/api/i/kernels.KernelsService/ListKernels"
    headers = {"X-XSRF-TOKEN": xsrf, "Content-Type": "application/json"} if xsrf else {}
    payloads = [
        {
            "kernelFilterCriteria": {
                "search": "",
                "listRequest": {
                    "competitionId": COMP_ID,
                    "sortBy": "SCORE_DESCENDING",
                    "pageSize": 50,
                    "page": 1,
                    "excludeNonAccessedDatasources": True,
                },
            },
            "detailFilterCriteria": {
                "deletedAccessBehavior": "RETURN_NOTHING",
                "unauthorizedAccessBehavior": "RETURN_NOTHING",
                "excludeResultsFilesOutputs": False,
                "wantOutputFiles": True,
            },
        },
        {
            "competitionId": COMP_ID,
            "sortBy": "SCORE_DESCENDING",
            "pageSize": 50,
            "page": 1,
            "excludeNonAccessedDatasources": True,
        },
    ]
    for idx, payload in enumerate(payloads):
        try:
            r = sess.post(url, headers=headers, json=payload, timeout=30)
            print(f"[web] ListKernels attempt {idx + 1}: status={r.status_code}")
            if r.status_code == 200:
                data = r.json()
                kernels = data.get("kernels") or data.get("results") or []
                if kernels:
                    print(f"[web] Retrieved {len(kernels)} kernels via web ListKernels RPC!")
                    return kernels
        except Exception as exc:
            print(f"[web] ListKernels attempt {idx + 1} error: {exc}")
    return []


def fetch_web_kernel_details(sess: requests.Session, xsrf: str, owner: str, slug: str) -> Dict[str, Any]:
    headers = {"X-XSRF-TOKEN": xsrf, "Content-Type": "application/json"} if xsrf else {}
    info: Dict[str, Any] = {}
    for endpoint, payload in [
        ("https://www.kaggle.com/api/i/kernels.KernelsService/GetKernel", {"userName": owner, "kernelSlug": slug}),
        ("https://www.kaggle.com/api/i/kernels.KernelsService/ViewKernel", {"userName": owner, "kernelSlug": slug}),
    ]:
        try:
            r = sess.post(endpoint, headers=headers, json=payload, timeout=20)
            if r.status_code == 200:
                info[endpoint.split("/")[-1]] = r.json()
        except Exception:
            pass
    return info


def fetch_sdk_top_kernels(api) -> List[Dict[str, Any]]:
    from kagglesdk.kernels.types.kernels_api_service import ApiListKernelsRequest
    from kagglesdk.kernels.types.kernels_enums import KernelsListSortType

    results: List[Dict[str, Any]] = []
    try:
        with api.build_kaggle_client() as client:
            req = ApiListKernelsRequest()
            req.competition = COMP_SLUG
            req.sort_by = KernelsListSortType.SCORE_DESCENDING
            req.page_size = 50
            req.page = 1
            resp = client.kernels.kernels_api_client.list_kernels(req)
            results = [k.to_dict() for k in (resp.kernels or []) if k is not None]
        print(f"[sdk] Retrieved {len(results)} kernels sorted by SCORE_DESCENDING")
    except Exception as exc:
        print(f"[sdk] list_kernels warning: {exc}")
    return results


def normalize_ref_from_web_kernel(wk: Dict[str, Any]) -> Optional[str]:
    script_url = wk.get("scriptUrl") or wk.get("url") or ""
    m = re.search(r"/code/([^/]+)/([^/?#]+)", script_url)
    if m:
        return f"{m.group(1)}/{m.group(2)}"
    author = (wk.get("author") or {}).get("userName") or wk.get("ownerUserName")
    slug = wk.get("slug") or wk.get("kernelSlug")
    if author and slug:
        return f"{author}/{slug}"
    return None


def pull_kernel_version(
    api,
    sess: requests.Session,
    xsrf: str,
    owner: str,
    slug: str,
    version_num: Optional[int],
    dest_dir: pathlib.Path,
    script_version_id: Optional[int] = None,
    download_outputs: bool = True,
) -> Dict[str, Any]:
    import kagglehub
    from kagglesdk.kernels.types.kernels_api_service import (
        ApiGetKernelRequest,
        ApiGetKernelSessionLogsStreamRequest,
        ApiListKernelSessionOutputRequest,
    )

    dest_dir.mkdir(parents=True, exist_ok=True)
    summary: Dict[str, Any] = {
        "owner": owner,
        "slug": slug,
        "requested_version": version_num,
        "script_version_id": script_version_id,
        "source_file": None,
        "log_file": None,
        "output_files": [],
        "metadata": None,
        "errors": [],
    }

    with api.build_kaggle_client() as client:
        # 1. Source + Metadata
        try:
            req = ApiGetKernelRequest()
            req.user_name = owner
            req.kernel_slug = slug
            if version_num is not None:
                req.version_label = str(version_num)
            gk = client.kernels.kernels_api_client.get_kernel(req)
            if gk.metadata is not None:
                meta_dict = gk.metadata.to_dict()
                summary["metadata"] = meta_dict
                safe_json_dump(meta_dict, dest_dir / "kernel-metadata.json")
            if gk.blob is not None:
                blob_dict = gk.blob.to_dict()
                src = blob_dict.get("source") or ""
                if src:
                    lang = str((summary["metadata"] or {}).get("language") or blob_dict.get("language") or "python").lower()
                    ktype = str((summary["metadata"] or {}).get("kernelType") or blob_dict.get("kernelType") or "notebook").lower()
                    ext = ".ipynb" if "notebook" in ktype or src.lstrip().startswith("{") else (".R" if lang == "r" else ".py")
                    src_path = dest_dir / f"{slug}{ext}"
                    src_path.write_text(src, encoding="utf-8")
                    summary["source_file"] = src_path.name
                    summary["source_bytes"] = len(src.encode("utf-8"))
        except Exception as exc:
            summary["errors"].append(f"GetKernel(v={version_num}): {exc}")

        if not summary["source_file"]:
            headers = {"X-XSRF-TOKEN": xsrf, "Content-Type": "application/json"} if xsrf else {}
            try:
                wpayload: Dict[str, Any] = {"userName": owner, "kernelSlug": slug}
                if version_num is not None:
                    wpayload["versionNumber"] = int(version_num)
                r = sess.post("https://www.kaggle.com/api/i/kernels.KernelsService/GetKernelBlob", headers=headers, json=wpayload, timeout=30)
                if r.status_code == 200:
                    bd = r.json()
                    src = bd.get("source") or (bd.get("blob") or {}).get("source") or ""
                    if src:
                        ext = ".ipynb" if src.lstrip().startswith("{") else ".py"
                        src_path = dest_dir / f"{slug}{ext}"
                        src_path.write_text(src, encoding="utf-8")
                        summary["source_file"] = src_path.name
                        summary["source_bytes"] = len(src.encode("utf-8"))
            except Exception:
                pass

        if not summary["source_file"] and script_version_id:
            try:
                dl = sess.get(f"https://www.kaggle.com/kernels/scriptcontent/{script_version_id}/download", timeout=30)
                if dl.status_code == 200 and dl.content:
                    ext = ".ipynb" if dl.text.lstrip().startswith("{") else ".py"
                    src_path = dest_dir / f"{slug}{ext}"
                    src_path.write_bytes(dl.content)
                    summary["source_file"] = src_path.name
                    summary["source_bytes"] = len(dl.content)
            except Exception:
                pass

        # 2. Session Output Files + Log
        out_dir = dest_dir / "output"
        out_dir.mkdir(parents=True, exist_ok=True)
        page_token: Optional[str] = None
        saved_log = False
        sdk_output_succeeded = False
        while True:
            try:
                oreq = ApiListKernelSessionOutputRequest()
                oreq.user_name = owner
                oreq.kernel_slug = slug
                if version_num is not None:
                    oreq.version_label = str(version_num)
                oreq.page_size = 100
                if page_token:
                    oreq.page_token = page_token
                oresp = client.kernels.kernels_api_client.list_kernel_session_output(oreq)
                sdk_output_succeeded = True

                if oresp.log and not saved_log:
                    log_path = dest_dir / f"{slug}.log"
                    log_path.write_text(oresp.log, encoding="utf-8")
                    summary["log_file"] = log_path.name
                    summary["log_bytes"] = len(oresp.log.encode("utf-8"))
                    saved_log = True

                if download_outputs and shutil.disk_usage("/tmp").free > MIN_FREE_DISK_BYTES:
                    for fitem in oresp.files or []:
                        fname = fitem.file_name
                        furl = fitem.url
                        if not fname or not furl:
                            continue
                        target = (out_dir / fname).resolve()
                        if not str(target).startswith(str(out_dir.resolve())):
                            continue
                        target.parent.mkdir(parents=True, exist_ok=True)
                        if not target.exists() or target.stat().st_size == 0:
                            with requests.get(furl, stream=True, timeout=300) as dl:
                                dl.raise_for_status()
                                with open(target, "wb") as wf:
                                    for chunk in dl.iter_content(chunk_size=1024 * 1024):
                                        if chunk:
                                            wf.write(chunk)
                page_token = oresp.next_page_token
                if not page_token:
                    break
            except Exception as exc:
                summary["errors"].append(f"ListKernelSessionOutput(v={version_num}): {exc}")
                break

        if download_outputs and (not sdk_output_succeeded or not any(out_dir.rglob("*"))) and shutil.disk_usage("/tmp").free > MIN_FREE_DISK_BYTES:
            handle = f"{owner}/{slug}/versions/{version_num}" if version_num is not None else f"{owner}/{slug}"
            try:
                print(f"  [kagglehub] Downloading notebook output for {handle} (free={free_disk_gb():.1f}GB)...")
                kh_dir = out_dir / "_kh_tmp"
                shutil.rmtree(kh_dir, ignore_errors=True)
                kagglehub.notebook_output_download(handle, output_dir=str(kh_dir), force_download=True)
                for p in sorted(kh_dir.rglob("*")):
                    if p.is_file() and p.name != ".complete":
                        rel = p.relative_to(kh_dir)
                        dst = out_dir / rel
                        dst.parent.mkdir(parents=True, exist_ok=True)
                        shutil.move(str(p), str(dst))
                shutil.rmtree(kh_dir, ignore_errors=True)
                clean_kh_cache()
            except Exception as exc:
                clean_kh_cache()
                summary["errors"].append(f"kagglehub.notebook_output_download({handle}): {exc}")

        for p in sorted(out_dir.rglob("*")):
            if p.is_file() and p.name != ".complete":
                rel = str(p.relative_to(out_dir))
                fentry: Dict[str, Any] = {
                    "file_name": rel,
                    "size_bytes": p.stat().st_size,
                    "sha256": sha256_file(p),
                }
                if p.suffix.lower() == ".zip" and zipfile.is_zipfile(p):
                    with zipfile.ZipFile(p, "r") as zf:
                        fentry["zip_members"] = [
                            {"name": zi.filename, "size": zi.file_size, "crc": zi.CRC}
                            for zi in zf.infolist()
                        ]
                summary["output_files"].append(fentry)

        if not saved_log:
            try:
                lreq = ApiGetKernelSessionLogsStreamRequest()
                lreq.user_name = owner
                lreq.kernel_slug = slug
                if version_num is not None:
                    lreq.version_label = str(version_num)
                lresp = client.kernels.kernels_api_client.get_kernel_session_logs_stream(lreq)
                raw_bytes = getattr(lresp, "content", None) or b""
                if raw_bytes:
                    log_path = dest_dir / f"{slug}_stream.log"
                    log_path.write_bytes(raw_bytes if isinstance(raw_bytes, bytes) else str(raw_bytes).encode("utf-8"))
                    summary["log_file"] = log_path.name
                    summary["log_bytes"] = log_path.stat().st_size
                    saved_log = True
            except Exception:
                pass

        if not saved_log and script_version_id:
            headers = {"X-XSRF-TOKEN": xsrf, "Content-Type": "application/json"} if xsrf else {}
            for ep in [
                "https://www.kaggle.com/api/i/kernels.KernelsService/GetKernelSessionOutput",
                "https://www.kaggle.com/api/i/kernels.KernelsService/ListKernelSessionOutput",
            ]:
                try:
                    r = sess.post(ep, headers=headers, json={"scriptVersionId": int(script_version_id), "userName": owner, "kernelSlug": slug}, timeout=25)
                    if r.status_code == 200:
                        log_txt = (r.json() or {}).get("log") or ""
                        if log_txt:
                            log_path = dest_dir / f"{slug}_web.log"
                            log_path.write_text(str(log_txt), encoding="utf-8")
                            summary["log_file"] = log_path.name
                            summary["log_bytes"] = log_path.stat().st_size
                            break
                except Exception:
                    pass

    return summary


def extract_referenced_sources_from_code(source_text: str) -> Tuple[Set[str], Set[str]]:
    datasets: Set[str] = set()
    kernels: Set[str] = set()
    for m in re.finditer(r"dataset_download\(\s*['\"]([^'\"/\s]+/[^'\"/\s]+)['\"]", source_text):
        datasets.add(m.group(1))
    for m in re.finditer(r"notebook_output_download\(\s*['\"]([^'\"/\s]+/[^'\"/\s]+)['\"]", source_text):
        kernels.add(m.group(1))
    # Also scan /kaggle/input/<slug> hints paired with comments/credits if explicit owner/slug appears
    for m in re.finditer(r"kaggle\.com/datasets/([a-zA-Z0-9_-]+/[a-zA-Z0-9_-]+)", source_text):
        datasets.add(m.group(1))
    for m in re.finditer(r"kaggle\.com/code/([a-zA-Z0-9_-]+/[a-zA-Z0-9_-]+)", source_text):
        kernels.add(m.group(1))
    return datasets, kernels


def find_version_info_from_web(wk: Dict[str, Any], details: Dict[str, Any]) -> Tuple[Optional[int], Optional[int], List[str], List[str]]:
    scored_ver: Optional[int] = None
    svid: Optional[int] = wk.get("scriptVersionId") if isinstance(wk.get("scriptVersionId"), int) else None
    for key in ["bestPublicScoreVersionNumber", "pinnedVersionNumber", "versionNumber", "currentVersionNumber"]:
        val = wk.get(key)
        if isinstance(val, int) and val > 0 and scored_ver is None:
            scored_ver = val

    # Extract ONLY explicit dataSources from GetKernel / ViewKernel (NOT related/recommended kernels!)
    ds_list: Set[str] = set()
    k_list: Set[str] = set()
    for dval in details.values():
        if isinstance(dval, dict):
            for ds_key in ["dataSources", "datasetDataSources", "inputDataSources"]:
                items = dval.get(ds_key) or (dval.get("kernel") or {}).get(ds_key) or []
                if isinstance(items, list):
                    for it in items:
                        if isinstance(it, str) and "/" in it:
                            ds_list.add(it)
                        elif isinstance(it, dict):
                            url = str(it.get("url") or it.get("sourceSlug") or it.get("ref") or "")
                            m_ds = re.search(r"/datasets/([^/]+/[^/?#]+)", url)
                            if m_ds:
                                ds_list.add(m_ds.group(1))
                            m_k = re.search(r"/code/([^/]+/[^/?#]+)", url)
                            if m_k:
                                k_list.add(m_k.group(1))

    raw_wk = json.dumps(wk)
    for m in re.finditer(r'"(?:bestPublicScoreVersionNumber|pinnedVersionNumber)"\s*:\s*(\d+)', raw_wk):
        v = int(m.group(1))
        if v > 0:
            scored_ver = v
            break
    if svid is None:
        m = re.search(r'"scriptVersionId"\s*:\s*(\d+)', raw_wk)
        if m:
            svid = int(m.group(1))

    return scored_ver, svid, sorted(ds_list), sorted(k_list)


def download_dataset_robust(api, is_auth: bool, ds_ref: str, ds_dir: pathlib.Path) -> Optional[str]:
    import kagglehub

    if shutil.disk_usage("/tmp").free <= MIN_FREE_DISK_BYTES:
        return f"Insufficient disk space ({free_disk_gb():.1f}GB free)"
    ds_dir.mkdir(parents=True, exist_ok=True)
    if is_auth:
        try:
            api.dataset_download_files(ds_ref, path=str(ds_dir), unzip=True, quiet=False)
            return None
        except Exception as exc:
            print(f"  [dataset-sdk] {ds_ref} fallback to kagglehub ({exc})")
    try:
        kh_tmp = ds_dir / "_kh_ds_tmp"
        shutil.rmtree(kh_tmp, ignore_errors=True)
        kagglehub.dataset_download(ds_ref, output_dir=str(kh_tmp), force_download=True)
        for p in sorted(kh_tmp.rglob("*")):
            if p.is_file() and p.name != ".complete":
                rel = p.relative_to(kh_tmp)
                dst = ds_dir / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(p), str(dst))
        shutil.rmtree(kh_tmp, ignore_errors=True)
        clean_kh_cache()
        return None
    except Exception as exc:
        clean_kh_cache()
        return str(exc)


def main() -> None:
    WORK_ROOT.mkdir(parents=True, exist_ok=True)
    CACHE_COMPACT.mkdir(parents=True, exist_ok=True)
    DOWNLOADS_DIR.mkdir(parents=True, exist_ok=True)

    api, is_auth, auth_info = get_kaggle_api_and_status()
    sess, xsrf = create_web_session()
    safe_json_dump({"is_authenticated": is_auth, **auth_info}, DOWNLOADS_DIR / "auth_diagnostics.json")

    # 1. Leaderboard & Submission status
    print("\n=== Step 1: Leaderboard & Account Submission Status ===")
    lb_entries = []
    if is_auth:
        try:
            lb_raw = api.competition_leaderboard_view(COMP_SLUG, page_size=100) or []
            lb_entries = [item.to_dict() for item in lb_raw if item is not None]
        except Exception as exc:
            print(f"[warn] SDK Leaderboard view error: {exc}")
    if not lb_entries:
        lb_entries = fetch_web_leaderboard(sess, xsrf)

    print(f"[lb] Retrieved {len(lb_entries)} leaderboard entries")
    for i, row in enumerate(lb_entries[:15], 1):
        print(f"  #{i:02d}: {json.dumps(row, default=str)[:220]}")
    safe_json_dump(lb_entries[:100], DOWNLOADS_DIR / "leaderboard_top100.json")

    sub_status: Dict[str, Any] = {"is_authenticated": is_auth, "limits": None, "past_submissions": []}
    if is_auth:
        try:
            from kagglesdk.competitions.types.competition_api_service import ApiGetSubmissionLimitsRequest

            with api.build_kaggle_client() as client:
                lreq = ApiGetSubmissionLimitsRequest()
                lreq.competition_name = COMP_SLUG
                lresp = client.competitions.competition_api_client.get_submission_limits(lreq)
                if lresp is not None:
                    sub_status["limits"] = lresp.to_dict()
            subs = api.competition_submissions(COMP_SLUG) or []
            sub_status["past_submissions"] = [s.to_dict() for s in subs if s is not None]
            print(f"[subs] Limits: {sub_status['limits']}, past submissions: {len(sub_status['past_submissions'])}")
        except Exception as exc:
            sub_status["error"] = str(exc)
    safe_json_dump(sub_status, DOWNLOADS_DIR / "submission_status.json")

    # 2. Discover Top 10 highest-scoring code submissions
    print("\n=== Step 2: Discovering Top 10 Highest-Scoring Code Submissions ===")
    web_kernels = fetch_web_top_kernels(sess, xsrf)
    sdk_kernels = fetch_sdk_top_kernels(api)

    safe_json_dump(web_kernels[:25], DOWNLOADS_DIR / "raw_web_kernels_top25.json")
    safe_json_dump(sdk_kernels[:25], DOWNLOADS_DIR / "raw_sdk_kernels_top25.json")

    sdk_by_ref = {k.get("ref"): k for k in sdk_kernels if k.get("ref")}
    ordered_targets: List[Dict[str, Any]] = []
    seen_refs: Set[str] = set()

    for wk in web_kernels:
        ref = normalize_ref_from_web_kernel(wk)
        if ref and ref not in seen_refs:
            seen_refs.add(ref)
            ordered_targets.append(
                {
                    "ref": ref,
                    "source_list": "web_exact_url",
                    "best_public_score": wk.get("bestPublicScore"),
                    "web_entry": wk,
                    "sdk_entry": sdk_by_ref.get(ref),
                }
            )
            if len(ordered_targets) >= 10:
                break

    for sk in sdk_kernels:
        ref = sk.get("ref")
        if ref and ref not in seen_refs and len(ordered_targets) < 10:
            seen_refs.add(ref)
            ordered_targets.append(
                {
                    "ref": ref,
                    "source_list": "sdk_score_descending",
                    "best_public_score": None,
                    "web_entry": {},
                    "sdk_entry": sk,
                }
            )

    print(f"[top10] Selected {len(ordered_targets)} top kernels:")
    for idx, t in enumerate(ordered_targets, 1):
        print(f"  Rank {idx:02d}: {t['ref']} | score={t['best_public_score']} | via={t['source_list']}")

    # 3. Download ALL 10 Top Submissions (notebooks, logs, metadata & outputs)
    print("\n=== Step 3: Downloading Top-10 Notebooks, Logs, Metadata & Outputs ===")
    raw_kernels_cache = WORK_ROOT / "top_kernels"
    all_dataset_sources: Set[str] = {"sohier/verifiable-circuit-compilation-starter-kit"}
    all_kernel_sources: Set[str] = {"metric/google-quantum-ai-metric"}
    top_refs_set = {t["ref"] for t in ordered_targets}
    top10_manifest: List[Dict[str, Any]] = []

    for rank_idx, target in enumerate(ordered_targets, 1):
        ref = target["ref"]
        owner, slug = ref.split("/", 1)
        safe_name = f"rank_{rank_idx:02d}_{owner}__{slug}"
        print(f"\n--- Downloading {safe_name} ({ref}) [free_disk={free_disk_gb():.1f}GB] ---")

        web_details = fetch_web_kernel_details(sess, xsrf, owner, slug)
        scored_ver, svid, w_ds, w_ks = find_version_info_from_web(target.get("web_entry") or {}, web_details)
        all_dataset_sources.update(w_ds)
        all_kernel_sources.update(set(w_ks) - top_refs_set - {ref})

        k_cache_dir = raw_kernels_cache / safe_name
        latest_summary = pull_kernel_version(api, sess, xsrf, owner, slug, None, k_cache_dir / "latest", svid)
        curr_ver = (latest_summary.get("metadata") or {}).get("currentVersionNumber")
        versions_downloaded = {"latest": latest_summary}

        if scored_ver and (curr_ver is None or int(scored_ver) != int(curr_ver)):
            print(f"  [version] Pulling scored version v{scored_ver} (latest={curr_ver})")
            versions_downloaded[f"v{scored_ver}"] = pull_kernel_version(
                api, sess, xsrf, owner, slug, int(scored_ver), k_cache_dir / f"v{scored_ver}", svid
            )

        has_any_outputs = any(bool(v.get("output_files")) for v in versions_downloaded.values())
        if not has_any_outputs and isinstance(curr_ver, int) and curr_ver > 1:
            for probe_v in range(curr_ver - 1, max(0, curr_ver - 4), -1):
                if f"v{probe_v}" in versions_downloaded:
                    continue
                print(f"  [probe] Probing prior version v{probe_v}...")
                ps = pull_kernel_version(api, sess, xsrf, owner, slug, probe_v, k_cache_dir / f"v{probe_v}", None)
                versions_downloaded[f"v{probe_v}"] = ps
                if ps.get("output_files"):
                    break

        for vkey, vsum in versions_downloaded.items():
            meta = vsum.get("metadata") or {}
            for ds in meta.get("datasetDataSources") or []:
                if ds:
                    all_dataset_sources.add(ds)
            for ks in meta.get("kernelDataSources") or []:
                if ks and ks != ref:
                    all_kernel_sources.add(ks)
            src_name = vsum.get("source_file")
            if src_name:
                src_path = k_cache_dir / vkey / src_name
                if src_path.exists():
                    code_ds, code_ks = extract_referenced_sources_from_code(
                        src_path.read_text(encoding="utf-8", errors="ignore")
                    )
                    all_dataset_sources.update(code_ds)
                    all_kernel_sources.update(code_ks - {ref})

        top10_manifest.append(
            {
                "rank": rank_idx,
                "ref": ref,
                "safe_name": safe_name,
                "best_public_score": target.get("best_public_score"),
                "scored_version_detected": scored_ver,
                "script_version_id": svid,
                "current_version_number": curr_ver,
                "source_list": target["source_list"],
                "versions": versions_downloaded,
            }
        )

    safe_json_dump(top10_manifest, DOWNLOADS_DIR / "top10_manifest.json")

    # Stage Top-10 notebooks, logs, metadata, and small files IMMEDIATELY and push Checkpoint 1!
    used_git_bytes = 0
    top10_git_dir = DOWNLOADS_DIR / "top10"
    shutil.rmtree(top10_git_dir, ignore_errors=True)
    top10_git_dir.mkdir(parents=True, exist_ok=True)

    for entry in top10_manifest:
        sname = entry["safe_name"]
        src_kdir = raw_kernels_cache / sname
        dst_kdir = top10_git_dir / sname
        dst_kdir.mkdir(parents=True, exist_ok=True)
        safe_json_dump(entry, dst_kdir / "summary.json")
        for vkey in entry["versions"]:
            svdir = src_kdir / vkey
            dvdir = dst_kdir / vkey
            dvdir.mkdir(parents=True, exist_ok=True)
            if svdir.exists():
                for p in sorted(svdir.iterdir()):
                    if p.is_file() and p.stat().st_size <= 5 * 1024 * 1024:
                        shutil.copy2(p, dvdir / p.name)
                        used_git_bytes += p.stat().st_size
                sout = svdir / "output"
                if sout.exists():
                    dout = dvdir / "output_meta_and_small"
                    for p in sorted(sout.rglob("*")):
                        if (
                            p.is_file()
                            and p.suffix.lower() in {".json", ".txt", ".csv", ".md", ".log", ".py"}
                            and p.stat().st_size <= 512 * 1024
                        ):
                            rel = p.relative_to(sout)
                            (dout / rel).parent.mkdir(parents=True, exist_ok=True)
                            shutil.copy2(p, dout / rel)
                            used_git_bytes += p.stat().st_size

    git_checkpoint_push("chore(ci): checkpoint 1 - sync all 10 top Kaggle notebooks, logs, metadata, and leaderboard")

    # 4. Download Competition Data, Official Metric Notebook, Attached Datasets & Upstream Kernels
    print(f"\n=== Step 4: Downloading Competition Data, Datasets ({len(all_dataset_sources)}) & Upstream Kernels ({len(all_kernel_sources)}) ===")
    datasources_report: Dict[str, Any] = {"competitions": {}, "datasets": {}, "upstream_kernels": {}}

    comp_dir = WORK_ROOT / "competitions" / COMP_SLUG
    comp_dir.mkdir(parents=True, exist_ok=True)
    if is_auth and shutil.disk_usage("/tmp").free > MIN_FREE_DISK_BYTES:
        try:
            print(f"[comp] Downloading competition files for {COMP_SLUG} (free={free_disk_gb():.1f}GB)...")
            api.competition_download_files(COMP_SLUG, path=str(comp_dir), quiet=False)
            for zpath in comp_dir.glob("*.zip"):
                with zipfile.ZipFile(zpath, "r") as zf:
                    zf.extractall(comp_dir)
                zpath.unlink()
        except Exception as exc:
            datasources_report["competitions"][COMP_SLUG] = {"error": str(exc)}
    elif not is_auth:
        datasources_report["competitions"][COMP_SLUG] = {"status": "skipped_unauthenticated"}

    comp_files_list = [
        {"path": str(p.relative_to(comp_dir)), "size_bytes": p.stat().st_size}
        for p in sorted(comp_dir.rglob("*"))
        if p.is_file()
    ]
    if comp_files_list:
        datasources_report["competitions"][COMP_SLUG] = {
            "file_count": len(comp_files_list),
            "total_bytes": sum(x["size_bytes"] for x in comp_files_list),
            "files": comp_files_list[:300],
        }
    safe_json_dump(comp_files_list, DOWNLOADS_DIR / "competition_files_inventory.json")

    for ds_ref in sorted(all_dataset_sources):
        ds_safe = ds_ref.replace("/", "__")
        ds_dir = WORK_ROOT / "datasets" / ds_safe
        print(f"[dataset] Downloading {ds_ref} (free={free_disk_gb():.1f}GB)...")
        err = download_dataset_robust(api, is_auth, ds_ref, ds_dir)
        if err:
            print(f"[warn] Dataset {ds_ref}: {err}")
            datasources_report["datasets"][ds_ref] = {"error": err}
            continue
        dfiles = [
            {"path": str(p.relative_to(ds_dir)), "size_bytes": p.stat().st_size, "sha256": sha256_file(p)}
            for p in sorted(ds_dir.rglob("*"))
            if p.is_file()
        ]
        datasources_report["datasets"][ds_ref] = {
            "file_count": len(dfiles),
            "total_bytes": sum(x["size_bytes"] for x in dfiles),
            "files": dfiles[:250],
        }

    for kref in sorted(all_kernel_sources)[:15]:
        if "/" not in kref or kref in top_refs_set:
            continue
        u_owner, u_slug = kref.split("/", 1)[:2]
        u_dir = WORK_ROOT / "upstream_kernels" / f"{u_owner}__{u_slug}"
        print(f"[upstream_kernel] Pulling {u_owner}/{u_slug} (free={free_disk_gb():.1f}GB)...")
        usum = pull_kernel_version(
            api,
            sess,
            xsrf,
            u_owner,
            u_slug,
            None,
            u_dir,
            None,
            download_outputs=(u_owner != "metric"),
        )
        datasources_report["upstream_kernels"][kref] = usum

    safe_json_dump(datasources_report, DOWNLOADS_DIR / "datasources_inventory.json")

    # 5. Sync upstream notebooks, dataset scripts/metadata, verifiers, and rank-01 submission.zip
    up_git_dir = DOWNLOADS_DIR / "upstream_kernels"
    shutil.rmtree(up_git_dir, ignore_errors=True)
    if (WORK_ROOT / "upstream_kernels").exists():
        for ukdir in sorted((WORK_ROOT / "upstream_kernels").iterdir()):
            if ukdir.is_dir():
                duk = up_git_dir / ukdir.name
                duk.mkdir(parents=True, exist_ok=True)
                for p in sorted(ukdir.iterdir()):
                    if p.is_file() and p.stat().st_size <= 5 * 1024 * 1024 and (used_git_bytes + p.stat().st_size) <= MAX_GIT_PAYLOAD_BYTES:
                        shutil.copy2(p, duk / p.name)
                        used_git_bytes += p.stat().st_size

    ds_git_dir = DOWNLOADS_DIR / "datasets_code_and_meta"
    shutil.rmtree(ds_git_dir, ignore_errors=True)
    if (WORK_ROOT / "datasets").exists():
        for dsdir in sorted((WORK_ROOT / "datasets").iterdir()):
            if dsdir.is_dir():
                for p in sorted(dsdir.rglob("*")):
                    if (
                        p.is_file()
                        and p.suffix.lower() in {".py", ".ipynb", ".json", ".md", ".txt", ".csv", ".sh", ".c", ".cpp", ".rs"}
                        and p.stat().st_size <= 1024 * 1024
                        and (used_git_bytes + p.stat().st_size) <= MAX_GIT_PAYLOAD_BYTES
                    ):
                        rel = p.relative_to(WORK_ROOT / "datasets")
                        dst_p = ds_git_dir / rel
                        dst_p.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(p, dst_p)
                        used_git_bytes += p.stat().st_size

    found_v = list(WORK_ROOT.rglob("verify_submission_invsqrt.py"))
    if found_v:
        verifiers_src = found_v[0].parent.parent
        v_git_dir = DOWNLOADS_DIR / "verifiers"
        shutil.rmtree(v_git_dir, ignore_errors=True)
        for p in sorted(verifiers_src.rglob("*")):
            if p.is_file() and p.stat().st_size <= 12 * 1024 * 1024 and (used_git_bytes + p.stat().st_size) <= MAX_GIT_PAYLOAD_BYTES:
                rel = p.relative_to(verifiers_src)
                dst_p = v_git_dir / rel
                dst_p.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(p, dst_p)
                used_git_bytes += p.stat().st_size

    # Index all submission zips & copy unique small/frontier submission zips into CACHE_COMPACT (<=2GB) + rank01 into git
    submission_zips_found: List[Dict[str, Any]] = []
    compact_bytes = 0
    for zpath in sorted(WORK_ROOT.rglob("*.zip")):
        if zipfile.is_zipfile(zpath):
            with zipfile.ZipFile(zpath, "r") as zf:
                names = zf.namelist()
                if any("invsqrt" in n or "dqi" in n or "dfthcsos" in n for n in names):
                    rel_str = str(zpath.relative_to(WORK_ROOT))
                    fsha = sha256_file(zpath)
                    submission_zips_found.append(
                        {
                            "rel_path": rel_str,
                            "size_bytes": zpath.stat().st_size,
                            "sha256": fsha,
                            "members": [
                                {"name": zi.filename, "size": zi.file_size, "compressed": zi.compress_size, "crc": zi.CRC}
                                for zi in zf.infolist()
                            ],
                        }
                    )
                    if compact_bytes + zpath.stat().st_size <= 1500 * 1024 * 1024:
                        cdst = CACHE_COMPACT / "zips" / f"{fsha[:12]}__{zpath.name}"
                        cdst.parent.mkdir(parents=True, exist_ok=True)
                        if not cdst.exists():
                            shutil.copy2(zpath, cdst)
                            compact_bytes += zpath.stat().st_size
    safe_json_dump(submission_zips_found, DOWNLOADS_DIR / "submission_zips_inventory.json")

    # Also copy verifiers into CACHE_COMPACT so subsequent CI runs have them instantly
    if found_v:
        verifiers_src = found_v[0].parent.parent
        shutil.copytree(verifiers_src, CACHE_COMPACT / "verifiers", dirs_exist_ok=True)

    if submission_zips_found:
        first_zip = WORK_ROOT / submission_zips_found[0]["rel_path"]
        if first_zip.stat().st_size + used_git_bytes <= MAX_GIT_PAYLOAD_BYTES:
            shutil.copy2(first_zip, DOWNLOADS_DIR / "rank01_reference_submission.zip")
            used_git_bytes += first_zip.stat().st_size

    # Clean WORK_ROOT before job exits so actions/cache Post step has 40+ GB free
    shutil.rmtree(WORK_ROOT, ignore_errors=True)
    clean_kh_cache()
    print(f"\n[done] Complete! Git-staged: {used_git_bytes / (1024**2):.2f} MB, free_disk={free_disk_gb():.1f} GB")


if __name__ == "__main__":
    main()
