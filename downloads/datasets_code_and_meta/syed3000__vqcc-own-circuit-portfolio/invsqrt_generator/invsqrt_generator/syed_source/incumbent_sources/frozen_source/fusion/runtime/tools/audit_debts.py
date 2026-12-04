#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. SPDX-License-Identifier: Apache-2.0.
# Credits: Opus and Astra.
"""Costly measurement debts: classically conditioned blocks that contain Toffoli-like gates.

Each such block repays the phase (-1)^(m f) of an earlier HMR whose measured value f was not
a quadratic polynomial of the wires the designer had available. This scan measures, on all
3,133,452 inputs, for every costly block:
  * the debt function f (value of the measured wire just before its HMR),
  * whether f is a GF(2) polynomial of degree <= 2 in the OTHER wires alive at the HMR
    (then the debt is repayable right there with Z/CZ gates: zero Toffolis),
  * optionally (--later N) the same test against the wires alive at later operations.
Candidates only; a rewrite counts after the exact50 proof.
"""
import argparse, json, sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kmsim


def blocks_of(ops):
    """Top-level PUSH_CONDITION blocks: (start, stop_inclusive, condition bit, toffoli count)."""
    out, stack = [], []
    for i, (kind, a, cond, angle, line) in enumerate(ops):
        if kind == 'PUSH_CONDITION':
            stack.append((i, cond))
        elif kind == 'POP_CONDITION':
            start, bit = stack.pop()
            if not stack:
                tof = sum(1 for k in range(start, i) if ops[k][0] in kmsim.TOFFOLI_LIKE)
                out.append((start, i, bit, tof))
    return out


class Quad:
    """Sampled quadratic span of a wire set with exact full-domain confirmation."""

    def __init__(self, sim, sampler, wires):
        self.sim, self.sampler, self.wires = sim, sampler, wires
        self.samples = [sampler.take(sim.get(w)) for w in wires]
        self.terms = [()] + [(i,) for i in range(len(wires))] + \
                     [(i, j) for i in range(len(wires)) for j in range(i + 1, len(wires))]
        self.basis = {}
        ones = sampler.take(sim.ones)
        for t, term in enumerate(self.terms):
            v = ones if not term else self.samples[term[0]] if len(term) == 1 else \
                self.samples[term[0]] & self.samples[term[1]]
            combo = 1 << t
            while v:
                p = v.bit_length() - 1
                hit = self.basis.get(p)
                if hit is None:
                    self.basis[p] = (v, combo)
                    break
                v ^= hit[0]
                combo ^= hit[1]

    def solve(self, sample):
        v, combo = sample, 0
        while v:
            hit = self.basis.get(v.bit_length() - 1)
            if hit is None:
                return None
            v ^= hit[0]
            combo ^= hit[1]
        return [self.terms[t] for t in range(len(self.terms)) if combo >> t & 1]

    def exact(self, target, terms):
        acc = target.copy()
        for term in terms:
            if not term:
                acc ^= self.sim.ones
            elif len(term) == 1:
                acc ^= self.sim.get(self.wires[term[0]])
            else:
                acc ^= self.sim.get(self.wires[term[0]]) & self.sim.get(self.wires[term[1]])
        return kmsim.first_set(acc)


def quadratic_relation(sim, sampler, target, wires, refine=12):
    for _ in range(refine):
        quad = Quad(sim, sampler, wires)
        terms = quad.solve(sampler.take(target))
        if terms is None:
            return None
        bad = quad.exact(target, terms)
        if bad is None:
            return [[wires[i] for i in term] for term in terms]
        sampler.add(bad)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('kmx', type=Path); ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--build', type=Path); ap.add_argument('--all-hmr', action='store_true')
    args = ap.parse_args(); began = time.monotonic()
    ops, registers = kmsim.parse(args.kmx.read_text()); xreg = registers['x']; qw = kmsim.quantum_wires(ops)
    cuts = json.loads(args.build.read_text())['cuts'] if args.build else []

    def stage_of(i):
        for c in cuts:
            if i < c['instruction_cut']:
                return c['name']
        return 'final_layout'

    blocks = [b for b in blocks_of(ops) if b[3] > 0]
    # Most recent HMR writing each block's condition bit (and whether the bit was modified since).
    last_writer, modified = {}, {}
    debt_of_block = {}
    starts = {b[0]: b for b in blocks}
    for i, (kind, a, cond, angle, line) in enumerate(ops):
        if kind == 'HMR':
            last_writer[a[1]] = i; modified[a[1]] = False
        elif kind in ('BIT_INVERT', 'BIT_STORE0', 'BIT_STORE1'):
            modified[a[0]] = True
        if i in starts:
            bit = starts[i][2]
            debt_of_block[i] = (last_writer.get(bit), modified.get(bit, True))
    hmr_targets = {}
    for start, (writer, mod) in debt_of_block.items():
        if writer is not None and not mod:
            hmr_targets.setdefault(writer, []).append(start)
    print('costly blocks:', len(blocks), 'with a direct HMR writer:', sum(len(v) for v in hmr_targets.values()),
          'static Toffolis in them:', sum(b[3] for b in blocks), flush=True)

    sim = kmsim.Sim(ops, xreg); sampler = kmsim.Sampler(sim, count=4096)
    nonzero = {w: bool(sim.get(w).any()) for w in qw}
    rows = []

    def before(index, s):
        kind, a, cond, angle, line = ops[index]
        if kind != 'HMR' or index not in hmr_targets:
            return
        if len(s.stack) > 1:
            rows.append(dict(hmr_op=index, line=line, wire=a[0], bit=a[1], nested=True, blocks=hmr_targets[index]))
            return
        target = s.get(a[0])
        others = [w for w in qw if w != a[0] and nonzero[w]]
        affine = kmsim.affine_relation(s, sampler, target, others)
        quad = None if affine is not None else quadratic_relation(s, sampler, target, others)
        tof = sum(starts[b][3] for b in hmr_targets[index])
        row = dict(hmr_op=index, line=line, wire=a[0], bit=a[1], stage=stage_of(index), live_others=len(others),
                   blocks=[dict(start=b, stop=starts[b][1], toffolis=starts[b][3]) for b in hmr_targets[index]],
                   block_toffolis=tof, affine=None if affine is None else dict(wires=affine[0], constant=int(affine[1])),
                   quadratic_terms=quad, free_here=affine is not None or quad is not None)
        rows.append(row)
        print(json.dumps({k: row[k] for k in ('hmr_op', 'wire', 'stage', 'block_toffolis', 'free_here')} |
                         dict(terms=None if quad is None else len(quad))), flush=True)

    def after(index, s):
        for w in ops[index][1]:
            if w in nonzero:
                nonzero[w] = bool(s.get(w).any())

    sim.run(before=before, after=after)
    free = [r for r in rows if r.get('free_here')]
    result = dict(costly_blocks=len(blocks), analysed=len(rows), free_here=len(free),
                  expected_saving_if_all_free=0.5 * sum(r['block_toffolis'] for r in free),
                  rows=rows, seconds=time.monotonic() - began)
    args.out.write_text(json.dumps(result, indent=1) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'rows'}))


if __name__ == '__main__':
    main()
