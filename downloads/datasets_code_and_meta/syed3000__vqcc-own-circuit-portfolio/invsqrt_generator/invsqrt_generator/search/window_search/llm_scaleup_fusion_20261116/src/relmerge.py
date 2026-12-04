# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon,
# Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Relation-aware merge of two Toffolis onto one target (families a/d with reachable states).

Corridor: an interval in which target t is never read (only X/CX/CCX with t as target).
Two unconditioned CCX onto t in one corridor add S = A1*B1 xor A2*B2. We look for one
product u*v plus an affine part l, all formed from wires present at the insertion point,
with S == u*v xor l on every reachable state. Screening uses a sample of inputs with random
measurement outcomes; candidates are then proved exactly:
  (1) symbolic window check, free entry state, all measurement outcomes: every qubit except t,
      every bit, the sign polynomial and Z_POW terms are identical; the two versions of t
      differ by an ANF polynomial D of the window-entry values;
  (2) D evaluated with XMSim on the exact window-entry values for *all* inputs x in
      [1, max_x] and *all* measurement outcomes is identically zero.
"""
from __future__ import annotations

import json
import sys
import time

import numpy as np

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from kmscan import parse_kmx, mk, SymState, ONE, ZERO, pmul, window_equivalent  # noqa: E402
from bitsim import BitSim  # noqa: E402
from xmsim import XMSim  # noqa: E402

READ_POS = {'CX': (0,), 'CCX': (0, 1), 'CZ': (0, 1), 'CCZ': (0, 1, 2), 'Z': (0,), 'Z_POW': (0,),
            'HMR': (0,), 'SWAP': (0, 1), 'CSWAP': (0, 1, 2), 'R': (0,)}


def reads(op, t):
    if op.name in ('SWAP', 'CSWAP', 'HMR', 'R'):
        return t in op.qs
    return any(op.qs[p] == t for p in READ_POS.get(op.name, ()))


def corridors(ops, t):
    """Maximal [s, e) intervals in which t is not read."""
    out = []
    s = 0
    for i, op in enumerate(ops):
        if t in op.qs and reads(op, t):
            if i > s:
                out.append((s, i))
            s = i + 1
    if s < len(ops):
        out.append((s, len(ops)))
    return out


class VecSpace:
    """GF(2) span of named bit vectors (python ints over the sample), plus ONE."""

    def __init__(self, named, full):
        self.piv = {}
        for k, v in list(named.items()) + [('ONE', full)]:
            c = frozenset([k])
            while v:
                p = v.bit_length() - 1
                if p in self.piv:
                    bv, bc = self.piv[p]
                    v ^= bv
                    c = c ^ bc
                else:
                    self.piv[p] = (v, c)
                    break

    def solve(self, v):
        c = frozenset()
        while v:
            p = v.bit_length() - 1
            if p not in self.piv:
                return None
            bv, bc = self.piv[p]
            v ^= bv
            c = c ^ bc
        return c


def synth(u_combo, v_combo, l_combo, t, vals):
    """Ops XOR-ing u*v + l onto t. combos are frozensets of qubit ids / 'ONE' over the values
    at the insertion point. u is formed in place on a pivot, then v (re-solved against the
    modified pivot), CCX, undo."""
    pre = []
    qs1 = sorted(k for k in u_combo if k != 'ONE')
    if not qs1:
        return None
    p1 = qs1[0]
    for s in qs1[1:]:
        pre.append(mk('CX', (s, p1)))
    if 'ONE' in u_combo:
        pre.append(mk('X', (p1,)))
    # v over modified values: v = sum(v_combo); p1 now holds u = sum(u_combo)
    # if p1 in v_combo, replacing value p1 by u requires adding u's other terms back
    vset = set(v_combo)
    if p1 in vset:
        # v_combo uses old value of p1 = u + (qs1[1:] + ONE?)
        vset.discard(p1)
        vset ^= {'P1'}
        for s in qs1[1:]:
            vset ^= {s}
        if 'ONE' in u_combo:
            vset ^= {'ONE'}
    qs2 = sorted((k if k != 'P1' else p1) for k in vset if k != 'ONE')
    cand = [k for k in qs2 if k != p1]
    if not cand:
        return None
    p2 = cand[0]
    for s in qs2:
        if s != p2:
            pre.append(mk('CX', (s, p2)))
    if 'ONE' in vset:
        pre.append(mk('X', (p2,)))
    block = pre + [mk('CCX', (p1, p2, t))] + list(reversed(pre))
    for s in sorted(k for k in l_combo if k != 'ONE'):
        block.append(mk('CX', (s, t)))
    if 'ONE' in l_combo:
        block.append(mk('X', (t,)))
    return block


def to_int(row, n):
    return int.from_bytes(row.tobytes(), 'little') & ((1 << n) - 1)


def screen(ops, nq, width, max_x, nsample=8192, seed=1):
    nb = 1 + max([b for op in ops for b in op.bs] + [op.cond for op in ops if op.cond is not None])
    rng = np.random.default_rng(seed)
    xs = rng.integers(1, max_x + 1, size=nsample, dtype=np.uint64)
    sim = BitSim(nsample, nq, nb, seed=seed + 1)
    sim.write_int_register(list(range(width)), xs)
    depth = []
    snaps = {}
    ccx_idx = [i for i, op in enumerate(ops) if op.name == 'CCX']
    need = set(ccx_idx)
    for i, op in enumerate(ops):
        depth.append(len(sim.stack))
        if i in need:
            snaps[i] = [to_int(sim.q[q], nsample) for q in range(nq)]
        sim.step(op)
    return snaps, depth


def find_candidates(ops, nq, snaps, depth, nsample, maxdist=4000):
    full = (1 << nsample) - 1
    by_t = {}
    for i, op in enumerate(ops):
        if op.name == 'CCX' and op.cond is None and depth[i] == 0:
            by_t.setdefault(op.qs[2], []).append(i)
    cands = []
    for t, idx in by_t.items():
        cors = corridors(ops, t)
        for (s, e) in cors:
            inside = [i for i in idx if s <= i < e]
            for x in range(len(inside)):
                for y in range(x + 1, len(inside)):
                    i1, i2 = inside[x], inside[y]
                    if i2 - i1 > maxdist:
                        break
                    W1, W2 = snaps[i1], snaps[i2]
                    a1, b1, _ = ops[i1].qs
                    a2, b2, _ = ops[i2].qs
                    S = (W1[a1] & W1[b1]) ^ (W2[a2] & W2[b2])
                    forms = [W1[a1], W1[b1], W2[a2], W2[b2]]
                    for T, W in ((i1, W1), (i2, W2)):
                        sp = VecSpace({q: W[q] for q in range(nq) if q != t}, full)
                        # span of the four forms plus ONE: 32 elements
                        elems = []
                        for mask in range(1, 32):
                            v = 0
                            for k in range(4):
                                if mask >> k & 1:
                                    v ^= forms[k]
                            if mask >> 4 & 1:
                                v ^= full
                            elems.append(v)
                        avail = {}
                        for v in set(elems):
                            c = sp.solve(v)
                            if c is not None and any(k != 'ONE' for k in c):
                                avail[v] = c
                        av = list(avail)
                        done = False
                        for p in range(len(av)):
                            for r in range(p, len(av)):
                                u, v = av[p], av[r]
                                R = S ^ (u & v)
                                lc = sp.solve(R)
                                if lc is not None:
                                    cands.append({'t': t, 'i1': i1, 'i2': i2, 'T': T,
                                                  'u': sorted(map(str, avail[u])),
                                                  'v': sorted(map(str, avail[v])),
                                                  'l': sorted(map(str, lc)),
                                                  '_u': avail[u], '_v': avail[v], '_l': lc})
                                    done = True
                                    break
                            if done:
                                break
                        if done:
                            break
    return cands


def build_patch(ops, cand):
    t, i1, i2, T = cand['t'], cand['i1'], cand['i2'], cand['T']
    block = synth(cand['_u'], cand['_v'], cand['_l'], t, None)
    if block is None:
        return None
    new = []
    for k, op in enumerate(ops):
        if k == T:
            new += block
        if k in (i1, i2):
            continue
        new.append(op)
    return new, block


def prove(ops, new_ops, cand, nq, width, max_x, block_len):
    """Exact proof (1) + (2) described in the module docstring."""
    t, i1, i2, T = cand['t'], cand['i1'], cand['i2'], cand['T']
    lo, hi = min(i1, i2, T), max(i1, i2, T)
    orig_w = ops[lo:hi + 1]
    # the patched window: same span with modifications
    new_w = []
    for k in range(lo, hi + 1):
        if k == T:
            new_w += build_patch(ops, cand)[1]
        if k in (i1, i2):
            continue
        new_w.append(ops[k])
    # (1) symbolic, free entry
    qs = set()
    bs = set()
    for op in orig_w + new_w:
        qs.update(op.qs)
        bs.update(op.bs)
        if op.cond is not None:
            bs.add(op.cond)
    nv = 1
    iq, ib, var_of = {}, {}, {}
    for q in sorted(qs):
        iq[q] = frozenset([1 << nv])
        var_of[nv] = ('q', q)
        nv += 1
    for b in sorted(bs):
        ib[b] = frozenset([1 << nv])
        var_of[nv] = ('b', b)
        nv += 1
    s1 = SymState(nvars_start=nv, lazy=False, init_q=iq, init_b=ib)
    s2 = SymState(nvars_start=nv, lazy=False, init_q=iq, init_b=ib)
    s1.record_r = s2.record_r = True
    for op in orig_w:
        s1.step(op)
    for op in new_w:
        s2.step(op)
    rep = {'window': [lo + 1, hi + 1], 'window_ops_orig': len(orig_w), 'window_ops_new': len(new_w)}
    ok1 = (s1.mvars == s2.mvars and s1.stack == s2.stack and s1.r_pre == s2.r_pre
           and all(s1.q[q] == s2.q[q] for q in qs if q != t)
           and all(s1.b[b] == s2.b[b] for b in bs)
           and s1.normalized_phase() == s2.normalized_phase())
    rep['symbolic_all_but_target_identical'] = bool(ok1)
    D = s1.q[t] ^ s2.q[t]
    rep['target_difference_terms'] = len(D)
    if not ok1:
        return False, rep
    mv = 0
    for m in s1.mvars:
        mv |= next(iter(m))
    if any(m & mv for m in D):
        rep['reason'] = 'difference depends on window-internal measurements'
        return False, rep
    # (2) exact evaluation of D on all reachable entry states with XMSim
    nb = 1 + max([b for op in ops for b in op.bs] + [op.cond for op in ops if op.cond is not None])
    xs = np.arange(1, max_x + 1, dtype=np.uint64)
    xm = XMSim(len(xs), nq, nb, max_terms=4096)
    xm.write_int_register(list(range(width)), xs)
    for op in ops[:lo]:
        xm.step(op)
    val = {}
    for vid, (kind, idx) in var_of.items():
        val[vid] = xm.q[idx] if kind == 'q' else xm.b[idx]
    total = {}
    for mono in D:
        term = xm.one()
        v = mono
        k = 0
        while v:
            if v & 1 and k > 0:
                term = xm.mul(term, val[k])
            v >>= 1
            k += 1
        total = xm.norm(xm.xor(total, term))
    rep['difference_on_reachable_states_is_zero'] = not total
    rep['reachable_inputs'] = int(len(xs))
    return (not total), rep


def main(path, nq, width, max_x, out_json):
    t0 = time.time()
    ops = parse_kmx(path)
    nsample = 8192
    snaps, depth = screen(ops, nq, width, max_x, nsample=nsample)
    cands = find_candidates(ops, nq, snaps, depth, nsample)
    print(f'screen: {len(cands)} sample candidates in {time.time()-t0:.1f}s', flush=True)
    results = []
    for c in cands:
        bp = build_patch(ops, c)
        if bp is None:
            results.append({k: v for k, v in c.items() if not k.startswith('_')} | {'proved': False, 'why': 'synth failed'})
            continue
        new, block = bp
        ok, rep = prove(ops, new, c, nq, width, max_x, len(block))
        r = {k: v for k, v in c.items() if not k.startswith('_')}
        r.update({'proved': ok, 'proof': rep, 'block': [o.line for o in block],
                  'deleted': [ops[c['i1']].line, ops[c['i2']].line]})
        results.append(r)
        print(json.dumps({'t': c['t'], 'L1': c['i1'] + 1, 'L2': c['i2'] + 1, 'T': c['T'] + 1, 'proved': ok, 'proof': rep}), flush=True)
    json.dump(results, open(out_json, 'w'), indent=1, default=str)
    return results


if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5])
