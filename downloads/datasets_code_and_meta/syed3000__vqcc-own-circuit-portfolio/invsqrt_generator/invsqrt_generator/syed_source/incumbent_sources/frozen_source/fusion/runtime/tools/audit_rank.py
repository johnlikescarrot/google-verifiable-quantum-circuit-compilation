#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. SPDX-License-Identifier: Apache-2.0.
# Credits: Opus and Astra.
"""Affine-rank profile: at every operation where >= --min-live wires are nonzero,
report wires that are affine functions of the other wires (sample rank, then exact).
A dependent idle wire can be CX-cleared for free across a width peak."""
import argparse, json, sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kmsim

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('kmx', type=Path); ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--min-live', type=int, default=47); ap.add_argument('--build', type=Path)
    args = ap.parse_args(); began = time.monotonic()
    ops, registers = kmsim.parse(args.kmx.read_text()); xreg = registers['x']; qw = kmsim.quantum_wires(ops)
    cuts = json.loads(args.build.read_text())['cuts'] if args.build else []
    sim = kmsim.Sim(ops, xreg); sampler = kmsim.Sampler(sim, count=2048)
    nonzero = {w: bool(sim.get(w).any()) for w in qw}
    rows = []
    def after(index, s):
        kind, a, cond, angle, line = ops[index]
        for w in a:
            if w in nonzero: nonzero[w] = bool(s.get(w).any())
        live = [w for w in qw if nonzero[w]]
        if len(live) < args.min_live or len(s.stack) > 1: return
        vecs = [sampler.take(s.get(w)) for w in live] + [sampler.take(s.ones)]
        # rank via elimination; record dependent wires
        basis = {}; dependent = []
        order = list(range(len(vecs)))
        for i in [len(vecs) - 1] + order[:-1]:
            v = vecs[i]
            while v:
                p = v.bit_length() - 1
                h = basis.get(p)
                if h is None: basis[p] = v; break
                v ^= h
            if not v and i < len(live): dependent.append(live[i])
        if dependent:
            exact = []
            for w in dependent:
                others = [u for u in live if u != w]
                rel = kmsim.affine_relation(s, sampler, s.get(w), others)
                if rel is not None: exact.append(dict(wire=w, equals=rel[0], constant=int(rel[1])))
            if exact:
                rows.append(dict(op=index, line=line, kind=kind, args=list(a), live=len(live), dependent=exact))
    sim.run(after=after)
    def stage_of(i):
        for c in cuts:
            if i < c['instruction_cut']: return c['name']
        return 'final_layout'
    for r in rows: r['stage'] = stage_of(r['op'])
    args.out.write_text(json.dumps(dict(min_live=args.min_live, rows=rows, seconds=time.monotonic() - began)) + '\n')
    print('ops with exact affine dependency at live>=%d: %d  (%.1fs)' % (args.min_live, len(rows), time.monotonic() - began))
    from collections import Counter
    c = Counter((r['stage'], r['live'], tuple(sorted(d['wire'] for d in r['dependent']))) for r in rows)
    for k, n in sorted(c.items(), key=lambda kv: -kv[1])[:60]: print(n, k)
if __name__ == '__main__': main()
