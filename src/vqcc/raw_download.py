"""Raw Kaggle REST-API downloader used by diagnostic/probe workflows.

Uses only `requests` + `KAGGLE_API_TOKEN` Bearer auth (no Kaggle SDK), because the
SDK's auth flow differs between versions. Every action appends a structured record
to a JSON report so the outcome is visible even when Actions logs are unavailable.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

BASE = "https://www.kaggle.com/api/v1"
TIMEOUT = 300


def session() -> requests.Session:
    token = os.environ.get("KAGGLE_API_TOKEN", "").strip()
    if not token:
        raise RuntimeError("KAGGLE_API_TOKEN is missing or empty")
    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {token}", "Accept": "application/json"})
    return s


def jget(s: requests.Session, path: str, **params: Any) -> Any:
    r = s.get(f"{BASE}{path}", params=params or None, timeout=TIMEOUT)
    if r.status_code >= 400:
        raise RuntimeError(f"HTTP {r.status_code} for {path}: {r.text[:300]}")
    return r.json()

def try_jget(s, path, rep, **params):
    try:
        return jget(s, path, **params)
    except Exception as exc:
        rep.add("api_get", "error", path=path, params={k: str(v) for k, v in params.items()},
                error=f"{type(exc).__name__}: {exc}"[:400])
        return None


class Report:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.data: dict[str, Any] = {
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "actions": [],
        }
        self.flush()

    def add(self, action: str, status: str, **kw: Any) -> None:
        rec = {"action": action, "status": status, "at": datetime.now(timezone.utc).isoformat(), **kw}
        self.data["actions"].append(rec)
        print(f"[{status}] {action} {kw}", flush=True)
        self.flush()

    def flush(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.data, indent=2), encoding="utf-8")


def download_file(s: requests.Session, url: str, dest: Path, rep: Report, name: str) -> bool:
    if dest.exists() and dest.stat().st_size > 0:
        rep.add("download", "cached", name=name, bytes=dest.stat().st_size)
        return True
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        with s.get(url, stream=True, timeout=TIMEOUT) as r:
            if r.status_code >= 400:
                rep.add("download", "failed", name=name, http=r.status_code, body=r.text[:300])
                return False
            tmp = dest.with_suffix(dest.suffix + ".part")
            n = 0
            with tmp.open("wb") as fh:
                for chunk in r.iter_content(1024 * 512):
                    if chunk:
                        fh.write(chunk)
                        n += len(chunk)
            tmp.replace(dest)
        rep.add("download", "ok", name=name, bytes=n)
        return True
    except Exception as exc:  # noqa: BLE001
        rep.add("download", "error", name=name, error=f"{type(exc).__name__}: {exc}")
        return False


def cmd_list_attempts(s: requests.Session, rep: Report) -> None:
    comp = "google-verifiable-quantum-circuit-compilation"
    for path, params in (
        (f"/competitions/data/list/{comp}", {}),
        (f"/competitions/files/{comp}", {}),
        (f"/competitions/view/{comp}", {}),
        (f"/competitions/list", {}),
        ("/kernels/list", {"competition": comp, "sortBy": "scoreDescending", "pageSize": 20}),
    ):
        data = try_jget(s, path, rep, **params)
        if data is None:
            continue
        rep.add("list_preview", "ok", path=path, preview=json.dumps(data)[:1500])


def command_candidates(rep: Report) -> list[str]:
    comp = "google-verifiable-quantum-circuit-compilation"
    base = [
        f"/competitions/data/download-all/{comp}",
        f"/competitions/data/download/{comp}/verifiers.zip",
        f"/competitions/data/download/{comp}/verifiers.tar.gz",
        f"/competitions/data/download/{comp}/verifiers/verifiers.zip",
        f"/competitions/data/download/{comp}/verifiers/dfthcsos/verify.py",
        f"/competitions/data/download/{comp}/kickmix.zip",
        f"/competitions/data/download/{comp}/kickmix/kickmix.so",
        f"/competitions/data/download-all/{comp}/verifiers.zip",
    ]
    return base


def cmd_competition_probe(s: requests.Session, out: Path, rep: Report) -> None:
    for url_path in command_candidates(rep):
        dest = out / "probes" / url_path.replace("/", "_").lstrip("_")
        download_file(s, f"{BASE}{url_path}", dest, rep, url_path)



def _sdk_list_outputs(ref: str, rep: Report) -> list[dict[str, Any]]:
    """List kernel output files through the official Kaggle SDK."""
    from kaggle.api.kaggle_api_extended import KaggleApi

    owner, slug = ref.split("/", 1)
    api = KaggleApi()
    api.authenticate()
    files: list[dict[str, Any]] = []
    token = None
    for _ in range(20):
        resp = api.list_kernel_session_output_page(owner, slug, page_token=token, page_size=50)
        for item in getattr(resp, "files", None) or []:
            fname = getattr(item, "file_name", "") or ""
            url = getattr(item, "url", "") or ""
            if fname and url:
                files.append({"fileName": fname, "url": url})
        token = getattr(resp, "next_page_token", None) or None
        if not token:
            break
    rep.add("sdk_outputs", "ok", ref=ref, count=len(files))
    return files


def download_url(s: requests.Session, url: str, dest: Path, rep: Report, name: str) -> bool:
    return download_file(s, url, dest, rep, name)


def cmd_competition(s: requests.Session, out: Path, rep: Report) -> list[dict[str, Any]]:
    comp = "google-verifiable-quantum-circuit-compilation"
    files = None
    for path in (
        f"/competitions/data/list/{comp}",
        f"/competitions/list/{comp}",
        f"/competitions/view/{comp}",
    ):
        files = try_jget(s, path, rep)
        if files:
            break
    if not files:
        rep.add("competition_list", "failed", tried=True)
        return []
    rep.add("competition_list", "ok", count=len(files))
    comp_dir = out / "competition"
    results = []
    for f in files:
        if isinstance(f, str):
            name, size = f, 0
        else:
            name = f.get("name") or f.get("ref") or ""
            size = size if isinstance(f, dict) else 0
        size = int((f.get("totalBytes") or 0) if isinstance(f, dict) else 0)
        target = comp_dir / name
        url = f"{BASE}/competitions/data/download/{comp}/{name}"
        ok = download_file(s, url, target, rep, name)
        results.append({"name": name, "expected_bytes": size, "ok": ok,
                        "bytes": target.stat().st_size if target.exists() else 0})
    return results


def cmd_kernel_outputs(s: requests.Session, out: Path, rep: Report, limit: int) -> list[dict[str, Any]]:
    comp = "google-verifiable-quantum-circuit-compilation"
    kernels = try_jget(s, "/kernels/list", rep, competition=comp, sortBy="scoreDescending", pageSize=40)
    if isinstance(kernels, dict):
        kernels = kernels.get("kernels") or []
    kernels = kernels or []
    rep.add("kernels_list", "ok", count=len(kernels))
    entries = []
    rank = 0
    for k in kernels:
        ref = k.get("ref") or ""
        if not ref:
            continue
        rank += 1
        if rank > limit:
            break
        slug_dir = out / "top10" / f"{rank:02d}_{ref.replace('/', '__')}"
        # 1. metadata + notebook source via kernels/pull style endpoint
        meta = try_jget(s, f"/kernels/pull/{ref}", rep)
        if isinstance(meta, dict):
            blob = meta.get("blob") or {}
            slug_dir.mkdir(parents=True, exist_ok=True)
            (slug_dir / "kernel_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
            src = (blob.get("source") if isinstance(blob, dict) else None) or meta.get("source")
            if src:
                (slug_dir / "kernel_source.py").write_text(src, encoding="utf-8")
        # 2. output file list
        outs: list[dict[str, Any]] = []
        try:
            outs = _sdk_list_outputs(ref, rep)
        except Exception as exc:  # noqa: BLE001
            rep.add("sdk_outputs", "error", ref=ref, error=f"{type(exc).__name__}: {exc}"[:300])
        if not outs:
            page_token = ""
            while True:
                params = {"pageSize": 50}
                if page_token:
                    params["pageToken"] = page_token
                page = try_jget(s, f"/kernels/output/filelist/{ref}", rep, **params)
                if not page:
                    break
                files_part = page.get("files") if isinstance(page, dict) else page
                outs.extend(files_part or [])
                page_token = (page.get("nextPageToken") if isinstance(page, dict) else "") or ""
                if not page_token:
                    break
        for f in outs:
            rel = (f.get("fileName") or "").lstrip("/")
            if not rel:
                continue
            dest = slug_dir / "output" / rel
            url = f.get("url") or f"{BASE}/kernels/output/download/{ref}/{rel}"
            download_file(s, url, dest, rep, f"{ref}:{rel}")
        entries.append({"rank": rank, "ref": ref, "title": k.get("title"),
                        "score": k.get("score"), "outputs": len(outs)})
        rep.add("kernel_done", "ok", ref=ref, outputs=len(outs))
    return entries


def cmd_unpack(out: Path, rep: Report) -> list[dict[str, Any]]:
    import zipfile

    results = []
    for zp in sorted((out / "top10").glob("*/output/**/submission.zip")):
        target = zp.parent / "_unpacked"
        try:
            with zipfile.ZipFile(zp) as zf:
                zf.extractall(target)
            results.append({"zip": str(zp), "ok": True, "files": len(list(target.rglob("*")))})
            rep.add("unpack", "ok", zip=str(zp))
        except Exception as exc:  # noqa: BLE001
            rep.add("unpack", "error", zip=str(zp), error=str(exc)[:200])
    return results


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", default="downloads")
    p.add_argument("--report", default="probe/download_report.json")
    p.add_argument("--limit", type=int, default=10)
    p.add_argument("--competition", action="store_true")
    p.add_argument("--kernels", action="store_true")
    p.add_argument("--unpack", action="store_true")
    p.add_argument("--list-attempts", action="store_true")
    p.add_argument("--probe-competition", action="store_true")
    args = p.parse_args(argv)

    out = Path(args.out).resolve()
    rep = Report(Path(args.report))
    s = session()
    if args.list_attempts:
        cmd_list_attempts(s, rep)
    if args.probe_competition:
        cmd_competition_probe(s, out, rep)
    if args.competition:
        res = cmd_competition(s, out, rep)
        rep.add("competition_summary", "ok", files=len(res),
                failed=[r["name"] for r in res if not r["ok"]])
    if args.kernels:
        entries = cmd_kernel_outputs(s, out, rep, args.limit)
        rep.add("kernels_summary", "ok", entries=entries)
    if args.unpack:
        cmd_unpack(out, rep)
    return 0


if __name__ == "__main__":
    sys.exit(main())
