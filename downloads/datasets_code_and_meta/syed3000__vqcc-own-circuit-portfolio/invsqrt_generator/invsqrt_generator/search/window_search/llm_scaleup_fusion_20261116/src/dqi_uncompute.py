# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon,
# Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Family (e) on a large circuit: Toffoli uncompute that can be measurement-based.
Pattern: CCX a b t at i with t freshly reset (its previous modifier is HMR/R), then the next
CCX with the same {a,b} and t at j, where none of a, b, t is modified in between (reads allowed)
and both gates are in the same condition context. Then t == a*b before j and t == 0 after it,
so `CCX a b t` at j can become `HMR t bN; CZ a b if bN` (0 Toffolis)."""
import json
import sys
import time

import numpy as np

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from kmbsoa import read_kmb, operand_index  # noqa: E402


def main(path, out_json):
    t0 = time.time()
    d = read_kmb(path)
    t = d['type']
    n = len(t)
    ix = operand_index(t)
    base = t & np.uint8(0x7F)
    # modification table: (op, qubit) where the op may change the qubit's value
    parts_i, parts_q = [], []
    o3 = np.flatnonzero(ix['is3'])
    o2 = np.flatnonzero(ix['is2'])
    o1 = np.flatnonzero(ix['is1'])
    b3, b2, b1 = base[o3], base[o2], base[o1]
    # CCX (0x31): target qqq2 ; CSWAP (0x32): qqq1, qqq2 ; CCZ: none
    m = b3 == 0x31
    parts_i.append(o3[m]); parts_q.append(d['qqq2'][m])
    m = b3 == 0x32
    parts_i += [o3[m], o3[m]]; parts_q += [d['qqq1'][m], d['qqq2'][m]]
    # CX (0x21): qq1 ; SWAP (0x22): both ; CZ: none
    m = b2 == 0x21
    parts_i.append(o2[m]); parts_q.append(d['qq1'][m])
    m = b2 == 0x22
    parts_i += [o2[m], o2[m]]; parts_q += [d['qq0'][m], d['qq1'][m]]
    # X (0x11), R (0x12), HMR (0x50): q0
    m = (b1 == 0x11) | (b1 == 0x12) | (b1 == 0x50)
    parts_i.append(o1[m]); parts_q.append(d['q0'][m])
    I = np.concatenate([p.astype(np.int64) for p in parts_i])
    Q = np.concatenate([p.astype(np.int64) for p in parts_q])
    key = Q * n + I
    key.sort()
    print(f'{len(key)} modification entries, {time.time()-t0:.1f}s', flush=True)

    def next_mod(q, i):
        p = np.searchsorted(key, q * n + i, side='right')
        out = np.full(len(q), n, dtype=np.int64)
        ok = p < len(key)
        kk = key[np.minimum(p, len(key) - 1)]
        same = ok & (kk // n == q)
        out[same] = kk[same] % n
        return out

    def prev_mod(q, i):
        p = np.searchsorted(key, q * n + i, side='left') - 1
        out = np.full(len(q), -1, dtype=np.int64)
        ok = p >= 0
        kk = key[np.maximum(p, 0)]
        same = ok & (kk // n == q)
        out[same] = kk[same] % n
        return out

    ccx = o3[b3 == 0x31]
    sel = b3 == 0x31
    A = d['qqq0'][sel].astype(np.int64)
    B = d['qqq1'][sel].astype(np.int64)
    T = d['qqq2'][sel].astype(np.int64)
    lo, hi = np.minimum(A, B), np.maximum(A, B)
    gk = (lo * 1000 + hi) * 1000 + T
    order = np.lexsort((ccx, gk))
    g_s, c_s = gk[order], ccx[order]
    same = g_s[1:] == g_s[:-1]
    i1 = c_s[:-1][same]
    i2 = c_s[1:][same]
    idx1 = order[:-1][same]
    a, b, tt = A[idx1], B[idx1], T[idx1]
    nt = next_mod(tt, i1)
    na = next_mod(a, i1)
    nb_ = next_mod(b, i1)
    pt = prev_mod(tt, i1)
    pt_base = np.where(pt >= 0, base[np.maximum(pt, 0)], 0)
    fresh = (pt < 0) | (pt_base == 0x12) | (pt_base == 0x50)
    # context: no PUSH/POP between i1 and i2, same `if` bit (none expected)
    is_pp = (t == 0x81) | (t == 0x01)
    ppc = np.cumsum(is_pp, dtype=np.int32)
    samectx = ppc[i1] == ppc[i2]
    hit = (nt == i2) & (na > i2) & (nb_ > i2) & fresh & samectx
    # also report the non-fresh variant count
    res = {'ccx': int(len(ccx)), 'same_key_pairs': int(len(i1)),
           'pairs_t_only_modified_at_second': int((nt == i2).sum()),
           'and_controls_unmodified': int(((nt == i2) & (na > i2) & (nb_ > i2)).sum()),
           'and_target_fresh': int(((nt == i2) & (na > i2) & (nb_ > i2) & fresh).sum()),
           'hits_same_context': int(hit.sum()),
           'examples': [[int(x), int(y)] for x, y in zip(i1[hit][:20], i2[hit][:20])],
           'seconds': round(time.time() - t0, 1)}
    print(json.dumps(res, indent=1))
    json.dump(res, open(out_json, 'w'), indent=1)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])


def zero_control(path):
    """CCX/CCZ/CSWAP whose control's previous modifier is an HMR or R (so the control is 0
    unless that reset was skipped by a condition): candidate inert gates."""
    d = read_kmb(path)
    t = d['type']
    n = len(t)
    ix = operand_index(t)
    base = t & np.uint8(0x7F)
    o3 = np.flatnonzero(ix['is3'])
    o2 = np.flatnonzero(ix['is2'])
    o1 = np.flatnonzero(ix['is1'])
    b3, b2, b1 = base[o3], base[o2], base[o1]
    parts = []
    m = b3 == 0x31; parts.append((o3[m], d['qqq2'][m]))
    m = b3 == 0x32; parts += [(o3[m], d['qqq1'][m]), (o3[m], d['qqq2'][m])]
    m = b2 == 0x21; parts.append((o2[m], d['qq1'][m]))
    m = b2 == 0x22; parts += [(o2[m], d['qq0'][m]), (o2[m], d['qq1'][m])]
    m = (b1 == 0x11) | (b1 == 0x12) | (b1 == 0x50); parts.append((o1[m], d['q0'][m]))
    key = np.concatenate([q.astype(np.int64) * n + i for i, q in parts])
    key.sort()
    out = {}
    for name, ctrl_arrays in (('CCX', ('qqq0', 'qqq1')), ('CSWAP', ('qqq0',)), ('CCZ', ('qqq0', 'qqq1', 'qqq2'))):
        code = {'CCX': 0x31, 'CSWAP': 0x32, 'CCZ': 0x30}[name]
        sel = b3 == code
        ops_i = o3[sel]
        cnt = 0
        for arr in ctrl_arrays:
            q = d[arr][sel].astype(np.int64)
            p = np.searchsorted(key, q * n + ops_i, side='left') - 1
            kk = key[np.maximum(p, 0)]
            ok = (p >= 0) & (kk // n == q)
            pm = np.where(ok, kk % n, -1)
            pb = np.where(pm >= 0, base[np.maximum(pm, 0)], 0)
            cnt += int((((pm < 0)) | (pb == 0x12) | (pb == 0x50)).sum())
        out[name] = cnt
    print('controls whose previous modifier is HMR/R (or none):', out)
    return out
