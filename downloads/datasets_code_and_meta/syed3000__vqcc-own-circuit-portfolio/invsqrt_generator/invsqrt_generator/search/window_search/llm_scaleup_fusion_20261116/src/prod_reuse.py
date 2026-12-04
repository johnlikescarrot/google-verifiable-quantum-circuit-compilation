# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Exact CCZ -> CZ 'product reuse' scanner (own code, Colab VM); generalises the W02950 rewrite found by Qwen3.8.

A CCZ a b c at op i under condition K (its frame product, times its `if` bit) adds K*a*b*c to the sign. A CCX x y t
at op g IN THE SAME FRAME (the `if` bit unchanged between g and i) adds x_g*y_g to t. If K*x_g*y_g == K*a_i*b_i (two of
the CCZ operands, as they are at i) and the third operand c_i equals an affine combination v of the wires at g (t
excluded) on every state with K*x_g*y_g = 1, then the CCZ is deleted and `CZ t v` (v on a pivot by CX conjugation,
undone at once) is inserted both just before and just after the CCX under the same condition: the two CZs add
K*v*(t_old + t_new) = K*v*x_g*y_g = K*a_i*b_i*c_i, so the sign is unchanged on every trajectory (W02950 is this case). All equalities are exact polynomial identities over all 3,133,452 inputs and
all HMR outcomes (XMSim); v is found by exact GF(2) elimination over the flattened coefficient arrays. Each hit is then
re-proved with the coupled whole-circuit XMSim proof, hits are stacked (disjoint CCZs) and the stack is proved again.

usage: prod_reuse.py circuit.kmx out_dir [--workers N] [--dist 3000]"""
import argparse
import json
import multiprocessing as mp
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kmscan import parse_kmx, parse_line  # noqa: E402
from xmsim import XMSim, polys_equal  # noqa: E402
import winlib  # noqa: E402
import ccz_merge as CM  # noqa: E402

NQ, WIDTH, MAXX = 43, 22, 3133452
WRITES = {'X': (0,), 'CX': (1,), 'CCX': (2,), 'SWAP': (0, 1), 'CSWAP': (1, 2), 'HMR': (0,), 'R': (0,)}


def new_sim(ops):
    nb = 1 + max([b for op in ops for b in op.bs] + [op.cond for op in ops if op.cond is not None]) + 2
    xs = np.arange(1, MAXX + 1, dtype=np.uint64)
    s = XMSim(len(xs), NQ, nb, max_terms=4096)
    s.write_int_register(list(range(WIDTH)), xs)
    return s, nb


def flatten(polys, keys, w):
    out = []
    for p in polys:
        arr = np.zeros(len(keys) * w, dtype=np.uint64)
        for k, mu in enumerate(keys):
            v = p.get(mu)
            if v is not None:
                arr[k * w:(k + 1) * w] = v
        out.append(arr)
    return out


def solve(vecs, target):
    """GF(2): find a subset S of vecs with XOR == target. Returns sorted index list or None."""
    basis = []  # (pivot_word, pivot_bit, vec, tagset)
    for j, v in enumerate(vecs):
        v = v.copy(); tag = {j}
        for pw, pb, bv, bt in basis:
            if (v[pw] >> np.uint64(pb)) & np.uint64(1):
                v ^= bv; tag ^= bt
        nz = np.flatnonzero(v)
        if len(nz):
            pw = int(nz[0]); pb = int(v[pw]).bit_length() - 1
            # make pivot unique in existing basis
            for k, (qw, qb, qv, qt) in enumerate(basis):
                if (qv[pw] >> np.uint64(pb)) & np.uint64(1):
                    basis[k] = (qw, qb, qv ^ v, qt ^ tag)
            basis.append((pw, pb, v, tag))
    t = target.copy(); tag = set()
    for pw, pb, bv, bt in basis:
        if (t[pw] >> np.uint64(pb)) & np.uint64(1):
            t ^= bv; tag ^= bt
    return sorted(tag) if not t.any() else None


OPS = None


def apply_hits(ops, hs):
    ins, dels = {}, set()
    for h in hs:
        ins.setdefault(h['at'], []).extend(parse_line(s) for s in h['replacement'])
        ins.setdefault(h['at_after'], []).extend(parse_line(s) for s in h['replacement'])
        dels.add(h['ccz'])
    out = []
    for j, o in enumerate(ops):
        out += ins.get(j, [])
        if j not in dels:
            out.append(o)
    return out


def prove(args):
    hs, tag = args
    from splice import exact_equivalent_coupled
    ops = OPS
    new = apply_hits(ops, hs)
    nbb = 1 + max([b for o in ops + new for b in o.bs] + [o.cond for o in ops + new if o.cond is not None])
    ok, rep = exact_equivalent_coupled(ops, new, [], nbb)
    return tag, ok, rep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('circuit'); ap.add_argument('out')
    ap.add_argument('--workers', type=int, default=20); ap.add_argument('--dist', type=int, default=3000)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    t0 = time.time()
    ops = parse_kmx(a.circuit)
    fr = CM.frames(ops)
    ccz = [i for i, o in enumerate(ops) if o.name == 'CCZ']
    # spans of product holders: (g, t, start, end) with t unmodified in [start, end]
    nextw = {}
    spans = []
    lastw = {}
    for i in range(len(ops) - 1, -1, -1):
        op = ops[i]
        if op.name in WRITES:
            for t in [op.qs[k] for k in WRITES[op.name]]:
                nextw[t] = i
    # bit writes for the `if` bit check
    bitw = {}
    for i, op in enumerate(ops):
        if op.name in ('HMR', 'BIT_STORE0', 'BIT_STORE1', 'BIT_INVERT'):
            for b in op.bs:
                bitw.setdefault(b, []).append(i)

    def bit_unchanged(b, lo, hi):
        return not any(lo <= k < hi for k in bitw.get(b, []))
    # candidates: (CCX g, CCZ i) in the same frame, within the distance, `if` bit of the CCZ unchanged between
    cand = {}
    ccx = [g for g, o in enumerate(ops) if o.name == 'CCX' and o.cond is None]
    for i in ccz:
        Fi = fr[i]
        for g in ccx:
            if abs(g - i) > a.dist or fr[g] != Fi:
                continue
            if ops[i].cond is not None and not bit_unchanged(ops[i].cond, min(g, i), max(g, i)):
                continue
            cand.setdefault(g, []).append((i, g, ops[g].qs[2]))
    print('candidate (CCX, CCZ) pairs', sum(len(v) for v in cand.values()), flush=True)
    # pass 1: per CCZ condition K_i and the three pair products / third operands
    sim, nb = new_sim(ops)
    info = {}
    want = set(ccz)
    for i, op in enumerate(ops):
        if i in want:
            K = sim.cond(op)
            A, Bq, Cq = (sim.q[x] for x in op.qs)
            pairs = []
            for (u, v, w3) in ((A, Bq, Cq), (A, Cq, Bq), (Bq, Cq, A)):
                pairs.append((sim.mul(K, sim.mul(u, v)), w3))
            R = None
            try:
                sim.b[nb - 1] = K
                R = winlib.reach_table(sim, [], [nb - 1], max_vars=24)
                prob = float(sum(w for tt, w in zip(R['T'], R['W']) if tt & 1)) / R['denom']
            except OverflowError:
                prob = float('nan')
            sim.b[nb - 1] = {}
            info[i] = dict(K=K, pairs=pairs, prob=prob)
        sim.step(op)
    print('pass 1 done', round(time.time() - t0, 1), flush=True)
    # pass 2: test candidates
    sim, nb = new_sim(ops)
    hits, done_ccz, tested = [], set(), 0
    for p, op in enumerate(ops):
        if p in cand:
            for (i, g, t) in cand[p]:
                if i in done_ccz:
                    continue
                inf = info[i]
                K = inf['K']
                ga, gb, _ = ops[g].qs
                Kt = sim.mul(K, sim.mul(sim.q[ga], sim.q[gb]))  # what the CCX adds to t, under K
                tested += 1
                for k, (P, third) in enumerate(inf['pairs']):
                    if not P or not polys_equal(Kt, P, sim.valid):
                        continue
                    # need Kt * v == Kt * third with v affine in the wires at g other than t
                    target = sim.mul(Kt, third)
                    gens = [sim.mul(Kt, sim.q[j]) for j in range(NQ) if j != t] + [Kt]
                    names = [j for j in range(NQ) if j != t] + ['ONE']
                    keys = sorted(set().union(*[set(x.keys()) for x in gens + [target]]))
                    if not keys:
                        continue
                    vec = flatten(gens, keys, sim.w)
                    sol = solve(vec, flatten([target], keys, sim.w)[0])
                    if sol is None:
                        continue
                    J = [names[s] for s in sol if names[s] != 'ONE']
                    const = any(names[s] == 'ONE' for s in sol)
                    cond = ops[i].cond
                    sfx = (' if b%d' % cond) if cond is not None else ''
                    if not J:
                        blk = ['Z q%d%s' % (t, sfx)] if const else []
                    else:
                        piv = J[0]
                        pre = ['CX q%d q%d' % (j, piv) for j in J[1:]] + (['X q%d' % piv] if const else [])
                        blk = pre + ['CZ q%d q%d%s' % (t, piv, sfx)] + pre[::-1]
                    rep = blk  # inserted before the CCX (t = old value) and right after it (t = old + product)
                    hits.append(dict(ccz=i, ccz_line=ops[i].line, at=g, at_after=g + 1, holder_ccx=g, holder=t, pair=k,
                                     v_wires=J, v_const=const, replacement=rep, frame_prob=inf['prob'],
                                     saving_expected=inf['prob'], cond_bit=cond))
                    done_ccz.add(i)
                    break
        sim.step(op)
    print('pass 2 done', round(time.time() - t0, 1), 'tested', tested, 'hits', len(hits), flush=True)
    for k, h in enumerate(hits):
        h['id'] = 'P%03d' % k

    # insertion at index p means "before op p" (state at p = before op p); a deletion at the same index is
    # handled by placing inserted ops before op p and dropping op p only if p is the CCZ itself
    global OPS
    OPS = ops

    def apply2(hs):
        return apply_hits(ops, hs)

    if hits:
        with mp.get_context('fork').Pool(max(1, min(a.workers, len(hits)))) as pool:
            res = pool.map(prove, [([h], h['id']) for h in hits], chunksize=1)
        okm = {tag: (ok, rep) for tag, ok, rep in res}
        for h in hits:
            ok, rep = okm[h['id']]
            h['exact_equivalent_alone'] = ok
            h['proof_alone'] = {k: rep[k] for k in ('qubits_equal', 'sign_equal', 'zpow_equal', 'bits_equal_all')}
    stack = [h for h in hits if h.get('exact_equivalent_alone')]
    summary = dict(ccz_total=len(ccz), candidate_triples=sum(len(v) for v in cand.values()), tested=tested,
                   n_hits=len(hits), n_proved_alone=len(stack), saving_expected_proved=sum(h['saving_expected'] for h in stack))
    if stack:
        tag, ok, rep = prove((stack, 'stack'))
        summary.update(stack_exact_equivalent=ok, stack_proof={k: rep[k] for k in ('qubits_equal', 'sign_equal',
                                                                                  'zpow_equal', 'bits_equal_all', 'scratch_zero_b')})
        new = apply2(stack)
        with open(f'{a.out}/q43_prod_stack.kmx', 'w') as f:
            for o in new:
                f.write(o.line + '\n')
    summary['seconds'] = round(time.time() - t0, 1)
    json.dump(dict(summary=summary, hits=hits), open(f'{a.out}/prod_hits.json', 'w'), indent=1)
    print(json.dumps(summary, indent=1), flush=True)
    for h in hits:
        print(h['id'], 'ccz L%d' % (h['ccz'] + 1), h['ccz_line'], '-> CZ around CCX L%d on q%d' % (h['holder_ccx'] + 1, h['holder']),
              'v', h['v_wires'], h['v_const'], 'p', h['frame_prob'], 'proved', h.get('exact_equivalent_alone'), flush=True)


if __name__ == '__main__':
    main()
