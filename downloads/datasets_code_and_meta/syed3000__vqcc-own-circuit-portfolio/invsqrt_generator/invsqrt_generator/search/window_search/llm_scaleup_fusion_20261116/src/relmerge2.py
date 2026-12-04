# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon,
# Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Relation-aware two-into-one Toffoli merge, general version.

Pairs of CCX onto the same target t with no reset (HMR/R) of t between them, in the same
condition context (same open PUSH blocks, same `if` bit). Reads of t between them are allowed:
the screen simulates the whole patched circuit on a sample, and the proof is the exact
whole-circuit equivalence of XMSim (all x, all measurement outcomes).
"""
from __future__ import annotations

import bisect
import json
import sys
import time

import numpy as np

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from kmscan import parse_kmx, mk, META  # noqa: E402
from bitsim import BitSim  # noqa: E402
from relmerge import VecSpace, synth, to_int  # noqa: E402
from xmsim import exact_equivalent  # noqa: E402


def sample_xs(max_x, n_random, seed):
    """Screening inputs: every x below 8192 (rare small-x branches), values next to every
    power of two and to max_x, and n_random uniform draws."""
    rng = np.random.default_rng(seed)
    s = set(range(1, min(8192, max_x) + 1))
    for k in range(64):
        for d in (-2, -1, 0, 1, 2):
            v = (1 << k) + d
            if 1 <= v <= max_x:
                s.add(v)
    for d in range(64):
        if max_x - d >= 1:
            s.add(max_x - d)
    s.update(int(v) for v in rng.integers(1, max_x + 1, size=n_random))
    return np.array(sorted(s), dtype=np.uint64)


def run_sample(ops, nq, nb, width, xs, seed):
    sim = BitSim(len(xs), nq, nb, seed=seed)
    sim.write_int_register(list(range(width)), xs)
    zp = []
    for op in ops:
        if op.name == 'Z_POW':
            zp.append(sim.cond(op) & sim.q[op.qs[0]])
        sim.step(op)
    return sim, zp


def same_result(a, b):
    (sa, za), (sb, zb) = a, b
    if not np.array_equal(sa.q & sa.valid, sb.q & sb.valid):
        return False
    if not np.array_equal(sa.sign & sa.valid, sb.sign & sb.valid):
        return False
    if len(za) != len(zb):
        return False
    return all(np.array_equal(x, y) for x, y in zip(za, zb))


def contexts(ops):
    """Per op: tuple of indices of the open PUSH_CONDITION ops."""
    st = []
    out = []
    for i, op in enumerate(ops):
        out.append(tuple(st))
        if op.name == 'PUSH_CONDITION':
            st.append(i)
        elif op.name == 'POP_CONDITION' and st:
            st.pop()
    return out


def main(path, nq, width, max_x, out_json, nsample=8192, seed=5, maxdist=4000, prove_limit=20):
    t0 = time.time()
    ops = parse_kmx(path)
    nb = 1 + max([b for op in ops for b in op.bs] + [op.cond for op in ops if op.cond is not None])
    ctx = contexts(ops)
    xs = sample_xs(max_x, nsample, seed)
    nsample = len(xs)
    # snapshot values (as python ints) at every CCX
    sim = BitSim(nsample, nq, nb, seed=seed + 1)
    sim.write_int_register(list(range(width)), xs)
    snaps, condv = {}, {}
    for i, op in enumerate(ops):
        if op.name == 'CCX':
            snaps[i] = [to_int(sim.q[q], nsample) for q in range(nq)]
            condv[i] = to_int(sim.cond(op), nsample)
        sim.step(op)
    base = run_sample(ops, nq, nb, width, xs, seed + 1)
    by_t, resets = {}, {}
    for i, op in enumerate(ops):
        if op.name == 'CCX':
            by_t.setdefault(op.qs[2], []).append(i)
        if op.name in ('HMR', 'R'):
            resets.setdefault(op.qs[0], []).append(i)
    pairs = []
    for t, idx in by_t.items():
        rs = resets.get(t, [])
        for x in range(len(idx)):
            for y in range(x + 1, len(idx)):
                i1, i2 = idx[x], idx[y]
                if i2 - i1 > maxdist:
                    break
                p = bisect.bisect_right(rs, i1)
                if p < len(rs) and rs[p] < i2:
                    break
                if ctx[i1] != ctx[i2] or ops[i1].cond != ops[i2].cond:
                    continue
                pairs.append((t, i1, i2))
    print(f'{len(pairs)} same-target pairs without reset, same context', flush=True)
    screened = []
    for (t, i1, i2) in pairs:
        c = condv[i1]
        if c == 0:
            continue
        W1, W2 = snaps[i1], snaps[i2]
        a1, b1, _ = ops[i1].qs
        a2, b2, _ = ops[i2].qs
        S = ((W1[a1] & W1[b1]) ^ (W2[a2] & W2[b2])) & c
        forms = [W1[a1] & c, W1[b1] & c, W2[a2] & c, W2[b2] & c]
        found = None
        for T, W in ((i1, W1), (i2, W2)):
            sp = VecSpace({q: W[q] & c for q in range(nq) if q != t}, c)
            elems = set()
            for mask in range(1, 32):
                v = 0
                for k in range(4):
                    if mask >> k & 1:
                        v ^= forms[k]
                if mask >> 4 & 1:
                    v ^= c
                elems.add(v)
            avail = {}
            for v in elems:
                cc = sp.solve(v)
                if cc is not None and any(k != 'ONE' for k in cc):
                    avail[v] = cc
            av = list(avail)
            for p in range(len(av)):
                for r in range(p + 1, len(av)):
                    u, v = av[p], av[r]
                    lc = sp.solve(S ^ (u & v))
                    if lc is None:
                        continue
                    block = synth(avail[u], avail[v], lc, t, None)
                    if block is None:
                        continue
                    new = []
                    for k, op in enumerate(ops):
                        if k == T:
                            new += block
                        if k in (i1, i2):
                            continue
                        new.append(op)
                    if same_result(base, run_sample(new, nq, nb, width, xs, seed + 1)):
                        found = (T, block, new)
                        break
                if found:
                    break
            if found:
                break
        if found:
            screened.append((t, i1, i2) + found)
            print(f'  screen PASS: t=q{t} L{i1+1} {ops[i1].line} | L{i2+1} {ops[i2].line} | T=L{found[0]+1}', flush=True)
    print(f'screened {len(screened)} in {time.time()-t0:.1f}s', flush=True)
    results = []
    for (t, i1, i2, T, block, new) in screened[:prove_limit]:
        ok, rep = exact_equivalent(ops, new, nq, nb, width, max_x)
        r = {'t': t, 'L1': i1 + 1, 'L2': i2 + 1, 'T': T + 1, 'deleted': [ops[i1].line, ops[i2].line],
             'block': [o.line for o in block], 'context_depth': len(ctx[i1]),
             'exact_equivalent': ok, 'proof': rep}
        results.append(r)
        print(json.dumps({k: r[k] for k in ('t', 'L1', 'L2', 'T', 'context_depth', 'exact_equivalent')}), flush=True)
    json.dump(results, open(out_json, 'w'), indent=1, default=str)


if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5])
