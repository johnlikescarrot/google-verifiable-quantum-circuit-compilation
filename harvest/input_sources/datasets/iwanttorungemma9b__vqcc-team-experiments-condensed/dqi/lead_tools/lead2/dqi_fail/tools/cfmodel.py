"""Lead re-implementation of the public confluent-CF decoder model (exp/confluent_extract/model.py, polynomial_oracle) with
explicit degeneracy events, for classifying DQI failing words. Field: verifier GF(2^12) (kickmix), GF(2^24)=GF(2^12)[b]/(b^2+b+K)."""
import sys, numpy as np
sys.path.insert(0, '/workspaces/dfthc_work/lead2/dqi_fail/tools')
from gf import mul, inv, LOG, EXP, ORD, trim, deg, bm
K = 2048

def div(a, b): return mul(a, inv(b))
def emul(x, y):
    a, b = x & 4095, x >> 12; c, d = y & 4095, y >> 12; bd = mul(b, d)
    return (mul(a, c) ^ mul(K, bd)) | ((mul(a, d) ^ mul(b, c) ^ bd) << 12)
def einv(x):
    if x == 0: return 0
    a, b = x & 4095, x >> 12; t = inv(mul(a, a) ^ mul(a, b) ^ mul(K, mul(b, b)))
    return mul(a ^ b, t) | (mul(b, t) << 12)
def ev(p, x):
    v = 0
    for a in reversed(p): v = emul(v, x) ^ a
    return v
def coords(u, c):
    b = u >> 12; return (u & 4095) ^ mul(b, c), b
def padd(a, b):
    return trim([(a[i] if i < len(a) else 0) ^ (b[i] if i < len(b) else 0) for i in range(max(len(a), len(b)))])
def pmul(a, b):
    if not a or not b: return []
    out = [0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        if x:
            for k, y in enumerate(b): out[i + k] ^= mul(x, y)
    return trim(out)
def pdiv(a, b):
    a = a[:]; q = [0] * max(1, len(a) - len(b) + 1); ib = inv(b[-1])
    while len(a) >= len(b) and a:
        c = mul(a[-1], ib); s = len(a) - len(b); q[s] = c
        for i, bv in enumerate(b): a[s + i] ^= mul(c, bv)
        trim(a)
    return trim(q), a
def pev(p, x):  # GF(2^12) eval
    v = 0
    for a in reversed(p): v = mul(v, x) ^ a
    return v

def geometry(kind):
    if kind == 'model':   # singleton-first: c=0 once, c=2..34 twice (h=35)
        cs = [0] + [c for j in range(1, 18) for c in (2 * j, 2 * j)]
        P = [1]
        for c in cs: P = pmul(P, [mul(c, c) ^ c ^ K, 1, 1])
        return cs, P
    if kind == 'final':   # 17 double groups c=0..32 step 2, plus zero node x^2
        cs = [c for i in range(17) for c in (2 * i, 2 * i)]
        P = [0, 0, 1]
        for c in cs: P = pmul(P, [mul(c, c) ^ c ^ K, 1, 1])
        return cs, P
    raise ValueError(kind)

def decode_word(S):
    """Return positions, values of the error word from verifier syndromes S_1..S_70 (BM + Chien + Forney)."""
    L, C, _ = bm(S)
    # roots of C(x) = prod(1 - X_i x): x = X_i^{-1}; X_i = alpha^p
    lc = np.array([LOG[c] if c else -1 for c in C])
    pos = []
    expt = np.array(EXP + EXP, dtype=np.int64)
    for p in range(ORD):
        # evaluate C at alpha^{-p}
        v = 0
        for i, c in enumerate(C):
            if c: v ^= EXP[(LOG[c] - p * i) % ORD]
        if v == 0: pos.append(p)
    if len(pos) != L: return None
    # solve values by linear system on first L syndromes: S_j = sum v_i alpha^{p_i j}
    n = L; A = [[EXP[(p * (j + 1)) % ORD] for p in pos] for j in range(n)]; bvec = list(S[:n])
    for col in range(n):
        piv = next(r for r in range(col, n) if A[r][col]); A[col], A[piv] = A[piv], A[col]; bvec[col], bvec[piv] = bvec[piv], bvec[col]
        ic = inv(A[col][col]); A[col] = [mul(x, ic) for x in A[col]]; bvec[col] = mul(bvec[col], ic)
        for r in range(n):
            if r != col and A[r][col]:
                f = A[r][col]; A[r] = [x ^ mul(f, y) for x, y in zip(A[r], A[col])]; bvec[r] ^= mul(f, bvec[col])
    return pos, bvec

def cf_events(pos, vals, kind='model'):
    cs, P = geometry(kind)
    roots = [EXP[p % ORD] for p in pos]
    weights = []
    for r, v in zip(roots, vals):
        start = mul(v, r); pb = pev(P, r); weights.append(mul(start, pb))
    D = [1]
    for r in roots: D = pmul(D, [r, 1])
    N = []
    for r, w in zip(roots, weights):
        Q, rem = pdiv(D, [r, 1]); N = padd(N, [mul(w, q) for q in Q])
    ev_ = dict(pole=[], zero_digit=[], b_zero=[], a_zero=[], degdrop=[], term=None, degs=[])
    for i, c in enumerate(cs):
        kap = mul(c, c) ^ c ^ K; gamma = c | 4096
        de = ev(D, gamma)
        if de == 0: ev_['pole'].append(i); break
        u = emul(ev(N, gamma), einv(de)); a, b = coords(u, c)
        if u == 0: ev_['zero_digit'].append(i)
        elif b == 0: ev_['b_zero'].append(i)
        elif a == 0: ev_['a_zero'].append(i)
        H = padd(N, pmul([a, b], D)); Q, rem = pdiv(H, [kap, 1, 1]) if H else ([], [])
        assert not rem
        ev_['degs'].append((deg(N) if N else -1, deg(D) if D else -1))
        if not H: ev_['term'] = i; break
        N, D = D, Q
    return ev_
