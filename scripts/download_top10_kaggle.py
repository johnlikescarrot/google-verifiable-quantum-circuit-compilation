#!/usr/bin/env python3
"""Download and inventory the top-10 highest-scoring Kaggle notebooks for
Google Quantum AI - Verifiable Quantum Circuit Compilation (competitionId=161954).

Handles:
  - Kaggle API authentication via KAGGLE_API_TOKEN (KGAT_...), KAGGLE_USERNAME+KAGGLE_KEY,
    or KAGGLE_JSON (without ever printing or persisting secret values inside the repo).
  - Unauthenticated public fallback via Kaggle web JSON / scriptcontent endpoints.
  - Full download of source code, metadata, cell outputs, run logs, output files,
    referenced input datasets / upstream kernel outputs, competition data, and metric notebook.
  - SHA-256 deduplication across all downloaded circuits and zip archives.
  - Git-friendly mirror into `submissions/top10/` + `docs/KAGGLE_DOWNLOAD_REPORT.md` + `data/inventory.json`.
"""

from __future__ import annotations

import base64
import hashlib
import html
import json
import os
import pathlib
import re
import shutil
import stat
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from datetime import datetime, timezone
from typing import Any

COMPETITION_SLUG = "google-verifiable-quantum-circuit-compilation"
COMPETITION_ID = 161954
TARGET_URL = (
    f"https://www.kaggle.com/competitions/{COMPETITION_SLUG}/code"
    f"?competitionId={COMPETITION_ID}&sortBy=scoreDescending&excludeNonAccessedDatasources=true"
)
TOP_N = int(os.environ.get("VQCC_TOP_N", "10"))
MAX_SINGLE_DATASET_MB = int(os.environ.get("VQCC_MAX_SINGLE_DATASET_MB", "350"))
MAX_TOTAL_INPUTS_MB = int(os.environ.get("VQCC_MAX_TOTAL_INPUTS_MB", "4000"))
MAX_GIT_FILE_BYTES = int(os.environ.get("VQCC_MAX_GIT_FILE_BYTES", str(2 * 1024 * 1024)))
DOWNLOAD_INPUTS = os.environ.get("VQCC_DOWNLOAD_INPUTS", "1") == "1"
DOWNLOAD_OUTPUTS = os.environ.get("VQCC_DOWNLOAD_OUTPUTS", "1") == "1"
DOWNLOAD_COMPETITION = os.environ.get("VQCC_DOWNLOAD_COMPETITION", "1") == "1"

# Fallback snapshot observed directly from TARGET_URL in case anonymous listing fails
FALLBACK_TOP_SLUGS: list[dict[str, Any]] = [
    {"ref": "kozykappa/vqcc-33-62344-where-the-frontier-is-tight", "title": "VQCC 33.62344 | Where the Frontier Is Tight", "score": 33.62344},
    {"ref": "dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction", "title": "Quantum Circuits 21.37712 | Fused DQI Reproduction", "score": 33.62344},
    {"ref": "areebbb/qai-trim-the-loader-tune-the-circuit-33-62344", "title": "QAI | Trim the Loader, Tune the Circuit | 33.62344", "score": 33.62344},
    {"ref": "alexchilton/33-62-lb-which-circuits-survive-private-salt", "title": "33.62 LB | Which Circuits Survive Private Salt?", "score": 33.62344},
    {"ref": "ozertuu/google-quantum-ai-vqcc-33-62344-sota-apex", "title": "Google Quantum AI VQCC 33.62344 SOTA Apex", "score": 33.62344},
    {"ref": "mizeroluckygall/quantum-circuits-33-62344-one-norm-kink-refit", "title": "Quantum Circuits | 33.62344 One-Norm Kink Refit", "score": 33.62344},
    {"ref": "jinusun/vqcc-lb-33-62344-slack-step-kink-audit", "title": "VQCC | LB 33.62344 | Slack Step + Kink Audit", "score": 33.62344},
    {"ref": "goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62344", "title": "QCC | Past the One-Norm Kink | LB 33.62344", "score": 33.62344},
    {"ref": "prvsiyan/verifier-guided-quantum-circuit-optimization", "title": "Verifier-Guided Quantum Circuit Optimization", "score": 33.62343},
    {"ref": "ghazarosbarseghyan91/vqcc-eda-errors-ablation-explainability-etc", "title": "VQCC EDA, errors, ablation, explainability, etc", "score": 33.62343},
]

ROOT = pathlib.Path.cwd()
RAW_DIR = ROOT / "raw_bundle"
GIT_SUBMISSIONS_DIR = ROOT / "submissions" / "top10"
GIT_METRIC_DIR = ROOT / "submissions" / "metric"
DATA_DIR = ROOT / "data"
DOCS_DIR = ROOT / "docs"

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def safe_slug(ref: str) -> str:
    return ref.replace("/", "__").replace(" ", "_")


def format_bytes(n: int) -> str:
    val = float(n)
    for unit in ("B", "KB", "MB", "GB"):
        if val < 1024.0 or unit == "GB":
            return f"{val:.2f} {unit}" if unit != "B" else f"{int(val)} B"
        val /= 1024.0
    return f"{n} B"


def run_cmd(cmd: list[str], timeout: int = 300, cwd: pathlib.Path | None = None) -> dict[str, Any]:
    t0 = time.time()
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return {
            "ok": proc.returncode == 0,
            "returncode": proc.returncode,
            "stdout": proc.stdout[-8000:],
            "stderr": proc.stderr[-8000:],
            "elapsed_s": round(time.time() - t0, 2),
        }
    except subprocess.TimeoutExpired as exc:
        return {
            "ok": False,
            "returncode": -1,
            "stdout": (exc.stdout or "")[-4000:] if isinstance(exc.stdout, str) else "",
            "stderr": f"TIMEOUT after {timeout}s",
            "elapsed_s": round(time.time() - t0, 2),
        }
    except Exception as exc:
        return {
            "ok": False,
            "returncode": -2,
            "stdout": "",
            "stderr": f"{type(exc).__name__}: {exc}",
            "elapsed_s": round(time.time() - t0, 2),
        }


def setup_kaggle_auth() -> dict[str, Any]:
    """Configure ~/.kaggle credentials from env vars without ever exposing secret values."""
    presence = {
        "KAGGLE_USERNAME": bool(os.environ.get("KAGGLE_USERNAME", "").strip()),
        "KAGGLE_KEY": bool(os.environ.get("KAGGLE_KEY", "").strip()),
        "KAGGLE_API_TOKEN": bool(os.environ.get("KAGGLE_API_TOKEN", "").strip()),
        "KAGGLE_TOKEN": bool(os.environ.get("KAGGLE_TOKEN", "").strip()),
        "KAGGLE_JSON": bool(os.environ.get("KAGGLE_JSON", "").strip()),
    }
    kaggle_dir = pathlib.Path.home() / ".kaggle"
    kaggle_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(kaggle_dir, 0o700)

    auth_mode = "none"
    raw_json = os.environ.get("KAGGLE_JSON", "").strip()
    if raw_json:
        try:
            parsed = json.loads(raw_json)
            if isinstance(parsed, dict):
                if parsed.get("username") and parsed.get("key"):
                    os.environ.setdefault("KAGGLE_USERNAME", str(parsed["username"]))
                    os.environ.setdefault("KAGGLE_KEY", str(parsed["key"]))
                if parsed.get("token"):
                    os.environ.setdefault("KAGGLE_API_TOKEN", str(parsed["token"]))
        except Exception:
            pass

    token = os.environ.get("KAGGLE_API_TOKEN", "").strip() or os.environ.get("KAGGLE_TOKEN", "").strip()
    user = os.environ.get("KAGGLE_USERNAME", "").strip()
    key = os.environ.get("KAGGLE_KEY", "").strip()

    if token:
        os.environ["KAGGLE_API_TOKEN"] = token
        tok_path = kaggle_dir / "access_token"
        tok_path.write_text(token, encoding="utf-8")
        os.chmod(tok_path, 0o600)
        auth_mode = "bearer_token"

    if user and key:
        kj_path = kaggle_dir / "kaggle.json"
        kj_path.write_text(json.dumps({"username": user, "key": key}), encoding="utf-8")
        os.chmod(kj_path, 0o600)
        auth_mode = "username_key" if auth_mode == "none" else "both"

    cli_check = run_cmd(["kaggle", "--version"], timeout=30)
    auth_test = None
    if auth_mode != "none":
        auth_test = run_cmd(
            ["kaggle", "competitions", "files", "-c", COMPETITION_SLUG, "-v"],
            timeout=60,
        )
        # Redact any accidental credential substrings just in case
        for secret in (token, key):
            if secret and len(secret) >= 6:
                auth_test["stdout"] = auth_test["stdout"].replace(secret, "***REDACTED***")
                auth_test["stderr"] = auth_test["stderr"].replace(secret, "***REDACTED***")

    return {
        "env_presence": presence,
        "auth_mode": auth_mode,
        "kaggle_cli_version": cli_check["stdout"].strip() or cli_check["stderr"].strip(),
        "competition_files_auth_ok": bool(auth_test and auth_test["ok"]),
        "competition_files_check_msg": (
            (auth_test["stderr"] or auth_test["stdout"])[:500] if auth_test else "no credentials set"
        ),
    }


def make_api_headers() -> dict[str, str]:
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    token = os.environ.get("KAGGLE_API_TOKEN", "").strip()
    user = os.environ.get("KAGGLE_USERNAME", "").strip()
    key = os.environ.get("KAGGLE_KEY", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    elif user and key:
        b64 = base64.b64encode(f"{user}:{key}".encode("utf-8")).decode("ascii")
        headers["Authorization"] = f"Basic {b64}"
    return headers


def http_get_bytes(url: str, headers: dict[str, str] | None = None, timeout: int = 120) -> tuple[int, bytes, dict[str, str]]:
    req = urllib.request.Request(url, headers=headers or {"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read(), dict(resp.headers)
    except urllib.error.HTTPError as exc:
        body = b""
        try:
            body = exc.read()[:4096]
        except Exception:
            pass
        return exc.code, body, dict(exc.headers)
    except Exception as exc:
        return -1, str(exc).encode("utf-8", errors="replace"), {}


class KaggleWebClient:
    """Best-effort client for Kaggle's public internal JSON endpoints (with XSRF cookie)."""

    def __init__(self) -> None:
        import http.cookiejar

        self.jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))
        self.xsrf: str | None = None

    def bootstrap(self, url: str = TARGET_URL) -> str:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with self.opener.open(req, timeout=45) as resp:
                body = resp.read().decode("utf-8", errors="replace")
            for c in self.jar:
                if c.name == "XSRF-TOKEN":
                    self.xsrf = urllib.parse.unquote(c.value)
            return body
        except Exception:
            return ""

    def post_rpc(self, path: str, payload: dict[str, Any], timeout: int = 45) -> tuple[int, Any]:
        if not self.xsrf:
            self.bootstrap()
        url = f"https://www.kaggle.com/api/i/{path}"
        data = json.dumps(payload).encode("utf-8")
        headers = {
            "User-Agent": USER_AGENT,
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Origin": "https://www.kaggle.com",
            "Referer": TARGET_URL,
        }
        if self.xsrf:
            headers["X-XSRF-TOKEN"] = self.xsrf
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")
        try:
            with self.opener.open(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                return resp.status, json.loads(raw)
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", errors="replace")[:2000]
            return exc.code, {"error": raw}
        except Exception as exc:
            return -1, {"error": f"{type(exc).__name__}: {exc}"}

    def get_page(self, url: str, timeout: int = 45) -> tuple[int, str]:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with self.opener.open(req, timeout=timeout) as resp:
                return resp.status, resp.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read().decode("utf-8", errors="replace")[:2000]
        except Exception as exc:
            return -1, f"{type(exc).__name__}: {exc}"


def extract_kaggle_state(html_text: str) -> list[dict[str, Any]]:
    """Extract JSON objects embedded in Kaggle.State.push(...) script tags."""
    out: list[dict[str, Any]] = []
    for m in re.finditer(r"Kaggle\.State\.push\((\{.*?\})\);</script>", html_text, re.DOTALL):
        try:
            out.append(json.loads(m.group(1)))
        except Exception:
            pass
    return out


def discover_top_kernels(web: KaggleWebClient, auth_mode: str) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Discover the top-N kernels by scoreDescending using multiple methods."""
    diag: dict[str, Any] = {}
    candidates: list[dict[str, Any]] = []

    # Method 1: Kaggle internal web RPC (matches the exact URL filter excludeNonAccessedDatasources=true!)
    status, rpc_data = web.post_rpc(
        "kernels.KernelsService/ListKernels",
        {
            "kernelFilterCriteria": {
                "competitionId": COMPETITION_ID,
                "excludeNonAccessedDatasources": True,
                "listType": "LIST_TYPE_EVERYONE",
                "search": "",
            },
            "detailFilterCriteria": {
                "deletedAccessBehavior": "RETURN_NOTHING",
                "unauthorizedAccessBehavior": "RETURN_NOTHING",
            },
            "pageSize": 25,
            "sortBy": "SORT_BY_SCORE_DESCENDING",
        },
    )
    diag["rpc_list_status"] = status
    if status == 200 and isinstance(rpc_data, dict) and rpc_data.get("kernels"):
        diag["rpc_list_count"] = len(rpc_data["kernels"])
        for k in rpc_data["kernels"]:
            script_url = k.get("scriptUrl", "") or ""
            # e.g. /code/owner/slug
            parts = [p for p in script_url.strip("/").split("/") if p]
            if len(parts) >= 3 and parts[0] == "code":
                ref = f"{parts[1]}/{parts[2]}"
            else:
                author = (k.get("author") or {}).get("userName") or k.get("authorUserName", "")
                slug = k.get("slug") or k.get("currentUrlSlug") or ""
                ref = f"{author}/{slug}" if author and slug else ""
            if not ref:
                continue
            candidates.append(
                {
                    "ref": ref,
                    "title": k.get("title", ""),
                    "score": k.get("bestPublicScore") or k.get("publicScore") or k.get("formattedBestPublicScore"),
                    "votes": k.get("totalVotes"),
                    "comments": k.get("totalComments"),
                    "medal": k.get("medal"),
                    "last_run_time": k.get("scriptVersionDateCreated") or k.get("lastRunTime"),
                    "script_id": k.get("id"),
                    "script_version_id": k.get("scriptVersionId") or k.get("currentRunningVersionId"),
                    "language": k.get("languageName"),
                    "datasource_count": k.get("totalDataSources"),
                    "raw_rpc": k,
                    "discovery_source": "web_rpc",
                }
            )
    else:
        diag["rpc_list_error"] = str(rpc_data)[:400]

    # Method 2: Kaggle v1 REST API (if authenticated or public)
    api_url = (
        f"https://www.kaggle.com/api/v1/kernels/list"
        f"?competition={urllib.parse.quote(COMPETITION_SLUG)}"
        f"&sortBy=scoreDescending&pageSize=25"
    )
    a_status, a_body, _ = http_get_bytes(api_url, headers=make_api_headers(), timeout=45)
    diag["api_v1_list_status"] = a_status
    api_items: list[dict[str, Any]] = []
    if a_status == 200:
        try:
            api_items = json.loads(a_body.decode("utf-8"))
            diag["api_v1_list_count"] = len(api_items)
        except Exception as exc:
            diag["api_v1_parse_error"] = str(exc)

    if not candidates and api_items:
        for item in api_items:
            ref = item.get("ref", "")
            if ref:
                candidates.append(
                    {
                        "ref": ref,
                        "title": item.get("title", ""),
                        "score": item.get("publicScore"),
                        "votes": item.get("totalVotes"),
                        "last_run_time": item.get("lastRunTime"),
                        "language": item.get("language"),
                        "raw_api_v1": item,
                        "discovery_source": "api_v1",
                    }
                )
    elif candidates and api_items:
        # Save api_v1 order for audit comparison
        diag["api_v1_top10_refs"] = [x.get("ref") for x in api_items[:10]]

    # Method 3: Fallback snapshot
    if not candidates:
        diag["used_fallback_slugs"] = True
        for item in FALLBACK_TOP_SLUGS:
            c = dict(item)
            c["discovery_source"] = "fallback_snapshot"
            candidates.append(c)

    # Deduplicate preserving order
    seen: set[str] = set()
    unique: list[dict[str, Any]] = []
    for c in candidates:
        r = c["ref"].strip().lower()
        if r and r not in seen:
            seen.add(r)
            unique.append(c)

    # Save full listing for reference
    (DATA_DIR / "top_kernels_raw_listing.json").write_text(
        json.dumps({"diag": diag, "web_candidates": unique[:25], "api_v1_items": api_items[:25]}, indent=2, default=str),
        encoding="utf-8",
    )

    return unique[:TOP_N], diag


def inspect_zip_file(path: pathlib.Path) -> dict[str, Any]:
    info: dict[str, Any] = {"valid_zip": False, "members": []}
    try:
        with zipfile.ZipFile(path, "r") as zf:
            info["valid_zip"] = True
            for zi in zf.infolist():
                entry: dict[str, Any] = {
                    "filename": zi.filename,
                    "file_size": zi.file_size,
                    "compress_size": zi.compress_size,
                    "crc": f"{zi.CRC:08x}",
                }
                if not zi.is_dir() and zi.file_size <= 80 * 1024 * 1024:
                    with zf.open(zi, "r") as mf:
                        h = hashlib.sha256()
                        for chunk in iter(lambda: mf.read(1024 * 1024), b""):
                            h.update(chunk)
                        entry["sha256"] = h.hexdigest()
                info["members"].append(entry)
    except Exception as exc:
        info["error"] = f"{type(exc).__name__}: {exc}"
    return info


def inventory_dir(base: pathlib.Path) -> list[dict[str, Any]]:
    files: list[dict[str, Any]] = []
    if not base.exists():
        return files
    for p in sorted(base.rglob("*")):
        if p.is_file():
            sz = p.stat().st_size
            entry: dict[str, Any] = {
                "rel_path": str(p.relative_to(base)),
                "size_bytes": sz,
                "size_human": format_bytes(sz),
            }
            if sz <= 250 * 1024 * 1024:
                entry["sha256"] = sha256_file(p)
            if p.suffix.lower() == ".zip":
                entry["zip_contents"] = inspect_zip_file(p)
            files.append(entry)
    return files


def extract_notebook_readable_py(ipynb_path: pathlib.Path, out_py: pathlib.Path, out_outputs_txt: pathlib.Path) -> dict[str, Any]:
    """Convert .ipynb into a clean .py source representation + separate cell text outputs file."""
    stats = {"code_cells": 0, "markdown_cells": 0, "cells_with_outputs": 0}
    try:
        nb = json.loads(ipynb_path.read_text(encoding="utf-8", errors="replace"))
    except Exception as exc:
        stats["error"] = str(exc)
        return stats

    py_lines: list[str] = [f"# Extracted from {ipynb_path.name}\n"]
    out_lines: list[str] = [f"# Cell outputs extracted from {ipynb_path.name}\n"]
    for idx, cell in enumerate(nb.get("cells", [])):
        ctype = cell.get("cell_type", "")
        src = cell.get("source", "")
        if isinstance(src, list):
            src = "".join(src)
        if ctype == "markdown":
            stats["markdown_cells"] += 1
            py_lines.append(f"\n# %% [markdown] (cell {idx})\n")
            for line in src.splitlines():
                py_lines.append(f"# {line}\n")
        elif ctype == "code":
            stats["code_cells"] += 1
            py_lines.append(f"\n# %% [code] (cell {idx})\n")
            py_lines.append(src)
            if not src.endswith("\n"):
                py_lines.append("\n")
            outputs = cell.get("outputs") or []
            if outputs:
                stats["cells_with_outputs"] += 1
                out_lines.append(f"\n=== CELL {idx} OUTPUTS ===\n")
                for o in outputs:
                    otype = o.get("output_type", "")
                    if otype == "stream":
                        txt = o.get("text", "")
                        if isinstance(txt, list):
                            txt = "".join(txt)
                        out_lines.append(f"[{o.get('name', 'stream')}]\n{txt}\n")
                    elif otype in ("execute_result", "display_data"):
                        data = o.get("data") or {}
                        if "text/plain" in data:
                            txt = data["text/plain"]
                            if isinstance(txt, list):
                                txt = "".join(txt)
                            out_lines.append(f"[{otype} text/plain]\n{txt}\n")
                        else:
                            out_lines.append(f"[{otype} keys={list(data.keys())}]\n")
                    elif otype == "error":
                        tb = "\n".join(o.get("traceback") or [])
                        out_lines.append(f"[error] {o.get('ename')}: {o.get('evalue')}\n{tb}\n")

    out_py.write_text("".join(py_lines), encoding="utf-8")
    out_text = "".join(out_lines)
    if len(out_text.encode("utf-8")) > MAX_GIT_FILE_BYTES:
        out_text = out_text[: MAX_GIT_FILE_BYTES // 2] + "\n... [TRUNCATED FOR GIT; SEE ACTIONS ARTIFACT] ...\n" + out_text[-(MAX_GIT_FILE_BYTES // 3):]
    if stats["cells_with_outputs"] > 0:
        out_outputs_txt.write_text(out_text, encoding="utf-8")
    return stats


def download_rendered_notebook_and_meta(web: KaggleWebClient, owner: str, slug: str, raw_kdir: pathlib.Path, version_id: int | None) -> dict[str, Any]:
    """Fetch public Kaggle page state, rendered notebook (with outputs), logs, and output listing."""
    info: dict[str, Any] = {}
    url = f"https://www.kaggle.com/code/{owner}/{slug}"
    status, page_html = web.get_page(url)
    info["page_status"] = status
    states = extract_kaggle_state(page_html) if status == 200 else []
    if states:
        (raw_kdir / "web_page_state.json").write_text(
            json.dumps(states, indent=2, default=str), encoding="utf-8"
        )
        # Extract key fields like scriptVersionId, dataSources, bestPublicScore, logUrl, renderedOutputUrl
        blob_str = json.dumps(states)
        if not version_id:
            m = re.search(r'"scriptVersionId"\s*:\s*(\d+)', blob_str)
            if m:
                version_id = int(m.group(1))
        m_score = re.search(r'"bestPublicScore"\s*:\s*([0-9.]+)', blob_str)
        if m_score:
            info["page_best_public_score"] = float(m_score.group(1))
        m_ver = re.search(r'"versionNumber"\s*:\s*(\d+)', blob_str)
        if m_ver:
            info["version_number"] = int(m_ver.group(1))
        m_rendered = re.search(r'"renderedOutputUrl"\s*:\s*"([^"]+)"', blob_str)
        if m_rendered:
            info["rendered_output_url"] = m_rendered.group(1)

        # Recursively find datasource URLs / kernel refs / dataset refs
        ds_refs: set[str] = set()
        kr_refs: set[str] = set()
        for m_ds in re.finditer(r'"datasetUrl"\s*:\s*"/datasets/([^"]+)"', blob_str):
            ds_refs.add(m_ds.group(1))
        for m_ds in re.finditer(r'"dataSourceUrl"\s*:\s*"/datasets/([^"]+)"', blob_str):
            ds_refs.add(m_ds.group(1))
        for m_kr in re.finditer(r'"dataSourceUrl"\s*:\s*"/code/([^"]+)"', blob_str):
            kr_refs.add(m_kr.group(1))
        for m_kr in re.finditer(r'"kernelUrl"\s*:\s*"/code/([^"]+)"', blob_str):
            kr_refs.add(m_kr.group(1))
        if ds_refs:
            info["web_dataset_sources"] = sorted(ds_refs)
        if kr_refs:
            info["web_kernel_sources"] = sorted(kr_refs)

        # Find inline scriptVersion log URLs or output file URLs
        m_log = re.search(r'"logUrl"\s*:\s*"([^"]+)"', blob_str)
        if m_log:
            info["log_url"] = m_log.group(1)
        m_nb_out = re.search(r'"sourceCodeUrl"\s*:\s*"([^"]+)"', blob_str)
        if m_nb_out:
            info["source_code_url"] = m_nb_out.group(1)

    info["script_version_id"] = version_id

    if version_id:
        # 1. Raw source download endpoint (works even without Kaggle auth for public notebooks!)
        src_url = f"https://www.kaggle.com/kernels/scriptcontent/{version_id}/download"
        st, body, hdrs = http_get_bytes(src_url, timeout=90)
        info["scriptcontent_download_status"] = st
        if st == 200 and body:
            cd = hdrs.get("Content-Disposition", "")
            m_fn = re.search(r'filename="?([^";]+)"?', cd)
            fname = m_fn.group(1) if m_fn else f"{slug}.ipynb"
            out_path = raw_kdir / "source_web" / fname
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_bytes(body)
            info["scriptcontent_file"] = str(out_path.relative_to(raw_kdir))
            info["scriptcontent_bytes"] = len(body)

        # 2. Fetch rendered kernel log via RPC
        lst, ldata = web.post_rpc(
            "kernels.KernelsService/GetKernelVersionLog",
            {"scriptVersionId": version_id},
        )
        info["rpc_log_status"] = lst
        if lst == 200 and isinstance(ldata, dict) and ldata.get("log"):
            log_dir = raw_kdir / "logs"
            log_dir.mkdir(parents=True, exist_ok=True)
            if isinstance(ldata["log"], list):
                lines = [
                    f"[{row.get('time', 0):8.2f}s {row.get('streamName', '')}] {row.get('data', '')}"
                    for row in ldata["log"]
                ]
                (log_dir / "rpc_kernel.log").write_text("".join(lines), encoding="utf-8")
            else:
                (log_dir / "rpc_kernel.log").write_text(str(ldata["log"]), encoding="utf-8")
            info["rpc_log_saved"] = True

        # 3. Also query output files via RPC
        ost, odata = web.post_rpc(
            "kernels.KernelsService/ListKernelVersionOutputFiles",
            {"scriptVersionId": version_id, "pageSize": 200},
        )
        info["rpc_output_list_status"] = ost
        if ost == 200 and isinstance(odata, dict):
            (raw_kdir / "rpc_output_files.json").write_text(
                json.dumps(odata, indent=2, default=str), encoding="utf-8"
            )
            files_list = odata.get("files") or odata.get("outputFiles") or []
            info["rpc_output_file_count"] = len(files_list)

        # 4. Also try GetKernelVersion / GetKernel RPC for full datasource links
        gst, gdata = web.post_rpc(
            "kernels.KernelsService/GetKernel",
            {"userName": owner, "kernelSlug": slug},
        )
        info["rpc_get_kernel_status"] = gst
        if gst == 200 and isinstance(gdata, dict):
            (raw_kdir / "rpc_kernel_detail.json").write_text(
                json.dumps(gdata, indent=2, default=str), encoding="utf-8"
            )

    # 5. If log_url was found, fetch it directly
    if info.get("log_url"):
        st, body, _ = http_get_bytes(info["log_url"], timeout=60)
        info["log_url_status"] = st
        if st == 200 and body:
            log_dir = raw_kdir / "logs"
            log_dir.mkdir(parents=True, exist_ok=True)
            (log_dir / "direct_kernel.log").write_bytes(body)

    # 6. Check notebook /log page if no log saved yet
    if not (raw_kdir / "logs").exists():
        st, log_html = web.get_page(f"https://www.kaggle.com/code/{owner}/{slug}/log")
        if st == 200:
            lstates = extract_kaggle_state(log_html)
            if lstates:
                (raw_kdir / "web_log_state.json").write_text(
                    json.dumps(lstates, indent=2, default=str), encoding="utf-8"
                )

    # 7. Check rendered HTML output (contains stdout/tables even when .ipynb lacks outputs!)
    if info.get("rendered_output_url"):
        st, body, _ = http_get_bytes(info["rendered_output_url"], timeout=60)
        info["rendered_output_status"] = st
        if st == 200 and body:
            (raw_kdir / "rendered_output.html").write_bytes(body)
            info["rendered_output_bytes"] = len(body)

    return info


def download_rendered_notebook_outputs_via_api(owner: str, slug: str, raw_kdir: pathlib.Path) -> dict[str, Any]:
    """Use Kaggle v1 API to pull source + list output files + download outputs."""
    res: dict[str, Any] = {}
    headers = make_api_headers()
    if "Authorization" not in headers:
        res["skipped"] = "no_api_auth"
        return res

    # Pull source + metadata via CLI
    src_dir = raw_kdir / "source_cli"
    src_dir.mkdir(parents=True, exist_ok=True)
    pull_r = run_cmd(["kaggle", "kernels", "pull", "-m", "-p", str(src_dir), f"{owner}/{slug}"], timeout=120)
    res["cli_pull_ok"] = pull_r["ok"]
    res["cli_pull_msg"] = (pull_r["stdout"] + " " + pull_r["stderr"]).strip()[:400]

    # Status check
    stat_r = run_cmd(["kaggle", "kernels", "status", f"{owner}/{slug}"], timeout=60)
    res["cli_status_ok"] = stat_r["ok"]
    res["cli_status"] = (stat_r["stdout"] + " " + stat_r["stderr"]).strip()[:300]

    # List output via REST API v1
    out_api_url = f"https://www.kaggle.com/api/v1/kernels/output?userName={urllib.parse.quote(owner)}&kernelSlug={urllib.parse.quote(slug)}"
    st, body, _ = http_get_bytes(out_api_url, headers=headers, timeout=90)
    res["api_output_list_status"] = st
    if st == 200:
        try:
            odata = json.loads(body.decode("utf-8"))
            (raw_kdir / "api_v1_output.json").write_text(json.dumps(odata, indent=2, default=str), encoding="utf-8")
            if odata.get("log"):
                log_dir = raw_kdir / "logs"
                log_dir.mkdir(parents=True, exist_ok=True)
                (log_dir / "api_v1_kernel.log").write_text(str(odata["log"]), encoding="utf-8")
                res["api_log_bytes"] = len(str(odata["log"]))
            res["api_output_files_count"] = len(odata.get("files") or [])
        except Exception as exc:
            res["api_output_parse_err"] = str(exc)

    # Download output files via CLI
    if DOWNLOAD_OUTPUTS:
        out_dir = raw_kdir / "output"
        out_dir.mkdir(parents=True, exist_ok=True)
        out_r = run_cmd(["kaggle", "kernels", "output", f"{owner}/{slug}", "-p", str(out_dir)], timeout=600)
        res["cli_output_ok"] = out_r["ok"]
        res["cli_output_msg"] = (out_r["stdout"] + " " + out_r["stderr"]).strip()[:500]
        res["cli_output_elapsed_s"] = out_r["elapsed_s"]

    return res


def download_unauth_outputs_fallback(owner: str, slug: str, version_id: int | None, raw_kdir: pathlib.Path) -> dict[str, Any]:
    """If authenticated output download did not run/succeed, try public Kaggle output zip endpoint."""
    res: dict[str, Any] = {}
    out_dir = raw_kdir / "output"
    if out_dir.exists() and any(out_dir.rglob("*")):
        res["already_present"] = True
        return res
    if not version_id:
        res["skipped"] = "no_version_id"
        return res
    # Try public kernel output download URL
    url = f"https://www.kaggle.com/kernels/scriptcontent/{version_id}/output"
    st, body, hdrs = http_get_bytes(url, timeout=180)
    res["scriptcontent_output_status"] = st
    res["content_type"] = hdrs.get("Content-Type", "")
    if st == 200 and body and not body.lstrip().startswith(b"<!DOCTYPE"):
        out_dir.mkdir(parents=True, exist_ok=True)
        fname = "output.zip" if body[:2] == b"PK" else "output.bin"
        (out_dir / fname).write_bytes(body)
        res["saved_bytes"] = len(body)
    return res


def download_input_sources(
    dataset_refs: set[str],
    kernel_refs: set[str],
    auth_mode: str,
) -> dict[str, Any]:
    summary: dict[str, Any] = {"datasets": {}, "kernels": {}, "competition": {}}
    total_bytes = 0
    max_total_bytes = MAX_TOTAL_INPUTS_MB * 1024 * 1024
    max_single_bytes = MAX_SINGLE_DATASET_MB * 1024 * 1024

    if auth_mode == "none":
        summary["note"] = "Skipped authenticated input dataset/competition downloads because no Kaggle credentials are configured."
        # Still try to list public dataset metadata via web/api
        for dref in sorted(dataset_refs):
            summary["datasets"][dref] = {"status": "requires_auth"}
        for kref in sorted(kernel_refs):
            summary["kernels"][kref] = {"status": "requires_auth"}
        return summary

    # 1. Competition data
    if DOWNLOAD_COMPETITION:
        comp_dir = RAW_DIR / "inputs" / "competition"
        comp_dir.mkdir(parents=True, exist_ok=True)
        fl = run_cmd(["kaggle", "competitions", "files", "-c", COMPETITION_SLUG, "-v"], timeout=60)
        summary["competition"]["files_list_ok"] = fl["ok"]
        summary["competition"]["files_list"] = fl["stdout"][:4000] if fl["ok"] else fl["stderr"][:1000]
        if fl["ok"]:
            dl = run_cmd(
                ["kaggle", "competitions", "download", "-c", COMPETITION_SLUG, "-p", str(comp_dir)],
                timeout=600,
            )
            summary["competition"]["download_ok"] = dl["ok"]
            summary["competition"]["download_msg"] = (dl["stdout"] + " " + dl["stderr"]).strip()[:500]
            summary["competition"]["inventory"] = inventory_dir(comp_dir)
            comp_bytes = sum(x["size_bytes"] for x in summary["competition"]["inventory"])
            summary["competition"]["total_bytes"] = comp_bytes

    if not DOWNLOAD_INPUTS:
        summary["note"] = "VQCC_DOWNLOAD_INPUTS=0"
        return summary

    headers = make_api_headers()

    # 2. Referenced datasets
    for dref in sorted(dataset_refs):
        parts = dref.strip("/").split("/")
        if len(parts) < 2:
            continue
        owner, dslug = parts[0], parts[1]
        clean_ref = f"{owner}/{dslug}"
        meta_url = f"https://www.kaggle.com/api/v1/datasets/view/{urllib.parse.quote(owner)}/{urllib.parse.quote(dslug)}"
        st, body, _ = http_get_bytes(meta_url, headers=headers, timeout=45)
        dinfo: dict[str, Any] = {"view_status": st}
        est_bytes = 0
        if st == 200:
            try:
                dj = json.loads(body.decode("utf-8"))
                est_bytes = int(dj.get("totalBytes") or 0)
                dinfo["title"] = dj.get("title")
                dinfo["total_bytes_reported"] = est_bytes
                dinfo["total_human"] = format_bytes(est_bytes)
                dinfo["current_version"] = dj.get("currentVersionNumber")
                dinfo["license"] = dj.get("licenseName")
                dinfo["last_updated"] = dj.get("lastUpdated")
            except Exception:
                pass
        if est_bytes > max_single_bytes:
            dinfo["status"] = f"skipped_too_large ({format_bytes(est_bytes)} > {MAX_SINGLE_DATASET_MB} MB)"
            # Still list filenames
            fl = run_cmd(["kaggle", "datasets", "files", clean_ref, "-v"], timeout=45)
            dinfo["files_listing"] = fl["stdout"][:3000] if fl["ok"] else fl["stderr"][:500]
        elif total_bytes + est_bytes > max_total_bytes:
            dinfo["status"] = "skipped_total_budget_exceeded"
        else:
            ddir = RAW_DIR / "inputs" / "datasets" / safe_slug(clean_ref)
            ddir.mkdir(parents=True, exist_ok=True)
            dl = run_cmd(
                ["kaggle", "datasets", "download", clean_ref, "-p", str(ddir), "--unzip"],
                timeout=300,
            )
            dinfo["download_ok"] = dl["ok"]
            dinfo["download_msg"] = (dl["stdout"] + " " + dl["stderr"]).strip()[:400]
            inv = inventory_dir(ddir)
            dinfo["file_count"] = len(inv)
            actual_bytes = sum(x["size_bytes"] for x in inv)
            dinfo["actual_bytes"] = actual_bytes
            dinfo["actual_human"] = format_bytes(actual_bytes)
            dinfo["files"] = inv[:200]
            total_bytes += actual_bytes
            dinfo["status"] = "downloaded" if dl["ok"] else "download_failed"
        summary["datasets"][clean_ref] = dinfo

    # 3. Referenced upstream kernel sources (source code + metadata + outputs if within budget)
    for kref in sorted(kernel_refs):
        parts = kref.strip("/").split("/")
        if len(parts) < 2:
            continue
        owner, kslug = parts[0], parts[1]
        clean_ref = f"{owner}/{kslug}"
        kinfo: dict[str, Any] = {}
        kdir = RAW_DIR / "inputs" / "kernels" / safe_slug(clean_ref)
        kdir.mkdir(parents=True, exist_ok=True)
        pr = run_cmd(["kaggle", "kernels", "pull", "-m", "-p", str(kdir / "source"), clean_ref], timeout=90)
        kinfo["pull_ok"] = pr["ok"]
        if total_bytes < max_total_bytes:
            orr = run_cmd(["kaggle", "kernels", "output", clean_ref, "-p", str(kdir / "output")], timeout=240)
            kinfo["output_ok"] = orr["ok"]
            kinfo["output_msg"] = (orr["stdout"] + " " + orr["stderr"]).strip()[:300]
        inv = inventory_dir(kdir)
        actual_bytes = sum(x["size_bytes"] for x in inv)
        kinfo["actual_bytes"] = actual_bytes
        kinfo["actual_human"] = format_bytes(actual_bytes)
        kinfo["files"] = inv[:100]
        total_bytes += actual_bytes
        summary["kernels"][clean_ref] = kinfo

    summary["total_inputs_bytes"] = total_bytes
    summary["total_inputs_human"] = format_bytes(total_bytes)
    return summary


def copy_if_small(src: pathlib.Path, dst: pathlib.Path, max_bytes: int = MAX_GIT_FILE_BYTES) -> bool:
    if not src.exists() or not src.is_file():
        return False
    dst.parent.mkdir(parents=True, exist_ok=True)
    sz = src.stat().st_size
    if sz <= max_bytes:
        shutil.copy2(src, dst)
        return True
    return False


def copy_log_truncated(src: pathlib.Path, dst: pathlib.Path, max_bytes: int = MAX_GIT_FILE_BYTES) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    raw = src.read_bytes()
    if len(raw) <= max_bytes:
        dst.write_bytes(raw)
    else:
        head = raw[: max_bytes // 2]
        tail = raw[-(max_bytes // 3) :]
        marker = f"\n\n... [TRUNCATED {len(raw)} bytes -> {len(head)+len(tail)} bytes for Git; full file in Actions artifact] ...\n\n".encode("utf-8")
        dst.write_bytes(head + marker + tail)


def build_circuit_dedup_table(kernel_records: list[dict[str, Any]]) -> dict[str, Any]:
    """Compare sha256 of invsqrt, dqi, and dfthcsos files across all downloaded top-10 outputs."""
    by_role: dict[str, dict[str, list[str]]] = {"invsqrt": {}, "dqi": {}, "dfthcsos_npz": {}, "submission_zip": {}}
    for rec in kernel_records:
        label = f"#{rec['rank']:02d} {rec['ref']}"
        for f in rec.get("output_inventory", []):
            rp = f["rel_path"].lower()
            if rp.endswith("submission.zip") and f.get("sha256"):
                by_role["submission_zip"].setdefault(f["sha256"][:16], []).append(f"{label} ({f['size_human']})")
                zc = f.get("zip_contents") or {}
                for m in zc.get("members", []):
                    mn = m["filename"].lower()
                    ms = m.get("sha256", "")[:16]
                    if not ms:
                        continue
                    if mn in ("invsqrt.kmb", "invsqrt.kmx"):
                        by_role["invsqrt"].setdefault(ms, []).append(f"{label}::{m['filename']} ({format_bytes(m['file_size'])})")
                    elif mn in ("dqi.kmb", "dqi.kmx"):
                        by_role["dqi"].setdefault(ms, []).append(f"{label}::{m['filename']} ({format_bytes(m['file_size'])})")
                    elif mn == "dfthcsos/submission.npz":
                        by_role["dfthcsos_npz"].setdefault(ms, []).append(f"{label}::{m['filename']} ({format_bytes(m['file_size'])})")
            elif rp in ("invsqrt.kmb", "invsqrt.kmx") and f.get("sha256"):
                by_role["invsqrt"].setdefault(f["sha256"][:16], []).append(f"{label}::{f['rel_path']} ({f['size_human']})")
            elif rp in ("dqi.kmb", "dqi.kmx") and f.get("sha256"):
                by_role["dqi"].setdefault(f["sha256"][:16], []).append(f"{label}::{f['rel_path']} ({f['size_human']})")
            elif rp.endswith("dfthcsos/submission.npz") and f.get("sha256"):
                by_role["dfthcsos_npz"].setdefault(f["sha256"][:16], []).append(f"{label}::{f['rel_path']} ({f['size_human']})")
    return by_role


def render_markdown_report(inventory: dict[str, Any]) -> str:
    auth = inventory["auth"]
    lines: list[str] = [
        "# Kaggle Top-10 Download & Inventory Report",
        "",
        f"- **Generated (UTC):** `{inventory['generated_utc']}`",
        f"- **Competition:** `{COMPETITION_SLUG}` (ID `{COMPETITION_ID}`)",
        f"- **Source URL:** {TARGET_URL}",
        f"- **Auth Mode:** `{auth['auth_mode']}` | CLI: `{auth['kaggle_cli_version']}`",
        f"- **Competition Files Auth OK:** `{auth['competition_files_auth_ok']}`",
        f"- **Secrets Presence (boolean only):** `{json.dumps(auth['env_presence'])}`",
        "",
        "## Top 10 Highest-Scoring Public Notebooks",
        "",
        "| Rank | Kernel Ref | Score | Title | Source Pulled | Logs Saved | Outputs Count | Datasets Referenced | Upstream Kernels |",
        "| ---: | --- | ---: | --- | :---: | :---: | ---: | ---: | ---: |",
    ]
    for rec in inventory["kernels"]:
        title_clean = (rec.get("title") or "").replace("|", "\\|")
        lines.append(
            f"| {rec['rank']} | `{rec['ref']}` | `{rec.get('score')}` | {title_clean} "
            f"| {'✅' if rec.get('source_saved') else '❌'} "
            f"| {'✅' if rec.get('logs_saved') else '❌'} "
            f"| {len(rec.get('output_inventory', []))} "
            f"| {len(rec.get('dataset_sources', []))} "
            f"| {len(rec.get('kernel_sources', []))} |"
        )

    lines.extend(["", "## Circuit SHA-256 Deduplication Across Top-10 Outputs", ""])
    dedup = inventory.get("circuit_dedup", {})
    for role in ("submission_zip", "invsqrt", "dqi", "dfthcsos_npz"):
        groups = dedup.get(role, {})
        lines.append(f"### `{role}` ({len(groups)} unique hash{'es' if len(groups) != 1 else ''})")
        if not groups:
            lines.append("- _None downloaded yet._")
        else:
            for h, owners in groups.items():
                lines.append(f"- **`{h}`** ({len(owners)}x): " + ", ".join(owners))
        lines.append("")

    lines.extend(["## Referenced Input Datasets", ""])
    ds_map = (inventory.get("inputs") or {}).get("datasets", {})
    if not ds_map:
        lines.append("_No dataset references extracted._")
    else:
        lines.append("| Dataset Ref | Status | Size | Files | License |")
        lines.append("| --- | --- | ---: | ---: | --- |")
        for dref, dinfo in sorted(ds_map.items()):
            lines.append(
                f"| `{dref}` | `{dinfo.get('status', 'unknown')}` | "
                f"{dinfo.get('actual_human') or dinfo.get('total_human') or '-'} | "
                f"{dinfo.get('file_count', '-')} | {dinfo.get('license', '-')} |"
            )

    lines.extend(["", "## Referenced Upstream Kernels", ""])
    kr_map = (inventory.get("inputs") or {}).get("kernels", {})
    if not kr_map:
        lines.append("_No upstream kernel references extracted._")
    else:
        lines.append("| Kernel Ref | Source Pulled | Output Pulled | Size |")
        lines.append("| --- | :---: | :---: | ---: |")
        for kref, kinfo in sorted(kr_map.items()):
            lines.append(
                f"| `{kref}` | {'✅' if kinfo.get('pull_ok') else '❌'} | "
                f"{'✅' if kinfo.get('output_ok') else '❌'} | {kinfo.get('actual_human', '-')} |"
            )

    comp = (inventory.get("inputs") or {}).get("competition", {})
    lines.extend(["", "## Competition Data", ""])
    lines.append(f"- `files_list_ok`: `{comp.get('files_list_ok')}`")
    lines.append(f"- `download_ok`: `{comp.get('download_ok')}`")
    if comp.get("total_bytes") is not None:
        lines.append(f"- `total_size`: `{format_bytes(comp['total_bytes'])}`")
    if comp.get("download_msg"):
        lines.append(f"- `message`: `{comp['download_msg']}`")

    lines.extend(["", "## Per-Kernel Details", ""])
    for rec in inventory["kernels"]:
        lines.append(f"### #{rec['rank']:02d} `{rec['ref']}` (Score: `{rec.get('score')}`)")
        lines.append(f"- **Title:** {rec.get('title')}")
        lines.append(f"- **URL:** https://www.kaggle.com/code/{rec['ref']}")
        lines.append(f"- **Version ID:** `{rec.get('script_version_id')}` | **Discovery:** `{rec.get('discovery_source')}`")
        lines.append(f"- **Source Files (Git):** `{rec.get('git_files', [])}`")
        if rec.get("dataset_sources"):
            lines.append(f"- **Dataset Sources:** {', '.join(f'`{d}`' for d in rec['dataset_sources'])}")
        if rec.get("kernel_sources"):
            lines.append(f"- **Kernel Sources:** {', '.join(f'`{k}`' for k in rec['kernel_sources'])}")
        if rec.get("output_inventory"):
            lines.append("- **Output Files:**")
            for f in rec["output_inventory"][:30]:
                lines.append(f"  - `{f['rel_path']}` ({f['size_human']}, sha256=`{(f.get('sha256') or '')[:12]}`)")
                zc = f.get("zip_contents")
                if zc and zc.get("valid_zip"):
                    lines.append(f"    - Zip contains {len(zc['members'])} entries")
        lines.append("")

    return "\n".join(lines)


def main() -> int:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    GIT_SUBMISSIONS_DIR.mkdir(parents=True, exist_ok=True)
    GIT_METRIC_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_DIR.mkdir(parents=True, exist_ok=True)

    print("=== [1/5] Configuring Kaggle Auth ===")
    auth = setup_kaggle_auth()
    print(json.dumps(auth, indent=2))

    print("=== [2/5] Discovering Top-10 Kernels ===")
    web = KaggleWebClient()
    top_kernels, disc_diag = discover_top_kernels(web, auth["auth_mode"])
    print(f"Discovered {len(top_kernels)} kernels. Diag: {json.dumps(disc_diag, default=str)[:800]}")
    for i, k in enumerate(top_kernels, 1):
        print(f"  #{i:02d} {k['ref']}  score={k.get('score')}  src={k.get('discovery_source')}")

    print("=== [3/5] Pulling Official Metric Notebook ===")
    metric_raw = RAW_DIR / "metric"
    metric_raw.mkdir(parents=True, exist_ok=True)
    metric_web = download_rendered_notebook_and_meta(web, "metric", "google-quantum-ai-metric", metric_raw, None)
    metric_api = download_rendered_notebook_outputs_via_api("metric", "google-quantum-ai-metric", metric_raw)
    for src_sub in (metric_raw / "source_cli", metric_raw / "source_web"):
        if src_sub.exists():
            for p in src_sub.iterdir():
                if p.is_file():
                    copy_if_small(p, GIT_METRIC_DIR / p.name)
                    if p.suffix == ".ipynb":
                        extract_notebook_readable_py(p, GIT_METRIC_DIR / "metric_extracted.py", GIT_METRIC_DIR / "metric_outputs.txt")

    print("=== [4/5] Downloading All Top-10 Kernels (Source, Metadata, Logs, Outputs) ===")
    all_dataset_refs: set[str] = set()
    all_kernel_refs: set[str] = set()
    kernel_records: list[dict[str, Any]] = []

    for rank, k in enumerate(top_kernels, 1):
        ref = k["ref"]
        owner, slug = ref.split("/", 1)
        folder_name = f"{rank:02d}_{safe_slug(ref)}"
        raw_kdir = RAW_DIR / "top10" / folder_name
        git_kdir = GIT_SUBMISSIONS_DIR / folder_name
        raw_kdir.mkdir(parents=True, exist_ok=True)
        git_kdir.mkdir(parents=True, exist_ok=True)

        print(f"\n--- [{rank:02d}/{len(top_kernels)}] {ref} (score={k.get('score')}) ---")
        web_info = download_rendered_notebook_and_meta(web, owner, slug, raw_kdir, k.get("script_version_id"))
        api_info = download_rendered_notebook_outputs_via_api(owner, slug, raw_kdir)
        unauth_out = download_unauth_outputs_fallback(owner, slug, web_info.get("script_version_id"), raw_kdir)

        # Merge metadata & datasource lists
        ds_sources: set[str] = set(web_info.get("web_dataset_sources") or [])
        kr_sources: set[str] = set(web_info.get("web_kernel_sources") or [])
        comp_sources: set[str] = set()

        meta_path = raw_kdir / "source_cli" / "kernel-metadata.json"
        if meta_path.exists():
            try:
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
                ds_sources.update(meta.get("dataset_sources") or [])
                kr_sources.update(meta.get("kernel_sources") or [])
                comp_sources.update(meta.get("competition_sources") or [])
                shutil.copy2(meta_path, git_kdir / "kernel-metadata.json")
            except Exception:
                pass
        else:
            # Synthesize metadata JSON from discovery + web_info
            synth = {
                "id": ref,
                "title": k.get("title"),
                "score": web_info.get("page_best_public_score") or k.get("score"),
                "script_version_id": web_info.get("script_version_id"),
                "version_number": web_info.get("version_number"),
                "dataset_sources": sorted(ds_sources),
                "kernel_sources": sorted(kr_sources),
                "competition_sources": [COMPETITION_SLUG],
                "source": "synthesized_from_web",
            }
            (git_kdir / "kernel-metadata.json").write_text(json.dumps(synth, indent=2), encoding="utf-8")

        # Don't recurse on self
        kr_sources.discard(ref)
        all_dataset_refs.update(ds_sources)
        all_kernel_refs.update(kr_sources)

        # Copy source code into git-friendly directory & extract readable .py + outputs
        source_saved = False
        nb_stats: dict[str, Any] = {}
        chosen_nb: pathlib.Path | None = None
        for src_sub in (raw_kdir / "source_cli", raw_kdir / "source_web"):
            if not src_sub.exists():
                continue
            for p in sorted(src_sub.iterdir()):
                if p.is_file() and p.name != "kernel-metadata.json":
                    if p.suffix in (".ipynb", ".py", ".r", ".R", ".rmd", ".jl"):
                        if not source_saved:
                            copy_if_small(p, git_kdir / p.name)
                            source_saved = True
                            if p.suffix == ".ipynb":
                                chosen_nb = p
                        elif chosen_nb is None and p.suffix == ".ipynb":
                            chosen_nb = p
                            copy_if_small(p, git_kdir / p.name)
        if chosen_nb is not None:
            nb_stats = extract_notebook_readable_py(
                chosen_nb,
                git_kdir / "notebook_code.py",
                git_kdir / "notebook_cell_outputs.txt",
            )

        # Copy logs into git-friendly directory
        logs_saved = False
        log_candidates: list[pathlib.Path] = []
        if (raw_kdir / "logs").exists():
            log_candidates.extend(sorted((raw_kdir / "logs").glob("*.log")))
        if (raw_kdir / "output").exists():
            log_candidates.extend(sorted((raw_kdir / "output").glob("*.log")))
        for lp in log_candidates:
            if lp.is_file() and lp.stat().st_size > 0:
                copy_log_truncated(lp, git_kdir / "logs" / lp.name)
                logs_saved = True

        # Extract plain text summary from rendered_output.html if present & small outputs missing
        rhtml = raw_kdir / "rendered_output.html"
        if rhtml.exists() and rhtml.stat().st_size > 0:
            raw_html = rhtml.read_text(encoding="utf-8", errors="replace")
            # Strip script/style blocks and HTML tags to keep stdout/tables compactly readable
            cleaned = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", raw_html, flags=re.DOTALL | re.IGNORECASE)
            pre_blocks = re.findall(r"<pre[^>]*>(.*?)</pre>", cleaned, flags=re.DOTALL | re.IGNORECASE)
            if pre_blocks:
                pre_txt = "\n---\n".join(html.unescape(re.sub(r"<[^>]+>", "", b)) for b in pre_blocks)
                p_out = raw_kdir / "rendered_pre_blocks.txt"
                p_out.write_text(pre_txt, encoding="utf-8")
                copy_log_truncated(p_out, git_kdir / "rendered_pre_blocks.txt", max_bytes=512 * 1024)

        # Inventory output files (full copies live in raw_bundle artifact)
        out_inv = inventory_dir(raw_kdir / "output")
        # Copy small JSON/CSV/TXT/MD summary output files (not .log already copied) to git
        if (raw_kdir / "output").exists():
            for op in sorted((raw_kdir / "output").rglob("*")):
                if op.is_file() and op.suffix.lower() in (".json", ".txt", ".md", ".csv", ".py") and op.stat().st_size <= 512 * 1024:
                    rel = op.relative_to(raw_kdir / "output")
                    copy_if_small(op, git_kdir / "output_text" / rel, max_bytes=512 * 1024)

        manifest = {
            "rank": rank,
            "ref": ref,
            "title": k.get("title"),
            "score": web_info.get("page_best_public_score") or k.get("score"),
            "votes": k.get("votes"),
            "last_run_time": k.get("last_run_time"),
            "script_version_id": web_info.get("script_version_id"),
            "discovery_source": k.get("discovery_source"),
            "source_saved": source_saved,
            "logs_saved": logs_saved,
            "notebook_stats": nb_stats,
            "dataset_sources": sorted(ds_sources),
            "kernel_sources": sorted(kr_sources),
            "competition_sources": sorted(comp_sources),
            "web_info": {kk: vv for kk, vv in web_info.items() if kk not in ("rendered_output_url", "log_url", "source_code_url")},
            "api_info": api_info,
            "unauth_out": unauth_out,
            "output_inventory": out_inv,
        }
        (git_kdir / "manifest.json").write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")
        manifest["git_files"] = sorted(str(p.relative_to(git_kdir)) for p in git_kdir.rglob("*") if p.is_file())
        kernel_records.append(manifest)
        print(
            f"  source_saved={source_saved} logs_saved={logs_saved} "
            f"outputs={len(out_inv)} datasets={len(ds_sources)} kernels={len(kr_sources)}"
        )

    print("\n=== [5/5] Downloading Referenced Input Datasets, Upstream Kernels & Competition Data ===")
    print(f"Unique dataset refs ({len(all_dataset_refs)}): {sorted(all_dataset_refs)}")
    print(f"Unique upstream kernel refs ({len(all_kernel_refs)}): {sorted(all_kernel_refs)}")
    inputs_summary = download_input_sources(all_dataset_refs, all_kernel_refs, auth["auth_mode"])

    dedup = build_circuit_dedup_table(kernel_records)
    inventory = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "competition": COMPETITION_SLUG,
        "competition_id": COMPETITION_ID,
        "target_url": TARGET_URL,
        "auth": auth,
        "discovery_diag": disc_diag,
        "metric": {"web": metric_web, "api": metric_api},
        "kernels": kernel_records,
        "inputs": inputs_summary,
        "circuit_dedup": dedup,
    }
    (DATA_DIR / "inventory.json").write_text(json.dumps(inventory, indent=2, default=str), encoding="utf-8")
    report_md = render_markdown_report(inventory)
    (DOCS_DIR / "KAGGLE_DOWNLOAD_REPORT.md").write_text(report_md, encoding="utf-8")

    print("\n=== DONE ===")
    print(f"Report written to docs/KAGGLE_DOWNLOAD_REPORT.md ({len(report_md)} chars)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
