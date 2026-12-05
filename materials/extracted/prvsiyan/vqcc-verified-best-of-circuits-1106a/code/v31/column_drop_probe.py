"""For each (rank r, column c): error_2 if that column is removed with everything else fixed, and its share of lambda_h2.
Cost model: T(C=45) = 13358 vs 13436 (-0.58%); the refit's error_2 multiplier is about 0.75 lambda_eff per mHa.
usage: column_drop_probe.py BASE_NPZ REFIT_NPZ"""
import sys, os, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chemlib import *
P = Problem(sys.argv[1]); z = np.load(sys.argv[2]); w = z['W'].astype(np.float64); hB = z['H2_I'].astype(np.float64)
m = P.official(w, hB); print('official', json.dumps(m))
R, B, C = w.shape
e2sq, Q = P.residual(w)                 # ||D||^2 and P D P^T
# X_rc = sum_b w_rbc P_rb ; X^T D X = sum_bb' w_rbc w_rb'c Q[(r,b),(r,b')] ; ||X||^2 = sum_bb' w w G
Qr = Q.reshape(R, B, R, B); Gr = P.G.reshape(R, B, R, B)
rows = []
for r in range(R):
    Qrr = Qr[r, :, r, :]; Grr = Gr[r, :, r, :]
    for c in range(C):
        x = w[r, :, c]
        xDx = x @ Qrr @ x; xx = x @ Grr @ x
        new = e2sq - 2 * xDx + xx * xx
        a = np.abs(w[r, :, c]).sum() + abs(hB[r, c])
        rows.append((float(np.sqrt(max(new, 0))) - float(np.sqrt(e2sq)), r, c, 0.25 * a * a, float(xx)))
rows.sort()
print('base error_2', np.sqrt(e2sq))
for d, r, c, l1, xx in rows[:15]:
    print(f'r {r} c {c}: d_error_2 {d*1e3:+.5f} mHa, lambda_h2 share {l1:.4f}, ||X||^2 {xx:.3e}')
best = {}
for d, r, c, l1, xx in rows:
    if r not in best: best[r] = (d, c, l1)
print('cheapest per rank (mHa):', {r: round(v[0]*1e3, 4) for r, v in best.items()}, 'sum', round(sum(v[0] for v in best.values())*1e3, 4))
