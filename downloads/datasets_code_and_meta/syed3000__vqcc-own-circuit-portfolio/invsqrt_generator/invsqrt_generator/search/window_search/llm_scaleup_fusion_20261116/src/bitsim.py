# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon,
# Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Own bit-parallel kickmix simulator (numpy, packed uint64 words, one bit per shot).

Tracks qubits, classical bits, the condition stack and the GF(2) sign of the phase
(Z/CZ/CCZ/NEG/HMR kickback). Z_POW angles are not tracked (wire values only need the
classical part). HMR outcomes come from a seeded numpy generator, or a caller hook.
Used to enumerate *all* valid inputs x for reachable-state invariants.
"""
from __future__ import annotations

import numpy as np

from kmscan import META

ONES = np.uint64(0xFFFFFFFFFFFFFFFF)


class BitSim:
    def __init__(self, nshots, nq, nb, seed=0):
        self.n = nshots
        self.w = (nshots + 63) // 64
        self.q = np.zeros((nq, self.w), dtype=np.uint64)
        self.b = np.zeros((nb, self.w), dtype=np.uint64)
        self.sign = np.zeros(self.w, dtype=np.uint64)
        self.stack = []
        self.rng = np.random.default_rng(seed)
        self.valid = np.zeros(self.w, dtype=np.uint64)
        full, rem = divmod(nshots, 64)
        self.valid[:full] = ONES
        if rem:
            self.valid[full] = np.uint64((1 << rem) - 1)
        self.meas_hook = None
        self.toffoli_executed = 0  # summed over shots

    def write_int_register(self, qubits, values):
        """values: np.uint64 array of length nshots (little endian over `qubits`)."""
        for k, qq in enumerate(qubits):
            bits = ((values >> np.uint64(k)) & np.uint64(1)).astype(np.uint8)
            packed = np.packbits(np.pad(bits, (0, self.w * 64 - self.n)), bitorder='little')
            self.q[qq] = packed.view(np.uint64)

    def read_bits(self, row):
        u8 = row.view(np.uint8)
        return np.unpackbits(u8, bitorder='little')[: self.n].astype(bool)

    def cond(self, op):
        c = self.valid
        for s in self.stack:
            c = c & s
        if op.cond is not None:
            c = c & self.b[op.cond]
        return c

    def step(self, op):
        n = op.name
        if n in META:
            return
        if n == 'PUSH_CONDITION':
            self.stack.append(self.b[op.cond].copy())
            return
        if n == 'POP_CONDITION':
            if self.stack:
                self.stack.pop()
            return
        c = self.cond(op)
        q = self.q
        if n == 'X':
            q[op.qs[0]] ^= c
        elif n == 'CX':
            a, t = op.qs
            q[t] ^= c & q[a]
        elif n == 'CCX':
            a, b, t = op.qs
            q[t] ^= c & q[a] & q[b]
            self.toffoli_executed += int(np.unpackbits(c.view(np.uint8)).sum())
        elif n == 'SWAP':
            a, b = op.qs
            d = c & (q[a] ^ q[b])
            q[a] ^= d
            q[b] ^= d
        elif n == 'CSWAP':
            k, a, b = op.qs
            d = c & q[k] & (q[a] ^ q[b])
            q[a] ^= d
            q[b] ^= d
            self.toffoli_executed += int(np.unpackbits(c.view(np.uint8)).sum())
        elif n == 'Z':
            self.sign ^= c & q[op.qs[0]]
        elif n == 'CZ':
            a, b = op.qs
            self.sign ^= c & q[a] & q[b]
        elif n == 'CCZ':
            a, b, d = op.qs
            self.sign ^= c & q[a] & q[b] & q[d]
            self.toffoli_executed += int(np.unpackbits(c.view(np.uint8)).sum())
        elif n == 'NEG':
            self.sign ^= c
        elif n == 'Z_POW':
            pass
        elif n == 'HMR':
            (a,) = op.qs
            (bb,) = op.bs
            if self.meas_hook is not None:
                m = self.meas_hook(op)
            else:
                m = self.rng.integers(0, 1 << 63, size=self.w, dtype=np.uint64) ^ (
                    self.rng.integers(0, 2, size=self.w, dtype=np.uint64) << np.uint64(63))
            self.sign ^= c & m & q[a]
            self.b[bb] = (self.b[bb] & ~c) | (m & c)
            q[a] &= ~c
        elif n == 'R':
            q[op.qs[0]] &= ~c
        elif n == 'BIT_INVERT':
            self.b[op.bs[0]] ^= c
        elif n == 'BIT_STORE0':
            self.b[op.bs[0]] &= ~c
        elif n == 'BIT_STORE1':
            self.b[op.bs[0]] |= c
        else:
            raise ValueError('unknown op ' + n)
