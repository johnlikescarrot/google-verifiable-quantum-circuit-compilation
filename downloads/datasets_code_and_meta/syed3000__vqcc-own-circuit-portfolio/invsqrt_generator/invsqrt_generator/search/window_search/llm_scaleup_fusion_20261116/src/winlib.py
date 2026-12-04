# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Window helpers for the Q43 fusion scale-up (own code).

A window is a contiguous op range [s, e] (0-based op indices of parse_kmx, kmx line = index + 1)
whose condition stack is balanced: depth before s == depth after e == the minimum depth inside.
Its outer condition C (the product of the stack frames open at s) is fixed during the window.

reach_table(): the EXACT set T of reachable entry tuples of the window wires (qubits, then bits)
over all 3,133,452 inputs x and all measurement outcomes, restricted to C = 1, with integer
weights (count of (x, outcome-assignment) pairs, common denominator Nx * 2^V).
facts(): constants, affine GF(2) relations, 2-literal implications, extra quadratic relations,
and whether the stated facts describe T exactly.
"""
from __future__ import annotations

import itertools

import numpy as np

from kmscan import TOFFOLI_LIKE, META

BIT_WRITE_ONLY = {'HMR', 'BIT_STORE0', 'BIT_STORE1'}


def depths(ops):
    d = 0
    db, da = [], []
    for op in ops:
        db.append(d)
        if op.name == 'PUSH_CONDITION':
            d += 1
        elif op.name == 'POP_CONDITION':
            d -= 1
        da.append(d)
    return db, da


def balanced_span(db, da, i, j):
    """Smallest [s, e] containing [i, j] with a balanced condition stack."""
    base = min(min(db[i:j + 1]), min(da[i:j + 1]))
    s = i
    while db[s] != base:
        s -= 1
        base = min(base, db[s], da[s])
    e = j
    while da[e] != base:
        e += 1
        base = min(base, db[e], da[e])
    # re-check (base may have dropped while extending)
    while db[s] != base:
        s -= 1
        base = min(base, db[s], da[s])
    while da[e] != base:
        e += 1
        base = min(base, db[e], da[e])
    return s, e, base


def window_wires(ops):
    qs, bs = set(), set()
    for op in ops:
        qs.update(op.qs)
        bs.update(op.bs)
        if op.cond is not None:
            bs.add(op.cond)
    return sorted(qs), sorted(bs)


def tcount(ops):
    return sum(1 for o in ops if o.name in TOFFOLI_LIKE)


# ------------------------------------------------------------------ exact reachable entry table

def _bits_of(arr, n):
    return np.unpackbits(arr.view(np.uint8), bitorder='little')[:n]


def stack_cond(sim):
    c = sim.one()
    for st in sim.stack:
        c = sim.mul(c, st)
        if not c:
            return c
    return c


def reach_table(sim, wq, wb, max_vars=22):
    """Exact reachable entry tuples (qubits wq then bits wb) at the sim's current point, C = 1.
    Returns dict(T=uint32 array of tuples (bit k = wire k), W=int64 weights, denom=int, V=#vars)."""
    n_x = sim.n
    polys = [sim.q[i] for i in wq] + [sim.b[j] for j in wb] + [stack_cond(sim)]
    n = len(polys)
    MU = sorted(set().union(*[set(p.keys()) for p in polys]))
    Vmask = 0
    for mu in MU:
        Vmask |= mu
    V = [k for k in range(Vmask.bit_length()) if Vmask >> k & 1]
    if len(V) > max_vars:
        raise OverflowError('too many measurement variables: %d' % len(V))
    pairs = [(a, i) for a, mu in enumerate(MU) for i in range(n) if mu in polys[i]]
    nw = (len(pairs) + 63) // 64
    keys = np.zeros((n_x, max(nw, 1)), dtype=np.uint64)
    for r, (a, i) in enumerate(pairs):
        bits = _bits_of(polys[i][MU[a]], n_x).astype(np.uint64)
        keys[:, r // 64] |= bits << np.uint64(r % 64)
    if nw <= 1:
        uk, counts = np.unique(keys[:, 0], return_counts=True)
        uk = uk.reshape(-1, 1)
    else:
        uk, counts = np.unique(keys, axis=0, return_counts=True)
    nsig = len(uk)
    # coefficient tensor C[sig, mu, wire]
    C = np.zeros((nsig, len(MU), n), dtype=np.uint8)
    for r, (a, i) in enumerate(pairs):
        C[:, a, i] = ((uk[:, r // 64] >> np.uint64(r % 64)) & np.uint64(1)).astype(np.uint8)
    nv = len(V)
    A = np.arange(1 << nv, dtype=np.int64)
    pos = {v: k for k, v in enumerate(V)}
    incl = np.zeros((1 << nv, len(MU)), dtype=np.uint8)
    for a, mu in enumerate(MU):
        ok = np.ones(1 << nv, dtype=bool)
        for k in range(mu.bit_length()):
            if mu >> k & 1:
                ok &= ((A >> pos[k]) & 1).astype(bool)
        incl[:, a] = ok
    # values[sig, assign, wire] = XOR_mu incl[assign, mu] * C[sig, mu, wire]
    tup_all, w_all = [], []
    chunk = max(1, (1 << 22) // max(1, (1 << nv) * n))
    pw = (1 << np.arange(n, dtype=np.int64))
    for s0 in range(0, nsig, chunk):
        Cs = C[s0:s0 + chunk].astype(np.int32)
        vals = np.einsum('am,smw->saw', incl.astype(np.int32), Cs) & 1
        tup = (vals.astype(np.int64) * pw).sum(axis=2)  # (s, a)
        w = np.repeat(counts[s0:s0 + chunk].astype(np.int64), 1 << nv).reshape(tup.shape)
        tup_all.append(tup.ravel())
        w_all.append(w.ravel())
    tup = np.concatenate(tup_all)
    w = np.concatenate(w_all)
    keep = (tup >> (n - 1)) & 1 == 1  # outer condition C = 1
    tup = tup[keep] & ((1 << (n - 1)) - 1)
    w = w[keep]
    ut, inv = np.unique(tup, return_inverse=True)
    W = np.bincount(inv, weights=None, minlength=len(ut)) if False else np.zeros(len(ut), dtype=np.int64)
    np.add.at(W, inv, w)
    return dict(T=ut.astype(np.int64), W=W, denom=int(n_x) << nv, V=nv, nsig=int(nsig),
                n_wires=n - 1, monomials=len(MU))


# ------------------------------------------------------------------ GF(2) linear algebra

def gf2_rref(M):
    """Row-reduce a 0/1 uint8 matrix; returns (R, pivots)."""
    M = (M.copy() & 1).astype(np.uint8)
    rows, cols = M.shape
    piv = []
    r = 0
    for c in range(cols):
        if r >= rows:
            break
        nz = np.nonzero(M[r:, c])[0]
        if len(nz) == 0:
            continue
        p = r + nz[0]
        if p != r:
            M[[r, p]] = M[[p, r]]
        hit = np.nonzero(M[:, c])[0]
        hit = hit[hit != r]
        if len(hit):
            M[hit] ^= M[r]
        piv.append(c)
        r += 1
    return M[:r], piv


def gf2_nullspace(M):
    """Basis of {v : M v = 0} (columns space), as rows of a uint8 matrix."""
    rows, cols = M.shape
    R, piv = gf2_rref(M)
    free = [c for c in range(cols) if c not in piv]
    basis = []
    for f in free:
        v = np.zeros(cols, dtype=np.uint8)
        v[f] = 1
        for k, p in enumerate(piv):
            if R[k, f]:
                v[p] = 1
        basis.append(v)
    return np.array(basis, dtype=np.uint8).reshape(-1, cols)


def tuples_to_bits(T, n):
    return ((T[:, None] >> np.arange(n)) & 1).astype(np.uint8)


def quad_features(X):
    """X: (N, n) bits -> features [1, x_i, x_i x_j (i<j)] and their labels."""
    N, n = X.shape
    cols = [np.ones(N, dtype=np.uint8)]
    lab = [()]
    for i in range(n):
        cols.append(X[:, i])
        lab.append((i,))
    for i, j in itertools.combinations(range(n), 2):
        cols.append(X[:, i] & X[:, j])
        lab.append((i, j))
    return np.stack(cols, axis=1), lab


def facts(T, names, max_quad=10):
    """Exact facts of the reachable set T (int tuples over len(names) wires)."""
    n = len(names)
    X = tuples_to_bits(T, n)
    N = len(T)
    out = dict(n_reachable=int(N), n_wires=n, constants=[], affine=[], implications=[], quadratic=[])
    # constants
    const = {}
    for i in range(n):
        s = int(X[:, i].sum())
        if s == 0:
            const[i] = 0
        elif s == N:
            const[i] = 1
    out['constants'] = [(names[i], v) for i, v in sorted(const.items())]
    # affine relations among non-constant wires: v . [x, 1] = 0
    nc = [i for i in range(n) if i not in const]
    if nc:
        Ma = np.concatenate([X[:, nc], np.ones((N, 1), dtype=np.uint8)], axis=1)
        ns = gf2_nullspace(Ma)
        if len(ns):
            ns, _ = gf2_rref(ns)
        for v in ns:
            terms = [names[nc[k]] for k in range(len(nc)) if v[k]]
            out['affine'].append((terms, int(v[-1])))
    # 2-literal implications not implied by constants + affine relations
    def sat_affine(Y):
        ok = np.ones(len(Y), dtype=bool)
        for i, v in const.items():
            ok &= Y[:, i] == v
        for terms, c in out['affine']:
            idx = [names.index(t) for t in terms]
            ok &= (Y[:, idx].sum(axis=1) & 1) == c
        return ok
    full = None
    if n <= 20:
        allt = np.arange(1 << n, dtype=np.int64)
        full = tuples_to_bits(allt, n)
        S1 = sat_affine(full)
    reach = np.zeros(1 << n, dtype=bool) if n <= 20 else None
    if reach is not None:
        reach[T] = True
    imps = []
    for i, j in itertools.combinations(nc, 2):
        for vi in (0, 1):
            for vj in (0, 1):
                occ = np.any((X[:, i] == vi) & (X[:, j] == vj))
                if occ:
                    continue
                if full is not None:
                    implied = not np.any(S1 & (full[:, i] == vi) & (full[:, j] == vj))
                    if implied:
                        continue
                imps.append((i, vi, j, vj))
    for i, vi, j, vj in imps:
        # pattern (vi, vj) never occurs: "x_i = vi implies x_j = 1 - vj"
        out['implications'].append((names[i], vi, names[j], 1 - vj))
    # remaining quadratic relations (beyond the above)
    if full is not None:
        S2 = S1.copy()
        for i, vi, j, vj in imps:
            S2 &= ~((full[:, i] == vi) & (full[:, j] == vj))
        if S2.sum() > N and len(nc) >= 2:
            F_T, lab = quad_features(X)
            Z_T = gf2_nullspace(F_T)
            F_S, _ = quad_features(full[S2])
            Z_S = gf2_nullspace(F_S)
            # pick vectors of Z_T outside span(Z_S)
            basis = Z_S.copy()
            rank = gf2_rref(basis)[0].shape[0] if len(basis) else 0
            for v in Z_T:
                cand = np.concatenate([basis, v[None]], axis=0) if len(basis) else v[None]
                r2 = gf2_rref(cand)[0].shape[0]
                if r2 > rank:
                    basis, rank = cand, r2
                    terms = []
                    for k, l in enumerate(lab):
                        if v[k] and l:
                            terms.append('*'.join(names[t] for t in l))
                    out['quadratic'].append((terms, int(v[0])))
                    if len(out['quadratic']) >= max_quad:
                        break
            S3 = S2.copy()
            for terms, c in out['quadratic']:
                val = np.zeros(1 << n, dtype=np.uint8)
                for t in terms:
                    idx = [names.index(u) for u in t.split('*')]
                    val ^= np.all(full[:, idx] == 1, axis=1).astype(np.uint8)
                S3 &= val == c
            out['n_solutions_of_facts'] = int(S3.sum())
        else:
            out['n_solutions_of_facts'] = int(S2.sum())
        out['facts_exact'] = out['n_solutions_of_facts'] == N
    return out


def facts_text(F, max_lines=40):
    lines = []
    for nm, v in F['constants']:
        lines.append('%s = %d' % (nm, v))
    for terms, c in F['affine']:
        lines.append('%s = %d   (XOR)' % (' + '.join(terms), c))
    for a, va, b, vb in F['implications']:
        lines.append('%s = %d implies %s = %d' % (a, va, b, vb))
    for terms, c in F['quadratic']:
        lines.append('%s = %d   (GF(2) polynomial, * = AND, + = XOR)' % (' + '.join(terms), c))
    if len(lines) > max_lines:
        lines = lines[:max_lines] + ['(%d more facts omitted)' % (len(lines) - max_lines)]
    return lines


def anf_text(p, varname, max_terms=24):
    """kmscan ANF polynomial -> text with variable names from varname dict (var id -> name)."""
    if not p:
        return '0'
    terms = []
    for m in sorted(p, key=lambda m: (bin(m).count('1'), m)):
        if m == 0:
            terms.append('1')
            continue
        vs = [varname.get(k, 'v%d' % k) for k in range(m.bit_length()) if m >> k & 1]
        terms.append('*'.join(vs))
    if len(terms) > max_terms:
        return None
    return ' + '.join(terms)
