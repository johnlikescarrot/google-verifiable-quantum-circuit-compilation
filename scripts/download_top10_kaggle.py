#!/usr/bin/env python3
"""Download and inventory the top-10 highest-scoring Kaggle notebooks for
Google Quantum AI - Verifiable Quantum Circuit Compilation (competitionId=161954).

Uses `requests` with proper cookies/redirects/compression + `kaggle` CLI / `kagglehub`
+ unauthenticated public Kaggle API/web fallbacks.
NEVER prints or persists secret values inside the repository.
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
import subprocess
import time
import urllib.parse
import zipfile
from datetime import datetime, timezone
from typing import Any

import requests

COMPETITION_SLUG = "google-verifiable-quantum-circuit-compilation"
COMPETITION_ID = 161954
TARGET_URL = (
    f"https://www.kaggle.com/competitions/{COMPETITION_SLUG}/code"
    f"?competitionId={COMPETITION_ID}&sortBy=scoreDescending&excludeNonAccessedDatasources=true"
)
TOP_N = int(os.environ.get("VQCC_TOP_N", "10"))
MAX_SINGLE_DATASET_MB = int(os.environ.get("VQCC_MAX_SINGLE_DATASET_MB", "400"))
MAX_TOTAL_INPUTS_MB = int(os.environ.get("VQCC_MAX_TOTAL_INPUTS_MB", "4500"))
MAX_SINGLE_OUTPUT_MB = int(os.environ.get("VQCC_MAX_SINGLE_OUTPUT_MB", "400"))
MAX_GIT_FILE_BYTES = int(os.environ.get("VQCC_MAX_GIT_FILE_BYTES", str(2 * 1024 * 1024)))
DOWNLOAD_INPUTS = os.environ.get("VQCC_DOWNLOAD_INPUTS", "1") == "1"
DOWNLOAD_OUTPUTS = os.environ.get("VQCC_DOWNLOAD_OUTPUTS", "1") == "1"
DOWNLOAD_COMPETITION = os.environ.get("VQCC_DOWNLOAD_COMPETITION", "1") == "1"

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
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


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
    secret_env_names = [
        "KAGGLE_USERNAME",
        "KAGGLE_USER",
        "KAGGLE_KEY",
        "KAGGLE_API_KEY",
        "KAGGLE_SECRET",
        "KAGGLE_API_TOKEN",
        "KAGGLE_TOKEN",
        "KAGGLE_BEARER_TOKEN",
        "KAGGLE_JSON",
        "KAGGLE_CONFIG",
        "KAGGLE_CREDENTIALS",
        "KAGGLE_AUTH",
        "KAGGLE_COOKIE",
    ]
    presence = {name: bool(os.environ.get(name, "").strip()) for name in secret_env_names}

    kaggle_dir = pathlib.Path.home() / ".kaggle"
    kaggle_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(kaggle_dir, 0o700)

    # Parse any JSON credential blob
    for jname in ("KAGGLE_JSON", "KAGGLE_CONFIG", "KAGGLE_CREDENTIALS", "KAGGLE_AUTH"):
        raw_json = os.environ.get(jname, "").strip()
        if raw_json.startswith("{"):
            try:
                parsed = json.loads(raw_json)
                if isinstance(parsed, dict):
                    if parsed.get("username") and parsed.get("key"):
                        os.environ.setdefault("KAGGLE_USERNAME", str(parsed["username"]))
                        os.environ.setdefault("KAGGLE_KEY", str(parsed["key"]))
                    for tk in ("token", "api_token", "access_token", "kaggle_api_token"):
                        if parsed.get(tk):
                            os.environ.setdefault("KAGGLE_API_TOKEN", str(parsed[tk]))
            except Exception:
                pass

    token = (
        os.environ.get("KAGGLE_API_TOKEN", "").strip()
        or os.environ.get("KAGGLE_TOKEN", "").strip()
        or os.environ.get("KAGGLE_BEARER_TOKEN", "").strip()
    )
    user = os.environ.get("KAGGLE_USERNAME", "").strip() or os.environ.get("KAGGLE_USER", "").strip()
    key = (
        os.environ.get("KAGGLE_KEY", "").strip()
        or os.environ.get("KAGGLE_API_KEY", "").strip()
        or os.environ.get("KAGGLE_SECRET", "").strip()
    )

    auth_mode = "none"
    if token:
        os.environ["KAGGLE_API_TOKEN"] = token
        tok_path = kaggle_dir / "access_token"
        tok_path.write_text(token, encoding="utf-8")
        os.chmod(tok_path, 0o600)
        auth_mode = "bearer_token"

    if user and key:
        os.environ["KAGGLE_USERNAME"] = user
        os.environ["KAGGLE_KEY"] = key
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
        for secret in (token, key):
            if secret and len(secret) >= 6:
                auth_test["stdout"] = auth_test["stdout"].replace(secret, "***REDACTED***")
                auth_test["stderr"] = auth_test["stderr"].replace(secret, "***REDACTED***")

    return {
        "env_presence": presence,
        "any_secret_set": any(presence.values()),
        "auth_mode": auth_mode,
        "kaggle_cli_version": (cli_check["stdout"].strip() or cli_check["stderr"].strip())[:300],
        "competition_files_auth_ok": bool(auth_test and auth_test["ok"]),
        "competition_files_check_msg": (
            (auth_test["stderr"] or auth_test["stdout"])[:500] if auth_test else "no credentials set"
        ),
    }


def make_session(with_api_auth: bool = True) -> requests.Session:
    s = requests.Session()
    s.headers.update(
        {
            "User-Agent": USER_AGENT,
            "Accept-Language": "en-US,en;q=0.9",
        }
    )
    if with_api_auth:
        token = os.environ.get("KAGGLE_API_TOKEN", "").strip()
        user = os.environ.get("KAGGLE_USERNAME", "").strip()
        key = os.environ.get("KAGGLE_KEY", "").strip()
        if token:
            s.headers["Authorization"] = f"Bearer {token}"
        elif user and key:
            b64 = base64.b64encode(f"{user}:{key}".encode("utf-8")).decode("ascii")
            s.headers["Authorization"] = f"Basic {b64}"
    cookie_hdr = os.environ.get("KAGGLE_COOKIE", "").strip()
    if cookie_hdr:
        s.headers["Cookie"] = cookie_hdr
    return s


def extract_kaggle_state_balanced(html_text: str) -> list[dict[str, Any]]:
    """Extract JSON objects inside Kaggle.State.push({...}) using balanced JSONDecoder."""
    out: list[dict[str, Any]] = []
    decoder = json.JSONDecoder()
    marker = "Kaggle.State.push("
    pos = 0
    while True:
        idx = html_text.find(marker, pos)
        if idx == -1:
            break
        start = idx + len(marker)
        while start < len(html_text) and html_text[start] in " \t\r\n":
            start += 1
        try:
            obj, end = decoder.raw_decode(html_text, start)
            if isinstance(obj, dict):
                out.append(obj)
            pos = end
        except Exception:
            pos = start + 1
    return out


def stream_download(sess: requests.Session, url: str, dst: pathlib.Path, max_bytes: int, timeout: int = 180) -> dict[str, Any]:
    dst.parent.mkdir(parents=True, exist_ok=True)
    try:
        with sess.get(url, stream=True, timeout=timeout, allow_redirects=True) as r:
            ct = r.headers.get("Content-Type", "")
            cl = r.headers.get("Content-Length")
            cd = r.headers.get("Content-Disposition", "")
            if r.status_code != 200:
                snippet = ""
                try:
                    snippet = r.text[:300]
                except Exception:
                    pass
                return {"ok": False, "status": r.status_code, "content_type": ct, "final_url": r.url[:200], "snippet": snippet}
            if cl and cl.isdigit() and int(cl) > max_bytes:
                return {"ok": False, "status": 200, "skipped": f"content-length {int(cl)} > {max_bytes}", "content_type": ct}
            written = 0
            first_bytes = b""
            with dst.open("wb") as f:
                for chunk in r.iter_content(chunk_size=1024 * 512):
                    if not chunk:
                        continue
                    if not first_bytes:
                        first_bytes = chunk[:256]
                    written += len(chunk)
                    if written > max_bytes:
                        f.close()
                        dst.unlink(missing_ok=True)
                        return {"ok": False, "status": 200, "skipped": f"stream exceeded {max_bytes} bytes"}
                    f.write(chunk)
            # Detect accidental HTML login/challenge page when downloading binary/code
            if "text/html" in ct.lower() and (first_bytes.lstrip().startswith(b"<!DOCTYPE") or first_bytes.lstrip().startswith(b"<html")):
                preview = first_bytes.decode("utf-8", errors="replace")
                dst.unlink(missing_ok=True)
                return {"ok": False, "status": 200, "html_interstitial": True, "content_type": ct, "final_url": r.url[:200], "snippet": preview[:250]}
            return {"ok": True, "status": 200, "bytes": written, "content_type": ct, "content_disposition": cd}
    except Exception as exc:
        dst.unlink(missing_ok=True)
        return {"ok": False, "status": -1, "error": f"{type(exc).__name__}: {exc}"}


def bootstrap_web(web_sess: requests.Session) -> dict[str, Any]:
    diag: dict[str, Any] = {}
    r = web_sess.get(TARGET_URL, timeout=45, allow_redirects=True)
    diag["target_status"] = r.status_code
    diag["target_final_url"] = r.url[:200]
    diag["target_content_type"] = r.headers.get("Content-Type", "")
    diag["target_len"] = len(r.text)
    diag["cookies"] = sorted(web_sess.cookies.keys())
    diag["has_kaggle_state"] = "Kaggle.State.push(" in r.text
    diag["target_head"] = r.text[:400].replace("\n", " ")
    xsrf = web_sess.cookies.get("XSRF-TOKEN")
    if xsrf:
        web_sess.headers["X-XSRF-TOKEN"] = urllib.parse.unquote(xsrf)
        diag["xsrf_acquired"] = True
    else:
        diag["xsrf_acquired"] = False
    return diag


def post_rpc(web_sess: requests.Session, path: str, payload: dict[str, Any], timeout: int = 45) -> tuple[int, Any, str]:
    url = f"https://www.kaggle.com/api/i/{path}"
    hdrs = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Origin": "https://www.kaggle.com",
        "Referer": TARGET_URL,
    }
    xsrf = web_sess.cookies.get("XSRF-TOKEN")
    if xsrf:
        hdrs["X-XSRF-TOKEN"] = urllib.parse.unquote(xsrf)
    try:
        r = web_sess.post(url, json=payload, headers=hdrs, timeout=timeout)
        ct = r.headers.get("Content-Type", "")
        if r.status_code == 200 and r.text.strip():
            try:
                return r.status_code, r.json(), ct
            except Exception:
                return r.status_code, {"raw_head": r.text[:500]}, ct
        return r.status_code, {"raw_head": r.text[:500]}, ct
    except Exception as exc:
        return -1, {"error": f"{type(exc).__name__}: {exc}"}, ""


def discover_top_kernels(web_sess: requests.Session, api_sess: requests.Session) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    diag: dict[str, Any] = {}
    diag["bootstrap"] = bootstrap_web(web_sess)
    candidates: list[dict[str, Any]] = []

    # 1. Probe Kaggle Web RPC ListKernels
    status, rpc_data, ct = post_rpc(
        web_sess,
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
    diag["rpc_list_ct"] = ct
    if status == 200 and isinstance(rpc_data, dict) and rpc_data.get("kernels"):
        diag["rpc_list_count"] = len(rpc_data["kernels"])
        for k in rpc_data["kernels"]:
            script_url = k.get("scriptUrl", "") or ""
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
                    "discovery_source": "web_rpc",
                }
            )
    else:
        diag["rpc_list_preview"] = str(rpc_data)[:400]

    # 2. Probe Kaggle public REST API v1 kernels/list (works unauthenticated too if not WAF-blocked!)
    api_url = (
        f"https://www.kaggle.com/api/v1/kernels/list"
        f"?competition={urllib.parse.quote(COMPETITION_SLUG)}"
        f"&sortBy=scoreDescending&pageSize=25"
    )
    api_items: list[dict[str, Any]] = []
    try:
        ra = api_sess.get(api_url, headers={"Accept": "application/json"}, timeout=45)
        diag["api_v1_list_status"] = ra.status_code
        diag["api_v1_list_ct"] = ra.headers.get("Content-Type", "")
        diag["api_v1_list_len"] = len(ra.content)
        if ra.status_code == 200 and ra.text.strip():
            try:
                parsed = ra.json()
                if isinstance(parsed, list):
                    api_items = parsed
                    diag["api_v1_list_count"] = len(api_items)
                else:
                    diag["api_v1_list_preview"] = str(parsed)[:400]
            except Exception:
                diag["api_v1_list_preview"] = ra.text[:400]
    except Exception as exc:
        diag["api_v1_list_err"] = str(exc)

    # 3. Also test `kaggle kernels list` CLI directly (with `six` installed)
    cli_list = run_cmd(
        ["kaggle", "kernels", "list", "--competition", COMPETITION_SLUG, "--sort-by", "scoreDescending", "--page-size", "15", "-v"],
        timeout=60,
    )
    diag["cli_list_ok"] = cli_list["ok"]
    diag["cli_list_preview"] = (cli_list["stdout"] or cli_list["stderr"])[:500]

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
                        "discovery_source": "api_v1",
                    }
                )
    elif candidates and api_items:
        diag["api_v1_top10_refs"] = [x.get("ref") for x in api_items[:10]]

    if not candidates:
        diag["used_fallback_slugs"] = True
        for item in FALLBACK_TOP_SLUGS:
            c = dict(item)
            c["discovery_source"] = "fallback_snapshot"
            candidates.append(c)

    seen: set[str] = set()
    unique: list[dict[str, Any]] = []
    for c in candidates:
        r = c["ref"].strip().lower()
        if r and r not in seen:
            seen.add(r)
            unique.append(c)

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
        out_text = (
            out_text[: MAX_GIT_FILE_BYTES // 2]
            + "\n... [TRUNCATED FOR GIT; SEE ACTIONS ARTIFACT] ...\n"
            + out_text[-(MAX_GIT_FILE_BYTES // 3) :]
        )
    if stats["cells_with_outputs"] > 0:
        out_outputs_txt.write_text(out_text, encoding="utf-8")
    return stats


def collect_datasources_from_obj(obj: Any, ds_refs: set[str], kr_refs: set[str], comp_refs: set[str], model_refs: set[str]) -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            kl = k.lower()
            if isinstance(v, str):
                if v.startswith("/datasets/"):
                    parts = [p for p in v.split("/") if p]
                    if len(parts) >= 3:
                        ds_refs.add(f"{parts[1]}/{parts[2]}")
                elif v.startswith("/code/") and kl in ("datasourceurl", "kernelurl", "url", "scripturl", "reference"):
                    parts = [p for p in v.split("/") if p]
                    if len(parts) >= 3:
                        kr_refs.add(f"{parts[1]}/{parts[2]}")
                elif v.startswith("/competitions/") and kl in ("datasourceurl", "competitionurl", "url"):
                    parts = [p for p in v.split("/") if p]
                    if len(parts) >= 2:
                        comp_refs.add(parts[1])
                elif v.startswith("/models/"):
                    parts = [p for p in v.split("/") if p]
                    if len(parts) >= 3:
                        model_refs.add(f"{parts[1]}/{parts[2]}")
            elif kl in ("datasetsources", "dataset_sources", "datasetdatasources") and isinstance(v, list):
                for item in v:
                    if isinstance(item, str) and "/" in item:
                        ds_refs.add(item.strip("/"))
                    else:
                        collect_datasources_from_obj(item, ds_refs, kr_refs, comp_refs, model_refs)
                continue
            elif kl in ("kernelsources", "kernel_sources", "kerneldatasources") and isinstance(v, list):
                for item in v:
                    if isinstance(item, str) and "/" in item:
                        kr_refs.add(item.strip("/"))
                    else:
                        collect_datasources_from_obj(item, ds_refs, kr_refs, comp_refs, model_refs)
                continue
            collect_datasources_from_obj(v, ds_refs, kr_refs, comp_refs, model_refs)
    elif isinstance(obj, list):
        for item in obj:
            collect_datasources_from_obj(item, ds_refs, kr_refs, comp_refs, model_refs)


def fetch_kernel_via_web(web_sess: requests.Session, owner: str, slug: str, raw_kdir: pathlib.Path, version_id: int | None) -> dict[str, Any]:
    info: dict[str, Any] = {}
    url = f"https://www.kaggle.com/code/{owner}/{slug}"
    r = web_sess.get(url, timeout=45, allow_redirects=True)
    info["page_status"] = r.status_code
    info["page_len"] = len(r.text)
    info["page_ct"] = r.headers.get("Content-Type", "")
    states = extract_kaggle_state_balanced(r.text) if r.status_code == 200 else []
    info["state_blocks"] = len(states)
    if not states and r.status_code == 200:
        info["page_head"] = r.text[:400].replace("\n", " ")

    ds_refs: set[str] = set()
    kr_refs: set[str] = set()
    comp_refs: set[str] = set()
    model_refs: set[str] = set()
    output_file_urls: list[dict[str, Any]] = []

    if states:
        (raw_kdir / "web_page_state.json").write_text(json.dumps(states, indent=2, default=str), encoding="utf-8")
        blob_str = json.dumps(states, default=str)
        if not version_id:
            for pat in (r'"scriptVersionId"\s*:\s*(\d+)', r'"currentKernelVersionId"\s*:\s*(\d+)', r'"versionId"\s*:\s*(\d+)'):
                m = re.search(pat, blob_str)
                if m:
                    version_id = int(m.group(1))
                    break
        m_score = re.search(r'"bestPublicScore"\s*:\s*([0-9.]+)', blob_str)
        if m_score:
            info["page_best_public_score"] = float(m_score.group(1))
        m_ver = re.search(r'"versionNumber"\s*:\s*(\d+)', blob_str)
        if m_ver:
            info["version_number"] = int(m_ver.group(1))
        for field in ("renderedOutputUrl", "logUrl", "sourceCodeUrl", "notebookUrl"):
            m = re.search(rf'"{field}"\s*:\s*"(https?://[^"]+)"', blob_str)
            if m:
                info[field] = m.group(1)

        # Pull datasource references from structured state
        for st_obj in states:
            if "kernelRun" in st_obj or "dataSources" in st_obj or "kernel" in st_obj:
                collect_datasources_from_obj(st_obj, ds_refs, kr_refs, comp_refs, model_refs)
        kr_refs.discard(f"{owner}/{slug}")

    # Also query /input page for complete datasource list if needed
    gst, gdata, _ = post_rpc(
        web_sess,
        "kernels.KernelsService/GetKernel",
        {"userName": owner, "kernelSlug": slug},
    )
    info["rpc_get_kernel_status"] = gst
    if gst == 200 and isinstance(gdata, dict) and ("id" in gdata or "kernel" in gdata or "scriptVersionId" in gdata):
        (raw_kdir / "rpc_kernel_detail.json").write_text(json.dumps(gdata, indent=2, default=str), encoding="utf-8")
        collect_datasources_from_obj(gdata, ds_refs, kr_refs, comp_refs, model_refs)
        kr_refs.discard(f"{owner}/{slug}")
        if not version_id:
            m = re.search(r'"scriptVersionId"\s*:\s*(\d+)', json.dumps(gdata))
            if m:
                version_id = int(m.group(1))

    info["script_version_id"] = version_id
    info["web_dataset_sources"] = sorted(ds_refs)
    info["web_kernel_sources"] = sorted(kr_refs)
    info["web_competition_sources"] = sorted(comp_refs)
    info["web_model_sources"] = sorted(model_refs)

    if version_id:
        # Source code download (usually public!)
        src_url = f"https://www.kaggle.com/kernels/scriptcontent/{version_id}/download"
        tmp_dst = raw_kdir / "source_web" / f"{slug}.ipynb"
        dl = stream_download(web_sess, src_url, tmp_dst, max_bytes=100 * 1024 * 1024, timeout=90)
        info["scriptcontent_dl"] = dl
        if dl.get("ok"):
            cd = dl.get("content_disposition", "")
            m_fn = re.search(r'filename="?([^";]+)"?', cd)
            if m_fn and m_fn.group(1) != tmp_dst.name:
                target = tmp_dst.parent / pathlib.Path(m_fn.group(1)).name
                tmp_dst.rename(target)
                info["scriptcontent_file"] = str(target.relative_to(raw_kdir))
            else:
                info["scriptcontent_file"] = str(tmp_dst.relative_to(raw_kdir))

        # Rendered notebook JSON (often hosted on GCS signed URL in renderedOutputUrl!)
        # Also RPC GetKernelVersionLog
        lst, ldata, _ = post_rpc(
            web_sess,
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

        # RPC ListKernelVersionOutputFiles
        ost, odata, _ = post_rpc(
            web_sess,
            "kernels.KernelsService/ListKernelVersionOutputFiles",
            {"scriptVersionId": version_id, "pageSize": 200},
        )
        info["rpc_output_list_status"] = ost
        if ost == 200 and isinstance(odata, dict) and ("files" in odata or "outputFiles" in odata or "nodes" in odata):
            (raw_kdir / "rpc_output_files.json").write_text(json.dumps(odata, indent=2, default=str), encoding="utf-8")
            for item in (odata.get("files") or odata.get("outputFiles") or odata.get("nodes") or []):
                if isinstance(item, dict):
                    u = item.get("url") or item.get("downloadUrl")
                    fn = item.get("fileName") or item.get("name")
                    if fn:
                        output_file_urls.append({"name": fn, "url": u, "size": item.get("totalBytes") or item.get("size")})
            info["rpc_output_files"] = len(output_file_urls)

        # RPC ListKernelVersionDataSources (get exact input datasets & upstream kernels!)
        dst_st, dst_data, _ = post_rpc(
            web_sess,
            "kernels.KernelsService/ListKernelSessionDataSources",
            {"scriptVersionId": version_id},
        )
        info["rpc_ds_status"] = dst_st
        if dst_st == 200 and isinstance(dst_data, dict):
            (raw_kdir / "rpc_datasources.json").write_text(json.dumps(dst_data, indent=2, default=str), encoding="utf-8")
            collect_datasources_from_obj(dst_data, ds_refs, kr_refs, comp_refs, model_refs)
            kr_refs.discard(f"{owner}/{slug}")
            info["web_dataset_sources"] = sorted(ds_refs)
            info["web_kernel_sources"] = sorted(kr_refs)

    # Fetch signed renderedOutputUrl (HTML with all cell outputs) & logUrl if present
    if info.get("renderedOutputUrl"):
        rd = web_sess.get(info["renderedOutputUrl"], timeout=60)
        info["rendered_output_status"] = rd.status_code
        if rd.status_code == 200 and rd.content:
            (raw_kdir / "rendered_output.html").write_bytes(rd.content)
            info["rendered_output_bytes"] = len(rd.content)

    if info.get("logUrl"):
        dl_log = stream_download(web_sess, info["logUrl"], raw_kdir / "logs" / "direct_kernel.log", max_bytes=50 * 1024 * 1024, timeout=60)
        info["log_url_dl"] = dl_log

    # Download individual output files if RPC gave direct URLs
    if DOWNLOAD_OUTPUTS and output_file_urls:
        max_b = MAX_SINGLE_OUTPUT_MB * 1024 * 1024
        out_dir = raw_kdir / "output"
        for item in output_file_urls:
            if item.get("url"):
                rel_name = item["name"].lstrip("/")
                stream_download(web_sess, item["url"], out_dir / rel_name, max_bytes=max_b, timeout=300)

    return info


def fetch_kernel_via_api(api_sess: requests.Session, owner: str, slug: str, raw_kdir: pathlib.Path, auth_mode: str) -> dict[str, Any]:
    """Use Kaggle v1 REST API & CLI (even unauthenticated pull works on many public endpoints!)."""
    res: dict[str, Any] = {}
    # Try REST API v1 pull directly (works for public notebooks sometimes even without auth!)
    pull_url = f"https://www.kaggle.com/api/v1/kernels/pull?userName={urllib.parse.quote(owner)}&kernelSlug={urllib.parse.quote(slug)}"
    try:
        rp = api_sess.get(pull_url, headers={"Accept": "application/json"}, timeout=90)
        res["api_pull_status"] = rp.status_code
        res["api_pull_ct"] = rp.headers.get("Content-Type", "")
        if rp.status_code == 200 and rp.text.strip():
            pdata = rp.json()
            src_dir = raw_kdir / "source_api"
            src_dir.mkdir(parents=True, exist_ok=True)
            meta = pdata.get("metadata") or {}
            blob = pdata.get("blob") or {}
            (src_dir / "kernel-metadata.json").write_text(json.dumps(meta, indent=2, default=str), encoding="utf-8")
            src_code = blob.get("source")
            if isinstance(src_code, str) and src_code.strip():
                is_nb = (blob.get("kernelType") or meta.get("kernelType") or "").lower() == "notebook" or src_code.lstrip().startswith("{")
                ext = ".ipynb" if is_nb else ".py"
                (src_dir / f"{slug}{ext}").write_text(src_code, encoding="utf-8")
                res["api_pull_source_bytes"] = len(src_code.encode("utf-8"))
        else:
            res["api_pull_preview"] = rp.text[:250]
    except Exception as exc:
        res["api_pull_err"] = str(exc)[:250]

    # Try REST API v1 kernel output listing (includes log + signed file download URLs!)
    out_url = f"https://www.kaggle.com/api/v1/kernels/output?userName={urllib.parse.quote(owner)}&kernelSlug={urllib.parse.quote(slug)}"
    try:
        ro = api_sess.get(out_url, headers={"Accept": "application/json"}, timeout=90)
        res["api_output_status"] = ro.status_code
        if ro.status_code == 200 and ro.text.strip():
            odata = ro.json()
            (raw_kdir / "api_v1_output.json").write_text(json.dumps(odata, indent=2, default=str), encoding="utf-8")
            if odata.get("log"):
                log_dir = raw_kdir / "logs"
                log_dir.mkdir(parents=True, exist_ok=True)
                (log_dir / "api_v1_kernel.log").write_text(str(odata["log"]), encoding="utf-8")
                res["api_log_bytes"] = len(str(odata["log"]))
            files = odata.get("files") or []
            res["api_output_file_count"] = len(files)
            if DOWNLOAD_OUTPUTS and files:
                out_dir = raw_kdir / "output"
                max_b = MAX_SINGLE_OUTPUT_MB * 1024 * 1024
                dl_count = 0
                for fi in files:
                    u = fi.get("url")
                    fn = fi.get("fileName")
                    if u and fn:
                        dst = out_dir / fn.lstrip("/")
                        if not dst.exists():
                            dlr = stream_download(api_sess, u, dst, max_bytes=max_b, timeout=300)
                            if dlr.get("ok"):
                                dl_count += 1
                res["api_output_downloaded"] = dl_count
        else:
            res["api_output_preview"] = ro.text[:250]
    except Exception as exc:
        res["api_output_err"] = str(exc)[:250]

    # If authenticated, also run `kaggle` CLI as backup if anything wasn't saved
    if auth_mode != "none":
        if not (raw_kdir / "source_api").exists():
            src_dir = raw_kdir / "source_cli"
            src_dir.mkdir(parents=True, exist_ok=True)
            pr = run_cmd(["kaggle", "kernels", "pull", "-m", "-p", str(src_dir), f"{owner}/{slug}"], timeout=120)
            res["cli_pull_ok"] = pr["ok"]
        if DOWNLOAD_OUTPUTS and not ((raw_kdir / "output").exists() and any((raw_kdir / "output").rglob("*"))):
            out_dir = raw_kdir / "output"
            out_dir.mkdir(parents=True, exist_ok=True)
            orr = run_cmd(["kaggle", "kernels", "output", f"{owner}/{slug}", "-p", str(out_dir)], timeout=600)
            res["cli_output_ok"] = orr["ok"]
            res["cli_output_msg"] = (orr["stdout"] + " " + orr["stderr"]).strip()[:300]

    return res


def download_input_sources(
    api_sess: requests.Session,
    dataset_refs: set[str],
    kernel_refs: set[str],
    auth_mode: str,
) -> dict[str, Any]:
    summary: dict[str, Any] = {"datasets": {}, "kernels": {}, "competition": {}}
    total_bytes = 0
    max_total_bytes = MAX_TOTAL_INPUTS_MB * 1024 * 1024
    max_single_bytes = MAX_SINGLE_DATASET_MB * 1024 * 1024

    # 1. Competition data (always attempt when auth set; also check unauth status cleanly)
    if DOWNLOAD_COMPETITION:
        comp_dir = RAW_DIR / "inputs" / "competition"
        comp_dir.mkdir(parents=True, exist_ok=True)
        if auth_mode != "none":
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
                summary["competition"]["total_bytes"] = sum(x["size_bytes"] for x in summary["competition"]["inventory"])
        else:
            # Check if public API exposes file list
            rc = api_sess.get(f"https://www.kaggle.com/api/v1/competitions/data/list/{COMPETITION_SLUG}", timeout=30)
            summary["competition"]["unauth_list_status"] = rc.status_code
            summary["competition"]["files_list_ok"] = False
            summary["competition"]["download_ok"] = False
            summary["competition"]["download_msg"] = "Requires Kaggle credentials + accepted competition rules."

    if not DOWNLOAD_INPUTS:
        return summary

    # 2. Referenced public datasets (kagglehub / REST API v1 allows public dataset download even without auth!)
    for dref in sorted(dataset_refs):
        parts = dref.strip("/").split("/")
        if len(parts) < 2:
            continue
        owner, dslug = parts[0], parts[1]
        clean_ref = f"{owner}/{dslug}"
        dinfo: dict[str, Any] = {}
        est_bytes = 0
        try:
            rv = api_sess.get(f"https://www.kaggle.com/api/v1/datasets/view/{urllib.parse.quote(owner)}/{urllib.parse.quote(dslug)}", timeout=45)
            dinfo["view_status"] = rv.status_code
            if rv.status_code == 200 and rv.text.strip():
                dj = rv.json()
                est_bytes = int(dj.get("totalBytes") or 0)
                dinfo["title"] = dj.get("title")
                dinfo["total_bytes_reported"] = est_bytes
                dinfo["total_human"] = format_bytes(est_bytes)
                dinfo["current_version"] = dj.get("currentVersionNumber")
                dinfo["license"] = dj.get("licenseName")
                dinfo["last_updated"] = dj.get("lastUpdated")
        except Exception as exc:
            dinfo["view_err"] = str(exc)[:200]

        if est_bytes > max_single_bytes:
            dinfo["status"] = f"skipped_too_large ({format_bytes(est_bytes)} > {MAX_SINGLE_DATASET_MB} MB)"
        elif total_bytes + est_bytes > max_total_bytes:
            dinfo["status"] = "skipped_total_budget_exceeded"
        else:
            ddir = RAW_DIR / "inputs" / "datasets" / safe_slug(clean_ref)
            ddir.mkdir(parents=True, exist_ok=True)
            zip_dst = ddir / f"{dslug}.zip"
            dl_url = f"https://www.kaggle.com/api/v1/datasets/download/{urllib.parse.quote(owner)}/{urllib.parse.quote(dslug)}"
            dlr = stream_download(api_sess, dl_url, zip_dst, max_bytes=max_single_bytes, timeout=300)
            dinfo["api_dl"] = dlr
            if dlr.get("ok") and zip_dst.exists():
                try:
                    with zipfile.ZipFile(zip_dst, "r") as zf:
                        zf.extractall(ddir)
                    zip_dst.unlink(missing_ok=True)
                    dinfo["status"] = "downloaded"
                except Exception as exc:
                    dinfo["unzip_err"] = str(exc)[:200]
                    dinfo["status"] = "downloaded_zip"
            elif auth_mode != "none":
                dl_cli = run_cmd(["kaggle", "datasets", "download", clean_ref, "-p", str(ddir), "--unzip"], timeout=300)
                dinfo["cli_dl_ok"] = dl_cli["ok"]
                dinfo["status"] = "downloaded" if dl_cli["ok"] else "download_failed"
            else:
                dinfo["status"] = f"failed_unauth (status={dlr.get('status')})"
            inv = inventory_dir(ddir)
            dinfo["file_count"] = len(inv)
            actual_bytes = sum(x["size_bytes"] for x in inv)
            dinfo["actual_bytes"] = actual_bytes
            dinfo["actual_human"] = format_bytes(actual_bytes)
            dinfo["files"] = inv[:200]
            total_bytes += actual_bytes
        summary["datasets"][clean_ref] = dinfo

    # 3. Referenced upstream kernels (pull source + output via API even unauth!)
    for kref in sorted(kernel_refs):
        parts = kref.strip("/").split("/")
        if len(parts) < 2:
            continue
        owner, kslug = parts[0], parts[1]
        clean_ref = f"{owner}/{kslug}"
        kdir = RAW_DIR / "inputs" / "kernels" / safe_slug(clean_ref)
        kdir.mkdir(parents=True, exist_ok=True)
        kinfo = fetch_kernel_via_api(api_sess, owner, kslug, kdir, auth_mode)
        inv = inventory_dir(kdir)
        actual_bytes = sum(x["size_bytes"] for x in inv)
        kinfo["actual_bytes"] = actual_bytes
        kinfo["actual_human"] = format_bytes(actual_bytes)
        kinfo["file_count"] = len(inv)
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
    if src.stat().st_size <= max_bytes:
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
    by_role: dict[str, dict[str, list[str]]] = {"submission_zip": {}, "invsqrt": {}, "dqi": {}, "dfthcsos_npz": {}}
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
        f"- **Auth Mode:** `{auth['auth_mode']}` | **Any Secret Set:** `{auth['any_secret_set']}`",
        f"- **Kaggle CLI:** `{auth['kaggle_cli_version']}`",
        f"- **Competition Files Auth OK:** `{auth['competition_files_auth_ok']}`",
        f"- **Secrets Presence (boolean only):** `{json.dumps(auth['env_presence'])}`",
        "",
        "## Top 10 Highest-Scoring Public Notebooks",
        "",
        "| Rank | Kernel Ref | Score | Title | Source | Logs | Outputs | Datasets | Upstream Kernels |",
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
            lines.append("- _None downloaded._")
        else:
            for h, owners in groups.items():
                lines.append(f"- **`{h}`** ({len(owners)}x): " + ", ".join(owners))
        lines.append("")

    lines.extend(["## Referenced Input Datasets", ""])
    ds_map = (inventory.get("inputs") or {}).get("datasets", {})
    if not ds_map:
        lines.append("_None extracted._")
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
        lines.append("_None extracted._")
    else:
        lines.append("| Kernel Ref | API Pull | API Output Files | Downloaded | Size |")
        lines.append("| --- | :---: | ---: | ---: | ---: |")
        for kref, kinfo in sorted(kr_map.items()):
            lines.append(
                f"| `{kref}` | `{kinfo.get('api_pull_status')}` | "
                f"{kinfo.get('api_output_file_count', '-')} | "
                f"{kinfo.get('api_output_downloaded', '-')} | "
                f"{kinfo.get('actual_human', '-')} |"
            )

    comp = (inventory.get("inputs") or {}).get("competition", {})
    lines.extend(["", "## Competition Data", ""])
    lines.append(f"- `files_list_ok`: `{comp.get('files_list_ok')}` | `download_ok`: `{comp.get('download_ok')}`")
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
        lines.append(f"- **Git Files:** `{rec.get('git_files', [])}`")
        if rec.get("dataset_sources"):
            lines.append(f"- **Dataset Sources ({len(rec['dataset_sources'])}):** {', '.join(f'`{d}`' for d in rec['dataset_sources'])}")
        if rec.get("kernel_sources"):
            lines.append(f"- **Kernel Sources ({len(rec['kernel_sources'])}):** {', '.join(f'`{k}`' for k in rec['kernel_sources'])}")
        if rec.get("output_inventory"):
            lines.append(f"- **Output Files ({len(rec['output_inventory'])}):**")
            for f in rec["output_inventory"][:40]:
                lines.append(f"  - `{f['rel_path']}` ({f['size_human']}, sha256=`{(f.get('sha256') or '')[:12]}`)")
                zc = f.get("zip_contents")
                if zc and zc.get("valid_zip"):
                    lines.append(f"    - Zip contains {len(zc['members'])} entries")
        lines.append("")

    return "\n".join(lines)


def main() -> int:
    # Clean previous git mirror of top10 so stale files don't linger
    if GIT_SUBMISSIONS_DIR.exists():
        shutil.rmtree(GIT_SUBMISSIONS_DIR)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    GIT_SUBMISSIONS_DIR.mkdir(parents=True, exist_ok=True)
    GIT_METRIC_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_DIR.mkdir(parents=True, exist_ok=True)

    print("=== [1/5] Configuring Kaggle Auth ===")
    auth = setup_kaggle_auth()
    print(json.dumps(auth, indent=2))

    web_sess = make_session(with_api_auth=False)
    api_sess = make_session(with_api_auth=True)

    print("=== [2/5] Discovering Top-10 Kernels ===")
    top_kernels, disc_diag = discover_top_kernels(web_sess, api_sess)
    print(f"Discovered {len(top_kernels)} kernels.")
    print(f"Diag: {json.dumps(disc_diag, default=str)[:1500]}")
    for i, k in enumerate(top_kernels, 1):
        print(f"  #{i:02d} {k['ref']}  score={k.get('score')}  src={k.get('discovery_source')}  ver={k.get('script_version_id')}")

    print("=== [3/5] Pulling Official Metric Notebook ===")
    metric_raw = RAW_DIR / "metric"
    metric_raw.mkdir(parents=True, exist_ok=True)
    metric_web = fetch_kernel_via_web(web_sess, "metric", "google-quantum-ai-metric", metric_raw, None)
    metric_api = fetch_kernel_via_api(api_sess, "metric", "google-quantum-ai-metric", metric_raw, auth["auth_mode"])
    for src_sub in (metric_raw / "source_api", metric_raw / "source_cli", metric_raw / "source_web"):
        if src_sub.exists():
            for p in sorted(src_sub.iterdir()):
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
        api_info = fetch_kernel_via_api(api_sess, owner, slug, raw_kdir, auth["auth_mode"])
        web_info = fetch_kernel_via_web(web_sess, owner, slug, raw_kdir, k.get("script_version_id"))

        # Merge metadata & datasource lists
        ds_sources: set[str] = set(web_info.get("web_dataset_sources") or [])
        kr_sources: set[str] = set(web_info.get("web_kernel_sources") or [])
        comp_sources: set[str] = set(web_info.get("web_competition_sources") or [])

        meta_written = False
        for mp in (raw_kdir / "source_api" / "kernel-metadata.json", raw_kdir / "source_cli" / "kernel-metadata.json"):
            if mp.exists():
                try:
                    meta = json.loads(mp.read_text(encoding="utf-8"))
                    for key in ("datasetDataSources", "dataset_sources", "datasetSources"):
                        for v in (meta.get(key) or []):
                            if isinstance(v, str) and "/" in v:
                                ds_sources.add(v.strip("/"))
                    for key in ("kernelDataSources", "kernel_sources", "kernelSources"):
                        for v in (meta.get(key) or []):
                            if isinstance(v, str) and "/" in v:
                                kr_sources.add(v.strip("/"))
                    for key in ("competitionDataSources", "competition_sources", "competitionSources"):
                        for v in (meta.get(key) or []):
                            if isinstance(v, str):
                                comp_sources.add(v.strip("/"))
                    if not meta_written:
                        shutil.copy2(mp, git_kdir / "kernel-metadata.json")
                        meta_written = True
                except Exception:
                    pass

        if not meta_written:
            synth = {
                "id": ref,
                "title": k.get("title"),
                "score": web_info.get("page_best_public_score") or k.get("score"),
                "script_version_id": web_info.get("script_version_id"),
                "version_number": web_info.get("version_number"),
                "dataset_sources": sorted(ds_sources),
                "kernel_sources": sorted(kr_sources),
                "competition_sources": sorted(comp_sources or {COMPETITION_SLUG}),
                "source": "synthesized_from_web",
            }
            (git_kdir / "kernel-metadata.json").write_text(json.dumps(synth, indent=2), encoding="utf-8")

        kr_sources.discard(ref)
        all_dataset_refs.update(ds_sources)
        all_kernel_refs.update(kr_sources)

        # Copy source code into git-friendly folder & extract readable .py + cell outputs
        source_saved = False
        nb_stats: dict[str, Any] = {}
        chosen_nb: pathlib.Path | None = None
        for src_sub in (raw_kdir / "source_api", raw_kdir / "source_cli", raw_kdir / "source_web"):
            if not src_sub.exists():
                continue
            for p in sorted(src_sub.iterdir()):
                if p.is_file() and p.name != "kernel-metadata.json" and p.suffix in (".ipynb", ".py", ".r", ".R", ".rmd", ".jl"):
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

        # Also extract `/kaggle/input/...` paths referenced directly inside source code!
        code_text_for_scan = ""
        if (git_kdir / "notebook_code.py").exists():
            code_text_for_scan = (git_kdir / "notebook_code.py").read_text(encoding="utf-8", errors="replace")
        else:
            for p in git_kdir.glob("*.py"):
                code_text_for_scan += p.read_text(encoding="utf-8", errors="replace")
        input_paths_in_code = sorted(set(re.findall(r"/kaggle/input/[A-Za-z0-9_./-]+", code_text_for_scan)))[:100]

        # Copy logs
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

        # Extract <pre> stdout blocks from rendered_output.html if present
        rhtml = raw_kdir / "rendered_output.html"
        if rhtml.exists() and rhtml.stat().st_size > 0:
            raw_html = rhtml.read_text(encoding="utf-8", errors="replace")
            cleaned = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", raw_html, flags=re.DOTALL | re.IGNORECASE)
            pre_blocks = re.findall(r"<pre[^>]*>(.*?)</pre>", cleaned, flags=re.DOTALL | re.IGNORECASE)
            if pre_blocks:
                pre_txt = "\n---\n".join(html.unescape(re.sub(r"<[^>]+>", "", b)) for b in pre_blocks)
                p_out = raw_kdir / "rendered_pre_blocks.txt"
                p_out.write_text(pre_txt, encoding="utf-8")
                copy_log_truncated(p_out, git_kdir / "rendered_pre_blocks.txt", max_bytes=512 * 1024)

        out_inv = inventory_dir(raw_kdir / "output")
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
            "input_paths_in_code": input_paths_in_code,
            "web_info": {kk: vv for kk, vv in web_info.items() if kk not in ("renderedOutputUrl", "logUrl", "sourceCodeUrl", "notebookUrl")},
            "api_info": api_info,
            "output_inventory": out_inv,
        }
        (git_kdir / "manifest.json").write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")
        manifest["git_files"] = sorted(str(p.relative_to(git_kdir)) for p in git_kdir.rglob("*") if p.is_file())
        kernel_records.append(manifest)
        print(
            f"  api_pull={api_info.get('api_pull_status')} api_out={api_info.get('api_output_status')} "
            f"web_states={web_info.get('state_blocks')} ver={web_info.get('script_version_id')} "
            f"source={source_saved} logs={logs_saved} outputs={len(out_inv)} "
            f"ds={len(ds_sources)} kr={len(kr_sources)}"
        )

    print("\n=== [5/5] Downloading Referenced Input Datasets, Upstream Kernels & Competition Data ===")
    print(f"Unique dataset refs ({len(all_dataset_refs)}): {sorted(all_dataset_refs)}")
    print(f"Unique upstream kernel refs ({len(all_kernel_refs)}): {sorted(all_kernel_refs)}")
    inputs_summary = download_input_sources(api_sess, all_dataset_refs, all_kernel_refs, auth["auth_mode"])

    dedup = build_circuit_dedup_table(kernel_records)
    inventory = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "competition": COMPETITION_SLUG,
        "competition_id": COMPETITION_ID,
        "target_url": TARGET_URL,
        "auth": auth,
        "discovery_diag": disc_diag,
        "metric": {
            "web": {kk: vv for kk, vv in metric_web.items() if kk not in ("renderedOutputUrl", "logUrl", "sourceCodeUrl", "notebookUrl")},
            "api": metric_api,
        },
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
