# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon,
# Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Rewrite construction: GF(2) linear solving over ANF values, quadratic-form (Dickson)
reduction of a sum of products, and CX/X/CCX block synthesis for one target."""
from __future__ import annotations

import sys

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from kmscan import ONE, ZERO, pmul, mk  # noqa: E402


class LinSpace:
    """Span of named ANF polynomials (plus the constant ONE) over GF(2)."""

    def __init__(self, named):
        self.cols = {}
        self.piv = {}
        for k, p in list(named.items()) + [('ONE', ONE)]:
            self._add(k, p)

    def _enc(self, p, grow=True):
        v = 0
        for m in p:
            c = self.cols.get(m)
            if c is None:
                if not grow:
                    return None
                c = self.cols[m] = len(self.cols)
            v |= 1 << c
        return v

    def _add(self, k, p):
        v = self._enc(p)
        combo = frozenset([k])
        while v:
            pv = v.bit_length() - 1
            if pv in self.piv:
                bv, bc = self.piv[pv]
                v ^= bv
                combo = combo ^ bc
            else:
                self.piv[pv] = (v, combo)
                return

    def solve(self, target):
        v = self._enc(target, grow=False)
        if v is None:
            return None
        combo = frozenset()
        while v:
            pv = v.bit_length() - 1
            if pv not in self.piv:
                return None
            bv, bc = self.piv[pv]
            v ^= bv
            combo = combo ^ bc
        return combo


def split_const(p):
    return (p ^ ONE, 1) if 0 in p else (p, 0)


def dickson(products):
    """products: list of (P, Q) ANF pairs. Treat the factors as abstract affine elements.
    Returns (pairs, lin) with sum P*Q == sum y1*y2 + lin, where pairs is a list of
    (Y1, Y2) ANF polynomials (homogeneous in the abstract basis) and lin an ANF polynomial
    (affine in the basis). Exact as an identity of polynomials (verified by expansion)."""
    # abstract basis from the non-constant parts of all factors
    space_cols = {}
    piv = {}
    basis = []  # ANF polys of basis elements

    def enc(p):
        v = 0
        for m in p:
            c = space_cols.get(m)
            if c is None:
                c = space_cols[m] = len(space_cols)
            v |= 1 << c
        return v

    def coords(p):
        w = enc(p)
        combo = 0
        while w:
            pv = w.bit_length() - 1
            if pv in piv:
                bv, bc = piv[pv]
                w ^= bv
                combo ^= bc
            else:
                k = len(basis)
                basis.append(p_cur[0])
                piv[pv] = (w, combo ^ (1 << k))
                return 1 << k
        return combo

    fac = []
    for P, Q in products:
        (p0, pc), (q0, qc) = split_const(P), split_const(Q)
        p_cur = [p0]
        a = coords(p0)
        p_cur = [q0]
        b = coords(q0)
        fac.append((a, pc, b, qc))
    n = len(basis)
    # Q = sum (a.e + pc)(b.e + qc) = sum (a.e)(b.e) + qc (a.e) + pc (b.e) + pc qc
    M = [[0] * n for _ in range(n)]
    L = [0] * n
    const = 0
    for a, pc, b, qc in fac:
        for p in range(n):
            if not a >> p & 1:
                continue
            for q in range(n):
                if not b >> q & 1:
                    continue
                if p == q:
                    L[p] ^= 1
                else:
                    M[min(p, q)][max(p, q)] ^= 1
        for p in range(n):
            if qc and a >> p & 1:
                L[p] ^= 1
            if pc and b >> p & 1:
                L[p] ^= 1
        const ^= pc & qc
    # symmetric adjacency with zero diagonal: M[p][q] for p<q
    adj = [[0] * n for _ in range(n)]
    for p in range(n):
        for q in range(p + 1, n):
            adj[p][q] = adj[q][p] = M[p][q]
    alive = set(range(n))
    # quadratic part as set of edges over current variables expressed as vectors:
    # we keep the form Q(v) = sum_{p<q} adj[p][q] v_p v_q + sum L_p v_p over coordinates
    # w.r.t. a changing basis; track each current coordinate as a vector over the original e.
    vec = [1 << p for p in range(n)]
    pairs = []
    while True:
        e = None
        for p in sorted(alive):
            for q in sorted(alive):
                if q > p and adj[p][q]:
                    e = (p, q)
                    break
            if e:
                break
        if e is None:
            break
        p, q = e
        # Q = v_p v_q + v_p Rp + v_q Rq + rest, Rp = sum_{s != q} adj[p][s] v_s, Rq likewise
        Rp = [s for s in alive if s not in (p, q) and adj[p][s]]
        Rq = [s for s in alive if s not in (p, q) and adj[q][s]]
        y1 = vec[p]
        for s in Rq:
            y1 ^= vec[s]
        y2 = vec[q]
        for s in Rp:
            y2 ^= vec[s]
        pairs.append((y1, y2))
        # remaining quadratic: rest + Rp*Rq
        for s in Rp:
            for u in Rq:
                if s == u:
                    L[s] ^= 1
                else:
                    adj[s][u] ^= 1
                    adj[u][s] ^= 1
        alive.discard(p)
        alive.discard(q)
        for s in range(n):
            adj[p][s] = adj[s][p] = adj[q][s] = adj[s][q] = 0
        # linear terms on p, q stay (they are linear in the original basis)
    def to_poly(v):
        out = ZERO
        for k in range(n):
            if v >> k & 1:
                out = out ^ basis[k]
        return out
    pairs_p = [(to_poly(a), to_poly(b)) for a, b in pairs]
    lin = ONE if const else ZERO
    for k in range(n):
        if L[k]:
            lin = lin ^ basis[k]
    # exact self-check of the identity
    lhs = ZERO
    for P, Q in products:
        lhs = lhs ^ pmul(P, Q)
    rhs = lin
    for a, b in pairs_p:
        rhs = rhs ^ pmul(a, b)
    if lhs != rhs:
        return None
    return pairs_p, lin


def synth_block(pairs, lin, t, wires, avoid=()):
    """Synthesize ops that XOR sum(y1*y2) + lin onto qubit t, using CX/X on the given wire
    values (dict qubit -> ANF at the insertion point; t excluded) and one CCX per pair.
    All wires other than t are restored. Returns list of ops or None if not expressible."""
    W = {q: p for q, p in wires.items() if q != t and q not in avoid}
    ops = []
    for Y1, Y2 in pairs:
        pre = []
        sp = LinSpace(W)
        s1 = sp.solve(Y1)
        if s1 is None:
            return None
        qs1 = sorted(k for k in s1 if k != 'ONE')
        if not qs1:
            return None
        p1 = qs1[0]
        for s in qs1[1:]:
            pre.append(mk('CX', (s, p1)))
        if 'ONE' in s1:
            pre.append(mk('X', (p1,)))
        W2 = dict(W)
        W2[p1] = Y1
        sp2 = LinSpace(W2)
        s2 = sp2.solve(Y2)
        if s2 is None:
            return None
        qs2 = sorted(k for k in s2 if k != 'ONE')
        cand = [k for k in qs2 if k != p1]
        if not cand:
            return None
        p2 = cand[0]
        for s in qs2:
            if s != p2:
                pre.append(mk('CX', (s, p2)))
        if 'ONE' in s2:
            pre.append(mk('X', (p2,)))
        ops += pre + [mk('CCX', (p1, p2, t))] + list(reversed(pre))
    if lin:
        sp = LinSpace(W)
        s3 = sp.solve(lin)
        if s3 is None:
            return None
        for s in sorted(k for k in s3 if k != 'ONE'):
            ops.append(mk('CX', (s, t)))
        if 'ONE' in s3:
            ops.append(mk('X', (t,)))
    return ops
