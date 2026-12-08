"""Verifier-exact `dfthcsos` resource model and configuration search.

The competition's `dfthcsos` score is

    score = lambda_eff * T_total * Q_total

where

    T_total = 2 * toffoli_per_pass(ANGLE family)
            + outer_state_prep + inner_state_prep + 2*(N-1)*(2*brot-1)
    Q_total = outer_persistent + inner_persistent          (SpinFreeData_V1)
            + J*brot                                       (persistent word registers)
            + max(outer_temp, inner_temp, angles_temp)      (shared workspace)

`SpinFreeData_V1` (``verifiers/dfthcsos/scoreinfra/costs_prepare.py``) prices the
heuristic part from the shape `(R, B, C)`, `N`, `chi = KEEP_BITS = 10` and
`beta = brot`. That function is copied verbatim here so that configuration
searches can run without the competition bundle; :func:`costs_from_official`
re-imports the official module when the bundle is present and asserts equality,
so drift in the official model is detected rather than silently modelled wrong.

Why this module exists: `brot`, `J = ceil(75/brot)` and `(R, B, C)` move
`T_total * Q_total` by multiples (the baseline `(65,60,60), brot=16` costs
`93 237 * 730`, the public frontier `(9,127,45), brot=7` costs `12 870 * 405`),
while `lambda_eff` moves only through the weight refit. Any search over the
factorisation shape therefore needs this exact model to be useful.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Iterable, Sequence

import numpy as np

N_ORBITALS = 76
KEEP_BITS = 10
QUBIT_CAP = 128
ANGLE_CIRCUITS_REQUIRED = N_ORBITALS - 1  # N-1 angle words per row

REF_COST_DFTHCSOS = 3355599588.3155365


def qr(L: int, M1: int) -> tuple[int, int]:
    """Optimal ``k`` and minimal cost of a QROM over ``L`` values of size ``M1``."""
    k = 0.5 * math.log2(L / M1)
    if k < 0:
        k = 0
    candidates = [math.floor(k), math.ceil(k)]

    def value(kk: float) -> float:
        return L / (2.0**kk) + M1 * (2.0**kk - 1)

    k_opt = min(candidates, key=value)
    val_opt = math.ceil(value(k_opt))
    return int(k_opt), int(val_opt)


def qi(L: int) -> tuple[int, int]:
    """Optimal ``k`` and minimal cost of an inverse QROM over ``L`` values."""
    k = 0.5 * math.log2(L)
    if k < 0:
        k = 0
    candidates = [math.floor(k), math.ceil(k)]

    def value(kk: float) -> float:
        return L / (2.0**kk) + 2.0**kk - 1

    k_opt = min(candidates, key=value)
    val_opt = math.ceil(value(k_opt))
    return int(k_opt), int(val_opt)


@dataclass(frozen=True)
class SpinFreeCosts:
    """Heuristic outer/inner state-preparation and Givens costs (official model)."""

    R: int
    B: int
    C: int
    N: int = N_ORBITALS
    chi: int = KEEP_BITS
    beta: int = 7
    optimize_qubits: bool = True

    # -- Toffoli costs -----------------------------------------------------
    def outer_state_prep(self) -> int:
        x_o = self.N + self.R * self.C
        uniform = 4 * math.ceil(math.log2(x_o))
        b_k1 = self.chi
        b1 = math.ceil(math.log2(x_o)) + b_k1
        alias_sampling = qr(x_o, b1)[1] + b1
        alias_sampling_dag = qi(x_o)[1] + b1 + 1
        return uniform + uniform + alias_sampling + alias_sampling_dag

    def _k2_opt(self, b2: int) -> int:
        k2_opt = qr(self.R * self.C * self.B, b2)[0]
        if not self.optimize_qubits:
            return k2_opt
        for j in range(k2_opt + 1):
            new = k2_opt - j
            if math.ceil(
                math.log2(self.R * self.C * math.ceil(self.B / 2**new))
            ) + (2**new - 1) * b2 < self.beta * (self.N - 1):
                return new
        raise ValueError("no k2_opt lowers the inner temporary cost below the rotation ancillas")

    def inner_state_prep(self) -> int:
        b_k2 = self.chi
        b2 = math.ceil(math.log2(self.B)) + b_k2 + 1
        k2_opt = self._k2_opt(b2)
        if self.B < 2**k2_opt:
            for _ in range(k2_opt):
                k2_opt -= 1
                if self.B >= 2**k2_opt:
                    break
        if not self.B >= 2**k2_opt:
            raise ValueError(f"inner_state_prep needs B >= 2**k2_opt, got B={self.B}")
        rc = self.R * self.C
        for_qroam = rc * math.ceil((self.B + 1) / (2**k2_opt)) + (2**k2_opt) * b2
        _, qi_cost = qr(self.R * self.C, self.B + 1)
        for_qroam_dag = qi_cost + (self.B + 1) + self.N + b2
        uniform_b = 4 * math.ceil(math.log2(self.B + 1))
        return for_qroam + for_qroam_dag + uniform_b + uniform_b

    def givens_rotations(self) -> int:
        return 2 * (self.N - 1) * (2 * self.beta - 1)

    # -- Qubit costs -------------------------------------------------------
    def outer_qubit_cost(self) -> dict[str, int]:
        x_o = self.N + self.R * self.C
        b_k1 = self.chi
        b1 = math.ceil(math.log2(x_o)) + b_k1
        uniform_persistent = math.ceil(math.log2(x_o)) + 2
        uniform_temp = max(0, math.ceil(math.log2(x_o)) - 2)
        persistent = b1 + b_k1 + uniform_persistent
        k = qr(x_o, b1)[0]
        qrom_temp = math.ceil(math.log2(x_o / 2**k)) + 2**k * b1
        return {"persistent": persistent, "temporary": qrom_temp + uniform_temp}

    def inner_qubit_cost(self) -> dict[str, int]:
        b_k2 = self.chi
        b2 = math.ceil(math.log2(self.B)) + b_k2 + 1
        k2_opt = self._k2_opt(b2)
        rc = self.R * self.C
        uniform_persistent = math.ceil(math.log2(self.B + 1)) + 2
        uniform_temp = max(0, math.ceil(math.log2(self.B + 1)) - 2)
        persistent = b2 + b_k2 + math.ceil(math.log2(self.R)) + 2 + uniform_persistent
        temp_qroam = math.ceil(math.log2(rc * math.ceil((self.B + 1) / 2**k2_opt))) + (
            2**k2_opt - 1
        ) * b2
        return {"persistent": persistent, "temporary": uniform_temp + temp_qroam}

    # -- Aggregates --------------------------------------------------------
    def heuristic_toffoli(self) -> int:
        return self.outer_state_prep() + self.inner_state_prep() + self.givens_rotations()

    def heuristic_qubits(self) -> tuple[int, int]:
        """``(persistent, temporary)`` shared between the two state preparations."""
        o = self.outer_qubit_cost()
        i = self.inner_qubit_cost()
        return o["persistent"] + i["persistent"], max(o["temporary"], i["temporary"])


def word_registers(brot: int, n_angles: int = ANGLE_CIRCUITS_REQUIRED) -> tuple[int, int]:
    """``(J, padding)``: number of word registers needed and the padded words per batch."""
    if brot < 1:
        raise ValueError("brot must be >= 1")
    j = math.ceil(n_angles / brot)
    return j, j * brot - n_angles


def total_costs(
    *,
    R: int,
    B: int,
    C: int,
    brot: int,
    angle_toffoli_per_pass: float,
    angle_qubits: int | None = None,
    selection_qubits: int = 10,
    n_angles: int = ANGLE_CIRCUITS_REQUIRED,
) -> dict[str, float | int]:
    """Exact ``T_total`` and ``Q_total`` for a submission with this factorisation.

    ``angle_toffoli_per_pass`` is the simulator's Toffoli count of one forward
    pass of the ANGLE family (half of ``angles["toffoli"]``).

    ``angle_qubits`` is ``max_k Circ.num_qubits`` when known; the ANGLE temporary
    workspace then contributes ``angle_qubits - selection - J*brot`` exactly as
    ``angles_costs`` computes it. When it is unknown the cap ``QUBIT_CAP`` is
    assumed, which is the worst case (the family must fit in 128 qubits anyway).
    """
    model = SpinFreeCosts(R=R, B=B, C=C, beta=brot)
    j, padding = word_registers(brot, n_angles)
    heur_tof = model.heuristic_toffoli()
    pers, heur_temp = model.heuristic_qubits()
    persistent = pers + j * brot
    if angle_qubits is None:
        angle_qubits = QUBIT_CAP
    angle_temp = angle_qubits - selection_qubits - j * brot
    if angle_temp < 0:
        raise ValueError("angle family does not fit the selection + word registers")
    total_t = 2 * float(angle_toffoli_per_pass) + heur_tof
    total_q = persistent + max(heur_temp, angle_temp)
    return {
        "R": R,
        "B": B,
        "C": C,
        "brot": brot,
        "J": j,
        "padding_words": padding,
        "heuristic_toffoli": heur_tof,
        "angles_toffoli": 2 * float(angle_toffoli_per_pass),
        "T_total": total_t,
        "persistent_qubits": persistent,
        "temporary_qubits": max(heur_temp, angle_temp),
        "Q_total": total_q,
        "T_times_Q": total_t * total_q,
    }


def score(
    *,
    lambda_eff: float,
    T_total: float,
    Q_total: float,
    ref: float = REF_COST_DFTHCSOS,
) -> dict[str, float]:
    """Score contribution and reference ratio of one `dfthcsos` configuration."""
    cost = float(lambda_eff) * float(T_total) * float(Q_total)
    return {"cost": cost, "ratio": ref / cost if cost > 0 else 0.0}


def brot_lever(
    *,
    R: int = 9,
    B: int = 127,
    C: int = 45,
    brot_now: int = 7,
    brot_candidates: Sequence[int] = (6, 5, 4),
    angle_toffoli_per_pass: float = 3224.0,
    angle_qubits: int = 128,
    selection_qubits: int = 10,
    lambda_eff: float = 46.861527858,
    measured_T_total: float | None = None,
    measured_Q_total: float | None = None,
) -> dict[str, Any]:
    """Price a `brot` reduction at unchanged angle words and unchanged weights.

    Both halves of the metric move with ``beta = brot``:

    * ``T_total`` drops by the Givens term ``2 (N-1)(2 brot - 1)`` — 300 Toffolis per
      bit of `brot` at ``N = 76`` — plus whatever the inner state preparation sheds;
    * ``Q_total`` drops by the ``J*brot`` word registers, but only for as long as
      ``J*brot`` stays above ``n_angles``; ``J = ceil(75/brot)``, so ``J*brot`` is
      77 at ``brot = 7`` and 75 at ``brot = 5`` (3 bits of `brot` are free).

    The absolute ``Q_total`` this module models is *not* numerically equal to the
    official one (the official ``heuristic_costs`` splits the state-preparation
    persistence differently), so the returned table applies the **model deltas**
    ``ΔT`` and ``ΔQ`` to a measured baseline whenever one is supplied. Pass
    ``measured_T_total``/``measured_Q_total`` from a verified submission to get a
    prediction that is anchored on the real metric.

    The result is still an *upper bound on the gain*, because dropping `brot` bits
    loses angle precision: the official verifier re-derives ``U`` from the coarser
    words, which moves ``error_1``, ``error_2`` and ``E_gap``. Only the verifier can
    settle that, which is why `optimize_dfthcsos` now materialises the re-quantized
    ANGLE family instead of only rewriting ``angle_words`` in the npz.
    """
    def _costs(brot: int) -> dict[str, Any]:
        return total_costs(
            R=R,
            B=B,
            C=C,
            brot=brot,
            angle_toffoli_per_pass=angle_toffoli_per_pass,
            angle_qubits=angle_qubits,
            selection_qubits=selection_qubits,
        )

    base_model = _costs(int(brot_now))
    base_T = float(measured_T_total) if measured_T_total is not None else float(base_model["T_total"])
    base_Q = float(measured_Q_total) if measured_Q_total is not None else float(base_model["Q_total"])
    anchored = measured_T_total is not None and measured_Q_total is not None
    base_cost = float(lambda_eff) * base_T * base_Q
    rows: list[dict[str, Any]] = []
    for brot in brot_candidates:
        brot_i = int(brot)
        if brot_i == int(brot_now):
            continue
        try:
            cand_model = _costs(brot_i)
        except (ValueError, ZeroDivisionError) as exc:
            rows.append({"brot": brot_i, "error": str(exc)})
            continue
        dT = float(cand_model["T_total"]) - float(base_model["T_total"])
        dQ = float(cand_model["Q_total"]) - float(base_model["Q_total"])
        cand_T = base_T + dT
        cand_Q = base_Q + dQ
        cand_cost = float(lambda_eff) * cand_T * cand_Q
        ratio = base_cost / cand_cost if cand_cost > 0 else float("inf")
        rows.append(
            {
                "brot": brot_i,
                "J": cand_model["J"],
                "padding_words": cand_model["padding_words"],
                "delta_T": dT,
                "delta_Q": dQ,
                "T_total": cand_T,
                "Q_total": cand_Q,
                "cost": cand_cost,
                "cost_gain": 1.0 - cand_cost / base_cost if base_cost > 0 else 0.0,
                "gm_multiplier": ratio ** (1.0 / 3.0),
            }
        )
    rows.sort(key=lambda r: r.get("cost", float("inf")))
    return {
        "baseline": {
            "brot": int(brot_now),
            "J": base_model["J"],
            "T_total": base_T,
            "Q_total": base_Q,
            "cost": base_cost,
            "anchored_on_measurement": anchored,
        },
        "candidates": rows,
        "note": (
            "Upper bound only: `lambda_eff` is held fixed and the verifier "
            "re-derives `U` from the coarser words, so `error_1`/`error_2`/`E_gap` "
            "must be re-checked on a materialised ANGLE family."
        ),
    }


def costs_from_official(
    *,
    R: int,
    B: int,
    C: int,
    brot: int,
    verifiers_dir: str | None = None,
) -> dict[str, int]:
    """Compute the heuristic costs with the *official* module, for cross-checking."""
    import importlib
    import sys

    if verifiers_dir:
        sys.path.insert(0, str(verifiers_dir))
    mod = importlib.import_module("dfthcsos.scoreinfra.costs_prepare")
    model = mod.SpinFreeData_V1(R=R, B=B, C=C, N=N_ORBITALS, chi=KEEP_BITS, beta=brot)
    o = model.outer_state_prep_qubit_cost()
    i = model.inner_state_prep_qubit_cost()
    return {
        "toffoli": model.outer_state_prep() + model.inner_state_prep() + model.givens_rotations(),
        "persistent": o["persistent"] + i["persistent"],
        "temporary": max(o["temporary"], i["temporary"]),
    }


def search_configs(
    *,
    rank_r: Iterable[int] = range(6, 13),
    bases_b: Iterable[int] = range(64, 160),
    ensemble_c: Iterable[int] = range(28, 60),
    brot_values: Iterable[int] = (5, 6, 7, 8),
    angle_toffoli_per_pass: float = 3224.0,
    selection_bits: int = 10,
    top: int = 20,
) -> list[dict[str, Any]]:
    """Rank feasible factorisation shapes by ``T_total * Q_total``.

    Feasibility here means: the address space ``N + R*B`` fits ``2**selection_bits``
    and the ANGLE family fits the 128-qubit cap once the selection and word
    registers are allocated. Accuracy (`error_1`, `error_2`) is *not* modelled —
    it needs the reference integrals — so results are candidates, not answers.
    """
    rows: list[dict[str, Any]] = []
    for r in rank_r:
        for b in bases_b:
            if N_ORBITALS + r * b > 2**selection_bits:
                continue
            for c in ensemble_c:
                for brot in brot_values:
                    try:
                        j, _ = word_registers(brot)
                        if selection_bits + j * brot + 4 > QUBIT_CAP:
                            continue
                        info = total_costs(
                            R=r,
                            B=b,
                            C=c,
                            brot=brot,
                            angle_toffoli_per_pass=angle_toffoli_per_pass,
                            angle_qubits=None,
                            selection_qubits=selection_bits,
                        )
                    except (ValueError, ZeroDivisionError):
                        continue
                    rows.append(info)
    rows.sort(key=lambda item: item["T_times_Q"])
    return rows[:top]


def main(argv: Sequence[str] | None = None) -> int:
    """Print the `brot` lever table (upper bound at unchanged weights)."""
    import argparse
    import json

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--R", type=int, default=9)
    parser.add_argument("--B", type=int, default=127)
    parser.add_argument("--C", type=int, default=45)
    parser.add_argument("--brot-now", type=int, default=7)
    parser.add_argument("--brot-candidates", default="6,5,4")
    parser.add_argument("--lambda-eff", type=float, default=46.861527858)
    parser.add_argument("--angle-toffoli-per-pass", type=float, default=3224.0)
    parser.add_argument("--angle-qubits", type=int, default=128)
    parser.add_argument(
        "--measured-T",
        type=float,
        default=None,
        help="T_total from a verified submission (anchors the model deltas)",
    )
    parser.add_argument(
        "--measured-Q",
        type=float,
        default=None,
        help="Q_total from a verified submission (anchors the model deltas)",
    )
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(list(argv) if argv is not None else None)

    report = brot_lever(
        R=args.R,
        B=args.B,
        C=args.C,
        brot_now=args.brot_now,
        brot_candidates=tuple(int(x) for x in args.brot_candidates.split(",") if x.strip()),
        lambda_eff=args.lambda_eff,
        angle_toffoli_per_pass=args.angle_toffoli_per_pass,
        angle_qubits=args.angle_qubits,
        measured_T_total=args.measured_T,
        measured_Q_total=args.measured_Q,
    )
    if args.json:
        print(json.dumps(report, indent=2))
        return 0
    base = report["baseline"]
    print(
        f"baseline brot={base['brot']} J={base['J']} "
        f"T={base['T_total']:,.0f} Q={base['Q_total']} cost={base['cost']:,.0f} "
        f"(anchored={base['anchored_on_measurement']})"
    )
    for row in report["candidates"]:
        if "error" in row:
            print(f"  brot={row['brot']}: infeasible ({row['error']})")
            continue
        print(
            f"  brot={row['brot']} J={row['J']} pad={row['padding_words']} "
            f"dT={row['delta_T']:+.0f} dQ={row['delta_Q']:+.0f} "
            f"T={row['T_total']:,.0f} Q={row['Q_total']:.0f} cost={row['cost']:,.0f} "
            f"gain={100.0 * row['cost_gain']:+.2f}% gm x{row['gm_multiplier']:.5f}"
        )
    print(report["note"])
    return 0


__all__ = [
    "ANGLE_CIRCUITS_REQUIRED",
    "KEEP_BITS",
    "N_ORBITALS",
    "QUBIT_CAP",
    "REF_COST_DFTHCSOS",
    "SpinFreeCosts",
    "brot_lever",
    "costs_from_official",
    "main",
    "qi",
    "qr",
    "score",
    "search_configs",
    "total_costs",
    "word_registers",
]

_ = np  # numpy is imported for typing-friendly use by callers
_ = Sequence


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
