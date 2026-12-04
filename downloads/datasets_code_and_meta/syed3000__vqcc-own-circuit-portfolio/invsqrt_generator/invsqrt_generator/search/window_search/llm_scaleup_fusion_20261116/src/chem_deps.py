# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon,
# Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Chemistry loaders: is a Toffoli's product (on all reachable states) an XOR of the wires
present at that point plus earlier Toffoli products? If so the gate can be fed from kept
ancillas instead of a new Toffoli (cost: ancillas kept alive)."""
import json
import sys

import numpy as np

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from chem_reach import layout, run_loader, packed_to_int  # noqa: E402


class Basis:
    def __init__(self):
        self.b = {}

    def add(self, v, tag):
        c = tag
        while v:
            p = v.bit_length() - 1
            if p in self.b:
                v ^= self.b[p][0]
                c ^= self.b[p][1]
            else:
                self.b[p] = (v, c)
                return True
        return False

    def reduce(self, v):
        c = 0
        while v:
            p = v.bit_length() - 1
            if p not in self.b:
                return v, c
            v ^= self.b[p][0]
            c ^= self.b[p][1]
        return 0, c


def scan(k, kmx_dir, aw, J=5):
    ops, nq, nb, sel, words = layout(f'{kmx_dir}/angle_k_{k}.kmx')
    nv = aw.shape[0]
    cur = aw[:, J * k: J * k + J]
    prev = aw[:, J * (k - 1): J * k] if k > 0 else np.zeros_like(cur)
    addr = np.concatenate([np.arange(nv), np.arange(nv)])
    n = len(addr)
    sim = run_loader(ops, nq, nb, sel, words, addr, np.concatenate([prev, cur]))
    full = (1 << n) - 1
    prods = []  # (line, value)
    hits = []
    for i, op in enumerate(ops):
        if op.name == 'CCX':
            a, b, t = op.qs
            vals = [packed_to_int(sim.q[q], n) for q in range(nq)]
            P = vals[a] & vals[b]
            B = Basis()
            for q in range(nq):
                if q != t:
                    B.add(vals[q], 1 << q)
            B.add(full, 1 << nq)
            for j, (ln, pv) in enumerate(prods):
                B.add(pv, 1 << (nq + 1 + j))
            r, c = B.reduce(P)
            if r == 0:
                need = [prods[j][0] for j in range(len(prods)) if c >> (nq + 1 + j) & 1]
                wires = [q for q in range(nq) if c >> q & 1]
                hits.append({'line': i + 1, 'op': op.line, 'earlier_products_needed': need,
                             'wires': wires, 'one': bool(c >> nq & 1)})
            prods.append((i + 1, P))
        sim.step(op)
    return hits


if __name__ == '__main__':
    aw = np.load(sys.argv[2])['angle_words']
    allh = {}
    for k in range(int(sys.argv[3]), int(sys.argv[4])):
        h = scan(k, sys.argv[1], aw)
        allh[k] = h
        print('k', k, 'hits', len(h))
        for x in h[:10]:
            print('   ', json.dumps(x))
    if len(sys.argv) > 5:
        json.dump(allh, open(sys.argv[5], 'w'), indent=1)
