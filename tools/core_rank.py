"""Sum of per-plane low x high core ranks of an ANGLE_k delta table (lowbits 4)."""
import sys
import numpy as np

def mobius16(m):
    m = m.copy()
    for b in range(4):
        s = 1 << b
        for x in range(16):
            if x & s:
                m[:, x] ^= m[:, x ^ s]
    return m

def gf2_rank(rows):
    basis = []
    for r in rows:
        for b in basis:
            r = min(r, r ^ b)
        if r:
            basis.append(r)
    return len(basis)

def core_ranks(words, J=5, brot=8):
    n, ncol = words.shape
    K = -(-ncol // J)
    padcols = K * J - ncol
    w = np.concatenate([words, np.zeros((n, padcols), dtype=words.dtype)], axis=1)
    H = -(-n // 16)
    out = []
    prev = np.zeros((n, J), dtype=np.int64)
    for k in range(K):
        cur = w[:, k * J:(k + 1) * J].astype(np.int64)
        delta = cur ^ prev
        prev = cur
        ranks = []
        for j in range(J):
            for bit in range(brot):
                p = ((delta[:, j] >> bit) & 1).astype(np.uint8)
                P = np.zeros(H * 16, dtype=np.uint8); P[:n] = p
                C = mobius16(P.reshape(H, 16))[:, 1:]
                ints = (C.astype(np.int64) << np.arange(15)).sum(1)
                ranks.append(gf2_rank(int(v) for v in ints if v))
        out.append(ranks)
    return np.array(out)
