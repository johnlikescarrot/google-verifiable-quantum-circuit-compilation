#!/usr/bin/env python3
"""
Second-pass probe:
1. Ensure `six` is installed so `kaggle` CLI runs and shows exact API responses.
2. Check if /api/v1/kernels/list works with API User-Agent (without browser UA / recaptcha).
3. Save HTML of web_code_page.html so we can inspect what Kaggle returned to GitHub Actions IP.
"""

import json
import os
import pathlib
import subprocess
import requests

COMP_SLUG = "google-verifiable-quantum-circuit-compilation"
COMP_ID = 161954
OUT_DIR = pathlib.Path("kaggle_downloads")


def run_cmd(cmd):
    print(f"+ {' '.join(cmd)}")
    p = subprocess.run(cmd, capture_output=True, text=True)
    print(f"  exit={p.returncode}")
    if p.stdout:
        print("  stdout:", p.stdout[:2000])
    if p.stderr:
        print("  stderr:", p.stderr[:2000])
    return p


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "api_probes").mkdir(parents=True, exist_ok=True)

    # 1. Test kaggle CLI directly (unauthenticated)
    run_cmd([
        "kaggle", "kernels", "list",
        "--competition", COMP_SLUG,
        "--sort-by", "scoreDescending",
        "--page-size", "20",
        "--csv",
    ])
    run_cmd(["kaggle", "competitions", "files", "-c", COMP_SLUG, "--csv"])

    # 2. Test /api/v1/kernels/list with default python-requests UA (no browser UA)
    s = requests.Session()
    for name, url in [
        ("v1_kernels_list_default_ua", f"https://www.kaggle.com/api/v1/kernels/list?competition={COMP_SLUG}&sortBy=scoreDescending&pageSize=20"),
        ("v1_comp_data_default_ua", f"https://www.kaggle.com/api/v1/competitions/data/list/{COMP_SLUG}"),
        ("web_code_page", f"https://www.kaggle.com/competitions/{COMP_SLUG}/code?competitionId={COMP_ID}&sortBy=scoreDescending&excludeNonAccessedDatasources=true"),
    ]:
        try:
            r = s.get(url, timeout=30)
            print(f"GET {name} -> {r.status_code} ({len(r.text)} bytes)")
            print("  preview:", r.text[:400].replace("\n", " "))
            (OUT_DIR / "api_probes" / f"{name}.txt").write_text(r.text[:200000])
        except Exception as e:
            print(f"GET {name} error: {e}")


if __name__ == "__main__":
    main()
