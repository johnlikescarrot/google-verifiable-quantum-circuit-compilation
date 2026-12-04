# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon,
# Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Families f (measure-first) and g (retain) on a very large circuit, vectorized, syntactic.

Tables over (op, qubit): READ touches (every touch except pure XOR-targeting by X / CX target /
CCX target) and MODIFY touches (X, CX target, CCX target, SWAP, CSWAP targets, HMR, R).
f: CCX at i, target t: the next READ of t after i is an unconditioned `HMR t m` at h; a and b
   have no MODIFY in (i, h). Context class: same (no PUSH/POP between i and h) or other.
g: CCX pairs with the same control wires {a, b} where a and b have no MODIFY between them (so
   the two products are equal), first target fresh (previous MODIFY is HMR/R) and reset by an
   HMR at h with no MODIFY of t1 between i and h; the second target fresh. Holder: t1 untouched
   over (h, j), or another wire that is fresh-reset and untouched over [h, j].
"""
from __future__ import annotations

import json
import sys
import time

import numpy as np

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from kmbsoa import read_kmb, operand_index  # noqa: E402


def table(entries, n):
    I = np.concatenate([e[0].astype(np.int64) for e in entries])
    Q = np.concatenate([e[1].astype(np.int64) for e in entries])
    key = Q * n + I
    key.sort()
    return key


def nxt(key, n, q, i):
    p = np.searchsorted(key, q * n + i, side='right')
    kk = key[np.minimum(p, len(key) - 1)]
    ok = (p < len(key)) & (kk // n == q)
    return np.where(ok, kk % n, n)


def prv(key, n, q, i):
    p = np.searchsorted(key, q * n + i, side='left') - 1
    kk = key[np.maximum(p, 0)]
    ok = (p >= 0) & (kk // n == q)
    return np.where(ok, kk % n, -1)


def main(path, out_json):
    t0 = time.time()
    d = read_kmb(path)
    t = d['type']
    n = len(t)
    ix = operand_index(t)
    base = t & np.uint8(0x7F)
    o3 = np.flatnonzero(ix['is3'])
    o2 = np.flatnonzero(ix['is2'])
    o1 = np.flatnonzero(ix['is1'])
    b3, b2, b1 = base[o3], base[o2], base[o1]
    q3 = [d['qqq0'], d['qqq1'], d['qqq2']]
    q2 = [d['qq0'], d['qq1']]
    # READ table
    reads = []
    is_ccx, is_cswap, is_ccz = b3 == 0x31, b3 == 0x32, b3 == 0x30
    reads += [(o3, q3[0]), (o3, q3[1])]
    reads += [(o3[~is_ccx], q3[2][~is_ccx])]
    is_cx = b2 == 0x21
    reads += [(o2, q2[0]), (o2[~is_cx], q2[1][~is_cx])]
    not_x = b1 != 0x11
    reads += [(o1[not_x], d['q0'][not_x])]
    RK = table(reads, n)
    # MODIFY table
    mods = [(o3[is_ccx], q3[2][is_ccx]), (o3[is_cswap], q3[1][is_cswap]), (o3[is_cswap], q3[2][is_cswap])]
    is_swap = b2 == 0x22
    mods += [(o2[is_cx], q2[1][is_cx]), (o2[is_swap], q2[0][is_swap]), (o2[is_swap], q2[1][is_swap])]
    m1 = (b1 == 0x11) | (b1 == 0x12) | (b1 == 0x50)
    mods += [(o1[m1], d['q0'][m1])]
    MK = table(mods, n)
    # ALL touches
    touches = [(o3, q3[0]), (o3, q3[1]), (o3, q3[2]), (o2, q2[0]), (o2, q2[1]), (o1, d['q0'])]
    TK = table(touches, n)
    print(f'tables built {time.time()-t0:.1f}s', flush=True)
    is_pp = (t == 0x81) | (t == 0x01)
    ppc = np.cumsum(is_pp, dtype=np.int32)
    del is_pp
    # q0 lookup for 1-qubit ops by op index
    q0_of = lambda ops_idx: d['q0'][ix['i1'][ops_idx]].astype(np.int64)

    ccx = o3[is_ccx]
    A = q3[0][is_ccx].astype(np.int64)
    B = q3[1][is_ccx].astype(np.int64)
    T = q3[2][is_ccx].astype(np.int64)
    hasif = (t[ccx] & np.uint8(0x80)) != 0
    # ---- family f
    h = nxt(RK, n, T, ccx)
    hv = h < n
    hh = np.minimum(h, n - 1)
    is_hmr = hv & (t[hh] == 0x50)
    is_hmr &= np.where(is_hmr, q0_of(np.where(is_hmr, hh, o1[0])) == T, False)
    na = nxt(MK, n, A, ccx)
    nb_ = nxt(MK, n, B, ccx)
    ctrl_ok = is_hmr & (na > h) & (nb_ > h)
    same_ctx = ppc[ccx] == ppc[hh]
    f_hit = ctrl_ok & same_ctx & ~hasif
    resf = {'ccx': int(len(ccx)), 'target_next_read_is_hmr': int(is_hmr.sum()),
            'controls_unmodified': int(ctrl_ok.sum()), 'same_context_no_if': int(f_hit.sum()),
            'other_context': int((ctrl_ok & ~(same_ctx & ~hasif)).sum())}
    f_list = [[int(x), int(y)] for x, y in zip(ccx[f_hit], h[f_hit])]
    print('family f:', json.dumps(resf), flush=True)
    # ---- family g
    lo, hi = np.minimum(A, B), np.maximum(A, B)
    gk = lo * 4096 + hi
    order = np.lexsort((ccx, gk))
    gs = gk[order]
    same = gs[1:] == gs[:-1]
    k1 = order[:-1][same]
    k2 = order[1:][same]
    i1, i2 = ccx[k1], ccx[k2]
    a1, b1_ = A[k1], B[k1]
    eq = (nxt(MK, n, a1, i1) > i2) & (nxt(MK, n, b1_, i1) > i2)
    t1, t2 = T[k1], T[k2]
    pm1 = prv(MK, n, t1, i1)
    pm2 = prv(MK, n, t2, i2)
    def fresh(pm):
        pb = np.where(pm >= 0, base[np.maximum(pm, 0)], 0)
        return (pm >= 0) & ((pb == 0x50) | (pb == 0x12))
    f1, f2 = fresh(pm1), fresh(pm2)
    hm = nxt(MK, n, t1, i1)
    hm_c = np.minimum(hm, n - 1)
    reset_by_hmr = (hm < i2) & (t[hm_c] == 0x50)
    g_base = eq & f1 & f2 & reset_by_hmr
    # holder t1 itself: no touch of t1 in (h, j)
    nt1 = nxt(TK, n, t1, hm_c)
    holder_self = g_base & (nt1 >= i2)
    resg = {'same_control_pairs': int(len(i1)), 'controls_unmodified_between': int(eq.sum()),
            'both_targets_fresh_and_first_reset_by_HMR_before_second': int(g_base.sum()),
            'first_target_untouched_until_recompute': int(holder_self.sum())}
    print('family g:', json.dumps(resg), flush=True)
    g_list = [[int(x), int(y), int(z)] for x, y, z in zip(i1[g_base], hm[g_base], i2[g_base])]
    res = {'path': path, 'num_ops': int(n), 'f': resf, 'f_hits': f_list[:2000], 'g': resg,
           'g_pairs': g_list[:2000], 'g_self_holder': [[int(x), int(y)] for x, y in zip(i1[holder_self], i2[holder_self])][:2000],
           'seconds': round(time.time() - t0, 1)}
    json.dump(res, open(out_json, 'w'), indent=1)
    return res


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])


def measure_first_sites(path):
    """Family f, measure-first form: CCX a b t (no `if`) whose target is not touched at all
    until an unconditioned `HMR t m` in the same condition block. The controls may change in
    between (the CZ is applied at the CCX's own position, using a fresh bit)."""
    d = read_kmb(path)
    t = d['type']
    n = len(t)
    ix = operand_index(t)
    base = t & np.uint8(0x7F)
    o3 = np.flatnonzero(ix['is3'])
    o2 = np.flatnonzero(ix['is2'])
    o1 = np.flatnonzero(ix['is1'])
    TK = table([(o3, d['qqq0']), (o3, d['qqq1']), (o3, d['qqq2']), (o2, d['qq0']), (o2, d['qq1']),
                (o1, d['q0'])], n)
    b3 = base[o3]
    sel = b3 == 0x31
    ccx = o3[sel]
    A, B, T = (d[k][sel].astype(np.int64) for k in ('qqq0', 'qqq1', 'qqq2'))
    noif = t[ccx] == 0x31
    h = nxt(TK, n, T, ccx)
    hh = np.minimum(h, n - 1)
    ok = noif & (h < n) & (t[hh] == 0x50)
    q0h = np.full(len(ccx), -1, dtype=np.int64)
    q0h[ok] = d['q0'][ix['i1'][hh[ok]]]
    ok &= q0h == T
    is_pp = (t == 0x81) | (t == 0x01)
    ppc = np.cumsum(is_pp, dtype=np.int32)
    ok &= ppc[ccx] == ppc[hh]
    pushc = np.cumsum(t == 0x81, dtype=np.int32)
    popc = np.cumsum(t == 0x01, dtype=np.int32)
    sites = []
    for k in np.flatnonzero(ok):
        i, j = int(ccx[k]), int(h[k])
        m = int(d['b0'][ix['ib'][j]])
        sites.append({'ccx_op': i, 'hmr_op': j, 'a': int(A[k]), 'b': int(B[k]), 't': int(T[k]),
                      'm': m, 'depth': int(pushc[i] - popc[i]), 'gap_ops': j - i})
    return d, sites
