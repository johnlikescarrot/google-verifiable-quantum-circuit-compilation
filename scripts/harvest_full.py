#!/usr/bin/env python3
"""Full harvest for the VQCC PR: notebook sources, datasets, outputs, screen.

Runs on GitHub Actions (full internet). Everything is recorded with sha256.
Text/small files are committed by the workflow; big binaries stay in
materials/raw/ (git-ignored) and are re-derivable from the scripts.

Phases (in main() order):
  1. notebook sources           GET /api/v1/kernels/pull/{owner}/{slug}
  2. output endpoint probes     REST + gRPC-gateway battery (anonymous)
  3. kernel HTML pages          https://www.kaggle.com/code/{owner}/{slug}[/output]
  4. full dataset downloads     GET /api/v1/datasets/download/{owner}/{slug} -> signed GCS
  5. dataset discovery          GET /api/v1/datasets/list?user=... for key authors,
                                auto-download new quantum/circuit datasets <=500 MB
  6. selective big-zip extract  remotezip + manifest ranking (best per task, top 3)
  7. text extraction            small .md/.csv/.json/.log/.py files from every zip
  8. circuit screen             kickmix stats for every .kmb/.kmx in every dataset
                                (incl. nested submission zips), proxy costs vs floors
  9. Kaggle-auth phase          ONLY if KAGGLE_USERNAME/KAGGLE_KEY env are set:
                                kernel output downloads + competition submission list
"""
from __future__ import annotations

import csv
import gc
import gzip
import hashlib
import io
import json
import lzma
import os
import re
import ssl
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "materials" / "raw"
SRC = ROOT / "materials" / "sources"
REP = ROOT / "materials" / "harvest2"
EXT = ROOT / "materials" / "extracted"
PAGES = ROOT / "materials" / "pages"
KOUT = ROOT / "materials" / "kernel_outputs"
TMP = ROOT / "tmp" / "screen"
for p in (RAW, SRC, REP, EXT, PAGES, TMP):
    p.mkdir(parents=True, exist_ok=True)

UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/131.0.0.0 Safari/537.36")
CTX = ssl.create_default_context()
NOTEBOOKS = [
    ("kozykappa", "vqcc-33-62344-where-the-frontier-is-tight"),
    ("dennis6886", "quantum-circuits-21-37712-fused-dqi-reproduction"),
    ("areebbb", "qai-trim-the-loader-tune-the-circuit-33-62344"),
    ("alexchilton", "33-62-lb-which-circuits-survive-private-salt"),
    ("ozertuu", "google-quantum-ai-vqcc-33-62344-sota-apex"),
    ("mizeroluckygall", "quantum-circuits-33-62344-one-norm-kink-refit"),
    ("jinusun", "vqcc-lb-33-62344-slack-step-kink-audit"),
    ("goodpjw2008", "qcc-past-the-one-norm-kink-lb-33-62344"),
    ("prvsiyan", "verifier-guided-quantum-circuit-optimization"),
    ("ghazarosbarseghyan91", "vqcc-eda-errors-ablation-explainability-etc"),
    ("metric", "google-quantum-ai-metric"),
]
# Full-zip datasets (small enough to download whole; sizes probed at runtime —
# anything >2.5 GB is skipped to keep the runner disk-safe).
DATASETS_FULL = [
    ("aaronflouro", "vqcc-33-62172-bundle"),
    ("sohier", "verifiable-circuit-compilation-starter-kit"),
    ("prvsiyan", "vqcc-frontier-components"),
    ("syed3000", "vqcc-own-circuit-portfolio"),
    ("danishlynxthembones", "vqcc-thembones-milestone-set"),
    ("maoxin123", "qcc-dqi-392k-toffoli-decoder"),
    ("iwanttorungemma9b", "vqcc-team-experiments-condensed"),
    ("prvsiyan", "vqcc-verified-best-of-circuits-1106a"),
    ("mrmeows", "qcc-1375-open-circuits"),
    ("ghazarosbarseghyan91", "vqcc-33-29009-portfolio-and-ablation"),
    ("tonylica", "quantum-ai-32-85306-ready-input"),
    ("evgendvorkin", "proba-2"),
    ("marculera", "dfthc-c44-build"),
    ("manwithacat", "vqcc-hedge-wizardry"),
    ("konradbhopenottaken", "qcc-light-mu-selector-dqi"),
]
# Known single-purpose datasets worth one more attempt / small enough to try.
DATASETS_EXTRA = [
    ("jackvd", "dqi-dual-moment-decoder"),          # best public DQI (Q899, ~301.5B)
    ("zongaobian", "quantum-circuits-signed-digits-bm-psi-qrom"),
    ("codrin18", "vqcc-private-circuits"),
]
# Huge datasets: remotezip selective extraction (index files first, then the
# circuits the manifest ranks best).
DATASETS_SELECT = [
    ("manwithacat", "vqcc-apache-public-circuits"),
]
# Authors whose full dataset lists we enumerate (top-10 notebooks, both leading
# teams, and every known circuit author).
KEY_USERS = [
    "kozykappa", "dennis6886", "areebbb", "alexchilton", "ozertuu",
    "mizeroluckygall", "jinusun", "goodpjw2008", "prvsiyan",
    "ghazarosbarseghyan91",
    "jackvd", "jsday96", "maciejsypetkowski", "tonylica", "yeoyunsianggeremie",
    "cody11null", "dziyanavalenta", "pjmathematician", "ren4yu", "syed3000",
    "manwithacat", "mrmeows", "iwanttorungemma9b", "danishlynxthembones",
    "maoxin123", "konradbhopenottaken", "evgendvorkin", "aaronflouro",
    "sohier", "zongaobian", "codrin18", "marculera", "jakomina",
    "hermesrmtupinamba",
]
DISCOVERY_RE = re.compile(r"vqcc|qcc|quantum|circuit|dqi|invsqrt|dfthc|chem|kickmix",
                          re.I)

# Metric baselines + known best public components (verified receipts).
BASELINES = {
    "invsqrt": 2_076_774.233715282,
    "dfthcsos": 3_355_599_588.3155365,
    "dqi": 24_439_463_583_672.93,
}
FLOOR_COST = {          # best verified public components (board-like, 0 dqi fails)
    "dqi": 305_022_264_877.43475,           # 3fb3bafb zero-failure
    "invsqrt": 60_127.786384860774,         # 19ac00a3
    "chemistry": 244_296_642.640625,        # 27ee56ef (e7e71e75 = 244,297,118.599)
}
DQI_R0 = 1.19126        # repetition factor at 0 observed failures


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def http(url: str, method: str = "GET", data: bytes | None = None,
         headers: dict | None = None, timeout: int = 60,
         max_bytes: int | None = None) -> tuple[int, dict, bytes]:
    req = urllib.request.Request(url, method=method, data=data)
    req.add_header("User-Agent", UA)
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
            body = r.read(max_bytes) if max_bytes else r.read()
            return r.status, dict(r.headers), body
    except urllib.error.HTTPError as e:
        body = b""
        try:
            body = e.read(4096)
        except Exception:
            pass
        return e.code, dict(e.headers or {}), body


def log(msg: str) -> None:
    print(f"[{datetime.now(timezone.utc).strftime('%H:%M:%S')}] {msg}", flush=True)


# ---------------------------------------------------------------- notebooks
def pull_sources() -> list[dict]:
    out = []
    for owner, slug in NOTEBOOKS:
        url = f"https://www.kaggle.com/api/v1/kernels/pull/{owner}/{slug}"
        rec: dict = {"owner": owner, "slug": slug, "url": url}
        try:
            status, hdrs, body = http(url, timeout=90, max_bytes=80_000_000)
            rec["status"] = status
            rec["content_type"] = hdrs.get("Content-Type") or hdrs.get("content-type")
            rec["bytes"] = len(body)
            if status == 200 and body:
                jpath = SRC / owner / f"{slug}.json"
                jpath.parent.mkdir(parents=True, exist_ok=True)
                jpath.write_bytes(body)
                rec["saved"] = str(jpath.relative_to(ROOT))
                src_text, src_name = extract_source(body)
                if src_text is not None:
                    spath = SRC / owner / src_name
                    spath.write_text(src_text, encoding="utf-8")
                    rec["source_file"] = str(spath.relative_to(ROOT))
                    rec["source_chars"] = len(src_text)
                rec["sha256"] = hashlib.sha256(body).hexdigest()
            else:
                rec["body_head"] = body[:300].decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001
            rec["error"] = repr(e)
        out.append(rec)
        log(f"pull {owner}/{slug}: {rec.get('status')} "
            f"{rec.get('bytes', 0)}B src={rec.get('source_chars', '-')}")
        time.sleep(0.7)
    return out


def extract_source(body: bytes) -> tuple[str | None, str | None]:
    """Find the notebook/script source inside a kernels/pull response."""
    try:
        j = json.loads(body)
    except Exception:
        text = body.decode("utf-8", "replace")
        if text.lstrip().startswith(("#", "import ", "%%")):
            return text, "script.py"
        return None, None
    if not isinstance(j, dict):
        return None, None
    blob = j.get("blob") if isinstance(j.get("blob"), dict) else {}
    for holder in (blob, j):
        for key in ("source", "code", "script", "rawSource", "sourceCode"):
            v = holder.get(key)
            if isinstance(v, str) and len(v) > 40:
                try:
                    nb = json.loads(v)
                    if isinstance(nb, dict) and "cells" in nb:
                        return json.dumps(nb, indent=1), "notebook.ipynb"
                except Exception:
                    pass
                return v, ("notebook.ipynb" if v.lstrip().startswith(("{", "[")) and '"cells"' in v[:2000]
                           else "script.py")
        if isinstance(holder, dict) and "cells" in holder:
            return json.dumps(holder, indent=1), "notebook.ipynb"
    if "cells" in j:
        return json.dumps(j, indent=1), "notebook.ipynb"
    return None, None


# ---------------------------------------------------------------- datasets
def signed_url_for_dataset(owner: str, slug: str) -> tuple[str | None, dict]:
    """Follow the anonymous download redirect; return the signed GCS URL."""
    url = f"https://www.kaggle.com/api/v1/datasets/download/{owner}/{slug}"
    rec: dict = {"url": url}
    req = urllib.request.Request(url)
    req.add_header("User-Agent", UA)
    try:
        with urllib.request.urlopen(req, timeout=120, context=CTX) as r:
            r.read(128)
            final = r.geturl()
            rec["status"] = r.status
            rec["final_url"] = final
            rec["content_type"] = r.headers.get("Content-Type")
            rec["content_length"] = r.headers.get("Content-Length")
    except urllib.error.HTTPError as e:
        rec["status"] = e.code
        rec["body_head"] = (e.read(300) if e.fp else b"").decode("utf-8", "replace")
        return None, rec
    except Exception as e:  # noqa: BLE001
        rec["error"] = repr(e)
        return None, rec
    if final.startswith("https://storage.googleapis.com"):
        rec["signed_ok"] = True
        return final, rec
    return None, rec


def download_full(owner: str, slug: str, max_bytes: int = 2_500_000_000) -> dict:
    rec: dict = {"dataset": f"{owner}/{slug}"}
    signed, srec = signed_url_for_dataset(owner, slug)
    rec["redirect"] = {k: (v[:200] if isinstance(v, str) else v)
                       for k, v in srec.items() if k != "final_url"}
    if not signed:
        rec["error"] = "no signed url"
        return rec
    try:
        clen = int(srec.get("content_length") or 0)
    except (TypeError, ValueError):
        clen = 0
    if clen > max_bytes:
        rec["skipped"] = f"too big: {clen}"
        return rec
    dest = RAW / "datasets" / owner / f"{slug}.zip"
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        r = subprocess.run(
            ["curl", "-sL", "--max-time", "900", "-A", UA, "-o", str(dest), signed],
            capture_output=True, text=True)
        rec["curl_rc"] = r.returncode
        if dest.exists():
            rec["bytes"] = dest.stat().st_size
            rec["sha256"] = sha256_file(dest)
            rec["path"] = str(dest.relative_to(ROOT))
            try:
                with zipfile.ZipFile(dest) as z:
                    names = z.namelist()
                rec["members"] = len(names)
                rec["member_head"] = names[:40]
            except Exception as e:  # noqa: BLE001
                rec["zip_error"] = repr(e)
    except Exception as e:  # noqa: BLE001
        rec["error"] = repr(e)
    return rec


def discover_datasets() -> tuple[list[dict], list[dict]]:
    """Enumerate datasets of key authors; return (discovery, new_downloads)."""
    known = {(o, s) for o, s in DATASETS_FULL + DATASETS_EXTRA + DATASETS_SELECT}
    found: list[dict] = []
    seen: set[tuple[str, str]] = set()
    for user in KEY_USERS:
        urls = [
            f"https://www.kaggle.com/api/v1/datasets/list?user={user}&pageSize=100",
            f"https://www.kaggle.com/api/v1/datasets/list?search={user}",
        ]
        got = False
        for url in urls:
            try:
                status, _, body = http(url, timeout=45, max_bytes=8_000_000)
            except Exception as e:  # noqa: BLE001
                found.append({"user": user, "url": url, "error": repr(e)})
                continue
            if status != 200 or not body:
                found.append({"user": user, "url": url, "status": status})
                continue
            try:
                items = json.loads(body)
            except Exception:
                found.append({"user": user, "url": url, "status": status,
                              "note": "non-json", "head": body[:200].decode("utf-8", "replace")})
                continue
            if not isinstance(items, list):
                found.append({"user": user, "url": url, "note": "not a list"})
                continue
            for it in items:
                ref = it.get("ref") or ""
                if "/" not in ref:
                    continue
                o, s = ref.split("/", 1)
                title = it.get("title") or ""
                size = it.get("totalBytes") or it.get("total_bytes") or 0
                rec = {"user": user, "owner": o, "slug": s, "title": title,
                       "bytes": size, "updated": it.get("lastUpdated") or it.get("updated")}
                found.append(rec)
                if (o, s) in seen:
                    continue
                seen.add((o, s))
            got = True
            break
        if not got:
            log(f"discover {user}: no usable list endpoint")
        time.sleep(0.5)
    # new downloads: quantum-ish, <=500 MB, not already fetched
    new_jobs = []
    for rec in found:
        o, s = rec.get("owner"), rec.get("slug")
        if not o or (o, s) in known or (o, s) in {(j[0], j[1]) for j in new_jobs}:
            continue
        text = f"{s} {rec.get('title', '')}"
        try:
            size = int(rec.get("bytes") or 0)
        except (TypeError, ValueError):
            size = 0
        if DISCOVERY_RE.search(text) and size <= 500_000_000:
            new_jobs.append((o, s))
    log(f"discovery: {sum(1 for r in found if 'owner' in r)} datasets, "
        f"{len(new_jobs)} new to download")
    downloads = []
    for o, s in new_jobs[:25]:            # hard cap per run
        log(f"discover-download {o}/{s}")
        downloads.append(download_full(o, s, max_bytes=500_000_000))
        time.sleep(0.5)
    return found, downloads


INDEX_NAMES = ("manifest.csv", "vqcc_picks.py", "NOTICE",
               "parts/assembly_best.json", "leaderboard/leaderboard_summary.csv",
               "structure/index.csv", "regions/index.csv",
               "parts/angle_circuits.csv", "parts/factorizations.csv",
               "parts/word_tables.csv", "parts/compatibility.csv",
               "parts/events.csv", "parts/word_table_blocks.csv")


def select_extract(owner: str, slug: str) -> dict:
    """Range-extract index files (and later the best circuits) from a huge zip."""
    rec: dict = {"dataset": f"{owner}/{slug}"}
    signed, srec = signed_url_for_dataset(owner, slug)
    rec["redirect_status"] = srec.get("status")
    if not signed:
        rec["error"] = "no signed url"
        return rec
    try:
        urls_path = ROOT / "materials" / "raw" / "signed_urls.json"
        all_urls = json.loads(urls_path.read_text()) if urls_path.exists() else {}
        all_urls[f"{owner}/{slug}"] = {"url": signed,
                                       "got": datetime.now(timezone.utc).isoformat()}
        urls_path.write_text(json.dumps(all_urls, indent=2))
    except Exception:
        pass
    try:
        from remotezip import RemoteZip
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "remotezip"],
                       check=False)
        from remotezip import RemoteZip
    try:
        with RemoteZip(signed) as z:
            names = z.namelist()
            rec["members"] = len(names)
            rec["member_sample"] = names[:30]
            idx_dir = RAW / "datasets" / owner / slug
            idx_dir.mkdir(parents=True, exist_ok=True)
            got = []
            for n in names:
                base = n.rstrip("/").split("/")[-1]
                if n in INDEX_NAMES or (n.count("/") <= 1 and base in INDEX_NAMES) \
                   or n.startswith("parts/") or n.startswith("leaderboard/") \
                   or (n.endswith(".csv") and n.count("/") <= 1) \
                   or (n.endswith(".json") and n.count("/") <= 1) \
                   or base in ("NOTICE", "vqcc_picks.py", "manifest.csv"):
                    if n.endswith("/") or z.getinfo(n).file_size > 60_000_000:
                        continue
                    try:
                        data = z.read(n)
                        out = idx_dir / n
                        if out.exists() and out.is_dir():
                            shutil.rmtree(out)
                        out.parent.mkdir(parents=True, exist_ok=True)
                        out.write_bytes(data)
                        got.append({"name": n, "bytes": len(data),
                                    "sha256": hashlib.sha256(data).hexdigest()})
                    except Exception as e:  # noqa: BLE001
                        got.append({"name": n, "error": repr(e)})
            rec["extracted"] = got
            rec["names_all"] = names  # may be huge; keep for ranking step
    except Exception as e:  # noqa: BLE001
        rec["error"] = repr(e)
    return rec


def _num(row: dict, col: str | None) -> float | None:
    if not col:
        return None
    v = (row.get(col) or "").strip()
    if not v:
        return None
    try:
        return float(v)
    except ValueError:
        return None


def rank_and_pull_best(sel_rec: dict, owner: str, slug: str) -> dict:
    """Read manifest.csv, pick TOP-3 circuits per task (cost ascending), extract.

    local_task_score is a COST for every task (descending sort used to select
    the baseline rows for invsqrt/chemistry — fixed to ascending; dqi ranks by
    dqi_zero_failure_cost, the board-like proxy, then expected, then score).
    """
    rec: dict = {"dataset": f"{owner}/{slug}"}
    mpath = RAW / "datasets" / owner / slug / "manifest.csv"
    if not mpath.exists():
        rec["error"] = "no manifest"
        return rec
    try:
        with mpath.open(newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        rec["rows"] = len(rows)
        rec["columns"] = list(rows[0].keys()) if rows else []
        cols = rec["columns"]

        def col(*cands):
            for c in cands:
                if c in cols:
                    return c
            return None
        c_task = col("task", "Task")
        c_sha = col("sha256", "SHA256", "sha")
        c_score = col("local_task_score", "local_score", "score")
        c_dqi_exp = col("dqi_expected_cost")
        c_dqi_zero = col("dqi_zero_failure_cost")
        c_path = col("path", "file", "filename", "relpath")
        picks: dict = {}
        skip_costs: dict = {}     # sha12 -> (task, cost) for the screen phase
        if c_task and rows:
            tasks: dict = {}
            for r in rows:
                tasks.setdefault(r.get(c_task, ""), []).append(r)
            rec["task_counts"] = {k: len(v) for k, v in tasks.items()}

            # global known-cost map (for screen skip logic)
            for r in rows:
                t = (r.get(c_task) or "").strip().lower()
                sha = (r.get(c_sha) or "").strip().lower()
                if not sha:
                    continue
                if t.startswith("dqi"):
                    cost = _num(r, c_dqi_zero) or _num(r, c_dqi_exp) or _num(r, c_score)
                    key = "dqi"
                elif t.startswith("chem"):
                    cost = _num(r, c_score)
                    key = "chemistry"
                elif t.startswith("inv"):
                    cost = _num(r, c_score)
                    key = "invsqrt"
                else:
                    continue
                if cost is not None:
                    prev = skip_costs.get(sha[:12])
                    if prev is None or cost < prev[1]:
                        skip_costs[sha[:12]] = (key, cost)

            for task, rs in tasks.items():
                if not task:
                    continue
                t = task.lower()
                if t.startswith("dqi"):
                    ordered = None
                    for key in (c_dqi_zero, c_dqi_exp, c_score):
                        valid = [r for r in rs if _num(r, key) is not None]
                        if valid:
                            valid.sort(key=lambda r, k=key: _num(r, k))  # cost asc
                            ordered = valid
                            break
                else:
                    valid = [r for r in rs if _num(r, c_score) is not None]
                    # local_task_score is a COST (lower better) — verified by the
                    # baseline rows ranking first under the old descending sort.
                    valid.sort(key=lambda r: _num(r, c_score))
                    ordered = valid
                if ordered:
                    top = []
                    for best in ordered[:3]:
                        top.append({
                            "sha256": best.get(c_sha),
                            "path": best.get(c_path) if c_path else None,
                            "score": _num(best, c_score),
                            "dqi_expected_cost": _num(best, c_dqi_exp),
                            "dqi_zero_failure_cost": _num(best, c_dqi_zero),
                            "row": {k: best.get(k) for k in
                                    (c_sha, c_path, c_score, c_dqi_exp, c_dqi_zero,
                                     "author", "notebook_title", "source_notebook_url",
                                     "qubits", "toffoli_count", "cost")
                                    if k and best.get(k)},
                        })
                    picks[task] = top[0]
                    picks[f"{task}_top3"] = top
        rec["picks"] = picks
        rec["known_costs"] = {k: {"task": v[0], "cost": v[1]}
                              for k, v in skip_costs.items()}
        # locate files inside the zip by sha12 prefix (top-3 per task)
        names = sel_rec.get("names_all") or []
        wanted = []
        for task, p in picks.items():
            if task.endswith("_top3"):
                continue
            entries = p if isinstance(p, list) else [p]
            # picks[task] holds single; top3 under f"{task}_top3"
            entries = picks.get(f"{task}_top3") or [p]
            for ent in entries:
                sha = (ent.get("sha256") or "").lower()
                sha12 = sha[:12]
                if not sha12:
                    continue
                if task.lower().startswith("chem"):
                    prefix = [n for n in names
                              if f"/{sha12}" in n or n.startswith(f"circuits/chemistry/{sha12}")]
                    wanted.extend(prefix)
                else:
                    t = "dqi" if "dqi" in task.lower() else "invsqrt"
                    cand = [n for n in names
                            if n.startswith(f"circuits/{t}/") and sha12 in n]
                    wanted.extend(cand)
        rec["wanted_files"] = sorted(set(wanted))
    except Exception as e:  # noqa: BLE001
        rec["error"] = repr(e)
        return rec
    # extract wanted (per-file resilience: one bad member must not abort all)
    if rec.get("wanted_files"):
        try:
            from remotezip import RemoteZip
            urls_path = ROOT / "materials" / "raw" / "signed_urls.json"
            signed = json.loads(urls_path.read_text())[f"{owner}/{slug}"]["url"]
            extracted = []
            with RemoteZip(signed) as z:
                for n in rec["wanted_files"]:
                    try:
                        if n.endswith("/"):
                            continue
                        info = z.getinfo(n)
                        if info.file_size > 1_200_000_000:
                            extracted.append({"name": n, "skipped": "too big"})
                            continue
                        data = z.read(n)
                        out = RAW / "datasets" / owner / slug / n
                        if out.exists() and out.is_dir():
                            shutil.rmtree(out)
                        out.parent.mkdir(parents=True, exist_ok=True)
                        out.write_bytes(data)
                        extracted.append({"name": n, "bytes": len(data),
                                          "sha256": hashlib.sha256(data).hexdigest()})
                    except Exception as e:  # noqa: BLE001
                        extracted.append({"name": n, "error": repr(e)})
            rec["extracted_best"] = extracted
        except Exception as e:  # noqa: BLE001
            rec["extract_error"] = repr(e)
    return rec


# ----------------------------------------------------- output endpoint probes
def probe_outputs() -> list[dict]:
    owner, slug = NOTEBOOKS[4]  # ozertuu
    results = []
    candidates = [
        ("rest_output", f"https://www.kaggle.com/api/v1/kernels/output/{owner}/{slug}", "GET", None),
        ("rest_output_slash", f"https://www.kaggle.com/api/v1/kernels/output/{owner}/{slug}/", "GET", None),
        ("rest_output_file", f"https://www.kaggle.com/api/v1/kernels/output/{owner}/{slug}/submission.zip", "GET", None),
        ("rest_scripts_output", f"https://www.kaggle.com/api/v1/scripts/output/{owner}/{slug}", "GET", None),
        ("rest_kernels_output_fn",
         f"https://www.kaggle.com/api/v1/kernels/output/{owner}/{slug}?fileName=submission.zip",
         "GET", None),
        ("grpcgw_list_json",
         "https://www.kaggle.com/api/i/kernels.KernelsService/ListKernelSessionOutput",
         "POST", json.dumps({"userName": owner, "kernelSlug": slug, "pageSize": 20}).encode()),
        ("grpcgw_get_json",
         "https://www.kaggle.com/api/i/kernels.KernelsService/GetKernel",
         "POST", json.dumps({"userName": owner, "kernelSlug": slug}).encode()),
    ]
    hdrs_json = {"Content-Type": "application/json",
                 "Origin": "https://www.kaggle.com",
                 "Referer": f"https://www.kaggle.com/code/{owner}/{slug}/output",
                 "X-Kaggle-Api-Version": "1.5.16",
                 "Accept": "application/json"}
    for label, url, method, data in candidates:
        rec: dict = {"label": label, "url": url, "method": method}
        try:
            status, hdrs, body = http(url, method=method, data=data,
                                      headers=hdrs_json if data is not None else None,
                                      timeout=45, max_bytes=4000)
            rec["status"] = status
            rec["content_type"] = hdrs.get("Content-Type") or hdrs.get("content-type")
            rec["body_head"] = body[:500].decode("utf-8", "replace")
            m = re.search(rb"https://storage\.googleapis\.com/[^\"'\s<>]+", body)
            if m:
                rec["signed_url_found"] = m.group(0).decode()[:300]
        except Exception as e:  # noqa: BLE001
            rec["error"] = repr(e)
        results.append(rec)
        log(f"output-probe {label}: {rec.get('status')} {rec.get('content_type')}")
        time.sleep(0.5)
    return results


def pull_kernel_pages() -> list[dict]:
    """Save each top-10 kernel's rendered HTML (code + /output) gzipped."""
    results = []
    for owner, slug in NOTEBOOKS:
        for suffix, tag in (("", "code"), ("/output", "output")):
            url = f"https://www.kaggle.com/code/{owner}/{slug}{suffix}"
            rec: dict = {"owner": owner, "slug": slug, "page": tag, "url": url}
            try:
                status, hdrs, body = http(url, timeout=45, max_bytes=8_000_000)
                rec["status"] = status
                rec["bytes"] = len(body)
                ct = hdrs.get("Content-Type") or hdrs.get("content-type") or ""
                rec["content_type"] = ct
                if status == 200 and len(body) > 2000 and "html" in ct:
                    dest = PAGES / owner / f"{slug}.{tag}.html.gz"
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    with gzip.open(dest, "wb", compresslevel=6) as f:
                        f.write(body)
                    rec["saved"] = str(dest.relative_to(ROOT))
                    signed = re.findall(
                        rb"https://storage\.googleapis\.com/[^\"'\s<>\\]+", body)
                    rec["signed_urls"] = [u.decode()[:240] for u in signed[:12]]
                    # crude marker for CF challenge pages
                    if b"Just a moment" in body[:4000] or b"cf-chl" in body[:8000]:
                        rec["challenge"] = True
            except Exception as e:  # noqa: BLE001
                rec["error"] = repr(e)
            results.append(rec)
            log(f"page {owner}/{slug} [{tag}]: {rec.get('status')} {rec.get('bytes', 0)}B")
            time.sleep(0.4)
    return results


# ---------------------------------------------------------- text extraction
TEXT_EXT = (".md", ".txt", ".log", ".csv", ".json", ".py", ".yml", ".yaml", ".ipynb")


def extract_texts() -> list[dict]:
    """Pull small text files out of every downloaded full-dataset zip."""
    results = []
    zips = sorted(RAW.glob("datasets/*/*.zip"))
    for zp in zips:
        owner, slug = zp.parent.name, zp.stem
        rec: dict = {"dataset": f"{owner}/{slug}", "extracted": [], "skipped": 0}
        budget_files, budget_bytes = 150, 20_000_000
        try:
            with zipfile.ZipFile(zp) as z:
                for n in z.namelist():
                    if len(rec["extracted"]) >= budget_files or rec["skipped"] > 400:
                        break
                    if n.endswith("/"):
                        continue
                    low = n.lower()
                    if not low.endswith(TEXT_EXT):
                        continue
                    info = z.getinfo(n)
                    if info.file_size > 2_000_000:
                        rec["skipped"] += 1
                        continue
                    if sum(e["bytes"] for e in rec["extracted"]) + info.file_size > budget_bytes:
                        rec["skipped"] += 1
                        continue
                    try:
                        data = z.read(n)
                        out = EXT / owner / slug / n
                        if out.exists() and out.is_dir():
                            shutil.rmtree(out)
                        out.parent.mkdir(parents=True, exist_ok=True)
                        out.write_bytes(data)
                        rec["extracted"].append(
                            {"name": n, "bytes": len(data),
                             "sha256": hashlib.sha256(data).hexdigest()})
                    except Exception as e:  # noqa: BLE001
                        rec["skipped"] += 1
                        rec.setdefault("errors", []).append({"name": n, "error": repr(e)})
        except Exception as e:  # noqa: BLE001
            rec["error"] = repr(e)
        results.append(rec)
        log(f"texts {owner}/{slug}: {len(rec['extracted'])} files, "
            f"skip {rec['skipped']}")
    return results


# ------------------------------------------------------------ circuit screen
def _classify(name: str, size: int) -> str:
    n = name.lower()
    if n.endswith(".npz") or "fcidump" in n:
        return "data"
    if "angle" in n or "dfthc" in n or "/chem" in n or "chem_" in n:
        return "chemistry"
    if "dqi" in n:
        return "dqi"
    if "invsqrt" in n or "inv_sqrt" in n or "sqrt" in n:
        return "invsqrt"
    if n.endswith((".kmb", ".kmx")):
        return "dqi" if size >= 8_000_000 else "unknown"
    return "other"


def screen_circuits(known_costs: dict) -> dict:
    """Kickmix-stats every circuit in every downloaded dataset.

    Proxy costs (static Toffoli counts, so >= mean for DQI; rotations approx
    for invsqrt) are compared against the verified public floors. Known manifest
    rows at/above floor are skipped (they cannot beat the floor).
    """
    t0 = time.time()
    out: dict = {"started": datetime.now(timezone.utc).isoformat(),
                 "floor": FLOOR_COST, "baseline": BASELINES}
    try:
        import kickmix as km  # noqa: PLC0415
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q",
                        "kickmix", "numpy"], check=False)
        try:
            import kickmix as km  # noqa: PLC0415
        except Exception as e:  # noqa: BLE001
            out["error"] = f"kickmix unavailable: {e!r}"
            return out
    out["kickmix"] = getattr(km, "__version__", "unknown")

    # skip set: known manifest circuits that are NOT better than the floor
    skip: dict = {}
    for sha12, info in (known_costs or {}).items():
        task, cost = info.get("task"), info.get("cost")
        if task in FLOOR_COST and cost is not None and cost >= FLOOR_COST[task]:
            skip[sha12] = {"task": task, "cost": cost, "reason": ">=floor"}
    out["known_rows"] = len(known_costs or {})
    out["skipped_known"] = len(skip)

    records: list[dict] = []
    seen_shas: set[str] = set()
    pending = 0
    deadline = t0 + 100 * 60  # stop loading after 100 minutes, report rest

    def handle(name: str, data: bytes, depth: int = 0) -> None:
        nonlocal pending
        if depth > 3:
            records.append({"name": name, "skip": "depth"})
            return
        low = name.lower()
        if low.endswith(".npz") or "fcidump" in low:
            records.append({"name": name, "kind": "data", "bytes": len(data)})
            return
        # nested zip (submissions, portfolios)
        if data[:4] == b"PK\x03\x04":
            try:
                with zipfile.ZipFile(io.BytesIO(data)) as z2:
                    for n2 in z2.namelist():
                        if n2.endswith("/"):
                            continue
                        if z2.getinfo(n2).file_size > 1_200_000_000:
                            records.append({"name": f"{name}!{n2}", "skip": "too big"})
                            continue
                        handle(f"{name}!{n2}", z2.read(n2), depth + 1)
                return
            except Exception:
                pass  # not actually a zip — fall through
        # xz wrapper
        if low.endswith(".xz"):
            try:
                data = lzma.decompress(data)
                low = low[:-3]
                name = name[:-3]
            except Exception as e:  # noqa: BLE001
                records.append({"name": name, "error": f"xz: {e!r}"})
                return
        if time.time() > deadline:
            pending += 1
            return
        sha = hashlib.sha256(data).hexdigest()
        sha12 = sha[:12]
        if sha12 in seen_shas:
            records.append({"name": name, "sha12": sha12, "skip": "dup"})
            return
        if sha12 in skip:
            seen_shas.add(sha12)
            records.append({"name": name, "sha12": sha12, "kind": "known",
                            **skip[sha12]})
            return
        kind = _classify(name, len(data))
        if kind in ("data", "other", "chemistry"):
            # chem circuits are ranked by the manifest; don't load them here
            records.append({"name": name, "sha12": sha12, "kind": kind,
                            "bytes": len(data)})
            if kind != "chemistry":
                seen_shas.add(sha12)
            return
        seen_shas.add(sha12)
        # load with kickmix
        suffix = ".kmx" if low.endswith(".kmx") else ".kmb"
        tmp = TMP / f"c_{sha12}{suffix}"
        rec: dict = {"name": name, "sha12": sha12, "kind": kind,
                     "bytes": len(data), "sha256": sha}
        try:
            tmp.write_bytes(data)
            c = km.Circuit.from_file(str(tmp), format="auto")
            stats = c.operation_statistics()
            toxx = int(getattr(stats, "num_toffoli_like", 0) or 0)
            q = int(c.num_qubits)
            bits = int(getattr(c, "num_bits", 0) or 0)
            ops = len(c)
            rec.update({"qubits": q, "bits": bits, "static_toffoli": toxx,
                        "ops": ops})
            # proxy costs (board-like R for dqi; +210 T for invsqrt rotations)
            eff_kind = kind
            if kind == "unknown":
                if q >= 840 and toxx >= 50_000:
                    eff_kind = "dqi"
                elif q <= 128 and toxx >= 500:
                    eff_kind = "invsqrt"
                rec["eff_kind"] = eff_kind
            if eff_kind == "dqi":
                proxy = DQI_R0 * (q ** 2) * toxx
                rec["proxy_cost"] = proxy
                rec["beats_floor"] = proxy < FLOOR_COST["dqi"]
                rec["near_floor"] = proxy < FLOOR_COST["dqi"] * 1.05
            elif eff_kind == "invsqrt":
                proxy = q * (toxx + 210)
                rec["proxy_cost"] = proxy
                rec["beats_floor"] = proxy < FLOOR_COST["invsqrt"]
                rec["near_floor"] = proxy < FLOOR_COST["invsqrt"] * 1.05
            records.append(rec)
            del c, stats
        except Exception as e:  # noqa: BLE001
            rec["error"] = repr(e)[:300]
            records.append(rec)
        finally:
            try:
                tmp.unlink(missing_ok=True)
            except Exception:
                pass
            gc.collect()

    # walk every full zip + the select-extraction directory
    sources = []
    for zp in sorted(RAW.glob("datasets/*/*.zip")):
        sources.append(("zip", zp))
    sel_dir = RAW / "datasets" / "manwithacat" / "vqcc-apache-public-circuits"
    if sel_dir.is_dir():
        sources.append(("dir", sel_dir))
    for kind, path in sources:
        log(f"screen: {kind} {path.name}")
        try:
            if kind == "zip":
                with zipfile.ZipFile(path) as z:
                    for n in z.namelist():
                        if n.endswith("/"):
                            continue
                        info = z.getinfo(n)
                        if info.file_size > 1_200_000_000:
                            records.append({"name": n, "skip": "too big"})
                            continue
                        try:
                            handle(n, z.read(n))
                        except Exception as e:  # noqa: BLE001
                            records.append({"name": n, "error": repr(e)[:300]})
            else:
                for fp in sorted(path.rglob("*")):
                    if fp.is_file() and fp.stat().st_size <= 1_200_000_000:
                        handle(str(fp.relative_to(path)), fp.read_bytes())
        except Exception as e:  # noqa: BLE001
            records.append({"name": str(path), "error": repr(e)[:300]})

    out["records"] = records
    out["pending_over_deadline"] = pending
    # summary + rankings
    def proxy_rank(kind: str) -> list[dict]:
        rs = [r for r in records
              if r.get("proxy_cost") is not None
              and (r.get("eff_kind") or r.get("kind")) == kind]
        rs.sort(key=lambda r: r["proxy_cost"])
        return rs[:15]
    out["top_dqi"] = proxy_rank("dqi")
    out["top_invsqrt"] = proxy_rank("invsqrt")
    out["beats_floor"] = [r for r in records if r.get("beats_floor")]
    out["near_floor"] = [r for r in records if r.get("near_floor")]
    out["errors"] = [r for r in records if r.get("error")][:50]
    out["counts"] = {
        "records": len(records),
        "loaded": sum(1 for r in records if "qubits" in r),
        "known": sum(1 for r in records if r.get("kind") == "known"),
        "dups": sum(1 for r in records if r.get("skip") == "dup"),
        "errors": sum(1 for r in records if r.get("error")),
    }
    # projection: best-known composite (floor unless screen found better)
    best = dict(FLOOR_COST)
    for r in out["beats_floor"]:
        ek = r.get("eff_kind") or r.get("kind")
        if ek in best and r.get("proxy_cost") is not None:
            best[ek] = min(best[ek], r["proxy_cost"])
    gm = ((BASELINES["invsqrt"] / best["invsqrt"])
          * (BASELINES["dqi"] / best["dqi"])
          * (BASELINES["dfthcsos"] / best["chemistry"])) ** (1 / 3)
    out["projection"] = {"best_costs": best, "gm_local_default": gm,
                         "target": 35.26648,
                         "gap_to_target": 35.26648 - gm}
    out["finished"] = datetime.now(timezone.utc).isoformat()
    out["elapsed_min"] = round((time.time() - t0) / 60, 1)
    return out


# ------------------------------------------------------- Kaggle-auth phase
def kaggle_auth_phase() -> dict:
    """Only runs when KAGGLE_USERNAME/KAGGLE_KEY are present (repo secrets).

    Pulls every top-10 kernel's OUTPUT files (input/output data + logs the
    task asks for) and lists our competition submissions.
    """
    user = (os.environ.get("KAGGLE_USERNAME") or "").strip()
    key = (os.environ.get("KAGGLE_KEY") or "").strip()
    if not user or not key:
        return {"available": False,
                "note": "KAGGLE_USERNAME/KAGGLE_KEY not set — add repo secrets"}
    out: dict = {"available": True, "username": user}
    kdir = Path.home() / ".kaggle"
    kdir.mkdir(exist_ok=True)
    kjson = kdir / "kaggle.json"
    kjson.write_text(json.dumps({"username": user, "key": key}))
    os.chmod(kjson, 0o600)
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "kaggle"],
                   check=False)
    # competition submissions + leaderboard snapshot
    for label, cmd, to in (
        ("submissions", ["kaggle", "competitions", "submissions",
                         "-c", "google-verifiable-quantum-circuit-compilation"], 120),
        ("leaderboard", ["kaggle", "competitions", "leaderboard",
                         "-c", "google-verifiable-quantum-circuit-compilation",
                         "--download", "-p", str(RAW / "lb")], 180),
    ):
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=to)
            out[label] = {"rc": r.returncode, "stdout": (r.stdout or "")[:6000],
                          "stderr": (r.stderr or "")[:1500]}
        except Exception as e:  # noqa: BLE001
            out[label] = {"error": repr(e)}
    # kernel outputs (the actual output data + logs of the top-10)
    outputs = []
    t0 = time.time()
    for owner, slug in NOTEBOOKS:
        if time.time() - t0 > 60 * 60:
            outputs.append({"owner": owner, "slug": slug, "skip": "time budget"})
            continue
        dest = KOUT / owner / slug
        rec: dict = {"owner": owner, "slug": slug}
        try:
            r = subprocess.run(
                ["kaggle", "kernels", "output", f"{owner}/{slug}",
                 "-p", str(dest)],
                capture_output=True, text=True, timeout=600)
            rec["rc"] = r.returncode
            if r.stderr:
                rec["stderr"] = r.stderr[-800:]
            files = []
            if dest.is_dir():
                for fp in sorted(dest.rglob("*")):
                    if fp.is_file():
                        files.append({"name": str(fp.relative_to(dest)),
                                      "bytes": fp.stat().st_size,
                                      "sha256": sha256_file(fp)})
            rec["files"] = files
            rec["total_bytes"] = sum(f["bytes"] for f in files)
        except Exception as e:  # noqa: BLE001
            rec["error"] = repr(e)
        outputs.append(rec)
        log(f"kaggle-output {owner}/{slug}: rc={rec.get('rc')} "
            f"files={len(rec.get('files', []))}")
    out["kernel_outputs"] = outputs
    return out


# --------------------------------------------------------------------- main
def main() -> int:
    report: dict = {"started": datetime.now(timezone.utc).isoformat()}
    log("=== phase 1: notebook sources ===")
    report["sources"] = pull_sources()
    log("=== phase 2: output endpoint probes ===")
    report["output_probes"] = probe_outputs()
    log("=== phase 3: kernel HTML pages ===")
    report["kernel_pages"] = pull_kernel_pages()
    log("=== phase 4: full dataset downloads ===")
    report["datasets_full"] = [download_full(o, s) for o, s in DATASETS_FULL]
    report["datasets_extra"] = [download_full(o, s) for o, s in DATASETS_EXTRA]
    log("=== phase 5: dataset discovery ===")
    found, downloads = discover_datasets()
    report["discovery"] = {"listed": [r for r in found if "owner" in r],
                           "endpoint_results": [r for r in found if "owner" not in r],
                           "downloaded": downloads}
    log("=== phase 6: selective (remotezip) datasets ===")
    sels = []
    known_costs: dict = {}
    for o, s in DATASETS_SELECT:
        r = select_extract(o, s)
        if r.get("members") is not None:
            r2 = rank_and_pull_best(r, o, s)
            known_costs = r2.get("known_costs") or {}
            r.pop("names_all", None)
            r2.pop("names_all", None)
            r2.pop("known_costs", None)  # goes to screen instead
            r["ranking"] = r2
        sels.append(r)
        log(f"select {o}/{s}: members={r.get('members')} err={r.get('error', '-')}")
    report["datasets_select"] = sels
    log("=== phase 7: text extraction ===")
    report["texts"] = extract_texts()
    log("=== phase 8: circuit screen ===")
    report["screen"] = screen_circuits(known_costs)
    sc = report["screen"]
    log(f"screen: loaded={sc.get('counts', {}).get('loaded')} "
        f"beats_floor={len(sc.get('beats_floor', []))} "
        f"gm={sc.get('projection', {}).get('gm_local_default')}")
    log("=== phase 9: Kaggle-auth outputs ===")
    report["kaggle_auth"] = kaggle_auth_phase()
    report["finished"] = datetime.now(timezone.utc).isoformat()
    out = REP / "harvest2.json"
    out.write_text(json.dumps(report, indent=2, default=str))
    log(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
