# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""CCZ phase-polynomial merge WITH exact reachable facts (own code, Colab VM). Extends ccz_merge.py.

For a CCZ group G (anchor g1 + later CCZs in the same frame sharing control q; size 1 allowed) the phase is
C*q*Q(x) with Q quadratic in the anchor-entry values of the support wires S. It only has to be reproduced on the
states that actually occur at g1 with C = 1 and q = 1. The exact reachable table of (S, q) at g1 (all 3,133,452 x,
all earlier outcomes, outer condition 1) gives the space Z of degree-<=2 polynomials over S vanishing there; any
Q' in Q + Z is an exactly equivalent phase. The minimum Dickson rank over Q + Z (enumerated when dim Z <= ZMAX)
gives the CCZ count; saving = |G| - r'. Every hit is proved with the coupled whole-circuit XMSim proof, the proved
hits are stacked (disjoint CCZ sets) and the stack is proved again.

usage: ccz_facts.py circuit.kmx out_dir [--workers N] [--kmax 7] [--zmax 14] [--smax 14]"""
import argparse
import itertools
import json
import multiprocessing as mp
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kmscan import parse_kmx  # noqa: E402
from xmsim import XMSim  # noqa: E402
import winlib  # noqa: E402
import ccz_merge as CM  # noqa: E402

NQ, WIDTH, MAXX = 43, 22, 3133452


def poly_Q(G, q):
    Q = set()
    for _, fa, fb in G:
        Q ^= set(CM.subst_q(CM.pmul(CM.form_poly(fa), CM.form_poly(fb)), q))
    return frozenset(Q)


def support(P):
    s = 0
    for m in P:
        s |= m
    return [w for w in CM.bits(s)]


def vanishing_space(Tq, S):
    """Tq: reachable tuples (bit k = wire S[k]). -> list of polynomials (frozensets of monomials over wire ids)
    of degree <= 2 vanishing on all of them (basis of the null space)."""
    n = len(S)
    X = winlib.tuples_to_bits(np.asarray(Tq, np.int64), n)
    Fm, lab = winlib.quad_features(X)
    ns = winlib.gf2_nullspace(Fm)
    out = []
    for v in ns:
        mons = set()
        for k, l in enumerate(lab):
            if v[k]:
                m = 0
                for t in l:
                    m |= 1 << S[t]
                mons ^= {m}
        out.append(frozenset(mons))
    return out


def best_rank(Q, Z, zmax):
    Z = Z[:zmax]
    best = None
    for mask in range(1 << len(Z)):
        P = set(Q)
        for j in range(len(Z)):
            if mask >> j & 1:
                P ^= set(Z[j])
        prods, rem = CM.dickson(frozenset(P), None)
        if best is None or len(prods) < len(best[0]):
            best = (prods, rem, mask)
            if not prods:
                break
    return best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('circuit'); ap.add_argument('out')
    ap.add_argument('--workers', type=int, default=20); ap.add_argument('--kmax', type=int, default=5)
    ap.add_argument('--zmax', type=int, default=10); ap.add_argument('--smax', type=int, default=14)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    t0 = time.time()
    ops = parse_kmx(a.circuit)
    fr = CM.frames(ops)
    cand = {}  # anchor -> list of (q, collected list)
    for i, op in enumerate(ops):
        if op.name == 'CCZ' and op.cond is None:
            for q in op.qs:
                c = CM.collect(ops, fr, i, q, 4000)
                cand.setdefault(i, []).append((q, c))
    nb = 1 + max([b for op in ops for b in op.bs] + [op.cond for op in ops if op.cond is not None])
    xs = np.arange(1, MAXX + 1, dtype=np.uint64)
    sim = XMSim(len(xs), NQ, nb, max_terms=4096)
    sim.write_int_register(list(range(WIDTH)), xs)
    hits, stats = [], dict(anchors=len(cand), groups_tested=0, skipped_support=0, skipped_reach=0)
    for i, op in enumerate(ops):
        if i in cand:
            for q, c in cand[i]:
                rest = c[1:a.kmax]
                groups = [[c[0]] + list(sub) for size in range(0, len(rest) + 1)
                          for sub in itertools.combinations(rest, size)]
                allS = set()
                for G in groups:
                    allS |= set(support(poly_Q(G, q)))
                allS.discard(q)
                S_all = sorted(allS)
                if len(S_all) + 1 > a.smax + 1:
                    # fall back to the anchor-only support union of small groups
                    S_all = S_all[:a.smax]
                try:
                    R = winlib.reach_table(sim, S_all + [q], [])
                except OverflowError:
                    stats['skipped_reach'] += 1
                    continue
                T = np.asarray(R['T'], np.int64)
                Tq = T[(T >> len(S_all)) & 1 == 1] & ((1 << len(S_all)) - 1)
                P_fire = float(sum(R['W'])) / R['denom']
                best = None
                for G in groups:
                    Q = poly_Q(G, q)
                    S = support(Q)
                    if not set(S) <= set(S_all):
                        stats['skipped_support'] += 1
                        continue
                    stats['groups_tested'] += 1
                    idx = [S_all.index(w) for w in S]
                    sub = np.zeros(len(Tq), np.int64)
                    for k, w in enumerate(idx):
                        sub |= ((Tq >> w) & 1) << k
                    sub = np.unique(sub)
                    Z = vanishing_space(sub, S) if len(sub) else []
                    prods, rem, mask = best_rank(Q, Z, a.zmax)
                    sav = len(G) - len(prods)
                    if sav > 0 and (best is None or sav > best[0] or (sav == best[0] and len(G) < len(best[1]))):
                        best = (sav, G, prods, rem, mask, len(Z))
                if best:
                    sav, G, prods, rem, mask, dz = best
                    rep = CM.build(q, prods, rem)
                    if rep is None:
                        continue
                    hits.append(dict(anchor=i, q=q, ccz=[g[0] for g in G], lines=[ops[g[0]].line for g in G],
                                     n_ccz=len(G), r=len(prods), saving_static=sav, replacement=rep,
                                     frame_depth=len(fr[i]), frame_prob=P_fire, saving_expected=sav * P_fire,
                                     uses_facts=bool(mask), vanishing_dim=dz))
        sim.step(op)
    uniq = {}
    for h in hits:
        k = tuple(sorted(h['ccz']))
        if k not in uniq or h['saving_expected'] > uniq[k]['saving_expected']:
            uniq[k] = h
    hits = sorted(uniq.values(), key=lambda h: (-h['saving_expected'], h['anchor']))
    for k, h in enumerate(hits):
        h['id'] = 'F%03d' % k
    print('scan', round(time.time() - t0, 1), 's;', stats, 'candidate groups', len(hits), flush=True)
    if hits:
        with mp.get_context('fork').Pool(max(1, min(a.workers, len(hits)))) as pool:
            res = pool.map(CM.prove_one, [(a.circuit, [h], h['id']) for h in hits], chunksize=1)
        okmap = {tag: (ok, rep) for tag, ok, rep in res}
        for h in hits:
            ok, rep = okmap[h['id']]
            h['exact_equivalent_alone'] = ok
            h['proof_alone'] = {k: rep[k] for k in ('qubits_equal', 'sign_equal', 'zpow_equal', 'bits_equal_all', 'seconds')}
    used, stack = set(), []
    for h in hits:
        if not h.get('exact_equivalent_alone') or used & set(h['ccz']) or any(h['anchor'] == s['anchor'] for s in stack):
            continue
        stack.append(h); used |= set(h['ccz'])
    summary = dict(stats=stats, n_candidates=len(hits), n_proved_alone=sum(bool(h.get('exact_equivalent_alone')) for h in hits),
                   n_stacked=len(stack), stacked_ids=[h['id'] for h in stack],
                   saving_expected_stacked=sum(h['saving_expected'] for h in stack))
    if stack:
        tag, ok, rep = CM.prove_one((a.circuit, stack, 'stack'))
        new = CM.apply_hits(ops, stack)
        with open(f'{a.out}/q43_cczf_stack.kmx', 'w') as f:
            for op in new:
                f.write(op.line + '\n')
        summary.update(stack_exact_equivalent=ok, stack_proof={k: rep[k] for k in (
            'qubits_equal', 'sign_equal', 'zpow_equal', 'bits_equal_all', 'scratch_zero_b', 'seconds')})
    summary['seconds'] = round(time.time() - t0, 1)
    json.dump(dict(summary=summary, hits=hits), open(f'{a.out}/cczf_hits.json', 'w'), indent=1)
    print(json.dumps(summary, indent=1), flush=True)
    for h in hits:
        print(h['id'], 'L%d' % (h['anchor'] + 1), 'q%d' % h['q'], 'ccz', h['n_ccz'], '->', h['r'], 'p', h['frame_prob'],
              'save', h['saving_expected'], 'facts', h['uses_facts'], 'proved', h.get('exact_equivalent_alone'), flush=True)


if __name__ == '__main__':
    main()
