#!/usr/bin/env python3
"""Probe anonymous download paths for VQCC materials from GitHub Actions.

Tests a battery of candidate URLs (Kaggle API, GCS, dataset endpoints) and
records status codes + redirect targets (signed GCS URLs are gold).
Also tries the r.jina.ai rendering proxy to capture full notebook sources.
Results are committed back to the PR branch.
"""
from __future__ import annotations

import json
import os
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "materials" / "probes"
OUT.mkdir(parents=True, exist_ok=True)

UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/131.0.0.0 Safari/537.36")
CTX = ssl.create_default_context()

OZERTUU = "ozertuu/google-quantum-ai-vqcc-33-62344-sota-apex"
GOODPJW = "goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62344"
KOZY = "kozykappa/vqcc-33-62344-where-the-frontier-is-tight"

CANDIDATES = [
    # (label, url, method)
    ("gcs_script_output_unsigned", f"https://storage.googleapis.com/kaggle-script-versions/377907652/output/submission.zip", "HEAD"),
    ("gcs_script_png_unsigned", f"https://storage.googleapis.com/kaggle-script-versions/377907652/output/sota_apex_dashboard.png", "HEAD"),
    ("kernels_output_api", f"https://www.kaggle.com/api/v1/kernels/output/{OZERTUU}", "GET"),
    ("kernels_output_api_filename", f"https://www.kaggle.com/api/v1/kernels/output/{OZERTUU}?fileName=submission.zip", "GET"),
    ("scripts_download", f"https://www.kaggle.com/api/v1/scripts/download/{OZERTUU}", "GET"),
    ("kernels_pull", f"https://www.kaggle.com/api/v1/kernels/pull/{OZERTUU}", "GET"),
    ("kernels_pull_slugonly", f"https://www.kaggle.com/api/v1/scripts/pull/{OZERTUU}", "GET"),
    ("dataset_download_hedge", "https://www.kaggle.com/api/v1/datasets/download/manwithacat/vqcc-apache-public-circuits", "GET"),
    ("dataset_download_starter", "https://www.kaggle.com/api/v1/datasets/download/sohier/verifiable-circuit-compilation-starter-kit", "GET"),
    ("dataset_download_aaron", "https://www.kaggle.com/api/v1/datasets/download/aaronflouro/vqcc-33-62172-bundle", "GET"),
    ("dataset_download_jackvd", "https://www.kaggle.com/api/v1/datasets/download/jackvd/dqi-dual-moment-decoder", "GET"),
    ("dataset_files_api", "https://www.kaggle.com/api/v1/datasets/list/manwithacat/vqcc-apache-public-circuits", "GET"),
    ("dataset_view_files", "https://www.kaggle.com/api/v1/datasets/view/manwithacat/vqcc-apache-public-circuits", "GET"),
    ("kernel_output_view", f"https://www.kaggle.com/code/{OZERTUU}/output", "GET"),
    ("competition_files", "https://www.kaggle.com/api/v1/competitions/data/list/google-verifiable-quantum-circuit-compilation", "GET"),
]


def probe(label: str, url: str, method: str) -> dict:
    rec: dict = {"label": label, "url": url, "method": method}
    req = urllib.request.Request(url, method=method, headers={
        "User-Agent": UA,
        "Accept": "*/*",
    })
    try:
        with urllib.request.urlopen(req, timeout=45, context=CTX) as resp:
            body = resp.read(2048) if method == "GET" else b""
            rec.update(status=resp.status, final_url=resp.geturl(),
                       content_type=resp.headers.get("Content-Type"),
                       content_length=resp.headers.get("Content-Length"),
                       body_head=body[:300].decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        loc = e.headers.get("Location")
        rec.update(status=e.code, location=loc,
                   content_type=e.headers.get("Content-Type"),
                   body_head=(e.read(300) if e.fp else b"").decode("utf-8", "replace"))
    except Exception as e:  # noqa: BLE001
        rec.update(error=repr(e))
    return rec


def curl_probe(label: str, url: str) -> dict:
    """curl gives us redirect chains and range support."""
    rec: dict = {"label": label, "url": url, "via": "curl"}
    r = subprocess.run(
        ["curl", "-sIL", "--max-time", "40", "-A", UA, url],
        capture_output=True, text=True)
    rec["head"] = r.stdout[:4000]
    rec["rc"] = r.returncode
    return rec


def jina_fetch(url: str, dest: Path) -> dict:
    rec: dict = {"url": url}
    r = subprocess.run(
        ["curl", "-s", "--max-time", "120", "-A", UA,
         f"https://r.jina.ai/{url}"],
        capture_output=True, text=True)
    rec["rc"] = r.returncode
    rec["bytes"] = len(r.stdout)
    if r.stdout:
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(r.stdout)
        rec["saved"] = str(dest.relative_to(ROOT))
    else:
        rec["err"] = r.stderr[:500]
    return rec


def main() -> int:
    results: dict = {"started": datetime.now(timezone.utc).isoformat(),
                     "kaggle_user_set": bool(os.environ.get("KAGGLE_USERNAME")),
                     "probes": []}
    for label, url, method in CANDIDATES:
        rec = probe(label, url, method)
        results["probes"].append(rec)
        print(f"{label}: {rec.get('status', rec.get('error'))} "
              f"{rec.get('content_type', '')} len={rec.get('content_length')}", flush=True)
        time.sleep(0.5)

    # curl redirect chains for the most promising endpoints
    for label, url in [
        ("curl_dataset_hedge", "https://www.kaggle.com/api/v1/datasets/download/manwithacat/vqcc-apache-public-circuits"),
        ("curl_kernels_output", f"https://www.kaggle.com/api/v1/kernels/output/{OZERTUU}"),
        ("curl_gcs_unsigned", "https://storage.googleapis.com/kaggle-script-versions/377907652/output/submission.zip"),
    ]:
        results["probes"].append(curl_probe(label, url))

    # r.jina.ai rendering of the top-10 notebook pages (source capture)
    results["jina"] = []
    notebooks = [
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
    for user, slug in notebooks:
        dest = OUT / "jina" / user / f"{slug}.md"
        rec = jina_fetch(f"https://www.kaggle.com/code/{user}/{slug}", dest)
        rec["user"], rec["slug"] = user, slug
        results["jina"].append(rec)
        print(f"jina {user}/{slug}: rc={rec['rc']} bytes={rec['bytes']}", flush=True)
        time.sleep(2)

    results["finished"] = datetime.now(timezone.utc).isoformat()
    (OUT / "download_probe.json").write_text(json.dumps(results, indent=2))
    print("wrote", OUT / "download_probe.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
