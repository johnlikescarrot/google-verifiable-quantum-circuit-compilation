#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. SPDX-License-Identifier: Apache-2.0.
# Credits: Opus and Astra.
"""Quadratic redundancy map: at sampled operations (outside conditioned blocks), which live
wires are GF(2) polynomials of degree <= 2 in the OTHER live wires, on the whole official domain?
Such a wire can be measured away for free (HMR + Z/CZ repayment) and rebuilt later at one
Toffoli per product term, which buys a clean wire (0.5 expected Toffoli per inverse adder row)
or a qubit of width. Exact confirmation on all inputs; candidates only."""
import argparse, json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kmsim, audit_debts

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('kmx', type=Path); ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--every', type=int, default=250); ap.add_argument('--first', type=int, default=0)
    ap.add_argument('--last', type=int, default=10**9); ap.add_argument('--build', type=Path)
    args = ap.parse_args(); began = time.monotonic()
    ops, registers = kmsim.parse(args.kmx.read_text()); qw = kmsim.quantum_wires(ops)
    cuts = json.loads(args.build.read_text())['cuts'] if args.build else []
    def stage_of(i):
        for c in cuts:
            if i < c['instruction_cut']: return c['name']
        return 'final_layout'
    sim = kmsim.Sim(ops, registers['x']); sampler = kmsim.Sampler(sim, count=4096)
    nonzero = {w: bool(sim.get(w).any()) for w in qw}
    rows = []
    def after(index, s):
        for w in ops[index][1]:
            if w in nonzero: nonzero[w] = bool(s.get(w).any())
        if index < args.first or index > args.last or index % args.every or len(s.stack) > 1: return
        live = [w for w in qw if nonzero[w]]
        found = []
        for w in live:
            others = [u for u in live if u != w]
            aff = kmsim.affine_relation(s, sampler, s.get(w), others)
            if aff is not None:
                found.append(dict(wire=w, kind='affine', terms=[[u] for u in aff[0]] + ([[]] if aff[1] else [])))
                continue
            quad = audit_debts.quadratic_relation(s, sampler, s.get(w), others)
            if quad is not None:
                found.append(dict(wire=w, kind='quadratic', products=sum(1 for t in quad if len(t) == 2), terms=quad))
        rows.append(dict(op=index, stage=stage_of(index), live=len(live), redundant=found))
        print(index, stage_of(index), 'live', len(live), [(f['wire'], f['kind'], f.get('products')) for f in found], flush=True)
    sim.run(after=after)
    args.out.write_text(json.dumps(dict(rows=rows, seconds=time.monotonic() - began)) + '\n')
if __name__ == '__main__': main()
