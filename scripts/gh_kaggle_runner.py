#!/usr/bin/env python3
"""
GitHub Actions runner for Kaggle operations on:
  google-verifiable-quantum-circuit-compilation (competitionId=161954)

Supports actions specified in actions_cmd.json:
  - download_all: Fetch competition overview/rules/leaderboard/data + ALL 10 highest-scoring
                  code submissions (notebooks, metadata, input datasets/kernels, outputs, logs).
  - submit:       Submit submission.zip to Kaggle and poll until scored.
  - check_subs:   Refresh competition submissions & leaderboard.
"""

import csv
import glob
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import time
import urllib.parse
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

import requests

COMP_SLUG = "google-verifiable-quantum-circuit-compilation"
COMP_ID = 161954
CODE_URL = (
    f"https://www.kaggle.com/competitions/{COMP_SLUG}/code"
    f"?competitionId={COMP_ID}&sortBy=scoreDescending&excludeNonAccessedDatasources=true"
)
REPO_ROOT = Path(__file__).resolve().parent.parent


def log(msg: str) -> None:
    print(f"[gh_kaggle] {msg}", flush=True)


def run_cmd(
    cmd: List[str],
    cwd: Optional[Path] = None,
    check: bool = False,
    timeout: int = 600,
) -> subprocess.CompletedProcess:
    log(f"RUN: {' '.join(cmd)}")
    proc = subprocess.run(
        cmd,
        cwd=str(cwd or REPO_ROOT),
        text=True,
        capture_output=True,
        timeout=timeout,
    )
    if proc.stdout:
        print(proc.stdout[:4000])
    if proc.stderr:
        print(proc.stderr[:4000], file=sys.stderr)
    if check and proc.returncode != 0:
        raise RuntimeError(f"Command failed ({proc.returncode}): {' '.join(cmd)}")
    return proc


def setup_kaggle_auth() -> Dict[str, bool]:
    """Normalize all possible Kaggle secret environment variable conventions."""
    kaggle_dir = Path.home() / ".kaggle"
    kaggle_dir.mkdir(parents=True, exist_ok=True)

    env_presence = {}
    for k in [
        "KAGGLE_USERNAME",
        "KAGGLE_KEY",
        "KAGGLE_API_TOKEN",
        "KAGGLE_TOKEN",
        "KAGGLE_JSON",
        "KAGGLE_CONFIG",
        "KAGGLE_CREDENTIALS",
    ]:
        env_presence[k] = bool(os.environ.get(k, "").strip())
    log(f"Secret env presence (booleans only): {json.dumps(env_presence)}")

    # Handle JSON blobs if provided
    for json_var in ["KAGGLE_JSON", "KAGGLE_CONFIG", "KAGGLE_CREDENTIALS"]:
        raw = os.environ.get(json_var, "").strip()
        if not raw:
            continue
        if raw.startswith("{"):
            try:
                parsed = json.loads(raw)
                if parsed.get("username") and not os.environ.get("KAGGLE_USERNAME"):
                    os.environ["KAGGLE_USERNAME"] = str(parsed["username"]).strip()
                if parsed.get("key") and not os.environ.get("KAGGLE_KEY"):
                    os.environ["KAGGLE_KEY"] = str(parsed["key"]).strip()
                if parsed.get("token") and not os.environ.get("KAGGLE_API_TOKEN"):
                    os.environ["KAGGLE_API_TOKEN"] = str(parsed["token"]).strip()
            except Exception as exc:
                log(f"Warning: could not parse {json_var} as JSON: {exc}")
        elif raw.startswith("KGAT_") and not os.environ.get("KAGGLE_API_TOKEN"):
            os.environ["KAGGLE_API_TOKEN"] = raw

    # Handle KAGGLE_TOKEN -> KAGGLE_API_TOKEN
    if os.environ.get("KAGGLE_TOKEN", "").strip() and not os.environ.get("KAGGLE_API_TOKEN", "").strip():
        os.environ["KAGGLE_API_TOKEN"] = os.environ["KAGGLE_TOKEN"].strip()

    # Handle case where user put KGAT_... token inside KAGGLE_KEY
    k_key = os.environ.get("KAGGLE_KEY", "").strip()
    k_user = os.environ.get("KAGGLE_USERNAME", "").strip()
    if k_key.startswith("KGAT_") and not os.environ.get("KAGGLE_API_TOKEN", "").strip():
        os.environ["KAGGLE_API_TOKEN"] = k_key

    # Write ~/.kaggle/kaggle.json if username + legacy key exist
    if k_user and k_key and not k_key.startswith("KGAT_"):
        kj = kaggle_dir / "kaggle.json"
        kj.write_text(json.dumps({"username": k_user, "key": k_key}))
        kj.chmod(0o600)
        log("Wrote ~/.kaggle/kaggle.json")

    # Write ~/.kaggle/access_token if KAGGLE_API_TOKEN exists
    api_tok = os.environ.get("KAGGLE_API_TOKEN", "").strip()
    if api_tok:
        at = kaggle_dir / "access_token"
        at.write_text(api_tok)
        at.chmod(0o600)
        log("Wrote ~/.kaggle/access_token")

    run_cmd(["kaggle", "--version"])
    return env_presence


class KaggleWebClient:
    """Client for Kaggle's internal gRPC-Web JSON endpoints (/api/i/...)."""

    def __init__(self) -> None:
        self.sess = requests.Session()
        self.sess.headers.update(
            {
                "User-Agent": (
                    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
                ),
                "Accept": "application/json, text/plain, */*",
            }
        )
        self.xsrf_token: Optional[str] = None
        self._init_xsrf()

    def _init_xsrf(self) -> None:
        try:
            resp = self.sess.get(CODE_URL, timeout=30)
            log(f"Initial GET {CODE_URL} -> HTTP {resp.status_code}")
            xsrf = self.sess.cookies.get("XSRF-TOKEN")
            if xsrf:
                self.xsrf_token = urllib.parse.unquote(xsrf)
                log("Obtained XSRF-TOKEN cookie from www.kaggle.com")
        except Exception as exc:
            log(f"Warning: _init_xsrf failed: {exc}")

    def post_api(self, endpoint: str, payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        url = f"https://www.kaggle.com/api/i/{endpoint}"
        headers = {"Content-Type": "application/json"}
        if self.xsrf_token:
            headers["X-XSRF-TOKEN"] = self.xsrf_token
        try:
            r = self.sess.post(url, headers=headers, json=payload, timeout=30)
            log(f"POST {endpoint} -> HTTP {r.status_code}")
            if r.status_code == 200:
                return r.json()
            else:
                log(f"Response preview ({endpoint}): {r.text[:500]}")
        except Exception as exc:
            log(f"Error calling {endpoint}: {exc}")
        return None


def fetch_web_competition_info(web: KaggleWebClient, info_dir: Path) -> None:
    info_dir.mkdir(parents=True, exist_ok=True)

    # 1. Competition details
    for payload in [
        {"competitionName": COMP_SLUG},
        {"competitionId": COMP_ID},
    ]:
        data = web.post_api("competitions.CompetitionsService/GetCompetition", payload)
        if data:
            (info_dir / "web_competition.json").write_text(json.dumps(data, indent=2))
            break

    # 2. Competition pages (Overview, Description, Evaluation, Timeline, Rules)
    comp_json_path = info_dir / "web_competition.json"
    comp_id = COMP_ID
    if comp_json_path.exists():
        try:
            cj = json.loads(comp_json_path.read_text())
            comp_id = cj.get("id", COMP_ID)
        except Exception:
            pass

    for endpoint, payload, outname in [
        (
            "competitions.PagesService/ListPages",
            {"competitionId": comp_id},
            "web_pages.json",
        ),
        (
            "competitions.CompetitionPageService/ListCompetitionPages",
            {"competitionId": comp_id},
            "web_comp_pages.json",
        ),
        (
            "competitions.LeaderboardService/GetLeaderboard",
            {"competitionId": comp_id},
            "web_leaderboard.json",
        ),
    ]:
        res = web.post_api(endpoint, payload)
        if res:
            (info_dir / outname).write_text(json.dumps(res, indent=2))


def fetch_kernels_via_playwright_fallback(info_dir: Path) -> Optional[Dict[str, Any]]:
    """If direct gRPC-web POST needs exact browser payload, capture it directly from CODE_URL."""
    log("Attempting Playwright network capture on exact CODE_URL as fallback...")
    script = f"""
import json, asyncio
from playwright.async_api import async_playwright

async def main():
    captured = {{}}
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        async def handle_resp(resp):
            u = resp.url
            if "/api/i/" in u:
                key = u.split("/api/i/")[-1]
                try:
                    body = await resp.json()
                    captured.setdefault(key, []).append(body)
                except Exception:
                    pass
        page.on("response", handle_resp)
        for url in [
            {CODE_URL!r},
            "https://www.kaggle.com/competitions/{COMP_SLUG}/overview",
            "https://www.kaggle.com/competitions/{COMP_SLUG}/data",
            "https://www.kaggle.com/competitions/{COMP_SLUG}/leaderboard",
        ]:
            try:
                await page.goto(url, wait_until="networkidle", timeout=45000)
                await page.wait_for_timeout(3000)
            except Exception as e:
                print("goto warning:", url, e)
        await browser.close()
    with open({str(info_dir / 'playwright_captured_api.json')!r}, "w") as f:
        json.dump(captured, f, indent=2)

asyncio.run(main())
"""
    # Install playwright only if needed
    run_cmd([sys.executable, "-m", "pip", "install", "-q", "playwright"])
    run_cmd([sys.executable, "-m", "playwright", "install", "chromium"])
    tmp_py = info_dir / "_pw_capture.py"
    tmp_py.write_text(script)
    run_cmd([sys.executable, str(tmp_py)], timeout=240)
    tmp_py.unlink(missing_ok=True)
    cap_file = info_dir / "playwright_captured_api.json"
    if cap_file.exists():
        return json.loads(cap_file.read_text())
    return None


def list_top_kernels(web: KaggleWebClient, info_dir: Path) -> List[Dict[str, Any]]:
    info_dir.mkdir(parents=True, exist_ok=True)

    # Method 1: Kaggle Web API ListKernels (exact match for competitionId=161954 & excludeNonAccessedDatasources=true)
    web_kernels: List[Dict[str, Any]] = []
    payloads = [
        {
            "kernelFilterCriteria": {
                "search": "",
                "listRequest": {
                    "competitionId": COMP_ID,
                    "sortBy": "SCORE_DESCENDING",
                    "pageSize": 50,
                    "page": 1,
                    "excludeNonAccessedDatasources": True,
                },
            },
            "detailFilterCriteria": {
                "deletedAccessBehavior": "RETURN_NOTHING",
                "unauthorizedAccessBehavior": "RETURN_NOTHING",
            },
        },
        {
            "kernelFilterCriteria": {
                "listRequest": {
                    "competitionId": COMP_ID,
                    "sortBy": "SCORE_DESCENDING",
                    "pageSize": 50,
                    "page": 1,
                    "excludeNonAccessedDatasources": True,
                }
            }
        },
    ]
    for idx, pl in enumerate(payloads):
        res = web.post_api("kernels.KernelsService/ListKernels", pl)
        if res and res.get("kernels"):
            (info_dir / f"web_kernels_filtered_p{idx}.json").write_text(json.dumps(res, indent=2))
            web_kernels = res["kernels"]
            log(f"Web API ListKernels returned {len(web_kernels)} kernels!")
            break

    # Also query without excludeNonAccessedDatasources for full visibility
    res_unfiltered = web.post_api(
        "kernels.KernelsService/ListKernels",
        {
            "kernelFilterCriteria": {
                "search": "",
                "listRequest": {
                    "competitionId": COMP_ID,
                    "sortBy": "SCORE_DESCENDING",
                    "pageSize": 50,
                    "page": 1,
                    "excludeNonAccessedDatasources": False,
                },
            },
            "detailFilterCriteria": {
                "deletedAccessBehavior": "RETURN_NOTHING",
                "unauthorizedAccessBehavior": "RETURN_NOTHING",
            },
        },
    )
    if res_unfiltered:
        (info_dir / "web_kernels_unfiltered.json").write_text(json.dumps(res_unfiltered, indent=2))

    # Method 2: Official Kaggle CLI kernels list
    cli_proc = run_cmd(
        [
            "kaggle",
            "kernels",
            "list",
            "--competition",
            COMP_SLUG,
            "--sort-by",
            "scoreDescending",
            "--page-size",
            "50",
            "-v",
        ]
    )
    cli_rows: List[Dict[str, str]] = []
    if cli_proc.returncode == 0 and cli_proc.stdout.strip():
        (info_dir / "kernels_cli_p1.csv").write_text(cli_proc.stdout)
        lines = [ln for ln in cli_proc.stdout.splitlines() if ln.strip() and not ln.startswith("Warning:")]
        if lines:
            reader = csv.DictReader(lines)
            cli_rows = list(reader)
            log(f"CLI kernels list returned {len(cli_rows)} rows")

    # If Web API didn't return kernels OR competition pages weren't fetched, run Playwright capture!
    need_pw = (not web_kernels) or not (info_dir / "web_pages.json").exists()
    if need_pw:
        captured = fetch_kernels_via_playwright_fallback(info_dir)
        if captured and not web_kernels:
            for key, items in captured.items():
                if "ListKernels" in key:
                    for item in items:
                        if isinstance(item, dict) and item.get("kernels"):
                            web_kernels = item["kernels"]
                            log(f"Playwright captured {len(web_kernels)} kernels from {key}!")
                            break

    # Normalize kernel list into unified manifest
    normalized: List[Dict[str, Any]] = []
    seen_refs: Set[str] = set()

    for k in web_kernels:
        ref = ""
        script_url = k.get("scriptUrl", "") or k.get("url", "")
        if script_url.startswith("/code/"):
            ref = script_url[len("/code/") :].strip("/")
        elif k.get("author", {}).get("userName") and k.get("slug"):
            ref = f"{k['author']['userName']}/{k['slug']}"
        if not ref or ref in seen_refs:
            continue
        seen_refs.add(ref)
        normalized.append(
            {
                "ref": ref,
                "title": k.get("title", ""),
                "author": k.get("author", {}).get("userName", ref.split("/")[0]),
                "bestPublicScore": k.get("bestPublicScore"),
                "scriptVersionId": k.get("scriptVersionId") or k.get("currentVersionNumber"),
                "totalVotes": k.get("totalVotes"),
                "lastRunTime": k.get("lastRunTime"),
                "is KranFilteredWeb": True,
                "raw": k,
            }
        )

    # Also record CLI kernels if any weren't in web_kernels
    cli_only: List[Dict[str, Any]] = []
    for r in cli_rows:
        ref = r.get("ref", "").strip()
        if ref and ref not in seen_refs:
            cli_only.append(
                {
                    "ref": ref,
                    "title": r.get("title", ""),
                    "author": r.get("author", ref.split("/")[0]),
                    "bestPublicScore": None,
                    "totalVotes": r.get("totalVotes"),
                    "lastRunTime": r.get("lastRunTime"),
                    "source": "cli_only",
                }
            )

    manifest = {
        "competition": COMP_SLUG,
        "competitionId": COMP_ID,
        "code_url": CODE_URL,
        "filtered_web_count": len(normalized),
        "cli_count": len(cli_rows),
        "top_filtered_kernels": normalized,
        "cli_additional_kernels": cli_only,
    }
    (info_dir / "kernels_manifest.json").write_text(json.dumps(manifest, indent=2))

    if normalized:
        return normalized
    # Fallback to CLI rows if web returned nothing
    return [
        {
            "ref": r["ref"],
            "title": r.get("title", ""),
            "author": r.get("author", r["ref"].split("/")[0]),
            "bestPublicScore": None,
        }
        for r in cli_rows
        if r.get("ref")
    ]


def fetch_kernel_web_details(
    web: KaggleWebClient,
    ref: str,
    dest_dir: Path,
    hint_version_id: Optional[Any] = None,
) -> None:
    parts = ref.split("/")
    if len(parts) != 2:
        return
    user_name, slug = parts
    res = web.post_api(
        "kernels.KernelsService/GetKernel",
        {"userName": user_name, "kernelSlug": slug},
    )
    ver_ids: List[int] = []
    if hint_version_id:
        try:
            ver_ids.append(int(hint_version_id))
        except Exception:
            pass
    if res:
        (dest_dir / "web_get_kernel.json").write_text(json.dumps(res, indent=2))
        for cand in [
            res.get("kernel", {}).get("currentVersionId"),
            res.get("kernel", {}).get("pinnedVersionId"),
            res.get("kernelBlob", {}).get("scriptVersionId"),
            res.get("scriptVersionId"),
        ]:
            if cand:
                try:
                    iv = int(cand)
                    if iv not in ver_ids:
                        ver_ids.append(iv)
                except Exception:
                    pass

    for iv in ver_ids:
        out_res = web.post_api(
            "kernels.KernelsService/ListKernelSessionOutput",
            {"scriptVersionId": iv, "pageSize": 100},
        )
        if out_res:
            (dest_dir / f"web_session_output_v{iv}.json").write_text(json.dumps(out_res, indent=2))
            log_txt = out_res.get("log")
            if isinstance(log_txt, str) and log_txt:
                (dest_dir / f"web_execution_v{iv}.log").write_text(log_txt)


def download_dataset_source(ds_ref: str, shared_dir: Path, downloaded_ds: Set[str]) -> Path:
    safe_name = ds_ref.replace("/", "__")
    ds_dir = shared_dir / "datasets" / safe_name
    if ds_ref in downloaded_ds and ds_dir.exists():
        return ds_dir
    downloaded_ds.add(ds_ref)
    ds_dir.mkdir(parents=True, exist_ok=True)

    # List files first to check size
    files_proc = run_cmd(["kaggle", "datasets", "files", "-d", ds_ref, "-v"])
    if files_proc.stdout:
        (ds_dir / "_files_manifest.csv").write_text(files_proc.stdout)

    run_cmd(["kaggle", "datasets", "metadata", "-d", ds_ref, "-p", str(ds_dir)])
    dl_proc = run_cmd(
        ["kaggle", "datasets", "download", "-d", ds_ref, "-p", str(ds_dir), "--unzip"],
        timeout=300,
    )
    if dl_proc.returncode != 0:
        log(f"Warning: dataset download failed or restricted for {ds_ref}")
    return ds_dir


def download_kernel_recursive(
    web: KaggleWebClient,
    ref: str,
    dest_dir: Path,
    shared_dir: Path,
    downloaded_ds: Set[str],
    downloaded_upstreams: Set[str],
    depth: int = 0,
    max_depth: int = 3,
    hint_version_id: Optional[Any] = None,
) -> Dict[str, Any]:
    dest_dir.mkdir(parents=True, exist_ok=True)
    code_dir = dest_dir / "code"
    out_dir = dest_dir / "output"
    code_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    pull_proc = run_cmd(["kaggle", "kernels", "pull", ref, "-p", str(code_dir), "-m"])
    out_proc = run_cmd(["kaggle", "kernels", "output", ref, "-p", str(out_dir)])
    fetch_kernel_web_details(web, ref, dest_dir, hint_version_id=hint_version_id)

    summary: Dict[str, Any] = {
        "ref": ref,
        "pull_rc": pull_proc.returncode,
        "output_rc": out_proc.returncode,
        "code_files": [str(p.relative_to(dest_dir)) for p in sorted(code_dir.rglob("*")) if p.is_file()],
        "output_files": [str(p.relative_to(dest_dir)) for p in sorted(out_dir.rglob("*")) if p.is_file()],
        "dataset_sources": [],
        "kernel_sources": [],
    }

    meta_path = code_dir / "kernel-metadata.json"
    if meta_path.exists() and depth < max_depth:
        try:
            meta = json.loads(meta_path.read_text())
            ds_sources = meta.get("dataset_sources") or []
            k_sources = meta.get("kernel_sources") or []
            summary["dataset_sources"] = ds_sources
            summary["kernel_sources"] = k_sources

            for ds_ref in ds_sources:
                if ds_ref and isinstance(ds_ref, str):
                    download_dataset_source(ds_ref, shared_dir, downloaded_ds)

            for k_ref in k_sources:
                if k_ref and isinstance(k_ref, str) and k_ref != ref:
                    safe_k = k_ref.replace("/", "__")
                    up_dir = shared_dir / "upstream_kernels" / safe_k
                    if k_ref not in downloaded_upstreams:
                        downloaded_upstreams.add(k_ref)
                        download_kernel_recursive(
                            web,
                            k_ref,
                            up_dir,
                            shared_dir,
                            downloaded_ds,
                            downloaded_upstreams,
                            depth=depth + 1,
                            max_depth=max_depth,
                        )
        except Exception as exc:
            log(f"Warning reading kernel-metadata.json for {ref}: {exc}")

    (dest_dir / "download_summary.json").write_text(json.dumps(summary, indent=2))
    return summary


def download_competition_materials(web: KaggleWebClient) -> None:
    info_dir = REPO_ROOT / "kaggle_info"
    info_dir.mkdir(parents=True, exist_ok=True)

    # 1. Competition CLI metadata: files, leaderboard, my submissions
    f_proc = run_cmd(["kaggle", "competitions", "files", "-c", COMP_SLUG, "-v"])
    if f_proc.stdout:
        (info_dir / "competition_files.csv").write_text(f_proc.stdout)

    lb_show = run_cmd(["kaggle", "competitions", "leaderboard", "-c", COMP_SLUG, "--show", "-v"])
    if lb_show.stdout:
        (info_dir / "leaderboard_show.csv").write_text(lb_show.stdout)

    lb_dir = info_dir / "leaderboard_zip"
    lb_dir.mkdir(parents=True, exist_ok=True)
    run_cmd(["kaggle", "competitions", "leaderboard", "-c", COMP_SLUG, "--download", "-p", str(lb_dir)])
    for zf in lb_dir.glob("*.zip"):
        with zipfile.ZipFile(zf, "r") as z:
            z.extractall(info_dir)
        zf.unlink()
    shutil.rmtree(lb_dir, ignore_errors=True)

    subs_proc = run_cmd(["kaggle", "competitions", "submissions", "-c", COMP_SLUG, "-v"])
    if subs_proc.stdout:
        (info_dir / "my_submissions.csv").write_text(subs_proc.stdout)

    # 2. Web competition overview, description, evaluation, rules
    fetch_web_competition_info(web, info_dir)

    # 3. Competition dataset
    comp_data_dir = REPO_ROOT / "competition_data"
    comp_data_dir.mkdir(parents=True, exist_ok=True)
    raw_zip_dir = REPO_ROOT / "work_tmp" / "comp_dl"
    raw_zip_dir.mkdir(parents=True, exist_ok=True)
    dl_proc = run_cmd(
        ["kaggle", "competitions", "download", "-c", COMP_SLUG, "-p", str(raw_zip_dir)],
        timeout=600,
    )
    if dl_proc.returncode == 0:
        for item in sorted(raw_zip_dir.iterdir()):
            if item.suffix == ".zip":
                log(f"Extracting competition archive {item.name} ({item.stat().st_size} bytes)")
                with zipfile.ZipFile(item, "r") as z:
                    z.extractall(comp_data_dir)
            else:
                shutil.copy2(item, comp_data_dir / item.name)
    shutil.rmtree(raw_zip_dir, ignore_errors=True)

    # 4. Top 10 highest-scoring code submissions
    kernels = list_top_kernels(web, info_dir)
    log(f"Total ranked kernels discovered: {len(kernels)}")

    top_n = kernels[:10]
    top_dir = REPO_ROOT / "top10_submissions"
    if top_dir.exists():
        shutil.rmtree(top_dir)
    top_dir.mkdir(parents=True, exist_ok=True)

    shared_dir = REPO_ROOT / "shared_inputs"
    shared_dir.mkdir(parents=True, exist_ok=True)
    downloaded_ds: Set[str] = set()
    downloaded_upstreams: Set[str] = set()

    top10_report = []
    for idx, k in enumerate(top_n, start=1):
        ref = k["ref"]
        score = k.get("bestPublicScore")
        safe_ref = re.sub(r"[^A-Za-z0-9._-]+", "_", ref.replace("/", "__"))
        k_dir = top_dir / f"{idx:02d}_{safe_ref}"
        log(f"=== Downloading Rank #{idx}: {ref} (score={score}) ===")
        summary = download_kernel_recursive(
            web=web,
            ref=ref,
            dest_dir=k_dir,
            shared_dir=shared_dir,
            downloaded_ds=downloaded_ds,
            downloaded_upstreams=downloaded_upstreams,
            depth=0,
            max_depth=3,
            hint_version_id=k.get("scriptVersionId"),
        )
        summary["rank"] = idx
        summary["bestPublicScore"] = score
        summary["title"] = k.get("title")
        summary["scriptVersionId"] = k.get("scriptVersionId")
        top10_report.append(summary)

    (info_dir / "top10_download_report.json").write_text(json.dumps(top10_report, indent=2))
    log(f"Completed downloading {len(top10_report)} top submissions!")


def make_repo_git_safe() -> None:
    """Ensure no single file > 40MB and total added size fits well within GitHub & workspace limits."""
    managed_dirs = ["kaggle_info", "competition_data", "top10_submissions", "shared_inputs"]
    MAX_FILE_BYTES = 38 * 1024 * 1024  # 38 MB
    MAX_TOTAL_BYTES = 85 * 1024 * 1024  # 85 MB

    def total_bytes() -> int:
        tot = 0
        for d in managed_dirs:
            dp = REPO_ROOT / d
            if dp.exists():
                for f in dp.rglob("*"):
                    if f.is_file():
                        tot += f.stat().st_size
        return tot

    # First check individual large files
    for d in managed_dirs:
        dp = REPO_ROOT / d
        if not dp.exists():
            continue
        for f in list(dp.rglob("*")):
            if f.is_file() and f.stat().st_size > MAX_FILE_BYTES:
                log(f"Compressing large file {f} ({f.stat().st_size} bytes)")
                run_cmd(["xz", "-9", "-T0", str(f)], check=False)
                xz_path = Path(str(f) + ".xz")
                if xz_path.exists() and xz_path.stat().st_size > MAX_FILE_BYTES:
                    # Split into 35MB chunks
                    run_cmd(
                        ["split", "-b", "35m", "-d", str(xz_path), str(xz_path) + ".part"],
                        check=True,
                    )
                    xz_path.unlink()

    cur_total = total_bytes()
    log(f"Total size across managed_dirs before global check: {cur_total / (1024*1024):.2f} MB")

    # If total exceeds MAX_TOTAL_BYTES, compress shared_inputs and output subdirectories (preserving code/logs/json)
    if cur_total > MAX_TOTAL_BYTES:
        for target in [REPO_ROOT / "shared_inputs", REPO_ROOT / "competition_data"]:
            if target.exists() and any(target.iterdir()):
                archive_path = REPO_ROOT / f"{target.name}.tar.xz"
                log(f"Packing {target.name} into {archive_path.name} to save space...")
                run_cmd(
                    ["tar", "-cJf", str(archive_path), target.name],
                    cwd=REPO_ROOT,
                    check=True,
                )
                shutil.rmtree(target)
                if archive_path.stat().st_size > MAX_FILE_BYTES:
                    run_cmd(
                        ["split", "-b", "35m", "-d", str(archive_path), str(archive_path) + ".part"],
                        check=True,
                    )
                    archive_path.unlink()
                if total_bytes() + sum(p.stat().st_size for p in REPO_ROOT.glob("*.tar.xz*")) <= MAX_TOTAL_BYTES:
                    break


def submit_to_kaggle(cmd_cfg: Dict[str, Any]) -> None:
    sub_file = REPO_ROOT / cmd_cfg.get("submission_file", "submission.zip")
    message = cmd_cfg.get("message", "Automated verifiable quantum circuit compilation submission")
    if not sub_file.exists():
        raise FileNotFoundError(f"Submission file not found: {sub_file}")

    log(f"Submitting {sub_file} ({sub_file.stat().st_size} bytes) with message: {message}")
    proc = run_cmd(
        [
            "kaggle",
            "competitions",
            "submit",
            "-c",
            COMP_SLUG,
            "-f",
            str(sub_file),
            "-m",
            message,
        ],
        timeout=300,
    )
    info_dir = REPO_ROOT / "kaggle_info"
    info_dir.mkdir(parents=True, exist_ok=True)
    submit_out = (proc.stdout or "") + "\n" + (proc.stderr or "")
    (info_dir / "last_submit_cli_output.txt").write_text(submit_out)
    if proc.returncode != 0:
        raise RuntimeError(f"Kaggle submission failed: {submit_out}")

    # Poll for score completion up to 15 minutes
    log("Polling Kaggle submissions for public score...")
    latest_row: Dict[str, Any] = {}
    for attempt in range(60):
        time.sleep(15)
        s_proc = run_cmd(["kaggle", "competitions", "submissions", "-c", COMP_SLUG, "-v"])
        if s_proc.returncode == 0 and s_proc.stdout.strip():
            (info_dir / "my_submissions.csv").write_text(s_proc.stdout)
            lines = [
                ln
                for ln in s_proc.stdout.splitlines()
                if ln.strip() and not ln.startswith("Warning:")
            ]
            if len(lines) >= 2:
                reader = csv.DictReader(lines)
                rows = list(reader)
                if rows:
                    latest_row = rows[0]
                    status = str(latest_row.get("status", "")).lower()
                    pub_score = latest_row.get("publicScore", "")
                    log(f"Poll #{attempt+1}: status={status}, publicScore={pub_score}, row={latest_row}")
                    if "complete" in status or "error" in status:
                        break

    # Also refresh leaderboard
    lb_show = run_cmd(["kaggle", "competitions", "leaderboard", "-c", COMP_SLUG, "--show", "-v"])
    if lb_show.stdout:
        (info_dir / "leaderboard_show.csv").write_text(lb_show.stdout)

    (info_dir / "latest_submission_result.json").write_text(
        json.dumps(
            {
                "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "submission_file": str(sub_file.relative_to(REPO_ROOT)),
                "message": message,
                "latest_submission": latest_row,
            },
            indent=2,
        )
    )


def check_submissions_only() -> None:
    info_dir = REPO_ROOT / "kaggle_info"
    info_dir.mkdir(parents=True, exist_ok=True)
    s_proc = run_cmd(["kaggle", "competitions", "submissions", "-c", COMP_SLUG, "-v"])
    if s_proc.stdout:
        (info_dir / "my_submissions.csv").write_text(s_proc.stdout)
    lb_show = run_cmd(["kaggle", "competitions", "leaderboard", "-c", COMP_SLUG, "--show", "-v"])
    if lb_show.stdout:
        (info_dir / "leaderboard_show.csv").write_text(lb_show.stdout)


def main() -> None:
    cmd_path = REPO_ROOT / "actions_cmd.json"
    if not cmd_path.exists():
        log("No actions_cmd.json found; exiting.")
        return

    cmd_cfg = json.loads(cmd_path.read_text())
    action = cmd_cfg.get("action", "noop")
    run_id = cmd_cfg.get("run_id", "0")
    log(f"Executing action={action!r} (run_id={run_id!r})")

    if action == "noop":
        return

    setup_kaggle_auth()
    web = KaggleWebClient()

    if action == "download_all":
        download_competition_materials(web)
        make_repo_git_safe()
    elif action == "submit":
        submit_to_kaggle(cmd_cfg)
    elif action == "check_subs":
        check_submissions_only()
    else:
        raise ValueError(f"Unknown action: {action}")


if __name__ == "__main__":
    main()
