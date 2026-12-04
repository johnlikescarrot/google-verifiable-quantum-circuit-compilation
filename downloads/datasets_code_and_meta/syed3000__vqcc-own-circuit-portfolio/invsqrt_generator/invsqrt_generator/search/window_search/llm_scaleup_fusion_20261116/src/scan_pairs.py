# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon,
# Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Families (a)/(b)/(d) on one target: find sets of Toffolis onto the same target whose summed
quadratic contribution has a lower Dickson rank than their count, synthesize a merged block at
an insertion point, and prove the window exactly (free entry state, all measurement outcomes).
"""
from __future__ import annotations

import json
import sys
import time

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from kmscan import parse_kmx, ONE, ZERO, pmul, window_equivalent  # noqa: E402
from globalscan import global_pass  # noqa: E402
from rewrite import dickson, synth_block  # noqa: E402

ALLPOS = False
READS = {'CX': (0,), 'CCX': (0, 1), 'CZ': (0, 1), 'CCZ': (0, 1, 2), 'Z': (0,), 'Z_POW': (0,),
         'HMR': (0,), 'SWAP': (0, 1), 'CSWAP': (0, 1, 2), 'R': (0,)}


def load(path, nq, inputs, cut=24):
    ops = parse_kmx(path)
    nb = 1 + max([b for op in ops for b in op.bs] + [op.cond for op in ops if op.cond is not None])
    st, snaps, conds, depth, final = global_pass(ops, nq, inputs, nb, cut_terms=cut)
    return ops, snaps, conds, depth


def try_group(ops, snaps, conds, depth, group, positions, nq):
    """group: list of CCX indices onto one target. Try each insertion position."""
    t = ops[group[0]].qs[2]
    prods = []
    for i in group:
        a, b, _ = ops[i].qs
        prods.append((snaps[i][a], snaps[i][b]))
    red = dickson(prods)
    if red is None:
        return None, 'dickson self-check failed'
    pairs, lin = red
    if len(pairs) >= len(group):
        return None, 'no rank saving'
    results = []
    for T in positions:
        if depth[T] != 0:
            results.append((T, 'inside condition block'))
            continue
        wires = {q: snaps[T][q] for q in range(nq)}
        block = synth_block(pairs, lin, t, wires)
        if block is None:
            continue
        lo = min(min(group), T)
        hi = max(max(group), T)
        orig = ops[lo:hi + 1]
        new = []
        for k in range(lo, hi + 1):
            if k == T:
                new += block
            if k in group:
                continue
            new.append(ops[k])
        ok, info = window_equivalent(orig, new)
        if ok:
            return {'group': group, 'T': T, 'block': [o.line for o in block], 'lo': lo, 'hi': hi,
                    'info': info, 'pairs': len(pairs)}, 'PROVED'
        results.append((T, info.get('reason')))
    return None, results if results else 'forms never simultaneously available on wires'


def main(path, nq, ninput, maxdist=3000, out=None, inputs=None, cut=24):
    t0 = time.time()
    ops, snaps, conds, depth = load(path, nq, inputs if inputs is not None else list(range(ninput)), cut)
    by_t = {}
    for i, op in enumerate(ops):
        if op.name == 'CCX':
            by_t.setdefault(op.qs[2], []).append(i)
    found = []
    tried = 0
    log = []
    for t, idx in sorted(by_t.items()):
        for x in range(len(idx)):
            for y in range(x + 1, len(idx)):
                i, j = idx[x], idx[y]
                if j - i > maxdist:
                    break
                if conds[i] != ONE or conds[j] != ONE:
                    continue
                prods = [(snaps[i][ops[i].qs[0]], snaps[i][ops[i].qs[1]]),
                         (snaps[j][ops[j].qs[0]], snaps[j][ops[j].qs[1]])]
                red = dickson(prods)
                if red is None or len(red[0]) >= 2:
                    continue
                tried += 1
                # insertion points: i, j, and every depth-0 point in between where t is not read
                positions = list(range(i, j + 1)) if ALLPOS else [i, j]
                res, why = try_group(ops, snaps, conds, depth, [i, j], positions, nq)
                log.append({'i': i + 1, 'j': j + 1, 't': t, 'rank_pairs': len(red[0]),
                            'result': 'PROVED' if res else why})
                if res:
                    found.append(res)
    print(f'{path}: tried {tried} rank-reducible pairs, proved {len(found)}, {time.time()-t0:.1f}s')
    for r in log:
        print(json.dumps(r, default=str))
    if out:
        json.dump({'found': found, 'log': log}, open(out, 'w'), indent=1, default=str)
    return found


if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), out=sys.argv[4] if len(sys.argv) > 4 else None)
