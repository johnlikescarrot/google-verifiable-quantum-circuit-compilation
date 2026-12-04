#!/usr/bin/env python3
"""Collect Kaggle materials for the Google Quantum AI Verifiable Quantum Circuit
Compilation competition (id 161954). Runs inside GitHub Actions.

Collects, anonymously where possible:
  * the competition code tab (top-10 notebooks by score),
  * each top-10 kernel's page + /log + /output views,
  * the competition metric notebook page,
  * dataset pages referenced by those kernels + the official starter kit,
and, when KAGGLE_USERNAME/KAGGLE_KEY are present, the same via the Kaggle API
(kernels pull/output, datasets download, competitions download).

Outputs:
  kaggle_raw/            raw HTML (gzipped for committing), manifest, diagnostics
  kaggle_data/extracted/ best-effort notebook extractions (.ipynb, .source.txt)

Never raises: every failure is recorded in the manifest / diagnostics files so
the run can be debugged from the committed artifacts alone.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import os
import pathlib
import re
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
DIAG = RAW / "diagnostics"
EXTRACTED = pathlib.Path("kaggle_data/extracted")
MANIFEST: dict[str, Any] = {"fetched": [], "note": []}

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
}

KAGGLE_USER = os.environ.get("KAGGLE_USERNAME", "").strip()
KAGGLE_KEY = os.environ.get("KAGGLE_KEY", "").strip()
HAVE_CREDS = bool(KAGGLE_USER and KAGGLE_KEY)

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

# Substrings that betray where notebook content lives in the HTML.
_PROBE_SUBSTRINGS = [
    '"cells"', '"cell_type"', '"source"', "application/json", "Kaggle.State",
    "__INITIAL_STATE__", "window.", "notebookSource", '"kernel"', "scriptVersionId",
    '"outputs"', "cm-content", "<pre", "highlight", "ipynb",
]


def log(msg: str) -> None:
    print(f"[collect] {msg}", flush=True)


def make_session(auth: bool = False) -> requests.Session:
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
    s: requests.Session, url: str, out: pathlib.Path | None = None, note: str = "", timeout: int = 120
) -> requests.Response | None:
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
        # Keep a gzipped copy for committing (HTML compresses ~6-10x).
        gz = out.with_suffix(out.suffix + ".gz")
        gz.write_bytes(gzip.compress(r.content, compresslevel=6))
    record(url, r.status_code, str(out) if out is not None else None, note)
    return r


# --------------------------------------------------------------------------
# Diagnostics
# --------------------------------------------------------------------------


def probe_html(html: str, diag_path: pathlib.Path) -> None:
    """Record the structure of a fetched page so extraction can be fixed blind."""
    info: dict[str, Any] = {"size": len(html)}
    info["substr_counts"] = {s: html.count(s) for s in _PROBE_SUBSTRINGS}
    scripts = []
    for m in re.finditer(r"<script([^>]*)>(.*?)</script>", html, re.S):
        attrs, body = m.group(1), m.group(2)
        idm = re.search(r'id="([^"]+)"', attrs)
        tm = re.search(r'type="([^"]+)"', attrs)
        srcm = re.search(r'src="([^"]+)"', attrs)
        scripts.append(
            {
                "id": idm.group(1) if idm else None,
                "type": tm.group(1) if tm else None,
                "src": (srcm.group(1)[:120] if srcm else None),
                "len": len(body),
                "has_cells": '"cells"' in body or "cells" in body[:2000],
            }
        )
    scripts.sort(key=lambda d: -(d["len"] or 0))
    info["scripts_largest"] = scripts[:15]
    info["script_count"] = len(scripts)
    # Context windows around the first '"cells"' occurrence.
    ctx = []
    start = 0
    for _ in range(3):
        i = html.find('"cells"', start)
        if i < 0:
            break
        ctx.append(html[max(0, i - 300) : i + 500])
        start = i + 7
    info["cells_context"] = ctx
    # Any embedded JSON script bodies, parsed or not.
    json_scripts = []
    for m in re.finditer(
        r'<script[^>]*type="application/json"[^>]*>(.*?)</script>', html, re.S
    ):
        body = m.group(1).strip()
        entry = {"len": len(body)}
        try:
            obj = json.loads(body)
            entry["parsed"] = True
            entry["top_keys"] = list(obj)[:20] if isinstance(obj, dict) else f"list[{len(obj)}]"
        except Exception as err:  # noqa: BLE001
            entry["parsed"] = False
            entry["error"] = str(err)[:200]
            entry["head"] = body[:300]
        json_scripts.append(entry)
    info["json_scripts"] = json_scripts[:10]
    diag_path.parent.mkdir(parents=True, exist_ok=True)
    diag_path.write_text(json.dumps(info, indent=1)[:2_000_000])


# --------------------------------------------------------------------------
# Notebook extraction
# --------------------------------------------------------------------------


def _walk_for_notebook(obj: Any) -> dict | None:
    if isinstance(obj, dict):
        if "cells" in obj and isinstance(obj["cells"], list) and obj["cells"]:
            return obj
        for v in obj.values():
            hit = _walk_for_notebook(v)
            if hit is not None:
                return hit
    elif isinstance(obj, list):
        for v in obj:
            hit = _walk_for_notebook(v)
            if hit is not None:
                return hit
    return None


def _iter_json_blobs(html: str):
    for m in re.finditer(
        r'<script[^>]*type="application/json"[^>]*>(.*?)</script>', html, re.S
    ):
        text = m.group(1).strip()
        if not text:
            continue
        try:
            yield json.loads(text)
        except Exception:  # noqa: BLE001
            continue
    # Kaggle JS state assignments.
    for m in re.finditer(r"(?:window\.)?Kaggle(?:\.State)?\s*=\s*", html):
        seg = html[m.end() : m.end() + 20_000_000]
        depth = 0
        for i, ch in enumerate(seg):
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    try:
                        yield json.loads(seg[: i + 1])
                    except Exception:  # noqa: BLE001
                        pass
                    break


def extract_notebook(html: str) -> dict | None:
    for blob in _iter_json_blobs(html):
        nb = _walk_for_notebook(blob)
        if nb is not None:
            return nb
    return None


def source_dump_from_html(html: str) -> str:
    """Fallback: pull code out of server-rendered HTML (CodeMirror/pre blocks)."""
    chunks = []
    for m in re.finditer(r"<pre[^>]*>(.*?)</pre>", html, re.S):
        text = re.sub(r"<[^>]+>", "", m.group(1))
        chunks.append(text)
    if not chunks:
        # CodeMirror lines
        lines = re.findall(r'<div[^>]*class="[^"]*cm-line[^"]*"[^>]*>(.*?)</div>', html, re.S)
        chunks = [re.sub(r"<[^>]+>", "", ln) for ln in lines]
    return "\n".join(chunks)


def save_extraction(user: str, slug: str, nb: dict | None, dump: str) -> None:
    EXTRACTED.mkdir(parents=True, exist_ok=True)
    tag = f"{user}__{slug}"
    if nb is not None:
        nb = dict(nb)
        nb.setdefault("metadata", {})
        nb.setdefault("nbformat", 4)
        nb.setdefault("nbformat_minor", 5)
        p = EXTRACTED / f"{tag}.ipynb"
        p.write_text(json.dumps(nb)[:60_000_000])
        log(f"  saved {p} ({p.stat().st_size} bytes)")
        # Also write a flat source dump from the notebook itself.
        src = []
        for cell in nb.get("cells", []):
            s = cell.get("source")
            if isinstance(s, list):
                s = "".join(s)
            if cell.get("cell_type") == "code" and s:
                src.append(f"\n# ===== cell =====\n{s}")
        (EXTRACTED / f"{tag}.source.txt").write_text("".join(src))
    elif dump.strip():
        p = EXTRACTED / f"{tag}.source.txt"
        p.write_text(dump)
        log(f"  saved html-rendered dump {p} ({p.stat().st_size} bytes)")
    else:
        log(f"  !! no extraction possible for {tag}")


# --------------------------------------------------------------------------
# Kernels
# --------------------------------------------------------------------------


def fetch_kernel_views(s: requests.Session, user: str, slug: str, score: float | None) -> None:
    tag = f"{user}/{slug}"
    base = RAW / "kernels" / tag
    base.mkdir(parents=True, exist_ok=True)
    html = None

    r = http_get(s, f"https://www.kaggle.com/code/{user}/{slug}", out=base / "page.html",
                 note=f"kernel page score={score}")
    if r is not None and r.ok:
        html = r.text
        probe_html(html, DIAG / f"{tag.replace('/', '__')}.probe.json")
        nb = extract_notebook(html)
        dump = source_dump_from_html(html) if nb is None else ""
        save_extraction(user, slug, nb, dump)
        if nb is None and not dump.strip():
            MANIFEST["note"].append(f"{tag}: page fetched, no notebook extraction; see probe json")

    # Log + output views (public for many kernels).
    http_get(s, f"https://www.kaggle.com/code/{user}/{slug}/log", out=base / "log.html", note="kernel log view")
    http_get(s, f"https://www.kaggle.com/code/{user}/{slug}/output", out=base / "output.html", note="kernel output view")

    if HAVE_CREDS:
        run_cli(["kaggle", "kernels", "pull", f"{user}/{slug}", "-p", str(base / "cli_pull")],
                f"kernels pull {tag}")
        run_cli(["kaggle", "kernels", "output", f"{user}/{slug}", "-p", str(base / "cli_output")],
                f"kernels output {tag}")


# --------------------------------------------------------------------------
# Code tab
# --------------------------------------------------------------------------


def parse_code_tab(html: str) -> list[tuple[str, str, float | None]]:
    html_u = html.replace("\\/", "/")
    kernels: list[tuple[str, str, float | None]] = []
    seen: set[tuple[str, str]] = set()
    for blob in _iter_json_blobs(html_u):
        for entry in _walk_kernel_entries(blob):
            user = entry.get("user") or entry.get("kernelAuthorName") or entry.get("authorName")
            slug = entry.get("slug")
            if isinstance(user, dict):
                user = user.get("userName") or user.get("handle") or user.get("name")
            if not user or not slug or user in {"metric", "competitions"}:
                continue
            key = (str(user), str(slug))
            if key in seen:
                continue
            seen.add(key)
            score = entry.get("score", entry.get("publicScore"))
            try:
                score = float(score) if score is not None else None
            except (TypeError, ValueError):
                score = None
            kernels.append((str(user), str(slug), score))
    if not kernels:
        for user, slug in re.findall(r"/code/([A-Za-z0-9_\-\.]+)/([A-Za-z0-9_\-\.%]+)", html_u):
            if user in {"metric", "competitions", "datasets", "models"} or not slug:
                continue
            key = (user, slug)
            if key in seen:
                continue
            seen.add(key)
            kernels.append((user, slug, None))
    return kernels


def _walk_kernel_entries(obj: Any):
    if isinstance(obj, dict):
        if "slug" in obj and any(k in obj for k in ("title", "kernelAuthorName", "authorName", "author")):
            yield obj
        for v in obj.values():
            yield from _walk_kernel_entries(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _walk_kernel_entries(v)


# --------------------------------------------------------------------------
# Datasets
# --------------------------------------------------------------------------


def dataset_refs_from_pages(userslug_pairs: list[tuple[str, str]]) -> list[tuple[str, str]]:
    refs: list[tuple[str, str]] = []
    seen = set()
    for user, slug in userslug_pairs:
        page = RAW / "kernels" / user / slug / "page.html"
        if not page.exists():
            continue
        html = page.read_text(errors="replace").replace("\\/", "/")
        for owner, dslug in re.findall(r"/datasets/([A-Za-z0-9_\-\.%]+)/([A-Za-z0-9_\-\.%]+)", html):
            owner = owner.split("%")[0]
            dslug = dslug.split("%")[0]
            if (owner, dslug) in seen or owner in {"competitions"}:
                continue
            seen.add((owner, dslug))
            refs.append((owner, dslug))
    return refs


def fetch_dataset(s: requests.Session, owner: str, slug: str) -> None:
    base = RAW / "datasets" / f"{owner}__{slug}"
    base.mkdir(parents=True, exist_ok=True)
    http_get(s, f"https://www.kaggle.com/datasets/{owner}/{slug}", out=base / "page.html", note="dataset page")
    http_get(s, f"https://www.kaggle.com/api/v1/datasets/download/{owner}/{slug}",
             out=base / "anon_download.zip", note="anonymous dataset download attempt")
    if HAVE_CREDS:
        run_cli(["kaggle", "datasets", "download", "-d", f"{owner}/{slug}", "-p", str(base)],
                f"datasets download {owner}/{slug}")


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------


# --------------------------------------------------------------------------
# Credentialed frontier pull: the compiled frontier circuits live ONLY on
# Kaggle datasets/notebook outputs. This function is a no-op without creds.
# Every artifact is hashed; only sha256 + size + path go into the manifest.
# --------------------------------------------------------------------------

FRONTIER_DATASETS = [
    "aaronflouro/vqcc-33-62172-bundle",
    "konradbhopenottaken/qcc-light-mu-selector-dqi",
    "ahoirg/qcc-reproducible-circuit-assets",
    "prvsiyan/vqcc-frontier-components",
    "marculera/c40-table",
    "sohier/verifiable-circuit-compilation-starter-kit",
]
# Kaggle notebook outputs that ship full submission.zip member sets.
FRONTIER_KERNEL_OUTPUTS = [
    "alexchilton/33-62-lb-which-circuits-survive-private-salt",
    "kozykappa/vqcc-33-62344-where-the-frontier-is-tight",
    "goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62344",
]

# sha256 of the members of the 35.26648-class submission (public-floor pins +
# priyanshuanubis notebook cell): used to flag when a zip contains them.
FRONTIER_MEMBER_SHA256 = {
    "invsqrt.kmb": "19ac00a3612d1d20489b842bd9b4796d2a7f8e174d67fe924612db7b58aca7e1",
    "dqi.kmb": "3fb3bafb43fe78f55c2d3f8b8ca996dd20738f177992cef3fca227b481ffcc0f",
    "dfthcsos/submission.npz": "9868aa694cf6d3145ddeb2a1976e61725595bfbf69957fc1a2d5d1aed2020f2c",
    "dfthcsos/angle_k_0.kmb": "f5edd89038c4a6a7871c1fe86ff33242e147ad1b2a840758e503f27c6c7de7ea",
}


def sha256_file(p: pathlib.Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def harvest_tree(root: pathlib.Path) -> dict[str, dict[str, Any]]:
    """Walk a downloaded tree; record size/sha256 per file; flag frontier pins."""
    out: dict[str, Any] = {}
    if not root.exists():
        return out
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix()
        try:
            size = p.stat().st_size
            sha = sha256_file(p)
        except Exception as err:  # noqa: BLE001
            out[rel] = {"error": repr(err)}
            continue
        out[rel] = {"size": size, "sha256": sha}
        for name, want in FRONTIER_MEMBER_SHA256.items():
            if sha == want:
                out[rel]["frontier_pin"] = name
        # unpack submission zips one level so pins are visible from the manifest
        if rel.endswith((".zip", ".bin")) and size > 1_000_000:
            stage = root.parent / ("unpacked_" + re.sub(r"[^A-Za-z0-9_.-]", "_", rel))
            try:
                import zipfile as _zf

                if _zf.is_zipfile(p):
                    stage.mkdir(exist_ok=True)
                    with _zf.ZipFile(p) as z:
                        z.extractall(stage)
                    out.update({f"UNPACKED/{rel}/{k}": v
                                for k, v in harvest_tree(stage).items()})
                    log(f"  unpacked {p} -> {stage}")
            except Exception as err:  # noqa: BLE001
                log(f"  !! unpack {p}: {err!r}")
    return out


def run_kaggle_cli(args: list[str], timeout: int) -> subprocess.CompletedProcess | None:
    env = dict(os.environ, KAGGLE_USERNAME=KAGGLE_USER, KAGGLE_KEY=KAGGLE_KEY)
    try:
        p = subprocess.run(["kaggle", *args], env=env, timeout=timeout,
                           capture_output=True, text=True)
        if p.stdout.strip():
            log("  stdout: " + p.stdout.strip()[:800])
        if p.stderr.strip():
            log("  stderr: " + p.stderr.strip()[:800])
        record("cli:kaggle " + " ".join(args), p.returncode, None, "frontier pull")
        return p
    except Exception as err:  # noqa: BLE001
        log(f"  !! {err!r}")
        record("cli:kaggle " + " ".join(args), f"EXC {err!r}", None, "frontier pull")
        return None


def pull_frontier() -> None:
    """Download every known frontier dataset + notebook output (credentialed)."""
    if not HAVE_CREDS:
        log("frontier pull skipped: no KAGGLE_USERNAME/KAGGLE_KEY")
        MANIFEST["note"].append("frontier_pull: skipped, no credentials")
        return
    run_cli(["pip", "install", "--quiet", "kaggle"], "kaggle cli install", timeout=600)
    out_root = RAW / "frontier"
    out_root.mkdir(parents=True, exist_ok=True)
    for ds in FRONTIER_DATASETS:
        owner, slug = ds.split("/")
        dest = out_root / "datasets" / owner / slug
        dest.mkdir(parents=True, exist_ok=True)
        p = run_kaggle_cli(["datasets", "download", "-d", ds, "-p", str(dest), "--unzip",
                            "--delete-old"], timeout=3600)
        MANIFEST["fetched"].append({"kind": "dataset", "ref": ds,
                                    "exit": None if p is None else p.returncode,
                                    "files": harvest_tree(dest)})
    for user, slug in FRONTIER_KERNEL_OUTPUTS:
        dest = out_root / "kernel_outputs" / user / slug
        dest.mkdir(parents=True, exist_ok=True)
        p = run_kaggle_cli(["kernels", "output", "-p", str(dest), "--unzip",
                            f"{user}/{slug}"], timeout=3600)
        MANIFEST["fetched"].append({"kind": "kernel_output", "ref": f"{user}/{slug}",
                                    "exit": None if p is None else p.returncode,
                                    "files": harvest_tree(dest)})
    (RAW / "frontier" / "harvest.json").write_text(
        json.dumps({e["ref"]: e.get("files", {})
                    for e in MANIFEST["fetched"] if "files" in e}, indent=2))


def run_cli(cmd: list[str], note: str, timeout: int = 2400) -> int:
    if not HAVE_CREDS:
        log(f"skip (no creds): {note}")
        return 127
    env = dict(os.environ, KAGGLE_USERNAME=KAGGLE_USER, KAGGLE_KEY=KAGGLE_KEY)
    log(f"run: {' '.join(cmd)}  ({note})")
    try:
        p = subprocess.run(cmd, env=env, timeout=timeout, capture_output=True, text=True)
        log(f"  -> exit {p.returncode}")
        if p.stdout.strip():
            log("  stdout: " + p.stdout.strip()[:1500])
        if p.stderr.strip():
            log("  stderr: " + p.stderr.strip()[:1500])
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
    for d in (RAW, DIAG, EXTRACTED):
        d.mkdir(parents=True, exist_ok=True)
    log(f"credentials present: {HAVE_CREDS}")
    s_anon = make_session(auth=False)
    s_auth = make_session(auth=True)

    r = http_get(s_anon, CODE_TAB_URL, out=RAW / "code_tab.html", note="code tab, score desc")
    kernels: list[tuple[str, str, float | None]] = []
    if r is not None and r.ok:
        kernels = parse_code_tab(r.text)
        log(f"parsed {len(kernels)} kernels from code tab")
    if len(kernels) < 10:
        log("topping up with hard-coded top-10 list (scraped 2026-12-04)")
        have = {(u, sl) for u, sl, _ in kernels}
        kernels += [(u, sl, sc) for u, sl, sc in TOP10_FALLBACK if (u, sl) not in have]
    top10 = kernels[:10]
    (RAW / "top_kernels.json").write_text(
        json.dumps([{"user": u, "slug": sl, "score": sc} for u, sl, sc in top10], indent=2)
    )

    for u, sl, sc in top10:
        fetch_kernel_views(s_anon, u, sl, sc)
        if HAVE_CREDS:
            # credentialed pass adds CLI pull/output on top
            fetch_kernel_views(s_auth, u, sl, sc)

    fetch_kernel_views(s_anon, *METRIC_KERNEL, None)

    ds_refs = dataset_refs_from_pages([(u, sl) for u, sl, _ in top10] + [METRIC_KERNEL])
    if STARTER_KIT not in ds_refs:
        ds_refs.append(STARTER_KIT)
    log(f"dataset refs ({len(ds_refs)}): {ds_refs[:30]}")
    for owner, dslug in ds_refs[:30]:
        fetch_dataset(s_anon, owner, dslug)
        if HAVE_CREDS:
            fetch_dataset(s_auth, owner, dslug)

    if HAVE_CREDS:
        run_cli(["kaggle", "competitions", "download", "-c", COMPETITION,
                 "-p", str(RAW / "competition_data")], "competition data download", timeout=3600)
        pull_frontier()

    (RAW / "manifest.json").write_text(json.dumps(MANIFEST, indent=2))
    n = sum(1 for p in RAW.rglob("*") if p.is_file())
    m = sum(1 for p in EXTRACTED.rglob("*") if p.is_file())
    log(f"done: {n} files under {RAW}/, {m} extracted files under {EXTRACTED}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())