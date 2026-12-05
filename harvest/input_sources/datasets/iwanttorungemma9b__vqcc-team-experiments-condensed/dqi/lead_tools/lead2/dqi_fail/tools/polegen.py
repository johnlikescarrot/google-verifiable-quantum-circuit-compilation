"""Rejection-sample valid DQI error words whose confluent CF ('final' geometry: 17 double nodes c=0..32, then the x^2 node)
hits a POLE D_i(gamma_i)=0 at node i (a 2^-24 event per node). Lead tool, numba. usage: polegen.py NWANT SEED OUT.json [wmin]"""
import sys, json, time, numpy as np, numba as nb
sys.path.insert(0, '/workspaces/dfthc_work/lead2/dqi_fail/tools')
from gf import LOG as _L, EXP as _E
from cfmodel import geometry, pev
LOG = np.array(_L, dtype=np.int64); EXP = np.array(_E + _E, dtype=np.int64); K = 2048
cs, P = geometry('final'); CS = np.array(cs, dtype=np.int64)
PR = np.array([pev(P, int(_E[p])) for p in range(4095)], dtype=np.int64)  # P(alpha^p)

@nb.njit(cache=True)
def mul(a, b):
    if a == 0 or b == 0: return 0
    return EXP[LOG[a] + LOG[b]]
@nb.njit(cache=True)
def inv(a): return EXP[(4095 - LOG[a]) % 4095]
@nb.njit(cache=True)
def emul(x, y):
    a = x & 4095; b = x >> 12; c = y & 4095; d = y >> 12; bd = mul(b, d)
    return (mul(a, c) ^ mul(K, bd)) | ((mul(a, d) ^ mul(b, c) ^ bd) << 12)
@nb.njit(cache=True)
def einv(x):
    if x == 0: return 0
    a = x & 4095; b = x >> 12; t = inv(mul(a, a) ^ mul(a, b) ^ mul(K, mul(b, b)))
    return mul(a ^ b, t) | (mul(b, t) << 12)
@nb.njit(cache=True)
def evp(p, n, g):  # p[0..n] GF12 coeffs, eval at GF24 g
    v = 0
    for k in range(n, -1, -1): v = emul(v, g) ^ p[k]
    return v

@nb.njit(cache=True)
def trial(pos, val, w, out_node):
    D = np.zeros(80, np.int64); N = np.zeros(80, np.int64); H = np.zeros(80, np.int64); Q = np.zeros(80, np.int64)
    D[0] = 1; dD = 0
    for i in range(w):
        r = EXP[pos[i]]
        for k in range(dD + 1, 0, -1): D[k] = D[k - 1] ^ mul(r, D[k])
        D[0] = mul(r, D[0]); dD += 1
    dN = -1
    q = np.zeros(80, np.int64)
    for i in range(w):
        r = EXP[pos[i]]; wm = mul(mul(val[i], r), PR[pos[i]])
        # q = D / (x + r)
        q[dD - 1] = D[dD]
        for k in range(dD - 1, 0, -1): q[k - 1] = D[k] ^ mul(r, q[k])
        for k in range(dD): N[k] ^= mul(wm, q[k])
    dN = dD - 1
    while dN >= 0 and N[dN] == 0: dN -= 1
    for i in range(CS.shape[0]):
        c = CS[i]; kap = mul(c, c) ^ c ^ K; g = c | 4096
        de = evp(D, dD, g)
        if de == 0:
            out_node[0] = i; return True
        nv = evp(N, dN, g) if dN >= 0 else 0
        u = emul(nv, einv(de)); b = u >> 12; a = (u & 4095) ^ mul(b, c)
        # H = N + (a + b x) D
        dH = max(dN, dD + 1)
        for k in range(dH + 1): H[k] = N[k] if k <= dN else 0
        for k in range(dD + 1):
            H[k] ^= mul(a, D[k]); H[k + 1] ^= mul(b, D[k])
        while dH >= 0 and H[dH] == 0: dH -= 1
        if dH < 0: return False
        # Q = H / (x^2 + x + kap)
        dQ = dH - 2
        for k in range(dH + 1): Q[k] = 0
        rem0 = H[dH]; 
        tmp = H.copy()
        for k in range(dQ, -1, -1):
            cq = tmp[k + 2]; Q[k] = cq
            tmp[k + 2] = 0; tmp[k + 1] ^= cq; tmp[k] ^= mul(cq, kap)
        for k in range(dN + 1): N[k] = 0
        for k in range(dD + 1): N[k] = D[k]
        dN = dD
        for k in range(dD + 1): D[k] = 0
        for k in range(dQ + 1): D[k] = Q[k]
        dD = dQ
        while dD > 0 and D[dD] == 0: dD -= 1
    return False

@nb.njit(cache=True)
def search(seed, nwant, wts_cdf, maxtry):
    np.random.seed(seed)
    res_pos = np.zeros((nwant, 40), np.int64); res_val = np.zeros((nwant, 40), np.int64)
    res_w = np.zeros(nwant, np.int64); res_node = np.zeros(nwant, np.int64); found = 0
    out_node = np.zeros(1, np.int64)
    pos = np.zeros(40, np.int64); val = np.zeros(40, np.int64); perm = np.arange(4095)
    tries = 0
    while found < nwant and tries < maxtry:
        tries += 1
        u = np.random.random(); w = 0
        while wts_cdf[w] < u: w += 1
        for i in range(w):
            j = i + np.random.randint(4095 - i); t = perm[i]; perm[i] = perm[j]; perm[j] = t
            pos[i] = perm[i]; val[i] = 1 + np.random.randint(4095)
        if trial(pos, val, w, out_node):
            res_pos[found, :w] = pos[:w]; res_val[found, :w] = val[:w]; res_w[found] = w; res_node[found] = out_node[0]; found += 1
    return res_pos, res_val, res_w, res_node, found, tries

if __name__ == '__main__':
    nwant, seed, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    wmin = int(sys.argv[4]) if len(sys.argv) > 4 else 18
    sys.path.insert(0, '/workspaces/dfthc_work/solc_bundle/verifiers_official')
    from dqi.verify_submission_dqi import optimal_dqi_weights
    wp = optimal_dqi_weights(4095, 35, 12, 2016) ** 2; wp[:wmin] = 0; wp /= wp.sum()
    t = time.time()
    rp, rv, rw, rn, found, tries = search(seed, nwant, np.cumsum(wp), 10 ** 12)
    words = [dict(positions=[int(x) for x in rp[i, :rw[i]]], values=[int(x) for x in rv[i, :rw[i]]], weight=int(rw[i]), pole_node=int(rn[i]))
             for i in range(found)]
    json.dump(dict(seed=seed, tries=int(tries), found=int(found), seconds=time.time() - t, words=words), open(out, 'w'))
    print('found', found, 'tries', tries, 'sec', round(time.time() - t, 1), 'nodes', sorted(int(x) for x in rn[:found]))
