import sys, glob, json, numpy as np, time
sys.path.insert(0, '/workspaces/dfthc_work/lead2/dqi_fail/tools')
from cfmodel import *
from multiprocessing import Pool
def cross(pos, vals, kind='final'):
    cs, P = geometry(kind)
    roots = [EXP[p % ORD] for p in pos]; weights = []
    for r, v in zip(roots, vals): weights.append(mul(mul(v, r), pev(P, r)))
    D = [1]
    for r in roots: D = pmul(D, [r, 1])
    N = []
    for r, w in zip(roots, weights):
        Q, rem = pdiv(D, [r, 1]); N = padd(N, [mul(w, q) for q in Q])
    out = []
    gam = [c | 4096 for c in cs]
    for i, c in enumerate(cs):
        for j in range(i, len(cs)):
            if j > i and cs[j] == cs[j - 1] and j - 1 > i: pass
            nv = ev(N, gam[j]) if N else 0; dv = ev(D, gam[j]) if D else 0
            if nv == 0: out.append(('N0', i, j))
            if dv == 0: out.append(('D0', i, j))
        # zero node (x=0) values
        if N and pev(N, 0) == 0: out.append(('N0x0', i))
        if D and pev(D, 0) == 0: out.append(('D0x0', i))
        kap = mul(c, c) ^ c ^ K; de = ev(D, gam[i])
        if de == 0: out.append(('POLE', i)); break
        u = emul(ev(N, gam[i]), einv(de)); a, b = coords(u, c)
        H = padd(N, pmul([a, b], D))
        if not H: out.append(('TERM', i)); break
        Q, rem = pdiv(H, [kap, 1, 1]); N, D = D, Q
    return out
def work(args):
    f, c, vb, pb = args
    z = np.load(f); S = [int(v) for v in z['syndromes'][c]]
    pv = decode_word(S)
    return (f.split('__')[-1], c, vb, pb, len(pv[0]), cross(*pv))
if __name__ == '__main__':
    tasks = []
    for f in sorted(glob.glob('failing-inputs__before__*batch*.npz')):
        z = np.load(f)
        for c in range(z['syndromes'].shape[0]):
            tasks.append((f, c, bool(z['value_bad'][c]), bool(z['phase_bad'][c])))
    with Pool(14) as p: res = p.map(work, tasks, chunksize=4)
    from collections import Counter
    cnt = Counter()
    for f, c, vb, pb, w, out in res:
        kinds = tuple(sorted(set(e[0] for e in out if e[0] not in ('TERM', 'N0x0', 'D0x0'))))
        cnt[(vb or pb, kinds)] += 1
        if vb or pb or kinds: print(f, c, 'VAL' if vb else '', 'PH' if pb else '', 'w', w, [e for e in out if e[0] != 'TERM'][:12])
    x0 = Counter(e[0] for r in res for e in r[5] if e[0] in ('N0x0', 'D0x0'))
    print(cnt); print('x0 events', x0)
