#!/usr/bin/env python3
"""Download the ten highest-scoring public VQCC Kaggle notebooks.

The official Kaggle SDK supports unauthenticated access to public notebooks.  This
script snapshots the leaderboard, pulls each notebook's source and metadata,
then downloads every exposed output file and execution log.  Linked public
notebook/dataset inputs are downloaded as well when Kaggle permits access.

Large downloaded files are intentionally ignored by Git and published as a
GitHub Actions artifact.  Compact manifests and reports are committed back to
the task branch by the workflow.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup
from kagglesdk.kaggle_client import KaggleClient
from kagglesdk.kernels.types.kernels_api_service import (
    ApiGetKernelRequest,
    ApiListKernelFilesRequest,
    ApiListKernelSessionOutputRequest,
    ApiListKernelsRequest,
    KernelsListSortType,
)

COMPETITION_SLUG = "google-verifiable-quantum-circuit-compilation"
COMPETITION_ID = "161954"
CODE_URL = (
    "https://www.kaggle.com/competitions/"
    f"{COMPETITION_SLUG}/code?competitionId={COMPETITION_ID}"
    "&sortBy=scoreDescending&excludeNonAccessedDatasources=true"
)
REQUEST_HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; VQCC-research-archiver/1.0)",
    "Accept": "text/html,application/xhtml+xml,application/json",
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def jsonable(value: Any) -> Any:
    if hasattr(value, "to_dict"):
        return jsonable(value.to_dict())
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


def safe_output_path(root: Path, remote_name: str) -> Path:
    """Resolve a Kaggle output name without allowing traversal outside root."""
    parsed = urlparse(remote_name)
    candidate_name = Path(parsed.path).name if parsed.scheme else remote_name
    target = (root / candidate_name).resolve()
    if target.parent != root.resolve():
        raise ValueError(f"Unsafe output filename: {remote_name!r}")
    return target


def download_url(url: str, destination: Path) -> dict[str, Any]:
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(destination.suffix + ".part")
    response = requests.get(url, stream=True, timeout=(30, 600), headers=REQUEST_HEADERS)
    response.raise_for_status()
    total = 0
    with temporary.open("wb") as handle:
        for chunk in response.iter_content(chunk_size=1024 * 1024):
            if chunk:
                handle.write(chunk)
                total += len(chunk)
    temporary.replace(destination)
    return {
        "url": url,
        "bytes": total,
        "sha256": sha256(destination),
        "downloaded_at": utc_now(),
    }


def fetch_leaderboard_html() -> tuple[str, dict[str, float], list[str]]:
    response = requests.get(CODE_URL, headers=REQUEST_HEADERS, timeout=(30, 180))
    response.raise_for_status()
    html = response.text
    text = BeautifulSoup(html, "html.parser").get_text("\n", strip=True)

    scores: dict[str, float] = {}
    ordered_refs: list[str] = []
    seen: set[str] = set()
    # Kaggle renders card links in raw HTML and often stores them in embedded
    # JSON as well.  Visible text usually contains only the score labels.
    ref_pattern = re.compile(
        r"(?:https://www\.kaggle\.com)?/code/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)"
    )
    for source in (html, text):
        for owner, slug in ref_pattern.findall(source):
            ref = f"{owner}/{slug}"
            if ref not in seen:
                seen.add(ref)
                ordered_refs.append(ref)

    # First associate each score with the closest preceding raw-HTML reference.
    for match in re.finditer(r"Score:\s*([0-9]+(?:\.[0-9]+)?)", html):
        window = html[max(0, match.start() - 4000) : match.start()]
        refs = ref_pattern.findall(window)
        if refs:
            owner, slug = refs[-1]
            scores[f"{owner}/{slug}"] = float(match.group(1))

    # If markup separates links and labels, the visible score sequence still
    # follows the same card order as the de-duplicated references.
    visible_scores = [float(value) for value in re.findall(r"Score:\s*([0-9]+(?:\.[0-9]+)?)", text)]
    for ref, score in zip(ordered_refs, visible_scores, strict=False):
        scores.setdefault(ref, score)
    return html, scores, ordered_refs


def discover_notebooks(client: KaggleClient, html_refs: list[str]) -> list[dict[str, Any]]:
    request = ApiListKernelsRequest()
    request.competition = COMPETITION_SLUG
    request.sort_by = KernelsListSortType.SCORE_DESCENDING
    request.page = 1
    request.page_size = 50
    try:
        response = client.kernels.kernels_api_client.list_kernels(request)
        records = [jsonable(item) for item in response.kernels]
    except Exception as exc:
        # Kaggle's current SDK protects ListKernels even for public notebooks.
        # The competition Code page is public and remains the authoritative
        # score-descending ranking, so retain those references as the fallback.
        print(f"WARNING: SDK notebook listing unavailable ({exc}); using public Code page", flush=True)
        records = [{"ref": ref} for ref in html_refs[:10]]

    # Prefer the exact ordering rendered by the competition Code page.  The API
    # remains the source of metadata and is also the fallback if HTML changes.
    by_ref = {record.get("ref"): record for record in records}
    ordered: list[dict[str, Any]] = []
    for ref in html_refs:
        if ref in by_ref and by_ref[ref] not in ordered:
            ordered.append(by_ref[ref])
    for record in records:
        if record not in ordered:
            ordered.append(record)
    return ordered[:10]


def source_filename(metadata: dict[str, Any]) -> str:
    language = str(metadata.get("language", "python")).lower()
    kernel_type = str(metadata.get("kernel_type", "notebook")).lower()
    slug = str(metadata.get("slug") or "notebook")
    if kernel_type == "notebook":
        return f"{slug}.ipynb" if language == "python" else f"{slug}.{language}nb"
    extensions = {"python": ".py", "r": ".R", "rmarkdown": ".Rmd", "sqlite": ".sql", "julia": ".jl"}
    return slug + extensions.get(language, ".txt")


def download_linked_sources(ref: str, metadata: dict[str, Any], destination: Path) -> list[dict[str, Any]]:
    """Download public notebook/dataset inputs, recording any access failures."""
    results: list[dict[str, Any]] = []
    datasets = list(metadata.get("dataset_data_sources") or [])
    kernels = list(metadata.get("kernel_data_sources") or [])
    for kind, refs in (("dataset", datasets), ("notebook", kernels)):
        for index, source_ref in enumerate(refs):
            source_ref = str(source_ref).removeprefix("datasets/").removeprefix("code/")
            target = destination / "inputs" / kind / f"{index:02d}-{source_ref.replace('/', '__')}"
            entry: dict[str, Any] = {"kind": kind, "ref": source_ref, "target": str(target)}
            try:
                import kagglehub

                if kind == "dataset":
                    path = kagglehub.dataset_download(source_ref, output_dir=str(target), force_download=True)
                else:
                    path = kagglehub.notebook_output_download(
                        source_ref, output_dir=str(target), force_download=True
                    )
                entry.update({"status": "downloaded", "path": path})
                files = [p for p in Path(path).rglob("*") if p.is_file()]
                entry["files"] = [
                    {"path": str(p.relative_to(path)), "bytes": p.stat().st_size, "sha256": sha256(p)}
                    for p in files
                ]
            except Exception as exc:  # Preserve partial archives and explain gaps.
                entry.update({"status": "unavailable", "error": f"{type(exc).__name__}: {exc}"})
            results.append(entry)
    return results


def download_notebook(
    client: KaggleClient,
    record: dict[str, Any],
    rank: int,
    root: Path,
    include_inputs: bool,
) -> dict[str, Any]:
    ref = str(record["ref"])
    owner, slug = ref.split("/", 1)
    notebook_dir = root / f"{rank:02d}-{slug}"
    source_dir = notebook_dir / "source"
    output_dir = notebook_dir / "output"
    source_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)

    get_request = ApiGetKernelRequest()
    get_request.user_name = owner
    get_request.kernel_slug = slug
    response = client.kernels.kernels_api_client.get_kernel(get_request)
    metadata = jsonable(response.metadata)
    blob = jsonable(response.blob)
    filename = source_filename(metadata)
    source_path = source_dir / filename
    source_path.write_text(str(blob.get("source", "")), encoding="utf-8")
    write_json(source_dir / "kernel-metadata.json", metadata)
    write_json(notebook_dir / "notebook.json", {"metadata": metadata, "blob": blob})

    files_request = ApiListKernelFilesRequest()
    files_request.user_name = owner
    files_request.kernel_slug = slug
    files_request.page_size = 200
    files_response = client.kernels.kernels_api_client.list_kernel_files(files_request)
    write_json(
        notebook_dir / "source-files.json",
        {"files": jsonable(files_response.files), "next_page_token": files_response.next_page_token},
    )

    downloaded_outputs: list[dict[str, Any]] = []
    logs: list[str] = []
    page_token = ""
    seen_tokens: set[str] = set()
    while True:
        output_request = ApiListKernelSessionOutputRequest()
        output_request.user_name = owner
        output_request.kernel_slug = slug
        output_request.page_size = 200
        output_request.page_token = page_token
        output_response = client.kernels.kernels_api_client.list_kernel_session_output(output_request)
        if output_response.log:
            logs.append(output_response.log)
        for item in output_response.files or []:
            remote_name = str(item.file_name)
            target = safe_output_path(output_dir, remote_name)
            entry = download_url(str(item.url), target)
            entry["file_name"] = remote_name
            downloaded_outputs.append(entry)
        next_token = str(output_response.next_page_token or "")
        if not next_token:
            break
        if next_token in seen_tokens:
            raise RuntimeError(f"Repeated output page token for {ref}")
        seen_tokens.add(next_token)
        page_token = next_token

    if logs:
        (output_dir / f"{slug}.log").write_text("\n\n".join(logs), encoding="utf-8")

    inputs = download_linked_sources(ref, metadata, notebook_dir) if include_inputs else []
    result = {
        "rank": rank,
        "ref": ref,
        "title": metadata.get("title"),
        "author": metadata.get("author"),
        "version": metadata.get("current_version_number"),
        "last_run_time": metadata.get("last_run_time"),
        "source_file": str(source_path.relative_to(root)),
        "source_sha256": sha256(source_path),
        "source_bytes": source_path.stat().st_size,
        "output_files": downloaded_outputs,
        "linked_inputs": inputs,
        "downloaded_at": utc_now(),
    }
    write_json(notebook_dir / "manifest.json", result)
    return result


def summarize(root: Path, records: list[dict[str, Any]], scores: dict[str, float]) -> str:
    lines = [
        "# Kaggle top-10 source archive",
        "",
        f"Competition: `{COMPETITION_SLUG}` (ID `{COMPETITION_ID}`)",
        f"Snapshot: `{utc_now()}`",
        "",
        "The workflow downloaded notebook source, metadata, all API-exposed output files,",
        "execution logs, and linked public inputs where access was permitted.",
        "",
        "| Rank | Notebook | Public score | Source bytes | Output files | Input status |",
        "|---:|---|---:|---:|---:|---|",
    ]
    for record in records:
        input_errors = sum(1 for item in record["linked_inputs"] if item["status"] != "downloaded")
        lines.append(
            f"| {record['rank']} | [{record['ref']}](https://www.kaggle.com/code/{record['ref']}) "
            f"| {scores.get(record['ref'], 'n/a')} | {record['source_bytes']} "
            f"| {len(record['output_files'])} | {input_errors} unavailable |"
        )
    lines.extend(
        [
            "",
            "## Integrity",
            "",
            "Every downloaded file is recorded with its byte count and SHA-256 in the",
            "per-notebook `manifest.json`. The action artifact preserves the complete archive.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("artifacts/kaggle_top10"))
    parser.add_argument("--skip-inputs", action="store_true", help="Do not download linked dataset/notebook inputs")
    args = parser.parse_args()

    root = args.output.resolve()
    root.mkdir(parents=True, exist_ok=True)
    html, scores, html_refs = fetch_leaderboard_html()
    (root / "competition-code-page.html").write_text(html, encoding="utf-8")
    (root / "competition-code-page.txt").write_text(
        BeautifulSoup(html, "html.parser").get_text("\n", strip=True), encoding="utf-8"
    )

    with KaggleClient(user_agent="VQCC-research-archiver/1.0") as client:
        discovered = discover_notebooks(client, html_refs)
        if len(discovered) < 10:
            raise RuntimeError(f"Expected at least 10 competition notebooks, found {len(discovered)}")
        records = []
        for rank, record in enumerate(discovered, start=1):
            print(f"[{rank:02d}/10] Downloading {record['ref']}", flush=True)
            try:
                records.append(
                    download_notebook(
                        client,
                        record,
                        rank,
                        root,
                        include_inputs=not args.skip_inputs,
                    )
                )
            except Exception as exc:
                print(f"ERROR downloading {record['ref']}: {type(exc).__name__}: {exc}", file=sys.stderr)
                records.append(
                    {
                        "rank": rank,
                        "ref": record["ref"],
                        "title": record.get("title"),
                        "status": "error",
                        "error": f"{type(exc).__name__}: {exc}",
                        "output_files": [],
                        "linked_inputs": [],
                    }
                )
            time.sleep(1)

    snapshot = {
        "competition": COMPETITION_SLUG,
        "competition_id": COMPETITION_ID,
        "source_url": CODE_URL,
        "snapshot_at": utc_now(),
        "scores": scores,
        "notebooks": records,
    }
    write_json(root / "snapshot.json", snapshot)
    (root / "SUMMARY.md").write_text(summarize(root, records, scores), encoding="utf-8")
    failures = [record for record in records if record.get("status") == "error"]
    print(f"Archived {len(records) - len(failures)}/10 notebooks; {len(failures)} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
