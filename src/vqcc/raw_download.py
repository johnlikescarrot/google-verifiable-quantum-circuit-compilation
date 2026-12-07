"""Raw Kaggle REST-API toolkit for the VQCC pipeline (no Kaggle SDK dependency).

Subcommands:
  probe        Enumerate API endpoints and record their shapes (diagnostics).
  competition  Download all competition files (paged list, per-file stream).
  kernels      Download top-N kernel metadata, notebook source, and session outputs.
  datasets     Download datasets (file lists + per-file streams).
  publish      Publish ``probe/kernels`` as a private Kaggle dataset for Kaggle-side rebuilds.

Every action is appended to a JSON report so outcomes are visible from the repo even
when Actions logs are unavailable.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

BASE = "https://www.kaggle.com/api/v1"
TIMEOUT = 600
COMP = "google-verifiable-quantum-circuit-compilation"


class Report:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.data: dict[str, Any] = {
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "actions": [],
            "lists": {},
        }
        self.flush()

    def add(self, action: str, status: str, **kw: Any) -> None:
        rec = {"action": action, "status": status, "at": datetime.now(timezone.utc).isoformat(), **kw}
        self.data["actions"].append(rec)
        print(f"[{status}] {action} {kw}", flush=True)
        self.flush()

    def note(self, key: str, value: Any) -> None:
        self.data["lists"][key] = value
        self.flush()

    def flush(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.data, indent=2), encoding="utf-8")


def session() -> requests.Session:
    token = os.environ.get("KAGGLE_API_TOKEN", "").strip()
    if not token:
        raise RuntimeError("KAGGLE_API_TOKEN is missing or empty")
    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {token}", "Accept": "application/json"})
    return s


def jget(s: requests.Session, path: str, params: dict[str, Any] | None = None) -> Any:
    r = s.get(f"{BASE}{path}", params=params, timeout=TIMEOUT)
    if r.status_code >= 400:
        raise RuntimeError(f"HTTP {r.status_code} {path}: {r.text[:200]}")
    return r.json()


def try_jget(s, path, rep, params=None):
    try:
        return jget(s, path, params)
    except Exception as exc:  # noqa: BLE001
        rep.add("api_get", "error", path=path, params={k: str(v) for k, v in (params or {}).items()},
                error=f"{type(exc).__name__}: {exc}"[:300])
        return None


def download_file(s: requests.Session, url: str, dest: Path, rep: Report, name: str,
                  params: dict[str, Any] | None = None) -> bool:
    if dest.exists() and dest.stat().st_size > 0:
        rep.add("download", "cached", name=name, bytes=dest.stat().st_size)
        return True
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        with s.get(url, params=params, stream=True, timeout=TIMEOUT) as r:
            if r.status_code >= 400:
                rep.add("download", "failed", name=name, http=r.status_code, body=r.text[:200])
                return False
            tmp = dest.with_name(dest.name + ".part")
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
        rep.add("download", "error", name=name, error=f"{type(exc).__name__}: {exc}"[:300])
        return False


# ---------------------------------------------------------------- probe


def cmd_probe(s: requests.Session, rep: Report) -> None:
    probes = [
        (f"/competitions/data/list/{COMP}", None),
        (f"/competitions/list", None),
        ("/kernels/list", {"competition": COMP, "sortBy": "scoreDescending", "pageSize": 3}),
        ("/kernels/output", {"userName": "goodpjw2008", "kernelSlug": "qcc-past-the-one-norm-kink-lb-33-62521"}),
        ("/kernels/output/goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62521", None),
        ("/kernels/output/list/goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62521", None),
        ("/kernels/session/output/goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62521", None),
        ("/datasets/list/aaronflouro/vqcc-33-62172-bundle", None),
        ("/datasets/list", {"search": "vqcc"}),
        ("/datasets/view/aaronflouro/vqcc-33-62172-bundle", None),
        ("/datasets/files/aaronflouro/vqcc-33-62172-bundle", None),
        ("/competitions/submissions/list/" + COMP, None),
    ]
    for path, params in probes:
        data = try_jget(s, path, rep, params)
        if data is None:
            continue
        preview = json.dumps(data)[:1200]
        rep.note(f"probe::{path}{'?' + json.dumps(params) if params else ''}", preview)
        rep.add("probe", "ok", path=path, params=params, bytes=len(preview))


# ---------------------------------------------------------------- competition


def cmd_competition(s: requests.Session, out: Path, rep: Report) -> list[dict[str, Any]]:
    comp_dir = out / "competition"
    files: list[dict[str, Any]] = []
    token: str | None = None
    for _ in range(50):
        params = {"pageSize": 100}
        if token:
            params["pageToken"] = token
        page = try_jget(s, f"/competitions/data/list/{COMP}", rep, params)
        if not page:
            break
        if isinstance(page, list):
            for item in page:
                files.append({"name": item if isinstance(item, str) else item.get("name")}
                             if isinstance(item, (str, dict)) else {})
            break
        files.extend(page.get("files") or [])
        token = page.get("nextPageToken") or None
        if not token:
            break
    rep.add("competition_list", "ok", count=len(files), names=[f.get("name") for f in files][:60])

    results = []
    for f in files:
        name = f.get("name") or ""
        if not name:
            continue
        dest = comp_dir / name
        url = f"{BASE}/competitions/data/download/{COMP}/{name}"
        ok = download_file(s, url, dest, rep, name)
        results.append({"name": name, "ok": ok,
                        "bytes": dest.stat().st_size if dest.exists() else 0,
                        "expected": int(f.get("totalBytes") or 0)})
    rep.note("competition_files", results)
    return results


# ---------------------------------------------------------------- kernels


def _kernel_outputs(s: requests.Session, ref: str, rep: Report) -> list[dict[str, Any]]:
    owner, slug = ref.split("/", 1)
    attempts = [
        (f"/kernels/output/{ref}", None),
        ("/kernels/output", {"userName": owner, "kernelSlug": slug, "pageSize": 50}),
        (f"/kernels/output/list/{ref}", None),
        (f"/kernels/session/output/{ref}", None),
        ("/kernels/session/output", {"owner": owner, "kernelSlug": slug}),
        (f"/kernels/list/output/{ref}", None),
    ]
    for path, params in attempts:
        data = try_jget(s, path, rep, params)
        if not data:
            continue
        files: list[dict[str, Any]] = []
        if isinstance(data, dict):
            files = data.get("files") or []
        elif isinstance(data, list):
            files = data
        cleaned = []
        for item in files:
            if isinstance(item, dict):
                fname = item.get("fileName") or item.get("name") or ""
                url = item.get("url") or ""
                if fname:
                    cleaned.append({"fileName": fname, "url": url, "raw": item})
        if cleaned:
            rep.add("kernel_outputs", "ok", ref=ref, path=path, count=len(cleaned))
            rep.note(f"outputs::{ref}", [{k: c[k] for k in ("fileName", "url")} for c in cleaned][:80])
            return cleaned
        rep.add("kernel_outputs", "empty", ref=ref, path=path, shape=type(data).__name__,
                preview=json.dumps(data)[:400])
    return []


def cmd_kernels(s: requests.Session, out: Path, rep: Report, limit: int) -> list[dict[str, Any]]:
    kernels = try_jget(s, "/kernels/list", rep, {"competition": COMP,
                                                 "sortBy": "scoreDescending", "pageSize": 40}) or []
    if isinstance(kernels, dict):
        kernels = kernels.get("kernels") or []
    rep.add("kernels_list", "ok", count=len(kernels))
    entries = []
    for rank, k in enumerate(kernels[:limit], start=1):
        ref = k.get("ref") or ""
        if not ref:
            continue
        slug_dir = out / "top10" / f"{rank:02d}_{ref.replace('/', '__')}"
        meta = try_jget(s, f"/kernels/pull/{ref}", rep)
        if isinstance(meta, dict):
            slug_dir.mkdir(parents=True, exist_ok=True)
            (slug_dir / "kernel_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
            src = (meta.get("blob") or {}).get("sourceNullable")
            if src:
                (slug_dir / "notebook.ipynb").write_text(src, encoding="utf-8")
        outs = _kernel_outputs(s, ref, rep)
        for f in outs:
            rel = (f.get("fileName") or "").lstrip("/")
            if not rel:
                continue
            dest = slug_dir / "output" / rel
            url = f.get("url") or f"{BASE}/kernels/output/download/{ref}/{rel}"
            download_file(s, url, dest, rep, f"{ref}:{rel}")
            if dest.suffix == ".zip" and dest.is_file():
                try:
                    with zipfile.ZipFile(dest) as zf:
                        zf.extractall(dest.parent / "_unpacked")
                    rep.add("unpack", "ok", zip=str(dest))
                except Exception as exc:  # noqa: BLE001
                    rep.add("unpack", "error", zip=str(dest), error=str(exc)[:200])
        entries.append({"rank": rank, "ref": ref, "title": k.get("title"), "outputs": len(outs)})
    rep.note("kernel_entries", entries)
    return entries


# ---------------------------------------------------------------- datasets


def _dataset_files(s: requests.Session, ref: str, rep: Report) -> list[dict[str, Any]]:
    owner, slug = ref.split("/", 1)
    for path in (f"/datasets/list/{ref}", f"/datasets/view/{ref}", f"/datasets/files/{ref}"):
        data = try_jget(s, path, rep)
        if not data:
            continue
        files = data.get("files") if isinstance(data, dict) else data
        if isinstance(files, list) and files:
            rep.add("dataset_files", "ok", ref=ref, path=path, count=len(files))
            return files
        rep.add("dataset_files", "empty", ref=ref, path=path)
    return []


def _api_dataset_files(s: requests.Session, ref: str, rep: Report) -> list[dict[str, Any]]:
    """Dataset file list via the SDK, which knows the right endpoint per version."""
    try:
        import kaggle

        api = kaggle.KaggleApi()
        api.authenticate()
        owner, slug = ref.split("/", 1)
        resp = api.dataset_list_files(owner, slug)
        files = getattr(resp, "files", None) or []
        cleaned = [{"name": getattr(f, "name", ""), "size": getattr(f, "total_bytes", 0)}
                   for f in files]
        rep.add("api_dataset_files", "ok", ref=ref, count=len(cleaned))
        return cleaned
    except Exception as exc:  # noqa: BLE001
        rep.add("api_dataset_files", "error", ref=ref, error=f"{type(exc).__name__}: {exc}"[:300])
        return []


def cmd_datasets(s: requests.Session, out: Path, rep: Report, refs: list[str]) -> None:
    ds_dir = out / "datasets"
    for ref in refs:
        if not ref or "/" not in ref:
            continue
        files = _dataset_files(s, ref, rep) or _api_dataset_files(s, ref, rep)
        got = []
        for f in files:
            name = f.get("name") or f.get("fileName") or ""
            if not name:
                continue
            dest = ds_dir / ref.replace("/", "__") / name
            url = f"{BASE}/datasets/download/{ref}/{name}"
            ok = download_file(s, url, dest, rep, f"{ref}:{name}")
            got.append({"name": name, "ok": ok,
                        "bytes": dest.stat().st_size if dest.exists() else 0})
        rep.note(f"dataset_download::{ref}", got[:200])


# ---------------------------------------------------------------- publish


def cmd_publish(rep: Report, src: str, dataset_slug: str, title: str, private: bool = True) -> None:
    """Publish ``src`` as a Kaggle dataset using the official CLI (create or version)."""
    import subprocess

    src_path = Path(src).resolve()
    meta = {
        "title": title,
        "id": f"{_kaggle_username()}/{dataset_slug}",
        "licenses": [{"name": "CC0-1.0"}],
    }
    (src_path / "dataset-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    for args in (
        ["datasets", "create", "-p", str(src_path), "--dir-mode", "zip", "--public" if not private else ""],
        ["datasets", "version", "-p", str(src_path), "-m", "update", "--dir-mode", "zip"],
    ):
        cmd = ["kaggle"] + [a for a in args if a]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        rep.add("publish", "ok" if proc.returncode == 0 else "failed",
                cmd=" ".join(cmd), rc=proc.returncode,
                out=(proc.stdout or "")[-800:], err=(proc.stderr or "")[-800:])
        if proc.returncode == 0:
            break


def _kaggle_username() -> str:
    tok = os.environ.get("KAGGLE_API_TOKEN", "")
    try:
        import base64

        payload = tok.split(".")[1]
        payload += "=" * (-len(payload) % 4)
        data = json.loads(base64.urlsafe_b64decode(payload))
        for key in ("username", "userName", "sub", "email"):
            if data.get(key):
                return str(data[key]).split("@")[0]
    except Exception:  # noqa: BLE001
        pass
    return os.environ.get("KAGGLE_USERNAME", "johnlikescarrot")


# ---------------------------------------------------------------- main


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", default="downloads")
    p.add_argument("--report", default="probe/download_report.json")
    p.add_argument("--limit", type=int, default=10)
    p.add_argument("--dataset", action="append", default=[])
    p.add_argument("cmd", choices=("probe", "competition", "kernels", "datasets", "publish"))
    p.add_argument("--publish-src", default="probe/kernels")
    p.add_argument("--publish-slug", default="vqcc-probe-kernels")
    p.add_argument("--publish-title", default="VQCC probe kernels and verifier sources")
    args = p.parse_args(argv)

    if args.cmd == "publish":
        rep = Report(Path(args.report))
        cmd_publish(rep, args.publish_src, args.publish_slug, args.publish_title)
        return 0

    out = Path(args.out).resolve()
    rep = Report(Path(args.report))
    s = session()
    if args.cmd == "probe":
        cmd_probe(s, rep)
    elif args.cmd == "competition":
        res = cmd_competition(s, out, rep)
        rep.add("competition_summary", "ok", n=len(res),
                failed=[r["name"] for r in res if not r["ok"]][:20])
    elif args.cmd == "kernels":
        cmd_kernels(s, out, rep, args.limit)
    elif args.cmd == "datasets":
        cmd_datasets(s, out, rep, args.dataset)
    return 0


if __name__ == "__main__":
    sys.exit(main())
