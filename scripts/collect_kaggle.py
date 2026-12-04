#!/usr/bin/env python3
"""Collect Kaggle materials for the Google Quantum AI Verifiable Quantum Circuit
Compilation competition (id 161954).

Runs inside GitHub Actions (unrestricted egress) but is also runnable anywhere.

Two collection strategies are attempted for every artifact:

  1. Anonymous HTTP (no credentials): kernel pages, the competition code tab,
     dataset pages and the competition metric notebook. Kaggle serves public
     notebook pages (and, for some endpoints, notebook downloads) to anonymous
     visitors; everything fetched is saved under ``kaggle_raw/``.
  2. Kaggle API credentials (``KAGGLE_USERNAME`` / ``KAGGLE_KEY`` environment
     variables, normally fed from GitHub Actions secrets): ``kaggle kernels
     pull``/``output``, ``kaggle datasets download`` and ``kaggle competitions
     download`` for the full material (verifiers, sample submission, kickmix).

Extracted notebook sources are normalised to ``.ipynb`` files under
``kaggle_data/extracted/`` so they can be committed to the repository and read
by downstream analysis. A machine-readable manifest (``manifest.json``) records
what was fetched, from where, with which strategy, and the HTTP status.

Exit code is 0 as long as *something* was collected; partial failures are
reported in the manifest and on stdout rather than aborting the run.
"""

from __future__ import annotations

import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time
from typing import Any

import requests

COMPETITION = "google-verifiable-quantum-circuit-compilation"
COMPETITION_ID = 161954
CODE_TAB_URL = (
    f"https://www.kaggle.com/competitions/{COMPETITION}/code"
    f"?competitionId={COMPETITION_ID}&sortBy=scoreDescending"
    f"&excludeNonAccessedDatasources=true"
)
METRIC_KERNEL = ("metric", "google-quantum-ai-metric")
STARTER_KIT = ("sohier", "verifiable-circuit-compilation-starter-kit")

RAW = pathlib.Path("kaggle_raw")
EXTRACTED = pathlib.Path("kaggle_data/extracted")
MANIFEST: dict[str, Any] = {"fetched": [], "note": []}

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

KAGGLE_USER = os.environ.get("KAGGLE_USERNAME", "").strip()
KAGGLE_KEY = os.environ.get("KAGGLE_KEY", "").strip()
HAVE_CREDS = bool(KAGGLE_USER and KAGGLE_KEY)

# Fallback ordering of the top-10 public notebooks by score, scraped from the
# code tab on 2026-12-04 (sortBy=scoreDescending). Used only if the live page
# cannot be parsed; the live parse always wins when it yields >= 1 kernels.
TOP10_FALLBACK = [
    ("kozykappa", "vqcc-33-62344-where-the-frontier-is-tight", 33.62344),
    ("dennis6886", "quantum-circuits-21-37712-fused-dqi-reproduction", 33.62344),
    ("areebbb", "qai-trim-the-loader-tune-the-circuit-33-62344", 33.62344),
    ("alexchilton", "33-62-lb-which-circuits-survive-private-salt", 33.62344),
    ("ozertuu", "google-quantum-ai-vqcc-33-62344-sota-apex", 33.62344),
    ("mizeroluckygall", "quantum-circuits-33-62344-one-norm-kink-refit", 33.62344),
    ("jinusun", "vqcc-lb-33-62344-slack-step-kink-audit", 33.62344),
    ("goodpjw2008", "qcc-past-the-one-norm-kink-lb-33-62344", 33.62344),
    ("prvsiyan", "verifier-guided-quantum-circuit-optimization", 33.62343),
    ("ghazarosbarseghyan91", "vqcc-eda-errors-ablation-explainability-etc", 33.62343),
]


def log(msg: str) -> None:
    print(f"[collect] {msg}", flush=True)


def session(auth: bool = False) -> requests.Session:
    s = requests.Session()
    s.headers.update(HEADERS)
    if auth and HAVE_CREDS:
        s.auth = (KAGGLE_USER, KAGGLE_KEY)
    return s


def record(url: str, status: Any, path: str | None, note: str = "") -> None:
    MANIFEST["fetched"].append(
        {"url": url, "status": str(status), "path": path, "note": note, "ts": int(time.time())}
    )


def http_get(
    s: requests.Session,
    url: str,
    out: pathlib.Path | None = None,
    note: str = "",
    timeout: int = 90,
) -> requests.Response | None:
    """GET url; save body to out when given; never raise."""
    try:
        r = s.get(url, timeout=timeout, allow_redirects=True)
    except Exception as err:  # noqa: BLE001
        log(f"GET {url} -> EXC {err!r}")
        record(url, f"EXC {err!r}", None, note)
        return None
    log(f"GET {url} -> {r.status_code} ({len(r.content)} bytes)")
    if out is not None and r.ok and r.content:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(r.content)
    record(url, r.status_code, str(out) if out is not None else None, note)
    return r


# --------------------------------------------------------------------------
# Kernel page -> notebook JSON extraction
# --------------------------------------------------------------------------

_SCRIPT_JSON_RE = re.compile(
    r"<script[^>]*type=\"application/json\"[^>]*>(.*?)</script>", re.S
)


def _candidate_json_blobs(html: str):
    """Yield python objects parsed from every <script type=application/json>."""
    for m in _SCRIPT_JSON_RE.finditer(html):
        text = m.group(1).strip()
        if not text or len(text) < 50:
            continue
        try:
            yield json.loads(text)
        except Exception:  # noqa: BLE001
            continue


def _find_notebook(obj: Any) -> dict | None:
    """Recursively look for a dict that looks like a Kaggle notebook payload."""
    if isinstance(obj, dict):
        keys = set(obj)
        if {"cells", "language"} & keys and ("slug" in keys or "id" in keys or "title" in keys):
            return obj
        for v in obj.values():
            hit = _find_notebook(v)
            if hit is not None:
                return hit
    elif isinstance(obj, list):
        for v in obj:
            hit = _find_notebook(v)
            if hit is not None:
                return hit
    return None


def notebook_from_kernel_page(html: str) -> dict | None:
    """Extract the notebook JSON embedded in a kernel page's initial state."""
    for blob in _candidate_json_blobs(html):
        nb = _find_notebook(blob)
        if nb is not None and "cells" in nb:
            return nb
    # Fallback: some pages embed state as `Kaggle.State = {...};` JS.
    m = re.search(r"Kaggle\.State\s*=\s*(\{.*?\})\s*;?\s*</script>", html, re.S)
    if m:
        try:
            nb = _find_notebook(json.loads(m.group(1)))
            if nb is not None and "cells" in nb:
                return nb
        except Exception:  # noqa: BLE001
            pass
    return None


def save_notebook(nb: dict, user: str, slug: str) -> pathlib.Path:
    EXTRACTED.mkdir(parents=True, exist_ok=True)
    path = EXTRACTED / f"{user}__{slug}.ipynb"
    nb = dict(nb)
    nb.setdefault("metadata", {})
    nb.setdefault("nbformat", 4)
    nb.setdefault("nbformat_minor", 5)
    path.write_text(json.dumps(nb, indent=1)[: 40_000_000])
    log(f"saved notebook {path} ({path.stat().st_size} bytes)")
    return path


def fetch_kernel(s: requests.Session, user: str, slug: str, score: float | None) -> None:
    tag = f"{user}/{slug}"
    base = RAW / "kernels" / tag
    base.mkdir(parents=True, exist_ok=True)

    # Strategy A: the notebook download endpoint (works for some public kernels).
    r = http_get(
        s,
        f"https://www.kaggle.com/code/{user}/{slug}/download",
        out=base / "download_response.bin",
        note=f"kernel download endpoint, score={score}",
    )
    if r is not None and r.ok:
        try:
            nb = json.loads(r.content)
            if isinstance(nb, dict) and "cells" in nb:
                save_notebook(nb, user, slug)
                (base / "download_response.ipynb").write_text(json.dumps(nb, indent=1))
                return
        except Exception:  # noqa: BLE001
            pass

    # Strategy B: the rendered kernel page; notebook JSON is embedded in it.
    r = http_get(
        s, f"https://www.kaggle.com/code/{user}/{slug}", out=base / "page.html", note="kernel page"
    )
    if r is not None and r.ok:
        html = r.text
        nb = notebook_from_kernel_page(html)
        if nb is not None:
            save_notebook(nb, user, slug)
        else:
            log(f"  !! could not find embedded notebook JSON in page for {tag}; raw HTML kept")
            MANIFEST["note"].append(f"{tag}: page fetched, notebook JSON not located; see page.html")

    # Strategy C (credentialed): kaggle CLI pull + best-score version output.
    if HAVE_CREDS:
        run_cli(
            ["kaggle", "kernels", "pull", "-p", str(base / "cli_pull"), "--kernel", f"{user}/{slug}"]
            if False
            else ["kaggle", "kernels", "pull", f"{user}/{slug}", "-p", str(base / "cli_pull")],
            f"kernels pull {tag}",
        )


# --------------------------------------------------------------------------
# Code tab enumeration
# --------------------------------------------------------------------------

_KERNEL_LINK_RE = re.compile(r"/code/([A-Za-z0-9_\-\.]+)/([A-Za-z0-9_\-\.%]+)")


def parse_code_tab(html: str) -> list[tuple[str, str, float | None]]:
    """Parse (user, slug, score) tuples out of the competition code tab HTML."""
    kernels: list[tuple[str, str, float | None]] = []
    seen: set[tuple[str, str]] = set()

    # Preferred: structured entries in embedded JSON.
    for blob in _candidate_json_blobs(html):
        for entry in _walk_kernel_entries(blob):
            user, slug = entry.get("user"), entry.get("slug")
            if not user or not slug:
                continue
            key = (user, slug)
            if key in seen:
                continue
            seen.add(key)
            score = entry.get("score") or entry.get("publicScore")
            try:
                score = float(score) if score is not None else None
            except (TypeError, ValueError):
                score = None
            kernels.append((user, slug, score))

    # Fallback: raw links (order of first appearance on the page).
    if not kernels:
        for user, slug in _KERNEL_LINK_RE.findall(html):
            if user in {"metric", "competitions", "datasets", "models"} or slug in {"download"}:
                continue
            key = (user, slug)
            if key in seen:
                continue
            seen.add(key)
            kernels.append((user, slug, None))
    return kernels


def _walk_kernel_entries(obj: Any):
    if isinstance(obj, dict):
        if {"slug"} <= set(obj) and ("kernelAuthorName" in obj or "author" in obj or "title" in obj):
            yield obj
        # Normalize common shapes: {"kernel": {...}, "kernelOwnerName"/"authorName"...}
        for v in obj.values():
            yield from _walk_kernel_entries(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _walk_kernel_entries(v)


def normalize_entry(entry: dict) -> dict:
    user = entry.get("user") or entry.get("kernelAuthorName") or entry.get("authorName")
    slug = entry.get("slug")
    if isinstance(user, dict):
        user = user.get("userName") or user.get("handle") or user.get("name")
    return {"user": user, "slug": slug, "title": entry.get("title"), "score": entry.get("score")}


# --------------------------------------------------------------------------
# Datasets
# --------------------------------------------------------------------------

_DATASET_LINK_RE = re.compile(r"/datasets/([A-Za-z0-9_\-\.]+)/([A-Za-z0-9_\-\.]+)")


def fetch_datasets_from_pages(user: str, slug: str) -> list[tuple[str, str]]:
    """Find dataset refs attached to a kernel page (its inputs)."""
    page = RAW / "kernels" / user / slug / "page.html"
    if not page.exists():
        return []
    html = page.read_text(errors="replace")
    refs, seen = [], set()
    for owner, dslug in _DATASET_LINK_RE.findall(html):
        if (owner, dslug) in seen:
            continue
        seen.add((owner, dslug))
        refs.append((owner, dslug))
    return refs


def fetch_dataset_page(s: requests.Session, owner: str, slug: str) -> None:
    base = RAW / "datasets" / f"{owner}__{slug}"
    base.mkdir(parents=True, exist_ok=True)
    http_get(
        s,
        f"https://www.kaggle.com/datasets/{owner}/{slug}",
        out=base / "page.html",
        note="dataset page",
    )
    # Anonymous download attempt (documented behaviour: usually 401/403).
    http_get(
        s,
        f"https://www.kaggle.com/api/v1/datasets/download/{owner}/{slug}",
        out=base / "anon_download.zip",
        note="anonymous dataset download attempt",
    )
    if HAVE_CREDS:
        run_cli(["kaggle", "datasets", "download", "-d", f"{owner}/{slug}", "-p", str(base)],
                f"datasets download {owner}/{slug}")


# --------------------------------------------------------------------------
# Kaggle CLI (credentialed)
# --------------------------------------------------------------------------


def run_cli(cmd: list[str], note: str, timeout: int = 1800) -> int:
    if not HAVE_CREDS:
        log(f"skip (no creds): {note}")
        return 127
    env = dict(os.environ, KAGGLE_USERNAME=KAGGLE_USER, KAGGLE_KEY=KAGGLE_KEY)
    log(f"run: {' '.join(cmd)}  ({note})")
    try:
        p = subprocess.run(cmd, env=env, timeout=timeout, capture_output=True, text=True)
        log(f"  -> exit {p.returncode}")
        if p.stdout.strip():
            log("  stdout: " + p.stdout.strip()[:2000])
        if p.stderr.strip():
            log("  stderr: " + p.stderr.strip()[:2000])
        record("cli:" + " ".join(cmd), p.returncode, None, note)
        return p.returncode
    except Exception as err:  # noqa: BLE001
        log(f"  !! {err!r}")
        record("cli:" + " ".join(cmd), f"EXC {err!r}", None, note)
        return 1


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------


def main() -> int:
    RAW.mkdir(parents=True, exist_ok=True)
    EXTRACTED.mkdir(parents=True, exist_ok=True)
    log(f"credentials present: {HAVE_CREDS}")
    s_anon = session(auth=False)
    s_auth = session(auth=True)

    # 1. Competition code tab (top-N by score).
    r = http_get(s_anon, CODE_TAB_URL, out=RAW / "code_tab.html", note="code tab, score desc")
    kernels: list[tuple[str, str, float | None]] = []
    if r is not None and r.ok:
        kernels = parse_code_tab(r.text)
        log(f"parsed {len(kernels)} kernels from code tab")
    if len(kernels) < 10:
        log("falling back to hard-coded top-10 list scraped 2026-12-04")
        have = {(u, sl) for u, sl, _ in kernels}
        kernels += [(u, sl, sc) for u, sl, sc in TOP10_FALLBACK if (u, sl) not in have]
    top10 = kernels[:10]
    (RAW / "top_kernels.json").write_text(
        json.dumps([{"user": u, "slug": sl, "score": sc} for u, sl, sc in top10], indent=2)
    )

    # 2. Top-10 kernels: page, embedded notebook, download endpoint, CLI pull.
    for u, sl, sc in top10:
        fetch_kernel(s_anon, u, sl, sc)
        fetch_kernel(s_auth, u, sl, sc) if HAVE_CREDS else None

    # 3. Competition metric notebook (the authoritative scorer).
    fetch_kernel(s_anon, *METRIC_KERNEL, None)

    # 4. Datasets referenced by the top kernels + the official starter kit.
    ds_refs: list[tuple[str, str]] = []
    for u, sl, _ in top10:
        for ref in fetch_datasets_from_pages(u, sl):
            if ref not in ds_refs:
                ds_refs.append(ref)
    if STARTER_KIT not in ds_refs:
        ds_refs.append(STARTER_KIT)
    log(f"dataset refs to fetch: {ds_refs}")
    for owner, dslug in ds_refs[:25]:
        fetch_dataset_page(s_anon, owner, dslug)
        if HAVE_CREDS:
            fetch_dataset_page(s_auth, owner, dslug)

    # 5. Credentialed: full competition data (verifiers + sample submission + kickmix).
    if HAVE_CREDS:
        run_cli(
            ["kaggle", "competitions", "download", "-c", COMPETITION, "-p", str(RAW / "competition_data")],
            "competition data download",
            timeout=3600,
        )
        # Best-version outputs for the top kernels (submission.zip artifacts etc.).
        for u, sl, _ in top10:
            run_cli(
                ["kaggle", "kernels", "output", f"{u}/{sl}", "-p", str(RAW / "kernel_outputs" / f"{u}__{sl}")],
                f"kernels output {u}/{sl}",
            )

    (RAW / "manifest.json").write_text(json.dumps(MANIFEST, indent=2))
    n_files = sum(1 for _ in RAW.rglob("*") if _.is_file())
    log(f"done: {n_files} files under {RAW}/, notebooks extracted to {EXTRACTED}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())