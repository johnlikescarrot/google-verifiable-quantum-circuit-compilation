# Copyright 2026 prvsiyan (Kaggle). Licensed under the Apache License, Version 2.0.
# Written for the notebook prvsiyan/verifier-guided-quantum-circuit-optimization.
"""Exact gauge step for the dfthcsos weights. For each rank r the 44 columns of (W_r stacked on H2_I_r) can be rotated by
any orthogonal Q: X-space Gram sum_c X_rc (x) X_rc, the one-body matrix (through sum_c W_native_rc X_rc) and sum W_native^2
are invariant, so error_1, error_2, E_gap and the eigenvalues do not move, while the two-body LCU norm
0.25 * sum_c (||w_c||_1 + |H2_I_c|)^2 = 0.25 * sum_c ||A_c||_1^2 does. This script lowers it by Jacobi sweeps of plane
rotations with a 1-D search per column pair.   usage: gauge_sweep.py IN.npz OUT.npz [sweeps=3]"""
import sys, numpy as np, time
src, out = sys.argv[1], sys.argv[2]; SW = int(sys.argv[3]) if len(sys.argv) > 3 else 3
z = np.load(src); W = z['W'].astype(np.float64).copy(); H = z['H2_I'].astype(np.float64).copy()
R, B, C = W.shape
TH = np.linspace(-np.pi / 4, np.pi / 4, 257); CT, ST = np.cos(TH), np.sin(TH)
def f(x, y, c, s):
    return np.abs(c * x + s * y).sum() ** 2 + np.abs(-s * x + c * y).sum() ** 2
def best_theta(x, y):
    xr = np.abs(np.outer(CT, x) + np.outer(ST, y)).sum(1); yr = np.abs(-np.outer(ST, x) + np.outer(CT, y)).sum(1)
    v = xr ** 2 + yr ** 2; k = int(np.argmin(v))
    lo, hi = TH[max(k - 1, 0)], TH[min(k + 1, len(TH) - 1)]
    g = (np.sqrt(5) - 1) / 2; a, b = lo, hi
    c1, c2 = b - g * (b - a), a + g * (b - a); f1, f2 = f(x, y, np.cos(c1), np.sin(c1)), f(x, y, np.cos(c2), np.sin(c2))
    for _ in range(40):
        if f1 < f2: b, c2, f2 = c2, c1, f1; c1 = b - g * (b - a); f1 = f(x, y, np.cos(c1), np.sin(c1))
        else: a, c1, f1 = c1, c2, f2; c2 = a + g * (b - a); f2 = f(x, y, np.cos(c2), np.sin(c2))
    t = 0.5 * (a + b); return t, f(x, y, np.cos(t), np.sin(t))
tot0 = 0.25 * sum((np.abs(W[r]).sum(0) + np.abs(H[r])) ** 2 for r in range(R)).sum(); t0 = time.time()
print('lambda_h2 start', tot0, flush=True)
for sw in range(SW):
    nrot = 0; gain = 0.0
    for r in range(R):
        A = np.vstack([W[r], H[r][None, :]])          # (B+1, C)
        for i in range(C):
            for j in range(i + 1, C):
                x, y = A[:, i].copy(), A[:, j].copy(); f0 = np.abs(x).sum() ** 2 + np.abs(y).sum() ** 2
                t, ft = best_theta(x, y)
                if ft < f0 - 1e-13:
                    c, s = np.cos(t), np.sin(t); A[:, i] = c * x + s * y; A[:, j] = -s * x + c * y; nrot += 1; gain += 0.25 * (f0 - ft)
        W[r] = A[:B]; H[r] = A[B]
    tot = 0.25 * sum((np.abs(W[r]).sum(0) + np.abs(H[r])) ** 2 for r in range(R)).sum()
    print(f'sweep {sw} rotations {nrot} gain {gain:.3e} lambda_h2 {tot:.10f} {time.time()-t0:.0f}s', flush=True)
    if gain < 1e-9: break
np.savez(out, W=W, H2_I=H)
