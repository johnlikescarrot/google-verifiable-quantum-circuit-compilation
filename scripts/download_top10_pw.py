#!/usr/bin/env python3
"""Download top-10 VQCC notebooks using a headless browser (Playwright).

Kaggle pages are client-side React apps; data arrives via XHR JSON. We render the
pages, intercept API responses, and extract:
  - the kernel list (scoreDescending) -> top 10
  - each notebook's kernelId / versionId, source .ipynb, output files, logs, inputs

Public source + output files need no auth. Everything saved under kaggle_downloads/.
"""
import json
import re
import sys
import time
import hashlib
import pathlib
import urllib.request

COMP = "google-verifiable-quantum-circuit-compilation"
BASE = "https://www.kaggle.com"
CODE_URL = (f"{BASE}/competitions/{COMP}/code?competitionId=161954"
            "&sortBy=scoreDescending&excludeNonAccessedDatasources=true")
OUT = pathlib.Path("kaggle_downloads")
RAW = OUT / "_raw"
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Safari/537.36")

# Verified from the live code page (scoreDescending) on 2026-12-04 via rendered fetch.
TOP10_FALLBACK = [
    ("kozykappa", "vqcc-33-62344-where-the-frontier-is-tight", 33.62344),
    ("dennis6886", "quantum-circuits-21-37712-fused-dqi-reproduction", 33.62344),
    ("areebbb", "qai-trim-the-loader-tune-the-circuit-33-62344", 33.62344),
    ("alexchilton", "33-62-lb-which-circuits-survive-private-salt", 33.62344),
    ("ozertuu", "google-quantum-ai-vqcc-33-62344-sota-apex", 33.62344),
    ("mizeroluckygall", "quantum-circuits-33-62344-one-norm-kink-refit", 33.62344),
    ("jinusun", "vqcc-lb-33-62344-slack-step-kink-audit", 33.62344),
    ("goodpjw2008", "qcc-past-the-one-norm-kink-lb-33-62344", 33.62344),
    ("prvsiyan", "verifier-guided-quantum-circuit-optimization", 33.62343),
    ("ghazarosbarseghyan91", "vqcc-eda-errors-ablation-explainability-etc", 33.62343),
]

def log(*a):
    print(*a, flush=True)

def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, str):
        data = data.encode("utf-8")
    path.write_bytes(data)
    return len(data)

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()

def http_get(url, binary=True, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=180) as r:
                return r.read()
        except Exception as e:
            log(f"    http_get err {e} :: {url[:120]}")
            time.sleep(2 + 2 * i)
    return None

def main():
    from playwright.sync_api import sync_playwright
    OUT.mkdir(parents=True, exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)
    manifest = {"competition": COMP, "notebooks": []}
    api_dump = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
        ctx = browser.new_context(user_agent=UA, accept_downloads=True,
                                  viewport={"width": 1400, "height": 1000})
        page = ctx.new_page()

        def on_response(resp):
            u = resp.url
            if "/api/i/" in u or "KernelsService" in u or "ListKernels" in u:
                try:
                    ct = resp.headers.get("content-type", "")
                    if "json" in ct:
                        body = resp.json()
                        api_dump.append({"url": u, "body": body})
                except Exception:
                    pass
        page.on("response", on_response)

        log("== Rendering code list page ==")
        try:
            page.goto(CODE_URL, wait_until="domcontentloaded", timeout=90000)
            page.wait_for_timeout(8000)
            try:
                page.wait_for_load_state("networkidle", timeout=30000)
            except Exception:
                pass
        except Exception as e:
            log(f"  goto err {e}")
        save(RAW / "code_list_rendered.html", page.content())
        save(RAW / "code_list_api.json", json.dumps(api_dump, indent=2)[:6000000])
        log(f"  intercepted {len(api_dump)} API responses")

        # Extract kernel links + scores from DOM
        dom_items = page.evaluate("""() => {
            const out = [];
            const seen = new Set();
            document.querySelectorAll('a[href*="/code/"]').forEach(a => {
                const m = a.getAttribute('href').match(/\\/code\\/([^\\/]+)\\/([^\\/?#]+)/);
                if (!m) return;
                const key = m[1] + '/' + m[2];
                if (seen.has(key)) return;
                seen.add(key);
                out.push({user: m[1], slug: m[2], text: (a.textContent||'').trim().slice(0,200)});
            });
            return out;
        }""")
        save(RAW / "code_list_dom.json", json.dumps(dom_items, indent=2))
        log(f"  DOM kernel links: {len(dom_items)}")

        # Try to build scored list from API dump
        kernels = {}
        def walk(o):
            if isinstance(o, dict):
                slug = o.get("kernelSlug") or o.get("slug")
                user = o.get("authorUserName") or o.get("userName")
                if isinstance(o.get("author"), dict):
                    user = user or o["author"].get("userName")
                kid = o.get("kernelId") or o.get("id")
                score = o.get("publicScore") or o.get("bestScore") or o.get("score")
                if slug and user and (kid or score is not None):
                    kernels[(user, slug)] = {"user": user, "slug": slug, "kernelId": kid,
                                             "score": score, "title": o.get("title") or slug}
                for v in o.values():
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
        walk(api_dump)
        log(f"  API kernels: {len(kernels)}")

        if kernels:
            def sk(v):
                try:
                    return -float(v["score"])
                except (TypeError, ValueError):
                    return 1e9
            top = sorted(kernels.values(), key=sk)[:10]
        else:
            top = [{"user": u, "slug": s, "score": sc, "kernelId": None, "title": s}
                   for u, s, sc in TOP10_FALLBACK]
        save(OUT / "top10_list.json", json.dumps(top, indent=2))
        log("== Top 10 ==")
        for i, v in enumerate(top, 1):
            log(f"  {i}. {v['user']}/{v['slug']} score={v.get('score')}")

        # Download each notebook
        for rank, v in enumerate(top, 1):
            user, slug = v["user"], v["slug"]
            ndir = OUT / f"{rank:02d}_{user}__{slug}"
            ndir.mkdir(parents=True, exist_ok=True)
            entry = {"rank": rank, **v, "files": []}
            log(f"== [{rank}] {user}/{slug} ==")
            api_dump.clear()
            nb_url = f"{BASE}/code/{user}/{slug}"
            try:
                page.goto(nb_url, wait_until="domcontentloaded", timeout=90000)
                page.wait_for_timeout(6000)
            except Exception as e:
                log(f"  goto err {e}")
            content = page.content()
            save(ndir / "page.html", content)
            save(ndir / "page_api.json", json.dumps(api_dump, indent=2)[:6000000])
            # kernel id / version
            kid = v.get("kernelId")
            ver = None
            m = re.search(r'kaggleusercontent\.com/kf/(\d+)', content)
            if m and not kid:
                kid = int(m.group(1))
            for mm in re.finditer(r'"(?:currentScriptVersionId|scriptVersionId|kernelVersionId)"\s*:\s*(\d+)', content):
                ver = int(mm.group(1))
            def walkid(o):
                nonlocal kid, ver
                if isinstance(o, dict):
                    for kk, vv in o.items():
                        if kk in ("kernelId",) and isinstance(vv, int) and not kid:
                            kid = vv
                        if kk in ("currentScriptVersionId", "scriptVersionId", "kernelVersionId") and isinstance(vv, int):
                            ver = vv
                        walkid(vv)
                elif isinstance(o, list):
                    for vv in o:
                        walkid(vv)
            walkid(api_dump)
            entry["kernelId"] = kid
            entry["versionId"] = ver
            log(f"  kernelId={kid} versionId={ver}")

            # source download
            src = None
            for cid in [ver, kid]:
                if not cid:
                    continue
                src = http_get(f"{BASE}/kernels/scriptcontent/{cid}/download")
                if src and src[:1] in (b"{", b"["):
                    log(f"  source via scriptcontent/{cid}: {len(src)} bytes")
                    break
                src = None
            if src is None:
                # try the /download redirect
                d = http_get(f"{nb_url}/download")
                if d and d[:1] in (b"{", b"["):
                    src = d
            if src:
                pth = ndir / "notebook.ipynb"
                save(pth, src)
                entry["files"].append({"name": "notebook.ipynb", "size": len(src), "sha256": sha256(pth)})
            else:
                log("  WARNING: no source downloaded")

            # output tab -> kaggleusercontent file URLs
            out_urls = set(re.findall(r'https://www\.kaggleusercontent\.com/[^\s"\'<>\\]+', content))
            try:
                page.goto(f"{nb_url}/output", wait_until="domcontentloaded", timeout=60000)
                page.wait_for_timeout(5000)
                oc = page.content()
                save(ndir / "output_page.html", oc)
                out_urls |= set(re.findall(r'https://www\.kaggleusercontent\.com/[^\s"\'<>\\]+', oc))
                # also anchor hrefs that point to output downloads
                hrefs = page.eval_on_selector_all("a[href]", "els => els.map(e => e.href)")
                for h in hrefs:
                    if "kaggleusercontent" in h or "/download" in h:
                        out_urls.add(h)
            except Exception as e:
                log(f"  output tab err {e}")
            out_urls = sorted(out_urls)
            save(ndir / "output_urls.json", json.dumps(out_urls, indent=2))
            log(f"  output URLs: {len(out_urls)}")
            for u in out_urls:
                fname = u.split("?")[0].rstrip("/").split("/")[-1] or "file"
                fname = re.sub(r'[^A-Za-z0-9_.\-]', '_', fname)[:120]
                data = http_get(u)
                if data is None:
                    continue
                pth = ndir / "output" / fname
                save(pth, data)
                entry["files"].append({"name": f"output/{fname}", "size": len(data),
                                       "sha256": sha256(pth), "url": u})
                log(f"    output {fname}: {len(data)} bytes")

            # logs tab
            try:
                page.goto(f"{nb_url}/log", wait_until="domcontentloaded", timeout=60000)
                page.wait_for_timeout(4000)
                logtext = page.evaluate("() => document.body.innerText")
                save(ndir / "logs.txt", logtext)
            except Exception as e:
                log(f"  log tab err {e}")
            # input tab
            try:
                page.goto(f"{nb_url}/input", wait_until="domcontentloaded", timeout=60000)
                page.wait_for_timeout(4000)
                intext = page.evaluate("() => document.body.innerText")
                save(ndir / "inputs.txt", intext)
            except Exception as e:
                log(f"  input tab err {e}")

            manifest["notebooks"].append(entry)
            save(OUT / "manifest.json", json.dumps(manifest, indent=2))

        browser.close()
    log("== DONE ==")
    save(OUT / "manifest.json", json.dumps(manifest, indent=2))
    return 0

if __name__ == "__main__":
    sys.exit(main())
