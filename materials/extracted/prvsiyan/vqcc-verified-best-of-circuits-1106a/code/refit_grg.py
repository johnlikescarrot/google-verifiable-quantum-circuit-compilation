# Copyright 2026 prvsiyan (Kaggle). Licensed under the Apache License, Version 2.0.
# Written for the notebook prvsiyan/verifier-guided-quantum-circuit-optimization.
"""Reduced-gradient refit of the dfthcsos weights (file 'W') and offsets (file 'H2_I') with the tree, angle
words and loaders fixed. Minimises lambda_eff on the surface error_2 = TAU, E_gap = EFL, with error_1 kept
below its bound. Variables are split in non-negative parts (the L1 terms become linear), the search
direction is an L-BFGS direction of the Lagrangian projected on the tangent space of the two active
constraints, and each trial point is put back on the surface by Newton steps along the constraint
gradients. Every reported point is measured with the official metric code (dfthcsos.scoreinfra.dfthc_math).
usage: refit_grg.py IN_NPZ OUT_DIR [iters=2000]   (IN_NPZ needs W, H2_I and the fixed arrays)"""
import sys, os, json, time, math
import numpy as np, torch
from scipy.optimize import linear_sum_assignment
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chemlib import *
torch.set_num_threads(int(os.environ.get('NT', '3')))
TQ = 14926 * 427
src, out = sys.argv[1], sys.argv[2]
ITERS = int(sys.argv[3]) if len(sys.argv) > 3 else 2000
os.makedirs(out, exist_ok=True)
log = open(out + '/log.txt', 'a')
def say(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); log.write(s + '\n'); log.flush()
P = Problem(os.environ.get('BASE', src))
R, B, C, N = P.R, P.B, P.C, P.N
zz = np.load(src); w0 = zz['W'].astype(np.float64); h0 = zz['H2_I'].astype(np.float64)
m0 = P.official(w0, h0); say('start', json.dumps(m0), 'cost', m0['lambda_eff'] * TQ)
LEFF0 = m0['lambda_eff']
TAU = 0.02 - float(os.environ.get('M2', '3e-9'))
EFL = E_GAP_FLOOR + float(os.environ.get('ME', '3e-9'))
E1MAX = 0.02 - float(os.environ.get('M1', '2e-8'))
EPS = float(os.environ.get('EPS', '1e-6'))
tt = lambda a: torch.tensor(a, dtype=torch.float64)
G = tt(P.G); A = tt(P.A); u = tt(P.u); v1 = tt(P.v1)
c0 = P.Eup - P.ecore + P.eta * P.beta
nW = R * B * C; nH = R * C

class Ref:
    def set(self, w):
        e2, Q = P.residual(w)
        self.e2 = e2; self.Q = tt(Q); self.w = tt(w)
        self.K = torch.block_diag(*torch.einsum('rbc,rdc->rbd', self.w, self.w))
ref = Ref(); ref.set(w0)

def unpack(x):
    p = x[:nW].reshape(R, B, C); n = x[nW:2 * nW].reshape(R, B, C)
    hp = x[2 * nW:2 * nW + nH].reshape(R, C); hn = x[2 * nW + nH:].reshape(R, C)
    return p, n, hp, hn
def to_wh(x):
    p, n, hp, hn = unpack(x); return (p - n), (hp - hn)

def metrics(x, eps):
    p, n, hp, hn = unpack(x)
    w = p - n; hB = hp - hn
    lam_h2 = 0.25 * (((p + n).sum(1) + hp + hn) ** 2).sum()
    H = hB - w.sum(1)
    g = torch.einsum('rc,rbc->rb', H, w)
    h1 = A - torch.einsum('rb,rbp,rbq->pq', g, u, u)
    h1 = 0.5 * (h1 + h1.T)
    lam, V = torch.linalg.eigh(h1)
    al = torch.sqrt(lam * lam + eps * eps) if eps > 0 else lam.abs()
    Lam = al.sum() + lam_h2
    Egap = c0 + (al - lam).sum() + 0.5 * (H ** 2).sum()
    dK = torch.block_diag(*torch.einsum('rbc,rdc->rbd', w, w)) - ref.K
    dKG = dK @ G
    e2sq = ref.e2 + 2.0 * (dK * ref.Q).sum() + (dKG * dKG.T).sum()
    with torch.no_grad():
        qi, ii = linear_sum_assignment(-(v1 @ V).abs().numpy())
        perm = np.empty(N, dtype=np.int64); perm[qi] = ii
    rec = torch.einsum('j,jp,jq->pq', lam[torch.as_tensor(perm)], v1, v1)
    e1 = torch.sqrt(((rec - h1) ** 2).sum())
    f = Egap * (2 * Lam - Egap) / (2 * LEFF0) - 0.5 * LEFF0
    return f, torch.sqrt(e2sq) * 1e3, Egap * 1e3, e1     # constraints in mHa

def fgc(xnp, eps, grads=True):
    x = torch.tensor(xnp, dtype=torch.float64, requires_grad=grads)
    try:
        f, c1, c2, e1 = metrics(x, eps)
    except ValueError:
        return float('inf'), np.array([float('inf')] * NC), float('inf')
    cc = np.array([float(c1), float(c2), float(e1) * 1e3])[:NC]
    if not grads: return float(f), cc, float(e1)
    gs = [torch.autograd.grad(v, x, retain_graph=True)[0].numpy() for v in (f, c1, c2, e1 * 1e3)[:NC + 1]]
    return float(f), cc, float(e1), gs[0], np.stack(gs[1:])

NC = 2
E1T = 0.02 - float(os.environ.get('M1', '2e-8'))
TGT3 = np.array([TAU * 1e3, EFL * 1e3, E1T * 1e3]); TGT = TGT3[:NC]
def free_mask(x, g):
    # a variable at its bound is free only if the Lagrangian gradient pushes it inside
    return (x > 0) | (g < 0)
def restore(x, eps, J, free, tol=2e-10, maxit=8):
    """Newton steps along the constraint gradients (free variables only) back to c = TGT."""
    Jf = J * free
    M = Jf @ Jf.T
    for _ in range(maxit):
        f, c, e1 = fgc(x, eps, grads=False)
        r = c - TGT
        if not np.all(np.isfinite(r)): return x, f, c, e1, False
        if np.max(np.abs(r)) < tol: return x, f, c, e1, True
        x = np.maximum(0.0, x - Jf.T @ np.linalg.solve(M, r))
    f, c, e1 = fgc(x, eps, grads=False)
    return x, f, c, e1, np.max(np.abs(c - TGT)) < 50 * tol

# the start counts as the best only if it already meets this run's own margins
best_cost = [m0['lambda_eff'] * TQ if (m0['error_2'] <= TAU + 1e-12 and m0['E_gap'] >= EFL - 1e-12 and m0['error_1'] <= E1MAX + 1e-12) else float('inf')]
def exact_save(x, J, free):
    """Newton restoration with the exact (unsmoothed) metric, then the official check; saves best.npz."""
    fe, ce, e1e, ge, Je = fgc(x, 0.0)
    xe, fe, ce, e1e, okr = restore(x.copy(), 0.0, Je, free, tol=5e-10, maxit=12)
    w, hB = to_wh(xe); m = P.official(w, hB)
    valid = m['error_2'] < 0.02 - 1e-9 and m['E_gap'] > E_GAP_FLOOR + 1e-9 and m['error_1'] < 0.02 - 1e-9 and m['gap_in_domain']
    cost = m['lambda_eff'] * TQ
    say(f'   exact restore ok {okr} valid {valid} leff {m["lambda_eff"]:.10f} e2 {m["error_2"]:.12f} Eg {m["E_gap"]:.10f} e1 {m["error_1"]:.9f} cost {cost:.2f}')
    if valid and cost < best_cost[0]:
        best_cost[0] = cost; np.savez(out + '/best.npz', W=w, H2_I=hB); say('   saved best', cost)
x = np.concatenate([np.maximum(w0, 0).ravel(), np.maximum(-w0, 0).ravel(), np.maximum(h0, 0).ravel(), np.maximum(-h0, 0).ravel()])
if m0['error_1'] > float(os.environ.get('E1SWITCH', '0.0199')): NC = 3; TGT = TGT3   # E1SWITCH: start with error_1 free below this value
f, c, e1, g, J = fgc(x, EPS)
say('smoothed start f', f, 'c', c, 'target', TGT, 'e1', e1)
# first put the start point on the surface
mu = np.linalg.lstsq((J * (x > 0)).T, g * (x > 0), rcond=None)[0]
free = free_mask(x, g - mu @ J)
x, f, c, e1, okr = restore(x, EPS, J, free, maxit=20); say('restored', f, c, e1, okr)
f, c, e1, g, J = fgc(x, EPS)
S_, Y_ = [], []
MEM = int(os.environ.get('MEM', '20'))
best_f = f; t0 = time.time(); alpha = 1.0; nfail = 0
for it in range(ITERS):
    act = x > 0
    mu = np.linalg.lstsq((J * act).T, g * act, rcond=None)[0]
    gL = g - mu @ J
    free = free_mask(x, gL)
    gF = gL * free
    Jf = J * free
    def proj(v):
        return v - Jf.T @ np.linalg.solve(Jf @ Jf.T, Jf @ v)
    pg = proj(gF)
    # L-BFGS two-loop on the projected Lagrangian gradient
    q = pg.copy(); al_ = []
    for s, y in reversed(list(zip(S_, Y_))):
        a = (s @ q) / (y @ s); al_.append(a); q -= a * y
    if S_: q *= (S_[-1] @ Y_[-1]) / (Y_[-1] @ Y_[-1])
    for (s, y), a in zip(zip(S_, Y_), reversed(al_)):
        b = (y @ q) / (y @ s); q += (a - b) * s
    d = -proj(q * free)
    slope = pg @ d
    if slope >= 0: d = -pg; slope = -(pg @ pg); S_, Y_ = [], []
    if not S_: alpha = min(alpha, 1e-3 / max(np.abs(d).max(), 1e-30))
    else: alpha = 1.0
    ok = False; hit1 = False
    for ls in range(25):
        xt = np.maximum(0.0, x + alpha * d)
        xt, ft, ct, e1t, okr = restore(xt, EPS, J, free)
        if okr and np.isfinite(ft) and ft < f + 1e-4 * alpha * slope and (NC == 3 or e1t < E1MAX):
            ok = True; break
        if NC == 2 and okr and np.isfinite(ft) and e1t >= E1MAX: hit1 = True
        alpha *= 0.4
    if not ok and hit1:
        NC = 3; TGT = TGT3; S_, Y_ = [], []
        f, c, e1, g, J = fgc(x, EPS)
        act = x > 0; mu = np.linalg.lstsq((J * act).T, g * act, rcond=None)[0]
        x, f, c, e1, okr = restore(x, EPS, J, free_mask(x, g - mu @ J), maxit=20)
        f, c, e1, g, J = fgc(x, EPS)
        say(f'it {it} error_1 constraint switched on; restored {okr} c {c} f {f:.3e}')
        continue
    if not ok:
        nfail += 1
        say(f'it {it} line search failed; reset memory (fail {nfail})')
        if not S_ and nfail > 3: break
        S_, Y_ = [], []; alpha = 1.0
        continue
    nfail = 0
    fo, go, Jo, muo = f, g, J, mu
    xo = x; x = xt
    f, c, e1, g, J = fgc(x, EPS)
    s = x - xo; y = proj(((g - muo @ J) - (go - muo @ Jo)) * free)
    if s @ y > 1e-12 * np.linalg.norm(s) * np.linalg.norm(y):
        S_.append(s); Y_.append(y); S_, Y_ = S_[-MEM:], Y_[-MEM:]
    if it % 10 == 0 or it == ITERS - 1:
        w, hB = to_wh(x); m = P.official(w, hB)
        ref.set(w)
        say(f'it {it} {time.time()-t0:.0f}s f {f:.3e} |pg| {np.linalg.norm(pg):.3e} alpha {alpha:.2e} nfree {int(free.sum())} mu {mu} | official leff {m["lambda_eff"]:.10f} e2 {m["error_2"]:.12f} Eg {m["E_gap"]:.10f} e1 {m["error_1"]:.6f} cost {m["lambda_eff"]*TQ:.2f}')
        np.savez(out + '/last.npz', W=w, H2_I=hB)
        f, c, e1, g, J = fgc(x, EPS)   # new reference: recompute
        if it % 50 == 0: exact_save(x, J, free)
exact_save(x, J, free_mask(x, g - mu @ J))
w, hB = to_wh(x); np.savez(out + '/last.npz', W=w, H2_I=hB)
say('done', json.dumps(P.official(w, hB)))
