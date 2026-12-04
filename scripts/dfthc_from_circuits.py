#!/usr/bin/env python3
"""dfthcsos analysis driven by the ANGLE circuits (the contract the verifier actually uses).

recovers the angle words from the circuits exactly as the official verifier does, reports the
Toffoli count, the register layout (J word registers x brot bits) and the DF-THC metrics, and
optionally re-evaluates the metrics with the words coarsened by `n` low bits, which is what
lowering brot does.  That answers: how much accuracy headroom is left before the 20 mHa gate.

Usage: python scripts/dfthc_from_circuits.py DFTHCSOS_DIR [--drop 0 1 2]
"""
from __future__ import annotations

import argparse
import os
import pathlib
import sys

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
sys.path[:0] = ["work/comp/verifiers"]
try:
    import kickmix  # noqa: F401
except ImportError:
    sys.path.append("work/comp/kickmix")

import numpy as np  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("dfdir")
    ap.add_argument("--drop", type=int, nargs="+", default=[0])
    ap.add_argument("--shots", type=int, default=None)
    ap.add_argument("--salt", default="")
    args = ap.parse_args()

    from dfthcsos import verify as V
    from dfthcsos.scoreinfra.circuits import load_circuits, recover_words_from_circuits

    d = pathlib.Path(args.dfdir)
    circuits = load_circuits(d)
    print(f"{len(circuits)} ANGLE circuits; qubits per circuit: {[c.num_qubits for c in circuits][:16]}")
    npz = dict(np.load(d / "submission.npz", allow_pickle=False))
    tree = npz.pop("tree_edges")
    inputs = V.load_inputs(npz)
    R, B, C = inputs.w.shape
    print(f"N={inputs.num_orbitals} R={R} B={B} C={C} num_vectors={inputs.num_vectors}")

    shots = args.shots if args.shots is not None else V.SHOTS_PER_ADDRESS
    words, layout, toffoli = recover_words_from_circuits(
        circuits,
        num_vectors=inputs.num_vectors,
        num_angles=inputs.num_orbitals - 1,
        shots_per_address=shots,
        seed=12345,
    )
    brot = layout.brot
    print(f"recovered: brot={brot} batch_size={layout.batch_size} J={len(layout.words)} "
          f"toffoli(mean/shot, both passes)={toffoli}")
    print(f"words: shape={words.shape} range=[{words.min()}, {words.max()}]  grid={2**(brot-1)}")

    for drop in args.drop:
        if drop:
            w2 = np.round(words / 2**drop).astype(np.int64)
            b2 = brot - drop
            w2 = np.clip(w2, 0, 2**b2 - 1)
        else:
            w2, b2 = words, brot
        metrics = V.evaluate_words(inputs, w2, tree, b2)
        res = V.resource_costs(inputs, circuits, b2, toffoli)
        score = V.score_from_metrics(metrics, res)
        print(
            f"\ndrop={drop} brot={b2}: error_1={1e3*metrics['error_1']:.4f} mHa  "
            f"error_2={1e3*metrics['error_2']:.4f} mHa  Lambda={metrics['Lambda']:.6f}  "
            f"E_gap={metrics['E_gap']:.6f}  lam_eff={metrics['lambda_eff']:.6f}"
        )
        print(
            f"    toffoli_total={res['toffoli']:.1f} qubits={res['qubits']} "
            f"(angles Q={res['angles_qubits']}, heur Q={res['heuristic_qubits']}) "
            f"score={score:.4f}  gains={V.BASELINE_DFTHCSOS/score if score and np.isfinite(score) else float('nan'):.4f}"
            if hasattr(V, "BASELINE_DFTHCSOS") else
            f"    toffoli_total={res['toffoli']:.1f} qubits={res['qubits']} score={score:.4f}"
        )
        reasons = V.rejection_reason(metrics, res)
        print(f"    rejection: {reasons}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
