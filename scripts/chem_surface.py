#!/usr/bin/env python3
"""Explore the dfthcsos cost surface with the *verifier's own* cost model.

cost = lambda_eff * T_total * Q_total  where
  * T_total / Q_total come from `SpinFreeData_V1` (heuristic_costs) plus the
    ANGLES circuits (they are what we can actually build), and
  * lambda_eff depends on the *numerical* factorization quality (error_2 <= 20
    mHa, Lambda > 49, E_gap > 3.914898) which the model knows nothing about.

So this tool answers "if a factorization of shape (R,B,C) at precision brot
passes the accuracy gates, what would the score-visible T/Q be?" and prints the
marginal value of each knob.  It reproduces the published anchor values as a
regression test (32.85306 set: R9 B127 C46 brot7 -> T 13,430, Q 405).

Usage:
    python scripts/chem_surface.py --anchor
    python scripts/chem_surface.py --sweep R,B,C,brot --range ...
"""
from __future__ import annotations

import argparse
import itertools
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "data" / "comp" / "verifiers"))


def load_model():
    from dfthcsos.scoreinfra.costs_prepare import SpinFreeData_V1
    return SpinFreeData_V1


def anchor_table() -> list[tuple[str, int, int, int, int, float, int, int, int]]:
    """Published anchors: (name, R, B, C, brot, lambda_eff, T_angles, Q, T_total)."""
    return [
        # name, R, B, C, brot, lambda_eff, angles_T, qubits, toffoli_total
        ("32.85306 (ours)", 9, 127, 46, 7, 46.92181576267944, 13430, 405, 13430),
        ("sample (baseline)", 65, 60, 60, 12, 49.30, 93237, 730, 93237),
    ]


def costs_for(R: int, B: int, C: int, brot: int, N: int = 76, chi: int = 10) -> dict:
    SpinFreeData_V1 = load_model()
    m = SpinFreeData_V1(R=R, B=B, C=C, N=N, chi=chi, beta=brot)
    outer = m.outer_state_prep()
    inner = m.inner_state_prep()
    givens = m.givens_rotations()
    q_outer = m.outer_state_prep_qubit_cost()
    q_inner = m.inner_state_prep_qubit_cost()
    return {
        "outer_T": outer,
        "inner_T": inner,
        "givens_T": givens,
        "heuristic_T": outer + inner + givens,
        "persistent_Q": q_outer["persistent"] + q_inner["persistent"],
        "temp_Q": q_outer["temporary"] + q_inner["temporary"],
        "Q": q_outer["persistent"] + q_inner["persistent"] + q_outer["temporary"] + q_inner["temporary"],
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--anchor", action="store_true")
    ap.add_argument("--N", type=int, default=76)
    ap.add_argument("--chi", type=int, default=10)
    args = ap.parse_args()

    print(f"{'name':22s} {'R':>4s} {'B':>4s} {'C':>3s} {'brot':>4s} {'T_heur':>8s} {'Q':>5s}")
    for name, R, B, C, brot, lam, ang_T, Q, T in anchor_table():
        c = costs_for(R, B, C, brot, args.N, args.chi)
        print(f"{name:22s} {R:4d} {B:4d} {C:3d} {brot:4d} {c['heuristic_T']:8d} {c['Q']:5d}"
              f"   (published: T={T} Q={Q} angles_T={ang_T}, lambda={lam:.4f})")

    if not args.anchor:
        print("\n--- sweep: R x B x C at brot 7 (T_heuristic, Q) ---")
        best = []
        for R, B, C in itertools.product((6, 7, 8, 9, 10, 11, 12), (100, 110, 120, 127, 128, 143), (40, 44, 46, 48, 58, 60)):
            if R * C * B < 1:
                continue
            try:
                c = costs_for(R, B, C, 7, args.N, args.chi)
            except Exception as ex:
                continue
            best.append((c["heuristic_T"] * c["Q"], R, B, C, c["heuristic_T"], c["Q"]))
        best.sort()
        print(f"{'R':>4s} {'B':>4s} {'C':>3s} {'T_heur':>8s} {'Q':>5s} {'T*Q':>12s}")
        for cost, R, B, C, T, Q in best[:15]:
            print(f"{R:4d} {B:4d} {C:3d} {T:8d} {Q:5d} {cost:12d}")
        print("\n--- brot sensitivity at R9 B127 C46 ---")
        for brot in (5, 6, 7, 8):
            c = costs_for(9, 127, 46, brot, args.N, args.chi)
            print(f"  brot {brot}: T {c['heuristic_T']:6d} Q {c['Q']:4d} T*Q {c['heuristic_T']*c['Q']:10d}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
