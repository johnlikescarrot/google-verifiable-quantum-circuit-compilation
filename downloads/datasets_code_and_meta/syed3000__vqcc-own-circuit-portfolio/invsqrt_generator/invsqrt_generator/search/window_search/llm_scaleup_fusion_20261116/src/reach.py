# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon,
# Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Reachable-state invariants for single Toffoli-like gates (family c and e).

Proof of an invariant at op i over wires W:
  1. the global symbolic pass shows that every wire in W is a function of the input register
     only (no measurement variable reaches it, also not through cut variables), and
  2. the own bit-parallel simulator enumerates *every* valid input x in [1, max_x] and the
     invariant holds on all of them.
Together these cover every reachable state at op i, for every measurement outcome.
"""
from __future__ import annotations

import json
import sys
import time

import numpy as np

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from kmscan import parse_kmx, ZERO, ONE, META  # noqa: E402
from globalscan import global_pass  # noqa: E402
from bitsim import BitSim, ONES  # noqa: E402


def mdep_masks(st):
    dep = 0
    for m in st.mvars:
        dep |= next(iter(m))
    items = sorted(((next(iter(var)).bit_length() - 1, var, p) for p, var in st.cut[1].items()))
    for vid, var, p in items:
        if any(m & dep for m in p):
            dep |= 1 << vid
    return dep


def scan(path, nq, width, max_x, seed=11, out=None):
    t0 = time.time()
    ops = parse_kmx(path)
    nb = 1 + max([b for op in ops for b in op.bs] + [op.cond for op in ops if op.cond is not None])
    st, snaps, conds, depth, final = global_pass(ops, nq, list(range(width)), nb, cut_terms=24)
    dep = mdep_masks(st)

    def indep(i, q):
        return not any(m & dep for m in snaps[i][q])

    t1 = time.time()
    xs = np.arange(1, max_x + 1, dtype=np.uint64)
    sim = BitSim(len(xs), nq, nb, seed=seed)
    sim.write_int_register(list(range(width)), xs)
    valid = sim.valid
    hits = []
    nindep = 0
    ntof = 0

    def allzero(v):
        return not np.any(v & valid)

    for i, op in enumerate(ops):
        if op.name in ('CCX', 'CSWAP', 'CCZ'):
            ntof += 1
            q = sim.q
            if op.name == 'CCX':
                a, b, t = op.qs
                ia, ib, it = indep(i, a), indep(i, b), indep(i, t)
                if ia and ib:
                    nindep += 1
                for nm, cond_ok, val in (
                        ('control q%d always 0' % a, ia, q[a]),
                        ('control q%d always 0' % b, ib, q[b]),
                        ('control q%d always 1' % a, ia, ~q[a]),
                        ('control q%d always 1' % b, ib, ~q[b]),
                        ('controls equal', ia and ib, q[a] ^ q[b]),
                        ('controls complementary', ia and ib, ~(q[a] ^ q[b])),
                        ('product always 0', ia and ib, q[a] & q[b]),
                        ('target equals product before (uncompute by HMR)', ia and ib and it,
                         q[t] ^ (q[a] & q[b])),
                ):
                    if cond_ok and allzero(val):
                        hits.append({'line': i + 1, 'op': op.line, 'invariant': nm})
            elif op.name == 'CSWAP':
                k, a, b = op.qs
                ik, ia, ib = indep(i, k), indep(i, a), indep(i, b)
                for nm, cond_ok, val in (
                        ('control always 0', ik, q[k]),
                        ('control always 1', ik, ~q[k]),
                        ('swapped wires always equal', ia and ib, q[a] ^ q[b]),
                        ('swap never changes anything', ik and ia and ib, q[k] & (q[a] ^ q[b]))):
                    if cond_ok and allzero(val):
                        hits.append({'line': i + 1, 'op': op.line, 'invariant': nm})
            else:
                a, b, d = op.qs
                ia, ib, idd = indep(i, a), indep(i, b), indep(i, d)
                for nm, cond_ok, val in (
                        ('a control always 0', ia, q[a]), ('b control always 0', ib, q[b]),
                        ('c control always 0', idd, q[d]),
                        ('a always 1', ia, ~q[a]), ('b always 1', ib, ~q[b]), ('c always 1', idd, ~q[d]),
                        ('a==b', ia and ib, q[a] ^ q[b]), ('a==c', ia and idd, q[a] ^ q[d]),
                        ('b==c', ib and idd, q[b] ^ q[d]),
                        ('product always 0', ia and ib and idd, q[a] & q[b] & q[d])):
                    if cond_ok and allzero(val):
                        hits.append({'line': i + 1, 'op': op.line, 'invariant': nm})
        sim.step(op)
    # sanity: end state
    endok = all(allzero(sim.q[qq]) for qq in range(width, nq))
    res = {'circuit': path, 'shots': int(len(xs)), 'toffoli_like_ops': ntof,
           'ccx_with_both_controls_measurement_independent': nindep, 'hits': hits,
           'scratch_zero_at_end_all_x': bool(endok), 'symbolic_s': round(t1 - t0, 1),
           'sim_s': round(time.time() - t1, 1)}
    print(json.dumps(res, indent=1))
    if out:
        json.dump(res, open(out, 'w'), indent=1)
    return res


if __name__ == '__main__':
    scan(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]),
         out=sys.argv[5] if len(sys.argv) > 5 else None)
