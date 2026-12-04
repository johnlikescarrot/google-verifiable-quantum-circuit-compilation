#!/usr/bin/env python3
"""Download top-10 VQCC notebooks via headless browser; commit incrementally to the PR.

Kaggle pages are client-side React apps. We render them, intercept API JSON, and
extract kernel ids, source .ipynb, output files, logs, inputs. Public source/output
files need no auth. Small files are committed to git after each notebook (continuous
sync); files >40MB go to large_files/ (uploaded as an Actions artifact, not committed).
A run log is committed to kaggle_downloads/_raw/run_log.txt for debugging.
"""
import json
import os
import re
import subprocess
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
LARGE = pathlib.Path("large_files")
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Safari/537.36")
BRANCH = os.environ.get("BRANCH", "arena/100778a2-google-verifiable-quantum-circ")
LARGE_LIMIT = 40 * 1024 * 1024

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

LOG_FH = None
def log(*a):
    msg = " ".join(str(x) for x in a)
    print(msg, flush=True)
    if LOG_FH:
        LOG_FH.write(msg + "\n"); LOG_FH.flush()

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

def git_sync(msg):
    """Commit small files and push (rebase to avoid conflicts). Best-effort."""
    try:
        subprocess.run(["git", "config", "user.name", "github-actions[bot]"], check=False)
        subprocess.run(["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"], check=False)
        subprocess.run(["git", "add", "kaggle_downloads", "large_files_manifest.json"], check=False)
        r = subprocess.run(["git", "diff", "--cached", "--quiet"])
        if r.returncode == 0:
            return
        subprocess.run(["git", "commit", "-m", f"{msg} [skip ci]"], check=False)
        for attempt in range(3):
            subprocess.run(["git", "pull", "--rebase", "origin", BRANCH], check=False)
            r = subprocess.run(["git", "push", "origin", f"HEAD:{BRANCH}"], capture_output=True, text=True)
            if r.returncode == 0:
                log(f"  git_sync OK: {msg}")
                return
            log(f"  git push retry {attempt}: {r.stderr.strip()[:200]}")
            time.sleep(2)
    except Exception as e:
        log(f"  git_sync err {e}")

def move_large(ndir, rank):
    """Move >40MB files from notebook dir to large_files; record manifest."""
    moved = []
    for p in list(ndir.rglob("*")):
        if p.is_file() and p.stat().st_size > LARGE_LIMIT:
            rel = p.relative_to(OUT)
            dest = LARGE / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            sz = p.stat().st_size
            h = sha256(p)
            p.rename(dest)
            moved.append({"path": str(rel), "size": sz, "sha256": h})
    if moved:
        mf = pathlib.Path("large_files_manifest.json")
        existing = json.loads(mf.read_text()) if mf.exists() else []
        existing.extend(moved)
        mf.write_text(json.dumps(existing, indent=2))
    return moved

def http_get(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=240) as r:
                return r.read()
        except Exception as e:
            log(f"    http_get err {e} :: {url[:110]}")
            time.sleep(2 + 2 * i)
    return None

def main():
    global LOG_FH
    OUT.mkdir(parents=True, exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)
    LARGE.mkdir(parents=True, exist_ok=True)
    LOG_FH = open(RAW / "run_log.txt", "a")
    log(f"\n===== RUN {time.strftime('%Y-%m-%d %H:%M:%S')} =====")
    manifest = {"competition": COMP, "notebooks": []}
    api_dump = []

    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
        ctx = browser.new_context(user_agent=UA, accept_downloads=True,
                                  viewport={"width": 1400, "height": 1000})
        page = ctx.new_page()

        def on_response(resp):
            u = resp.url
            if "/api/i/" in u or "KernelsService" in u:
                try:
                    if "json" in resp.headers.get("content-type", ""):
                        api_dump.append({"url": u, "body": resp.json()})
                except Exception:
                    pass
        page.on("response", on_response)

        log("== Rendering code list ==")
        try:
            page.goto(CODE_URL, wait_until="domcontentloaded", timeout=90000)
            page.wait_for_timeout(9000)
        except Exception as e:
            log(f"  goto err {e}")
        save(RAW / "code_list_rendered.html", page.content())
        save(RAW / "code_list_api.json", json.dumps(api_dump, indent=2)[:8000000])
        log(f"  intercepted {len(api_dump)} API responses")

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
        for i, v in enumerate(top, 1):
            log(f"  {i}. {v['user']}/{v['slug']} score={v.get('score')}")
        git_sync("collect: top10 list")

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
                page.wait_for_timeout(7000)
            except Exception as e:
                log(f"  goto err {e}")
            content = page.content()
            save(ndir / "page.html", content)
            save(ndir / "page_api.json", json.dumps(api_dump, indent=2)[:8000000])
            kid = v.get("kernelId"); ver = None
            m = re.search(r'kaggleusercontent\.com/kf/(\d+)', content)
            if m and not kid:
                kid = int(m.group(1))
            for mm in re.finditer(r'"(?:currentScriptVersionId|scriptVersionId|kernelVersionId)"\s*:\s*(\d+)', content):
                ver = int(mm.group(1))
            def walkid(o):
                nonlocal kid, ver
                if isinstance(o, dict):
                    for kk, vv in o.items():
                        if kk == "kernelId" and isinstance(vv, int) and not kid:
                            kid = vv
                        if kk in ("currentScriptVersionId", "scriptVersionId", "kernelVersionId") and isinstance(vv, int):
                            ver = vv
                        walkid(vv)
                elif isinstance(o, list):
                    for vv in o:
                        walkid(vv)
            walkid(api_dump)
            entry["kernelId"] = kid; entry["versionId"] = ver
            log(f"  kernelId={kid} versionId={ver}")

            # source
            src = None
            for cid in [ver, kid]:
                if not cid:
                    continue
                d = http_get(f"{BASE}/kernels/scriptcontent/{cid}/download")
                if d and d[:1] in (b"{", b"["):
                    src = d; log(f"  source via scriptcontent/{cid}: {len(d)} bytes"); break
            if src is None:
                d = http_get(f"{nb_url}/download")
                if d and d[:1] in (b"{", b"["):
                    src = d; log(f"  source via /download: {len(d)} bytes")
            if src:
                pth = ndir / "notebook.ipynb"; save(pth, src)
                entry["files"].append({"name": "notebook.ipynb", "size": len(src), "sha256": sha256(pth)})
            else:
                log("  WARNING: no source")

            # output URLs
            out_urls = set(re.findall(r'https://www\.kaggleusercontent\.com/[^\s"\'<>\\]+', content))
            try:
                page.goto(f"{nb_url}/output", wait_until="domcontentloaded", timeout=60000)
                page.wait_for_timeout(5000)
                oc = page.content(); save(ndir / "output_page.html", oc)
                out_urls |= set(re.findall(r'https://www\.kaggleusercontent\.com/[^\s"\'<>\\]+', oc))
                hrefs = page.eval_on_selector_all("a[href]", "els => els.map(e => e.href)")
                for h in hrefs:
                    if "kaggleusercontent" in h:
                        out_urls.add(h)
            except Exception as e:
                log(f"  output tab err {e}")
            out_urls = sorted(out_urls)
            save(ndir / "output_urls.json", json.dumps(out_urls, indent=2))
            log(f"  output URLs: {len(out_urls)}")
            for u in out_urls:
                fname = re.sub(r'[^A-Za-z0-9_.\-]', '_', u.split("?")[0].rstrip("/").split("/")[-1] or "file")[:120]
                data = http_get(u)
                if data is None:
                    continue
                pth = ndir / "output" / fname; save(pth, data)
                entry["files"].append({"name": f"output/{fname}", "size": len(data), "sha256": sha256(pth), "url": u})
                log(f"    output {fname}: {len(data)} bytes")

            # logs + inputs
            for tab, fn in [("log", "logs.txt"), ("input", "inputs.txt")]:
                try:
                    page.goto(f"{nb_url}/{tab}", wait_until="domcontentloaded", timeout=60000)
                    page.wait_for_timeout(4000)
                    save(ndir / fn, page.evaluate("() => document.body.innerText"))
                except Exception as e:
                    log(f"  {tab} tab err {e}")

            moved = move_large(ndir, rank)
            if moved:
                entry["large_files"] = moved
            manifest["notebooks"].append(entry)
            save(OUT / "manifest.json", json.dumps(manifest, indent=2))
            git_sync(f"collect: notebook {rank} {user}/{slug}")

        browser.close()
    log("== DONE ==")
    save(OUT / "manifest.json", json.dumps(manifest, indent=2))
    git_sync("collect: final manifest")
    return 0

if __name__ == "__main__":
    sys.exit(main())
