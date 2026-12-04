#!/usr/bin/env python3
"""Exact O(M * K^2) DF-THC continuous + Givens-quantized trainer for FeMoCo76o113e.

Given (R, B, C), initializes (U, W) via either:
  - 'warm': prune smallest basis vectors / copies from baseline (9, 127, 45)
  - 'cholesky': pivoted Cholesky of shifted M2 -> balanced orbital-similarity
                clustering into R groups of C -> greedy OMP eigenvector basis
                selection -> fast per-group symmetric THC L-BFGS prefit
Then runs multi-stage global L-BFGS-B minimizing:
  ||sum_{r,c} X_{r,c} (x) X_{r,c} - M2||_F^2 + reg_l1 * 0.25 * sum_{r,c} (sum_b ||u_{r,b}||^2 * sqrt(w_{r,b,c}^2 + eps^2))^2
where the exact Frobenius term uses the O(M * K^2) Gram identity against M2's
top-K_ref (600) eigenvectors (tail error < 0.6 mHa), then evaluates exact error_2,
optimal W_rho_c (H2_I) for E_gap >= E_GAP_FLOOR, lambda_eff, and exact SpinFreeData_V1 costs.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time

import numpy as np
from scipy.optimize import minimize

N = 76
IU, JU = np.triu_indices(N)
M = len(IU)  # 2926
SC = np.where(IU == JU, 1.0, np.sqrt(2.0))
DIAG = np.arange(N)


def load_femoco(verifiers_root: pathlib.Path, baseline_npz: pathlib.Path):
    sys.path.insert(0, str(verifiers_root))
    from dfthcsos import verify as dv
    from dfthcsos.scoreinfra import dfthc_math as dm

    fcidump = dv.check_fcidump()
    ref = dv.load_reference(fcidump)
    params = dv.load_factorization(baseline_npz)
    params.update(dv.load_fixed_shifts())
    w0, Wbig0, S, beta_1 = dv.native_inputs(params)
    z = np.load(baseline_npz, allow_pickle=False)
    U0 = z["U"].astype(np.float64)
    tree0 = z["tree_edges"].astype(np.int64)
    return dv, dm, ref, S, float(beta_1), U0, w0, Wbig0, tree0, params


def build_M2_factor(tei: np.ndarray, S: np.ndarray, k_ref: int = 600):
    M2_t = tei.astype(np.float64).copy()
    M2_t[:, :, DIAG, DIAG] += 0.5 * S[:, :, None]
    M2_t[DIAG, DIAG, :, :] += 0.5 * S[None, :, :]
    M2 = M2_t[IU, JU][:, IU, JU] * np.outer(SC, SC)
    del M2_t
    ev, ec = np.linalg.eigh(M2)
    idx = np.argsort(ev)[::-1]
    ev, ec = ev[idx], ec[:, idx]
    pos = np.maximum(ev[:k_ref], 0.0)
    Z = ec[:, :k_ref] * np.sqrt(pos)[None, :]
    z_norm_sq = float(np.sum(ev[:k_ref] ** 2))
    tail_sq = float(np.sum(ev[k_ref:] ** 2))
    return Z, z_norm_sq, tail_sq, ev


def pivoted_cholesky(Z: np.ndarray, K: int):
    diag = np.sum(Z ** 2, axis=1).copy()
    L = np.zeros((Z.shape[0], K), dtype=np.float64)
    for k in range(K):
        p = int(np.argmax(diag))
        if diag[p] <= 1e-14:
            return L[:, :k]
        col = Z @ Z[p]
        if k > 0:
            col -= L[:, :k] @ L[p, :k]
        L[:, k] = col / np.sqrt(diag[p])
        diag = np.maximum(0.0, diag - L[:, k] ** 2)
    return L


def balanced_kmeans(feat: np.ndarray, R: int, C: int, seed: int = 0) -> np.ndarray:
    K = R * C
    rng = np.random.default_rng(seed)
    # Farthest-point init (deterministic + small jitter via seed)
    first = int(rng.integers(0, K))
    cent = [feat[first]]
    for _ in range(1, R):
        sims = np.max(feat @ np.asarray(cent).T, axis=1)
        cent.append(feat[int(np.argmin(sims))])
    cent_arr = np.asarray(cent, dtype=np.float64)
    asgn = np.full(K, -1, dtype=int)
    for _ in range(35):
        sim = feat @ cent_arr.T
        asgn.fill(-1)
        cnt = np.zeros(R, dtype=int)
        if R >= 2:
            top2 = np.partition(sim, -2, axis=1)[:, -2]
            margin = sim.max(axis=1) - top2
        else:
            margin = np.zeros(K)
        for i in np.argsort(-margin):
            for r in np.argsort(-sim[i]):
                if cnt[r] < C:
                    asgn[i] = r
                    cnt[r] += 1
                    break
        for r in range(R):
            c = feat[asgn == r].mean(axis=0)
            cent_arr[r] = c / (np.linalg.norm(c) + 1e-12)
    return asgn


def init_cholesky(Z: np.ndarray, R: int, B: int, C: int, prefit_iters: int = 120, seed: int = 0):
    K = R * C
    L = pivoted_cholesky(Z, K)
    if L.shape[1] < K:
        pad = np.zeros((M, K - L.shape[1]))
        L = np.hstack([L, pad])
    Xk = np.zeros((K, N, N), dtype=np.float64)
    vals = (L / SC[:, None]).T
    Xk[:, IU, JU] = vals
    Xk[:, JU, IU] = vals

    # Pick best of 5 clustering seeds by total intra-cluster orbital compactness
    feat = np.sum(Xk ** 2, axis=2)
    feat /= np.linalg.norm(feat, axis=1, keepdims=True) + 1e-12
    best_asgn, best_score = None, -1.0
    for s in range(5):
        a = balanced_kmeans(feat, R, C, seed=seed + s)
        sc_val = sum(float(np.linalg.norm(feat[a == r].sum(axis=0))) for r in range(R))
        if sc_val > best_score:
            best_score, best_asgn = sc_val, a
    asgn = best_asgn
    assert asgn is not None

    U = np.zeros((R, B, N), dtype=np.float64)
    W = np.zeros((R, B, C), dtype=np.float64)
    rng = np.random.default_rng(seed)

    for r in range(R):
        idx = np.where(asgn == r)[0]
        Xr = Xk[idx]  # (C, N, N)
        Yr = L[:, idx]  # (M, C)
        cands_u, cands_s = [], []
        for c in range(C):
            e, v = np.linalg.eigh(Xr[c])
            for j in range(N):
                if abs(e[j]) > 1e-4:
                    cands_u.append(v[:, j])
                    cands_s.append(abs(e[j]))
        # Also include top atomic basis vectors in active orbitals
        orb_e = np.sum(Xr ** 2, axis=(0, 2))
        for p in np.argsort(-orb_e)[:min(N, B)]:
            ep = np.zeros(N); ep[p] = 1.0
            cands_u.append(ep); cands_s.append(float(np.sqrt(orb_e[p])) * 0.5)
        cands_u_arr = np.asarray(cands_u, dtype=np.float64)
        ord_s = np.argsort(cands_s)[::-1][:min(len(cands_s), max(4 * B, 200))]
        cands_u_arr = cands_u_arr[ord_s]
        Phi_c = (cands_u_arr[:, IU] * cands_u_arr[:, JU]) * SC[None, :]
        res = Yr.copy()
        used = np.zeros(len(cands_u_arr), dtype=bool)
        chosen = []
        for _ in range(min(B, len(cands_u_arr))):
            proj = np.sum((Phi_c @ res) ** 2, axis=1)
            proj[used] = -1.0
            b_idx = int(np.argmax(proj))
            used[b_idx] = True
            chosen.append(b_idx)
            q = Phi_c[b_idx]
            res = res - np.outer(q, q @ res) / (np.dot(q, q) + 1e-12)
        Ur = cands_u_arr[chosen]
        if Ur.shape[0] < B:
            ex = rng.normal(size=(B - Ur.shape[0], N))
            ex /= np.linalg.norm(ex, axis=1, keepdims=True)
            Ur = np.vstack([Ur, ex])
        Phi_r = (Ur[:, IU] * Ur[:, JU]) * SC[None, :]
        Wr = np.linalg.lstsq(Phi_r.T, Yr, rcond=1e-4)[0]

        if prefit_iters > 0:
            # Per-group symmetric THC L-BFGS prefit against Xr
            x0 = np.concatenate([Ur.ravel(), Wr.ravel()])
            def fg_loc(x):
                u = x[:B * N].reshape(B, N)
                w = x[B * N:].reshape(B, C)
                ph = (u[:, IU] * u[:, JU]) * SC[None, :]  # (B, M)
                E = ph.T @ w - Yr  # (M, C)
                loss = 0.5 * float(np.sum(E * E))
                gw = ph @ E  # (B, C)
                gph = (E @ w.T) * SC[:, None]  # (M, B)
                G = np.zeros((B, N, N), dtype=np.float64)
                gt = gph.T
                G[:, IU, JU] = gt
                G[:, JU, IU] = gt
                gu = np.einsum("bpq,bq->bp", G, u) + G[:, DIAG, DIAG] * u
                return loss, np.concatenate([gu.ravel(), gw.ravel()])
            opt = minimize(fg_loc, x0, jac=True, method="L-BFGS-B", options={"maxiter": prefit_iters, "ftol": 1e-13})
            Ur = opt.x[:B * N].reshape(B, N)
            Wr = opt.x[B * N:].reshape(B, C)
        rn = np.linalg.norm(Ur, axis=1, keepdims=True)
        U[r] = Ur / np.maximum(rn, 1e-12)
        W[r] = Wr * (rn ** 2)
    return U, W


def init_warm(U0: np.ndarray, w0: np.ndarray, R: int, B: int, C: int, seed: int = 0):
    assert R == U0.shape[0] and B <= U0.shape[1] and C <= w0.shape[2]
    U = np.zeros((R, B, N), dtype=np.float64)
    W = np.zeros((R, B, C), dtype=np.float64)
    for r in range(R):
        keep_b = np.sort(np.argsort(np.linalg.norm(w0[r], axis=1))[-B:])
        wb = w0[r, keep_b, :]
        keep_c = np.sort(np.argsort(np.linalg.norm(wb, axis=0))[-C:])
        U[r] = U0[r, keep_b, :]
        W[r] = wb[:, keep_c]
    return U, W


def pack_V(U: np.ndarray, W: np.ndarray) -> np.ndarray:
    R, B, _ = U.shape
    C = W.shape[2]
    V = np.empty((M, R * C), dtype=np.float64)
    for r in range(R):
        Ur = U[r]
        Phi = (Ur[:, IU] * Ur[:, JU]) * SC[None, :]
        V[:, r * C:(r + 1) * C] = Phi.T @ W[r]
    return V


def fast_err2(V: np.ndarray, Z: np.ndarray, z_norm_sq: float, tail_sq: float) -> float:
    VtV = V.T @ V
    VtZ = V.T @ Z
    val = float(np.sum(VtV ** 2) - 2.0 * np.sum(VtZ ** 2) + z_norm_sq + tail_sq)
    return float(np.sqrt(max(0.0, val)))


def normalize_UW(U: np.ndarray, W: np.ndarray):
    rn = np.linalg.norm(U, axis=2, keepdims=True)
    Un = U / np.maximum(rn, 1e-12)
    Wn = W * (rn ** 2)
    return Un, Wn


def optimize_stage(U, W, Z, z_norm_sq, tail_sq, reg_l1: float, eps_l1: float, maxiter: int, label: str):
    R, B, _ = U.shape
    C = W.shape[2]
    nU = R * B * N
    # Keep ||u_b|| ~ 1 for conditioning via mild unit-norm penalty
    reg_norm = 1e-3 * max(1.0, reg_l1 * 1e4)
    x0 = np.concatenate([U.ravel(), W.ravel()])
    t0 = time.time()
    n_eval = [0]

    def fg(x):
        u = x[:nU].reshape(R, B, N)
        w = x[nU:].reshape(R, B, C)
        V = np.empty((M, R * C), dtype=np.float64)
        phis = []
        for r in range(R):
            ur = u[r]
            ph = (ur[:, IU] * ur[:, JU]) * SC[None, :]
            phis.append(ph)
            V[:, r * C:(r + 1) * C] = ph.T @ w[r]
        VtV = V.T @ V
        VtZ = V.T @ Z
        f_err = float(np.sum(VtV ** 2) - 2.0 * np.sum(VtZ ** 2) + z_norm_sq + tail_sq)
        gV = 4.0 * (V @ VtV - Z @ VtZ.T)
        gU = np.empty_like(u)
        gW = np.empty_like(w)
        for r in range(R):
            gVr = gV[:, r * C:(r + 1) * C]
            gW[r] = phis[r] @ gVr
            gPhi = (gVr @ w[r].T) * SC[:, None]
            G = np.zeros((B, N, N), dtype=np.float64)
            gt = gPhi.T
            G[:, IU, JU] = gt
            G[:, JU, IU] = gt
            gU[r] = np.einsum("bpq,bq->bp", G, u[r]) + G[:, DIAG, DIAG] * u[r]

        loss = f_err
        rn2 = np.sum(u ** 2, axis=2)  # (R, B)
        if reg_l1 > 0.0:
            aw = np.sqrt(w ** 2 + eps_l1 ** 2)
            s = np.sum(rn2[:, :, None] * aw, axis=1)  # (R, C)
            loss += reg_l1 * 0.25 * float(np.sum(s ** 2))
            ds = 0.5 * reg_l1 * s
            gW += ds[:, None, :] * rn2[:, :, None] * (w / aw)
            drn2 = np.sum(ds[:, None, :] * aw, axis=2)
            gU += 2.0 * drn2[:, :, None] * u
        if reg_norm > 0.0:
            diff_n = rn2 - 1.0
            loss += reg_norm * 0.5 * float(np.sum(diff_n ** 2))
            gU += 2.0 * reg_norm * diff_n[:, :, None] * u

        n_eval[0] += 1
        if n_eval[0] % 200 == 0:
            print(f"  [{label}] eval={n_eval[0]:4d} err2={np.sqrt(max(0.0, f_err))*1000:7.3f} mHa dt={time.time()-t0:.1f}s", flush=True)
        return float(loss), np.concatenate([gU.ravel(), gW.ravel()])

    res = minimize(fg, x0, jac=True, method="L-BFGS-B", options={"maxiter": maxiter, "maxcor": 20, "ftol": 1e-18, "gtol": 1e-11})
    Un, Wn = normalize_UW(res.x[:nU].reshape(R, B, N), res.x[nU:].reshape(R, B, C))
    e2 = fast_err2(pack_V(Un, Wn), Z, z_norm_sq, tail_sq)
    l1sq = 0.25 * float(np.sum(np.sum(np.abs(Wn), axis=1) ** 2))
    print(f"[{label}] DONE it={res.nit} eval={n_eval[0]} err2={e2*1000:.3f} mHa l1sq={l1sq:.2f} dt={time.time()-t0:.1f}s ({res.message})", flush=True)
    return Un, Wn, e2, l1sq


def fit_optimal_Wbig(dm, dv, ref, S, beta_1, U, w):
    """Find W_rho_c (R, C) that minimizes lambda_eff subject to E_gap >= E_GAP_FLOOR.

    Start at W_rc = -sum_b w_{r,b,c} (which minimizes lambda_h2 = 0.25*sum ||w_rc||_1^2),
    then optimize W_rc smoothly with L-BFGS-B targeting lambda_eff + penalty on E_gap < E_GAP_FLOOR.
    """
    R, B, C = w.shape
    X = dm.reconstruct_x(U, w)
    X = np.tril(X) + np.swapaxes(np.tril(X, k=-1), -1, -2)
    h1_thc = ref["oei"] - 0.5 * np.einsum("prrq->pq", ref["tei"])
    nelec = int(ref["electrons"])
    ecore = float(ref["ecore"])
    e_up = float(dv.UPPER_ENERGY)
    eg_floor = float(dv.E_GAP_FLOOR) + 1e-5
    sum_w = np.sum(w, axis=1)  # (R, C)
    l1_w = np.sum(np.abs(w), axis=1)  # (R, C)

    # Initialize W_rc via ridge LS fitting h1_zero ≈ sum W_rc X_rc while staying near -sum_w
    h1_zero = dm.build_h1_prime(h1_thc, S, beta_1, nelec, np.zeros((R, C)), X)
    c_sign = -1.0
    V_x = np.column_stack([(X[r, c][IU, JU] * SC) for r in range(R) for c in range(C)])
    h1_vec = h1_zero[IU, JU] * SC
    w_prior = (-sum_w).ravel()
    # Solve min ||V_x d - (h1_vec - V_x w_prior)||^2 + 0.5 ||d||^2
    rhs = h1_vec - V_x @ w_prior
    A_mat = V_x.T @ V_x + 0.5 * np.eye(R * C)
    W_ls = (w_prior + np.linalg.solve(A_mat, V_x.T @ rhs)).reshape(R, C)
    # Try both -sum_w and W_ls, keep better after quick L-BFGS-B

    def eval_W(W_flat, pen=1e4):
        W_rc = W_flat.reshape(R, C)
        h1p = h1_zero + c_sign * np.einsum("rc,rcpq->pq", W_rc, X)
        ev, evec = np.linalg.eigh(h1p)
        eps = 1e-5
        aev = np.sqrt(ev ** 2 + eps ** 2)
        lh1 = float(np.sum(aev))
        wB = W_rc + sum_w
        awB = np.sqrt(wB ** 2 + eps ** 2)
        s = l1_w + awB
        lh2 = 0.25 * float(np.sum(s ** 2))
        Lam = lh1 + lh2
        E_SOS = ecore - nelec * beta_1 - (lh1 - float(np.sum(ev))) - 0.5 * float(np.sum(W_rc ** 2))
        E_gap = e_up - E_SOS
        # Gradient wrt ev
        dev_lh1 = ev / aev
        dev_eg = dev_lh1 - 1.0  # d(E_gap)/d(ev) = d(-E_SOS)/d(ev) = d(lh1 - sum ev)/d(ev)
        # Want to minimize Lam + pen * max(0, eg_floor - E_gap)^2  and also E_gap!
        # Actual objective: sqrt(E_gap * (2*Lam - E_gap)) when E_gap >= eg_floor
        eg_eff = max(E_gap, eg_floor)
        # Minimize E_gap * (2*Lam - E_gap) + pen * relu(eg_floor - E_gap)^2
        obj = eg_eff * (2.0 * Lam - eg_eff)
        dLam = 2.0 * eg_eff
        dEg = (2.0 * Lam - 2.0 * eg_eff) if E_gap >= eg_floor else 0.0
        if E_gap < eg_floor:
            diff = eg_floor - E_gap
            obj += pen * diff * diff
            dEg -= 2.0 * pen * diff
        # Backprop to h1p
        dev = dLam * dev_lh1 + dEg * dev_eg
        gh1p = (evec * dev[None, :]) @ evec.T
        gW = c_sign * np.einsum("pq,rcpq->rc", gh1p, X)
        gW += dLam * (0.5 * s * (wB / awB))
        gW += dEg * W_rc  # d(E_gap)/d(W_rc) = +W_rc
        return float(obj), gW.ravel()

    x = W_ls.ravel()
    for pen in (1e1, 1e3, 1e5, 1e7):
        res = minimize(eval_W, x, args=(pen,), jac=True, method="L-BFGS-B", options={"maxiter": 400, "ftol": 1e-14})
        x = res.x
    W_opt = x.reshape(R, C)
    h1p = dm.build_h1_prime(h1_thc, S, beta_1, nelec, W_opt, X)
    _, evec = np.linalg.eigh(h1p)
    u_all = np.vstack([evec.T, U.reshape(-1, N)])
    m = dm.evaluate_dfthc_vectors(u_all, w, W_opt, S, beta_1, ref, energy_upper=dv.UPPER_ENERGY)
    return W_opt, m


def encode_tree_greedy(vecs: np.ndarray, edges: np.ndarray, brot: int) -> np.ndarray:
    v = vecs.copy()
    v /= np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-15)
    K = 1 << brot
    mask = K - 1
    sc = (K // 2) / np.pi
    words = np.zeros((v.shape[0], len(edges)), dtype=np.int64)
    for i in range(len(edges) - 1, -1, -1):
        p, c = int(edges[i, 0]), int(edges[i, 1])
        vp, vc = v[:, p].copy(), v[:, c].copy()
        w = np.rint(np.arctan2(vc, vp) * sc).astype(np.int64) & mask
        words[:, i] = w
        th = w * (np.pi / (K // 2))
        cs, sn = np.cos(th), np.sin(th)
        v[:, p] = cs * vp + sn * vc
        v[:, c] = -sn * vp + cs * vc
    return words


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--R", type=int, required=True)
    ap.add_argument("--B", type=int, required=True)
    ap.add_argument("--C", type=int, required=True)
    ap.add_argument("--init", choices=("warm", "cholesky"), default="cholesky")
    ap.add_argument("--prefit-iters", type=int, default=120)
    ap.add_argument("--stage1-iters", type=int, default=1500)
    ap.add_argument("--stage2-iters", type=int, default=1000)
    ap.add_argument("--reg-l1-s1", type=float, default=1e-7)
    ap.add_argument("--reg-l1-s2", type=float, default=2e-6)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--verifiers-root", type=pathlib.Path, required=True)
    ap.add_argument("--baseline-npz", type=pathlib.Path, default=pathlib.Path("assets/baseline/dfthcsos/submission.npz"))
    ap.add_argument("--out-dir", type=pathlib.Path, required=True)
    args = ap.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    tag = f"r{args.R}_b{args.B}_c{args.C}"
    t_all = time.time()
    print(f"=== Training DF-THC shape {tag} (RC={args.R*args.C}, A={N+args.R*args.B}, init={args.init}) ===", flush=True)

    dv, dm, ref, S, beta_1, U0, w0, Wbig0, tree0, base_params = load_femoco(args.verifiers_root, args.baseline_npz)
    Z, z_norm_sq, tail_sq, _ = build_M2_factor(ref["tei"], S, k_ref=600)
    print(f"Loaded FeMoCo & M2 Z600 (tail={np.sqrt(tail_sq)*1000:.2f} mHa) in {time.time()-t_all:.1f}s", flush=True)

    t_init = time.time()
    if args.init == "warm":
        U, W = init_warm(U0, w0, args.R, args.B, args.C, seed=args.seed)
    else:
        U, W = init_cholesky(Z, args.R, args.B, args.C, prefit_iters=args.prefit_iters, seed=args.seed)
    e2_init = fast_err2(pack_V(U, W), Z, z_norm_sq, tail_sq)
    print(f"Init done in {time.time()-t_init:.1f}s: err2_init={e2_init*1000:.2f} mHa", flush=True)

    # Stage 1: pure/near-pure accuracy (check feasibility well below 20 mHa!)
    U1, W1, e2_s1, l1_s1 = optimize_stage(U, W, Z, z_norm_sq, tail_sq, args.reg_l1_s1, 1e-4, args.stage1_iters, f"{tag}-S1")

    # Stage 2: shrink lambda_h2 while preserving accuracy (keep S1 if S2 blows past 18 mHa)
    U2, W2, e2_s2, l1_s2 = optimize_stage(U1, W1, Z, z_norm_sq, tail_sq, args.reg_l1_s2, 1e-4, args.stage2_iters, f"{tag}-S2")
    if e2_s1 <= 0.018 and e2_s2 > 0.0185:
        print("Stage 2 exceeded 18.5 mHa; trying milder reg_l1 = 0.25 * reg_l1_s2 from S1", flush=True)
        U2, W2, e2_s2, l1_s2 = optimize_stage(U1, W1, Z, z_norm_sq, tail_sq, 0.25 * args.reg_l1_s2, 1e-4, args.stage2_iters // 2, f"{tag}-S2b")

    # Evaluate exact continuous verifier metrics for both S1 and S2
    Wbig_s1, m_s1 = fit_optimal_Wbig(dm, dv, ref, S, beta_1, U1, W1)
    Wbig_s2, m_s2 = fit_optimal_Wbig(dm, dv, ref, S, beta_1, U2, W2)

    # Pick best feasible (error_2 <= 0.020), else lowest error_2
    def rank_key(m):
        ok = (m["error_2"] <= 0.020) and (m["E_gap"] >= dv.E_GAP_FLOOR) and (m["Lambda"] > dv.LAMBDA_FLOOR)
        return (0 if ok else 1, m["lambda_eff"] if ok else m["error_2"])

    if rank_key(m_s2) < rank_key(m_s1):
        U_best, W_best, Wbig_best, m_best, picked = U2, W2, Wbig_s2, m_s2, "S2"
    else:
        U_best, W_best, Wbig_best, m_best, picked = U1, W1, Wbig_s1, m_s1, "S1"

    # Compute exact SpinFreeData_V1 helper costs & projected scores for brot=7, 6 (J=5)
    A = N + args.R * args.B
    sel = int(np.ceil(np.log2(A)))
    base_cost = 244296642.57
    proj = {}
    for brot in (7, 6):
        hc = dv.heuristic_costs(N, args.R, args.B, args.C, brot)
        hlp = hc["outer_state_prep_toffoli"] + hc["inner_state_prep_toffoli"] + hc["givens_rotations_toffoli"]
        anc = 128 - sel - 5 * brot
        Q = hc["persistent_qubits"] + 5 * brot + max(hc["temporary_qubits"], anc)
        est_ang_scaled = 2.0 * 3225.0 * (A / 1219.0) * (brot / 7.0)
        # Also exact zero-GPU paired-product lb=3 (L=7, H=ceil(A/8))
        H3 = (A + 7) // 8
        hb3 = int(np.ceil(np.log2(max(2, H3))))
        est_ang_pp = 2.0 * 15 * (4 + max(0, H3 - 1 - hb3) + ((7 * 5 * brot + 1) // 2))
        lam = float(m_best["lambda_eff"])
        cost_sc = lam * (hlp + est_ang_scaled) * Q
        cost_pp = lam * (hlp + est_ang_pp) * Q
        proj[f"brot{brot}"] = {
            "helper_toffoli": int(hlp),
            "Q": int(Q),
            "anc": int(anc),
            "est_ang_scaled": round(est_ang_scaled, 1),
            "est_cost_scaled": round(cost_sc, 1),
            "est_LB_scaled": round(33.62344 * (base_cost / cost_sc) ** (1 / 3), 4) if cost_sc > 0 else 0.0,
            "est_ang_pp_nogpu": round(est_ang_pp, 1),
            "est_cost_pp_nogpu": round(cost_pp, 1),
            "est_LB_pp_nogpu": round(33.62344 * (base_cost / cost_pp) ** (1 / 3), 4) if cost_pp > 0 else 0.0,
        }

    # Save trained continuous checkpoint
    np.savez_compressed(
        args.out_dir / f"{tag}.npz",
        U=U_best,
        W=W_best,
        W_native=Wbig_best,
        tree_edges=tree0,
        U_s1=U1,
        W_s1=W1,
        W_native_s1=Wbig_s1,
    )

    summary = {
        "tag": tag,
        "R": args.R,
        "B": args.B,
        "C": args.C,
        "RC": args.R * args.C,
        "A": A,
        "sel": sel,
        "init": args.init,
        "picked": picked,
        "elapsed_s": round(time.time() - t_all, 1),
        "err2_init_mHa": round(e2_init * 1000, 3),
        "s1": {k: (round(float(v), 6) if isinstance(v, (float, np.floating)) else v) for k, v in m_s1.items()},
        "s2": {k: (round(float(v), 6) if isinstance(v, (float, np.floating)) else v) for k, v in m_s2.items()},
        "best": {k: (round(float(v), 6) if isinstance(v, (float, np.floating)) else v) for k, v in m_best.items()},
        "l1sq_s1": round(l1_s1, 3),
        "l1sq_s2": round(l1_s2, 3),
        "projected": proj,
    }
    (args.out_dir / f"{tag}_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"=== SUMMARY {tag} ===\n{json.dumps(summary, indent=2)}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
