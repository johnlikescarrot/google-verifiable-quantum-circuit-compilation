# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon,
# Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Family (g) RETAIN (own implementation of the idea).

A product P is computed by `CCX a b t1` at i (t1 zero before), uncomputed at h (HMR t1 with its
phase fixups, or a CCX that returns t1 to zero) and computed again by `CCX a' b' t2` at j > h
(t2 zero before, same value P). If some wire is provably zero and untouched over [h, j] (a
chain of such wires joined by free SWAPs is allowed, starting with t1 itself), keep P alive:
  at h: drop the uncompute (and the ops that consume its measurement bit), or SWAP t1 into the
        first holder; at each hand-over SWAP holder_k holder_k+1; at j replace the CCX by
        SWAP holder t2.
Width is unchanged. Saves the recompute Toffoli (and an uncompute CCX if there was one) times
its execution probability. Zero/untouched facts come from the sound ANF pass; candidates are
screened on a sample and proved by the exact whole-circuit check.
"""
from __future__ import annotations

import bisect
import json
import sys
import time

import numpy as np

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from kmscan import parse_kmx, mk, ZERO, pmul, META  # noqa: E402
from globalscan import global_pass  # noqa: E402
from famf import contexts  # noqa: E402

BIT_WRITERS = {'HMR', 'BIT_INVERT', 'BIT_STORE0', 'BIT_STORE1'}


def bit_consumers(ops, h, m):
    """Indices of ops after h that consume bit m before it is rewritten: ops with `if m`, and
    whole PUSH_CONDITION if m ... POP blocks. Returns (indices, clean) where clean says that no
    consumer writes bits used elsewhere (blocks are taken whole)."""
    out = []
    k = h + 1
    n = len(ops)
    while k < n:
        op = ops[k]
        if op.name == 'PUSH_CONDITION' and op.cond == m:
            depth = 1
            out.append(k)
            k += 1
            while k < n and depth:
                if ops[k].name == 'PUSH_CONDITION':
                    depth += 1
                elif ops[k].name == 'POP_CONDITION':
                    depth -= 1
                out.append(k)
                k += 1
            continue
        if op.cond == m and op.name != 'PUSH_CONDITION':
            out.append(k)
        if op.name in BIT_WRITERS and m in op.bs:
            break
        k += 1
    return out


def zero_intervals(ops, snaps, nq):
    touch = {q: [] for q in range(nq)}
    for k, o in enumerate(ops):
        for q in o.qs:
            touch[q].append(k)
    iv = {q: [] for q in range(nq)}
    for q in range(nq):
        prev = -1
        for k in touch[q] + [len(ops)]:
            s, e = prev + 1, k
            if s < len(ops) and s <= e and snaps[s][q] == ZERO:
                iv[q].append((s, e))  # zero and untouched from before op s until before op e
            prev = k
    return iv, touch


def chain(iv, start_wire, start, end, exclude):
    """Holders covering times start..end (times = positions before ops). First holder may be
    start_wire. Returns [(wire, from, to)] or None."""
    tcur = start
    path = []
    first = True
    while True:
        best = None
        for w in iv:
            if w in exclude and not (first and w == start_wire):
                continue
            if not first and w == path[-1][0]:
                continue
            for s, e in iv[w]:
                if s <= tcur <= e and (best is None or e > best[2]):
                    best = (w, s, e)
        if best is None:
            return None
        path.append((best[0], tcur, best[2]))
        first = False
        if best[2] >= end:
            return path
        if best[2] == tcur:
            return None
        tcur = best[2]


def candidates(ops, nq, width, cut=24):
    nb = 1 + max([b for op in ops for b in op.bs] + [op.cond for op in ops if op.cond is not None])
    st, snaps, conds, depth, final = global_pass(ops, nq, list(range(width)), nb, cut_terms=cut)
    ctx = contexts(ops)
    iv, touch = zero_intervals(ops, snaps, nq)
    prod = {}
    order = []
    for i, op in enumerate(ops):
        if op.name == 'CCX' and op.cond is None and not ctx[i]:
            a, b, t = op.qs
            if snaps[i][t] == ZERO:
                P = pmul(snaps[i][a], snaps[i][b])
                order.append((i, P))
    stats = {'fresh_unconditioned_ccx': len(order), 'equal_product_pairs': 0,
             'uncompute_found': 0, 'holder_chain_found': 0}
    out = []
    by_p = {}
    for i, P in order:
        by_p.setdefault(P, []).append(i)
    for P, idx in by_p.items():
        for x in range(len(idx) - 1):
            i, j = idx[x], idx[x + 1]
            stats['equal_product_pairs'] += 1
            t1 = ops[i].qs[2]
            t2 = ops[j].qs[2]
            # first reset of t1 after i
            ts = touch[t1]
            p = bisect.bisect_right(ts, i)
            h = None
            for k in ts[p:]:
                if k >= j:
                    break
                o = ops[k]
                if o.name == 'HMR' and o.qs[0] == t1:
                    h = k
                    break
                if o.name == 'CCX' and o.qs[2] == t1 and snaps[k + 1][t1] == ZERO and snaps[k][t1] == P:
                    h = k
                    break
            if h is None or ctx[h] or ops[h].cond is not None:
                continue
            if ops[h].name == 'HMR' and snaps[h][t1] != P:
                continue
            stats['uncompute_found'] += 1
            # holders over times h+1 .. j (t1 is zero after h in the original)
            path = chain(iv, t1, h + 1, j, exclude={t2})
            if path is None:
                continue
            stats['holder_chain_found'] += 1
            out.append({'i': i, 'h': h, 'j': j, 't1': t1, 't2': t2, 'path': path})
    return out, stats, snaps


def build(ops, c):
    i, h, j, t1, t2, path = c['i'], c['h'], c['j'], c['t1'], c['t2'], c['path']
    dels = {h, j}
    repl = {}
    first = path[0][0]
    if ops[h].name == 'HMR':
        dels.update(bit_consumers(ops, h, ops[h].bs[0]))
    if first != t1:
        repl[h] = [mk('SWAP', (t1, first))]
    ins = {}
    for (w0, _, _), (w1, s1, _) in zip(path, path[1:]):
        ins.setdefault(s1, []).append(mk('SWAP', (w0, w1)))
    last = path[-1][0]
    repl[j] = [mk('SWAP', (last, t2))]
    new = []
    for k, op in enumerate(ops):
        new += ins.get(k, [])
        if k in repl:
            new += repl[k]
        elif k not in dels:
            new.append(op)
    return new


def main(path, nq, width, max_x, out_json):
    from relmerge2 import run_sample, same_result, sample_xs
    from xmsim import exact_equivalent
    t0 = time.time()
    ops = parse_kmx(path)
    nb = 1 + max([b for op in ops for b in op.bs] + [op.cond for op in ops if op.cond is not None])
    cands, stats, snaps = candidates(ops, nq, width)
    print(json.dumps(stats), f'{len(cands)} candidates', flush=True)
    res = {'stats': stats, 'candidates': []}
    xs = sample_xs(max_x, 8192, 31)
    base = run_sample(ops, nq, nb, width, xs, 32) if cands else None
    for c in cands:
        new = build(ops, c)
        ok = same_result(base, run_sample(new, nq, nb, width, xs, 32))
        rec = {'compute': c['i'] + 1, 'uncompute': c['h'] + 1, 'recompute': c['j'] + 1,
               'ops': [ops[c['i']].line, ops[c['h']].line, ops[c['j']].line],
               'holders': [(f'q{w}', s + 1, e + 1) for w, s, e in c['path']], 'screen': ok}
        if ok:
            ok2, rep = exact_equivalent(ops, new, nq, nb, width, max_x, allow_hmr_changes=True)
            rec['exact_equivalent'] = ok2
            rec['proof'] = rep
        res['candidates'].append(rec)
        print(json.dumps({k: v for k, v in rec.items() if k != 'proof'}), flush=True)
    res['seconds'] = round(time.time() - t0, 1)
    json.dump(res, open(out_json, 'w'), indent=1, default=str)


if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5])
