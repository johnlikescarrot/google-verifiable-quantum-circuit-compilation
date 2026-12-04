#!/usr/bin/env python3
"""
Download the top 10 highest-scoring code submissions (notebooks, inputs/outputs, logs,
metadata) from Kaggle's google-verifiable-quantum-circuit-compilation competition,
as well as competition metadata/files if credentials are available.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests

COMPETITION_SLUG = "google-verifiable-quantum-circuit-compilation"
COMPETITION_ID = 161954
TARGET_URL = (
    f"https://www.kaggle.com/competitions/{COMPETITION_SLUG}/code"
    f"?competitionId={COMPETITION_ID}&sortBy=scoreDescending&excludeNonAccessedDatasources=true"
)

OUT_ROOT = Path("data/kaggle_top10")
COMP_ROOT = Path("data/competition")


def check_env_secrets() -> Dict[str, Any]:
    info = {}
    for key in ["KAGGLE_USERNAME", "KAGGLE_KEY", "KAGGLE_API_TOKEN"]:
        val = os.environ.get(key, "")
        info[key] = {"present": bool(val), "length": len(val)}
    print("Environment secret status:", json.dumps(info))

    kaggle_dir = Path.home() / ".kaggle"
    kaggle_json = kaggle_dir / "kaggle.json"
    username = os.environ.get("KAGGLE_USERNAME", "").strip()
    key = os.environ.get("KAGGLE_KEY", "").strip()
    api_token = os.environ.get("KAGGLE_API_TOKEN", "").strip()

    if username and key:
        kaggle_dir.mkdir(parents=True, exist_ok=True)
        kaggle_json.write_text(json.dumps({"username": username, "key": key}))
        os.chmod(kaggle_json, 0o600)
        info["auth_mode"] = "username_and_key"
    elif api_token:
        # Check if api_token is JSON {"username":..., "key":...} or raw token
        if api_token.startswith("{"):
            try:
                parsed = json.loads(api_token)
                if "username" in parsed and "key" in parsed:
                    kaggle_dir.mkdir(parents=True, exist_ok=True)
                    kaggle_json.write_text(json.dumps(parsed))
                    os.chmod(kaggle_json, 0o600)
                    os.environ["KAGGLE_USERNAME"] = parsed["username"]
                    os.environ["KAGGLE_KEY"] = parsed["key"]
                    info["auth_mode"] = "api_token_json"
            except Exception as e:
                info["api_token_parse_error"] = str(e)
        else:
            info["auth_mode"] = "api_token_env"
    else:
        info["auth_mode"] = "none"

    return info


def run_cmd(cmd: List[str], timeout: int = 180) -> Dict[str, Any]:
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return {
            "cmd": cmd,
            "returncode": proc.returncode,
            "stdout": proc.stdout[-4000:],
            "stderr": proc.stderr[-4000:],
        }
    except Exception as e:
        return {"cmd": cmd, "returncode": -1, "stdout": "", "stderr": str(e)}


def fetch_top10_via_playwright() -> Dict[str, Any]:
    """Use Playwright to load the exact Kaggle code listing URL and intercept ListKernels JSON + DOM."""
    result: Dict[str, Any] = {"kernels": [], "intercepted_responses": [], "dom_cards": [], "error": None}
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:
        result["error"] = f"playwright import failed: {e}"
        return result

    intercepted = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
                ),
                viewport={"width": 1440, "height": 900},
            )
            page = context.new_page()

            def on_response(resp):
                url = resp.url
                if any(
                    k in url
                    for k in [
                        "ListKernels",
                        "kernels",
                        "SearchKernels",
                        "GetKernel",
                        "GetCompetition",
                    ]
                ):
                    if resp.status == 200:
                        ct = resp.headers.get("content-type", "")
                        if "json" in ct or "application/json" in ct:
                            try:
                                data = resp.json()
                                intercepted.append({"url": url, "data": data})
                            except Exception:
                                pass

            page.on("response", on_response)
            page.goto(TARGET_URL, wait_until="networkidle", timeout=90000)
            page.wait_for_timeout(5000)

            # Scroll down a little to ensure cards render
            for _ in range(3):
                page.mouse.wheel(0, 1200)
                page.wait_for_timeout(1200)

            dom_cards = page.evaluate(
                """() => {
                const links = Array.from(document.querySelectorAll('a[href*="/code/"]'));
                const seen = new Set();
                const items = [];
                for (const a of links) {
                    const href = a.getAttribute('href') || '';
                    const m = href.match(/^\\/code\\/([^\\/?#]+\\/[^\\/?#]+)/);
                    if (!m) continue;
                    const ref = m[1];
                    if (seen.has(ref)) continue;
                    seen.add(ref);
                    const card = a.closest('li, div[role="listitem"], div[data-testid]') || a.parentElement?.parentElement;
                    const text = card ? card.innerText : a.innerText;
                    items.push({ ref, href, text });
                }
                return items;
            }"""
            )
            result["dom_cards"] = dom_cards[:30]
            result["page_title"] = page.title()
            browser.close()
    except Exception as e:
        result["error"] = f"playwright run failed: {e}"

    result["intercepted_responses"] = intercepted

    # Parse kernels from intercepted ListKernels JSON
    kernels: List[Dict[str, Any]] = []
    for entry in intercepted:
        data = entry.get("data", {})
        if not isinstance(data, dict):
            continue
        items = data.get("kernels") or data.get("items") or []
        if isinstance(items, list) and items:
            for item in items:
                if not isinstance(item, dict):
                    continue
                ref = item.get("ref") or ""
                url_path = item.get("scriptUrl") or item.get("url") or ""
                if not ref and "/code/" in url_path:
                    ref = url_path.split("/code/", 1)[1].strip("/")
                if not ref:
                    author = item.get("author", {}).get("userName") or item.get("authorUserName") or ""
                    slug = item.get("slug") or item.get("currentUrlSlug") or ""
                    if author and slug:
                        ref = f"{author}/{slug}"
                if ref:
                    kernels.append(
                        {
                            "ref": ref,
                            "title": item.get("title"),
                            "author": (item.get("author") or {}).get("displayName")
                            or (item.get("author") or {}).get("userName")
                            or item.get("authorUserName"),
                            "score": item.get("bestPublicScore")
                            or item.get("publicScore")
                            or item.get("score"),
                            "totalVotes": item.get("totalVotes"),
                            "totalComments": item.get("totalComments"),
                            "language": item.get("language") or item.get("languageName"),
                            "scriptVersionId": item.get("currentVersionNumber")
                            or item.get("scriptVersionId"),
                            "raw_keys": list(item.keys()),
                            "raw": item,
                        }
                    )
    # Deduplicate preserving order
    seen_refs = set()
    deduped = []
    for k in kernels:
        if k["ref"] not in seen_refs:
            seen_refs.add(k["ref"])
            deduped.append(k)
    result["kernels"] = deduped
    return result


def fetch_top10_via_kaggle_api() -> Dict[str, Any]:
    """Query Kaggle public API / CLI for kernels list."""
    out: Dict[str, Any] = {"cli": None, "rest": None, "internal": None}
    cli_res = run_cmd(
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
    out["cli"] = cli_res

    # Direct REST call to /api/v1/kernels/list
    try:
        r = requests.get(
            "https://www.kaggle.com/api/v1/kernels/list",
            params={
                "competition": COMPETITION_SLUG,
                "sortBy": "scoreDescending",
                "pageSize": 20,
            },
            timeout=30,
        )
        out["rest"] = {
            "status_code": r.status_code,
            "body": r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text[:2000],
        }
    except Exception as e:
        out["rest"] = {"error": str(e)}

    return out


def fetch_kernel_logs_via_web(kernel_ref: str, dest_dir: Path) -> Dict[str, Any]:
    """Try fetching notebook page/log details via Playwright or Kaggle internal API."""
    info: Dict[str, Any] = {"ref": kernel_ref, "status": "not_attempted", "files": []}
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:
        info["status"] = f"playwright_missing: {e}"
        return info

    captured_json = []
    log_texts = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
                )
            )
            page = context.new_page()

            def on_response(resp):
                url = resp.url
                if resp.status == 200 and any(
                    k in url
                    for k in [
                        "GetKernel",
                        "KernelVersion",
                        "ListKernelOutput",
                        "GetKernelRunLog",
                        "Log",
                        "DataSources",
                        "GetDatasources",
                    ]
                ):
                    ct = resp.headers.get("content-type", "")
                    if "json" in ct or "text" in ct:
                        try:
                            txt = resp.text()
                            captured_json.append({"url": url, "text": txt[:500000]})
                        except Exception:
                            pass

            page.on("response", on_response)
            base_url = f"https://www.kaggle.com/code/{kernel_ref}"
            page.goto(base_url, wait_until="networkidle", timeout=60000)
            page.wait_for_timeout(3000)

            # Try clicking Logs tab if present
            for tab_name in ["Logs", "Log", "Output", "Input"]:
                try:
                    locator = page.get_by_role("tab", name=re.compile(f"^{tab_name}$", re.I))
                    if locator.count() > 0:
                        locator.first.click()
                        page.wait_for_timeout(2000)
                        body_txt = page.evaluate("() => document.body.innerText")
                        log_texts.append({"tab": tab_name, "text": body_txt[:200000]})
                except Exception:
                    pass

            browser.close()

        web_dir = dest_dir / "web_capture"
        web_dir.mkdir(parents=True, exist_ok=True)
        if captured_json:
            (web_dir / "captured_api.json").write_text(json.dumps(captured_json, indent=2))
            info["files"].append(str(web_dir / "captured_api.json"))
        if log_texts:
            (web_dir / "tabs_text.json").write_text(json.dumps(log_texts, indent=2))
            info["files"].append(str(web_dir / "tabs_text.json"))
        info["status"] = "ok"
    except Exception as e:
        info["status"] = f"error: {e}"
    return info


def download_kernel_bundle(rank: int, kernel_info: Dict[str, Any]) -> Dict[str, Any]:
    ref = kernel_info["ref"]
    safe_name = f"{rank:02d}_{ref.replace('/', '__')}"
    kdir = OUT_ROOT / "kernels" / safe_name
    code_dir = kdir / "code"
    output_dir = kdir / "output"
    inputs_dir = kdir / "inputs"
    logs_dir = kdir / "logs"
    for d in [code_dir, output_dir, inputs_dir, logs_dir]:
        d.mkdir(parents=True, exist_ok=True)

    summary: Dict[str, Any] = {
        "rank": rank,
        "ref": ref,
        "title": kernel_info.get("title"),
        "author": kernel_info.get("author"),
        "score": kernel_info.get("score"),
        "pull": None,
        "output": None,
        "status_api": None,
        "web_logs": None,
        "metadata": None,
        "datasources_downloaded": [],
        "code_files": [],
        "output_files": [],
    }

    # 1. Pull source code + metadata via kaggle CLI
    pull_res = run_cmd(["kaggle", "kernels", "pull", ref, "-p", str(code_dir), "-m"], timeout=120)
    summary["pull"] = pull_res

    # Fallback: unauthenticated / authenticated HTTP pull via /api/v1/kernels/pull
    if pull_res["returncode"] != 0:
        try:
            owner, slug = ref.split("/", 1)
            r = requests.get(
                "https://www.kaggle.com/api/v1/kernels/pull",
                params={"userName": owner, "kernelSlug": slug},
                timeout=60,
            )
            (logs_dir / "http_pull_response.txt").write_text(
                f"status={r.status_code}\n{r.text[:10000]}"
            )
            if r.status_code == 200:
                data = r.json()
                (code_dir / "api_pull.json").write_text(json.dumps(data, indent=2))
                blob = data.get("blob") or {}
                source = blob.get("source")
                if source:
                    ext = ".ipynb" if blob.get("kernelType") == "notebook" else ".py"
                    (code_dir / f"{slug}{ext}").write_text(source)
                meta = data.get("metadata")
                if meta:
                    (code_dir / "kernel-metadata.json").write_text(json.dumps(meta, indent=2))
        except Exception as e:
            summary["http_pull_error"] = str(e)

    # 2. Download kernel outputs via kaggle CLI
    out_res = run_cmd(["kaggle", "kernels", "output", ref, "-p", str(output_dir)], timeout=300)
    summary["output"] = out_res

    # 3. Kernel status via kaggle CLI
    stat_res = run_cmd(["kaggle", "kernels", "status", ref], timeout=60)
    summary["status_api"] = stat_res

    # 4. Web capture for logs & API responses (including output/input metadata & logs)
    summary["web_logs"] = fetch_kernel_logs_via_web(ref, logs_dir)

    # 5. Parse kernel-metadata.json if present and inspect referenced datasources
    meta_path = code_dir / "kernel-metadata.json"
    if meta_path.exists():
        try:
            meta = json.loads(meta_path.read_text())
            summary["metadata"] = meta
            for ds_ref in meta.get("dataset_sources", []):
                ds_safe = ds_ref.replace("/", "__")
                ds_dir = OUT_ROOT / "shared_datasources" / "datasets" / ds_safe
                if not ds_dir.exists():
                    ds_dir.mkdir(parents=True, exist_ok=True)
                    # Check dataset files first so we don't blindly download gigabytes
                    files_res = run_cmd(["kaggle", "datasets", "files", ds_ref, "-v"], timeout=60)
                    (ds_dir / "_files_list.txt").write_text(
                        json.dumps(files_res, indent=2)
                    )
                    # Download dataset (with unzip)
                    dl_res = run_cmd(
                        ["kaggle", "datasets", "download", "-d", ds_ref, "-p", str(ds_dir), "--unzip"],
                        timeout=300,
                    )
                    (ds_dir / "_download_log.json").write_text(json.dumps(dl_res, indent=2))
                summary["datasources_downloaded"].append({"type": "dataset", "ref": ds_ref, "dir": str(ds_dir)})

            for k_ref in meta.get("kernel_sources", []):
                k_safe = k_ref.replace("/", "__")
                ks_dir = OUT_ROOT / "shared_datasources" / "kernels" / k_safe
                if not ks_dir.exists():
                    (ks_dir / "code").mkdir(parents=True, exist_ok=True)
                    (ks_dir / "output").mkdir(parents=True, exist_ok=True)
                    p_res = run_cmd(["kaggle", "kernels", "pull", k_ref, "-p", str(ks_dir / "code"), "-m"], timeout=120)
                    o_res = run_cmd(["kaggle", "kernels", "output", k_ref, "-p", str(ks_dir / "output")], timeout=300)
                    (ks_dir / "_download_log.json").write_text(
                        json.dumps({"pull": p_res, "output": o_res}, indent=2)
                    )
                summary["datasources_downloaded"].append({"type": "kernel", "ref": k_ref, "dir": str(ks_dir)})
        except Exception as e:
            summary["metadata_error"] = str(e)

    # Record file inventory and sizes
    for f in sorted(code_dir.rglob("*")):
        if f.is_file():
            summary["code_files"].append({"path": str(f), "size": f.stat().st_size})
    for f in sorted(output_dir.rglob("*")):
        if f.is_file():
            summary["output_files"].append({"path": str(f), "size": f.stat().st_size})

    (kdir / "kernel_summary.json").write_text(json.dumps(summary, indent=2))
    return summary


def download_competition_files() -> Dict[str, Any]:
    COMP_ROOT.mkdir(parents=True, exist_ok=True)
    files_res = run_cmd(["kaggle", "competitions", "files", "-c", COMPETITION_SLUG, "-v"], timeout=60)
    (COMP_ROOT / "competition_files.json").write_text(json.dumps(files_res, indent=2))

    dl_res = run_cmd(
        ["kaggle", "competitions", "download", "-c", COMPETITION_SLUG, "-p", str(COMP_ROOT)],
        timeout=300,
    )
    zip_path = COMP_ROOT / f"{COMPETITION_SLUG}.zip"
    unzipped = False
    if zip_path.exists():
        extract_dir = COMP_ROOT / "extracted"
        extract_dir.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(extract_dir)
        unzipped = True
    return {"files_list": files_res, "download": dl_res, "unzipped": unzipped}


def main() -> int:
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    env_info = check_env_secrets()
    (OUT_ROOT / "env_status.json").write_text(json.dumps(env_info, indent=2))

    print("=== Step 1: Downloading competition files (if authorized) ===")
    comp_res = download_competition_files()
    (OUT_ROOT / "competition_download.json").write_text(json.dumps(comp_res, indent=2))

    print("=== Step 2: Discovering top 10 highest-scoring kernels ===")
    pw_res = fetch_top10_via_playwright()
    api_res = fetch_top10_via_kaggle_api()
    (OUT_ROOT / "discovery_playwright.json").write_text(
        json.dumps(
            {
                "error": pw_res.get("error"),
                "page_title": pw_res.get("page_title"),
                "dom_cards": pw_res.get("dom_cards"),
                "kernels_count": len(pw_res.get("kernels", [])),
                "kernels": pw_res.get("kernels", [])[:20],
            },
            indent=2,
        )
    )
    (OUT_ROOT / "discovery_kaggle_api.json").write_text(json.dumps(api_res, indent=2))

    kernels = pw_res.get("kernels", [])
    # Fallback to DOM cards if intercepted JSON was empty
    if not kernels and pw_res.get("dom_cards"):
        for card in pw_res["dom_cards"]:
            kernels.append({"ref": card["ref"], "title": card.get("text", "").splitlines()[0] if card.get("text") else card["ref"], "score": None})

    # Fallback to Kaggle REST/CLI if playwright found nothing
    if not kernels and isinstance(api_res.get("rest"), dict):
        body = api_res["rest"].get("body")
        if isinstance(body, list):
            for item in body:
                if isinstance(item, dict) and item.get("ref"):
                    kernels.append(
                        {
                            "ref": item["ref"],
                            "title": item.get("title"),
                            "author": item.get("author"),
                            "score": None,
                        }
                    )

    top10 = kernels[:10]
    print(f"Found {len(kernels)} candidate kernels; processing top {len(top10)}")

    summaries = []
    for idx, k in enumerate(top10, start=1):
        print(f"--- [{idx}/10] Downloading {k['ref']} (score={k.get('score')}) ---")
        summaries.append(download_kernel_bundle(idx, k))

    # Build concise report
    lines = [
        "# Top 10 Kaggle Public Code Submissions Report",
        "",
        f"- Competition: `{COMPETITION_SLUG}` (ID `{COMPETITION_ID}`)",
        f"- Source URL: {TARGET_URL}",
        f"- Auth status: `{env_info.get('auth_mode')}` (KAGGLE_USERNAME present={env_info['KAGGLE_USERNAME']['present']}, KAGGLE_KEY present={env_info['KAGGLE_KEY']['present']}, KAGGLE_API_TOKEN present={env_info['KAGGLE_API_TOKEN']['present']})",
        f"- Competition download unzipped: `{comp_res.get('unzipped')}`",
        "",
        "## Discovered Top 10 Submissions",
        "",
        "| Rank | Kernel Ref | Score | Title | Pull RC | Output RC |",
        "|------|------------|-------|-------|---------|-----------|",
    ]
    for s in summaries:
        p_rc = (s.get("pull") or {}).get("returncode")
        o_rc = (s.get("output") or {}).get("returncode")
        title = str(s.get("title") or "").replace("|", "\\|")[:60]
        lines.append(f"| {s['rank']} | `{s['ref']}` | {s.get('score')} | {title} | {p_rc} | {o_rc} |")

    (OUT_ROOT / "report.md").write_text("\n".join(lines) + "\n")
    (OUT_ROOT / "top10_summary.json").write_text(json.dumps(summaries, indent=2))
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
