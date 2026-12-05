#!/usr/bin/env python
# Copyright 2026 James Barlow
# SPDX-License-Identifier: Apache-2.0
#
# AI-assisted: this file was written with Claude (Anthropic) under the
# direction of the repository owner, who is responsible for it.
"""Formal checks of the DF-THC-SOS ``ANGLE_k`` XOR contract (kickmix circuits).

Contract (``dfthcsos/scoreinfra/circuits.py``): circuit k maps |a>|z> to
|a>|z XOR f_k(a)> with workspace back in |0>, selection unchanged and no phase
flip, for every measurement outcome. The official verifier only simulates
z = batch_{k-1}(a) (forward) and z = batch_k(a) (reverse) with sampled outcomes.

Modes
  --structural DIR       taint analysis (one pass). PROVEN means z-independence:
                         for every z and every outcome vector the run is identical
                         to the z = 0 run except that each word qubit holds z XOR
                         (its z = 0 value). It does not by itself say anything about
                         outcome dependence (reported separately, informational).
  --sat DIR [--contract reachable|strict]
                         reachable (default; the organisers' contract, discussion 753092): z is the concrete
                         traversal value (forward batch k-1 -> batch k, reverse batch k -> batch k-1), only the
                         measurement outcomes are symbolic. strict: as follows.
                         per (circuit k, address a): symbolic z and one free variable
                         per executed HMR/R outcome; kickmix semantics encoded as
                         AND/XOR over GF(2) with the address constant-propagated;
                         miter = (words != z^f_k(a)) | selection changed | workspace
                         != 0 | phase flipped, solved with CryptoMiniSat (native XOR).
                         UNSAT for all (a, k) = proven for all z and all outcomes.
                         Because z is free, the forward query (z = batch_{k-1}) and the
                         reverse query (z = batch_k) are instances of the same query.
  --encoder-parity DIR   compare the symbolic encoder, evaluated on concrete z and
                         concrete outcomes, with kickmix on every qubit, classical bit
                         and the phase flip. Outcomes are matched EXACTLY by
                         reproducing kickmix's RNG (std::seed_seq -> mt19937_64 ->
                         ChaCha8 per 32-shot lane) and mapping the p-th HMR/R op to the
                         p-th draw of each shot (see ``KickmixRng``).
  --toys OUTDIR          write the two toy families (strict XOR, "assumes previous
                         batch") as .kmx files plus their parameters.

Needs kickmix and numpy (``--verifiers`` = directory containing the official
``dfthcsos`` package, used to obtain the batches f_k is defined by) and, for
``--sat``, ``pycryptosat``.
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import glob
import json
import re
import sys
import time
from pathlib import Path

import numpy as np

# --------------------------------------------------------------------------- programs
(X, CX, CCX, SWAP, CSWAP, CZ, CCZ, Z, NEG, HMR, R, ST0, ST1, INV, PUSH, POP, ZPOW) = range(17)
OPNAMES = {"X": X, "CX": CX, "CCX": CCX, "SWAP": SWAP, "CSWAP": CSWAP, "CZ": CZ, "CCZ": CCZ, "Z": Z,
           "NEG": NEG, "HMR": HMR, "R": R, "BIT_STORE0": ST0, "BIT_STORE1": ST1, "BIT_INVERT": INV,
           "PUSH_CONDITION": PUSH, "POP_CONDITION": POP, "Z_POW": ZPOW}
OPTEXT = {v: k for k, v in OPNAMES.items()}
NOPS = {"INFO_TAG", "DEBUG_PRINT_C", "DEBUG_PRINT_Q", "DEBUG_PRINT_EMPTY", "APPEND_TO_REGISTER", "REGISTER"}
NQARGS = {X: 1, CX: 2, CCX: 3, SWAP: 2, CSWAP: 3, CZ: 2, CCZ: 3, Z: 1, NEG: 0, HMR: 1, R: 1, ST0: 0, ST1: 0,
          INV: 0, PUSH: 0, POP: 0, ZPOW: 1}
BITTARGET = {HMR, ST0, ST1, INV}


def parse_circuit(circuit):
    """Compile a kickmix Circuit to a list of (op, x, y, z, cond_bit) tuples (cond_bit -1 if none)."""
    prog = []
    for line in str(circuit).splitlines():
        t = line.split()
        if not t:
            continue
        name = t[0]
        if name in NOPS:
            continue
        if name not in OPNAMES:
            raise ValueError(f"unsupported op in circuit text: {line!r}")
        op = OPNAMES[name]
        cb = -1
        if "if" in t:
            i = t.index("if")
            cb = int(t[i + 1][1:])
            t = t[:i]
        ids = [int(s[1:]) for s in t[1:] if s[0] in "qb"]
        ids += [0] * (3 - len(ids))
        if op == PUSH:
            pass
        prog.append((op, ids[0], ids[1], ids[2], cb))
    return prog


def fmt_op(o):
    op, x, y, z, cb = o
    parts = [OPTEXT[op]]
    nq = NQARGS[op]
    if op in BITTARGET and op != HMR:
        parts.append(f"b{x}")
    elif op == HMR:
        parts += [f"q{x}", f"b{y}"]
    else:
        parts += [f"q{v}" for v in (x, y, z)[:nq]]
    if cb >= 0:
        parts.append(f"if b{cb}")
    return " ".join(parts)


class Family:
    """The circuits of one directory, parsed once."""

    def __init__(self, directory):
        import kickmix as km
        self.dir = str(directory)
        d = Path(directory)
        ext = "kmb" if (d / "angle_k_0.kmb").is_file() else "kmx"
        self.circuits = []
        while (d / f"angle_k_{len(self.circuits)}.{ext}").is_file():
            self.circuits.append(km.Circuit.from_file(d / f"angle_k_{len(self.circuits)}.{ext}", format="auto"))
        if not self.circuits:
            raise FileNotFoundError(f"no angle_k_0.kmb/kmx in {d}")
        reg = self.circuits[0].register_data
        self.selection = [q.id for q in reg["selection"]]
        names = sorted((n for n in reg if re.fullmatch(r"word_(\d+)", n)), key=lambda n: int(n[5:]))
        self.words = [[q.id for q in reg[n]] for n in names]
        self.J, self.brot = len(self.words), len(self.words[0])
        self.public = set(self.selection) | {q for w in self.words for q in w}
        self.nq = [c.num_qubits for c in self.circuits]
        self.nb = [c.num_bits for c in self.circuits]
        self.K = len(self.circuits)
        self._progs = {}

    def prog(self, k):
        if k not in self._progs:
            self._progs[k] = parse_circuit(self.circuits[k])
        return self._progs[k]


# --------------------------------------------------------------------------- part 1: structural
def structural_circuit(prog, word_qubits, nq):
    """Taint pass over one circuit. Returns (None | (op_index, reason), info dict).

    Taint = depends on the initial word value z. Only word qubits are tainted; they must only be
    targets of X/CX/CCX (conditioned or not) whose controls and condition bits are untainted.
    Informational: outcome_taint = whether a measurement outcome can influence a word qubit.
    """
    T = set(word_qubits)
    out_q = set()     # qubits whose value may depend on a measurement outcome
    out_b = set()     # classical bits that may depend on a measurement outcome
    out_base = False  # the condition stack may depend on an outcome
    stack = []
    for i, (op, x, y, z, cb) in enumerate(prog):
        if op == ZPOW:
            return (i, "Z_POW rotation (not analysed; verifier rejects rotations)"), {}
        qs = (x, y, z)[:NQARGS[op]]
        if op in (PUSH,):
            out_base = out_base or (cb in out_b)
            stack.append(out_base)
            continue
        if op == POP:
            if stack:
                stack.pop()
            out_base = stack[-1] if stack else False
            continue
        cond_out = out_base or (cb >= 0 and cb in out_b)
        if op in (X, CX, CCX):
            target = qs[-1]
            ctrls = qs[:-1]
            bad = [c for c in ctrls if c in T]
            if bad:
                return (i, f"word qubit q{bad[0]} used as a control"), {}
            if target in T:
                if cond_out or any(c in out_q for c in ctrls):
                    out_q.add(target)
            elif cond_out or any(c in out_q for c in ctrls):
                out_q.add(target)
            continue
        touched = [q for q in qs if q in T]
        if touched:
            why = {SWAP: "swapped", CSWAP: "swapped/controlled", CZ: "phased (CZ)", CCZ: "phased (CCZ)",
                   Z: "phased (Z)", HMR: "measured (HMR)", R: "measured/reset (R)"}.get(op, f"used by {OPTEXT[op]}")
            return (i, f"word qubit q{touched[0]} {why}"), {}
        if op in (SWAP, CSWAP):
            if cond_out or any(q in out_q for q in qs):
                out_q.update(qs)
        elif op in (HMR, R):
            if op == HMR:
                out_b.add(y)
            out_q.discard(x)
        elif op in (INV, ST0, ST1):
            if cond_out or (op == INV and False):
                out_b.add(x)
        # CZ/CCZ/Z/NEG touch only the phase: nothing to track
    word_out = any(q in out_q for q in word_qubits)
    return None, {"word_flips_depend_on_outcomes": bool(word_out)}


def structural_linear(prog, word_qubits):
    """Extended taint pass: word qubits may also feed unconditional CX/SWAP between qubits (linear in z).

    Invariant: every qubit q holds L_q.z XOR g_q where g_q does not depend on z and L_q is tracked
    exactly (a GF(2) mask over the word bits). Allowed on a qubit with L != 0: being a control of an
    unconditional CX (L propagates), being swapped unconditionally, being the target of anything whose
    controls/conditions have L = 0. Everything else (CCX/CSWAP control, phase, measurement, conditioned
    use) is reported. Proven if at the end of the circuit L_q = e_q on word qubits and 0 elsewhere.
    Returns None or (op_index | None, reason).
    """
    lin = {q: 1 << n for n, q in enumerate(word_qubits)}
    depth = 0
    for i, (op, x, y, z, cb) in enumerate(prog):
        if op == ZPOW:
            return (i, "Z_POW rotation (not analysed; verifier rejects rotations)")
        if op == PUSH:
            depth += 1
            continue
        if op == POP:
            depth = max(0, depth - 1)
            continue
        qs = (x, y, z)[:NQARGS[op]]
        uncond = cb < 0 and depth == 0
        hot = [q for q in qs if lin.get(q)]
        if op == X:
            continue
        if op == CX:
            if lin.get(x):
                if not uncond:
                    return (i, f"conditioned CX with word-dependent control q{x}")
                v = lin.get(y, 0) ^ lin[x]
                if v:
                    lin[y] = v
                else:
                    lin.pop(y, None)
            continue
        if op == CCX:
            if lin.get(x) or lin.get(y):
                return (i, f"word-dependent qubit q{x if lin.get(x) else y} used as a CCX control")
            continue
        if op == SWAP:
            if hot:
                if not uncond:
                    return (i, "conditioned SWAP of a word-dependent qubit")
                lx, ly = lin.pop(x, 0), lin.pop(y, 0)
                if ly: lin[x] = ly
                if lx: lin[y] = lx
            continue
        if hot:
            why = {CSWAP: "word-dependent qubit in CSWAP", CZ: "phased (CZ)", CCZ: "phased (CCZ)", Z: "phased (Z)",
                   HMR: "measured (HMR)", R: "measured/reset (R)"}.get(op, f"used by {OPTEXT[op]}")
            return (i, f"qubit q{hot[0]} {why}")
    for n, q in enumerate(word_qubits):
        if lin.get(q, 0) != 1 << n:
            return (None, f"net z-dependence of word qubit q{q} is not the identity at the end of the circuit")
    extra = [q for q, v in lin.items() if v and q not in word_qubits]
    if extra:
        return (None, f"workspace qubit q{extra[0]} still depends on z at the end of the circuit")
    return None


def run_structural(fam):
    t0 = time.time()
    wq = [q for w in fam.words for q in w]
    res = {"mode": "structural", "family_dir": fam.dir, "K": fam.K, "J": fam.J, "brot": fam.brot,
           "condition": "word qubits only targets of X/CX/CCX with z-independent controls; never control, "
                        "swapped, measured, phased or used as condition (the preregistered condition)"}
    info_out = False
    meaning = ("z-independence: for every z and outcome vector, all non-word state, bits and phase equal the z=0 "
               "run and each word qubit equals z XOR (its z=0 value). Says nothing about dependence on outcomes.")
    for k in range(fam.K):
        prog = fam.prog(k)
        bad, info = structural_circuit(prog, wq, fam.nq[k])
        if bad is not None:
            i, why = bad
            res.update(verdict="NOT PROVEN", first_offending={"k": k, "op_index": i, "op": fmt_op(prog[i]), "reason": why})
            break
        info_out = info_out or info.get("word_flips_depend_on_outcomes", False)
    else:
        res.update(verdict="PROVEN", meaning=meaning,
                   word_flips_may_depend_on_outcomes_informational=bool(info_out))
    # extended tier (a deviation from the card, reported separately): word qubits may feed unconditional CX/SWAP
    ext = {"condition": "extended: additionally allows word-qubit-controlled unconditional CX and SWAP among "
                        "qubits (linear in z); net linear map must be the identity on words and 0 elsewhere"}
    for k in range(fam.K):
        bad = structural_linear(fam.prog(k), wq)
        if bad is not None:
            i, why = bad
            ext.update(verdict="NOT PROVEN",
                       first_offending={"k": k, "op_index": i, "op": fmt_op(fam.prog(k)[i]) if i is not None else None,
                                        "reason": why})
            break
    else:
        ext.update(verdict="PROVEN", meaning=meaning)
    res["extended"] = ext
    res["ops"] = sum(len(fam.prog(k)) for k in range(fam.K))
    res["seconds"] = round(time.time() - t0, 2)
    return res


# --------------------------------------------------------------------------- symbolic encoder
class Enc:
    """Result of symbolically running one circuit at a fixed address.

    A *form* is a Python int: bit 0 = constant, bit v (v >= 1) = variable v; value = XOR of them.
    Variables: 1..nz are z bits; outcome variables and AND outputs are allocated on demand.
    ``defs[v] = (f, g)`` means variable v == form f AND form g.
    """
    __slots__ = ("q", "bits", "phase", "nvars", "defs", "outvars", "nz", "stack_end", "ndraws")


def encode(prog, nq, nb, init_q, nz):
    defs = {}
    memo = {}
    outvars = {}
    nv = nz

    q = list(init_q) + [0] * (nq - len(init_q))
    bits = [0] * nb
    phase = 0
    stack = []
    base = 1
    draw = 0

    def AND(f, g):
        nonlocal nv
        if f == g:
            return f
        if f == 1:
            return g
        if g == 1:
            return f
        if f == 0 or g == 0 or (f ^ g) == 1:
            return 0
        if f > g:
            f, g = g, f
        r = memo.get((f, g))
        if r is None:
            nv += 1
            r = 1 << nv
            memo[(f, g)] = r
            defs[nv] = (f, g)
        return r

    for op, x, y, z, cb in prog:
        if op == PUSH:
            base = AND(base, bits[cb])
            stack.append(base)
            continue
        if op == POP:
            if stack:
                stack.pop()
            base = stack[-1] if stack else 1
            continue
        c = base
        if cb >= 0:
            c = AND(base, bits[cb])
        if op == CX:
            if c == 1:
                q[y] ^= q[x]
            elif c:
                q[y] ^= AND(c, q[x])
        elif op == X:
            q[x] ^= c
        elif op == CCX:
            if c:
                q[z] ^= AND(AND(c, q[x]), q[y])
        elif op == CZ:
            if c:
                phase ^= AND(AND(c, q[x]), q[y])
        elif op == CCZ:
            if c:
                phase ^= AND(AND(AND(c, q[x]), q[y]), q[z])
        elif op == Z:
            if c:
                phase ^= AND(c, q[x])
        elif op == NEG:
            phase ^= c
        elif op == SWAP:
            if c:
                d = AND(c, q[x] ^ q[y])
                q[x] ^= d
                q[y] ^= d
        elif op == CSWAP:
            if c:
                d = AND(AND(c, q[x]), q[y] ^ q[z])
                q[y] ^= d
                q[z] ^= d
        elif op == HMR or op == R:
            if c:
                nv += 1
                rv = 1 << nv
                outvars[draw] = nv
                if op == HMR:
                    bnew = bits[y] ^ AND(c, bits[y] ^ rv)
                    bits[y] = bnew
                    phase ^= AND(AND(q[x], bnew), c)
                else:
                    phase ^= AND(AND(q[x], rv), c)
                q[x] ^= AND(q[x], c)
            draw += 1
        elif op == ST0:
            bits[x] ^= AND(bits[x], c)
        elif op == ST1:
            bits[x] ^= AND(c, bits[x] ^ 1)
        elif op == INV:
            bits[x] ^= c
        else:
            raise NotImplementedError(f"op {OPTEXT.get(op, op)} not supported by the encoder")
    e = Enc()
    e.q, e.bits, e.phase, e.nvars, e.defs, e.outvars, e.nz = q, bits, phase, nv, defs, outvars, nz
    e.stack_end, e.ndraws = len(stack), draw
    return e


def form_vars(f):
    """Variable indices of a form (bit v of the int is variable v; bit 0 is the constant)."""
    vs = []
    f >>= 1
    v = 0
    while f:
        k = (f & -f).bit_length()
        v += k
        vs.append(v)
        f >>= k
    return vs


def eval_all(enc, zvals, outvals, ones):
    """Evaluate every variable on bitsets: zvals[v], outvals[v] are ints (bit s = value on shot s)."""
    val = [0] * (enc.nvars + 1)
    for v, b in zvals.items():
        val[v] = b
    for v, b in outvals.items():
        val[v] = b
    for v in sorted(enc.defs):
        f, g = enc.defs[v]
        val[v] = ev_form(f, val, ones) & ev_form(g, val, ones)
    return val


def ev_form(f, val, ones):
    r = ones if f & 1 else 0
    for v in form_vars(f):
        r ^= val[v]
    return r


def init_forms(fam, address, nq, zconst=None):
    """Initial forms. zconst=None: word bits are free variables (strict contract); else zconst[j] is the
    concrete integer value of word register j (reachable contract) and no z variable is created."""
    init = [0] * nq
    for i, qid in enumerate(fam.selection):
        init[qid] = (address >> i) & 1
    zvar = {}
    v = 0
    for j, w in enumerate(fam.words):
        for t, qid in enumerate(w):
            if zconst is not None:
                init[qid] = (int(zconst[j]) >> t) & 1
                continue
            v += 1
            init[qid] = 1 << v
            zvar[(j, t)] = v
    return init, v, zvar


def encode_for(fam, k, address, zconst=None):
    init, nz, zvar = init_forms(fam, address, fam.nq[k], zconst)
    enc = encode(fam.prog(k), fam.nq[k], fam.nb[k], init, nz)
    return enc, zvar


# --------------------------------------------------------------------------- kickmix RNG replica
M32 = 0xFFFFFFFF


def seed_seq_generate(seed_words, n):
    """std::seed_seq(seed_words).generate(n words of 32 bits)."""
    v = [0x8B8B8B8B] * n
    s = len(seed_words)
    m = max(s + 1, n)
    t = 11 if n >= 623 else 7 if n >= 68 else 5 if n >= 39 else 3 if n >= 7 else (n - 1) // 2
    p = (n - t) // 2
    qq = p + t
    for k in range(m):
        a = v[k % n] ^ v[(k + p) % n] ^ v[(k - 1) % n]
        r1 = (1664525 * (a ^ (a >> 27))) & M32
        r2 = (r1 + (s if k == 0 else (k % n + seed_words[k - 1]) if k <= s else k % n)) & M32
        v[(k + p) % n] = (v[(k + p) % n] + r1) & M32
        v[(k + qq) % n] = (v[(k + qq) % n] + r2) & M32
        v[k % n] = r2
    for k in range(m, m + n):
        a = (v[k % n] + v[(k + p) % n] + v[(k - 1) % n]) & M32
        r3 = (1566083941 * (a ^ (a >> 27))) & M32
        r4 = (r3 - k % n) & M32
        v[(k + p) % n] ^= r3
        v[(k + qq) % n] ^= r4
        v[k % n] = r4
    return v


class MT64:
    """std::mt19937_64 seeded from a seed_seq of 32-bit words."""

    def __init__(self, seed_words):
        w = seed_seq_generate(seed_words, 624)
        self.mt = [w[2 * i] | (w[2 * i + 1] << 32) for i in range(312)]
        self.i = 312

    def _twist(self):
        mt = self.mt
        for i in range(312):
            x = (mt[i] & 0xFFFFFFFF80000000) | (mt[(i + 1) % 312] & 0x7FFFFFFF)
            xa = x >> 1
            if x & 1:
                xa ^= 0xB5026F5AA96619E9
            mt[i] = mt[(i + 156) % 312] ^ xa
        self.i = 0

    def next(self):
        if self.i >= 312:
            self._twist()
        y = self.mt[self.i]
        self.i += 1
        y ^= (y >> 29) & 0x5555555555555555
        y ^= (y << 17) & 0x71D67FFFEDA60000
        y ^= (y << 37) & 0xFFF7EEE000000000
        y ^= y >> 43
        return y & 0xFFFFFFFFFFFFFFFF


def _rotl(x, n):
    return ((x << np.uint32(n)) | (x >> np.uint32(32 - n))).astype(np.uint32)


def _qr(s, a, b, c, d):
    s[a] = s[a] + s[b]
    s[d] = _rotl(s[d] ^ s[a], 16)
    s[c] = s[c] + s[d]
    s[b] = _rotl(s[b] ^ s[c], 12)
    s[a] = s[a] + s[b]
    s[d] = _rotl(s[d] ^ s[a], 8)
    s[c] = s[c] + s[d]
    s[b] = _rotl(s[b] ^ s[c], 7)


class KickmixRng:
    """Exact replica of the HMR/R random stream of ``km.Simulator(batch_size=N, seed=seed)``.

    Source: kickmix sim.h (Sim ctor), util/chacha.h (ChaCha8, vertical over 8 u32 lanes of a 256-bit
    word), simd/b256_neon.h (randomize), py/interactive_simulator.pybind.cc (per-256-shot Sim seeding).
    ``draws(p)`` returns uint32 array W[lane, p] where lane = shot // 32 and bit (shot % 32) of
    W[lane, p] is the p-th next() value seen by that shot (one draw per executed HMR/R op, even if
    its condition is false). Valid for the first ``do`` after construction (clear_for_shot does not
    reset the stream, so later batches continue at p += nHMR+nR).
    """

    def __init__(self, seed, nshots):
        if nshots % 256:
            raise ValueError("nshots must be a multiple of 256")
        words = [(seed >> (32 * i)) & M32 for i in range(8)]
        master = MT64(words)
        nsim = nshots // 256
        keys = np.zeros((nsim * 8, 15), dtype=np.uint32)  # lane-major; columns = state words 0..14 without 12
        for s in range(nsim):
            cs = []
            for _ in range(4):
                r = master.next()
                cs += [r & M32, r >> 32]
            rng = MT64(cs)
            slots = []
            for _m in range(11):
                u = [rng.next() for _ in range(4)]
                slots.append([(u[l // 2] >> (32 * (l % 2))) & M32 for l in range(8)])
            for l in range(8):
                for m in range(11):
                    keys[s * 8 + l, m] = slots[m][l]
        self.key = keys[:, :8]
        self.nonce = keys[:, 8:11]
        self.lanes = nsim * 8

    def draws(self, ndraws):
        nblk = (ndraws + 15) // 16
        L = self.lanes
        const = np.array([0x61707865, 0x3320646E, 0x79622D32, 0x6B206574], dtype=np.uint32)
        st = [None] * 16
        for i in range(4):
            st[i] = np.full((L, nblk), const[i], dtype=np.uint32)
        for i in range(8):
            st[4 + i] = np.repeat(self.key[:, i:i + 1], nblk, axis=1)
        st[12] = np.tile(np.arange(nblk, dtype=np.uint32), (L, 1))
        for i in range(3):
            st[13 + i] = np.repeat(self.nonce[:, i:i + 1], nblk, axis=1)
        x = [a.copy() for a in st]
        for _ in range(4):
            _qr(x, 0, 4, 8, 12); _qr(x, 1, 5, 9, 13); _qr(x, 2, 6, 10, 14); _qr(x, 3, 7, 11, 15)
            _qr(x, 0, 5, 10, 15); _qr(x, 1, 6, 11, 12); _qr(x, 2, 7, 8, 13); _qr(x, 3, 4, 9, 14)
        out = np.stack([(x[i] + st[i]).astype(np.uint32) for i in range(16)], axis=2)  # L, nblk, 16
        return out.reshape(L, nblk * 16)[:, :ndraws]


# --------------------------------------------------------------------------- batches (official)
def import_official(verifiers):
    sys.path.insert(0, str(verifiers))
    from dfthcsos.scoreinfra import circuits as official
    return official


def get_batches(fam, verifiers, num_vectors, num_angles):
    """batches[k][a] = list of J words after circuit k (from the official recovery)."""
    official = import_official(verifiers)
    words, layout, _ = official.recover_words_from_circuits(
        tuple(fam.circuits), num_vectors=num_vectors, num_angles=num_angles, seed=0)
    padded = np.zeros((num_vectors, fam.K * fam.J), dtype=np.int64)
    padded[:, :num_angles] = words
    return padded.reshape(num_vectors, fam.K, fam.J).transpose(1, 0, 2)


def infer_dims(fam, npz):
    with np.load(npz, allow_pickle=False) as z:
        n = int(z["U"].shape[-1])
        r, b = (int(s) for s in z["W"].shape[:2])
    return n + r * b, n - 1


# --------------------------------------------------------------------------- part 2: SAT
def build_query(fam, batches, k, a, contract="strict", direction="fwd"):
    """Encode (k, a); return (enc, zvar, items) where items = {kind: [forms]} that must all be 0.

    strict:    z symbolic; words must equal z XOR f_k(a).
    reachable: z fixed to the traversal value (fwd: batch k-1 -> must give batch k; rev: batch k -> must give
               batch k-1); only the measurement outcomes are symbolic.
    """
    J, brot = fam.J, fam.brot
    prev = batches[k - 1][a] if k > 0 else np.zeros(J, dtype=np.int64)
    cur = batches[k][a]
    items = {"words": [], "selection": [], "workspace": [], "phase": []}
    if contract == "reachable":
        z0, want = (prev, cur) if direction == "fwd" else (cur, prev)
        enc, zvar = encode_for(fam, k, a, [int(v) for v in z0])
        for j, w in enumerate(fam.words):
            for t, qid in enumerate(w):
                items["words"].append(enc.q[qid] ^ ((int(want[j]) >> t) & 1))
    else:
        enc, zvar = encode_for(fam, k, a)
        f = cur ^ prev
        for j, w in enumerate(fam.words):
            for t, qid in enumerate(w):
                items["words"].append(enc.q[qid] ^ (1 << zvar[(j, t)]) ^ ((int(f[j]) >> t) & 1))
    for i, qid in enumerate(fam.selection):
        items["selection"].append(enc.q[qid] ^ ((a >> i) & 1))
    for qid in range(fam.nq[k]):
        if qid not in fam.public:
            items["workspace"].append(enc.q[qid])
    items["phase"].append(enc.phase)
    return enc, zvar, items


def solve_miter(enc, items, timeout, conflict_limit=None):
    """Return ('UNSAT'|'SAT'|'TIMEOUT', model dict | None, stats)."""
    from pycryptosat import Solver
    flat = [(kind, f) for kind, fs in items.items() for f in fs if f != 0]
    stats = {"encode_vars": enc.nvars, "and_vars_total": len(enc.defs)}
    if not flat:
        return "UNSAT", None, stats | {"solved_by": "constant propagation (every miter item is identically 0)"}
    if any(f == 1 for _k, f in flat):
        return "SAT", {}, stats | {"trivial": [k for k, f in flat if f == 1][0]}
    s = Solver(threads=1, time_limit=float(timeout), **({"confl_limit": conflict_limit} if conflict_limit else {}))
    aux = enc.nvars
    litcache = {}
    state = {"aux": aux}

    def lit(f):
        r = litcache.get(f)
        if r is not None:
            return r
        vs = form_vars(f)
        c = f & 1
        if len(vs) == 1:
            r = -vs[0] if c else vs[0]
        else:
            state["aux"] += 1
            r = state["aux"]
            s.add_xor_clause(vs + [r], bool(c))
        litcache[f] = r
        return r

    seen = set()
    todo = []

    def need(f):
        for v in form_vars(f):
            if v in enc.defs and v not in seen:
                seen.add(v)
                todo.append(v)

    top = []
    for _kind, f in flat:
        top.append(lit(f))
        need(f)
    s.add_clause(top)
    while todo:
        v = todo.pop()
        f, g = enc.defs[v]
        a, b = lit(f), lit(g)
        s.add_clause([-v, a])
        s.add_clause([-v, b])
        s.add_clause([v, -a, -b])
        need(f)
        need(g)
    stats["cone_and_vars"] = len(seen)
    sat, model = s.solve()
    if sat is None:
        return "TIMEOUT", None, stats
    stats["solved_by"] = "CryptoMiniSat"
    if not sat:
        return "UNSAT", None, stats
    used = {v for f in litcache for v in form_vars(f)}
    for v in list(seen):
        f, g = enc.defs[v]
        used.update(form_vars(f))
        used.update(form_vars(g))
    stats["relevant_vars"] = len(used)
    return "SAT", {v: bool(model[v]) if v < len(model) else False for v in used}, stats


def model_to_assignment(enc, zvar, model, J, brot, zconst=None):
    z = [[0] * brot for _ in range(J)]
    if zconst is not None:
        z = [[(int(zconst[j]) >> t) & 1 for t in range(brot)] for j in range(J)]
    for (j, t), v in zvar.items():
        z[j][t] = int(bool(model.get(v, False)))
    outcomes = {d: int(bool(model[v])) for d, v in sorted(enc.outvars.items()) if v in model}  # only outcomes the solver was constrained by
    return z, outcomes


def violations_under(enc, items, zvar, z, outcomes):
    """Evaluate the miter items on one concrete (z, outcomes); return the violated kinds."""
    zvals = {v: z[j][t] for (j, t), v in zvar.items()}
    outvals = {enc.outvars[d]: o for d, o in outcomes.items() if d in enc.outvars}  # others default to 0
    val = eval_all(enc, zvals, outvals, 1)
    return sorted({kind for kind, fs in items.items() for f in fs if ev_form(f, val, 1)})


def replay_counterexample(fam, batches, k, a, z, outcomes, nshots=4096, seed=12345):
    """Run kickmix on address a with word registers = z on nshots shots (random outcomes) and count violations.

    Also counts the shots whose HMR/R draws (exact RNG replica) equal the counterexample's outcomes on every
    ordinal the encoder gave a variable to, and how many of those violate.
    """
    import kickmix as km
    nshots = -(-nshots // 256) * 256
    reg = fam.circuits[0].register_data
    sim = km.Simulator(batch_size=nshots, debug_print=False, seed=seed, counting_operations=False)
    sim.use_same_registers_as(fam.circuits[0])
    sel = np.tile(((a >> np.arange(len(fam.selection))) & 1).astype(bool)[:, None], (1, nshots))
    sim.write_across_shots(reg["selection"], sel)
    for j in range(fam.J):
        sim.write_across_shots(reg[f"word_{j}"], np.tile(np.array(z[j], dtype=bool)[:, None], (1, nshots)))
    sim.do(fam.circuits[k])
    place = np.int64(1) << np.arange(fam.brot, dtype=np.int64)
    prev = batches[k - 1][a] if k > 0 else np.zeros(fam.J, dtype=np.int64)
    f = batches[k][a] ^ prev
    zi = [sum(int(b) << t for t, b in enumerate(z[j])) for j in range(fam.J)]
    bad_words = np.zeros(nshots, dtype=bool)
    for j, w in enumerate(fam.words):
        got = place @ sim.read_across_shots(km.array([km.q(i) for i in w])).astype(np.int64)
        bad_words |= got != (zi[j] ^ int(f[j]))
    bad_sel = np.any(sim.read_across_shots(reg["selection"]) != sel, axis=0)
    ws = [i for i in range(fam.nq[k]) if i not in fam.public]
    bad_ws = np.any(sim.read_across_shots(km.array([km.q(i) for i in ws])), axis=0) if ws else np.zeros(nshots, bool)
    bad_ph = np.asarray(sim.read_phase_flipped_across_shots()).astype(bool)
    anybad = bad_words | bad_sel | bad_ws | bad_ph
    enc, _ = encode_for(fam, k, a)
    W = KickmixRng(seed, nshots).draws(max(1, sum(1 for o in fam.prog(k) if o[0] in (HMR, R))))
    match = np.ones(nshots, dtype=bool)
    for d, v in enc.outvars.items():
        if d not in outcomes:
            continue
        bits = ((W[np.arange(nshots) // 32, d] >> (np.arange(nshots) % 32).astype(np.uint32)) & 1).astype(bool)
        match &= bits == bool(outcomes.get(d, 0))
    return {"shots": nshots, "violating_shots": int(anybad.sum()), "words": int(bad_words.sum()),
            "selection": int(bad_sel.sum()), "workspace": int(bad_ws.sum()), "phase": int(bad_ph.sum()),
            "shots_with_counterexample_outcomes": int(match.sum()),
            "of_those_violating": int((match & anybad).sum())}


_G = {}


def _worker_init(fam_dir, batches, timeout, contract="strict"):
    _G["fam"] = Family(fam_dir)
    _G["batches"] = batches
    _G["timeout"] = timeout
    _G["contract"] = contract


def _worker(task):
    k, a, d = task
    fam, batches, contract = _G["fam"], _G["batches"], _G["contract"]
    t0 = time.time()
    try:
        enc, zvar, items = build_query(fam, batches, k, a, contract, d or "fwd")
        verdict, model, stats = solve_miter(enc, items, _G["timeout"])
    except Exception as exc:  # report, never silently count as proven
        return {"k": k, "a": a, "dir": d, "verdict": "ERROR", "error": repr(exc), "seconds": round(time.time() - t0, 3)}
    r = {"k": k, "a": a, "dir": d, "verdict": verdict, "seconds": round(time.time() - t0, 3), **stats}
    if verdict == "SAT" and model is not None and "trivial" not in stats:
        zc = None
        if contract == "reachable":
            prev = batches[k - 1][a] if k > 0 else np.zeros(fam.J, dtype=np.int64)
            zc = prev if d == "fwd" else batches[k][a]
        z, outc = model_to_assignment(enc, zvar, model, fam.J, fam.brot, zc)
        r.update(z=z, outcomes=outc, violated=violations_under(enc, items, zvar, z, outc))
    elif verdict == "SAT":
        r.update(z=[[0] * fam.brot for _ in range(fam.J)], outcomes={}, violated=[stats["trivial"]])
    return r


def run_sat(fam, batches, *, timeout, workers=1, addresses=None, ks=None, max_cex=5, contract="reachable"):
    num_vectors = batches.shape[1]
    addrs = list(range(num_vectors)) if addresses is None else list(addresses)
    ks = list(range(fam.K)) if ks is None else list(ks)
    dirs = ("fwd", "rev") if contract == "reachable" else (None,)
    tasks = [(k, a, d) for k in ks for a in addrs for d in dirs]
    t0 = time.time()
    if workers > 1:
        import multiprocessing as mp
        with mp.get_context("spawn").Pool(workers, _worker_init, (fam.dir, batches, timeout, contract)) as pool:
            results = list(pool.imap(_worker, tasks, chunksize=8))
    else:
        _worker_init(fam.dir, batches, timeout, contract)
        _G["fam"] = fam
        results = [_worker(t) for t in tasks]
    counts = {}
    for r in results:
        counts[r["verdict"]] = counts.get(r["verdict"], 0) + 1
    cex = [r for r in results if r["verdict"] == "SAT"][:max_cex]
    for r in cex:
        if "z" in r:
            r["kickmix_replay"] = replay_counterexample(fam, batches, r["k"], r["a"], r["z"],
                                                        {int(d): o for d, o in r["outcomes"].items()})
    solver_counts = {}
    for r in results:
        key = r.get("solved_by", "trivial SAT" if r["verdict"] == "SAT" else r["verdict"])
        solver_counts[key] = solver_counts.get(key, 0) + 1
    allunsat = counts.get("UNSAT", 0) == len(results) and len(results) > 0
    return {"mode": "sat", "contract": contract, "family_dir": fam.dir, "K": fam.K, "queries": len(results), "counts": counts,
            "solved_by": solver_counts, "timeout_per_query_s": timeout, "workers": workers,
            "addresses_covered": len(addrs), "all_addresses": len(addrs) == num_vectors,
            "all_ks": len(ks) == fam.K,
            "verdict": ("PROVEN (all queries UNSAT)" if allunsat and len(addrs) == num_vectors and len(ks) == fam.K
                        else "NOT PROVEN" if not allunsat else "UNSAT on the covered subset only"),
            "query_seconds_sum": round(sum(r["seconds"] for r in results), 2),
            "query_seconds_max": max((r["seconds"] for r in results), default=0),
            "counterexamples": cex, "queries_per_address_circuit": len(dirs), "wall_seconds": round(time.time() - t0, 2),
            "non_unsat_queries": [{"k": r["k"], "a": r["a"], "dir": r.get("dir"), "verdict": r["verdict"], **({"error": r["error"]} if "error" in r else {})} for r in results
                                  if r["verdict"] != "UNSAT"][:50]}


# --------------------------------------------------------------------------- gate 1: encoder parity
def bitset_to_bool(v, n):
    return np.unpackbits(np.frombuffer(v.to_bytes((n + 7) // 8 + 1, "little"), dtype=np.uint8), bitorder="little")[:n].astype(bool)


def pack_rows(arr):
    """bool array [S] -> python int bitset."""
    return int.from_bytes(np.packbits(arr.astype(np.uint8), bitorder="little").tobytes(), "little")


def run_parity(fam, *, triples, seed, shots_per_address=64, ks=None, replay=None, control=False):
    """Compare the symbolic encoder (concrete z/outcomes) with kickmix on all qubits, bits and phase.

    Per circuit k: pick addresses, S=64 shots each (two 32-shot RNG lanes), random z, kickmix outcomes taken
    from the exact RNG replica. Compares every qubit, every classical bit and the phase-flip bit.
    """
    import kickmix as km
    S = shots_per_address
    assert S % 32 == 0
    rng = np.random.default_rng(seed)
    ks = list(range(fam.K)) if ks is None else list(ks)
    nA = 1 << len(fam.selection)
    num_vectors = replay["num_vectors"] if replay else nA
    per_k = max(1, -(-triples // (S * len(ks))))  # addresses per circuit
    t0 = time.time()
    total = {"triples": 0, "mismatch_triples": 0, "mismatch_qubit_bits": 0, "mismatch_bits": 0, "mismatch_phase": 0,
             "kickmix_phase_flipped_shots": 0, "kickmix_nonzero_bit_values": 0, "outcome_variables_used": 0,
             "kickmix_nonzero_workspace_shots": 0}
    first_mismatch = None
    for k in ks:
        G = per_k
        addrs = rng.choice(num_vectors, size=G, replace=num_vectors < G)
        N = G * S
        Np = -(-N // 256) * 256
        shot_addr = np.zeros(Np, dtype=np.int64)
        shot_addr[:N] = np.repeat(addrs, S)
        brot, J = fam.brot, fam.J
        z = rng.integers(0, 2, size=(J, brot, Np), dtype=np.uint8).astype(bool)
        z[:, :, 0:2] = False                      # a few structured z: zeros / ones for the first shots of group 0
        z[:, :, 2:4] = True
        seed_k = int(rng.integers(0, 1 << 62)) << 64 | int(rng.integers(0, 1 << 62))
        sim = km.Simulator(batch_size=Np, debug_print=False, seed=seed_k, counting_operations=False)
        sim.use_same_registers_as(fam.circuits[0])
        sel_bits = ((shot_addr[None, :] >> np.arange(len(fam.selection))[:, None]) & 1).astype(bool)
        reg = fam.circuits[0].register_data
        sim.write_across_shots(reg["selection"], sel_bits)
        for j in range(J):
            sim.write_across_shots(reg[f"word_{j}"], z[j])
        sim.do(fam.circuits[k])
        nq, nb = fam.nq[k], fam.nb[k]
        kq = sim.read_across_shots(km.array([km.q(i) for i in range(nq)])).astype(bool)
        kb = sim.read_across_shots(km.array([km.b(i) for i in range(nb)])).astype(bool) if nb else np.zeros((0, Np), bool)
        kp = np.asarray(sim.read_phase_flipped_across_shots()).astype(bool)
        words_ok = np.ones(Np, dtype=bool)
        W = KickmixRng(seed_k + (1 if control else 0), Np).draws(max(1, sum(1 for o in fam.prog(k) if o[0] in (HMR, R))))
        for g, a in enumerate(addrs):
            lo, hi = g * S, (g + 1) * S
            enc, zvar = encode_for(fam, k, int(a))
            ones = (1 << S) - 1
            zvals = {zvar[(j, t)]: pack_rows(z[j, t, lo:hi]) for j in range(J) for t in range(brot)}
            outvals = {}
            for d, v in enc.outvars.items():
                lanes = W[lo // 32:hi // 32, d]
                outvals[v] = sum(int(lanes[i]) << (32 * i) for i in range(S // 32))
            val = eval_all(enc, zvals, outvals, ones)
            bad_shot = np.zeros(S, dtype=bool)
            mq = mb = mp_ = 0
            for i in range(nq):
                diff = ev_form(enc.q[i], val, ones) ^ pack_rows(kq[i, lo:hi])
                if diff:
                    bd = bitset_to_bool(diff, S)
                    mq += int(bd.sum()); bad_shot |= bd
            for i in range(nb):
                diff = ev_form(enc.bits[i], val, ones) ^ pack_rows(kb[i, lo:hi])
                if diff:
                    bd = bitset_to_bool(diff, S)
                    mb += int(bd.sum()); bad_shot |= bd
            diff = ev_form(enc.phase, val, ones) ^ pack_rows(kp[lo:hi])
            if diff:
                bd = bitset_to_bool(diff, S)
                mp_ += int(bd.sum()); bad_shot |= bd
            total["triples"] += S
            total["outcome_variables_used"] += len(enc.outvars)
            total["kickmix_phase_flipped_shots"] += int(kp[lo:hi].sum())
            total["kickmix_nonzero_bit_values"] += int(kb[:, lo:hi].sum())
            ws = [i for i in range(nq) if i not in fam.public]
            total["kickmix_nonzero_workspace_shots"] += int(kq[ws, lo:hi].any(axis=0).sum()) if ws else 0
            total["mismatch_triples"] += int(bad_shot.sum())
            total["mismatch_qubit_bits"] += mq
            total["mismatch_bits"] += mb
            total["mismatch_phase"] += mp_
            # how often did kickmix itself see a non-XOR outcome? (informational: how discriminating the test is)
            if bad_shot.any() and first_mismatch is None:
                first_mismatch = {"k": k, "address": int(a), "shot_in_group": int(np.flatnonzero(bad_shot)[0]),
                                  "qubit_diff": mq, "bit_diff": mb, "phase_diff": mp_}
    return {"mode": "encoder-parity", "family_dir": fam.dir, "seed": seed, "shots_per_address": S,
            "circuits": len(ks), "outcome_matching": "exact kickmix RNG replica (mt19937_64 + std::seed_seq + ChaCha8)",
            "control_wrong_rng_seed": control, **total, "first_mismatch": first_mismatch, "seconds": round(time.time() - t0, 2),
            "verdict": ("CONTROL (expected to mismatch): " if control else "")
                       + ("PARITY OK" if total["mismatch_triples"] == 0 and total["triples"] > 0 else "PARITY FAILED")}


# --------------------------------------------------------------------------- toy families
def write_toys(outdir, verifiers):
    """Write the strict-XOR and 'assumes previous batch' toy families (kmx) and return their parameters."""
    import importlib.util
    import kickmix as km
    sys.path.insert(0, str(verifiers))
    spec = importlib.util.spec_from_file_location(
        "ex", Path(verifiers) / "dfthcsos/example_submission/angle_k_reference_circuit.py")
    ex = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ex)
    NV, NA, J, BROT = 6, 5, 2, 3
    rng = np.random.default_rng(1)
    words = rng.integers(0, 1 << BROT, size=(NV, NA), dtype=np.int64)
    padded = np.zeros((NV, 3 * J), dtype=np.int64)
    padded[:, :NA] = words
    batches = padded.reshape(NV, 3, J).transpose(1, 0, 2)
    good = ex.build_angle_k_family(words, BROT, J)

    def build_bad(k):  # same construction as scripts/angle_strict_check_selftest.py
        b = km.CircuitBuilder()
        sel = b.create_quantum_register(3, "selection")
        ws = [b.create_quantum_register(BROT, f"word_{j}") for j in range(J)]
        flag = b.alloc_qubits(1)[0]; mid = b.alloc_qubits(1)[0]; anc = b.alloc_qubits(1)[0]
        prev = batches[k - 1] if k else np.zeros((NV, J), dtype=np.int64)
        for a in range(NV):
            bits = [(a >> i) & 1 for i in range(3)]
            for i in range(3):
                if not bits[i]: b.x(sel[i])
            b.init_and(sel[0], sel[1], mid); b.init_and(mid, sel[2], flag)
            for i in range(3):
                if not bits[i]: b.x(sel[i])
            for j in range(J):
                for t in range(BROT):
                    pb, cb = (prev[a, j] >> t) & 1, (batches[k][a, j] >> t) & 1
                    if pb != cb:
                        b.cx(flag, ws[j][t])
                    else:
                        b.cswap(flag, anc, ws[j][t])
                        if cb: b.cx(flag, ws[j][t])
                        if cb: b.cx(flag, anc)
            for i in range(3):
                if not bits[i]: b.x(sel[i])
            b.del_and(mid, sel[2], flag); b.del_and(sel[0], sel[1], mid)
            for i in range(3):
                if not bits[i]: b.x(sel[i])
        return b.finish_circuit()

    bad = tuple(build_bad(k) for k in range(3))
    out = Path(outdir)
    for name, fam in (("toy_strict_xor", good), ("toy_assumes_prev", bad)):
        ex.write_kmx_family(fam, out / name)
    return {"num_vectors": NV, "num_angles": NA, "J": J, "brot": BROT, "K": 3}


# --------------------------------------------------------------------------- CLI
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--structural", metavar="DIR")
    g.add_argument("--sat", metavar="DIR")
    g.add_argument("--encoder-parity", metavar="DIR")
    g.add_argument("--toys", metavar="OUTDIR")
    ap.add_argument("--verifiers", help="directory containing the official dfthcsos package")
    ap.add_argument("--npz")
    ap.add_argument("--num-vectors", type=int)
    ap.add_argument("--num-angles", type=int)
    ap.add_argument("--contract", choices=("reachable", "strict"), default="reachable",
                    help="--sat only. reachable (default, the official contract per discussion 753092): z fixed to the "
                         "forward (batch k-1 -> k) and reverse (batch k -> k-1) traversal values, outcomes symbolic. "
                         "strict: z symbolic too (XOR for every z)")
    ap.add_argument("--timeout", type=float, default=60.0, help="seconds per SAT query")
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--addresses", help="comma list or 'all' (default all)")
    ap.add_argument("--batches-dir", help="take the expected batches from this family instead (e.g. a mutant that "
                                          "fails the official check)")
    ap.add_argument("--ks", help="comma list of circuit indices (default all)")
    ap.add_argument("--triples", type=int, default=10000)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--control", action="store_true", help="parity negative control: use a wrong RNG seed")
    ap.add_argument("--out")
    a = ap.parse_args(argv)

    if a.toys:
        if not a.verifiers:
            ap.error("--toys needs --verifiers")
        res = write_toys(a.toys, a.verifiers)
    else:
        d = a.structural or a.sat or a.encoder_parity
        fam = Family(d)
        ks = [int(s) for s in a.ks.split(",")] if a.ks else None
        nv, na = a.num_vectors, a.num_angles
        if (nv is None) and (a.sat or a.encoder_parity):
            npz = a.npz
            if npz is None:
                p = Path(d)
                npz = next((str(c) for c in (p / "submission.npz", p.parent / "submission.npz") if c.is_file()), None)
            if npz:
                nv, na = infer_dims(fam, npz)
        if a.structural:
            res = run_structural(fam)
        elif a.sat:
            if not (a.verifiers and nv):
                ap.error("--sat needs --verifiers and (--npz or --num-vectors/--num-angles)")
            batches = get_batches(Family(a.batches_dir) if a.batches_dir else fam, a.verifiers, nv, na)
            addrs = None if not a.addresses or a.addresses == "all" else [int(s) for s in a.addresses.split(",")]
            res = run_sat(fam, batches, timeout=a.timeout, workers=a.workers, addresses=addrs, ks=ks,
                          contract=a.contract)
            res["num_vectors"], res["num_angles"] = nv, na
        else:
            res = run_parity(fam, triples=a.triples, seed=a.seed, ks=ks,
                             replay={"num_vectors": nv} if nv else None, control=a.control)
    text = json.dumps(res, indent=1, default=str)
    if a.out:
        Path(a.out).write_text(text + "\n")
        print({k: res[k] for k in res if k in ("mode", "family_dir", "verdict", "counts", "triples", "mismatch_triples", "seconds", "wall_seconds")})
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
