#!/usr/bin/env python3
"""Harvest official competition data + ALL 10 highest-scoring Kaggle code submissions
(notebooks, metadata, execution logs, output files, and referenced input datasets/kernels)
for `google-verifiable-quantum-circuit-compilation`.

Works both with authenticated Kaggle credentials AND anonymously via Kaggle's public
Web RPCs + kagglesdk + kagglehub.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import os
import shutil
import sys
import time
import traceback
import urllib.parse
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from kaggle_auth import get_kaggle_api  # noqa: E402

COMPETITION_SLUG = "google-verifiable-quantum-circuit-compilation"
COMPETITION_ID = 161954

RAW_DIR = REPO_ROOT / "raw_downloads"
ARCHIVE_DIR = REPO_ROOT / "kaggle_archive"
CAS_DIR = ARCHIVE_DIR / "cas"

MAX_TOTAL_CAS_BYTES = 55 * 1024 * 1024  # 55 MB compressed budget in Git
MAX_SINGLE_TEXT_BYTES = 2 * 1024 * 1024  # 2 MB per text/code/log file

TEXT_EXTS = {
    ".py", ".ipynb", ".json", ".md", ".txt", ".log", ".csv", ".tsv",
    ".yaml", ".yml", ".toml", ".cfg", ".ini", ".sh", ".c", ".cc",
    ".cpp", ".h", ".hpp", ".rs", ".jl", ".r", ".rmd",
}
CIRCUIT_EXTS = {".kmb", ".kmx", ".npz", ".npy"}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def current_cas_bytes() -> int:
    if not CAS_DIR.exists():
        return 0
    return sum(p.stat().st_size for p in CAS_DIR.iterdir() if p.is_file())


def store_in_cas(file_path: Path, ext_override: Optional[str] = None) -> Dict[str, Any]:
    """Store binary circuit/npz file in gzip-compressed CAS if within budget."""
    CAS_DIR.mkdir(parents=True, exist_ok=True)
    digest = sha256_file(file_path)
    raw_size = file_path.stat().st_size
    ext = (ext_override or file_path.suffix or ".bin").lower()
    cas_name = f"{digest[:24]}{ext}.gz"
    cas_path = CAS_DIR / cas_name

    if cas_path.exists():
        return {
            "sha256": digest,
            "raw_size": raw_size,
            "cas_file": f"cas/{cas_name}",
            "cas_gz_size": cas_path.stat().st_size,
            "stored": True,
        }

    if current_cas_bytes() >= MAX_TOTAL_CAS_BYTES:
        return {
            "sha256": digest,
            "raw_size": raw_size,
            "cas_file": None,
            "stored": False,
            "reason": "cas_budget_reached",
        }

    tmp_gz = cas_path.with_suffix(".gz.tmp")
    with file_path.open("rb") as src, gzip.open(tmp_gz, "wb", compresslevel=6) as dst:
        shutil.copyfileobj(src, dst)

    gz_size = tmp_gz.stat().st_size
    if current_cas_bytes() + gz_size > MAX_TOTAL_CAS_BYTES:
        tmp_gz.unlink(missing_ok=True)
        return {
            "sha256": digest,
            "raw_size": raw_size,
            "cas_file": None,
            "stored": False,
            "reason": "file_exceeds_remaining_cas_budget",
        }

    tmp_gz.replace(cas_path)
    return {
        "sha256": digest,
        "raw_size": raw_size,
        "cas_file": f"cas/{cas_name}",
        "cas_gz_size": gz_size,
        "stored": True,
    }


def inspect_kmb_or_npz(file_path: Path) -> Dict[str, Any]:
    """Safely inspect circuit stats with kickmix or array metadata with numpy."""
    suffix = file_path.suffix.lower()
    info: Dict[str, Any] = {}
    try:
        if suffix in (".kmb", ".kmx"):
            import kickmix

            circ = kickmix.Circuit.from_file(str(file_path))
            info["num_qubits"] = int(getattr(circ, "num_qubits", -1))
            if hasattr(circ, "num_bits"):
                val = getattr(circ, "num_bits")
                info["num_bits"] = int(val() if callable(val) else val)
            if hasattr(circ, "operation_statistics"):
                st = circ.operation_statistics
                st_obj = st() if callable(st) else st
                stats_dict = {}
                for a in ("num_instructions", "num_toffoli_like", "num_t_like", "num_non_clifford", "num_z_pow"):
                    if hasattr(st_obj, a):
                        v = getattr(st_obj, a)
                        stats_dict[a] = int(v() if callable(v) else v)
                info["op_stats"] = stats_dict
        elif suffix == ".npz":
            import numpy as np

            with np.load(file_path, allow_pickle=False) as data:
                arrays = {}
                for k in data.files:
                    arr = data[k]
                    arrays[k] = {"shape": list(arr.shape), "dtype": str(arr.dtype)}
                info["npz_arrays"] = arrays
    except Exception as e:
        info["inspect_error"] = str(e)
    return info


def archive_directory_tree(
    raw_root: Path,
    dest_root: Path,
    unpack_nested_zips: bool = True,
) -> List[Dict[str, Any]]:
    """Walk `raw_root`, copy text/code/logs to `dest_root`, and store circuits/npz in CAS."""
    dest_root.mkdir(parents=True, exist_ok=True)
    manifest: List[Dict[str, Any]] = []
    if not raw_root.exists():
        return manifest

    for p in sorted(raw_root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(raw_root).as_posix()
        ext = p.suffix.lower()
        size = p.stat().st_size
        digest = sha256_file(p)
        entry: Dict[str, Any] = {
            "rel_path": rel,
            "size": size,
            "sha256": digest,
        }

        if ext in TEXT_EXTS and size <= MAX_SINGLE_TEXT_BYTES:
            out_p = dest_root / rel
            out_p.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, out_p)
            entry["archived_at"] = str(out_p.relative_to(ARCHIVE_DIR))
        elif ext in CIRCUIT_EXTS:
            cas_res = store_in_cas(p)
            entry.update(cas_res)
            entry.update(inspect_kmb_or_npz(p))
        elif unpack_nested_zips and ext == ".zip" and size <= 300 * 1024 * 1024:
            zip_members: List[Dict[str, Any]] = []
            try:
                with zipfile.ZipFile(p, "r") as zf:
                    extract_tmp = RAW_DIR / "_tmp_zip_extract"
                    shutil.rmtree(extract_tmp, ignore_errors=True)
                    extract_tmp.mkdir(parents=True, exist_ok=True)
                    for zi in zf.infolist():
                        if zi.is_dir():
                            continue
                        mname = zi.filename.replace("\\", "/").lstrip("/")
                        if ".." in mname.split("/"):
                            continue
                        mext = Path(mname).suffix.lower()
                        target_f = extract_tmp / mname
                        target_f.parent.mkdir(parents=True, exist_ok=True)
                        with zf.open(zi) as src, target_f.open("wb") as dst:
                            shutil.copyfileobj(src, dst)
                        m_entry: Dict[str, Any] = {
                            "member": mname,
                            "size": target_f.stat().st_size,
                            "sha256": sha256_file(target_f),
                        }
                        if mext in CIRCUIT_EXTS:
                            m_entry.update(store_in_cas(target_f))
                            m_entry.update(inspect_kmb_or_npz(target_f))
                        elif mext in TEXT_EXTS and target_f.stat().st_size <= MAX_SINGLE_TEXT_BYTES:
                            out_p = dest_root / f"{rel}__unpacked" / mname
                            out_p.parent.mkdir(parents=True, exist_ok=True)
                            shutil.copy2(target_f, out_p)
                            m_entry["archived_at"] = str(out_p.relative_to(ARCHIVE_DIR))
                        zip_members.append(m_entry)
                    shutil.rmtree(extract_tmp, ignore_errors=True)
            except Exception as e:
                entry["zip_error"] = str(e)
            entry["zip_members"] = zip_members

        manifest.append(entry)

    (dest_root / "files_manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    return manifest


class KaggleWebSession:
    """Maintains an XSRF-enabled session for Kaggle's public JSON RPC endpoints."""

    def __init__(self) -> None:
        self.sess = requests.Session()
        self.ua = (
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        )
        self.page_url = (
            f"https://www.kaggle.com/competitions/{COMPETITION_SLUG}/code"
            f"?competitionId={COMPETITION_ID}&sortBy=scoreDescending&excludeNonAccessedDatasources=true"
        )
        resp = self.sess.get(
            self.page_url,
            headers={"User-Agent": self.ua, "Accept": "text/html,application/xhtml+xml,*/*;q=0.8"},
            timeout=30,
        )
        self.init_status = resp.status_code
        xsrf = self.sess.cookies.get("XSRF-TOKEN") or self.sess.cookies.get("CSRF-TOKEN") or ""
        self.xsrf = urllib.parse.unquote(xsrf)

    def post_rpc(self, service_method: str, payload: Dict[str, Any]) -> requests.Response:
        url = f"https://www.kaggle.com/api/i/{service_method}"
        headers = {
            "User-Agent": self.ua,
            "Accept": "application/json",
            "Content-Type": "application/json",
            "X-XSRF-TOKEN": self.xsrf,
            "Referer": self.page_url,
            "Origin": "https://www.kaggle.com",
        }
        return self.sess.post(url, headers=headers, json=payload, timeout=45)


def fetch_web_rpc_kernels(web: KaggleWebSession) -> Dict[str, Any]:
    payloads = [
        {
            "kernelFilterCriteria": {
                "search": "",
                "listRequest": {
                    "competitionId": COMPETITION_ID,
                    "sortBy": "SCORE_DESCENDING",
                    "pageSize": 50,
                    "page": 1,
                    "excludeResultsFilesOutputs": False,
                    "wantOutputFiles": False,
                    "after": "",
                    "hasCompetitionSubmission": False,
                    "excludeNonAccessedDatasources": True,
                },
            },
            "detailFilterCriteria": {
                "deletedAccessBehavior": "RETURN_NOTHING",
                "unauthorizedAccessBehavior": "RETURN_NOTHING",
                "excludeResultsFilesOutputs": False,
                "wantOutputFiles": False,
                "maxIds": 50,
                "kernelIds": [],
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
    ]

    attempts = []
    for idx, pl in enumerate(payloads):
        try:
            r = web.post_rpc("kernels.KernelsService/ListKernels", pl)
            if r.status_code == 200:
                data = r.json()
                if isinstance(data, dict) and data.get("kernels"):
                    return {"ok": True, "payload_index": idx, "data": data}
                attempts.append({"idx": idx, "status": r.status_code, "body": r.text[:500]})
            else:
                attempts.append({"idx": idx, "status": r.status_code, "body": r.text[:500]})
        except Exception as e:
            attempts.append({"idx": idx, "error": str(e)})

    return {"ok": False, "get_status": web.init_status, "attempts": attempts}


def fetch_web_leaderboard(web: KaggleWebSession) -> Dict[str, Any]:
    for pl in (
        {"competitionId": COMPETITION_ID, "leaderboardMode": "DEFAULT", "limit": 50},
        {"competitionId": COMPETITION_ID},
    ):
        try:
            r = web.post_rpc("competitions.LeaderboardService/GetLeaderboard", pl)
            if r.status_code == 200:
                return {"ok": True, "data": r.json()}
        except Exception:
            pass
    return {"ok": False}


def pull_kernel_source_and_metadata(
    api: Any,
    web: KaggleWebSession,
    kernel_ref: str,
    dest_dir: Path,
    script_version_id: Optional[int] = None,
) -> Dict[str, Any]:
    """Pull notebook/script source + metadata using SDK first, then Web RPC fallback."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    try:
        api.kernels_pull(kernel_ref, path=str(dest_dir), metadata=True, quiet=True)
        mf = dest_dir / "kernel-metadata.json"
        if mf.exists():
            return {"method": "sdk", "metadata": json.loads(mf.read_text(encoding="utf-8"))}
    except Exception as sdk_err:
        print(f"    [pull fallback] SDK pull for {kernel_ref} returned: {sdk_err}")

    # Fallback 1: Web RPC GetKernel / GetKernelBlob
    parts = [p for p in kernel_ref.strip("/").split("/") if p]
    owner, slug = parts[0], parts[1]
    ver_num = int(parts[2]) if len(parts) >= 3 and parts[2].isdigit() else None

    for svc, pl in [
        ("kernels.KernelsService/GetKernel", {"userName": owner, "kernelSlug": slug}),
        ("kernels.KernelsService/GetKernelBlob", {"scriptVersionId": script_version_id}) if script_version_id else ("", {}),
    ]:
        if not svc:
            continue
        try:
            r = web.post_rpc(svc, pl)
            if r.status_code == 200:
                data = r.json()
                (dest_dir / "web_kernel_response.json").write_text(
                    json.dumps(data, indent=2), encoding="utf-8"
                )
                blob = data.get("blob") or data
                source_txt = blob.get("source")
                if isinstance(source_txt, str) and source_txt:
                    ext = ".ipynb" if "notebook" in str(blob.get("kernelType", "notebook")).lower() else ".py"
                    (dest_dir / f"{slug}{ext}").write_text(source_txt, encoding="utf-8")
                return {"method": f"web_rpc:{svc}", "metadata": data.get("metadata") or data}
        except Exception:
            pass

    # Fallback 2: Direct scriptcontent download if scriptVersionId known
    if script_version_id:
        try:
            dl_url = f"https://www.kaggle.com/kernels/scriptcontent/{script_version_id}/download"
            r = web.sess.get(dl_url, headers={"User-Agent": web.ua}, timeout=45)
            if r.status_code == 200 and r.content:
                txt = r.text
                ext = ".ipynb" if txt.lstrip().startswith("{") and '"cells"' in txt[:2000] else ".py"
                (dest_dir / f"{slug}{ext}").write_text(txt, encoding="utf-8")
                return {"method": "scriptcontent_download", "metadata": {}}
        except Exception:
            pass

    return {"method": "failed", "metadata": {}}


def download_kernel_outputs_and_logs(
    api: Any,
    web: KaggleWebSession,
    kernel_ref: str,
    target_dir: Path,
    version_num: Optional[int] = None,
    script_version_id: Optional[int] = None,
) -> Dict[str, Any]:
    """Download ALL output files + execution logs via SDK, kagglehub, and Web RPC fallbacks."""
    from kagglesdk.kernels.types.kernels_api_service import ApiListKernelSessionOutputRequest

    target_dir.mkdir(parents=True, exist_ok=True)
    owner_slug, kernel_slug, parsed_ver = api.parse_kernel_string(kernel_ref)
    ver_to_use = str(version_num) if version_num is not None else parsed_ver

    downloaded_files: List[str] = []
    log_saved = False
    methods_used: List[str] = []

    # 1. Try SDK list_kernel_session_output (gets both .log and .files signed URLs)
    try:
        page_token: Optional[str] = None
        page_idx = 0
        while True:
            with api.build_kaggle_client() as kaggle_client:
                req = ApiListKernelSessionOutputRequest()
                req.user_name = owner_slug
                req.kernel_slug = kernel_slug
                if ver_to_use:
                    req.version_label = api._kernel_version_label(str(ver_to_use))
                req.page_size = 50
                if page_token:
                    req.page_token = page_token
                resp = kaggle_client.kernels.kernels_api_client.list_kernel_session_output(req)

            if page_idx == 0 and getattr(resp, "log", None):
                log_path = target_dir / f"{kernel_slug}.log"
                log_text = resp.log
                log_path.write_text(
                    log_text if isinstance(log_text, str) else json.dumps(log_text, indent=2),
                    encoding="utf-8",
                )
                log_saved = True

            target_root = target_dir.resolve()
            for item in resp.files or []:
                rel_name = (item.file_name or "").replace("\\", "/").lstrip("/")
                if not rel_name or ".." in rel_name.split("/"):
                    continue
                out_file = (target_dir / rel_name).resolve()
                if not str(out_file).startswith(str(target_root)):
                    continue
                out_file.parent.mkdir(parents=True, exist_ok=True)
                dl_resp = requests.get(item.url, stream=True, timeout=300)
                dl_resp.raise_for_status()
                with out_file.open("wb") as f:
                    for chunk in dl_resp.iter_content(chunk_size=1024 * 1024):
                        if chunk:
                            f.write(chunk)
                downloaded_files.append(rel_name)

            page_token = getattr(resp, "next_page_token", None) or None
            page_idx += 1
            if not page_token:
                break
        methods_used.append("sdk_list_kernel_session_output")
    except Exception as e:
        print(f"    [output fallback] SDK list_kernel_session_output for {kernel_ref}: {e}")

    # 2. If files empty, try kagglehub.notebook_output_download (works anonymously!)
    if not downloaded_files:
        try:
            import kagglehub

            handle = f"{owner_slug}/{kernel_slug}"
            if ver_to_use:
                handle = f"{handle}/versions/{ver_to_use}"
            kh_dir = Path(kagglehub.notebook_output_download(handle, force_download=True))
            if kh_dir.exists():
                for p in kh_dir.rglob("*"):
                    if p.is_file():
                        rel = p.relative_to(kh_dir).as_posix()
                        dst = target_dir / rel
                        dst.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(p, dst)
                        downloaded_files.append(rel)
                methods_used.append("kagglehub_notebook_output_download")
        except Exception as e:
            print(f"    [output fallback] kagglehub for {kernel_ref}: {e}")

    # 3. If log still missing, try Web RPC for kernel session log / output
    if not log_saved:
        rpc_candidates = [
            ("kernels.KernelsService/ListKernelSessionOutput", {"userName": owner_slug, "kernelSlug": kernel_slug}),
        ]
        if script_version_id:
            rpc_candidates.append(
                ("kernels.KernelsService/GetKernelSessionLog", {"kernelSessionId": script_version_id})
            )
            rpc_candidates.append(
                ("kernels.KernelsService/ListOutputFiles", {"scriptVersionId": script_version_id})
            )
        for svc, pl in rpc_candidates:
            try:
                r = web.post_rpc(svc, pl)
                if r.status_code == 200:
                    d = r.json()
                    if isinstance(d, dict):
                        lg = d.get("log") or d.get("logLines")
                        if lg:
                            (target_dir / f"{kernel_slug}.log").write_text(
                                lg if isinstance(lg, str) else json.dumps(lg, indent=2),
                                encoding="utf-8",
                            )
                            log_saved = True
                            methods_used.append(f"web_rpc:{svc}")
                            break
            except Exception:
                pass

    return {
        "kernel_ref": kernel_ref,
        "version": ver_to_use,
        "methods_used": methods_used,
        "downloaded_files": downloaded_files,
        "log_saved": log_saved,
    }


def extract_pdf_text_if_possible(pdf_path: Path, out_txt: Path) -> None:
    try:
        from pypdf import PdfReader

        reader = PdfReader(str(pdf_path))
        chunks = []
        for idx, page in enumerate(reader.pages):
            chunks.append(f"\n--- PAGE {idx + 1} ---\n" + (page.extract_text() or ""))
        out_txt.write_text("".join(chunks), encoding="utf-8")
    except Exception as e:
        out_txt.write_text(f"PDF extraction unavailable: {e}\n", encoding="utf-8")


def main() -> None:
    t0 = time.time()
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    CAS_DIR.mkdir(parents=True, exist_ok=True)

    api, auth_mode = get_kaggle_api(require_auth=False)
    web = KaggleWebSession()

    summary: Dict[str, Any] = {
        "competition": COMPETITION_SLUG,
        "competition_id": COMPETITION_ID,
        "auth_mode": auth_mode,
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "errors": [],
    }

    # 1. Leaderboard & Own Submissions
    print("=== Step 1: Fetching Leaderboard & Submission Status ===")
    lb_saved = False
    if auth_mode != "anonymous":
        try:
            lb = api.competition_leaderboard_view(COMPETITION_SLUG, page_size=50) or []
            lb_rows = [item.to_dict() if hasattr(item, "to_dict") else str(item) for item in lb if item]
            (ARCHIVE_DIR / "leaderboard_top50.json").write_text(
                json.dumps(lb_rows, indent=2, default=str), encoding="utf-8"
            )
            summary["leaderboard_count"] = len(lb_rows)
            lb_saved = bool(lb_rows)
        except Exception as e:
            summary["errors"].append(f"sdk leaderboard error: {e}")

        try:
            subs = api.competition_submissions(COMPETITION_SLUG) or []
            sub_rows = [s.to_dict() if hasattr(s, "to_dict") else str(s) for s in subs if s]
            (ARCHIVE_DIR / "my_submissions.json").write_text(
                json.dumps(sub_rows, indent=2, default=str), encoding="utf-8"
            )
        except Exception as e:
            summary["errors"].append(f"my_submissions error: {e}")

    if not lb_saved:
        web_lb = fetch_web_leaderboard(web)
        if web_lb.get("ok"):
            (ARCHIVE_DIR / "leaderboard_top50.json").write_text(
                json.dumps(web_lb["data"], indent=2, default=str), encoding="utf-8"
            )
            print("Saved public leaderboard via Web RPC.")

    # 2. Fetch Code Submissions Listing
    print("=== Step 2: Listing Score-Sorted Competition Code Submissions ===")
    web_rpc = fetch_web_rpc_kernels(web)
    (ARCHIVE_DIR / "code_list_web_rpc.json").write_text(
        json.dumps(web_rpc, indent=2, default=str), encoding="utf-8"
    )

    sdk_kernels_raw = []
    try:
        resp_sdk = api.kernels_list_with_response(
            competition=COMPETITION_SLUG,
            sort_by="scoreDescending",
            page_size=50,
        )
        for k in (resp_sdk.kernels or []):
            if k is not None:
                sdk_kernels_raw.append(k.to_dict() if hasattr(k, "to_dict") else {"ref": getattr(k, "ref", "")})
    except Exception as e:
        print(f"Note: SDK kernels_list returned: {e}")
    (ARCHIVE_DIR / "code_list_sdk.json").write_text(
        json.dumps(sdk_kernels_raw, indent=2, default=str), encoding="utf-8"
    )

    selected_kernels: List[Dict[str, Any]] = []
    seen_refs: Set[str] = set()

    if web_rpc.get("ok"):
        rpc_list = web_rpc["data"].get("kernels", [])
        print(f"Web RPC returned {len(rpc_list)} kernels (excludeNonAccessedDatasources=true).")
        for idx, k in enumerate(rpc_list[:10]):
            script_url = k.get("scriptUrl", "")
            parts = [p for p in script_url.strip("/").split("/") if p and p != "code"]
            if len(parts) >= 2:
                ref = f"{parts[0]}/{parts[1]}"
            else:
                author = (k.get("author") or {}).get("userName", "")
                slug = k.get("slug") or script_url.strip("/").split("/")[-1]
                ref = f"{author}/{slug}".strip("/")
            seen_refs.add(ref.lower())
            selected_kernels.append({
                "rank": idx + 1,
                "ref": ref,
                "title": k.get("title"),
                "best_public_score": k.get("bestPublicScore"),
                "script_version_id": k.get("scriptVersionId") or k.get("currentKernelVersionId"),
                "pinned_version": k.get("pinnedKernelVersionNumber") or k.get("bestPublicScoreVersionNumber"),
                "source_list": "web_rpc_excludeNonAccessedDatasources",
                "rpc_metadata": k,
            })

    for idx, k in enumerate(sdk_kernels_raw[:15]):
        ref = k.get("ref", "")
        if not ref or ref.lower() in seen_refs:
            continue
        if len(selected_kernels) < 10 or (idx < 10 and len(selected_kernels) < 14):
            seen_refs.add(ref.lower())
            selected_kernels.append({
                "rank": len(selected_kernels) + 1,
                "ref": ref,
                "title": k.get("title"),
                "best_public_score": k.get("bestPublicScore"),
                "script_version_id": None,
                "pinned_version": None,
                "source_list": "sdk_scoreDescending",
                "sdk_metadata": k,
            })

    (ARCHIVE_DIR / "top10_selected.json").write_text(
        json.dumps(selected_kernels, indent=2, default=str), encoding="utf-8"
    )
    print(f"Selected {len(selected_kernels)} kernels to download in full:")
    for item in selected_kernels:
        print(f"  #{item['rank']:02d}: {item['ref']} (score={item.get('best_public_score')})")

    # 3. Download Official Competition Data (when authenticated) & Metric Kernel
    print("=== Step 3: Downloading Competition Data & Metric ===")
    if auth_mode != "anonymous":
        comp_raw = RAW_DIR / "competition_data"
        comp_raw.mkdir(parents=True, exist_ok=True)
        try:
            api.competition_download_files(COMPETITION_SLUG, path=str(comp_raw), quiet=False, unzip=True)
            comp_zip = comp_raw / f"{COMPETITION_SLUG}.zip"
            if comp_zip.exists():
                with zipfile.ZipFile(comp_zip, "r") as zf:
                    zf.extractall(comp_raw)
                comp_zip.unlink()
            comp_arch = ARCHIVE_DIR / "competition_data"
            comp_arch.mkdir(parents=True, exist_ok=True)
            for pdf in comp_raw.rglob("*.pdf"):
                extract_pdf_text_if_possible(pdf, comp_arch / f"{pdf.stem}.txt")
            archive_directory_tree(comp_raw, comp_arch, unpack_nested_zips=False)
        except Exception as e:
            summary["errors"].append(f"competition_download_files: {e}")

    try:
        metric_raw = RAW_DIR / "metric_kernel"
        pull_kernel_source_and_metadata(api, web, "metric/google-quantum-ai-metric", metric_raw)
        archive_directory_tree(metric_raw, ARCHIVE_DIR / "metric", unpack_nested_zips=False)
    except Exception as e:
        print(f"Note: metric kernel pull returned: {e}")

    # 4. Download ALL Top-10+ Kernels (Notebooks, Metadata, Outputs, Logs)
    print("=== Step 4: Downloading Top-10 Submissions (Source + Outputs + Logs) ===")
    discovered_datasets: Set[str] = set()
    discovered_upstream_kernels: Set[str] = set()
    downloaded_kernel_refs: Set[str] = set()

    def _collect_datasources(meta_obj: Dict[str, Any], rpc_obj: Dict[str, Any]) -> None:
        for ds in (meta_obj.get("dataset_sources") or meta_obj.get("datasetDataSources") or []):
            if isinstance(ds, str) and ds:
                discovered_datasets.add(ds)
        for ks in (meta_obj.get("kernel_sources") or meta_obj.get("kernelDataSources") or []):
            if isinstance(ks, str) and ks:
                discovered_upstream_kernels.add(ks)
        for ds_item in (rpc_obj.get("dataSources") or []):
            if isinstance(ds_item, dict):
                url_s = str(ds_item.get("sourceUrl") or ds_item.get("url") or "").strip("/")
                if url_s.startswith("datasets/"):
                    discovered_datasets.add(url_s.replace("datasets/", "", 1))
                elif url_s.startswith("code/"):
                    discovered_upstream_kernels.add(url_s.replace("code/", "", 1))

    top10_summary = []
    for item in selected_kernels:
        rank = item["rank"]
        ref = item["ref"]
        svid = item.get("script_version_id")
        safe_slug = ref.replace("/", "__")
        print(f"--> Downloading #{rank:02d}: {ref} (score={item.get('best_public_score')})")

        k_raw = RAW_DIR / "top10" / f"rank_{rank:02d}_{safe_slug}"
        k_arch = ARCHIVE_DIR / "top10" / f"rank_{rank:02d}_{safe_slug}"
        k_arch.mkdir(parents=True, exist_ok=True)
        (k_arch / "listing_info.json").write_text(json.dumps(item, indent=2, default=str), encoding="utf-8")

        k_record: Dict[str, Any] = {"rank": rank, "ref": ref, "score": item.get("best_public_score")}
        downloaded_kernel_refs.add(ref.lower())

        # 4a. Pull source + metadata
        src_raw = k_raw / "source"
        try:
            pull_res = pull_kernel_source_and_metadata(api, web, ref, src_raw, script_version_id=svid)
            k_record["pull_method"] = pull_res.get("method")
            meta = pull_res.get("metadata") or {}
            _collect_datasources(meta, item.get("rpc_metadata") or {})
            archive_directory_tree(src_raw, k_arch / "source", unpack_nested_zips=False)
        except Exception as e:
            err = f"pull failed for {ref}: {e}"
            print("  ", err)
            k_record["pull_error"] = err
            summary["errors"].append(err)

        # 4b. Download outputs + logs
        out_raw = k_raw / "output"
        try:
            out_info = download_kernel_outputs_and_logs(api, web, ref, out_raw, script_version_id=svid)
            k_record["output_info"] = out_info
            archive_directory_tree(out_raw, k_arch / "output", unpack_nested_zips=True)
        except Exception as e:
            err = f"outputs/logs failed for {ref}: {e}"
            print("  ", err)
            k_record["output_error"] = err
            summary["errors"].append(err)

        # 4c. Pinned version if distinct
        rpc_meta = item.get("rpc_metadata") or {}
        pinned_ver = (
            item.get("pinned_version")
            or rpc_meta.get("bestPublicScoreVersionNumber")
            or rpc_meta.get("versionNumber")
        )
        if pinned_ver is not None:
            try:
                pver_int = int(pinned_ver)
                vsrc_raw = k_raw / f"source_v{pver_int}"
                pull_kernel_source_and_metadata(api, web, f"{ref}/{pver_int}", vsrc_raw)
                archive_directory_tree(vsrc_raw, k_arch / f"source_v{pver_int}", unpack_nested_zips=False)

                vout_raw = k_raw / f"output_v{pver_int}"
                vout_info = download_kernel_outputs_and_logs(api, web, ref, vout_raw, version_num=pver_int)
                k_record[f"output_v{pver_int}_info"] = vout_info
                archive_directory_tree(vout_raw, k_arch / f"output_v{pver_int}", unpack_nested_zips=True)
            except Exception as e:
                k_record["pinned_version_note"] = f"v{pinned_ver}: {e}"

        top10_summary.append(k_record)

    # 5. Recursively Download Referenced Upstream Kernels & Input Datasets (up to depth 3)
    print("=== Step 5: Downloading Referenced Upstream Kernels & Input Datasets ===")
    upstream_kernels_summary = []
    for depth in range(3):
        pending_k = [k for k in sorted(discovered_upstream_kernels) if k.lower() not in downloaded_kernel_refs]
        if not pending_k:
            break
        for uk in pending_k:
            downloaded_kernel_refs.add(uk.lower())
            safe_uk = uk.replace("/", "__")
            print(f"--> Upstream kernel (depth {depth + 1}): {uk}")
            uk_raw = RAW_DIR / "inputs" / "kernels" / safe_uk
            uk_arch = ARCHIVE_DIR / "inputs" / "kernels" / safe_uk
            uk_rec: Dict[str, Any] = {"ref": uk, "depth": depth + 1}
            try:
                pres = pull_kernel_source_and_metadata(api, web, uk, uk_raw / "source")
                _collect_datasources(pres.get("metadata") or {}, {})
                archive_directory_tree(uk_raw / "source", uk_arch / "source", unpack_nested_zips=False)
            except Exception as e:
                uk_rec["pull_error"] = str(e)
            try:
                uk_out = download_kernel_outputs_and_logs(api, web, uk, uk_raw / "output")
                uk_rec["output_info"] = uk_out
                archive_directory_tree(uk_raw / "output", uk_arch / "output", unpack_nested_zips=True)
            except Exception as e:
                uk_rec["output_error"] = str(e)
            upstream_kernels_summary.append(uk_rec)

    datasets_summary = []
    for ds in sorted(discovered_datasets):
        safe_ds = ds.replace("/", "__")
        print(f"--> Input dataset: {ds}")
        ds_raw = RAW_DIR / "inputs" / "datasets" / safe_ds
        ds_arch = ARCHIVE_DIR / "inputs" / "datasets" / safe_ds
        ds_raw.mkdir(parents=True, exist_ok=True)
        ds_arch.mkdir(parents=True, exist_ok=True)
        ds_rec: Dict[str, Any] = {"dataset": ds}
        downloaded_ok = False
        try:
            api.dataset_download_files(ds, path=str(ds_raw), force=False, quiet=True, unzip=True)
            downloaded_ok = any(ds_raw.rglob("*"))
            ds_rec["method"] = "sdk_dataset_download_files"
        except Exception as e:
            ds_rec["sdk_note"] = str(e)
        if not downloaded_ok:
            try:
                import kagglehub

                kh_ds = Path(kagglehub.dataset_download(ds, force_download=True))
                if kh_ds.exists():
                    for p in kh_ds.rglob("*"):
                        if p.is_file():
                            rel = p.relative_to(kh_ds).as_posix()
                            dst = ds_raw / rel
                            dst.parent.mkdir(parents=True, exist_ok=True)
                            shutil.copy2(p, dst)
                    downloaded_ok = True
                    ds_rec["method"] = "kagglehub_dataset_download"
            except Exception as e:
                ds_rec["error"] = str(e)
                summary["errors"].append(f"dataset {ds}: {e}")
        if downloaded_ok:
            archive_directory_tree(ds_raw, ds_arch, unpack_nested_zips=True)
            ds_rec["status"] = "downloaded"
        datasets_summary.append(ds_rec)

    summary["top10_downloaded"] = top10_summary
    summary["upstream_kernels"] = upstream_kernels_summary
    summary["input_datasets"] = datasets_summary
    summary["cas_total_gz_bytes"] = current_cas_bytes()
    summary["elapsed_seconds"] = round(time.time() - t0, 2)

    (ARCHIVE_DIR / "harvest_summary.json").write_text(
        json.dumps(summary, indent=2, default=str), encoding="utf-8"
    )
    print(f"=== Harvest Complete in {summary['elapsed_seconds']}s | CAS={summary['cas_total_gz_bytes'] / 1e6:.2f} MB ===")


if __name__ == "__main__":
    main()
