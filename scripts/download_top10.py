#!/usr/bin/env python3
"""Download the top-10 highest-scoring PUBLIC notebooks for VQCC (competition 161954).

Works WITHOUT Kaggle API credentials by using public web endpoints:
  - code list page (sortBy=scoreDescending) -> Kaggle.State JSON / kernel links
  - notebook source: https://www.kaggle.com/kernels/scriptcontent/<id>/download
  - output files:    https://www.kaggleusercontent.com/kf/<id>/...  (public)
  - logs / input / metadata from the notebook page

Saves everything under kaggle_downloads/. Raw HTML is kept under kaggle_downloads/_raw/
for debugging. Large binaries are NOT committed to git (GitHub 100MB/file limit); the
workflow uploads them as Actions artifacts and records SHA256 in a manifest.
"""
import html
import json
import os
import re
import sys
import time
import hashlib
import pathlib
import urllib.request
import urllib.error

COMP = "google-verifiable-quantum-circuit-compilation"
BASE = "https://www.kaggle.com"
CODE_URL = (f"{BASE}/competitions/{COMP}/code?competitionId=161954"
            "&sortBy=scoreDescending&excludeNonAccessedDatasources=true")
OUT = pathlib.Path("kaggle_downloads")
RAW = OUT / "_raw"
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Safari/537.36")

def log(*a):
    print(*a, flush=True)

def get(url, binary=False, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=120) as r:
                data = r.read()
            return data if binary else data.decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            log(f"  HTTP {e.code} for {url}")
            if e.code in (403, 404):
                return None
            time.sleep(2 + 2 * i)
        except Exception as e:
            log(f"  err {e} for {url}")
            time.sleep(2 + 2 * i)
    return None

def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, str):
        data = data.encode("utf-8")
    path.write_bytes(data)
    return len(data)

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def extract_state_blobs(html_text):
    """Extract all Kaggle.State.push({...}) JSON objects."""
    blobs = []
    for m in re.finditer(r"Kaggle\.State\.push\(", html_text):
        start = m.end()
        # balance braces
        depth = 0
        i = start
        in_str = False
        esc = False
        while i < len(html_text):
            c = html_text[i]
            if in_str:
                if esc:
                    esc = False
                elif c == "\\":
                    esc = True
                elif c == '"':
                    in_str = False
            else:
                if c == '"':
                    in_str = True
                elif c == "{":
                    depth += 1
                elif c == "}":
                    depth -= 1
                    if depth == 0:
                        blob = html_text[start:i + 1]
                        try:
                            blobs.append(json.loads(blob))
                        except Exception:
                            pass
                        break
            i += 1
    return blobs

def find_kernels(obj, found):
    """Recursively find dict entries that look like kernel list items."""
    if isinstance(obj, dict):
        keys = set(obj.keys())
        if ("kernelId" in keys or "id" in keys) and ("kernelSlug" in keys or "slug" in keys or "title" in keys):
            found.append(obj)
        for v in obj.values():
            find_kernels(v, found)
    elif isinstance(obj, list):
        for v in obj:
            find_kernels(v, found)

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)
    manifest = {"competition": COMP, "code_url": CODE_URL, "notebooks": []}

    log("== Fetching code list page ==")
    page = get(CODE_URL)
    if page is None:
        log("FATAL: could not fetch code list page")
        save(OUT / "ERROR.txt", "could not fetch code list page")
        return 1
    save(RAW / "code_list.html", page)
    log(f"  code_list.html: {len(page)} bytes")

    blobs = extract_state_blobs(page)
    log(f"  found {len(blobs)} Kaggle.State blobs")
    save(RAW / "code_list_state.json", json.dumps(blobs, indent=2)[:2000000])

    kernels = []
    find_kernels(blobs, kernels)
    log(f"  candidate kernel dicts: {len(kernels)}")
    # Also regex fallback for /code/user/slug links
    links = re.findall(r'/code/([A-Za-z0-9_\-]+)/([A-Za-z0-9_\-]+)', page)
    log(f"  regex /code/ links: {len(links)}")
    save(RAW / "code_list_links.json", json.dumps(links, indent=2))

    # Build a normalized list keyed by (user, slug)
    norm = {}
    for k in kernels:
        user = k.get("authorUserName") or k.get("userName") or k.get("author", {}).get("userName") if isinstance(k.get("author"), dict) else k.get("authorUserName")
        slug = k.get("kernelSlug") or k.get("slug")
        kid = k.get("kernelId") or k.get("id")
        score = k.get("publicScore") or k.get("score") or k.get("bestScore")
        title = k.get("title") or k.get("kernelTitle") or slug
        if slug and user:
            norm[(user, slug)] = {"user": user, "slug": slug, "kernelId": kid,
                                  "score": score, "title": title, "raw_keys": list(k.keys())}
    for user, slug in links:
        if (user, slug) not in norm and slug not in ("metric",):
            norm[(user, slug)] = {"user": user, "slug": slug, "kernelId": None,
                                  "score": None, "title": slug}
    log(f"  normalized kernels: {len(norm)}")
    for key, v in list(norm.items())[:30]:
        log(f"    {key} score={v['score']} id={v['kernelId']}")

    # Sort by score desc (None last), take top 10
    def score_key(v):
        s = v.get("score")
        try:
            return -float(s)
        except (TypeError, ValueError):
            return 1e9
    ordered = sorted(norm.values(), key=score_key)
    top = ordered[:10]
    save(OUT / "top10_list.json", json.dumps(top, indent=2))
    log(f"== Top 10 selected ==")
    for i, v in enumerate(top):
        log(f"  {i+1}. {v['user']}/{v['slug']} score={v['score']}")

    # Download each notebook
    for rank, v in enumerate(top, 1):
        user, slug = v["user"], v["slug"]
        ndir = OUT / f"{rank:02d}_{user}__{slug}"
        ndir.mkdir(parents=True, exist_ok=True)
        entry = {"rank": rank, **v, "files": []}
        log(f"== [{rank}] {user}/{slug} ==")
        nb_url = f"{BASE}/code/{user}/{slug}"
        nb_html = get(nb_url)
        if nb_html:
            save(ndir / "page.html", nb_html)
            nb_blobs = extract_state_blobs(nb_html)
            save(ndir / "page_state.json", json.dumps(nb_blobs, indent=2)[:4000000])
            # find kernel id / version from blobs
            kid = v.get("kernelId")
            ver = None
            def dig(o):
                nonlocal kid, ver
                if isinstance(o, dict):
                    for kk, vv in o.items():
                        if kk in ("kernelId", "kernel_id") and isinstance(vv, int) and not kid:
                            kid = vv
                        if kk in ("currentScriptVersionId", "scriptVersionId", "kernelVersionId") and isinstance(vv, int):
                            ver = vv
                        dig(vv)
                elif isinstance(o, list):
                    for vv in o:
                        dig(vv)
            dig(nb_blobs)
            entry["kernelId"] = kid
            entry["versionId"] = ver
            log(f"  kernelId={kid} versionId={ver}")
            # output file URLs on kaggleusercontent
            out_urls = sorted(set(re.findall(r'https://www\.kaggleusercontent\.com/[^\s"\'<>\\]+', nb_html)))
            out_urls = [html.unescape(u) for u in out_urls]
            save(ndir / "output_urls.json", json.dumps(out_urls, indent=2))
            log(f"  kaggleusercontent URLs: {len(out_urls)}")
            # download source
            src = None
            for cand_id in [ver, kid]:
                if not cand_id:
                    continue
                u = f"{BASE}/kernels/scriptcontent/{cand_id}/download"
                src = get(u, binary=True)
                if src:
                    log(f"  source via scriptcontent/{cand_id}: {len(src)} bytes")
                    break
            if src is None:
                src = get(f"{nb_url}/download", binary=True)
            if src:
                p = ndir / "notebook.ipynb"
                save(p, src)
                entry["files"].append({"name": "notebook.ipynb", "size": len(src), "sha256": sha256(p)})
            else:
                log("  WARNING: could not download notebook source")
            # download output files (limit size to avoid huge; record all)
            for u in out_urls:
                fname = u.split("?")[0].rstrip("/").split("/")[-1] or "file"
                fname = re.sub(r'[^A-Za-z0-9_.\-]', '_', fname)
                data = get(u, binary=True)
                if data is None:
                    continue
                p = ndir / "output" / fname
                save(p, data)
                entry["files"].append({"name": f"output/{fname}", "size": len(data),
                                       "sha256": sha256(p), "url": u})
                log(f"  output {fname}: {len(data)} bytes")
            # logs page
            log_html = get(f"{nb_url}/log")
            if log_html:
                save(ndir / "log_page.html", log_html)
        manifest["notebooks"].append(entry)
        save(OUT / "manifest.json", json.dumps(manifest, indent=2))

    log("== DONE ==")
    save(OUT / "manifest.json", json.dumps(manifest, indent=2))
    return 0

if __name__ == "__main__":
    sys.exit(main())
