"""Runner for the Lambda-frontier workflow: fetch bundle, pick archive, run both paths.

Kept as a repo script (not an inline heredoc) so the workflow's behaviour is
reviewable and unit-testable. Every step prints its own state and never raises
past :func:`main`'s exit code, because the workflow records the traceback in
``analysis/lambda_runs/``.
"""
from __future__ import annotations

import json
import sys
import time
import traceback
import zipfile
from pathlib import Path


def fetch_bundle(output_dir: str = "downloads") -> dict:
    """Download the verifier/auth essentials through the proven client path."""
    from vqcc.kaggle_client import KaggleClient

    client = KaggleClient(work_dir=".")
    need = not Path("downloads/competition/verifiers/dfthcsos/verify.py").is_file()
    need = need or not Path("downloads/competition/kickmix/kickmix.so").is_file()
    need = need or not Path("downloads/competition/verifiers/dfthcsos/FeMoCo76o113e.fcidump").is_file()
    if not need:
        return {"status": "present"}
    last = None
    for attempt in (1, 2, 3):
        try:
            files = client.download_competition_essentials(output_dir=output_dir)
            return {"status": "downloaded", "files": len(files)}
        except Exception as exc:  # noqa: BLE001 - recorded, not raised
            last = f"{type(exc).__name__}: {exc}"
            print(f"attempt {attempt} failed: {last}", flush=True)
            time.sleep(20 * attempt)
    return {"status": "failed", "error": last}


def unpack_archive(zip_path: Path, out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(out_dir)
    npz = sorted(out_dir.rglob("submission.npz"))
    if not npz:
        raise FileNotFoundError("no submission.npz inside the archive")
    d = npz[0].parent
    return {
        "dfthcsos_dir": str(d),
        "angles": len(list(d.glob("angle_k_*"))),
        "members": len(list(out_dir.rglob("*"))),
    }


def bundle_dirs() -> tuple[Path, Path]:
    """Locate ``(verifiers_dir, kickmix_dir)`` from the proven discovery helper."""
    from vqcc.verifier_runner import VerifierPaths

    paths = VerifierPaths.discover(".")
    return paths.verifiers_dir, paths.kickmix_dir


def describe_bundle() -> dict:
    """Record exactly what the runner can see — the diagnosis that failed twice."""
    vdir, kdir = bundle_dirs()
    fcidump = vdir / "dfthcsos" / "FeMoCo76o113e.fcidump"
    verify_py = vdir / "dfthcsos" / "verify.py"
    so = kdir / "kickmix.so"
    return {
        "verifiers_dir": str(vdir),
        "kickmix_dir": str(kdir),
        "verify_py": verify_py.is_file(),
        "fcidump": fcidump.is_file(),
        "fcidump_bytes": fcidump.stat().st_size if fcidump.is_file() else 0,
        "kickmix_so": so.is_file(),
        "launch_dir": str(Path.cwd()),
    }


def run_search(dfth_dir: str, brot: int, record: float, top_k: int) -> dict:
    from vqcc.frontier_search import main as search_main

    vdir, _ = bundle_dirs()
    argv = [
        "--submission", dfth_dir,
        "--verifiers", str(vdir),
        "--brot", str(brot),
        "--record", str(record),
        "--top-k", str(top_k),
        "--out", "artifacts/lambda_search.json",
    ]
    return {"exit": search_main(argv), "verifiers_dir": str(vdir)}


def run_refit(dfth_dir: str, brot: int, h2_mode: str) -> dict:
    from vqcc.lambda_refit import main as refit_main

    vdir, _ = bundle_dirs()
    argv = [
        "--submission", dfth_dir,
        "--verifiers", str(vdir),
        "--brot", str(brot),
        "--mode", "both",
        "--h2-mode", h2_mode,
        "--top-k", "12",
        "--write-best", "artifacts/dfthcsos_collapsed",
        "--out", "artifacts/lambda_refit.json",
    ]
    return {"exit": refit_main(argv)}


def verify_candidate(verifiers: str = "downloads/competition/verifiers") -> dict:
    from vqcc.verifier_runner import VerifierPaths, VerifierRunner

    if not Path("artifacts/dfthcsos_collapsed/submission.npz").is_file():
        return {"status": "skipped", "reason": "no staged candidate"}
    runner = VerifierRunner(VerifierPaths.discover(".", verifiers_dir=verifiers))
    res = runner.verify_dfthcsos("artifacts/dfthcsos_collapsed", salt="")
    Path("artifacts/collapse_verify.json").write_text(
        json.dumps(res, indent=2, default=str) + "\n", encoding="utf-8"
    )
    return {k: res.get(k) for k in ("status", "cost", "ratio", "error")}


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    stage = args[0] if args else ""
    Path("artifacts").mkdir(exist_ok=True)
    try:
        if stage == "bundle":
            print(json.dumps(fetch_bundle(), indent=2))
        elif stage == "unpack":
            zip_path = Path(args[1])
            info = unpack_archive(zip_path, Path("downloads/archive/unpacked"))
            Path("artifacts/lambda_inputs.json").write_text(json.dumps(info, indent=2) + "\n")
            print(json.dumps(info, indent=2))
        elif stage == "search":
            dfth = Path("artifacts/lambda_inputs.json")
            info = json.loads(dfth.read_text())
            print(json.dumps(run_search(info["dfthcsos_dir"], 7, 35.60678, 10), indent=2))
        elif stage == "refit":
            info = json.loads(Path("artifacts/lambda_inputs.json").read_text())
            print(json.dumps(run_refit(info["dfthcsos_dir"], 7, "match"), indent=2))
        elif stage == "verify":
            print(json.dumps(verify_candidate(), indent=2, default=str))
        else:
            print(f"unknown stage {stage!r}", file=sys.stderr)
            return 2
    except Exception:  # noqa: BLE001 - the workflow records this
        print(traceback.format_exc())
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
