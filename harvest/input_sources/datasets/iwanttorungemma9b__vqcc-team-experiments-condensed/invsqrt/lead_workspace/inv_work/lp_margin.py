import numpy as np, time
from scipy.optimize import linprog
Z = np.load('Z.npy').astype(np.float64); err = np.load('err_units.npy').astype(np.float64); tol = np.load('tol_units.npy').astype(np.float64)
S = 1e-6  # scale units
e = err * S; t = tol * S
N, R = Z.shape
marg = t - np.abs(e)
act = set(np.argsort(marg)[:30000].tolist()) | set(np.random.default_rng(0).choice(N, 20000, replace=False).tolist())
best = None
for it in range(30):
    idx = np.array(sorted(act))
    Zi = Z[idx]; ei = e[idx]; ti = t[idx]
    # vars: d (R), s ; minimize -s
    # e + Zd + s <= t ;  -e - Zd + s <= t
    A = np.vstack([np.hstack([Zi, np.ones((len(idx), 1))]), np.hstack([-Zi, np.ones((len(idx), 1))])])
    b = np.concatenate([ti - ei, ti + ei])
    c = np.zeros(R + 1); c[-1] = -1
    t0 = time.time()
    res = linprog(c, A_ub=A, b_ub=b, bounds=[(-1e6, 1e6)] * R + [(None, None)], method='highs')
    d, s = res.x[:R], res.x[-1]
    full = t - np.abs(e + Z @ d)
    m = full.min()
    print(f'it {it} active {len(idx)} lp s={s/S/2**64:.4e} true min margin={m/S/2**64:.4e} turns  ({time.time()-t0:.1f}s)', flush=True)
    if best is None or m > best[0]: best = (m, d.copy())
    viol = np.flatnonzero(full < s - 1e-9)
    if len(viol) == 0: break
    add = viol[np.argsort(full[viol])[:20000]]
    act |= set(add.tolist())
m, d = best
np.save('lp_delta_units.npy', d / S)
print('BEST min margin turns', m / S / 2**64, 'vs 3.1766e-12; gain factor', m / S / 2**64 / 3.176595813648986e-12)
import math
for F in [m / S / 2**64 / 3.176595813648986e-12]:
    print('T saved per rotation', 0.56 * math.log2(F), 'Toffoli-eq saved', 0.56 * math.log2(F) * 41 / 4)
