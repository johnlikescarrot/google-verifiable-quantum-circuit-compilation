#!/usr/bin/env python3
"""Authenticated, fail-closed collector for the score-sorted top-10 Kaggle code entries.

Downloads source, metadata, outputs, logs, page state, and referenced input data.
No unverified fallback list is used. Credentials are read only from environment
variables supplied by GitHub Actions secrets; they are never written to reports.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import requests

COMPETITION = "google-verifiable-quantum-circuit-compilation"
COMPETITION_ID = 161954
TOP_N = 10
KAGGLE_CODE_URL = (
    f"https://www.kaggle.com/competitions/{COMPETITION}/code"
    f"?competitionId={COMPETITION_ID}&sortBy=scoreDescending&excludeNonAccessedDatasources=true"
)


def jdump(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def credential_status() -> dict[str, bool]:
    return {
        "KAGGLE_USERNAME": bool(os.environ.get("KAGGLE_USERNAME")),
        "KAGGLE_KEY": bool(os.environ.get("KAGGLE_KEY")),
        "KAGGLE_API_TOKEN": bool(os.environ.get("KAGGLE_API_TOKEN")),
        "legacy_pair": bool(os.environ.get("KAGGLE_USERNAME") and os.environ.get("KAGGLE_KEY")),
        "token": bool(os.environ.get("KAGGLE_API_TOKEN")),
    }


def has_auth() -> bool:
    s = credential_status()
    return s["legacy_pair"] or s["token"]


def run_cli(args: list[str], log_path: Path, *, allow_failure: bool = False) -> subprocess.CompletedProcess:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    print("+ " + " ".join(args), flush=True)
    proc = subprocess.run(args, capture_output=True, text=True)
    log_path.write_text(
        "$ " + " ".join(args) + "\n\nSTDOUT:\n" + proc.stdout + "\nSTDERR:\n" + proc.stderr,
        encoding="utf-8",
    )
    if proc.stdout:
        print(proc.stdout[-4000:], flush=True)
    if proc.stderr:
        print(proc.stderr[-4000:], file=sys.stderr, flush=True)
    if proc.returncode != 0 and not allow_failure:
        raise RuntimeError(f"Command failed ({proc.returncode}): {' '.join(args)}; see {log_path}")
    return proc


def obj_to_dict(obj: Any) -> Any:
    if obj is None or isinstance(obj, (str, int, float, bool)):
        return obj
    if isinstance(obj, dict):
        return {k: obj_to_dict(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [obj_to_dict(v) for v in obj]
    if hasattr(obj, "to_dict"):
        try:
            return obj_to_dict(obj.to_dict())
        except Exception:
            pass
    if hasattr(obj, "__dict__"):
        return {k: obj_to_dict(v) for k, v in vars(obj).items() if not k.startswith("_")}
    return str(obj)


def get_api():
    from kaggle.api.kaggle_api_extended import KaggleApi

    api = KaggleApi()
    api.authenticate()
    return api


def list_top_kernels(api: Any, out: Path) -> list[dict[str, Any]]:
    resp = api.kernels_list_with_response(
        competition=COMPETITION,
        sort_by="scoreDescending",
        page_size=100,
        page=1,
    )
    raw = obj_to_dict(resp)
    jdump(out / "kernels_list_raw.json", raw)
    kernels = getattr(resp, "kernels", None) or []
    items = [obj_to_dict(k) for k in kernels]
    if len(items) < TOP_N:
        raise RuntimeError(f"Kaggle returned only {len(items)} kernels; need {TOP_N}")
    top = items[:TOP_N]
    for rank, item in enumerate(top, 1):
        item["rank"] = rank
        ref = item.get("ref") or item.get("slug")
        if not ref or "/" not in str(ref):
            raise RuntimeError(f"Kernel rank {rank} has no usable ref: {item}")
        item["ref"] = str(ref)
    jdump(out / "top10.json", {"source": KAGGLE_CODE_URL, "sort": "scoreDescending", "kernels": top})
    return top


def extract_json_states(html: str) -> list[Any]:
    states: list[Any] = []
    decoder = json.JSONDecoder()
    for m in re.finditer(r"Kaggle\.State\.push\(", html):
        start = m.end()
        while start < len(html) and html[start] in " \t\r\n":
            start += 1
        try:
            obj, _ = decoder.raw_decode(html[start:])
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


def score_evidence(states: list[Any]) -> dict[str, Any]:
    evidence: dict[str, Any] = {"score_fields": [], "version_fields": []}
    for si, state in enumerate(states):
        for path, value in walk(state):
            low = path.lower()
            if "score" in low and isinstance(value, (int, float, str)):
                evidence["score_fields"].append({"state": si, "path": path, "value": value})
            if "version" in low and isinstance(value, (int, float, str)):
                evidence["version_fields"].append({"state": si, "path": path, "value": value})
    return evidence


def choose_best_version(states: list[Any], current_version: int | None) -> tuple[int | None, str]:
    candidates: list[tuple[int, str]] = []
    for state in states:
        for path, value in walk(state):
            low = path.lower()
            if isinstance(value, int) and value > 0:
                if "bestpublicscoreversionnumber" in low or "bestscoreversionnumber" in low:
                    candidates.append((value, path))
                elif "bestpublicscore" in low and "version" in low and "id" not in low:
                    candidates.append((value, path))
    if candidates:
        # Prefer explicit best-public-score version number fields.
        candidates.sort(key=lambda x: (0 if "bestpublicscoreversionnumber" in x[1].lower() else 1, -x[0]))
        return candidates[0][0], candidates[0][1]
    return current_version, "current_version_number"


def safe_name(ref: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "__", ref)


def pull_kernel(ref: str, dest: Path, logs: Path, *, version: int | None = None) -> dict[str, Any]:
    dest.mkdir(parents=True, exist_ok=True)
    pinned = f"{ref}/{version}" if version else ref
    pull = run_cli(["kaggle", "kernels", "pull", pinned, "-p", str(dest), "-m"], logs / f"pull_{safe_name(pinned)}.log")
    outdir = dest / "output"
    outdir.mkdir(parents=True, exist_ok=True)
    output = run_cli(
        ["kaggle", "kernels", "output", pinned, "-p", str(outdir), "--force", "--page-size", "200"],
        logs / f"output_{safe_name(pinned)}.log",
    )
    meta_path = dest / "kernel-metadata.json"
    metadata = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    files = []
    for p in sorted(dest.rglob("*")):
        if p.is_file():
            files.append({"path": str(p.relative_to(dest)), "bytes": p.stat().st_size, "sha256": sha256_file(p)})
    return {
        "ref": ref,
        "pinned_ref": pinned,
        "version": version,
        "metadata": metadata,
        "files": files,
        "pull_returncode": pull.returncode,
        "output_returncode": output.returncode,
    }


def fetch_page(ref: str, dest: Path) -> dict[str, Any]:
    url = f"https://www.kaggle.com/code/{ref}"
    result: dict[str, Any] = {"url": url}
    try:
        r = requests.get(url, timeout=90, headers={"User-Agent": "Mozilla/5.0 (VQCC research collector)"})
        result["status_code"] = r.status_code
        if r.status_code == 200:
            (dest / "page.html").write_text(r.text, encoding="utf-8")
            states = extract_json_states(r.text)
            jdump(dest / "page_state.json", states)
            result["states"] = len(states)
            result["evidence"] = score_evidence(states)
            current = None
            for state in states:
                for path, value in walk(state):
                    if path.lower().endswith("currentversionnumber") and isinstance(value, int):
                        current = value
            best, reason = choose_best_version(states, current)
            result["current_version_number"] = current
            result["best_version_number"] = best
            result["best_version_reason"] = reason
        else:
            result["error"] = r.text[:1000]
    except Exception as e:
        result["error"] = repr(e)
    return result


def collect_sources(metadata: dict[str, Any], bag: dict[str, set[str]]) -> None:
    mapping = {
        "dataset_sources": "datasets",
        "datasetSources": "datasets",
        "kernel_sources": "kernels",
        "kernelSources": "kernels",
        "competition_sources": "competitions",
        "competitionSources": "competitions",
        "model_sources": "models",
        "modelSources": "models",
    }
    for key, kind in mapping.items():
        for src in metadata.get(key) or []:
            if isinstance(src, str) and src:
                bag[kind].add(src)


def download_inputs(bag: dict[str, set[str]], out: Path, logs: Path, receipts: list[dict[str, Any]]) -> None:
    inputs = out / "inputs"
    for comp in sorted(bag["competitions"] | {COMPETITION}):
        dest = inputs / "competitions" / safe_name(comp)
        try:
            run_cli(["kaggle", "competitions", "download", comp, "-p", str(dest), "--unzip", "--force"], logs / f"competition_{safe_name(comp)}.log")
            receipts.append({"kind": "competition", "ref": comp, "path": str(dest.relative_to(out)), "status": "ok"})
        except Exception as e:
            receipts.append({"kind": "competition", "ref": comp, "status": "failed", "error": repr(e)})
    for ds in sorted(bag["datasets"]):
        dest = inputs / "datasets" / safe_name(ds)
        try:
            run_cli(["kaggle", "datasets", "download", "-d", ds, "-p", str(dest), "--unzip", "--force"], logs / f"dataset_{safe_name(ds)}.log")
            receipts.append({"kind": "dataset", "ref": ds, "path": str(dest.relative_to(out)), "status": "ok"})
        except Exception as e:
            receipts.append({"kind": "dataset", "ref": ds, "status": "failed", "error": repr(e)})
    for ks in sorted(bag["kernels"]):
        dest = inputs / "kernels" / safe_name(ks)
        try:
            rec = pull_kernel(ks, dest, logs)
            receipts.append({"kind": "kernel", "ref": ks, "path": str(dest.relative_to(out)), "status": "ok", "files": len(rec["files"])})
            collect_sources(rec["metadata"], bag)
        except Exception as e:
            receipts.append({"kind": "kernel", "ref": ks, "status": "failed", "error": repr(e)})
    for model in sorted(bag["models"]):
        dest = inputs / "models" / safe_name(model)
        try:
            run_cli(["kaggle", "models", "download", model, "-p", str(dest)], logs / f"model_{safe_name(model)}.log", allow_failure=True)
            receipts.append({"kind": "model", "ref": model, "path": str(dest.relative_to(out)), "status": "attempted"})
        except Exception as e:
            receipts.append({"kind": "model", "ref": model, "status": "failed", "error": repr(e)})


def build_manifest(out: Path) -> dict[str, Any]:
    files = []
    total = 0
    for p in sorted(out.rglob("*")):
        if p.is_file() and p.name != "manifest.json":
            size = p.stat().st_size
            total += size
            files.append({"path": str(p.relative_to(out)), "bytes": size, "sha256": sha256_file(p)})
    return {"file_count": len(files), "total_bytes": total, "files": files}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=Path("work/collection"))
    ap.add_argument("--reports", type=Path, default=Path("reports"))
    ap.add_argument("--probe-only", action="store_true")
    ap.add_argument("--allow-partial", action="store_true")
    args = ap.parse_args()

    out = args.out
    reports = args.reports
    out.mkdir(parents=True, exist_ok=True)
    reports.mkdir(parents=True, exist_ok=True)
    logs = out / "logs"
    logs.mkdir(parents=True, exist_ok=True)

    status = credential_status()
    jdump(reports / "kaggle_credentials.json", status)
    print("Kaggle credential presence:", json.dumps(status), flush=True)
    if not has_auth():
        msg = (
            "Missing Kaggle credentials. Add repository Actions secrets KAGGLE_USERNAME and KAGGLE_KEY "
            "(or KAGGLE_API_TOKEN). No unverified fallback list was used."
        )
        jdump(reports / "collection_status.json", {"status": "blocked", "reason": msg, "credentials": status})
        print(msg, file=sys.stderr)
        return 2

    api = get_api()
    if args.probe_only:
        try:
            top = list_top_kernels(api, out)
            jdump(reports / "collection_status.json", {"status": "probe_ok", "top10_refs": [k["ref"] for k in top]})
            print("Probe OK. Top refs:", [k["ref"] for k in top], flush=True)
            return 0
        except Exception as e:
            jdump(reports / "collection_status.json", {"status": "probe_failed", "error": repr(e)})
            raise

    started = time.time()
    top = list_top_kernels(api, out)
    receipts: list[dict[str, Any]] = []
    bag: dict[str, set[str]] = {"datasets": set(), "kernels": set(), "competitions": set(), "models": set()}
    kernel_records = []

    for item in top:
        rank = item["rank"]
        ref = item["ref"]
        print(f"\n=== [{rank}/{TOP_N}] {ref} ===", flush=True)
        kdir = out / "kernels" / f"{rank:02d}_{safe_name(ref)}"
        kdir.mkdir(parents=True, exist_ok=True)
        jdump(kdir / "listing.json", item)
        page = fetch_page(ref, kdir)
        jdump(kdir / "page_receipt.json", page)
        current_version = item.get("current_version_number") or item.get("currentVersionNumber")
        best_version = page.get("best_version_number") or current_version
        try:
            rec = pull_kernel(ref, kdir / "current", logs, version=int(current_version) if current_version else None)
            collect_sources(rec["metadata"], bag)
            kernel_records.append({"rank": rank, "ref": ref, "current": rec, "page": page})
            receipts.append({"kind": "top10_current", "rank": rank, "ref": ref, "status": "ok"})
        except Exception as e:
            receipts.append({"kind": "top10_current", "rank": rank, "ref": ref, "status": "failed", "error": repr(e)})
            if not args.allow_partial:
                raise
        if best_version and current_version and int(best_version) != int(current_version):
            try:
                brec = pull_kernel(ref, kdir / "best_score_version", logs, version=int(best_version))
                collect_sources(brec["metadata"], bag)
                kernel_records[-1]["best_score_version"] = brec
                receipts.append({"kind": "top10_best_version", "rank": rank, "ref": ref, "version": best_version, "status": "ok"})
            except Exception as e:
                receipts.append({"kind": "top10_best_version", "rank": rank, "ref": ref, "version": best_version, "status": "failed", "error": repr(e)})
                if not args.allow_partial:
                    raise
        jdump(kdir / "receipt.json", kernel_records[-1])

    download_inputs(bag, out, logs, receipts)
    jdump(out / "referenced_sources.json", {k: sorted(v) for k, v in bag.items()})
    jdump(out / "download_receipts.json", receipts)
    manifest = build_manifest(out)
    jdump(out / "manifest.json", manifest)
    jdump(reports / "collection_manifest.json", manifest)
    jdump(reports / "collection_receipts.json", receipts)
    failed = [r for r in receipts if r.get("status") == "failed"]
    summary = {
        "status": "ok" if not failed else "partial",
        "top10_refs": [k["ref"] for k in top],
        "elapsed_seconds": round(time.time() - started, 3),
        "file_count": manifest["file_count"],
        "total_bytes": manifest["total_bytes"],
        "failed_downloads": failed,
        "referenced_sources": {k: sorted(v) for k, v in bag.items()},
    }
    jdump(reports / "collection_status.json", summary)
    print(json.dumps(summary, indent=2), flush=True)
    if failed and not args.allow_partial:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
