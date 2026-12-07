"""Run a sandboxed job inside a Kaggle kernel and publish results as a dataset.

Design (why this exists)
------------------------
GitHub Actions runners are thin (2 cores) and Actions logs/artifacts are not
reliably retrievable from this environment. Kaggle's CPU kernels give a much faster
machine *and* their output files are listable/downloadable through the Kaggle API,
so results can be pulled back as a dataset (or listed via ``/kernels/output``).

Usage inside a Kaggle kernel (see ``kaggle/jobs/*.py``)::

    from vqcc.kaggle_job import main
    main("name-of-job")
"""

from __future__ import annotations

import base64
import json
import os
import shutil
import subprocess
import sys
import tarfile
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

WORK = Path("/kaggle/working")
INPUT = Path("/kaggle/input")


def log(*parts: Any) -> None:
    print(f"[{time.strftime('%H:%M:%S')}]", *parts, flush=True)


# --------------------------------------------------------------- creds


def _token_username() -> str:
    tok = os.environ.get("KAGGLE_API_TOKEN", "").strip()
    try:
        payload = tok.split(".")[1]
        payload += "=" * (-len(payload) % 4)
        data = json.loads(base64.urlsafe_b64decode(payload))
        for key in ("username", "userName", "sub", "email", "login"):
            if data.get(key):
                return str(data[key]).split("@")[0]
    except Exception:  # noqa: BLE001
        pass
    return os.environ.get("KAGGLE_USERNAME", "")


def ensure_kaggle_credentials() -> None:
    """Write the KGAT bearer token into a kaggle.json the SDK/CLI both accept."""
    token = os.environ.get("KAGGLE_API_TOKEN", "").strip()
    if not token:
        log("KAGGLE_API_TOKEN absent; Kaggle publish will be skipped")
        return
    user = _token_username()
    home = Path.home() / ".kaggle"
    home.mkdir(parents=True, exist_ok=True)
    (home / "kaggle.json").write_text(json.dumps({"username": user, "key": token}), encoding="utf-8")
    (home / "kaggle.json").chmod(0o600)
    log("wrote ~/.kaggle/kaggle.json for user", user or "<unknown>")


# --------------------------------------------------------------- bootstrap


def kaggle_add_dataset(ref: str, dest: Path, *, unzip: bool = True) -> bool:
    """Fetch a dataset through the Kaggle CLI (needs an API token in the kernel)."""
    dest.mkdir(parents=True, exist_ok=True)
    cmd = ["kaggle", "datasets", "download", "-d", ref, "-p", str(dest), "--unzip"]
    if not unzip:
        cmd = ["kaggle", "datasets", "download", "-d", ref, "-p", str(dest)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    ok = proc.returncode == 0
    log("kaggle dataset download", ref, "ok" if ok else "FAILED", proc.stderr[-200:] if not ok else "")
    return ok


def extract_tarball(tar_path: Path, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    with tarfile.open(tar_path, "r:gz") as tf:
        tf.extractall(dest)  # noqa: S202 (trusted, self-produced bundle)
    log("extracted", tar_path.name, "->", dest)


def fetch_repo(tar_url: str | None = None, tar_path: Path | None = None) -> Path:
    """Materialise the VQCC source tree (src/ + scripts/) under /kaggle/working/repo."""
    repo = WORK / "repo"
    if repo.is_dir():
        return repo
    repo.mkdir(parents=True, exist_ok=True)
    if tar_path and tar_path.is_file():
        extract_tarball(tar_path, repo)
    elif tar_url:
        tmp = WORK / "repo.tar.gz"
        subprocess.run(["curl", "-LsSf", tar_url, "-o", str(tmp)], check=True)
        extract_tarball(tmp, repo)
    else:
        raise RuntimeError("no source bundle available (need dataset or tar_url)")
    # dataset zips may nest a single directory
    entries = [p for p in repo.iterdir() if p.is_dir()]
    if not any((repo / "src").is_dir() for _ in [0]) and len(entries) == 1:
        nested = entries[0]
        if (nested / "src").is_dir():
            return nested
    return repo


def install_repo(repo: Path) -> None:
    src = repo / "src"
    if str(src) not in sys.path:
        sys.path.insert(0, str(src))
    os.environ.setdefault("PYTHONPATH", str(src))
    log("PYTHONPATH set to", src)


# --------------------------------------------------------------- publish


def publish_dir(src: Path, slug: str, title: str, *, public: bool = True) -> dict[str, Any]:
    """Publish (create or re-version) ``src`` as a Kaggle dataset."""
    src.mkdir(parents=True, exist_ok=True)
    user = _token_username()
    meta = {
        "title": title[:50],
        "id": f"{user}/{slug}",
        "licenses": [{"name": "CC0-1.0"}],
    }
    (src / "dataset-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    flag = "--public" if public else "--private"
    attempts = [
        ["kaggle", "datasets", "create", "-p", str(src), "--dir-mode", "zip", flag],
        ["kaggle", "datasets", "version", "-p", str(src), "-m", f"update {datetime.now(timezone.utc).isoformat()}", "--dir-mode", "zip"],
    ]
    out: dict[str, Any] = {"dataset": meta["id"], "attempts": []}
    for cmd in attempts:
        proc = subprocess.run(cmd, capture_output=True, text=True)
        out["attempts"].append({"cmd": " ".join(cmd), "rc": proc.returncode,
                                "stdout": proc.stdout[-800:], "stderr": proc.stderr[-800:]})
        log("publish", " ".join(cmd), "rc", proc.returncode)
        if proc.returncode == 0:
            out["ok"] = True
            return out
    out["ok"] = False
    return out


# --------------------------------------------------------------- main


def main(job: str) -> int:
    """Execute the job module ``kaggle.jobs.<job>`` with logging and publish."""
    t0 = time.time()
    ensure_kaggle_credentials()
    WORK.mkdir(parents=True, exist_ok=True)

    job_mod = _import_job(job)
    status: dict[str, Any] = {"job": job, "started_utc": datetime.now(timezone.utc).isoformat()}
    try:
        result = job_mod.run(WORK, INPUT, log)  # type: ignore[attr-defined]
        status.update({"status": "ok", "result": result})
    except Exception as exc:  # noqa: BLE001
        status.update({"status": "error", "error": f"{type(exc).__name__}: {exc}",
                       "traceback": traceback.format_exc()[-8000:]})
    status["elapsed_s"] = round(time.time() - t0, 1)
    (WORK / "job_status.json").write_text(json.dumps(status, indent=2, default=str), encoding="utf-8")
    log("job status:", status["status"], "in", status["elapsed_s"], "s")

    out_dir = WORK / "out"
    out_dir.mkdir(exist_ok=True)
    (out_dir / "job_status.json").write_text(json.dumps(status, indent=2, default=str), encoding="utf-8")
    slug = getattr(job_mod, "PUBLISH_SLUG", f"vqcc-job-{job}")
    title = getattr(job_mod, "PUBLISH_TITLE", f"VQCC job {job}")
    if os.environ.get("VQCC_SKIP_PUBLISH") != "1":
        publish_dir(out_dir, slug, title)
    return 0 if status["status"] == "ok" else 1


def _import_job(job: str):
    for base in (WORK / "repo", WORK, Path.cwd()):
        cand = base / "kaggle" / "jobs"
        if (cand / f"{job}.py").is_file():
            sys.path.insert(0, str(base))
            break
    return __import__(f"kaggle.jobs.{job}", fromlist=["run"])
