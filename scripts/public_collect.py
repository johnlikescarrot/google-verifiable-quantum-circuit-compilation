#!/usr/bin/env python3
"""Unauthenticated public Kaggle collection attempt.

This does NOT replace the authenticated fail-closed collector. It records what
is publicly reachable from GitHub Actions without Kaggle secrets: the code page
HTML/state, public kernel pull/output API responses, and any downloadable output
files. If Kaggle requires authentication, the failure is recorded explicitly.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

import requests

COMPETITION = "google-verifiable-quantum-circuit-compilation"
COMPETITION_ID = 161954
CODE_URL = (
    f"https://www.kaggle.com/competitions/{COMPETITION}/code"
    f"?competitionId={COMPETITION_ID}&sortBy=scoreDescending&excludeNonAccessedDatasources=true"
)
HEADERS = {"User-Agent": "Mozilla/5.0 (VQCC public research collector)"}


def jdump(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def extract_states(html: str) -> list[Any]:
    states = []
    dec = json.JSONDecoder()
    for m in re.finditer(r"Kaggle\.State\.push\(", html):
        start = m.end()
        while start < len(html) and html[start] in " \t\r\n":
            start += 1
        try:
            obj, _ = dec.raw_decode(html[start:])
            states.append(obj)
        except json.JSONDecodeError:
            continue
    return states


def walk(obj: Any, path: str = ""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = f"{path}.{k}" if path else str(k)
            yield p, v
            yield from walk(v, p)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            p = f"{path}[{i}]"
            yield p, v
            yield from walk(v, p)


def find_kernel_lists(states: list[Any]) -> list[dict[str, Any]]:
    found = []
    for si, state in enumerate(states):
        for path, value in walk(state):
            if isinstance(value, list) and len(value) >= 3:
                dicts = [v for v in value if isinstance(v, dict)]
                if len(dicts) >= 3 and all(("ref" in d or "url" in d) for d in dicts[:3]):
                    found.append({"state": si, "path": path, "length": len(value), "items": dicts})
    return found


def refs_from_html(html: str) -> list[str]:
    refs = []
    seen = set()
    for m in re.finditer(r"/code/([A-Za-z0-9_-]+/[A-Za-z0-9_-]+)", html):
        ref = m.group(1)
        if ref not in seen:
            seen.add(ref)
            refs.append(ref)
    return refs


def safe_name(ref: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "__", ref)


def try_api(session: requests.Session, url: Path | str, dest: Path) -> dict[str, Any]:
    dest.parent.mkdir(parents=True, exist_ok=True)
    rec: dict[str, Any] = {"url": str(url)}
    try:
        r = session.get(str(url), timeout=90)
        rec["status_code"] = r.status_code
        rec["final_url"] = r.url
        if r.status_code == 200:
            ctype = r.headers.get("content-type", "")
            if "json" in ctype:
                data = r.json()
                jdump(dest, data)
                rec["json"] = True
            else:
                dest.write_bytes(r.content)
                rec["bytes"] = len(r.content)
        else:
            rec["error"] = r.text[:1000]
    except Exception as e:
        rec["error"] = repr(e)
    return rec


def download_output_files(session: requests.Session, data: Any, outdir: Path, receipts: list[dict[str, Any]]) -> None:
    if not isinstance(data, dict):
        return
    log = data.get("log")
    if log:
        outdir.mkdir(parents=True, exist_ok=True)
        (outdir / "kernel.log").write_text(str(log), encoding="utf-8")
    files = data.get("files") or data.get("outputFiles") or data.get("output_files") or []
    for item in files:
        if isinstance(item, str):
            name = item
            url = None
        else:
            name = item.get("fileName") or item.get("name") or item.get("filePath") or item.get("path")
            url = item.get("url") or item.get("downloadUrl") or item.get("download_url")
        if not name:
            continue
        if not url:
            receipts.append({"file": name, "status": "no_url"})
            continue
        dest = outdir / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        try:
            with session.get(url, stream=True, timeout=300) as r:
                r.raise_for_status()
                with dest.open("wb") as f:
                    for chunk in r.iter_content(1024 * 1024):
                        f.write(chunk)
            receipts.append({"file": str(dest.relative_to(outdir)), "bytes": dest.stat().st_size, "sha256": sha256_file(dest), "status": "ok"})
        except Exception as e:
            receipts.append({"file": name, "status": "failed", "error": repr(e)})


SEED_REFS = [
    "kozykappa/vqcc-33-62344-where-the-frontier-is-tight",
    "alexchilton/33-62-lb-which-circuits-survive-private-salt",
    "ozertuu/google-quantum-ai-vqcc-33-62315-sota-apex",
    "manwithacat/vqcc-hedge-wizardry-notebook",
    "areebbb/qai-trim-the-loader-tune-the-circuit-33-62307",
    "prvsiyan/verifier-guided-quantum-circuit-optimization",
    "asteriospanoras/qcc-lb-33-62285-and-how-we-reached-here",
    "goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-62285",
    "jinusun/vqcc-lb-33-62317-slack-tightened-chem-audit",
    "priyanshuanubis/qcc-cayley-gauge-refit-and-peephole",
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=Path("work/public_collection"))
    ap.add_argument("--reports", type=Path, default=Path("reports"))
    ap.add_argument("--seed-refs", action="store_true", help="Also probe a candidate list extracted from public Apache notebook evidence (not a verified ranking).")
    args = ap.parse_args()
    out = args.out
    reports = args.reports
    out.mkdir(parents=True, exist_ok=True)
    reports.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    session.headers.update(HEADERS)
    status: dict[str, Any] = {"code_url": CODE_URL, "kernels": []}

    # 1. Code page HTML/state.
    page_rec = try_api(session, CODE_URL, out / "code_page.html")
    status["code_page"] = page_rec
    refs: list[str] = []
    if (out / "code_page.html").exists():
        html = (out / "code_page.html").read_text(encoding="utf-8", errors="replace")
        states = extract_states(html)
        jdump(out / "code_page_state.json", states)
        lists = find_kernel_lists(states)
        jdump(out / "code_page_kernel_lists.json", lists)
        for lst in lists:
            for item in lst["items"]:
                ref = item.get("ref")
                if not ref and isinstance(item.get("url"), str):
                    m = re.search(r"/code/([^/]+/[^/?#]+)", item["url"])
                    if m:
                        ref = m.group(1)
                if ref and ref not in refs:
                    refs.append(ref)
        if not refs:
            refs = refs_from_html(html)
        status["code_page_refs"] = refs
        excerpt = {
            "html_len": len(html),
            "title": re.findall(r"<title>(.*?)</title>", html)[:3],
            "code_links": refs_from_html(html)[:50],
            "state_push_count": html.count("Kaggle.State.push"),
            "script_srcs": re.findall(r'<script[^>]+src="([^"]+)"', html)[:30],
            "head": html[:5000],
            "state_keys": [list(s.keys())[:30] if isinstance(s, dict) else str(type(s)) for s in states[:10]],
        }
        jdump(reports / "public_code_page_excerpt.json", excerpt)

    # 2. Public kernels/list API attempt.
    api_url = f"https://www.kaggle.com/api/v1/kernels/list?competition={COMPETITION}&sortBy=scoreDescending&pageSize=20"
    api_rec = try_api(session, api_url, out / "kernels_list_api.json")
    status["kernels_list_api"] = api_rec
    if (out / "kernels_list_api.json").exists():
        try:
            data = json.loads((out / "kernels_list_api.json").read_text())
            if isinstance(data, list):
                for item in data:
                    ref = item.get("ref")
                    if ref and ref not in refs:
                        refs.append(ref)
        except Exception as e:
            status["kernels_list_parse_error"] = repr(e)

    if args.seed_refs:
        status["seed_refs"] = SEED_REFS
        status["seed_ref_provenance"] = "Candidate refs extracted from public Apache-2.0 notebook evidence and prior public lists; NOT an authenticated score-sorted ranking."
        for ref in SEED_REFS:
            if ref not in refs:
                refs.append(ref)
    refs = refs[:10]
    status["selected_refs"] = refs
    if len(refs) < 10:
        status["warning"] = f"Only {len(refs)} refs discovered publicly; authenticated collection still required for a verified top-10."

    # 3. Per-kernel public source/output attempts.
    for rank, ref in enumerate(refs, 1):
        owner, slug = ref.split("/", 1)
        kdir = out / "kernels" / f"{rank:02d}_{safe_name(ref)}"
        kdir.mkdir(parents=True, exist_ok=True)
        rec: dict[str, Any] = {"rank": rank, "ref": ref}
        rec["page"] = try_api(session, f"https://www.kaggle.com/code/{ref}", kdir / "page.html")
        if (kdir / "page.html").exists():
            html = (kdir / "page.html").read_text(encoding="utf-8", errors="replace")
            states = extract_states(html)
            jdump(kdir / "page_state.json", states)
            jdump(kdir / "page_excerpt.json", {
                "html_len": len(html),
                "title": re.findall(r"<title>(.*?)</title>", html)[:3],
                "state_push_count": html.count("Kaggle.State.push"),
                "state_keys": [list(s.keys())[:40] if isinstance(s, dict) else str(type(s)) for s in states[:10]],
                "head": html[:3000],
            })
        rec["pull"] = try_api(session, f"https://www.kaggle.com/api/v1/kernels/pull?userName={owner}&kernelSlug={slug}", kdir / "pull_response.json")
        rec["download_attempt"] = try_api(session, f"https://www.kaggle.com/code/{ref}/download", kdir / "download_attempt.bin")
        if (kdir / "pull_response.json").exists():
            try:
                data = json.loads((kdir / "pull_response.json").read_text())
                meta = data.get("metadata", {})
                jdump(kdir / "kernel-metadata.json", meta)
                blob = data.get("blob", {})
                source = blob.get("source")
                if source is not None:
                    ext = ".ipynb" if meta.get("kernelType") == "notebook" else ".py"
                    (kdir / f"{slug}{ext}").write_text(source, encoding="utf-8")
            except Exception as e:
                rec["pull_parse_error"] = repr(e)
        out_rec = try_api(session, f"https://www.kaggle.com/api/v1/kernels/output?userName={owner}&kernelSlug={slug}", kdir / "output_manifest.json")
        rec["output"] = out_rec
        if (kdir / "output_manifest.json").exists():
            try:
                data = json.loads((kdir / "output_manifest.json").read_text())
                rec["output_manifest_keys"] = list(data.keys()) if isinstance(data, dict) else str(type(data))
                if isinstance(data, dict):
                    entries = data.get("files") or data.get("outputFiles") or data.get("output_files") or []
                    rec["output_file_entries"] = entries[:10]
                    if data.get("log"):
                        jdump(reports / f"public_output_log_excerpt_{rank:02d}.json", {"ref": ref, "log_head": str(data["log"])[:20000]})
                receipts: list[dict[str, Any]] = []
                download_output_files(session, data, kdir / "output", receipts)
                rec["output_files"] = receipts
            except Exception as e:
                rec["output_parse_error"] = repr(e)
        jdump(kdir / "receipt.json", rec)
        status["kernels"].append(rec)

    jdump(out / "public_collection_status.json", status)
    jdump(reports / "public_collection_status.json", status)
    print(json.dumps({"selected_refs": refs, "warning": status.get("warning")}, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception as e:
        import traceback
        from pathlib import Path
        Path("reports").mkdir(parents=True, exist_ok=True)
        Path("reports/public_collect_error.json").write_text(json.dumps({"error": repr(e), "traceback": traceback.format_exc()}, indent=2) + "\n")
        print(traceback.format_exc(), file=sys.stderr)
        raise SystemExit(1)
