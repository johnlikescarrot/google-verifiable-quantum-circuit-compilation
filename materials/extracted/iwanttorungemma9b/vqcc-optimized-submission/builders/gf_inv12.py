"""Composite-field GF(2^12) inverse as an init/del (MBUC) pair.

GF(2^12) is viewed as GF(2^6)[y] / (y^2 + y + nu).  In tower coordinates an
element is b + a*y (a, b in GF(2^6)); its inverse is d + c*y with
    Delta = nu*a^2 + a*b + b^2,  d = (a + b)/Delta,  c = a/Delta
(Delta is the norm, zero iff the element is zero; inverse of 0 is 0, matching
kickmix's convention).  Basis changes are GF(2)-linear (Clifford) networks.
Forward cost: 3 GF(2^6) muls + 1 GF(2^6) inverse; the del path is free of
Toffoli-like gates (del_* primitives and Clifford networks only).  The
GF(2^6) inverse is itself a GF((2^3)^2) tower (3 GF(2^3) muls + 1 GF(2^3)
inverse = 28 Toffolis vs 63 for the built-in), so the GF(2^12) inverse
costs 91 Toffolis in total.
"""
from __future__ import annotations

import kickmix as km

from gf_mul12 import TERMS3, TERMS6, ixor_gf_mul_terms

GF12 = km.GF2Field(12)
GF6 = km.GF2Field(6)


def _trace6(z: int) -> int:
    acc, cur = 0, z
    for _ in range(6):
        acc = GF6.add(acc, cur)
        cur = GF6.mul(cur, cur)
    return acc


def _find_nu() -> int:
    for nu in range(1, 64):
        if _trace6(nu) == 1:
            return nu
    raise AssertionError('no nu with trace 1')


NU = _find_nu()


def _t_add(p, q):
    return (GF6.add(p[0], q[0]), GF6.add(p[1], q[1]))


def _t_mul(p, q):
    (b1, a1), (b2, a2) = p, q
    const = GF6.add(GF6.mul(b1, b2), GF6.mul(NU, GF6.mul(a1, a2)))
    ycoef = GF6.add(GF6.add(GF6.mul(a1, b2), GF6.mul(b1, a2)), GF6.mul(a1, a2))
    return (const, ycoef)


def _t_pow(p, e: int):
    result = (1, 0)
    base = p
    while e:
        if e & 1:
            result = _t_mul(result, base)
        base = _t_mul(base, base)
        e >>= 1
    return result


def _find_beta():
    one = (1, 0)
    for b in range(64):
        for a in range(64):
            beta = (b, a)
            val = _t_pow(beta, 12)
            for e in (6, 4, 1):
                val = _t_add(val, _t_pow(beta, e))
            val = _t_add(val, one)
            if val == (0, 0) and beta != (0, 0):
                return beta
    raise AssertionError('no root of the GF12 modulus in the tower')


BETA = _find_beta()


def _matrix_from_images(images: list[int], in_bits: int, out_bits: int | None = None) -> list[int]:
    """Rows (output-bit masks over input bits) for the linear map with the
    given images of the basis elements (images[i] = map(e_i) as an int)."""
    if out_bits is None:
        out_bits = max((im.bit_length() for im in images), default=0)
    rows = []
    for j in range(out_bits):
        mask = 0
        for i, im in enumerate(images):
            if (im >> j) & 1:
                mask |= 1 << i
        rows.append(mask)
    return rows


def _invert_matrix(rows: list[int], n: int) -> list[int]:
    """Inverts an n x n GF(2) matrix given as output rows over input bits."""
    # Build augmented matrix as columns: we solve via Gaussian elimination on
    # the n x n system represented by input->output bit matrix M[j][i].
    M = [[(rows[j] >> i) & 1 for i in range(n)] for j in range(n)]
    inv = [[1 if i == j else 0 for i in range(n)] for j in range(n)]
    for col in range(n):
        piv = next(r for r in range(col, n) if M[r][col])
        M[col], M[piv] = M[piv], M[col]
        inv[col], inv[piv] = inv[piv], inv[col]
        for r in range(n):
            if r != col and M[r][col]:
                M[r] = [x ^ y for x, y in zip(M[r], M[col])]
                inv[r] = [x ^ y for x, y in zip(inv[r], inv[col])]
    return [sum(inv[j][i] << i for i in range(n)) for j in range(n)]


def _iso_matrix() -> list[int]:
    images = []
    beta_pow = (1, 0)
    for _i in range(12):
        b, a = beta_pow
        images.append(b | (a << 6))
        beta_pow = _t_mul(beta_pow, BETA)
    return _matrix_from_images(images, 12, 12)


ISO = _iso_matrix()          # kickmix bits -> tower bits (b low, a high)
ISO_INV = _invert_matrix(ISO, 12)
_SQNU = _matrix_from_images([GF6.mul(GF6.square(1 << i), NU) for i in range(6)], 6)
_SQ = _matrix_from_images([GF6.square(1 << i) for i in range(6)], 6)


def tower_inverse_classical(x: int) -> int:
    """Reference: GF12.invert through tower coordinates (for tests)."""
    vec = 0
    for j, row in enumerate(ISO):
        if bin(row & x).count('1') & 1:
            vec |= 1 << j
    b, a = vec & 63, (vec >> 6) & 63
    if a == 0 and b == 0:
        return 0
    delta = GF6.add(GF6.add(GF6.mul(NU, GF6.square(a)), GF6.mul(a, b)), GF6.square(b))
    dinv = GF6.invert(delta)
    d = GF6.mul(GF6.add(a, b), dinv)
    c = GF6.mul(a, dinv)
    out_tower = d | (c << 6)
    out = 0
    for j, row in enumerate(ISO_INV):
        if bin(row & out_tower).count('1') & 1:
            out |= 1 << j
    return out


def _apply_linear(builder, rows: list[int], src, dst) -> None:
    """dst ^= M * src for the GF(2) matrix M given by output rows."""
    for j, row in enumerate(rows):
        sources = [src[i] for i in range(len(src)) if (row >> i) & 1]
        if sources:
            builder.cx(km.array(sources), dst[j])


def _inplace_ops(rows: list[int]) -> list[tuple]:
    """Row ops transforming a register in place by the matrix `rows`.

    Gauss-Jordan on the inverse matrix gives a sequence of row swaps and
    row additions (SWAP / CNOT gates, all Clifford) whose net effect on the
    register vector is multiplication by `rows`.
    """
    n = len(rows)
    # Inverse of `rows` (rows are output bitmasks over input bits).
    aug = [row | (1 << (n + j)) for j, row in enumerate(rows)]
    for col in range(n):
        piv = next(r for r in range(col, n) if (aug[r] >> col) & 1)
        aug[col], aug[piv] = aug[piv], aug[col]
        for r in range(n):
            if r != col and ((aug[r] >> col) & 1):
                aug[r] ^= aug[col]
    inv = [(aug[j] >> n) & ((1 << n) - 1) for j in range(n)]
    a = inv[:]
    ops = []
    for col in range(n):
        piv = next(r for r in range(col, n) if (a[r] >> col) & 1)
        if piv != col:
            a[col], a[piv] = a[piv], a[col]
            ops.append(('swap', col, piv))
        for r in range(n):
            if r != col and ((a[r] >> col) & 1):
                a[r] ^= a[col]
                ops.append(('add', r, col))
    return ops


def _apply_linear_inplace(builder, rows: list[int], reg) -> None:
    """reg := M * reg in place (Clifford SWAP/CNOT network only)."""
    for op in _inplace_ops(rows):
        if op[0] == 'swap':
            builder.swap(km.array([reg[op[1]]]), km.array([reg[op[2]]]))
        else:
            builder.cx(reg[op[2]], reg[op[1]])


# --- GF(2^6) inverse as GF((2^3)^2) tower (28 Toffolis vs 63 built-in) ---

GF3 = km.GF2Field(3)


def _trace3(z: int) -> int:
    acc, cur = 0, z
    for _ in range(3):
        acc = GF3.add(acc, cur)
        cur = GF3.mul(cur, cur)
    return acc


def _find_nu3() -> int:
    for nu in range(1, 8):
        if _trace3(nu) == 1:
            return nu
    raise AssertionError('no nu3 with trace 1')


NU3 = _find_nu3()


def _t3_add(p, q):
    return (GF3.add(p[0], q[0]), GF3.add(p[1], q[1]))


def _t3_mul(p, q):
    (b1, a1), (b2, a2) = p, q
    const = GF3.add(GF3.mul(b1, b2), GF3.mul(NU3, GF3.mul(a1, a2)))
    ycoef = GF3.add(GF3.add(GF3.mul(a1, b2), GF3.mul(b1, a2)), GF3.mul(a1, a2))
    return (const, ycoef)


def _t3_pow(p, e: int):
    result = (1, 0)
    base = p
    while e:
        if e & 1:
            result = _t3_mul(result, base)
        base = _t3_mul(base, base)
        e >>= 1
    return result


def _find_beta6():
    for b in range(8):
        for a in range(8):
            beta = (b, a)
            val = _t3_add(_t3_add(_t3_pow(beta, 6), beta), (1, 0))
            if val == (0, 0) and beta != (0, 0):
                return beta
    raise AssertionError('no root of the GF6 modulus in the tower')


BETA6 = _find_beta6()


def _iso6_matrix() -> list[int]:
    images = []
    beta_pow = (1, 0)
    for _i in range(6):
        b, a = beta_pow
        images.append(b | (a << 3))
        beta_pow = _t3_mul(beta_pow, BETA6)
    return _matrix_from_images(images, 6, 6)


ISO6 = _iso6_matrix()
ISO6_INV = _invert_matrix(ISO6, 6)
_SQNU3 = _matrix_from_images([GF3.mul(GF3.square(1 << i), NU3) for i in range(3)], 3)
_SQ3 = _matrix_from_images([GF3.square(1 << i) for i in range(3)], 3)


def tower_inverse6_classical(x: int) -> int:
    """Reference: GF6.invert through the GF((2^3)^2) tower (for tests)."""
    vec = 0
    for j, row in enumerate(ISO6):
        if bin(row & x).count('1') & 1:
            vec |= 1 << j
    b, a = vec & 7, (vec >> 3) & 7
    if a == 0 and b == 0:
        return 0
    delta = GF3.add(GF3.add(GF3.mul(NU3, GF3.square(a)), GF3.mul(a, b)), GF3.square(b))
    dinv = GF3.invert(delta)
    d = GF3.mul(GF3.add(a, b), dinv)
    c = GF3.mul(a, dinv)
    out_tower = d | (c << 3)
    out = 0
    for j, row in enumerate(ISO6_INV):
        if bin(row & out_tower).count('1') & 1:
            out |= 1 << j
    return out


def init_inv6(builder, inp, target):
    """target := inp^{-1} in GF(2^6) (0 maps to 0).  Returns scaffold tuple.

    `inp` is transformed into tower coordinates in place (restored by
    del_inv6), saving the separate coordinate-copy register.
    """
    _apply_linear_inplace(builder, ISO6, inp)
    W = inp
    a, b = W[3:6], W[0:3]
    t1 = builder.alloc_qubits(3)
    t2 = builder.alloc_qubits(3)
    _apply_linear(builder, _SQNU3, a, t1)
    _apply_linear(builder, _SQ3, b, t2)
    D = builder.alloc_qubits(3)
    ixor_gf_mul_terms(builder, a, b, D, TERMS3)
    builder.cx(t1, D)
    builder.cx(t2, D)
    _apply_linear(builder, _SQNU3, a, t1)
    _apply_linear(builder, _SQ3, b, t2)
    builder.free(t1)
    builder.free(t2)
    Dinv, scaf3 = builder.init_gf2_inverse_with_scaffold(D, field=GF3)
    O = builder.alloc_qubits(6)
    ixor_gf_mul_terms(builder, a, Dinv, O[3:6], TERMS3)
    builder.cx(b, a)  # a := a + b (the t3 sum, in place)
    ixor_gf_mul_terms(builder, a, Dinv, O[0:3], TERMS3)
    builder.cx(b, a)  # restore a
    _apply_linear(builder, ISO6_INV, O, target)
    return (D, Dinv, scaf3, O)


def del_inv6(builder, inp, target, scaffold) -> None:
    """Clears a target/scaffold created by init_inv6 (inputs unchanged)."""
    D, Dinv, scaf3, O = scaffold
    W = inp
    a, b = W[3:6], W[0:3]
    _apply_linear(builder, ISO6_INV, O, target)
    builder.cx(b, a)
    builder.del_gf2_mul(a, Dinv, target=O[0:3], field=GF3)
    builder.cx(b, a)
    builder.del_gf2_mul(a, Dinv, target=O[3:6], field=GF3)
    builder.del_gf2_inverse_with_scaffold(D, target=Dinv, scaffold=scaf3, field=GF3)
    t1 = builder.alloc_qubits(3)
    t2 = builder.alloc_qubits(3)
    _apply_linear(builder, _SQNU3, a, t1)
    _apply_linear(builder, _SQ3, b, t2)
    builder.cx(t1, D)
    builder.cx(t2, D)
    _apply_linear(builder, _SQNU3, a, t1)
    _apply_linear(builder, _SQ3, b, t2)
    builder.free(t1)
    builder.free(t2)
    builder.del_gf2_mul(a, b, target=D, field=GF3)
    _apply_linear_inplace(builder, ISO6_INV, inp)


def init_inv12(builder, inp, target):
    """target := inp^{-1} in GF(2^12) (0 maps to 0).  Returns scaffold tuple.

    `inp` is transformed into tower coordinates in place (restored by
    del_inv12), saving the separate coordinate-copy register.
    """
    _apply_linear_inplace(builder, ISO, inp)
    W = inp
    a, b = W[6:12], W[0:6]
    t1 = builder.alloc_qubits(6)
    t2 = builder.alloc_qubits(6)
    _apply_linear(builder, _SQNU, a, t1)
    _apply_linear(builder, _SQ, b, t2)
    D = builder.alloc_qubits(6)
    ixor_gf_mul_terms(builder, a, b, D, TERMS6)
    builder.cx(t1, D)
    builder.cx(t2, D)
    _apply_linear(builder, _SQNU, a, t1)
    _apply_linear(builder, _SQ, b, t2)
    builder.free(t1)
    builder.free(t2)
    Dinv = builder.alloc_qubits(6)
    scaf6 = init_inv6(builder, D, Dinv)
    O = builder.alloc_qubits(12)
    ixor_gf_mul_terms(builder, a, Dinv, O[6:12], TERMS6)
    builder.cx(b, a)  # a := a + b (the t3 sum, in place)
    ixor_gf_mul_terms(builder, a, Dinv, O[0:6], TERMS6)
    builder.cx(b, a)  # restore a
    _apply_linear(builder, ISO_INV, O, target)
    return (D, Dinv, scaf6, O)


def del_inv12(builder, inp, target, scaffold) -> None:
    """Clears a target/scaffold created by init_inv12 (inputs unchanged)."""
    D, Dinv, scaf6, O = scaffold
    W = inp
    a, b = W[6:12], W[0:6]
    _apply_linear(builder, ISO_INV, O, target)
    builder.cx(b, a)
    builder.del_gf2_mul(a, Dinv, target=O[0:6], field=GF6)
    builder.cx(b, a)
    builder.del_gf2_mul(a, Dinv, target=O[6:12], field=GF6)
    del_inv6(builder, D, Dinv, scaf6)
    t1 = builder.alloc_qubits(6)
    t2 = builder.alloc_qubits(6)
    _apply_linear(builder, _SQNU, a, t1)
    _apply_linear(builder, _SQ, b, t2)
    builder.cx(t1, D)
    builder.cx(t2, D)
    _apply_linear(builder, _SQNU, a, t1)
    _apply_linear(builder, _SQ, b, t2)
    builder.free(t1)
    builder.free(t2)
    builder.del_gf2_mul(a, b, target=D, field=GF6)
    _apply_linear_inplace(builder, ISO_INV, inp)


def free_scaffold(builder, scaffold) -> None:
    for reg in scaffold:
        if isinstance(reg, tuple):
            free_scaffold(builder, reg)
        else:
            builder.free(reg)
