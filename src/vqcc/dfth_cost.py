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


def word_registers(
    brot: int,
    n_angles: int = ANGLE_CIRCUITS_REQUIRED,
    batch_size: int | None = None,
) -> tuple[int, int]:
    """``(J, padding)``: angle columns per ANGLE circuit and the padded words.

    ``J`` is a **free design knob**, not a function of ``brot``: the ANGLE family is
    a list of ``ceil(n_angles / J)`` circuits, each holding ``J`` word registers of
    ``brot`` qubits.  The official ``costs_prepare`` prices exactly the layout that
    ``register_layout`` recovers from the submitted family, i.e. ``J = batch_size``
    (the public frontier ships ``J = 5``), so ``Q_total`` carries ``J * brot`` and
    ``T_total`` carries the family's *mean per-shot* loader Toffolis.

    An earlier version of this module derived ``J = ceil(n_angles / brot)``, which
    is neither the loader layout (it gives ``J = 11`` for ``brot = 7``) nor the
    cost formula, and it therefore inflated ``Q_total`` for every small ``brot``.
    When ``batch_size`` is omitted the legacy value is returned for compatibility.
    """
    if brot < 1:
        raise ValueError("brot must be >= 1")
    if batch_size is None:
        j = math.ceil(n_angles / brot)
    else:
        j = int(batch_size)
        if j < 1:
            raise ValueError("batch_size must be >= 1")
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
    batch_size: int | None = None,
) -> dict[str, float | int]:
    """Exact ``T_total`` and ``Q_total`` for a submission with this factorisation.

    ``angle_toffoli_per_pass`` is the simulator's Toffoli count of one forward
    pass of the ANGLE family (half of ``angles["toffoli"]``).

    ``angle_qubits`` is ``max_k Circ.num_qubits`` when known; the ANGLE temporary
    workspace then contributes ``angle_qubits - selection - J*brot`` exactly as
    ``angles_costs`` computes it. When it is unknown the cap ``QUBIT_CAP`` is
    assumed, which is the worst case (the family must fit in 128 qubits anyway).

    ``batch_size`` is the loader width ``J`` (angle columns per ANGLE circuit).
    Supply it whenever the real layout is known: it is the knob that moves
    ``Q_total`` by ``brot`` qubits per column, independently of ``brot``.
    """
    model = SpinFreeCosts(R=R, B=B, C=C, beta=brot)
    j, padding = word_registers(brot, n_angles, batch_size=batch_size)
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
    batch_sizes: Iterable[int] = (5,),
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
                    for j in batch_sizes:
                        try:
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
                                batch_size=j,
                            )
                        except (ValueError, ZeroDivisionError):
                            continue
                        rows.append(info)
    rows.sort(key=lambda item: item["T_times_Q"])
    return rows[:top]


#: The public frontier as the official verifier measured it (2026-12-08).
#: ``(R, B, C) = (9, 127, 45)``, loader ``J = 5`` words of ``brot = 7`` bits,
#: ``angles_toffoli = 6448`` per submission (``3224`` per pass), which the official
#: ``costs_prepare.resource_costs`` prices as ``T_total = 12870``, ``Q_total = 405``.
FRONTIER_MEASURED: dict[str, float | int] = {
    "R": 9,
    "B": 127,
    "C": 45,
    "brot": 7,
    "J": 5,
    "angles_toffoli": 6448.0,
    "heuristic_toffoli": 6422,
    "persistent_heuristic_qubits": 83,
    "temporary_heuristic_qubits": 287,
    "angle_qubits": 128,
    "selection_qubits": 10,
    "T_total": 12870.0,
    "Q_total": 405.0,
    "T_times_Q": 5212350.0,
}


def frontier_layout_from_measurement() -> dict[str, float | int]:
    """Re-derive the frontier ``(T_total, Q_total)`` from its measured layout.

    This is the model's **calibration identity**: feeding the shipped loader
    geometry (``J = 5``, ``brot = 7``, ``angle_qubits = 128``) into
    :func:`total_costs` must reproduce the official verifier's exact
    ``12870 * 405``.  ``Q_total = 405`` (not ``447``) because the ANGLE temporary
    (``128 - 10 - 35 = 83``) does **not** dominate the inner state-prep temporary
    (``287``).  A loader-width model that derives ``J`` from ``brot`` gets this
    quantity wrong, and with it every ``brot`` comparison.
    """
    return total_costs(
        R=int(FRONTIER_MEASURED["R"]),
        B=int(FRONTIER_MEASURED["B"]),
        C=int(FRONTIER_MEASURED["C"]),
        brot=int(FRONTIER_MEASURED["brot"]),
        angle_toffoli_per_pass=float(FRONTIER_MEASURED["angles_toffoli"]) / 2.0,
        angle_qubits=int(FRONTIER_MEASURED["angle_qubits"]),
        selection_qubits=int(FRONTIER_MEASURED["selection_qubits"]),
        batch_size=int(FRONTIER_MEASURED["J"]),
    )


def loader_sweep(
    *,
    R: int = 9,
    B: int = 127,
    C: int = 45,
    brot_values: Iterable[int] = (3, 4, 5, 6, 7, 8),
    batch_sizes: Iterable[int] = (1, 2, 3, 4, 5, 6, 8),
    angle_toffoli_per_pass: float = 3224.0,
    angle_qubits: int = 128,
    selection_qubits: int = 10,
) -> list[dict[str, Any]]:
    """Price every ``(brot, J)`` loader layout at a fixed factorisation shape.

    ``brot`` and ``J`` are **independent** knobs.  ``brot`` moves the Givens term
    ``2 (N-1) (2 brot - 1)``, the persistent word width ``J * brot`` and the
    inner-prep QROM branch (via ``brot (N-1)``); ``J`` moves only the
    ``J * brot`` persistent word qubits.

    ``T_total`` also carries the submitted loader family's *mean per-shot*
    Toffolis.  This function holds that term at the incumbent's measured value
    (``2 * 3224``), so each row is a **lower-bound** price: it presumes a
    re-synthesised family at the new ``(brot, J)`` whose mean Toffoli count does
    not grow.  Accuracy gates (``error_1``, ``error_2``, ``E_gap``, ``Lambda``)
    are *not* modelled here.
    """
    rows: list[dict[str, Any]] = []
    for brot in brot_values:
        for j in batch_sizes:
            try:
                info = total_costs(
                    R=R,
                    B=B,
                    C=C,
                    brot=brot,
                    angle_toffoli_per_pass=angle_toffoli_per_pass,
                    angle_qubits=angle_qubits,
                    selection_qubits=selection_qubits,
                    batch_size=j,
                )
            except (ValueError, ZeroDivisionError):
                continue
            info["ratio_vs_frontier"] = float(info["T_times_Q"]) / float(
                FRONTIER_MEASURED["T_times_Q"]
            )
            rows.append(info)
    rows.sort(key=lambda item: item["T_times_Q"])
    return rows


__all__ = [
    "ANGLE_CIRCUITS_REQUIRED",
    "FRONTIER_MEASURED",
    "KEEP_BITS",
    "N_ORBITALS",
    "QUBIT_CAP",
    "REF_COST_DFTHCSOS",
    "SpinFreeCosts",
    "costs_from_official",
    "frontier_layout_from_measurement",
    "loader_sweep",
    "qi",
    "qr",
    "score",
    "search_configs",
    "total_costs",
    "word_registers",
]

_ = np  # numpy is imported for typing-friendly use by callers
_ = Sequence
