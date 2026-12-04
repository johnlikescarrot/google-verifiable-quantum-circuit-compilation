# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon,
# Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Family (d): k >= 3 Toffolis onto one target (no reset between, same context), Dickson
reduction over the factor values on a sample (so linear relations that hold on reachable states
are used), re-synthesis with r < k Toffolis at one of the group's positions, sample screen of
the whole patched circuit, then the exact whole-circuit proof (XMSim)."""
from __future__ import annotations

import bisect
import json
import sys
import time

import numpy as np

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from kmscan import parse_kmx, mk  # noqa: E402
from bitsim import BitSim  # noqa: E402
from relmerge import VecSpace, to_int  # noqa: E402
from relmerge2 import run_sample, same_result, sample_xs, contexts  # noqa: E402
from xmsim import exact_equivalent  # noqa: E402


def dickson_vec(prods, full):
    """prods: list of (u, v) sample vectors. Returns (pairs, lin) with
    XOR(u&v) == XOR(y1&y2) ^ lin on the sample, pairs/lin as sample vectors."""
    piv = {}
    basis = []

    def coords(v):
        w = v
        c = 0
        while w:
            p = w.bit_length() - 1
            if p in piv:
                bv, bc = piv[p]
                w ^= bv
                c ^= bc
            else:
                k = len(basis)
                basis.append(v_orig[0])
                piv[p] = (w, c ^ (1 << k))
                return c ^ (1 << k), True
        return c, False

    # include constant first so that affine parts separate
    v_orig = [full]
    cfull, _ = coords(full)
    fac = []
    for u, v in prods:
        v_orig = [u]
        cu, _ = coords(u)
        v_orig = [v]
        cv, _ = coords(v)
        fac.append((cu, cv))
    n = len(basis)
    # expand products in basis coordinates; basis[0] is the constant (all ones)
    M = {}
    L = 0
    for cu, cv in fac:
        for p in range(n):
            if not cu >> p & 1:
                continue
            for q in range(n):
                if not cv >> q & 1:
                    continue
                if p == q or p == 0 or q == 0:
                    L ^= 1 << (q if p == 0 else p) if p != q else 1 << p
                else:
                    key = (min(p, q), max(p, q))
                    M[key] = M.get(key, 0) ^ 1
    adj = {}
    for (p, q), b in M.items():
        if b:
            adj.setdefault(p, set()).add(q)
            adj.setdefault(q, set()).add(p)
    vec = {p: 1 << p for p in range(n)}
    pairs = []
    alive = set(range(1, n))
    while True:
        e = None
        for p in sorted(alive):
            nb = [q for q in adj.get(p, ()) if q in alive]
            if nb:
                e = (p, min(nb))
                break
        if e is None:
            break
        p, q = e
        Rp = [s for s in adj.get(p, ()) if s in alive and s not in (p, q)]
        Rq = [s for s in adj.get(q, ()) if s in alive and s not in (p, q)]
        y1 = vec[p]
        for s in Rq:
            y1 ^= vec[s]
        y2 = vec[q]
        for s in Rp:
            y2 ^= vec[s]
        pairs.append((y1, y2))
        for s in Rp:
            for u in Rq:
                if s == u:
                    L ^= 1 << s
                else:
                    for a, b in ((s, u), (u, s)):
                        st = adj.setdefault(a, set())
                        if b in st:
                            st.remove(b)
                        else:
                            st.add(b)
        alive.discard(p)
        alive.discard(q)
        for s in list(adj.get(p, ())):
            adj[s].discard(p)
        for s in list(adj.get(q, ())):
            adj[s].discard(q)
        adj[p] = set()
        adj[q] = set()

    def to_vec(c):
        out = 0
        for k in range(n):
            if c >> k & 1:
                out ^= basis[k]
        return out
    pv = [(to_vec(a), to_vec(b)) for a, b in pairs]
    lin = to_vec(L)
    S = 0
    for u, v in prods:
        S ^= u & v
    R = lin
    for a, b in pv:
        R ^= a & b
    if R != S:
        return None
    return pv, lin


def main(path, nq, width, max_x, out_json, nsample=8192, seed=13, maxspan=6000):
    t0 = time.time()
    ops = parse_kmx(path)
    nb = 1 + max([b for op in ops for b in op.bs] + [op.cond for op in ops if op.cond is not None])
    ctx = contexts(ops)
    xs = sample_xs(max_x, nsample, seed)
    n = len(xs)
    full = (1 << n) - 1
    sim = BitSim(n, nq, nb, seed=seed + 1)
    sim.write_int_register(list(range(width)), xs)
    snaps = {}
    for i, op in enumerate(ops):
        if op.name == 'CCX':
            snaps[i] = [to_int(sim.q[q], n) for q in range(nq)]
        sim.step(op)
    base = run_sample(ops, nq, nb, width, xs, seed + 1)
    by_t, resets = {}, {}
    for i, op in enumerate(ops):
        if op.name == 'CCX' and op.cond is None and not ctx[i]:
            by_t.setdefault(op.qs[2], []).append(i)
        if op.name in ('HMR', 'R'):
            resets.setdefault(op.qs[0], []).append(i)
    groups = []
    for t, idx in by_t.items():
        rs = resets.get(t, [])
        cur = [idx[0]]
        for i in idx[1:]:
            p = bisect.bisect_right(rs, cur[-1])
            if (p < len(rs) and rs[p] < i) or i - cur[0] > maxspan:
                groups.append((t, cur))
                cur = [i]
            else:
                cur.append(i)
        groups.append((t, cur))
    groups = [(t, g) for t, g in groups if len(g) >= 3]
    print(f'{len(groups)} groups of >= 3 unconditioned CCX', flush=True)
    results = []
    nsub, nred = [0], [0]
    for t, g in groups:
        # all contiguous sub-groups of size >= 3
        for a in range(len(g)):
            for b in range(a + 3, len(g) + 1):
                sub = g[a:b]
                prods = [(snaps[i][ops[i].qs[0]], snaps[i][ops[i].qs[1]]) for i in sub]
                red = dickson_vec(prods, full)
                nsub[0] += 1
                if red is None or len(red[0]) >= len(sub):
                    continue
                nred[0] += 1
                pairs, lin = red
                done = None
                for T in sub:
                    W = snaps[T]
                    sp = VecSpace({q: W[q] for q in range(nq) if q != t}, full)
                    block = []
                    okb = True
                    for y1, y2 in pairs:
                        c1, c2 = sp.solve(y1), sp.solve(y2)
                        if c1 is None or c2 is None:
                            okb = False
                            break
                        from relmerge import synth
                        bl = synth(c1, c2, frozenset(), t, None)
                        if bl is None:
                            okb = False
                            break
                        block += bl
                    cl = sp.solve(lin) if okb else None
                    if not okb or cl is None:
                        continue
                    for s in sorted(k for k in cl if k != 'ONE'):
                        block.append(mk('CX', (s, t)))
                    if 'ONE' in cl:
                        block.append(mk('X', (t,)))
                    new = []
                    for k, op in enumerate(ops):
                        if k == T:
                            new += block
                        if k in sub:
                            continue
                        new.append(op)
                    if same_result(base, run_sample(new, nq, nb, width, xs, seed + 1)):
                        done = (T, block, new)
                        break
                if done:
                    T, block, new = done
                    ok, rep = exact_equivalent(ops, new, nq, nb, width, max_x)
                    r = {'t': t, 'lines': [i + 1 for i in sub], 'T': T + 1, 'k': len(sub),
                         'r': len(pairs), 'block': [o.line for o in block], 'exact_equivalent': ok,
                         'proof': rep}
                    results.append(r)
                    print(json.dumps({x: r[x] for x in ('t', 'lines', 'T', 'k', 'r', 'exact_equivalent')}), flush=True)
    json.dump(results, open(out_json, 'w'), indent=1, default=str)
    print(f'sub-groups {nsub[0]}, rank-reducible on the sample {nred[0]}')
    print(f'done {time.time()-t0:.1f}s, proved {sum(r["exact_equivalent"] for r in results)}')


if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5])
