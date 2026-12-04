#!/usr/bin/env python3
"""Download ALL 10 highest-scoring source code submissions (notebooks, inputs, outputs, logs)
and competition verifiers from Kaggle for google-verifiable-quantum-circuit-compilation.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import traceback
import urllib.parse
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

import requests

# Ensure local imports work
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kaggle_auth import get_kaggle_api  # noqa: E402


COMPETITION_SLUG = "google-verifiable-quantum-circuit-compilation"
COMPETITION_ID = 161954
TARGET_CODE_URL = (
    "https://www.kaggle.com/competitions/"
    "google-verifiable-quantum-circuit-compilation/code"
    "?competitionId=161954&sortBy=scoreDescending&excludeNonAccessedDatasources=true"
)


def log(msg: str) -> None:
    print(f"[harvest {time.strftime('%H:%M:%S')}] {msg}", flush=True)


def free_disk_gb(path: Path) -> float:
    usage = shutil.disk_usage(path)
    return usage.free / (1024 ** 3)


def make_web_session() -> Tuple[requests.Session, Optional[str]]:
    """Create a browser-like Kaggle session with XSRF token for internal RPCs."""
    sess = requests.Session()
    sess.headers.update(
        {
            "User-Agent": (
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            ),
            "Accept": "application/json, text/plain, */*",
            "Referer": TARGET_CODE_URL,
        }
    )
    xsrf = None
    try:
        resp = sess.get(TARGET_CODE_URL, timeout=30)
        log(f"Initial GET {TARGET_CODE_URL} -> HTTP {resp.status_code}")
        xsrf = sess.cookies.get("XSRF-TOKEN")
        if xsrf:
            xsrf = urllib.parse.unquote(xsrf)
            sess.headers["X-XSRF-TOKEN"] = xsrf
    except Exception as exc:
        log(f"Warning: initial web session GET failed: {exc}")
    return sess, xsrf


def fetch_web_kernels_list(sess: requests.Session) -> Dict[str, Any]:
    """Query Kaggle's exact internal ListKernels RPC matching the competition Code tab."""
    rpc_url = "https://www.kaggle.com/api/i/kernels.KernelsService/ListKernels"
    payloads = [
        {
            "kernelFilterCriteria": {
                "search": "",
                "listRequest": {
                    "competitionId": COMPETITION_ID,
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
            "kernelFilterCriteria": {
                "listRequest": {
                    "competitionId": COMPETITION_ID,
                    "sortBy": "SCORE_DESCENDING",
                    "pageSize": 50,
                    "page": 1,
                    "excludeNonAccessedDatasources": True,
                }
            }
        },
        {
            "competitionId": COMPETITION_ID,
            "sortBy": "SCORE_DESCENDING",
            "pageSize": 50,
            "page": 1,
            "excludeNonAccessedDatasources": True,
        },
    ]

    attempts = []
    for idx, payload in enumerate(payloads):
        try:
            r = sess.post(rpc_url, json=payload, timeout=30)
            entry: Dict[str, Any] = {
                "attempt": idx,
                "status_code": r.status_code,
            }
            try:
                data = r.json()
                entry["json"] = data
                if r.status_code == 200 and isinstance(data, dict) and data.get("kernels"):
                    log(
                        f"Web RPC ListKernels succeeded on attempt {idx}: "
                        f"{len(data['kernels'])} kernels returned"
                    )
                    return {"success": True, "data": data, "attempts": attempts + [entry]}
            except Exception:
                entry["text_head"] = r.text[:500]
            attempts.append(entry)
        except Exception as exc:
            attempts.append({"attempt": idx, "error": str(exc)})

    return {"success": False, "attempts": attempts}


def fetch_web_leaderboard(sess: requests.Session) -> Dict[str, Any]:
    """Query Kaggle web RPC for public leaderboard top entries."""
    rpc_url = "https://www.kaggle.com/api/i/competitions.LeaderboardService/GetLeaderboard"
    payloads = [
        {"competitionId": COMPETITION_ID, "leaderboardMode": "DEFAULT", "limit": 50},
        {"competitionId": COMPETITION_ID},
    ]
    for payload in payloads:
        try:
            r = sess.post(rpc_url, json=payload, timeout=30)
            if r.status_code == 200:
                return {"status_code": 200, "data": r.json()}
        except Exception:
            pass
    return {"status_code": None, "data": None}


def serialize_sdk_kernel(k: Any) -> Dict[str, Any]:
    if hasattr(k, "to_dict"):
        try:
            return k.to_dict()
        except Exception:
            pass
    out = {}
    for attr in [
        "id",
        "ref",
        "title",
        "author",
        "slug",
        "last_run_time",
        "total_votes",
        "current_version_number",
        "language",
        "kernel_type",
        "competition_data_sources",
        "dataset_data_sources",
        "kernel_data_sources",
        "model_data_sources",
    ]:
        val = getattr(k, attr, None)
        if val is not None:
            out[attr] = str(val) if not isinstance(val, (int, float, bool, list, dict, str)) else val
    return out


def fetch_sdk_kernels_list(api: Optional[Any]) -> List[Dict[str, Any]]:
    """List competition kernels sorted by scoreDescending via KaggleApi or anonymous KaggleClient."""
    results: List[Dict[str, Any]] = []
    seen: Set[str] = set()
    try:
        if api is not None:
            for page in (1, 2, 3):
                batch = api.kernels_list(
                    competition=COMPETITION_SLUG,
                    sort_by="scoreDescending",
                    page=page,
                    page_size=50,
                )
                if not batch:
                    break
                for k in batch:
                    if k is None:
                        continue
                    d = serialize_sdk_kernel(k)
                    ref = d.get("ref") or ""
                    if ref and ref not in seen:
                        seen.add(ref)
                        results.append(d)
                if len(batch) < 50:
                    break
        else:
            from kagglesdk.kaggle_client import KaggleClient
            from kagglesdk.kernels.types.kernels_api_service import ApiListKernelsRequest

            with KaggleClient() as client:
                for page in (1, 2):
                    req = ApiListKernelsRequest()
                    req.competition = COMPETITION_SLUG
                    req.sort_by = "scoreDescending"
                    req.page = page
                    req.page_size = 50
                    resp = client.kernels.kernels_api_client.list_kernels(req)
                    batch = resp.kernels or []
                    for k in batch:
                        if k is None:
                            continue
                        d = serialize_sdk_kernel(k)
                        ref = d.get("ref") or ""
                        if ref and ref not in seen:
                            seen.add(ref)
                            results.append(d)
                    if len(batch) < 50:
                        break
    except Exception as exc:
        log(f"Warning: SDK kernels_list failed: {exc}")
    log(f"SDK kernels_list returned {len(results)} unique kernels")
    return results


def extract_ref_and_versions_from_web_item(item: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize a kernel entry from Kaggle's web ListKernels RPC."""
    script_url = item.get("scriptUrl") or ""
    # scriptUrl typically looks like "/code/owner/slug" or "/owner/slug"
    parts = [p for p in script_url.strip("/").split("/") if p]
    if len(parts) >= 3 and parts[0] == "code":
        ref = f"{parts[1]}/{parts[2]}"
    elif len(parts) >= 2:
        ref = f"{parts[-2]}/{parts[-1]}"
    else:
        author = (item.get("author") or {}).get("userName") or item.get("ownerUserName") or ""
        slug = item.get("slug") or item.get("scriptSlug") or ""
        ref = f"{author}/{slug}".strip("/")

    best_score = item.get("bestPublicScore")
    pinned_version = (
        item.get("pinnedVersionNumber")
        or item.get("bestPublicScoreVersionNumber")
        or item.get("medalVersionNumber")
    )
    current_version = item.get("currentVersionNumber") or item.get("lastRunVersionNumber")
    return {
        "ref": ref,
        "title": item.get("title"),
        "best_public_score": best_score,
        "pinned_version": pinned_version,
        "current_version": current_version,
        "script_version_id": item.get("scriptVersionId"),
        "total_votes": item.get("totalVotes"),
        "raw": item,
    }


def pull_kernel_version_fallback_client(
    ref: str, target_dir: Path, version: Optional[int] = None
) -> Dict[str, Any]:
    """Pull kernel source + metadata + outputs + logs using KaggleClient directly (works with or without KaggleApi)."""
    from kagglesdk.kaggle_client import KaggleClient
    from kagglesdk.kernels.types.kernels_api_service import (
        ApiGetKernelRequest,
        ApiListKernelSessionOutputRequest,
    )

    owner, slug = ref.split("/", 1)
    v_label = f"v{version}" if version is not None else None
    target_dir.mkdir(parents=True, exist_ok=True)
    out_dir = target_dir / "outputs"
    out_dir.mkdir(parents=True, exist_ok=True)

    summary: Dict[str, Any] = {
        "ref": ref,
        "version": version,
        "source_file": None,
        "metadata_file": None,
        "output_files": [],
        "log_file": None,
        "errors": [],
    }

    api_token = os.environ.get("KAGGLE_API_TOKEN") or None
    username = os.environ.get("KAGGLE_USERNAME") or None
    key = os.environ.get("KAGGLE_KEY") or None

    with KaggleClient(username=username, password=key, api_token=api_token) as client:
        # 1. Source & metadata
        try:
            req = ApiGetKernelRequest()
            req.user_name = owner
            req.kernel_slug = slug
            if v_label:
                req.version_label = v_label
            resp = client.kernels.kernels_api_client.get_kernel(req)
            blob = resp.blob
            meta = resp.metadata
            ext = ".ipynb" if (blob.kernel_type or "").lower() == "notebook" else ".py"
            code_filename = f"{blob.slug or slug}{ext}"
            code_path = target_dir / code_filename
            code_path.write_text(blob.source or "", encoding="utf-8")
            summary["source_file"] = str(code_path)

            meta_dict = {
                "id": meta.ref,
                "id_no": meta.id,
                "title": meta.title,
                "code_file": code_filename,
                "language": meta.language,
                "kernel_type": meta.kernel_type,
                "is_private": meta.is_private,
                "enable_gpu": meta.enable_gpu,
                "enable_tpu": meta.enable_tpu,
                "enable_internet": meta.enable_internet,
                "current_version_number": meta.current_version_number,
                "dataset_sources": list(meta.dataset_data_sources or []),
                "kernel_sources": list(meta.kernel_data_sources or []),
                "competition_sources": list(meta.competition_data_sources or []),
                "model_sources": list(meta.model_data_sources or []),
                "docker_image": meta.docker_image,
                "machine_shape": meta.machine_shape,
            }
            meta_path = target_dir / "kernel-metadata.json"
            meta_path.write_text(json.dumps(meta_dict, indent=2), encoding="utf-8")
            summary["metadata_file"] = str(meta_path)
            summary["metadata"] = meta_dict
        except Exception as exc:
            summary["errors"].append(f"get_kernel({ref}, v={v_label}): {exc}")

        # 2. Outputs & execution logs (paginated)
        try:
            page_token = None
            saved_log = False
            while True:
                oreq = ApiListKernelSessionOutputRequest()
                oreq.user_name = owner
                oreq.kernel_slug = slug
                if v_label:
                    oreq.version_label = v_label
                oreq.page_size = 100
                if page_token:
                    oreq.page_token = page_token
                oresp = client.kernels.kernels_api_client.list_kernel_session_output(oreq)

                if oresp.log and not saved_log:
                    log_path = out_dir / f"{slug}.log"
                    log_path.write_text(oresp.log, encoding="utf-8")
                    summary["log_file"] = str(log_path)
                    saved_log = True

                for item in oresp.files or []:
                    rel_name = (item.file_name or "").lstrip("/")
                    if not rel_name or ".." in Path(rel_name).parts:
                        continue
                    dest = out_dir / rel_name
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    try:
                        with requests.get(item.url, stream=True, timeout=300) as dl:
                            dl.raise_for_status()
                            with open(dest, "wb") as fh:
                                for chunk in dl.iter_content(chunk_size=1024 * 1024):
                                    if chunk:
                                        fh.write(chunk)
                        summary["output_files"].append(
                            {"file": rel_name, "size": dest.stat().st_size}
                        )
                    except Exception as dl_exc:
                        summary["errors"].append(f"download_output({rel_name}): {dl_exc}")

                page_token = oresp.next_page_token
                if not page_token:
                    break
        except Exception as exc:
            summary["errors"].append(f"list_kernel_session_output({ref}, v={v_label}): {exc}")

    return summary


def download_dataset_source(
    api: Optional[Any], dataset_ref: str, dest_dir: Path
) -> Dict[str, Any]:
    """Download and unzip an input Kaggle dataset attached to a notebook."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    info: Dict[str, Any] = {"dataset": dataset_ref, "files": [], "errors": []}
    if free_disk_gb(dest_dir) < 2.0:
        info["errors"].append("Skipped dataset download: < 2.0 GB free disk space")
        return info

    # Method 1: KaggleApi
    downloaded = False
    if api is not None:
        try:
            api.dataset_download_files(dataset_ref, path=str(dest_dir), force=True, quiet=True, unzip=True)
            downloaded = True
        except Exception as exc:
            info["errors"].append(f"api.dataset_download_files: {exc}")

    # Method 2: kaggle CLI (allows anonymous dataset download!)
    if not downloaded:
        try:
            proc = subprocess.run(
                ["kaggle", "datasets", "download", "-d", dataset_ref, "-p", str(dest_dir), "--unzip", "-q"],
                capture_output=True,
                text=True,
                timeout=600,
            )
            if proc.returncode == 0:
                downloaded = True
            else:
                info["errors"].append(f"cli datasets download rc={proc.returncode}: {proc.stderr[:300]}")
        except Exception as exc:
            info["errors"].append(f"cli datasets download: {exc}")

    # Method 3: kagglehub
    if not downloaded:
        try:
            import kagglehub

            hub_path = Path(kagglehub.dataset_download(dataset_ref))
            if hub_path.exists():
                for item in hub_path.rglob("*"):
                    if item.is_file():
                        rel = item.relative_to(hub_path)
                        target = dest_dir / rel
                        target.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(item, target)
                downloaded = True
        except Exception as exc:
            info["errors"].append(f"kagglehub.dataset_download: {exc}")

    info["downloaded"] = downloaded
    for p in sorted(dest_dir.rglob("*")):
        if p.is_file():
            info["files"].append({"path": str(p.relative_to(dest_dir)), "size": p.stat().st_size})
    return info


def download_competition_data(api: Optional[Any], dest_dir: Path) -> Dict[str, Any]:
    """Download official competition verifiers and sample_submission."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    info: Dict[str, Any] = {"competition": COMPETITION_SLUG, "downloaded": False, "files": [], "errors": []}

    if api is not None:
        try:
            api.competition_download_files(COMPETITION_SLUG, path=str(dest_dir), force=True, quiet=False)
            for zf in list(dest_dir.glob("*.zip")):
                log(f"Unzipping competition archive {zf.name} ({zf.stat().st_size} bytes)")
                with zipfile.ZipFile(zf, "r") as z:
                    z.extractall(dest_dir)
                zf.unlink()
            info["downloaded"] = True
        except Exception as exc:
            info["errors"].append(f"api.competition_download_files: {exc}")

    if not info["downloaded"]:
        try:
            import kagglehub

            hub_path = Path(kagglehub.competition_download(COMPETITION_SLUG))
            if hub_path.exists():
                for item in hub_path.rglob("*"):
                    if item.is_file():
                        rel = item.relative_to(hub_path)
                        target = dest_dir / rel
                        target.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(item, target)
                info["downloaded"] = True
        except Exception as exc:
            info["errors"].append(f"kagglehub.competition_download: {exc}")

    for p in sorted(dest_dir.rglob("*")):
        if p.is_file():
            info["files"].append({"path": str(p.relative_to(dest_dir)), "size": p.stat().st_size})
    return info


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", type=Path, default=Path("/tmp/harvest_out"))
    parser.add_argument("--top-k", type=int, default=10)
    args = parser.parse_args()

    out_dir: Path = args.out_dir.resolve()
    manifests_dir = out_dir / "manifests"
    notebooks_dir = out_dir / "notebooks"
    competition_dir = out_dir / "competition"
    inputs_dir = out_dir / "inputs"
    for d in (manifests_dir, notebooks_dir, competition_dir, inputs_dir):
        d.mkdir(parents=True, exist_ok=True)

    log(f"Starting Kaggle harvest into {out_dir} (free disk: {free_disk_gb(out_dir):.2f} GB)")

    # 1. Authenticate
    api, auth_info = get_kaggle_api()
    (manifests_dir / "auth_status.json").write_text(json.dumps(auth_info, indent=2), encoding="utf-8")
    log(f"Kaggle auth status: authenticated={auth_info['authenticated']}, mode={auth_info['mode_configured']}")

    # 2. Leaderboard (SDK + Web)
    sess, _ = make_web_session()
    lb_report: Dict[str, Any] = {"sdk_top": [], "web": None, "errors": []}
    if api is not None:
        try:
            subs = api.competition_leaderboard_view(COMPETITION_SLUG, page_size=50) or []
            for s in subs:
                if s is None:
                    continue
                lb_report["sdk_top"].append(
                    s.to_dict() if hasattr(s, "to_dict") else {
                        "teamId": getattr(s, "team_id", None),
                        "teamName": getattr(s, "team_name", None),
                        "submissionDate": str(getattr(s, "submission_date", "")),
                        "score": getattr(s, "score", None),
                    }
                )
            log(f"Fetched {len(lb_report['sdk_top'])} leaderboard entries via SDK")
        except Exception as exc:
            lb_report["errors"].append(f"sdk leaderboard: {exc}")
    lb_report["web"] = fetch_web_leaderboard(sess)
    (manifests_dir / "leaderboard_top50.json").write_text(
        json.dumps(lb_report, indent=2, default=str), encoding="utf-8"
    )

    # 3. List kernels sorted by scoreDescending with excludeNonAccessedDatasources=true
    web_kernels_resp = fetch_web_kernels_list(sess)
    (manifests_dir / "web_list_kernels.json").write_text(
        json.dumps(web_kernels_resp, indent=2, default=str), encoding="utf-8"
    )

    sdk_kernels = fetch_sdk_kernels_list(api)
    (manifests_dir / "sdk_list_kernels.json").write_text(
        json.dumps(sdk_kernels, indent=2, default=str), encoding="utf-8"
    )

    # Build ordered candidate list: primary = web RPC (exact URL match), secondary = SDK list
    ordered_candidates: List[Dict[str, Any]] = []
    seen_refs: Set[str] = set()

    if web_kernels_resp.get("success"):
        raw_kernels = (web_kernels_resp.get("data") or {}).get("kernels") or []
        for item in raw_kernels:
            norm = extract_ref_and_versions_from_web_item(item)
            ref = norm["ref"]
            if ref and "/" in ref and ref not in seen_refs:
                seen_refs.add(ref)
                norm["source_list"] = "web_exact_url"
                ordered_candidates.append(norm)

    for item in sdk_kernels:
        ref = item.get("ref") or ""
        if ref and "/" in ref and ref not in seen_refs:
            seen_refs.add(ref)
            ordered_candidates.append(
                {
                    "ref": ref,
                    "title": item.get("title"),
                    "best_public_score": None,
                    "pinned_version": None,
                    "current_version": item.get("current_version_number"),
                    "total_votes": item.get("total_votes"),
                    "source_list": "sdk_score_descending",
                    "raw": item,
                }
            )

    # Pull top_k + buffer (up to 15) to guarantee ALL 10 highest-scoring submissions are captured
    pull_limit = min(len(ordered_candidates), max(args.top_k + 5, 15))
    log(f"Total unique candidate kernels discovered: {len(ordered_candidates)}; pulling top {pull_limit}")

    all_dataset_sources: Set[str] = set()
    all_upstream_kernels: Set[str] = set()
    pulled_kernels_report: List[Dict[str, Any]] = []

    for idx, cand in enumerate(ordered_candidates[:pull_limit], start=1):
        ref = cand["ref"]
        safe_name = f"rank_{idx:02d}__{ref.replace('/', '__')}"
        k_root = notebooks_dir / safe_name
        log(
            f"[{idx}/{pull_limit}] Pulling {ref} "
            f"(score={cand.get('best_public_score')}, pinned_v={cand.get('pinned_version')}, cur_v={cand.get('current_version')})"
        )

        cur_summary = pull_kernel_version_fallback_client(ref, k_root / "current", version=None)
        versions_pulled = {"current": cur_summary}

        meta = cur_summary.get("metadata") or {}
        for ds in meta.get("dataset_sources") or []:
            if ds:
                all_dataset_sources.add(ds)
        for ks in meta.get("kernel_sources") or []:
            if ks:
                all_upstream_kernels.add(ks)

        pinned_v = cand.get("pinned_version")
        cur_v = cand.get("current_version") or meta.get("current_version_number")
        if pinned_v is not None and str(pinned_v) != str(cur_v):
            try:
                pv_int = int(pinned_v)
                log(f"  Also pulling pinned/best-scoring version v{pv_int} for {ref}")
                pv_summary = pull_kernel_version_fallback_client(
                    ref, k_root / f"version_{pv_int}", version=pv_int
                )
                versions_pulled[f"version_{pv_int}"] = pv_summary
                pmeta = pv_summary.get("metadata") or {}
                for ds in pmeta.get("dataset_sources") or []:
                    if ds:
                        all_dataset_sources.add(ds)
                for ks in pmeta.get("kernel_sources") or []:
                    if ks:
                        all_upstream_kernels.add(ks)
            except Exception as exc:
                log(f"  Warning pulling pinned version {pinned_v} for {ref}: {exc}")

        pulled_kernels_report.append(
            {
                "rank": idx,
                "ref": ref,
                "title": cand.get("title"),
                "best_public_score": cand.get("best_public_score"),
                "pinned_version": pinned_v,
                "current_version": cur_v,
                "source_list": cand.get("source_list"),
                "versions": versions_pulled,
            }
        )

    # 4. Recursively pull upstream kernel_sources (up to depth 3)
    pulled_upstream_refs: Set[str] = {c["ref"] for c in ordered_candidates[:pull_limit]}
    upstream_reports: List[Dict[str, Any]] = []
    frontier = set(all_upstream_kernels) - pulled_upstream_refs
    for depth in range(1, 4):
        if not frontier:
            break
        next_frontier: Set[str] = set()
        for uref in sorted(frontier):
            if "/" not in uref or uref in pulled_upstream_refs:
                continue
            log(f"[upstream depth={depth}] Pulling upstream kernel {uref}")
            pulled_upstream_refs.add(uref)
            u_dir = inputs_dir / "kernels" / uref.replace("/", "__")
            u_sum = pull_kernel_version_fallback_client(uref, u_dir, version=None)
            upstream_reports.append({"depth": depth, "ref": uref, "summary": u_sum})
            umeta = u_sum.get("metadata") or {}
            for ds in umeta.get("dataset_sources") or []:
                if ds:
                    all_dataset_sources.add(ds)
            for ks in umeta.get("kernel_sources") or []:
                if ks and ks not in pulled_upstream_refs:
                    next_frontier.add(ks)
        frontier = next_frontier

    # 5. Download official competition data (verifiers/, sample_submission/)
    log(f"Downloading official competition data ({COMPETITION_SLUG})...")
    comp_report = download_competition_data(api, competition_dir)
    log(
        f"Competition data: downloaded={comp_report['downloaded']}, "
        f"files={len(comp_report['files'])}, free_disk={free_disk_gb(out_dir):.2f} GB"
    )

    # 6. Download all referenced input datasets
    dataset_reports: List[Dict[str, Any]] = []
    for ds_ref in sorted(all_dataset_sources):
        log(f"Downloading referenced input dataset {ds_ref} (free_disk={free_disk_gb(out_dir):.2f} GB)...")
        ds_dir = inputs_dir / "datasets" / ds_ref.replace("/", "__")
        ds_rep = download_dataset_source(api, ds_ref, ds_dir)
        dataset_reports.append(ds_rep)

    master_manifest = {
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "target_url": TARGET_CODE_URL,
        "auth_authenticated": auth_info["authenticated"],
        "auth_mode": auth_info["mode_configured"],
        "top_kernels_pulled": pulled_kernels_report,
        "upstream_kernels_pulled": upstream_reports,
        "competition_data": comp_report,
        "input_datasets": dataset_reports,
    }
    (manifests_dir / "top10_manifest.json").write_text(
        json.dumps(master_manifest, indent=2, default=str), encoding="utf-8"
    )

    log("Harvest complete! Summary of top kernels:")
    for entry in pulled_kernels_report[:12]:
        cur = entry["versions"]["current"]
        log(
            f"  #{entry['rank']:02d} {entry['ref']} | score={entry['best_public_score']} "
            f"| out_files={len(cur.get('output_files', []))} | has_log={bool(cur.get('log_file'))}"
        )

    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception:
        traceback.print_exc()
        raise SystemExit(1)
