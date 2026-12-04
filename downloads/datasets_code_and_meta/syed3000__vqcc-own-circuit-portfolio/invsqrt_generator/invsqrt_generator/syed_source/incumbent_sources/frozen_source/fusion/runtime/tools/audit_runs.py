#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. SPDX-License-Identifier: Apache-2.0.
# Credits: Opus and Astra.
"""Multi-gate runs on one wire (full domain, exact).

TAIL runs (uncompute paid in Toffolis): a wire's lifetime ends by unitary gates that only TARGET
it (X, CX, CCX target) after its last read. If, right after that last read, the wire's value is a
degree<=2 GF(2) polynomial of the other live wires, the whole tail can be replaced by HMR plus a
Clifford (Z/CZ) repayment: every Toffoli in the tail is saved.

HEAD runs (compute): a wire starts at zero and receives k >= 2 Toffoli targets before its first
read. If its value at the first read is a quadratic polynomial of the other live wires whose
quadratic part has rank 2h with h < k, it can be rebuilt there with h Toffolis.

Candidates only; a rewrite counts after the exact50 proof.
"""
import argparse, json, sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kmsim, audit_debts

TARGET_ONLY = {'X': 0, 'CX': 1, 'CCX': 2}


def role(op, wire):
    kind, a = op[0], op[1]
    if kind in TARGET_ONLY and a[TARGET_ONLY[kind]] == wire and wire not in a[:TARGET_ONLY[kind]]:
        return 't'
    return 'r'


def gf2_rank(rows):
    rows = list(rows); rank = 0
    while rows:
        pivot = rows.pop()
        if not pivot:
            continue
        rank += 1
        low = pivot & -pivot
        rows = [r ^ pivot if r & low else r for r in rows]
    return rank


def product_rank(terms, wires):
    """Half the rank of the alternating matrix of the quadratic part = AND gates needed."""
    index = {w: i for i, w in enumerate(wires)}
    matrix = [0] * len(wires)
    for term in terms:
        if len(term) == 2:
            i, j = index[term[0]], index[term[1]]
            matrix[i] ^= 1 << j; matrix[j] ^= 1 << i
    return gf2_rank(matrix) // 2


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('kmx', type=Path); ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args(); began = time.monotonic()
    ops, registers = kmsim.parse(args.kmx.read_text()); qw = kmsim.quantum_wires(ops)
    depth, stack = [], 0
    for kind, a, cond, angle, line in ops:
        if kind == 'POP_CONDITION': stack -= 1
        depth.append(stack + (1 if cond is not None and kind != 'PUSH_CONDITION' else 0))
        if kind == 'PUSH_CONDITION': stack += 1
    touch = {w: [] for w in qw}
    for i, op in enumerate(ops):
        for w in set(op[1]):
            if w in touch: touch[w].append(i)
    # Pass 1: lifetimes.
    sim = kmsim.Sim(ops, registers['x'])
    nonzero = {w: bool(sim.get(w).any()) for w in qw}
    births, deaths = [], []
    def after(index, s):
        for w in set(ops[index][1]):
            if w in nonzero:
                now = bool(s.get(w).any())
                if now != nonzero[w]:
                    (births if now else deaths).append((index, w)); nonzero[w] = now
    sim.run(after=after)
    tests = {}   # time -> list of (kind, wire, run ops, toffolis)
    import bisect
    for e, w in deaths:
        if ops[e][0] in ('HMR', 'R') or depth[e]: continue
        t = touch[w]; k = bisect.bisect_right(t, e) - 1
        run = []
        while k >= 0 and role(ops[t[k]], w) == 't' and depth[t[k]] == 0:
            run.append(t[k]); k -= 1
        if k < 0: continue
        tof = [i for i in run if ops[i][0] in kmsim.TOFFOLI_LIKE]
        if not tof: continue
        last_read = t[k]
        if depth[last_read]: continue
        tests.setdefault(last_read + 1, []).append(('tail', w, sorted(run), len(tof)))
    for s0, w in births:
        if depth[s0]: continue
        t = touch[w]; k = bisect.bisect_left(t, s0)
        run = []
        while k < len(t) and role(ops[t[k]], w) == 't' and depth[t[k]] == 0:
            run.append(t[k]); k += 1
        if k >= len(t): continue
        tof = [i for i in run if ops[i][0] in kmsim.TOFFOLI_LIKE]
        if len(tof) < 2: continue
        tests.setdefault(t[k], []).append(('head', w, run, len(tof)))
    print('tail runs with Toffolis:', sum(1 for v in tests.values() for x in v if x[0] == 'tail'),
          'head runs with >=2 Toffolis:', sum(1 for v in tests.values() for x in v if x[0] == 'head'), flush=True)
    # Pass 2: tests at the recorded times (state BEFORE op `time`).
    sim = kmsim.Sim(ops, registers['x']); sampler = kmsim.Sampler(sim, count=4096)
    nonzero = {w: bool(sim.get(w).any()) for w in qw}
    rows = []
    def before(index, s):
        if index not in tests: return
        live = [w for w in qw if nonzero[w]]
        for kind, w, run, k in tests[index]:
            others = [u for u in live if u != w]
            target = s.get(w)
            aff = kmsim.affine_relation(s, sampler, target, others)
            quad = None if aff is not None else audit_debts.quadratic_relation(s, sampler, target, others)
            if aff is None and quad is None: continue
            terms = [[u] for u in aff[0]] + ([[]] if aff[1] else []) if aff is not None else quad
            h = 0 if aff is not None else product_rank(terms, others)
            saving = k if kind == 'tail' else k - h
            if saving <= 0: continue
            row = dict(kind=kind, wire=w, test_op=index, line=ops[index][4], run=run, run_lines=[ops[i][4] for i in run],
                       toffolis=k, products_needed=h, saving=saving, terms=terms)
            rows.append(row)
            print(json.dumps({x: row[x] for x in ('kind', 'wire', 'test_op', 'toffolis', 'products_needed', 'saving')}), flush=True)
    def after2(index, s):
        for w in set(ops[index][1]):
            if w in nonzero: nonzero[w] = bool(s.get(w).any())
    sim.run(before=before, after=after2)
    out = dict(rows=rows, total_saving=sum(r['saving'] for r in rows), seconds=time.monotonic() - began)
    args.out.write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps({k: v for k, v in out.items() if k != 'rows'}))


if __name__ == '__main__':
    main()
