"""Benchmark III (`dfthcsos`) factorization & ANGLE_k loader optimizer.

Implements:
1. Pure-NumPy/SciPy Gram-precomputed DF-THC evaluator & analytical gradient engine
   (exact match to `dfthcsos/verify.py` without O(N^4) allocation in inner loops).
2. Gram-preserving orthogonal gauge rotation (O(C) per rho, drift < 1e-8) reducing
   two-body LCU one-norm `lambda_h2` while preserving `error_1`, `error_2`, `E_gap`.
3. Smoothed one-norm continuation, constrained L-BFGS-B ALM, and OWL-QN / proximal
   L1 polish on `(W, H2_I)` enforcing 1e-6-safe BLAS-drift refit margins
   (`REFIT_MARGIN_*`: `error_1, error_2 <= 0.019999`, `E_gap >= 3.914899`,
   `Lambda >= 49.0001`).
4. Joint `(U, W, H2_I)` pair-space re-factorization (`refactorize_dfthcsos_compact`)
   targeting 10-bit `selection` (`A = N + R*B <= 1024`) with Givens quantization.
5. Bilinear-ANF `ANGLE_k` loader compiler (`synthesize_anf_table`,
   `build_anf_angle_k_circuit`, `build_anf_angle_k_family`) with exact GF(2)
   linear predictor, shared basis monomials (`W_init <= min(max_temp - 4, 78)`),
   multi-seed plan search (`best_anf_plan`, `ANF_SEED_RESTARTS`), batch-width
   sweep `ANF_J_SWEEP = (1, 2, 3, 4, 5, 6, 7, 8)` (narrow-first per the
   documented mean-loader-T + batch-persistent-qubit metric semantics),
   explicit >= 4 scratch qubit
   reservation (`num_qubits <= 128`), dead-entry alignment (`amp_tol <= 1e-13`),
   and atomic `submission.npz` + `purge_angle_files` staging.
6. Reference-QROM `J` sweep (`_sweep_reference_family`): for fixed words and
   weights `lambda_eff`/errors are invariant across `J`, so candidates are ranked
   by the exact `predict_dfthcsos_cost` mirror of `resource_costs` and only the
   predicted argmin is paid for with an official multi-salt verification.
7. `brot` re-quantization sweep (`requantize_angle_words` + gauge/refit at the
   target precision): coarser word registers cut `2*(N-1)*(2*brot-1)` Givens
   Toffolis and `J*brot` persistence; each candidate must re-satisfy
   `REFIT_MARGIN_*` before its families are re-ranked and verified.
8. `H2_I` one-norm collapse sweep (`collapse_candidates`): `lambda_h2` is
   quadratic in `(|w_x|_1 + |w_Bx|)` while `error_2` never sees `w_B`, so
   scaling / top-column / random-direction candidates for `w_B` attack
   `Lambda` directly; `error_1` and `E_gap` are re-evaluated exactly per
   candidate and only the feasible `lambda_eff` argmin is verified.
"""

from __future__ import annotations

import math
import os
import re
import shutil
import time
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np
from scipy.optimize import linear_sum_assignment, minimize

from vqcc.optimizers import (
    DFTHCSOS_QUBIT_CAP,
    KickmixUnavailableError,
    OptimizerResult,
    cancel_adjacent_self_inverse_lines,
    circuit_to_kmx_lines,
    import_kickmix,
    sha256_file,
)

# Dedicated 1e-6 BLAS-drift-safe targets for newly synthesized/refitted weights
# (strictly tighter than verifier acceptance MARGIN_* in optimizers/__init__.py).
REFIT_MARGIN_ERROR_1_MAX = 0.019999
REFIT_MARGIN_ERROR_2_MAX = 0.019999
REFIT_MARGIN_E_GAP_MIN = 3.914899
REFIT_MARGIN_LAMBDA_MIN = 49.0001

# Loader batch-width sweep: J angle columns per ANGLE_k circuit. Documented
# metric semantics (analysis/METRIC_INTERNALS_2026-12-07.md): `angles_toffoli`
# is the MEAN per-shot loader Toffolis over the ANGLE_k family, and
# `Q_total` includes `angles_persistent = batch_size * brot` plus the family's
# max temporary qubits. Both score factors therefore shrink with SMALLER J,
# so the sweep leads narrow-first; every candidate is word-round-trip verified
# and multi-salt verified before it can replace the incumbent family, and
# infeasible J values raise and are recorded as errors.
ANF_J_SWEEP = (1, 2, 3, 4, 5, 6, 7, 8)

# Independent seeded restarts of the GF(2) basis search per loader batch.
ANF_SEED_RESTARTS = 2

_ANGLE_PATTERN = re.compile(r"^angle_k_(\d+)\.(kmb|kmx)$")

# Joint `(U, W, H2_I)` re-factorization grid: `(target_shape, brot)` pairs, ordered by
# expected product impact `lambda_eff * T_total * Q_total`.
#
# Cost calibration of the public frontier (see analysis/METRIC_INTERNALS_2026-12-07.md):
# `T_total = angles_toffoli + outer + inner + 2 (N - 1) (2 brot - 1)` and
# `Q_total = persistent_qubits + batch_size * brot + max(temporary)`, so each `brot`
# step trades `2 (N - 1)` Toffolis and `batch_size` qubits against the Givens word
# quantization error that pins `error_1`/`error_2` at the 0.020 wall. The frontier runs
# `brot = 7` at `(9, 127, 45)`; `brot = 6` probes a 2.3 % cheaper `T_total` and `brot = 8`
# probes quantization-error relief for the one-norm refit. Warm-startable shapes (those
# sliceable from the incumbent `(R0, B0, C0)`) run first because cold eigen-inits have
# historically been infeasible at the acceptance gates.
REFACTORIZATION_GRID: tuple[tuple[tuple[int, int, int], int], ...] = (
    ((9, 127, 45), 7),  # incumbent shape re-optimization (warm start)
    ((9, 127, 45), 6),  # coarse words: -300 Givens Toffolis, -5 qubits
    ((9, 127, 45), 5),  # coarser words: -600 Givens Toffolis, -10 qubits
    ((9, 127, 45), 4),  # coarsest grid-compatible words: -900 Givens Toffolis, -15 qubits
    ((9, 127, 45), 8),  # finer words: quantization relief for lambda_eff
    ((8, 127, 45), 7),  # lower R at full B (warm start)
    ((9, 114, 45), 7),  # slightly smaller B (warm start)
    ((9, 105, 45), 7),  # legacy compact shapes (10-bit selection)
    ((8, 118, 45), 7),
    ((9, 127, 60), 7),  # larger C: one-norm freedom vs inner-QROAM growth (cold)
    ((10, 114, 50), 7),  # R/C reshuffle (cold)
)


class _DeadlineReached(Exception):
    """Internal control-flow signal when an optimization time budget expires."""


def purge_angle_files(directory: Path | str) -> int:
    """Remove all stale angle_k_* files from a dfthcsos staging directory."""
    d = Path(directory)
    if not d.is_dir():
        return 0
    removed = 0
    for item in list(d.iterdir()):
        if item.is_file() and _ANGLE_PATTERN.match(item.name):
            item.unlink()
            removed += 1
    return removed


def list_angle_files(directory: Path | str) -> list[Path]:
    """Return angle_k_*.kmb or .kmx files sorted numerically by k."""
    d = Path(directory)
    if not d.is_dir():
        return []
    found = [p for p in d.iterdir() if p.is_file() and _ANGLE_PATTERN.match(p.name)]
    found.sort(key=lambda p: int(_ANGLE_PATTERN.match(p.name).group(1)))  # type: ignore[union-attr]
    return found


def decode_angle_words(
    angle_words: np.ndarray,
    tree_edges: np.ndarray,
    brot: int,
) -> tuple[np.ndarray, np.ndarray]:
    """Decode `(A, N-1)` angle words on `tree_edges` into `(vectors[A, N], amplitudes[A, N-1])`."""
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


def build_balanced_tree_edges(num_orbitals: int) -> np.ndarray:
    """Build a balanced binary spanning tree rooted at 0 in parent-before-child order."""
    n = int(num_orbitals)
    if n < 2:
        return np.zeros((0, 2), dtype=np.int64)
    edges: list[tuple[int, int]] = []
    queue = [0]
    next_child = 1
    q_idx = 0
    while next_child < n and q_idx < len(queue):
        parent = queue[q_idx]
        q_idx += 1
        for _ in range(2):
            if next_child >= n:
                break
            edges.append((parent, next_child))
            queue.append(next_child)
            next_child += 1
    return np.asarray(edges, dtype=np.int64)


def encode_u_to_angle_words(
    u_vecs: np.ndarray,
    tree_edges: np.ndarray,
    brot: int,
) -> np.ndarray:
    """Quantize unit vectors `(A, N)` onto `tree_edges` at `brot`-bit precision.

    Uses error-compensated reverse Givens sweeps (leaf-to-root) so each quantized
    rotation angle `theta_q` absorbs residual components of its subtree.
    """
    v = np.array(u_vecs, dtype=np.float64, copy=True)
    norms = np.linalg.norm(v, axis=1, keepdims=True)
    norms = np.where(norms > 0.0, norms, 1.0)
    v /= norms
    edges = np.asarray(tree_edges, dtype=np.int64)
    num_vecs, n_orb = v.shape
    num_angles = n_orb - 1
    if edges.shape != (num_angles, 2):
        raise ValueError(f"tree_edges must have shape ({num_angles}, 2), got {edges.shape}")
    words = np.zeros((num_vecs, num_angles), dtype=np.int64)
    scale = float(1 << (brot - 1))
    mod = 1 << brot
    for idx in range(num_angles - 1, -1, -1):
        p = int(edges[idx, 0])
        c = int(edges[idx, 1])
        theta = np.arctan2(v[:, c], v[:, p])
        w = np.round(theta / np.pi * scale).astype(np.int64) % mod
        words[:, idx] = w
        tq = np.pi * w / scale
        co = np.cos(tq)
        si = np.sin(tq)
        pv = v[:, p].copy()
        cv = v[:, c].copy()
        v[:, p] = co * pv + si * cv
        v[:, c] = -si * pv + co * cv
    return words


def _symmetric_from_lower(lower: np.ndarray, n: int) -> np.ndarray:
    mat = np.zeros((n, n), dtype=np.float32)
    rows, cols = np.tril_indices(n)
    mat[rows, cols] = np.asarray(lower, dtype=np.float32)
    return (mat + mat.T - np.diag(np.diag(mat))).astype(np.float64)


class DFTHCModel:
    """Gram-precomputed DF-THC evaluator & analytical gradient model in pure NumPy."""

    def __init__(
        self,
        *,
        u_all: np.ndarray,
        w_shape: tuple[int, int, int],
        S: np.ndarray,
        beta_1: float,
        oei: np.ndarray,
        tei: np.ndarray,
        electrons: int,
        ecore: float,
        energy_upper: float,
    ) -> None:
        self.R, self.B, self.C = w_shape
        self.N = int(oei.shape[0])
        self.electrons = int(electrons)
        self.ecore = float(ecore)
        self.energy_upper = float(energy_upper)
        self.S = np.asarray(S, dtype=np.float64)
        self.beta_1 = float(beta_1)

        vecs = np.asarray(u_all, dtype=np.float64)
        vecs = vecs / np.linalg.norm(vecs, axis=1, keepdims=True)
        self.vrows = vecs[: self.N]  # (N, N)
        self.u = vecs[self.N :].reshape(self.R, self.B, self.N)  # (R, B, N)

        oei_f = np.asarray(oei, dtype=np.float64)
        tei_f = np.asarray(tei, dtype=np.float64)
        eye_n = np.eye(self.N, dtype=np.float64)

        self.h1_thc = oei_f - 0.5 * np.einsum("prrq->pq", tei_f)
        self.h1_base = (
            self.h1_thc
            - 0.5 * self.electrons * self.S
            + self.beta_1 * eye_n
        )
        self.e_const = self.ecore - self.electrons * self.beta_1

        # Precompute lower-triangle Gram representation for fast error_2 without O(N^4) loop overhead
        tr, tc = np.tril_indices(self.N)
        mult = np.where(tr == tc, 1.0, 2.0)
        sqm = np.sqrt(mult)

        tp = tei_f + 0.5 * (
            np.einsum("pq,rs->pqrs", self.S, eye_n)
            + np.einsum("pq,rs->pqrs", eye_n, self.S)
        )
        g_mat = tp[tr, tc][:, tr, tc] * (sqm[:, None] * sqm[None, :])
        g_mat = 0.5 * (g_mat + g_mat.T)
        self.G2 = float(np.sum(g_mat * g_mat))

        v_mat = (self.u[:, :, tr] * self.u[:, :, tc] * sqm[None, None, :]).reshape(
            self.R * self.B, -1
        )
        self.K = v_mat @ v_mat.T  # (RB, RB)
        vg = v_mat @ g_mat
        hr = np.stack(
            [
                v_mat[r * self.B : (r + 1) * self.B] @ vg[r * self.B : (r + 1) * self.B].T
                for r in range(self.R)
            ]
        )
        self.Hr = 0.5 * (hr + np.swapaxes(hr, 1, 2))  # (R, B, B)

    @classmethod
    def from_verifier_inputs(cls, inputs: Any, u_all: np.ndarray) -> "DFTHCModel":
        """Construct from `dfthcsos.verify.SubmissionInputs` and decoded vectors."""
        ref = inputs.ref
        return cls(
            u_all=u_all,
            w_shape=tuple(inputs.w.shape),  # type: ignore[arg-type]
            S=inputs.S,
            beta_1=inputs.beta_1,
            oei=ref["oei"],
            tei=ref["tei"],
            electrons=int(ref["electrons"]),
            ecore=float(ref["ecore"]),
            energy_upper=float(inputs.energy_upper),
        )

    def evaluate(
        self, w: np.ndarray, h2_i: np.ndarray, *, eps_smooth: float = 0.0
    ) -> dict[str, Any]:
        """Compute exact (or eps-smoothed) DF-THC metrics."""
        R, B, C = self.R, self.B, self.C
        w_f = np.asarray(w, dtype=np.float64)
        h2_f = np.asarray(h2_i, dtype=np.float64)

        # error_2 via Gram blocks
        kw_blocks = [self.K[:, r * B : (r + 1) * B] @ w_f[r] for r in range(R)]
        kw = np.concatenate(kw_blocks, axis=1)  # (RB, RC)
        mm_blocks = [w_f[r].T @ kw[r * B : (r + 1) * B, :] for r in range(R)]
        mmt = np.concatenate(mm_blocks, axis=0)  # (RC, RC)
        cross = sum(float(np.sum(w_f[r] * (self.Hr[r] @ w_f[r]))) for r in range(R))
        e2_sq = max(0.0, float(np.sum(mmt * mmt)) - 2.0 * cross + self.G2)
        error_2 = math.sqrt(e2_sq)

        # h1_prime & error_1
        w_big = h2_f - np.sum(w_f, axis=1)  # (R, C)
        coef = np.einsum("rc,rbc->rb", w_big, w_f)  # (R, B)
        uf = self.u.reshape(-1, self.N)  # (RB, N)
        h1p = self.h1_base - (uf * coef.reshape(-1, 1)).T @ uf
        h1p = 0.5 * (h1p + h1p.T)
        evals, evecs = np.linalg.eigh(h1p)
        overlaps = np.abs(self.vrows @ evecs)
        ri, ci = linear_sum_assignment(-overlaps)
        lam_matched = np.empty_like(evals)
        lam_matched[ri] = evals[ci]
        h1p_qrom = np.einsum("j,jp,jq->pq", lam_matched, self.vrows, self.vrows)
        diff_h1 = h1p_qrom - h1p
        error_1 = float(np.linalg.norm(diff_h1))

        # LCU norms & SOS gap
        if eps_smooth > 0.0:
            aw = np.sqrt(w_f * w_f + eps_smooth * eps_smooth) - eps_smooth
            ah2 = np.sqrt(h2_f * h2_f + eps_smooth * eps_smooth) - eps_smooth
            aev = np.sqrt(evals * evals + eps_smooth * eps_smooth) - eps_smooth
        else:
            aw = np.abs(w_f)
            ah2 = np.abs(h2_f)
            aev = np.abs(evals)

        lam_h1 = float(np.sum(aev))
        lam_h2 = float(0.25 * np.sum(np.square(np.sum(aw, axis=1) + ah2)))
        lam_total = lam_h1 + lam_h2
        e_sos = self.e_const - (lam_h1 - float(np.sum(evals))) - 0.5 * float(np.sum(w_big * w_big))
        e_gap = self.energy_upper - e_sos
        rad = e_gap * (2.0 * lam_total - e_gap)
        gap_in_domain = e_gap > 0.0 and rad > 0.0
        lambda_eff = math.sqrt(rad) if gap_in_domain else float("nan")

        return {
            "error_1": error_1,
            "error_2": error_2,
            "Lambda": lam_total,
            "E_SOS": e_sos,
            "E_gap": e_gap,
            "lambda_eff": lambda_eff,
            "gap_in_domain": gap_in_domain,
            "_h1p": h1p,
            "_evals": evals,
            "_evecs": evecs,
            "_ri": ri,
            "_ci": ci,
            "_diff_h1": diff_h1,
            "_w_big": w_big,
            "_kw": kw,
            "_mmt": mmt,
        }

    def evaluate_with_grads(
        self, w: np.ndarray, h2_i: np.ndarray, *, eps_smooth: float = 1e-6
    ) -> dict[str, Any]:
        """Evaluate metrics and analytical gradients wrt (w, h2_i) using eps-smoothing."""
        R, B, C = self.R, self.B, self.C
        w_f = np.asarray(w, dtype=np.float64)
        h2_f = np.asarray(h2_i, dtype=np.float64)
        res = self.evaluate(w_f, h2_f, eps_smooth=eps_smooth)

        # 1. Gradient of error_2
        e2 = max(res["error_2"], 1e-15)
        kw = res["_kw"]  # (RB, RC)
        mmt = res["_mmt"]  # (RC, RC)
        grad_w_e2 = np.zeros_like(w_f)
        for r in range(R):
            mmt_r = mmt[:, r * C : (r + 1) * C]  # (RC, C)
            term1 = 4.0 * (kw[r * B : (r + 1) * B] @ mmt_r)
            term2 = 4.0 * (self.Hr[r] @ w_f[r])
            grad_w_e2[r] = (term1 - term2) / (2.0 * e2)
        grad_h2_e2 = np.zeros_like(h2_f)

        # 2. Gradient via h1_prime
        evals = res["_evals"]
        evecs = res["_evecs"]
        ri = res["_ri"]
        ci = res["_ci"]
        diff_h1 = res["_diff_h1"]
        e1 = max(res["error_1"], 1e-15)
        w_big = res["_w_big"]

        g_evals_e1 = np.zeros_like(evals)
        for j_idx, k_idx in zip(ri, ci):
            vj = self.vrows[j_idx]
            g_evals_e1[k_idx] += float(vj @ diff_h1 @ vj) / e1
        g_h1p_e1 = (-diff_h1 / e1) + (evecs * g_evals_e1[None, :]) @ evecs.T
        g_h1p_e1 = 0.5 * (g_h1p_e1 + g_h1p_e1.T)

        if eps_smooth > 0.0:
            sign_ev = evals / np.sqrt(evals * evals + eps_smooth * eps_smooth)
        else:
            sign_ev = np.sign(evals)
        g_evals_lam = sign_ev
        g_evals_gap = sign_ev - 1.0
        g_h1p_lam = (evecs * g_evals_lam[None, :]) @ evecs.T
        g_h1p_gap = (evecs * g_evals_gap[None, :]) @ evecs.T

        uf = self.u.reshape(-1, self.N)

        def _backprop_h1p(g_h1p: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
            g_coef = -np.einsum("mp,pq,mq->m", uf, g_h1p, uf).reshape(R, B)
            g_w = g_coef[:, :, None] * w_big[:, None, :]
            g_w_big = np.einsum("rb,rbc->rc", g_coef, w_f)
            g_h2 = g_w_big
            g_w = g_w - g_w_big[:, None, :]
            return g_w, g_h2

        grad_w_e1, grad_h2_e1 = _backprop_h1p(g_h1p_e1)
        gw_l1, gh2_l1 = _backprop_h1p(g_h1p_lam)
        gw_g1, gh2_g1 = _backprop_h1p(g_h1p_gap)

        # 3. Direct gradients of Lambda_2 and E_gap wrt (w, h2_i)
        if eps_smooth > 0.0:
            aw = np.sqrt(w_f * w_f + eps_smooth * eps_smooth) - eps_smooth
            sw = w_f / np.sqrt(w_f * w_f + eps_smooth * eps_smooth)
            ah2 = np.sqrt(h2_f * h2_f + eps_smooth * eps_smooth) - eps_smooth
            sh2 = h2_f / np.sqrt(h2_f * h2_f + eps_smooth * eps_smooth)
        else:
            aw = np.abs(w_f)
            sw = np.sign(w_f)
            ah2 = np.abs(h2_f)
            sh2 = np.sign(h2_f)

        s_rc = np.sum(aw, axis=1) + ah2  # (R, C)
        gw_l2 = 0.5 * s_rc[:, None, :] * sw
        gh2_l2 = 0.5 * s_rc * sh2

        grad_w_lam = gw_l1 + gw_l2
        grad_h2_lam = gh2_l1 + gh2_l2

        grad_h2_gap = gh2_g1 + w_big
        grad_w_gap = gw_g1 - w_big[:, None, :]

        # 4. lambda_eff = sqrt(E_gap * (2 * Lambda - E_gap))
        e_gap = float(res["E_gap"])
        lam_tot = float(res["Lambda"])
        rad = e_gap * (2.0 * lam_tot - e_gap)
        if res["gap_in_domain"] and math.isfinite(rad) and rad > 0.0:
            lam_eff = max(math.sqrt(rad), 1e-12)
            d_eff_d_gap = (lam_tot - e_gap) / lam_eff
            d_eff_d_lam = e_gap / lam_eff
            grad_w_eff = d_eff_d_gap * grad_w_gap + d_eff_d_lam * grad_w_lam
            grad_h2_eff = d_eff_d_gap * grad_h2_gap + d_eff_d_lam * grad_h2_lam
        else:
            grad_w_eff = np.zeros_like(w_f)
            grad_h2_eff = np.zeros_like(h2_f)

        res.update(
            {
                "grad_w_eff": grad_w_eff,
                "grad_h2_eff": grad_h2_eff,
                "grad_w_e1": grad_w_e1,
                "grad_h2_e1": grad_h2_e1,
                "grad_w_e2": grad_w_e2,
                "grad_h2_e2": grad_h2_e2,
                "grad_w_gap": grad_w_gap,
                "grad_h2_gap": grad_h2_gap,
                "grad_w_lam": grad_w_lam,
                "grad_h2_lam": grad_h2_lam,
            }
        )
        return res


def optimize_orthogonal_gauge(
    model: DFTHCModel,
    w_init: np.ndarray,
    h2_init: np.ndarray,
    *,
    max_steps: int = 25,
    lr: float = 0.05,
    drift_tol: float = 1e-8,
    error_1_max: float = REFIT_MARGIN_ERROR_1_MAX,
    error_2_max: float = REFIT_MARGIN_ERROR_2_MAX,
    e_gap_min: float = REFIT_MARGIN_E_GAP_MIN,
    lambda_min: float = REFIT_MARGIN_LAMBDA_MIN,
) -> tuple[np.ndarray, np.ndarray, dict[str, Any]]:
    """Optimize Gram-preserving orthogonal gauge rotations O_rho in O(C) to cut lambda_h2."""
    R, B, C = model.R, model.B, model.C
    w_cur = np.array(w_init, dtype=np.float64, copy=True)
    h2_cur = np.array(h2_init, dtype=np.float64, copy=True)

    base = model.evaluate(w_cur, h2_cur, eps_smooth=0.0)
    best_lam_eff = float(base["lambda_eff"])
    best_w, best_h2 = w_cur.copy(), h2_cur.copy()

    eps_smooth = 1e-5
    for _ in range(max_steps):
        changed = False
        for r in range(R):
            wr = w_cur[r]  # (B, C)
            hr = h2_cur[r]  # (C,)
            sw = wr / np.sqrt(wr * wr + eps_smooth * eps_smooth)
            sh = hr / np.sqrt(hr * hr + eps_smooth * eps_smooth)
            aw = np.sqrt(wr * wr + eps_smooth * eps_smooth) - eps_smooth
            ah = np.sqrt(hr * hr + eps_smooth * eps_smooth) - eps_smooth
            s_c = np.sum(aw, axis=0) + ah  # (C,)
            g_wr = 0.5 * sw * s_c[None, :]
            g_hr = 0.5 * sh * s_c
            euclid = wr.T @ g_wr + np.outer(hr, g_hr)
            skew = euclid - euclid.T
            norm_skew = float(np.linalg.norm(skew))
            if norm_skew < 1e-12:
                continue
            step_skew = skew / norm_skew
            cur_obj = float(0.25 * np.sum(np.square(np.sum(np.abs(wr), axis=0) + np.abs(hr))))
            eye_c = np.eye(C, dtype=np.float64)
            for alpha in (lr, lr * 0.25, lr * 0.05):
                a_mat = 0.5 * alpha * step_skew
                q_orth = np.linalg.solve(eye_c + a_mat, eye_c - a_mat)
                wr_try = wr @ q_orth
                hr_try = hr @ q_orth
                try_obj = float(0.25 * np.sum(np.square(np.sum(np.abs(wr_try), axis=0) + np.abs(hr_try))))
                if try_obj < cur_obj - 1e-11:
                    w_cur[r] = wr_try
                    h2_cur[r] = hr_try
                    changed = True
                    break
        if not changed:
            break

    cand = model.evaluate(w_cur, h2_cur, eps_smooth=0.0)
    e1_drift = abs(float(cand["error_1"]) - float(base["error_1"]))
    e2_drift = abs(float(cand["error_2"]) - float(base["error_2"]))
    gap_drift = abs(float(cand["E_gap"]) - float(base["E_gap"]))
    max_drift = max(e1_drift, e2_drift, gap_drift)

    accepted = (
        max_drift < drift_tol
        and cand["gap_in_domain"]
        and float(cand["lambda_eff"]) < best_lam_eff - 1e-10
        and float(cand["error_1"]) <= error_1_max
        and float(cand["error_2"]) <= error_2_max
        and float(cand["E_gap"]) >= e_gap_min
        and float(cand["Lambda"]) >= lambda_min
    )
    if accepted:
        best_w, best_h2 = w_cur, h2_cur
        best_lam_eff = float(cand["lambda_eff"])

    return best_w, best_h2, {
        "gauge_accepted": accepted,
        "gram_drift": max_drift,
        "lambda_eff_before": float(base["lambda_eff"]),
        "lambda_eff_after": best_lam_eff,
    }


def refit_weights_slsqp(
    model: DFTHCModel,
    w_init: np.ndarray,
    h2_init: np.ndarray,
    *,
    schedule: Sequence[tuple[float, int]] = ((1e-4, 15), (1e-6, 20)),
    owlqn_schedule: Sequence[tuple[float, int]] = ((1e-5, 30), (1e-6, 40), (1e-7, 40)),
    run_owlqn: bool = True,
    error_1_max: float = REFIT_MARGIN_ERROR_1_MAX,
    error_2_max: float = REFIT_MARGIN_ERROR_2_MAX,
    e_gap_min: float = REFIT_MARGIN_E_GAP_MIN,
    lambda_min: float = REFIT_MARGIN_LAMBDA_MIN,
    deadline: float | None = None,
) -> tuple[np.ndarray, np.ndarray, dict[str, Any]]:
    """O(N)-memory L-BFGS-B ALM + OWL-QN proximal L1 polish on `(W, H2_I)`.

    Minimizes `lambda_eff` subject to strict 1e-6-safe inequality gates:
    `error_1 <= error_1_max`, `error_2 <= error_2_max`, `E_gap >= e_gap_min`,
    `Lambda >= lambda_min`, and `E_gap < 2 * Lambda`.
    """
    R, B, C = model.R, model.B, model.C
    n_w = R * B * C

    def pack(w: np.ndarray, h2: np.ndarray) -> np.ndarray:
        return np.concatenate([w.ravel(), h2.ravel()])

    def unpack(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        return x[:n_w].reshape(R, B, C), x[n_w:].reshape(R, C)

    def is_feasible(ev: dict[str, Any]) -> bool:
        return bool(
            ev["gap_in_domain"]
            and math.isfinite(float(ev["lambda_eff"]))
            and float(ev["error_1"]) <= error_1_max
            and float(ev["error_2"]) <= error_2_max
            and float(ev["E_gap"]) >= e_gap_min
            and float(ev["Lambda"]) >= lambda_min
        )

    def _alm_eval(x: np.ndarray, eps_s: float, mu_vec: np.ndarray, rho_val: float) -> tuple[float, np.ndarray, dict[str, Any]]:
        w, h2 = unpack(x)
        v = model.evaluate_with_grads(w, h2, eps_smooth=eps_s)
        c_vals = np.array(
            [
                float(v["error_1"]) - error_1_max,
                float(v["error_2"]) - error_2_max,
                e_gap_min - float(v["E_gap"]),
                lambda_min - float(v["Lambda"]),
                float(v["E_gap"]) - 2.0 * float(v["Lambda"]) + 1e-6,
            ],
            dtype=np.float64,
        )
        c_grads = [
            pack(v["grad_w_e1"], v["grad_h2_e1"]),
            pack(v["grad_w_e2"], v["grad_h2_e2"]),
            -pack(v["grad_w_gap"], v["grad_h2_gap"]),
            -pack(v["grad_w_lam"], v["grad_h2_lam"]),
            pack(v["grad_w_gap"], v["grad_h2_gap"]) - 2.0 * pack(v["grad_w_lam"], v["grad_h2_lam"]),
        ]
        base_f = float(v["lambda_eff"]) if (v["gap_in_domain"] and math.isfinite(float(v["lambda_eff"]))) else 0.0
        grad = pack(v["grad_w_eff"], v["grad_h2_eff"])

        total_f = base_f
        for i in range(5):
            aug = mu_vec[i] + rho_val * c_vals[i]
            if aug > 0.0:
                total_f += 0.5 * (aug * aug - mu_vec[i] * mu_vec[i]) / rho_val
                grad = grad + aug * c_grads[i]
            else:
                total_f -= 0.5 * (mu_vec[i] * mu_vec[i]) / rho_val

        return float(total_f), np.asarray(grad, dtype=np.float64), v

    x_cur = pack(w_init, h2_init)
    base_eval = model.evaluate(w_init, h2_init, eps_smooth=0.0)
    best_x = x_cur.copy()
    best_eff = float(base_eval["lambda_eff"]) if is_feasible(base_eval) else float("inf")

    def _infeas_viol(ev: dict[str, Any]) -> float:
        v0 = max(0.0, float(ev["error_1"]) - error_1_max)
        v1 = max(0.0, float(ev["error_2"]) - error_2_max)
        v2 = max(0.0, e_gap_min - float(ev["E_gap"]))
        v3 = max(0.0, lambda_min - float(ev["Lambda"]))
        v4 = max(0.0, float(ev["E_gap"]) - 2.0 * float(ev["Lambda"]) + 1e-6)
        dom = 0.0 if (ev["gap_in_domain"] and math.isfinite(float(ev["lambda_eff"]))) else 1e3
        return v0 * v0 + v1 * v1 + v2 * v2 + v3 * v3 + v4 * v4 + dom

    best_infeas_x = x_cur.copy()
    best_infeas_viol = _infeas_viol(base_eval)
    best_infeas_ev = base_eval

    def _record_eval(x_cand: np.ndarray, ev: dict[str, Any]) -> bool:
        nonlocal best_eff, best_x, best_infeas_x, best_infeas_viol, best_infeas_ev
        if is_feasible(ev):
            eff_v = float(ev["lambda_eff"])
            if eff_v < best_eff:
                best_eff = eff_v
                best_x = x_cand.copy()
            return True
        viol_v = _infeas_viol(ev)
        # Never regress an already-satisfied error_2 gate when falling back to infeasible best
        e2_regressed = float(base_eval["error_2"]) <= error_2_max and float(ev["error_2"]) > error_2_max
        if (not e2_regressed) and viol_v < best_infeas_viol:
            best_infeas_viol = viol_v
            best_infeas_x = x_cand.copy()
            best_infeas_ev = ev
        return False

    mu = np.zeros(5, dtype=np.float64)
    rho = 1e4

    # Stage A: L-BFGS-B ALM continuation
    for eps_s, maxiter in schedule:
        if deadline is not None and time.monotonic() >= deadline:
            break

        def alm_obj_and_grad(x: np.ndarray, _eps: float = eps_s) -> tuple[float, np.ndarray]:
            f_val, g_val, _ = _alm_eval(x, _eps, mu, rho)
            return f_val, g_val

        res = minimize(
            alm_obj_and_grad,
            x_cur,
            method="L-BFGS-B",
            jac=True,
            options={"maxiter": max(1, int(maxiter)), "maxcor": 10, "ftol": 1e-12, "gtol": 1e-8},
        )
        x_try = res.x
        w_try, h2_try = unpack(x_try)
        exact = model.evaluate(w_try, h2_try, eps_smooth=0.0)

        c_exact = np.array(
            [
                float(exact["error_1"]) - error_1_max,
                float(exact["error_2"]) - error_2_max,
                e_gap_min - float(exact["E_gap"]),
                lambda_min - float(exact["Lambda"]),
                float(exact["E_gap"]) - 2.0 * float(exact["Lambda"]) + 1e-6,
            ],
            dtype=np.float64,
        )
        mu = np.maximum(0.0, mu + rho * c_exact)
        rho = min(1e8, rho * 10.0)

        if _record_eval(x_try, exact):
            x_cur = x_try.copy()
        elif not math.isfinite(best_eff):
            x_cur = x_try.copy()

    # Stage B: OWL-QN / proximal L1 polish using orthant-wise pseudo-gradients
    owlqn_iters = 0
    if run_owlqn and owlqn_schedule:
        x_owl = best_x.copy() if math.isfinite(best_eff) else x_cur.copy()
        m_mem = 10
        for eps_s, maxiter in owlqn_schedule:
            if deadline is not None and time.monotonic() >= deadline:
                break
            s_hist: list[np.ndarray] = []
            y_hist: list[np.ndarray] = []
            f_val, grad, v_info = _alm_eval(x_owl, eps_s, mu, rho)
            # Compute pseudo-gradient with proximal L1 awareness for exact-zero entries
            w_cur_arr, h2_cur_arr = unpack(x_owl)
            aw = np.abs(w_cur_arr)
            ah2 = np.abs(h2_cur_arr)
            s_rc = np.sum(aw, axis=1) + ah2
            e_gap_v = float(v_info["E_gap"])
            lam_tot_v = float(v_info["Lambda"])
            rad_v = e_gap_v * (2.0 * lam_tot_v - e_gap_v)
            if v_info["gap_in_domain"] and math.isfinite(rad_v) and rad_v > 0.0:
                l1_scale = e_gap_v / max(math.sqrt(rad_v), 1e-12)
            else:
                l1_scale = 0.0
            l1_weight = np.concatenate(
                [
                    (0.5 * l1_scale * s_rc)[:, None, :].repeat(B, axis=1).ravel(),
                    (0.5 * l1_scale * s_rc).ravel(),
                ]
            )

            for _ in range(max(1, int(maxiter))):
                if deadline is not None and time.monotonic() >= deadline:
                    break
                owlqn_iters += 1
                # Orthant pseudo-gradient
                pgrad = grad.copy()
                zero_mask = np.abs(x_owl) <= 1e-12
                if np.any(zero_mask):
                    # Subdifferential of |x_i| is [-1, 1] scaled by l1_weight
                    g0 = grad[zero_mask]
                    lw0 = l1_weight[zero_mask]
                    pg0 = np.where(
                        g0 + lw0 < 0.0,
                        g0 + lw0,
                        np.where(g0 - lw0 > 0.0, g0 - lw0, 0.0),
                    )
                    pgrad[zero_mask] = pg0

                if float(np.linalg.norm(pgrad)) < 1e-9:
                    break

                # L-BFGS two-loop recursion on -pgrad
                q = -pgrad
                alphas: list[float] = []
                rhos: list[float] = []
                for s_k, y_k in zip(reversed(s_hist), reversed(y_hist)):
                    sy = float(np.dot(s_k, y_k))
                    if sy <= 1e-20:
                        alphas.append(0.0)
                        rhos.append(0.0)
                        continue
                    rho_k = 1.0 / sy
                    a_k = rho_k * float(np.dot(s_k, q))
                    q = q - a_k * y_k
                    alphas.append(a_k)
                    rhos.append(rho_k)
                if s_hist:
                    s_last, y_last = s_hist[-1], y_hist[-1]
                    yy = float(np.dot(y_last, y_last))
                    gamma = float(np.dot(s_last, y_last)) / yy if yy > 1e-20 else 1.0
                    q = q * gamma
                for s_k, y_k, a_k, rho_k in zip(s_hist, y_hist, reversed(alphas), reversed(rhos)):
                    if rho_k == 0.0:
                        continue
                    b_k = rho_k * float(np.dot(y_k, q))
                    q = q + s_k * (a_k - b_k)

                # Constrain search direction to agree with -pgrad
                d = np.where(q * (-pgrad) > 0.0, q, 0.0)
                if float(np.linalg.norm(d)) < 1e-14:
                    d = -pgrad
                # Determine target orthant xi
                xi = np.where(x_owl != 0.0, np.sign(x_owl), np.sign(-pgrad))
                dir_deriv = float(np.dot(pgrad, d))
                if dir_deriv >= 0.0:
                    d = -pgrad
                    dir_deriv = -float(np.dot(pgrad, pgrad))

                # Backtracking line search with orthant projection
                d_norm = float(np.linalg.norm(d))
                step = 1.0 if s_hist else min(1.0, 0.05 / max(1.0, d_norm))
                accepted_step = False
                x_next = x_owl
                f_next = f_val
                g_next = grad
                v_next = v_info
                for _ls in range(20):
                    x_cand = x_owl + step * d
                    # Project onto orthant xi
                    x_cand = np.where(x_cand * xi > 0.0, x_cand, 0.0)
                    f_cand, g_cand, v_cand = _alm_eval(x_cand, eps_s, mu, rho)
                    if math.isfinite(f_cand) and f_cand <= f_val + 1e-4 * float(np.dot(pgrad, x_cand - x_owl)):
                        x_next, f_next, g_next, v_next = x_cand, f_cand, g_cand, v_cand
                        accepted_step = True
                        break
                    step *= 0.5

                if not accepted_step:
                    break

                s_k = x_next - x_owl
                y_k = g_next - grad
                if float(np.dot(s_k, y_k)) > 1e-20:
                    s_hist.append(s_k)
                    y_hist.append(y_k)
                    if len(s_hist) > m_mem:
                        s_hist.pop(0)
                        y_hist.pop(0)

                x_owl, f_val, grad, v_info = x_next, f_next, g_next, v_next
                # Check exact feasibility and record minimum violation fallback
                w_try, h2_try = unpack(x_owl)
                exact = model.evaluate(w_try, h2_try, eps_smooth=0.0)
                _record_eval(x_owl, exact)

            # Tighten ALM multipliers slightly between OWL-QN stages
            w_o, h2_o = unpack(x_owl)
            ex_o = model.evaluate(w_o, h2_o, eps_smooth=0.0)
            c_o = np.array(
                [
                    float(ex_o["error_1"]) - error_1_max,
                    float(ex_o["error_2"]) - error_2_max,
                    e_gap_min - float(ex_o["E_gap"]),
                    lambda_min - float(ex_o["Lambda"]),
                    float(ex_o["E_gap"]) - 2.0 * float(ex_o["Lambda"]) + 1e-6,
                ],
                dtype=np.float64,
            )
            mu = np.maximum(0.0, mu + rho * c_o)
            rho = min(1e8, rho * 10.0)

    w_best, h2_best = unpack(best_x if math.isfinite(best_eff) else best_infeas_x)
    final_eval = model.evaluate(w_best, h2_best, eps_smooth=0.0)
    return w_best, h2_best, {
        "lambda_eff_before": float(base_eval["lambda_eff"]),
        "lambda_eff_after": float(final_eval["lambda_eff"]),
        "error_1": float(final_eval["error_1"]),
        "error_2": float(final_eval["error_2"]),
        "E_gap": float(final_eval["E_gap"]),
        "Lambda": float(final_eval["Lambda"]),
        "feasible": is_feasible(final_eval),
        "owlqn_iters": owlqn_iters,
    }


def align_dead_angle_words(
    angle_words: np.ndarray,
    tree_edges: np.ndarray,
    brot: int,
    *,
    amp_tol: float = 1e-13,
) -> tuple[np.ndarray, int]:
    """Exploit zero-amplitude (dead) Givens rotations as don't-cares to smooth QROM words.

    Strictly clamps `amp_tol <= 1e-13` so dead-entry alignment never shifts decoded
    amplitudes beyond `1e-13` (protecting tight `E_gap` / `error_1` margins).
    """
    eff_tol = min(float(amp_tol), 1e-13)
    words = np.array(angle_words, dtype=np.int64, copy=True)
    _, amp = decode_angle_words(words, tree_edges, brot)
    dead = amp < eff_tol
    changed = 0
    num_rows, num_cols = words.shape
    for c in range(num_cols):
        for r in range(1, num_rows):
            if dead[r, c] and words[r, c] != words[r - 1, c]:
                words[r, c] = words[r - 1, c]
                changed += 1
    return words, changed


def requantize_angle_words(
    angle_words: np.ndarray,
    tree_edges: np.ndarray,
    *,
    source_brot: int,
    target_brot: int,
) -> np.ndarray:
    """Re-encode `angle_words` from `source_brot` to `target_brot` bits.

    Decodes the table at the source precision (exact inverse of the Givens
    tree) and re-encodes with the same error-compensated reverse sweep as
    `encode_u_to_angle_words`, so the coarser table absorbs each rotation's
    residual into later edges instead of truncating independently.
    """
    if int(target_brot) == int(source_brot):
        return np.array(angle_words, dtype=np.int64, copy=True)
    if not (1 <= int(target_brot) <= 63 and 1 <= int(source_brot) <= 63):
        raise ValueError("brot must be in [1, 63]")
    decoded, _ = decode_angle_words(angle_words, tree_edges, int(source_brot))
    return encode_u_to_angle_words(decoded, tree_edges, int(target_brot))


def predict_dfthcsos_cost(
    lambda_eff: float,
    *,
    angles_toffoli: int | float,
    angles_qubits: int,
    angles_selection: int,
    angles_persistent: int,
    heuristic: Mapping[str, int],
) -> float:
    """`lambda_eff * T_total * Q_total` for an ANGLE family + heuristic costs.

    Mirrors `dfthcsos.scoreinfra.costs_prepare.resource_costs` exactly:
    `T_total = angles_toffoli + heuristic["toffoli"]` (the simulator's mean
    Toffoli-like count over both passes) and
    `Q_total = heuristic_persistent + J*brot + max(heuristic_temp, angles_temp)`
    with `angles_temp = angles_qubits - angles_selection - angles_persistent`.
    Pure arithmetic so the J/brot sweeps can rank candidates before paying for
    an official verification.
    """
    angles_temp = int(angles_qubits) - int(angles_selection) - int(angles_persistent)
    persistent = int(heuristic["persistent_qubits"]) + int(angles_persistent)
    temporary = max(int(heuristic["temporary_qubits"]), angles_temp)
    toffoli = float(angles_toffoli) + int(heuristic["toffoli"])
    qubits = persistent + temporary
    return float(lambda_eff) * toffoli * qubits


def collapse_candidates(
    w_best: np.ndarray,
    h2_best: np.ndarray,
    *,
    scales: Sequence[float] = (0.8, 0.6, 0.4, 0.3, 0.2, 0.1, 0.05, 0.02, 0.0),
    top_ks: Sequence[int] = (1, 2, 4, 8),
    random_fractions: Sequence[float] = (0.5, 0.2, 0.05),
    seed: int = 0,
) -> list[tuple[str, np.ndarray]]:
    """Candidate `H2_I` (= ``w_B``) arrays for the one-norm collapse sweep.

    ``lambda_h2 = 1/4 sum_x (|w_x|_1 + |w_Bx|)^2`` is quadratic in the residual
    one-norm, so shrinking ``w_B`` is the direct lambda lever while ``error_2``
    (which depends only on ``w_b``) stays exactly invariant. Three families,
    ranked with the exact per-column shares ``e_x^2 = (|w_x|_1 + |w_Bx|)^2``:

    - ``scale{s}`` — shrink the incumbent ``w_B`` along its own direction;
    - ``top{k}`` — zero the ``k`` columns with the largest ``e_x^2`` share
      (quadratic concentration: a few columns usually carry most of ``lambda_h2``);
    - ``rand{frac}_{i}`` — random directions at a fraction of ``||w_B||_F``,
      which move ``sum W^2`` (hence ``E_gap``) differently than scaling.
    """
    w = np.asarray(w_best, dtype=np.float64)
    h2 = np.asarray(h2_best, dtype=np.float64)
    if w.ndim != 3 or h2.ndim != 2:
        raise ValueError(f"bad shapes w={w.shape} h2={h2.shape}")
    if w.shape[0] != h2.shape[0] or w.shape[2] != h2.shape[1]:
        raise ValueError(f"w {w.shape} and h2 {h2.shape} disagree on (R, C)")
    out: list[tuple[str, np.ndarray]] = []
    for s in scales:
        s_f = float(s)
        if not (0.0 <= s_f <= 1.0):
            raise ValueError("scales must lie in [0, 1]")
        out.append((f"scale{s_f:g}", h2 * s_f))
    l1 = np.abs(w).sum(axis=1)  # (R, C)
    contrib = np.square(l1 + np.abs(h2))
    flat_order = np.argsort(contrib.ravel())[::-1]
    r_idx, c_idx = np.unravel_index(flat_order, contrib.shape)
    for k in top_ks:
        k_i = int(k)
        if k_i < 1 or k_i > contrib.size:
            continue
        mask = np.zeros_like(h2)
        mask[r_idx[:k_i], c_idx[:k_i]] = 1.0
        out.append((f"top{k_i}", h2 * (1.0 - mask)))
    base_norm = float(np.linalg.norm(h2))
    for frac in random_fractions:
        frac_f = float(frac)
        if frac_f <= 0.0:
            continue
        for i in range(2):
            rng = np.random.default_rng(int(seed) + 1000 * i + int(round(frac_f * 100)))
            direction = rng.standard_normal(h2.shape)
            d_norm = float(np.linalg.norm(direction))
            if d_norm == 0.0:
                continue
            out.append(
                (f"rand{frac_f:g}_{i}", direction * (frac_f * base_norm / d_norm))
            )
    return out


# ---------------------------------------------------------------------------
# Pure-NumPy GF(2) Bilinear-ANF Synthesizer & kickmix.Circuit Compiler
# ---------------------------------------------------------------------------


def _gf2_column_rref_basis(Y: np.ndarray) -> tuple[list[int], list[tuple[int, int]], np.ndarray]:
    """Reduce output matrix `Y` (`A x M`) to independent basis columns via `CX` ops.

    Returns:
        piv_cols: indices of active independent columns in `0..M-1`
        col_ops: list of `(ctrl_bit, target_bit)` invertible `CX` operations
                 such that applying `col_ops` to `Y` clears all non-pivot columns
                 to 0 and optionally sparsifies pivot columns.
        Y_eff: `(A, len(piv_cols))` reduced binary matrix.
    """
    A, M = Y.shape
    W = Y.copy()
    piv_cols: list[int] = []
    # Find GF(2) column basis using row-RREF on W (A x M)
    R_work = W.copy()
    piv_r = 0
    for c in range(M):
        nz = np.nonzero(R_work[piv_r:, c])[0]
        if len(nz) == 0:
            continue
        r = piv_r + int(nz[0])
        if r != piv_r:
            R_work[[piv_r, r]] = R_work[[r, piv_r]]
        mask = R_work[:, c] == 1
        mask[piv_r] = False
        R_work[mask] ^= R_work[piv_r]
        piv_cols.append(c)
        piv_r += 1

    col_ops: list[tuple[int, int]] = []
    # Express each dependent column c not in piv_cols as XOR of piv_cols
    piv_set = set(piv_cols)
    for c in range(M):
        if c in piv_set:
            continue
        # R_work[:len(piv_cols), c] gives exact coefficients in piv_cols!
        for p_idx, pc in enumerate(piv_cols):
            if R_work[p_idx, c]:
                col_ops.append((pc, c))
                W[:, c] ^= W[:, pc]

    # Adjacent-bit sparsification among pivot columns (e.g., bit6 ^= bit5 in FeMoCo)
    for i in range(len(piv_cols)):
        c_i = piv_cols[i]
        w_i = int(W[:, c_i].sum())
        if w_i == 0:
            continue
        best_j = -1
        best_w = w_i
        for j in range(i):
            c_j = piv_cols[j]
            w_xor = int((W[:, c_i] ^ W[:, c_j]).sum())
            if w_xor * 2 < best_w:
                best_w = w_xor
                best_j = c_j
        if best_j >= 0:
            col_ops.append((best_j, c_i))
            W[:, c_i] ^= W[:, best_j]

    # Filter out any pivot column that became all-zero
    active_piv = [c for c in piv_cols if np.any(W[:, c])]
    return active_piv, col_ops, W[:, active_piv].copy()


def _gf2_solve_packed(A_mat: np.ndarray, B_mat: np.ndarray) -> tuple[np.ndarray, int, np.ndarray]:
    """Solve `A_mat @ X = B_mat (mod 2)` using uint64 bit-packed row reduction."""
    n_eq, n_var = A_mat.shape
    n_rhs = B_mat.shape[1]
    if n_eq == 0 or n_rhs == 0:
        return np.zeros((n_var, n_rhs), dtype=np.uint8), 0, B_mat.copy()

    tot_c = n_var + n_rhs
    nw = (tot_c + 63) // 64
    pad = np.zeros((n_eq, nw * 64), dtype=np.uint8)
    pad[:, :n_var] = A_mat
    pad[:, n_var:tot_c] = B_mat
    powers = np.uint64(1) << np.arange(64, dtype=np.uint64)
    M_p = (pad.reshape(n_eq, nw, 64) * powers).sum(axis=2, dtype=np.uint64)

    piv_r = 0
    piv_c: list[tuple[int, int]] = []
    for c in range(n_var):
        w = c >> 6
        bit = np.uint64(1) << np.uint64(c & 63)
        nz = np.nonzero((M_p[piv_r:, w] & bit) != 0)[0]
        if len(nz) == 0:
            continue
        r = piv_r + int(nz[0])
        if r != piv_r:
            M_p[[piv_r, r]] = M_p[[r, piv_r]]
        elim = (M_p[:, w] & bit) != 0
        elim[piv_r] = False
        M_p[elim] ^= M_p[piv_r]
        piv_c.append((piv_r, c))
        piv_r += 1
        if piv_r == n_eq:
            break

    X_out = np.zeros((n_var, n_rhs), dtype=np.uint8)
    for r, c in piv_c:
        for j in range(n_rhs):
            col_idx = n_var + j
            if M_p[r, col_idx >> 6] & (np.uint64(1) << np.uint64(col_idx & 63)):
                X_out[c, j] = 1
    res = ((A_mat @ X_out) & 1) ^ B_mat
    return X_out, piv_r, res


def _gf2_rank_insert(pivots: dict[int, np.ndarray], row_bits: np.ndarray) -> bool:
    """Try inserting a uint64-packed row into an incremental GF(2) echelon basis."""
    row = row_bits.copy()
    while True:
        nz = np.nonzero(row)[0]
        if len(nz) == 0:
            return False
        w = int(nz[0])
        lsb_val = int(row[w]) & (-int(row[w]))
        pos = w * 64 + (lsb_val.bit_length() - 1)
        if pos in pivots:
            row ^= pivots[pos]
        else:
            pivots[pos] = row
            return True


def _pack_vector(vec: np.ndarray) -> np.ndarray:
    A = vec.shape[0]
    nw = (A + 63) // 64
    pad = np.zeros(nw * 64, dtype=np.uint8)
    pad[:A] = vec
    powers = np.uint64(1) << np.arange(64, dtype=np.uint64)
    return (pad.reshape(nw, 64) * powers).sum(axis=1, dtype=np.uint64)


def synthesize_anf_table(
    delta: np.ndarray,
    brot: int,
    *,
    max_temp_qubits: int | None = None,
    seed: int = 0,
) -> dict[str, Any]:
    """Synthesize an exact GF(2) Bilinear-ANF circuit plan for `(A, J)` table `delta`.

    Guarantees:
    - Exact match to `delta[a, j]` for every `a in [0, A - 1]` (don't-care on `[A .. 2^n - 1]`).
    - Explicit reservation of `>= 4` clean scratch qubits (`q_u, q_v, q_prod`, spare).
    - `W_init <= max(0, max_temp_qubits - 4)` shared basis monomials.
    - Total qubits `num_addr_bits + J * brot + W_init + 4 <= DFTHCSOS_QUBIT_CAP` (`128`).
    """
    arr = np.asarray(delta, dtype=np.int64)
    brot_i = int(brot)
    if arr.ndim != 2 or arr.shape[0] < 2:
        raise ValueError(f"delta must have shape (A, J) with A >= 2, got {arr.shape}")
    if not 1 <= brot_i <= 63:
        raise ValueError(f"brot must be in [1, 63], got {brot_i}")
    if np.any(arr < 0) or np.any(arr >= (1 << brot_i)):
        raise ValueError(f"delta entries must lie in [0, 2**{brot_i})")

    A, J = arr.shape
    num_addr_bits = (A - 1).bit_length()
    M = J * brot_i
    avail_temp = (DFTHCSOS_QUBIT_CAP - num_addr_bits - M) if max_temp_qubits is None else int(max_temp_qubits)
    if avail_temp < 4:
        raise ValueError(
            f"Insufficient workspace qubits for ANF scratch reservation: "
            f"num_addr_bits={num_addr_bits}, M={M}, max_temp_qubits={avail_temp} < 4"
        )
    max_basis = max(0, avail_temp - 4)

    # Build binary output truth table Y of shape (A, M)
    Y = np.zeros((A, M), dtype=np.uint8)
    for j in range(J):
        for b in range(brot_i):
            Y[:, j * brot_i + b] = (arr[:, j] >> b) & 1

    # Address bit matrix X (A, n) and augmented X_aug = [1, x_0, ..., x_{n-1}]
    addr = np.arange(A, dtype=np.int64)
    X = np.zeros((A, num_addr_bits), dtype=np.uint8)
    for i in range(num_addr_bits):
        X[:, i] = ((addr >> i) & 1).astype(np.uint8)
    X_aug = np.concatenate([np.ones((A, 1), dtype=np.uint8), X], axis=1)

    # Step 0: Output column basis compression (0 Toffolis)
    active_cols, col_ops, Y_eff = _gf2_column_rref_basis(Y)
    r_eff = len(active_cols)

    # Fast return when delta is identically zero
    if r_eff == 0:
        return {
            "num_vectors": A,
            "num_addr_bits": num_addr_bits,
            "batch_size": J,
            "brot": brot_i,
            "M": M,
            "max_temp_qubits": avail_temp,
            "W_init": 0,
            "num_qubits": num_addr_bits + M,
            "active_cols": [],
            "col_ops": [],
            "linear_phi": np.zeros((1 + num_addr_bits, 0), dtype=np.uint8),
            "basis_defs": [],
            "bilinear_terms": [],
            "n_init_and": 0,
            "n_ccx": 0,
            "total_toffoli_per_pass": 0,
            "exact": True,
        }

    # Stage 1: Exact GF(2) affine/linear predictor on X_aug (CX-only, 0 Toffolis)
    L_x, _, R_1 = _gf2_solve_packed(X_aug, Y_eff)
    # Polish L_x with greedy coordinate descent on non-exact columns to reduce Hamming weight
    for m in range(r_eff):
        if not np.any(R_1[:, m]):
            continue
        cur_col = ((X_aug @ L_x[:, m]) & 1) ^ Y_eff[:, m]
        best_w = int(cur_col.sum())
        for _ in range(2):
            improved = False
            for d_i in range(1 + num_addr_bits):
                cand = cur_col ^ X_aug[:, d_i]
                w_c = int(cand.sum())
                if w_c < best_w:
                    best_w = w_c
                    cur_col = cand
                    L_x[d_i, m] ^= 1
                    improved = True
            if not improved:
                break
        R_1[:, m] = cur_col

    # Check if Stage 1 already solved everything (0 Toffolis!)
    if not np.any(R_1):
        return {
            "num_vectors": A,
            "num_addr_bits": num_addr_bits,
            "batch_size": J,
            "brot": brot_i,
            "M": M,
            "max_temp_qubits": avail_temp,
            "W_init": 0,
            "num_qubits": num_addr_bits + M,
            "active_cols": active_cols,
            "col_ops": col_ops,
            "linear_phi": L_x,
            "basis_defs": [],
            "bilinear_terms": [],
            "n_init_and": 0,
            "n_ccx": 0,
            "total_toffoli_per_pass": 0,
            "exact": True,
        }

    # Stage 2: Build up to W_pool shared basis monomials maximising GF(2) rank of Phi
    rng = np.random.default_rng(seed)
    W_pool = min(max_basis, max(0, A - (1 + num_addr_bits)))
    cols: list[np.ndarray] = [X_aug[:, i].copy() for i in range(1 + num_addr_bits)]
    pivots: dict[int, np.ndarray] = {}
    for c in cols:
        _gf2_rank_insert(pivots, _pack_vector(c))

    basis_defs_pool: list[tuple[np.ndarray, np.ndarray]] = []  # (a_vec, b_vec) over cols[:idx]

    def _add_basis_candidate(a_vec: np.ndarray, b_vec: np.ndarray, vec: np.ndarray) -> bool:
        if _gf2_rank_insert(pivots, _pack_vector(vec)):
            basis_defs_pool.append((a_vec, b_vec))
            cols.append(vec)
            return True
        return False

    # First try pure degree-2 pairs (x_i & x_j): zero CX overhead to construct!
    # Reserve at least half of W_pool (or >= 16 slots when available) for higher-degree
    # mixed affine-quadratic products so Phi * Phi spans full degree up to n.
    deg2_cap = min(W_pool, max(W_pool // 2, W_pool - 24))
    for i in range(1, 1 + num_addr_bits):
        if len(basis_defs_pool) >= deg2_cap:
            break
        for j in range(i + 1, 1 + num_addr_bits):
            if len(basis_defs_pool) >= deg2_cap:
                break
            d_cur = len(cols)
            a_v = np.zeros(d_cur, dtype=np.uint8)
            b_v = np.zeros(d_cur, dtype=np.uint8)
            a_v[i] = 1
            b_v[j] = 1
            _add_basis_candidate(a_v, b_v, cols[i] & cols[j])

    # Fill remaining basis slots up to W_pool with mixed affine-quadratic products increasing rank
    attempts = 0
    while len(basis_defs_pool) < W_pool and attempts < 600:
        attempts += 1
        d_cur = len(cols)
        Phi_cur = np.stack(cols, axis=1)
        a_v = rng.integers(0, 2, size=d_cur, dtype=np.uint8)
        b_v = rng.integers(0, 2, size=d_cur, dtype=np.uint8)
        if not np.any(a_v) or not np.any(b_v):
            continue
        u_cand = (Phi_cur @ a_v) & 1
        v_cand = (Phi_cur @ b_v) & 1
        _add_basis_candidate(a_v, b_v, u_cand & v_cand)

    Phi = np.stack(cols, axis=1)  # (A, D)
    D = Phi.shape[1]

    # Subtract linear projection onto Phi (only on columns not yet zero)
    L_phi, _, R_2 = _gf2_solve_packed(Phi, Y_eff)
    # Wait: if L_x gave fewer Toffolis/zeros on some columns, keep exact zeros from R_2
    # Also check sparse residuals: if R_2 has fewer non-zero rows than A, we solve ONLY on nz_rows!
    # Wait: solving Phi @ L_phi = Y_eff ALREADY zeros out D linearly independent rows of R_2!

    bilinear_terms: list[tuple[np.ndarray, np.ndarray, np.ndarray]] = []

    if np.any(R_2):
        # Stage 3A: Greedy bilinear rank-1 compression when beneficial (especially for sparse/small tables)
        # Check if all-pairs Phi[:, i] & Phi[:, j] finds high-gain shared multi-bit terms
        if A <= 1024 or int(R_2.sum()) < A * r_eff // 4:
            ii, jj = np.triu_indices(D)
            Pairs_f = (Phi[:, ii] & Phi[:, jj]).astype(np.float32)
            n_uv_all = Pairs_f.sum(axis=0)
            for _step in range(min(64, max(8, A // 8))):
                rem_ones = int(R_2.sum())
                if rem_ones == 0:
                    break
                col_sums = Pairs_f.T @ R_2.astype(np.float32)
                gains = np.maximum(0.0, 2.0 * col_sums - n_uv_all[:, None]).sum(axis=1)
                best_p = int(np.argmax(gains))
                if gains[best_p] < max(16.0, 0.06 * rem_ones):
                    break
                i_p, j_p = int(ii[best_p]), int(jj[best_p])
                c_mask = (2.0 * col_sums[best_p] > n_uv_all[best_p]).astype(np.uint8)
                if not np.any(c_mask):
                    break
                if i_p == j_p:
                    # Linear term: fold directly into L_phi with 0 Toffolis
                    L_phi[i_p, c_mask.astype(bool)] ^= 1
                    R_2 ^= np.outer(Phi[:, i_p], c_mask).astype(np.uint8)
                else:
                    a_p = np.zeros(D, dtype=np.uint8)
                    b_p = np.zeros(D, dtype=np.uint8)
                    a_p[i_p] = 1
                    b_p[j_p] = 1
                    uv = Phi[:, i_p] & Phi[:, j_p]
                    bilinear_terms.append((a_p, b_p, c_mask))
                    R_2 ^= np.outer(uv, c_mask).astype(np.uint8)

        # Stage 3B: Exact GF(2) multi-RHS completion on remaining non-zero rows & active columns
        nz_cols = [m for m in range(r_eff) if np.any(R_2[:, m])]
        if nz_cols:
            R_rem = R_2[:, nz_cols].copy()
            # Solving on all A rows of A_sys = [Phi, Phi * v_1, ..., Phi * v_K] guarantees 0 error everywhere
            nz_row_count = int(np.any(R_rem, axis=1).sum())
            k_est = max(1, math.ceil(nz_row_count / max(1, D)))
            k_cols = len(nz_cols)
            for k_try in range(k_est, k_est + 6):
                betas = rng.integers(0, 2, size=(k_try, D), dtype=np.uint8)
                # Ensure non-zero masks
                for kb in range(k_try):
                    if not np.any(betas[kb]):
                        betas[kb, 0] = 1
                V_masks = (Phi @ betas.T) & 1  # (A, k_try)
                blocks = [Phi] + [Phi * V_masks[:, kb : kb + 1] for kb in range(k_try)]
                A_sys = np.concatenate(blocks, axis=1)
                X_sol, _, res_sol = _gf2_solve_packed(A_sys, R_rem)
                if not np.any(res_sol):
                    # Exact solution found! Absorb X_sol[:D] into L_phi[:, nz_cols]
                    L_phi[:, nz_cols] ^= X_sol[:D, :]
                    for kb in range(k_try):
                        A_kb = X_sol[(kb + 1) * D : (kb + 2) * D, :]  # (D, len(nz_cols))
                        if not np.any(A_kb):
                            continue
                        beta_kb = betas[kb].copy()

                        # Option 1: Group identical non-zero columns of A_kb
                        col_groups: dict[bytes, list[int]] = {}
                        for loc_idx, orig_m in enumerate(nz_cols):
                            a_col = A_kb[:, loc_idx]
                            if not np.any(a_col):
                                continue
                            key = a_col.tobytes()
                            col_groups.setdefault(key, []).append(orig_m)
                        unique_terms: list[tuple[np.ndarray, np.ndarray, np.ndarray]] = []
                        for key, m_list in col_groups.items():
                            a_col = np.frombuffer(key, dtype=np.uint8).copy()
                            c_mask = np.zeros(r_eff, dtype=np.uint8)
                            for om in m_list:
                                c_mask[om] = 1
                            unique_terms.append((a_col, beta_kb.copy(), c_mask))

                        # Option 2: Factor A_kb over its GF(2) column basis (linearly dependent cols share 1 CCX)
                        R_kb = A_kb.copy()
                        piv_cols_kb: list[int] = []
                        r_cur = 0
                        for c in range(k_cols):
                            nz_r = np.nonzero(R_kb[r_cur:, c])[0]
                            if len(nz_r) == 0:
                                continue
                            r_piv = r_cur + int(nz_r[0])
                            if r_piv != r_cur:
                                R_kb[[r_cur, r_piv]] = R_kb[[r_piv, r_cur]]
                            elim = R_kb[:, c] == 1
                            elim[r_cur] = False
                            R_kb[elim] ^= R_kb[r_cur]
                            piv_cols_kb.append(c)
                            r_cur += 1

                        basis_terms: list[tuple[np.ndarray, np.ndarray, np.ndarray]] = []
                        if piv_cols_kb:
                            U_basis = A_kb[:, piv_cols_kb]  # (D, r_kb)
                            C_coeff = R_kb[: len(piv_cols_kb), :]  # (r_kb, k_cols)
                            if np.array_equal((U_basis @ C_coeff) & 1, A_kb):
                                for t_idx in range(len(piv_cols_kb)):
                                    a_col = U_basis[:, t_idx].copy()
                                    if not np.any(a_col):
                                        continue
                                    c_mask = np.zeros(r_eff, dtype=np.uint8)
                                    for loc_idx, orig_m in enumerate(nz_cols):
                                        if C_coeff[t_idx, loc_idx]:
                                            c_mask[orig_m] = 1
                                    if np.any(c_mask):
                                        basis_terms.append((a_col, beta_kb.copy(), c_mask))

                        if basis_terms and len(basis_terms) < len(unique_terms):
                            bilinear_terms.extend(basis_terms)
                        else:
                            bilinear_terms.extend(unique_terms)
                    R_2[:, nz_cols] = 0
                    break
            if np.any(R_2):
                raise RuntimeError(
                    f"GF(2) ANF synthesis failed to achieve exactness on A={A}, D={D}"
                )

    # Prune unused basis monomials from Stage 2 (and remap indices cleanly)
    used_mask = np.zeros(D, dtype=bool)
    used_mask[: 1 + num_addr_bits] = True
    for m in range(r_eff):
        used_mask |= L_phi[:, m] != 0
    for a_p, b_p, _ in bilinear_terms:
        used_mask |= (a_p != 0) | (b_p != 0)
    # Propagate dependency backward through basis_defs_pool
    for b_idx in range(len(basis_defs_pool) - 1, -1, -1):
        phi_col = 1 + num_addr_bits + b_idx
        if used_mask[phi_col]:
            a_v, b_v = basis_defs_pool[b_idx]
            used_mask[: len(a_v)] |= (a_v != 0) | (b_v != 0)

    kept_cols = [i for i in range(D) if used_mask[i]]
    old_to_new = {old: new for new, old in enumerate(kept_cols)}
    D_kept = len(kept_cols)

    basis_defs: list[tuple[np.ndarray, np.ndarray]] = []
    for b_idx, (a_v, b_v) in enumerate(basis_defs_pool):
        if not used_mask[1 + num_addr_bits + b_idx]:
            continue
        new_len = old_to_new[1 + num_addr_bits + b_idx]
        a_new = np.zeros(new_len, dtype=np.uint8)
        b_new = np.zeros(new_len, dtype=np.uint8)
        for old_i in range(len(a_v)):
            if a_v[old_i]:
                a_new[old_to_new[old_i]] = 1
            if b_v[old_i]:
                b_new[old_to_new[old_i]] = 1
        basis_defs.append((a_new, b_new))

    L_phi_pruned = L_phi[kept_cols, :]
    terms_pruned: list[tuple[np.ndarray, np.ndarray, np.ndarray]] = []
    for a_p, b_p, c_p in bilinear_terms:
        if np.any(c_p):
            terms_pruned.append((a_p[kept_cols].copy(), b_p[kept_cols].copy(), c_p.copy()))

    W_init = len(basis_defs)
    Phi_pruned = Phi[:, kept_cols]
    assert D_kept == 1 + num_addr_bits + W_init

    # Assert 100% exactness in pure NumPy on all addresses a in [0, A - 1]
    Y_rec_eff = (Phi_pruned @ L_phi_pruned) & 1
    for a_p, b_p, c_p in terms_pruned:
        u_v = (Phi_pruned @ a_p) & 1
        v_v = (Phi_pruned @ b_p) & 1
        Y_rec_eff ^= np.outer(u_v & v_v, c_p).astype(np.uint8)

    Y_rec = np.zeros((A, M), dtype=np.uint8)
    Y_rec[:, active_cols] = Y_rec_eff
    for ctrl_b, tgt_b in reversed(col_ops):
        Y_rec[:, tgt_b] ^= Y_rec[:, ctrl_b]

    if not np.array_equal(Y_rec, Y):
        raise AssertionError("synthesize_anf_table failed 100% NumPy truth-table verification!")

    n_ccx = len(terms_pruned)
    n_init_and = W_init
    total_tof = n_init_and + n_ccx
    n_scratch = 4 if (W_init > 0 or len(terms_pruned) > 0) else 0
    total_qubits = num_addr_bits + M + W_init + n_scratch

    return {
        "num_vectors": A,
        "num_addr_bits": num_addr_bits,
        "batch_size": J,
        "brot": brot_i,
        "M": M,
        "max_temp_qubits": avail_temp,
        "W_init": W_init,
        "n_scratch": n_scratch,
        "num_qubits": total_qubits,
        "active_cols": active_cols,
        "col_ops": col_ops,
        "linear_phi": L_phi_pruned,
        "basis_defs": basis_defs,
        "bilinear_terms": terms_pruned,
        "n_init_and": n_init_and,
        "n_ccx": n_ccx,
        "total_toffoli_per_pass": total_tof,
        "exact": True,
    }


def _emit_linear_to_target(
    builder: Any,
    coeff: np.ndarray,
    phi_qubits: Sequence[Any],
    target: Any,
) -> None:
    """Compute `target ^= coeff[0] ^ sum_{i>=1} coeff[i] * phi_qubits[i-1]`."""
    if int(coeff[0]):
        builder.x(target)
    for idx in range(1, len(coeff)):
        if int(coeff[idx]):
            builder.cx(phi_qubits[idx - 1], target)


def _uncompute_linear_from_target(
    builder: Any,
    coeff: np.ndarray,
    phi_qubits: Sequence[Any],
    target: Any,
) -> None:
    """Exact reverse of `_emit_linear_to_target`."""
    for idx in range(len(coeff) - 1, 0, -1):
        if int(coeff[idx]):
            builder.cx(phi_qubits[idx - 1], target)
    if int(coeff[0]):
        builder.x(target)


def best_anf_plan(
    delta: np.ndarray,
    brot: int,
    *,
    max_temp_qubits: int | None = None,
    seed: int = 0,
    seed_restarts: int = 1,
) -> dict[str, Any]:
    """Multi-seed ``synthesize_anf_table`` search minimising per-loader Toffolis.

    The basis-monomial pool construction is seeded RNG, so different seeds land
    on different (W_init, bilinear-term) decompositions of the same exact table.
    We keep the plan minimising ``(total_toffoli_per_pass, num_qubits)``; the
    seed-0 plan is always among the candidates, so this can never do worse than
    the historical single-seed synthesis.
    """
    best_plan: dict[str, Any] | None = None
    best_key: tuple[int, int] | None = None
    for r in range(max(1, int(seed_restarts))):
        plan = synthesize_anf_table(
            delta, brot, max_temp_qubits=max_temp_qubits, seed=int(seed) + r * 7919
        )
        key = (int(plan["total_toffoli_per_pass"]), int(plan["num_qubits"]))
        if best_key is None or key < best_key:
            best_plan, best_key = plan, key
    assert best_plan is not None
    return best_plan


def build_anf_angle_k_circuit(
    delta: np.ndarray,
    brot: int,
    *,
    kickmix_dir: Path | str | None = None,
    max_temp_qubits: int | None = None,
    seed: int = 0,
    seed_restarts: int = 1,
) -> Any:
    """Build a verified `kickmix.Circuit` implementing `|a>|z> -> |a>|z XOR delta[a]>`."""
    plan = best_anf_plan(
        delta,
        brot,
        max_temp_qubits=max_temp_qubits,
        seed=seed,
        seed_restarts=seed_restarts,
    )
    km = import_kickmix(kickmix_dir)

    n = int(plan["num_addr_bits"])
    J = int(plan["batch_size"])
    brot_i = int(plan["brot"])
    W_init = int(plan["W_init"])
    n_scratch = int(plan["n_scratch"])

    builder = km.CircuitBuilder()
    selection = builder.create_quantum_register(n, "selection")
    word_regs = [builder.create_quantum_register(brot_i, f"word_{j}") for j in range(J)]
    word_qubits = [word_regs[j][b] for j in range(J) for b in range(brot_i)]

    basis_qubits = builder.alloc_qubits(W_init) if W_init > 0 else []
    scratch = builder.alloc_qubits(n_scratch) if n_scratch > 0 else []
    phi_qubits = [selection[i] for i in range(n)] + list(basis_qubits)

    col_ops: list[tuple[int, int]] = plan["col_ops"]
    active_cols: list[int] = plan["active_cols"]
    L_phi: np.ndarray = plan["linear_phi"]
    basis_defs: list[tuple[np.ndarray, np.ndarray]] = plan["basis_defs"]
    bilinear_terms: list[tuple[np.ndarray, np.ndarray, np.ndarray]] = plan["bilinear_terms"]

    # 1. Forward output column basis change on `word` (valid for arbitrary |z>)
    for ctrl_b, tgt_b in col_ops:
        builder.cx(word_qubits[ctrl_b], word_qubits[tgt_b])

    # 2. Stage 2 forward: build shared basis monomials (reserving >= 4 scratch qubits)
    if W_init > 0:
        q_u, q_v = scratch[0], scratch[1]
        for b_idx, (a_v, b_v) in enumerate(basis_defs):
            # Fast path when both factors are single positive qubits
            if int(a_v[0]) == 0 and int(b_v[0]) == 0 and int(a_v.sum()) == 1 and int(b_v.sum()) == 1:
                i_a = int(np.nonzero(a_v)[0][0]) - 1
                i_b = int(np.nonzero(b_v)[0][0]) - 1
                builder.init_and(phi_qubits[i_a], phi_qubits[i_b], basis_qubits[b_idx])
            else:
                _emit_linear_to_target(builder, a_v, phi_qubits, q_u)
                _emit_linear_to_target(builder, b_v, phi_qubits, q_v)
                builder.init_and(q_u, q_v, basis_qubits[b_idx])
                _uncompute_linear_from_target(builder, b_v, phi_qubits, q_v)
                _uncompute_linear_from_target(builder, a_v, phi_qubits, q_u)

    # 3. Stage 1 + Phi linear predictor onto active word qubits
    for m_idx, word_bit in enumerate(active_cols):
        _emit_linear_to_target(builder, L_phi[:, m_idx], phi_qubits, word_qubits[word_bit])

    # 4. Stage 3: Bilinear rank-1 terms u_p * v_p -> c_p (zero-q_prod multi-target CCX)
    if bilinear_terms:
        q_u, q_v = scratch[0], scratch[1]
        for a_p, b_p, c_p in bilinear_terms:
            tgts = [word_qubits[active_cols[m]] for m in np.nonzero(c_p)[0]]
            if not tgts:
                continue
            _emit_linear_to_target(builder, a_p, phi_qubits, q_u)
            _emit_linear_to_target(builder, b_p, phi_qubits, q_v)
            for tgt in tgts[1:]:
                builder.cx(tgts[0], tgt)
            builder.ccx(q_u, q_v, tgts[0])
            for tgt in tgts[1:]:
                builder.cx(tgts[0], tgt)
            _uncompute_linear_from_target(builder, b_p, phi_qubits, q_v)
            _uncompute_linear_from_target(builder, a_p, phi_qubits, q_u)

    # 5. Stage 2 reverse: uncompute shared basis monomials (0 Toffolis via del_and)
    if W_init > 0:
        q_u, q_v = scratch[0], scratch[1]
        for b_idx in range(W_init - 1, -1, -1):
            a_v, b_v = basis_defs[b_idx]
            if int(a_v[0]) == 0 and int(b_v[0]) == 0 and int(a_v.sum()) == 1 and int(b_v.sum()) == 1:
                i_a = int(np.nonzero(a_v)[0][0]) - 1
                i_b = int(np.nonzero(b_v)[0][0]) - 1
                builder.del_and(phi_qubits[i_a], phi_qubits[i_b], basis_qubits[b_idx])
            else:
                _emit_linear_to_target(builder, a_v, phi_qubits, q_u)
                _emit_linear_to_target(builder, b_v, phi_qubits, q_v)
                builder.del_and(q_u, q_v, basis_qubits[b_idx])
                _uncompute_linear_from_target(builder, b_v, phi_qubits, q_v)
                _uncompute_linear_from_target(builder, a_v, phi_qubits, q_u)

    # 6. Reverse output column basis change on `word`
    for ctrl_b, tgt_b in reversed(col_ops):
        builder.cx(word_qubits[ctrl_b], word_qubits[tgt_b])

    circ = builder.finish_circuit()
    if int(circ.num_qubits) > DFTHCSOS_QUBIT_CAP:
        raise ValueError(
            f"build_anf_angle_k_circuit exceeded qubit cap: {circ.num_qubits} > {DFTHCSOS_QUBIT_CAP}"
        )
    return circ


def build_anf_angle_k_family(
    angle_words: np.ndarray,
    brot: int,
    batch_size: int,
    *,
    kickmix_dir: Path | str | None = None,
    seed: int = 0,
    seed_restarts: int = 1,
) -> tuple[Any, ...]:
    """Build all `ceil((N - 1) / batch_size)` Bilinear-ANF `ANGLE_k` circuits."""
    words = np.asarray(angle_words, dtype=np.int64)
    num_vectors, num_angles = words.shape
    J = int(batch_size)
    num_batches = max(1, math.ceil(num_angles / J))
    padded = np.zeros((num_vectors, num_batches * J), dtype=np.int64)
    padded[:, :num_angles] = words
    batches = padded.reshape(num_vectors, num_batches, J).transpose(1, 0, 2)
    deltas = batches.copy()
    deltas[1:] ^= batches[:-1]
    return tuple(
        build_anf_angle_k_circuit(
            deltas[k],
            brot,
            kickmix_dir=kickmix_dir,
            seed=seed + k,
            seed_restarts=seed_restarts,
        )
        for k in range(num_batches)
    )


# ---------------------------------------------------------------------------
# Joint (U, W, H2_I) 10-Bit Re-Factorization (Pure NumPy/SciPy)
# ---------------------------------------------------------------------------


def _solve_w_rc_for_x(
    u_2b: np.ndarray,
    w: np.ndarray,
    h1_base: np.ndarray,
    e_const: float,
    energy_upper: float,
    *,
    w_rc_init: np.ndarray | Sequence[np.ndarray] | None = None,
    e_gap_min: float = REFIT_MARGIN_E_GAP_MIN,
    lambda_min: float = REFIT_MARGIN_LAMBDA_MIN,
    schedule: Sequence[tuple[float, int]] = ((1e-4, 40), (1e-6, 50), (1e-8, 40)),
    deadline: float | None = None,
) -> tuple[np.ndarray, dict[str, Any]]:
    """Optimize `W_rc = H2_I - sum_b W` via L-BFGS-B ALM for fixed `(u_2b, W)`.

    Minimizes `lambda_eff` subject to `E_gap >= e_gap_min`, `Lambda >= lambda_min`,
    and `E_gap <= 2 * Lambda - 1e-6`. Tests both `0` and any provided warm-start(s),
    returning `(H2_I, meta)` where `H2_I = W_rc + sum_b W`.
    """
    w_arr = np.asarray(w, dtype=np.float64)
    R, B, C = w_arr.shape
    u_arr = np.asarray(u_2b, dtype=np.float64).reshape(R * B, -1)
    u_arr = u_arr / np.maximum(np.linalg.norm(u_arr, axis=1, keepdims=True), 1e-12)
    h1_base_f = np.asarray(h1_base, dtype=np.float64)
    e_const_f = float(e_const)
    e_upper_f = float(energy_upper)

    sum_w = np.sum(w_arr, axis=1)  # (R, C)
    abs_w_sum = np.sum(np.abs(w_arr), axis=1)  # (R, C)

    def _eval_w_rc(w_rc_mat: np.ndarray, eps_s: float, with_grad: bool) -> dict[str, Any]:
        coef = np.einsum("rc,rbc->rb", w_rc_mat, w_arr)  # (R, B)
        h1p = h1_base_f - (u_arr * coef.reshape(-1, 1)).T @ u_arr
        h1p = 0.5 * (h1p + h1p.T)
        evals, evecs = np.linalg.eigh(h1p)
        h2_i = w_rc_mat + sum_w

        if eps_s > 0.0:
            aev = np.sqrt(evals * evals + eps_s * eps_s) - eps_s
            ah2 = np.sqrt(h2_i * h2_i + eps_s * eps_s) - eps_s
        else:
            aev = np.abs(evals)
            ah2 = np.abs(h2_i)

        lam_h1 = float(np.sum(aev))
        s_rc = abs_w_sum + ah2
        lam_h2 = float(0.25 * np.sum(np.square(s_rc)))
        lam_tot = lam_h1 + lam_h2
        e_sos = e_const_f - (lam_h1 - float(np.sum(evals))) - 0.5 * float(np.sum(w_rc_mat * w_rc_mat))
        e_gap = e_upper_f - e_sos
        rad = e_gap * (2.0 * lam_tot - e_gap)
        gap_in_domain = e_gap > 0.0 and rad > 0.0
        lam_eff = math.sqrt(rad) if gap_in_domain else float("nan")

        out: dict[str, Any] = {
            "lambda_eff": lam_eff,
            "E_gap": e_gap,
            "Lambda": lam_tot,
            "gap_in_domain": gap_in_domain,
            "h1p": h1p,
            "evecs": evecs,
            "evals": evals,
        }
        if not with_grad:
            return out

        if eps_s > 0.0:
            sign_ev = evals / np.sqrt(evals * evals + eps_s * eps_s)
            sh2 = h2_i / np.sqrt(h2_i * h2_i + eps_s * eps_s)
        else:
            sign_ev = np.sign(evals)
            sh2 = np.sign(h2_i)

        u_proj_sq = np.square(u_arr @ evecs)  # (R*B, N)
        g_coef_l1 = -(u_proj_sq @ sign_ev).reshape(R, B)
        g_coef_g1 = -(u_proj_sq @ (sign_ev - 1.0)).reshape(R, B)
        grad_lam = np.einsum("rb,rbc->rc", g_coef_l1, w_arr) + 0.5 * s_rc * sh2
        grad_gap = np.einsum("rb,rbc->rc", g_coef_g1, w_arr) + w_rc_mat

        if gap_in_domain and math.isfinite(lam_eff):
            le = max(lam_eff, 1e-12)
            grad_eff = ((lam_tot - e_gap) / le) * grad_gap + (e_gap / le) * grad_lam
        else:
            grad_eff = np.zeros((R, C), dtype=np.float64)

        out["grad_lam"] = grad_lam
        out["grad_gap"] = grad_gap
        out["grad_eff"] = grad_eff
        return out

    def _is_feasible(ev: Mapping[str, Any]) -> bool:
        return bool(
            ev["gap_in_domain"]
            and math.isfinite(float(ev["lambda_eff"]))
            and float(ev["E_gap"]) >= e_gap_min
            and float(ev["Lambda"]) >= lambda_min
            and float(ev["E_gap"]) <= 2.0 * float(ev["Lambda"]) - 1e-6
        )

    def _viol(ev: Mapping[str, Any]) -> float:
        c0 = max(0.0, e_gap_min - float(ev["E_gap"]))
        c1 = max(0.0, lambda_min - float(ev["Lambda"]))
        c2 = max(0.0, float(ev["E_gap"]) - 2.0 * float(ev["Lambda"]) + 1e-6)
        return c0 * c0 + c1 * c1 + c2 * c2

    candidates: list[np.ndarray] = [np.zeros((R, C), dtype=np.float64)]
    if w_rc_init is not None:
        if isinstance(w_rc_init, np.ndarray):
            arr = np.asarray(w_rc_init, dtype=np.float64)
            if arr.shape == (R, C) and np.all(np.isfinite(arr)) and not np.allclose(arr, 0.0):
                candidates.append(arr.copy())
        else:
            for item in w_rc_init:
                arr = np.asarray(item, dtype=np.float64)
                if arr.shape == (R, C) and np.all(np.isfinite(arr)) and not np.allclose(arr, 0.0):
                    candidates.append(arr.copy())

    best_w_rc = candidates[0].copy()
    best_ev = _eval_w_rc(best_w_rc, 0.0, False)
    best_feasible = _is_feasible(best_ev)
    best_eff = float(best_ev["lambda_eff"]) if best_feasible else float("inf")
    best_viol = _viol(best_ev)

    def _maybe_update(w_rc_mat: np.ndarray, ev: dict[str, Any]) -> None:
        nonlocal best_w_rc, best_ev, best_feasible, best_eff, best_viol
        feas = _is_feasible(ev)
        viol = _viol(ev)
        eff = float(ev["lambda_eff"]) if feas else float("inf")
        if feas and (not best_feasible or eff < best_eff):
            best_feasible = True
            best_eff = eff
            best_viol = 0.0
            best_w_rc = w_rc_mat.copy()
            best_ev = ev
        elif (not best_feasible) and (viol < best_viol - 1e-12):
            best_viol = viol
            best_w_rc = w_rc_mat.copy()
            best_ev = ev

    for cand_w_rc in candidates:
        ev_c = _eval_w_rc(cand_w_rc, 0.0, False)
        _maybe_update(cand_w_rc, ev_c)

        x_cur = cand_w_rc.ravel().copy()
        mu = np.zeros(3, dtype=np.float64)
        rho = 1e4

        for eps_s, maxiter in schedule:
            if deadline is not None and time.monotonic() >= deadline:
                break

            local_best_f = float("inf")
            local_best_x = x_cur.copy()

            def _alm_obj(x: np.ndarray, _eps: float = eps_s) -> tuple[float, np.ndarray]:
                nonlocal local_best_f, local_best_x
                if deadline is not None and time.monotonic() >= deadline:
                    raise _DeadlineReached()
                w_mat = x.reshape(R, C)
                v = _eval_w_rc(w_mat, _eps, True)
                e_gap_v = float(v["E_gap"])
                lam_v = float(v["Lambda"])
                c_vals = (
                    e_gap_min - e_gap_v,
                    lambda_min - lam_v,
                    e_gap_v - 2.0 * lam_v + 1e-6,
                )
                c_grads = (
                    -v["grad_gap"],
                    -v["grad_lam"],
                    v["grad_gap"] - 2.0 * v["grad_lam"],
                )
                total_f = float(v["lambda_eff"]) if (v["gap_in_domain"] and math.isfinite(float(v["lambda_eff"]))) else 0.0
                grad = v["grad_eff"].copy()
                for i in range(3):
                    aug = mu[i] + rho * c_vals[i]
                    if aug > 0.0:
                        total_f += 0.5 * (aug * aug - mu[i] * mu[i]) / rho
                        grad = grad + aug * c_grads[i]
                    else:
                        total_f -= 0.5 * (mu[i] * mu[i]) / rho
                if math.isfinite(total_f) and total_f < local_best_f:
                    local_best_f = total_f
                    local_best_x = np.array(x, dtype=np.float64, copy=True)
                return float(total_f), grad.ravel()

            try:
                res = minimize(
                    _alm_obj,
                    x_cur,
                    method="L-BFGS-B",
                    jac=True,
                    options={"maxiter": max(1, int(maxiter)), "maxcor": 10, "ftol": 1e-12, "gtol": 1e-8},
                )
                x_try = local_best_x if local_best_f < float(res.fun) else np.asarray(res.x, dtype=np.float64)
            except _DeadlineReached:
                x_try = local_best_x

            w_try = x_try.reshape(R, C)
            exact = _eval_w_rc(w_try, 0.0, False)
            _maybe_update(w_try, exact)

            c_exact = np.array(
                [
                    e_gap_min - float(exact["E_gap"]),
                    lambda_min - float(exact["Lambda"]),
                    float(exact["E_gap"]) - 2.0 * float(exact["Lambda"]) + 1e-6,
                ],
                dtype=np.float64,
            )
            mu = np.maximum(0.0, mu + rho * c_exact)
            rho = min(1e8, rho * 10.0)
            x_cur = x_try.copy()

    return best_w_rc + sum_w, {
        "W_rc": best_w_rc,
        "lambda_eff": float(best_ev["lambda_eff"]),
        "E_gap": float(best_ev["E_gap"]),
        "Lambda": float(best_ev["Lambda"]),
        "feasible": best_feasible,
        "h1p": best_ev["h1p"],
        "evecs": best_ev["evecs"],
    }


def refactorize_dfthcsos_compact(
    *,
    oei: np.ndarray,
    tei: np.ndarray,
    S: np.ndarray,
    beta_1: float,
    electrons: int,
    ecore: float,
    energy_upper: float,
    target_shape: tuple[int, int, int] = (8, 118, 45),
    brot: int = 7,
    u_init: np.ndarray | None = None,
    w_init: np.ndarray | None = None,
    h2_init: np.ndarray | None = None,
    tree_edges: np.ndarray | None = None,
    max_joint_iters: int = 600,
    max_seconds: float | None = None,
) -> dict[str, Any]:
    """Jointly optimize `(U, W, H2_I)` in pair space for compact 10-bit `(R, B, C)` shapes.

    Targets `A = N + R * B <= 1024` (10-bit `selection` register), quantizes Givens
    `angle_words` on `tree_edges` at `brot`, and refits `(W, H2_I)` against
    `REFIT_MARGIN_*` (`1e-6`-safe) on the exact quantized `U`.
    """
    t0 = time.monotonic()
    deadline = (t0 + float(max_seconds)) if max_seconds is not None else None
    joint_deadline = (
        (deadline - min(15.0, 0.15 * float(max_seconds)))
        if (deadline is not None and max_seconds is not None and float(max_seconds) > 5.0)
        else deadline
    )

    R, B, C = (int(target_shape[0]), int(target_shape[1]), int(target_shape[2]))
    oei_f = np.asarray(oei, dtype=np.float64)
    tei_f = np.asarray(tei, dtype=np.float64)
    S_f = np.asarray(S, dtype=np.float64)
    N = int(oei_f.shape[0])
    edges = (
        np.asarray(tree_edges, dtype=np.int64)
        if tree_edges is not None
        else build_balanced_tree_edges(N)
    )

    tr, tc = np.tril_indices(N)
    mult = np.where(tr == tc, 1.0, 2.0)
    sqm = np.sqrt(mult)
    eye_n = np.eye(N, dtype=np.float64)
    h1_thc = oei_f - 0.5 * np.einsum("prrq->pq", tei_f)
    h1_base = h1_thc - 0.5 * float(electrons) * S_f + float(beta_1) * eye_n
    e_const = float(ecore) - float(electrons) * float(beta_1)
    tp = tei_f + 0.5 * (
        np.einsum("pq,rs->pqrs", S_f, eye_n)
        + np.einsum("pq,rs->pqrs", eye_n, S_f)
    )
    n_pairs = len(tr)
    M_sym = tp[tr, tc][:, tr, tc] * (sqm[:, None] * sqm[None, :])
    M_sym = 0.5 * (M_sym + M_sym.T)
    G2 = float(np.sum(M_sym * M_sym))

    evals_m, evecs_m = np.linalg.eigh(M_sym)
    idx_desc = np.argsort(-evals_m)
    evals_m = evals_m[idx_desc]
    evecs_m = evecs_m[:, idx_desc]

    # Truncated eigendecomposition for fast inner pair-space matmuls when N is large
    k_eig = min(n_pairs, max(R * C + 80, min(450, n_pairs)))
    Q_k = evecs_m[:, :k_eig] * np.sqrt(np.maximum(0.0, evals_m[:k_eig]))[None, :]
    G2_k = float(np.sum(np.square(np.maximum(0.0, evals_m[:k_eig]))))

    def _pair_mat(u_arr: np.ndarray) -> np.ndarray:
        return (u_arr[:, :, tr] * u_arr[:, :, tc] * sqm[None, None, :]).reshape(-1, n_pairs)

    def _eval_e2(u_arr: np.ndarray, w_arr: np.ndarray) -> float:
        P = _pair_mat(u_arr)
        X_all = np.concatenate([P[r * B : (r + 1) * B].T @ w_arr[r] for r in range(R)], axis=1)
        XtX = X_all.T @ X_all
        e2_sq = max(0.0, float(np.sum(XtX * XtX) - 2.0 * np.sum(X_all * (M_sym @ X_all)) + G2))
        return math.sqrt(e2_sq)

    # Candidate Initialization 1: M_sym truncated eigendecomposition -> (R, B, C)
    k_rc = min(n_pairs, R * C)
    V_rc = np.zeros((n_pairs, R * C), dtype=np.float64)
    V_rc[:, :k_rc] = evecs_m[:, :k_rc] * np.sqrt(np.maximum(0.0, evals_m[:k_rc]))[None, :]
    # Distribute eigenmodes round-robin across R groups for balanced rank
    U_eig = np.zeros((R, B, N), dtype=np.float64)
    W_eig = np.zeros((R, B, C), dtype=np.float64)
    H2_eig = np.zeros((R, C), dtype=np.float64)
    T_eig_groups: list[np.ndarray] = []
    for r in range(R):
        col_indices = [r + c * R for c in range(C) if (r + c * R) < R * C]
        T_r = np.zeros((n_pairs, C), dtype=np.float64)
        if col_indices:
            T_r[:, : len(col_indices)] = V_rc[:, col_indices]
        T_eig_groups.append(T_r)
        # Extract dominant orbital eigenvectors from the leading symmetric matrices of T_r
        vecs_r: list[np.ndarray] = []
        for c in range(C):
            mat = np.zeros((N, N), dtype=np.float64)
            mat[tr, tc] = T_r[:, c] / sqm
            mat = 0.5 * (mat + mat.T)
            ev_mat, ec_mat = np.linalg.eigh(mat)
            order = np.argsort(-np.abs(ev_mat))
            for idx_e in order[: max(1, math.ceil(B / max(1, C)) + 1)]:
                vecs_r.append(ec_mat[:, idx_e])
                if len(vecs_r) >= B:
                    break
            if len(vecs_r) >= B:
                break
        while len(vecs_r) < B:
            rng_local = np.random.default_rng(1000 + r * 31 + len(vecs_r))
            v_rand = rng_local.normal(size=N)
            vecs_r.append(v_rand / max(np.linalg.norm(v_rand), 1e-12))
        U_eig[r] = np.stack(vecs_r[:B], axis=0)
        U_eig[r] /= np.maximum(np.linalg.norm(U_eig[r], axis=1, keepdims=True), 1e-12)
        Pr = (U_eig[r][:, tr] * U_eig[r][:, tc] * sqm[None, :]).T
        W_eig[r], _, _, _ = np.linalg.lstsq(Pr, T_r, rcond=1e-7)

    H2_eig, _ = _solve_w_rc_for_x(
        U_eig, W_eig, h1_base, e_const, energy_upper, deadline=deadline
    )
    U_best, W_best, H2_best = U_eig, W_eig, H2_eig
    best_e2 = _eval_e2(U_best, W_best)
    T_targets = T_eig_groups
    w_rc_warm_best: np.ndarray | None = H2_eig - np.sum(W_eig, axis=1)

    # Candidate Initialization 2: Highest-contribution slice from existing (u_init, w_init, h2_init)
    if u_init is not None and w_init is not None:
        u_in = np.asarray(u_init, dtype=np.float64)
        w_in = np.asarray(w_init, dtype=np.float64)
        R0, B0, C0 = w_in.shape
        if R0 >= R and B0 >= B and C0 >= C and u_in.shape == (R0, B0, N):
            r_scores = np.sum(w_in * w_in, axis=(1, 2))
            r_idx = np.arange(R) if R0 == R else np.argsort(-r_scores)[:R]
            U_sl = np.zeros((R, B, N), dtype=np.float64)
            W_sl = np.zeros((R, B, C), dtype=np.float64)
            P0 = (u_in[:, :, tr] * u_in[:, :, tc] * sqm[None, None, :]).reshape(-1, n_pairs)
            T_sl_groups: list[np.ndarray] = []
            for ri, r0 in enumerate(r_idx):
                c_scores = np.sum(w_in[r0] * w_in[r0], axis=0)
                c_idx = np.arange(C) if C0 == C else np.argsort(-c_scores)[:C]
                b_scores = np.sum(w_in[r0][:, c_idx] ** 2, axis=1)
                b_idx = np.argsort(-b_scores)[:B]
                U_sl[ri] = u_in[r0][b_idx]
                U_sl[ri] /= np.maximum(np.linalg.norm(U_sl[ri], axis=1, keepdims=True), 1e-12)
                T_r0 = P0[r0 * B0 : (r0 + 1) * B0].T @ w_in[r0]
                if C0 > C:
                    u_svd, s_svd, _ = np.linalg.svd(T_r0, full_matrices=False)
                    T_target = u_svd[:, :C] * s_svd[:C]
                else:
                    T_target = T_r0
                T_sl_groups.append(T_target)
                Pr = (U_sl[ri][:, tr] * U_sl[ri][:, tc] * sqm[None, :]).T
                W_sl[ri], _, _, _ = np.linalg.lstsq(Pr, T_target, rcond=1e-7)
            if h2_init is not None and C0 == C:
                h2_in = np.asarray(h2_init, dtype=np.float64)
                w_rc_warm_sl: np.ndarray | None = h2_in[r_idx] - np.sum(w_in[r_idx], axis=1)
            else:
                # When C0 > C, T_target is SVD-rotated so h2_init[r0][c_idx] is unaligned; solve cleanly from 0
                w_rc_warm_sl = None
            H2_sl, _ = _solve_w_rc_for_x(
                U_sl,
                W_sl,
                h1_base,
                e_const,
                energy_upper,
                w_rc_init=w_rc_warm_sl,
                deadline=deadline,
            )
            e2_sl = _eval_e2(U_sl, W_sl)
            if e2_sl < best_e2:
                U_best, W_best, H2_best = U_sl, W_sl, H2_sl
                best_e2 = e2_sl
                T_targets = T_sl_groups
                w_rc_warm_best = w_rc_warm_sl if w_rc_warm_sl is not None else (H2_sl - np.sum(W_sl, axis=1))

    # Group-wise quadratic warm-up on ||Pr @ Wr - T_r||_F^2 (fast, well-conditioned)
    group_iters = max(10, min(50, max_joint_iters // 3))
    for r in range(R):
        if joint_deadline is not None and time.monotonic() >= joint_deadline:
            break
        T_r = T_targets[r]
        n_ur = B * N
        x0_r = np.concatenate([U_best[r].ravel(), W_best[r].ravel()])
        best_r_val = float("inf")
        best_r_x = x0_r.copy()

        def _obj_r(x: np.ndarray, _T: np.ndarray = T_r) -> tuple[float, np.ndarray]:
            nonlocal best_r_val, best_r_x
            if joint_deadline is not None and time.monotonic() >= joint_deadline:
                raise _DeadlineReached()
            u_raw = x[:n_ur].reshape(B, N)
            w_r = x[n_ur:].reshape(B, C)
            nrm = np.maximum(np.linalg.norm(u_raw, axis=1, keepdims=True), 1e-12)
            u = u_raw / nrm
            p_t = u[:, tr] * u[:, tc] * sqm[None, :]  # (B, n_pairs)
            res_m = p_t.T @ w_r - _T
            loss = float(np.sum(res_m * res_m))
            g_w = p_t @ (2.0 * res_m)
            g_p = (2.0 * res_m) @ w_r.T
            dP_s = g_p.T * sqm[None, :]
            dP_sym = np.zeros((B, N, N), dtype=np.float64)
            dP_sym[:, tr, tc] = dP_s
            dP_sym[:, tc, tr] += dP_s
            g_u = (dP_sym @ u[:, :, None]).squeeze(-1)
            dot = np.sum(g_u * u, axis=1, keepdims=True)
            g_u_raw = (g_u - dot * u) / nrm
            if math.isfinite(loss) and loss < best_r_val:
                best_r_val = loss
                best_r_x = np.array(x, dtype=np.float64, copy=True)
            return loss, np.concatenate([g_u_raw.ravel(), g_w.ravel()])

        try:
            res_r = minimize(
                _obj_r,
                x0_r,
                method="L-BFGS-B",
                jac=True,
                options={"maxiter": group_iters, "maxcor": 8},
            )
            x_r_sol = best_r_x if best_r_val < float(res_r.fun) else np.asarray(res_r.x, dtype=np.float64)
        except _DeadlineReached:
            x_r_sol = best_r_x
        ur_new = x_r_sol[:n_ur].reshape(B, N)
        ur_new /= np.maximum(np.linalg.norm(ur_new, axis=1, keepdims=True), 1e-12)
        U_best[r] = ur_new
        W_best[r] = x_r_sol[n_ur:].reshape(B, C)

    # Global joint (U, W) optimization in pair space minimizing error_2^2 + small L1-smooth reg
    if (joint_deadline is None or time.monotonic() < joint_deadline) and max_joint_iters > 0:
        n_u = R * B * N
        eps_reg = 1e-4
        x0_g = np.concatenate([U_best.ravel(), W_best.ravel()])
        best_g_val = float("inf")
        best_g_x = x0_g.copy()

        def _obj_global(x: np.ndarray) -> tuple[float, np.ndarray]:
            nonlocal best_g_val, best_g_x
            if joint_deadline is not None and time.monotonic() >= joint_deadline:
                raise _DeadlineReached()
            u_raw = x[:n_u].reshape(R, B, N)
            w_arr = x[n_u:].reshape(R, B, C)
            norms = np.maximum(np.linalg.norm(u_raw, axis=2, keepdims=True), 1e-12)
            u_arr = u_raw / norms
            P = _pair_mat(u_arr)
            X_all = np.concatenate([P[r * B : (r + 1) * B].T @ w_arr[r] for r in range(R)], axis=1)
            XtX = X_all.T @ X_all
            if n_pairs <= 256:
                MX = M_sym @ X_all
                e2_sq = max(0.0, float(np.sum(XtX * XtX) - 2.0 * np.sum(X_all * MX) + G2))
            else:
                QtX = Q_k.T @ X_all
                MX = Q_k @ QtX
                e2_sq = max(0.0, float(np.sum(XtX * XtX) - 2.0 * np.sum(QtX * QtX) + G2_k))
            dX = 4.0 * (X_all @ XtX - MX)
            gW = np.stack([P[r * B : (r + 1) * B] @ dX[:, r * C : (r + 1) * C] for r in range(R)], axis=0)
            dP = np.concatenate([w_arr[r] @ dX[:, r * C : (r + 1) * C].T for r in range(R)], axis=0)
            dP_s = dP * sqm[None, :]
            dP_sym = np.zeros((R * B, N, N), dtype=np.float64)
            dP_sym[:, tr, tc] = dP_s
            dP_sym[:, tc, tr] += dP_s
            Uf = u_arr.reshape(-1, N)
            gU = (dP_sym @ Uf[:, :, None]).squeeze(-1)
            dot = np.sum(gU * Uf, axis=1, keepdims=True)
            gU_raw = (gU - dot * Uf) / norms.reshape(-1, 1)
            # Mild smooth L1 penalty on W to discourage bloated two-body norms
            aw = np.sqrt(w_arr * w_arr + eps_reg * eps_reg) - eps_reg
            sw = w_arr / np.sqrt(w_arr * w_arr + eps_reg * eps_reg)
            reg_val = 1e-6 * float(np.sum(aw))
            gW = gW + 1e-6 * sw
            total_val = e2_sq + reg_val
            if math.isfinite(total_val) and total_val < best_g_val:
                best_g_val = total_val
                best_g_x = np.array(x, dtype=np.float64, copy=True)
            return total_val, np.concatenate([gU_raw.ravel(), gW.ravel()])

        try:
            res_g = minimize(
                _obj_global,
                x0_g,
                method="L-BFGS-B",
                jac=True,
                options={"maxiter": int(max_joint_iters), "maxcor": 12, "ftol": 1e-13},
            )
            x_g_sol = best_g_x if best_g_val < float(res_g.fun) else np.asarray(res_g.x, dtype=np.float64)
        except _DeadlineReached:
            x_g_sol = best_g_x
        U_cand = x_g_sol[:n_u].reshape(R, B, N)
        U_cand /= np.maximum(np.linalg.norm(U_cand, axis=2, keepdims=True), 1e-12)
        W_cand = x_g_sol[n_u:].reshape(R, B, C)
        if _eval_e2(U_cand, W_cand) <= _eval_e2(U_best, W_best) + 1e-8:
            U_best, W_best = U_cand, W_cand

    # Optimize W_rc BEFORE brot=7 quantization so h1_prime and H2_best are properly shifted
    w_rc_inits: list[np.ndarray] = [H2_best - np.sum(W_best, axis=1)]
    if w_rc_warm_best is not None:
        w_rc_inits.append(w_rc_warm_best)
    H2_best, w_rc_meta = _solve_w_rc_for_x(
        U_best,
        W_best,
        h1_base,
        e_const,
        energy_upper,
        w_rc_init=w_rc_inits,
        deadline=deadline,
    )
    v_rows = w_rc_meta["evecs"].T
    uf = U_best.reshape(-1, N)

    u_all_cont = np.concatenate([v_rows, uf], axis=0)
    words = encode_u_to_angle_words(u_all_cont, edges, brot)
    u_quant, _ = decode_angle_words(words, edges, brot)

    # Quantization-aware two-body angle-word polish when brot rounding exceeds error_2 budget
    u_2b_q = u_quant[N:].reshape(R, B, N)
    e2_q = _eval_e2(u_2b_q, W_best)
    if e2_q > REFIT_MARGIN_ERROR_2_MAX * 0.9 and (deadline is None or time.monotonic() < deadline):
        mod_w = 1 << int(brot)
        words_2b = words[N:].copy()
        cur_e2_q = e2_q
        if R * B * (N - 1) <= 512:
            # Fast exact single-angle +/-1 coordinate polish for compact/small instances
            for _sweep in range(3):
                if deadline is not None and time.monotonic() >= deadline:
                    break
                improved_sweep = False
                for m_row in range(R * B):
                    for col_a in range(N - 1):
                        orig_val = int(words_2b[m_row, col_a])
                        for delta in (-1, 1):
                            words_2b[m_row, col_a] = (orig_val + delta) % mod_w
                            u_try, _ = decode_angle_words(words_2b, edges, brot)
                            e_try = _eval_e2(u_try.reshape(R, B, N), W_best)
                            if e_try < cur_e2_q - 1e-12:
                                cur_e2_q = e_try
                                orig_val = int(words_2b[m_row, col_a])
                                improved_sweep = True
                            else:
                                words_2b[m_row, col_a] = orig_val
                if not improved_sweep:
                    break
            u_2b_pol, _ = decode_angle_words(words_2b, edges, brot)
            u_2b_pol_r = u_2b_pol.reshape(R, B, N)
            P_cont = _pair_mat(U_best)
            W_pol = W_best.copy()
            for r in range(R):
                T_r_pol = P_cont[r * B : (r + 1) * B].T @ W_best[r]
                Pr_pol = (u_2b_pol_r[r][:, tr] * u_2b_pol_r[r][:, tc] * sqm[None, :]).T
                W_pol[r], _, _, _ = np.linalg.lstsq(Pr_pol, T_r_pol, rcond=1e-7)
            if _eval_e2(u_2b_pol_r, W_pol) < cur_e2_q:
                W_best = W_pol
                cur_e2_q = _eval_e2(u_2b_pol_r, W_best)
        else:
            # Fast Givens-adjoint gradient-guided +/-1 batch flips for large N (e.g. FeMoCo)
            scale_ang = float(1 << (int(brot) - 1))
            for _round in range(6):
                if deadline is not None and time.monotonic() >= deadline:
                    break
                u_cur_2b, _ = decode_angle_words(words_2b, edges, brot)
                u_cur_r = u_cur_2b.reshape(R, B, N)
                P_cur = _pair_mat(u_cur_r)
                X_cur = np.concatenate([P_cur[r * B : (r + 1) * B].T @ W_best[r] for r in range(R)], axis=1)
                XtX_cur = X_cur.T @ X_cur
                MX_cur = M_sym @ X_cur if n_pairs <= 256 else Q_k @ (Q_k.T @ X_cur)
                dX_cur = 4.0 * (X_cur @ XtX_cur - MX_cur)
                dP_cur = np.concatenate([W_best[r] @ dX_cur[:, r * C : (r + 1) * C].T for r in range(R)], axis=0)
                dP_s_cur = dP_cur * sqm[None, :]
                dP_sym_cur = np.zeros((R * B, N, N), dtype=np.float64)
                dP_sym_cur[:, tr, tc] = dP_s_cur
                dP_sym_cur[:, tc, tr] += dP_s_cur
                g_vec = (dP_sym_cur @ u_cur_2b[:, :, None]).squeeze(-1)
                cur_v = u_cur_2b.copy()
                grad_theta = np.zeros((R * B, N - 1), dtype=np.float64)
                ang_all = np.pi * words_2b.astype(np.float64) / scale_ang
                for a_idx in range(N - 2, -1, -1):
                    p_i = int(edges[a_idx, 0])
                    c_i = int(edges[a_idx, 1])
                    grad_theta[:, a_idx] = -g_vec[:, p_i] * cur_v[:, c_i] + g_vec[:, c_i] * cur_v[:, p_i]
                    co = np.cos(ang_all[:, a_idx])
                    si = np.sin(ang_all[:, a_idx])
                    vp = cur_v[:, p_i].copy()
                    vc = cur_v[:, c_i].copy()
                    cur_v[:, p_i] = co * vp + si * vc
                    cur_v[:, c_i] = -si * vp + co * vc
                    gp = g_vec[:, p_i].copy()
                    gc = g_vec[:, c_i].copy()
                    g_vec[:, p_i] = co * gp + si * gc
                    g_vec[:, c_i] = -si * gp + co * gc
                order_g = np.argsort(-np.abs(grad_theta).ravel())
                accepted_round = False
                for k_flip in (1, 4, 16, 64):
                    cand_w = words_2b.copy()
                    flat_w = cand_w.ravel()
                    flat_g = grad_theta.ravel()
                    top_idx = order_g[:k_flip]
                    steps = np.where(flat_g[top_idx] > 0.0, -1, 1)
                    flat_w[top_idx] = (flat_w[top_idx] + steps) % mod_w
                    u_try, _ = decode_angle_words(cand_w, edges, brot)
                    e_try = _eval_e2(u_try.reshape(R, B, N), W_best)
                    if e_try < cur_e2_q - 1e-9:
                        cur_e2_q = e_try
                        words_2b = cand_w
                        accepted_round = True
                if not accepted_round:
                    break
            # Re-fit W in pair space on the polished quantized 2-body vectors
            u_2b_pol, _ = decode_angle_words(words_2b, edges, brot)
            u_2b_pol_r = u_2b_pol.reshape(R, B, N)
            P_cont = _pair_mat(U_best)
            W_pol = W_best.copy()
            for r in range(R):
                T_r_pol = P_cont[r * B : (r + 1) * B].T @ W_best[r]
                Pr_pol = (u_2b_pol_r[r][:, tr] * u_2b_pol_r[r][:, tc] * sqm[None, :]).T
                W_pol[r], _, _, _ = np.linalg.lstsq(Pr_pol, T_r_pol, rcond=1e-7)
            if _eval_e2(u_2b_pol_r, W_pol) < cur_e2_q:
                W_best = W_pol
                cur_e2_q = _eval_e2(u_2b_pol_r, W_best)
        words[N:] = words_2b
        u_quant, _ = decode_angle_words(words, edges, brot)

    # Refit (W, H2_I) against REFIT_MARGIN_* on the exact quantized U!
    model = DFTHCModel(
        u_all=u_quant,
        w_shape=(R, B, C),
        S=S_f,
        beta_1=beta_1,
        oei=oei_f,
        tei=tei_f,
        electrons=electrons,
        ecore=ecore,
        energy_upper=energy_upper,
    )
    H2_q, _ = _solve_w_rc_for_x(
        model.u,
        W_best,
        model.h1_base,
        model.e_const,
        model.energy_upper,
        w_rc_init=H2_best - np.sum(W_best, axis=1),
        deadline=deadline,
    )
    W_ref, H2_ref, _ = optimize_orthogonal_gauge(model, W_best, H2_q)
    W_ref, H2_ref, refit_meta = refit_weights_slsqp(
        model,
        W_ref,
        H2_ref,
        schedule=((1e-4, 25), (1e-6, 30)),
        owlqn_schedule=((1e-5, 25), (1e-6, 30), (1e-7, 30)),
        deadline=deadline,
    )

    # Re-align one-body eigenvectors to final h1_prime and re-quantize only rows 0..N-1
    final_eval = model.evaluate(W_ref, H2_ref, eps_smooth=0.0)
    v_rows_new = final_eval["_evecs"].T
    words[:N] = encode_u_to_angle_words(v_rows_new, edges, brot)
    u_quant_final, _ = decode_angle_words(words, edges, brot)
    model_final = DFTHCModel(
        u_all=u_quant_final,
        w_shape=(R, B, C),
        S=S_f,
        beta_1=beta_1,
        oei=oei_f,
        tei=tei_f,
        electrons=electrons,
        ecore=ecore,
        energy_upper=energy_upper,
    )
    eval_final = model_final.evaluate(W_ref, H2_ref, eps_smooth=0.0)
    needs_followup = (
        not eval_final["gap_in_domain"]
        or not math.isfinite(float(eval_final["lambda_eff"]))
        or float(eval_final["error_1"]) > REFIT_MARGIN_ERROR_1_MAX
        or float(eval_final["error_2"]) > REFIT_MARGIN_ERROR_2_MAX
        or float(eval_final["E_gap"]) < REFIT_MARGIN_E_GAP_MIN
        or float(eval_final["Lambda"]) < REFIT_MARGIN_LAMBDA_MIN
    )
    if needs_followup and (deadline is None or time.monotonic() < deadline):
        W_ref, H2_ref, refit_meta = refit_weights_slsqp(
            model_final,
            W_ref,
            H2_ref,
            schedule=((1e-5, 25), (1e-6, 25)),
            owlqn_schedule=((1e-6, 25), (1e-7, 25)),
            deadline=deadline,
        )
        eval_final = model_final.evaluate(W_ref, H2_ref, eps_smooth=0.0)

    u_two_body_quant = u_quant_final[N:].reshape(R, B, N)
    feasible = bool(
        eval_final["gap_in_domain"]
        and math.isfinite(float(eval_final["lambda_eff"]))
        and float(eval_final["error_1"]) <= REFIT_MARGIN_ERROR_1_MAX
        and float(eval_final["error_2"]) <= REFIT_MARGIN_ERROR_2_MAX
        and float(eval_final["E_gap"]) >= REFIT_MARGIN_E_GAP_MIN
        and float(eval_final["Lambda"]) >= REFIT_MARGIN_LAMBDA_MIN
    )
    return {
        "U": u_two_body_quant,
        "W": W_ref,
        "H2_I": H2_ref,
        "tree_edges": edges,
        "angle_words": words,
        "brot": int(brot),
        "shape": (R, B, C),
        "num_vectors": N + R * B,
        "feasible": feasible,
        "metrics": {
            "error_1": float(eval_final["error_1"]),
            "error_2": float(eval_final["error_2"]),
            "Lambda": float(eval_final["Lambda"]),
            "E_gap": float(eval_final["E_gap"]),
            "lambda_eff": float(eval_final["lambda_eff"]),
            "gap_in_domain": bool(eval_final["gap_in_domain"]),
        },
        "refit": refit_meta,
    }


# ---------------------------------------------------------------------------
# Atomic Staging & End-to-End Optimizer
# ---------------------------------------------------------------------------


def _write_npz_atomic(npz_path: Path, payload: Mapping[str, np.ndarray]) -> None:
    tmp_npz = npz_path.with_suffix(".opt.npz")
    np.savez(tmp_npz, **payload)
    os.replace(tmp_npz, npz_path)


def _copy_dfthcsos_dir(src: Path, dst: Path) -> None:
    dst.mkdir(parents=True, exist_ok=True)
    purge_angle_files(dst)
    for p in list_angle_files(src):
        shutil.copy2(p, dst / p.name)
    if (src / "submission.npz").is_file():
        shutil.copy2(src / "submission.npz", dst / "submission.npz")


def _verify_all_salts(
    verifier_runner: Any,
    cand_dir: Path,
    verify_salts: Sequence[str],
) -> tuple[bool, float | None, dict[str, Any] | None]:
    worst_c: float | None = None
    last_res: dict[str, Any] | None = None
    for salt in verify_salts:
        res = verifier_runner.verify_dfthcsos(cand_dir, salt=salt, strict_margins=True)
        last_res = res
        if res["status"] != "PASS" or res["cost"] is None:
            return False, None, res
        c_val = float(res["cost"])
        worst_c = c_val if worst_c is None else max(worst_c, c_val)
    return (worst_c is not None), worst_c, last_res


def optimize_dfthcsos(
    input_dir: Path | str,
    output_dir: Path | str,
    *,
    verifier_runner: Any | None = None,
    kickmix_dir: Path | str | None = None,
    verifiers_dir: Path | str | None = None,
    verify_salts: Sequence[str] = ("",),
    run_gauge: bool = True,
    run_refit: bool = True,
    run_loader_cleanup: bool = True,
    run_compact_refactor: bool = True,
    run_anf_compiler: bool = True,
    run_loader_jsweep: bool = True,
    run_brot_sweep: bool = True,
    run_collapse_sweep: bool = True,
    brot_candidates: Sequence[int] = (6, 5),
    jsweep_js: Sequence[int] = (2, 3, 4, 6, 8),
    max_seconds: float | None = None,
    baseline_cost: float | None = None,
) -> OptimizerResult:
    """Optimize a dfthcsos submission directory (`submission.npz` + `angle_k_*`).

    Always calls `purge_angle_files(output_dir)` before writing any `angle_k_*`
    family and updates `U`, `W`, `H2_I`, `tree_edges`, and `angle_words`
    atomically in `submission.npz` (`allow_pickle=False`).
    """
    t_start = time.monotonic()
    deadline = (t_start + float(max_seconds)) if max_seconds is not None else None

    in_d = Path(input_dir).resolve()
    out_d = Path(output_dir).resolve()
    if not (in_d / "submission.npz").is_file():
        raise FileNotFoundError(f"dfthcsos submission.npz not found in {in_d}")

    out_d.mkdir(parents=True, exist_ok=True)
    if out_d != in_d:
        _copy_dfthcsos_dir(in_d, out_d)

    # Only verify baseline when baseline_cost is not supplied by caller
    if baseline_cost is None and verifier_runner is not None:
        base_v = verifier_runner.verify_dfthcsos(
            in_d, salt=verify_salts[0] if verify_salts else "", strict_margins=True
        )
        if base_v["status"] == "PASS" and base_v["cost"] is not None:
            baseline_cost = float(base_v["cost"])

    best_cost: float | None = baseline_cost
    best_snapshot_dir = out_d.parent / f"._{out_d.name}_best_snapshot"
    if best_snapshot_dir.exists():
        shutil.rmtree(best_snapshot_dir, ignore_errors=True)
    _copy_dfthcsos_dir(out_d, best_snapshot_dir)

    loader_info: dict[str, Any] = {"gates_cancelled": 0, "max_qubits": 0}
    weight_info: dict[str, Any] = {"status": "skipped"}
    compact_info: dict[str, Any] = {"status": "skipped"}
    anf_info: dict[str, Any] = {"status": "skipped"}
    jsweep_info: dict[str, Any] = {"status": "skipped"}
    brot_info: dict[str, Any] = {"status": "skipped"}
    collapse_info: dict[str, Any] = {"status": "skipped"}

    try:
        # Step 1: Fast .kmx gate cleanup on existing angle_k_* files
        if run_loader_cleanup and (deadline is None or time.monotonic() < deadline):
            try:
                km = import_kickmix(kickmix_dir)
                angles = list_angle_files(out_d)
                total_cancelled = 0
                max_q = 0
                for ap in angles:
                    c = km.Circuit.from_file(str(ap), format="auto")
                    lines = circuit_to_kmx_lines(km, c)
                    opt_lines, removed = cancel_adjacent_self_inverse_lines(lines)
                    if removed > 0:
                        c_new = km.Circuit("\n".join(opt_lines) + "\n")
                        if c_new.num_qubits <= DFTHCSOS_QUBIT_CAP:
                            c_new.to_file(str(ap), format="kmb" if ap.suffix == ".kmb" else "kmx")
                            total_cancelled += removed
                            max_q = max(max_q, int(c_new.num_qubits))
                            continue
                    max_q = max(max_q, int(c.num_qubits))
                loader_info = {"gates_cancelled": total_cancelled, "max_qubits": max_q}
            except KickmixUnavailableError:
                loader_info = {"status": "skipped", "reason": "kickmix unavailable"}

        vdir = (
            Path(verifiers_dir).resolve()
            if verifiers_dir
            else (
                verifier_runner.paths.verifiers_dir
                if verifier_runner is not None
                else Path("downloads/competition/verifiers").resolve()
            )
        )
        npz_path = out_d / "submission.npz"
        fcidump_ok = (vdir / "dfthcsos" / "FeMoCo76o113e.fcidump").is_file()

        if (run_gauge or run_refit or run_compact_refactor or run_anf_compiler) and fcidump_ok:
            import sys

            vdir_str = str(vdir)
            if vdir_str not in sys.path:
                sys.path.insert(0, vdir_str)

            try:
                from dfthcsos.scoreinfra.circuits import (  # type: ignore
                    initial_seed,
                    load_circuits,
                    recover_words_from_circuits,
                    register_layout,
                    submission_sha256,
                )
                from dfthcsos.scoreinfra.dfthc_math import reconstruct_u_vectors  # type: ignore
                from dfthcsos.verify import load_inputs, load_tree_edges  # type: ignore

                inputs = load_inputs(npz_path)
                edges = load_tree_edges(None, out_d)
                with np.load(npz_path, allow_pickle=False) as z:
                    npz_dict = {k: np.array(z[k]) for k in z.files}

                km = import_kickmix(kickmix_dir)
                family = load_circuits(out_d)
                layout = register_layout(family)
                brot = layout.brot
                if "angle_words" in npz_dict:
                    words = np.asarray(npz_dict["angle_words"], dtype=np.int64)
                else:
                    digest = submission_sha256(family, npz_path, edges)
                    words, _, _ = recover_words_from_circuits(
                        family,
                        num_vectors=inputs.num_vectors,
                        num_angles=inputs.num_orbitals - 1,
                        seed=initial_seed(digest, ""),
                    )

                u_all = reconstruct_u_vectors(words / float(1 << (brot - 1)), edges)
                model = DFTHCModel.from_verifier_inputs(inputs, u_all)
                w_cur = np.array(npz_dict["W"], dtype=np.float64)
                h2_cur = np.array(npz_dict["H2_I"], dtype=np.float64)
                init_eval = model.evaluate(w_cur, h2_cur, eps_smooth=0.0)
                best_eff = (
                    float(init_eval["lambda_eff"])
                    if (
                        init_eval["gap_in_domain"]
                        and float(init_eval["error_1"]) <= REFIT_MARGIN_ERROR_1_MAX
                        and float(init_eval["error_2"]) <= REFIT_MARGIN_ERROR_2_MAX
                        and float(init_eval["E_gap"]) >= REFIT_MARGIN_E_GAP_MIN
                        and float(init_eval["Lambda"]) >= REFIT_MARGIN_LAMBDA_MIN
                    )
                    else float("inf")
                )
                w_best, h2_best = w_cur.copy(), h2_cur.copy()

                # Step 2A: Dead-entry alignment (strictly <= 1e-13) with mandatory E_gap check
                if run_loader_cleanup and (deadline is None or time.monotonic() < deadline):
                    try:
                        from dfthcsos.example_submission.angle_k_reference_circuit import (  # type: ignore
                            build_angle_k_family,
                            write_kmx_family,
                        )

                        aligned_words, n_aligned = align_dead_angle_words(
                            words, edges, brot, amp_tol=1e-13
                        )
                        if n_aligned > 0:
                            u_al = reconstruct_u_vectors(aligned_words / float(1 << (brot - 1)), edges)
                            m_al = DFTHCModel.from_verifier_inputs(inputs, u_al)
                            ev_al = m_al.evaluate(w_cur, h2_cur, eps_smooth=0.0)
                            w_al, h2_al = w_cur.copy(), h2_cur.copy()
                            # Mandatory refit check if E_gap margin < 1e-7
                            if (float(ev_al["E_gap"]) - REFIT_MARGIN_E_GAP_MIN) < 1e-7 or float(ev_al["error_1"]) > REFIT_MARGIN_ERROR_1_MAX:
                                w_al, h2_al, _ = refit_weights_slsqp(
                                    m_al, w_al, h2_al, deadline=deadline
                                )
                                ev_al = m_al.evaluate(w_al, h2_al, eps_smooth=0.0)
                            al_ok = (
                                ev_al["gap_in_domain"]
                                and float(ev_al["error_1"]) <= REFIT_MARGIN_ERROR_1_MAX
                                and float(ev_al["error_2"]) <= REFIT_MARGIN_ERROR_2_MAX
                                and float(ev_al["E_gap"]) >= REFIT_MARGIN_E_GAP_MIN
                                and float(ev_al["Lambda"]) >= REFIT_MARGIN_LAMBDA_MIN
                            )
                            if al_ok:
                                cand_circs = build_angle_k_family(aligned_words, brot, layout.batch_size)
                                orig_tof = sum(int(c.operation_statistics().num_toffoli_like) for c in family)
                                cand_tof = sum(int(c.operation_statistics().num_toffoli_like) for c in cand_circs)
                                cand_max_q = max(int(c.num_qubits) for c in cand_circs)
                                if cand_max_q <= DFTHCSOS_QUBIT_CAP and cand_tof < orig_tof:
                                    purge_angle_files(out_d)
                                    write_kmx_family(cand_circs, out_d, format="kmb", overwrite=True)
                                    words = aligned_words
                                    npz_dict["angle_words"] = words
                                    npz_dict["W"] = w_al
                                    npz_dict["H2_I"] = h2_al
                                    _write_npz_atomic(npz_path, npz_dict)
                                    model = m_al
                                    w_cur, h2_cur = w_al, h2_al
                                    w_best, h2_best = w_al.copy(), h2_al.copy()
                                    best_eff = float(ev_al["lambda_eff"])
                                    loader_info["dead_words_aligned"] = n_aligned
                                    loader_info["loader_toffoli_per_pass_before"] = orig_tof
                                    loader_info["loader_toffoli_per_pass_after"] = cand_tof
                    except Exception:
                        pass

                # Step 2B: Gauge rotation + L-BFGS-B ALM + OWL-QN polish against REFIT_MARGIN_*
                gauge_meta: dict[str, Any] = {}
                if run_gauge and (deadline is None or time.monotonic() < deadline):
                    w_g, h2_g, gauge_meta = optimize_orthogonal_gauge(model, w_cur, h2_cur)
                    if gauge_meta.get("gauge_accepted"):
                        w_cur, h2_cur = w_g, h2_g
                        best_eff = float(gauge_meta["lambda_eff_after"])
                        w_best, h2_best = w_cur.copy(), h2_cur.copy()

                refit_meta: dict[str, Any] = {}
                if run_refit and (deadline is None or time.monotonic() < deadline):
                    w_r, h2_r, refit_meta = refit_weights_slsqp(
                        model, w_cur, h2_cur, deadline=deadline
                    )
                    if refit_meta.get("feasible") and float(refit_meta["lambda_eff_after"]) < best_eff:
                        w_best, h2_best = w_r, h2_r
                        best_eff = float(refit_meta["lambda_eff_after"])

                if best_eff < float(init_eval["lambda_eff"]) - 1e-10 or (
                    not math.isfinite(float(init_eval["lambda_eff"])) and math.isfinite(best_eff)
                ):
                    npz_dict["W"] = w_best
                    npz_dict["H2_I"] = h2_best
                    _write_npz_atomic(npz_path, npz_dict)
                    weight_info = {"status": "improved", "gauge": gauge_meta, "refit": refit_meta}
                else:
                    weight_info = {"status": "no_improvement", "gauge": gauge_meta, "refit": refit_meta}

                # Check baseline/refit candidate via official verifier before running heavier sweeps
                if verifier_runner is not None:
                    ok_ref, c_ref, _ = _verify_all_salts(verifier_runner, out_d, verify_salts)
                    if ok_ref and c_ref is not None and (best_cost is None or c_ref < best_cost - 1e-6):
                        best_cost = c_ref
                        _copy_dfthcsos_dir(out_d, best_snapshot_dir)

                # Helper: reference-QROM J sweep ranked by the exact lambda*T*Q
                # prediction (lambda_eff is fixed for unchanged words, so only
                # T_total/Q_total move across J) with an official verification
                # of the predicted argmin only.
                def _sweep_reference_family(
                    tag: str,
                    cand_words: np.ndarray,
                    cand_brot: int,
                    cand_lambda: float,
                    cand_inputs: Any,
                    cand_npz: dict[str, np.ndarray],
                    j_values: Sequence[int],
                    *,
                    skip_j: int | None = None,
                ) -> dict[str, Any]:
                    nonlocal best_cost
                    from dfthcsos.example_submission.angle_k_reference_circuit import (  # type: ignore
                        build_angle_k_family,
                        write_kmx_family,
                    )
                    from dfthcsos.scoreinfra.costs_prepare import heuristic_costs  # type: ignore

                    w_shape = tuple(int(x) for x in np.asarray(cand_npz["W"]).shape)
                    if len(w_shape) != 3:
                        return {"status": "error", "error": f"bad W shape {w_shape}"}
                    heur = heuristic_costs(
                        int(cand_inputs.num_orbitals),
                        w_shape[0],
                        w_shape[1],
                        w_shape[2],
                        int(cand_brot),
                    )
                    tried: list[dict[str, Any]] = []
                    ranked: list[tuple[float, int]] = []
                    for j_try in j_values:
                        if deadline is not None and time.monotonic() >= deadline:
                            break
                        if skip_j is not None and int(j_try) == int(skip_j):
                            continue
                        try:
                            circs = build_angle_k_family(cand_words, int(cand_brot), int(j_try))
                            rec_w, _, rec_tof = recover_words_from_circuits(
                                circs,
                                num_vectors=cand_inputs.num_vectors,
                                num_angles=cand_inputs.num_orbitals - 1,
                                shots_per_address=4,
                                seed=1,
                            )
                            if not np.array_equal(rec_w, cand_words):
                                tried.append({"J": int(j_try), "status": "word_mismatch"})
                                continue
                            angles_q = max(int(c.num_qubits) for c in circs)
                            if angles_q > DFTHCSOS_QUBIT_CAP:
                                tried.append({"J": int(j_try), "status": "over_cap", "qubits": angles_q})
                                continue
                            lay = register_layout(circs)
                            pred = predict_dfthcsos_cost(
                                cand_lambda,
                                angles_toffoli=rec_tof,
                                angles_qubits=angles_q,
                                angles_selection=len(lay.selection),
                                angles_persistent=int(lay.batch_size) * int(lay.brot),
                                heuristic=heur,
                            )
                            tried.append(
                                {
                                    "J": int(j_try),
                                    "status": "ranked",
                                    "pred_cost": pred,
                                    "toffoli": float(rec_tof),
                                    "qubits": angles_q,
                                }
                            )
                            ranked.append((pred, int(j_try)))
                        except Exception as exc:
                            tried.append({"J": int(j_try), "status": "error", "error": str(exc)})
                    if not ranked:
                        return {"status": "no_candidates", "tried": tried}
                    ranked.sort(key=lambda item: (item[0], item[1]))
                    best_pred, best_j = ranked[0]
                    accepted: dict[str, Any] = {"J": best_j, "pred_cost": best_pred}
                    if verifier_runner is not None:
                        stage = out_d.parent / f"._{out_d.name}_{tag}_J{best_j}"
                        if stage.exists():
                            shutil.rmtree(stage, ignore_errors=True)
                        stage.mkdir(parents=True, exist_ok=True)
                        try:
                            fam = build_angle_k_family(cand_words, int(cand_brot), best_j)
                            purge_angle_files(stage)
                            write_kmx_family(fam, stage, format="kmb", overwrite=True)
                            _write_npz_atomic(stage / "submission.npz", cand_npz)
                            ok_c, cost_c, _ = _verify_all_salts(verifier_runner, stage, verify_salts)
                            accepted["verified"] = bool(ok_c)
                            accepted["cost"] = cost_c
                            if ok_c and cost_c is not None and best_pred > 0.0:
                                accepted["pred_ratio"] = float(cost_c) / float(best_pred)
                            if ok_c and cost_c is not None and (best_cost is None or cost_c < best_cost - 1e-6):
                                best_cost = cost_c
                                _copy_dfthcsos_dir(stage, best_snapshot_dir)
                        except Exception as exc:
                            accepted["status"] = "error"
                            accepted["error"] = str(exc)
                        finally:
                            shutil.rmtree(stage, ignore_errors=True)
                    return {"status": "ok", "tried": tried, "accepted": accepted}

                # Step 2C-R: reference-family J sweep on the current best words
                # (zero risk to lambda_eff / errors: words and weights unchanged).
                if run_loader_jsweep and verifier_runner is not None and (
                    deadline is None or time.monotonic() < deadline
                ):
                    try:
                        lam_sweep = float(best_eff)
                        if math.isfinite(lam_sweep) and lam_sweep > 0.0:
                            jsweep_npz = dict(npz_dict)
                            jsweep_npz["W"] = w_best
                            jsweep_npz["H2_I"] = h2_best
                            jsweep_npz["tree_edges"] = edges
                            jsweep_npz["angle_words"] = words
                            jsweep_info = _sweep_reference_family(
                                "jsweep",
                                words,
                                brot,
                                lam_sweep,
                                inputs,
                                jsweep_npz,
                                jsweep_js,
                                skip_j=int(layout.batch_size),
                            )
                        else:
                            jsweep_info = {"status": "skipped", "reason": "no finite lambda_eff"}
                    except Exception as exc:
                        jsweep_info = {"status": "error", "error": str(exc)}

                # Helper to sweep J in ANF_J_SWEEP with the Bilinear-ANF compiler on a
                # candidate npz+words (multi-seed plan search per batch), pre-ranking J by
                # predicted official cost before invoking multi-salt verifier subprocesses.
                def _sweep_anf_on_candidate(
                    cand_dir: Path,
                    cand_words: np.ndarray,
                    cand_edges: np.ndarray,
                    cand_brot: int,
                    cand_inputs: Any,
                    cand_npz: dict[str, np.ndarray],
                    *,
                    cand_lambda: float | None = None,
                    max_verify_j: int = 2,
                ) -> dict[str, Any]:
                    nonlocal best_cost
                    sweep_res: dict[str, Any] = {"tried_J": []}
                    heur_anf: dict[str, int] | None = None
                    if cand_lambda is not None and math.isfinite(float(cand_lambda)) and float(cand_lambda) > 0.0:
                        try:
                            from dfthcsos.scoreinfra.costs_prepare import heuristic_costs  # type: ignore

                            w_sh = tuple(int(x) for x in np.asarray(cand_npz["W"]).shape)
                            if len(w_sh) == 3:
                                heur_anf = heuristic_costs(
                                    int(cand_inputs.num_orbitals),
                                    w_sh[0],
                                    w_sh[1],
                                    w_sh[2],
                                    int(cand_brot),
                                )
                        except Exception:
                            heur_anf = None

                    valid_ranked: list[tuple[float, float, int, tuple[Any, ...], dict[str, Any]]] = []
                    for J_try in ANF_J_SWEEP:
                        if deadline is not None and time.monotonic() >= deadline:
                            break
                        try:
                            circs = build_anf_angle_k_family(
                                cand_words,
                                cand_brot,
                                J_try,
                                kickmix_dir=kickmix_dir,
                                seed_restarts=ANF_SEED_RESTARTS,
                            )
                            # Validate words round-trip deterministically before invoking verifier subprocess
                            rec_w, _, rec_tof = recover_words_from_circuits(
                                circs,
                                num_vectors=cand_inputs.num_vectors,
                                num_angles=cand_inputs.num_orbitals - 1,
                                shots_per_address=4,
                                seed=1,
                            )
                            if not np.array_equal(rec_w, cand_words):
                                sweep_res["tried_J"].append({"J": J_try, "status": "word_mismatch"})
                                continue
                            angles_q = max(int(c.num_qubits) for c in circs)
                            if angles_q > DFTHCSOS_QUBIT_CAP:
                                sweep_res["tried_J"].append({"J": J_try, "status": "over_cap", "qubits": angles_q})
                                continue
                            if verifier_runner is None:
                                sweep_res["tried_J"].append({"J": J_try, "status": "ok", "tof": rec_tof})
                                continue
                            pred_c = float(rec_tof)
                            if heur_anf is not None and cand_lambda is not None:
                                lay = register_layout(circs)
                                pred_c = predict_dfthcsos_cost(
                                    float(cand_lambda),
                                    angles_toffoli=rec_tof,
                                    angles_qubits=angles_q,
                                    angles_selection=len(lay.selection),
                                    angles_persistent=int(lay.batch_size) * int(lay.brot),
                                    heuristic=heur_anf,
                                )
                            entry_j = {
                                "J": J_try,
                                "status": "ranked",
                                "pred_cost": pred_c,
                                "tof": rec_tof,
                                "qubits": angles_q,
                            }
                            sweep_res["tried_J"].append(entry_j)
                            valid_ranked.append((pred_c, float(rec_tof), int(J_try), circs, entry_j))
                        except Exception as exc:
                            sweep_res["tried_J"].append({"J": J_try, "status": "error", "error": str(exc)})

                    if verifier_runner is not None and valid_ranked:
                        valid_ranked.sort(key=lambda item: (item[0], item[1], item[2]))
                        for _pred, _tof, J_try, circs, entry_j in valid_ranked[: max(1, int(max_verify_j))]:
                            if deadline is not None and time.monotonic() >= deadline:
                                break
                            try:
                                purge_angle_files(cand_dir)
                                for k_idx, circ in enumerate(circs):
                                    circ.to_file(str(cand_dir / f"angle_k_{k_idx}.kmb"), format="kmb")
                                _write_npz_atomic(cand_dir / "submission.npz", cand_npz)
                                ok_j, c_j, _ = _verify_all_salts(verifier_runner, cand_dir, verify_salts)
                                entry_j["status"] = "PASS" if ok_j else "FAIL"
                                entry_j["cost"] = c_j
                                if ok_j and c_j is not None and (best_cost is None or c_j < best_cost - 1e-6):
                                    best_cost = c_j
                                    _copy_dfthcsos_dir(cand_dir, best_snapshot_dir)
                            except Exception as exc:
                                entry_j["status"] = "error"
                                entry_j["error"] = str(exc)
                    return sweep_res

                # Step 2C: ANF J sweep on current words (pre-ranked by predicted cost)
                if run_anf_compiler and (deadline is None or time.monotonic() < deadline):
                    anf_stage = out_d.parent / f"._{out_d.name}_anf_base"
                    if anf_stage.exists():
                        shutil.rmtree(anf_stage, ignore_errors=True)
                    anf_stage.mkdir(parents=True, exist_ok=True)
                    try:
                        base_npz = dict(npz_dict)
                        base_npz["W"] = w_best
                        base_npz["H2_I"] = h2_best
                        base_npz["tree_edges"] = edges
                        base_npz["angle_words"] = words
                        _write_npz_atomic(anf_stage / "submission.npz", base_npz)
                        lam_anf = float(best_eff) if math.isfinite(float(best_eff)) else None
                        anf_info = _sweep_anf_on_candidate(
                            anf_stage,
                            words,
                            edges,
                            brot,
                            inputs,
                            base_npz,
                            cand_lambda=lam_anf,
                        )
                    finally:
                        shutil.rmtree(anf_stage, ignore_errors=True)

                # Step 2E: brot re-quantization sweep. Coarser word registers cut
                # the Givens cost 2*(N-1)*(2*brot-1) (and J*brot persistence);
                # weights are polished + gauge+refit'ed + 1-body re-aligned against
                # REFIT_MARGIN_* at the new precision (with compact-U fallback if
                # needed), then the reference J-sweep and ANF sweep re-rank families.
                if run_brot_sweep and (deadline is None or time.monotonic() < deadline):
                    brot_results: list[dict[str, Any]] = []
                    u_now = reconstruct_u_vectors(words / float(1 << (brot - 1)), edges)
                    n_orb = int(inputs.num_orbitals)
                    r_b, b_b, c_b = (int(v) for v in w_best.shape)
                    tr_b, tc_b = np.tril_indices(n_orb)
                    sqm_b = np.sqrt(np.where(tr_b == tc_b, 1.0, 2.0))
                    u_ref_2b = u_now[n_orb:].reshape(r_b, b_b, n_orb)
                    P_ref_2b = np.stack(
                        [
                            (u_ref_2b[r][:, tr_b] * u_ref_2b[r][:, tc_b] * sqm_b[None, :]).T
                            for r in range(r_b)
                        ],
                        axis=0,
                    )
                    for target_brot in brot_candidates:
                        if deadline is not None and time.monotonic() >= deadline:
                            break
                        t_brot = int(target_brot)
                        if not (1 <= t_brot < int(brot)):
                            continue
                        try:
                            cand_words_b = requantize_angle_words(
                                words, edges, source_brot=int(brot), target_brot=t_brot
                            )
                            u_new = reconstruct_u_vectors(
                                cand_words_b / float(1 << (t_brot - 1)), edges
                            )
                            m_new = DFTHCModel.from_verifier_inputs(inputs, u_new)
                            w_t, h2_t = w_best.copy(), h2_best.copy()
                            ev_pre = m_new.evaluate(w_t, h2_t, eps_smooth=0.0)
                            if float(ev_pre["error_2"]) > REFIT_MARGIN_ERROR_2_MAX:
                                # Fast pair-space W least-squares adaptation to quantized U
                                u_q_2b = u_new[n_orb:].reshape(r_b, b_b, n_orb)
                                w_lstsq = w_t.copy()
                                for r in range(r_b):
                                    T_r_b = P_ref_2b[r] @ w_t[r]
                                    Pr_q = (u_q_2b[r][:, tr_b] * u_q_2b[r][:, tc_b] * sqm_b[None, :]).T
                                    w_lstsq[r], _, _, _ = np.linalg.lstsq(Pr_q, T_r_b, rcond=1e-7)
                                ev_ls = m_new.evaluate(w_lstsq, h2_t, eps_smooth=0.0)
                                if float(ev_ls["error_2"]) < float(ev_pre["error_2"]):
                                    w_t = w_lstsq
                                    h2_t, _ = _solve_w_rc_for_x(
                                        m_new.u,
                                        w_t,
                                        m_new.h1_base,
                                        m_new.e_const,
                                        m_new.energy_upper,
                                        w_rc_init=h2_t - np.sum(w_t, axis=1),
                                        deadline=deadline,
                                    )
                            w_g, h2_g, gm_b = optimize_orthogonal_gauge(m_new, w_t, h2_t)
                            if gm_b.get("gauge_accepted"):
                                w_t, h2_t = w_g, h2_g
                            w_r, h2_r, rm_b = refit_weights_slsqp(
                                m_new,
                                w_t,
                                h2_t,
                                schedule=((1e-4, 25), (1e-6, 35)),
                                owlqn_schedule=((1e-5, 25), (1e-6, 30), (1e-7, 30)),
                                deadline=deadline,
                            )
                            if rm_b.get("feasible") and math.isfinite(
                                float(rm_b.get("lambda_eff_after", float("inf")))
                            ):
                                w_t, h2_t = w_r, h2_r
                            ev_b = m_new.evaluate(w_t, h2_t, eps_smooth=0.0)
                            # Re-quantize 1-body rows 0..N-1 to final h1_prime eigenvectors
                            cand_words_b[:n_orb] = encode_u_to_angle_words(
                                ev_b["_evecs"].T, edges, t_brot
                            )
                            u_new = reconstruct_u_vectors(
                                cand_words_b / float(1 << (t_brot - 1)), edges
                            )
                            m_new = DFTHCModel.from_verifier_inputs(inputs, u_new)
                            ev_b = m_new.evaluate(w_t, h2_t, eps_smooth=0.0)
                            feasible_b = (
                                bool(ev_b["gap_in_domain"])
                                and math.isfinite(float(ev_b["lambda_eff"]))
                                and float(ev_b["error_1"]) <= REFIT_MARGIN_ERROR_1_MAX
                                and float(ev_b["error_2"]) <= REFIT_MARGIN_ERROR_2_MAX
                                and float(ev_b["E_gap"]) >= REFIT_MARGIN_E_GAP_MIN
                                and float(ev_b["Lambda"]) >= REFIT_MARGIN_LAMBDA_MIN
                            )
                            if not feasible_b and (deadline is None or time.monotonic() < deadline):
                                w_r2, h2_r2, rm_b2 = refit_weights_slsqp(
                                    m_new,
                                    w_t,
                                    h2_t,
                                    schedule=((1e-5, 25), (1e-6, 35)),
                                    owlqn_schedule=((1e-5, 25), (1e-6, 35), (1e-7, 35)),
                                    deadline=deadline,
                                )
                                if rm_b2.get("feasible"):
                                    w_t, h2_t = w_r2, h2_r2
                                    ev_b = m_new.evaluate(w_t, h2_t, eps_smooth=0.0)
                                    feasible_b = (
                                        bool(ev_b["gap_in_domain"])
                                        and math.isfinite(float(ev_b["lambda_eff"]))
                                        and float(ev_b["error_1"]) <= REFIT_MARGIN_ERROR_1_MAX
                                        and float(ev_b["error_2"]) <= REFIT_MARGIN_ERROR_2_MAX
                                        and float(ev_b["E_gap"]) >= REFIT_MARGIN_E_GAP_MIN
                                        and float(ev_b["Lambda"]) >= REFIT_MARGIN_LAMBDA_MIN
                                    )
                            # Warm-started joint (U, W, H2_I) fallback when fixed-U refit fails
                            rem_b = (
                                float("inf")
                                if deadline is None
                                else max(0.0, deadline - time.monotonic())
                            )
                            if not feasible_b and rem_b >= 60.0:
                                ref_data_b = inputs.ref
                                refac_b = refactorize_dfthcsos_compact(
                                    oei=ref_data_b["oei"],
                                    tei=ref_data_b["tei"],
                                    S=inputs.S,
                                    beta_1=inputs.beta_1,
                                    electrons=int(ref_data_b["electrons"]),
                                    ecore=float(ref_data_b["ecore"]),
                                    energy_upper=float(inputs.energy_upper),
                                    target_shape=(r_b, b_b, c_b),
                                    brot=t_brot,
                                    u_init=u_ref_2b,
                                    w_init=w_best,
                                    h2_init=h2_best,
                                    tree_edges=edges,
                                    max_joint_iters=250,
                                    max_seconds=min(300.0, rem_b * 0.35),
                                )
                                refac_m = refac_b.get("metrics") or {}
                                if refac_b.get("feasible") or (
                                    refac_m.get("gap_in_domain")
                                    and float(refac_m.get("error_2", 1.0)) < float(ev_b["error_2"])
                                ):
                                    cand_words_b = np.asarray(refac_b["angle_words"], dtype=np.int64)
                                    w_t = np.asarray(refac_b["W"], dtype=np.float64)
                                    h2_t = np.asarray(refac_b["H2_I"], dtype=np.float64)
                                    u_new = reconstruct_u_vectors(
                                        cand_words_b / float(1 << (t_brot - 1)), edges
                                    )
                                    m_new = DFTHCModel.from_verifier_inputs(inputs, u_new)
                                    ev_b = m_new.evaluate(w_t, h2_t, eps_smooth=0.0)
                                    feasible_b = bool(refac_b.get("feasible"))

                            entry_b: dict[str, Any] = {
                                "target_brot": t_brot,
                                "gauge_accepted": bool(gm_b.get("gauge_accepted")),
                                "refit_feasible": bool(rm_b.get("feasible")),
                                "error_1": float(ev_b["error_1"]),
                                "error_2": float(ev_b["error_2"]),
                                "E_gap": float(ev_b["E_gap"]),
                                "Lambda": float(ev_b["Lambda"]),
                                "lambda_eff": float(ev_b["lambda_eff"]),
                                "feasible": feasible_b,
                            }
                            if not feasible_b or (
                                deadline is not None and time.monotonic() >= deadline
                            ):
                                brot_results.append(entry_b)
                                continue
                            lam_b = float(ev_b["lambda_eff"])
                            cand_npz_b = dict(npz_dict)
                            cand_npz_b["W"] = w_t
                            cand_npz_b["H2_I"] = h2_t
                            cand_npz_b["tree_edges"] = edges
                            cand_npz_b["angle_words"] = cand_words_b
                            entry_b["jsweep"] = _sweep_reference_family(
                                f"brot{t_brot}",
                                cand_words_b,
                                t_brot,
                                lam_b,
                                inputs,
                                cand_npz_b,
                                jsweep_js,
                            )
                            b_stage = out_d.parent / f"._{out_d.name}_brot{t_brot}_anf"
                            if b_stage.exists():
                                shutil.rmtree(b_stage, ignore_errors=True)
                            b_stage.mkdir(parents=True, exist_ok=True)
                            try:
                                _write_npz_atomic(b_stage / "submission.npz", cand_npz_b)
                                entry_b["anf"] = _sweep_anf_on_candidate(
                                    b_stage,
                                    cand_words_b,
                                    edges,
                                    t_brot,
                                    inputs,
                                    cand_npz_b,
                                    cand_lambda=lam_b,
                                )
                            finally:
                                shutil.rmtree(b_stage, ignore_errors=True)
                            brot_results.append(entry_b)
                        except Exception as exc:
                            brot_results.append(
                                {"target_brot": t_brot, "status": "error", "error": str(exc)}
                            )
                    brot_info = {"status": "ok", "candidates": brot_results}

                # Step 2F: H2_I one-norm collapse sweep. lambda_h2 is quadratic
                # in (|w_x|_1 + |w_Bx|) and error_2 does not see w_B at all, so
                # shrinking H2_I (= w_B) attacks Lambda directly; error_1 and
                # E_gap re-derive from the changed h1' and are evaluated exactly
                # per candidate. Only the gate-feasible lambda_eff argmin (and a
                # runner-up) is paid for with an official multi-salt verification.
                if run_collapse_sweep and verifier_runner is not None and (
                    deadline is None or time.monotonic() < deadline
                ):
                    try:
                        snap_npz_path = best_snapshot_dir / "submission.npz"
                        if not snap_npz_path.is_file():
                            collapse_info = {
                                "status": "skipped",
                                "reason": "no snapshot npz",
                            }
                        else:
                            with np.load(snap_npz_path, allow_pickle=False) as z_snap:
                                snap_npz = {k: np.array(z_snap[k]) for k in z_snap.files}
                            snap_family = load_circuits(best_snapshot_dir)
                            snap_brot = int(register_layout(snap_family).brot)
                            snap_words = np.asarray(snap_npz["angle_words"], dtype=np.int64)
                            snap_edges = np.asarray(snap_npz["tree_edges"], dtype=np.int64)
                            snap_u = reconstruct_u_vectors(
                                snap_words / float(1 << (snap_brot - 1)), snap_edges
                            )
                            m_col = DFTHCModel.from_verifier_inputs(inputs, snap_u)
                            w_s = np.asarray(snap_npz["W"], dtype=np.float64)
                            h2_s = np.asarray(snap_npz["H2_I"], dtype=np.float64)
                            base_col = m_col.evaluate(w_s, h2_s, eps_smooth=0.0)
                            col_results: list[dict[str, Any]] = []
                            ranked_col: list[tuple[float, str, np.ndarray]] = []
                            for c_name, h2_c in collapse_candidates(w_s, h2_s):
                                if deadline is not None and time.monotonic() >= deadline:
                                    break
                                ev_c = m_col.evaluate(w_s, h2_c, eps_smooth=0.0)
                                feas_c = (
                                    bool(ev_c["gap_in_domain"])
                                    and math.isfinite(float(ev_c["lambda_eff"]))
                                    and float(ev_c["error_1"]) <= REFIT_MARGIN_ERROR_1_MAX
                                    and float(ev_c["error_2"]) <= REFIT_MARGIN_ERROR_2_MAX
                                    and float(ev_c["E_gap"]) >= REFIT_MARGIN_E_GAP_MIN
                                    and float(ev_c["Lambda"]) >= REFIT_MARGIN_LAMBDA_MIN
                                )
                                entry_c = {
                                    "name": c_name,
                                    "feasible": feas_c,
                                    "lambda_eff": float(ev_c["lambda_eff"]),
                                    "E_gap": float(ev_c["E_gap"]),
                                    "Lambda": float(ev_c["Lambda"]),
                                    "error_1": float(ev_c["error_1"]),
                                    "error_2": float(ev_c["error_2"]),
                                }
                                col_results.append(entry_c)
                                if feas_c and float(ev_c["lambda_eff"]) < float(
                                    base_col["lambda_eff"]
                                ):
                                    ranked_col.append(
                                        (float(ev_c["lambda_eff"]), c_name, h2_c)
                                    )
                            ranked_col.sort(key=lambda item: (item[0], item[1]))
                            accepted_col: dict[str, Any] = {}
                            for _, c_name, h2_c in ranked_col[:2]:
                                if deadline is not None and time.monotonic() >= deadline:
                                    break
                                stage = out_d.parent / f"._{out_d.name}_collapse"
                                if stage.exists():
                                    shutil.rmtree(stage, ignore_errors=True)
                                _copy_dfthcsos_dir(best_snapshot_dir, stage)
                                try:
                                    cand_npz_c = dict(snap_npz)
                                    cand_npz_c["H2_I"] = h2_c
                                    _write_npz_atomic(stage / "submission.npz", cand_npz_c)
                                    ok_c, cost_c, _ = _verify_all_salts(
                                        verifier_runner, stage, verify_salts
                                    )
                                    accepted_col = {
                                        "name": c_name,
                                        "verified": bool(ok_c),
                                        "cost": cost_c,
                                    }
                                    if (
                                        ok_c
                                        and cost_c is not None
                                        and (best_cost is None or cost_c < best_cost - 1e-6)
                                    ):
                                        best_cost = cost_c
                                        _copy_dfthcsos_dir(stage, best_snapshot_dir)
                                        accepted_col["accepted"] = True
                                        break
                                except Exception as exc:
                                    accepted_col = {
                                        "name": c_name,
                                        "status": "error",
                                        "error": str(exc),
                                    }
                                finally:
                                    shutil.rmtree(stage, ignore_errors=True)
                            collapse_info = {
                                "status": "ok",
                                "base_lambda_eff": float(base_col["lambda_eff"]),
                                "candidates": col_results,
                                "accepted": accepted_col,
                            }
                    except Exception as exc:
                        collapse_info = {"status": "error", "error": str(exc)}

                # Step 2D: Joint (U, W, H2_I) 10-bit compact re-factorization + ANF sweep
                if run_compact_refactor and (deadline is None or (deadline - time.monotonic()) > 20.0):
                    compact_shapes = REFACTORIZATION_GRID
                    compact_results: list[dict[str, Any]] = []
                    u_orig = np.array(npz_dict["U"], dtype=np.float64)
                    w_orig = np.array(npz_dict["W"], dtype=np.float64)
                    h2_orig = np.array(npz_dict["H2_I"], dtype=np.float64)
                    ref_data = inputs.ref

                    for s_idx, (c_shape, c_brot) in enumerate(compact_shapes):
                        if deadline is not None:
                            rem_s = deadline - time.monotonic()
                            if rem_s < 15.0:
                                break
                            per_shape_s = (
                                rem_s * 0.35
                                if s_idx == 0
                                else rem_s / max(1, len(compact_shapes) - s_idx) * 0.8
                            )
                        else:
                            per_shape_s = None
                        try:
                            refac = refactorize_dfthcsos_compact(
                                oei=ref_data["oei"],
                                tei=ref_data["tei"],
                                S=inputs.S,
                                beta_1=inputs.beta_1,
                                electrons=int(ref_data["electrons"]),
                                ecore=float(ref_data["ecore"]),
                                energy_upper=float(inputs.energy_upper),
                                target_shape=c_shape,
                                brot=c_brot,
                                u_init=u_orig,
                                w_init=w_orig,
                                h2_init=h2_orig,
                                tree_edges=edges,
                                max_joint_iters=600,
                                max_seconds=per_shape_s,
                            )
                            c_entry: dict[str, Any] = {
                                "shape": list(c_shape),
                                "brot": c_brot,
                                "feasible": refac["feasible"],
                                "metrics": refac["metrics"],
                            }
                            if refac["feasible"] and (deadline is None or time.monotonic() < deadline):
                                c_stage = out_d.parent / f"._{out_d.name}_compact_{s_idx}"
                                if c_stage.exists():
                                    shutil.rmtree(c_stage, ignore_errors=True)
                                c_stage.mkdir(parents=True, exist_ok=True)
                                try:
                                    c_npz = dict(npz_dict)
                                    c_npz["U"] = refac["U"]
                                    c_npz["W"] = refac["W"]
                                    c_npz["H2_I"] = refac["H2_I"]
                                    c_npz["tree_edges"] = refac["tree_edges"]
                                    c_npz["angle_words"] = refac["angle_words"]
                                    _write_npz_atomic(c_stage / "submission.npz", c_npz)
                                    c_inputs = load_inputs(c_stage / "submission.npz")
                                    c_lam = refac["metrics"].get("lambda_eff")
                                    c_entry["anf_sweep"] = _sweep_anf_on_candidate(
                                        c_stage,
                                        refac["angle_words"],
                                        refac["tree_edges"],
                                        int(refac["brot"]),
                                        c_inputs,
                                        c_npz,
                                        cand_lambda=None if c_lam is None else float(c_lam),
                                    )
                                finally:
                                    shutil.rmtree(c_stage, ignore_errors=True)
                            compact_results.append(c_entry)
                        except Exception as exc:
                            compact_results.append(
                                {
                                    "shape": list(c_shape),
                                    "brot": c_brot,
                                    "status": "error",
                                    "error": str(exc),
                                }
                            )
                    compact_info = {"status": "ok", "candidates": compact_results}

            except Exception as exc:
                weight_info = {"status": "error", "reason": str(exc)}

        # Restore the best verified snapshot into out_d (purging any stale angle_k_* files)
        _copy_dfthcsos_dir(best_snapshot_dir, out_d)
    finally:
        shutil.rmtree(best_snapshot_dir, ignore_errors=True)

    # Step 3: Official verification gate (strict margins)
    optimized_cost: float | None = None
    improved = False
    if verifier_runner is not None:
        all_ok, worst_c, _ = _verify_all_salts(verifier_runner, out_d, verify_salts)
        if all_ok and worst_c is not None and (baseline_cost is None or worst_c < baseline_cost - 1e-6):
            optimized_cost = worst_c
            improved = True
        else:
            if out_d != in_d:
                _copy_dfthcsos_dir(in_d, out_d)
            optimized_cost = baseline_cost
    else:
        improved = loader_info.get("gates_cancelled", 0) > 0 or weight_info.get("status") == "improved"

    return OptimizerResult(
        task="dfthcsos",
        improved=improved,
        input_path=str(in_d),
        output_path=str(out_d),
        baseline_cost=baseline_cost,
        optimized_cost=optimized_cost,
        metrics={
            "loader": loader_info,
            "weights": weight_info,
            "compact": compact_info,
            "anf": anf_info,
            "jsweep": jsweep_info,
            "brot": brot_info,
            "collapse": collapse_info,
        },
        notes="dfthcsos optimization complete",
    )


__all__ = [
    "DFTHCModel",
    "REFIT_MARGIN_ERROR_1_MAX",
    "REFIT_MARGIN_ERROR_2_MAX",
    "REFIT_MARGIN_E_GAP_MIN",
    "REFIT_MARGIN_LAMBDA_MIN",
    "align_dead_angle_words",
    "collapse_candidates",
    "build_anf_angle_k_circuit",
    "build_anf_angle_k_family",
    "build_balanced_tree_edges",
    "decode_angle_words",
    "encode_u_to_angle_words",
    "list_angle_files",
    "optimize_dfthcsos",
    "optimize_orthogonal_gauge",
    "predict_dfthcsos_cost",
    "purge_angle_files",
    "refactorize_dfthcsos_compact",
    "refit_weights_slsqp",
    "requantize_angle_words",
    "synthesize_anf_table",
]
