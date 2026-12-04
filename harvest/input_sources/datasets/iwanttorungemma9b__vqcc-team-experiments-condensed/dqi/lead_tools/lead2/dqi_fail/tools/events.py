import sys, glob, numpy as np
sys.path.insert(0, '/workspaces/dfthc_work/lead2/dqi_fail/tools')
from gf import *

def pmul(a, b):
    out = [0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        if x:
            for k, y in enumerate(b): out[i + k] ^= mul(x, y)
    return trim(out)

def events(S):
    """Return a dict of algebraic 'zero' events for syndrome list S (S_1..S_70)."""
    ev = {}
    L, C, disc = bm(S)
    ev['L'] = L
    ev['lam_zero'] = [i for i in range(L + 1) if (C[i] if i < len(C) else 0) == 0]
    Sx = list(S)
    Om = pmul(Sx, C)[:L] if L else []
    ev['omega_zero'] = [i for i in range(L) if (Om[i] if i < len(Om) else 0) == 0]
    # Euclid on (x^70, S) : remainder sequence coefficient zeros (top two coefficients)
    r0 = [0] * 70 + [1]; r1 = trim(list(S)); step = 0; ez = []; qd = []
    while r1 and deg(r1) >= 35:
        q, r = pdivmod(r0, r1); qd.append(deg(q))
        for kk in range(min(3, len(q))):
            if q[kk] == 0 and kk <= deg(q): ez.append(('q', step, kk))
        r0, r1 = r1, r; step += 1
    ev['euclid_qdeg_gt1'] = [i for i, d in enumerate(qd) if d != 1]
    ev['euclid_q0_zero'] = [e for e in ez]
    # reversed syndrome polynomial
    Sr = list(reversed(S)); r0 = [0] * 70 + [1]; r1 = trim(Sr[:]); qd = []; ez2 = []; step = 0
    while r1 and deg(r1) >= 35:
        q, r = pdivmod(r0, r1); qd.append(deg(q))
        for kk in range(min(3, len(q))):
            if q[kk] == 0 and kk <= deg(q): ez2.append(('q', step, kk))
        r0, r1 = r1, r; step += 1
    ev['rev_qdeg_gt1'] = [i for i, d in enumerate(qd) if d != 1]
    ev['rev_q_zero'] = ez2
    ev['S_zero'] = [j + 1 for j, s in enumerate(S) if s == 0]
    return ev
