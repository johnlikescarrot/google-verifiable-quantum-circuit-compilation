#!/usr/bin/env python
# Copyright 2026 James Barlow
# SPDX-License-Identifier: Apache-2.0
# AI-assisted (Claude, Anthropic), under the repository owner's direction.
"""Driver for the preregistered gates of experiments/2026-10-27-angle-k-formal-check.md.

Usage: angle_formal_gates.py STAGE OUTDIR   with STAGE in toys | parity | structural | sat | reachable
Runs `angle_formal_check.py` once per family (<= 3 parallel processes, each single threaded) and writes one JSON per
run under OUTDIR/<stage>/. Refuses to overwrite existing files. Family list: ROOT/outputs/angle-strict-check-2026-10-27.
"""
import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path("/Volumes/SSD/Kaggle/competitions/google-verifiable-quantum-circuit-compilation")
PY = sys.executable
CHK = str(ROOT / "scripts/angle_formal_check.py")
VER = str(ROOT / "data/official_full/verifiers")
V3 = ROOT / "outputs/kickmix-popfast-2026-10-27/v3sub/dfthcsos"
PAR = 3


def families():
    rows = []
    for line in (ROOT / "outputs/angle-strict-check-2026-10-27/unique.tsv").read_text().splitlines():
        h, d, name = line.split("\t")
        r = json.loads((ROOT / f"outputs/angle-strict-check-2026-10-27/{name}.json").read_text())
        rows.append({"hash": h, "dir": str(ROOT / "outputs" / d[2:]), "nv": r["num_vectors"], "na": r["num_angles"]})
    rows.append({"hash": "v3sub", "dir": str(V3), "nv": 1366, "na": 75})
    return rows


def run(args, out):
    if out.exists():
        raise SystemExit(f"refusing to overwrite {out}")
    t = time.time()
    p = subprocess.run([PY, CHK, *args, "--out", str(out)], capture_output=True, text=True)
    if p.returncode:
        print("FAILED", args, p.stderr[-800:])
        return None
    return json.loads(out.read_text()) | {"_wall": round(time.time() - t, 1)}


def main():
    stage, outdir = sys.argv[1], Path(sys.argv[2])
    (outdir / stage).mkdir(parents=True, exist_ok=True)
    fams = families()
    jobs = []
    for f in fams:
        n = f["hash"]
        d = ["--num-vectors", str(f["nv"]), "--num-angles", str(f["na"])]
        if stage == "parity":
            jobs.append((n, ["--encoder-parity", f["dir"], *d, "--triples", "12000", "--seed", "1"]))
        elif stage == "structural":
            jobs.append((n, ["--structural", f["dir"]]))
        elif stage == "sat":
            jobs.append((n, ["--sat", f["dir"], "--verifiers", VER, *d, "--timeout", "60", "--contract", "strict"]))
        elif stage == "reachable":
            jobs.append((n, ["--sat", f["dir"], "--verifiers", VER, *d, "--timeout", "60", "--contract", "reachable"]))
    if stage == "parity":
        f = fams[-1]
        jobs.append(("control-wrong-rng-" + f["hash"], ["--encoder-parity", f["dir"], "--num-vectors", str(f["nv"]),
                                                       "--num-angles", "75", "--triples", "2000", "--control"]))
    if len(sys.argv) > 3:
        keep = set(sys.argv[3].split(","))
        jobs = [j for j in jobs if j[0] in keep]

    def one(j):
        n, a = j
        r = run(a, outdir / stage / f"{n}.json")
        if r:
            print(n, "|", r.get("verdict"), "|", r.get("counts", ""), "|", r.get("triples", ""),
                  r.get("mismatch_triples", ""), "|", r["_wall"], "s", flush=True)
        return n, r

    with ThreadPoolExecutor(PAR) as ex:
        list(ex.map(one, jobs))


if __name__ == "__main__":
    main()
