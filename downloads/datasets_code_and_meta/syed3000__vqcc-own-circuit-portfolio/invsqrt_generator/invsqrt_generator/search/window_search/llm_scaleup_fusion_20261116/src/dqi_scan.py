# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon,
# Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Vectorized local scan of a very large circuit (DQI V12, ~1e8 ops) for Toffoli-like gates.

Per Toffoli-like op we find, per operand qubit, the previous and next op touching it, and the
condition context (open PUSH blocks). Patterns (each a candidate for an exact window proof):
  P1 cancel pair: two identical self-inverse gates (CCX same controls/target, CCZ same set,
     CSWAP same control and pair) where, for each operand qubit, the next touch after the first
     is the second (nothing touches the operands between) and the condition context and `if`
     bit are identical.
  P2 dead AND: CCX into a target whose previous touch is an HMR or R (fresh) and whose next
     touch is HMR (value never read).
Each hit is then checked with the free-entry ANF window prover on the ops between the two
gates restricted to their operands (exact, all inputs, all measurement outcomes).
"""
from __future__ import annotations

import json
import sys
import time
from collections import Counter

import numpy as np

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from kmbsoa import read_kmb, operand_index, HAS_COND, NAMES  # noqa: E402


def main(path, out_json, max_report=200):
    t0 = time.time()
    d = read_kmb(path)
    t = d['type']
    n = len(t)
    ix = operand_index(t)
    print(f'read {n} ops in {time.time()-t0:.1f}s', flush=True)
    # qubit touches: (op index, qubit) for every qubit operand
    idx_parts, q_parts, role_parts = [], [], []
    ops3 = np.flatnonzero(ix['is3'])
    ops2 = np.flatnonzero(ix['is2'])
    ops1 = np.flatnonzero(ix['is1'])
    for arr, opsk in ((d['qqq0'], ops3), (d['qqq1'], ops3), (d['qqq2'], ops3), (d['qq0'], ops2),
                      (d['qq1'], ops2), (d['q0'], ops1)):
        idx_parts.append(opsk.astype(np.int32))
        q_parts.append(arr.astype(np.int32))
    I = np.concatenate(idx_parts)
    Q = np.concatenate(q_parts)
    del idx_parts, q_parts
    order = np.lexsort((I, Q))
    I, Q = I[order], Q[order]
    same_next = np.zeros(len(I), dtype=bool)
    same_next[:-1] = Q[1:] == Q[:-1]
    nxt = np.full(len(I), -1, dtype=np.int32)
    nxt[:-1] = np.where(same_next[:-1], I[1:], -1)
    prv = np.full(len(I), -1, dtype=np.int32)
    prv[1:] = np.where(same_next[:-1], I[:-1], -1)
    del same_next
    print(f'touch table {len(I)} entries in {time.time()-t0:.1f}s', flush=True)
    # lookup: for (op, qubit) -> position in sorted table
    key = Q.astype(np.int64) * n + I
    del Q, I
    # condition context: two ops are in the same context iff no PUSH/POP lies between them;
    # key = number of PUSH/POP ops before the op. depth = open blocks.
    is_pp = (t == 0x81) | (t == 0x01)
    pp_before = np.cumsum(is_pp, dtype=np.int32)
    pp_before -= is_pp
    tofi = np.flatnonzero(ix['is3'])
    pushes_before = np.cumsum(t == 0x81, dtype=np.int32)[tofi] - 0
    pops_before = np.cumsum(t == 0x01, dtype=np.int32)[tofi]
    depth_tof = pushes_before - pops_before
    last_pp_tof = pp_before[tofi]
    del is_pp
    hc_t = ix['hasc'][tofi]
    cond_tof = np.full(len(tofi), -1, dtype=np.int64)
    cond_tof[hc_t] = d['bc'][ix['ic'][tofi[hc_t]]]
    # Toffoli-like ops
    tof = ops3
    a0 = d['qqq0'].astype(np.int64)
    a1 = d['qqq1'].astype(np.int64)
    a2 = d['qqq2'].astype(np.int64)
    def lookup(op_idx, qub):
        pos = np.searchsorted(key, qub * n + op_idx)
        return pos
    pos0 = lookup(tof, a0)
    pos1 = lookup(tof, a1)
    pos2 = lookup(tof, a2)
    n0, n1, n2 = nxt[pos0].astype(np.int64), nxt[pos1].astype(np.int64), nxt[pos2].astype(np.int64)
    # P1: all three operands' next touch is the same op j, which is an identical gate
    cand = (n0 >= 0) & (n0 == n1) & (n1 == n2)
    hits = []
    cnt = Counter()
    def tofpos(j):
        p = int(np.searchsorted(tof, j))
        return p if p < len(tof) and tof[p] == j else -1
    for k in np.flatnonzero(cand):
        i = int(tof[k])
        j = int(n0[k])
        kj = tofpos(j)
        if kj < 0 or t[i] != t[j]:
            continue
        if cond_tof[k] != cond_tof[kj] or last_pp_tof[k] != last_pp_tof[kj]:
            cnt['context differs'] += 1
            continue
        ty = int(t[i]) & ~HAS_COND
        A = (a0[k], a1[k], a2[k])
        B = (a0[kj], a1[kj], a2[kj])
        if ty == 0x31:   # CCX
            same = A[2] == B[2] and {A[0], A[1]} == {B[0], B[1]}
        elif ty == 0x30:  # CCZ
            same = set(A) == set(B)
        else:  # CSWAP
            same = A[0] == B[0] and {A[1], A[2]} == {B[1], B[2]}
        if same:
            cnt['cancel pair ' + NAMES[ty]] += 1
            if len(hits) < max_report:
                hits.append({'pattern': 'cancel pair', 'op': NAMES[ty], 'i': i, 'j': j,
                             'qubits': [int(x) for x in A], 'cond': int(cond_tof[k])})
    # P2: dead AND
    ty3 = t[tof] & np.uint8(0x7F)
    ccx = ty3 == 0x31
    p2 = prv[pos2].astype(np.int64)
    q_next_is_hmr = (n2 >= 0)
    nt = np.where(n2 >= 0, t[np.maximum(n2, 0)] & np.uint8(0x7F), 0)
    pt = np.where(p2 >= 0, t[np.maximum(p2, 0)] & np.uint8(0x7F), 0)
    dead = ccx & (n2 >= 0) & (nt == 0x50) & ((p2 < 0) | (pt == 0x50) | (pt == 0x12))
    for k in np.flatnonzero(dead)[:max_report]:
        hits.append({'pattern': 'dead AND (fresh target, next touch HMR)', 'i': int(tof[k]),
                     'j': int(n2[k]), 'qubits': [int(a0[k]), int(a1[k]), int(a2[k])]})
    cnt['dead AND'] = int(dead.sum())
    # census of conditional toffolis
    cnt['toffoli_like_static'] = int(len(tof))
    cnt['toffoli_like_conditioned_by_if'] = int((t[tof] & HAS_COND != 0).sum())
    cnt['toffoli_like_inside_push_blocks'] = int((depth_tof > 0).sum())
    res = {'path': path, 'num_ops': int(n), 'num_qubits': d['num_qubits'], 'counts': dict(cnt),
           'hits': hits, 'seconds': round(time.time() - t0, 1)}
    json.dump(res, open(out_json, 'w'), indent=1)
    print(json.dumps({k: res[k] for k in res if k != 'hits'}, indent=1))
    return res


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])


def prove_hits(path, hits_json, out_json, limit=50):
    """Exact free-entry window proof for cancel-pair hits: the window is the two gates plus every
    op between them that touches one of their qubits, writes their condition bit, or is a
    PUSH/POP (by construction of the hit list these are only bit writers, if any)."""
    import json as _json
    from kmbsoa import read_kmb, operand_index, op_at
    from kmscan import window_equivalent
    d = read_kmb(path)
    ix = operand_index(d['type'])
    res = _json.load(open(hits_json))
    out = []
    for h in [h for h in res['hits'] if h['pattern'] == 'cancel pair'][:limit]:
        i, j = h['i'], h['j']
        a = op_at(d, ix, i)
        b = op_at(d, ix, j)
        qs = set(a.qs)
        cb = a.cond
        mid = []
        types = d['type'][i + 1:j]
        for k in range(i + 1, j):
            ty = int(d['type'][k])
            if ty in (0x81, 0x01):
                mid.append(op_at(d, ix, k))
                continue
            o = None
            if ix['is3'][k] or ix['is2'][k] or ix['is1'][k] or ix['hasb'][k]:
                o = op_at(d, ix, k)
            if o is None:
                continue
            if qs & set(o.qs) or (cb is not None and cb in o.bs):
                mid.append(o)
        orig = [a] + mid + [b]
        ok, info = window_equivalent(orig, mid)
        out.append({'i': i, 'j': j, 'gate': a.line, 'between_relevant_ops': len(mid), 'proved': ok,
                    'info': info})
    _json.dump(out, open(out_json, 'w'), indent=1)
    print('cancel pairs proved:', sum(o['proved'] for o in out), 'of', len(out))
    return out
