# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Stage (a) exact local checker for proposed window rewrites (own code, numpy, no sampling).

A task carries the EXACT reachable entry table T of its wires (window qubits + idle zero ancillas,
window bits) over all 3,133,452 inputs and all earlier measurement outcomes (facts_run.py), with
weights. A proposal is VALID iff
  * it parses, uses only allowed ops / qubits / bits (+ fresh bits), keeps the condition stack
    balanced, and has exactly as many HMR ops as the original (the k-th HMR of both is the same
    uniform outcome);
  * on every row of T x every assignment of the window's HMR outcomes x every initial value of the
    fresh bits, both windows give identical final values of every window qubit (dead qubits
    excepted), every window bit (fresh and dead bits excepted) and an identical sign flip;
  * its expected number of executed Toffoli-like ops (CCX, CCZ, CSWAP; weighted by the exact entry
    distribution and uniform outcomes) is strictly lower than the original's.
Because T is the exact reachable set and dead wires are proved dead (facts_run.py), a VALID window
spliced in place of the original gives an exactly equivalent whole circuit; stage (b) re-proves that.
"""
from __future__ import annotations

import re

import numpy as np

from kmscan import parse_line, TOFFOLI_LIKE

ALLOWED_OPS = {'X', 'CX', 'CCX', 'SWAP', 'CSWAP', 'Z', 'CZ', 'CCZ', 'NEG', 'HMR',
               'BIT_STORE0', 'BIT_STORE1', 'BIT_INVERT', 'PUSH_CONDITION', 'POP_CONDITION'}
ARITY = {'X': (1, 0), 'CX': (2, 0), 'CCX': (3, 0), 'SWAP': (2, 0), 'CSWAP': (3, 0), 'Z': (1, 0),
         'CZ': (2, 0), 'CCZ': (3, 0), 'NEG': (0, 0), 'HMR': (1, 1), 'BIT_STORE0': (0, 1),
         'BIT_STORE1': (0, 1), 'BIT_INVERT': (0, 1), 'PUSH_CONDITION': (0, 0), 'POP_CONDITION': (0, 0)}
MAX_ROWS = 1 << 23
MAX_REFINE_DIM = 13


def parse_ops(text):
    ops = []
    for raw in text.strip().splitlines():
        s = raw.strip().strip('`').strip()
        if not s or s.startswith('#') or s.startswith('//'):
            continue
        s = re.sub(r'^\d+[.:)]\s*', '', s)
        op = parse_line(s)
        if op is None:
            continue
        if op.name not in ALLOWED_OPS:
            raise ValueError('op not allowed: ' + op.name)
        nq, nb = ARITY[op.name]
        if len(op.qs) != nq or len(op.bs) != nb or op.regs or op.exp is not None or op.text:
            raise ValueError('bad operands: ' + s)
        if len(set(op.qs)) != len(op.qs):
            raise ValueError('repeated qubit: ' + s)
        if op.name == 'PUSH_CONDITION' and op.cond is None:
            raise ValueError('PUSH_CONDITION needs if')
        if op.name == 'POP_CONDITION' and op.cond is not None:
            raise ValueError('POP_CONDITION takes no if')
        ops.append(op)
    return ops


def simulate(ops, q, b, outcomes, N):
    """q, b: dict wire -> uint8 array (modified copies). outcomes: list of uint8 arrays (k-th HMR).
    Returns (q, b, sign, toffoli_exec_list)."""
    q = {k: v.copy() for k, v in q.items()}
    b = {k: v.copy() for k, v in b.items()}
    one = np.ones(N, dtype=np.uint8)
    sign = np.zeros(N, dtype=np.uint8)
    stack = []
    texec = []
    k = 0
    for op in ops:
        n = op.name
        if n == 'PUSH_CONDITION':
            stack.append(b[op.cond].copy())
            continue
        if n == 'POP_CONDITION':
            if not stack:
                raise ValueError('POP_CONDITION on an empty stack')
            stack.pop()
            continue
        c = one
        for s in stack:
            c = c & s
        if op.cond is not None:
            c = c & b[op.cond]
        if n in TOFFOLI_LIKE:
            texec.append(c)
        if n == 'X':
            (t,) = op.qs
            q[t] ^= c
        elif n == 'CX':
            a, t = op.qs
            q[t] ^= c & q[a]
        elif n == 'CCX':
            a, bb, t = op.qs
            q[t] ^= c & q[a] & q[bb]
        elif n == 'SWAP':
            a, bb = op.qs
            d = c & (q[a] ^ q[bb])
            q[a] ^= d
            q[bb] ^= d
        elif n == 'CSWAP':
            kk, a, bb = op.qs
            d = c & q[kk] & (q[a] ^ q[bb])
            q[a] ^= d
            q[bb] ^= d
        elif n == 'Z':
            sign ^= c & q[op.qs[0]]
        elif n == 'CZ':
            a, bb = op.qs
            sign ^= c & q[a] & q[bb]
        elif n == 'CCZ':
            a, bb, d = op.qs
            sign ^= c & q[a] & q[bb] & q[d]
        elif n == 'NEG':
            sign ^= c
        elif n == 'HMR':
            if k >= len(outcomes):
                raise ValueError('more HMR ops than the original')
            m = outcomes[k]
            k += 1
            (a,) = op.qs
            (bb,) = op.bs
            sign ^= c & m & q[a]
            q[a] = q[a] & (1 - c)
            b[bb] = (b[bb] & (1 - c)) | (c & m)
        elif n == 'BIT_STORE0':
            (bb,) = op.bs
            b[bb] = b[bb] & (1 - c)
        elif n == 'BIT_STORE1':
            (bb,) = op.bs
            b[bb] = b[bb] | c
        elif n == 'BIT_INVERT':
            (bb,) = op.bs
            b[bb] = b[bb] ^ c
        else:
            raise ValueError('unsupported op ' + n)
    if stack:
        raise ValueError('condition stack not balanced at the end')
    return q, b, sign, texec


def _vecs(M):
    """Columns of a 0/1 (rows x cols) matrix -> python ints (bit r = row r)."""
    out = []
    for c in range(M.shape[1]):
        col = np.packbits(M[:, c].astype(np.uint8), bitorder='little')
        out.append(int.from_bytes(col.tobytes(), 'little'))
    return out


def _reduce(basis, v):
    """basis: dict pivot_bit -> vector (echelon); reduce v."""
    while v:
        p = v.bit_length() - 1
        b = basis.get(p)
        if b is None:
            return v
        v ^= b
    return 0


def _insert(basis, v):
    v = _reduce(basis, v)
    if v:
        basis[v.bit_length() - 1] = v
    return v


def one_and_possible(X, Y):
    """Exact: is there one AND u*v (u, v affine in the entry qubits X) with every output column of Y in
    span(1, X, u*v) on these rows? (Rows are the reachable entry states of one slice.)"""
    X = np.asarray(X, np.uint8); Y = np.asarray(Y, np.uint8)
    U, inv = np.unique(X, axis=0, return_inverse=True)
    inv = inv.ravel()
    Yu = np.zeros((len(U), Y.shape[1]), np.uint8)
    Yu[inv] = Y
    N = len(U)
    full = (1 << N) - 1
    A = {}
    gens = []
    for v in [full] + _vecs(U):
        if _insert(A, v):
            gens.append(v)
    nonconst = [g for g in gens if g != full]
    ys = [y for y in _vecs(Yu) if _reduce(A, y)]
    if not ys:
        return True
    h = ys[0]
    d = len(nonconst)
    if d > MAX_REFINE_DIM:
        return True  # not tested: keep the weaker bound (sound)
    for mask in range(1, 1 << d):
        u = 0
        for j in range(d):
            if mask >> j & 1:
                u ^= nonconst[j]
        for uu in (u, u ^ full):
            Bs = dict(A)
            for g in gens:
                _insert(Bs, uu & g)
            if all(_reduce(Bs, y) == 0 for y in ys):
                # u*v for some v in span(1,X) gives the direction; all outputs then lie in span(A, u*v)
                # only if a single product suffices: check every y lies in A + {0, w} for one w = u*v
                # (solve for the combination that gives h and test the others against it)
                w = _solve_product(A, uu, gens, h)
                if w is not None and all(_reduce(A, y) == 0 or _reduce(A, y ^ w) == 0 for y in ys):
                    return True
    return False


def _solve_product(A, u, gens, h):
    """Find w = u*v (v in span(gens)) with h + w in span(A); return w or None."""
    # Gaussian elimination tracking which gens combine
    basis = {}
    tags = {}
    for k, g in enumerate(gens):
        v, t = u & g, 1 << k
        v = _reduce_tag(A, basis, tags, v, t)
        if v[0]:
            p = v[0].bit_length() - 1
            basis[p] = v[0]; tags[p] = v[1]
    r, t = _reduce_tag(A, basis, tags, h, 0)
    if r:
        return None
    w = 0
    for k, g in enumerate(gens):
        if t >> k & 1:
            w ^= u & g
    return w


def _reduce_tag(A, basis, tags, v, t):
    while v:
        p = v.bit_length() - 1
        if p in A:
            v ^= A[p]
        elif p in basis:
            v ^= basis[p]; t ^= tags[p]
        else:
            break
    return v, t


class Task:
    """Precomputed rows for one window (built once per worker, reused for every proposal)."""

    def __init__(self, t):
        self.t = t
        self.orig = parse_ops(t['window'])
        self.k = sum(1 for o in self.orig if o.name == 'HMR')
        self.wq = list(t['wires_q'])
        self.wb = list(t['wires_b'])
        self.fresh = list(t.get('fresh_bits', []))
        self.dead_q = set(t.get('dead_qubits', []))
        self.dead_b = set(t.get('dead_bits', []))
        T = np.asarray(t['T'], dtype=np.int64)
        Wt = np.asarray(t['W'], dtype=np.float64) / float(t['denom'])
        nf = len(self.fresh)
        rep = (1 << self.k) * (1 << nf)
        N = len(T) * rep
        if N > MAX_ROWS:
            raise ValueError('window too large for the checker: %d rows' % N)
        self.N = N
        tt = np.repeat(T, rep)
        idx = np.tile(np.arange(rep, dtype=np.int64), len(T))
        self.w = np.repeat(Wt, rep) / rep
        self.q0, self.b0 = {}, {}
        n = 0
        for qq in self.wq:
            self.q0[qq] = ((tt >> n) & 1).astype(np.uint8); n += 1
        for bb in self.wb:
            self.b0[bb] = ((tt >> n) & 1).astype(np.uint8); n += 1
        for j, bb in enumerate(self.fresh):
            self.b0[bb] = ((idx >> j) & 1).astype(np.uint8)
        self.outcomes = [((idx >> (nf + j)) & 1).astype(np.uint8) for j in range(self.k)]
        self.ref = simulate(self.orig, self.q0, self.b0, self.outcomes, N)
        self.exp_orig = float(sum((self.w * c).sum() for c in self.ref[3]))
        self.static_orig = sum(1 for o in self.orig if o.name in TOFFOLI_LIKE)

    def lower_bound(self, refine=False):
        """Exact lower bound on the expected Toffoli cost of ANY equivalent window (any ancillas).
        Fix the window's entry bits and its HMR outcomes (a slice): bits depend only on outcomes, so
        inside a slice every condition is a constant and the circuit is a fixed sequence of X/CX/SWAP,
        resets and k executed ANDs (CCX/CSWAP; CCZ only touches the phase). Every final qubit value is
        then an affine function of the entry qubits and the k AND outputs, so on the slice's reachable
        rows  k >= rank[1|X|Y] - rank[1|X]  (Y = required final qubit values; dead qubits dropped).
        With refine=True, a slice whose bound is 1 is tested exactly for a 1-AND realisation: one AND
        of two affine forms u, v of the entry qubits must supply the single non-affine direction h of
        the outputs (u*v in h + affine span); if no such u, v exists the slice needs >= 2 ANDs.
        Returns E_slice[bound] under the exact entry distribution and uniform outcomes."""
        from winlib import gf2_rref
        nf = len(self.fresh)
        T = np.asarray(self.t['T'], dtype=np.int64)
        nq = len(self.wq)
        rep = (1 << self.k) * (1 << nf)
        keep_rows = np.arange(self.N) % (1 << nf) == 0  # fresh bits unused by the original
        bits_part = np.repeat(T >> nq, rep)
        oidx = np.tile(np.arange(rep, dtype=np.int64), len(T)) >> nf
        key = (bits_part << self.k) | oidx
        live = [q for q in self.wq if q not in self.dead_q]
        X = np.stack([self.q0[q] for q in self.wq], axis=1)
        Y = np.stack([self.ref[0][q] for q in live], axis=1) if live else np.zeros((self.N, 0), np.uint8)
        total = 0.0
        sel = np.nonzero(keep_rows)[0]
        order = sel[np.argsort(key[sel], kind='stable')]
        ks = key[order]
        cuts = np.nonzero(np.diff(ks))[0] + 1
        for grp in np.split(order, cuts):
            if len(grp) == 0:
                continue
            ones = np.ones((len(grp), 1), np.uint8)
            A = np.concatenate([ones, X[grp]], axis=1)
            AB = np.concatenate([A, Y[grp]], axis=1)
            A = np.unique(A, axis=0); AB = np.unique(AB, axis=0)
            lb = gf2_rref(AB)[0].shape[0] - gf2_rref(A)[0].shape[0]
            if lb == 1 and refine:
                lb = 1 if one_and_possible(X[grp], Y[grp]) else 2
            total += lb * float(self.w[grp].sum()) * (1 << nf)
        return total

    def check(self, text):
        try:
            new = parse_ops(text)
        except Exception as e:  # noqa
            return {'status': 'bad_syntax', 'why': str(e)[:200]}
        allowed_q = set(self.wq)
        allowed_b = set(self.wb) | set(self.fresh)
        for o in new:
            if not set(o.qs) <= allowed_q:
                return {'status': 'bad_resource', 'why': 'qubit outside list: ' + o.line}
            bb = set(o.bs) | ({o.cond} if o.cond is not None else set())
            if not bb <= allowed_b:
                return {'status': 'bad_resource', 'why': 'bit outside list: ' + o.line}
        kn = sum(1 for o in new if o.name == 'HMR')
        if kn != self.k:
            return {'status': 'bad_structure', 'why': 'HMR count %d != %d' % (kn, self.k)}
        try:
            q1, b1, s1, tx = simulate(new, self.q0, self.b0, self.outcomes, self.N)
        except Exception as e:  # noqa
            return {'status': 'bad_structure', 'why': str(e)[:200]}
        q0, b0, s0, _ = self.ref
        bad = []
        for qq in self.wq:
            if qq not in self.dead_q and not np.array_equal(q0[qq], q1[qq]):
                bad.append('q%d' % qq)
        for bb in self.wb:
            if bb not in self.dead_b and not np.array_equal(b0[bb], b1[bb]):
                bad.append('b%d' % bb)
        if not np.array_equal(s0, s1):
            bad.append('sign')
        static_new = sum(1 for o in new if o.name in TOFFOLI_LIKE)
        exp_new = float(sum((self.w * c).sum() for c in tx))
        res = dict(static_orig=self.static_orig, static_new=static_new,
                   exp_orig=round(self.exp_orig, 9), exp_new=round(exp_new, 9), ops_new=len(new))
        if bad:
            nrow = None
            for wname in bad[:1]:
                if wname == 'sign':
                    nrow = int(np.argmax(s0 != s1))
                elif wname[0] == 'q':
                    nrow = int(np.argmax(q0[int(wname[1:])] != q1[int(wname[1:])]))
                else:
                    nrow = int(np.argmax(b0[int(wname[1:])] != b1[int(wname[1:])]))
            res.update(status='not_equivalent', why='differs: ' + ','.join(bad[:6]), first_bad_row=nrow)
            return res
        # total weight of the window's entry rows (= P(outer condition)) times a tiny tolerance
        if exp_new >= self.exp_orig - 1e-9:
            res['status'] = 'not_cheaper'
            return res
        res['status'] = 'valid'
        res['saving_expected_toffoli'] = round(self.exp_orig - exp_new, 9)
        return res


_CACHE = {}


def check(task, text):
    """Stateless entry point for process pools (caches the Task per worker)."""
    key = task['id']
    tk = _CACHE.pop(key, None)
    if tk is None:
        tk = Task(task)
    _CACHE[key] = tk  # most recent last
    while len(_CACHE) > 24:
        _CACHE.pop(next(iter(_CACHE)))
    return tk.check(text)
