#!/usr/bin/env python3
"""
Probe Kaggle credential availability and attempt to list & download:
1. Competition metadata and files for `google-verifiable-quantum-circuit-compilation` (competitionId=161954)
2. Top 10 highest-scoring public kernels (notebooks/scripts, outputs, logs, metadata)
"""

import json
import os
import pathlib
import re
import subprocess
import sys
import urllib.parse
import requests

COMP_SLUG = "google-verifiable-quantum-circuit-compilation"
COMP_ID = 161954
OUT_DIR = pathlib.Path("kaggle_downloads")


def check_env():
    keys = ["KAGGLE_USERNAME", "KAGGLE_KEY", "KAGGLE_API_TOKEN", "KAGGLE_TOKEN"]
    status = {k: bool(os.environ.get(k)) for k in keys}
    print("Credential presence check:", json.dumps(status))
    return status


def run_cmd(cmd):
    print(f"+ {' '.join(cmd)}")
    p = subprocess.run(cmd, capture_output=True, text=True)
    print(f"  exit={p.returncode}")
    if p.stdout:
        print("  stdout:", p.stdout[:4000])
    if p.stderr:
        print("  stderr:", p.stderr[:4000])
    return p


def try_kaggle_cli(status):
    if status.get("KAGGLE_USERNAME") and status.get("KAGGLE_KEY"):
        kaggle_dir = pathlib.Path.home() / ".kaggle"
        kaggle_dir.mkdir(parents=True, exist_ok=True)
        (kaggle_dir / "kaggle.json").write_text(
            json.dumps({
                "username": os.environ["KAGGLE_USERNAME"],
                "key": os.environ["KAGGLE_KEY"],
            })
        )
        os.chmod(kaggle_dir / "kaggle.json", 0o600)
        print("Configured ~/.kaggle/kaggle.json from secrets.")
    elif status.get("KAGGLE_API_TOKEN"):
        print("KAGGLE_API_TOKEN is set.")
    else:
        print("No Kaggle credentials found in environment secrets.")

    (OUT_DIR / "cli").mkdir(parents=True, exist_ok=True)
    p = run_cmd([
        "kaggle", "kernels", "list",
        "--competition", COMP_SLUG,
        "--sort-by", "scoreDescending",
        "--page-size", "20",
        "--csv",
    ])
    if p.returncode == 0:
        (OUT_DIR / "cli" / "kernels_list.csv").write_text(p.stdout)
    p2 = run_cmd([
        "kaggle", "competitions", "files",
        "-c", COMP_SLUG,
        "--csv",
    ])
    if p2.returncode == 0:
        (OUT_DIR / "cli" / "competition_files.csv").write_text(p2.stdout)
    return p.returncode == 0


def get_kaggle_web_session():
    s = requests.Session()
    s.headers.update({
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    })
    url = f"https://www.kaggle.com/competitions/{COMP_SLUG}/code?competitionId={COMP_ID}&sortBy=scoreDescending&excludeNonAccessedDatasources=true"
    r = s.get(url, timeout=30)
    print(f"GET {url} -> status={r.status_code}, len={len(r.text)}")
    print("Cookies:", list(s.cookies.keys()))
    xsrf = s.cookies.get("XSRF-TOKEN")
    if xsrf:
        s.headers["X-XSRF-TOKEN"] = urllib.parse.unquote(xsrf)
        print("Captured XSRF-TOKEN cookie.")

    # Extract embedded Kaggle.State.push blobs
    pushes = re.findall(r"Kaggle\.State\.push\((\{.*?\})\);", r.text, flags=re.DOTALL)
    print(f"Found {len(pushes)} Kaggle.State.push blobs in HTML")
    for i, blob in enumerate(pushes[:5]):
        (OUT_DIR / f"state_push_{i}.json").write_text(blob[:200000])
        print(f"  state_push_{i} len={len(blob)} preview={blob[:300]}")
    return s, r.text


def try_internal_api(s):
    (OUT_DIR / "api_probes").mkdir(parents=True, exist_ok=True)
    s.headers["Accept"] = "application/json, text/plain, */*"

    v1_urls = [
        f"https://www.kaggle.com/api/v1/kernels/list?competition={COMP_SLUG}&sortBy=scoreDescending&pageSize=20",
        f"https://www.kaggle.com/api/v1/competitions/data/list/{COMP_SLUG}",
    ]
    for u in v1_urls:
        try:
            r = s.get(u, timeout=30)
            print(f"GET {u} -> {r.status_code} ({len(r.text)} bytes)")
            print("  preview:", r.text[:400])
            name = re.sub(r"[^a-zA-Z0-9._-]+", "_", u)[:80]
            (OUT_DIR / "api_probes" / f"{name}.txt").write_text(r.text[:200000])
        except Exception as e:
            print(f"GET {u} error: {e}")

    internal_endpoints = [
        (
            "list_kernels",
            "https://www.kaggle.com/api/i/kernels.KernelsService/ListKernels",
            {
                "competitionId": COMP_ID,
                "sortBy": "SCORE_DESCENDING",
                "pageSize": 20,
                "excludeNonAccessedDatasources": True,
            },
        ),
        (
            "get_competition",
            "https://www.kaggle.com/api/i/competitions.CompetitionService/GetCompetition",
            {"competitionName": COMP_SLUG},
        ),
        (
            "list_data_files",
            "https://www.kaggle.com/api/i/competitions.CompetitionService/ListDataFiles",
            {"competitionId": COMP_ID},
        ),
    ]
    for name, url, payload in internal_endpoints:
        try:
            r = s.post(url, json=payload, timeout=30)
            print(f"POST {url} -> {r.status_code} ({len(r.text)} bytes)")
            print("  preview:", r.text[:600])
            (OUT_DIR / "api_probes" / f"{name}.json").write_text(r.text[:500000])
        except Exception as e:
            print(f"POST {url} error: {e}")


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    status = check_env()
    cli_ok = try_kaggle_cli(status)
    print(f"CLI list success: {cli_ok}")
    s, html = get_kaggle_web_session()
    try_internal_api(s)


if __name__ == "__main__":
    main()
