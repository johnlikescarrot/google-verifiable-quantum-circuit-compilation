"""Exact cost-side analysis of the dfthcsos benchmark (no integrals required).

``dfthcsos`` scores ``lambda_eff * T_total * Q_total`` where ``T_total`` and ``Q_total`` come from
the official ``SpinFreeData_V1`` model plus the ANGLES loader's measured Toffolis and qubits.  This
tool sweeps ``(R, B, C, brot)`` with the *unmodified* official model and reports the cheapest
configurations, so that factorization choices can be ranked before any expensive simulation.

Because ``Q_total = persistent_heuristic + J*brot + max(temporary_heuristic, angles_temporary)`` and
``T_total = angles_toffoli + heuristic_toffoli``, a smaller ``B`` (bases per rho) cheapens the outer
and inner preparations while a smaller ``brot`` cheapens the Givens rotations *and* the loader
registers, at the cost of coarser angle words (which must still satisfy ``error_1, error_2 <= 20
mHa``).

Usage::

    PYTHONPATH=competition/verifier_src python tools/local_verify/dfth_costs.py \
        --R 9 --B 127 --C 45 --brot 11 --angles-qubits 128 --angles-toffoli 6448 --batch 15
"""

from __future__ import annotations

import argparse
import itertools
import json
import sys
from pathlib import Path
from typing import Any, Iterable

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "competition" / "verifier_src"))

NUM_ORBITALS = 76


def model():
    from dfthcsos.verify import heuristic_costs  # official, unmodified

    return heuristic_costs


def total_costs(
    R: int,
    B: int,
    C: int,
    brot: int,
    *,
    batch: int,
    angles_qubits: int | None,
    angles_toffoli: float,
    selection_qubits: int | None = None,
) -> dict[str, Any]:
    """``T_total``/``Q_total`` exactly as ``dfthcsos.verify.resource_costs`` computes them."""
    heuristic_costs = model()
    heuristic = heuristic_costs(NUM_ORBITALS, R, B, C, brot)
    if angles_qubits is None:
        angles_qubits = 128
        selection_qubits = 11
    if selection_qubits is None:
        selection_qubits = max(1, (angles_qubits - batch * brot) // 4)
    angles_temporary = max(0, angles_qubits - selection_qubits - batch * brot)
    persistent = heuristic["persistent_qubits"] + batch * brot
    temporary = max(heuristic["temporary_qubits"], angles_temporary)
    return {
        "R": R,
        "B": B,
        "C": C,
        "brot": brot,
        "batch": batch,
        "heuristic_toffoli": heuristic["toffoli"],
        "heuristic_persistent_qubits": heuristic["persistent_qubits"],
        "heuristic_temporary_qubits": heuristic["temporary_qubits"],
        "angles_toffoli": angles_toffoli,
        "angles_qubits": angles_qubits,
        "angles_temporary_qubits": angles_temporary,
        "T_total": heuristic["toffoli"] + angles_toffoli,
        "Q_total": persistent + temporary,
        "volume": (heuristic["toffoli"] + angles_toffoli) * (persistent + temporary),
    }


def sweep(
    *,
    rs: Iterable[int],
    bs: Iterable[int],
    cs: Iterable[int],
    brots: Iterable[int],
    batch: int,
    angles_qubits: int,
    angles_toffoli: float,
    top: int = 25,
) -> list[dict[str, Any]]:
    rows = []
    for R, B, C, brot in itertools.product(rs, bs, cs, brots):
        try:
            rows.append(
                total_costs(
                    R,
                    B,
                    C,
                    brot,
                    batch=batch,
                    angles_qubits=angles_qubits,
                    angles_toffoli=angles_toffoli,
                )
            )
        except ValueError:
            continue
    rows.sort(key=lambda row: row["volume"])
    return rows[:top]


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--R", type=int, default=9)
    parser.add_argument("--B", type=int, default=127)
    parser.add_argument("--C", type=int, default=45)
    parser.add_argument("--brot", type=int, default=11)
    parser.add_argument("--batch", type=int, default=15, help="ANGLE circuits per family (J)")
    parser.add_argument("--angles-qubits", type=int, default=128)
    parser.add_argument("--angles-toffoli", type=float, default=6448.0)
    parser.add_argument("--sweep", action="store_true", help="Sweep R/B/C/brot and rank by volume")
    parser.add_argument("--b-max", type=int, default=140)
    parser.add_argument("--r-max", type=int, default=12)
    parser.add_argument("--top", type=int, default=25)
    args = parser.parse_args(list(argv) if argv is not None else None)

    current = total_costs(
        args.R,
        args.B,
        args.C,
        args.brot,
        batch=args.batch,
        angles_qubits=args.angles_qubits,
        angles_toffoli=args.angles_toffoli,
    )
    out: dict[str, Any] = {"current": current}
    if args.sweep:
        out["sweep_top"] = sweep(
            rs=range(4, args.r_max + 1),
            bs=range(64, args.b_max + 1),
            cs=[args.C],
            brots=[8, 9, 10, 11, 12],
            batch=args.batch,
            angles_qubits=args.angles_qubits,
            angles_toffoli=args.angles_toffoli,
            top=args.top,
        )
        out["sweep_top_volume_ratio_vs_current"] = [
            round(current["volume"] / row["volume"], 5) for row in out["sweep_top"]
        ]
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
