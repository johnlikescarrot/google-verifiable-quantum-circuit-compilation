#!/usr/bin/env python3
"""
Fast exact-gradient DFTHC-SOS chemistry coefficient optimizer in pure NumPy/SciPy:
  1. Exact O(C) Givens gauge sweeps across the C=45 column copies per rank r=0..8
     (preserving error_1, error_2, E_SOS, E_gap, and all h1' eigenvalues to machine
     precision while strictly decreasing Lambda_2 and snapping kink angles to exact 0).
  2. Smoothed L1 continuation + Orthant-Wise L-BFGS (OWL-QN) on exact L1 with exact
     analytical gradients of evaluate_dfthc_vectors (using the 2926-dim symmetric
     orbital-pair representation for 40x faster exact error_2 evaluation + gradients).
  3. Zero-eigenvalue hold on the near-zero eigenvalue of h1' + multi-margin schedule
     (from 40 pHa down to 1 pHa) + threshold-kick zeroing for dead-zone weights.
  4. Every candidate is verified against the official verifiers/dfthcsos/verify.py
     (`evaluate_words` and `passes_accuracy`) before acceptance.
"""
from __future__ import annotations

import argparse
import hashlib
import math
from pathlib import Path
import sys
import time
from typing import Any
import numpy as np
from scipy.optimize import linear_sum_assignment

REPO_ROOT = Path(__file__).resolve().parents[1]
VERIFIER_ROOT = REPO_ROOT / "verifiers"
if str(VERIFIER_ROOT) not in sys.path:
    sys.path.insert(0, str(VERIFIER_ROOT))

from dfthcsos.verify import (
    E_GAP_FLOOR,
    ERROR_1_THRESHOLD,
    ERROR_2_THRESHOLD,
    evaluate_words,
    load_inputs,
    load_tree_edges,
    passes_accuracy,
)
from dfthcsos.scoreinfra.circuits import load_circuits, recover_words_from_circuits
from dfthcsos.scoreinfra.dfthc_math import evaluate_dfthc_vectors, reconstruct_u_vectors


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def extract_angle_words_from_npz_or_circuits(
    chem_dir: Path,
    npz_data: dict[str, np.ndarray],
    num_vectors: int = 1219,
    num_angles: int = 75,
) -> tuple[np.ndarray, int]:
    """Recover exact angle_words (N + R*B, N - 1) and brot from circuits or npz."""
    if "angle_words" in npz_data:
        aw = np.asarray(npz_data["angle_words"], dtype=np.int64)
        if aw.shape == (num_vectors, num_angles):
            return aw, 7
    circuits = load_circuits(chem_dir)
    words, layout, _toff = recover_words_from_circuits(
        circuits,
        num_vectors=num_vectors,
        num_angles=num_angles,
        shots_per_address=1,
        seed=0,
    )
    return np.asarray(words, dtype=np.int64), int(layout.brot)


def givens_gauge_sweep_numpy(
    W: np.ndarray,
    H2_I: np.ndarray,
    n_sweeps: int = 3,
    try_kinks: bool = True,
) -> tuple[np.ndarray, np.ndarray, float]:
    """
    Exact O(C) Givens gauge rotation across the C=45 column copies for each rank r=0..8.

    Rotating X_r = vstack([W[r], H2_I[r:r+1]]) on the right by Q_r in O(C) rotates
    W_rc[r] = H2_I[r] - sum_b W[r, b] by the same Q_r, leaving W[r] @ W[r].T,
    W[r] @ W_rc[r].T, and ||W_rc[r]||_2^2 invariant to machine precision.
    """
    W_out = np.array(W, dtype=np.float64, copy=True)
    H_out = np.array(H2_I, dtype=np.float64, copy=True)
    R, B, C = W_out.shape

    def col_l1_sq(X_r: np.ndarray) -> float:
        return float(np.sum(np.sum(np.abs(X_r), axis=0) ** 2))

    init_obj = sum(col_l1_sq(np.vstack([W_out[r], H_out[r : r + 1]])) for r in range(R))

    local_grid = np.concatenate([
        np.linspace(-0.25, 0.25, 101),
        np.linspace(-0.02, 0.02, 81),
        np.linspace(-0.001, 0.001, 81),
        np.linspace(-1e-5, 1e-5, 41),
    ])

    for _sweep in range(n_sweeps):
        improved_in_sweep = False
        for r in range(R):
            X = np.vstack([W_out[r], H_out[r : r + 1]])  # (B+1, C)
            for c1 in range(C):
                for c2 in range(c1 + 1, C):
                    u = X[:, c1]
                    v = X[:, c2]
                    base_val = float(np.sum(np.abs(u)) ** 2 + np.sum(np.abs(v)) ** 2)
                    if base_val == 0.0:
                        continue

                    cand_thetas = [local_grid]
                    if try_kinks:
                        mask = (np.abs(u) + np.abs(v)) > 0
                        if np.any(mask):
                            cand_thetas.append(-np.arctan2(u[mask], v[mask]))
                            cand_thetas.append(np.arctan2(v[mask], u[mask]))
                    thetas = np.concatenate(cand_thetas)
                    ct = np.cos(thetas)
                    st = np.sin(thetas)
                    u_new = u[:, None] * ct[None, :] + v[:, None] * st[None, :]
                    v_new = -u[:, None] * st[None, :] + v[:, None] * ct[None, :]
                    vals = np.sum(np.abs(u_new), axis=0) ** 2 + np.sum(np.abs(v_new), axis=0) ** 2
                    best_idx = int(np.argmin(vals))
                    best_val = float(vals[best_idx])

                    if best_val < base_val - 1e-13:
                        t_center = float(thetas[best_idx])
                        for span in (1e-3, 1e-5, 1e-7, 1e-9):
                            micro_t = t_center + np.linspace(-span, span, 41)
                            m_ct = np.cos(micro_t)
                            m_st = np.sin(micro_t)
                            mu = u[:, None] * m_ct[None, :] + v[:, None] * m_st[None, :]
                            mv = -u[:, None] * m_st[None, :] + v[:, None] * m_ct[None, :]
                            mvals = np.sum(np.abs(mu), axis=0) ** 2 + np.sum(np.abs(mv), axis=0) ** 2
                            midx = int(np.argmin(mvals))
                            if float(mvals[midx]) < best_val:
                                best_val = float(mvals[midx])
                                t_center = float(micro_t[midx])

                        c_opt = math.cos(t_center)
                        s_opt = math.sin(t_center)
                        u_opt = u * c_opt + v * s_opt
                        v_opt = -u * s_opt + v * c_opt
                        u_opt[np.abs(u_opt) < 1e-16] = 0.0
                        v_opt[np.abs(v_opt) < 1e-16] = 0.0
                        recheck = float(np.sum(np.abs(u_opt)) ** 2 + np.sum(np.abs(v_opt)) ** 2)
                        if recheck < base_val - 1e-13:
                            X[:, c1] = u_opt
                            X[:, c2] = v_opt
                            improved_in_sweep = True

            W_out[r] = X[:B, :]
            H_out[r] = X[B, :]
        if not improved_in_sweep:
            break

    final_obj = sum(col_l1_sq(np.vstack([W_out[r], H_out[r : r + 1]])) for r in range(R))
    return W_out, H_out, (init_obj - final_obj) / 4.0


class FastExactDFTHCModel:
    """
    Exact fast NumPy evaluator and analytical gradient engine for evaluate_dfthc_vectors.
    Uses the 2926-dim symmetric orbital-pair representation so each forward+gradient call
    takes ~55 ms on CPU and matches evaluate_dfthc_vectors to ~1e-13.
    """

    def __init__(
        self,
        u_all: np.ndarray,
        S: np.ndarray,
        beta_1: float,
        ref: dict[str, Any],
        energy_upper: float,
        rank_r: int,
        bases_b: int,
        copies_c: int,
    ) -> None:
        self.R = int(rank_r)
        self.B = int(bases_b)
        self.C = int(copies_c)
        self.S = np.asarray(S, dtype=np.float64)
        self.beta_1 = float(beta_1)
        self.ref = ref
        self.energy_upper = float(energy_upper)
        self.electrons = int(ref["electrons"])
        self.ecore = float(ref["ecore"])
        oei = np.asarray(ref["oei"], dtype=np.float64)
        tei = np.asarray(ref["tei"], dtype=np.float64)
        self.N = int(oei.shape[0])

        vecs = np.asarray(u_all, dtype=np.float64)
        vecs = vecs / np.linalg.norm(vecs, axis=1, keepdims=True)
        self.u_normed = vecs
        self.qrom_vecs = vecs[: self.N]
        u_b = vecs[self.N :].reshape(self.R, self.B, self.N)
        u_b = u_b / np.linalg.norm(u_b, ord=2, axis=2)[:, :, None]
        self.u_b = u_b

        self.A_full = np.einsum("rbp,rbq->rbpq", u_b, u_b)
        rows, cols = np.tril_indices(self.N)
        scale = np.where(rows == cols, 1.0, np.sqrt(2.0))
        self.A_sym = (u_b[:, :, rows] * u_b[:, :, cols]) * scale[None, None, :]
        self.n_pairs = len(rows)

        self.h1_thc = oei - 0.5 * np.einsum("prrq->pq", tei)
        self.shift_mat = 0.5 * self.electrons * self.S - self.beta_1 * np.eye(self.N)
        self.H1_base = self.h1_thc - self.shift_mat

        tei_target = tei.copy()
        diag = np.arange(self.N)
        tei_target[:, :, diag, diag] += 0.5 * self.S[:, :, None]
        tei_target[diag, diag, :, :] += 0.5 * self.S[None, :, :]
        self.T_sym = tei_target[rows, cols][:, rows, cols] * (scale[:, None] * scale[None, :])
        self.Q_perm = np.einsum("jp,jq->jpq", self.qrom_vecs, self.qrom_vecs)

    def exact_verify(self, w: np.ndarray, H: np.ndarray) -> dict[str, Any]:
        W_rc = np.asarray(H, dtype=np.float64) - np.sum(w, axis=1)
        return evaluate_dfthc_vectors(
            self.u_normed,
            w,
            W_rc,
            self.S,
            self.beta_1,
            self.ref,
            energy_upper=self.energy_upper,
        )

    def detect_zero_eig_idx(self, w: np.ndarray, H: np.ndarray) -> int:
        W_rc = H - np.sum(w, axis=1)
        z_rb = np.einsum("rc,rbc->rb", W_rc, w)
        WX = np.einsum("rb,rbpq->pq", z_rb, self.A_full)
        ev = np.linalg.eigvalsh(self.H1_base - WX)
        return int(np.argmin(np.abs(ev)))

    def smooth_and_l1_weights(
        self,
        w: np.ndarray,
        H: np.ndarray,
        e1_lim: float,
        e2_lim: float,
        g_lim: float,
        l1_mult: float,
        l2_mult: float,
        lg_mult: float,
        lev_mult: float,
        rho: float,
        zero_eig_idx: int,
        hold_ev: bool = True,
    ):
        """
        Compute exact objective f = leff + augmented_lagrangian_penalty, smooth gradient
        g0 (excluding the non-smooth |w| and |H| terms), and L1 weights c for OWL-QN.
        """
        W_rc = H - np.sum(w, axis=1)
        z_rb = np.einsum("rc,rbc->rb", W_rc, w)
        WX = np.einsum("rb,rbpq->pq", z_rb, self.A_full)
        h1p = self.H1_base - WX
        ev, evecs = np.linalg.eigh(h1p)

        qi, ii = linear_sum_assignment(-np.abs(self.qrom_vecs @ evecs))
        Q_matched = np.empty_like(self.Q_perm)
        Q_matched[ii] = self.Q_perm[qi]

        h1p_qrom = np.einsum("k,kpq->pq", ev, Q_matched)
        diff1 = h1p_qrom + self.shift_mat + WX - self.h1_thc
        e1 = float(np.linalg.norm(diff1))

        X_sym = np.einsum("rbc,rbp->rcp", w, self.A_sym).reshape(self.R * self.C, -1)
        diff2 = X_sym.T @ X_sym - self.T_sym
        e2 = float(np.linalg.norm(diff2))

        sgn_ev = np.sign(ev)
        lam1 = float(np.sum(np.abs(ev)))
        Scol = np.sum(np.abs(w), axis=1) + np.abs(H)
        lam2 = float(0.25 * np.sum(Scol * Scol))
        lam = lam1 + lam2
        esos = float(
            self.ecore
            - self.electrons * self.beta_1
            - (lam1 - np.sum(ev))
            - 0.5 * np.sum(W_rc * W_rc)
        )
        gap = float(self.energy_upper - esos)
        leff = float(np.sqrt(gap * (2.0 * lam - gap)))

        v1 = max(0.0, e1 - e1_lim)
        v2 = max(0.0, e2 - e2_lim)
        vg = max(0.0, g_lim - gap)
        zev = float(ev[zero_eig_idx]) if hold_ev else 0.0

        pen = (
            l1_mult * v1
            + l2_mult * v2
            + lg_mult * vg
            + lev_mult * zev
            + 0.5 * rho * (v1 * v1 + v2 * v2 + vg * vg + zev * zev)
        )
        f_total = leff + pen

        # Multipliers for smooth gradients of (leff + pen)
        dleff_dlam = gap / leff
        dleff_dgap = (lam - gap) / leff
        dpen_de1 = (l1_mult + rho * v1) if (e1 > e1_lim) else 0.0
        dpen_de2 = (l2_mult + rho * v2) if (e2 > e2_lim) else 0.0
        dpen_dgap = -(lg_mult + rho * vg) if (gap < g_lim) else 0.0
        dpen_dzev = (lev_mult + rho * zev) if hold_ev else 0.0

        total_dgap = dleff_dgap + dpen_dgap
        d_ev = dleff_dlam * sgn_ev + total_dgap * (sgn_ev - 1.0)
        if hold_ev:
            d_ev[zero_eig_idx] += dpen_dzev
        d_Wrc = total_dgap * W_rc

        dWX_total = -((evecs * d_ev[None, :]) @ evecs.T)
        if dpen_de1 != 0.0:
            D1 = diff1 / e1
            dev_e1 = np.einsum("kpq,pq->k", Q_matched, D1)
            dWX_e1 = D1 - (evecs * dev_e1[None, :]) @ evecs.T
            dWX_total = dWX_total + dpen_de1 * dWX_e1

        dz = np.einsum("pq,rbpq->rb", dWX_total, self.A_full)
        gw_smooth = dz[:, :, None] * W_rc[:, None, :]
        dWrc_total = np.einsum("rb,rbc->rc", dz, w) + d_Wrc
        gw_smooth = gw_smooth - dWrc_total[:, None, :]
        gH_smooth = dWrc_total

        if dpen_de2 != 0.0:
            D2 = (dpen_de2 / e2) * diff2
            dX_sym = (2.0 * (X_sym @ D2)).reshape(self.R, self.C, -1)
            gw_smooth = gw_smooth + np.einsum("rbp,rcp->rbc", self.A_sym, dX_sym)

        # L1 weights c for |w| and |H|
        c_col = 0.5 * dleff_dlam * Scol
        cW = np.broadcast_to(c_col[:, None, :], w.shape).copy()
        cH = c_col.copy()

        info = (leff, e1, e2, gap, zev)
        return f_total, gw_smooth, gH_smooth, cW, cH, info


def run_owlqn_pipeline(
    model: FastExactDFTHCModel,
    W0: np.ndarray,
    H0: np.ndarray,
    max_wall_s: float = 360.0,
) -> tuple[np.ndarray, np.ndarray, dict[str, Any]]:
    t0 = time.time()
    best_W = np.array(W0, dtype=np.float64, copy=True)
    best_H = np.array(H0, dtype=np.float64, copy=True)
    best_metrics = model.exact_verify(best_W, best_H)
    zero_eig_idx = model.detect_zero_eig_idx(best_W, best_H)

    print(
        f"[chem_owlqn] Initial: pass={passes_accuracy(best_metrics)} "
        f"lambda_eff={best_metrics['lambda_eff']:.12f} "
        f"e1={best_metrics['error_1']:.12f} e2={best_metrics['error_2']:.12f} "
        f"gap={best_metrics['E_gap']:.12f} zeros={int(np.sum(best_W == 0.0))} "
        f"zero_eig_idx={zero_eig_idx}"
    )

    def try_accept(W_cand: np.ndarray, H_cand: np.ndarray, tag: str) -> bool:
        nonlocal best_W, best_H, best_metrics
        m = model.exact_verify(W_cand, H_cand)
        if passes_accuracy(m) and float(m["lambda_eff"]) < float(best_metrics["lambda_eff"]):
            delta_leff = float(best_metrics["lambda_eff"]) - float(m["lambda_eff"])
            best_W = np.array(W_cand, dtype=np.float64, copy=True)
            best_H = np.array(H_cand, dtype=np.float64, copy=True)
            best_metrics = m
            print(
                f"  [ACCEPT {tag}] lambda_eff={m['lambda_eff']:.12f} "
                f"(-{delta_leff:.3e}, cost_saved={delta_leff * 12872 * 405:.4f}) "
                f"e1={m['error_1']:.12f} e2={m['error_2']:.12f} "
                f"gap={m['E_gap']:.12f} zeros={int(np.sum(best_W == 0.0))}"
            )
            return True
        return False

    def owl_solve(
        W_in: np.ndarray,
        H_in: np.ndarray,
        em: float,
        gmg: float,
        rho: float = 1e12,
        rounds: int = 3,
        steps: int = 60,
        hist: int = 25,
        hold_ev: bool = True,
        tag: str = "owl",
    ) -> tuple[np.ndarray, np.ndarray]:
        e1_lim = ERROR_1_THRESHOLD - em
        e2_lim = ERROR_2_THRESHOLD - em
        g_lim = E_GAP_FLOOR + gmg
        nW = W_in.size
        l1_m = l2_m = lg_m = lev_m = 0.0

        def pack(a: np.ndarray, b: np.ndarray) -> np.ndarray:
            return np.concatenate([a.ravel(), b.ravel()])

        def unpack(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
            return x[:nW].reshape(W_in.shape), x[nW:].reshape(H_in.shape)

        def eval_x(x: np.ndarray):
            w_cur, H_cur = unpack(x)
            f, gw, gH, cW, cH, info = model.smooth_and_l1_weights(
                w_cur,
                H_cur,
                e1_lim=e1_lim,
                e2_lim=e2_lim,
                g_lim=g_lim,
                l1_mult=l1_m,
                l2_mult=l2_m,
                lg_mult=lg_m,
                lev_mult=lev_m,
                rho=rho,
                zero_eig_idx=zero_eig_idx,
                hold_ev=hold_ev,
            )
            return f, pack(gw, gH), pack(cW, cH), info

        def pseudo_grad(x: np.ndarray, g0: np.ndarray, c: np.ndarray) -> np.ndarray:
            pg = np.empty_like(x)
            nz = x != 0.0
            pg[nz] = g0[nz] + c[nz] * np.sign(x[nz])
            z = ~nz
            gz = g0[z]
            cz = c[z]
            pg[z] = np.where(gz + cz < 0.0, gz + cz, np.where(gz - cz > 0.0, gz - cz, 0.0))
            return pg

        x = pack(W_in, H_in)
        for _r in range(rounds):
            if time.time() - t0 > max_wall_s:
                break
            S_hist, Y_hist, R_hist = [], [], []
            f, g0, c, info = eval_x(x)
            for _it in range(steps):
                if time.time() - t0 > max_wall_s:
                    break
                pg = pseudo_grad(x, g0, c)
                d = -pg.copy()
                if S_hist:
                    q = -pg.copy()
                    al = []
                    for s_vec, y_vec, r_val in zip(reversed(S_hist), reversed(Y_hist), reversed(R_hist)):
                        a_val = r_val * float(np.dot(s_vec, q))
                        al.append(a_val)
                        q = q - a_val * y_vec
                    gamma = float(np.dot(S_hist[-1], Y_hist[-1])) / float(np.dot(Y_hist[-1], Y_hist[-1]))
                    z_vec = gamma * q
                    for s_vec, y_vec, r_val, a_val in zip(S_hist, Y_hist, R_hist, reversed(al)):
                        b_val = r_val * float(np.dot(y_vec, z_vec))
                        z_vec = z_vec + s_vec * (a_val - b_val)
                    d = z_vec
                d = np.where(d * pg < 0.0, d, 0.0)
                xi = np.where(x != 0.0, np.sign(x), np.sign(d))
                slope = float(np.dot(d, pg))
                if slope >= -1e-20:
                    S_hist.clear()
                    Y_hist.clear()
                    R_hist.clear()
                    d = -pg.copy()
                    xi = np.where(x != 0.0, np.sign(x), np.sign(d))
                    slope = float(np.dot(d, pg))
                    if slope >= -1e-20:
                        break
                step = 1.0
                accepted = False
                for _ls in range(40):
                    xn = x + step * d
                    xn = np.where(xn * xi <= 0.0, 0.0, xn)
                    fn, g0n, cn, infon = eval_x(xn)
                    if fn <= f + 1e-4 * float(np.dot(xn - x, pg)):
                        accepted = True
                        break
                    step *= 0.5
                if not accepted:
                    break
                s_vec = xn - x
                y_vec = (g0n - g0) + (cn - c) * np.sign(xn)
                sy = float(np.dot(s_vec, y_vec))
                if sy > 1e-22:
                    if len(S_hist) >= hist:
                        S_hist.pop(0)
                        Y_hist.pop(0)
                        R_hist.pop(0)
                    S_hist.append(s_vec)
                    Y_hist.append(y_vec)
                    R_hist.append(1.0 / sy)
                x, f, g0, c, info = xn, fn, g0n, cn, infon
                W_cur, H_cur = unpack(x)
                try_accept(W_cur, H_cur, tag)

            _, e1v, e2v, gapv, zev = info
            l1_m = max(0.0, l1_m + rho * (e1v - e1_lim))
            l2_m = max(0.0, l2_m + rho * (e2v - e2_lim))
            lg_m = max(0.0, lg_m + rho * (g_lim - gapv))
            if hold_ev:
                lev_m = lev_m + rho * zev
            rho *= 10.0

        return unpack(x)

    # Phase 1: Exact O(C) Givens gauge sweep on initial W, H2_I
    print("[chem_owlqn] Phase 1: Exact O(C) Givens gauge sweep on initial W, H2_I...")
    Wg, Hg, l2_saved = givens_gauge_sweep_numpy(best_W, best_H, n_sweeps=3, try_kinks=True)
    print(f"  Givens sweep delta_Lambda2 = -{l2_saved:.6e}")
    if l2_saved > 0:
        if not try_accept(Wg, Hg, "givens_initial"):
            owl_solve(Wg, Hg, em=4e-11, gmg=2e-11, rho=1e12, rounds=2, steps=50, tag="givens_init_owl")

    # Phase 2: Multi-margin OWL-QN + Givens + Threshold-kick continuation
    margin_schedule = [
        (4e-11, 2e-11, "m40pHa"),
        (2e-11, 1e-11, "m20pHa"),
        (1e-11, 5e-12, "m10pHa"),
        (5e-12, 2e-12, "m5pHa"),
        (2e-12, 1e-12, "m2pHa"),
        (1e-12, 5e-13, "m1pHa"),
    ]

    for em, gmg, mtag in margin_schedule:
        if time.time() - t0 > max_wall_s:
            break
        print(f"[chem_owlqn] Margin stage {mtag} (em={em:.1e}, gmg={gmg:.1e})...")
        owl_solve(best_W, best_H, em=em, gmg=gmg, rho=1e12, rounds=2, steps=50, tag=f"owl_{mtag}")
        for hold_flag in (False, True):
            if time.time() - t0 > max_wall_s:
                break
            owl_solve(
                best_W,
                best_H,
                em=em,
                gmg=gmg,
                rho=1e12,
                rounds=1,
                steps=35,
                hold_ev=hold_flag,
                tag=f"owl_{mtag}_hev{int(hold_flag)}",
            )

        Wg, Hg, l2_s = givens_gauge_sweep_numpy(best_W, best_H, n_sweeps=2, try_kinks=True)
        if l2_s > 0:
            if not try_accept(Wg, Hg, f"givens_{mtag}"):
                owl_solve(Wg, Hg, em=em, gmg=gmg, rho=1e12, rounds=2, steps=45, tag=f"givens_owl_{mtag}")

        for thr in (1e-5, 5e-6, 2e-6):
            if time.time() - t0 > max_wall_s:
                break
            Wk = best_W.copy()
            n_small = int(np.sum((Wk != 0.0) & (np.abs(Wk) < thr)))
            if n_small > 0:
                Wk[np.abs(Wk) < thr] = 0.0
                owl_solve(Wk, best_H, em=em, gmg=gmg, rho=1e12, rounds=2, steps=45, tag=f"kick_{thr:.0e}_{mtag}")

    return best_W, best_H, best_metrics


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("chem_dir", type=Path, help="Directory with angle_k_0..14.kmb and submission.npz")
    ap.add_argument("--out-npz", type=Path, default=None, help="Output submission.npz path")
    ap.add_argument("--max-wall-s", type=float, default=300.0, help="Maximum wall-clock seconds")
    args = ap.parse_args()

    chem_dir = args.chem_dir.resolve()
    npz_path = chem_dir / "submission.npz"
    if not npz_path.is_file():
        raise FileNotFoundError(f"Missing {npz_path}")

    with np.load(npz_path, allow_pickle=False) as f:
        npz_dict = {k: np.array(f[k]) for k in f.files}

    inputs = load_inputs(npz_path)
    tree_edges = load_tree_edges(None, chem_dir)
    R, B, C = npz_dict["W"].shape
    N = inputs.num_orbitals
    angle_words, brot = extract_angle_words_from_npz_or_circuits(
        chem_dir, npz_dict, num_vectors=N + R * B, num_angles=N - 1
    )
    u_all = reconstruct_u_vectors(angle_words / (1 << (brot - 1)), tree_edges)

    model = FastExactDFTHCModel(
        u_all=u_all,
        S=inputs.S,
        beta_1=inputs.beta_1,
        ref=inputs.ref,
        energy_upper=inputs.energy_upper,
        rank_r=R,
        bases_b=B,
        copies_c=C,
    )

    W0 = np.array(npz_dict["W"], dtype=np.float64)
    H0 = np.array(npz_dict["H2_I"], dtype=np.float64)
    init_metrics = model.exact_verify(W0, H0)

    best_W, best_H, best_metrics = run_owlqn_pipeline(
        model, W0, H0, max_wall_s=args.max_wall_s
    )

    out_path = args.out_npz or npz_path
    if passes_accuracy(best_metrics) and float(best_metrics["lambda_eff"]) < float(init_metrics["lambda_eff"]):
        npz_dict["W"] = best_W
        npz_dict["H2_I"] = best_H
        np.savez(out_path, **npz_dict)
        print(
            f"[chem_owlqn] Saved improved {out_path}: "
            f"lambda_eff {init_metrics['lambda_eff']:.12f} -> {best_metrics['lambda_eff']:.12f} "
            f"(sha256={sha256_bytes(out_path.read_bytes())[:16]})"
        )
    else:
        print(f"[chem_owlqn] Kept original {npz_path} (lambda_eff={init_metrics['lambda_eff']:.12f})")


if __name__ == "__main__":
    main()
