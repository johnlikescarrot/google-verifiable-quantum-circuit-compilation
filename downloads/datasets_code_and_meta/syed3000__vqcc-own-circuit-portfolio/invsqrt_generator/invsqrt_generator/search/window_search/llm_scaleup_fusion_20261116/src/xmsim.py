# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon,
# Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Exact simulation over *all* inputs x and *all* measurement outcomes at once.

Every qubit/bit value is a polynomial in the measurement variables m_k (one per executed
HMR) whose coefficients are packed bit arrays over all inputs x:
        value(x, m) = XOR over monomials mu of  c_mu(x) * prod_{k in mu} m_k .
This is the unique ANF in m for every fixed x, so a value is independent of every
measurement outcome iff only the empty monomial has a nonzero coefficient, and an identity
holds on every reachable state iff all coefficients of the difference are zero.
Phases are not tracked (wire values only).
"""
from __future__ import annotations

import numpy as np

from kmscan import META


class XM:
    __slots__ = ('t',)

    def __init__(self, t=None):
        self.t = t if t is not None else {}

    def copy(self):
        return XM(dict(self.t))


class XMSim:
    def __init__(self, nshots, nq, nb, max_terms=64):
        self.n = nshots
        self.w = (nshots + 63) // 64
        self.valid = np.zeros(self.w, dtype=np.uint64)
        full, rem = divmod(nshots, 64)
        self.valid[:full] = np.uint64(0xFFFFFFFFFFFFFFFF)
        if rem:
            self.valid[full] = np.uint64((1 << rem) - 1)
        self.zero = np.zeros(self.w, dtype=np.uint64)
        self.q = [dict() for _ in range(nq)]
        self.b = [dict() for _ in range(nb)]
        self.stack = []
        self.nm = 0
        self.max_terms = max_terms
        self.max_seen = 0
        self.track_phase = False
        self.mid = None          # optional shared {id(op): measurement index}
        self.mid_counter = None  # shared [next index]
        self.sign = {}
        self.zpow = []  # (exponent, poly) in program order

    def _mvar(self, op):
        self.nm += 1
        if self.mid is None:
            return self.nm - 1
        k = id(op)
        v = self.mid.get(k)
        if v is None:
            v = self.mid[k] = self.mid_counter[0]
            self.mid_counter[0] += 1
        return v

    # polynomial helpers -------------------------------------------------------------
    def norm(self, p):
        out = {}
        for k, v in p.items():
            v = v & self.valid
            if v.any():
                out[k] = v
        if len(out) > self.max_seen:
            self.max_seen = len(out)
        if len(out) > self.max_terms:
            raise OverflowError('too many measurement monomials')
        return out

    @staticmethod
    def xor(p, r):
        out = dict(p)
        for k, v in r.items():
            if k in out:
                out[k] = out[k] ^ v
            else:
                out[k] = v
        return out

    def mul(self, p, r):
        if not p or not r:
            return {}
        out = {}
        for k1, v1 in p.items():
            for k2, v2 in r.items():
                k = k1 | k2
                v = v1 & v2
                if k in out:
                    out[k] = out[k] ^ v
                else:
                    out[k] = v
        return self.norm(out)

    def const(self, arr):
        return {0: arr} if arr.any() else {}

    def one(self):
        return {0: self.valid.copy()}

    def write_int_register(self, qubits, values):
        for k, qq in enumerate(qubits):
            bits = ((values >> np.uint64(k)) & np.uint64(1)).astype(np.uint8)
            packed = np.packbits(np.pad(bits, (0, self.w * 64 - self.n)), bitorder='little')
            self.q[qq] = self.norm({0: packed.view(np.uint64).copy()})

    def cond(self, op):
        c = self.one()
        for s in self.stack:
            c = self.mul(c, s)
            if not c:
                return c
        if op.cond is not None:
            c = self.mul(c, self.b[op.cond])
        return c

    def step(self, op):
        n = op.name
        if n in META:
            return
        if n == 'PUSH_CONDITION':
            self.stack.append(dict(self.b[op.cond]))
            return
        if n == 'POP_CONDITION':
            if self.stack:
                self.stack.pop()
            return
        if n in ('Z', 'CZ', 'CCZ', 'NEG', 'Z_POW'):
            if not self.track_phase:
                return  # phase only
            c = self.cond(op)
            if not c:
                return
            q = self.q
            if n == 'Z':
                self.sign = self.norm(self.xor(self.sign, self.mul(c, q[op.qs[0]])))
            elif n == 'CZ':
                a, b = op.qs
                self.sign = self.norm(self.xor(self.sign, self.mul(c, self.mul(q[a], q[b]))))
            elif n == 'CCZ':
                a, b, d = op.qs
                self.sign = self.norm(self.xor(self.sign, self.mul(c, self.mul(q[a], self.mul(q[b], q[d])))))
            elif n == 'NEG':
                self.sign = self.norm(self.xor(self.sign, c))
            else:
                self.zpow.append((op.exp, self.mul(c, q[op.qs[0]])))
            return
        c = self.cond(op)
        if not c:
            if n == 'HMR':
                self._mvar(op)  # keep one measurement variable per HMR instruction
            return
        q = self.q
        if n == 'X':
            (t,) = op.qs
            q[t] = self.norm(self.xor(q[t], c))
        elif n == 'CX':
            a, t = op.qs
            q[t] = self.norm(self.xor(q[t], self.mul(c, q[a])))
        elif n == 'CCX':
            a, b, t = op.qs
            q[t] = self.norm(self.xor(q[t], self.mul(c, self.mul(q[a], q[b]))))
        elif n == 'SWAP':
            a, b = op.qs
            d = self.mul(c, self.xor(q[a], q[b]))
            q[a] = self.norm(self.xor(q[a], d))
            q[b] = self.norm(self.xor(q[b], d))
        elif n == 'CSWAP':
            k, a, b = op.qs
            d = self.mul(self.mul(c, q[k]), self.xor(q[a], q[b]))
            q[a] = self.norm(self.xor(q[a], d))
            q[b] = self.norm(self.xor(q[b], d))
        elif n == 'HMR':
            (a,) = op.qs
            (bb,) = op.bs
            mk_ = 1 << self._mvar(op)
            m = {mk_: self.valid.copy()}
            notc = self.xor(self.one(), c)
            if self.track_phase:
                self.sign = self.norm(self.xor(self.sign, self.mul(c, self.mul(m, q[a]))))
            q[a] = self.mul(notc, q[a])
            self.b[bb] = self.norm(self.xor(self.mul(notc, self.b[bb]), self.mul(c, m)))
        elif n == 'R':
            (a,) = op.qs
            q[a] = self.mul(self.xor(self.one(), c), q[a])
        elif n == 'BIT_INVERT':
            (bb,) = op.bs
            self.b[bb] = self.norm(self.xor(self.b[bb], c))
        elif n == 'BIT_STORE0':
            (bb,) = op.bs
            self.b[bb] = self.mul(self.xor(self.one(), c), self.b[bb])
        elif n == 'BIT_STORE1':
            (bb,) = op.bs
            notc = self.xor(self.one(), c)
            self.b[bb] = self.norm(self.xor(self.mul(notc, self.b[bb]), c))
        else:
            raise ValueError('unknown op ' + n)

    def is_m_independent(self, p):
        return all(k == 0 for k in p)

    def is_zero(self, p):
        return not self.norm(p)


def polys_equal(p, r, valid):
    keys = set(p) | set(r)
    for k in keys:
        a = p.get(k)
        b = r.get(k)
        if a is None:
            if (b & valid).any():
                return False
        elif b is None:
            if (a & valid).any():
                return False
        elif ((a ^ b) & valid).any():
            return False
    return True


def exact_equivalent(ops_a, ops_b, nq, nb, width, max_x, max_terms=4096, allow_hmr_changes=False):
    """Exact whole-circuit comparison over all x in [1, max_x] and all measurement outcomes:
    final qubits, final bits, sign polynomial and the ordered Z_POW (angle, control) list.
    Measurement variables are keyed by HMR instruction (shared Op objects), so a patch may
    delete or add HMRs when allow_hmr_changes is set: then only the observable outcome is
    required to match (final qubits, sign polynomial, Z_POW list as functions of x and of all
    measurement outcomes); classical bits are reported but not required."""
    xs = np.arange(1, max_x + 1, dtype=np.uint64)
    sims = []
    mid, ctr = {}, [0]
    for ops in (ops_a, ops_b):
        s = XMSim(len(xs), nq, nb, max_terms=max_terms)
        s.track_phase = True
        s.mid, s.mid_counter = mid, ctr  # measurement variables keyed by HMR instruction
        s.write_int_register(list(range(width)), xs)
        for op in ops:
            s.step(op)
        sims.append(s)
    a, b = sims
    v = a.valid
    rep = {'inputs': int(len(xs)), 'measurement_vars': [a.nm, b.nm]}
    rep['same_measurement_count'] = a.nm == b.nm
    rep['qubits_equal'] = all(polys_equal(a.q[i], b.q[i], v) for i in range(nq))
    rep['bits_equal'] = all(polys_equal(a.b[i], b.b[i], v) for i in range(nb))
    rep['sign_equal'] = polys_equal(a.sign, b.sign, v)
    rep['sign_zero_a'] = not a.norm(a.sign)
    zp_ok = len(a.zpow) == len(b.zpow) and all(
        ea == eb and polys_equal(pa, pb, v) for (ea, pa), (eb, pb) in zip(a.zpow, b.zpow))
    rep['zpow_equal'] = zp_ok
    rep['scratch_zero_b'] = all(not b.norm(b.q[i]) for i in range(width, nq))
    need = ('qubits_equal', 'sign_equal', 'zpow_equal') if allow_hmr_changes else (
        'same_measurement_count', 'qubits_equal', 'bits_equal', 'sign_equal', 'zpow_equal')
    ok = all(rep[k] for k in need)
    rep['criteria'] = list(need)
    return ok, rep
