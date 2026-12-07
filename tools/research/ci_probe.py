"""CI helper: probe the verification environment and the official verifiers end-to-end.

Prints a compact report and returns the parsed JSON of each verifier so that failures are visible
in ``reports/*.log`` (Actions logs are not readable from the agent sandbox).

Usage:
    python tools/research/ci_probe.py --candidates work/candidates \
        --fcidump downloads/competition/verifiers/dfthcsos/FeMoCo76o113e.fcidump
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, "src")
sys.path.insert(0, ".")

VERIFIER_SRC = Path("competition/verifier_src")


def _dump(label: str, payload: dict, limit: int = 3000) -> None:
    print(f"===== {label} =====", flush=True)
    text = json.dumps(payload, default=str, indent=1)
    print(text[:limit], flush=True)
    print("", flush=True)


def _run(cmd: list[str], timeout: float = 600) -> dict:
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join([str(VERIFIER_SRC), env.get("PYTHONPATH", "")]).rstrip(os.pathsep)
    proc = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=timeout, check=False)
    return {
        "cmd": cmd,
        "rc": proc.returncode,
        "stdout": proc.stdout[-2000:],
        "stderr": proc.stderr[-3000:],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidates", default="work/candidates")
    parser.add_argument("--fcidump", default="downloads/competition/verifiers/dfthcsos/FeMoCo76o113e.fcidump")
    args = parser.parse_args()

    report: dict = {
        "python": sys.version,
        "platform": platform.platform(),
        "cpu_count": os.cpu_count(),
        "disk_free_gb": round(shutil.disk_usage(".").free / 1e9, 2),
        "env_pythonpath": os.environ.get("PYTHONPATH"),
    }
    try:
        import kickmix as km

        report["kickmix"] = {"file": getattr(km, "__file__", None), "doc": (km.__doc__ or "").strip()}
    except Exception as exc:
        report["kickmix_error"] = f"{type(exc).__name__}: {exc}"
    try:
        import numpy as np

        report["numpy"] = np.__version__
    except Exception as exc:
        report["numpy_error"] = str(exc)
    _dump("environment", report)

    cands = Path(args.candidates)
    inv = sorted((cands / "invsqrt").glob("*"))
    dqi = sorted((cands / "dqi").glob("*"))
    dft = sorted([p for p in (cands / "dfthcsos").glob("*") if p.is_dir()])
    print(f"invsqrt candidates: {[p.name for p in inv]}", flush=True)
    print(f"dqi candidates: {[p.name for p in dqi]}", flush=True)
    print(f"dfthcsos candidates: {[p.name for p in dft]}", flush=True)

    if inv:
        _dump("invsqrt --shots-per-x 256", _run([
            sys.executable, str(VERIFIER_SRC / "invsqrt" / "verify_submission_invsqrt.py"),
            str(inv[-1]), "--shots-per-x", "256",
        ], timeout=1800))
    if dqi:
        _dump("dqi --num-shots 256", _run([
            sys.executable, str(VERIFIER_SRC / "dqi" / "verify_submission_dqi.py"),
            str(dqi[-1]), "--num-shots", "256",
        ], timeout=1800))
    if dft and Path(args.fcidump).is_file():
        _dump("dfthcsos --shots-per-address 8", _run([
            sys.executable, str(VERIFIER_SRC / "dfthcsos" / "verify.py"),
            str(dft[-1]), "--shots-per-address", "8", "--fcidump", args.fcidump,
        ], timeout=1800))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
