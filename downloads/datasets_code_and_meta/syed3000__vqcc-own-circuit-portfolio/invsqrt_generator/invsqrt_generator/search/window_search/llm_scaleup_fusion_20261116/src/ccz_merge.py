# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Exact CCZ phase-polynomial merge scanner (own code; generalises the majority-phase rewrite Qwen3.8 found on
W02975). Runs on the Colab VM.

For every CCZ g1 and each of its three qubits q: walk forward inside g1's condition frame while q is never
modified (by any op, conditional or not) and the frame stays open, tracking every other qubit as an affine
GF(2) form of the qubit values at g1 (X/CX/SWAP update forms, HMR/R reset to 0, CCX/CSWAP targets and any
conditionally modified wire become unknown). Later CCZs in the SAME frame without an `if` bit that contain q and
whose other two operands are known contribute q*a_j*b_j to the sign. For a group G (g1 + a subset of them) the
combined phase is C*q*Q(x) with Q = sum a_j*b_j (q := 1 inside Q, since q*q = q). Dickson reduction writes
Q = sum_{t<=r} u_t v_t + affine, with r = rank/2 minimal; so G can be replaced by r CCZs (each u_t, v_t put on two
wires by CX/X conjugation at g1, CCZ q p_u p_v, undone) plus CZ/Z for q*affine, placed just before g1 in the same
frame. Saving = (|G| - r) executed CCZs whenever the frame fires (weighted by its exact firing probability).
Each hit is then proved with the coupled whole-circuit XMSim proof (all 3,133,452 x, all HMR outcomes).

usage: ccz_merge.py circuit.kmx out_dir [--workers N] [--kmax 7] [--span 4000]"""
import argparse
import itertools
import json
import multiprocessing as mp
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kmscan import parse_kmx, parse_line, pmul  # noqa: E402
from xmsim import XMSim  # noqa: E402
import winlib  # noqa: E402

NQ, WIDTH, MAXX = 43, 22, 3133452
MOD = {'X': (0,), 'CX': (1,), 'CCX': (2,), 'SWAP': (0, 1), 'CSWAP': (1, 2), 'HMR': (0,), 'R': (0,)}


def frames(ops):
    st, out = [], []
    for i, op in enumerate(ops):
        if op.name == 'POP_CONDITION':
            st.pop()
            out.append(tuple(st))
            continue
        out.append(tuple(st))
        if op.name == 'PUSH_CONDITION':
            st.append(i)
    return out


def bits(m):
    k = 0
    while m:
        if m & 1:
            yield k
        m >>= 1
        k += 1


def form_poly(f):
    m, c = f
    s = set(1 << w for w in bits(m))
    if c:
        s.add(0)
    return frozenset(s)


def collect(ops, fr, i, q, span):
    """Candidate CCZs (index, form_a, form_b) after anchor i with shared control q, in g1's frame."""
    F = fr[i]
    d = len(F)
    st = {w: ((1 << w), 0) for w in range(NQ)}
    out = []
    a0 = [x for x in ops[i].qs if x != q]
    out.append((i, st[a0[0]], st[a0[1]]))
    for j in range(i + 1, min(len(ops), i + span)):
        op = ops[j]
        fj = fr[j]
        if fj[:d] != F:
            break  # frame closed
        n = op.name
        same = (fj == F and op.cond is None)
        if n in MOD:
            tg = [op.qs[k] for k in MOD[n]]
            if q in tg:
                break
            if not same:
                for t in tg:
                    st[t] = None
            elif n == 'X':
                t = tg[0]
                if st[t] is not None:
                    st[t] = (st[t][0], st[t][1] ^ 1)
            elif n == 'CX':
                a, t = op.qs
                st[t] = None if (st[a] is None or st[t] is None) else (st[t][0] ^ st[a][0], st[t][1] ^ st[a][1])
            elif n == 'SWAP':
                a, b = op.qs
                st[a], st[b] = st[b], st[a]
            elif n in ('HMR', 'R'):
                st[tg[0]] = (0, 0)
            else:  # CCX, CSWAP: nonlinear
                for t in tg:
                    st[t] = None
        elif n == 'CCZ' and same and q in op.qs:
            o = [x for x in op.qs if x != q]
            if st[o[0]] is not None and st[o[1]] is not None:
                out.append((j, st[o[0]], st[o[1]]))
    return out


def dickson(Q, q):
    """Q: frozenset of monomials (degree <= 2) with q already substituted. -> (products [(u,v)], remainder poly)."""
    Q = set(Q)
    prods = []
    while True:
        quad = [m for m in Q if bin(m).count('1') == 2]
        if not quad:
            break
        m = min(quad)
        i, j = list(bits(m))
        A = 0  # neighbours of i (except j)
        Bn = 0  # neighbours of j (except i)
        for mm in Q:
            if bin(mm).count('1') != 2:
                continue
            if mm >> i & 1 and mm != m:
                A |= mm & ~(1 << i)
            if mm >> j & 1 and mm != m:
                Bn |= mm & ~(1 << j)
        u = ((1 << i) | Bn, 0)
        v = ((1 << j) | A, 0)
        uv = pmul(form_poly(u), form_poly(v))
        Q ^= set(uv)
        prods.append((u, v))
    return prods, frozenset(Q)


def subst_q(P, q):
    out = set()
    for m in P:
        mm = m & ~(1 << q)
        if mm in out:
            out.remove(mm)
        else:
            out.add(mm)
    return frozenset(out)


def group_rank(cands, q):
    Q = set()
    for _, fa, fb in cands:
        Q ^= set(subst_q(pmul(form_poly(fa), form_poly(fb)), q))
    prods, rem = dickson(frozenset(Q), q)
    return prods, rem


def build(q, prods, rem):
    """Replacement ops (kmx lines) placed before the anchor: phase remainder first (entry coordinates), then one
    CX/X-conjugated CCZ per product."""
    lines = []
    blocks = []
    extra = set()
    for (mu, cu), (mv, cv) in prods:
        if mu & ~mv == 0:  # Su subset of Sv: use u*(v+u) = u*v + u
            mv, cv = mv ^ mu, cv ^ cu
            extra ^= set(form_poly((mu, cu)))
        if mu & ~mv == 0 or mv == 0:
            return None
        pu = min(bits(mu & ~mv))
        pv = min(bits(mv))
        if q in (pu, pv) or (mu >> q & 1) or (mv >> q & 1):
            return None
        pre = ['CX q%d q%d' % (w, pu) for w in bits(mu) if w != pu] + (['X q%d' % pu] if cu else [])
        pre += ['CX q%d q%d' % (w, pv) for w in bits(mv) if w != pv] + (['X q%d' % pv] if cv else [])
        blocks.append(pre + ['CCZ q%d q%d q%d' % (q, pu, pv)] + pre[::-1])
    R = set(rem) ^ extra
    for m in sorted(R):
        if m == 0:
            lines.append('Z q%d' % q)
        else:
            b = list(bits(m))
            if len(b) != 1:
                return None
            lines.append('CZ q%d q%d' % (q, b[0]))
    for blk in blocks:
        lines += blk
    return lines


def scan(ops, kmax, span):
    fr = frames(ops)
    hits = []
    for i, op in enumerate(ops):
        if op.name != 'CCZ' or op.cond is not None:
            continue
        for q in op.qs:
            c = collect(ops, fr, i, q, span)
            if len(c) < 2:
                continue
            best = None
            rest = c[1:kmax]
            for size in range(1, len(rest) + 1):
                for sub in itertools.combinations(rest, size):
                    G = [c[0]] + list(sub)
                    prods, rem = group_rank(G, q)
                    sav = len(G) - len(prods)
                    if sav > 0 and (best is None or sav > best[0] or (sav == best[0] and len(G) < len(best[1]))):
                        best = (sav, G, prods, rem)
            if best:
                sav, G, prods, rem = best
                rep = build(q, prods, rem)
                if rep is None:
                    continue
                hits.append(dict(anchor=i, q=q, ccz=[g[0] for g in G], lines=[ops[g[0]].line for g in G],
                                 n_ccz=len(G), r=len(prods), saving_static=sav, replacement=rep,
                                 frame_depth=len(fr[i])))
    return hits


def apply_hits(ops, hits):
    ins, dels = {}, set()
    for h in hits:
        ins.setdefault(h['anchor'], []).extend(parse_line(s) for s in h['replacement'])
        dels.update(h['ccz'])
    out = []
    for i, op in enumerate(ops):
        out += ins.get(i, [])
        if i not in dels:
            out.append(op)
    return out


def frame_prob(ops, anchors):
    """Exact firing probability of the condition frame at each anchor (all x, uniform outcomes)."""
    nb = 1 + max([b for op in ops for b in op.bs] + [op.cond for op in ops if op.cond is not None])
    xs = np.arange(1, MAXX + 1, dtype=np.uint64)
    sim = XMSim(len(xs), NQ, nb, max_terms=4096)
    sim.write_int_register(list(range(WIDTH)), xs)
    want = set(anchors)
    P = {}
    for i, op in enumerate(ops):
        if i in want:
            try:
                R = winlib.reach_table(sim, [], [], max_vars=24)
                P[i] = float(sum(R['W'])) / R['denom']
            except OverflowError:
                P[i] = float('nan')  # too many measurement variables in the frame condition: report static saving
        sim.step(op)
    return P


def prove_one(args):
    path, hits, tag = args
    from splice import exact_equivalent_coupled
    ops = parse_kmx(path)
    new = apply_hits(ops, hits)
    nb = 1 + max([b for op in ops for b in op.bs] + [op.cond for op in ops if op.cond is not None])
    t0 = time.time()
    ok, rep = exact_equivalent_coupled(ops, new, [], nb)
    rep['seconds'] = round(time.time() - t0, 1)
    return tag, ok, rep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('circuit'); ap.add_argument('out')
    ap.add_argument('--workers', type=int, default=20); ap.add_argument('--kmax', type=int, default=7)
    ap.add_argument('--span', type=int, default=4000)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    t0 = time.time()
    ops = parse_kmx(a.circuit)
    hits = scan(ops, a.kmax, a.span)
    # de-duplicate: identical CCZ sets keep the larger saving
    uniq = {}
    for h in hits:
        k = tuple(sorted(h['ccz']))
        if k not in uniq or h['saving_static'] > uniq[k]['saving_static']:
            uniq[k] = h
    hits = list(uniq.values())
    P = frame_prob(ops, [h['anchor'] for h in hits])
    for k, h in enumerate(hits):
        h['frame_prob'] = P[h['anchor']]
        h['saving_expected'] = h['saving_static'] * P[h['anchor']]
        h['id'] = 'C%03d' % k
    hits.sort(key=lambda h: (-h['saving_expected'], h['anchor']))
    print('scan', round(time.time() - t0, 1), 's; candidate groups', len(hits), flush=True)
    # prove every hit alone (coupled whole-circuit XMSim proof)
    with mp.get_context('fork').Pool(max(1, min(a.workers, len(hits) or 1))) as pool:
        res = pool.map(prove_one, [(a.circuit, [h], h['id']) for h in hits], chunksize=1)
    okmap = {tag: (ok, rep) for tag, ok, rep in res}
    for h in hits:
        ok, rep = okmap[h['id']]
        h['exact_equivalent_alone'] = ok
        h['proof_alone'] = {k: rep[k] for k in ('qubits_equal', 'sign_equal', 'zpow_equal', 'bits_equal_all', 'seconds')}
    # greedy non-overlapping stack of proved hits
    used, stack = set(), []
    for h in hits:
        if not h['exact_equivalent_alone'] or used & set(h['ccz']):
            continue
        if any(abs(h['anchor'] - s['anchor']) == 0 for s in stack):
            continue
        stack.append(h)
        used |= set(h['ccz'])
    tag, ok, rep = prove_one((a.circuit, stack, 'stack'))
    new = apply_hits(ops, stack)
    kmx = f'{a.out}/q43_ccz_stack.kmx'
    with open(kmx, 'w') as f:
        for op in new:
            f.write(op.line + '\n')
    summary = dict(n_candidates=len(hits), n_proved_alone=sum(h['exact_equivalent_alone'] for h in hits),
                   n_stacked=len(stack), stacked_ids=[h['id'] for h in stack],
                   saving_expected_stacked=sum(h['saving_expected'] for h in stack),
                   saving_static_stacked=sum(h['saving_static'] for h in stack),
                   stack_exact_equivalent=ok, stack_proof={k: rep[k] for k in ('qubits_equal', 'sign_equal', 'zpow_equal',
                                                                               'bits_equal_all', 'scratch_zero_b', 'seconds')},
                   seconds=round(time.time() - t0, 1))
    json.dump(dict(summary=summary, hits=hits), open(f'{a.out}/ccz_hits.json', 'w'), indent=1)
    print(json.dumps(summary, indent=1), flush=True)
    for h in hits:
        print(h['id'], 'L%d' % (h['anchor'] + 1), 'q%d' % h['q'], 'ccz', h['n_ccz'], '->', h['r'], 'p', h['frame_prob'],
              'save', h['saving_expected'], 'proved', h['exact_equivalent_alone'], flush=True)


if __name__ == '__main__':
    main()
