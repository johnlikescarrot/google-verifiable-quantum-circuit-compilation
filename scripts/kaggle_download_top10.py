#!/usr/bin/env python3
"""
Download ALL 10 highest-scoring source code submissions (notebooks, input/output data,
logs, metadata, upstream kernels, datasets, competition data & verifiers) from:
https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/code?competitionId=161954&sortBy=scoreDescending&excludeNonAccessedDatasources=true
"""
import hashlib
import io
import json
import os
import pathlib
import re
import shutil
import sys
import tarfile
import traceback
import zipfile
from typing import Any, Dict, List, Optional, Set, Tuple

import requests

# Ensure local script imports work
SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
sys.path.insert(0, str(SCRIPT_DIR))

from kaggle_auth_helper import get_authenticated_api  # noqa: E402

COMP_SLUG = "google-verifiable-quantum-circuit-compilation"
COMP_ID = 161954
CACHE_ROOT = pathlib.Path("/tmp/kaggle_cache")
DOWNLOADS_DIR = REPO_ROOT / "downloads"
MAX_GIT_PAYLOAD_BYTES = 55 * 1024 * 1024  # Strict 55 MB cap for git-tracked binary bundles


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
    print(f"[web] Initial GET status={resp.status_code}, has_xsrf={bool(xsrf)}")
    return sess, xsrf


def fetch_web_top_kernels(sess: requests.Session, xsrf: str) -> List[Dict[str, Any]]:
    """Query Kaggle's web ListKernels RPC matching the exact competition URL parameters."""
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
                else:
                    print(f"[web] Response keys: {list(data.keys())}")
            else:
                print(f"[web] Response preview: {r.text[:300]}")
        except Exception as exc:
            print(f"[web] ListKernels attempt {idx + 1} error: {exc}")
    return []


def fetch_web_kernel_details(sess: requests.Session, xsrf: str, owner: str, slug: str) -> Dict[str, Any]:
    """Fetch web kernel metadata (including pinned/best-scoring version info if exposed)."""
    headers = {"X-XSRF-TOKEN": xsrf, "Content-Type": "application/json"} if xsrf else {}
    info: Dict[str, Any] = {}
    for endpoint, payload in [
        (
            "https://www.kaggle.com/api/i/kernels.KernelsService/GetKernel",
            {"userName": owner, "kernelSlug": slug},
        ),
        (
            "https://www.kaggle.com/api/i/kernels.KernelsService/ViewKernel",
            {"userName": owner, "kernelSlug": slug},
        ),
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
    with api.build_kaggle_client() as client:
        for page in [1, 2]:
            req = ApiListKernelsRequest()
            req.competition = COMP_SLUG
            req.sort_by = KernelsListSortType.SCORE_DESCENDING
            req.page_size = 50
            req.page = page
            resp = client.kernels.kernels_api_client.list_kernels(req)
            batch = [k.to_dict() for k in (resp.kernels or []) if k is not None]
            results.extend(batch)
            if len(batch) < 50:
                break
    print(f"[sdk] Retrieved {len(results)} kernels sorted by SCORE_DESCENDING")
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
    owner: str,
    slug: str,
    version_num: Optional[int],
    dest_dir: pathlib.Path,
) -> Dict[str, Any]:
    """Download notebook/script source, metadata, execution logs, and ALL output files for a kernel version."""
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
        "source_file": None,
        "log_file": None,
        "output_files": [],
        "metadata": None,
        "errors": [],
    }

    with api.build_kaggle_client() as client:
        # 1. Source + Metadata via GetKernel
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
                lang = str((summary["metadata"] or {}).get("language") or blob_dict.get("language") or "python").lower()
                ktype = str((summary["metadata"] or {}).get("kernelType") or blob_dict.get("kernelType") or "notebook").lower()
                ext = ".ipynb" if "notebook" in ktype or src.lstrip().startswith("{") else (".R" if lang == "r" else ".py")
                src_path = dest_dir / f"{slug}{ext}"
                src_path.write_text(src, encoding="utf-8")
                summary["source_file"] = src_path.name
                summary["source_bytes"] = len(src.encode("utf-8"))
        except Exception as exc:
            err = f"GetKernel(v={version_num}) failed: {exc}"
            print(f"  [warn] {owner}/{slug}: {err}")
            summary["errors"].append(err)

        # 2. Session Output Files + Log via ListKernelSessionOutput (paginated)
        out_dir = dest_dir / "output"
        out_dir.mkdir(parents=True, exist_ok=True)
        page_token: Optional[str] = None
        saved_log = False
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

                if oresp.log and not saved_log:
                    log_path = dest_dir / f"{slug}.log"
                    log_path.write_text(oresp.log, encoding="utf-8")
                    summary["log_file"] = log_path.name
                    summary["log_bytes"] = len(oresp.log.encode("utf-8"))
                    saved_log = True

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
                    fsize = target.stat().st_size
                    fsha = sha256_file(target)
                    fentry: Dict[str, Any] = {
                        "file_name": fname,
                        "size_bytes": fsize,
                        "sha256": fsha,
                    }
                    if fname.endswith(".zip") and zipfile.is_zipfile(target):
                        with zipfile.ZipFile(target, "r") as zf:
                            fentry["zip_members"] = [
                                {"name": zi.filename, "size": zi.file_size, "crc": zi.CRC}
                                for zi in zf.infolist()
                            ]
                    summary["output_files"].append(fentry)

                page_token = oresp.next_page_token
                if not page_token:
                    break
            except Exception as exc:
                err = f"ListKernelSessionOutput(v={version_num}) failed: {exc}"
                print(f"  [warn] {owner}/{slug}: {err}")
                summary["errors"].append(err)
                break

        # 3. Fallback log stream if log wasn't populated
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
            except Exception:
                pass

    return summary


def extract_referenced_sources_from_code(source_text: str) -> Tuple[Set[str], Set[str]]:
    """Scan notebook/script text for kagglehub or /kaggle/input dataset/kernel references."""
    datasets: Set[str] = set()
    for m in re.finditer(r"dataset_download\(\s*['\"]([^'\"/]+/[^'\"/]+)['\"]", source_text):
        datasets.add(m.group(1))
    return datasets, set()


def find_scored_version_from_web_details(wk: Dict[str, Any], details: Dict[str, Any]) -> Optional[int]:
    """Extract best-scoring or pinned version number from Kaggle web RPC responses."""
    candidates: List[int] = []
    for key in [
        "bestPublicScoreVersionNumber",
        "pinnedVersionNumber",
        "currentVersionNumber",
        "versionNumber",
    ]:
        val = wk.get(key)
        if isinstance(val, int) and val > 0:
            candidates.append(val)
    # Search nested dicts in details for bestPublicScore / versionNumber pairs
    raw_str = json.dumps({"wk": wk, "details": details})
    for m in re.finditer(r'"(?:bestPublicScoreVersionNumber|pinnedVersionNumber)"\s*:\s*(\d+)', raw_str):
        v = int(m.group(1))
        if v > 0:
            return v
    return candidates[0] if candidates else None


def main() -> None:
    CACHE_ROOT.mkdir(parents=True, exist_ok=True)
    DOWNLOADS_DIR.mkdir(parents=True, exist_ok=True)

    api = get_authenticated_api()
    sess, xsrf = create_web_session()

    # 1. Leaderboard & Submission status
    print("\n=== Step 1: Leaderboard & Account Submission Status ===")
    lb_entries = []
    try:
        lb_raw = api.competition_leaderboard_view(COMP_SLUG, page_size=100) or []
        lb_entries = [item.to_dict() for item in lb_raw if item is not None]
        print(f"[lb] Top 10 Public Leaderboard scores:")
        for i, row in enumerate(lb_entries[:10], 1):
            print(f"  #{i:02d}: score={row.get('score')} | team={row.get('teamName')} | date={row.get('submissionDate')}")
    except Exception as exc:
        print(f"[warn] Leaderboard view error: {exc}")
    safe_json_dump(lb_entries, DOWNLOADS_DIR / "leaderboard_top100.json")

    sub_status: Dict[str, Any] = {"limits": None, "past_submissions": []}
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
        print(f"[subs] Limits: {sub_status['limits']}, past submissions count: {len(sub_status['past_submissions'])}")
    except Exception as exc:
        print(f"[warn] Submission status check error: {exc}")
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

    # Prioritize exact web RPC list (which enforces competitionId=161954 & excludeNonAccessedDatasources=true)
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

    # Also ensure if web RPC returned < 10 (or if SDK top 10 has additional entries), we capture up to 12 total
    for sk in sdk_kernels:
        ref = sk.get("ref")
        if ref and ref not in seen_refs and len(ordered_targets) < 12:
            # Check if we still need to reach at least 10 (or add 2 extras for completeness)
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

    print(f"[top10] Selected {len(ordered_targets)} target kernels (primary top 10 + safety extras):")
    for idx, t in enumerate(ordered_targets, 1):
        print(f"  Rank {idx:02d}: {t['ref']} | score={t['best_public_score']} | via={t['source_list']}")

    # 3. Download ALL 10+ submissions (notebooks, logs, outputs, both scored & latest versions)
    print("\n=== Step 3: Downloading Notebooks, Logs, Metadata & Outputs ===")
    raw_kernels_cache = CACHE_ROOT / "top_kernels"
    all_dataset_sources: Set[str] = set()
    all_kernel_sources: Set[str] = set()
    all_comp_sources: Set[str] = {COMP_SLUG}

    top10_manifest: List[Dict[str, Any]] = []

    for rank_idx, target in enumerate(ordered_targets, 1):
        ref = target["ref"]
        owner, slug = ref.split("/", 1)
        safe_name = f"rank_{rank_idx:02d}_{owner}__{slug}"
        print(f"\n--- Downloading {safe_name} ({ref}) ---")

        web_details = fetch_web_kernel_details(sess, xsrf, owner, slug)
        scored_ver = find_scored_version_from_web_details(target.get("web_entry") or {}, web_details)

        k_cache_dir = raw_kernels_cache / safe_name
        latest_summary = pull_kernel_version(api, owner, slug, None, k_cache_dir / "latest")
        curr_ver = (latest_summary.get("metadata") or {}).get("currentVersionNumber")

        versions_downloaded = {"latest": latest_summary}

        # If scored_ver differs from curr_ver, also pull scored_ver!
        if scored_ver and curr_ver and int(scored_ver) != int(curr_ver):
            print(f"  [version] Also pulling scored version v{scored_ver} (latest is v{curr_ver})")
            versions_downloaded[f"v{scored_ver}"] = pull_kernel_version(
                api, owner, slug, int(scored_ver), k_cache_dir / f"v{scored_ver}"
            )

        # If neither latest nor scored_ver produced any output files, probe up to 5 prior versions!
        has_any_outputs = any(bool(v.get("output_files")) for v in versions_downloaded.values())
        if not has_any_outputs and isinstance(curr_ver, int) and curr_ver > 1:
            for probe_v in range(curr_ver - 1, max(0, curr_ver - 6), -1):
                if f"v{probe_v}" in versions_downloaded:
                    continue
                print(f"  [probe] Latest had no outputs; probing prior version v{probe_v}...")
                ps = pull_kernel_version(api, owner, slug, probe_v, k_cache_dir / f"v{probe_v}")
                versions_downloaded[f"v{probe_v}"] = ps
                if ps.get("output_files"):
                    print(f"  [probe] Found {len(ps['output_files'])} output files in v{probe_v}!")
                    break

        # Collect all input datasources referenced in metadata or source code
        for vkey, vsum in versions_downloaded.items():
            meta = vsum.get("metadata") or {}
            for ds in meta.get("datasetDataSources") or []:
                if ds:
                    all_dataset_sources.add(ds)
            for ks in meta.get("kernelDataSources") or []:
                if ks:
                    all_kernel_sources.add(ks)
            for cs in meta.get("competitionDataSources") or []:
                if cs:
                    all_comp_sources.add(cs)
            src_name = vsum.get("source_file")
            if src_name:
                src_path = k_cache_dir / vkey / src_name
                if src_path.exists():
                    code_ds, _ = extract_referenced_sources_from_code(src_path.read_text(encoding="utf-8", errors="ignore"))
                    all_dataset_sources.update(code_ds)

        entry = {
            "rank": rank_idx,
            "in_primary_top10": rank_idx <= 10,
            "ref": ref,
            "safe_name": safe_name,
            "best_public_score": target.get("best_public_score"),
            "scored_version_detected": scored_ver,
            "current_version_number": curr_ver,
            "source_list": target["source_list"],
            "versions": versions_downloaded,
        }
        top10_manifest.append(entry)

    safe_json_dump(top10_manifest, DOWNLOADS_DIR / "top10_manifest.json")

    # 4. Download Competition Input Data + All Attached Datasets & Upstream Kernels
    print("\n=== Step 4: Downloading Competition Data, Attached Datasets & Upstream Kernels ===")
    datasources_report: Dict[str, Any] = {
        "competitions": {},
        "datasets": {},
        "upstream_kernels": {},
    }

    comp_dir = CACHE_ROOT / "competitions" / COMP_SLUG
    comp_dir.mkdir(parents=True, exist_ok=True)
    comp_marker = comp_dir / ".unpacked_ok"
    if not comp_marker.exists():
        try:
            print(f"[comp] Downloading competition files for {COMP_SLUG}...")
            api.competition_download_files(COMP_SLUG, path=str(comp_dir), quiet=False)
            for zpath in comp_dir.glob("*.zip"):
                print(f"[comp] Extracting {zpath.name}...")
                with zipfile.ZipFile(zpath, "r") as zf:
                    zf.extractall(comp_dir)
                zpath.unlink()
            comp_marker.write_text("ok")
        except Exception as exc:
            print(f"[error] Competition download failed: {exc}")
            traceback.print_exc()
            datasources_report["competitions"][COMP_SLUG] = {"error": str(exc)}

    comp_files_list = []
    if comp_dir.exists():
        for p in sorted(comp_dir.rglob("*")):
            if p.is_file() and p.name != ".unpacked_ok":
                rel = str(p.relative_to(comp_dir))
                comp_files_list.append({"path": rel, "size_bytes": p.stat().st_size})
    datasources_report["competitions"][COMP_SLUG] = {
        "file_count": len(comp_files_list),
        "total_bytes": sum(x["size_bytes"] for x in comp_files_list),
        "files": comp_files_list[:500],
    }
    safe_json_dump(comp_files_list, DOWNLOADS_DIR / "competition_files_inventory.json")

    # Download all attached datasets
    for ds_ref in sorted(all_dataset_sources):
        ds_safe = ds_ref.replace("/", "__")
        ds_dir = CACHE_ROOT / "datasets" / ds_safe
        ds_marker = ds_dir / ".unpacked_ok"
        ds_dir.mkdir(parents=True, exist_ok=True)
        if not ds_marker.exists():
            try:
                print(f"[dataset] Downloading {ds_ref}...")
                api.dataset_download_files(ds_ref, path=str(ds_dir), unzip=True, quiet=False)
                ds_marker.write_text("ok")
            except Exception as exc:
                print(f"[warn] Dataset {ds_ref} download error: {exc}")
                datasources_report["datasets"][ds_ref] = {"error": str(exc)}
                continue
        dfiles = [
            {"path": str(p.relative_to(ds_dir)), "size_bytes": p.stat().st_size, "sha256": sha256_file(p)}
            for p in sorted(ds_dir.rglob("*"))
            if p.is_file() and p.name != ".unpacked_ok"
        ]
        datasources_report["datasets"][ds_ref] = {
            "file_count": len(dfiles),
            "total_bytes": sum(x["size_bytes"] for x in dfiles),
            "files": dfiles[:300],
        }

    # Download all upstream kernel data sources (recursively 1 level if needed)
    processed_upstream: Set[str] = set()
    queue_upstream = list(sorted(all_kernel_sources))
    while queue_upstream:
        kref = queue_upstream.pop(0)
        if kref in processed_upstream or "/" not in kref:
            continue
        processed_upstream.add(kref)
        u_owner, u_slug = kref.split("/", 1)[:2]
        u_dir = CACHE_ROOT / "upstream_kernels" / f"{u_owner}__{u_slug}"
        print(f"[upstream_kernel] Pulling {u_owner}/{u_slug}...")
        usum = pull_kernel_version(api, u_owner, u_slug, None, u_dir)
        datasources_report["upstream_kernels"][kref] = usum
        umeta = usum.get("metadata") or {}
        for nested_ds in umeta.get("datasetDataSources") or []:
            if nested_ds and nested_ds not in datasources_report["datasets"]:
                ds_safe = nested_ds.replace("/", "__")
                ds_dir = CACHE_ROOT / "datasets" / ds_safe
                ds_dir.mkdir(parents=True, exist_ok=True)
                try:
                    print(f"[nested_dataset] Downloading {nested_ds}...")
                    api.dataset_download_files(nested_ds, path=str(ds_dir), unzip=True, quiet=False)
                    dfiles = [
                        {"path": str(p.relative_to(ds_dir)), "size_bytes": p.stat().st_size, "sha256": sha256_file(p)}
                        for p in sorted(ds_dir.rglob("*"))
                        if p.is_file()
                    ]
                    datasources_report["datasets"][nested_ds] = {
                        "file_count": len(dfiles),
                        "total_bytes": sum(x["size_bytes"] for x in dfiles),
                        "files": dfiles[:300],
                    }
                except Exception as exc:
                    datasources_report["datasets"][nested_ds] = {"error": str(exc)}
        for nested_ks in umeta.get("kernelDataSources") or []:
            if nested_ks and nested_ks not in processed_upstream:
                queue_upstream.append(nested_ks)

    safe_json_dump(datasources_report, DOWNLOADS_DIR / "datasources_inventory.json")

    # 5. Sync All Notebooks, Logs, Verifier Sources & Deduplicated Circuits into Git downloads/
    print("\n=== Step 5: Syncing Notebooks, Logs, Verifiers & Circuits to Repository ===")
    used_git_bytes = 0

    # 5a. Copy all notebooks, scripts, metadata, logs, and small text/json outputs for every downloaded kernel
    top10_git_dir = DOWNLOADS_DIR / "top10"
    if top10_git_dir.exists():
        shutil.rmtree(top10_git_dir)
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
            for p in sorted(svdir.iterdir()):
                if p.is_file() and p.stat().st_size <= 5 * 1024 * 1024:
                    shutil.copy2(p, dvdir / p.name)
                    used_git_bytes += p.stat().st_size
            sout = svdir / "output"
            if sout.exists():
                dout = dvdir / "output_meta_and_small"
                for p in sorted(sout.rglob("*")):
                    if p.is_file() and p.suffix.lower() in {".json", ".txt", ".csv", ".md", ".log", ".py"} and p.stat().st_size <= 512 * 1024:
                        rel = p.relative_to(sout)
                        (dout / rel).parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(p, dout / rel)
                        used_git_bytes += p.stat().st_size

    # Also copy upstream kernel notebooks & logs into downloads/upstream_kernels/
    up_git_dir = DOWNLOADS_DIR / "upstream_kernels"
    if up_git_dir.exists():
        shutil.rmtree(up_git_dir)
    if (CACHE_ROOT / "upstream_kernels").exists():
        for ukdir in sorted((CACHE_ROOT / "upstream_kernels").iterdir()):
            if ukdir.is_dir():
                duk = up_git_dir / ukdir.name
                duk.mkdir(parents=True, exist_ok=True)
                for p in sorted(ukdir.iterdir()):
                    if p.is_file() and p.stat().st_size <= 5 * 1024 * 1024:
                        shutil.copy2(p, duk / p.name)
                        used_git_bytes += p.stat().st_size

    # Also copy small code/json/md files from attached datasets into downloads/datasets_code_and_meta/
    ds_git_dir = DOWNLOADS_DIR / "datasets_code_and_meta"
    if ds_git_dir.exists():
        shutil.rmtree(ds_git_dir)
    if (CACHE_ROOT / "datasets").exists():
        for dsdir in sorted((CACHE_ROOT / "datasets").iterdir()):
            if dsdir.is_dir():
                for p in sorted(dsdir.rglob("*")):
                    if (
                        p.is_file()
                        and p.suffix.lower() in {".py", ".ipynb", ".json", ".md", ".txt", ".csv", ".sh", ".c", ".cpp", ".rs"}
                        and p.stat().st_size <= 1024 * 1024
                        and (used_git_bytes + p.stat().st_size) <= MAX_GIT_PAYLOAD_BYTES
                    ):
                        rel = p.relative_to(CACHE_ROOT / "datasets")
                        dst_p = ds_git_dir / rel
                        dst_p.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(p, dst_p)
                        used_git_bytes += p.stat().st_size

    # 5b. Copy official verifiers source code (and data files if compact)
    verifiers_src = comp_dir / "verifiers"
    if not verifiers_src.exists():
        # Search where verifiers directory is located
        found_v = list(comp_dir.rglob("verify_submission_invsqrt.py"))
        if found_v:
            verifiers_src = found_v[0].parent.parent
    if verifiers_src.exists():
        v_git_dir = DOWNLOADS_DIR / "verifiers"
        if v_git_dir.exists():
            shutil.rmtree(v_git_dir)
        for p in sorted(verifiers_src.rglob("*")):
            if p.is_file():
                rel = p.relative_to(verifiers_src)
                if p.stat().st_size <= 15 * 1024 * 1024 and (used_git_bytes + p.stat().st_size) <= MAX_GIT_PAYLOAD_BYTES:
                    dst_p = v_git_dir / rel
                    dst_p.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(p, dst_p)
                    used_git_bytes += p.stat().st_size
                else:
                    print(f"[verifiers] Skipping large file in git copy (cached in /tmp/kaggle_cache): {rel} ({p.stat().st_size} bytes)")

    # 5c. Collect & inspect all submission.zip / circuit artifacts across Top 10 outputs & datasets
    print("\n=== Step 6: Indexing All Submission Zips & Circuit Candidates ===")
    submission_zips_found: List[Dict[str, Any]] = []
    for zpath in sorted(raw_kernels_cache.rglob("*.zip")):
        if zipfile.is_zipfile(zpath):
            with zipfile.ZipFile(zpath, "r") as zf:
                names = zf.namelist()
                if any("invsqrt" in n or "dqi" in n or "dfthcsos" in n for n in names):
                    submission_zips_found.append(
                        {
                            "rel_path": str(zpath.relative_to(CACHE_ROOT)),
                            "size_bytes": zpath.stat().st_size,
                            "sha256": sha256_file(zpath),
                            "members": [
                                {"name": zi.filename, "size": zi.file_size, "compressed": zi.compress_size, "crc": zi.CRC}
                                for zi in zf.infolist()
                            ],
                        }
                    )
    safe_json_dump(submission_zips_found, DOWNLOADS_DIR / "submission_zips_inventory.json")

    # Copy the top-1 ranked submission.zip (if small enough) into downloads/top_submission_reference.zip
    if submission_zips_found:
        first_zip = CACHE_ROOT / submission_zips_found[0]["rel_path"]
        if first_zip.stat().st_size + used_git_bytes <= MAX_GIT_PAYLOAD_BYTES:
            shutil.copy2(first_zip, DOWNLOADS_DIR / "rank01_reference_submission.zip")
            used_git_bytes += first_zip.stat().st_size
            print(f"[sync] Included rank01_reference_submission.zip ({first_zip.stat().st_size} bytes)")

    print(f"\n[done] Download & sync complete! Total git-staged downloads size: {used_git_bytes / (1024 * 1024):.2f} MB")


if __name__ == "__main__":
    main()
