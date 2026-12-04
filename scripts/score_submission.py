#!/usr/bin/env python3
"""Local replica of the Kaggle 161954 metric (google-quantum-ai-metric, v10).

Reproduces `generate_standard_submission` + `score` from
https://www.kaggle.com/code/metric/google-quantum-ai-metric using the *official*
verifiers and kickmix from the competition data (see scripts/fetch_competition_data.sh).

Because the reference submission scores exactly 1.0 under every salt, the score of a
candidate is  geometric mean over the three benchmarks of  baseline_cost / candidate_cost.
We compute the reference (baseline) costs once under a given salt and cache them in
`work/ref_costs.json`, so a candidate only needs its own three verifier runs.

Usage:
    python scripts/score_submission.py SUBMISSION_DIR_OR_ZIP [--salt S] [--tasks ...]

A submission dir/zip must hold invsqrt.km{b,x}, dqi.km{b,x} and dfthcsos/.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import pathlib
import sys
import tempfile
import time
import zipfile

REPO = pathlib.Path(__file__).resolve().parent.parent
COMP = REPO / "work" / "comp"
CACHE = REPO / "work" / "ref_costs.json"

TASKS = ("invsqrt", "dqi", "dfthcsos")
# The host's reference submission, the metric's baseline (it scores 1.0).
REF_SUBMISSION = COMP / "sample_submission"


def setup_paths() -> None:
    """Mirror the metric: kickmix/ and verifiers/ from the competition data go on sys.path."""
    # The competition's kickmix.so is built for the Kaggle image (GLIBCXX 3.4.32).  Prefer an
    # installed wheel of the same library; fall back to the shipped .so when it can be imported.
    for sub in ("verifiers",):
        p = str(COMP / sub)
        if p not in sys.path:
            sys.path.append(p)
    try:
        import kickmix  # noqa: F401
    except ImportError:
        sys.path.append(str(COMP / "kickmix"))


def load_verifiers():
    setup_paths()
    import kickmix as km

    from dfthcsos import verify as dfthcsos_verify
    from dfthcsos.scoreinfra.reference import FACTORIZATION_KEYS, ORBITALS
    from dqi import verify_submission_dqi
    from invsqrt import verify_submission_invsqrt

    return km, dfthcsos_verify, FACTORIZATION_KEYS, ORBITALS, verify_submission_dqi, verify_submission_invsqrt


MAX_QUBIT_OR_BIT_ID = 2**30 // 1536
ALLOWED_INSTRUCTIONS = {
    "X", "CX", "CCX", "Z", "CZ", "CCZ", "Z_POW", "NEG", "SWAP", "CSWAP", "R", "HMR",
    "BIT_INVERT", "BIT_STORE0", "BIT_STORE1", "PUSH_CONDITION", "POP_CONDITION",
    "INFO_TAG", "DEBUG_PRINT",
}


def read_circuit(km, path: pathlib.Path, max_registers: int):
    """The metric's read_circuit(): same validation, same limits."""
    circuit = km.Circuit.from_file(path, format=path.suffix.removeprefix("."))
    unsupported = set(circuit.operation_statistics()) - ALLOWED_INSTRUCTIONS
    if unsupported:
        raise ValueError(f"unsupported instructions {sorted(unsupported)}")
    largest_id = max(circuit.num_qubits, circuit.num_bits) - 1
    if largest_id >= MAX_QUBIT_OR_BIT_ID:
        raise ValueError(f"qubit or bit id {largest_id} above limit")
    if circuit.num_registers > max_registers:
        raise ValueError(f"{circuit.num_registers} registers above {max_registers}")
    if not all(isinstance(name, str) for name in circuit.register_data):
        raise ValueError("every register needs a name")
    return circuit


def read_npz(path: pathlib.Path, spec: dict) -> dict:
    """The metric's read_npz(): header validation before loading."""
    import numpy as np
    import tokenize
    import zlib

    dimensions: dict[str, int] = {}
    total = 0
    with zipfile.ZipFile(path) as archive:
        members = {n.removesuffix(".npy"): n for n in archive.namelist()}
        missing = [k for k in spec if k not in members]
        if missing:
            raise ValueError(f"{path.name} has no {missing}")
        for key, (kinds, expected_shape) in spec.items():
            with archive.open(members[key]) as member:
                if np.lib.format.read_magic(member) != (1, 0):
                    raise ValueError(f"{key} is not .npy format 1.0")
                shape, _, dtype = np.lib.format.read_array_header_1_0(member)
            if dtype.kind not in kinds or dtype.names is not None or dtype.subdtype is not None or dtype.byteorder == ">":
                raise ValueError(f"{key} has dtype {dtype}")
            matches = len(shape) == len(expected_shape) and all(
                size > 0 and size == (dimensions.setdefault(e, size) if isinstance(e, str) else e)
                for size, e in zip(shape, expected_shape, strict=True)
            )
            if not matches:
                raise ValueError(f"{key} has shape {shape}, not {expected_shape}")
            total += math.prod(shape) * dtype.itemsize
    if total > 2**26:
        raise ValueError("npz arrays too large")
    with np.load(path, allow_pickle=False) as npz:
        return {k: np.array(npz[k]) for k in spec}


def find_one(root: pathlib.Path, name: str, description: str, is_dir: bool = False) -> pathlib.Path:
    paths = [
        p for p in root.rglob(name)
        if p.is_dir() == is_dir and "__MACOSX" not in p.relative_to(root).parts
    ]
    if len(paths) != 1:
        raise ValueError(f"expected exactly one {description}, found {len(paths)}")
    return paths[0]


def run_task(task: str, sub_dir: pathlib.Path, salt: str) -> dict:
    """The metric's per-benchmark verification call, verbatim arguments."""
    (km, dfthcsos_verify, FACTORIZATION_KEYS, ORBITALS,
     verify_submission_dqi, verify_submission_invsqrt) = _V

    if task == "invsqrt":
        c = read_circuit(km, find_one(sub_dir, "invsqrt.km[xb]", "invsqrt file"), 1)
        return verify_submission_invsqrt.verify(
            c, verify_submission_invsqrt.ProblemSpecInvSqrt.for_n_p(10), salt=salt
        )

    if task == "dqi":
        batches = max(1, verify_submission_dqi.DEFAULT_NUM_SHOTS // verify_submission_dqi.DEFAULT_BATCH_SIZE)
        spec = verify_submission_dqi.ProblemSpecDQI.benchmark_instance(
            num_shots=batches * verify_submission_dqi.DEFAULT_BATCH_SIZE
        )
        c = read_circuit(km, find_one(sub_dir, "dqi.km[xb]", "dqi file"), spec.n + spec.m)
        return verify_submission_dqi.verify(c, spec, salt=salt)

    # dfthcsos
    dfdir = find_one(sub_dir, "dfthcsos", "dfthcsos directory", is_dir=True)
    files = list(dfdir.glob("angle_k_*.km[xb]"))
    by_stem = {p.stem: p for p in files}
    stems = [f"angle_k_{k}" for k in range(len(files))]
    if not stems or sorted(by_stem) != sorted(stems):
        raise ValueError("dfthcsos/ must hold angle_k_0 ... angle_k_<n-1>, each once")
    circuits = [read_circuit(km, by_stem[s], dfthcsos_verify.QUBIT_CAP) for s in stems]
    spec_npz = {
        "U": ("f", ("R", "B", ORBITALS)),
        "W": ("f", ("R", "B", "C")),
        "H2_I": ("f", ("R", "C")),
        "H1_I": ("f", ()),
        "Hsym_lower": ("f", (ORBITALS * (ORBITALS + 1) // 2,)),
        "tree_edges": ("iu", (ORBITALS - 1, 2)),
    }
    if set(spec_npz) != {*FACTORIZATION_KEYS, "tree_edges"}:
        raise ValueError("npz spec mismatch")
    npz = read_npz(find_one(dfdir, "submission.npz", "submission.npz"), spec_npz)
    tree = npz.pop("tree_edges")
    return dfthcsos_verify.verify(
        circuits, npz, tree, salt=salt,
        shots_per_address=max(1, dfthcsos_verify.SHOTS_PER_ADDRESS),
    )


_V = None


def ref_costs(salt: str, tasks=TASKS, use_cache: bool = True) -> dict:
    """Baseline (reference-submission) costs under `salt`; the metric divides by these."""
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    out = {}
    dirty = False
    for task in tasks:
        key = f"{task}|{salt}"
        if use_cache and key in cache:
            out[task] = cache[key]
            continue
        t0 = time.time()
        r = run_task(task, REF_SUBMISSION, salt)
        out[task] = r["score"]
        cache[key] = out[task]
        dirty = True
        print(f"  baseline {task}: {r['score']:.6f}  ({time.time() - t0:.1f}s)", flush=True)
    if dirty:
        CACHE.write_text(json.dumps(cache, indent=2, sort_keys=True) + "\n")
    return out


def main() -> int:
    global _V
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("submission", help="submission directory or .zip")
    ap.add_argument("--salt", default="", help="leaderboard split salt ('' = public/reproducible)")
    ap.add_argument("--tasks", nargs="+", default=list(TASKS))
    ap.add_argument("--no-baseline", action="store_true", help="print raw costs only")
    ap.add_argument("--json-out", default=None)
    args = ap.parse_args()

    _V = load_verifiers()

    sub = pathlib.Path(args.submission)
    tmp = None
    if sub.is_file() and sub.suffix == ".zip":
        tmp = tempfile.mkdtemp()
        with zipfile.ZipFile(sub) as z:
            z.extractall(tmp)
        sub = pathlib.Path(tmp)

    result = {"submission": str(args.submission), "salt": args.salt, "tasks": {}}
    ref = {} if args.no_baseline else ref_costs(args.salt, args.tasks)

    ratios = []
    for task in args.tasks:
        t0 = time.time()
        try:
            r = run_task(task, sub, args.salt)
            ok = True
        except Exception as exc:  # noqa: BLE001 - a failure is a legitimate result here
            r = {"status": f"FAIL {type(exc).__name__}: {exc}", "score": math.inf}
            ok = False
        dt = time.time() - t0
        entry = {"ok": ok, "seconds": round(dt, 1), **{k: v for k, v in r.items() if k != "shot_operation_counts"}}
        if ok and not args.no_baseline:
            entry["improvement"] = ref[task] / r["score"]
            ratios.append(entry["improvement"])
        result["tasks"][task] = entry
        status = "PASS" if ok else "FAIL"
        extra = f" improvement={entry.get('improvement', float('nan')):.3f}" if ok and not args.no_baseline else ""
        print(f"{task:9s} {status} cost={r.get('score')!r} ({dt:.1f}s){extra}", flush=True)

    if ratios:
        gm = math.prod(ratios) ** (1 / len(ratios))
        result["geometric_mean"] = gm
        print(f"\n=== SCORE (geometric mean of improvements) = {gm:.5f} ===")
        diag = [(t, result["tasks"][t]["improvement"]) for t in args.tasks if result["tasks"][t].get("ok")]
        if len(diag) == 3:
            print("per-task geometric share (score if the other two were fixed at this level):")
            for t, v in diag:
                print(f"  {t:9s} gain={v:9.3f}  -> GM contribution {v ** (1/3):7.3f}")

    if args.json_out:
        pathlib.Path(args.json_out).write_text(json.dumps(result, indent=2, default=str) + "\n")
    return 0 if all(result["tasks"][t]["ok"] for t in args.tasks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
