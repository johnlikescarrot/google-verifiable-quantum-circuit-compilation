# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon,
# Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Family (c)/(e) with reachable states: a CCX whose product (under its condition) equals an
XOR of wires present at that point (plus a constant) on every reachable state is replaced by
CX/X gates. Screen on a sample; prove by exact whole-circuit equivalence (XMSim)."""
from __future__ import annotations

import json
import sys
import time

import numpy as np

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from kmscan import parse_kmx, mk  # noqa: E402
from bitsim import BitSim  # noqa: E402
from relmerge import VecSpace, to_int  # noqa: E402
from relmerge2 import run_sample, same_result, sample_xs  # noqa: E402
from xmsim import exact_equivalent  # noqa: E402


def main(path, nq, width, max_x, out_json, nsample=8192, seed=9):
    t0 = time.time()
    ops = parse_kmx(path)
    nb = 1 + max([b for op in ops for b in op.bs] + [op.cond for op in ops if op.cond is not None])
    xs = sample_xs(max_x, nsample, seed)
    nsample = len(xs)
    sim = BitSim(nsample, nq, nb, seed=seed + 1)
    sim.write_int_register(list(range(width)), xs)
    cands = []
    for i, op in enumerate(ops):
        if op.name == 'CCX':
            a, b, t = op.qs
            c = to_int(sim.cond(op), nsample)
            if c:
                W = [to_int(sim.q[q], nsample) & c for q in range(nq)]
                sp = VecSpace({q: W[q] for q in range(nq) if q != t}, c)
                sol = sp.solve(W[a] & W[b])
                if sol is not None:
                    cands.append((i, sol))
        sim.step(op)
    print(f'{len(cands)} sample candidates in {time.time()-t0:.1f}s', flush=True)
    base = run_sample(ops, nq, nb, width, xs, seed + 1)
    results = []
    for i, sol in cands:
        op = ops[i]
        t = op.qs[2]
        repl = [mk('CX', (s, t), cond=op.cond) for s in sorted(k for k in sol if k != 'ONE')]
        if 'ONE' in sol:
            repl.append(mk('X', (t,), cond=op.cond))
        new = ops[:i] + repl + ops[i + 1:]
        if not same_result(base, run_sample(new, nq, nb, width, xs, seed + 1)):
            results.append({'line': i + 1, 'op': op.line, 'screen': 'fail on whole-circuit sample'})
            continue
        ok, rep = exact_equivalent(ops, new, nq, nb, width, max_x)
        results.append({'line': i + 1, 'op': op.line, 'replacement': [o.line for o in repl],
                        'exact_equivalent': ok, 'proof': rep})
        print(json.dumps(results[-1]), flush=True)
    json.dump(results, open(out_json, 'w'), indent=1, default=str)
    print(f'done {time.time()-t0:.1f}s; proved {sum(1 for r in results if r.get("exact_equivalent"))}')


if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5])
