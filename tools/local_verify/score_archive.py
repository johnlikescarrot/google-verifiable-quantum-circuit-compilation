"""Local, offline scoring of a VQCC ``submission.zip`` using the official verifier sources.

The repository vendors the *unmodified* competition verifier sources under
``competition/verifier_src/`` (populated by ``.github/workflows/evidence_bridge.yml``).  This tool
runs those sources directly so that any candidate archive can be scored without Kaggle, and prints
per-task costs plus the geometric-mean leaderboard score.

It is intentionally thin: the arithmetic belongs to the competition code, not to this repository.

Usage::

    PYTHONPATH=src python tools/local_verify/score_archive.py submission.zip \
        --workdir /tmp/vqcc --fcidump downloads/competition/verifiers/dfthcsos/FeMoCo76o113e.fcidump

Notes
-----
* ``invsqrt`` needs the circuit plus ``kickmix``; the full 200M-shot verification takes minutes on
  4 cores.  ``--invsqrt-shots-per-x`` defaults to the official 64; ``--fast`` uses a smaller,
  *indicative* count that is not a substitute for a real PASS.
* ``dqi`` needs ``kickmix`` and the full 102,400 shots.
* ``dfthcsos`` needs ``kickmix`` and the 128 MB ``FeMoCo76o113e.fcidump`` reference integrals.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path
from typing import Any, Iterable

REPO_ROOT = Path(__file__).resolve().parents[2]
VERIFIER_SRC = REPO_ROOT / "competition" / "verifier_src"
REF_COST = {
    "invsqrt": 2076774.233715282,
    "dqi": 24439463583672.93,
    "dfthcsos": 3355599588.3155365,
}


def _env() -> dict[str, str]:
    env = dict(os.environ)
    parts = [str(VERIFIER_SRC)]
    if env.get("PYTHONPATH"):
        parts.append(env["PYTHONPATH"])
    env["PYTHONPATH"] = os.pathsep.join(parts)
    return env


def _run_json(cmd: list[str], timeout: float, cwd: Path | None = None) -> dict[str, Any]:
    t0 = time.time()
    proc = subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        env=_env(),
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )
    payload: dict[str, Any] = {
        "cmd": cmd,
        "returncode": proc.returncode,
        "seconds": round(time.time() - t0, 2),
        "stderr_tail": proc.stderr[-2000:],
    }
    try:
        decoder = json.JSONDecoder()
        found = None
        text = proc.stdout
        for idx, ch in enumerate(text):
            if ch != "{":
                continue
            try:
                obj, _ = decoder.raw_decode(text[idx:])
            except json.JSONDecodeError:
                continue
            if isinstance(obj, dict) and "status" in obj:
                found = obj
        payload["json"] = found
    except Exception:  # pragma: no cover - defensive
        payload["json"] = None
    if payload["json"] is None:
        payload["stdout_tail"] = proc.stdout[-2000:]
    return payload


def extract_archive(zip_path: Path, dest: Path) -> dict[str, Path]:
    """Extract ``submission.zip`` and return the resolved task inputs."""
    dest.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(dest)
    invsqrt = dest / "invsqrt.kmb"
    dqi = dest / "dqi.kmb"
    dft_dir = dest / "dfthcsos"
    for path in (invsqrt, dqi):
        if not path.is_file():
            raise SystemExit(f"submission.zip is missing {path.name}")
    if not dft_dir.is_dir():
        raise SystemExit("submission.zip is missing the dfthcsos/ directory")
    if not any(dft_dir.glob("angle_k_*")):
        raise SystemExit("dfthcsos/ has no angle_k_* circuits")
    if not (dft_dir / "submission.npz").is_file():
        raise SystemExit("dfthcsos/ has no submission.npz")
    return {"invsqrt": invsqrt, "dqi": dqi, "dfthcsos": dft_dir}


def score_invsqrt(circuit: Path, *, shots_per_x: int, salt: str, timeout: float) -> dict[str, Any]:
    cmd = [
        sys.executable,
        str(VERIFIER_SRC / "invsqrt" / "verify_submission_invsqrt.py"),
        str(circuit),
        "--shots-per-x",
        str(shots_per_x),
    ]
    if salt:
        cmd += ["--salt", salt]
    return _run_json(cmd, timeout=timeout)


def score_dqi(circuit: Path, *, num_shots: int, salt: str, timeout: float) -> dict[str, Any]:
    cmd = [
        sys.executable,
        str(VERIFIER_SRC / "dqi" / "verify_submission_dqi.py"),
        str(circuit),
        "--num-shots",
        str(num_shots),
    ]
    if salt:
        cmd += ["--salt", salt]
    return _run_json(cmd, timeout=timeout)


def score_dfthcsos(
    dft_dir: Path, *, salt: str, shots_per_address: int, fcidump: Path | None, timeout: float
) -> dict[str, Any]:
    cmd = [
        sys.executable,
        str(VERIFIER_SRC / "dfthcsos" / "verify.py"),
        str(dft_dir),
        "--shots-per-address",
        str(shots_per_address),
    ]
    if salt:
        cmd += ["--salt", salt]
    if fcidump is not None:
        cmd += ["--fcidump", str(fcidump)]
    return _run_json(cmd, timeout=timeout, cwd=VERIFIER_SRC / "dfthcsos")


def gm_from_costs(costs: dict[str, float]) -> float:
    product = 1.0
    for task, ref in REF_COST.items():
        cost = costs.get(task)
        if not cost or not math.isfinite(cost) or cost <= 0:
            return 0.0
        product *= ref / cost
    return product ** (1.0 / 3.0)


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("archive", help="Path to submission.zip")
    parser.add_argument("--workdir", default=None, help="Scratch directory (default: tempdir)")
    parser.add_argument("--fcidump", default=None, help="Path to FeMoCo76o113e.fcidump")
    parser.add_argument("--salt", default="", help="Verifier salt (default empty)")
    parser.add_argument("--invsqrt-shots-per-x", type=int, default=64)
    parser.add_argument("--dqi-num-shots", type=int, default=102400)
    parser.add_argument("--dfth-shots-per-address", type=int, default=64)
    parser.add_argument("--fast", action="store_true", help="Indicative low-shot run (not a real PASS)")
    parser.add_argument("--tasks", default="invsqrt,dqi,dfthcsos")
    parser.add_argument("--timeout", type=float, default=5400.0)
    parser.add_argument("--out", default=None, help="Write the JSON summary here")
    args = parser.parse_args(list(argv) if argv is not None else None)

    if args.fast:
        args.invsqrt_shots_per_x = min(args.invsqrt_shots_per_x, 256)
        args.dqi_num_shots = min(args.dqi_num_shots, 4096)
        args.dfth_shots_per_address = min(args.dfth_shots_per_address, 8)

    zip_path = Path(args.archive).resolve()
    workdir = Path(args.workdir).resolve() if args.workdir else Path(tempfile.mkdtemp(prefix="vqcc_"))
    inputs = extract_archive(zip_path, workdir)
    tasks = [t.strip() for t in args.tasks.split(",") if t.strip()]

    results: dict[str, Any] = {}
    costs: dict[str, float] = {}
    if "invsqrt" in tasks:
        res = score_invsqrt(
            inputs["invsqrt"], shots_per_x=args.invsqrt_shots_per_x, salt=args.salt, timeout=args.timeout
        )
        results["invsqrt"] = res
        if res.get("json", {}).get("status") == "PASS":
            costs["invsqrt"] = float(res["json"]["score"])
    if "dqi" in tasks:
        res = score_dqi(inputs["dqi"], num_shots=args.dqi_num_shots, salt=args.salt, timeout=args.timeout)
        results["dqi"] = res
        if res.get("json", {}).get("status") == "PASS":
            costs["dqi"] = float(res["json"]["score"])
    if "dfthcsos" in tasks:
        res = score_dfthcsos(
            inputs["dfthcsos"],
            salt=args.salt,
            shots_per_address=args.dfth_shots_per_address,
            fcidump=Path(args.fcidump) if args.fcidump else None,
            timeout=args.timeout,
        )
        results["dfthcsos"] = res
        if res.get("json", {}).get("status") == "PASS":
            costs["dfthcsos"] = float(res["json"]["score"])

    summary = {
        "archive": str(zip_path),
        "salt": args.salt,
        "fast": args.fast,
        "costs": costs,
        "ratios": {t: REF_COST[t] / c for t, c in costs.items()},
        "gm": gm_from_costs(costs),
        "all_tasks_passed": len(costs) == 3,
        "tasks": results,
    }
    text = json.dumps(summary, indent=1)
    if args.out:
        Path(args.out).write_text(text)
    print(text)
    return 0 if summary["all_tasks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
