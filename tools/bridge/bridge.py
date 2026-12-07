"""Evidence bridge: copy competition-provided sources and diagnostics into the repo.

Runs on GitHub Actions (where Kaggle downloads work) and writes *small text files* into
``competition/`` so that the agent sandbox — which cannot download artifacts — can read the exact
official verifier code and environment details.

Nothing here touches the network except through :class:`vqcc.kaggle_client.KaggleClient`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import textwrap
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

TEXT_SUFFIXES = {".py", ".md", ".txt", ".json", ".yml", ".yaml", ".cfg", ".toml", ".npz.txt"}
MAX_TEXT_BYTES = 2 * 1024 * 1024


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _run(cmd: list[str], cwd: Path | None = None, timeout: int = 300) -> dict[str, Any]:
    t0 = time.time()
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return {
            "cmd": cmd,
            "returncode": proc.returncode,
            "stdout": proc.stdout,
            "stderr": proc.stderr,
            "seconds": round(time.time() - t0, 2),
        }
    except Exception as exc:  # pragma: no cover - defensive
        return {
            "cmd": cmd,
            "returncode": None,
            "stdout": "",
            "stderr": f"{type(exc).__name__}: {exc}",
            "seconds": round(time.time() - t0, 2),
        }


def _copy_tree_text(src_root: Path, dst_root: Path) -> list[dict[str, Any]]:
    copied: list[dict[str, Any]] = []
    if not src_root.is_dir():
        return copied
    for path in sorted(src_root.rglob("*")):
        if not path.is_file():
            continue
        if path.suffix not in TEXT_SUFFIXES:
            copied.append({"path": str(path.relative_to(src_root)), "skipped": "binary"})
            continue
        if path.stat().st_size > MAX_TEXT_BYTES:
            copied.append({"path": str(path.relative_to(src_root)), "skipped": "too-large"})
            continue
        rel = path.relative_to(src_root)
        out = dst_root / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, out)
        copied.append(
            {
                "path": str(rel),
                "bytes": out.stat().st_size,
                "sha256": _sha256(out),
            }
        )
    return copied


def _module_probe() -> dict[str, Any]:
    info: dict[str, Any] = {
        "python": sys.version,
        "python_executable": sys.executable,
        "platform": sys.platform,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    try:
        import numpy  # noqa: F401

        info["numpy"] = numpy.__version__
    except Exception as exc:  # pragma: no cover
        info["numpy"] = f"unavailable: {exc}"
    try:
        import scipy  # noqa: F401

        info["scipy"] = scipy.__version__
    except Exception as exc:  # pragma: no cover
        info["scipy"] = f"unavailable: {exc}"
    try:
        import kickmix as km

        info["kickmix_module"] = getattr(km, "__file__", None)
        info["kickmix_doc"] = (getattr(km, "__doc__", "") or "").strip()
        info["kickmix_attrs"] = [a for a in dir(km) if not a.startswith("_")]
    except Exception as exc:  # pragma: no cover
        info["kickmix_import_error"] = f"{type(exc).__name__}: {exc}"
    return info


def _verifier_cli_help(verifiers_dir: Path) -> dict[str, Any]:
    env = dict(os.environ)
    kickmix_dir = verifiers_dir.parent / "kickmix"
    env["PYTHONPATH"] = os.pathsep.join([str(kickmix_dir), str(verifiers_dir)])
    out: dict[str, Any] = {}
    for name, script in (
        ("invsqrt", "invsqrt/verify_submission_invsqrt.py"),
        ("dqi", "dqi/verify_submission_dqi.py"),
        ("dfthcsos", "dfthcsos/verify.py"),
    ):
        path = verifiers_dir / script
        if not path.is_file():
            out[name] = {"missing": str(path)}
            continue
        t0 = time.time()
        try:
            proc = subprocess.run(
                [sys.executable, str(path), "--help"],
                cwd=str(verifiers_dir),
                env=env,
                capture_output=True,
                text=True,
                timeout=180,
                check=False,
            )
            out[name] = {
                "returncode": proc.returncode,
                "help": proc.stdout,
                "stderr": proc.stderr[-4000:],
                "seconds": round(time.time() - t0, 2),
            }
        except Exception as exc:  # pragma: no cover
            out[name] = {"error": f"{type(exc).__name__}: {exc}"}
    return out


def _listing(root: Path, limit: int = 400) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not root.is_dir():
        return rows
    for path in sorted(root.rglob("*")):
        if path.is_file():
            rows.append(
                {"path": str(path.relative_to(root)), "bytes": path.stat().st_size}
            )
            if len(rows) >= limit:
                break
    return rows


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work-dir", default=".")
    parser.add_argument("--downloads-dir", default="downloads")
    parser.add_argument("--competition-out", default="competition")
    parser.add_argument("--reports-dir", default="reports")
    parser.add_argument("--skip-download", action="store_true")
    parser.add_argument(
        "--sample-b64",
        action="append",
        default=[],
        help="Competition-relative paths to embed as base64 (max 2 MB each).",
    )
    args = parser.parse_args(list(argv) if argv is not None else None)

    work = Path(args.work_dir).resolve()
    downloads = work / args.downloads_dir
    comp_out = work / args.competition_out
    reports = work / args.reports_dir
    comp_out.mkdir(parents=True, exist_ok=True)
    reports.mkdir(parents=True, exist_ok=True)

    status: dict[str, Any] = {"started_at_utc": datetime.now(timezone.utc).isoformat()}

    # 1. Download the competition package (kickmix + verifiers + samples).
    comp_root = downloads / "competition"
    if not args.skip_download:
        try:
            sys.path.insert(0, str(work / "src"))
            from vqcc.kaggle_client import KaggleClient

            client = KaggleClient(work_dir=str(work))
            files = client.download_competition_files(output_dir=str(downloads))
            status["competition_download"] = {
                "files": len(files) if hasattr(files, "__len__") else str(files),
                "ok": True,
            }
        except Exception as exc:  # pragma: no cover - network dependent
            status["competition_download"] = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}

    status["competition_listing"] = _listing(comp_root, limit=400)

    # 2. Copy verifier sources (text only) into the repo for local reproduction.
    verifiers_src = comp_root / "verifiers"
    vdst = comp_out / "verifier_src"
    if vdst.exists():
        shutil.rmtree(vdst)
    status["verifier_copy"] = _copy_tree_text(verifiers_src, vdst)

    # 3. Environment + CLI help.
    status["environment"] = _module_probe()
    status["verifier_cli"] = _verifier_cli_help(verifiers_src)

    # 4. Optionally embed small samples as base64 (e.g. sample invsqrt.kmb) so the sandbox can
    #    validate its local kickmix against the competition build.
    samples_dir = comp_out / "samples"
    embedded: list[dict[str, Any]] = []
    for rel in args.sample_b64:
        src = comp_root / rel
        if not src.is_file():
            embedded.append({"path": rel, "error": "missing"})
            continue
        if src.stat().st_size > 2 * 1024 * 1024:
            embedded.append({"path": rel, "error": "too-large", "bytes": src.stat().st_size})
            continue
        import base64

        samples_dir.mkdir(parents=True, exist_ok=True)
        out = samples_dir / (Path(rel).name + ".b64")
        out.write_text(base64.b64encode(src.read_bytes()).decode("ascii"))
        embedded.append(
            {"path": rel, "b64": str(out.relative_to(work)), "bytes": src.stat().st_size}
        )
    status["embedded_samples"] = embedded

    # 5. Report.
    status["finished_at_utc"] = datetime.now(timezone.utc).isoformat()
    (comp_out / "BRIDGE_STATUS.json").write_text(json.dumps(status, indent=1))

    env = status.get("environment", {})
    lines = [
        "# Evidence bridge report",
        "",
        f"- Generated: `{status['finished_at_utc']}`",
        f"- Python: `{env.get('python', '?').splitlines()[0]}`",
        f"- numpy: `{env.get('numpy')}` / scipy: `{env.get('scipy')}`",
        f"- kickmix module: `{env.get('kickmix_module')}`",
        f"- competition download: `{status.get('competition_download')}`",
        "",
        "## Competition files",
        "",
        "| path | bytes |",
        "| :--- | ---: |",
    ]
    for row in status["competition_listing"][:200]:
        lines.append(f"| `{row['path']}` | {row['bytes']} |")
    lines += ["", "## Copied verifier sources", "", "| path | bytes |", "| :--- | ---: |"]
    for row in status["verifier_copy"]:
        if "skipped" in row:
            lines.append(f"| `{row['path']}` | skipped: {row['skipped']} |")
        else:
            lines.append(f"| `{row['path']}` | {row['bytes']} |")
    lines += ["", "## Verifier CLI help", ""]
    for name, payload in status.get("verifier_cli", {}).items():
        lines.append(f"### `{name}`")
        lines.append("")
        lines.append("```text")
        lines.append(textwrap.indent((payload.get("help") or payload.get("stderr") or payload.get("error") or "")[-6000:], ""))
        lines.append("```")
        lines.append("")
    (reports / "BRIDGE_REPORT.md").write_text("\n".join(lines))

    print(json.dumps({k: v for k, v in status.items() if k != "verifier_copy"}, indent=1)[:20000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
