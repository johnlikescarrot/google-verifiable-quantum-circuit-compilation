# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon,
# Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Family (g) feasibility on reachable states: recompute pairs whose products agree on the
screening sample (any condition context), targets exactly zero before (XMSim zero map), and
whether an exactly-zero untouched holder chain spans the gap (no time without an idle wire)."""
import json
import sys

import numpy as np

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from kmscan import parse_kmx  # noqa: E402
from bitsim import BitSim  # noqa: E402
from relmerge import to_int  # noqa: E402
from relmerge2 import sample_xs  # noqa: E402
from xm_zero import zero_map  # noqa: E402
from famg import chain  # noqa: E402


def main(path, nq, width, max_x, out_json):
    ops = parse_kmx(path)
    nb = 1 + max([b for op in ops for b in op.bs] + [op.cond for op in ops if op.cond is not None])
    Z = zero_map(ops, nq, nb, width, max_x)
    xs = sample_xs(max_x, 8192, 41)
    n = len(xs)
    sim = BitSim(n, nq, nb, seed=42)
    sim.write_int_register(list(range(width)), xs)
    prods = {}
    for i, op in enumerate(ops):
        if op.name == 'CCX' and Z[i][op.qs[2]]:
            c = sim.cond(op)
            v = to_int(c & sim.q[op.qs[0]] & sim.q[op.qs[1]], n)
            if v:
                prods.setdefault(v, []).append(i)
        sim.step(op)
    touch = {q: [] for q in range(nq)}
    for k, o in enumerate(ops):
        for q in o.qs:
            touch[q].append(k)
    iv = {q: [] for q in range(nq)}
    for q in range(nq):
        prev = -1
        for k in touch[q] + [len(ops)]:
            s, e = prev + 1, k
            if s < len(ops) and s <= e and Z[s][q]:
                iv[q].append((s, e))
            prev = k
    cnt = np.zeros(len(ops) + 1, dtype=int)
    for q, ivs in iv.items():
        for s, e in ivs:
            cnt[s:e + 1] += 1
    noidle = np.cumsum(cnt == 0)
    pairs = []
    for v, idx in prods.items():
        for x in range(len(idx) - 1):
            i, j = idx[x], idx[x + 1]
            t1, t2 = ops[i].qs[2], ops[j].qs[2]
            # first reset of t1 after i
            h = next((k for k in touch[t1] if k > i and ops[k].name in ('HMR', 'R')), None)
            if h is None or h >= j:
                continue
            gap_noidle = int(noidle[j] - noidle[h])
            p = chain(iv, t1, h + 1, j, exclude={t2}) if gap_noidle == 0 else None
            pairs.append({'compute': i + 1, 'reset': h + 1, 'recompute': j + 1, 'dist': j - i,
                          'ops': [ops[i].line, ops[h].line, ops[j].line],
                          'times_without_idle_wire': gap_noidle, 'chain': bool(p)})
    res = {'circuit': path, 'sample_inputs': n, 'recompute_pairs': len(pairs),
           'with_holder_chain': sum(p['chain'] for p in pairs), 'pairs': pairs,
           'times_without_idle_wire_total': int((cnt == 0).sum())}
    json.dump(res, open(out_json, 'w'), indent=1)
    print(json.dumps({k: res[k] for k in res if k != 'pairs'}))
    for p in pairs:
        print('  ', json.dumps(p))


if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5])
