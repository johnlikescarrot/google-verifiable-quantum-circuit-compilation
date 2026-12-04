# Copyright 2026 prvsiyan (Kaggle). Licensed under the Apache License, Version 2.0.
# Written for the notebook prvsiyan/verifier-guided-quantum-circuit-optimization.
"""LP of the invsqrt rotation angles with extra candidate rotations (qubit values recorded at given lines).
Maximises the smallest margin min_x (tol(x) - |error(x)|) over the 33 shipped angles plus the candidates' angles.
If even all candidates together do not raise the margin by ~2.9x, no single added rotation pays (each costs ~7 Toffoli-eq).
usage: lp_extra.py SIM.npz CAND.npz OUT.json [max_candidates]"""
import sys, json, numpy as np, time
from fractions import Fraction
from scipy.optimize import linprog
z = np.load(sys.argv[1]); cz = np.load(sys.argv[2]); out = sys.argv[3]
KMAX = int(sys.argv[4]) if len(sys.argv) > 4 else 10 ** 9
MAXX = 3 * (2 ** 10 - 2) ** 2
xs = np.arange(1, MAXX + 1, dtype=np.float64); n = xs.size
theta0 = np.array([float(Fraction(s)) for s in z['theta']]); K0 = theta0.size
B0 = np.unpackbits(z['b'], axis=1)[:, :n]
C = np.unpackbits(cz['C'], axis=1)[:, :n]; meta = cz['meta']
# drop candidates equal to an existing rotation bit or its complement
keys0 = {np.packbits(b).tobytes() for b in B0} | {np.packbits(1 - b).tobytes() for b in B0}
keep = [i for i in range(C.shape[0]) if np.packbits(C[i]).tobytes() not in keys0][:KMAX]
C = C[keep]; meta = meta[keep]
print('candidates kept', len(keep), flush=True)
Ball = np.vstack([B0, C]).astype(np.float64)       # (K0+Kc) x n
par = np.unpackbits(z['par'])[:n]
target = 1.0 / np.sqrt(xs); tol = 2.0 ** -24 * target
phi0 = np.concatenate([theta0 / 2, np.zeros(C.shape[0])])
base = par * 0.5 + z['fixed'] - target
def errs(phi):
    e = base + phi @ Ball
    return e - np.round(e)
e0 = errs(phi0); m0 = float(np.min(tol - np.abs(e0)))
print('start margin', m0, flush=True)
S = 1e-11; K = Ball.shape[0]
BT = Ball.T
act = set(np.argsort(tol - np.abs(e0))[:40000].tolist()); t0 = time.time()
for rnd in range(40):
    idx = np.array(sorted(act)); A = BT[idx]; r = e0[idx] / S; t = tol[idx] / S
    Aub = np.vstack([np.hstack([A, np.ones((idx.size, 1))]), np.hstack([-A, np.ones((idx.size, 1))])])
    bub = np.concatenate([t - r, t + r]); c = np.zeros(K + 1); c[-1] = -1
    bounds = [(None, None)] * K0 + [(-1e3, 1e3)] * (K - K0) + [(None, None)]
    res = linprog(c, A_ub=Aub, b_ub=bub, bounds=bounds, method='highs')
    assert res.status == 0, res.message
    d = res.x[:-1] * S; mlp = res.x[-1] * S
    e = errs(phi0 + d); marg = tol - np.abs(e); mall = float(marg.min())
    viol = np.flatnonzero(marg < mlp * (1 - 1e-6))
    print(f'round {rnd} active {idx.size} lp margin {mlp:.6e} true {mall:.6e} violators {viol.size} {time.time()-t0:.0f}s', flush=True)
    if viol.size == 0: break
    act |= set(viol[np.argsort(marg[viol])[:40000]].tolist())
w = d[K0:]
order = np.argsort(-np.abs(w))[:20]
print('largest candidate angles (turns):', [(str(meta[i]), float(w[i])) for i in order])
json.dump(dict(margin=mall, margin0=m0, ncand=int(C.shape[0]), top=[(str(meta[i]), float(w[i])) for i in order]), open(out, 'w'), indent=1)
