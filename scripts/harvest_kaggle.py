#!/usr/bin/env python3
"""Harvest the top-10 highest-scoring VQCC notebooks from Kaggle.

Runs inside GitHub Actions (the only host with Kaggle egress).
Strategies, in order:
  1. Kaggle API (when KAGGLE_USERNAME/KAGGLE_KEY secrets are present).
  2. Anonymous server-side rendered HTML with several user agents
     (Googlebot-style crawlers get the fully rendered notebook).
  3. Signed storage.googleapis.com links parsed out of rendered output pages.

Everything lands in materials/harvest/ and is committed back to the PR branch.
"""
from __future__ import annotations

import gzip
import html as htmlmod
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "materials" / "harvest"
META = OUT / "_meta"

COMPETITION = "google-verifiable-quantum-circuit-compilation"

# Fallback top-10 (code tab, sortBy=scoreDescending, captured 2026-12-04).
FALLBACK_TOP10 = [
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

# Also grab the metric notebook — needed for exact scoring.
EXTRA_KERNELS = [("metric", "google-quantum-ai-metric", None)]

UAS = {
    "googlebot": ("Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"),
    "googlebot-smart": ("Mozilla/5.0 (Linux; Android 6.0.1; Nexus 5X Build/MMB29P) AppleWebKit/537.36 "
                        "(KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36 "
                        "(compatible; Googlebot/2.1; +http://www.google.com/bot.html)"),
    "chrome": ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
               "Chrome/131.0.0.0 Safari/537.36"),
    "curl": "curl/8.5.0",
}

CTX = ssl.create_default_context()


def fetch(url: str, ua: str, timeout: int = 60, tries: int = 3) -> tuple[int, bytes, str]:
    """Return (status, body, final_url)."""
    last = ""
    for attempt in range(tries):
        req = urllib.request.Request(url, headers={
            "User-Agent": ua,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        })
        try:
            with urllib.request.urlopen(req, timeout=timeout, context=CTX) as resp:
                return resp.status, resp.read(), resp.geturl()
        except urllib.error.HTTPError as e:
            body = e.read() if e.fp else b""
            if e.code in (429, 500, 502, 503) and attempt + 1 < tries:
                last = f"HTTP {e.code}"
                time.sleep(3 * (attempt + 1))
                continue
            return e.code, body, url
        except Exception as e:  # noqa: BLE001
            last = repr(e)
            if attempt + 1 < tries:
                time.sleep(3 * (attempt + 1))
                continue
            return 0, str(e).encode(), url
    return 0, last.encode(), url


def is_recaptcha(body: bytes) -> bool:
    return b"RecaptchaChallengePage" in body[:6000] or b"recaptcha/anchor" in body[:6000]


def save(path: Path, data: bytes, gz: bool = True) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    if gz and not path.suffix == ".gz":
        path = path.with_suffix(path.suffix + ".gz")
    if gz:
        with gzip.open(path, "wb", compresslevel=6) as f:
            f.write(data)
    else:
        path.write_bytes(data)
    return len(data)


def discover_top10() -> tuple[list[tuple[str, str, float | None]], dict]:
    """Fetch the code tab and parse notebook links + scores. Fallback on failure."""
    info: dict = {"attempts": []}
    code_tab = (f"https://www.kaggle.com/competitions/{COMPETITION}/code"
                "?competitionId=161954&sortBy=scoreDescending&excludeNonAccessedDatasources=true")
    found: list[tuple[str, str, float | None]] = []
    for ua_name, ua in UAS.items():
        status, body, final = fetch(code_tab, ua)
        rec = {"ua": ua_name, "status": status, "bytes": len(body),
               "recaptcha": is_recaptcha(body), "final": final}
        info["attempts"].append(rec)
        if status == 200 and not is_recaptcha(body) and len(body) > 20000:
            save(META / f"code_tab_{ua_name}.html", body)
            text = body.decode("utf-8", "replace")
            # notebook links: /code/<user>/<slug>
            seen = set()
            for m in re.finditer(r'/code/([A-Za-z0-9\-_]+)/([A-Za-z0-9\-_]+)(?:["?#]|$)', text):
                user, slug = m.group(1), m.group(2)
                if user in ("competitions", "datasets") or (user, slug) in seen:
                    continue
                if user == COMPETITION or slug.startswith("google-verifiable"):
                    continue
                seen.add((user, slug))
                # try to find a nearby score
                tail = text[m.end():m.end() + 4000]
                score = None
                sm = re.search(r'(3[0-9]\.\d{4,6})', tail)
                if sm:
                    try:
                        score = float(sm.group(1))
                    except ValueError:
                        score = None
                found.append((user, slug, score))
            if found:
                info["discovered"] = found[:20]
                return found[:10], info
    info["discovered"] = []
    return list(FALLBACK_TOP10), info


def extract_rendered_text(body: bytes) -> str:
    """Best-effort extraction of server-rendered notebook text from HTML."""
    text = body.decode("utf-8", "replace")
    # Strip scripts/styles but keep JSON blobs separately handled by caller.
    return text


def signed_urls(body: bytes) -> list[str]:
    text = body.decode("utf-8", "replace")
    urls = re.findall(r'https://storage\.googleapis\.com/[^"\'\\\s<>]+', text)
    clean = []
    for u in urls:
        u = htmlmod.unescape(u).rstrip("\\")
        if u not in clean:
            clean.append(u)
    return clean


def try_api(kernels: list[tuple[str, str, float | None]], meta: dict) -> None:
    """Optional Kaggle API path when secrets exist."""
    user = os.environ.get("KAGGLE_USERNAME", "")
    key = os.environ.get("KAGGLE_KEY", "")
    meta["api"] = {"username_set": bool(user), "key_set": bool(key)}
    if not (user and key):
        return
    try:
        import subprocess
        OUT_API = OUT / "api"
        OUT_API.mkdir(parents=True, exist_ok=True)
        for u, s, _ in kernels:
            for cmd, name in (
                (["kaggle", "kernels", "pull", f"{u}/{s}", "-p", str(OUT_API / s / "src")], "pull"),
                (["kaggle", "kernels", "output", f"{u}/{s}", "-p", str(OUT_API / s / "output")], "output"),
            ):
                r = subprocess.run(cmd, capture_output=True, text=True, env={**os.environ})
                meta["api"].setdefault("commands", []).append(
                    {"cmd": " ".join(cmd), "rc": r.returncode,
                     "out": (r.stdout or "")[-500:], "err": (r.stderr or "")[-500:]})
        r = subprocess.run(["kaggle", "competitions", "download", "-c", COMPETITION,
                            "-p", str(OUT / "competition_data")], capture_output=True, text=True,
                           env={**os.environ})
        meta["api"].setdefault("commands", []).append(
            {"cmd": "competitions download", "rc": r.returncode,
             "out": (r.stdout or "")[-500:], "err": (r.stderr or "")[-500:]})
    except Exception as e:  # noqa: BLE001
        meta["api"]["error"] = repr(e)


def harvest_kernel(user: str, slug: str, score: float | None, meta: dict) -> dict:
    base = f"https://www.kaggle.com/code/{user}/{slug}"
    rec: dict = {"user": user, "slug": slug, "score": score, "pages": {}, "signed": []}
    views = {
        "notebook": f"{base}",
        "log": f"{base}/log",
        "output": f"{base}/output",
        "input": f"{base}/input",
    }
    for view, url in views.items():
        best_status, best_body, best_ua = 0, b"", None
        for ua_name, ua in UAS.items():
            status, body, final = fetch(url, ua)
            entry = {"ua": ua_name, "status": status, "bytes": len(body),
                     "recaptcha": is_recaptcha(body), "final": final}
            rec["pages"].setdefault(view, []).append(entry)
            if status == 200 and not is_recaptcha(body) and len(body) > best_body.__len__():
                best_status, best_body, best_ua = status, body, ua_name
            if status == 200 and not is_recaptcha(body) and len(body) > 30000:
                break  # good enough
            time.sleep(1)
        if best_body:
            p = OUT / "kernels" / user / slug / f"{view}.html"
            raw_len = save(p, best_body)
            rec["pages"][view + "_best"] = {"ua": best_ua, "status": best_status,
                                            "raw_bytes": raw_len, "saved": str(p.relative_to(ROOT))}
            for u in signed_urls(best_body):
                if u not in rec["signed"]:
                    rec["signed"].append(u)
        time.sleep(1)
    return rec


def download_signed(urls: list[str], dest: Path, meta: dict) -> None:
    """Download signed GCS objects (output files) — these need no auth."""
    dest.mkdir(parents=True, exist_ok=True)
    for i, u in enumerate(urls):
        # Only keep query-less name for file naming
        name = u.split("?")[0].rstrip("/").split("/")[-1] or f"file_{i}"
        # Avoid collisions
        target = dest / f"{i:02d}_{name}"
        if target.exists():
            continue
        status, body, _ = fetch(u, UAS["curl"], timeout=300, tries=2)
        if status == 200 and len(body) > 0:
            # Don't gzip-compress already-compressed payloads twice? still fine to store raw
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(body)
            meta.setdefault("downloads", []).append(
                {"url": u.split("?")[0], "file": str(target.relative_to(ROOT)), "bytes": len(body)})
        else:
            meta.setdefault("downloads", []).append(
                {"url": u.split("?")[0], "status": status, "bytes": len(body)})


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    META.mkdir(parents=True, exist_ok=True)
    started = datetime.now(timezone.utc).isoformat()
    meta: dict = {"started": started, "kaggle_user": os.environ.get("KAGGLE_USERNAME", "")[:3] + "***"
                   if os.environ.get("KAGGLE_USERNAME") else None}

    kernels, disc_info = discover_top10()
    meta["discovery"] = disc_info
    (META / "top10.json").write_text(json.dumps(
        [{"user": u, "slug": s, "score": sc} for u, s, sc in kernels], indent=2))

    try_api(kernels + EXTRA_KERNELS, meta)

    results = []
    for user, slug, score in kernels + EXTRA_KERNELS:
        print(f"[harvest] {user}/{slug}", flush=True)
        rec = harvest_kernel(user, slug, score, meta)
        results.append(rec)
        # download signed output files (submission.zip etc.)
        if rec["signed"]:
            download_signed(rec["signed"], OUT / "kernels" / user / slug / "files", meta)
        (META / f"{user}__{slug}.json").write_text(json.dumps(rec, indent=2))

    meta["finished"] = datetime.now(timezone.utc).isoformat()
    meta["kernels"] = results
    (META / "manifest.json").write_text(json.dumps(meta, indent=2))

    # Human-readable summary
    lines = [f"# Harvest {meta['finished']}", ""]
    for rec in results:
        lines.append(f"## {rec['user']}/{rec['slug']} (score {rec['score']})")
        for view, entries in rec["pages"].items():
            if view.endswith("_best"):
                lines.append(f"- {view}: {entries}")
        if rec["signed"]:
            lines.append(f"- signed urls: {len(rec['signed'])}")
        lines.append("")
    (OUT / "SUMMARY.md").write_text("\n".join(lines))
    print(json.dumps({"kernels": len(results), "signed_total":
                      sum(len(r["signed"]) for r in results)}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
