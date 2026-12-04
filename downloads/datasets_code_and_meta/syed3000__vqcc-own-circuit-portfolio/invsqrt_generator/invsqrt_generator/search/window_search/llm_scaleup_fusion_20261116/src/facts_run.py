# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Exact entry facts for harvested windows (heavy part runs on the Colab VM CPUs).

For every window: one exact XMSim pass (all 3,133,452 x, all HMR outcomes) reaches the window start;
there we take (1) up to NANC idle zero qubits (value exactly 0 for every x and outcome) as ancillas,
(2) the exact reachable entry table T of (window qubits + ancillas, window bits) restricted to the
outer condition = 1, with weights, (3) facts from T (winlib.facts). Window-local ANF (net effect and
phase obligation) comes from kmscan with free entry variables. Dead bits: next access after the window
is an unconditional overwrite at depth 0 (or none). Dead qubits (--ztest): exact flip test (see
flip_test): every (x, outcome) trajectory is classical, so q is dead iff flipping it right after the
window changes no final qubit, sign or Z_POW control on any trajectory; a small-sample difference
proves liveness, candidates without one are confirmed over all 3,133,452 x.

usage: facts_run.py circuit.kmx windows_cand.json out.jsonl [--ids W00001,...] [--workers N]
                    [--ztest] [--nanc 2] [--limit K]"""
import argparse
import json
import multiprocessing as mp
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kmscan import parse_kmx, SymState, TOFFOLI_LIKE  # noqa: E402
from xmsim import XMSim  # noqa: E402
import winlib  # noqa: E402

NQ, WIDTH, MAXX = 43, 22, 3133452
ZBASE = 1 << 12  # z variables use monomial bits >= 12 + 1320 ... keep far above measurement vars


def dead_bits(ops, e, bits, db):
    out = []
    for b in bits:
        dead = True
        for k in range(e + 1, len(ops)):
            op = ops[k]
            reads = (op.cond == b) or (op.name == 'BIT_INVERT' and b in op.bs) or \
                    (op.name == 'PUSH_CONDITION' and op.cond == b)
            if op.name in ('BIT_STORE0', 'BIT_STORE1', 'HMR') and b in op.bs and not reads:
                if op.cond is None and db[k] == 0:
                    break  # unconditional overwrite: dead
                dead = False
                break
            if reads or (b in op.bs):
                dead = False
                break
        if dead:
            out.append(b)
    return out


def local_anf(wops, wq, wb):
    """Net effect and phase of the window ops with free entry variables (names q<i>, b<j>, m1..)."""
    init_q, init_b, names = {}, {}, {}
    v = 1
    for q in wq:
        init_q[q] = frozenset([1 << v]); names[v] = 'q%d' % q; v += 1
    for b in wb:
        init_b[b] = frozenset([1 << v]); names[v] = 'b%d' % b; v += 1
    st = SymState(nvars_start=v, lazy=False, init_q=init_q, init_b=init_b)
    st.limit = 20000
    for op in wops:
        st.step(op)
    for vv, nm in st.var_names.items():
        names[vv] = nm
    k = 0
    for mv in st.mvars:  # measurement variables in HMR order -> m1, m2, ...
        k += 1
        for bit in range(max(mv).bit_length()):
            if max(mv) >> bit & 1:
                names[bit] = 'm%d' % k
    net = {}
    for q in wq:
        if st.q[q] != init_q[q]:
            t = winlib.anf_text(st.q[q], names)
            net['q%d' % q] = t if t is not None else '(long)'
    for b in wb:
        if st.b[b] != init_b[b]:
            t = winlib.anf_text(st.b[b], names)
            net['b%d' % b] = t if t is not None else '(long)'
    sign, zp = st.normalized_phase()
    ph = winlib.anf_text(sign, names, max_terms=40)
    return dict(net=net, phase=ph if ph is not None else '(long)', n_hmr=k, zpow_terms=len(zp))


def _cont(sq, sb, stack, nm, ops, e, nx, nb, valid_n, flip=None):
    """Continue an exact XMSim from just after op e to the end; optional X on qubit `flip` first.
    Returns (final qubit polys, sign poly, zpow list)."""
    s = XMSim(valid_n, NQ, nb, max_terms=1 << 16)
    s.track_phase = True
    s.q = [dict(p) for p in sq]
    s.b = [dict(p) for p in sb]
    s.stack = [dict(p) for p in stack]
    s.nm = nm
    if flip is not None:
        s.q[flip] = s.norm(s.xor(s.q[flip], s.one()))
    for op in ops[e + 1:]:
        s.step(op)
    return s.q, s.sign, s.zpow, s.valid


def _same(A, B):
    from xmsim import polys_equal
    qa, sa, za, v = A
    qb, sb_, zb, _ = B
    if not all(polys_equal(qa[i], qb[i], v) for i in range(NQ)):
        return False
    if not polys_equal(sa, sb_, v):
        return False
    return len(za) == len(zb) and all(ea == eb and polys_equal(pa, pb, v) for (ea, pa), (eb, pb) in zip(za, zb))


def flip_test(small, big, ops, e, wq, nb):
    """Dead qubits by exact flip tests. Each trajectory (x, outcomes) is classical, so q is dead after
    the window iff flipping q there changes no final qubit, sign or Z_POW control on any trajectory.
    Stage 1: small x sample, all outcomes (a difference PROVES q live). Stage 2: candidates that show
    no difference are confirmed on all 3,133,452 x. Phase is tracked from e+1 only (the earlier sign
    is identical in both runs)."""
    ss, sn = small
    base = _cont(ss.q, ss.b, ss.stack, ss.nm, ops, e, None, nb, ss.n)
    cand = [q for q in wq if not _same(base, _cont(ss.q, ss.b, ss.stack, ss.nm, ops, e, None, nb, ss.n, flip=q))]
    live1 = set(cand)
    cands = [q for q in wq if q not in live1]
    dead = []
    if cands:
        bs = big
        bbase = _cont(bs.q, bs.b, bs.stack, bs.nm, ops, e, None, nb, bs.n)
        for q in cands:
            if _same(bbase, _cont(bs.q, bs.b, bs.stack, bs.nm, ops, e, None, nb, bs.n, flip=q)):
                dead.append(q)
    return dead, len(cands)


def work(args):
    circuit, wins, nanc, do_z, wid = args
    ops = parse_kmx(circuit)
    db, da = winlib.depths(ops)
    nb = 1 + max([b for op in ops for b in op.bs] + [op.cond for op in ops if op.cond is not None])
    xs = np.arange(1, MAXX + 1, dtype=np.uint64)
    sim = XMSim(len(xs), NQ, nb, max_terms=4096)
    sim.write_int_register(list(range(WIDTH)), xs)
    small = None
    if do_z:
        sx = np.unique(np.concatenate([np.arange(1, 1025), np.linspace(1, MAXX, 1024).astype(np.int64),
                                       np.random.default_rng(7).integers(1, MAXX + 1, 2048)])).astype(np.uint64)
        small = XMSim(len(sx), NQ, nb, max_terms=1 << 16)
        small.write_int_register(list(range(WIDTH)), sx)
    starts = {}
    for w in wins:
        starts.setdefault(w['s'], []).append(w)
    ends = {}
    out = []
    pos = 0
    pending = sorted(wins, key=lambda w: w['s'])
    last = max(max(w['s'] for w in wins), max(w['e'] for w in wins)) if do_z else max(w['s'] for w in wins)
    t0 = time.time()
    for i in range(last + 1):
        for w in starts.get(i, []):
            r = dict(id=w['id'], s=w['s'], e=w['e'])
            try:
                wq = list(w['qubits'])
                anc = [q for q in range(NQ) if q not in wq and not sim.q[q]][:nanc] if nanc else []
                wq_all = sorted(wq + anc)
                wb = list(w['bits'])
                tt = time.time()
                R = winlib.reach_table(sim, wq_all, wb)
                names = ['q%d' % q for q in wq_all] + ['b%d' % b for b in wb]
                F = winlib.facts(R['T'], names)
                wops = ops[w['s']:w['e'] + 1]
                r.update(ancillas=anc, wires_q=wq_all, wires_b=wb, T=R['T'].tolist(), W=R['W'].tolist(),
                         denom=R['denom'], V=R['V'], nsig=R['nsig'], facts=F,
                         facts_text=winlib.facts_text(F), local=local_anf(wops, wq_all, wb),
                         dead_bits=dead_bits(ops, w['e'], wb, db), reach_s=round(time.time() - tt, 2))
                if do_z:
                    ends.setdefault(w['e'], []).append(r)
            except Exception as ex:  # noqa
                r['error'] = repr(ex)[:300]
            out.append(r)
        sim.step(ops[i])
        if small is not None:
            small.step(ops[i])
        if do_z:
            for r in ends.get(i, []):
                tt = time.time()
                try:
                    dq, nc = flip_test((small, None), sim, ops, i, r['wires_q'], nb)
                    r['dead_qubits'] = dq
                    r['ztest'] = 'flip_exact: %d live by sample proof, %d full-domain checked' % (len(r['wires_q']) - nc, nc)
                except Exception as ex:  # noqa
                    r['dead_qubits'] = []
                    r['ztest'] = 'error ' + repr(ex)[:200]
                r['ztest_s'] = round(time.time() - tt, 1)
    for r in out:
        if not do_z:
            r.setdefault('dead_qubits', [])
            r.setdefault('ztest', 'not_run')
    print('worker', wid, 'windows', len(wins), 'secs', round(time.time() - t0, 1), flush=True)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('circuit'); ap.add_argument('cands'); ap.add_argument('out')
    ap.add_argument('--ids', default=''); ap.add_argument('--workers', type=int, default=1)
    ap.add_argument('--ztest', action='store_true'); ap.add_argument('--nanc', type=int, default=2)
    ap.add_argument('--limit', type=int, default=0)
    a = ap.parse_args()
    W = json.load(open(a.cands))['windows']
    if a.ids:
        keep = set(a.ids.split(','))
        W = [w for w in W if w['id'] in keep]
    if a.limit:
        W = W[:a.limit]
    W.sort(key=lambda w: w['s'])
    n = max(1, a.workers)
    # interleave by start so each worker's pass ends early on average
    chunks = [W[k::n] for k in range(n)]
    chunks = [c for c in chunks if c]
    t0 = time.time()
    jobs = [(a.circuit, c, a.nanc, a.ztest, k) for k, c in enumerate(chunks)]
    if n == 1:
        res = [work(jobs[0])]
    else:
        with mp.get_context('fork').Pool(len(jobs)) as pool:
            res = pool.map(work, jobs, chunksize=1)
    with open(a.out, 'w') as f:
        for rr in res:
            for r in rr:
                f.write(json.dumps(r) + '\n')
    print('done', sum(len(r) for r in res), 'windows in', round(time.time() - t0, 1), 's', flush=True)


if __name__ == '__main__':
    main()
