#!/usr/bin/env python3
"""Discover, download, and inventory the top Kaggle competition notebooks.

The public HTML pages are always fetched. Notebook source/output archives and
referenced inputs use the Kaggle CLI when credentials are available, with a
public-API fallback. Every attempt and every resulting file is recorded in a
machine-readable manifest; missing material is never silently ignored.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import quote, unquote, urlencode, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
COMPETITION = "google-verifiable-quantum-circuit-compilation"
CODE_URL = (
    "https://www.kaggle.com/competitions/"
    f"{COMPETITION}/code?competitionId=161954&sortBy=scoreDescending"
    "&excludeNonAccessedDatasources=true"
)
USER_AGENT = "Mozilla/5.0 (compatible; vqcc-frontier-audit/1.0)"
HTTP = requests.Session()
HTTP.headers.update({"User-Agent": USER_AGENT})


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def safe_name(value: str) -> str:
    value = re.sub(r"[^A-Za-z0-9._-]+", "__", value.strip())
    return value.strip("._") or "unnamed"


def kernel_ref(item: dict[str, Any]) -> str:
    return f"{item['author']}/{item['slug']}"


def kernel_url(item: dict[str, Any]) -> str:
    return item.get("url") or f"https://www.kaggle.com/code/{kernel_ref(item)}"


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")
    temporary.replace(path)


def request_url(url: str, *, timeout: int = 90) -> requests.Response:
    last_error: Exception | None = None
    for attempt in range(4):
        try:
            response = HTTP.get(url, timeout=timeout, allow_redirects=True)
            if response.status_code >= 500:
                raise requests.HTTPError(f"HTTP {response.status_code} from {url}")
            return response
        except Exception as exc:  # network retries are intentional
            last_error = exc
            time.sleep(2**attempt)
    assert last_error is not None
    raise last_error


def save_response(
    response: requests.Response,
    path: Path,
    manifest: dict[str, Any],
    *,
    kind: str,
    source_url: str,
) -> dict[str, Any] | None:
    record: dict[str, Any] = {
        "kind": kind,
        "url": source_url,
        "final_url": response.url,
        "status": response.status_code,
        "content_type": response.headers.get("content-type", ""),
        "attempted_at_utc": utc_now(),
    }
    if response.status_code != 200:
        record["error"] = f"HTTP {response.status_code}"
        manifest["attempts"].append(record)
        return None
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(response.content)
    record.update(
        {
            "path": str(path),
            "bytes": path.stat().st_size,
            "sha256": sha256_file(path),
        }
    )
    manifest["files"].append(record)
    manifest["attempts"].append(record)
    return record


def extract_visible_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    return soup.get_text("\n", strip=True)


def extract_code_cells(html: str) -> str:
    """Best-effort server-rendered code-cell extraction.

    This supplements, but does not replace, the official .ipynb pulled through
    the Kaggle API. The complete HTML is retained as provenance either way.
    """
    soup = BeautifulSoup(html, "html.parser")
    blocks: list[str] = []
    for pre in soup.find_all("pre"):
        text = pre.get_text("", strip=False)
        if text.strip():
            blocks.append(text.rstrip())
    return "\n\n# %% Kaggle cell\n\n".join(blocks) + ("\n" if blocks else "")


def discover(limit: int = 10) -> list[dict[str, Any]]:
    response = request_url(CODE_URL, timeout=120)
    response.raise_for_status()
    html = response.text
    items: list[dict[str, Any]] = []
    seen: set[str] = set()
    # Kaggle's competition code page is server-rendered. Restrict each candidate
    # to the text following its /code/<author>/<slug> link, which contains the
    # card title and "Score: ..." label before the next card.
    pattern = re.compile(r'href=["\'](/code/([^/"\'?#]+)/([^/"\'?#]+))["\']')
    for match in pattern.finditer(html):
        path, author, slug = match.groups()
        if (author, slug) in seen:
            continue
        seen.add((author, slug))
        tail = html[match.end() : match.end() + 12000]
        score_match = re.search(r"Score:\s*([0-9]+(?:\.[0-9]+)?)", tail)
        if not score_match:
            continue
        title_match = re.search(r"<h[23][^>]*>(.*?)</h[23]>", tail, re.DOTALL)
        if title_match:
            title = BeautifulSoup(title_match.group(1), "html.parser").get_text(
                " ", strip=True
            )
        else:
            title = slug.replace("-", " ")
        version_match = re.search(r"historyVersion\s+(\d+)\s+of\s+(\d+)", tail)
        item: dict[str, Any] = {
            "author": unquote(author),
            "slug": unquote(slug),
            "title": title,
            "score": float(score_match.group(1)),
            "url": urljoin("https://www.kaggle.com", path),
            "captured_at_utc": utc_now(),
        }
        if version_match:
            item["version"] = int(version_match.group(2))
        items.append(item)
    for rank, item in enumerate(sorted(items, key=lambda row: -row["score"]), 1):
        item["rank"] = rank
    if len(items) < limit:
        raise RuntimeError(
            f"Only discovered {len(items)} scored notebooks; expected at least {limit}. "
            "Kaggle markup may have changed or the page may be consent-gated."
        )
    return items[:limit]


def configure_kaggle_auth() -> bool:
    username = os.environ.get("KAGGLE_USERNAME", "").strip()
    key = os.environ.get("KAGGLE_KEY", "").strip()
    if username and key:
        config_dir = Path.home() / ".kaggle"
        config_dir.mkdir(parents=True, exist_ok=True)
        config = config_dir / "kaggle.json"
        config.write_text(json.dumps({"username": username, "key": key}))
        config.chmod(0o600)
        return True
    token = os.environ.get("KAGGLE_TOKEN", "").strip()
    if token:
        config_dir = Path.home() / ".kaggle"
        config_dir.mkdir(parents=True, exist_ok=True)
        # Recent Kaggle clients accept a token file. Keep the JSON fallback for
        # older clients; the CLI reports a precise error if unsupported.
        (config_dir / "access_token").write_text(token)
        (config_dir / "access_token").chmod(0o600)
        return True
    return False


def run_command(command: list[str], *, cwd: Path, timeout: int = 1800) -> dict[str, Any]:
    started = time.time()
    try:
        completed = subprocess.run(
            command,
            cwd=cwd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=timeout,
            check=False,
        )
        return {
            "command": command,
            "returncode": completed.returncode,
            "seconds": round(time.time() - started, 3),
            "output_tail": completed.stdout[-20000:],
        }
    except Exception as exc:
        return {
            "command": command,
            "returncode": None,
            "seconds": round(time.time() - started, 3),
            "error": repr(exc),
        }


def looks_like_archive(path: Path) -> bool:
    try:
        with path.open("rb") as handle:
            magic = handle.read(4)
        return magic in {b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08"}
    except OSError:
        return False


def public_file_download(
    url: str,
    destination: Path,
    manifest: dict[str, Any],
    *,
    kind: str,
    timeout: int = 600,
) -> dict[str, Any] | None:
    """Stream a public or signed URL to disk and record its integrity."""
    record: dict[str, Any] = {
        "kind": kind,
        "url": url,
        "status": None,
        "attempted_at_utc": utc_now(),
    }
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(destination.suffix + ".part")
    last_error: Exception | None = None
    for attempt in range(4):
        try:
            with HTTP.get(url, timeout=timeout, stream=True, allow_redirects=True) as response:
                record.update(
                    {
                        "final_url": response.url,
                        "status": response.status_code,
                        "content_type": response.headers.get("content-type", ""),
                    }
                )
                if response.status_code != 200:
                    record["error"] = f"HTTP {response.status_code}"
                    manifest["attempts"].append(record)
                    return None
                digest = hashlib.sha256()
                size = 0
                with temporary.open("wb") as handle:
                    for chunk in response.iter_content(chunk_size=8 * 1024 * 1024):
                        if not chunk:
                            continue
                        handle.write(chunk)
                        digest.update(chunk)
                        size += len(chunk)
            if size == 0:
                raise ValueError("empty download")
            temporary.replace(destination)
            record.update(
                {
                    "path": str(destination),
                    "bytes": size,
                    "sha256": digest.hexdigest(),
                }
            )
            manifest["files"].append(record)
            manifest["attempts"].append(record)
            return record
        except Exception as exc:
            last_error = exc
            temporary.unlink(missing_ok=True)
            time.sleep(2**attempt)
    record["error"] = repr(last_error)
    manifest["attempts"].append(record)
    return None


def public_output_api(
    item: dict[str, Any], folder: Path, manifest: dict[str, Any]
) -> tuple[dict[str, str], str | None]:
    """List version-pinned public output files and logs through Kaggle's SDK API."""
    endpoint = "https://api.kaggle.com/v1/kernels.KernelsApiService/ListKernelSessionOutput"
    payload: dict[str, Any] = {
        "userName": item["author"],
        "kernelSlug": item["slug"],
        "pageSize": 100,
    }
    if item.get("version"):
        payload["versionLabel"] = f"v{item['version']}"
    files: dict[str, str] = {}
    combined_logs: list[str] = []
    page_token = ""
    for page in range(20):
        request_payload = dict(payload)
        if page_token:
            request_payload["pageToken"] = page_token
        record: dict[str, Any] = {
            "kind": "output:public-sdk-api",
            "url": endpoint,
            "request": request_payload,
            "page": page + 1,
            "attempted_at_utc": utc_now(),
        }
        try:
            response = HTTP.post(endpoint, json=request_payload, timeout=180)
            record.update(
                {
                    "status": response.status_code,
                    "content_type": response.headers.get("content-type", ""),
                }
            )
            if response.status_code != 200:
                record["error"] = f"HTTP {response.status_code}: {response.text[:500]}"
                manifest["attempts"].append(record)
                break
            data = response.json()
            page_path = folder / "output" / f"api-page-{page + 1}.json"
            page_path.parent.mkdir(parents=True, exist_ok=True)
            page_path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
            record.update(
                {
                    "path": str(page_path),
                    "bytes": page_path.stat().st_size,
                    "sha256": sha256_file(page_path),
                }
            )
            manifest["files"].append(record)
            manifest["attempts"].append(record)
            for entry in data.get("files") or data.get("filesNullable") or []:
                name = entry.get("fileName") or entry.get("file_name")
                url = entry.get("url")
                if name and url:
                    files[name] = url
            log = data.get("log") or data.get("logNullable")
            if log:
                combined_logs.append(str(log))
            page_token = data.get("nextPageToken") or data.get("next_page_token") or ""
            if not page_token:
                break
        except Exception as exc:
            record["error"] = repr(exc)
            manifest["attempts"].append(record)
            break
    if combined_logs:
        log_path = folder / "logs" / "kaggle-session-log.txt"
        log_path.parent.mkdir(parents=True, exist_ok=True)
        log_path.write_text("\n".join(combined_logs) + "\n")
        inventory_file(log_path, manifest, kind="log:public-sdk-api")
    return files, "\n".join(combined_logs) if combined_logs else None


def extract_signed_output_urls(html: str) -> dict[str, str]:
    """Extract deduplicated signed GCS URLs from a Kaggle output page."""
    urls: dict[str, str] = {}
    pattern = re.compile(
        r"https://storage\.googleapis\.com/kaggle-script-versions/\d+/output/[^\"'<>\\\s]+"
    )
    for match in pattern.finditer(html):
        url = match.group(0).replace("&amp;", "&")
        filename = Path(unquote(urlparse(url).path)).name
        if filename and filename not in urls:
            urls[filename] = url
    return urls


def public_archive_download(
    url: str,
    destination: Path,
    manifest: dict[str, Any],
    *,
    kind: str,
) -> dict[str, Any] | None:
    response = request_url(url, timeout=300)
    record: dict[str, Any] = {
        "kind": kind,
        "url": url,
        "final_url": response.url,
        "status": response.status_code,
        "content_type": response.headers.get("content-type", ""),
        "attempted_at_utc": utc_now(),
    }
    if response.status_code != 200:
        record["error"] = f"HTTP {response.status_code}"
        manifest["attempts"].append(record)
        return None
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(response.content)
    if not looks_like_archive(destination):
        record.update(
            {
                "error": "response was not a ZIP archive",
                "bytes": destination.stat().st_size,
            }
        )
        destination.unlink(missing_ok=True)
        manifest["attempts"].append(record)
        return None
    record.update(
        {
            "path": str(destination),
            "bytes": destination.stat().st_size,
            "sha256": sha256_file(destination),
        }
    )
    manifest["files"].append(record)
    manifest["attempts"].append(record)
    return record


def cli_archive_download(
    command: list[str],
    destination_dir: Path,
    archive_path: Path,
    manifest: dict[str, Any],
    *,
    kind: str,
    timeout: int = 3600,
) -> dict[str, Any] | None:
    destination_dir.mkdir(parents=True, exist_ok=True)
    result = run_command(command, cwd=destination_dir, timeout=timeout)
    manifest["commands"].append(result)
    if result["returncode"] != 0:
        return None
    candidates = sorted(destination_dir.rglob("*.zip"), key=lambda p: p.stat().st_size)
    if archive_path.exists() and looks_like_archive(archive_path):
        selected = archive_path
    elif candidates:
        selected = candidates[-1]
    else:
        # `kaggle kernels output` normally extracts directly into the target.
        files = [p for p in destination_dir.rglob("*") if p.is_file()]
        if not files:
            return None
        selected = files[0]
    if selected.suffix == ".zip":
        record = {
            "kind": kind,
            "path": str(selected),
            "bytes": selected.stat().st_size,
            "sha256": sha256_file(selected),
            "attempted_at_utc": utc_now(),
            "via": "kaggle-cli",
        }
        manifest["files"].append(record)
        manifest["attempts"].append(record)
        return record
    return None


def extract_archive(path: Path, destination: Path) -> list[str]:
    destination.mkdir(parents=True, exist_ok=True)
    extracted: list[str] = []
    with zipfile.ZipFile(path) as archive:
        for member in archive.infolist():
            target = (destination / member.filename).resolve()
            if destination.resolve() not in target.parents and target != destination.resolve():
                raise ValueError(f"Unsafe archive member: {member.filename}")
        archive.extractall(destination)
        extracted = archive.namelist()
    return extracted


def parse_input_references(html: str) -> dict[str, set[str]]:
    refs: dict[str, set[str]] = {
        "datasets": set(),
        "notebooks": set(),
        "competitions": set(),
    }
    for match in re.finditer(r'href=["\'](/datasets/)([^/"\'?#]+/[^/"\'?#]+)', html):
        refs["datasets"].add(unquote(match.group(2)).rstrip("/"))
    for match in re.finditer(r'href=["\'](/code/)([^/"\'?#]+/[^/"\'?#]+)', html):
        refs["notebooks"].add(unquote(match.group(2)).rstrip("/"))
    for match in re.finditer(
        r'href=["\'](/competitions/)([^/"\'?#]+)', html
    ):
        slug = unquote(match.group(2))
        if slug and slug != "161954":
            refs["competitions"].add(slug)
    return refs


def inventory_file(path: Path, manifest: dict[str, Any], *, kind: str) -> None:
    if not path.is_file():
        return
    if any(record.get("path") == str(path) for record in manifest["files"]):
        return
    manifest["files"].append(
        {
            "kind": kind,
            "path": str(path),
            "bytes": path.stat().st_size,
            "sha256": sha256_file(path),
            "inventoried_at_utc": utc_now(),
        }
    )


def public_web_log(
    item: dict[str, Any], folder: Path, manifest: dict[str, Any]
) -> str | None:
    """Fetch the public web log endpoint used by the Kaggle notebook UI."""
    params: dict[str, Any] = {
        "userName": item["author"],
        "kernelSlug": item["slug"],
        "pageSize": 100,
    }
    if item.get("version"):
        params["versionLabel"] = f"v{item['version']}"
    url = "https://www.kaggle.com/api/v1/kernels/output?" + urlencode(params)
    try:
        response = request_url(url, timeout=180)
        path = folder / "logs" / "kaggle-web-log-response.json"
        record = save_response(
            response,
            path,
            manifest,
            kind="log:public-web-api",
            source_url=url,
        )
        if not record:
            return None
        data = response.json()
        log = data.get("logNullable") or data.get("log")
        if not log:
            return None
        if isinstance(log, str):
            try:
                parsed = json.loads(log)
                if isinstance(parsed, list):
                    log = "\n".join(
                        str(entry.get("data", "")) for entry in parsed if isinstance(entry, dict)
                    )
            except json.JSONDecodeError:
                pass
        log_path = folder / "logs" / "kaggle-web-log.txt"
        log_path.write_text(str(log) + "\n")
        inventory_file(log_path, manifest, kind="log:public-web-api")
        return str(log)
    except Exception as exc:
        manifest["attempts"].append(
            {
                "kind": "log:public-web-api",
                "url": url,
                "error": repr(exc),
                "attempted_at_utc": utc_now(),
            }
        )
        return None


def export_notebook_json(
    path: Path, source_dir: Path, logs_dir: Path
) -> dict[str, Any]:
    """Expand a Kaggle notebook JSON into reviewable source and output logs."""
    notebook = json.loads(path.read_text())
    cells = notebook.get("cells")
    if not isinstance(cells, list):
        raise ValueError("notebook JSON has no cells list")
    source_parts: list[str] = []
    output_parts: list[str] = []
    for index, cell in enumerate(cells):
        cell_type = cell.get("cell_type", "unknown")
        source = cell.get("source", "")
        if isinstance(source, list):
            source = "".join(source)
        source_parts.append(f"# %% cell {index} [{cell_type}]\n{source}\n")
        for output in cell.get("outputs", []):
            output_parts.append(f"# %% cell {index} output\n")
            text = output.get("text")
            if text is None:
                text = output.get("data", {}).get("text/plain")
            if text is not None:
                if isinstance(text, list):
                    text = "".join(text)
                output_parts.append(str(text) + "\n")
            if output.get("ename"):
                output_parts.append(
                    f"{output.get('ename')}: {output.get('evalue', '')}\n"
                )
    source_dir.mkdir(parents=True, exist_ok=True)
    logs_dir.mkdir(parents=True, exist_ok=True)
    (source_dir / "notebook-source.py").write_text("\n".join(source_parts))
    (logs_dir / "notebook-outputs.txt").write_text("\n".join(output_parts))
    return {
        "cells": len(cells),
        "code_cells": sum(cell.get("cell_type") == "code" for cell in cells),
        "output_records": sum(len(cell.get("outputs", [])) for cell in cells),
    }


def download_one(
    item: dict[str, Any],
    root: Path,
    manifest: dict[str, Any],
    *,
    authenticated: bool,
    download_inputs: bool,
) -> dict[str, Any]:
    ref = kernel_ref(item)
    item = {**item, "url": kernel_url(item)}
    folder = root / "notebooks" / safe_name(ref)
    result: dict[str, Any] = {
        **item,
        "kernel": ref,
        "directory": str(folder),
        "source": "missing",
        "output": "missing",
        "logs": "missing",
        "input_references": {},
    }
    page_html: list[str] = []
    signed_outputs: dict[str, str] = {}
    for label, suffix in (
        ("notebook", ""),
        ("notebook_tab", "/notebook"),
        ("input", "/input"),
        ("output", "/output"),
        ("log", "/log"),
    ):
        url = item["url"].rstrip("/") + suffix
        try:
            response = request_url(url, timeout=120)
            page_path = folder / "pages" / f"{label}.html"
            record = save_response(
                response,
                page_path,
                manifest,
                kind=f"page:{label}",
                source_url=url,
            )
            if record:
                text = extract_visible_text(response.text)
                (folder / "pages" / f"{label}.txt").write_text(text + "\n")
                inventory_file(
                    folder / "pages" / f"{label}.txt", manifest, kind=f"page-text:{label}"
                )
                page_html.append(response.text)
                if label == "output":
                    signed_outputs.update(extract_signed_output_urls(response.text))
            if label == "notebook":
                code = extract_code_cells(response.text)
                if code:
                    code_path = folder / "source" / "scraped-cells.py"
                    code_path.parent.mkdir(parents=True, exist_ok=True)
                    code_path.write_text(code)
                    inventory_file(code_path, manifest, kind="source:scraped")
                    result["source"] = "scraped-html"
            if label == "log":
                log_text = extract_visible_text(response.text)
                log_path = folder / "logs" / "kaggle-log-page.txt"
                log_path.parent.mkdir(parents=True, exist_ok=True)
                log_path.write_text(log_text + "\n")
                inventory_file(log_path, manifest, kind="log:page")
                result["logs"] = "scraped-page"
        except Exception as exc:
            manifest["attempts"].append(
                {
                    "kind": f"page:{label}",
                    "url": url,
                    "error": repr(exc),
                    "attempted_at_utc": utc_now(),
                }
            )

    api_files, api_log = public_output_api(item, folder, manifest)
    signed_outputs.update(api_files)
    if api_log:
        result["logs"] = "public-sdk-api"
    web_log = public_web_log(item, folder, manifest)
    if web_log and result["logs"] == "missing":
        result["logs"] = "public-web-api"

    source_dir = folder / "source"
    output_dir = folder / "output"
    logs_dir = folder / "logs"
    source_archive = folder / "source.zip"
    output_archive = folder / "output.zip"
    version_id = item.get("script_version_id") or item.get("version_id") or item.get("id")
    script_json: Path | None = None
    if version_id:
        script_json = folder / f"scriptcontent-{version_id}.json"
        json_record = public_file_download(
            f"https://www.kaggle.com/kernels/scriptcontent/{version_id}/download",
            script_json,
            manifest,
            kind="notebook:versioned-json",
        )
        if json_record:
            try:
                stats = export_notebook_json(script_json, source_dir, logs_dir)
                inventory_file(source_dir / "notebook-source.py", manifest, kind="source:notebook-json")
                inventory_file(logs_dir / "notebook-outputs.txt", manifest, kind="log:notebook-json")
                result["source"] = "versioned-json"
                result["logs"] = "notebook-json"
                result["notebook_json"] = stats
            except Exception as exc:
                manifest["attempts"].append(
                    {
                        "kind": "notebook:json-export",
                        "path": str(script_json),
                        "error": repr(exc),
                        "attempted_at_utc": utc_now(),
                    }
                )

    if authenticated and shutil.which("kaggle"):
        source_record = cli_archive_download(
            ["kaggle", "kernels", "pull", "-k", ref, "-p", str(source_dir), "-m"],
            source_dir,
            source_archive,
            manifest,
            kind="source:official",
            timeout=900,
        )
        if source_record:
            result["source"] = "official-archive"
        output_record = cli_archive_download(
            ["kaggle", "kernels", "output", "-k", ref, "-p", str(output_dir)],
            output_dir,
            output_archive,
            manifest,
            kind="output:official",
            timeout=3600,
        )
        if output_record:
            result["output"] = "official-archive"

    if not signed_outputs:
        for page in page_html:
            signed_outputs.update(extract_signed_output_urls(page))
    for filename, signed_url in sorted(signed_outputs.items()):
        relative = Path(filename)
        if relative.is_absolute() or ".." in relative.parts:
            manifest["attempts"].append(
                {
                    "kind": "output:signed-public-file",
                    "file_name": filename,
                    "error": "unsafe output path",
                    "attempted_at_utc": utc_now(),
                }
            )
            continue
        destination = output_dir / relative
        record = public_file_download(
            signed_url,
            destination,
            manifest,
            kind="output:signed-public-file",
        )
        if record:
            result["output"] = "signed-public-file"
            if filename == "submission.zip":
                extract_archive(destination, output_dir / "submission")
                result["submission_archive"] = str(destination)
    if not signed_outputs and not output_archive.exists() and not authenticated:
        manifest["attempts"].append(
            {
                "kind": "output:signed-public-file",
                "url": item["url"].rstrip("/") + "/output",
                "error": "no signed output URLs found in public page",
                "attempted_at_utc": utc_now(),
            }
        )
    if not authenticated:
        quoted = quote(ref, safe="/")
        source_record = public_archive_download(
            f"https://www.kaggle.com/api/v1/kernels/pull/{quoted}",
            source_archive,
            manifest,
            kind="source:public-api",
        )
        if source_record:
            result["source"] = "public-api-archive"
        output_record = public_archive_download(
            f"https://www.kaggle.com/api/v1/kernels/output/{quoted}",
            output_archive,
            manifest,
            kind="output:public-api",
        )
        if output_record:
            result["output"] = "public-api-archive"

    if source_archive.exists() and looks_like_archive(source_archive):
        extract_archive(source_archive, source_dir / "extracted")
    if output_archive.exists() and looks_like_archive(output_archive):
        extract_archive(output_archive, output_dir / "extracted")
    # Inventory CLI-extracted files and any logs shipped with an output.
    for subtree, kind in ((source_dir, "source:file"), (output_dir, "output:file")):
        if subtree.exists():
            for path in sorted(subtree.rglob("*")):
                if path.is_file() and path != (source_archive if subtree == source_dir else output_archive):
                    inventory_file(path, manifest, kind=kind)
                    if path.suffix.lower() in {".log", ".txt"} and "log" in path.name.lower():
                        result["logs"] = "output-file"

    references: dict[str, set[str]] = {
        "datasets": set(),
        "notebooks": set(),
        "competitions": set(),
    }
    for html in page_html:
        parsed = parse_input_references(html)
        for key in references:
            references[key].update(parsed[key])
    result["input_references"] = {key: sorted(value) for key, value in references.items()}

    if download_inputs:
        download_referenced_inputs(result, root, manifest, authenticated)
    return result


def download_referenced_inputs(
    notebook: dict[str, Any], root: Path, manifest: dict[str, Any], authenticated: bool
) -> None:
    refs = notebook.get("input_references", {})
    downloaded: dict[str, str] = {}
    for dataset in refs.get("datasets", []):
        destination = root / "inputs" / "datasets" / safe_name(dataset)
        record = None
        if authenticated and shutil.which("kaggle"):
            record = cli_archive_download(
                ["kaggle", "datasets", "download", "-d", dataset, "-p", str(destination)],
                destination,
                destination / "dataset.zip",
                manifest,
                kind="input:dataset",
                timeout=3600,
            )
        if record is None:
            record = public_archive_download(
                f"https://www.kaggle.com/api/v1/datasets/download/{quote(dataset, safe='/')}",
                destination / "dataset.zip",
                manifest,
                kind="input:dataset-public-api",
            )
        if record and record.get("path"):
            archive = Path(record["path"])
            if archive.suffix == ".zip":
                extract_archive(archive, destination / "extracted")
            downloaded[f"dataset:{dataset}"] = record.get("sha256", "")
    for kernel in refs.get("notebooks", []):
        destination = root / "inputs" / "notebooks" / safe_name(kernel)
        record = None
        if authenticated and shutil.which("kaggle"):
            record = cli_archive_download(
                ["kaggle", "kernels", "output", "-k", kernel, "-p", str(destination)],
                destination,
                destination / "notebook-output.zip",
                manifest,
                kind="input:notebook-output",
                timeout=3600,
            )
        if record is None:
            record = public_archive_download(
                f"https://www.kaggle.com/api/v1/kernels/output/{quote(kernel, safe='/')}",
                destination / "notebook-output.zip",
                manifest,
                kind="input:notebook-output-public-api",
            )
        if record and record.get("path"):
            archive = Path(record["path"])
            if archive.suffix == ".zip":
                extract_archive(archive, destination / "extracted")
            downloaded[f"notebook:{kernel}"] = record.get("sha256", "")
    # Competition data is downloaded once and referenced by all notebooks.
    competition = COMPETITION
    destination = root / "inputs" / "competitions" / competition
    record = None
    if authenticated and shutil.which("kaggle"):
        record = cli_archive_download(
            ["kaggle", "competitions", "download", "-c", competition, "-p", str(destination)],
            destination,
            destination / "competition.zip",
            manifest,
            kind="input:competition",
            timeout=5400,
        )
    if record is None:
        record = public_archive_download(
            f"https://www.kaggle.com/api/v1/competitions/download/{competition}",
            destination / "competition.zip",
            manifest,
            kind="input:competition-public-api",
        )
    if record and record.get("path"):
        archive = Path(record["path"])
        if archive.suffix == ".zip":
            extract_archive(archive, destination / "extracted")
        downloaded[f"competition:{competition}"] = record.get("sha256", "")
    notebook["downloaded_inputs"] = downloaded


def load_or_discover(manifest_path: Path, limit: int, refresh: bool) -> list[dict[str, Any]]:
    if manifest_path.exists() and not refresh:
        value = json.loads(manifest_path.read_text())
        return value["notebooks"][:limit]
    notebooks = discover(limit)
    write_json(
        manifest_path,
        {
            "competition": COMPETITION,
            "competition_id": 161954,
            "captured_at_utc": utc_now(),
            "source_url": CODE_URL,
            "sort": "scoreDescending",
            "exclude_non_accessed_datasources": True,
            "leaderboard_target": 35.26648,
            "notebooks": notebooks,
        },
    )
    return notebooks


def download(args: argparse.Namespace) -> int:
    root = args.root.resolve()
    root.mkdir(parents=True, exist_ok=True)
    authenticated = configure_kaggle_auth()
    notebooks = load_or_discover(args.manifest, args.limit, args.refresh_ranking)
    if args.only:
        needles = [needle.strip().lower() for needle in args.only if needle.strip()]
        notebooks = [
            item
            for item in notebooks
            if any(needle in kernel_ref(item).lower() for needle in needles)
        ]
        if not notebooks:
            print(f"No notebooks matched --only {args.only}", file=sys.stderr)
            return 2
    manifest: dict[str, Any] = {
        "schema_version": 1,
        "started_at_utc": utc_now(),
        "competition": COMPETITION,
        "authenticated": authenticated,
        "requested_notebooks": len(notebooks),
        "notebooks": [],
        "attempts": [],
        "files": [],
        "commands": [],
    }
    for index, item in enumerate(notebooks, 1):
        print(f"[{index}/{len(notebooks)}] {kernel_ref(item)}", flush=True)
        try:
            result = download_one(
                item,
                root,
                manifest,
                authenticated=authenticated,
                download_inputs=args.download_inputs,
            )
        except Exception as exc:
            result = {
                **item,
                "kernel": kernel_ref(item),
                "source": "error",
                "output": "error",
                "logs": "error",
                "error": repr(exc),
            }
            manifest["attempts"].append(
                {
                    "kind": "notebook",
                    "kernel": kernel_ref(item),
                    "error": repr(exc),
                    "attempted_at_utc": utc_now(),
                }
            )
        manifest["notebooks"].append(result)
        write_json(root / "manifest.json", manifest)
        write_json(root / "summary.json", summarize(manifest))

    manifest["finished_at_utc"] = utc_now()
    write_json(root / "manifest.json", manifest)
    summary = summarize(manifest)
    write_json(root / "summary.json", summary)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        write_json(args.report, summary)
    print(json.dumps(summary, indent=2), flush=True)
    if args.require_complete:
        valid_sources = {
            "scraped-html",
            "official-archive",
            "public-api-archive",
            "versioned-json",
        }
        valid_outputs = {
            "official-archive",
            "public-api-archive",
            "signed-public-file",
        }
        incomplete = [
            row["kernel"]
            for row in manifest["notebooks"]
            if row.get("source") not in valid_sources
            or row.get("output") not in valid_outputs
            or row.get("logs")
            not in {
                "scraped-page",
                "output-file",
                "notebook-json",
                "public-sdk-api",
                "public-web-api",
            }
        ]
        if incomplete:
            print("Incomplete notebook downloads: " + ", ".join(incomplete), file=sys.stderr)
            return 2
    return 0


def summarize(manifest: dict[str, Any]) -> dict[str, Any]:
    statuses: dict[str, int] = {}
    for row in manifest["notebooks"]:
        key = f"source={row.get('source')};output={row.get('output')};logs={row.get('logs')}"
        statuses[key] = statuses.get(key, 0) + 1
    total_bytes = sum(int(record.get("bytes", 0)) for record in manifest["files"])
    return {
        "schema_version": 1,
        "started_at_utc": manifest.get("started_at_utc"),
        "finished_at_utc": manifest.get("finished_at_utc"),
        "authenticated": manifest.get("authenticated"),
        "requested_notebooks": manifest.get("requested_notebooks"),
        "downloaded_notebook_records": len(manifest.get("notebooks", [])),
        "status_counts": statuses,
        "file_records": len(manifest.get("files", [])),
        "command_records": len(manifest.get("commands", [])),
        "failed_attempts": sum(
            1 for record in manifest.get("attempts", []) if record.get("error")
        ),
        "total_inventoried_bytes": total_bytes,
        "complete_source_and_output": sum(
            1
            for row in manifest.get("notebooks", [])
            if row.get("source")
            in {"scraped-html", "official-archive", "public-api-archive", "versioned-json"}
            and row.get("output")
            in {"official-archive", "public-api-archive", "signed-public-file"}
            and row.get("logs")
            in {
                "scraped-page",
                "output-file",
                "notebook-json",
                "public-sdk-api",
                "public-web-api",
            }
        ),
    }


def publish_audits(args: argparse.Namespace) -> int:
    """Collapse per-portfolio validator/auditor reports into one committed file."""
    audits_dir = args.root / "audits"
    portfolios: dict[str, dict[str, Any]] = {}
    for path in sorted(audits_dir.glob("*.json")):
        stem = path.name.removesuffix(".json")
        if "__" not in stem:
            continue
        tag, _, kind = stem.rpartition("__")
        record = json.loads(path.read_text())
        portfolios.setdefault(tag, {"tag": tag})[kind] = {
            key: value
            for key, value in record.items()
            if key in {"ok", "errors", "warnings", "archive_bytes", "layout", "circuits", "tasks", "npz"}
        }
    result = {
        "schema_version": 1,
        "generated_at_utc": utc_now(),
        "portfolios": [portfolios[tag] for tag in sorted(portfolios)],
        "summary": {
            "portfolios": len(portfolios),
            "valid": sum(
                1
                for row in portfolios.values()
                if row.get("validate", {}).get("ok") is True
            ),
            "invalid": sum(
                1
                for row in portfolios.values()
                if row.get("validate", {}).get("ok") is False
            ),
        },
    }
    write_json(args.output, result)
    print(json.dumps(result["summary"], indent=2), flush=True)
    return 0


def analyze(args: argparse.Namespace) -> int:
    root = args.root.resolve()
    records: list[dict[str, Any]] = []
    portfolios: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.name in {"manifest.json", "analysis.json"}:
            continue
        try:
            record: dict[str, Any] = {
                "path": str(path.relative_to(root)),
                "bytes": path.stat().st_size,
                "sha256": sha256_file(path),
            }
            if path.suffix.lower() == ".zip" and looks_like_archive(path):
                with zipfile.ZipFile(path) as archive:
                    names = archive.namelist()
                    record["zip_members"] = len(names)
                    submission_names = [
                        name for name in names if name.endswith("submission.zip")
                    ]
                    if "invsqrt.kmb" in names or "invsqrt.kmx" in names:
                        portfolio = inspect_portfolio_zip(path)
                        portfolios.append(portfolio)
                    elif submission_names:
                        record["nested_submission_archives"] = submission_names
            elif path.suffix.lower() == ".npz":
                record["kind"] = "numpy-factorization"
            records.append(record)
        except Exception as exc:
            errors.append({"path": str(path.relative_to(root)), "error": repr(exc)})
    result = {
        "schema_version": 1,
        "analyzed_at_utc": utc_now(),
        "root": str(root),
        "files": records,
        "portfolios": portfolios,
        "errors": errors,
        "summary": {
            "files": len(records),
            "bytes": sum(row["bytes"] for row in records),
            "portfolios": len(portfolios),
            "errors": len(errors),
        },
    }
    write_json(args.output, result)
    if args.compact_output:
        write_json(
            args.compact_output,
            {
                "schema_version": 1,
                "analyzed_at_utc": result["analyzed_at_utc"],
                "summary": result["summary"],
                "portfolios": [
                    {
                        "path": portfolio["path"],
                        "bytes": portfolio["bytes"],
                        "sha256": portfolio["sha256"],
                        "valid_layout": portfolio["valid_layout"],
                        "components": portfolio["components"],
                        "members": portfolio["members"],
                    }
                    for portfolio in portfolios
                ],
                "errors": errors,
            },
        )
    print(json.dumps(result["summary"], indent=2))
    for portfolio in portfolios:
        print(
            json.dumps(
                {
                    key: portfolio[key]
                    for key in ("path", "bytes", "sha256", "members", "components")
                },
                sort_keys=True,
            )
        )
    return 0


def inspect_portfolio_zip(path: Path) -> dict[str, Any]:
    with zipfile.ZipFile(path) as archive:
        infos = archive.infolist()
        names = [info.filename for info in infos]
        members: dict[str, dict[str, Any]] = {}
        for info in infos:
            if info.is_dir():
                continue
            digest = hashlib.sha256()
            with archive.open(info) as handle:
                for chunk in iter(lambda: handle.read(8 * 1024 * 1024), b""):
                    digest.update(chunk)
            members[info.filename] = {
                "bytes": info.file_size,
                "crc32": f"{info.CRC:08x}",
                "sha256": digest.hexdigest(),
            }
        angles = sorted(
            (name for name in names if re.fullmatch(r"dfthcsos/angle_k_\d+\.km[bx]", name)),
            key=lambda name: int(re.search(r"(\d+)\.km[bx]$", name).group(1)),
        )
        components = {
            "invsqrt": next((name for name in names if name in {"invsqrt.kmb", "invsqrt.kmx"}), None),
            "dqi": next((name for name in names if name in {"dqi.kmb", "dqi.kmx"}), None),
            "chemistry_loaders": angles,
            "chemistry_factorization": "dfthcsos/submission.npz"
            if "dfthcsos/submission.npz" in names
            else None,
        }
        return {
            "path": str(path),
            "bytes": path.stat().st_size,
            "sha256": sha256_file(path),
            "members": members,
            "components": components,
            "valid_layout": bool(
                components["invsqrt"]
                and components["dqi"]
                and angles
                and components["chemistry_factorization"]
                and [int(re.search(r"(\d+)\.km[bx]$", name).group(1)) for name in angles]
                == list(range(len(angles)))
            ),
        }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    discover_parser = subparsers.add_parser("discover", help="refresh the ranked notebook list")
    discover_parser.add_argument("--limit", type=int, default=10)
    discover_parser.add_argument("--output", type=Path, default=ROOT / "materials" / "top10-live.json")
    discover_parser.set_defaults(func=lambda args: (write_json(args.output, {"notebooks": discover(args.limit)}), 0)[1])

    download_parser = subparsers.add_parser("download", help="download notebooks, outputs, logs, and inputs")
    download_parser.add_argument("--manifest", type=Path, default=ROOT / "materials" / "top10.json")
    download_parser.add_argument("--root", type=Path, default=ROOT / "materials" / "downloads")
    download_parser.add_argument("--limit", type=int, default=10)
    download_parser.add_argument(
        "--only",
        action="append",
        default=[],
        help="restrict to notebooks whose author/slug contains any of these substrings",
    )
    download_parser.add_argument("--refresh-ranking", action="store_true")
    download_parser.add_argument("--download-inputs", action=argparse.BooleanOptionalAction, default=True)
    download_parser.add_argument("--require-complete", action=argparse.BooleanOptionalAction, default=True)
    download_parser.add_argument("--report", type=Path)
    download_parser.set_defaults(func=download)

    analyze_parser = subparsers.add_parser("analyze", help="hash and inspect downloaded materials")
    analyze_parser.add_argument("--root", type=Path, default=ROOT / "materials" / "downloads")
    analyze_parser.add_argument("--output", type=Path, default=ROOT / "materials" / "analysis.json")
    analyze_parser.add_argument(
        "--compact-output",
        type=Path,
        help="also write a small component-level summary suitable for committing",
    )
    analyze_parser.set_defaults(func=analyze)

    audits_parser = subparsers.add_parser(
        "publish-audits", help="merge validator and auditor reports into one file"
    )
    audits_parser.add_argument("--root", type=Path, default=ROOT / "materials" / "downloads")
    audits_parser.add_argument(
        "--output", type=Path, default=ROOT / "materials" / "portfolio-audits.json"
    )
    audits_parser.set_defaults(func=publish_audits)
    args = parser.parse_args()
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
