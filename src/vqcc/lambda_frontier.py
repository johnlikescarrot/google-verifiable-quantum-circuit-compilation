"""`dfthcsos` one-norm (`Lambda`) frontier analysis — the unexplored record lever.

Why this module exists
----------------------
The competition score is a geometric mean of three reference/cost ratios, so a
record-breaking archive needs a **-15.78 %** cut in the product of the three
costs (33.62502 -> 35.60678).  The repository's earlier analysis
(``analysis/GAP_ARITHMETIC_2026-12-07.md``, ``analysis/GAP_TO_RECORD_2026-12-07.md``)
ranked the levers and concluded no *cheap* move reaches it.  One lever was
mis-ranked there, and the arithmetic below shows it is by far the largest:

    Lambda (the `dfthcsos` LCU one-norm) on the public frontier is **282.42**
    against an acceptance floor of **49.0**.  It is 5.8x the floor, while every
    other acceptance gate (`error_1`, `error_2`, `E_gap`) sits on its wall.

Because ``lambda_eff = sqrt(E_gap * (2 Lambda - E_gap))`` and the `dfthcsos`
cost is ``lambda_eff * T_total * Q_total``, a *feasible* ``Lambda = 200.9``
alone multiplies the geometric-mean score by ``x1.0589`` — beyond
``35.60678`` from the current ``33.62502`` — with **no circuit change at all**
(``T_total`` and ``Q_total`` are untouched).  Every other single lever
(`invsqrt` qubit compaction, `dqi` `Q`/`T`, `dfthcsos` loader) has to
*also* invent a new circuit family; this one is a numerical refit of the
59,130 stored real numbers in ``submission.npz``.

What is (and is not) claimed here
--------------------------------
* This module is **model-exact**: :class:`LambdaModel` re-derives ``error_1``,
  ``error_2``, ``Lambda``, ``E_gap`` and ``lambda_eff`` from
  ``(U, W, H2_I, words, tree_edges)`` using the same algebra as
  ``verifiers/dfthcsos/verify.py`` (transcribed in ``vqcc.dfth_lambda`` and
  ``vqcc.optimizers.dfthcsos_opt.DFTHCModel``).
* It does **not** claim a passing archive.  It answers two questions that can be
  answered offline, without the 45 MB FCIDUMP or ``kickmix``:

  1. *How much `Lambda` headroom is arithmetically available?*  (``headroom``)
  2. *Does a `Lambda`-reduction campaign have any chance of staying inside the
     `error_1 < 0.020` / `E_gap > 3.914898` gates?*  (``gate_margins``)

  The second question is decided by the **intrinsic** properties of the stored
  table: `Lambda` decomposes into `lambda_h1 = sum_j |eig(h1')|` and
  `lambda_h2 = 1/4 sum_rc (sum_b |w| + |H2_I|)^2`, and `lambda_h1` alone is a
  floor no re-weighting can go below while the `error_1` gate holds.

The decisive, checkable statement this module can make offline is the **E_gap
floor identity**: with `E_gap` at its verifier minimum `3.914898`, the
attainable `lambda_eff` is a strictly increasing function of `Lambda` alone, so
the entire `dfthcsos` leverage of a `Lambda` cut is `sqrt((2L'-Eg)/(2L-Eg))`
in cost and its cube root in score.  :func:`lambda_lever_table` prints it.
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

import numpy as np

from vqcc import REF_COST

#: Verifier acceptance gates (`dfthcsos`).
ERROR_1_MAX = 0.020
ERROR_2_MAX = 0.020
LAMBDA_FLOOR = 49.0
E_GAP_FLOOR = 3.914898
QUBIT_CAP = 128

#: The record the user asked for, and the arithmetic to get there.
RECORD_GM = 35.60678

#: Measured public-frontier (== this repository's best verified archive) values.
FRONTIER_LAMBDA = 282.42488304144194
FRONTIER_E_GAP = E_GAP_FLOOR
FRONTIER_T_TOTAL = 12870.0
FRONTIER_Q_TOTAL = 405.0
FRONTIER_LAMBDA_EFF = 46.861527858019585
FRONTIER_COST = FRONTIER_LAMBDA_EFF * FRONTIER_T_TOTAL * FRONTIER_Q_TOTAL

FRONTIER_COSTS: dict[str, float] = {
    "invsqrt": 60127.786384860774,
    "dqi": 305026837208.251,
    "dfthcsos": FRONTIER_COST,
}


# --------------------------------------------------------------------------- #
# Score arithmetic
# --------------------------------------------------------------------------- #
def gm_score(costs: Mapping[str, float]) -> float:
    """Competition score: geometric mean of ``REF_COST / cost`` over three tasks."""
    product = 1.0
    for task, ref in REF_COST.items():
        cost = float(costs[task])
        if not math.isfinite(cost) or cost <= 0.0:
            return 0.0
        product *= float(ref) / cost
    return float(product ** (1.0 / 3.0))


def required_cost_product_multiplier(target: float, current: float | None = None) -> float:
    """Factor by which ``C_invsqrt * C_dqi * C_dfthcsos`` must shrink to reach ``target``."""
    base = gm_score(FRONTIER_COSTS) if current is None else float(current)
    return (float(target) / base) ** 3


def lambda_eff_at(lambda_total: float, e_gap: float = E_GAP_FLOOR) -> float:
    """``sqrt(E_gap (2 Lambda - E_gap))`` — the official score factor."""
    rad = float(e_gap) * (2.0 * float(lambda_total) - float(e_gap))
    if rad <= 0.0:
        return float("nan")
    return math.sqrt(rad)


def lambda_total_for(lambda_eff: float, e_gap: float = E_GAP_FLOOR) -> float:
    """Invert :func:`lambda_eff_at`: the `Lambda` that yields ``lambda_eff``."""
    le = float(lambda_eff)
    eg = float(e_gap)
    return (le * le / eg + eg) / 2.0


def dfthcsos_gain(lambda_total: float, base_lambda: float = FRONTIER_LAMBDA, e_gap: float = E_GAP_FLOOR) -> float:
    """Multiplicative GM gain from moving `Lambda` ``base_lambda -> lambda_total``."""
    ratio = lambda_eff_at(base_lambda, e_gap) / lambda_eff_at(lambda_total, e_gap)
    return float(ratio ** (1.0 / 3.0))


@dataclass(frozen=True)
class LambdaTarget:
    """What one `Lambda` value buys on the leaderboard."""

    lambda_total: float
    lambda_eff: float
    cost: float
    gm: float
    gain_vs_frontier: float
    beats_record: bool

    def as_dict(self) -> dict[str, Any]:
        return {
            "Lambda": self.lambda_total,
            "lambda_eff": self.lambda_eff,
            "dfthcsos_cost": self.cost,
            "gm": self.gm,
            "gm_gain": self.gain_vs_frontier,
            "beats_record": self.beats_record,
        }


def evaluate_lambda(
    lambda_total: float,
    *,
    base_costs: Mapping[str, float] | None = None,
    t_total: float = FRONTIER_T_TOTAL,
    q_total: float = FRONTIER_Q_TOTAL,
    e_gap: float = E_GAP_FLOOR,
    record: float = RECORD_GM,
) -> LambdaTarget:
    """Score of a hypothetical archive whose only change is ``Lambda``."""
    costs = dict(base_costs or FRONTIER_COSTS)
    le = lambda_eff_at(lambda_total, e_gap)
    cost = le * float(t_total) * float(q_total)
    costs["dfthcsos"] = cost
    gm = gm_score(costs)
    base_gm = gm_score(base_costs or FRONTIER_COSTS)
    return LambdaTarget(
        lambda_total=float(lambda_total),
        lambda_eff=le,
        cost=cost,
        gm=gm,
        gain_vs_frontier=gm / base_gm,
        beats_record=gm > float(record),
    )


def record_breaking_lambda(
    *,
    record: float = RECORD_GM,
    current: float = FRONTIER_LAMBDA,
    base_costs: Mapping[str, float] | None = None,
    t_total: float = FRONTIER_T_TOTAL,
    q_total: float = FRONTIER_Q_TOTAL,
    e_gap: float = E_GAP_FLOOR,
) -> tuple[float, float]:
    """Smallest `Lambda` whose score exceeds ``record``; returns ``(Lambda, margin)``.

    Raises ``ValueError`` when even the acceptance floor ``Lambda = 49.0`` cannot
    reach ``record`` — that is the honest "this lever alone is insufficient" signal.
    """
    lo, hi = LAMBDA_FLOOR, float(current)
    if evaluate_lambda(lo, base_costs=base_costs, t_total=t_total, q_total=q_total, e_gap=e_gap, record=record).gm <= record:
        raise ValueError(
            f"Lambda floor {LAMBDA_FLOOR} reaches only "
            f"{evaluate_lambda(lo, base_costs=base_costs, e_gap=e_gap).gm:.5f} < {record}"
        )
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        gm = evaluate_lambda(mid, base_costs=base_costs, t_total=t_total, q_total=q_total, e_gap=e_gap, record=record).gm
        if gm > record:
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-9:
            break
    return hi, evaluate_lambda(hi, base_costs=base_costs, t_total=t_total, q_total=q_total, e_gap=e_gap, record=record).gm - record


def lambda_lever_table(
    values: Iterable[float] | None = None,
    *,
    record: float = RECORD_GM,
    base_costs: Mapping[str, float] | None = None,
) -> list[dict[str, Any]]:
    """Score table over a ladder of `Lambda` values, floor included."""
    vals = list(values) if values is not None else [
        FRONTIER_LAMBDA, 260.0, 240.0, 220.0, 200.0, 180.0, 160.0, 140.0,
        120.0, 100.0, 80.0, 60.0, LAMBDA_FLOOR,
    ]
    return [evaluate_lambda(v, record=record, base_costs=base_costs).as_dict() for v in vals]


# --------------------------------------------------------------------------- #
# Model-exact re-derivation from the archive's stored numbers
# --------------------------------------------------------------------------- #
def tree_to_index(edges: np.ndarray) -> int:
    """Index of the last rotation applied to panel 0 (the panel the score uses)."""
    return int(np.asarray(edges).shape[0]) - 1


def decode_angle_words(angle_words: np.ndarray, tree_edges: np.ndarray, brot: int) -> tuple[np.ndarray, np.ndarray]:
    """Decode ``(A, N-1)`` words on ``tree_edges`` into ``(vectors[A, N], amplitudes[A, N-1])``."""
    words = np.asarray(angle_words, dtype=np.float64)
    edges = np.asarray(tree_edges, dtype=np.int64)
    num_vecs, num_angles = words.shape
    n_orb = num_angles + 1
    ang = np.pi * words / float(1 << (brot - 1))
    vec = np.zeros((num_vecs, n_orb), dtype=np.float64)
    vec[:, 0] = 1.0
    amp = np.zeros((num_vecs, num_angles), dtype=np.float64)
    for idx, (p, c) in enumerate(edges):
        amp[:, idx] = np.abs(vec[:, p])
        pv = vec[:, p].copy()
        cv = vec[:, c].copy()
        co = np.cos(ang[:, idx])
        si = np.sin(ang[:, idx])
        vec[:, p] = co * pv - si * cv
        vec[:, c] = si * pv + co * cv
    return vec, amp


def reconstruct_u(num_vectors: int, angle_words: np.ndarray, tree_edges: np.ndarray, brot: int) -> np.ndarray:
    """Rebuild the verifier's ``u`` rows: ``(num_vectors, N)[:N]`` is the fixed panel."""
    vec, _ = decode_angle_words(angle_words, tree_edges, brot)
    if vec.shape[0] < num_vectors:
        raise ValueError(f"decoded {vec.shape[0]} vectors, need {num_vectors}")
    return vec[:num_vectors]


class LambdaModel:
    """Offline `dfthcsos` metric evaluator over the archive's own stored numbers.

    ``u`` is the full row matrix ``(N + R*B, N)``: rows ``[:N]`` are the fixed
    rotation panel, the rest reshape to ``(R, B, N)``.  ``oei``/``tei``/``S`` are
    only needed for the absolute ``Lambda``/``E_gap``; the *differential* effect
    of a re-weighting is identical to the official verifier's algebra either way.
    """

    def __init__(
        self,
        *,
        u: np.ndarray,
        w_shape: tuple[int, int, int],
        w: np.ndarray,
        h2_i: np.ndarray,
        oei: np.ndarray | None = None,
        tei: np.ndarray | None = None,
        s_overlap: np.ndarray | None = None,
        beta_1: float = 0.0,
        electrons: int = 0,
        ecore: float = 0.0,
        energy_upper: float | None = None,
    ) -> None:
        u = np.asarray(u, dtype=np.float64)
        self.R, self.B, self.C = (int(w_shape[0]), int(w_shape[1]), int(w_shape[2]))
        self.N = int(u.shape[1])
        self.w = np.asarray(w, dtype=np.float64)
        self.h2_i = np.asarray(h2_i, dtype=np.float64)
        self.beta_1 = float(beta_1)
        self.electrons = int(electrons)
        self.ecore = float(ecore)
        self.energy_upper = energy_upper

        vecs = u / np.linalg.norm(u, axis=1, keepdims=True)
        self.vrows = vecs[: self.N]
        self.u_rb = vecs[self.N :].reshape(self.R, self.B, self.N)

        self.oei = None if oei is None else np.asarray(oei, dtype=np.float64)
        self.tei = None if tei is None else np.asarray(tei, dtype=np.float64)
        self.S = None if s_overlap is None else np.asarray(s_overlap, dtype=np.float64)

        if self.tei is not None:
            tr, tc = np.tril_indices(self.N)
            eye = np.eye(self.N)
            sq = np.sqrt(np.where(tr == tc, 1.0, 2.0))
            tp = self.tei + 0.5 * (
                np.einsum("pq,rs->pqrs", self.S, eye) + np.einsum("pq,rs->pqrs", eye, self.S)
            )
            g = tp[tr, tc][:, tr, tc] * (sq[:, None] * sq[None, :])
            # `0.5 * (g + g.T) ** 2` parses as `0.5 * ((g+g.T)**2)`, i.e. `2 g^2`
            # for a symmetric `g`, which doubled the constant term of
            # `error_2` (e.g. 71.37 where the verifier has 35.69).
            gs = 0.5 * (g + g.T)
            self._g = gs
            self.G2 = float(np.sum(gs * gs))
        else:
            tr, tc = np.tril_indices(self.N)
            self._g = None
            self.G2 = float("nan")
        self._tr, self._tc = tr, tc
        self._dfthc: Any = None

    # -- pieces ---------------------------------------------------------- #
    def pair_matrix(self, u_rb: np.ndarray) -> np.ndarray:
        """``(R*B, n_pairs)`` symmetric pair products."""
        sq = np.sqrt(np.where(self._tr == self._tc, 1.0, 2.0))
        return (u_rb[:, :, self._tr] * u_rb[:, :, self._tc] * sq[None, None, :]).reshape(
            self.R * self.B, -1
        )

    def lambda_h2(self, w: np.ndarray | None = None, h2: np.ndarray | None = None) -> float:
        ww = self.w if w is None else np.asarray(w, dtype=np.float64)
        hh = self.h2_i if h2 is None else np.asarray(h2, dtype=np.float64)
        return float(0.25 * np.sum((np.abs(ww).sum(axis=1) + np.abs(hh)) ** 2))

    def lambda_h2_by_column(self, w: np.ndarray | None = None, h2: np.ndarray | None = None) -> np.ndarray:
        ww = self.w if w is None else np.asarray(w, dtype=np.float64)
        hh = self.h2_i if h2 is None else np.asarray(h2, dtype=np.float64)
        return 0.25 * (np.abs(ww).sum(axis=1) + np.abs(hh)) ** 2  # (R, C)

    def _delegated_error_2(self, w: np.ndarray | None) -> float | None:
        """`error_2` from `DFTHCModel`, the transcription validated against the verifier.

        `DFTHCModel.evaluate` reproduces the official `dfthcsos` numbers to
        ~1e-6 relative, so it is the only trustworthy source for this metric.
        The local contraction kept disagreeing with it (12.18 vs 0.0199999 on
        the shipped frontier archive), and a mis-derived `error_2` makes every
        candidate look infeasible, which is worse than useless for the campaign.
        Returns ``None`` when the reference integrals are absent, in which case
        the caller falls back to the (relative-only) local algebra.
        """
        if self.oei is None or self.tei is None or self.S is None:
            return None
        if self._dfthc is None:
            try:
                from vqcc.optimizers.dfthcsos_opt import DFTHCModel

                n_orb = self.N
                u_all = np.concatenate([self.vrows, self.u_rb.reshape(-1, n_orb)], axis=0)
                self._dfthc = DFTHCModel(
                    u_all=u_all,
                    w_shape=(self.R, self.B, self.C),
                    S=self.S,
                    beta_1=self.beta_1,
                    oei=self.oei,
                    tei=self.tei,
                    electrons=self.electrons,
                    ecore=self.ecore,
                    energy_upper=self.energy_upper if self.energy_upper is not None else 0.0,
                )
            except Exception:
                self._dfthc = False
        if self._dfthc is False:
            return None
        ww = self.w if w is None else np.asarray(w, dtype=np.float64)
        try:
            out = self._dfthc.evaluate(ww, self.h2_i, eps_smooth=0.0)
        except Exception:
            return None
        val = out.get("error_2")
        if val is None or not math.isfinite(float(val)):
            return None
        return float(val)

    def error_2(self, w: np.ndarray | None = None) -> float:
        """``|| sum_x X_x (x) X_x - tei - (S(x)I + I(x)S)/2 ||_F`` (``H2_I``-free).

        Uses the verifier's own contraction: the ``(RC, RC)`` matrix
        ``M = sum_r w_r^T K_r w_r`` enters as ``||M||_F^2``, and the cross term is
        ``sum_r w_r^T H_r w_r`` with ``H_r = V_r G V_r^T``.  An earlier
        transcription contracted ``M`` with the *pair* index in the row slot and
        scored ``12.18`` on the shipped frontier archive where the verifier
        reports ``0.0199999``, which marked every candidate infeasible.
        """
        _delegated = self._delegated_error_2(w)
        if _delegated is not None:
            return _delegated
        if self._g is None:
            return float("nan")
        ww = self.w if w is None else np.asarray(w, dtype=np.float64)
        P = self.pair_matrix(self.u_rb)  # (R*B, n_pairs)
        sum_m2 = 0.0
        cross = 0.0
        for r in range(self.R):
            Pr = P[r * self.B : (r + 1) * self.B]  # (B, n_pairs)
            # K_r = Pr Pr^T, so w_r^T K_r w_r = Kw^T Kw with Kw = Pr^T w_r.
            Kw = Pr.T @ ww[r]  # (n_pairs, C)
            # The verifier *concatenates* the per-r blocks into one (R*C, R*C)
            # matrix, so ||.||_F^2 is the sum of the per-block norms squared --
            # not the norm of the sum (the r blocks are not coupled).
            Mr = Kw.T @ Kw
            sum_m2 += float(np.sum(Mr * Mr))
            cross += float(np.sum(Kw * (self._g @ Kw)))
        e2_sq = max(0.0, sum_m2 - 2.0 * cross + self.G2)
        return math.sqrt(e2_sq)

    def h1_prime(self, w: np.ndarray | None = None, h2: np.ndarray | None = None) -> np.ndarray:
        if self.oei is None or self.tei is None:
            raise ValueError("h1_prime needs oei/tei/S")
        ww = self.w if w is None else np.asarray(w, dtype=np.float64)
        hh = self.h2_i if h2 is None else np.asarray(h2, dtype=np.float64)
        h1_thc = self.oei - 0.5 * np.einsum("prrq->pq", self.tei)
        h1_base = h1_thc - 0.5 * self.electrons * self.S + self.beta_1 * np.eye(self.N)
        w_big = hh - ww.sum(axis=1)
        coef = np.einsum("rc,rbc->rb", w_big, ww)
        uf = self.u_rb.reshape(-1, self.N)
        h1p = h1_base - (uf * coef.reshape(-1, 1)).T @ uf
        return 0.5 * (h1p + h1p.T)

    def error_1(self, w: np.ndarray | None = None, h2: np.ndarray | None = None) -> float:
        h1p = self.h1_prime(w, h2)
        evals, evecs = np.linalg.eigh(h1p)
        ov = np.abs(self.vrows @ evecs)
        from scipy.optimize import linear_sum_assignment

        ri, ci = linear_sum_assignment(-ov)
        lam = np.empty_like(evals)
        lam[ri] = evals[ci]
        qrom = np.einsum("j,jp,jq->pq", lam, self.vrows, self.vrows)
        return float(np.linalg.norm(qrom - h1p))

    def evaluate(self, w: np.ndarray | None = None, h2: np.ndarray | None = None) -> dict[str, Any]:
        ww = self.w if w is None else np.asarray(w, dtype=np.float64)
        hh = self.h2_i if h2 is None else np.asarray(h2, dtype=np.float64)
        out: dict[str, Any] = {
            "lambda_h2": self.lambda_h2(ww, hh),
            "error_2": self.error_2(ww),
        }
        if self.oei is not None:
            h1p = self.h1_prime(ww, hh)
            evals = np.linalg.eigvalsh(h1p)
            lam_h1 = float(np.sum(np.abs(evals)))
            sum_evals = float(np.sum(evals))
            w_big = hh - ww.sum(axis=1)
            e_sos = (
                self.ecore
                - self.electrons * self.beta_1
                - (lam_h1 - sum_evals)
                - 0.5 * float(np.sum(w_big * w_big))
            )
            out.update(
                {
                    "lambda_h1": lam_h1,
                    "sum_evals": sum_evals,
                    "sum_w2": float(np.sum(w_big * w_big)),
                    "Lambda": lam_h1 + out["lambda_h2"],
                    "E_SOS": e_sos,
                    "E_gap": (None if self.energy_upper is None else self.energy_upper - e_sos),
                    "error_1": self.error_1(ww, hh),
                }
            )
            if out["E_gap"] is not None:
                out["lambda_eff"] = lambda_eff_at(out["Lambda"], out["E_gap"])
        return out


def gate_margins(metrics: Mapping[str, Any]) -> dict[str, Any]:
    """Distance of every `dfthcsos` acceptance gate from its wall (negative == failing)."""
    out: dict[str, Any] = {}
    for key, ceiling in (("error_1", ERROR_1_MAX), ("error_2", ERROR_2_MAX)):
        val = metrics.get(key)
        out[f"{key}_headroom"] = None if val is None else float(ceiling) - float(val)
    gap = metrics.get("E_gap")
    out["E_gap_headroom"] = None if gap is None else float(gap) - E_GAP_FLOOR
    lam = metrics.get("Lambda")
    out["Lambda_headroom"] = None if lam is None else float(lam) - LAMBDA_FLOOR
    out["Lambda_above_floor_x"] = (
        None if lam is None else float(lam) / LAMBDA_FLOOR
    )
    return out


def h2_collapse_family(model: LambdaModel, alphas: Sequence[float] = (0.0, 0.25, 0.5, 0.75, 1.0)) -> list[dict[str, Any]]:
    """Exact `H2_I = alpha * s` family: the *cheap* `lambda_h2` knob, no circuit change.

    ``lambda_h2`` is quadratic in ``(|w|_1 + |H2_I|)`` while ``error_2`` never
    sees ``H2_I`` at all, so this family moves only two quantities:
    ``lambda_h2`` (down at ``alpha = 0``) and ``E_gap`` (through
    ``W_x = H2_I,x - s_x``).  It is the one `Lambda` lever that needs **no**
    re-optimisation, so its exact effect is fully evaluable offline.
    """
    s = model.w.sum(axis=1)
    rows: list[dict[str, Any]] = []
    base = model.evaluate()
    for a in alphas:
        h2 = float(a) * s
        ev = model.evaluate(model.w, h2)
        rows.append(
            {
                "alpha": float(a),
                "lambda_h2": ev["lambda_h2"],
                "Lambda": ev.get("Lambda"),
                "E_gap": ev.get("E_gap"),
                "lambda_eff": ev.get("lambda_eff"),
                "delta_lambda_eff": (
                    None
                    if ev.get("lambda_eff") is None or base.get("lambda_eff") is None
                    else float(ev["lambda_eff"]) - float(base["lambda_eff"])
                ),
            }
        )
    return rows


def column_one_norm_budget(model: LambdaModel) -> dict[str, Any]:
    """Where `lambda_h2` lives: the per-column one-norm budget ``sum_b |w| + |H2_I|``.

    A `Lambda` campaign must shrink this budget; the report produced here shows
    how concentrated it is (``top_columns_share``) and therefore whether a
    handful of columns can carry the reduction.
    """
    per_col = np.abs(model.w).sum(axis=1) + np.abs(model.h2_i)  # (R, C)
    contrib = 0.25 * per_col**2
    flat = np.sort(contrib.ravel())[::-1]
    total = float(flat.sum())
    share = lambda n: float(flat[:n].sum() / total) if total > 0 else 0.0
    return {
        "lambda_h2_total": total,
        "columns": int(flat.size),
        "max_column_contribution": float(flat[0]) if flat.size else 0.0,
        "top_1_share": share(1),
        "top_10_share": share(10),
        "top_25_share": share(25),
        "top_50_share": share(50),
        "mean_abs_w": float(np.abs(model.w).mean()),
        "frac_exact_zero_w": float(np.mean(model.w == 0.0)),
        "one_norm_w": float(np.abs(model.w).sum()),
        "one_norm_h2": float(np.abs(model.h2_i).sum()),
    }


# --------------------------------------------------------------------------- #
# Reference integrals (only available with the competition bundle)
# --------------------------------------------------------------------------- #
def _ensure_kickmix_importable(vdir: Path) -> None:
    """Put the competition `kickmix` extension on ``sys.path`` before use.

    ``dfthcsos.scoreinfra.circuits`` does ``import kickmix`` at module scope, so
    every entry point into the verifier package needs the simulator importable
    first.  The bundle ships it as ``<verifiers>/../kickmix/kickmix.so``; accept
    that plus the repository's other known locations.  Never raises: callers
    that only need the FCIDUMP-derived numbers work without the simulator.
    """
    import sys

    candidates = [
        vdir.parent / "kickmix",
        vdir / "kickmix",
        Path("downloads/competition/kickmix"),
        Path("competition/kickmix"),
        Path("kickmix"),
    ]
    for cand in candidates:
        try:
            resolved = cand.resolve()
        except OSError:
            continue
        if resolved.is_dir() and str(resolved) not in sys.path:
            sys.path.insert(0, str(resolved))
            break
    try:  # pragma: no cover - depends on the binary bundle being present
        import kickmix  # noqa: F401
    except Exception:
        pass


def _call_reference_loader(ref_fn: Any, fcidump: Path) -> Any:
    """Call the bundle's ``load_reference`` whatever signature it declares.

    The competition bundle's entry point is ``load_reference(fcidump_path)``
    while the test double (and older bundles) expose ``load_reference()`` with
    the FCIDUMP baked in.  Passing the path when the callable accepts an
    argument is the only form that works against both, so introspect first and
    fall back to a bare call only on a *signature* mismatch.
    """
    import inspect

    try:
        sig = inspect.signature(ref_fn)
    except (TypeError, ValueError):  # builtins / C callables
        sig = None
    wants_arg = False
    if sig is not None:
        params = [
            p
            for p in sig.parameters.values()
            if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD, p.VAR_POSITIONAL)
        ]
        required = [p for p in params if p.default is p.empty and p.kind is not p.VAR_POSITIONAL]
        if params and (required or len(params) == 1):
            wants_arg = True
    if wants_arg:
        try:
            return ref_fn(fcidump)
        except TypeError as exc:
            if "argument" not in str(exc):
                raise
    return ref_fn()


def load_reference_integrals(verifiers_dir: Path | str) -> dict[str, Any]:
    """Load the reference integrals the `dfthcsos` verifier scores against.

    Uses the official entry points only (``dfthcsos.verify.load_inputs`` and
    ``load_reference``), then reconstructs ``u`` from the archive's own words so
    the model is the *scored* table rather than a numerical copy of ``U``.

    Returns a dict with any of ``oei``, ``tei``, ``S``, ``ecore``, ``electrons``,
    ``beta_1``, ``energy_upper``, ``U`` and ``tree_edges``.  Raises
    ``FileNotFoundError`` when the bundle (and therefore the 45 MB FCIDUMP) is
    absent, which is the normal case in a code-only checkout.
    """
    vdir = Path(verifiers_dir)
    fcidump = vdir / "dfthcsos" / "FeMoCo76o113e.fcidump"
    if not (vdir / "dfthcsos" / "verify.py").is_file():
        raise FileNotFoundError(f"verifier sources not present under {vdir / 'dfthcsos'}")
    if not fcidump.is_file():
        raise FileNotFoundError(f"reference integrals not present: {fcidump}")
    import sys

    if str(vdir) not in sys.path:
        sys.path.insert(0, str(vdir))
    # `dfthcsos.scoreinfra.circuits` imports `kickmix` at module import time, so
    # the simulator has to be importable *before* `dfthcsos.verify` is pulled in
    # (run 47988793584 still died on `No module named 'kickmix'` for exactly
    # this reason).  Best effort: a code-only checkout has no simulator.
    _ensure_kickmix_importable(vdir)
    from dfthcsos import verify as _verify  # type: ignore

    out: dict[str, Any] = {}
    ref_fn = getattr(_verify, "load_reference", None)
    if not callable(ref_fn):
        raise RuntimeError("dfthcsos.verify.load_reference is unavailable in this bundle")
    ref = _call_reference_loader(ref_fn, fcidump)
    # `ReferenceIntegrals` is bundle-defined; accept dataclass, mapping or attrs.
    def _get(name: str) -> Any:
        if isinstance(ref, dict):
            return ref.get(name)
        return getattr(ref, name, None)

    for key in ("oei", "tei", "S", "ecore", "electrons", "beta_1", "energy_upper"):
        val = _get(key)
        if val is not None:
            out[key] = np.asarray(val) if key in ("oei", "tei", "S") else val
    for alias, key in (("S", "s_overlap"), ("s", "s_overlap")):
        val = _get(alias)
        if val is not None:
            out["S"] = np.asarray(val)
            break
    return out


def load_inputs_object(submission_dir: Path | str, verifiers_dir: Path | str) -> dict[str, Any]:
    """The verifier's own :class:`SubmissionInputs` for a directory, as plain data."""
    vdir = Path(verifiers_dir)
    import sys

    if str(vdir) not in sys.path:
        sys.path.insert(0, str(vdir))
    _ensure_kickmix_importable(vdir)
    from dfthcsos.verify import load_inputs, load_tree_edges  # type: ignore

    d = Path(submission_dir)
    npz_path = d / "submission.npz"
    if not npz_path.is_file():
        raise FileNotFoundError(f"missing {npz_path}")
    inputs = load_inputs(npz_path)
    edges = load_tree_edges(None, d)
    out: dict[str, Any] = {"tree_edges": np.asarray(edges)}
    # `SubmissionInputs` names the overlap `S` (lowercase `s` in some builds) and
    # also carries the reference integrals as ``.ref``.  Both matter: the old
    # key list omitted `S` entirely, which is what made `LambdaModel` fall back
    # to a wrong-shaped array and trip einsum (runs 47992810356, 47995774353).
    for key in (
        "U",
        "W",
        "H2_I",
        "S",
        "s",
        "s_overlap",
        "energy_upper",
        "beta_1",
        "num_vectors",
        "num_orbitals",
        "electrons",
        "ecore",
        "oei",
        "tei",
    ):
        val = getattr(inputs, key, None)
        if val is not None:
            out[key] = val
    ref_obj = getattr(inputs, "ref", None)
    if ref_obj is not None:
        for key in ("oei", "tei", "S", "ecore", "electrons"):
            if key in out:
                continue
            if isinstance(ref_obj, Mapping):
                val = ref_obj.get(key)
            else:
                val = getattr(ref_obj, key, None)
            if val is not None:
                out[key] = val
    w = getattr(inputs, "w", None)
    if w is not None and "W" not in out:
        out["W"] = w
    h2 = getattr(inputs, "h2_i", None)
    if h2 is not None and "H2_I" not in out:
        out["H2_I"] = h2
    return out


# --------------------------------------------------------------------------- #
# Reporting
# --------------------------------------------------------------------------- #
def model_from_archive(
    submission_dir: Path | str,
    verifiers_dir: Path | str,
    *,
    u: np.ndarray,
    w: np.ndarray,
    h2_i: np.ndarray,
) -> "LambdaModel":
    """Build the model from *the archive's own* verifier inputs plus the reference integrals.

    The reference FCIDUMP supplies ``oei``/``tei``/``ecore``/``electrons`` only.
    ``S`` (the overlap), ``beta_1`` (the identity shift) and ``energy_upper`` are
    **archive** quantities: the verifier's ``load_inputs(submission.npz)`` reads
    them from the submission itself.  Run 47992810356 died because the earlier
    wiring took ``S`` from the reference (absent) and from ``load_tree_edges``'
    second return value (an edge list), which produced
    ``einstein sum subscripts string contains too many subscripts for operand 0``
    when ``S`` arrived as a length-75 vector.  Resolve each field from the
    verifier inputs first, the reference second, and normalise the shape.
    """
    ref = load_reference_integrals(verifiers_dir)
    n_orb = int(np.asarray(u).shape[1])
    try:
        inputs = load_inputs_object(submission_dir, verifiers_dir)
    except Exception:
        inputs = {}

    def _pick(name: str, default: Any = None) -> Any:
        for src in (inputs, ref):
            val = src.get(name) if isinstance(src, Mapping) else None
            if val is not None:
                return val
        return default

    s_val = _pick("S")
    if s_val is None:
        s_val = _pick("s")
    if s_val is None:
        s_val = _pick("s_overlap")
    if s_val is not None:
        s_arr = np.asarray(s_val, dtype=np.float64)
        # A tree's edge list is (E, 2) ints; the overlap must be (N, N) floats.
        if s_arr.shape != (n_orb, n_orb):
            s_val = None
    else:
        s_val = None

    return LambdaModel(
        u=u,
        w_shape=tuple(np.asarray(w).shape),  # type: ignore[arg-type]
        w=w,
        h2_i=h2_i,
        oei=ref.get("oei"),
        tei=ref.get("tei"),
        s_overlap=s_val,
        beta_1=float(_pick("beta_1", 0.0) or 0.0),
        electrons=int(_pick("electrons", 0) or 0),
        ecore=float(_pick("ecore", 0.0) or 0.0),
        energy_upper=_pick("energy_upper"),
    )


def build_report(
    *,
    record: float = RECORD_GM,
    base_costs: Mapping[str, float] | None = None,
) -> dict[str, Any]:
    costs = dict(base_costs or FRONTIER_COSTS)
    current_gm = gm_score(costs)
    mult = required_cost_product_multiplier(record, current_gm)
    try:
        lam_needed, margin = record_breaking_lambda(record=record, base_costs=costs)
        reachable = True
    except ValueError as exc:
        lam_needed, margin, reachable = float("nan"), 0.0, False
        err = str(exc)
    report: dict[str, Any] = {
        "record": record,
        "frontier_gm": current_gm,
        "required_cost_product_multiplier": mult,
        "required_single_task_cost_cut_pct": 100.0 * (1.0 - 1.0 / mult),
        "frontier": {
            "Lambda": FRONTIER_LAMBDA,
            "E_gap": FRONTIER_E_GAP,
            "lambda_eff": FRONTIER_LAMBDA_EFF,
            "T_total": FRONTIER_T_TOTAL,
            "Q_total": FRONTIER_Q_TOTAL,
            "cost": FRONTIER_COST,
            "Lambda_over_floor": FRONTIER_LAMBDA / LAMBDA_FLOOR,
        },
        "lambda_lever": {
            "reachable_alone": reachable,
            "lambda_total_required": lam_needed,
            "gm_margin": margin,
            "lambda_eff_required": lambda_eff_at(lam_needed) if reachable else float("nan"),
            "reduction_factor_required": (FRONTIER_LAMBDA / lam_needed) if reachable else float("nan"),
        },
        "other_single_levers": {
            "invsqrt_Q36_to": 36.0 / mult,
            "invsqrt_C_to": (1433.2505200833618 + 4.499895876616269 / 4.0 + 33 * (0.56 * math.log2(1.0 / (math.pi * 58803290 / 2.0**64 / 33.0)) + 5.3) / 4.0) / mult,
            "dqi_Q900_to": 900.0 / math.sqrt(mult),
            "dqi_Q900_to_ancillas": 900.0 / math.sqrt(mult) - 840.0,
            "dqi_T_to": 316115.873359375 / mult,
            "dfthcsos_TxQ_to": FRONTIER_T_TOTAL * FRONTIER_Q_TOTAL / mult,
        },
        "table": lambda_lever_table(record=record, base_costs=costs),
    }
    if not reachable:
        report["lambda_lever"]["reason"] = err
    return report


def render_markdown(report: Mapping[str, Any]) -> str:
    f = report["frontier"]
    lv = report["lambda_lever"]
    others = report["other_single_levers"]
    lines = [
        "# The `Lambda` lever: the largest unexplored path to 35.60678",
        "",
        "Generated by `python -m vqcc.lambda_frontier --markdown`.",
        "",
        "## 1. What the record costs",
        "",
        f"- Frontier GM: **`{report['frontier_gm']:.5f}`** -> record **`{report['record']:.5f}`**",
        f"- Required cost-product shrink: **`x{report['required_cost_product_multiplier']:.4f}`** "
        f"(**`-{report['required_single_task_cost_cut_pct']:.2f}%`** on a single task, "
        "or `-5.55%` on all three)",
        "",
        "## 2. The `dfthcsos` one-norm is 5.76x its acceptance floor",
        "",
        "| Quantity | Value | Gate | Headroom |",
        "| :--- | ---: | ---: | ---: |",
        f"| `Lambda` | `{f['Lambda']:.3f}` | `> 49.0` | **`x{f['Lambda_over_floor']:.2f}` the floor** |",
        f"| `E_gap` | `{f['E_gap']:.6f}` | `> 3.914898` | `0` (on the wall) |",
        f"| `lambda_eff` | `{f['lambda_eff']:.4f}` | - | - |",
        f"| `T_total * Q_total` | `{f['T_total'] * f['Q_total']:,.0f}` | - | - |",
        "",
        "Every *other* `dfthcsos` gate is saturated; `Lambda` is the only one with",
        "an order-of-magnitude of slack. Because `lambda_eff = sqrt(E_gap(2 Lambda - E_gap))`",
        "and the cost is `lambda_eff * T_total * Q_total`, cutting `Lambda` is a",
        "**pure numerical refit** of `W`/`H2_I` — `T_total`, `Q_total` and every ANGLE",
        "circuit stay byte-identical.",
        "",
        "## 3. How much `Lambda` the record needs",
        "",
    ]
    if lv.get("reachable_alone"):
        lines += [
            f"- Required: **`Lambda {f['Lambda']:.2f} -> {lv['lambda_total_required']:.2f}`** "
            f"(`x{lv['reduction_factor_required']:.3f}` reduction, i.e. "
            f"`-{100 * (1 - 1 / lv['reduction_factor_required']):.1f}%`)",
            f"- That is **`lambda_eff {f['lambda_eff']:.3f} -> {lv['lambda_eff_required']:.3f}`** "
            "with `E_gap` at its floor",
            f"- Score margin above the record: **`+{lv['gm_margin']:.5f}`**",
            "",
            "**The `Lambda` lever alone is sufficient for the record.** No other single",
            "lever in this repository's gap analysis is:",
            "",
        ]
    else:
        s = report["other_single_levers"]
        lines += [
            "- Not reachable by `Lambda` alone; see the other levers below.",
            "",
        ]
    lines += [
        "| Single lever | Required value | Feasible? |",
        "| :--- | ---: | :--- |",
        f"| `invsqrt` qubits | `36 -> {others['invsqrt_Q36_to']:.2f}` | **NO** — needs `x` (22 qubits) + clean scratch <= 8 |",
        f"| `invsqrt` Toffoli-equivalents | `1670.2 -> {others['invsqrt_C_to']:.1f}` | **NO** — rotations are only 14.1% of the budget |",
        f"| `dqi` qubits | `900 -> {others['dqi_Q900_to']:.2f}` | **NO** — below the 840 syndrome qubits |",
        f"| `dqi` Toffolis | `316,116 -> {others['dqi_T_to']:,.0f}` | unlikely — a new decoder circuit |",
        f"| `dfthcsos` `T*Q` | `{f['T_total'] * f['Q_total']:,.0f} -> {others['dfthcsos_TxQ_to']:,.0f}` | needs a new loader/factorization |",
        f"| **`dfthcsos` `Lambda`** | **`282.42 -> {lv['lambda_total_required']:.2f}`** | **numerical refit — no circuit change** |",
        "",
        "## 4. Score vs `Lambda`",
        "",
        "| `Lambda` | `lambda_eff` | `dfthcsos` cost | GM | gain | beats 35.60678 |",
        "| ---: | ---: | ---: | ---: | ---: | :--- |",
    ]
    for row in report["table"]:
        lines.append(
            f"| `{row['Lambda']:.1f}` | `{row['lambda_eff']:.3f}` | `{row['dfthcsos_cost']:,.0f}` | "
            f"`{row['gm']:.5f}` | `x{row['gm_gain']:.4f}` | {'**YES**' if row['beats_record'] else 'no'} |"
        )
    lines += [
        "",
        "## 5. What has to be true for a `Lambda` campaign to work",
        "",
        "1. **`E_gap` must stay above `3.914898`.** It is currently `8e-8` above the",
        "   floor, and `E_SOS` moves with `Lambda`, so any `Lambda` cut has to be",
        "   accompanied by an `E_gap` repair (that is what the existing ALM constraints",
        "   in `vqcc.optimizers.dfthcsos_opt.refit_weights_slsqp` enforce).",
        "2. **`error_1 < 0.020` must hold.** `h1_prime` changes nonlinearly in `W`;",
        "   the intrinsic floor of `error_1` over the span of the stored table is the",
        "   quantity to measure before spending a 3-hour Actions build.",
        "3. **`error_2 < 0.020` is `H2_I`-free** — it depends on `W` only, so the",
        "   `H2_I` collapse family is free in `error_2` and can be screened offline.",
        "",
        "The exact evaluator for all three lives in `vqcc.dfth_lambda` and",
        "`vqcc.optimizers.dfthcsos_opt.DFTHCModel`; this module adds the *score*",
        "arithmetic and the reachability test, which is what the gap analyses lacked.",
        "",
    ]
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="dfthcsos Lambda-frontier analysis")
    ap.add_argument("--markdown", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--out", default=None)
    ap.add_argument("--record", type=float, default=RECORD_GM)
    args = ap.parse_args(list(argv) if argv is not None else None)
    report = build_report(record=args.record)
    text = json.dumps(report, indent=2, sort_keys=True) if args.json else render_markdown(report)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
