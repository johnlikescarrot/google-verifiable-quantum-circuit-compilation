# Copyright 2026 prvsiyan (Kaggle). Licensed under the Apache License, Version 2.0.
# Written for the notebook prvsiyan/verifier-guided-quantum-circuit-optimization.
"""Native simulation of an invsqrt kickmix circuit (text .kmx) on every x in [1, max_x], one shot each, with random
HMR outcomes (seeded). Records, for each non-Clifford+T Z_POW, the value of its qubit when executed (b_k(x)), and the
rest of the phase. Adds CSWAP / CCZ / NEG / conditions to inv_sim.py.
usage: inv_sim2.py CIRCUIT.kmx OUT.npz [seed]"""
import sys, numpy as np, time
from fractions import Fraction
path, out = sys.argv[1], sys.argv[2]; seed = int(sys.argv[3]) if len(sys.argv) > 3 else 0
MAXX = 3 * (2 ** 10 - 2) ** 2
xs = np.arange(1, MAXX + 1, dtype=np.int64); n = xs.size
rng = np.random.default_rng(seed)
q = {}; bits = {}
def Q(name):
    a = q.get(name)
    if a is None: a = q[name] = np.zeros(n, dtype=np.uint8)
    return a
def Bt(name):
    a = bits.get(name)
    if a is None: a = bits[name] = np.zeros(n, dtype=np.uint8)
    return a
par = np.zeros(n, dtype=np.uint8)          # half turns mod 2
fixed = np.zeros(n, dtype=np.float64)      # Clifford/T Z_POW phase, in turns
rot_theta, rot_b, rot_line, rot_q, rot_exec = [], [], [], [], []
stack = []
ONE = np.ones(n, dtype=np.uint8)
tof = np.zeros(n, dtype=np.int64)
def cond(tok):
    c = None
    for s in stack: c = s if c is None else (c & s)
    if tok is not None:
        b = Bt(tok); c = b if c is None else (c & b)
    return c
xreg = []
t0 = time.time(); nhmr = 0
for ln, line in enumerate(open(path)):
    p = line.split()
    if not p: continue
    op = p[0]
    ifb = None
    if 'if' in p:
        i = p.index('if'); ifb = p[i + 1]; p = p[:i]
    if op == 'APPEND_TO_REGISTER':
        xreg.append(p[1]); continue
    if op == 'REGISTER':
        for i, name in enumerate(xreg): q[name] = ((xs >> i) & 1).astype(np.uint8)
        continue
    if op == 'PUSH_CONDITION': stack.append(Bt(ifb).copy()); continue
    if op == 'POP_CONDITION': stack.pop(); continue
    c = cond(ifb)
    if op == 'CX':
        a, t = Q(p[1]), Q(p[2]); t ^= (a if c is None else a & c)
    elif op == 'CZ':
        v = Q(p[1]) & Q(p[2]); par ^= (v if c is None else v & c)
    elif op == 'Z':
        v = Q(p[1]); par ^= (v if c is None else v & c)
    elif op == 'X':
        Q(p[1])[...] ^= (ONE if c is None else c)
    elif op == 'CCX':
        v = Q(p[1]) & Q(p[2]); Q(p[3])[...] ^= (v if c is None else v & c)
        tof += 1 if c is None else c
    elif op == 'CCZ':
        v = Q(p[1]) & Q(p[2]) & Q(p[3]); par ^= (v if c is None else v & c)
        tof += 1 if c is None else c
    elif op == 'SWAP':
        a, b = Q(p[1]), Q(p[2])
        d = (a ^ b) if c is None else ((a ^ b) & c)
        a ^= d; b ^= d
    elif op == 'CSWAP':
        k, a, b = Q(p[1]), Q(p[2]), Q(p[3])
        d = (a ^ b) & k
        if c is not None: d &= c
        a ^= d; b ^= d
        tof += 1 if c is None else c
    elif op == 'HMR':
        m = rng.integers(0, 2, n, dtype=np.uint8); a = Q(p[1]); nhmr += 1
        if c is None:
            par ^= a & m; a[...] = 0; bits[p[2]] = m
        else:
            par ^= a & m & c; a[...] = a & (1 - c); b = Bt(p[2]); b[...] = (b & (1 - c)) | (m & c)
    elif op == 'NEG':
        par ^= (ONE if c is None else c)
    elif op == 'BIT_STORE0':
        b = Bt(p[1]); b[...] = b & (1 - c) if c is not None else 0
    elif op == 'BIT_STORE1':
        b = Bt(p[1]); b[...] = (b | c) if c is not None else 1
    elif op == 'BIT_INVERT':
        b = Bt(p[1]); b ^= (ONE if c is None else c)
    elif op == 'Z_POW':
        t = Fraction(p[2]); v = Q(p[1]); v = v if c is None else v & c
        if t % Fraction(1, 4) == 0: fixed += float(t / 2) * v
        else:
            rot_theta.append(p[2]); rot_b.append(np.packbits(v)); rot_line.append(ln); rot_q.append(p[1])
            rot_exec.append(float(n if c is None else c.sum()) / n)
    else:
        raise SystemExit('unknown op ' + line)
print('simulated', round(time.time() - t0, 1), 's; hmr', nhmr, 'rotations', len(rot_theta), 'mean toffoli', tof.mean())
xr = sum(q[name].astype(np.int64) << i for i, name in enumerate(xreg))
assert np.array_equal(xr, xs), 'x not restored'
dirty = [k for k, v in q.items() if k not in xreg and v.any()]
assert not dirty, dirty
np.savez_compressed(out, theta=np.array(rot_theta), b=np.stack(rot_b), par=np.packbits(par), fixed=fixed,
                    line=np.array(rot_line), qub=np.array(rot_q), execf=np.array(rot_exec))
theta = np.array([float(Fraction(s)) for s in rot_theta])
B = np.unpackbits(np.stack(rot_b), axis=1)[:, :n].astype(np.float64)
phase = par * 0.5 + fixed + (theta / 2) @ B
target = 1.0 / np.sqrt(xs.astype(np.float64)); tol = 2.0 ** -24 * target
err = phase - target; err -= np.round(err)
ratio = np.abs(err) / tol; i = int(np.argmax(ratio))
margin = tol - np.abs(err); j = int(np.argmin(margin))
print('worst ratio', ratio[i], 'at x', xs[i], '| min margin (turns)', margin[j], 'at x', xs[j], 'units 2^-64:', margin[j] * 2 ** 64)
nrot = len(theta); eps = np.pi * margin[j] / nrot
print('rotation exec fractions', np.round(rot_exec, 3).tolist())
print('eps', eps, 'rotation T each', 0.56 * np.log2(1 / eps) + 5.3, 'rot toffoli-eq', nrot * (0.56 * np.log2(1 / eps) + 5.3) / 4)
