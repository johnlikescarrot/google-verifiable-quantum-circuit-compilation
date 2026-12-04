# Copyright 2026 prvsiyan (Kaggle). Licensed under the Apache License, Version 2.0.
# Written for the notebook prvsiyan/verifier-guided-quantum-circuit-optimization.
"""Refit of the Z_POW rotation angles of an invsqrt circuit: maximise the smallest margin min_x (tol(x) - |error(x)|),
which sets the synthesis eps and so the rotation cost in the official verifier. Linear programme with constraint
generation. The circuit's gates are not changed; only the angle values (and optionally which rotations are kept).
usage: inv_lp.py SIM.npz OUT.json [drop=i,j,...]"""
import sys, json, numpy as np, time
from fractions import Fraction
from scipy.optimize import linprog
z = np.load(sys.argv[1]); out = sys.argv[2]
drop = [int(a) for a in sys.argv[3].split(',')] if len(sys.argv) > 3 and sys.argv[3] else []
MAXX = 3 * (2 ** 10 - 2) ** 2
xs = np.arange(1, MAXX + 1, dtype=np.float64); n = xs.size
theta0 = np.array([float(Fraction(s)) for s in z['theta']]); K = theta0.size
B = np.unpackbits(z['b'], axis=1)[:, :n].astype(np.float32)       # K x n
par = np.unpackbits(z['par'])[:n]
target = 1.0 / np.sqrt(xs); tol = 2.0 ** -24 * target
base = par * 0.5 + z['fixed'] - target
keep = np.array([k for k in range(K) if k not in drop])
def errs(phi):   # phi in turns (theta/2) for kept rotations
    e = base + phi @ B[keep].astype(np.float64)
    return e - np.round(e)
def cost_part(m, nrot):
    eps = np.pi * m / nrot
    return nrot * (0.56 * np.log2(1 / eps) + 5.3) / 4   # Toffoli equivalents of the rotations
phi0 = theta0[keep] / 2
e0 = errs(phi0); m0 = float(np.min(tol - np.abs(e0)))
print('start: rotations', keep.size, 'min margin', m0, 'rotation toffoli-eq', cost_part(m0, keep.size) if m0 > 0 else None, flush=True)
# LP in d = phi - phi0 (scaled by S), and margin m (scaled by S)
S = 1e-11
Bk = B[keep].astype(np.float64).T        # n x k
act = set(np.argsort(tol - np.abs(e0))[:30000].tolist())
phi = phi0.copy(); t0 = time.time()
for rnd in range(60):
    idx = np.array(sorted(act))
    A = Bk[idx]; r = e0[idx] / S; t = tol[idx] / S
    # r + A d <= t - m ;  -(r + A d) <= t - m
    Aub = np.vstack([np.hstack([A, np.ones((idx.size, 1))]), np.hstack([-A, np.ones((idx.size, 1))])])
    bub = np.concatenate([t - r, t + r])
    c = np.zeros(keep.size + 1); c[-1] = -1
    res = linprog(c, A_ub=Aub, b_ub=bub, bounds=[(None, None)] * keep.size + [(None, None)], method='highs')
    assert res.status == 0, res.message
    d = res.x[:-1] * S; mlp = res.x[-1] * S
    phi = phi0 + d
    e = errs(phi); marg = tol - np.abs(e); mall = float(marg.min())
    viol = np.flatnonzero(marg < mlp - 1e-16)
    print(f'round {rnd} active {idx.size} lp margin {mlp:.6e} true margin {mall:.6e} violators {viol.size} {time.time()-t0:.0f}s', flush=True)
    if viol.size == 0: break
    add = viol[np.argsort(marg[viol])[:30000]]
    act |= set(add.tolist())
m1 = mall
print('final: min margin', m1, 'rotation toffoli-eq', cost_part(m1, keep.size), 'vs start', cost_part(m0, keep.size) if m0 > 0 else None)
theta = theta0.copy(); theta[keep] = 2 * phi
json.dump(dict(drop=drop, theta=[repr(float(v)) for v in theta], margin=m1, margin0=m0, nrot=int(keep.size),
               rot_toffoli_eq=cost_part(m1, keep.size)), open(out, 'w'), indent=1)
