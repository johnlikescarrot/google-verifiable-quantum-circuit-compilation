#!/usr/bin/env python3
"""Sweep the DQI extractor cutoff J_MIN to minimize R(eps+)·Q²·T while passing multiple salts.

Higher J_MIN lowers static Toffoli count but can raise failure variance. Build each cutoff via the
team layer, verify at several salts with FULL shots, record cost + PASS, pick the best robust cutoff.
"""
import argparse
import hashlib
import json
import math
import pathlib
import subprocess
import sys
import traceback

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import score_local as sl

SALTS = [
    "local-eval-salt-0123456789abcdef0123456789abcdef",
    "alt-salt-1-abcdefghijklmnopqrstuvwxyz0123456789",
    "private-probe-salt-9f8e7d6c5b4a3210fedcba9876543210",
]


def score_dqi(comp_data, kmb_path, km, salt):
    from dqi import verify_submission_dqi as dq
    spec = dq.ProblemSpecDQI.benchmark_instance(num_shots=dq.DEFAULT_NUM_SHOTS)
    c = km.Circuit.from_file(str(kmb_path), format="kmb")
    r = dq.verify(c, spec, salt=salt)
    return float(r["score"]), r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--comp-data", required=True)
    ap.add_argument("--gen", required=True, help="generators/dqi dir")
    ap.add_argument("--work", default="/tmp/vqcc")
    ap.add_argument("--cutoffs", default="17,18,19,20,22,24")
    ap.add_argument("--out", default="reports/dqi_sweep.json")
    args = ap.parse_args()
    comp_data = pathlib.Path(args.comp_data)
    km = sl.setup_paths(comp_data)
    engine = comp_data / "kickmix"
    ver = comp_data / "verifiers"
    gen = pathlib.Path(args.gen)
    work = pathlib.Path(args.work)
    results = {}
    for j in [int(x) for x in args.cutoffs.split(",")]:
        outdir = work / f"dqi_sweep/j{j}"
        outdir.mkdir(parents=True, exist_ok=True)
        kmb = outdir / "dqi.kmb"
        print(f"=== J_MIN={j} ===", flush=True)
        if not kmb.exists():
            r = subprocess.run(["bash", str(gen / "team_build.sh"), str(j), str(engine), str(ver), str(outdir)],
                               capture_output=True, text=True, env={**__import__("os").environ, "PY": "python3", "WORK": str(work / "dqi_sweep_work")})
            print(r.stdout[-1500:], flush=True)
            if r.returncode != 0:
                print(r.stderr[-1500:], flush=True)
                results[j] = {"build_error": r.stderr[-500:]}
                continue
        entry = {"sha256": hashlib.sha256(kmb.read_bytes()).hexdigest(), "salts": {}}
        ok = True
        for salt in SALTS:
            try:
                cost, r = score_dqi(comp_data, kmb, km, salt)
                entry["salts"][salt[:16]] = {"cost": cost, "Q": r.get("num_qubits"), "T": r.get("toffoli_count")}
                print(f"  salt {salt[:12]} cost={cost:.6g}", flush=True)
            except Exception as e:
                entry["salts"][salt[:16]] = {"error": str(e)}
                ok = False
                print(f"  salt {salt[:12]} FAIL {e}", flush=True)
        entry["all_pass"] = ok
        if ok:
            entry["max_cost"] = max(v["cost"] for v in entry["salts"].values() if "cost" in v)
        results[j] = entry
        pathlib.Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        pathlib.Path(args.out).write_text(json.dumps(results, indent=2))
    passing = {j: e for j, e in results.items() if e.get("all_pass")}
    best = min(passing, key=lambda j: passing[j]["max_cost"]) if passing else None
    summary = {"best_cutoff": best, "results": results}
    pathlib.Path(args.out).write_text(json.dumps(summary, indent=2))
    print(f"BEST CUTOFF = {best}", flush=True)
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    main()
