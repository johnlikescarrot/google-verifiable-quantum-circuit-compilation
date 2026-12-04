#!/usr/bin/env python3
"""dfthcsos: evaluate a submitted factorization's metrics for a range of `brot`.

The dfthcsos cost is  lam_eff * T_total * Q_total  where
  lam_eff     = sqrt(E_gap * (2*Lambda - E_gap))          <- factorization + brot
  T_total     = angles_toffoli + outer + inner + givens   <- brot drives `givens`
  Q_total     = persistent + max(temporary)               <- brot drives `persistent` (J*brot)

The accuracy gate is error_1 <= 20 mHa and error_2 <= 20 mHa; both shrink with brot.  So
brot is a direct trade: fewer bits -> fewer Toffolis *and* fewer qubits, but a larger
rounding error.  This script reads a submission.npz and, for each brot, recomputes the
MAXIMUM-ROUNDING error (all angle words rounded to the nearest grid point) rather than the
sampled one, giving a conservative bound on where the accuracy gate breaks.

Usage:  python scripts/dfthc_probe.py DFTHCSOS_DIR_OR_NPZ [--brot 8 9 10 11 12 13]
"""
from __future__ import annotations

import argparse
import pathlib
import sys

import numpy as np

sys.path[:0] = ["work/comp/verifiers"]

from dfthcsos.scoreinfra.reference import FACTORIZATION_KEYS, ORBITALS  # noqa: E402


def load(npz_path: pathlib.Path) -> dict:
    with np.load(npz_path, allow_pickle=False) as z:
        return {k: np.array(z[k]) for k in z.files}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--brot", type=int, nargs="+", default=list(range(8, 16)))
    args = ap.parse_args()

    p = pathlib.Path(args.path)
    if p.is_dir():
        p = p / "submission.npz"

    import os
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

    from dfthcsos import verify as V

    params = load(p)
    print(f"arrays: { {k: (v.shape, v.dtype) for k, v in params.items()} }")
    tree_edges = params.pop("tree_edges")
    inputs = V.load_inputs(params)
    R, B, C = inputs.w.shape
    print(f"orbital basis N = {inputs.num_orbitals}, rank R = {R}, bases B = {B}, copies C = {C}")
    print(f"num_vectors = N + R*B = {inputs.num_vectors}")

    U = params["U"]
    print(f"U stats: min|.|={np.abs(U).min():.3e} max|.|={np.abs(U).max():.3e}")

    print("\n brot |    error_1 (mHa)  |    error_2 (mHa)  |     Lambda |      E_gap |   lam_eff  |  gate |  cache")
    print("------+-------------------+-------------------+------------+------------+------------+-------+--------")

    # The exact words: decode U's Givens angles onto the grid at high precision.
    # dfthc_math exposes the decode; fall back to a direct arccos-based reconstruction.
    from dfthcsos.scoreinfra import dfthc_math as M

    stored = params["angle_words"].astype(np.int64) if "angle_words" in params else None
    if stored is not None:
        print(f"stored angle_words: shape {stored.shape}, range [{stored.min()}, {stored.max()}]")

    for brot in args.brot:
        if stored is not None:
            # The npz already carries the exact words; just add or drop low bits. Rounding the
            # words (not U) is exactly what the verifier's quantisation does.
            drop = max(0, 13 - brot)
            words = (stored + (1 << (drop - 1) if drop else 0)) >> drop if drop else stored
        else:
            scale = float(2 ** (brot - 1))
            words = np.rint(np.arccos(np.clip(U.astype(np.float64), -1.0, 1.0)) / np.pi * scale).astype(np.int64)
        words = np.clip(words, 0, int(2 ** (brot - 1) * 2))
        try:
            metrics = V.evaluate_words(inputs, words, tree_edges, brot)
        except Exception as exc:  # noqa: BLE001
            print(f"{brot:5d} | ERROR {type(exc).__name__}: {exc}")
            continue
        heur = V.heuristic_costs(inputs.num_orbitals, R, B, C, brot)
        e1 = metrics["error_1"] * 1e3
        e2 = metrics["error_2"] * 1e3
        ok = e1 <= 20.0 and e2 <= 20.0
        print(
            f"{brot:5d} | {e1:17.6f} | {e2:17.6f} | {metrics['Lambda']:10.5f} | "
            f"{metrics['E_gap']:10.6f} | {metrics['lambda_eff']:10.6f} | "
            f"{heur['givens_rotations_toffoli']:5d} | {heur['qubits']:4d}  {'OK' if ok else 'FAIL'}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
