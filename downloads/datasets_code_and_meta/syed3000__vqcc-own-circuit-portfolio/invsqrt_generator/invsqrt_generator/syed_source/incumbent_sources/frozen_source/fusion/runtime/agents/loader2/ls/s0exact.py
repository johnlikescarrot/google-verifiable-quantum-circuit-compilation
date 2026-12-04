# Copyright 2026 Syed Asad Ali. SPDX-License-Identifier: Apache-2.0
# Credits: Opus and Astra.
"""Agent loader2: EXACT minimum product count of one loader step over a small book (exhaustive, not random).

A step plan is target_c = affine(book) + Q(book), Q a quadratic form whose alternating matrix has rank 2k (k ANDs).
With book functions y_1..y_n (n <= ~17) the forms Q with E(Q) = sum q_ij y_i y_j inside W = span(1, y, targets) form a
linear space S of small dimension (n = 16: about 24). Every element of S is enumerated (s0exact.bin, Gray code) and the
minimum rank over the elements with a nonzero target combination is returned, with plans built by
cb.factor_polynomial exactly like the constructor does. This is a complete search: no plan with fewer products exists
over this book.
"""
import subprocess
import sys
from pathlib import Path

LS = Path('/Users/asad.ali/codex quantum/fusion3_reduced_anchor/reference_build/incumbent_sources/frozen_source/fusion/runtime/agents/loader/ls')
sys.path.insert(0, str(LS))
from bank_frontier import cb  # noqa: E402

FULL = (1 << 128) - 1
HERE = Path(__file__).resolve().parent


class Ech:
    """GF(2) echelon basis with full reduction and a tag carried along (tags XOR like vectors)."""

    def __init__(self):
        self.piv = {}

    def reduce(self, x, tag=0):
        while True:
            hit = False
            y = x
            while y:
                p = y.bit_length() - 1
                y ^= 1 << p
                if p in self.piv:
                    v, t = self.piv[p]
                    x ^= v; tag ^= t; hit = True
                    break
            if not hit:
                return x, tag

    def insert(self, x, tag=0):
        x, tag = self.reduce(x, tag)
        if x:
            self.piv[x.bit_length() - 1] = (x, tag)
            return True, x, tag
        return False, x, tag


def exact_plans(functions, targets, keep=64, max_dim=32, stop_rank=-1, dim_only=False):
    n = len(functions)
    pairs = [(i, j) for i in range(n) for j in range(i + 1, n)]
    W = Ech()
    for f in [FULL] + list(functions):
        W.insert(f, 0)
    for k, t in enumerate(targets):
        ok, _, _ = W.insert(t, 1 << k)
        assert ok, 'target dependent on the book'
    R = Ech()
    kernel = []
    taus = []
    for p, (i, j) in enumerate(pairs):
        r, tau = W.reduce(functions[i] & functions[j], 0)
        taus.append(tau)
        ok, x, tag = R.insert(r, 1 << p)
        if not ok:
            kernel.append(tag)
    d = len(kernel)
    if dim_only:
        cs = cb.BinarySpan()
        for Q in kernel:
            c = 0
            q = Q
            while q:
                p = q.bit_length() - 1
                q ^= 1 << p
                c ^= taus[p]
            if c:
                cs.add(c)
        return dict(status='DIM_ONLY', dim=d, crank=len(cs.pivots))
    if d > max_dim:
        return dict(status='DIM_TOO_LARGE', dim=d)
    lines = [f'{n} {d} {keep} {stop_rank}']
    for Q in kernel:
        rows = [0] * n
        c = 0
        q = Q
        while q:
            p = q.bit_length() - 1
            q ^= 1 << p
            i, j = pairs[p]
            rows[i] ^= 1 << j
            rows[j] ^= 1 << i
            c ^= taus[p]
        lines.append(' '.join(map(str, rows)) + f' {c}')
    out = subprocess.run([str(HERE / 's0exact2.bin')], input='\n'.join(lines) + '\n', text=True,
                         capture_output=True, check=True).stdout.split('\n')
    head = out[0].split()
    best, count = int(head[1]), int(head[2])
    combos = [int(x) for x in out[1:1 + count]]
    hist = [int(x) for x in out[1 + count].split()[1:]]
    span = cb.BinarySpan([FULL] + list(functions))
    plans = []
    for comb in combos:
        Q = 0
        a = 0
        while comb:
            if comb & 1:
                Q ^= kernel[a]
            comb >>= 1
            a += 1
        edges, quad = [], 0
        c = 0
        q = Q
        while q:
            p = q.bit_length() - 1
            q ^= 1 << p
            i, j = pairs[p]
            edges.append((i, j))
            quad ^= functions[i] & functions[j]
            c ^= taus[p]
        assert c
        target = 0
        for k in range(len(targets)):
            if (c >> k) & 1:
                target ^= targets[k]
        expression = span.solve(target ^ quad)
        assert expression is not None
        plan = cb.factor_polynomial(n, bool(expression & 1), expression >> 1, edges)
        assert plan.and_count * 2 == best, (plan.and_count, best)
        assert plan.evaluate_factored_functions(list(functions), FULL) == target
        plans.append((plan, c))
    return dict(status='EXACT', dim=d, best_rank=best, best_products=best // 2, plans=plans, hist=hist)
