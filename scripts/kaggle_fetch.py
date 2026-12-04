#!/usr/bin/env python3
"""
Probe Kaggle credentials/connectivity and download the top 10 highest-scoring
notebooks (source code, metadata, input/output listings/files, logs) from:
https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/code?competitionId=161954&sortBy=scoreDescending&excludeNonAccessedDatasources=true
"""

import json
import os
import re
import subprocess
import sys
import traceback
from pathlib import Path
from urllib.parse import quote

import requests

COMPETITION_SLUG = "google-verifiable-quantum-circuit-compilation"
COMPETITION_ID = 161954
TARGET_URL = (
    f"https://www.kaggle.com/competitions/{COMPETITION_SLUG}/code"
    f"?competitionId={COMPETITION_ID}&sortBy=scoreDescending&excludeNonAccessedDatasources=true"
)
OUT_DIR = Path("data/top10_kernels")


def check_credentials() -> dict:
    info = {
        "has_kaggle_username": bool(os.environ.get("KAGGLE_USERNAME")),
        "has_kaggle_key": bool(os.environ.get("KAGGLE_KEY")),
        "has_kaggle_api_token": bool(os.environ.get("KAGGLE_API_TOKEN")),
        "has_kaggle_json": bool(os.environ.get("KAGGLE_JSON")),
    }
    kaggle_dir = Path.home() / ".kaggle"
    kaggle_dir.mkdir(parents=True, exist_ok=True)
    if os.environ.get("KAGGLE_JSON"):
        p = kaggle_dir / "kaggle.json"
        p.write_text(os.environ["KAGGLE_JSON"])
        p.chmod(0o600)
        info["configured_from"] = "KAGGLE_JSON"
    elif info["has_kaggle_username"] and info["has_kaggle_key"]:
        p = kaggle_dir / "kaggle.json"
        p.write_text(
            json.dumps(
                {
                    "username": os.environ["KAGGLE_USERNAME"],
                    "key": os.environ["KAGGLE_KEY"],
                }
            )
        )
        p.chmod(0o600)
        info["configured_from"] = "KAGGLE_USERNAME+KAGGLE_KEY"
    if info["has_kaggle_api_token"]:
        p = kaggle_dir / "access_token"
        p.write_text(os.environ["KAGGLE_API_TOKEN"].strip())
        p.chmod(0o600)
        info["configured_token"] = True
    return info


def run_cmd(cmd: list[str], timeout: int = 120) -> dict:
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return {
            "cmd": cmd,
            "returncode": res.returncode,
            "stdout": res.stdout[:10000],
            "stderr": res.stderr[:10000],
        }
    except Exception as e:
        return {"cmd": cmd, "returncode": -1, "error": str(e)}


def make_kaggle_web_session() -> tuple[requests.Session, str]:
    s = requests.Session()
    s.headers.update(
        {
            "User-Agent": (
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
            ),
            "Accept-Language": "en-US,en;q=0.9",
        }
    )
    r = s.get(TARGET_URL, timeout=30)
    xsrf = s.cookies.get("XSRF-TOKEN", "")
    if not xsrf:
        r2 = s.get("https://www.kaggle.com/", timeout=30)
        xsrf = s.cookies.get("XSRF-TOKEN", "")
    return s, xsrf


def probe_web_api(s: requests.Session, xsrf: str) -> dict:
    headers = {
        "x-xsrf-token": xsrf,
        "content-type": "application/json",
        "origin": "https://www.kaggle.com",
        "referer": TARGET_URL,
    }
    # Try ListKernels with different likely field names
    payloads = [
        {
            "kernelFilterCriteria": {
                "competitionId": COMPETITION_ID,
                "listRequestType": "LIST_REQUEST_TYPE_COMPETITION",
                "excludeNonAccessedDatasources": True,
                "sortBy": "SORT_BY_SCORE_DESCENDING",
                "pageSize": 20,
            }
        },
        {
            "competitionId": COMPETITION_ID,
            "sortBy": "scoreDescending",
            "excludeNonAccessedDatasources": True,
            "pageSize": 20,
        },
    ]
    results = []
    for idx, payload in enumerate(payloads):
        try:
            resp = s.post(
                "https://www.kaggle.com/api/i/kernels.KernelsService/ListKernels",
                headers=headers,
                json=payload,
                timeout=30,
            )
            results.append(
                {
                    "attempt": idx,
                    "status_code": resp.status_code,
                    "text_preview": resp.text[:3000],
                }
            )
        except Exception as e:
            results.append({"attempt": idx, "error": str(e)})
    return {"xsrf_present": bool(xsrf), "list_kernels_attempts": results}


def fetch_via_playwright() -> dict:
    """Use headless Chromium via playwright to load the exact Kaggle code listing page,
    intercept the ListKernels API response, and extract top 10 kernels."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return {"error": "playwright not installed"}

    captured_responses = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
            )
        )
        page = context.new_page()

        def handle_response(resp):
            url = resp.url
            if "ListKernels" in url or "kernels" in url.lower():
                try:
                    ct = resp.headers.get("content-type", "")
                    if "json" in ct:
                        captured_responses.append(
                            {
                                "url": url,
                                "status": resp.status,
                                "req_post_data": resp.request.post_data,
                                "body": resp.json(),
                            }
                        )
                except Exception:
                    pass

        page.on("response", handle_response)
        page.goto(TARGET_URL, wait_until="networkidle", timeout=60000)
        page.wait_for_timeout(4000)
        title = page.title()
        html_len = len(page.content())
        links = page.eval_on_selector_all(
            "a[href*='/code/']",
            "els => els.map(e => ({href: e.getAttribute('href'), text: e.innerText.trim()}))",
        )
        cookies = context.cookies()
        browser.close()

    return {
        "title": title,
        "html_len": html_len,
        "captured_count": len(captured_responses),
        "captured_responses": captured_responses,
        "code_links": links[:40],
        "cookie_names": [c["name"] for c in cookies],
    }


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    report = {}

    cred_info = check_credentials()
    report["credentials"] = cred_info
    print("Credentials status:", json.dumps(cred_info))

    # 1. Test kaggle CLI
    report["kaggle_cli_version"] = run_cmd(["kaggle", "--version"])
    report["kaggle_cli_kernels_list"] = run_cmd(
        [
            "kaggle",
            "kernels",
            "list",
            "--competition",
            COMPETITION_SLUG,
            "--sort-by",
            "scoreDescending",
            "--page-size",
            "20",
            "-v",
        ]
    )
    report["kaggle_cli_comp_files"] = run_cmd(
        ["kaggle", "competitions", "files", "-c", COMPETITION_SLUG]
    )

    # 2. Test v1 REST API directly (public vs auth)
    for url in [
        f"https://www.kaggle.com/api/v1/kernels/list?competition={COMPETITION_SLUG}&sortBy=scoreDescending&pageSize=20",
        f"https://www.kaggle.com/api/v1/competitions/data/list/{COMPETITION_SLUG}",
    ]:
        try:
            r = requests.get(url, timeout=30)
            report[f"v1_unauth_{url.split('/')[-1][:30]}"] = {
                "status": r.status_code,
                "text": r.text[:2000],
            }
        except Exception as e:
            report[f"v1_unauth_{url.split('/')[-1][:30]}"] = {"error": str(e)}

    # 3. Probe web API
    try:
        s, xsrf = make_kaggle_web_session()
        report["web_api_probe"] = probe_web_api(s, xsrf)
    except Exception as e:
        report["web_api_probe"] = {"error": str(e), "trace": traceback.format_exc()}

    # 4. Playwright probe to see exact network requests & rendered page
    try:
        pw_res = fetch_via_playwright()
        report["playwright_probe"] = {
            k: v for k, v in pw_res.items() if k != "captured_responses"
        }
        if pw_res.get("captured_responses"):
            (OUT_DIR / "playwright_captured.json").write_text(
                json.dumps(pw_res["captured_responses"], indent=2)
            )
            report["playwright_probe"]["saved_captured"] = True
    except Exception as e:
        report["playwright_probe"] = {"error": str(e), "trace": traceback.format_exc()}

    (OUT_DIR / "probe_report.json").write_text(json.dumps(report, indent=2))
    print("Probe complete. Summary:")
    print(json.dumps(
        {
            "credentials": report["credentials"],
            "cli_kernels_rc": report["kaggle_cli_kernels_list"]["returncode"],
            "cli_comp_rc": report["kaggle_cli_comp_files"]["returncode"],
            "pw_keys": report.get("playwright_probe", {}),
        },
        indent=2,
    ))


if __name__ == "__main__":
    main()
