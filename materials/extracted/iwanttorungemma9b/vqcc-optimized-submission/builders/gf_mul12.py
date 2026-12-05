"""GF(2^12) multiplication via a 3-way Karatsuba bilinear circuit.

The product is generated classically as XORs of bilinear products of linear
forms (54 distinct products for 12-bit operands, vs the 63/75 Toffoli-like
gates kickmix charges for its plain/controlled ``ixor_gf2_mul``).  Each
product is an ``init_and`` (1 Toffoli) whose result is fanned out by CNOTs;
the ``del_and`` cleanup is measurement-based and Toffoli-free, following the
measurement-based-cleanup pattern used throughout this project.  With a
control, the product is first materialised in a fresh register, copied with
12 CCXs, and erased with the Toffoli-free `del_gf2_mul`.
"""
from __future__ import annotations

import kickmix as km

GF12 = km.GF2Field(12)
_MOD_LOW_BITS = [e for e in range(12) if (GF12.modulus >> e) & 1]


def _poly_xor(*polys):
    out = [set() for _ in range(max(len(p) for p in polys))]
    for poly in polys:
        for i, s in enumerate(poly):
            out[i] ^= s
    return out


def _mul_poly_paired(pa, pb):
    """Karatsuba convolution tracking masks for two distinct operands."""
    n = len(pa)
    if n == 1:
        return [{(pa[0], pb[0])}]
    h = (n + 1) // 2
    lo_a, hi_a = pa[:h], pa[h:]
    lo_b, hi_b = pb[:h], pb[h:]
    p_lo = _mul_poly_paired(lo_a, lo_b)
    p_hi = _mul_poly_paired(hi_a, hi_b)
    sum_a = [lo_a[i] ^ (hi_a[i] if i < len(hi_a) else 0) for i in range(h)]
    sum_b = [lo_b[i] ^ (hi_b[i] if i < len(hi_b) else 0) for i in range(h)]
    p_mid = _mul_poly_paired(sum_a, sum_b)
    cross = []
    for i in range(len(p_mid)):
        s = set(p_mid[i])
        if i < len(p_lo):
            s ^= p_lo[i]
        if i < len(p_hi):
            s ^= p_hi[i]
        cross.append(s)
    out = [set() for _ in range(2 * n - 1)]
    for poly, off in ((p_lo, 0), (cross, h), (p_hi, 2 * h)):
        for i, s in enumerate(poly):
            out[off + i] ^= s
    return out


def _chunk_mul(pa, pb):
    return _mul_poly_paired(pa, pb)


def _generate_terms_for(degree, modulus, chunk):
    """Bilinear terms for GF(2^degree) mul via 3-way Karatsuba over chunks."""
    a = [1 << i for i in range(degree)]
    b = [1 << i for i in range(degree)]
    ac = [a[i:i + chunk] for i in range(0, degree, chunk)]
    bc = [b[i:i + chunk] for i in range(0, degree, chunk)]
    d = [_chunk_mul(ac[i], bc[i]) for i in range(3)]
    s = {}
    for i, j in ((0, 1), (0, 2), (1, 2)):
        sa = [ac[i][k] ^ ac[j][k] for k in range(chunk)]
        sb = [bc[i][k] ^ bc[j][k] for k in range(chunk)]
        s[(i, j)] = _chunk_mul(sa, sb)
    r = [
        d[0],
        _poly_xor(s[(0, 1)], d[0], d[1]),
        _poly_xor(s[(0, 2)], d[0], d[2], d[1]),
        _poly_xor(s[(1, 2)], d[1], d[2]),
        d[2],
    ]
    raw = [set() for _ in range(2 * degree - 1)]
    for ri, poly in enumerate(r):
        for i, terms in enumerate(poly):
            raw[ri * chunk + i] ^= terms
    low_bits = [e for e in range(degree) if (modulus >> e) & 1]
    for k in range(len(raw) - 1, degree - 1, -1):
        if raw[k]:
            for e in low_bits:
                raw[k - degree + e] ^= raw[k]
            raw[k] = set()
    term_bits = {}
    for bit in range(degree):
        for term in raw[bit]:
            term_bits.setdefault(term, []).append(bit)
    return sorted((term, tuple(bits)) for term, bits in term_bits.items())


def _generate_terms():
    a = [1 << i for i in range(12)]
    b = [1 << i for i in range(12)]
    ac = [a[i:i + 4] for i in range(0, 12, 4)]
    bc = [b[i:i + 4] for i in range(0, 12, 4)]
    d = [_chunk_mul(ac[i], bc[i]) for i in range(3)]
    s = {}
    for i, j in ((0, 1), (0, 2), (1, 2)):
        sa = [ac[i][k] ^ ac[j][k] for k in range(4)]
        sb = [bc[i][k] ^ bc[j][k] for k in range(4)]
        s[(i, j)] = _chunk_mul(sa, sb)
    r = [
        d[0],
        _poly_xor(s[(0, 1)], d[0], d[1]),
        _poly_xor(s[(0, 2)], d[0], d[2], d[1]),
        _poly_xor(s[(1, 2)], d[1], d[2]),
        d[2],
    ]
    raw = [set() for _ in range(23)]
    for ri, poly in enumerate(r):
        for i, terms in enumerate(poly):
            raw[ri * 4 + i] ^= terms
    # Reduce modulo the GF(2^12) modulus (x^12 == low part).
    for k in range(len(raw) - 1, 11, -1):
        if raw[k]:
            for e in _MOD_LOW_BITS:
                raw[k - 12 + e] ^= raw[k]
            raw[k] = set()
    term_bits = {}
    for bit in range(12):
        for term in raw[bit]:
            term_bits.setdefault(term, []).append(bit)
    return sorted((term, tuple(bits)) for term, bits in term_bits.items())


TERMS = _generate_terms()
GF6 = km.GF2Field(6)
TERMS6 = _generate_terms_for(6, GF6.modulus, 2)
# GF(2^3) mul in 6 bilinear products (Chudnovsky: 3 rational points + one
# degree-2 place), derived and verified exhaustively in the test suite.
TERMS3 = [((0b001, 0b001), (1,)), ((0b100, 0b100), (2,)),
          ((0b111, 0b111), (0, 2)), ((0b101, 0b101), (0,)),
          ((0b110, 0b110), (1, 2)), ((0b011, 0b011), (0, 1, 2))]


def ixor_gf_mul_terms(builder, reg_a, reg_b, target, terms) -> None:
    """``target ^= reg_a * reg_b`` via generated bilinear terms."""
    for term, bits in terms:
        _emit_term(builder, reg_a, reg_b, term, [target[i] for i in bits])


def gf12_mul_classical_terms(a_val: int, b_val: int) -> int:
    """Evaluate the generated bilinear circuit classically (for tests)."""
    out = 0
    for (mask_a, mask_b), bits in TERMS:
        pa = bin(mask_a & a_val).count('1') & 1
        pb = bin(mask_b & b_val).count('1') & 1
        if pa & pb:
            for bit in bits:
                out ^= 1 << bit
    return out


def _sources(reg, mask):
    return [reg[i] for i in range(len(reg)) if (mask >> i) & 1]


def _emit_term(builder, reg_a, reg_b, term, targets):
    mask_a, mask_b = term
    ua = builder.alloc_qubits(1)[0]
    ub = builder.alloc_qubits(1)[0]
    p = builder.alloc_qubits(1)[0]
    src_a = _sources(reg_a, mask_a)
    src_b = _sources(reg_b, mask_b)
    if src_a:
        builder.cx(km.array(src_a), ua)
    if src_b:
        builder.cx(km.array(src_b), ub)
    builder.init_and(ua, ub, p)
    for t in targets:
        builder.cx(p, t)
    builder.del_and(ua, ub, p)
    if src_b:
        builder.cx(km.array(src_b), ub)
    if src_a:
        builder.cx(km.array(src_a), ua)
    builder.free(p)
    builder.free(ub)
    builder.free(ua)


def ixor_gf12_mul(builder, reg_a, reg_b, target, control=None) -> None:
    """``target ^= reg_a * reg_b`` in GF(2^12), optionally controlled."""
    if control is None:
        for term, bits in TERMS:
            _emit_term(builder, reg_a, reg_b, term, [target[i] for i in bits])
        return
    prod = builder.alloc_qubits(12)
    for term, bits in TERMS:
        _emit_term(builder, reg_a, reg_b, term, [prod[i] for i in bits])
    for i in range(12):
        builder.ccx(control, prod[i], target[i])
    builder.del_gf2_mul(reg_a, reg_b, target=prod, field=GF12)
    builder.free(prod)
