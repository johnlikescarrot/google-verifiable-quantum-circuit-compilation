#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. SPDX-License-Identifier: Apache-2.0.
# Credits: Opus and Astra.
"""Exact re-synthesis of single-wire accumulation segments (e.g. the root decoder outputs) in a final kmx text.

A segment is a contiguous op range in which exactly one wire (the target) changes and every other wire returns to
its value (CX frames around CCX gates). Its effect is target ^= F(live wires). On all 3,133,452 inputs this tool
  * finds the segment of each requested target inside the region between two anchor gates,
  * lists the live wires that are functions of the table address (128 classes, from the pinned model),
  * writes the care table (128 rows) of F over those wires for tools/minand_sat.py,
and, given a SAT form with fewer ANDs (possibly nested), rewrites the segment:
  gates feeding other gates go to clean helper wires and are erased by HMR + a conditional CZ of their two factor forms.

analyze:  macrun.py tools/resynth_seg.py analyze IN.kmx --first "CCX q18 q15 q28" --last "CCX q7 q20 q18" --targets q7,q11,q8,q13 --outdir D
apply:    macrun.py tools/resynth_seg.py apply IN.kmx --seg D/seg_q8.json --form FORM.json --out OUT.kmx
A result counts only after the exact full-domain proof and kme.
"""
from pathlib import Path
import argparse, json, sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kmsim
import refit_angles as ra

WRITE = {'X': 0, 'CX': 1, 'CCX': 2}


def writes(op):
    kind, a = op[0], op[1]
    return a[WRITE[kind]] if kind in WRITE else None


def address_classes():
    variant, proof, oracle = ra.load_everything()
    xs = np.arange(1, ra.MAX_X + 1, dtype=np.uint64)
    _, chart = oracle._model.phase_units(xs, return_chart=True)
    return (np.asarray(chart['v'], dtype=np.int64) >> 5)


def bits_of(sim, vec):
    return np.unpackbits(vec.view(np.uint8), bitorder='little')[:sim.n]


def analyze(args):
    text = args.kmx.read_text()
    lines = text.split('\n')
    ops, registers = kmsim.parse(text)
    xreg = next(iter(registers.values()))
    def find(gate, start=0):
        k, *a = gate.split()
        for i in range(start, len(ops)):
            if ops[i][0] == k and list(ops[i][1]) == a and ops[i][2] is None:
                return i
        raise SystemExit('anchor not found: ' + gate)
    lo = find(args.first); hi = find(args.last, lo)
    print('region ops', lo, hi, 'lines', ops[lo][4], ops[hi][4])
    cls = address_classes()
    sim = kmsim.Sim(ops, xreg)
    sim.run(stop=lo)
    allq = kmsim.quantum_wires(ops)
    # snapshots of every wire at every op of the region (bit vectors), kept as hashes + lazily stored states
    states = {}
    def snap(i):
        states[i] = {w: sim.get(w).copy() for w in allq if sim.get(w).any()}
    position = lo
    targets = args.targets.split(',')
    segs = {}
    for t in targets:
        w_ops = [i for i in range(lo, hi + 1) if writes(ops[i]) == t]
        assert w_ops, t
        # contiguous group: the LAST maximal run of writes with CCX
        groups = [[w_ops[0]]]
        for i in w_ops[1:]:
            if i - groups[-1][-1] <= 60: groups[-1].append(i)
            else: groups.append([i])
        groups = [g for g in groups if any(ops[i][0] == 'CCX' for i in g)]
        segs[t] = (groups[-1][0], groups[-1][-1])
    want = sorted(set(p for s0, e0 in segs.values() for p in list(range(s0 - 40, s0 + 1)) + list(range(e0 + 1, e0 + 42))))
    for p in want:
        if p < lo or p > hi + 60: continue
        sim.run(start=position, stop=p); position = p
        snap(p)
    out = {}
    def classconst(vec):
        b = bits_of(sim, vec)
        lo_c = np.full(128, 2, dtype=np.int64); hi_c = np.full(128, -1, dtype=np.int64)
        np.minimum.at(lo_c, cls, b); np.maximum.at(hi_c, cls, b)
        return bool(np.all((lo_c == hi_c) | (hi_c < 0))), b
    first = np.full(128, -1, dtype=np.int64)
    np.maximum.at(first, cls, np.arange(sim.n))
    reps = first[first >= 0]
    for t, (s0, e0) in segs.items():
        best = None
        for s in range(s0, s0 - 40, -1):
            if s not in states: continue
            for e in range(e0 + 1, e0 + 41):
                if e not in states: continue
                A, B = states[s], states[e]
                keys = set(A) | set(B)
                changed = sorted(w for w in keys if not np.array_equal(A.get(w, sim.zero), B.get(w, sim.zero)))
                cand = (len(changed), e - s, s, e, changed)
                if best is None or cand < best:
                    best = cand
        nchg, span, s, e, changed = best
        if any(ops[i][0] in ('HMR', 'PUSH_CONDITION', 'POP_CONDITION') or ops[i][2] is not None for i in range(s, e)):
            print('segment of', t, 'contains measurements/conditions: skipped'); continue
        A, B = states[s], states[e]
        ccx = sum(1 for i in range(s, e) if ops[i][0] in ('CCX', 'CCZ', 'CSWAP'))
        inputs = []
        for w in sorted(A, key=lambda q: int(q[1:])):
            if w in changed: continue
            ok, _ = classconst(A[w])
            if ok: inputs.append(w)
        cols = [bits_of(sim, A[w])[reps] for w in inputs]
        dcols = []
        for w in changed:
            ok, db = classconst((A.get(w, sim.zero) ^ B.get(w, sim.zero)) & sim.ones)
            assert ok, ('delta of %s is not an address function' % w)
            dcols.append(db[reps])
        rows = [[int(c[r]) for c in cols] + [int(c[r]) for c in dcols] for r in range(len(reps))]
        free = [w for w in allq if w not in A and w not in B and not any(w in ops[i][1] for i in range(s, e))]
        seg = dict(target=t, start_op=s, stop_op=e, start_line=ops[s][4], stop_line=ops[e][4], toffolis=ccx,
                   outputs=changed, nonzero_before=[w for w in changed if A.get(w, sim.zero).any()],
                   inputs=inputs, rows=rows, free_wires=free)
        args.outdir.mkdir(parents=True, exist_ok=True)
        (args.outdir / f'seg_{t}.json').write_text(json.dumps(seg) + '\n')
        print('target %s: ops %d..%d (lines %d..%d), %d Toffolis, changed wires %s (nonzero before: %s), %d inputs, %d rows, free wires %s' % (
            t, s, e, ops[s][4], ops[e][4], ccx, changed, seg['nonzero_before'], len(inputs), len(rows), free))
        out[t] = seg
    return out



def scan(args):
    """Every cluster of same-target CCX gates in ops [lo, hi): clean window, changed wires, table, free wires."""
    text = args.kmx.read_text()
    ops, registers = kmsim.parse(text)
    xreg = next(iter(registers.values()))
    lo, hi = args.lo, args.hi
    cls_all = address_classes()
    # a sample of inputs (up to 160 per address class) keeps the per-op snapshots small; the exact proof decides later
    rng = np.random.default_rng(11)
    pick = []
    for c in range(128):
        idx = np.flatnonzero(cls_all == c)
        pick.extend(rng.choice(idx, size=min(160, len(idx)), replace=False).tolist())
    pick = np.array(sorted(pick))
    cls = cls_all[pick]
    sim = kmsim.Sim(ops, xreg, xs=(pick + 1).astype(np.uint64))
    allq = kmsim.quantum_wires(ops)
    ccx = [i for i in range(lo, hi) if ops[i][0] == 'CCX' and ops[i][2] is None]
    clusters = []
    for i in ccx:
        t = ops[i][1][2]
        if clusters and clusters[-1][0] == t and i - clusters[-1][2] <= args.gap:
            clusters[-1][2] = i; clusters[-1][3] += 1
        else:
            clusters.append([t, i, i, 1])
    print('region', lo, hi, ':', len(ccx), 'CCX in', len(clusters), 'clusters')
    want = sorted(set(p for t, a, b, n in clusters for p in list(range(a - 45, a + 1)) + list(range(b + 1, b + 47))))
    states = {}
    position = 0
    for p_ in want:
        if p_ < 0 or p_ > len(ops): continue
        sim.run(start=position, stop=p_); position = p_
        states[p_] = {w: sim.get(w).copy() for w in allq if sim.get(w).any()}
    first = np.full(128, -1, dtype=np.int64)
    np.maximum.at(first, cls, np.arange(sim.n))
    reps = first[first >= 0]
    def classconst(vec):
        b = bits_of(sim, vec)
        lo_c = np.full(128, 2, dtype=np.int64); hi_c = np.full(128, -1, dtype=np.int64)
        np.minimum.at(lo_c, cls, b); np.maximum.at(hi_c, cls, b)
        return bool(np.all((lo_c == hi_c) | (hi_c < 0))), b
    args.outdir.mkdir(parents=True, exist_ok=True)
    for idx, (t, a, b, n) in enumerate(clusters):
        best = None
        for s in range(a, a - 45, -1):
            if s not in states: continue
            for e in range(b + 1, b + 46):
                if e not in states: continue
                A, B = states[s], states[e]
                changed = sorted(w for w in (set(A) | set(B)) if not np.array_equal(A.get(w, sim.zero), B.get(w, sim.zero)))
                cand = (len(changed), e - s, s, e, changed)
                if best is None or cand < best:
                    best = cand
        nchg, span, s, e, changed = best
        bad = any(ops[i][0] in ('HMR', 'PUSH_CONDITION', 'POP_CONDITION') or ops[i][2] is not None for i in range(s, e))
        A, B = states[s], states[e]
        tof = sum(1 for i in range(s, e) if ops[i][0] in ('CCX', 'CCZ', 'CSWAP'))
        inputs, okd = [], True
        for w in sorted(A, key=lambda q: int(q[1:])):
            if w in changed: continue
            ok, _ = classconst(A[w])
            if ok: inputs.append(w)
        dcols = []
        for w in changed:
            ok, db = classconst((A.get(w, sim.zero) ^ B.get(w, sim.zero)) & sim.ones)
            okd = okd and ok
            dcols.append(db[reps])
        free = [w for w in allq if w not in A and w not in B and not any(w in ops[i][1] for i in range(s, e))]
        note = ('MEASUREMENT INSIDE ' if bad else '') + ('' if okd else 'NOT ADDRESS FUNCTION ')
        print('seg %2d target %s: ops %d..%d, %d Toffolis, changed %s, %d inputs, free %s %s' % (idx, t, s, e, tof, changed, len(inputs), free, note))
        if bad or not okd or nchg > 2:
            continue
        cols = [bits_of(sim, A[w])[reps] for w in inputs]
        rows = [[int(c[r]) for c in cols] + [int(c[r]) for c in dcols] for r in range(len(reps))]
        seg = dict(index=idx, target=t, start_op=s, stop_op=e, start_line=ops[s][4], stop_line=ops[e][4], toffolis=tof,
                   outputs=changed, inputs=inputs, rows=rows, free_wires=free)
        (args.outdir / f'seg_{idx:02d}.json').write_text(json.dumps(seg) + '\n')
        (args.outdir / f'tt_{idx:02d}.json').write_text(json.dumps(dict(inputs=inputs, outputs=changed, rows=rows)) + '\n')


def frame(L, R):
    """Pivots and CX list realising forms L, R (lists of wire names) on two distinct wires; returns (i, j, cxs, extraL)."""
    L, R = list(dict.fromkeys(L)), list(dict.fromkeys(R))
    extra = False
    if set(L) <= set(R):
        R = [w for w in R if w not in L]; extra = True          # L*R = L*(R^L) ^ L
    elif set(R) <= set(L):
        L, R = R, [w for w in L if w not in R]; extra = True    # symmetric: L*R = R*(L^R) ^ R, now "L" is the old R
    assert L and R, 'degenerate product'
    i = next(w for w in L if w not in R); j = next(w for w in R if w not in L)
    cxs = [(w, i) for w in L if w != i] + [(w, j) for w in R if w != j]
    return i, j, cxs, (list(L) if extra else [])


def apply(args):
    text = args.kmx.read_text()
    lines = text.split('\n')
    seg = json.loads(args.seg.read_text())
    form = json.loads(args.form.read_text())
    assert form['status'] == 'SAT'
    names = form['inputs']; n = len(names); k = len(form['gates'])
    t = seg['target']
    assert set(names) <= set(seg['inputs'])
    used_later = set()
    for g in form['gates']:
        used_later |= {x - n for x in g['left'] + g['right'] if x >= n}
    helpers = sorted(used_later)
    free = list(seg['free_wires'])
    assert len(free) >= len(helpers), ('not enough clean wires', free, helpers)
    hw = {g: free[i] for i, g in enumerate(helpers)}
    # a classical bit that is written before it is read after the segment
    stop_line = seg['stop_line'] - 1
    bit = None
    for i in range(stop_line, len(lines)):
        tk = lines[i].split()
        if tk and tk[0] == 'HMR':
            cand = tk[2]
            if not any(cand in lines[j].split() for j in range(stop_line, i)):
                bit = cand
            break
    assert bit, 'no safe classical bit'
    def wire(x):
        return names[x] if x < n else hw[x - n]
    body = []
    def product(g, target):
        L = [wire(x) for x in form['gates'][g]['left']]; R = [wire(x) for x in form['gates'][g]['right']]
        i, j, cxs, extra = frame(L, R)
        body.extend('CX %s %s' % c for c in cxs)
        body.append('CCX %s %s %s' % (i, j, target))
        body.extend('CX %s %s' % c for c in reversed(cxs))
        body.extend('CX %s %s' % (w, target) for w in extra)
    out_terms = form['output']['terms']
    if form['output']['constant']:
        body.append('X ' + t)
    for x in out_terms:
        if x < n:
            body.append('CX %s %s' % (names[x], t))
    for g in range(k):
        if g in hw:
            product(g, hw[g])
            if n + g in out_terms:
                body.append('CX %s %s' % (hw[g], t))
        else:
            assert n + g in out_terms, 'gate neither used nor output'
            product(g, t)
    # erase helpers, last first: HMR + conditional CZ of the two factor forms (+ Z of the extra linear part)
    for g in reversed(helpers):
        L = [wire(x) for x in form['gates'][g]['left']]; R = [wire(x) for x in form['gates'][g]['right']]
        i, j, cxs, extra = frame(L, R)
        body.append('HMR %s %s' % (hw[g], bit))
        body.append('PUSH_CONDITION if ' + bit)
        body.extend('CX %s %s' % c for c in cxs)
        body.append('CZ %s %s' % (i, j))
        body.extend('CX %s %s' % c for c in reversed(cxs))
        body.extend('Z ' + w for w in extra)
        body.append('POP_CONDITION')
    new = lines[:seg['start_line'] - 1] + body + lines[seg['stop_line'] - 1:]
    args.out.write_text('\n'.join(new))
    print(json.dumps(dict(target=t, old_toffolis=seg['toffolis'], new_toffolis=k, helpers=hw, bit=bit, lines=len(body))))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    a = sub.add_parser('analyze'); a.add_argument('kmx', type=Path); a.add_argument('--first', required=True)
    a.add_argument('--last', required=True); a.add_argument('--targets', required=True); a.add_argument('--outdir', type=Path, required=True)
    c = sub.add_parser('scan'); c.add_argument('kmx', type=Path); c.add_argument('--lo', type=int, required=True); c.add_argument('--hi', type=int, required=True)
    c.add_argument('--gap', type=int, default=60); c.add_argument('--outdir', type=Path, required=True)
    b = sub.add_parser('apply'); b.add_argument('kmx', type=Path); b.add_argument('--seg', type=Path, required=True)
    b.add_argument('--form', type=Path, required=True); b.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    if args.cmd == 'analyze':
        analyze(args)
    elif args.cmd == 'scan':
        scan(args)
    else:
        apply(args)


if __name__ == '__main__':
    main()
