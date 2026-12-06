"""Benchmark III (`dfthcsos`) factorization & ANGLE_k loader optimizer.

Implements:
1. Pure-NumPy/SciPy Gram-precomputed DF-THC evaluator & analytical gradient engine
   (exact match to `dfthcsos/verify.py` without O(N^4) allocation in inner loops).
2. Gram-preserving orthogonal gauge rotation (O(C) per rho, drift < 1e-8) reducing
   two-body LCU one-norm `lambda_h2` while preserving `error_1`, `error_2`, `E_gap`.
3. Smoothed one-norm continuation & constrained SLSQP weight refit (`W`, `H2_I`)
   enforcing strict private-salt margins (`error_1, error_2 <= 0.019995`,
   `E_gap >= 3.914900`, `Lambda >= 49.0001`).
4. Dead-entry (`AMP < 1e-9`) angle-word don't-care alignment + QROM/gate cleanup
   enforcing `max_k ANGLE_k.num_qubits <= 128` and clean `angle_k_*` staging.
"""

from __future__ import annotations

import math
import re
import shutil
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np
from scipy.optimize import linear_sum_assignment, minimize

from vqcc.optimizers import (
    DFTHCSOS_QUBIT_CAP,
    KickmixUnavailableError,
    MARGIN_ERROR_1_MAX,
    MARGIN_ERROR_2_MAX,
    MARGIN_E_GAP_MIN,
    MARGIN_LAMBDA_MIN,
    OptimizerResult,
    cancel_adjacent_self_inverse_lines,
    circuit_to_kmx_lines,
    import_kickmix,
    sha256_file,
)

_ANGLE_PATTERN = re.compile(r"^angle_k_(\d+)\.(kmb|kmx)$")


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
            # d(sum(mmt^2))/dw_r = 4 * K_r @ w @ mmt_block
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

        # d(error_1)/d(h1p)
        # h1p_qrom = sum_j evals[ci_for_j] v_j v_j^T; d(h1p_qrom)/d(evals[k]) = sum_{j: ci[j]==k} v_j v_j^T
        g_evals_e1 = np.zeros_like(evals)
        for j_idx, k_idx in zip(ri, ci):
            vj = self.vrows[j_idx]
            g_evals_e1[k_idx] += float(vj @ diff_h1 @ vj) / e1
        g_h1p_e1 = (-diff_h1 / e1) + (evecs * g_evals_e1[None, :]) @ evecs.T
        g_h1p_e1 = 0.5 * (g_h1p_e1 + g_h1p_e1.T)

        # d(Lambda_1)/d(evals) and d(E_gap)/d(evals)
        if eps_smooth > 0.0:
            sign_ev = evals / np.sqrt(evals * evals + eps_smooth * eps_smooth)
        else:
            sign_ev = np.sign(evals)
        g_evals_lam = sign_ev
        # E_gap = E_up - e_const + sum(|ev| - ev) + 0.5 * sum(w_big^2)
        g_evals_gap = sign_ev - 1.0
        g_h1p_lam = (evecs * g_evals_lam[None, :]) @ evecs.T
        g_h1p_gap = (evecs * g_evals_gap[None, :]) @ evecs.T

        # Backprop g_h1p -> g_coef -> (g_w, g_h2)
        # h1p = h1_base - sum_{rb} coef_{rb} u_{rb} u_{rb}^T
        uf = self.u.reshape(-1, self.N)

        def _backprop_h1p(g_h1p: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
            g_coef = -np.einsum("mp,pq,mq->m", uf, g_h1p, uf).reshape(R, B)
            # coef_{rb} = sum_c (h2_{rc} - sum_{b'} w_{rb'c}) * w_{rbc}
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

        # E_gap direct term: +0.5 * sum(w_big^2)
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
    error_1_max: float = MARGIN_ERROR_1_MAX,
    error_2_max: float = MARGIN_ERROR_2_MAX,
    e_gap_min: float = MARGIN_E_GAP_MIN,
    lambda_min: float = MARGIN_LAMBDA_MIN,
) -> tuple[np.ndarray, np.ndarray, dict[str, Any]]:
    """Optimize Gram-preserving orthogonal gauge rotations O_rho in O(C) to cut lambda_h2.

    For each rho, rotating (w[rho], H2_I[rho]) by O_rho in O(C) preserves:
      - error_2 (exact Gram tensor sum_c X_{rc} (x) X_{rc})
      - h1_prime, error_1, E_gap (sum_c W_{rc} w_{rbc} and sum_c W_{rc}^2)
    while reducing lambda_h2 = 0.25 * sum_{r,c} (||w_{r,:,c}||_1 + |H2_I[r,c]|)^2.
    """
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
            # Gradient wrt wr and hr of 0.25 * sum_c s_c^2
            g_wr = 0.5 * sw * s_c[None, :]
            g_hr = 0.5 * sh * s_c
            # Skew-symmetric Riemannian gradient on O(C): G = (wr^T g_wr + hr^T g_hr) - transpose
            euclid = wr.T @ g_wr + np.outer(hr, g_hr)
            skew = euclid - euclid.T
            norm_skew = float(np.linalg.norm(skew))
            if norm_skew < 1e-12:
                continue
            step_skew = skew / norm_skew
            # Line search along Cayley retraction Q(t) = (I - t/2 A)^-1 (I + t/2 A)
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
    error_1_max: float = MARGIN_ERROR_1_MAX,
    error_2_max: float = MARGIN_ERROR_2_MAX,
    e_gap_min: float = MARGIN_E_GAP_MIN,
    lambda_min: float = MARGIN_LAMBDA_MIN,
) -> tuple[np.ndarray, np.ndarray, dict[str, Any]]:
    """O(N)-memory L-BFGS-B augmented-Lagrangian continuation on (W, H2_I).

    Minimizes `lambda_eff` subject to strict inequality gates:
    `error_1 <= error_1_max`, `error_2 <= error_2_max`, `E_gap >= e_gap_min`,
    `Lambda >= lambda_min`, and `E_gap < 2 * Lambda`.
    (Function name retained for API compatibility; avoids dense O(N^2) SLSQP memory.)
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

    x_cur = pack(w_init, h2_init)
    base_eval = model.evaluate(w_init, h2_init, eps_smooth=0.0)
    best_x = x_cur.copy()
    best_eff = float(base_eval["lambda_eff"]) if is_feasible(base_eval) else float("inf")

    mu = np.zeros(5, dtype=np.float64)
    rho = 1e4

    for eps_s, maxiter in schedule:
        def alm_obj_and_grad(x: np.ndarray) -> tuple[float, np.ndarray]:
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
                aug = mu[i] + rho * c_vals[i]
                if aug > 0.0:
                    total_f += 0.5 * (aug * aug - mu[i] * mu[i]) / rho
                    grad = grad + aug * c_grads[i]
                else:
                    total_f -= 0.5 * (mu[i] * mu[i]) / rho

            return float(total_f), np.asarray(grad, dtype=np.float64)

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

        # Update ALM multipliers and tighten penalty for next schedule stage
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

        if is_feasible(exact):
            x_cur = x_try.copy()
            if float(exact["lambda_eff"]) < best_eff:
                best_eff = float(exact["lambda_eff"])
                best_x = x_try.copy()
        elif not math.isfinite(best_eff):
            x_cur = x_try.copy()

    w_best, h2_best = unpack(best_x)
    final_eval = model.evaluate(w_best, h2_best, eps_smooth=0.0)
    return w_best, h2_best, {
        "lambda_eff_before": float(base_eval["lambda_eff"]),
        "lambda_eff_after": float(final_eval["lambda_eff"]),
        "error_1": float(final_eval["error_1"]),
        "error_2": float(final_eval["error_2"]),
        "E_gap": float(final_eval["E_gap"]),
        "Lambda": float(final_eval["Lambda"]),
    }


def align_dead_angle_words(
    angle_words: np.ndarray,
    tree_edges: np.ndarray,
    brot: int,
    *,
    amp_tol: float = 1e-9,
) -> tuple[np.ndarray, int]:
    """Exploit zero-amplitude (dead) Givens rotations as don't-cares to smooth QROM words.

    Wherever the parent orbital amplitude |vec[parent]| < amp_tol at step col, any
    Givens rotation angle leaves vec unchanged. Setting those dead words equal to the
    preceding row's word increases QROM early-break segment uniformity and reduces XOR deltas.
    """
    words = np.array(angle_words, dtype=np.int64, copy=True)
    _, amp = decode_angle_words(words, tree_edges, brot)
    dead = amp < amp_tol
    changed = 0
    num_rows, num_cols = words.shape
    for c in range(num_cols):
        for r in range(1, num_rows):
            if dead[r, c] and words[r, c] != words[r - 1, c]:
                words[r, c] = words[r - 1, c]
                changed += 1
    return words, changed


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
) -> OptimizerResult:
    """Optimize a dfthcsos submission directory (`submission.npz` + `angle_k_*`).

    Always purges stale `angle_k_*` files in `output_dir` before staging.
    """
    in_d = Path(input_dir).resolve()
    out_d = Path(output_dir).resolve()
    if not (in_d / "submission.npz").is_file():
        raise FileNotFoundError(f"dfthcsos submission.npz not found in {in_d}")

    out_d.mkdir(parents=True, exist_ok=True)
    if out_d != in_d:
        purge_angle_files(out_d)
        for p in list_angle_files(in_d):
            shutil.copy2(p, out_d / p.name)
        shutil.copy2(in_d / "submission.npz", out_d / "submission.npz")

    baseline_cost: float | None = None
    if verifier_runner is not None:
        base_v = verifier_runner.verify_dfthcsos(
            in_d, salt=verify_salts[0] if verify_salts else "", strict_margins=True
        )
        if base_v["status"] == "PASS":
            baseline_cost = float(base_v["cost"])

    # Step 1: Loader .kmx gate cleanup (if kickmix available and angle files exist)
    loader_info: dict[str, Any] = {"gates_cancelled": 0, "max_qubits": 0}
    if run_loader_cleanup:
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

    # Step 2: Recover exact (words, brot) from circuits + run dead-word alignment, gauge rotation, and one-norm refit
    vdir = Path(verifiers_dir).resolve() if verifiers_dir else (
        verifier_runner.paths.verifiers_dir
        if verifier_runner is not None
        else Path("downloads/competition/verifiers").resolve()
    )
    weight_info: dict[str, Any] = {"status": "skipped"}
    npz_path = out_d / "submission.npz"

    if (run_gauge or run_refit) and (vdir / "dfthcsos" / "FeMoCo76o113e.fcidump").is_file():
        vdir_str = str(vdir)
        import sys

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

            # Recover exact brot and angle_words directly from the ANGLE_k circuits (never guess brot from max word)
            import_kickmix(kickmix_dir)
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

            # Optional dead-entry alignment to improve QROM early-break uniformity when rebuilding loaders
            if run_loader_cleanup:
                try:
                    from dfthcsos.example_submission.angle_k_reference_circuit import (  # type: ignore
                        build_angle_k_family,
                        write_kmx_family,
                    )

                    aligned_words, n_aligned = align_dead_angle_words(words, edges, brot)
                    if n_aligned > 0:
                        cand_circs = build_angle_k_family(aligned_words, brot, layout.batch_size)
                        orig_tof = sum(int(c.operation_statistics().num_toffoli_like) for c in family)
                        cand_tof = sum(int(c.operation_statistics().num_toffoli_like) for c in cand_circs)
                        cand_max_q = max(int(c.num_qubits) for c in cand_circs)
                        if cand_max_q <= DFTHCSOS_QUBIT_CAP and cand_tof < orig_tof:
                            write_kmx_family(cand_circs, out_d, format="kmb", overwrite=True)
                            words = aligned_words
                            loader_info["dead_words_aligned"] = n_aligned
                            loader_info["loader_toffoli_per_pass_before"] = orig_tof
                            loader_info["loader_toffoli_per_pass_after"] = cand_tof
                except Exception:
                    pass

            u_all = reconstruct_u_vectors(words / float(1 << (brot - 1)), edges)
            model = DFTHCModel.from_verifier_inputs(inputs, u_all)
            w_cur = np.array(npz_dict["W"], dtype=np.float64)
            h2_cur = np.array(npz_dict["H2_I"], dtype=np.float64)
            init_eval = model.evaluate(w_cur, h2_cur, eps_smooth=0.0)
            best_eff = float(init_eval["lambda_eff"]) if init_eval["gap_in_domain"] else float("inf")
            w_best, h2_best = w_cur.copy(), h2_cur.copy()

            gauge_meta: dict[str, Any] = {}
            if run_gauge:
                w_g, h2_g, gauge_meta = optimize_orthogonal_gauge(model, w_cur, h2_cur)
                if gauge_meta.get("gauge_accepted"):
                    w_cur, h2_cur = w_g, h2_g
                    best_eff = float(gauge_meta["lambda_eff_after"])
                    w_best, h2_best = w_cur.copy(), h2_cur.copy()

            refit_meta: dict[str, Any] = {}
            if run_refit:
                w_r, h2_r, refit_meta = refit_weights_slsqp(model, w_cur, h2_cur)
                if math.isfinite(refit_meta["lambda_eff_after"]) and refit_meta["lambda_eff_after"] < best_eff:
                    w_best, h2_best = w_r, h2_r
                    best_eff = float(refit_meta["lambda_eff_after"])

            if best_eff < float(init_eval["lambda_eff"]) - 1e-10:
                npz_dict["W"] = w_best
                npz_dict["H2_I"] = h2_best
                tmp_npz = npz_path.with_suffix(".opt.npz")
                np.savez(tmp_npz, **npz_dict)
                os.replace(tmp_npz, npz_path)
                weight_info = {"status": "improved", "gauge": gauge_meta, "refit": refit_meta}
            else:
                weight_info = {"status": "no_improvement", "gauge": gauge_meta, "refit": refit_meta}
        except Exception as exc:
            weight_info = {"status": "error", "reason": str(exc)}

    # Step 3: Official verification gate (strict margins)
    optimized_cost: float | None = None
    improved = False
    if verifier_runner is not None:
        all_ok = True
        worst_c: float | None = None
        for salt in verify_salts:
            res = verifier_runner.verify_dfthcsos(out_d, salt=salt, strict_margins=True)
            if res["status"] != "PASS" or res["cost"] is None:
                all_ok = False
                break
            c_val = float(res["cost"])
            worst_c = c_val if worst_c is None else max(worst_c, c_val)

        if all_ok and worst_c is not None and (baseline_cost is None or worst_c < baseline_cost - 1e-6):
            optimized_cost = worst_c
            improved = True
        else:
            # Revert to original input_dir snapshot if candidate failed or did not improve
            if out_d != in_d:
                purge_angle_files(out_d)
                for p in list_angle_files(in_d):
                    shutil.copy2(p, out_d / p.name)
                shutil.copy2(in_d / "submission.npz", out_d / "submission.npz")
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
        metrics={"loader": loader_info, "weights": weight_info},
        notes="dfthcsos optimization complete",
    )


__all__ = [
    "DFTHCModel",
    "align_dead_angle_words",
    "decode_angle_words",
    "list_angle_files",
    "optimize_dfthcsos",
    "optimize_orthogonal_gauge",
    "purge_angle_files",
    "refit_weights_slsqp",
]
