"""Trusted kickmix back end: decomposition (standard npz format) -> valid angle_k .kmb.

Standard format (agents/shared/loader_spec.py): Ay, By uint8 (t,77) y-functions
(value per y block 0..76); az, bz uint8 (t,16) z-functions (truth table over
z 0..15); c uint8 (t,40) fan-out. Circuit k must XOR delta_k(a) into words.

Layout (128 qubits): selection q0..q10; words q11..q50 (word_j = 8 bits);
workspace q51..q127: 69 y-basis ANDs (q51..q119) + 8 z-monomial slots
(q120..q127, batched 8+3).

Usage:
    from emit import emit
    emit(k=3, decomposition_npz='decomp_k3.npz', out_kmb='angle_k_3.kmb')
    python emit.py 3 decomp_k3.npz angle_k_3.kmb [--words submission.npz]

Every emitted circuit is self-checked (GF(2) functional simulation over all
1220 addresses + Gidney-shape asserts at every del_and) before writing.
Toffolis = 80 infra + t (fewer iff cleanup drops/folds rows).
"""

from __future__ import annotations

import argparse
import sys

import numpy as np

sys.path.insert(0, '/workspaces/vqcc/bundle/df_mc_tools/tools')
from loader_spec import L, Y, load_words, delta_bits, check_products  # noqa: E402

import kickmix as km  # noqa: E402

# ---------------------------------------------------------------------------
# Fixed architecture constants
# ---------------------------------------------------------------------------

NSEL, NBROT, NJ = 11, 8, 5
QW0 = NSEL + NJ * NBROT          # 51: first workspace qubit
NY = 69                          # y-basis ANDs
YQ = list(range(QW0, QW0 + NY))  # q51..q119
ZQ = list(range(QW0 + NY, 128))  # q120..q127
assert len(ZQ) == 8 and ZQ[-1] == 127

# YBASIS[i] = (a, b): AND inputs for y-slot i. Operands 0..6 = selection
# y-bits (q4..q10); 7+j = y-slot j (must be < i: dep-ordered). Extracted from
# the community k=3 circuit (unary-iteration-style AND chain over y-bits).
YBASIS = [
    (0, 1), (0, 2), (1, 2), (7, 2), (0, 3), (1, 3), (7, 3), (2, 3),
    (8, 3), (9, 3), (10, 3), (0, 4), (1, 4), (7, 4), (2, 4), (8, 4),
    (9, 4), (10, 4), (3, 4), (11, 4), (12, 4), (13, 4), (14, 4),
    (15, 4), (16, 4), (17, 4), (0, 5), (1, 5), (7, 5), (2, 5),
    (8, 5), (9, 5), (10, 5), (3, 5), (11, 5), (12, 5), (13, 5),
    (14, 5), (15, 5), (16, 5), (17, 5), (4, 5), (18, 5), (19, 5),
    (20, 5), (21, 5), (22, 5), (23, 5), (24, 5), (25, 5), (26, 5),
    (27, 5), (28, 5), (29, 5), (30, 5), (31, 5), (32, 5), (0, 6),
    (1, 6), (7, 6), (2, 6), (8, 6), (9, 6), (10, 6), (3, 6),
    (11, 6), (12, 6), (13, 6), (14, 6),
]
assert len(YBASIS) == NY
for _i, (_a, _b) in enumerate(YBASIS):
    assert 0 <= _a <= 6 or 7 <= _a < 7 + _i, (_i, _a)
    assert 0 <= _b <= 6 or 7 <= _b < 7 + _i, (_i, _b)

# Z-monomial batches. Z1: 8 recipes (op -> slot s in 0..7); each operand is
# ('z', bit) selection or ('s', earlier slot). Z2: 3 recipes into slots 0..2.
Z1 = [
    (('z', 0), ('z', 1)),  # s0 = z0z1               mask 0b0011 = 3
    (('z', 0), ('z', 2)),  # s1 = z0z2               mask 5
    (('z', 1), ('z', 2)),  # s2 = z1z2               mask 6
    (('s', 0), ('z', 2)),  # s3 = z0z1z2             mask 7
    (('s', 0), ('z', 3)),  # s4 = z0z1z3             mask 11
    (('s', 1), ('z', 3)),  # s5 = z0z2z3             mask 13
    (('s', 2), ('z', 3)),  # s6 = z1z2z3             mask 14
    (('s', 3), ('z', 3)),  # s7 = z0z1z2z3           mask 15
]
Z1MASKS = (3, 5, 6, 7, 11, 13, 14, 15)
Z2 = [
    (('z', 0), ('z', 3)),  # z0z3  mask 9
    (('z', 1), ('z', 3)),  # z1z3  mask 10
    (('z', 2), ('z', 3)),  # z2z3  mask 12
]
Z2MASKS = (9, 10, 12)
B1 = frozenset(Z1MASKS)
B2 = frozenset(Z2MASKS)
LIN = frozenset((1, 2, 4, 8))


def _closure_variants(m: int):
    """All dependency closures for an address monomial, allowing any disjoint split."""
    if m in (1, 2, 4, 8):
        return [frozenset()]
    if m not in (3, 5, 6, 7, 9, 10, 11, 12, 13, 14, 15):
        raise ValueError(f'bad z mask {m}')
    out = set()
    a = (m - 1) & m
    while a:
        b = m ^ a
        if a < b and (a | b) == m:
            for ca in _closure_variants(a):
                for cb in _closure_variants(b):
                    out.add(ca | cb | {m})
        a = (a - 1) & m
    return sorted(out, key=lambda s: (len(s), tuple(sorted(s))))


# ---------------------------------------------------------------------------
# GF(2) helpers
# ---------------------------------------------------------------------------

def anf16(tt) -> np.ndarray:
    """ANF coefficients (length-16 uint8) of a z truth table."""
    T = np.array(tt, dtype=np.uint8).reshape(16).copy()
    for i in range(4):
        for zz in range(16):
            if (zz >> i) & 1:
                T[zz] ^= T[zz ^ (1 << i)]
    return T


def zsupport(tt) -> set:
    return set(int(m) for m in np.nonzero(anf16(tt))[0].tolist())


_YY = np.arange(Y)
_YSEL_TT = [((( _YY >> i) & 1).astype(np.uint8)) for i in range(7)]


def _ybasis_tables():
    tabs = []
    for (a, b) in YBASIS:
        fa = _YSEL_TT[a] if a < 7 else tabs[a - 7]
        fb = _YSEL_TT[b] if b < 7 else tabs[b - 7]
        tabs.append(fa & fb)
    return tabs


_YBASIS_TT = _ybasis_tables()

_YMAT = None   # 77x77 GF(2): columns = 7 ysel + 69 ANDs + const
_YINV = None


def _get_yinv():
    global _YMAT, _YINV
    if _YINV is not None:
        return _YMAT, _YINV
    M = np.stack(_YSEL_TT + _YBASIS_TT + [np.ones(Y, np.uint8)], axis=1).astype(np.uint8)
    assert M.shape == (77, 77)
    n = 77
    A = np.concatenate([M, np.eye(n, dtype=np.uint8)], axis=1)
    for col in range(n):
        piv = None
        for i in range(col, n):
            if A[i, col]:
                piv = i
                break
        assert piv is not None, f'y-basis singular at col {col}'
        if piv != col:
            A[[col, piv]] = A[[piv, col]]
        for i in range(n):
            if i != col and A[i, col]:
                A[i] ^= A[col]
    assert (A[:, :n] == np.eye(n, dtype=np.uint8)).all()
    _YMAT, _YINV = M, A[:, n:]
    return _YMAT, _YINV


def yexpand(yfn) -> np.ndarray:
    """Coefficients over [7 ysel, 69 ANDs, const] of a y truth table (77,)."""
    _, inv = _get_yinv()
    v = (np.array(yfn, dtype=np.uint8).reshape(77) & 1)
    return (inv.astype(np.int64) @ v.astype(np.int64) & 1).astype(np.uint8)


# ---------------------------------------------------------------------------
# Decomposition load / cleanup / phase planning
# ---------------------------------------------------------------------------

def load_decomp(path):
    d = np.load(path)
    return (d['Ay'].astype(np.uint8), d['az'].astype(np.uint8),
            d['By'].astype(np.uint8), d['bz'].astype(np.uint8),
            d['c'].astype(np.uint8))


def product_table(Ay, az, By, bz):
    """(t, 1232) uint8 values of every product on the full grid."""
    a = np.arange(Y * 16)
    y, z = a >> 4, a & 15
    return ((Ay[:, y] ^ az[:, z]) & (By[:, y] ^ bz[:, z])).astype(np.uint8)


def cleanup(Ay, az, By, bz, c):
    """Sound row cleanups (all preserve P*c and validity):
    drop zero-f rows; merge duplicate f (xor c rows); fold constant-f rows
    (f==0 drop, f==1 move c-row into free-const vector). Returns cleaned
    arrays + freeconst (40,) + report dict."""
    t = len(Ay)
    P = product_table(Ay, az, By, bz)
    freeconst = np.zeros(40, np.uint8)
    keep = np.ones(t, bool)
    seen = {}
    dup_merged = 0
    n_nofan = 0
    for i in range(t):
        key = P[i].tobytes()
        if not c[i].any():
            keep[i] = False  # empty fan-out: contributes nothing
            n_nofan += 1
        elif not P[i].any():
            keep[i] = False  # zero product: contributes nothing
        elif (P[i] == 1).all():
            keep[i] = False  # constant-1 product: fold fan-out into free const
            freeconst ^= c[i]
        elif key in seen:
            keep[seen[key]] = True
            keep[i] = False
            dup_merged += 1
        else:
            seen[key] = i
    # rebuild: for each kept row, xor c of its dupes into first occurrence
    # (nofan rows carry c == 0: nothing to fold, skip them)
    key_first = {}
    for i in range(t):
        if keep[i]:
            key_first.setdefault(P[i].tobytes(), i)
    c = c.copy()
    for i in range(t):
        if not keep[i] and c[i].any() and P[i].any() and not (P[i] == 1).all():
            c[key_first[P[i].tobytes()]] ^= c[i]
    nzero = sum(1 for i in range(t) if not P[i].any())
    nconst = sum(1 for i in range(t) if (P[i] == 1).all())
    rep = {'dropped_zero': nzero, 'folded_const': nconst, 'merged_dup': dup_merged,
           'dropped_nofan': n_nofan}
    idx = np.nonzero(keep)[0]
    return Ay[idx], az[idx], By[idx], bz[idx], c[idx], freeconst, rep


def needed_monos(az_row, bz_row) -> set:
    return ((zsupport(az_row) | zsupport(bz_row)) - LIN - {0})


def need_closure(need: set) -> set:
    """Smallest shared monomial dependency set for a collection of z masks."""
    states = {frozenset()}
    for m in sorted(need, key=lambda x: (x.bit_count(), x)):
        variants = _closure_variants(m)
        states = {s | c for s in states for c in variants}
    return set(min(states, key=lambda s: (len(s), tuple(sorted(s)))))


def plan_phases(need_list, item_caps):
    """Minimum-cost clean-cache phases (exact weighted set cover over 11 z masks)."""
    from phase_cover_clean import solve
    return solve(need_list, item_caps)['phases']


# ---------------------------------------------------------------------------
# Accumulator placement
# ---------------------------------------------------------------------------
# Accumulator descriptor: ('z', bit 0..3 | mono mask) init = that z-function;
# ('y', slot 0..68) init = y-basis function; ('s', qubit) scratch, init = 0.

def plan_control(Y1, Z1, Y2, Z2, live_slots, yslot_qubits, n_scratch_qubits):
    """Find (order, A1, A2) + CX source sets for controls T1=Y1+Z1, T2=Y2+Z2.
    Y*: (77,) uint8 y truth tables; Z*: (16,) uint8 z truth tables.
    live_slots: dict mask -> qubit (live z-monomials).
    Returns dict(order, A1, A2, ycx1, zcx1, e1, ycx2, zcx2, e2) with CX source
    qubit lists (formation = apply CXs; unformation = same CXs again)."""
    # Split each control T = Y^Z into const-free parts + const bit:
    # Y0 = Y^Y[0], Z0 = Z^Z[0], e = Y[0]^Z[0].
    def prep(Y, Z):
        cy, cz = int(Y[0]), int(Z[0])
        return (Y ^ cy).astype(np.uint8), (Z ^ cz).astype(np.uint8), cy ^ cz
    Y1a, Z1a, ec1 = prep(np.array(Y1, np.uint8), np.array(Z1, np.uint8))
    Y2a, Z2a, ec2 = prep(np.array(Y2, np.uint8), np.array(Z2, np.uint8))
    S1 = zsupport(Z1a) - {0}
    S2 = zsupport(Z2a) - {0}
    E1 = yexpand(Y1a)  # 77 coeffs
    E2 = yexpand(Y2a)
    # acc pools
    pool = ([('z', b) for b in range(4)] +
            [('m', m) for m in live_slots] +
            [('Y', j) for j in range(7)] +
            [('y', s) for s in range(NY)] +
            [('s', q) for q in n_scratch_qubits])
    Vmask = lambda d: (1 << d[1]) if d[0] == 'z' else (d[1] if d[0] == 'm' else None)

    def coeff_of(A):
        # expansion-coefficient index of acc A's init function
        if A[0] == 'y':
            return 7 + A[1]
        if A[0] == 'Y':
            return A[1]
        return None

    def first_ok(A, S, E):
        if A[0] == 's':
            return True
        if A[0] == 'z':
            return Vmask(A) in S
        if A[0] == 'm':
            return A[1] in S
        return bool(E[coeff_of(A)])

    def build_delta(A, Y0, Z0s, E, other):
        """CX source qubit lists for forming in A. other = other acc (excluded).
        Returns (ycx_qubits, zcx_qubits) or None if other needed but excluded."""
        ycx, zcx = [], []
        oc = coeff_of(other)
        if A[0] in ('y', 'Y'):
            s = coeff_of(A)
            if not E[s]:
                return None
            for j in range(77):
                if j == 76:
                    continue
                if E[j] ^ (1 if j == s else 0):
                    if oc is not None and oc == j:
                        return None
                    ycx.append(ysel_qubit(j) if j < 7 else yslot_qubits[j - 7])
        else:
            for j in range(77):
                if j == 76:
                    continue
                if E[j]:
                    if oc is not None and oc == j:
                        return None
                    ycx.append(ysel_qubit(j) if j < 7 else yslot_qubits[j - 7])
        # z part
        terms = set(Z0s)
        if A[0] in ('z', 'm'):
            vm = Vmask(A)
            if vm not in terms:
                return None
            terms = terms - {vm}
        for m in terms:
            if m in (1, 2, 4, 8):
                q = m.bit_length() - 1  # selection z qubit
                if other[0] == 'z' and other[1] == q:
                    return None
                zcx.append(q)
            else:
                if m not in live_slots:
                    return None
                q = live_slots[m]
                if other == ('m', m):
                    return None
                zcx.append(q)
        return ycx, zcx

    for order in [(0, 1), (1, 0)]:
        Sa = (S1, S2)[order[0]]
        Sb = (S1, S2)[order[1]]
        Ea = (E1, E2)[order[0]]
        Eb = (E1, E2)[order[1]]
        eca = (ec1, ec2)[order[0]]
        ecb = (ec1, ec2)[order[1]]
        for A1 in pool:
            if not first_ok(A1, Sa, Ea):
                continue
            for A2 in pool:
                if A2 == A1:
                    continue
                # second conditions
                if A2[0] == 's':
                    ok2 = True
                elif A2[0] == 'z':
                    ok2 = Vmask(A2) in Sb
                elif A2[0] == 'm':
                    ok2 = A2[1] in Sb
                else:
                    ok2 = bool(Eb[coeff_of(A2)])
                if not ok2:
                    continue
                d1 = build_delta(A1, None, Sa, Ea, A2)
                if d1 is None:
                    continue
                d2 = build_delta(A2, None, Sb, Eb, A1)
                if d2 is None:
                    continue
                (ycx1, zcx1), (ycx2, zcx2) = d1, d2
                return {'order': order, 'A1': A1, 'A2': A2,
                        'ycx1': ycx1, 'zcx1': zcx1, 'e1': eca,
                        'ycx2': ycx2, 'zcx2': zcx2, 'e2': ecb}
    return None


def ysel_qubit(j):
    return 4 + j


def acc_qubit(A, live_slots, yslot_qubits):
    if A[0] == 'z':
        return A[1]
    if A[0] == 'm':
        return live_slots[A[1]]
    if A[0] == 'y':
        return yslot_qubits[A[1]]
    if A[0] == 'Y':
        return 4 + A[1]
    return A[1]  # scratch qubit


# ---------------------------------------------------------------------------
# Circuit construction
# ---------------------------------------------------------------------------

def _z_qubit_for_bit(b):
    return b  # selection q0..q3


def _phase_cache_recipes(live):
    """Choose a valid parent pair for each nonlinear z monomial in `live`."""
    live = set(live)
    built = set()
    recipes = {}
    for m in sorted(live, key=lambda x: (x.bit_count(), x)):
        a = (m - 1) & m
        sub = None
        while a:
            b = m ^ a
            if a < b and ((a in LIN or a in built) and (b in LIN or b in built)):
                sub = (a, b)
                break
            a = (a - 1) & m
        if sub is None:
            raise ValueError(f'cannot build z monomial {m} from {sorted(live)}')
        recipes[m] = sub
        built.add(m)
    return recipes


def _best_phase_reuse_order(phases):
    """Order commuting phase groups to maximize reusable clean z caches.

    A cached mask can remain live across a boundary only with all nonlinear
    inputs from its original AND recipe. This computes the largest such closed
    intersection at each boundary and accounts for the old recipe of retained
    masks when considering later transitions.
    """
    from itertools import permutations

    recipes = [_phase_cache_recipes(ph['live']) for ph in phases]

    def simulate(order):
        if not order:
            return 0, [], []
        first = order[0]
        current = set(phases[first]['live'])
        current_recipes = dict(recipes[first])
        cost = len(current)
        retained_before = [set()]
        for index in order[1:]:
            new = set(phases[index]['live'])
            keep = current & new
            while True:
                remove = {m for m in keep
                          if any(parent not in LIN and parent not in keep
                                 for parent in current_recipes[m])}
                if not remove:
                    break
                keep -= remove
            cost += len(new - keep)
            next_recipes = {m: current_recipes[m] if m in keep else recipes[index][m]
                            for m in new}
            retained_before.append(keep)
            current, current_recipes = new, next_recipes
        return cost, list(order), retained_before

    best = min((simulate(order) for order in permutations(range(len(phases)))),
               key=lambda result: (result[0], result[1]))
    order, retained_before = best[1], best[2]
    return ([phases[i] for i in order],
            [recipes[i] for i in order], retained_before,
            {'phase_order': order, 'z_cache_computes': best[0]})


import os as _os
SEQ_P = tuple(int(x) for x in _os.environ.get("SEQ_P", "3,4").split(","))
SEQ_TL = float(_os.environ.get("SEQ_TL", "60"))


def _erase_recipe(m, cache_slots):
    """Any factorization m = a*b (a|b == m, proper sub-masks) whose parts are live now (MBU fix CZ(a,b) = (-1)^m)."""
    from seq_zplan import factorizations
    for a, b in factorizations(m):
        if all(x in LIN or (x in cache_slots and x != m) for x in (a, b)):
            return a, b
    raise RuntimeError(f'no live factorization to erase z mask {m}: live {sorted(cache_slots)}')


def affine_cx_sequence(rows):
    """CNOT sequence implementing the invertible GF(2) map z -> M z."""
    A = [[(int(rows[r]) >> col) & 1 for col in range(4)] for r in range(4)]
    reduce_ops = []
    for col in range(4):
        piv = next((r for r in range(col, 4) if A[r][col]), None)
        if piv is None:
            raise ValueError('z map is singular')
        if piv != col:
            # Three CNOTs swap two row values.
            reduce_ops.extend(((piv, col), (col, piv), (piv, col)))
            A[col], A[piv] = A[piv], A[col]
        for r in range(4):
            if r != col and A[r][col]:
                A[r] = [x ^ y for x, y in zip(A[r], A[col])]
                reduce_ops.append((col, r))
    if A != [[int(i == j) for j in range(4)] for i in range(4)]:
        raise AssertionError('GF(2) elimination failed')
    # The reduction sequence implements M^-1; reverse it for M.
    seq = list(reversed(reduce_ops))
    for z in range(16):
        got = z
        for control, target in seq:
            if (got >> control) & 1:
                got ^= 1 << target
        want = sum(((z & int(rows[r])).bit_count() & 1) << r for r in range(4))
        if got != want:
            raise AssertionError((rows, z, got, want, seq))
    return seq


def affine_value(z, rows, translation):
    return sum(((z & int(rows[r])).bit_count() & 1) << r for r in range(4)) ^ int(translation)


def affine_inverse_table(rows, translation):
    p = np.zeros(16, np.int64)
    seen = set()
    for z in range(16):
        zp = affine_value(z, rows, translation)
        if zp in seen:
            raise ValueError('z map is singular')
        seen.add(zp)
        p[zp] = z
    return p


def build_circuit(delta, Ay, az, By, bz, c, freeconst, z_affine=None):
    """Build the kickmix circuit. Returns (circuit, stats)."""
    t = len(Ay)
    need_list = [needed_monos(az[i], bz[i]) for i in range(t)]
    # residuum -> free functions F(y), G(z) per word bit
    P = product_table(Ay, az, By, bz)[:, :L]
    Pc = ((P.T.astype(np.int64) @ c.astype(np.int64)) & 1).astype(np.uint8)
    R = (delta ^ Pc).astype(np.uint8)
    Fys, Gzs = [], []
    for j in range(40):
        col = R[:, j]
        Fj = np.array([col[16 * y] for y in range(Y)], np.uint8)  # z = 0 column
        Gj = (col[:16] ^ col[0]).astype(np.uint8)                 # y = 0 row, const-free
        chk = np.array([Fj[y] ^ Gj[z] for y in range(Y) for z in range(16)],
                       np.uint8)[:L]
        assert np.array_equal(chk, col), j  # guaranteed by check_products
        Fys.append(Fj)
        Gzs.append(Gj)
    gmonos = set()
    for Gj in Gzs:
        gmonos |= (zsupport(Gj) - LIN - {0})
    # phase planning over product needs + G-mono coverage pseudo-needs
    needs_all = need_list + [{m} for m in sorted(gmonos)]
    # A multi-output product writes its AND into a clean ancilla, so its phase
    # must leave one of the eight z slots free. A one-bit product writes its
    # AND directly into its actual XOR output and may use all eight cache slots.
    item_caps = [8 for i in range(t)] + [8] * len(gmonos)  # df-mc: no clean target slot needed
    # Choose between the strict df-mc phase closure and the relaxed retained-
    # cache lifetime model. Both use the same mask factorization definition.
    if _os.environ.get('SEQ_RELAXED') == '1':
        from relaxed_zplan import solve_relaxed as solve_seq, factorizations
    else:
        from seq_zplan import solve_seq, factorizations
    best = None
    planner_results = []
    plan_in = _os.environ.get('PLAN_IN')
    if plan_in:   # reproducible rebuild from a saved phase plan
        import json as _json
        best = {'phases': _json.load(open(plan_in))['phases']}
    else:
        for P in SEQ_P:
            r = solve_seq(needs_all, P, cap=8, time_limit=SEQ_TL)
            if r is not None:
                planner_results.append({
                    'phases': int(P), 'computes': int(r['computes']),
                    'status': str(r.get('status', 'unknown')),
                    'bound': r.get('bound'), 'n_uniq': r.get('n_uniq'),
                })
                if best is None or r['computes'] < best['computes']:
                    best = r
    if best is None:
        raise RuntimeError('z-cache planner found no feasible phase schedule')
    seqS = [tuple(sorted(S, key=lambda m: (bin(m).count('1'), m))) for S in best['phases'] if S]
    for S in seqS:
        assert len(S) <= 8
    assert all(any(set(n) <= set(S) for S in seqS) for n in needs_all), 'plan does not cover all z needs'
    best_computes = int(best.get('computes', sum(
        len(set(seqS[i]) - (set(seqS[i - 1]) if i else set()))
        for i in range(len(seqS)))))
    if _os.environ.get('PLAN_OUT'):
        import json as _json
        _json.dump({'phases': [list(map(int, S)) for S in seqS],
                    'planner_results': planner_results,
                    'best_computes': best_computes,
                    'best_status': str(best.get('status', 'saved plan'))},
                   open(_os.environ['PLAN_OUT'], 'w'), indent=2)
    phases = [{'live': S, 'idxs': []} for S in seqS]
    for i in range(t):
        p = next(pi for pi, S in enumerate(seqS) if set(need_list[i]) <= set(S))
        phases[p]['idxs'].append(i)
    phase_recipes, retained_before = [], []
    for pi, S in enumerate(seqS):
        keep = (set(seqS[pi - 1]) & set(S)) if pi else set()
        retained_before.append(keep)
        rec = {}
        for m in S:
            if m in keep:
                continue
            ok = [ab for ab in factorizations(m) if all(x in LIN or x in S for x in ab)]
            assert ok, (pi, m, S)
            rec[m] = ok[0]
        phase_recipes.append(rec)
    n_z_and = sum(len(set(S) - retained_before[pi]) for pi, S in enumerate(seqS))
    reuse_stats = {'z_cache_computes': n_z_and, 'phase_order': list(range(len(seqS)))}
    # G-mono -> first phase containing it
    gphase = {}
    for m in gmonos:
        for pi, ph in enumerate(phases):
            if m in ph['live']:
                gphase[m] = pi
                break
        else:
            raise RuntimeError(f'G-monomial {m} live in no phase')

    bld = km.CircuitBuilder()
    sel = bld.create_quantum_register(NSEL, 'selection')
    words = [bld.create_quantum_register(NBROT, f'word_{j}') for j in range(NJ)]
    ws = bld.alloc_qubits(NY + 8)
    Q = {}  # global id -> builder qubit object

    def reg(i):
        return sel[i]

    zseq = []
    ztranslation = 0
    if z_affine is not None:
        rows, ztranslation = z_affine
        zseq = affine_cx_sequence(rows)
        for control, target in zseq:
            bld.cx(sel[control], sel[target])
        for bit in range(4):
            if (int(ztranslation) >> bit) & 1:
                bld.x(sel[bit])

    for i in range(NSEL):
        Q[i] = sel[i]
    for j in range(NJ):
        for b in range(NBROT):
            Q[NSEL + NJ * 0 + j * NBROT + b] = words[j][b]
    for i in range(NY + 8):
        Q[QW0 + i] = ws[i]
    yslot_q = [QW0 + i for i in range(NY)]

    def src_of(x):
        return Q[ysel_qubit(x)] if x < 7 else Q[QW0 + (x - 7)]

    n_ccx = 0
    # y-basis
    yrec = []  # (target, c1, c2) for uncompute
    for i, (a, b_) in enumerate(YBASIS):
        ca, cb = src_of(a), src_of(b_)
        bld.init_and(ca, cb, Q[QW0 + i])
        n_ccx += 1
        yrec.append((QW0 + i, ca, cb))
    # Cache masks stay live across adjacent commuting product groups when
    # possible. Each mask keeps the AND recipe under which it was created so
    # its MBU erasure remains valid even if a later phase chooses another DAG.
    cache_slots = {}
    cache_recipes = {}

    def z_parent_qubit(mask):
        if mask in LIN:
            return Q[_z_qubit_for_bit(mask.bit_length() - 1)]
        return Q[cache_slots[mask]]

    # phases
    for pi, ph in enumerate(phases):
        live = ph['live']
        keep = retained_before[pi]
        old = set(cache_slots)
        if not keep <= old:
            raise AssertionError(f'phase {pi}: retained mask not cached: {keep - old}')
        # Erase expired masks child-first so every original parent control is
        # still present when its dependent AND is measured and reset.
        dropping = old - keep
        for m in sorted(dropping, key=lambda x: (x.bit_count(), x), reverse=True):
            a, b = _erase_recipe(m, cache_slots)
            bld.del_and(z_parent_qubit(a), z_parent_qubit(b), Q[cache_slots[m]])
            del cache_slots[m]
            del cache_recipes[m]
        # Build only masks newly needed for this phase, reusing retained cache
        # values and any qubit slots released above.
        for m in sorted(set(live) - set(cache_slots), key=lambda x: (x.bit_count(), x)):
            a, b = phase_recipes[pi][m]
            free_slots = sorted(set(ZQ) - set(cache_slots.values()))
            if not free_slots:
                raise RuntimeError(f'phase {pi}: no free z slot to build {m}')
            q = free_slots[0]
            bld.init_and(z_parent_qubit(a), z_parent_qubit(b), Q[q])
            cache_slots[m] = q
            cache_recipes[m] = (a, b)
            n_ccx += 1
        if set(cache_slots) != set(live):
            raise AssertionError((pi, sorted(cache_slots), sorted(live)))
        slot_of = dict(cache_slots)
        free_z = sorted(set(ZQ) - set(cache_slots.values()))
        # products
        for i in ph['idxs']:
            fan = [NSEL + 8 * w + bb for w in range(5) for bb in range(8) if c[i, 8 * w + bb]]
            assert fan, i
            multi_output = len(fan) > 1
            scratch = free_z
            plan = plan_control(Ay[i], az[i], By[i], bz[i], slot_of, yslot_q, scratch)
            if plan is None:
                raise RuntimeError(f'k product {i}: no accumulator placement')
            q1 = Q[acc_qubit(plan['A1'], slot_of, yslot_q)]
            q2 = Q[acc_qubit(plan['A2'], slot_of, yslot_q)]
            if plan['e1']:
                bld.x(q1)
            for s in plan['ycx1'] + plan['zcx1']:
                bld.cx(Q[s], q1)
            if plan['e2']:
                bld.x(q2)
            for s in plan['ycx2'] + plan['zcx2']:
                bld.cx(Q[s], q2)
            if multi_output:
                # df-mc: in-place Toffoli on payload bit fan[0], fanned out by CX
                # conjugation: p_k ^= p_j ; p_j ^= q1 q2 ; p_k ^= p_j  =>  p_k ^= q1 q2
                # for ARBITRARY payload (exact unitary, no workspace target).
                for s in fan[1:]:
                    bld.cx(Q[fan[0]], Q[s])
                bld.ccx(q1, q2, Q[fan[0]])
                n_ccx += 1
                for s in fan[1:]:
                    bld.cx(Q[fan[0]], Q[s])
            else:
                bld.ccx(q1, q2, Q[fan[0]])
                n_ccx += 1
            for s in plan['ycx2'] + plan['zcx2']:
                bld.cx(Q[s], q2)
            if plan['e2']:
                bld.x(q2)
            for s in plan['ycx1'] + plan['zcx1']:
                bld.cx(Q[s], q1)
            if plan['e1']:
                bld.x(q1)
        # G-monomial free terms covered by this phase
        for j in range(40):
            Gj = Gzs[j]
            A = anf16(Gj)
            for m in sorted(gmonos):
                if gphase[m] == pi and A[m]:
                    wq = Q[NSEL + j]
                    bld.cx(Q[slot_of[m]], wq)
    # Erase the final live cache set child-first.
    for m in sorted(cache_slots, key=lambda x: (x.bit_count(), x), reverse=True):
        a, b = _erase_recipe(m, cache_slots)
        bld.del_and(z_parent_qubit(a), z_parent_qubit(b), Q[cache_slots[m]])
        del cache_slots[m]
        del cache_recipes[m]
    # end free writes: F(y) terms, G linears, freeconst
    for j in range(40):
        wq = Q[NSEL + j]
        E = yexpand(Fys[j] ^ (Fys[j][0]))
        if int(Fys[j][0]):
            bld.x(wq)
        for jj in range(77):
            if jj == 76:
                continue
            if E[jj]:
                bld.cx(Q[ysel_qubit(jj)] if jj < 7 else Q[QW0 + (jj - 7)], wq)
        A = anf16(Gzs[j])
        for b_ in range(4):
            if A[1 << b_]:
                bld.cx(Q[_z_qubit_for_bit(b_)], wq)
        if int(freeconst[j]):
            bld.x(wq)
    # uncompute y-basis (reverse)
    for (tgt, c1, c2) in reversed(yrec):
        bld.del_and(c1, c2, Q[tgt])
    if z_affine is not None:
        for bit in range(4):
            if (int(ztranslation) >> bit) & 1:
                bld.x(sel[bit])
        for control, target in reversed(zseq):
            bld.cx(sel[control], sel[target])
    circ = bld.finish_circuit()
    stats = {'t': t, 'infra': NY + n_z_and, 'n_ccx': n_ccx,
             'qubits': int(circ.num_qubits), 'n_phases': len(phases),
             'z_cache_computes': n_z_and, 'phase_order': reuse_stats['phase_order']}
    return circ, stats


# ---------------------------------------------------------------------------
# Exact self-check: GF(2) functional simulation over the full grid
# ---------------------------------------------------------------------------
# Tracks every qubit as a (1232,) bit function. HMR = reset (kickmix
# semantics); CZ = bit no-op. At every HMR, asserts the target holds EXACTLY
# ctrl1&ctrl2 (Gidney shape) -- this proves the phase fixup is correct on
# BOTH measurement branches. End asserts prove validity on every address.
# NOTE: padding cells a >= 1220 are don't-cares (checked only for a < 1220).

def verify_emitted(circuit, delta):
    lines = str(circuit).splitlines()
    nq = int(circuit.num_qubits)
    st = np.zeros((nq, Y * 16), np.uint8)
    grid = np.arange(Y * 16)
    for i in range(NSEL):
        st[i] = ((grid >> i) & 1).astype(np.uint8)
    and_inputs = {}  # target -> (c1, c2)
    n_ccx = 0
    pending = None  # df-mc: (target value, bit) of the last HMR; next line must be its CZ fix with an exact factorization
    for ln in lines:
        p = ln.split()
        if not p or p[0] in ('APPEND_TO_REGISTER', 'REGISTER'):
            continue
        op = p[0]
        if pending is not None:
            val, bit = pending
            assert op == 'CZ' and p[-2:] == ['if', bit], f'HMR not followed by its conditional CZ: {ln}'
            qa, qb = int(p[1][1:]), int(p[2][1:])
            assert np.array_equal(val, st[qa] & st[qb]), f'CZ fix {ln}: controls do not multiply to the erased AND'
            pending = None
            continue
        if op in ('PUSH_CONDITION', 'POP_CONDITION'):
            continue
        if op == 'Z_POW' or op.startswith('Z_POW'):
            raise AssertionError('Z_POW forbidden')
        args = [x for x in p[1:] if x.startswith('q')]
        qs = [int(x[1:]) for x in args]
        if op == 'X':
            st[qs[0]] ^= 1
        elif op == 'CX':
            st[qs[1]] ^= st[qs[0]]
        elif op == 'CCX':
            n_ccx += 1
            a, b_, t_ = qs
            if t_ in and_inputs and st[t_].any():
                pass
            st[t_] ^= st[a] & st[b_]
            if t_ >= QW0:
                and_inputs[t_] = (a, b_)
        elif op in ('R', 'HMR'):
            if op == 'HMR':
                c1, c2 = and_inputs.get(qs[0], (None, None))
                assert c1 is not None, f'HMR q{qs[0]} without recorded AND'
                pending = (st[qs[0]].copy(), p[2])
                del and_inputs[qs[0]]
            st[qs[0]] = 0
        elif op == 'CZ':
            pass  # phase fixup: bit no-op
        else:
            raise AssertionError(f'unexpected op {op}')
    assert pending is None, 'trailing HMR without CZ fix'
    assert not and_inputs, f'un-uncomputed ANDs: {sorted(and_inputs)}'
    for i in range(NSEL):
        assert np.array_equal(st[i], ((grid >> i) & 1).astype(np.uint8)), \
            f'selection q{i} changed'
    for q in range(QW0, nq):
        assert not st[q].any(), f'workspace q{q} not clean'
    got = np.stack([st[NSEL + j][:L] for j in range(40)], axis=1)
    assert np.array_equal(got, delta), 'word mismatch'
    regs = circuit.register_data
    assert sorted(regs['selection'].ids if hasattr(regs['selection'], 'ids') else
                  [q.id for q in regs['selection']]) == list(range(NSEL))
    return {'n_ccx': n_ccx, 'qubits': nq}


# ---------------------------------------------------------------------------
# Public API + CLI
# ---------------------------------------------------------------------------

def emit(k, decomposition_npz, out_kmb, words_path=None, z_rows=None,
         z_translation=0, plan_path=None, verbose=True):
    """Emit a valid angle_k circuit. Returns stats dict."""
    words = load_words(words_path) if words_path else load_words()
    delta = delta_bits(words, k)
    Ay, az, By, bz, c = load_decomp(decomposition_npz)
    Ay, az, By, bz, c, freeconst, rep = cleanup(Ay, az, By, bz, c)
    z_affine = None
    delta_build = delta
    if z_rows is not None:
        z_rows = tuple(map(int, z_rows))
        p = affine_inverse_table(z_rows, z_translation)
        # Compose every z truth table with z = M^-1(z' - b).
        az = np.stack([row[p] for row in az]).astype(np.uint8)
        bz = np.stack([row[p] for row in bz]).astype(np.uint8)
        # Check the wrapped products on the original valid address domain.
        phys_p = np.array([affine_value(z, z_rows, z_translation) for z in range(16)], np.int64)
        az_phys = np.stack([row[phys_p] for row in az]).astype(np.uint8)
        bz_phys = np.stack([row[phys_p] for row in bz]).astype(np.uint8)
        if not bool(check_products(delta, Ay, az_phys, By, bz_phys, c)):
            raise ValueError(f'k={k}: affine decomposition INVALID for this submission.npz')
        # Recover the original free F(y)+G(z) residual, then transform G to z'
        # and choose its induced full-grid completion for the internal emitter.
        P = product_table(Ay, az_phys, By, bz_phys)[:, :L]
        Pc = ((P.T.astype(np.int64) @ c.astype(np.int64)) & 1).astype(np.uint8)
        R = delta ^ Pc
        Fy = np.zeros((Y, 40), np.uint8)
        Gz = np.zeros((16, 40), np.uint8)
        for j in range(40):
            col = R[:, j]
            Fy[:, j] = np.array([col[16 * y] for y in range(Y)], np.uint8)
            Gz[:, j] = col[:16] ^ col[0]
            chk = np.array([Fy[y, j] ^ Gz[z, j] for y in range(Y) for z in range(16)], np.uint8)[:L]
            if not np.array_equal(chk, col):
                raise ValueError(f'k={k}: original residual is not separable at output bit {j}')
        Gzp = Gz[p]
        Pp = product_table(Ay, az, By, bz)
        Ppc = ((Pp.T.astype(np.int64) @ c.astype(np.int64)) & 1).astype(np.uint8)
        full = Ppc ^ (np.repeat(Fy, 16, axis=0)) ^ np.tile(Gzp, (Y, 1))
        delta_build = full[:L]
        if freeconst.any():
            raise ValueError('affine emitter expects no folded constant products')
        z_affine = (z_rows, int(z_translation))
    elif not bool(check_products(delta, Ay, az, By, bz, c)):
        raise ValueError(f'k={k}: decomposition INVALID for this submission.npz')
    if plan_path:
        _os.environ['PLAN_IN'] = str(plan_path)
    circ, stats = build_circuit(delta_build, Ay, az, By, bz, c, freeconst, z_affine=z_affine)
    v = verify_emitted(circ, delta)
    assert v['n_ccx'] == stats['n_ccx'] == stats['infra'] + stats['t'], \
        (v, stats)
    assert v['qubits'] == stats['qubits'] <= 128
    circ.to_file(out_kmb, format='kmb')
    stats.update({'k': k, 'cleanup': rep, 'out': str(out_kmb)})
    if verbose:
        print(f"k={k} t={stats['t']} infra={stats['infra']} "
              f"ccx={stats['n_ccx']} qubits={stats['qubits']} "
              f"phases={stats['n_phases']} cleanup={rep} -> {out_kmb}",
              flush=True)
    return stats


def main():
    ap = argparse.ArgumentParser(description='Emit a valid angle_k .kmb circuit.')
    ap.add_argument('k', type=int)
    ap.add_argument('decomposition_npz')
    ap.add_argument('out_kmb')
    ap.add_argument('--words', default=None)
    ap.add_argument('--z-rows', default=None, help='four row masks, comma-separated')
    ap.add_argument('--z-translation', type=int, default=0)
    ap.add_argument('--plan', default=None)
    args = ap.parse_args()
    rows = None if args.z_rows is None else tuple(int(x, 0) for x in args.z_rows.split(','))
    emit(args.k, args.decomposition_npz, args.out_kmb, args.words, rows,
         args.z_translation, args.plan)


if __name__ == '__main__':
    main()

