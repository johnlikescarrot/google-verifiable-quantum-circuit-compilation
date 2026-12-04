#!/usr/bin/env python3
"""Archive the ten highest-scoring public VQCC Kaggle notebooks.

Kaggle's current SDK protects notebook listing, while the legacy public REST
endpoints still expose public notebook source, output files, and execution logs
without credentials.  This script uses those endpoints, preserves a transparent
leaderboard snapshot, and stores large files once by SHA-256 so forked notebooks
do not multiply the archive size.

Compact manifests and reports are committed to the task branch by GitHub Actions.
The complete content-addressed archive is published as a workflow artifact.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tarfile
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

COMPETITION_SLUG = "google-verifiable-quantum-circuit-compilation"
COMPETITION_ID = "161954"
API_BASE = "https://www.kaggle.com/api/v1"
CODE_URL = (
    "https://www.kaggle.com/competitions/"
    f"{COMPETITION_SLUG}/code?competitionId={COMPETITION_ID}"
    "&sortBy=scoreDescending&excludeNonAccessedDatasources=true"
)
REPO_ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT_FILE = REPO_ROOT / "data" / "kaggle_top10_snapshot.json"
REQUEST_HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; VQCC-research-archiver/1.0)",
    "Accept": "application/json,text/html,application/xhtml+xml",
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def jsonable(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(k): jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [jsonable(v) for v in value]
    if isinstance(value, datetime):
        return value.isoformat()
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(jsonable(value), indent=2, sort_keys=True) + "\n", encoding="utf-8")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def request(session: requests.Session, method: str, url: str, *, attempts: int = 4, **kwargs: Any) -> requests.Response:
    last_error: Exception | None = None
    for attempt in range(attempts):
        try:
            response = session.request(method, url, timeout=kwargs.pop("timeout", (30, 300)), **kwargs)
            if response.status_code == 429 or response.status_code >= 500:
                raise requests.HTTPError(f"HTTP {response.status_code} from {url}", response=response)
            response.raise_for_status()
            return response
        except Exception as exc:  # Retry transient network and Kaggle throttling errors.
            last_error = exc
            if attempt + 1 < attempts:
                time.sleep(min(30, 2 ** (attempt + 1)))
    assert last_error is not None
    raise last_error


def get_json(session: requests.Session, url: str, **kwargs: Any) -> Any:
    response = request(session, "GET", url, **kwargs)
    return response.json()


def safe_relative_path(root: Path, remote_name: str) -> Path:
    parsed = urlparse(remote_name)
    name = parsed.path if parsed.scheme else remote_name
    relative = Path(name)
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError(f"Unsafe path from Kaggle: {remote_name!r}")
    target = (root / relative).resolve()
    root_resolved = root.resolve()
    if target != root_resolved and root_resolved not in target.parents:
        raise ValueError(f"Path escapes destination: {remote_name!r}")
    return target


def extract_archive(archive: Path, destination: Path) -> list[dict[str, Any]]:
    destination.mkdir(parents=True, exist_ok=True)
    if zipfile.is_zipfile(archive):
        with zipfile.ZipFile(archive) as handle:
            for info in handle.infolist():
                safe_relative_path(destination, info.filename)
                if info.is_dir():
                    safe_relative_path(destination, info.filename).mkdir(parents=True, exist_ok=True)
                else:
                    target = safe_relative_path(destination, info.filename)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with handle.open(info) as source, target.open("wb") as output:
                        output.write(source.read())
    elif tarfile.is_tarfile(archive):
        with tarfile.open(archive) as handle:
            for member in handle.getmembers():
                target = safe_relative_path(destination, member.name)
                if member.isdir():
                    target.mkdir(parents=True, exist_ok=True)
                elif member.isfile():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    source = handle.extractfile(member)
                    if source is not None:
                        with source, target.open("wb") as output:
                            output.write(source.read())
                else:
                    raise ValueError(f"Refusing non-regular tar member: {member.name}")
    else:
        raise ValueError(f"Unsupported archive type: {archive}")

    files = []
    for path in sorted(destination.rglob("*")):
        if path.is_file():
            files.append(
                {
                    "path": str(path.relative_to(destination)),
                    "bytes": path.stat().st_size,
                    "sha256": sha256(path),
                }
            )
    return files


def download_object(
    session: requests.Session,
    url: str,
    objects_dir: Path,
    archive_root: Path,
) -> dict[str, Any]:
    """Stream a URL once and retain it under its SHA-256 digest."""
    objects_dir.mkdir(parents=True, exist_ok=True)
    temporary = objects_dir / "download.part"
    digest = hashlib.sha256()
    total = 0
    response = request(session, "GET", url, stream=True, timeout=(30, 900))
    try:
        with temporary.open("wb") as handle:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    handle.write(chunk)
                    digest.update(chunk)
                    total += len(chunk)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
    hexdigest = digest.hexdigest()
    final = objects_dir / hexdigest
    if final.exists():
        temporary.unlink(missing_ok=True)
    else:
        temporary.replace(final)
    return {
        "object": str(final.relative_to(archive_root)),
        "bytes": total,
        "sha256": hexdigest,
        "downloaded_at": utc_now(),
    }


def fetch_leaderboard_page(session: requests.Session, root: Path) -> tuple[dict[str, Any], list[str]]:
    snapshot = json.loads(SNAPSHOT_FILE.read_text(encoding="utf-8"))
    response = request(session, "GET", CODE_URL, timeout=(30, 180))
    html = response.text
    (root / "competition-code-page.html").write_text(html, encoding="utf-8")
    (root / "competition-code-page.txt").write_text(
        BeautifulSoup(html, "html.parser").get_text("\n", strip=True), encoding="utf-8"
    )

    dynamic_refs: list[str] = []
    try:
        listing = get_json(
            session,
            f"{API_BASE}/kernels/list",
            params={
                "competition": COMPETITION_SLUG,
                "sortBy": "scoreDescending",
                "page": 1,
                "pageSize": 20,
            },
            timeout=(30, 120),
        )
        if isinstance(listing, list):
            dynamic_refs = [str(item["ref"]) for item in listing if item.get("ref")]
    except Exception as exc:
        print(f"NOTE: dynamic notebook listing unavailable ({exc}); using saved leaderboard snapshot", flush=True)

    if len(dynamic_refs) >= 10:
        by_ref = {item["ref"]: item for item in snapshot["notebooks"]}
        records = []
        for rank, ref in enumerate(dynamic_refs[:10], start=1):
            record = dict(by_ref.get(ref, {"ref": ref, "title": ref, "score": None}))
            record["rank"] = rank
            records.append(record)
    else:
        records = snapshot["notebooks"]
    write_json(root / "leaderboard-snapshot.json", {"snapshot": snapshot, "dynamic_refs": dynamic_refs})
    return snapshot, records


def normalize_metadata(raw: dict[str, Any]) -> dict[str, Any]:
    def pick(*names: str, default: Any = None) -> Any:
        for name in names:
            if name in raw and raw[name] is not None:
                return raw[name]
        return default

    return {
        "id": pick("id"),
        "ref": pick("ref"),
        "title": pick("title"),
        "author": pick("author"),
        "slug": pick("slug"),
        "last_run_time": pick("lastRunTime", "last_run_time"),
        "language": pick("language", "languageNullable", default="python"),
        "kernel_type": pick("kernelType", "kernel_type", default="notebook"),
        "is_private": pick("isPrivate", "is_private", default=False),
        "enable_gpu": pick("enableGpu", "enable_gpu", default=False),
        "enable_tpu": pick("enableTpu", "enable_tpu", default=False),
        "enable_internet": pick("enableInternet", "enable_internet", default=False),
        "current_version_number": pick("currentVersionNumber", "current_version_number"),
        "dataset_data_sources": pick("datasetDataSources", "dataset_data_sources", default=[]) or [],
        "kernel_data_sources": pick("kernelDataSources", "kernel_data_sources", default=[]) or [],
        "competition_data_sources": pick("competitionDataSources", "competition_data_sources", default=[]) or [],
        "model_data_sources": pick("modelDataSources", "model_data_sources", default=[]) or [],
        "docker_image": pick("dockerImage", "docker_image"),
        "machine_shape": pick("machineShape", "machine_shape"),
        "total_votes": pick("totalVotes", "total_votes", default=0),
    }


def pull_notebook(session: requests.Session, ref: str) -> dict[str, Any]:
    owner, slug = ref.split("/", 1)
    return get_json(
        session,
        f"{API_BASE}/kernels/pull",
        params={"userName": owner, "kernelSlug": slug},
        timeout=(30, 180),
    )


def get_outputs(session: requests.Session, ref: str) -> dict[str, Any]:
    owner, slug = ref.split("/", 1)
    return get_json(
        session,
        f"{API_BASE}/kernels/output",
        params={"userName": owner, "kernelSlug": slug},
        timeout=(30, 300),
    )


def output_items(response: dict[str, Any]) -> list[tuple[str, str]]:
    items: list[tuple[str, str]] = []
    for item in response.get("files") or []:
        name = item.get("fileName") or item.get("fileNameNullable")
        url = item.get("url") or item.get("urlNullable")
        if name and url:
            items.append((str(name), str(url)))
    return items


def source_filename(metadata: dict[str, Any], blob: dict[str, Any]) -> str:
    language = str(metadata.get("language") or blob.get("language") or "python").lower()
    kernel_type = str(metadata.get("kernel_type") or blob.get("kernelType") or "notebook").lower()
    slug = str(blob.get("slug") or metadata.get("slug") or "notebook")
    if kernel_type == "notebook":
        return f"{slug}.ipynb" if language == "python" else f"{slug}.{language}nb"
    extensions = {"python": ".py", "r": ".R", "rmarkdown": ".Rmd", "sqlite": ".sql", "julia": ".jl"}
    return slug + extensions.get(language, ".txt")


def download_output_set(
    session: requests.Session,
    ref: str,
    output_response: dict[str, Any],
    direct_dir: Path,
    objects_dir: Path,
    archive_root: Path,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    direct_dir.mkdir(parents=True, exist_ok=True)
    files: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    for name, url in output_items(output_response):
        try:
            record = download_object(session, url, objects_dir, archive_root)
            record["file_name"] = name
            files.append(record)
        except Exception as exc:
            errors.append({"file_name": name, "error": f"{type(exc).__name__}: {exc}"})

    log = output_response.get("log") or output_response.get("logNullable")
    if log:
        slug = ref.split("/", 1)[1]
        log_path = direct_dir / f"{slug}.log"
        log_path.write_text(str(log), encoding="utf-8")
        files.append(
            {
                "file_name": str(log_path.relative_to(archive_root)),
                "object": str(log_path.relative_to(archive_root)),
                "bytes": log_path.stat().st_size,
                "sha256": sha256(log_path),
                "kind": "log",
            }
        )
    return files, errors


def cached_manifest(path: Path) -> dict[str, Any] | None:
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return None
    return None


def download_linked_inputs(
    session: requests.Session,
    metadata: dict[str, Any],
    inputs_root: Path,
    objects_dir: Path,
    archive_root: Path,
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for kind, refs in (
        ("notebook", metadata.get("kernel_data_sources") or []),
        ("dataset", metadata.get("dataset_data_sources") or []),
    ):
        for source_ref in refs:
            source_ref = str(source_ref).removeprefix("code/").removeprefix("datasets/")
            target = inputs_root / f"{kind}s" / source_ref.replace("/", "__")
            manifest_path = target / "manifest.json"
            cached = cached_manifest(manifest_path)
            if cached is not None:
                results.append(cached)
                continue

            entry: dict[str, Any] = {"kind": kind, "ref": source_ref, "target": str(target.relative_to(archive_root))}
            try:
                if kind == "notebook":
                    output_response = get_outputs(session, source_ref)
                    files, errors = download_output_set(
                        session, source_ref, output_response, target, objects_dir, archive_root
                    )
                    entry.update({"status": "downloaded", "files": files, "errors": errors})
                else:
                    owner, slug = source_ref.split("/", 1)
                    response = request(
                        session,
                        "GET",
                        f"{API_BASE}/datasets/download/{owner}/{slug}",
                        stream=True,
                        timeout=(30, 900),
                    )
                    archive = target.with_suffix(target.suffix + ".zip")
                    archive.parent.mkdir(parents=True, exist_ok=True)
                    with archive.open("wb") as handle:
                        for chunk in response.iter_content(chunk_size=1024 * 1024):
                            if chunk:
                                handle.write(chunk)
                    extracted = target / "files"
                    files = extract_archive(archive, extracted)
                    entry.update(
                        {
                            "status": "downloaded",
                            "archive": str(archive.relative_to(archive_root)),
                            "archive_sha256": sha256(archive),
                            "files": files,
                        }
                    )
            except Exception as exc:
                entry.update({"status": "unavailable", "error": f"{type(exc).__name__}: {exc}"})
            write_json(manifest_path, entry)
            results.append(entry)
    return results


def download_notebook(
    session: requests.Session,
    record: dict[str, Any],
    root: Path,
    inputs_root: Path,
    objects_dir: Path,
) -> dict[str, Any]:
    rank = int(record["rank"])
    ref = str(record["ref"])
    slug = ref.split("/", 1)[1]
    notebook_dir = root / f"{rank:02d}-{slug}"
    source_dir = notebook_dir / "source"
    source_dir.mkdir(parents=True, exist_ok=True)

    raw = pull_notebook(session, ref)
    metadata = normalize_metadata(raw.get("metadata") or {})
    blob = raw.get("blob") or {}
    source = blob.get("source") or blob.get("sourceNullable") or ""
    filename = source_filename(metadata, blob)
    source_path = source_dir / filename
    source_path.write_text(str(source), encoding="utf-8")
    write_json(source_dir / "kernel-metadata.json", metadata)
    write_json(notebook_dir / "notebook-api.json", raw)

    source_files: dict[str, Any]
    try:
        owner = ref.split("/", 1)[0]
        source_files = get_json(
            session,
            f"{API_BASE}/kernels/files",
            params={"userName": owner, "kernelSlug": slug, "pageSize": 200},
            timeout=(30, 120),
        )
    except Exception as exc:
        source_files = {"status": "unavailable", "error": f"{type(exc).__name__}: {exc}"}
    write_json(notebook_dir / "source-files.json", source_files)

    output_response = get_outputs(session, ref)
    write_json(notebook_dir / "output-api.json", output_response)
    output_files, output_errors = download_output_set(
        session, ref, output_response, notebook_dir / "output", objects_dir, root
    )
    linked_inputs = download_linked_inputs(session, metadata, inputs_root, objects_dir, root)

    result = {
        "rank": rank,
        "ref": ref,
        "title": metadata.get("title") or record.get("title"),
        "author": metadata.get("author"),
        "public_score": record.get("score"),
        "version": metadata.get("current_version_number"),
        "last_run_time": metadata.get("last_run_time"),
        "source_file": str(source_path.relative_to(root)),
        "source_sha256": sha256(source_path),
        "source_bytes": source_path.stat().st_size,
        "output_files": output_files,
        "output_errors": output_errors,
        "linked_inputs": linked_inputs,
        "downloaded_at": utc_now(),
    }
    write_json(notebook_dir / "manifest.json", result)
    return result


def summarize(records: list[dict[str, Any]], snapshot: dict[str, Any]) -> str:
    lines = [
        "# Kaggle top-10 source archive",
        "",
        f"Competition: `{COMPETITION_SLUG}` (ID `{COMPETITION_ID}`)",
        f"Leaderboard snapshot: `{snapshot.get('snapshot_at')}`",
        f"Archive generated: `{utc_now()}`",
        "",
        "Large files are content-addressed under `objects/`; identical outputs from",
        "forked notebooks are stored once. Per-notebook manifests retain every original",
        "filename, byte count, SHA-256, and any access error.",
        "",
        "| Rank | Notebook | Public score | Source bytes | Output files | Output errors | Inputs unavailable |",
        "|---:|---|---:|---:|---:|---:|---:|",
    ]
    for record in records:
        if record.get("status") == "error":
            lines.append(
                f"| {record['rank']} | [{record['ref']}](https://www.kaggle.com/code/{record['ref']}) "
                f"| {record.get('public_score', 'n/a')} | ERROR | - | - | - |"
            )
            continue
        input_errors = sum(1 for item in record["linked_inputs"] if item["status"] != "downloaded")
        lines.append(
            f"| {record['rank']} | [{record['ref']}](https://www.kaggle.com/code/{record['ref']}) "
            f"| {record.get('public_score', 'n/a')} | {record['source_bytes']} "
            f"| {len(record['output_files'])} | {len(record['output_errors'])} | {input_errors} |"
        )
    lines.extend(["", "## Errors", ""])
    any_errors = False
    for record in records:
        if record.get("status") == "error":
            any_errors = True
            lines.append(f"- `{record['ref']}`: {record['error']}")
        for error in record.get("output_errors", []):
            any_errors = True
            lines.append(f"- `{record['ref']}` output `{error['file_name']}`: {error['error']}")
        for item in record.get("linked_inputs", []):
            if item["status"] != "downloaded":
                any_errors = True
                lines.append(f"- `{record['ref']}` input `{item['ref']}`: {item.get('error', item['status'])}")
    if not any_errors:
        lines.append("None.")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("artifacts/kaggle_top10"))
    args = parser.parse_args()

    root = args.output.resolve()
    root.mkdir(parents=True, exist_ok=True)
    inputs_root = root / "inputs"
    objects_dir = root / "objects"
    inputs_root.mkdir(parents=True, exist_ok=True)
    objects_dir.mkdir(parents=True, exist_ok=True)

    with requests.Session() as session:
        session.headers.update(REQUEST_HEADERS)
        snapshot, discovered = fetch_leaderboard_page(session, root)
        if len(discovered) < 10:
            raise RuntimeError(f"Expected 10 notebooks, found {len(discovered)}")

        records: list[dict[str, Any]] = []
        for record in discovered:
            rank = int(record["rank"])
            print(f"[{rank:02d}/10] Downloading {record['ref']}", flush=True)
            try:
                records.append(download_notebook(session, record, root, inputs_root, objects_dir))
            except Exception as exc:
                print(f"ERROR downloading {record['ref']}: {type(exc).__name__}: {exc}", file=sys.stderr)
                records.append(
                    {
                        "rank": rank,
                        "ref": record["ref"],
                        "title": record.get("title"),
                        "public_score": record.get("score"),
                        "status": "error",
                        "error": f"{type(exc).__name__}: {exc}",
                        "output_files": [],
                        "output_errors": [],
                        "linked_inputs": [],
                    }
                )
            time.sleep(1)

    archive = {
        "competition": COMPETITION_SLUG,
        "competition_id": COMPETITION_ID,
        "source_url": CODE_URL,
        "snapshot_at": snapshot.get("snapshot_at"),
        "generated_at": utc_now(),
        "notebooks": records,
    }
    write_json(root / "snapshot.json", archive)
    (root / "SUMMARY.md").write_text(summarize(records, snapshot), encoding="utf-8")
    failures = [record for record in records if record.get("status") == "error"]
    print(f"Archived {len(records) - len(failures)}/10 notebooks; {len(failures)} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
