#!/usr/bin/env python3
"""Score a submission directory with the *official* competition verifiers.

Runs whichever of the three tasks exist in the submission directory, using the
unmodified verifier scripts from the official bundle (`data/comp/verifiers`),
and prints + records the exact costs and the geometric-mean score.

Note: `kickmix` is imported from the competition data directory first (the
submission's `.kmb` files are parsed by that exact binary), falling back to the
PyPI wheel of the same version.

Usage:
    python scripts/verify_submission.py data/candidates/portfolio_vN \
        [--tasks invsqrt,dqi,dfthcsos] [--salt ''] [--quick]

`--quick` lowers the shot counts (structure/cost smoke test, NOT a submission
gate: dqi failures and invsqrt tail behaviour need the full run).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMP = ROOT / "data" / "comp"
REF_COST = {
    # reference costs under the default (empty) salt
    "invsqrt": 2076774.233715282,
    "dqi": 24439463583672.93,
    "dfthcsos": 3355599588.3155365,
}


def find_task_files(sub: Path) -> dict[str, Path]:
    out: dict[str, Path] = {}
    for name in ("invsqrt", "dqi"):
        for ext in (".kmb", ".kmx"):
            p = sub / f"{name}{ext}"
            if p.exists():
                out[name] = p
    if (sub / "dfthcsos").is_dir():
        out["dfthcsos"] = sub / "dfthcsos"
    return out


def cmd_for(task: str, path: Path, quick: bool, salt: str, batch: int) -> list[str]:
    py = sys.executable
    if task == "invsqrt":
        cmd = [py, str(COMP / "verifiers/invsqrt/verify_submission_invsqrt.py"), str(path)]
        if quick:
            cmd += ["--shots-per-x", "1", "--batch-size", "12"]
        return cmd + ["--salt", salt]
    if task == "dqi":
        cmd = [py, str(COMP / "verifiers/dqi/verify_submission_dqi.py"), str(path)]
        if quick:
            cmd += ["--num-shots", "256", "--batch-size", "256"]
        return cmd + ["--salt", salt]
    cmd = [py, str(COMP / "verifiers/dfthcsos/verify.py"), str(path)]
    if quick:
        cmd += ["--shots-per-address", "1"]
    return cmd + ["--salt", salt]


def parse_json(text: str) -> dict | None:
    # verifiers print a single JSON object (possibly after log lines)
    for m in re.finditer(r"\{.*?\n\}", text, re.S):
        try:
            return json.loads(m.group(0))
        except json.JSONDecodeError:
            continue
    try:
        return json.loads(text.strip().splitlines()[-1])
    except Exception:
        return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("submission", type=Path)
    ap.add_argument("--tasks", default="invsqrt,dqi,dfthcsos")
    ap.add_argument("--salt", default="")
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--report", default="")
    args = ap.parse_args()

    sub = args.submission.resolve()
    have = find_task_files(sub)
    tasks = [t for t in args.tasks.split(",") if t]
    missing = [t for t in tasks if t not in have]
    if missing:
        print(f"missing tasks in {sub}: {missing}", file=sys.stderr)
        return 1

    env = dict(os.environ)
    # The bundled kickmix.so is built for the Kaggle image (CPython 3.13), so it
    # only works on a matching interpreter; otherwise use the PyPI wheel of the
    # same kickmix version, which is ABI-compatible across minor versions.
    use_bundled = (COMP / "kickmix" / "kickmix.so").exists() and sys.version_info[:2] == (3, 13)
    paths = [str(COMP)]
    if use_bundled:
        paths.insert(0, str(COMP / "kickmix"))
    if env.get("PYTHONPATH"):
        paths.append(env["PYTHONPATH"])
    env["PYTHONPATH"] = ":".join(paths)
    print(f"kickmix source: {'official bundle (cp313)' if use_bundled else 'installed package'}")

    results: dict[str, dict] = {}
    for task in tasks:
        path = have[task]
        cmd = cmd_for(task, path, args.quick, args.salt, 0)
        print(f"\n=== {task}: {path.name} ===", flush=True)
        t0 = time.time()
        print("  $", " ".join(cmd), flush=True)
        proc = subprocess.run(cmd, capture_output=True, text=True, env=env)
        if proc.stderr.strip():
            print("  stderr:", proc.stderr[-1500:], flush=True)
        dt = time.time() - t0
        blob = parse_json(proc.stdout) or {}
        blob["_elapsed_s"] = round(dt, 1)
        blob["_rc"] = proc.returncode
        if proc.returncode != 0:
            blob.setdefault("status", "FAIL")
            blob["_stderr_tail"] = proc.stderr[-2000:]
        results[task] = blob
        print(json.dumps({k: v for k, v in blob.items() if not k.startswith("_")}, indent=1)[:2000], flush=True)
        print(f"[{task}] {dt:.0f}s rc={proc.returncode}", flush=True)

    # ------------------------------------------------------------------
    ok = all(results[t].get("status") == "PASS" for t in tasks)
    score = None
    if len(tasks) == 3 and all(t in REF_COST for t in tasks):
        ratios = []
        for t in tasks:
            cost = results[t].get("score", float("inf"))
            if cost and cost > 0:
                ratios.append(REF_COST[t] / cost)
            else:
                ratios.append(0.0)
        score = math.prod(ratios) ** (1 / 3) if all(ratios) else 0.0
        print("\n--- ratios ---")
        for t, r in zip(tasks, ratios):
            cost = results[t].get("score")
            shown = f"{cost:>18.4f}" if isinstance(cost, (int, float)) else f"{'n/a':>18s}"
            print(f"  {t:9s} ref {REF_COST[t]:>18.4f} / ours {shown} = {r:.6f}")
        print(f"  GEOMEAN SCORE = {score:.5f}  ({'PASS' if ok else 'FAIL'})")

    report = {
        "submission": str(sub),
        "salt": args.salt,
        "quick": args.quick,
        "tasks": results,
        "all_pass": ok,
        "score": score,
    }
    if args.report:
        Path(args.report).parent.mkdir(parents=True, exist_ok=True)
        Path(args.report).write_text(json.dumps(report, indent=2) + "\n")
        print(f"report -> {args.report}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
