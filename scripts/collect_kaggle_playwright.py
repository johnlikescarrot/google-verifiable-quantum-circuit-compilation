#!/usr/bin/env python3
"""Playwright-based Kaggle collector for the VQCC competition.

Kaggle serves kernel pages as JS shells; the notebook JSON arrives via XHR.
This script drives headless Chromium, captures every JSON-ish network response
while the page renders, and saves:

  kaggle_raw/pw/<kernel-tag>/page_rendered.html   rendered DOM snapshot
  kaggle_raw/pw/<kernel-tag>/network/*.json       every captured JSON response
  kaggle_data/extracted/<kernel-tag>.ipynb        notebook, if locatable
  kaggle_data/extracted/<kernel-tag>.source.txt   flat code-cell dump

Run:  python scripts/collect_kaggle_playwright.py [user/slug ...]
Without args it collects the top-10 (kaggle_raw/top_kernels.json or the
hard-coded fallback) + the metric kernel.
"""

from __future__ import annotations

import json
import pathlib
import re
import sys
import time

from playwright.sync_api import sync_playwright

RAW = pathlib.Path("kaggle_raw")
PW = RAW / "pw"
EXTRACTED = pathlib.Path("kaggle_data/extracted")

TOP10_FALLBACK = [
    "kozykappa/vqcc-33-62344-where-the-frontier-is-tight",
    "dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction",
    "areebbb/qai-trim-the-loader-tune-the-circuit-33-62344",
    "alexchilton/33-62-lb-which-circuits-survive-private-salt",
    "ozertuu/google-quantum-ai-vqcc-33-62344-sota-apex",
    "mizeroluckygall/quantum-circuits-33-62344-one-norm-kink-refit",
    "jinusun/vqcc-lb-33-62344-slack-step-kink-audit",
    "goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62344",
    "prvsiyan/verifier-guided-quantum-circuit-optimization",
    "ghazarosbarseghyan91/vqcc-eda-errors-ablation-explainability-etc",
]
METRIC = "metric/google-quantum-ai-metric"


def log(msg: str) -> None:
    print(f"[pw] {msg}", flush=True)


def targets() -> list[str]:
    args = sys.argv[1:]
    if args:
        return args
    tk = RAW / "top_kernels.json"
    if tk.exists():
        try:
            data = json.loads(tk.read_text())
            return [f"{d['user']}/{d['slug']}" for d in data][:10] + [METRIC]
        except Exception:  # noqa: BLE001
            pass
    return TOP10_FALLBACK + [METRIC]


def _walk_for_notebook(obj):
    if isinstance(obj, dict):
        cells = obj.get("cells")
        if isinstance(cells, list) and cells and isinstance(cells[0], dict) and (
            "cell_type" in cells[0] or "source" in cells[0]
        ):
            return obj
        for v in obj.values():
            hit = _walk_for_notebook(v)
            if hit is not None:
                return hit
    elif isinstance(obj, list):
        for v in obj:
            hit = _walk_for_notebook(v)
            if hit is not None:
                return hit
    return None


def save_notebook(nb: dict, tag: str) -> None:
    EXTRACTED.mkdir(parents=True, exist_ok=True)
    nb = dict(nb)
    nb.setdefault("metadata", {})
    nb.setdefault("nbformat", 4)
    nb.setdefault("nbformat_minor", 5)
    p = EXTRACTED / f"{tag.replace('/', '__')}.ipynb"
    text = json.dumps(nb)
    if len(text) > 80_000_000:
        text = text[:80_000_000]
    p.write_text(text)
    log(f"  saved {p} ({p.stat().st_size} bytes)")
    src = []
    for cell in nb.get("cells", []):
        s = cell.get("source")
        if isinstance(s, list):
            s = "".join(s)
        if s and cell.get("cell_type") in {"code", "markdown"}:
            src.append(f"\n# ===== {cell.get('cell_type')} cell =====\n{s}")
    (EXTRACTED / f"{tag.replace('/', '__')}.source.txt").write_text("".join(src))


def collect_one(browser, user_slug: str) -> dict:
    tag = user_slug
    out = PW / tag.replace("/", "__")
    out.mkdir(parents=True, exist_ok=True)
    (out / "network").mkdir(exist_ok=True)
    result = {"tag": tag, "captured": 0, "notebook": False, "errors": []}

    ctx = browser.new_context(
        user_agent=(
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
        ),
        viewport={"width": 1400, "height": 2000},
    )
    page = ctx.new_page()
    captures: list[tuple[str, str]] = []
    all_resp_lines: list[str] = []

    def on_response(resp):
        try:
            ct = (resp.headers or {}).get("content-type", "")
            url = resp.url
            all_resp_lines.append(f"{resp.status} {ct.split(';')[0]} {len(url) and ''}{url}")
            if "json" not in ct and not re.search(r"/api/|kernel|notebook", url):
                return
            body = resp.text()
            if body and len(body) < 60_000_000:
                captures.append((url, body))
        except Exception as err:  # noqa: BLE001
            result["errors"].append(f"response hook: {err!r}")

    page.on("response", on_response)
    page.on("console", lambda m: result["errors"].append(f"console.{m.type}: {m.text[:200]}")
            if m.type in {"error", "warning"} else None)

    url = f"https://www.kaggle.com/code/{user_slug}"
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=90_000)
        # Let the notebook render / XHRs settle.
        for _ in range(4):
            page.wait_for_timeout(3500)
            try:
                n = page.evaluate("() => document.querySelectorAll('.cm-content, .jp-Cell, pre code, .cell').length")
            except Exception:  # noqa: BLE001
                n = 0
            if n and n > 3:
                break
        # Scroll to force lazy content (best effort).
        page.evaluate("() => window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(2000)
        result["final_url"] = page.url
        result["title"] = page.title()
    except Exception as err:  # noqa: BLE001
        result["errors"].append(f"goto: {err!r}")
    finally:
        try:
            (out / "network" / "all_responses.txt").write_text("\n".join(all_resp_lines))
        except Exception:  # noqa: BLE001
            pass

    # Save rendered HTML.
    try:
        (out / "page_rendered.html").write_text(page.content())
    except Exception as err:  # noqa: BLE001
        result["errors"].append(f"page.content: {err!r}")

    # Dump captured JSON responses.
    best_nb = None
    for i, (u, body) in enumerate(captures):
        safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", u)[:120]
        (out / "network" / f"{i:03d}_{safe}.json").write_text(body)
        result["captured"] += 1
        if best_nb is None and ("cells" in body[:200_000] or "cell_type" in body[:200_000]):
            try:
                nb = _walk_for_notebook(json.loads(body))
                if nb is not None:
                    best_nb = nb
            except Exception:  # noqa: BLE001
                pass

    # Also probe the page's JS state for the notebook object.
    if best_nb is None:
        for expr in (
            "() => window.Kaggle && window.Kaggle.State && window.Kaggle.State.notebook",
            "() => window.__INITIAL_STATE__",
            "() => window.KAGGLE_STATE",
        ):
            try:
                val = page.evaluate(expr)
                if val:
                    nb = _walk_for_notebook(val) if isinstance(val, (dict, list)) else None
                    if nb is None and isinstance(val, dict) and "cells" in val:
                        nb = val
                    if nb is not None:
                        best_nb = nb
                        break
            except Exception:  # noqa: BLE001
                continue

    if best_nb is not None:
        save_notebook(best_nb, tag)
        result["notebook"] = True
    else:
        # Last resort: extract rendered code cells from the DOM.
        try:
            code = page.evaluate(
                """() => Array.from(document.querySelectorAll('.cm-content, pre, code'))
                        .map(e => e.innerText).filter(t => t && t.length > 40).join('\\n\\n/* ---- */\\n\\n')"""
            )
            if code and len(code) > 200:
                (EXTRACTED.mkdir(exist_ok=True) or EXTRACTED / f"{tag.replace('/', '__')}.dom_dump.txt").write_text(code)
                result["dom_dump_bytes"] = len(code)
        except Exception as err:  # noqa: BLE001
            result["errors"].append(f"dom dump: {err!r}")

    ctx.close()
    log(f"  {tag}: captured={result['captured']} notebook={result['notebook']} errors={result['errors'][:3]}")
    return result


def main() -> int:
    targets = targets()
    log(f"targets: {targets}")
    summary: list[dict] = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
            for t in targets:
                for attempt in range(2):
                    try:
                        summary.append(collect_one(browser, t))
                        break
                    except Exception as err:  # noqa: BLE001
                        log(f"  {t} attempt {attempt} failed: {err!r}")
                        if attempt == 1:
                            summary.append({"tag": t, "fatal": repr(err)})
                time.sleep(2)
            browser.close()
    except Exception as err:  # noqa: BLE001
        log(f"FATAL playwright error: {err!r}")
        summary.append({"fatal": repr(err)})
    PW.mkdir(parents=True, exist_ok=True)
    (PW / "summary.json").write_text(json.dumps(summary, indent=2))
    ok = sum(1 for s in summary if s.get("notebook"))
    log(f"done: {ok}/{len(summary)} notebooks extracted")
    return 0


if __name__ == "__main__":
    sys.exit(main())