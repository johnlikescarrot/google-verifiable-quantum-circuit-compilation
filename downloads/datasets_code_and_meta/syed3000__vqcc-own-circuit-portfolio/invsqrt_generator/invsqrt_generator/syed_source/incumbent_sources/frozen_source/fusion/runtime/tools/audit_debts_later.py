#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. SPDX-License-Identifier: Apache-2.0.
# Credits: Opus and Astra.
"""For every costly measurement debt (see audit_debts.py), test at later operations whether the
debt function has become a degree<=2 GF(2) polynomial of the wires alive then, in which case the
debt can be deferred and repaid there with Z/CZ gates (zero Toffolis). Full domain, exact confirm."""
import argparse, json, sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kmsim, audit_debts

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('kmx', type=Path); ap.add_argument('debts', type=Path)
    ap.add_argument('--out', type=Path, required=True); ap.add_argument('--every', type=int, default=16)
    args = ap.parse_args(); began = time.monotonic()
    ops, registers = kmsim.parse(args.kmx.read_text()); qw = kmsim.quantum_wires(ops)
    debts = {r['hmr_op']: r for r in json.loads(args.debts.read_text())['rows'] if not r.get('nested')}
    sim = kmsim.Sim(ops, registers['x']); sampler = kmsim.Sampler(sim, count=4096)
    nonzero = {w: bool(sim.get(w).any()) for w in qw}
    pending, found = {}, {}
    def before(index, s):
        kind, a, cond, angle, line = ops[index]
        if kind == 'HMR' and index in debts and len(s.stack) == 1:
            pending[index] = s.get(a[0]).copy()
    def after(index, s):
        for w in ops[index][1]:
            if w in nonzero: nonzero[w] = bool(s.get(w).any())
        if not pending or len(s.stack) > 1 or index % args.every: return
        live = [w for w in qw if nonzero[w]]
        quad = audit_debts.Quad(s, sampler, live)
        for hmr in list(pending):
            if hmr >= index: continue
            terms = quad.solve(sampler.take(pending[hmr]))
            if terms is None: continue
            bad = quad.exact(pending[hmr], terms)
            if bad is None:
                found[hmr] = dict(hmr_op=hmr, repay_op=index, delay=index - hmr, terms=[[live[i] for i in t] for t in terms],
                                  block_toffolis=debts[hmr]['block_toffolis'], stage=debts[hmr]['stage'])
                print(json.dumps({k: found[hmr][k] for k in ('hmr_op', 'repay_op', 'delay', 'block_toffolis', 'stage')} | dict(nterms=len(terms))), flush=True)
                del pending[hmr]
            else:
                sampler.add(bad)
    sim.run(before=before, after=after)
    out = dict(debts=len(debts), repayable_later=len(found), expected_saving=0.5 * sum(f['block_toffolis'] for f in found.values()),
               found=list(found.values()), seconds=time.monotonic() - began)
    args.out.write_text(json.dumps(out, indent=1) + '\n'); print(json.dumps({k: v for k, v in out.items() if k != 'found'}))
if __name__ == '__main__': main()
