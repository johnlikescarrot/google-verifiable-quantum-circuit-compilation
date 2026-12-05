"""df-mc: sequence-aware exact z-cache planner (MILP).

Phases S_1..S_P (ordered), each a set of nonlinear z monomials (masks over z0..z3),
|S_i| <= cap, closure-valid: every m in S_i has a factorization m = a|b (a,b proper
sub-masks, overlap allowed since monomials are idempotent) with a,b in S_i or linear.
Every item (need set) must be contained in some S_i.  Cost = number of AND computes
= sum_i |S_i \\ S_{i-1}|  (a mask live in consecutive phases is kept, not recomputed).
Erasure uses any factorization that is live at erase time (MBU phase fix = CZ(a,b),
valid for any a,b with a*b = m), so only per-phase closure is needed.
"""
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix

LIN = (1, 2, 4, 8)
NL = (3, 5, 6, 7, 9, 10, 11, 12, 13, 14, 15)


def factorizations(m):
    out = []
    subs = [s for s in range(1, 16) if (s & m) == s and s != m]
    for i, a in enumerate(subs):
        for b in subs[i:]:
            if (a | b) == m:
                out.append((a, b))
    return out


def solve_seq(needs, P, cap=8, time_limit=120.0, verbose=False):
    needs = [frozenset(n) for n in needs]
    uniq = sorted(set(needs), key=lambda s: (len(s), sorted(s)))
    uniq = [u for u in uniq if u]
    # drop dominated needs (subset of another need is implied)
    uniq = [u for u in uniq if not any(u < v for v in uniq)]
    nv = 0
    def new(n):
        nonlocal nv
        r = list(range(nv, nv + n)); nv += n; return r
    X = {(i, m): new(1)[0] for i in range(P) for m in NL}
    Yc = {(i, m): new(1)[0] for i in range(P) for m in NL}
    W = {(u, i): new(1)[0] for u in range(len(uniq)) for i in range(P)}
    F = {}
    for i in range(P):
        for m in NL:
            for fab in factorizations(m):
                F[(i, m, fab)] = new(1)[0]
    rows, cols, vals, lo, hi = [], [], [], [], []
    r = 0
    def add(coefs, l, h):
        nonlocal r
        for c, v in coefs:
            rows.append(r); cols.append(c); vals.append(v)
        lo.append(l); hi.append(h); r += 1
    for i in range(P):
        add([(X[i, m], 1) for m in NL], 0, cap)
        for m in NL:
            prev = [(X[i - 1, m], 1)] if i > 0 else []
            # y >= x_i - x_{i-1}
            add([(Yc[i, m], 1), (X[i, m], -1)] + prev, 0, np.inf)
            fl = [F[i, m, fab] for fab in factorizations(m)]
            add([(X[i, m], 1)] + [(f, -1) for f in fl], -np.inf, 0)
            for fab in factorizations(m):
                for p in set(fab):
                    if p not in LIN:
                        add([(F[i, m, fab], 1), (X[i, p], -1)], -np.inf, 0)
    for u, need in enumerate(uniq):
        add([(W[u, i], 1) for i in range(P)], 1, np.inf)
        for i in range(P):
            for m in need:
                add([(W[u, i], 1), (X[i, m], -1)], -np.inf, 0)
    A = coo_matrix((vals, (rows, cols)), shape=(r, nv)).tocsc()
    cost = np.zeros(nv)
    for k in Yc.values():
        cost[k] = 1
    # tiny tie-breaker: prefer fewer live masks
    for k in X.values():
        cost[k] += 1e-4
    res = milp(cost, integrality=np.ones(nv), bounds=Bounds(np.zeros(nv), np.ones(nv)),
               constraints=LinearConstraint(A, lo, hi),
               options={'time_limit': time_limit, 'mip_rel_gap': 0.0, 'disp': verbose})
    if res.x is None:
        return None
    S = [tuple(m for m in NL if res.x[X[i, m]] > 0.5) for i in range(P)]
    computes = sum(len(set(S[i]) - (set(S[i - 1]) if i else set())) for i in range(P))
    assign = []
    for u in range(len(uniq)):
        assign.append(next(i for i in range(P) if res.x[W[u, i]] > 0.5))
    return {'phases': S, 'computes': computes, 'status': res.message,
            'bound': getattr(res, 'mip_dual_bound', None), 'n_uniq': len(uniq)}


def solve_seq_orphan(needs, P, cap=8, time_limit=120.0, orphan_cost3=0.5, orphan_cost4=1.0, verbose=False):
    """Variant: a RETAINED mask needs no live factorization; only newly computed masks do. A mask erased without a live
    factorization ("orphan") is erased by HMR + measurement-conditioned CCZ (deg 3: 0.5 expected Toffoli) or a
    conditioned AND+CCZ (deg 4: 1.0). Cost = computes + orphan penalties (expected Toffolis)."""
    needs = [frozenset(n) for n in needs]
    uniq = sorted(set(needs), key=lambda s: (len(s), sorted(s)))
    uniq = [u for u in uniq if u]
    uniq = [u for u in uniq if not any(u < v for v in uniq)]
    nv = 0
    def new():
        nonlocal nv
        nv += 1; return nv - 1
    PP = P + 1  # phase P is the final empty state (everything erased)
    X = {(i, m): new() for i in range(PP) for m in NL}
    Yc = {(i, m): new() for i in range(PP) for m in NL}
    CL = {(i, m): new() for i in range(PP) for m in NL}
    OR = {(i, m): new() for i in range(1, PP) for m in NL}
    W = {(u, i): new() for u in range(len(uniq)) for i in range(P)}
    F = {(i, m, fab): new() for i in range(PP) for m in NL for fab in factorizations(m)}
    rows, cols, vals, lo, hi = [], [], [], [], []
    r = 0
    def add(coefs, l, h):
        nonlocal r
        for c, v in coefs:
            rows.append(r); cols.append(c); vals.append(v)
        lo.append(l); hi.append(h); r += 1
    for m in NL:
        add([(X[P, m], 1)], 0, 0)
    for i in range(PP):
        add([(X[i, m], 1) for m in NL], 0, cap)
        for m in NL:
            prev = [(X[i - 1, m], 1)] if i > 0 else []
            add([(Yc[i, m], 1), (X[i, m], -1)] + prev, 0, np.inf)          # compute
            # closure indicator: CL <= sum F, F <= X[parent], F <= X[i,m]
            fl = [F[i, m, fab] for fab in factorizations(m)]
            add([(CL[i, m], 1)] + [(f, -1) for f in fl], -np.inf, 0)
            for fab in factorizations(m):
                add([(F[i, m, fab], 1), (X[i, m], -1)], -np.inf, 0)
                for p in set(fab):
                    if p not in LIN:
                        add([(F[i, m, fab], 1), (X[i, p], -1)], -np.inf, 0)
            # newly computed => closure in phase i
            add([(X[i, m], 1)] + [(-c, v) for c, v in []] + ([(X[i - 1, m], -1)] if i > 0 else []) + [(CL[i, m], -1)], -np.inf, 0)
            if i > 0:
                # orphan if dropped at i and no closure in i-1: OR >= X[i-1] - X[i] - CL[i-1]
                add([(OR[i, m], 1), (X[i - 1, m], -1), (X[i, m], 1), (CL[i - 1, m], 1)], 0, np.inf)
    for u, need in enumerate(uniq):
        add([(W[u, i], 1) for i in range(P)], 1, np.inf)
        for i in range(P):
            for m in need:
                add([(W[u, i], 1), (X[i, m], -1)], -np.inf, 0)
    A = coo_matrix((vals, (rows, cols)), shape=(r, nv)).tocsc()
    cost = np.zeros(nv)
    for k in Yc.values():
        cost[k] = 1
    for (i, m), k in OR.items():
        cost[k] = orphan_cost3 if bin(m).count('1') == 3 else (orphan_cost4 if bin(m).count('1') == 4 else 0.0)
    for k in X.values():
        cost[k] += 1e-4
    res = milp(cost, integrality=np.ones(nv), bounds=Bounds(np.zeros(nv), np.ones(nv)),
               constraints=LinearConstraint(A, lo, hi),
               options={'time_limit': time_limit, 'mip_rel_gap': 0.0, 'disp': verbose})
    if res.x is None:
        return None
    S = [tuple(m for m in NL if res.x[X[i, m]] > 0.5) for i in range(P)]
    computes = sum(len(set(S[i]) - (set(S[i - 1]) if i else set())) for i in range(P))
    orph = [(i, m) for (i, m), k in OR.items() if res.x[k] > 0.5 and cost[k] > 0]
    return {'phases': S, 'computes': computes, 'orphans': orph, 'obj': float(res.fun), 'status': res.message,
            'bound': getattr(res, 'mip_dual_bound', None)}
