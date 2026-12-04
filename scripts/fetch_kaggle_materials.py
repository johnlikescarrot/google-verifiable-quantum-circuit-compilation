#!/usr/bin/env python3
"""Downloads the competition dataset, leaderboard, and ALL 10 highest-scoring source code
submissions (notebooks, input/output data, logs, metadata) from Kaggle for
google-verifiable-quantum-circuit-compilation, using both KaggleApi and Playwright web API
fallbacks, and deduplicating binary assets with zstd into materials/."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tarfile
import traceback
import zipfile
from pathlib import Path
from typing import Any

import numpy as np
import requests
import zstandard as zstd

COMPETITION = "google-verifiable-quantum-circuit-compilation"
COMPETITION_ID = 161954
TARGET_CODE_URL = (
    "https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/code"
    "?competitionId=161954&sortBy=scoreDescending&excludeNonAccessedDatasources=true"
)

TEXT_EXTS = {
    ".py", ".ipynb", ".json", ".md", ".txt", ".log", ".csv", ".tsv",
    ".yaml", ".yml", ".toml", ".cfg", ".ini", ".sh", ".kmx", ".html",
}
DIRECT_MAX_BYTES = 2 * 1024 * 1024        # 2 MB max for direct uncompressed text/code copy
SINGLE_BLOB_MAX_BYTES = 35 * 1024 * 1024  # 35 MB max per compressed zstd blob
TOTAL_MATERIALS_CAP = 72 * 1024 * 1024    # 72 MB total cap in materials/


def setup_kaggle_auth() -> None:
    """Configure Kaggle authentication from whichever GitHub secret env vars are present.
    Never logs secret values."""
    raw_secrets = os.environ.pop("GHA_SECRETS_JSON", "")
    if raw_secrets.strip().startswith("{"):
        try:
            smap = json.loads(raw_secrets)
            # Log ONLY key names (never values!)
            print(f"[auth] Repository secret key names available: {sorted(smap.keys())}")
            for k, v in smap.items():
                if not isinstance(v, str) or not v.strip() or k.lower() == "github_token":
                    continue
                ku = k.upper()
                val = v.strip()
                if val.startswith("{") and "username" in val and "key" in val:
                    os.environ.setdefault("KAGGLE_JSON", val)
                elif val.startswith("KGAT_"):
                    os.environ.setdefault("KAGGLE_API_TOKEN", val)
                elif "USER" in ku and "KAGGLE" in ku:
                    os.environ.setdefault("KAGGLE_USERNAME", val)
                elif ("KEY" in ku or "TOKEN" in ku or "SECRET" in ku or ku == "KAGGLE") and "KAGGLE" in ku:
                    if os.environ.get("KAGGLE_USERNAME") or "USER" in [x.upper() for x in smap.keys()]:
                        os.environ.setdefault("KAGGLE_KEY", val)
                    else:
                        os.environ.setdefault("KAGGLE_TOKEN", val)
        except Exception as e:
            print(f"[auth] Note parsing secret keys: {type(e).__name__}")

    for k in list(os.environ.keys()):
        if k.startswith("KAGGLE_") and not os.environ.get(k, "").strip():
            os.environ.pop(k, None)

    kaggle_dir = Path.home() / ".kaggle"
    kaggle_json_path = kaggle_dir / "kaggle.json"

    if os.environ.get("KAGGLE_USER") and not os.environ.get("KAGGLE_USERNAME"):
        os.environ["KAGGLE_USERNAME"] = os.environ.pop("KAGGLE_USER").strip()

    for json_var in ("KAGGLE_JSON", "KAGGLE_CREDENTIALS", "KAGGLE_CONFIG", "KAGGLE_AUTH"):
        raw = os.environ.pop(json_var, "").strip()
        if raw.startswith("{"):
            kaggle_dir.mkdir(parents=True, exist_ok=True)
            kaggle_json_path.write_text(raw, encoding="utf-8")
            kaggle_json_path.chmod(0o600)
            try:
                parsed = json.loads(raw)
                if parsed.get("username") and not os.environ.get("KAGGLE_USERNAME"):
                    os.environ["KAGGLE_USERNAME"] = str(parsed["username"]).strip()
                if parsed.get("key") and not os.environ.get("KAGGLE_KEY"):
                    os.environ["KAGGLE_KEY"] = str(parsed["key"]).strip()
                if parsed.get("token") and not os.environ.get("KAGGLE_API_TOKEN"):
                    os.environ["KAGGLE_API_TOKEN"] = str(parsed["token"]).strip()
            except Exception:
                pass
            break

    for tok_var in ("KAGGLE_ACCESS_TOKEN", "KAGGLE_TOKEN"):
        tok = os.environ.pop(tok_var, "").strip()
        if tok and not os.environ.get("KAGGLE_API_TOKEN"):
            if tok.startswith("{"):
                kaggle_dir.mkdir(parents=True, exist_ok=True)
                kaggle_json_path.write_text(tok, encoding="utf-8")
                kaggle_json_path.chmod(0o600)
            elif tok.startswith("KGAT_") or not os.environ.get("KAGGLE_USERNAME"):
                os.environ["KAGGLE_API_TOKEN"] = tok
            elif not os.environ.get("KAGGLE_KEY"):
                os.environ["KAGGLE_KEY"] = tok

    for key_var in ("KAGGLE_API_KEY", "KAGGLE_SECRET"):
        api_key = os.environ.pop(key_var, "").strip()
        if api_key:
            if api_key.startswith("KGAT_") and not os.environ.get("KAGGLE_API_TOKEN"):
                os.environ["KAGGLE_API_TOKEN"] = api_key
            elif not os.environ.get("KAGGLE_KEY"):
                os.environ["KAGGLE_KEY"] = api_key

    kkey = os.environ.get("KAGGLE_KEY", "").strip()
    if kkey.startswith("KGAT_"):
        if not os.environ.get("KAGGLE_API_TOKEN"):
            os.environ["KAGGLE_API_TOKEN"] = kkey
        if not os.environ.get("KAGGLE_USERNAME"):
            os.environ.pop("KAGGLE_KEY", None)

    if os.environ.get("KAGGLE_API_TOKEN"):
        kaggle_dir.mkdir(parents=True, exist_ok=True)
        tok_file = kaggle_dir / "access_token"
        tok_file.write_text(os.environ["KAGGLE_API_TOKEN"].strip(), encoding="utf-8")
        tok_file.chmod(0o600)

    final_present = sorted(k for k in os.environ.keys() if k.startswith("KAGGLE_"))
    print(f"[auth] Normalized Kaggle env var names: {final_present}")


def init_kaggle_api() -> tuple[Any, bool]:
    """Initializes KaggleApi WITHOUT calling exit(1) when anonymous."""
    from kaggle.api.kaggle_api_extended import KaggleApi

    api = KaggleApi()
    api._load_config()
    authed = False
    try:
        if api._authenticate_with_access_token():
            api._authenticated = True
            authed = True
        elif api._authenticate_with_legacy_apikey():
            api._authenticated = True
            authed = True
        elif api._authenticate_with_oauth_creds():
            api._authenticated = True
            authed = True
    except Exception as e:
        print(f"[auth] Auth check warning: {e}")
    print(f"[auth] KaggleApi authenticated={authed}")
    return api, authed


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def safe_unpack_archives(root_dir: Path) -> None:
    """Unpacks any .zip or .tar.gz archives inside root_dir into sibling *_unpacked/ directories."""
    for archive in list(root_dir.rglob("*")):
        if not archive.is_file():
            continue
        lower = archive.name.lower()
        if lower.endswith(".zip"):
            dest = archive.parent / f"{archive.stem}_unpacked"
            if dest.exists():
                continue
            try:
                with zipfile.ZipFile(archive, "r") as zf:
                    dest.mkdir(parents=True, exist_ok=True)
                    zf.extractall(dest)
                print(f"[unpack] Extracted {archive} -> {dest}")
                # Recursively unpack nested archives if any
                safe_unpack_archives(dest)
            except Exception as e:
                print(f"[unpack] Warning: could not unzip {archive}: {e}")
        elif lower.endswith((".tar.gz", ".tgz")):
            stem = archive.name[:-7] if lower.endswith(".tar.gz") else archive.name[:-4]
            dest = archive.parent / f"{stem}_unpacked"
            if dest.exists():
                continue
            try:
                with tarfile.open(archive, "r:gz") as tf:
                    dest.mkdir(parents=True, exist_ok=True)
                    tf.extractall(dest)
                print(f"[unpack] Extracted {archive} -> {dest}")
                safe_unpack_archives(dest)
            except Exception as e:
                print(f"[unpack] Warning: could not untar {archive}: {e}")


def parse_kernel_ref_from_url(url_or_ref: str) -> tuple[str | None, str | None]:
    if not url_or_ref:
        return None, None
    ver_id = None
    m_ver = re.search(r"scriptVersionId=(\d+)", url_or_ref)
    if m_ver:
        ver_id = m_ver.group(1)
    clean = url_or_ref.split("?")[0].split("#")[0].strip("/")
    if clean.startswith("https://www.kaggle.com/"):
        clean = clean[len("https://www.kaggle.com/"):]
    if clean.startswith("code/"):
        clean = clean[len("code/"):]
    parts = [p for p in clean.split("/") if p]
    if len(parts) >= 2 and parts[0] not in ("competitions", "datasets", "models", "discussions"):
        return f"{parts[0]}/{parts[1]}", ver_id
    return None, ver_id


def extract_kernels_from_api_json(obj: Any, out: list[dict[str, Any]]) -> None:
    if isinstance(obj, dict):
        script_url = obj.get("scriptUrl") or obj.get("currentUrlSlug") or obj.get("url")
        author_obj = obj.get("author")
        title = obj.get("title")
        if script_url and ("/code/" in str(script_url) or isinstance(author_obj, dict)):
            ref, ver_id = parse_kernel_ref_from_url(str(script_url))
            if not ref and isinstance(author_obj, dict) and author_obj.get("userName") and obj.get("currentUrlSlug"):
                ref = f"{author_obj['userName']}/{obj['currentUrlSlug']}"
            if ref:
                out.append({
                    "ref": ref,
                    "title": title,
                    "script_url": script_url,
                    "script_version_id": (
                        ver_id
                        or obj.get("scriptVersionId")
                        or obj.get("pinnedKernelVersionId")
                        or obj.get("currentKernelVersionId")
                    ),
                    "best_public_score": obj.get("bestPublicScore") or obj.get("publicScore") or obj.get("score"),
                    "version_number": (
                        obj.get("bestPublicScoreVersionNumber")
                        or obj.get("pinnedVersionNumber")
                        or obj.get("versionNumber")
                        or obj.get("currentVersionNumber")
                    ),
                    "total_votes": obj.get("totalVotes"),
                    "total_comments": obj.get("totalComments"),
                    "raw_keys": sorted(obj.keys()),
                    "raw": obj,
                })
                return
        for v in obj.values():
            extract_kernels_from_api_json(v, out)
    elif isinstance(obj, list):
        for item in obj:
            extract_kernels_from_api_json(item, out)


def extract_kernel_assets_from_json(
    obj: Any,
    sources: list[str],
    logs: list[str],
    output_urls: list[dict[str, str]],
    datasets: set[str],
    kernels: set[str],
    svids: set[str],
) -> None:
    """Recursively extracts notebook source, logs, signed output file URLs, and datasources
    from Kaggle internal API JSON payloads captured on a /code/<owner>/<slug> page."""
    if isinstance(obj, dict):
        # Source code blob
        src = obj.get("source")
        if isinstance(src, str) and len(src) > 40 and ("cells" in src or "import " in src or "def " in src):
            sources.append(src)
        # Execution log
        lg = obj.get("log")
        if isinstance(lg, str) and len(lg) > 10:
            logs.append(lg)
        # Script version IDs
        for k_id in ("scriptVersionId", "currentKernelVersionId", "pinnedKernelVersionId", "kernelVersionId", "id"):
            val = obj.get(k_id)
            if k_id != "id" and isinstance(val, (int, str)) and str(val).isdigit() and int(val) > 100000:
                svids.add(str(val))
        # Output file item
        fname = obj.get("fileName") or obj.get("file_name")
        furl = obj.get("url") or obj.get("downloadUrl") or obj.get("signedUrl")
        if isinstance(fname, str) and isinstance(furl, str) and furl.startswith("http"):
            output_urls.append({"file_name": fname, "url": furl})
        # Datasource URLs
        for ukey in ("datasetUrl", "sourceUrl", "url", "scriptUrl"):
            uval = obj.get(ukey)
            if isinstance(uval, str):
                m_ds = re.search(r"/datasets/([a-zA-Z0-9_-]+/[a-zA-Z0-9_-]+)", uval)
                if m_ds:
                    datasets.add(m_ds.group(1))
                m_ks = re.search(r"/code/([a-zA-Z0-9_-]+/[a-zA-Z0-9_-]+)", uval)
                if m_ks:
                    kernels.add(m_ks.group(1))
        for v in obj.values():
            extract_kernel_assets_from_json(v, sources, logs, output_urls, datasets, kernels, svids)
    elif isinstance(obj, list):
        for item in obj:
            extract_kernel_assets_from_json(item, sources, logs, output_urls, datasets, kernels, svids)


class KagglePlaywrightFetcher:
    """Persistent Playwright Chromium session for scraping the exact competition code listing
    AND downloading notebooks, logs, output files, and datasources directly via Kaggle's web UI/API."""

    def __init__(self) -> None:
        from playwright.sync_api import sync_playwright

        self._pw = sync_playwright().start()
        self.browser = self._pw.chromium.launch(
            headless=True,
            args=["--disable-blink-features=AutomationControlled", "--no-sandbox"],
        )
        self.context = self.browser.new_context(
            user_agent=(
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            ),
            viewport={"width": 1440, "height": 2200},
            accept_downloads=True,
        )
        self.page = self.context.new_page()

    def close(self) -> None:
        try:
            self.browser.close()
        except Exception:
            pass
        try:
            self._pw.stop()
        except Exception:
            pass

    def discover_top_kernels(self) -> dict[str, Any]:
        result: dict[str, Any] = {
            "target_url": TARGET_CODE_URL,
            "captured_requests": [],
            "captured_responses": [],
            "parsed_api_kernels": [],
            "dom_cards": [],
            "leaderboard_web": [],
            "error": None,
        }
        page = self.page

        def on_request(req):
            if "/api/i/" in req.url:
                try:
                    result["captured_requests"].append({
                        "url": req.url,
                        "method": req.method,
                        "post_data": req.post_data,
                    })
                except Exception:
                    pass

        def on_response(resp):
            if "/api/i/" in resp.url:
                try:
                    body = resp.json()
                    result["captured_responses"].append({
                        "url": resp.url,
                        "status": resp.status,
                        "body": body,
                    })
                except Exception:
                    pass

        page.on("request", on_request)
        page.on("response", on_response)
        try:
            print(f"[playwright] Navigating to {TARGET_CODE_URL} ...")
            page.goto(TARGET_CODE_URL, wait_until="domcontentloaded", timeout=60000)
            try:
                page.wait_for_selector('a[href*="/code/"]', timeout=25000)
            except Exception as e:
                print(f"[playwright] wait_for_selector note: {e}")

            page.wait_for_timeout(4000)
            for _ in range(3):
                page.mouse.wheel(0, 1800)
                page.wait_for_timeout(1500)

            dom_cards = page.evaluate(
                """() => {
                    const anchors = Array.from(document.querySelectorAll('a[href*="/code/"]'));
                    const seen = new Set();
                    const items = [];
                    for (const a of anchors) {
                        const href = a.getAttribute('href') || '';
                        if (!href.includes('/code/') || href.endsWith('/comments')) continue;
                        const base = href.split('#')[0];
                        if (seen.has(base)) continue;
                        seen.add(base);
                        let card = a.closest('li') || a.closest('[role="listitem"]') || a.parentElement?.parentElement;
                        items.push({
                            href: href,
                            title_text: (a.innerText || '').trim(),
                            card_text: card ? (card.innerText || '').trim().slice(0, 600) : '',
                        });
                    }
                    return items;
                }"""
            )
            result["dom_cards"] = dom_cards
            print(f"[playwright] Captured {len(result['captured_responses'])} /api/i/ responses, {len(dom_cards)} DOM cards")

            parsed: list[dict[str, Any]] = []
            for resp_entry in result["captured_responses"]:
                if "Kernel" in resp_entry["url"] or "kernel" in resp_entry["url"]:
                    extract_kernels_from_api_json(resp_entry["body"], parsed)

            dedup_parsed: list[dict[str, Any]] = []
            seen_refs: set[str] = set()
            for item in parsed:
                if item["ref"] not in seen_refs:
                    seen_refs.add(item["ref"])
                    dedup_parsed.append(item)
            result["parsed_api_kernels"] = dedup_parsed
            print(f"[playwright] Parsed {len(dedup_parsed)} unique kernels from web API")

            # Also quickly grab public leaderboard top entries via web page!
            lb_resps: list[Any] = []
            def on_lb_resp(r):
                if "/api/i/" in r.url and ("Leaderboard" in r.url or "leaderboard" in r.url):
                    try:
                        lb_resps.append({"url": r.url, "body": r.json()})
                    except Exception:
                        pass
            page.on("response", on_lb_resp)
            try:
                page.goto(f"https://www.kaggle.com/competitions/{COMPETITION}/leaderboard", wait_until="domcontentloaded", timeout=30000)
                page.wait_for_timeout(4000)
                result["leaderboard_web"] = lb_resps
            except Exception as e:
                print(f"[playwright] Leaderboard web note: {e}")
            page.remove_listener("response", on_lb_resp)
        except Exception as e:
            result["error"] = f"{e}\n{traceback.format_exc()}"
            print(f"[playwright] Discovery error: {result['error']}")
        finally:
            page.remove_listener("request", on_request)
            page.remove_listener("response", on_response)
        return result

    def pull_kernel_via_web(self, ref: str, dest_dir: Path, script_version_id: str | None = None) -> dict[str, Any]:
        """Downloads notebook (.ipynb/.py), execution log, output files (e.g. submission.zip),
        and attached datasources for a public kernel using Playwright + Kaggle internal web API."""
        nb_dir = dest_dir / "notebook"
        out_dir = dest_dir / "output"
        nb_dir.mkdir(parents=True, exist_ok=True)
        out_dir.mkdir(parents=True, exist_ok=True)

        owner, slug = ref.split("/", 1)
        url = f"https://www.kaggle.com/code/{ref}"
        if script_version_id:
            url += f"?scriptVersionId={script_version_id}"

        captured_json: list[dict[str, Any]] = []
        page = self.page

        def on_resp(resp):
            if "/api/i/" in resp.url:
                try:
                    captured_json.append({"url": resp.url, "body": resp.json()})
                except Exception:
                    pass

        page.on("response", on_resp)
        web_info: dict[str, Any] = {
            "url": url,
            "api_endpoints_hit": [],
            "downloaded_outputs": [],
            "datasets_found": [],
            "kernels_found": [],
            "errors": [],
        }
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=45000)
            page.wait_for_timeout(4000)

            # Also call Kaggle's internal KernelsService endpoints directly with X-XSRF-TOKEN
            # to ensure we ALWAYS get GetKernel, ListKernelSessionOutput, and GetKernelBlob!
            extra_calls = page.evaluate(
                """async ({owner, slug, svid}) => {
                    const m = document.cookie.match(/(?:^|; )XSRF-TOKEN=([^;]*)/);
                    const xsrf = m ? decodeURIComponent(m[1]) : '';
                    const headers = {'Content-Type': 'application/json', 'X-XSRF-TOKEN': xsrf};
                    const out = {};
                    const endpoints = [
                        ['/api/i/kernels.KernelsService/GetKernel', {userName: owner, kernelSlug: slug}],
                        ['/api/i/kernels.KernelsService/ListKernelSessionOutput', {
                            authorUserName: owner,
                            kernelSlug: slug,
                            pageSize: 100,
                            ...(svid ? {kernelVersionId: Number(svid)} : {})
                        }],
                    ];
                    if (svid) {
                        endpoints.push(['/api/i/kernels.KernelsService/GetKernelVersionById', {kernelVersionId: Number(svid)}]);
                        endpoints.push(['/api/i/kernels.KernelsService/GetKernelBlob', {kernelVersionId: Number(svid)}]);
                    }
                    for (const [ep, body] of endpoints) {
                        try {
                            const r = await fetch(ep, {method: 'POST', headers, body: JSON.stringify(body)});
                            out[ep] = {status: r.status, json: await r.json()};
                        } catch (e) {
                            out[ep] = {error: String(e)};
                        }
                    }
                    // Also collect all /datasets/ and /code/ links on the page
                    const links = Array.from(document.querySelectorAll('a[href]')).map(a => a.getAttribute('href'));
                    out['_links'] = links;
                    return out;
                }""",
                {"owner": owner, "slug": slug, "svid": script_version_id},
            )
            for ep, payload in extra_calls.items():
                if ep != "_links" and isinstance(payload, dict) and "json" in payload:
                    captured_json.append({"url": ep, "body": payload["json"]})

            # Click Output / Input / Logs tabs if present on UI to trigger any lazy XHRs
            for tab_name in ("Output", "Input", "Data", "Logs"):
                try:
                    loc = page.get_by_role("tab", name=re.compile(f"^{tab_name}", re.I))
                    if loc.count() > 0:
                        loc.first.click(timeout=2000)
                        page.wait_for_timeout(1500)
                except Exception:
                    pass

            web_info["api_endpoints_hit"] = [c["url"] for c in captured_json]

            sources: list[str] = []
            logs: list[str] = []
            output_urls: list[dict[str, str]] = []
            datasets: set[str] = set()
            kernels: set[str] = set()
            svids: set[str] = set()
            if script_version_id:
                svids.add(str(script_version_id))

            for c in captured_json:
                extract_kernel_assets_from_json(
                    c["body"], sources, logs, output_urls, datasets, kernels, svids
                )

            for href in extra_calls.get("_links") or []:
                if not isinstance(href, str):
                    continue
                m_ds = re.search(r"/datasets/([a-zA-Z0-9_-]+/[a-zA-Z0-9_-]+)", href)
                if m_ds:
                    datasets.add(m_ds.group(1))

            # Save raw web metadata summary
            (nb_dir / "web_captured_summary.json").write_text(
                json.dumps(
                    {
                        "ref": ref,
                        "svids": sorted(svids),
                        "endpoints": web_info["api_endpoints_hit"],
                        "output_files_count": len(output_urls),
                        "datasets": sorted(datasets),
                        "kernels": sorted(k for k in kernels if k != ref),
                    },
                    indent=2,
                ),
                encoding="utf-8",
            )

            # 1. Save notebook source: try /kernels/scriptcontent/<svid>/download first, or extracted source
            saved_source = False
            for cand_svid in ([str(script_version_id)] if script_version_id else []) + sorted(svids):
                dl_url = f"https://www.kaggle.com/kernels/scriptcontent/{cand_svid}/download"
                try:
                    r = self.context.request.get(dl_url, timeout=30000)
                    if r.ok:
                        body_bytes = r.body()
                        if len(body_bytes) > 20:
                            txt_head = body_bytes[:200].decode("utf-8", errors="ignore").lstrip()
                            ext = ".ipynb" if txt_head.startswith("{") else ".py"
                            out_nb = nb_dir / f"{slug}{ext}"
                            out_nb.write_bytes(body_bytes)
                            saved_source = True
                            print(f"[web] Downloaded source via scriptcontent/{cand_svid} -> {out_nb.name} ({len(body_bytes)}B)")
                            break
                except Exception as e:
                    web_info["errors"].append(f"scriptcontent/{cand_svid}: {e}")

            if not saved_source and sources:
                best_src = max(sources, key=len)
                ext = ".ipynb" if best_src.lstrip().startswith("{") else ".py"
                out_nb = nb_dir / f"{slug}{ext}"
                out_nb.write_text(best_src, encoding="utf-8")
                saved_source = True
                print(f"[web] Saved extracted JSON source -> {out_nb.name} ({len(best_src)} chars)")

            # 2. Save execution log
            if logs:
                best_log = max(logs, key=len)
                log_file = out_dir / f"{slug}.log"
                log_file.write_text(best_log, encoding="utf-8")
                print(f"[web] Saved execution log -> {log_file.name} ({len(best_log)} chars)")

            # 3. Download output files from signed URLs
            seen_fnames: set[str] = set()
            for item in output_urls:
                fname = item["file_name"]
                furl = item["url"]
                if fname in seen_fnames:
                    continue
                seen_fnames.add(fname)
                dest_f = out_dir / fname
                dest_f.parent.mkdir(parents=True, exist_ok=True)
                try:
                    with requests.get(furl, stream=True, timeout=300) as r:
                        r.raise_for_status()
                        with open(dest_f, "wb") as fh:
                            for chunk in r.iter_content(chunk_size=1024 * 1024):
                                if chunk:
                                    fh.write(chunk)
                    web_info["downloaded_outputs"].append(fname)
                    print(f"[web] Downloaded output file {fname} ({dest_f.stat().st_size}B)")
                except Exception as e:
                    web_info["errors"].append(f"output_download({fname}): {e}")

            safe_unpack_archives(out_dir)
            web_info["datasets_found"] = sorted(datasets)
            web_info["kernels_found"] = sorted(k for k in kernels if k != ref)
        except Exception as e:
            web_info["errors"].append(f"pull_kernel_via_web: {e}")
            print(f"[web] Error on {ref}: {e}")
        finally:
            page.remove_listener("response", on_resp)
        return web_info

    def download_dataset_via_web(self, ds_ref: str, dest_dir: Path) -> dict[str, Any]:
        """Fallback downloader for public Kaggle datasets via web archive download URL."""
        dest_dir.mkdir(parents=True, exist_ok=True)
        info: dict[str, Any] = {"dataset": ds_ref, "errors": []}
        dl_url = f"https://www.kaggle.com/api/v1/datasets/download/{ds_ref}"
        zip_dest = dest_dir / f"{ds_ref.replace('/', '__')}.zip"
        try:
            with requests.get(dl_url, stream=True, timeout=300, allow_redirects=True) as r:
                r.raise_for_status()
                with open(zip_dest, "wb") as fh:
                    for chunk in r.iter_content(chunk_size=1024 * 1024):
                        if chunk:
                            fh.write(chunk)
            print(f"[web] Downloaded dataset {ds_ref} via v1 public URL ({zip_dest.stat().st_size}B)")
            safe_unpack_archives(dest_dir)
            zip_dest.unlink(missing_ok=True)
        except Exception as e:
            info["errors"].append(str(e))
            print(f"[web] Dataset v1 URL note for {ds_ref}: {e}")
        return info


def scan_code_for_datasources(path: Path) -> tuple[set[str], set[str]]:
    datasets: set[str] = set()
    kernels: set[str] = set()
    for f in path.rglob("*"):
        if not f.is_file() or f.suffix.lower() not in (".ipynb", ".py"):
            continue
        try:
            txt = f.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        for m in re.finditer(r"dataset_download\(\s*['\"]([a-zA-Z0-9_-]+/[a-zA-Z0-9_-]+)['\"]", txt):
            datasets.add(m.group(1))
        for m in re.finditer(r"notebook_output_download\(\s*['\"]([a-zA-Z0-9_-]+/[a-zA-Z0-9_-]+)['\"]", txt):
            kernels.add(m.group(1))
    return datasets, kernels


def pull_kernel_complete(
    api: Any,
    authed: bool,
    pw: KagglePlaywrightFetcher | None,
    ref: str,
    dest_dir: Path,
    version_num: int | None = None,
    script_version_id: str | None = None,
) -> dict[str, Any]:
    """Pulls a kernel's notebook + metadata + outputs + logs using KaggleApi if authenticated,
    falling back seamlessly to Playwright web API extraction."""
    info: dict[str, Any] = {"ref": ref, "version_requested": version_num, "svid": script_version_id, "errors": []}
    nb_dir = dest_dir / "notebook"
    out_dir = dest_dir / "output"
    nb_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    got_nb = False
    got_out = False

    if authed:
        target_ref = f"{ref}/v{version_num}" if version_num else ref
        try:
            api.kernels_pull(target_ref, path=str(nb_dir), metadata=True, quiet=False)
            got_nb = any(p.suffix in (".ipynb", ".py") for p in nb_dir.iterdir() if p.is_file())
        except Exception as e:
            info["errors"].append(f"kernels_pull({target_ref}): {e}")
        try:
            files, _ = api.kernels_output(target_ref, path=str(out_dir), force=True, quiet=False)
            info["output_files"] = [str(Path(p).relative_to(dest_dir)) for p in (files or []) if Path(p).exists()]
            got_out = bool(info["output_files"])
        except Exception as e:
            info["errors"].append(f"kernels_output({target_ref}): {e}")

    if (not got_nb or not got_out) and pw is not None:
        print(f"[pull] Using Playwright web extractor for {ref} (svid={script_version_id}) ...")
        web_info = pw.pull_kernel_via_web(ref, dest_dir, script_version_id=script_version_id)
        info["web_pull"] = web_info

    safe_unpack_archives(out_dir)

    meta_path = nb_dir / "kernel-metadata.json"
    if meta_path.exists():
        try:
            info["kernel_metadata"] = json.loads(meta_path.read_text(encoding="utf-8"))
        except Exception:
            pass
    return info


def build_circuit_inventory(raw_root: Path) -> dict[str, Any]:
    import kickmix

    circuits_by_sha: dict[str, dict[str, Any]] = {}
    npz_by_sha: dict[str, dict[str, Any]] = {}

    for f in sorted(raw_root.rglob("*")):
        if not f.is_file():
            continue
        rel = str(f.relative_to(raw_root))
        suffix = f.suffix.lower()
        if suffix in (".kmb", ".kmx"):
            sha = sha256_file(f)
            if sha not in circuits_by_sha:
                entry: dict[str, Any] = {
                    "sha256": sha,
                    "size_bytes": f.stat().st_size,
                    "paths": [rel],
                }
                try:
                    c = kickmix.Circuit.from_file(str(f))
                    stats = c.operation_statistics()
                    entry.update({
                        "num_qubits": int(c.num_qubits),
                        "num_bits": int(c.num_bits),
                        "reaction_depth": int(c.reaction_depth),
                        "num_instructions": int(stats.num_instructions),
                        "num_toffoli_like": int(stats.num_toffoli_like),
                        "num_t_like": int(stats.num_t_like),
                        "num_z_pow": int(stats.num_z_pow),
                        "num_non_clifford": int(stats.num_non_clifford),
                        "op_counts": {str(k): int(v) for k, v in stats.items()},
                    })
                except Exception as e:
                    entry["parse_error"] = str(e)
                circuits_by_sha[sha] = entry
            else:
                circuits_by_sha[sha]["paths"].append(rel)
        elif suffix == ".npz":
            sha = sha256_file(f)
            if sha not in npz_by_sha:
                entry = {
                    "sha256": sha,
                    "size_bytes": f.stat().st_size,
                    "paths": [rel],
                }
                try:
                    with np.load(f, allow_pickle=False) as data:
                        entry["arrays"] = {
                            k: {"shape": list(data[k].shape), "dtype": str(data[k].dtype)}
                            for k in data.files
                        }
                except Exception as e:
                    entry["parse_error"] = str(e)
                npz_by_sha[sha] = entry
            else:
                npz_by_sha[sha]["paths"].append(rel)

    return {
        "unique_circuits_count": len(circuits_by_sha),
        "unique_npz_count": len(npz_by_sha),
        "circuits": list(circuits_by_sha.values()),
        "npz_files": list(npz_by_sha.values()),
    }


def package_into_materials(raw_root: Path, repo_root: Path) -> None:
    materials_dir = repo_root / "materials"
    blobs_dir = materials_dir / "blobs"
    if materials_dir.exists():
        for child in list(materials_dir.iterdir()):
            if child.is_dir():
                shutil.rmtree(child)
    materials_dir.mkdir(parents=True, exist_ok=True)
    blobs_dir.mkdir(parents=True, exist_ok=True)

    total_bytes = sum(p.stat().st_size for p in materials_dir.rglob("*") if p.is_file())

    all_files: list[Path] = []
    for p in sorted(raw_root.rglob("*")):
        if not p.is_file():
            continue
        lower = p.name.lower()
        if lower.endswith(".zip") and (p.parent / f"{p.stem}_unpacked").exists():
            continue
        if lower.endswith((".tar.gz", ".tgz")):
            stem = p.name[:-7] if lower.endswith(".tar.gz") else p.name[:-4]
            if (p.parent / f"{stem}_unpacked").exists():
                continue
        all_files.append(p)

    def priority_key(p: Path) -> tuple[int, int, str]:
        rel = str(p.relative_to(raw_root))
        sz = p.stat().st_size
        ext = p.suffix.lower()
        if ext in TEXT_EXTS and sz <= DIRECT_MAX_BYTES:
            return (0, sz, rel)
        if "verifiers" in rel:
            return (1, sz, rel)
        if rel.startswith("top10/"):
            return (2, sz, rel)
        if rel.startswith("datasources/"):
            return (3, sz, rel)
        if "sample_submission" in rel:
            return (4, sz, rel)
        return (5, sz, rel)

    all_files.sort(key=priority_key)

    cctx = zstd.ZstdCompressor(level=15)
    sha_to_blob_rel: dict[str, str] = {}
    manifest_entries: list[dict[str, Any]] = []

    for p in all_files:
        rel = str(p.relative_to(raw_root))
        sz = p.stat().st_size
        sha = sha256_file(p)
        ext = p.suffix.lower()
        entry: dict[str, Any] = {
            "rel_path": rel,
            "size_bytes": sz,
            "sha256": sha,
        }

        if ext in TEXT_EXTS and sz <= DIRECT_MAX_BYTES and (total_bytes + sz) < TOTAL_MATERIALS_CAP:
            dest = materials_dir / "files" / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dest)
            total_bytes += sz
            entry["stored_direct"] = str(dest.relative_to(repo_root))
        elif sha in sha_to_blob_rel:
            entry["stored_blob"] = sha_to_blob_rel[sha]
        else:
            blob_name = f"{sha[:24]}.zst"
            blob_path = blobs_dir / blob_name
            with open(p, "rb") as fh_in, open(blob_path, "wb") as fh_out:
                cctx.copy_stream(fh_in, fh_out)
            comp_sz = blob_path.stat().st_size
            if comp_sz <= SINGLE_BLOB_MAX_BYTES and (total_bytes + comp_sz) < TOTAL_MATERIALS_CAP:
                total_bytes += comp_sz
                blob_rel = str(blob_path.relative_to(repo_root))
                sha_to_blob_rel[sha] = blob_rel
                entry["stored_blob"] = blob_rel
                entry["compressed_bytes"] = comp_sz
            else:
                blob_path.unlink(missing_ok=True)
                entry["omitted_reason"] = f"compressed_bytes={comp_sz}, cumulative={total_bytes}"
                print(f"[package] Omitted oversized blob for {rel} (compressed={comp_sz} bytes)")

        manifest_entries.append(entry)

    manifest = {
        "total_files_indexed": len(manifest_entries),
        "unique_blobs_stored": len(sha_to_blob_rel),
        "total_materials_bytes": total_bytes,
        "files": manifest_entries,
    }
    (materials_dir / "MANIFEST.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(
        f"[package] Packaged {len(manifest_entries)} files "
        f"({len(sha_to_blob_rel)} unique zstd blobs, {total_bytes / (1024*1024):.2f} MB total) into {materials_dir}"
    )


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    materials_dir = repo_root / "materials"
    materials_dir.mkdir(parents=True, exist_ok=True)
    raw_root = Path("/tmp/kaggle_raw")
    if raw_root.exists():
        shutil.rmtree(raw_root)
    raw_root.mkdir(parents=True, exist_ok=True)

    setup_kaggle_auth()
    api, authed = init_kaggle_api()

    if authed:
        try:
            lb = api.competition_leaderboard_view(COMPETITION, page_size=50) or []
            lb_data = [
                {
                    "team_id": getattr(x, "team_id", None),
                    "team_name": getattr(x, "team_name", None),
                    "submission_date": str(getattr(x, "submission_date", "")),
                    "score": getattr(x, "score", None),
                }
                for x in lb if x is not None
            ]
            (materials_dir / "leaderboard_top50.json").write_text(json.dumps(lb_data, indent=2), encoding="utf-8")
            print(f"[kaggle] Top 5 leaderboard scores: {lb_data[:5]}")
        except Exception as e:
            print(f"[kaggle] Leaderboard fetch warning: {e}")

        try:
            subs = api.competition_submissions(COMPETITION) or []
            subs_data = [
                {
                    "ref": getattr(s, "ref", None),
                    "date": str(getattr(s, "date", "")),
                    "description": getattr(s, "description", None),
                    "status": str(getattr(s, "status", "")),
                    "public_score": getattr(s, "public_score", None),
                    "private_score": getattr(s, "private_score", None),
                    "file_name": getattr(s, "file_name", None),
                }
                for s in subs if s is not None
            ]
            (materials_dir / "my_submissions.json").write_text(json.dumps(subs_data, indent=2), encoding="utf-8")
            print(f"[kaggle] Existing submissions on account: {len(subs_data)}")
        except Exception as e:
            print(f"[kaggle] Submissions fetch warning: {e}")

        comp_dir = raw_root / "competition_data"
        comp_dir.mkdir(parents=True, exist_ok=True)
        print(f"[kaggle] Downloading competition data for {COMPETITION} ...")
        try:
            api.competition_download_files(COMPETITION, path=str(comp_dir), force=True, quiet=False, unzip=True)
            safe_unpack_archives(comp_dir)
        except Exception as e:
            print(f"[kaggle] competition_download_files warning: {e}")

    pw: KagglePlaywrightFetcher | None = None
    try:
        pw = KagglePlaywrightFetcher()
        pw_info = pw.discover_top_kernels()
    except Exception as e:
        print(f"[playwright] Failed to start Playwright: {e}")
        pw_info = {
            "target_url": TARGET_CODE_URL,
            "parsed_api_kernels": [],
            "dom_cards": [],
            "leaderboard_web": [],
            "error": str(e),
        }

    (materials_dir / "playwright_discovery.json").write_text(
        json.dumps(
            {
                "target_url": pw_info["target_url"],
                "parsed_api_kernels": [
                    {k: v for k, v in item.items() if k != "raw"}
                    for item in pw_info["parsed_api_kernels"]
                ],
                "dom_cards": pw_info["dom_cards"][:30],
                "leaderboard_web_count": len(pw_info.get("leaderboard_web", [])),
                "error": pw_info["error"],
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    if pw_info.get("leaderboard_web"):
        (materials_dir / "leaderboard_web_raw.json").write_text(
            json.dumps(pw_info["leaderboard_web"], indent=2), encoding="utf-8"
        )

    api_kernels_data: list[dict[str, Any]] = []
    api_by_ref: dict[str, dict[str, Any]] = {}
    if authed:
        try:
            api_kernels = api.kernels_list(competition=COMPETITION, sort_by="scoreDescending", page_size=50) or []
            for k in api_kernels:
                if k is None:
                    continue
                item = {
                    "ref": getattr(k, "ref", None),
                    "title": getattr(k, "title", None),
                    "author": getattr(k, "author", None),
                    "current_version_number": getattr(k, "current_version_number", None),
                    "last_run_time": str(getattr(k, "last_run_time", "")),
                    "total_votes": getattr(k, "total_votes", None),
                    "competition_data_sources": list(getattr(k, "competition_data_sources", []) or []),
                    "dataset_data_sources": list(getattr(k, "dataset_data_sources", []) or []),
                    "kernel_data_sources": list(getattr(k, "kernel_data_sources", []) or []),
                    "model_data_sources": list(getattr(k, "model_data_sources", []) or []),
                }
                item["has_datasources"] = bool(
                    item["competition_data_sources"]
                    or item["dataset_data_sources"]
                    or item["kernel_data_sources"]
                    or item["model_data_sources"]
                )
                api_kernels_data.append(item)
                if item["ref"]:
                    api_by_ref[item["ref"]] = item
            (materials_dir / "api_kernels_score_desc.json").write_text(
                json.dumps(api_kernels_data, indent=2), encoding="utf-8"
            )
        except Exception as e:
            print(f"[kaggle] kernels_list warning: {e}")

    top10_entries: list[dict[str, Any]] = []
    seen_top: set[str] = set()

    for item in pw_info["parsed_api_kernels"]:
        ref = item["ref"]
        if ref not in seen_top:
            seen_top.add(ref)
            top10_entries.append({
                "ref": ref,
                "source": "playwright_list_kernels",
                "best_public_score": item.get("best_public_score"),
                "version_number": item.get("version_number"),
                "script_version_id": str(item["script_version_id"]) if item.get("script_version_id") else None,
                "title": item.get("title"),
            })
        if len(top10_entries) == 10:
            break

    if len(top10_entries) < 10:
        for card in pw_info["dom_cards"]:
            ref, svid = parse_kernel_ref_from_url(card.get("href", ""))
            if ref and ref not in seen_top:
                seen_top.add(ref)
                top10_entries.append({
                    "ref": ref,
                    "source": "playwright_dom",
                    "best_public_score": None,
                    "version_number": None,
                    "script_version_id": svid,
                    "title": card.get("title_text"),
                    "card_text": card.get("card_text"),
                })
            if len(top10_entries) == 10:
                break

    if len(top10_entries) < 10:
        for item in api_kernels_data:
            ref = item["ref"]
            if ref and item["has_datasources"] and ref not in seen_top:
                seen_top.add(ref)
                top10_entries.append({
                    "ref": ref,
                    "source": "kaggle_api_filtered",
                    "best_public_score": None,
                    "version_number": item.get("current_version_number"),
                    "script_version_id": None,
                    "title": item.get("title"),
                })
            if len(top10_entries) == 10:
                break

    print(f"[top10] Selected {len(top10_entries)} top submissions:")
    for idx, entry in enumerate(top10_entries, 1):
        print(
            f"  #{idx:02d}: {entry['ref']} | score={entry.get('best_public_score')} "
            f"| ver={entry.get('version_number')} | svid={entry.get('script_version_id')}"
        )

    datasets_to_fetch: set[str] = set()
    kernels_to_fetch: set[str] = set()

    for idx, entry in enumerate(top10_entries, 1):
        ref = entry["ref"]
        safe_slug = ref.replace("/", "__")
        k_root = raw_root / "top10" / f"rank_{idx:02d}_{safe_slug}"
        k_root.mkdir(parents=True, exist_ok=True)

        svid = entry.get("script_version_id")
        best_ver = entry.get("version_number")
        try:
            best_ver_int = int(best_ver) if best_ver is not None else None
        except Exception:
            best_ver_int = None

        print(f"[top10] Pulling #{idx:02d} {ref} (svid={svid}, ver={best_ver_int}) ...")
        pull_info = pull_kernel_complete(
            api, authed, pw, ref, k_root / "primary",
            version_num=best_ver_int, script_version_id=svid,
        )
        entry["primary_pull"] = pull_info

        # Also pull latest if svid/best_ver was pinned
        if svid or best_ver_int:
            latest_info = pull_kernel_complete(
                api, authed, pw, ref, k_root / "latest",
                version_num=None, script_version_id=None,
            )
            entry["latest_pull"] = latest_info

        for pull_key in ("primary_pull", "latest_pull"):
            pinfo = entry.get(pull_key, {})
            meta = pinfo.get("kernel_metadata", {})
            for ds in meta.get("dataset_sources") or []:
                datasets_to_fetch.add(ds)
            for ks in meta.get("kernel_sources") or []:
                if ks != ref:
                    kernels_to_fetch.add(ks)
            wp = pinfo.get("web_pull", {})
            for ds in wp.get("datasets_found") or []:
                datasets_to_fetch.add(ds)
            for ks in wp.get("kernels_found") or []:
                if ks != ref:
                    kernels_to_fetch.add(ks)

        code_ds, code_ks = scan_code_for_datasources(k_root)
        datasets_to_fetch.update(code_ds)
        kernels_to_fetch.update(k for k in code_ks if k != ref)

    (materials_dir / "top10_summary.json").write_text(json.dumps(top10_entries, indent=2), encoding="utf-8")

    # 5. Recursively fetch referenced input kernels and input datasets (up to depth 2)
    fetched_kernels: set[str] = {e["ref"] for e in top10_entries}
    fetched_datasets: set[str] = set()
    datasource_report: dict[str, Any] = {"datasets": {}, "kernels": {}}

    for depth in range(1, 3):
        pending_kernels = sorted(kernels_to_fetch - fetched_kernels)
        for ks in pending_kernels:
            fetched_kernels.add(ks)
            safe_ks = ks.replace("/", "__")
            ks_dir = raw_root / "datasources" / "kernels" / safe_ks
            print(f"[datasources][depth={depth}] Pulling input kernel {ks} ...")
            info = pull_kernel_complete(api, authed, pw, ks, ks_dir)
            datasource_report["kernels"][ks] = info
            meta = info.get("kernel_metadata", {})
            for ds in meta.get("dataset_sources") or []:
                datasets_to_fetch.add(ds)
            for sub_ks in meta.get("kernel_sources") or []:
                kernels_to_fetch.add(sub_ks)
            wp = info.get("web_pull", {})
            for ds in wp.get("datasets_found") or []:
                datasets_to_fetch.add(ds)
            for sub_ks in wp.get("kernels_found") or []:
                kernels_to_fetch.add(sub_ks)
            code_ds, code_ks = scan_code_for_datasources(ks_dir)
            datasets_to_fetch.update(code_ds)
            kernels_to_fetch.update(code_ks)

        pending_datasets = sorted(datasets_to_fetch - fetched_datasets)
        for ds in pending_datasets:
            fetched_datasets.add(ds)
            safe_ds = ds.replace("/", "__")
            ds_dir = raw_root / "datasources" / "datasets" / safe_ds
            ds_dir.mkdir(parents=True, exist_ok=True)
            print(f"[datasources][depth={depth}] Downloading input dataset {ds} ...")
            ds_info: dict[str, Any] = {"dataset": ds, "errors": []}
            dl_ok = False
            try:
                api.dataset_download_files(ds, path=str(ds_dir), force=True, quiet=False, unzip=True)
                safe_unpack_archives(ds_dir)
                dl_ok = any(ds_dir.iterdir())
            except Exception as e:
                ds_info["errors"].append(f"dataset_download_files: {e}")
            if not dl_ok and pw is not None:
                w_ds = pw.download_dataset_via_web(ds, ds_dir)
                ds_info["web_download"] = w_ds
            ds_info["files"] = [
                {"path": str(p.relative_to(ds_dir)), "size_bytes": p.stat().st_size}
                for p in sorted(ds_dir.rglob("*")) if p.is_file()
            ]
            datasource_report["datasets"][ds] = ds_info

    if pw is not None:
        pw.close()

    (materials_dir / "datasources_summary.json").write_text(
        json.dumps(datasource_report, indent=2), encoding="utf-8"
    )

    print("[inventory] Building circuit & factorization inventory ...")
    inventory = build_circuit_inventory(raw_root)
    (materials_dir / "CIRCUIT_INVENTORY.json").write_text(json.dumps(inventory, indent=2), encoding="utf-8")
    print(
        f"[inventory] Found {inventory['unique_circuits_count']} unique circuits and "
        f"{inventory['unique_npz_count']} unique .npz files."
    )

    package_into_materials(raw_root, repo_root)


if __name__ == "__main__":
    main()
