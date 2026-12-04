#!/usr/bin/env python3
"""Verify rebuilt frontier circuits with the official verifiers (runs on Actions).

Usage (from repo root, on a runner with CPython 3.13 + the tonylica runtime):

    python scripts/rebuild_frontier.py \
        --build-dir build/tonylica \
        --kickmix  /path/to/runtime/kickmix \
        --verifiers /path/to/verifiers \
        [--tasks invsqrt dqi chemistry] [--shots dqi:1024 invsqrt:64]

Everything it prints lands in build/frontier_receipt.json, which the workflow
commits under kaggle_data/extracted/. Large circuit files are never committed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import time

EXPECTED = {
    # sha256 pins of the 32.85306 release (tonylica expected_sha256.json)
    "invsqrt.kmb": "68eb8c13ebc75c5e443ed5a8c6357c2c77e6676c499ed1324108bf025faf1489",
    "dqi.kmb": "4b5721411adc239f61fc11c773a2358b75dfe7cb15586efae4f0459c77d77e52",
}


def sha256_file(p: pathlib.Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check_pins(build: pathlib.Path, receipt: dict) -> None:
    ok = True
    for name, want in EXPECTED.items():
        p = build / name
        if not p.exists():
            receipt.setdefault("pins", {})[name] = {"present": False}
            ok = False
            continue
        got = sha256_file(p)
        receipt.setdefault("pins", {})[name] = {
            "present": True, "sha256": got, "expected": want, "match": got == want}
        ok = ok and got == want
    receipt["pins_ok"] = ok


def run_one(cmd: list[str], env: dict, log_name: str, timeout: int) -> dict:
    t0 = time.time()
    p = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=timeout)
    out = {"cmd": " ".join(cmd), "exit": p.returncode,
           "seconds": round(time.time() - t0, 1)}
    tail = (p.stdout or "").strip().splitlines()[-40:]
    out["stdout_tail"] = "\n".join(tail)
    err = (p.stderr or "").strip().splitlines()[-20:]
    out["stderr_tail"] = "\n".join(err)
    # try to lift the JSON cost out of stdout
    for line in reversed((p.stdout or "").splitlines()):
        line = line.strip()
        if line.startswith("{"):
            try:
                out["result"] = json.loads(line)
                break
            except Exception:
                pass
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build-dir", required=True, type=pathlib.Path)
    ap.add_argument("--kickmix", required=True, type=pathlib.Path,
                    help="directory containing kickmix.so (importable)")
    ap.add_argument("--verifiers", required=True, type=pathlib.Path)
    ap.add_argument("--dqi-shots", type=int, default=1024,
                    help="smoke shots for DQI (default 1024; full = 102400)")
    ap.add_argument("--invsqrt-max-x", type=int, default=4096)
    ap.add_argument("--invsqrt-shots", type=int, default=1)
    args = ap.parse_args()

    receipt: dict = {"python": sys.version, "build_dir": str(args.build_dir)}
    build = args.build_dir.resolve()
    try:
        receipt["files"] = {p.name: {"size": p.stat().st_size, "sha256": sha256_file(p)}
                            for p in sorted(build.rglob("*")) if p.is_file()}
    except Exception as err:  # noqa: BLE001
        receipt["files_error"] = repr(err)
    check_pins(build, receipt)

    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(
        [str(args.kickmix), str(args.verifiers), env.get("PYTHONPATH", "")])
    env["OPENBLAS_NUM_THREADS"] = "1"
    py = sys.executable

    if (build / "invsqrt.kmb").exists():
        receipt["invsqrt"] = run_one(
            [py, str(args.verifiers / "invsqrt" / "verify_submission_invsqrt.py"),
             str(build / "invsqrt.kmb"),
             "--max-x", str(args.invsqrt_max_x),
             "--shots-per-x", str(args.invsqrt_shots), "--salt", "rebuild-smoke"],
            env, "invsqrt", timeout=3600)

    if (build / "dqi.kmb").exists():
        receipt["dqi"] = run_one(
            [py, str(args.verifiers / "dqi" / "verify_submission_dqi.py"),
             str(build / "dqi.kmb"),
             "--num-shots", str(args.dqi_shots), "--batch-size", "256",
             "--log2-delta", "-10.0", "--salt", "rebuild-smoke"],
            env, "dqi", timeout=7200)

    if chem.is_dir() and (chem / "submission.npz").exists():
        # chemistry verifier takes the submission dir; it is deterministic,
        # full 64 shots/address is the ~25 s documented case.
        receipt["chemistry"] = run_one(
            [py, str(args.verifiers / "dfthcsos" / "verify.py"), str(chem),
             "--salt", "rebuild-smoke"],
            env, "chemistry", timeout=7200)

    try:
        build.mkdir(parents=True, exist_ok=True)
        (build / "frontier_receipt.json").write_text(json.dumps(receipt, indent=2))
    except Exception as err:  # noqa: BLE001
        print("receipt write failed:", repr(err), file=sys.stderr)
        pathlib.Path("frontier_receipt.json").write_text(json.dumps(receipt, indent=2))
    print(json.dumps({"pins_ok": receipt.get("pins_ok"),
                      "tasks": {k: (v.get("exit"),
                                    (v.get("result") or {}).get("score"))
                                for k, v in receipt.items()
                                if k in ("invsqrt", "dqi", "chemistry")}}, indent=2))
    return 0 if receipt.get("pins_ok") else 2


if __name__ == "__main__":
    sys.exit(main())