# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon,
# Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Family (f) MEASURE-FIRST (own implementation of the idea).

`CCX a b t` at line i whose target t is afterwards never *read* before an `HMR t m` at line h
(only XOR-targeted: X t, CX * t, CCX * * t), with a and b not modified in (i, h):
the CCX changes t by a*b, and the only observable effect of t's value at h is the kickback
(-1)^(m * t). So delete the CCX and put `CZ a b if m` right after the HMR (inside the CCX's
condition context, re-pushed if the HMR sits in an enclosing block). The measured bit m keeps
its distribution and value, t is 0 after the HMR in both versions. Saves 1 Toffoli times the
probability that the CCX runs. Candidates are screened on a sample, then proved by the exact
whole-circuit check (all inputs, all measurement outcomes).
"""
from __future__ import annotations

import json
import sys
import time

import numpy as np

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from kmscan import parse_kmx, mk, Op, META  # noqa: E402

XOR_TARGET = {'X': (0,), 'CX': (1,), 'CCX': (2,)}


def roles(op, q):
    """'xor' if q is only XOR-targeted by op, 'read' if op reads/swaps/resets q, None if untouched."""
    if q not in op.qs:
        return None
    pos = [k for k, x in enumerate(op.qs) if x == q]
    if op.name in XOR_TARGET and all(p in XOR_TARGET[op.name] for p in pos):
        return 'xor'
    return 'read'


MODIFY = {'X': (0,), 'CX': (1,), 'CCX': (2,), 'SWAP': (0, 1), 'CSWAP': (1, 2), 'HMR': (0,), 'R': (0,)}


def modifies(op, q):
    return any(op.qs[p] == q for p in MODIFY.get(op.name, ()) if p < len(op.qs))


def contexts(ops):
    st = []
    out = []
    for i, op in enumerate(ops):
        out.append(tuple(st))
        if op.name == 'PUSH_CONDITION':
            st.append(i)
        elif op.name == 'POP_CONDITION' and st:
            st.pop()
    return out


def candidates(ops, max_scan=20000):
    ctx = contexts(ops)
    out = []
    stats = {'ccx': 0, 'target_next_read_is_hmr': 0, 'controls_unmodified': 0, 'context_ok': 0}
    for i, op in enumerate(ops):
        if op.name != 'CCX':
            continue
        stats['ccx'] += 1
        a, b, t = op.qs
        h = None
        for j in range(i + 1, min(len(ops), i + max_scan)):
            r = roles(ops[j], t)
            if r is None or r == 'xor':
                continue
            if ops[j].name == 'HMR' and ops[j].cond is None:
                h = j
            break
        if h is None:
            continue
        stats['target_next_read_is_hmr'] += 1
        if any(modifies(ops[k], a) or modifies(ops[k], b) for k in range(i + 1, h)):
            continue
        stats['controls_unmodified'] += 1
        ci, ch = ctx[i], ctx[h]
        if ci[:len(ch)] != ch:
            continue
        stats['context_ok'] += 1
        extra = [ops[p].cond for p in ci[len(ch):]]
        if op.cond is not None:
            extra.append(op.cond)
        m = ops[h].bs[0]
        block = [Op('PUSH_CONDITION', (), (), (), None, bb, None, 'PUSH_CONDITION if b%d' % bb) for bb in extra]
        block.append(mk('CZ', (a, b), cond=m))
        block += [Op('POP_CONDITION', (), (), (), None, None, None, 'POP_CONDITION') for _ in extra]
        out.append({'i': i, 'h': h, 'block': block, 'depth': len(ci)})
    return out, stats


def patch(ops, cands):
    dels = {c['i'] for c in cands}
    ins = {}
    for c in cands:
        ins.setdefault(c['h'], []).extend(c['block'])
    new = []
    for k, op in enumerate(ops):
        if k not in dels:
            new.append(op)
        new += ins.get(k, [])
    return new


def main(path, nq, width, max_x, out_json, prove=True):
    from relmerge2 import run_sample, same_result, sample_xs
    from xmsim import exact_equivalent
    t0 = time.time()
    ops = parse_kmx(path)
    nb = 1 + max([b for op in ops for b in op.bs] + [op.cond for op in ops if op.cond is not None])
    cands, stats = candidates(ops)
    print(json.dumps(stats), f'{len(cands)} candidates', flush=True)
    res = {'stats': stats, 'candidates': []}
    if cands:
        xs = sample_xs(max_x, 8192, 21)
        base = run_sample(ops, nq, nb, width, xs, 22)
        good = []
        for c in cands:
            new = patch(ops, [c])
            ok = same_result(base, run_sample(new, nq, nb, width, xs, 22))
            rec = {'line': c['i'] + 1, 'op': ops[c['i']].line, 'hmr_line': c['h'] + 1,
                   'hmr': ops[c['h']].line, 'depth': c['depth'],
                   'block': [o.line for o in c['block']], 'screen': ok}
            res['candidates'].append(rec)
            print(json.dumps(rec), flush=True)
            if ok:
                good.append(c)
        if good and prove:
            new = patch(ops, good)
            ok, rep = exact_equivalent(ops, new, nq, nb, width, max_x)
            res['combined_exact_equivalent'] = ok
            res['combined_proof'] = rep
            res['combined_lines'] = [c['i'] + 1 for c in good]
            print('combined exact proof:', ok, flush=True)
    res['seconds'] = round(time.time() - t0, 1)
    json.dump(res, open(out_json, 'w'), indent=1, default=str)
    return res


if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5])
