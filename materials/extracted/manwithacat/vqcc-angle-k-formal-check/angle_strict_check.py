#!/usr/bin/env python
# Copyright 2026 James Barlow
# SPDX-License-Identifier: Apache-2.0
#
# AI-assisted: this file was written with Claude (Anthropic) under the
# direction of the repository owner, who is responsible for it.
"""Strict-contract checker for DF-THC-SOS ``ANGLE_k`` circuit families.

The official docstring in ``dfthcsos/scoreinfra/circuits.py`` states that
circuit ``k`` is the XOR oracle ``|a>|z> -> |a>|z XOR f_k(a)>`` with
``f_k(a) = batch_{k-1}(a) XOR batch_k(a)`` (``batch_{-1} = 0``). The official
verifier only simulates ``z = batch_{k-1}(a)`` (forward) and ``z = batch_k(a)``
(reverse). This tool also tests other ``z`` values, classically: every shot is
one classical trajectory in kickmix.

Steps: (1) call the official ``recover_words_from_circuits`` so invalid
families fail exactly as in the verifier; (2) for each circuit ``k`` and each
address ``a`` write deterministic pseudo-random ``z`` values into the word
registers, run the circuit and check per shot that the words equal
``z XOR f_k(a)``, the selection is unchanged, the workspace is back in |0>
and the phase is unflipped (the checks of the official ``_check_state``).

A result of "no violation found" only means none was found on the inputs
tested; it is not a proof of compliance. Standalone: needs kickmix, numpy and
the official ``dfthcsos`` package (``--verifiers`` = directory containing it).
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import json
import sys
import time
from math import ceil
from pathlib import Path

import numpy as np

CASE_KINDS = (
    "zero",             # z = 0
    "ones",             # z = all ones
    "prev_other",       # z = batch_{k-1}(a') for a random other address a'
    "cur_other",        # z = batch_k(a') for a random other address a'
    "prev_self",        # z = batch_{k-1}(a): the official forward input
    "cur_self",         # z = batch_k(a): the official reverse input
    "prev_other_xor",   # z = batch_{k-1}(a') ^ batch_k(a'') (mixed other-address batches)
)
KINDS = ("words", "selection", "workspace", "phase")


def _import_official(verifiers: Path):
    sys.path.insert(0, str(verifiers))
    from dfthcsos.scoreinfra import circuits as official  # noqa: E402
    return official


def infer_num_vectors(npz_path: Path) -> tuple[int, int]:
    """(num_vectors, num_angles) = (N + R*B, N - 1) from a submission.npz."""
    with np.load(npz_path, allow_pickle=False) as z:
        n = int(z["U"].shape[-1])
        r, b = (int(s) for s in z["W"].shape[:2])
    return n + r * b, n - 1


def _bits(values: np.ndarray, brot: int) -> np.ndarray:
    return ((values[None, :] >> np.arange(brot, dtype=np.int64)[:, None]) & 1).astype(bool)


def make_cases(rng, batches, k, num_vectors, shots, brot, batch_size):
    """Return (z array (shots*A, J) int64, kind index array). Shot r of address a is row r*A + a."""
    A = num_vectors
    zero = np.zeros((A, batch_size), dtype=np.int64)
    prev = batches[k - 1] if k > 0 else zero
    cur = batches[k]
    mask = (np.int64(1) << brot) - 1
    z = np.empty((shots, A, batch_size), dtype=np.int64)
    kind = np.empty((shots,), dtype=np.int64)
    rand_kind = len(CASE_KINDS)  # index for uniformly random words
    for r in range(shots):
        if r < len(CASE_KINDS):
            kind[r] = r
            if r == 0:
                z[r] = 0
            elif r == 1:
                z[r] = mask
            elif r == 2:
                z[r] = prev[rng.integers(0, A, size=A)]
            elif r == 3:
                z[r] = cur[rng.integers(0, A, size=A)]
            elif r == 4:
                z[r] = prev
            elif r == 5:
                z[r] = cur
            else:
                z[r] = prev[rng.integers(0, A, size=A)] ^ cur[rng.integers(0, A, size=A)]
        else:
            kind[r] = rand_kind
            z[r] = rng.integers(0, int(mask) + 1, size=(A, batch_size), dtype=np.int64)
    return z.reshape(shots * A, batch_size), np.repeat(kind, A)


def strict_check(circuits, layout, batches, num_vectors, *, shots_per_address, seed, km, max_examples=5):
    """Run the strict check; return a list of per-circuit result dicts."""
    brot, J = layout.brot, layout.batch_size
    A, S = num_vectors, shots_per_address
    sel_n = len(layout.selection)
    addresses = np.tile(np.arange(A, dtype=np.int64), S)
    sel_bits = ((addresses[None, :] >> np.arange(sel_n)[:, None]) & 1).astype(bool)
    place = np.int64(1) << np.arange(brot, dtype=np.int64)
    kind_names = list(CASE_KINDS) + ["random"]
    results = []
    for k, circuit in enumerate(circuits):
        t0 = time.time()
        rng = np.random.default_rng([seed, k])
        z, case_kind = make_cases(rng, batches, k, A, S, brot, J)
        f = batches[k] ^ (batches[k - 1] if k > 0 else 0)  # (A, J)
        expected = z ^ np.tile(f, (S, 1))
        sim = km.Simulator(batch_size=A * S, debug_print=False,
                           seed=int.from_bytes(np.random.SeedSequence([seed, k, 7]).generate_state(4, dtype=np.uint64), "little"),
                           counting_operations=True)
        sim.use_same_registers_as(circuits[0])
        sim.write_across_shots(layout.selection, sel_bits)
        for j, word in enumerate(layout.words):
            sim.write_across_shots(word, _bits(z[:, j], brot))
        sim.do(circuit)
        got = np.stack([place @ sim.read_across_shots(w).astype(np.int64) for w in layout.words], axis=1)
        bad = {
            "words": np.any(got != expected, axis=1),
            "selection": np.any(sim.read_across_shots(layout.selection) != sel_bits, axis=0),
            "phase": np.asarray(sim.read_phase_flipped_across_shots()).astype(bool),
        }
        public = layout.public_qubits
        work = [km.q(i) for i in range(circuit.num_qubits) if i not in public]
        bad["workspace"] = (np.any(sim.read_across_shots(km.array(work)), axis=0) if work
                            else np.zeros(A * S, dtype=bool))
        any_bad = np.zeros(A * S, dtype=bool)
        for v in bad.values():
            any_bad |= v
        by_case = {}
        for ci, name in enumerate(kind_names):
            m = case_kind == ci
            if m.any():
                by_case[name] = {"shots": int(m.sum()), "failing_shots": int((any_bad & m).sum())}
        examples = []
        for idx in np.flatnonzero(any_bad)[:max_examples]:
            examples.append({
                "address": int(addresses[idx]), "k": k, "case": kind_names[int(case_kind[idx])],
                "kinds": [n for n in KINDS if bad[n][idx]],
                "z": [int(x) for x in z[idx]], "expected": [int(x) for x in expected[idx]],
                "got": [int(x) for x in got[idx]],
            })
        results.append({
            "k": k, "shots": int(A * S), "failing_shots": int(any_bad.sum()),
            "failures_by_kind": {n: int(bad[n].sum()) for n in KINDS},
            "failures_by_case": by_case, "examples": examples,
            "num_qubits": int(circuit.num_qubits), "seconds": round(time.time() - t0, 2),
        })
    return results


def check_family(family_dir, verifiers, *, num_vectors=None, num_angles=None, npz=None,
                 shots_per_address=64, seed=0, official_seed=0, max_examples=5):
    t_start = time.time()
    official = _import_official(Path(verifiers))
    import kickmix as km
    family_dir = Path(family_dir)
    out = {"family_dir": str(family_dir), "shots_per_address": shots_per_address, "seed": seed}
    if num_vectors is None:
        npz = Path(npz) if npz else next((p for p in (family_dir / "submission.npz",
                                                       family_dir.parent / "submission.npz") if p.is_file()), None)
        if npz is None:
            raise SystemExit("cannot infer num_vectors: pass --npz or --num-vectors/--num-angles")
        num_vectors, num_angles = infer_num_vectors(npz)
        out["npz"] = str(npz)
    out.update(num_vectors=num_vectors, num_angles=num_angles)
    circuits = official.load_circuits(family_dir)
    try:
        words, layout, _tof = official.recover_words_from_circuits(
            circuits, num_vectors=num_vectors, num_angles=num_angles, seed=official_seed)
    except official.InvalidCircuits as exc:
        out.update(official_check="FAIL", official_error=str(exc), strict_check="not run",
                   wall_seconds=round(time.time() - t_start, 2))
        return out
    out["official_check"] = "pass (forward/reverse reachable inputs only)"
    J = layout.batch_size
    K = len(circuits)
    padded = np.zeros((num_vectors, K * J), dtype=np.int64)
    padded[:, :num_angles] = words
    batches = padded.reshape(num_vectors, K, J).transpose(1, 0, 2)
    out.update(K=K, J=J, brot=layout.brot, selection_bits=len(layout.selection))
    per = strict_check(circuits, layout, batches, num_vectors, shots_per_address=shots_per_address,
                       seed=seed, km=km, max_examples=max_examples)
    total = sum(r["shots"] for r in per)
    fails = sum(r["failing_shots"] for r in per)
    kinds = {n: sum(r["failures_by_kind"][n] for r in per) for n in KINDS}
    out["circuits"] = per
    out["family"] = {
        "shots_tested": total, "failing_shots": fails, "failures_by_kind": kinds,
        "circuits_with_failures": [r["k"] for r in per if r["failing_shots"]],
        "first_failures": [e for r in per for e in r["examples"]][:max_examples],
        "verdict": ("STRICT VIOLATION FOUND" if fails else
                    f"no violation found on {total} pseudo-random inputs (not a proof of compliance)"),
    }
    out["wall_seconds"] = round(time.time() - t_start, 2)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("family_dir", help="directory with angle_k_*.kmx / angle_k_*.kmb")
    ap.add_argument("--verifiers", required=True, help="directory that contains the official dfthcsos package")
    ap.add_argument("--npz", help="submission.npz (to infer N + R*B and N - 1); default: family_dir/submission.npz")
    ap.add_argument("--num-vectors", type=int, help="N + R*B (instead of --npz)")
    ap.add_argument("--num-angles", type=int, help="N - 1 (with --num-vectors)")
    ap.add_argument("--shots-per-address", type=int, default=64)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--max-examples", type=int, default=5)
    ap.add_argument("--out", help="write JSON here (default: stdout)")
    a = ap.parse_args(argv)
    if (a.num_vectors is None) != (a.num_angles is None):
        ap.error("--num-vectors and --num-angles go together")
    res = check_family(a.family_dir, a.verifiers, num_vectors=a.num_vectors, num_angles=a.num_angles,
                       npz=a.npz, shots_per_address=a.shots_per_address, seed=a.seed,
                       max_examples=a.max_examples)
    text = json.dumps(res, indent=1)
    if a.out:
        Path(a.out).write_text(text + "\n")
        fam = res.get("family", {})
        print(res["family_dir"], "|", res.get("official_check"), "|", fam.get("verdict", res.get("official_error")),
              "|", res["wall_seconds"], "s")
    else:
        print(text)
    return 1 if res.get("official_check") == "FAIL" or res.get("family", {}).get("failing_shots") else 0


if __name__ == "__main__":
    sys.exit(main())
