#!/usr/bin/env python3
"""
Download the top 10 highest-scoring code submissions (notebooks, inputs/outputs, logs,
metadata, and public datasources) from Kaggle's google-verifiable-quantum-circuit-compilation
competition via GitHub Actions.
"""

import json
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests

COMPETITION_SLUG = "google-verifiable-quantum-circuit-compilation"
COMPETITION_ID = 161954
TARGET_URL = (
    f"https://www.kaggle.com/competitions/{COMPETITION_SLUG}/code"
    f"?competitionId={COMPETITION_ID}&sortBy=scoreDescending&excludeNonAccessedDatasources=true"
)

OUT_ROOT = Path("data/kaggle_top10")
COMP_ROOT = Path("data/competition")
LARGE_CACHE = Path("/tmp/kaggle_large_cache")

# Fallback / verified list from TARGET_URL in case dynamic discovery misses any
FALLBACK_TOP10 = [
    {"rank": 1, "ref": "kozykappa/vqcc-33-62344-where-the-frontier-is-tight", "score": 33.62344},
    {"rank": 2, "ref": "dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction", "score": 33.62344},
    {"rank": 3, "ref": "areebbb/qai-trim-the-loader-tune-the-circuit-33-62344", "score": 33.62344},
    {"rank": 4, "ref": "alexchilton/33-62-lb-which-circuits-survive-private-salt", "score": 33.62344},
    {"rank": 5, "ref": "ozertuu/google-quantum-ai-vqcc-33-62344-sota-apex", "score": 33.62344},
    {"rank": 6, "ref": "mizeroluckygall/quantum-circuits-33-62344-one-norm-kink-refit", "score": 33.62344},
    {"rank": 7, "ref": "jinusun/vqcc-lb-33-62344-slack-step-kink-audit", "score": 33.62344},
    {"rank": 8, "ref": "goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62344", "score": 33.62344},
    {"rank": 9, "ref": "prvsiyan/verifier-guided-quantum-circuit-optimization", "score": 33.62343},
    {"rank": 10, "ref": "ghazarosbarseghyan91/vqcc-eda-errors-ablation-explainability-etc", "score": 33.62343},
]

UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
)


def check_env_secrets() -> Dict[str, Any]:
    info: Dict[str, Any] = {}
    for key in ["KAGGLE_USERNAME", "KAGGLE_KEY", "KAGGLE_API_TOKEN"]:
        val = os.environ.get(key, "")
        info[key] = {"present": bool(val), "length": len(val)}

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
    elif api_token and api_token.startswith("{"):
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
            info["auth_mode"] = "none"
    else:
        info["auth_mode"] = "none"
    return info


def run_cmd(cmd: List[str], timeout: int = 180) -> Dict[str, Any]:
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return {
            "cmd": cmd,
            "returncode": proc.returncode,
            "stdout": proc.stdout[-4000:],
            "stderr": proc.stderr[-4000:],
        }
    except Exception as e:
        return {"cmd": cmd, "returncode": -1, "stdout": "", "stderr": str(e)}


def discover_top10_playwright() -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    intercepted: List[Dict[str, Any]] = []
    dom_cards: List[Dict[str, Any]] = []
    page_title = ""
    err = None

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(user_agent=UA, viewport={"width": 1440, "height": 1200})
            page = context.new_page()

            def on_response(resp):
                url = resp.url
                if "/api/i/" in url or "kernels" in url.lower():
                    try:
                        ct = resp.headers.get("content-type", "")
                        if resp.status == 200 and "json" in ct:
                            intercepted.append({"url": url, "data": resp.json()})
                    except Exception:
                        pass

            page.on("response", on_response)
            page.goto(TARGET_URL, wait_until="domcontentloaded", timeout=90000)
            try:
                page.wait_for_selector('a[href*="/code/"]', timeout=30000)
            except Exception:
                pass
            page.wait_for_timeout(4000)
            for _ in range(3):
                page.mouse.wheel(0, 1000)
                page.wait_for_timeout(1000)

            page_title = page.title()
            dom_cards = page.evaluate(
                """() => {
                const links = Array.from(document.querySelectorAll('a[href*="/code/"]'));
                const seen = new Set();
                const items = [];
                for (const a of links) {
                    const rawHref = a.getAttribute('href') || '';
                    let path = rawHref;
                    try {
                        path = new URL(rawHref, 'https://www.kaggle.com').pathname;
                    } catch (e) {}
                    const m = path.match(/^\\/code\\/([^\\/?#]+\\/[^\\/?#]+)/);
                    if (!m) continue;
                    const ref = m[1];
                    if (seen.has(ref)) continue;
                    seen.add(ref);
                    const li = a.closest('li') || a.closest('[role="listitem"]') || a.parentElement?.parentElement?.parentElement;
                    const text = li ? li.innerText : a.innerText;
                    items.push({ ref, path, text: (text || '').slice(0, 400) });
                }
                return items;
            }"""
            )
            browser.close()
    except Exception as e:
        err = str(e)

    # Extract score from dom_cards text if available
    kernels: List[Dict[str, Any]] = []
    for card in dom_cards:
        txt = card.get("text", "")
        m_score = re.search(r"Score:\s*([0-9]+(?:\.[0-9]+)?)", txt)
        score = float(m_score.group(1)) if m_score else None
        lines = [ln.strip() for ln in txt.splitlines() if ln.strip()]
        kernels.append(
            {
                "ref": card["ref"],
                "score": score,
                "title": lines[0] if lines else card["ref"],
                "card_text": txt,
            }
        )

    return {
        "error": err,
        "page_title": page_title,
        "intercepted_urls": [x["url"] for x in intercepted],
        "intercepted_count": len(intercepted),
        "dom_cards_count": len(dom_cards),
        "kernels": kernels,
        "intercepted_sample": intercepted[:5],
    }


def extract_kaggle_state_from_html(html: str) -> Optional[Dict[str, Any]]:
    # Kaggle pages often contain: Kaggle.State.push({...});
    for m in re.finditer(r"Kaggle\.State\.push\((\{.*?\})\);\s*</script>", html, flags=re.S):
        try:
            return json.loads(m.group(1))
        except Exception:
            pass
    # Also check __NEXT_DATA__ or window.__INITIAL_STATE__
    for pat in [
        r"Kaggle\.State\.push\((\{.*\})\)",
        r"<script[^>]*id=\"__NEXT_DATA__\"[^>]*>(\{.*?\})</script>",
    ]:
        m = re.search(pat, html, flags=re.S)
        if m:
            try:
                return json.loads(m.group(1))
            except Exception:
                pass
    return None


def download_file_stream(session: requests.Session, url: str, dest: Path, max_bytes: int = 600 * 1024 * 1024) -> Dict[str, Any]:
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        with session.get(url, stream=True, timeout=180, allow_redirects=True) as r:
            info = {
                "url": url,
                "final_url": r.url,
                "status_code": r.status_code,
                "content_type": r.headers.get("content-type", ""),
                "content_length": r.headers.get("content-length"),
            }
            if r.status_code != 200:
                info["error_preview"] = r.text[:500]
                return info
            size = 0
            with open(dest, "wb") as f:
                for chunk in r.iter_content(chunk_size=1024 * 256):
                    if not chunk:
                        continue
                    size += len(chunk)
                    if size > max_bytes:
                        info["truncated"] = True
                        break
                    f.write(chunk)
            info["saved_bytes"] = size
            info["path"] = str(dest)
            return info
    except Exception as e:
        return {"url": url, "error": str(e)}


def fetch_kernel_via_playwright_and_web(rank: int, kernel_info: Dict[str, Any]) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    ref = kernel_info["ref"]
    owner, slug = ref.split("/", 1)
    safe_name = f"{rank:02d}_{owner}__{slug}"
    kdir = OUT_ROOT / "kernels" / safe_name
    code_dir = kdir / "code"
    logs_dir = kdir / "logs"
    out_meta_dir = kdir / "output_meta"
    large_out_dir = LARGE_CACHE / safe_name / "output"
    for d in [code_dir, logs_dir, out_meta_dir, large_out_dir]:
        d.mkdir(parents=True, exist_ok=True)

    summary: Dict[str, Any] = {
        "rank": rank,
        "ref": ref,
        "score": kernel_info.get("score"),
        "title": kernel_info.get("title"),
        "scriptVersionId": None,
        "kernelId": None,
        "datasources": [],
        "code_download": None,
        "output_list": [],
        "output_downloads": [],
        "log_info": None,
        "cli_pull": None,
        "cli_output": None,
    }

    # First try kaggle CLI if auth is configured
    if os.environ.get("KAGGLE_USERNAME") and os.environ.get("KAGGLE_KEY"):
        summary["cli_pull"] = run_cmd(["kaggle", "kernels", "pull", ref, "-p", str(code_dir), "-m"], timeout=120)
        summary["cli_output"] = run_cmd(["kaggle", "kernels", "output", ref, "-p", str(large_out_dir)], timeout=300)

    # Use Playwright to load the notebook page, capture all internal API JSONs, cookies, scriptVersionId, logs, outputs, inputs
    captured_api: List[Dict[str, Any]] = []
    cookies_dict: Dict[str, str] = {}
    xsrf_token: Optional[str] = None
    tabs_dump: Dict[str, str] = {}
    rendered_notebook_url = f"https://www.kaggle.com/code/{ref}"
    state_json: Optional[Dict[str, Any]] = None

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(user_agent=UA, viewport={"width": 1440, "height": 1000})
            page = context.new_page()

            def on_response(resp):
                url = resp.url
                if "/api/i/" in url or "scriptcontent" in url or "kernel" in url.lower():
                    try:
                        ct = resp.headers.get("content-type", "")
                        if resp.status == 200 and ("json" in ct or "text" in ct):
                            txt = resp.text()
                            captured_api.append({"url": url, "status": resp.status, "text": txt[:500000]})
                    except Exception:
                        pass

            page.on("response", on_response)
            page.goto(rendered_notebook_url, wait_until="domcontentloaded", timeout=90000)
            page.wait_for_timeout(5000)
            html = page.content()
            state_json = extract_kaggle_state_from_html(html)

            # Grab cookies for requests.Session
            for c in context.cookies():
                cookies_dict[c["name"]] = c["value"]
                if c["name"].upper() in ("XSRF-TOKEN", "KAGGLE_CSRF_TOKEN"):
                    xsrf_token = c["value"]

            # Inspect page text & links
            tabs_dump["main"] = page.evaluate("() => document.body.innerText")[:100000]

            # Visit /input, /output, /log subpages or click tabs to capture logs, output file lists, and input datasources
            for sub in ["input", "output", "log"]:
                try:
                    page.goto(f"{rendered_notebook_url}/{sub}", wait_until="domcontentloaded", timeout=60000)
                    page.wait_for_timeout(4000)
                    tabs_dump[sub] = page.evaluate("() => document.body.innerText")[:200000]
                    # Also extract links on /input and /output
                    links = page.evaluate(
                        """() => Array.from(document.querySelectorAll('a[href]')).map(a => ({
                            text: (a.innerText || '').trim(),
                            href: a.getAttribute('href') || ''
                        }))"""
                    )
                    tabs_dump[f"{sub}_links"] = links[:300]
                except Exception as e:
                    tabs_dump[f"{sub}_error"] = str(e)

            browser.close()
    except Exception as e:
        summary["playwright_error"] = str(e)

    # Save captured APIs and tabs
    if state_json:
        (kdir / "kaggle_state.json").write_text(json.dumps(state_json, indent=2))
    (logs_dir / "tabs_dump.json").write_text(json.dumps(tabs_dump, indent=2))
    if tabs_dump.get("log"):
        (logs_dir / "execution_log.txt").write_text(tabs_dump["log"])

    # Parse scriptVersionId, kernelId, datasources, log URLs, output files from captured_api + state_json
    script_version_id = None
    kernel_id = None
    datasources = []
    output_files_meta = []
    raw_logs = []

    def scan_obj(obj: Any):
        nonlocal script_version_id, kernel_id
        if isinstance(obj, dict):
            if not script_version_id:
                for k in ["currentKernelVersionId", "scriptVersionId", "kernelVersionId", "bestPublicScoreScriptVersionId"]:
                    v = obj.get(k)
                    if isinstance(v, int) and v > 100000:
                        script_version_id = v
            if not kernel_id:
                for k in ["kernelId", "id"]:
                    v = obj.get(k)
                    if isinstance(v, int) and v > 100000 and ("scriptUrl" in obj or "slug" in obj or "currentUrlSlug" in obj):
                        kernel_id = v
            for ds_key in ["dataSources", "datasources", "kernelDataSources", "datasetDataSources", "competitionDataSources"]:
                val = obj.get(ds_key)
                if isinstance(val, list):
                    for item in val:
                        if isinstance(item, dict):
                            datasources.append(item)
            for out_key in ["outputFiles", "files", "kernelOutputFiles"]:
                val = obj.get(out_key)
                if isinstance(val, list):
                    for item in val:
                        if isinstance(item, dict) and ("fileName" in item or "name" in item or "url" in item or "downloadUrl" in item):
                            output_files_meta.append(item)
            if "log" in obj and isinstance(obj["log"], str) and len(obj["log"]) > 20:
                raw_logs.append(obj["log"])
            if "logLines" in obj and isinstance(obj["logLines"], list):
                raw_logs.append("\n".join(str(x) for x in obj["logLines"]))
            for v in obj.values():
                if isinstance(v, (dict, list)):
                    scan_obj(v)
        elif isinstance(obj, list):
            for x in obj:
                if isinstance(x, (dict, list)):
                    scan_obj(x)

    if state_json:
        scan_obj(state_json)

    # Also check regex for scriptVersionId in tabs/links
    if not script_version_id:
        for item in captured_api:
            m = re.search(r'"(?:scriptVersionId|kernelVersionId|currentKernelVersionId)"\s*:\s*(\d+)', item["text"])
            if m:
                script_version_id = int(m.group(1))
                break

    parsed_apis = []
    for item in captured_api:
        try:
            j = json.loads(item["text"])
            scan_obj(j)
            parsed_apis.append({"url": item["url"], "data": j})
        except Exception:
            parsed_apis.append({"url": item["url"], "text_preview": item["text"][:5000]})

    (logs_dir / "captured_api_summary.json").write_text(
        json.dumps([{"url": x["url"], "len": len(x["text"])} for x in captured_api], indent=2)
    )
    # Save full captured JSONs if not huge
    for idx_api, item in enumerate(captured_api):
        if any(k in item["url"] for k in ["GetKernel", "ListKernelOutput", "Log", "DataSource", "KernelSession"]):
            (logs_dir / f"api_{idx_api:02d}.json").write_text(item["text"])

    if raw_logs:
        (logs_dir / "api_logs.txt").write_text("\n\n---\n\n".join(raw_logs))

    summary["scriptVersionId"] = script_version_id
    summary["kernelId"] = kernel_id
    summary["datasources"] = datasources[:50]

    # Build requests session with Playwright cookies
    sess = requests.Session()
    sess.headers.update({"User-Agent": UA})
    for k, v in cookies_dict.items():
        sess.cookies.set(k, v, domain=".kaggle.com")
    if xsrf_token:
        sess.headers["X-XSRF-TOKEN"] = xsrf_token

    # Download raw .ipynb / script using scriptVersionId if found!
    if script_version_id:
        dl_url = f"https://www.kaggle.com/kernels/scriptcontent/{script_version_id}/download"
        dl_info = download_file_stream(sess, dl_url, code_dir / f"{slug}.ipynb", max_bytes=50 * 1024 * 1024)
        summary["code_download"] = dl_info

        # Also try downloading kernel output zip / files via Kaggle web endpoint!
        out_zip_url = f"https://www.kaggle.com/kernels/output/{script_version_id}/download"
        out_dl = download_file_stream(sess, out_zip_url, large_out_dir / "output.zip", max_bytes=600 * 1024 * 1024)
        summary["output_zip_download"] = out_dl

        # If output.zip downloaded cleanly, inspect its contents!
        ozip = large_out_dir / "output.zip"
        if ozip.exists() and ozip.stat().st_size > 0 and zipfile.is_zipfile(ozip):
            with zipfile.ZipFile(ozip, "r") as zf:
                members = [{"name": zi.filename, "size": zi.file_size, "crc": zi.CRC} for zi in zf.infolist()]
                (out_meta_dir / "output_zip_contents.json").write_text(json.dumps(members, indent=2))
                summary["output_zip_members"] = members
                # Extract non-giant files (< 2 MB) directly to kdir/output_small for git sync
                small_dir = kdir / "output_small"
                small_dir.mkdir(parents=True, exist_ok=True)
                for zi in zf.infolist():
                    if not zi.is_dir() and zi.file_size <= 2 * 1024 * 1024:
                        target = small_dir / Path(zi.filename).name
                        target.write_bytes(zf.read(zi.filename))
                    # If there's a submission.zip inside output, inspect its members too!
                    if zi.filename.endswith("submission.zip"):
                        sub_path = large_out_dir / "submission.zip"
                        sub_path.write_bytes(zf.read(zi.filename))
                        if zipfile.is_zipfile(sub_path):
                            with zipfile.ZipFile(sub_path, "r") as szf:
                                sub_members = [
                                    {"name": szi.filename, "size": szi.file_size, "crc": szi.CRC}
                                    for szi in szf.infolist()
                                ]
                                (out_meta_dir / "submission_zip_contents.json").write_text(
                                    json.dumps(sub_members, indent=2)
                                )
                                summary["submission_zip_members"] = sub_members

        # Also try fetching raw log via Kaggle internal RPC if possible
        for rpc_url, payload in [
            (
                "https://www.kaggle.com/api/i/kernels.KernelsService/GetKernelRunLog",
                {"kernelVersionId": script_version_id},
            ),
            (
                "https://www.kaggle.com/api/i/kernels.KernelsService/ListKernelOutputFiles",
                {"kernelVersionId": script_version_id},
            ),
        ]:
            try:
                r = sess.post(rpc_url, json=payload, timeout=30)
                if r.status_code == 200:
                    fname = rpc_url.rsplit("/", 1)[-1] + ".json"
                    (logs_dir / fname).write_text(r.text[:500000])
            except Exception:
                pass

    (out_meta_dir / "output_files_meta.json").write_text(json.dumps(output_files_meta, indent=2))
    (kdir / "kernel_summary.json").write_text(json.dumps(summary, indent=2))
    return summary


def main() -> int:
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    LARGE_CACHE.mkdir(parents=True, exist_ok=True)

    env_info = check_env_secrets()
    (OUT_ROOT / "env_status.json").write_text(json.dumps(env_info, indent=2))

    print("=== Step 1: Discovering top 10 kernels ===")
    disc = discover_top10_playwright()
    (OUT_ROOT / "discovery_playwright.json").write_text(json.dumps(disc, indent=2))

    kernels = disc.get("kernels", [])
    if len(kernels) < 10:
        print(f"Playwright found {len(kernels)} kernels; supplementing with verified fallback list from {TARGET_URL}")
        existing = {k["ref"] for k in kernels}
        for fk in FALLBACK_TOP10:
            if fk["ref"] not in existing:
                kernels.append(fk)

    top10 = kernels[:10]
    print(f"Processing {len(top10)} top kernels...")

    summaries = []
    for idx, k in enumerate(top10, start=1):
        print(f"--- [{idx}/10] {k['ref']} (score={k.get('score')}) ---")
        s = fetch_kernel_via_playwright_and_web(idx, k)
        summaries.append(s)

    # Also test downloading public datasets discovered across all 10 kernels using kagglehub (if public!)
    dataset_refs = set()
    kernel_refs = set()
    for s in summaries:
        for ds in s.get("datasources", []):
            ref = ds.get("reference") or ds.get("ref") or ds.get("slug") or ds.get("url")
            if isinstance(ref, str) and "/" in ref:
                if "/code/" in ref:
                    kernel_refs.add(ref.split("/code/", 1)[1].strip("/"))
                elif "/datasets/" in ref:
                    dataset_refs.add(ref.split("/datasets/", 1)[1].strip("/"))

    (OUT_ROOT / "discovered_sources.json").write_text(
        json.dumps({"datasets": sorted(dataset_refs), "kernels": sorted(kernel_refs)}, indent=2)
    )

    lines = [
        "# Top 10 Kaggle Public Code Submissions Report",
        "",
        f"- Target URL: {TARGET_URL}",
        f"- Auth status: `{env_info.get('auth_mode')}`",
        "",
        "| Rank | Kernel Ref | Score | ScriptVersionId | Code DL | Output Zip | Sub Zip Members |",
        "|------|------------|-------|-----------------|---------|------------|-----------------|",
    ]
    for s in summaries:
        cdl = (s.get("code_download") or {}).get("status_code")
        cdl_sz = (s.get("code_download") or {}).get("saved_bytes")
        oz = (s.get("output_zip_download") or {}).get("status_code")
        oz_sz = (s.get("output_zip_download") or {}).get("saved_bytes")
        sub_n = len(s.get("submission_zip_members") or [])
        lines.append(
            f"| {s['rank']} | `{s['ref']}` | {s.get('score')} | {s.get('scriptVersionId')} | {cdl} ({cdl_sz}B) | {oz} ({oz_sz}B) | {sub_n} |"
        )

    (OUT_ROOT / "report.md").write_text("\n".join(lines) + "\n")
    (OUT_ROOT / "top10_summary.json").write_text(json.dumps(summaries, indent=2))
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
