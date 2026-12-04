#!/usr/bin/env python3
"""Full harvest for the VQCC PR: notebook sources, datasets, outputs.

Runs on GitHub Actions (full internet). Everything is recorded with sha256.
Text/small files are committed by the workflow; big binaries stay in
materials/raw/ (git-ignored) and are re-derivable from the scripts.

Key capabilities (all verified anonymously, no Kaggle credentials):
  * GET /api/v1/kernels/pull/{owner}/{slug}  -> notebook source JSON
  * GET /api/v1/datasets/download/{owner}/{slug} -> 302 -> signed GCS zip
  * remotezip (HTTP Range) over the signed GCS URL -> selective extraction
  * battery of kernel-output endpoint probes (REST + gRPC-gateway JSON POST)
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import re
import ssl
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
for p in (RAW, SRC, REP):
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
# Huge datasets: remotezip selective extraction (index files first, then the
# circuits the manifest ranks best).
DATASETS_SELECT = [
    ("manwithacat", "vqcc-apache-public-circuits"),
]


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
                # Extract source code if present.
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
    # Shapes seen: {"metadata":..., "blob": {"source": ...}} or top-level keys.
    blob = j.get("blob") if isinstance(j.get("blob"), dict) else {}
    for holder in (blob, j):
        for key in ("source", "code", "script", "rawSource", "sourceCode"):
            v = holder.get(key)
            if isinstance(v, str) and len(v) > 40:
                # notebook or script?
                try:
                    nb = json.loads(v)
                    if isinstance(nb, dict) and "cells" in nb:
                        return json.dumps(nb, indent=1), "notebook.ipynb"
                except Exception:
                    pass
                return v, ("notebook.ipynb" if v.lstrip().startswith(("{", "[")) and '"cells"' in v[:2000]
                           else "script.py")
        # ipynb dict directly
        if isinstance(holder, dict) and "cells" in holder:
            return json.dumps(holder, indent=1), "notebook.ipynb"
    # maybe the whole response IS an ipynb
    if "cells" in j:
        return json.dumps(j, indent=1), "notebook.ipynb"
    return None, None


# ---------------------------------------------------------------- datasets
def signed_url_for_dataset(owner: str, slug: str) -> tuple[str | None, dict]:
    """Follow the anonymous download redirect; return the signed GCS URL.

    urlopen follows the 302 to storage.googleapis.com; geturl() then holds the
    signed URL (verified working in the first probe run). We only read a few
    bytes so the 10 GB body is never buffered.
    """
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
    # signed URLs come back as https://storage.googleapis.com:443/... (explicit port)
    if final.startswith("https://storage.googleapis.com"):
        rec["signed_ok"] = True
        return final, rec
    return None, rec


def download_full(owner: str, slug: str) -> dict:
    rec: dict = {"dataset": f"{owner}/{slug}"}
    signed, srec = signed_url_for_dataset(owner, slug)
    rec["redirect"] = {k: (v[:200] if isinstance(v, str) else v)
                       for k, v in srec.items() if k != "final_url"}
    if not signed:
        rec["error"] = "no signed url"
        return rec
    # size gate from the redirect response headers
    try:
        clen = int(srec.get("content_length") or 0)
    except (TypeError, ValueError):
        clen = 0
    if clen > 2_500_000_000:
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
            # inventory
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
    (RAW / "signed_urls.json").mkdir(parents=True, exist_ok=True)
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
                    if z.getinfo(n).file_size > 60_000_000:
                        continue
                    try:
                        data = z.read(n)
                        out = idx_dir / n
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


def rank_and_pull_best(sel_rec: dict, owner: str, slug: str) -> dict:
    """Read manifest.csv, pick best circuit per task, extract them."""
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
        # Column sniffing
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
        if c_task and rows:
            tasks = {}
            for r in rows:
                tasks.setdefault(r.get(c_task, ""), []).append(r)
            rec["task_counts"] = {k: len(v) for k, v in tasks.items()}

            def num(r, c):
                if not c:
                    return None
                v = (r.get(c) or "").strip()
                if not v:
                    return None
                try:
                    return float(v)
                except ValueError:
                    return None

            for task, rs in tasks.items():
                if not task:
                    continue
                if task.lower().startswith("dqi"):
                    key = c_dqi_exp or c_dqi_zero or c_score
                    valid = [r for r in rs if num(r, key) is not None]
                    if key in (c_dqi_exp, c_dqi_zero):
                        valid.sort(key=lambda r: num(r, key))   # cost: lower better
                    else:
                        valid.sort(key=lambda r: -num(r, key))  # score: higher better
                else:
                    valid = [r for r in rs if num(r, c_score) is not None]
                    valid.sort(key=lambda r: -num(r, c_score))
                if valid:
                    best = valid[0]
                    picks[task] = {
                        "sha256": best.get(c_sha),
                        "path": best.get(c_path) if c_path else None,
                        "score": num(best, c_score),
                        "dqi_expected_cost": num(best, c_dqi_exp),
                        "row": {k: best.get(k) for k in
                                (c_sha, c_path, c_score, c_dqi_exp, c_dqi_zero,
                                 "author", "notebook_title", "source_notebook_url",
                                 "qubits", "toffoli_count", "cost")
                                if k and best.get(k)},
                    }
        rec["picks"] = picks
        # locate files inside the zip by sha12 prefix
        names = sel_rec.get("names_all") or []
        wanted = []
        for task, p in picks.items():
            sha = (p.get("sha256") or "").lower()
            sha12 = sha[:12]
            if not sha12:
                continue
            if task.lower().startswith("chem"):
                prefix = [n for n in names if f"/{sha12}" in n or n.startswith(f"circuits/chemistry/{sha12}")]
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
    # extract wanted
    if rec.get("wanted_files"):
        try:
            from remotezip import RemoteZip
            urls_path = ROOT / "materials" / "raw" / "signed_urls.json"
            signed = json.loads(urls_path.read_text())[f"{owner}/{slug}"]["url"]
            extracted = []
            with RemoteZip(signed) as z:
                for n in rec["wanted_files"]:
                    info = z.getinfo(n)
                    if info.file_size > 1_200_000_000:
                        extracted.append({"name": n, "skipped": "too big"})
                        continue
                    data = z.read(n)
                    out = RAW / "datasets" / owner / slug / n
                    out.parent.mkdir(parents=True, exist_ok=True)
                    out.write_bytes(data)
                    extracted.append({"name": n, "bytes": len(data),
                                      "sha256": hashlib.sha256(data).hexdigest()})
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
            # signed url?
            m = re.search(rb"https://storage\.googleapis\.com/[^\"'\s<>]+", body)
            if m:
                rec["signed_url_found"] = m.group(0).decode()[:300]
        except Exception as e:  # noqa: BLE001
            rec["error"] = repr(e)
        results.append(rec)
        log(f"output-probe {label}: {rec.get('status')} {rec.get('content_type')}")
        time.sleep(0.5)
    return results


def main() -> int:
    report: dict = {"started": datetime.now(timezone.utc).isoformat()}
    log("=== pulling notebook sources ===")
    report["sources"] = pull_sources()
    log("=== probing output endpoints ===")
    report["output_probes"] = probe_outputs()
    log("=== full dataset downloads ===")
    report["datasets_full"] = [download_full(o, s) for o, s in DATASETS_FULL]
    log("=== selective (remotezip) datasets ===")
    sels = []
    for o, s in DATASETS_SELECT:
        r = select_extract(o, s)
        if r.get("members") is not None:
            r2 = rank_and_pull_best(r, o, s)
            r.pop("names_all", None)  # keep report small
            r2.pop("names_all", None)
            r["ranking"] = r2
        sels.append(r)
        log(f"select {o}/{s}: members={r.get('members')} err={r.get('error', '-')}")
    report["datasets_select"] = sels
    report["finished"] = datetime.now(timezone.utc).isoformat()
    out = REP / "harvest2.json"
    out.write_text(json.dumps(report, indent=2, default=str))
    log(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
