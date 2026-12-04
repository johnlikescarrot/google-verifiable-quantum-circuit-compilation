#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""DQI Lane B — Wave-1 Structural & Algebraic Upgrades (`d70_laneB_v1`, Q = 890):

  - `70B1` (`-3,456` raw/post/mean T): Symmetric `first3` Three-Head Bulk Polynomial Shear
    + F_2-Subspace `B(3) = B(0) ^ B(1) ^ B(2)` Uncompute (`2,052` T/call x 2 + 90 x `99`-T
    `single_query` vs 90 x `183`-T `pair_query` across all 15 repeated places).
  - `70B2` (`-30` raw/post/mean T): `GF(8)` Live-Numerator Quotient Child Recovery
    (`76` T @ `13` helpers vs `78` T across all 15 `phase_quotients12` calls).
  - `70B3` (`-14` raw/post/mean T): Packet-Closing 1-Bit `GF(4096)` Norm Handoff (`v*` in
    `kernel(12)`) across `scaled_product` into `69I` (`230 -> 229` raw T across 14 `k=2`
    packet closings, preserving `69I`'s 3-bit `GF(64)` inverse-graph erasure).

Combined net gain over `d69_az_v2.kmb`: `-3,500` static & mean Toffolis at unchanged `Q = 890` (`return_Q = 840`).
"""
from __future__ import annotations
from collections import Counter
from contextlib import contextmanager
from functools import cache
from itertools import combinations, permutations
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import kickmix as km


def _unwrap_builder(builder):
    rb = builder
    while hasattr(rb, "builder"):
        rb = rb.builder
    return rb


def _free_helpers(builder, default_max: int = 890) -> int:
    from gauge_park_lender import GaugeLender
    from no_loan_axis_middle import NoLoanGaugeLender

    rb = _unwrap_builder(builder)
    max_q = default_max
    for attr in ("max_qubits", "_max_qubits"):
        mq = getattr(rb, attr, None)
        if callable(mq):
            mq = mq()
        if isinstance(mq, int) and 0 < mq <= 1024:
            max_q = mq
            break
    else:
        if hasattr(rb, "b"):
            mq3 = getattr(rb.b, "_max_qubits", None)
            if isinstance(mq3, int) and 0 < mq3 <= 1024:
                max_q = mq3
    loan_bonus = 1 if (
        isinstance(builder, GaugeLender)
        and not isinstance(builder, NoLoanGaugeLender)
        and builder.enabled
        and builder.idle
    ) else 0
    return (max_q - rb.num_allocated_qubits) + loan_bonus


# ============================================================================
# 1. Part 70B1: Symmetric `first3` Three-Head Bulk Shear + B(3) Subspace Uncompute
# ============================================================================
F12 = km.GF2Field(12)
SITES_15 = tuple(range(3, 18))


def _xor_ints(values):
    out = 0
    for v in values:
        out ^= v
    return out


def _fmul24(a: int, b: int) -> int:
    a0, a1 = a & 4095, a >> 12
    b0, b1 = b & 4095, b >> 12
    lo = F12.mul(a0, b0)
    hi = F12.mul(a1, b1)
    return (lo ^ F12.mul(2048, hi)) | ((F12.mul(a0 ^ a1, b0 ^ b1) ^ lo) << 12)


def _kscale24(a: int, s: int) -> int:
    return F12.mul(a & 4095, s) | (F12.mul(a >> 12, s) << 12)


def _ksq24(a: int) -> int:
    return _fmul24(a, a)


def _polmul12(a, b):
    res = [0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            res[i + j] ^= F12.mul(x, y)
    return res


def _poly_at12(p, x: int) -> int:
    out = 0
    for c in reversed(p):
        out = F12.mul(out, x) ^ c
    return out


def _node12(i: int) -> int:
    return 2048 ^ F12.mul(2 * i, 2 * i) ^ (2 * i)


_QUADS_F3 = tuple([_node12(i), 1, 1] for i in range(3))
_TAIL_F3 = (
    _polmul12(_QUADS_F3[0], _polmul12(_QUADS_F3[1], _QUADS_F3[2])),
    _polmul12(_QUADS_F3[1], _QUADS_F3[2]),
    _QUADS_F3[2],
)


def _g_poly(j: int, head):
    raw = _polmul12(_TAIL_F3[j], head)
    return [F12.pow(coef, 2048) for coef in raw[1::2]]


def _lagrange_coeffs12(xs, beta: int):
    out = []
    for j, x in enumerate(xs):
        w = 1
        for i, y in enumerate(xs):
            if i != j:
                w = F12.mul(w, F12.mul(beta ^ y, F12.invert(x ^ y)))
        out.append(w)
    return out


@cache
def _qscale_target(target: int) -> int:
    return F12.mul(
        F12.mul(_node12(0) ^ _node12(target), _node12(1) ^ _node12(target)),
        _node12(2) ^ _node12(target),
    )


def _rows_from_cols(columns, n: int):
    return tuple(sum(((c >> i) & 1) << j for j, c in enumerate(columns)) for i in range(n))


def _pull_mask(row, mask: int) -> int:
    return _xor_ints(x for j, x in enumerate(row) if (mask >> j) & 1)


@cache
def _headforms(j: int, beta: int):
    axes = [1 << i for i in range(24)]
    p = _rows_from_cols([_poly_at12((x & 4095, x >> 12), beta) for x in axes], 12)
    g = _rows_from_cols([_poly_at12(_g_poly(j, (x & 4095, x >> 12)), beta) for x in axes], 12)
    return p, g


@cache
def _lin2_scaled(a, scale: int):
    return _rows_from_cols(
        [F12.mul(scale, _xor_ints((1 << k) for k, row in enumerate(a) if (row >> j) & 1)) for j in range(24)],
        12,
    )


@cache
def _a_parts(beta: int):
    p0, g0 = _headforms(0, beta)
    _, g2 = _headforms(2, beta)
    q = _poly_at12(_QUADS_F3[0], beta)
    return p0, g0, _lin2_scaled(g2, q)


@cache
def _f3_grid():
    from field_tensor import invert_field_matrix

    points = [4096 ^ (2 * t) for t in SITES_15]
    ev = []
    for x in points:
        power = 1
        line = []
        for _ in range(30):
            line.append(power)
            power = _fmul24(power, x)
        ev.extend([[c & 4095 for c in line], [c >> 12 for c in line]])
    inverse = invert_field_matrix(ev, F12)

    def beta_weights(beta: int):
        w = [F12.pow(beta, i) for i in range(30)]
        return tuple(_xor_ints(F12.mul(w[i], inverse[i][j]) for i in range(30)) for j in range(30))

    def outweights(abscissas):
        weights = []
        for j in abscissas:
            sites = []
            den = 1
            for k in abscissas:
                if k != j:
                    den = F12.mul(den, j ^ k)
            for target, x in zip(SITES_15, points):
                lag = 1
                for k in abscissas:
                    if k != j:
                        lag = _fmul24(lag, x ^ k)
                lag = _kscale24(lag, F12.invert(den))
                w = _kscale24(_ksq24(lag), F12.invert(_qscale_target(target)))
                sites.extend((w & 4095, w >> 12))
            weights.append(tuple(sites))
        return weights

    return (
        tuple(beta_weights(j) for j in range(33)),
        tuple(outweights(range(3))),
        tuple(outweights(range(33))),
    )


@cache
def _sqcolumns(c: int):
    return tuple(F12.mul(c, F12.mul(1 << j, 1 << j)) for j in range(12))


@cache
def _sample_bit_b3(beta: int, bit: int):
    p1, g1 = _headforms(1, beta)
    _, g2 = _headforms(2, beta)
    packed = []
    for i in range(12):
        row = sum((((F12.mul(1 << i, 1 << j) >> bit) & 1) << j) for j in range(12))
        packed.append((p1[i], _pull_mask(g2, row), 1))
    assert all(x and y for x, y, _ in packed)
    return g1[bit], tuple(packed)


@cache
def _a3_dirty_tables():
    """Exact basis M in GL_12(F_2) for `_a_fourth` dirty-ancilla distributive commutator (`70B4`).
    Maps a highest-multiplicity output weight `w_star` of `B(3)` to bit 0 (`M * w_star == 1`) and
    sets row 0 of `M` to a highest-multiplicity right-mask `r_star` of `_tensor(p, id12)` with
    odd inner product `<r_star, w_star> == 1`, saving `mr + mw >= 2` Toffolis (`166` T vs `288` T)
    at `fh >= 25` (`Q = 890`) and `168` T (`own = 24`) at `fh == 24` (`Q = 889`).
    """
    from field_tensor import apply_linear, invert_binary_columns
    from tower_inverse import kernel, rows_from_columns

    T12 = tuple(kernel(12))
    p, g0, qg2 = _a_parts(3)
    p1, g1 = _headforms(1, 3)
    _, g2 = _headforms(2, 3)

    terms_P = tuple((_pull_mask(p, l), r, w) for l, r, w in T12)
    terms_B = tuple((_pull_mask(p1, l), _pull_mask(g2, r), w) for l, r, w in T12)

    r_counts = Counter(r for _, r, _ in terms_P)
    w_counts = Counter(w for _, _, w in terms_B)

    best_pair = None
    for r_cand, mr in r_counts.items():
        if not r_cand:
            continue
        for w_cand, mw in w_counts.items():
            if w_cand and ((r_cand & w_cand).bit_count() & 1):
                score = (mr + mw, mr, mw, -r_cand, -w_cand)
                if best_pair is None or score > best_pair[0]:
                    best_pair = (score, r_cand, w_cand, mr, mw)
    assert best_pair is not None
    _, r_star, w_star, mr, mw = best_pair

    bit_p = (r_star & -r_star).bit_length() - 1
    ker_cols = [
        (1 << j) ^ (((r_star >> j) & 1) << bit_p)
        for j in range(12)
        if j != bit_p
    ]
    cols = (w_star, *ker_cols)
    assert len(cols) == 12
    to_tilde_rows = tuple(invert_binary_columns(cols))
    assert to_tilde_rows[0] == r_star
    assert apply_linear(to_tilde_rows, w_star) == 1

    terms_P_tilde = tuple(
        (l, sum(((r & cols[k]).bit_count() & 1) << k for k in range(12)), w)
        for l, r, w in terms_P
    )
    terms_P_step1 = tuple((l, rt, w) for l, rt, w in terms_P_tilde if rt != 1)
    assert len(terms_P_step1) == 42 - mr

    g1_tilde = tuple(_pull_mask(g1, row) for row in to_tilde_rows)
    g1_tilde_hi = (0, *g1_tilde[1:])
    terms_B_tilde = tuple((l, r, apply_linear(to_tilde_rows, w)) for l, r, w in terms_B)
    terms_B_tilde_hi = tuple((l, r, wt & ~1) for l, r, wt in terms_B_tilde if (wt & ~1))
    terms_B_tilde_bit0 = tuple((l, r, 1) for l, r, wt in terms_B_tilde if (wt & 1))
    assert len(terms_B_tilde_hi) == 42 - mw

    return dict(
        mr=mr,
        mw=mw,
        g0=g0,
        qg2=qg2,
        terms_P=terms_P,
        terms_P_tilde=terms_P_tilde,
        terms_P_step1=terms_P_step1,
        g1_tilde=g1_tilde,
        g1_tilde_hi=g1_tilde_hi,
        terms_B_tilde=terms_B_tilde,
        terms_B_tilde_hi=terms_B_tilde_hi,
        terms_B_tilde_bit0=terms_B_tilde_bit0,
    )


def bulk_cached_d70(b, heads, us, zs, loan, *, dirty_word12=None, ep0_pair=None):
    """Exact three-head bulk polynomial derivative shear across all 15 repeated places (`70B1`),
    with optional `70B4` dirty-ancilla distributive commutator (`-244` T at Q=890, `-240` T at Q=889)
    and optional `70B5` `endpoint = 0` (`z = 0`) shared `A(0), B(0)` shear (`-168` T).
    """
    from field_tensor import accumulate_product
    from monic_forney import add_scaled
    from projective_carry import linear_scale
    from tower_inverse import kernel, phase_product

    T12 = tuple(kernel(12))
    id12 = tuple(1 << j for j in range(12))

    @cache
    def _tensor(left, right):
        return tuple((_pull_mask(left, l), _pull_mask(right, r), w) for l, r, w in T12)

    def _dot(wire, reg, mask: int):
        src = km.array([r for i, r in enumerate(reg) if (mask >> i) & 1])
        if len(src):
            b.cx(src, wire)

    def _linear(src, out, form):
        for j, mask in enumerate(form):
            _dot(out[j], src, mask)

    def _linear_phase(src, mask_reg, forms):
        for j, row in enumerate(forms):
            selected = km.array([q for k, q in enumerate(src) if (row >> k) & 1])
            if len(selected):
                b.cz(mask_reg[j], selected)

    def _eval_view(words, weights, back: bool = False):
        k = next(i for i, a in enumerate(weights) if a)
        pivot = words[k]
        if not back:
            linear_scale(b, pivot, weights[k])
        for i, a in enumerate(weights):
            if i != k and a:
                add_scaled(b, words[i], pivot, a)
        if back:
            linear_scale(b, pivot, F12.invert(weights[k]))
        return pivot

    def _target_view(words, weights):
        k = next(i for i, a in enumerate(weights) if a)
        pivot = words[k]
        iv = F12.invert(weights[k])
        for i, a in enumerate(weights):
            if i != k and a:
                add_scaled(b, pivot, words[i], F12.mul(a, iv))
        return pivot, weights[k]

    def _arb_prod(x, y, target, weight: int):
        cols = _sqcolumns(weight)
        terms = tuple((l, r, _xor_ints(cols[j] for j in range(12) if (w >> j) & 1)) for l, r, w in T12)
        accumulate_product(b, x, y, target, terms)

    def _b_sample(beta: int, out, erase: bool = False):
        p1, g1 = _headforms(1, beta)
        _, g2 = _headforms(2, beta)
        terms = _tensor(p1, g2)
        if erase:
            mask = b.alloc_bits(12)
            b.hmr(out, mask)
            _linear_phase(heads[1], mask, g1)
            phase_product(b, heads[1], heads[2], mask, terms)
            b.free(mask)
        else:
            _linear(heads[1], out, g1)
            accumulate_product(b, heads[1], heads[2], out, terms)

    def _a_fourth_serial(out, work):
        p, g0, qg2 = _a_parts(3)
        _linear(heads[0], out, g0)
        _linear(heads[2], out, qg2)
        for bit in range(12):
            g1_b, terms = _sample_bit_b3(3, bit)
            _dot(work[0], heads[1], g1_b)
            accumulate_product(b, heads[1], heads[2], work, terms)
            weights = tuple((1, p[j], F12.mul(1 << j, 1 << bit)) for j in range(12))
            accumulate_product(b, work, heads[0], out, weights)
            m = b.alloc_bits(1)
            b.hmr(work, m)
            _linear_phase(heads[1], m, (g1_b,))
            phase_product(b, heads[1], heads[2], m, terms)
            b.free(m)

    def _a_fourth_dirty(out, work, dirty12):
        tabs = _a3_dirty_tables()
        _linear(heads[0], out, tabs["g0"])
        _linear(heads[2], out, tabs["qg2"])
        if len(work) >= 1:
            W = km.array([work[0], *dirty12[:11]])
            accumulate_product(b, heads[0], W, out, tabs["terms_P_step1"])
            _linear(heads[1], W, tabs["g1_tilde"])
            accumulate_product(b, heads[1], heads[2], W, tabs["terms_B_tilde"])
            accumulate_product(b, heads[0], W, out, tabs["terms_P_tilde"])
            m0 = b.alloc_bits(1)
            b.hmr(work, m0)
            _linear_phase(heads[1], m0, (tabs["g1_tilde"][0],))
            phase_product(b, heads[1], heads[2], m0, tabs["terms_B_tilde_bit0"])
            b.free(m0)
            _linear(heads[1], W, tabs["g1_tilde_hi"])
            accumulate_product(b, heads[1], heads[2], W, tabs["terms_B_tilde_hi"])
        else:
            W = dirty12
            accumulate_product(b, heads[0], W, out, tabs["terms_P"])
            _b_sample(3, W, erase=False)
            accumulate_product(b, heads[0], W, out, tabs["terms_P"])
            _b_sample(3, W, erase=False)

    assert len(heads) == 3 and len(us) == len(zs) == 15 and len(loan) == 24
    assert all(len(w) == 24 for w in (*heads, *us, *zs))
    extra_wires = []
    if dirty_word12 is not None:
        assert len(dirty_word12) == 12
        extra_wires.extend(dirty_word12)
    if ep0_pair is not None:
        assert len(ep0_pair) == 24
        extra_wires.extend(ep0_pair)
    all_wires = [q for w in (*heads, *us, *zs, loan) for q in w] + extra_wires
    assert len(set(all_wires)) == len(all_wires)

    xw = [s for w in us for s in (w[:12], w[12:])]
    zw = [s for w in zs for s in (w[:12], w[12:])]
    fh = _free_helpers(b, 890)
    if dirty_word12 is not None and fh == 24:
        own = b.alloc_qubits(24)
    else:
        own = b.alloc_qubits(25)
    aa = [loan[:12], loan[12:], own[:12], own[12:24]]
    temp = aa[3]
    work = own[24:]
    uviews, bc, ac = _f3_grid()
    inv_q012 = F12.invert(F12.mul(F12.mul(_node12(0), _node12(1)), _node12(2)))

    for j in range(3):
        _b_sample(j, temp, erase=False)
        for z, c in zip(zw, bc[j]):
            if c:
                _linear(temp, z, _rows_from_cols(_sqcolumns(c), 12))
        if j == 0 and ep0_pair is not None:
            _linear(temp, ep0_pair[12:], _rows_from_cols(_sqcolumns(inv_q012), 12))
        p, g0, qg2 = _a_parts(j)
        _linear(heads[0], aa[j], g0)
        _linear(heads[2], aa[j], qg2)
        accumulate_product(b, heads[0], temp, aa[j], _tensor(p, id12))
        _b_sample(j, temp, erase=True)

    if dirty_word12 is not None:
        _a_fourth_dirty(temp, work, dirty_word12)
    else:
        _a_fourth_serial(temp, work)

    if ep0_pair is not None:
        _arb_prod(aa[0], ep0_pair[:12], ep0_pair[12:], inv_q012)

    for beta in range(33):
        weights = _lagrange_coeffs12(range(4), beta)
        a = _eval_view(aa, weights)
        u = _eval_view(xw, uviews[beta])
        z, c = _target_view(zw, ac[beta])
        _arb_prod(a, u, z, c)
        _target_view(zw, ac[beta])
        _eval_view(xw, uviews[beta], True)
        _eval_view(aa, weights, True)

    masks = b.alloc_bits(48)
    for j, word in enumerate(aa):
        b.hmr(word, masks[12 * j : 12 * j + 12])

    for j in range(4):
        m = masks[12 * j : 12 * j + 12]
        _, g0, qg2 = _a_parts(j)
        _linear_phase(heads[0], m, g0)
        _linear_phase(heads[2], m, qg2)

    # Exploit B(3) == B(0) ^ B(1) ^ B(2) in clean aa[0..3] (3 * 42 = 126 T vs 4 * 42 = 168 T!):
    for j in range(3):
        _b_sample(j, aa[j], erase=False)
    b.cx(aa[0], aa[3])
    b.cx(aa[1], aa[3])
    b.cx(aa[2], aa[3])

    for j in range(4):
        m = masks[12 * j : 12 * j + 12]
        p, _, _ = _a_parts(j)
        phase_product(b, heads[0], aa[j], m, _tensor(p, id12))

    b.cx(aa[2], aa[3])
    b.cx(aa[1], aa[3])
    b.cx(aa[0], aa[3])
    for j in range(3):
        _b_sample(j, aa[j], erase=True)

    b.free(masks)
    b.free(own)


def make_d70b1_extraction(
    changed_mod, events_out: dict | None = None, *, use_70b4: bool = False, use_70b5: bool = False
):
    """Build `extraction_prefix` and `extraction_closing` with symmetric `first3` bulk shear (`70B1`),
    optional `70B4` dirty commutator on `words[34][:12]`, and optional `70B5` `endpoint=0` shear on `words[33]`.
    """
    Key = changed_mod.Key
    P = changed_mod.P
    Algebra = changed_mod.Algebra
    SPEC = changed_mod.SPEC

    def extraction_prefix(b, words, carry, stage):
        tail = Key.Rolling(b)
        special = P.first3_prefix(b, words, carry, tail, stage)
        for g_idx, g_node in enumerate(range(3, 18)):
            g_slot = 3 + 2 * g_idx
            P.connect_pair(b, words[g_slot], words[g_slot + 1], P.initial_connection(g_slot, g_node))
        b.x(carry[0])
        us = [words[3 + 2 * g_idx] for g_idx in range(15)]
        zs = [words[4 + 2 * g_idx] for g_idx in range(15)]
        t0 = getattr(_unwrap_builder(b), "T", None)
        bulk_cached_d70(
            b,
            words[:3],
            us,
            zs,
            carry,
            dirty_word12=(words[34][:12] if use_70b4 else None),
            ep0_pair=(words[33] if use_70b5 else None),
        )
        t1 = getattr(_unwrap_builder(b), "T", None)
        b.x(carry[0])

        groups = []
        for group, node in enumerate(range(3, 18)):
            slot = 3 + 2 * group
            current, Z = words[slot : slot + 2]
            h = P.initial_connection(slot, node)
            query_h = []
            for old in range(slot):
                query_h.append(h)
                q_step = Algebra.K.q_constant(SPEC["slots"][old]) ^ Algebra.K.q_constant(node)
                if old < 3:
                    P.single_query(b, words[old], current, carry, SPEC["slots"][old], node)
                    P.scale(b, Z, q_step)
                else:
                    P.pair_query(b, words[old], current, carry, Z, SPEC["slots"][old], node, h)
                h ^= P.F.invert(q_step)
            assert h == 0
            following = words[slot + 2 : slot + 4] if group < 14 else []
            if group < 7:
                local = changed_mod.Packet.prefix(b, current, carry, Z, following)
            else:
                local = changed_mod.late_prefix(
                    b, current, carry, Z, km.array([tail.current]), following, first=(group == 7)
                )
                tail.current = local["flag"][0]
            b.swap(current, carry)
            P.node_view(b, current, node)
            P.node_view(b, Z, node)
            groups.append(dict(slot=slot, node=node, query_h=query_h, local=local, late=(group >= 7)))
            stage(dict(stage="v12_all_reciprocal_packet_prefix", slot=slot + 1, late=(group >= 7)))
        if events_out is not None:
            events_out["d70b1_prefix_calls"] = events_out.get("d70b1_prefix_calls", 0) + 1
            events_out["d70b1_prefix_bulk_T"] = None if t0 is None else (t1 - t0)
        return SimpleNamespace(tail=tail, groups=groups, special=special, closed=False)

    def extraction_closing(b, words, carry, record, stage):
        for index in reversed(range(15)):
            g = record.groups[index]
            slot, node = g["slot"], g["node"]
            current, Z = words[slot : slot + 2]
            following = words[slot + 2 : slot + 4] if index < 14 else []
            P.node_view(b, current, node)
            P.node_view(b, Z, node)
            b.swap(current, carry)
            if g["late"]:
                g["local"]["flag"] = km.array([record.tail.current])
                previous = changed_mod.late_closing(b, current, carry, Z, following, g["local"])
                record.tail.current = previous[0]
            else:
                changed_mod.Packet.closing(b, current, carry, Z, following, g["local"])
            for old in reversed(range(slot)):
                if old < 3:
                    q_step = Algebra.K.q_constant(SPEC["slots"][old]) ^ Algebra.K.q_constant(node)
                    P.scale(b, Z, P.F.invert(q_step))
                    P.single_query(b, words[old], current, carry, SPEC["slots"][old], node, True)
                else:
                    P.pair_query(b, words[old], current, carry, Z, SPEC["slots"][old], node, g["query_h"][old], True)
            stage(dict(stage="v12_all_reciprocal_packet_return", slot=slot))

        b.x(carry[0])
        us = [words[3 + 2 * g_idx] for g_idx in range(15)]
        zs = [words[4 + 2 * g_idx] for g_idx in range(15)]
        t0 = getattr(_unwrap_builder(b), "T", None)
        bulk_cached_d70(
            b,
            words[:3],
            us,
            zs,
            carry,
            dirty_word12=(words[34][:12] if use_70b4 else None),
            ep0_pair=(words[33] if use_70b5 else None),
        )
        t1 = getattr(_unwrap_builder(b), "T", None)
        b.x(carry[0])
        for g_idx, g_node in reversed(list(enumerate(range(3, 18)))):
            g_slot = 3 + 2 * g_idx
            P.connect_pair(b, words[g_slot], words[g_slot + 1], P.initial_connection(g_slot, g_node))

        record.tail.close()
        P.first3_closing(b, words, carry, record.special, stage)
        record.closed = True
        if events_out is not None:
            events_out["d70b1_closing_calls"] = events_out.get("d70b1_closing_calls", 0) + 1
            events_out["d70b1_closing_bulk_T"] = None if t0 is None else (t1 - t0)

    return extraction_prefix, extraction_closing


@contextmanager
def install_70b1_first3_shear(
    events_out: dict | None = None, *, use_70b4: bool = False, use_70b5: bool = False
):
    from projective_carry import linear_scale
    from tower_inverse import xor_product

    changed_mod = sys.modules["owned_submitted_reciprocal_extraction2068"]
    P = changed_mod.P
    orig_ep, orig_ec = changed_mod.extraction_prefix, changed_mod.extraction_closing
    orig_kep, orig_kec = changed_mod.Key.extraction_prefix, changed_mod.Key.extraction_closing
    orig_epq = P.endpoint_queries
    new_ep, new_ec = make_d70b1_extraction(
        changed_mod, events_out, use_70b4=use_70b4, use_70b5=use_70b5
    )

    def endpoint_queries_70b5(b, heads, triple, endpoint, reverse: bool = False):
        if endpoint != 0:
            return orig_epq(b, heads, triple, endpoint, reverse)
        h = P.connection_start(0)
        schedule = []
        for i, node in enumerate(P.SLOTS):
            q = P.Ref.K.q_constant(node)
            schedule.append((i, q, h))
            h ^= P.F.invert(q)
        assert h == 0
        N_ep, D_ep, V_ep = triple
        for i, q, h_step in (reversed(schedule) if reverse else schedule):
            a, c = heads[i][:12], heads[i][12:]
            if i < 3:
                rootq = F12.pow(q, 2048)
                if reverse:
                    linear_scale(b, D_ep, F12.invert(q))
                    b.swap(N_ep, D_ep)
                    xor_product(b, a, N_ep, D_ep)
                    linear_scale(b, V_ep, F12.invert(rootq))
                else:
                    linear_scale(b, V_ep, rootq)
                    xor_product(b, a, N_ep, D_ep)
                    b.swap(N_ep, D_ep)
                    linear_scale(b, D_ep, q)
                if events_out is not None:
                    events_out["d70b5_ep0_value_only_calls"] = (
                        events_out.get("d70b5_ep0_value_only_calls", 0) + 1
                    )
            else:
                P.Base.Query.emit(b, N_ep, D_ep, V_ep, a, c, 0, q, h_step, reverse)

    changed_mod.extraction_prefix = new_ep
    changed_mod.extraction_closing = new_ec
    changed_mod.Key.extraction_prefix = new_ep
    changed_mod.Key.extraction_closing = new_ec
    if use_70b5:
        P.endpoint_queries = endpoint_queries_70b5
    try:
        yield
    finally:
        if use_70b5:
            P.endpoint_queries = orig_epq
        changed_mod.Key.extraction_prefix = orig_kep
        changed_mod.Key.extraction_closing = orig_kec
        changed_mod.extraction_prefix = orig_ep
        changed_mod.extraction_closing = orig_ec


# ============================================================================
# 2. Part 70B2: `GF(8)` Live-Numerator Quotient Child Recovery (`78 -> 76` T x 15)
# ============================================================================
def _qcr_projection(terms, transform):
    return tuple((a, b, w) for a, b, old in terms if (w := transform(old)))


@cache
def _qcr_program(cap: int):
    from field_tensor import apply_linear, invert_binary_columns
    import tower_inverse as T

    assert cap in (12, 13)
    missing = 15 - cap
    field = km.GF2Field(3)
    k3 = T.kernel(3)
    choices = []
    for rows in permutations(range(1, 8), 3):
        cols = tuple(apply_linear(rows, 1 << i) for i in range(3))
        try:
            undo = invert_binary_columns(cols)
        except ValueError:
            continue
        proj = lambda z, r=rows, m=missing: apply_linear(r[:m], z)
        terms = _qcr_projection(k3, proj)
        choices.append((len(terms), rows, tuple(undo), terms))
    nt, rows, undo, terms = min(choices)
    assert nt == {12: 6, 13: 5}[cap]
    inv = tuple(field.invert(v) if v else 0 for v in range(8))
    inverse_forms = []
    for j in range(3):
        found = None
        for a, b_mask in combinations(range(1, 8), 2):
            for linear in range(8):
                if all(
                    ((((v & a).bit_count() & (v & b_mask).bit_count() & 1) ^ ((v & linear).bit_count() & 1))
                     == ((inv[v] >> j) & 1))
                    for v in range(8)
                ):
                    found = (a, b_mask, linear)
                    break
            if found is not None:
                break
        assert found is not None
        inverse_forms.append(found)
    return rows, undo, terms, tuple(inverse_forms)


def emit_phase_quotients12_70b2(b, source, targets, cap: int, q84g_mod):
    from field_tensor import accumulate_product, apply_linear
    from lowspace_field import inverse_three
    from quantum_reciprocal import xor_linear
    from scalar_inverse_phase import operand_basis
    import tower_inverse as T

    def _xor_inv_bit(parents, output, form):
        a, c, linear = form
        for j in range(3):
            if (linear >> j) & 1:
                b.cx(parents[j], output)
        r_b, u_b = operand_basis(3, a, c)
        T.apply_inplace_linear(b, parents, r_b)
        b.ccx(parents[0], parents[1], output)
        T.apply_inplace_linear(b, parents, u_b)

    def _erase_inv_copy(parents, copy):
        measured = b.alloc_bits(3)
        b.hmr(copy, measured)
        b.free(copy)
        for monomial, output in T.inverse_three_anf():
            indices = [i for i in range(3) if (monomial >> i) & 1]
            for j in range(3):
                if (output >> j) & 1:
                    if len(indices) == 1:
                        b.cz(measured[j], parents[indices[0]])
                    else:
                        b.ccz(measured[j], parents[indices[0]], parents[indices[1]])
        b.free(measured)

    targets = tuple(targets)
    assert targets and len(source) == 12
    assert all(len(y) == len(m) == 12 and k > 0 and not (k & (k - 1)) for y, m, k in targets)
    masks = km.array([m for _, word, _ in targets for m in word])
    rows, undo, terms, forms = _qcr_program(cap)
    missing, saved = 15 - cap, cap - 12
    outer, inner = T.quadratic_basis(12), T.quadratic_basis(6)

    active = b.alloc_bits(1)
    b.bit_store(active, False)
    b.bit_store(active[0], True, control=masks)
    b.push_condition(active[0])

    T.apply_inplace_linear(b, source, outer["to_tower"])
    left, right = source[:6], source[6:]
    norm = T.init_norm(b, left, right, outer["delta"])
    T.apply_inplace_linear(b, norm, inner["to_tower"])
    x, y = norm[:3], norm[3:]
    n = T.init_norm(b, x, y, inner["delta"])
    inverse_three(b, n)
    u0 = b.alloc_qubits(3)
    b.cx(y, x)
    T.xor_product(b, x, n, u0)
    b.cx(y, x)

    T.apply_inplace_linear(b, x, rows)
    mask = b.alloc_bits(missing)
    b.hmr(x[:missing], mask)
    b.free(x[:missing])
    kept = list(x[missing:])

    def pick(v):
        return apply_linear(rows[:missing], apply_linear(inner["to_tower"], v) & 7)

    a_cols, b_cols = T.norm_columns(6, outer["delta"])
    T.phase_linear(b, left, mask, tuple(map(pick, a_cols)))
    T.phase_linear(b, right, mask, tuple(map(pick, b_cols)))
    T.phase_product(b, left, right, mask, _qcr_projection(T.kernel(6), pick))
    b.free(mask)

    u1 = b.alloc_qubits(3)
    T.xor_product(b, y, n, u1)
    rec = km.array([*u0, *u1])
    T.apply_inplace_linear(b, rec, inner["from_tower"])
    q84g_mod.Unguarded.inverse_component_phases(b, left, right, rec, targets)
    T.apply_inplace_linear(b, rec, inner["to_tower"])
    m1 = b.alloc_bits(3)
    b.hmr(u1, m1)
    b.free(u1)
    T.phase_product(b, y, n, m1, T.kernel(3))
    b.free(m1)

    old = b.alloc_qubits(saved) if saved else ()
    if saved:
        b.cx(n[:saved], old)
    inverse_three(b, n)
    restored = b.alloc_qubits(missing)
    accumulate_product(b, u0, n, restored, terms)
    xor_linear(b, y, restored, tuple(apply_linear(rows[:missing], 1 << i) for i in range(3)))
    x = km.array([*restored, *kept])
    T.apply_inplace_linear(b, x, undo)
    m0 = b.alloc_bits(3)
    b.hmr(u0, m0)
    b.free(u0)
    new = b.alloc_qubits(3 - saved)
    for wire, form in zip(new, forms[saved:]):
        _xor_inv_bit(n, wire, form)
    child = km.array([*old, *new])
    b.cx(y, x)
    T.phase_product(b, x, child, m0, T.kernel(3))
    b.cx(y, x)
    b.free(m0)
    _erase_inv_copy(n, child)
    T.erase_norm(b, x, y, n, inner["delta"])
    b.free(n)
    norm = km.array([*x, *y])
    T.apply_inplace_linear(b, norm, inner["from_tower"])
    T.erase_norm(b, left, right, norm, outer["delta"])
    b.free(norm)
    T.apply_inplace_linear(b, source, outer["from_tower"])
    b.pop_condition()
    b.free(active)


@contextmanager
def install_70b2_phase_quotients12(events_out: dict | None = None):
    import quotient_phase84_mask_guard as Q84G

    orig_pq12 = Q84G.phase_quotients12
    calls = []

    def pq12_70b2(builder, source, targets):
        fh = _free_helpers(builder, 890)
        if fh in (12, 13):
            t0 = getattr(_unwrap_builder(builder), "T", None)
            emit_phase_quotients12_70b2(builder, source, targets, fh, Q84G)
            t1 = getattr(_unwrap_builder(builder), "T", None)
            calls.append(dict(cap=fh, T=(None if t0 is None else t1 - t0)))
            return
        return orig_pq12(builder, source, targets)

    pq12_70b2._d62_installed = True
    Q84G.phase_quotients12 = pq12_70b2
    try:
        yield calls
        if events_out is not None:
            events_out["d70b2_pq12_calls"] = calls
    finally:
        Q84G.phase_quotients12 = orig_pq12


# ============================================================================
# 3. Part 70B3: 1-Bit `GF(4096)` Norm Handoff (`v*`) Across 14 Packet Closings into `69I`
# ============================================================================
@cache
def _norm12_handoff_tables(delta: int = 2048):
    from field_tensor import apply_linear, invert_binary_columns
    from tower_inverse import kernel, norm_columns, rows_from_columns

    k12 = tuple(kernel(12))
    wt_counts = Counter(w for _, _, w in k12)
    v_star, mult = wt_counts.most_common(1)[0]
    cols = [v_star]
    pivots = {v_star.bit_length() - 1: v_star}
    for bit in range(12):
        cand = 1 << bit
        val = cand
        while val:
            b_top = val.bit_length() - 1
            if b_top not in pivots:
                pivots[b_top] = val
                cols.append(cand)
                break
            val ^= pivots[b_top]
    assert len(cols) == 12
    from_tilde_rows = rows_from_columns(tuple(cols))
    to_tilde_rows = invert_binary_columns(tuple(cols))
    terms_hi11 = tuple(
        (fa, fc, tw >> 1) for fa, fc, w12 in k12 if (tw := apply_linear(to_tilde_rows, w12)) >> 1
    )
    assert len(terms_hi11) == 42 - mult
    lc12, rc12 = norm_columns(12, delta)
    return dict(
        mult=mult,
        to_tilde_rows=to_tilde_rows,
        from_tilde_rows=from_tilde_rows,
        cols_m_transpose=tuple(to_tilde_rows),
        terms_hi11=terms_hi11,
        lc12=lc12,
        rc12=rc12,
        lc_hi11=tuple(apply_linear(to_tilde_rows, col) >> 1 for col in lc12),
        rc_hi11=tuple(apply_linear(to_tilde_rows, col) >> 1 for col in rc12),
    )


def inverse_deferred_keep_nu0(builder, ArMod, source, delta: int = 2048):
    from quantum_reciprocal import xor_linear
    from tower_inverse import apply_inplace_linear, init_norm, kernel, phase_linear, phase_product, xor_product

    tabs = _norm12_handoff_tables(delta)
    norm = init_norm(builder, source[:12], source[12:], delta)
    norm_masks = ArMod.Prior.inverse_twelve_deferred(builder, norm)
    ArMod._repay_norm_source_masks(builder, source, norm_masks, delta)
    temporary = builder.alloc_qubits(12)
    masks = []
    for half in (source[:12], source[12:]):
        xor_product(builder, half, norm, temporary)
        builder.swap(half, temporary)
        mask = builder.alloc_bits(12)
        builder.hmr(temporary, mask)
        masks.append(mask)
    builder.free(temporary)
    builder.cx(source[12:], source[:12])

    apply_inplace_linear(builder, norm, tabs["to_tilde_rows"])
    held_nu0 = norm[:1]
    norm_hi = norm[1:]
    m_hi = builder.alloc_bits(11)
    builder.hmr(norm_hi, m_hi)
    builder.free(norm_hi)

    z1 = builder.alloc_bits(1)
    builder.bit_store(z1, False)
    m_tilde12 = km.array([z1[0], *m_hi])
    poly_mask = ArMod._classical_word(builder, 12)
    xor_linear(builder, m_tilde12, poly_mask, tabs["cols_m_transpose"])
    phase_linear(builder, source[:12], poly_mask, tabs["lc12"])
    phase_linear(builder, source[12:], poly_mask, tabs["rc12"])
    phase_product(builder, source[:12], source[12:], poly_mask, kernel(12))
    builder.free(poly_mask)
    builder.free(z1)
    builder.free(m_hi)

    return ArMod.InverseRecord(id(builder), tuple(source), tuple(masks)), held_nu0


def init_norm_from_held_nu0(builder, left, right, held_nu0, delta: int = 2048):
    from field_tensor import accumulate_product
    from quantum_reciprocal import xor_linear
    from tower_inverse import apply_inplace_linear

    tabs = _norm12_handoff_tables(delta)
    nu_hi = builder.alloc_qubits(11)
    accumulate_product(builder, left, right, nu_hi, tabs["terms_hi11"])
    xor_linear(builder, left, nu_hi, tabs["lc_hi11"])
    xor_linear(builder, right, nu_hi, tabs["rc_hi11"])
    nu = km.array([held_nu0[0], *nu_hi])
    apply_inplace_linear(builder, nu, tabs["from_tilde_rows"])
    return nu


def make_d70b3_paq_69i(ArMod, D69_mod, P4B_mod, event_sink=None):
    """Exact `69I` `phase_affine_quotient` extended with optional `held_nu0` (`230 -> 229` raw T on 14 `k=2` calls)."""
    from field_tensor import accumulate_product, apply_linear, parity_pivot
    from quantum_reciprocal import xor_linear
    from scalar_inverse_phase import phase_inverse_six
    from tower_inverse import (
        apply_inplace_linear, erase_norm, erase_product, init_norm,
        kernel, norm_columns, phase_product, quadratic_basis, xor_product,
    )

    PRESERVED_BIT = 4
    info12 = quadratic_basis(12)
    info6 = quadratic_basis(6)
    to_t12 = info12["to_tower"]
    from_t12 = info12["from_tower"]
    delta12 = info12["delta"]
    terms6 = kernel(6)
    projected14 = tuple((a, b, w & ~(1 << PRESERVED_BIT)) for a, b, w in terms6 if (w & ~(1 << PRESERVED_BIT)))
    assert len(projected14) == 14
    lc6, rc6 = norm_columns(6, delta12)
    lc6_proj = tuple(c & ~(1 << PRESERVED_BIT) for c in lc6)
    rc6_proj = tuple(c & ~(1 << PRESERVED_BIT) for c in rc6)
    F6 = km.GF2Field(6)

    @cache
    def mask_rows_69i(delta, epoch_idx, component, weight6):
        if epoch_idx == 0:
            val_tow12 = weight6 | (weight6 << 6)
        elif epoch_idx == 1:
            val_tow12 = F6.mul(delta12, weight6)
        else:
            val_tow12 = weight6 << 6
        weight12 = apply_linear(from_t12, val_tow12)
        return ArMod._component_mask_rows(delta, component, weight12)

    const_cols = {}
    for epoch_idx in range(3):
        cols12_to_6 = []
        for bit12 in range(12):
            col6 = 0
            for bit6 in range(6):
                w6 = 1 << bit6
                if epoch_idx == 0:
                    vt = w6 | (w6 << 6)
                elif epoch_idx == 1:
                    vt = F6.mul(delta12, w6)
                else:
                    vt = w6 << 6
                wp = apply_linear(from_t12, vt)
                if (wp >> bit12) & 1:
                    col6 |= 1 << bit6
            cols12_to_6.append(col6)
        const_cols[epoch_idx] = tuple(cols12_to_6)

    def phase_affine_quotient_70b3(
        builder, source, targets=(), constant_mask=None, delta=ArMod.DEFAULT_DELTA, *, norm_mask12=None, held_nu0=None
    ):
        assert len(source) == 24
        targets = tuple(targets)
        assert targets or constant_mask is not None or norm_mask12 is not None
        words = [word for word, _ in targets]
        resident_base = builder.num_allocated_qubits - (1 if held_nu0 is not None else 0)
        assert resident_base <= 865, f"70B3/69I requires resident_base <= 865, got {resident_base}"
        t_before = getattr(_unwrap_builder(builder), "T", None)

        if held_nu0 is not None:
            nu = init_norm_from_held_nu0(builder, source[:12], source[12:], held_nu0, delta)
        else:
            nu = init_norm(builder, source[:12], source[12:], delta)
        apply_inplace_linear(builder, nu, to_t12)
        L, R_half = nu[:6], nu[6:]

        sigma = init_norm(builder, L, R_half, delta12)
        q_held = builder.alloc_qubits(1)
        builder.cx(sigma[PRESERVED_BIT], q_held[0])
        debt = P4B_mod.inverse_six_deferred_loaned_bit4(builder, sigma, q_held[0])
        mu = sigma

        apply_inplace_linear(builder, source[:12], to_t12)
        apply_inplace_linear(builder, source[12:], to_t12)

        nm_tow = None
        if norm_mask12 is not None:
            nm_tow = ArMod._classical_word(builder, 12)
            xor_linear(builder, norm_mask12, nm_tow, from_t12)

        for epoch_idx in range(3):
            w6 = builder.alloc_qubits(6)
            if epoch_idx == 0:
                builder.cx(R_half, L)
                xor_product(builder, L, mu, w6)
                if nm_tow is not None:
                    builder.cz(nm_tow[:6], w6)
            elif epoch_idx == 1:
                xor_product(builder, R_half, mu, w6)
                if nm_tow is not None:
                    builder.cz(nm_tow[6:], w6)
            else:
                xor_product(builder, L, mu, w6)

            if constant_mask is not None:
                builder.cx(source[12:], source[:12])
                for cm_slice, s_half in ((constant_mask[:12], source[:12]), (constant_mask[12:], source[12:])):
                    cm6 = ArMod._classical_word(builder, 6)
                    xor_linear(builder, cm_slice, cm6, const_cols[epoch_idx])
                    h0_s, h1_s = s_half[:6], s_half[6:]
                    if epoch_idx == 0:
                        phase_product(builder, w6, h0_s, cm6, terms6)
                    elif epoch_idx == 1:
                        phase_product(builder, w6, h1_s, cm6, terms6)
                    else:
                        builder.cx(h1_s, h0_s)
                        phase_product(builder, w6, h0_s, cm6, terms6)
                        builder.cx(h1_s, h0_s)
                    builder.free(cm6)
                builder.cx(source[12:], source[:12])

            if targets:
                for component, s_half in ((0, source[12:]), (1, source[:12])):
                    h0_s, h1_s = s_half[:6], s_half[6:]
                    if epoch_idx == 2:
                        builder.cx(h1_s, h0_s)
                    active_half6 = h1_s if epoch_idx == 1 else h0_s
                    for f_u, f_h, weight6 in terms6:
                        p_first = parity_pivot(builder, w6, f_u)
                        p_second = parity_pivot(builder, active_half6, f_h)
                        coefficients = ArMod._classical_word(builder, 24 * len(targets))
                        rows24 = mask_rows_69i(delta, epoch_idx, component, weight6)
                        for j, (_, mask) in enumerate(targets):
                            for bit, row in enumerate(rows24):
                                for k in range(24):
                                    if (row >> k) & 1:
                                        builder.cx(mask[k], coefficients[24 * j + bit])
                        ArMod.Narrow._selected_parity_ccz(builder, p_first, p_second, words, coefficients)
                        builder.free(coefficients)
                        parity_pivot(builder, active_half6, f_h)
                        parity_pivot(builder, w6, f_u)
                    if epoch_idx == 2:
                        builder.cx(h1_s, h0_s)

            if epoch_idx == 0:
                erase_product(builder, L, mu, w6)
                builder.cx(R_half, L)
            elif epoch_idx == 1:
                erase_product(builder, R_half, mu, w6)
            else:
                erase_product(builder, L, mu, w6)
            builder.free(w6)

        if nm_tow is not None:
            builder.free(nm_tow)

        apply_inplace_linear(builder, source[12:], from_t12)
        apply_inplace_linear(builder, source[:12], from_t12)
        apply_inplace_linear(builder, mu, info6["to_tower"])

        sigma2 = builder.alloc_qubits(6)
        builder.cx(q_held[0], sigma2[PRESERVED_BIT])
        accumulate_product(builder, L, R_half, sigma2, projected14)
        xor_linear(builder, L, sigma2, lc6_proj)
        xor_linear(builder, R_half, sigma2, rc6_proj)
        P4B_mod.repay_quadratic_debt(builder, sigma2, debt)
        builder.cx(sigma2[PRESERVED_BIT], q_held[0])
        builder.free(q_held)

        mask_mu = builder.alloc_bits(6)
        D69_mod._repay_graph_69(builder, sigma2, mu, mask_mu)
        phase_inverse_six(builder, sigma2, mask_mu)
        builder.free(mask_mu)
        erase_norm(builder, L, R_half, sigma2, delta12)
        builder.free(sigma2)

        apply_inplace_linear(builder, nu, from_t12)
        erase_norm(builder, source[:12], source[12:], nu, delta)
        builder.free(nu)
        assert builder.num_allocated_qubits == resident_base
        if event_sink is not None:
            t_after = getattr(_unwrap_builder(builder), "T", None)
            event_sink.append(
                dict(
                    targets=len(targets),
                    has_constant=constant_mask is not None,
                    has_norm_mask12=norm_mask12 is not None,
                    held_nu0=(held_nu0 is not None),
                    entry_resident_Q=resident_base,
                    actual_T=(None if t_before is None else t_after - t_before),
                    saving_vs_affine135_T=(23 if held_nu0 is not None else 22),
                    saving_vs_stock261_T=(32 if held_nu0 is not None else 31),
                    mode=("70B3_69I_coupled229" if held_nu0 is not None else "69I_coupled230"),
                )
            )

    return phase_affine_quotient_70b3


@contextmanager
def install_70b3_packet_closings(ArMod, paq_70b3, events_out: dict | None = None):
    packet_mod = sys.modules["owned_submitted_reciprocal_packet2062"]
    changed_mod = sys.modules["owned_submitted_reciprocal_extraction2068"]
    orig_early = packet_mod.closing
    orig_late = changed_mod.late_closing

    def early_closing_70b3(b, source, first, second, following, record):
        if _free_helpers(b, 890) < 25:
            return orig_early(b, source, first, second, following, record)
        following = tuple(following)
        assert not record.closed and record.builder_id == id(b)
        assert record.source == tuple(source)
        assert record.targets == tuple(tuple(w) for w in (first, second, *following))
        A_pkt, B_pkt, PairPhase = packet_mod.A, packet_mod.B, packet_mod.PairPhase
        A_pkt.inverse_closed(b, second)
        A_pkt.repay_source_masks(b, second, record.second_inverse)
        b.cx(first[12:], second[:12])
        inverse_return, held_nu0 = inverse_deferred_keep_nu0(b, A_pkt, source)
        A_pkt.repay_source_masks(b, source, record.source_inverse)
        words = (first, second, *following)
        exponents = (1, 2, *range(1, len(following) + 1))
        forward_products = (*record.head_products, *record.input_products)
        returned = tuple(packet_mod.scaled_product(b, source, w, e) for w, e in zip(words, exponents))
        for w, r in zip(words, forward_products):
            A_pkt.repay_product_input(b, w, r)
        phases, pulled = [], []
        for w, e, r in zip(words, exponents, returned):
            if e == 2:
                m = PairPhase.pull_square_mask(b, r.old_target_mask)
                pulled.append(m)
                B_pkt.square(b, w, True)
            else:
                m = r.old_target_mask
            phases.append((w, m))
        paq_70b3(b, source, phases, constant_mask=A_pkt.source_mask(inverse_return), held_nu0=held_nu0)
        for w, e in zip(words, exponents):
            if e == 2:
                B_pkt.square(b, w)
        for m in pulled:
            b.free(m)
        for r in returned:
            A_pkt.free_product_mask(b, r)
        A_pkt.free_source_masks(b, inverse_return)
        record.closed = True

    def late_closing_70b3(b, N, D, Z, following, rec):
        following_tup = tuple(following)
        if rec.get("mode_66b", False) or _free_helpers(b, 890) < 25:
            return orig_late(b, N, D, Z, following_tup, rec)
        assert id(b) == rec["builder_id"] and not rec["closed"]
        assert tuple(tuple(w) for w in following_tup) == rec["following"]
        Controller, A_pkt, B_pkt, Packet = changed_mod.Controller, changed_mod.A, changed_mod.B, changed_mod.Packet
        f = rec["flag"]
        Controller.inverse_with_zero(b, Z, f[0], True)
        A_pkt.repay_source_masks(b, Z, rec["second_inverse"])
        b.cx(f[0], D[0])
        b.cx(D[12:], Z[:12])
        inverse_return, held_nu0 = inverse_deferred_keep_nu0(b, A_pkt, N)
        A_pkt.repay_source_masks(b, N, rec["source_inverse"])
        words = (D, Z, *following_tup)
        exponents = (1, 2, *range(1, len(following_tup) + 1))
        returned = tuple(Packet.scaled_product(b, N, w, e) for w, e in zip(words, exponents))
        for w, r in zip(words, (*rec["head_products"], *rec["input_products"])):
            A_pkt.repay_product_input(b, w, r)
        phases, pulled = [], []
        for w, e, r in zip(words, exponents, returned):
            if e == 2:
                mask = Packet.PairPhase.pull_square_mask(b, r.old_target_mask)
                pulled.append(mask)
                B_pkt.square(b, w, True)
            else:
                mask = r.old_target_mask
            phases.append((w, mask))
        paq_70b3(b, N, phases, constant_mask=A_pkt.source_mask(inverse_return), held_nu0=held_nu0)
        for w, e in zip(words, exponents):
            if e == 2:
                B_pkt.square(b, w)
        for mask in pulled:
            b.free(mask)
        for r in returned:
            A_pkt.free_product_mask(b, r)
        A_pkt.free_source_masks(b, inverse_return)
        b.ccx(f[0], D, N)
        Controller.erase(b, N, f)
        if rec["first"]:
            previous = f
        else:
            b.free(f)
            previous = b.alloc_qubits(1)
            Controller.toggle_zero(b, D, previous[0])
            b.cz(rec["previous_mask"], previous)
            b.free(rec["previous_mask"])
        rec["closed"] = True
        return previous

    late_closing_70b3.__name__ = "late_closing_66b"
    packet_mod.closing = early_closing_70b3
    changed_mod.late_closing = late_closing_70b3
    try:
        yield
    finally:
        packet_mod.closing = orig_early
        changed_mod.late_closing = orig_late


# ============================================================================
# 4. Unified Certified 183-Term Elliptic Tensor Installer (P4T..P4BS + 69J)
# ============================================================================
ELLIPTIC_P4_MODULES = (
    "designp4t_lifted_query",
    "designp4u_lifted_connections",
    "designp4w_elliptic_query",
    "designp4x_elliptic_query",
    "designp4y_elliptic_query",
    "designp4z_elliptic_query",
    "designp4ac_elliptic_query",
    "designp4af_elliptic_query",
    "designp4ag_elliptic_query",
    "designp4ah_elliptic_query",
    "designp4aj_elliptic_query",
    "designp4ak_elliptic_query",
    "designp4al_elliptic_query",
    "designp4am_elliptic_query",
    "designp4ap_elliptic_query",
    "designp4aq_elliptic_query",
    "designp4ar_elliptic_query",
    "designp4at_elliptic_query",
    "designp4av_elliptic_query",
    "designp4az_elliptic_query",
    "designp4ba_elliptic_query",
    "designp4bb_elliptic_query",
    "designp4bc_elliptic_query",
    "designp4be_elliptic_query",
    "designp4bh_elliptic_query",
    "designp4bi_elliptic_query",
    "designp4bj_elliptic_query",
    "designp4bo_elliptic_query",
    "designp4bp_elliptic_query",
    "designp4bq_elliptic_query",
    "designp4br_elliptic_query",
    "designp4bs_elliptic_query",
)


@contextmanager
def install_all_183_elliptic_tensors(key, load_pro4_fn, d69_elliptic_json: Path):
    partial = key.P
    orbit = partial.Orbit
    tables: dict[int, tuple] = {}
    def _get_p4(name: str):
        return sys.modules[name] if name in sys.modules else load_pro4_fn(name)

    p4t_mod = _get_p4("designp4t_lifted_query")
    for mod_name in ELLIPTIC_P4_MODULES:
        mod = p4t_mod if mod_name == "designp4t_lifted_query" else _get_p4(mod_name)
        if hasattr(mod, "WITNESSES"):
            for q, w in mod.WITNESSES.items():
                assert q not in tables
                ts = p4t_mod.build_terms(partial, q, w)
                assert len(ts) == 183
                tables[int(q)] = ts
        elif hasattr(mod, "TABLES"):
            for q, ts in mod.TABLES.items():
                assert q not in tables and len(ts) == 183
                tables[int(q)] = ts
        else:
            raise AssertionError(f"Unexpected elliptic module {mod_name}")

    data_69j = json.loads(Path(d69_elliptic_json).read_text())
    for q_s, raw_terms in data_69j["tables"].items():
        q = int(q_s)
        assert q not in tables
        terms = tuple((int(l), int(r), int(o)) for l, r, o in raw_terms)
        assert len(terms) == 183
        alpha = 1 ^ partial.F.invert(q)
        for i in range(24):
            h_v = 1 << i
            upper = orbit.mul(alpha, h_v) ^ orbit.U.conjugate(h_v)
            for j in range(24):
                n_v = 1 << j
                gold = orbit.mul(h_v, n_v) ^ (orbit.mul(upper, orbit.mul(n_v, n_v)) << 24)
                assert orbit.E.value(terms, h_v, n_v) == gold
        tables[q] = terms

    old_tensor = partial.tensor
    call_counts: Counter = Counter()

    def choose(h):
        if h == 0:
            call_counts[0] += 1
            return old_tensor(0)
        q = partial.F.invert(h)
        if q in tables:
            call_counts[q] += 1
            return tables[q]
        call_counts[-q] += 1
        return old_tensor(h)

    partial.tensor = choose
    try:
        yield call_counts
    finally:
        assert partial.tensor is choose
        partial.tensor = old_tensor


# ============================================================================
# 5. Part 70B6: Converter Window 11/12-Helper Punctures + 18-Qubit Reciprocal Liberators
# ============================================================================
@cache
def _pci_program():
    import cubic_inverse130 as Base

    adj = tuple(v >> 7 for v in Base.ADJUGATE_OUTPUTS)
    affine = tuple((v >> 7) & 255 for v in Base.NORM_OUTPUTS)
    span = {0: 0}
    for j, v in enumerate(adj):
        assert v not in span
        span.update({w ^ v: a ^ (1 << j) for w, a in list(span.items())})
    full = set(span)
    for v in affine:
        assert v not in full
        full.update([w ^ v for w in full])
    assert len(full) == 256

    def compress(mask: int) -> int:
        return (mask & 63) | (span[mask >> 6] << 6)

    cubic = []
    for j, (a, b_m) in enumerate(Base.NORM_GATES):
        weight = sum((((v >> (15 + j)) & 1) << i) for i, v in enumerate(Base.NORM_OUTPUTS))
        cubic.append((a, compress(b_m >> 1), weight, bool(b_m & 1)))
    products = tuple((compress(a), b_m, o) for a, b_m, o in Base.cubic_data()["reassembly"])
    return adj + affine, tuple(cubic), products


@cache
def _cci_setup():
    rows, cubic, _ = _pci_program()
    tail = [b_m >> 6 for _, b_m, _, _ in cubic]
    sub = [tail[0], tail[1]]
    assert tail[0] and tail[1] and tail[0] != tail[1] and tail[2] == (tail[0] ^ tail[1])
    reprs = {0: 0, sub[0]: 1, sub[1]: 2, sub[0] ^ sub[1]: 3}
    small = km.GF2Field(2)
    for reverse in (False, True):
        good = True
        for s in range(4):
            for a in range(4):
                x, y = a & 1, a >> 1
                n0, n1 = s & 1, s >> 1
                d0 = n0 ^ (n1 if reverse else 0)
                d2 = d0 ^ n1
                x ^= d0 & y
                y ^= n1 & x
                x ^= d2 & y
                want = small.mul(a, small.mul(s, s)) if s else a
                good &= (x ^ (y << 1)) == want
        if good:
            return rows, cubic, tuple(sub), reprs, reverse
    raise AssertionError("small field rotation unavailable")


def _pci_inverse_six_cubic(builder, source, target=None, zero_flag=None):
    import cubic_inverse130 as Base
    from field_tensor import parity_pivot
    from tower_inverse import apply_inplace_linear

    if target is None:
        target = builder.alloc_qubits(6)
    assert len(source) == len(target) == 6 and not (set(source) & set(target))
    rows, cubic, products = _pci_program()
    work = builder.alloc_qubits(8)
    for j, (a, b_m) in enumerate(Base.QUADRATIC_GATES):
        view, undo = Base._view_pair(builder, list(source), a, b_m)
        builder.init_and(view[0], view[1], work[j])
        apply_inplace_linear(builder, view, undo)
    apply_inplace_linear(builder, work, rows)
    adj, norm = work[:6], work[6:]
    for j, v in enumerate(Base.NORM_OUTPUTS):
        Base._xor_affine(builder, source, norm[j], v & 127)
    signals = km.array([*source, *adj])
    for a, b_m, o, constant in cubic:
        Base._emit_same_source_product(builder, signals, norm, a, b_m, o, right_constant=constant)
    if zero_flag is not None:
        builder.x(norm)
        builder.ccx(norm[0], norm[1], zero_flag)
        builder.x(norm)
    for a, b_m, o in products:
        left = parity_pivot(builder, signals, a)
        right = parity_pivot(builder, norm, b_m)
        places = [target[j] for j in range(6) if (o >> j) & 1]
        for dest in places[1:]:
            builder.cx(places[0], dest)
        builder.ccx(left, right, places[0])
        for dest in reversed(places[1:]):
            builder.cx(places[0], dest)
        parity_pivot(builder, norm, b_m)
        parity_pivot(builder, signals, a)

    mask = builder.alloc_bits(8)
    builder.hmr(norm, mask[6:])
    for a, b_m, o, constant in cubic:
        Base._emit_same_source_product(builder, signals, mask[6:], a, b_m, o, right_constant=constant, measured=True)
    for j, v in enumerate(Base.NORM_OUTPUTS):
        if v & 1:
            builder.cz(mask[6 + j], True)
        for i in range(6):
            if (v >> (i + 1)) & 1:
                builder.cz(mask[6 + j], source[i])
    builder.hmr(adj, mask[:6])
    for j, (a, b_m) in enumerate(Base.QUADRATIC_GATES):
        weight = sum((((v >> j) & 1) << i) for i, v in enumerate(rows))
        bit = parity_pivot(builder, mask, weight)
        view, undo = Base._view_pair(builder, list(source), a, b_m)
        builder.ccz(bit, view[0], view[1])
        apply_inplace_linear(builder, view, undo)
        parity_pivot(builder, mask, weight)
    builder.free(mask)
    builder.free(work)
    return target


def _cci_inverse_six_cubic(builder, source, target=None, zero_flag=None, *, zero_phase_mask=None):
    import cubic_inverse130 as Base
    from field_tensor import parity_pivot
    from tower_inverse import apply_inplace_linear, rows_from_columns

    if target is not None:
        assert zero_phase_mask is None
        return _pci_inverse_six_cubic(builder, source, target, zero_flag)
    output = builder.alloc_qubits(6)
    assert len(source) == len(output) == 6 and not (set(source) & set(output))
    rows, cubic, sub, reprs, reverse = _cci_setup()
    norm = builder.alloc_qubits(2)
    work = km.array([*output, *norm])
    for j, (a, b_m) in enumerate(Base.QUADRATIC_GATES):
        view, undo = Base._view_pair(builder, list(source), a, b_m)
        builder.init_and(view[0], view[1], work[j])
        apply_inplace_linear(builder, view, undo)
    apply_inplace_linear(builder, work, rows)
    shadows = builder.alloc_qubits(2)
    for j, word in enumerate(sub):
        for i in range(6):
            if (word >> i) & 1:
                builder.cx(output[i], shadows[j])
    signals = km.array([*source, *shadows])
    for j, v in enumerate(Base.NORM_OUTPUTS):
        Base._xor_affine(builder, source, norm[j], v & 127)
    for a, b_m, o, constant in cubic:
        short = (b_m & 63) | (reprs[b_m >> 6] << 6)
        Base._emit_same_source_product(builder, signals, norm, a, short, o, right_constant=constant)
    if zero_flag is not None:
        builder.x(norm)
        builder.ccx(norm[0], norm[1], zero_flag)
        builder.x(norm)
    if zero_phase_mask is not None:
        builder.x(norm)
        builder.ccz(zero_phase_mask[0], norm[0], norm[1])
        builder.x(norm)
    for i, v in enumerate(Base.ADJUGATE_OUTPUTS):
        Base._xor_affine(builder, source, output[i], v & 127)
    data = Base.cubic_data()
    apply_inplace_linear(builder, output, data["to_cubic"])
    if reverse:
        builder.cx(norm[1], norm[0])
    for i in (0, 2, 4):
        builder.ccx(norm[0], output[i + 1], output[i])
    for i in (0, 2, 4):
        builder.ccx(norm[1], output[i], output[i + 1])
    builder.cx(norm[1], norm[0])
    for i in (0, 2, 4):
        builder.ccx(norm[0], output[i + 1], output[i])
    if not reverse:
        builder.cx(norm[1], norm[0])
    apply_inplace_linear(builder, output, rows_from_columns(data["columns"]))

    masks = builder.alloc_bits(4)
    builder.hmr(norm, masks[2:])
    builder.free(norm)
    for a, b_m, o, constant in cubic:
        short = (b_m & 63) | (reprs[b_m >> 6] << 6)
        Base._emit_same_source_product(builder, signals, masks[2:], a, short, o, right_constant=constant, measured=True)
    for j, v in enumerate(Base.NORM_OUTPUTS):
        if v & 1:
            builder.cz(masks[2 + j], True)
        for i in range(6):
            if (v >> (i + 1)) & 1:
                builder.cz(masks[2 + j], source[i])
    builder.hmr(shadows, masks[:2])
    builder.free(shadows)
    shadow_raw = [Base._combine(rows[:6], form) for form in sub]
    raw_rows = shadow_raw + list(rows[6:])
    for j, (a, b_m) in enumerate(Base.QUADRATIC_GATES):
        weight = sum((((v >> j) & 1) << i) for i, v in enumerate(raw_rows))
        if not weight:
            continue
        m = parity_pivot(builder, masks, weight)
        view, undo = Base._view_pair(builder, list(source), a, b_m)
        builder.ccz(m, view[0], view[1])
        apply_inplace_linear(builder, view, undo)
        parity_pivot(builder, masks, weight)
    builder.free(masks)
    return output


def compact_inverse_twelve_18q(builder, source, zero_flag=None, *, zero_phase_mask=None):
    """18-extra-qubit persistent GF(4096) inverse (`65` T / `66` T with `zero_flag`, `0`-T `zero_phase_mask`)."""
    import compact_inverse22 as Owner

    info = Owner.quadratic_basis(12)
    Owner.apply_inplace_linear(builder, source, info["to_tower"])
    left, right = source[:6], source[6:]
    norm = Owner.init_norm(builder, left, right, info["delta"])
    inverse_norm = _cci_inverse_six_cubic(
        builder, norm, zero_flag=zero_flag, zero_phase_mask=zero_phase_mask
    )
    Owner.erase_norm(builder, left, right, norm, info["delta"])
    builder.free(norm)
    target = builder.alloc_qubits(12)
    builder.cx(right, left)
    Owner.xor_product(builder, left, inverse_norm, target[:6])
    builder.cx(right, left)
    Owner.xor_product(builder, right, inverse_norm, target[6:])
    Owner.apply_inplace_linear(builder, target, info["from_tower"])
    Owner.erase_norm_original_basis(builder, target, inverse_norm)
    builder.free(inverse_norm)
    Owner.apply_inplace_linear(builder, source, info["from_tower"])
    return target


def packed_phase_trace_quotient_six(builder, denominator, numerator):
    """8-helper, 20-T GF(64) quantum-numerator trace quotient (`-2` helpers vs D68)."""
    import cubic_inverse130 as Base
    import cubic_trace_quotient20 as Original
    from field_tensor import parity_pivot
    from tower_inverse import apply_inplace_linear

    if len(denominator) != 6 or len(numerator) != 6:
        raise ValueError("two six-bit words are required")
    wires = [*denominator, *numerator]
    if not all(isinstance(w, km.q) for w in wires):
        raise TypeError("both source words must be quantum")
    if len(set(wires)) != 12:
        raise ValueError("two disjoint quantum words are required")
    before = builder.num_allocated_qubits
    source = denominator
    rows, cubic, products = _pci_program()
    work = builder.alloc_qubits(8)
    for j, (a, b_m) in enumerate(Base.QUADRATIC_GATES):
        view, undo = Base._view_pair(builder, list(source), a, b_m)
        builder.init_and(view[0], view[1], work[j])
        apply_inplace_linear(builder, view, undo)
    apply_inplace_linear(builder, work, rows)
    adj, norm = work[:6], work[6:]
    for j, v in enumerate(Base.NORM_OUTPUTS):
        Base._xor_affine(builder, source, norm[j], v & 127)
    signals = km.array([*source, *adj])
    for a, b_m, o, constant in cubic:
        Base._emit_same_source_product(builder, signals, norm, a, b_m, o, right_constant=constant)
    for (a, b_m, _), (_, _, trace_row) in zip(products, Original.contracted_terms(), strict=True):
        l_p = parity_pivot(builder, signals, a)
        r_p = parity_pivot(builder, norm, b_m)
        t_p = parity_pivot(builder, numerator, trace_row)
        builder.ccz(l_p, r_p, t_p)
        parity_pivot(builder, numerator, trace_row)
        parity_pivot(builder, norm, b_m)
        parity_pivot(builder, signals, a)
    mask = builder.alloc_bits(8)
    builder.hmr(norm, mask[6:])
    for a, b_m, o, constant in cubic:
        Base._emit_same_source_product(builder, signals, mask[6:], a, b_m, o, right_constant=constant, measured=True)
    for j, v in enumerate(Base.NORM_OUTPUTS):
        if v & 1:
            builder.cz(mask[6 + j], True)
        for i in range(6):
            if (v >> (i + 1)) & 1:
                builder.cz(mask[6 + j], source[i])
    builder.hmr(adj, mask[:6])
    for j, (a, b_m) in enumerate(Base.QUADRATIC_GATES):
        weight = sum((((v >> j) & 1) << i) for i, v in enumerate(rows))
        bit = parity_pivot(builder, mask, weight)
        view, undo = Base._view_pair(builder, list(source), a, b_m)
        builder.ccz(bit, view[0], view[1])
        apply_inplace_linear(builder, view, undo)
        parity_pivot(builder, mask, weight)
    builder.free(mask)
    builder.free(work)
    assert builder.num_allocated_qubits == before


def make_wfr_70b6(events_out: dict | None = None):
    """Adaptive `11`-helper `window_forward_retained_flag.emit` (`70B6`):
    - Loop 1: `k1 = min(12, free_helpers)` (`11` @ Q=890 -> `13` T vs `14` T = `-12` T across 12 RHSs)
    - Loop 2: `k2 = min(12, free_helpers)` (`11` @ Q=890 -> `13` T vs `24` raw T = `-132` raw T / `-12` net post-pass T)
    """
    from coherent_border import toggle_zero
    from monic_forney import F as FIELD, add_scaled
    from raw_window_tensor import evaluate
    from tower_inverse import kernel, phase_product, xor_product

    def emit_wfr_70b6(builder, F, G, q0, q1, rhss, record_flag, third_flag, *, pre_evaluated_F: bool = False):
        m = len(G) - 1
        assert m >= 1 and len(F) == m + 2 and len(rhss) == 2
        assert all(len(rhs) == m + 3 for rhs in rhss)
        words = [*F, *G, q0, q1, *rhss[0], *rhss[1]]
        assert all(len(word) == 12 for word in words)
        wires = [wire for word in words for wire in word]
        assert all(isinstance(wire, km.q) for wire in wires)
        assert len(set(wires)) == len(wires), "source, head, or target views overlap"
        assert callable(record_flag)
        assert len(third_flag) == 1 and isinstance(third_flag[0], km.q)
        assert third_flag[0] not in set(wires)

        witnesses = (q1, F[-1], G[-1])
        flags = []
        for witness in witnesses[:2]:
            flag = builder.alloc_qubits(1)
            toggle_zero(builder, witness, flag[0])
            flags.append(flag)
        f, middle = flags
        third = third_flag

        def source_form():
            masked = builder.alloc_qubits(12)
            builder.init_and(f[0], q0, masked)
            builder.cx(masked, q0)
            for rhs in rhss:
                xor_product(builder, q0, rhs[-1], rhs[-2])
            builder.cx(masked, q0)
            builder.del_and(f[0], q0, masked)
            builder.free(masked)

        if not pre_evaluated_F:
            evaluate(builder, F, m)
        evaluate(builder, G, m)
        for point in range(m):
            add_scaled(builder, G[point], F[point], point)
        source_form()
        for rhs in rhss:
            low = rhs[:m]
            k, y, h = rhs[m:]
            product = builder.alloc_qubits(12)
            builder.cx(f[0], q1[0])
            xor_product(builder, q1, h, product)
            builder.cx(f[0], q1[0])

            k1 = max(0, min(12, _free_helpers(builder, 890)))
            tmp1 = builder.alloc_qubits(k1) if k1 else ()
            if k1:
                builder.init_and(middle[0], product[:k1], tmp1)
                builder.cx(tmp1, product[:k1])
            if k1 < 12:
                builder.cswap(middle[0], product[k1:], F[-1][k1:])
            builder.cswap(middle[0], h, y)
            for point, (coefficient, target) in enumerate(zip(F[:m], low)):
                add_scaled(builder, product, y, point)
                xor_product(builder, coefficient, y, target)
                add_scaled(builder, product, y, point)
            builder.cswap(middle[0], h, y)
            if k1 < 12:
                builder.cswap(middle[0], product[k1:], F[-1][k1:])
            if k1:
                builder.cx(tmp1, product[:k1])
                builder.del_and(middle[0], product[:k1], tmp1)
                builder.free(tmp1)

            k2 = max(0, min(12, _free_helpers(builder, 890)))
            tmp2 = builder.alloc_qubits(k2) if k2 else ()
            if k2:
                builder.init_and(middle[0], h[:k2], tmp2)
                builder.cx(tmp2, y[:k2])
            if k2 < 12:
                builder.ccx(middle[0], h[k2:], y[k2:])

            builder.cx(G[-1], k)
            builder.cx(G[-1], y)
            builder.ccx(third[0], k, G[-1])
            builder.cx(G[-1], y)
            builder.cx(G[-1], k)

            builder.cx(middle[0], f[0])
            builder.x(f[0])
            builder.ccx(f[0], h, k)
            builder.x(f[0])
            builder.cx(middle[0], f[0])
            for point, (coefficient, target) in enumerate(zip(G[:m], low)):
                square = FIELD.mul(point, point)
                add_scaled(builder, y, k, point)
                add_scaled(builder, product, k, square)
                xor_product(builder, coefficient, k, target)
                add_scaled(builder, product, k, square)
                add_scaled(builder, y, k, point)
            builder.cx(middle[0], f[0])
            builder.x(f[0])
            builder.ccx(f[0], h, k)
            builder.x(f[0])
            builder.cx(middle[0], f[0])

            builder.cx(G[-1], k)
            builder.cx(G[-1], y)
            builder.ccx(third[0], k, G[-1])
            builder.cx(G[-1], y)
            builder.cx(G[-1], k)

            if k2 < 12:
                builder.ccx(middle[0], h[k2:], y[k2:])
            if k2:
                builder.cx(tmp2, y[:k2])
                builder.del_and(middle[0], h[:k2], tmp2)
                builder.free(tmp2)

            if events_out is not None:
                events_out.setdefault("wfr_70b6_rhs_helpers", []).append((k1, k2))

            mask = builder.alloc_bits(12)
            builder.hmr(product, mask)
            builder.free(product)
            phase_product(builder, q1, h, mask, kernel(12))
            for bit in range(12):
                builder.ccz(mask[bit], f[0], h[bit])
            builder.free(mask)
        source_form()
        for point in range(m):
            add_scaled(builder, G[point], F[point], point)
        evaluate(builder, G, m, True)
        if not pre_evaluated_F:
            evaluate(builder, F, m, True)
        for slot, flag in enumerate(flags):
            mask = builder.alloc_bits(1)
            builder.hmr(flag, mask)
            builder.free(flag)
            record_flag(slot, mask)

    return emit_wfr_70b6


def make_wth_70b6(WTH_mod, D63_mod, D68_mod, prev_wth, events_out: dict | None = None):
    """Adaptive `11/12`-helper Loop 1 `window_transpose_handoff.emit` (`70B6`):
    Uses `k_x0 = min(12, free_helpers - 12)` (`11` @ Q=890 -> `13` T vs `14` T = `-12` T across 12 RHSs,
    or `12` when `third_flag is None`), while dispatching Loop 2's masked multiply dynamically through
    `D68_mod.masked_mul_karatsuba64` so `P4AI` (`55` T) and `D68` recorders execute identically.
    """
    from coherent_border import toggle_zero
    from monic_forney import add_scaled
    from raw_window_tensor import evaluate
    from tower_inverse import kernel, phase_product, xor_product

    FIELD = WTH_mod.FIELD
    ThirdFlagHandoff = WTH_mod.ThirdFlagHandoff

    def emit_wth_70b6(builder, F, G, q0, q1, rhss, record_flag, third_flag=None, *, pre_evaluated_F: bool = False):
        if D63_mod._is_d63_disabled(builder):
            return prev_wth(builder, F, G, q0, q1, rhss, record_flag, third_flag=third_flag, pre_evaluated_F=pre_evaluated_F)

        m = len(G) - 1
        assert m >= 1 and len(F) == m + 2 and len(rhss) == 2
        assert all(len(rhs) == m + 3 for rhs in rhss)
        words = [*F, *G, q0, q1, *rhss[0], *rhss[1]]
        assert all(len(word) == 12 for word in words)
        wires = [wire for word in words for wire in word]
        assert all(isinstance(wire, km.q) for wire in wires)
        assert len(set(wires)) == len(wires), "source, head, or target views overlap"
        assert callable(record_flag)
        if third_flag is not None:
            assert len(third_flag) == 1 and isinstance(third_flag[0], km.q)
            assert third_flag[0] not in set(wires)
        witnesses = (q1, F[-1], G[-1])

        def query(slot):
            flag = builder.alloc_qubits(1)
            toggle_zero(builder, witnesses[slot], flag[0])
            return flag

        def release(slot, flag):
            mask = builder.alloc_bits(1)
            builder.hmr(flag, mask)
            builder.free(flag)
            record_flag(slot, mask)

        def phase_moment(moment, coefficients, low, power):
            mask = builder.alloc_bits(12)
            builder.hmr(moment, mask)
            builder.free(moment)
            for point, (c, y) in enumerate(zip(coefficients, low)):
                factor = FIELD.pow(point, power)
                if factor:
                    phase_product(
                        builder,
                        c,
                        y,
                        mask,
                        tuple((a, b_m, FIELD.mul(out, factor)) for a, b_m, out in kernel(12)),
                    )
            builder.free(mask)

        def phase_moment_k(moment_k, coefficients, low):
            k_len = len(moment_k)
            mask_k = builder.alloc_bits(k_len)
            builder.hmr(moment_k, mask_k)
            builder.free(moment_k)
            pad = 12 - k_len
            z_pad = builder.alloc_bits(pad) if pad else ()
            if pad:
                builder.bit_store(z_pad, False)
                mask12 = km.array([*mask_k, *z_pad])
            else:
                mask12 = mask_k
            for point, (c, y) in enumerate(zip(coefficients, low)):
                phase_product(builder, c, y, mask12, kernel(12))
            if pad:
                builder.free(z_pad)
            builder.free(mask_k)

        def shared_source_form_with_f(f):
            masked = builder.alloc_qubits(12)
            builder.init_and(f[0], q0, masked)
            builder.cx(masked, q0)
            for rhs in rhss:
                xor_product(builder, q0, rhs[-2], rhs[-1])
            builder.cx(masked, q0)
            builder.del_and(f[0], q0, masked)
            builder.free(masked)

        if not pre_evaluated_F:
            evaluate(builder, F, m)
        evaluate(builder, G, m)

        f = query(0)
        shared_source_form_with_f(f)
        middle = query(1)

        for rhs_idx, rhs in enumerate(rhss):
            low = rhs[:m]
            h3, h2, h1 = rhs[m:]
            k_x0 = max(6, min(12, _free_helpers(builder, 890) - 12))
            x0_k = builder.alloc_qubits(k_x0)
            x1 = builder.alloc_qubits(12)
            if k_x0 < 12:
                builder.cswap(middle[0], h1[k_x0:], h2[k_x0:])
                x0_view = km.array([*x0_k, *h2[k_x0:]])
            else:
                x0_view = x0_k
            for point, (c, y) in enumerate(zip(F[:m], low)):
                add_scaled(builder, x0_view, x1, point)
                xor_product(builder, c, y, x0_view)
                add_scaled(builder, x0_view, x1, point)
            builder.cx(h1[:k_x0], h2[:k_x0])
            builder.ccx(middle[0], x0_k, h1[:k_x0])
            builder.cx(h1[:k_x0], h2[:k_x0])
            builder.cx(x0_k, h2[:k_x0])
            if k_x0 < 12:
                builder.cswap(middle[0], h1[k_x0:], h2[k_x0:])
            phase_moment_k(x0_k, F[:m], low)
            if events_out is not None:
                events_out.setdefault("wth_70b6_kx0", []).append(k_x0)

            masked10 = builder.alloc_qubits(10)
            builder.init_and(middle[0], q1[2:], masked10)
            builder.cx(masked10, q1[2:])
            if rhs_idx == 0:
                builder.cswap(middle[0], q1[:2], F[-1][:2])
            builder.cx(f[0], q1[0])
            xor_product(builder, q1, x1, h1)
            builder.cx(f[0], q1[0])
            if rhs_idx == len(rhss) - 1:
                builder.cswap(middle[0], q1[:2], F[-1][:2])
            builder.cx(masked10, q1[2:])
            builder.del_and(middle[0], q1[2:], masked10)
            builder.free(masked10)
            phase_moment(x1, F[:m], low, 1)

        third = query(2) if third_flag is None else third_flag
        for rhs in rhss:
            h3, h2, h1 = rhs[m:]
            builder.cswap(third[0], h1, h3)
            builder.cx(middle[0], f[0])
            builder.cx(third[0], f[0])
            builder.x(f[0])
            builder.ccx(f[0], h3, h1)
            builder.x(f[0])
            builder.cx(third[0], f[0])
            builder.cx(middle[0], f[0])
            builder.cswap(middle[0], h1, h2)

        release(0, f)
        builder.cx(middle, third)
        release(1, middle)
        c12 = third

        for rhs_index, rhs in enumerate(rhss):
            low = rhs[:m]
            h3, h2, h1 = rhs[m:]
            y1, y2 = builder.alloc_qubits(12), builder.alloc_qubits(12)
            for point, (c, y) in enumerate(zip(G[:m], low)):
                square = FIELD.mul(point, point)
                add_scaled(builder, h3, y1, point)
                add_scaled(builder, h3, y2, square)
                xor_product(builder, c, y, h3)
                add_scaled(builder, h3, y2, square)
                add_scaled(builder, h3, y1, point)
            builder.ccx(c12[0], y1, h1)
            phase_moment(y1, G[:m], low, 1)

            middle = query(1)
            mh_avail = min(12, D68_mod._free_helpers(builder, 890))
            D68_mod.masked_mul_karatsuba64(builder, middle[0], q1, y2, h2, max_helpers=mh_avail)
            builder.cswap(middle[0], h1, h2)
            phase_moment(y2, G[:m], low, 2)
            if rhs_index == 0:
                release(1, middle)

        builder.cx(middle, c12)
        third = c12
        f = query(0)
        for rhs in rhss:
            h3, h2, h1 = rhs[m:]
            builder.cx(middle[0], f[0])
            builder.cx(third[0], f[0])
            builder.x(f[0])
            builder.ccx(f[0], h3, h1)
            builder.x(f[0])
            builder.cx(third[0], f[0])
            builder.cx(middle[0], f[0])
            builder.cswap(third[0], h1, h3)

        release(1, middle)
        shared_source_form_with_f(f)
        release(0, f)
        evaluate(builder, G, m, True)
        if not pre_evaluated_F:
            evaluate(builder, F, m, True)
        return ThirdFlagHandoff(builder, third, G[-1])

    return emit_wth_70b6


@contextmanager
def install_70b6_converter_upgrades(env, events_out: dict | None = None):
    import compact_inverse22 as CI22
    import cubic_trace_quotient20 as CTQ20
    import gauge_park_lender as GPL
    import quotient_phase62 as QP62
    import window_forward_retained_flag as WFR
    import window_transpose_handoff as WTH

    D63_mod = env.merge_modules["63"]
    D68_mod = env.merge_modules["68"]

    orig_wfr = WFR.emit
    orig_wth = WTH.emit
    orig_ci22 = CI22.compact_inverse_twelve
    orig_gpl_inv = GPL._inverse22
    orig_ctq = CTQ20.phase_trace_quotient_six
    orig_qp62_ptq = QP62.phase_trace_quotient_six

    WFR.emit = make_wfr_70b6(events_out)
    WTH.emit = make_wth_70b6(WTH, D63_mod, D68_mod, orig_wth, events_out)
    CI22.compact_inverse_twelve = compact_inverse_twelve_18q
    GPL._inverse22 = compact_inverse_twelve_18q
    CTQ20.phase_trace_quotient_six = packed_phase_trace_quotient_six
    QP62.phase_trace_quotient_six = packed_phase_trace_quotient_six
    try:
        yield
    finally:
        QP62.phase_trace_quotient_six = orig_qp62_ptq
        CTQ20.phase_trace_quotient_six = orig_ctq
        GPL._inverse22 = orig_gpl_inv
        CI22.compact_inverse_twelve = orig_ci22
        WTH.emit = orig_wth
        WFR.emit = orig_wfr


# ============================================================================
# 6. Part 70B7: Endpoint Seed Degree-2 Cubing + Merged Fold Order-Swap + 0-T Padding Flag Deferral
#    (-56 static / -46.0 mean T at Q=890; -44 static / -34.0 mean T at Q=889)
# ============================================================================
def _gf2_solve_70b7(A, B):
    import numpy as np

    m, n = A.shape
    aug = np.hstack([A.copy().astype(np.uint8), B.copy().astype(np.uint8)])
    row = 0
    for col in range(n):
        nz = np.where(aug[row:, col] == 1)[0]
        assert len(nz) > 0
        p = row + int(nz[0])
        if p != row:
            aug[[row, p]] = aug[[p, row]]
        elim = np.where(aug[:, col] == 1)[0]
        elim = elim[elim != row]
        aug[elim] ^= aug[row]
        row += 1
    assert not np.any(aug[row:, n:] == 1)
    return aug[:n, n:]


@cache
def _cube12_plan_70b7():
    import numpy as np

    cubes = [F12.mul(x, F12.mul(x, x)) for x in range(4096)]
    lin_b = [0] * 12
    quad_b = [{} for _ in range(12)]
    for i in range(12):
        c_i = cubes[1 << i]
        for b in range(12):
            if (c_i >> b) & 1:
                lin_b[b] |= 1 << i
    for i in range(12):
        for j in range(i + 1, 12):
            c_ij = cubes[(1 << i) | (1 << j)] ^ cubes[1 << i] ^ cubes[1 << j]
            for b in range(12):
                if (c_ij >> b) & 1:
                    quad_b[b][(i, j)] = 1

    gen = 2
    while F12.pow(gen, 4095) != 1 or any(F12.pow(gen, 4095 // p) == 1 for p in (3, 5, 7, 13)):
        gen += 1
    zeta16 = F12.pow(gen, 4095 // 15)
    omega4 = F12.pow(zeta16, 5)
    eta = zeta16
    f4_basis = (1, omega4, eta, F12.mul(eta, omega4))

    theta = 2
    while True:
        cols12 = [F12.mul(b16, F12.pow(theta, d)) for d in range(3) for b16 in f4_basis]
        B12 = np.array([[(c >> bit) & 1 for c in cols12] for bit in range(12)], dtype=np.uint8)
        if np.linalg.matrix_rank(B12 % 2) == 12:
            to_coords = _gf2_solve_70b7(B12, np.eye(12, dtype=np.uint8))
            break
        theta += 1

    pts_t = (None, 0, 1, omega4, 1 ^ omega4, eta, eta ^ 1)
    and_pairs = []
    for pt in pts_t:
        z_cols = []
        for j in range(12):
            c = to_coords[:, j]
            a_vals = [0, 0, 0]
            for d in range(3):
                for m in range(4):
                    if c[4 * d + m]:
                        a_vals[d] ^= f4_basis[m]
            zv = (
                a_vals[2]
                if pt is None
                else (a_vals[0] ^ F12.mul(pt, a_vals[1]) ^ F12.mul(F12.mul(pt, pt), a_vals[2]))
            )
            zv_bits = np.array([(zv >> bit) & 1 for bit in range(12)], dtype=np.uint8)
            z_cols.append((to_coords[0:4, :] @ zv_bits) & 1)
        z_cols = np.array(z_cols, dtype=np.uint8).T
        u0, u1, v0, v1 = [sum(int(z_cols[r, j]) << j for j in range(12)) for r in range(4)]
        and_pairs.extend([(u0, u1), (v0, v1), (u0 ^ v0, u1 ^ v1), (u0 ^ v1, u1 ^ v0 ^ v1)])

    pair_list = [(i, j) for i in range(12) for j in range(i + 1, 12)]
    pair_idx = {ij: k for k, ij in enumerate(pair_list)}
    M_quad = np.zeros((66, 28), dtype=np.uint8)
    M_diag = np.zeros((12, 28), dtype=np.uint8)
    for col, (ma, mb) in enumerate(and_pairs):
        for i in range(12):
            if ((ma >> i) & 1) and ((mb >> i) & 1):
                M_diag[i, col] = 1
        for i, j in pair_list:
            if (((ma >> i) & 1) & ((mb >> j) & 1)) ^ (((ma >> j) & 1) & ((mb >> i) & 1)):
                M_quad[pair_idx[(i, j)], col] = 1

    T_quad = np.zeros((66, 12), dtype=np.uint8)
    for b in range(12):
        for ij in quad_b[b]:
            T_quad[pair_idx[ij], b] = 1
    W28 = _gf2_solve_70b7(M_quad, T_quad)
    terms28 = tuple((ma, mb, sum(int(W28[k, b]) << b for b in range(12))) for k, (ma, mb) in enumerate(and_pairs))
    diag_out = (M_diag @ W28) & 1
    linear_cols12 = tuple(cubes[1 << i] ^ sum(int(diag_out[i, b]) << b for b in range(12)) for i in range(12))
    anf_lin_cols = tuple(sum(((lin_b[b] >> i) & 1) << b for b in range(12)) for i in range(12))
    anf_quad_pairs = tuple(
        (i, j, m_mask)
        for i, j in pair_list
        if (m_mask := sum(quad_b[b].get((i, j), 0) << b for b in range(12)))
    )

    for x in range(4096):
        val = 0
        for i in range(12):
            if (x >> i) & 1:
                val ^= linear_cols12[i]
        for ma, mb, out_w in terms28:
            if ((ma & x).bit_count() & 1) and ((mb & x).bit_count() & 1):
                val ^= out_w
        assert val == cubes[x]

    return terms28, linear_cols12, anf_lin_cols, anf_quad_pairs


def xor_cube12(builder, source, target=None):
    """Compute `target ^= source^3` in `GF(2^12)` in `28` Toffolis and `0` extra helpers."""
    from quantum_reciprocal import xor_linear

    if target is None:
        target = builder.alloc_qubits(12)
    assert len(source) == len(target) == 12 and not (set(source) & set(target))
    terms28, linear_cols12, _, _ = _cube12_plan_70b7()
    xor_linear(builder, source, target, linear_cols12)
    for ma, mb, out_w in terms28:
        pa = (ma & -ma).bit_length() - 1
        mb2 = mb ^ (ma if ((mb >> pa) & 1) else 0)
        pb = (mb2 & -mb2).bit_length() - 1
        ma2 = ma ^ (mb2 if ((ma >> pb) & 1) else 0)
        a_others = [k for k in range(12) if k not in (pa, pb) and ((ma2 >> k) & 1)]
        b_others = [k for k in range(12) if k not in (pa, pb) and ((mb2 >> k) & 1)]
        for k in a_others:
            builder.cx(source[k], source[pa])
        for k in b_others:
            builder.cx(source[k], source[pb])
        c1 = (mb >> pa) & 1
        c2 = (ma >> pb) & 1
        if c2:
            builder.cx(source[pb], source[pa])
        if c1:
            builder.cx(source[pa], source[pb])
        places = [target[j] for j in range(12) if (out_w >> j) & 1]
        for dest in places[1:]:
            builder.cx(places[0], dest)
        builder.ccx(source[pa], source[pb], places[0])
        for dest in reversed(places[1:]):
            builder.cx(places[0], dest)
        if c1:
            builder.cx(source[pa], source[pb])
        if c2:
            builder.cx(source[pb], source[pa])
        for k in reversed(b_others):
            builder.cx(source[k], source[pb])
        for k in reversed(a_others):
            builder.cx(source[k], source[pa])
    return target


def erase_cube12(builder, source, cube_reg):
    """Erase `cube_reg == source^3` in `0` Toffolis via HMR + exact degree-2 ANF `cz`/`ccz`."""
    from field_tensor import parity_pivot

    _, _, anf_lin_cols, anf_quad_pairs = _cube12_plan_70b7()
    mT = builder.alloc_bits(12)
    builder.hmr(cube_reg, mT)
    builder.free(cube_reg)
    for i, m_mask in enumerate(anf_lin_cols):
        if m_mask:
            bit = parity_pivot(builder, mT, m_mask)
            builder.cz(bit, source[i])
            parity_pivot(builder, mT, m_mask)
    for i, j, m_mask in anf_quad_pairs:
        bit = parity_pivot(builder, mT, m_mask)
        builder.ccz(bit, source[i], source[j])
        parity_pivot(builder, mT, m_mask)
    builder.free(mT)


@contextmanager
def install_70b7_endpoint_seed_fold(mux_mod, events_out: dict | None = None):
    import endpoint_fold_puncture as EFP
    import reopen_endpoint_direct_square_seed as Seed
    import two_endpoint_fold_aligned_pad as PadA
    import two_endpoint_fold_lowspace as FoldL

    orig_seed_prefix = Seed.prefix
    orig_pad_fwd = PadA.forward
    orig_pad_cls = PadA.closing
    orig_efp_inv = EFP.compact_inverse_twelve

    pending_z: list = []
    stats = dict(seed_cube_calls=0, pad_fwd_calls=0, pad_cls_calls=0, zero_phase_repaid=0)

    def prefix_70b7(builder, u, v, N):
        fh = _free_helpers(builder, 890)
        if fh < 23:
            return orig_seed_prefix(builder, u, v, N)
        R = Seed.R
        mN = R.inverse_replace(builder, N)
        R.power_map(builder, N, 2)
        mu = R.product_replace(builder, u, N)
        R.power_map(builder, N, 2048)
        t_cube_q = xor_cube12(builder, N)
        if _free_helpers(builder, 890) >= 12:
            mv = R.product_replace(builder, v, t_cube_q)
        else:
            mv = mux_mod.consume(builder, v, t_cube_q)
        erase_cube12(builder, N, t_cube_q)
        zero_msv = R.init_classical(builder, 12)
        stats["seed_cube_calls"] += 1
        return mN, mu, mv, zero_msv

    def _pad_fanout(builder, P, N, D):
        zero = builder.alloc_qubits(1)
        FoldL.F.toggle_zero(builder, D[0], zero[0])
        helper = builder.alloc_qubits(1)
        for i in range(12):
            builder.init_and(zero[0], N[i], helper[0])
            for word, coefficient in zip(P, (PadA.PAD_CONSTANT, PadA.PAD_LINEAR)):
                column = PadA.C.B.FIELD.mul(coefficient, 1 << i)
                for j in range(12):
                    if (column >> j) & 1:
                        builder.cx(helper[0], word[j])
            builder.del_and(zero[0], N[i], helper[0])
        builder.free(helper)
        z_mask = builder.alloc_bits(1)
        builder.hmr(zero, z_mask)
        builder.free(zero)
        return z_mask

    def pad_forward_70b7(builder, P, N, D, *, rank1_flag=None, orderflag=None):
        owned = rank1_flag is None
        rank1 = builder.alloc_qubits(1) if owned else FoldL.C.km.array([rank1_flag])
        if owned:
            FoldL.F.toggle_zero(builder, N, rank1[0])
        builder.cswap(rank1[0], D[0], D[1])
        masks = FoldL.core_forward(builder, P, N, D)
        z_fwd = _pad_fanout(builder, P, N, D)
        FoldL.combined_D_swap(builder, D, rank1[0], orderflag)
        if orderflag is not None:
            builder.cswap(rank1[0], P[0], P[1])
            builder.cx(rank1[0], orderflag)
            builder.cswap(orderflag, P[0], N)
            builder.cx(rank1[0], orderflag)
        else:
            FoldL.F.rotate(builder, P, N, rank1[0])
        stats["pad_fwd_calls"] += 1
        return rank1, (masks, z_fwd), owned

    def pad_closing_70b7(builder, P, N, D, record, *, orderflag=None):
        rank1, packed_masks, owned = record
        masks, z_fwd = packed_masks
        if orderflag is not None:
            builder.cx(rank1[0], orderflag)
            builder.cswap(orderflag, P[0], N)
            builder.cx(rank1[0], orderflag)
            builder.cswap(rank1[0], P[0], P[1])
        else:
            FoldL.F.rotate(builder, P, N, rank1[0], True)
        FoldL.combined_D_swap(builder, D, rank1[0], orderflag)
        z_rev = _pad_fanout(builder, P, N, D)
        builder.cx(z_fwd, z_rev)
        builder.free(z_fwd)
        assert not pending_z
        pending_z.append((id(builder), tuple(D[0]), z_rev))
        FoldL.core_closing(builder, P, N, D, masks)
        assert not pending_z, "pending_z not consumed in EFP.compact_inverse_twelve"
        builder.cswap(rank1[0], D[0], D[1])
        if owned:
            FoldL.F.erase_zero(builder, N, rank1)
            builder.free(rank1)
        stats["pad_cls_calls"] += 1

    def efp_compact_inv_70b7(builder, source):
        if pending_z:
            bid, src_tup, z_mask = pending_z.pop()
            assert bid == id(builder) and tuple(source) == src_tup
            rec = compact_inverse_twelve_18q(builder, source, zero_phase_mask=z_mask)
            builder.free(z_mask)
            stats["zero_phase_repaid"] += 1
            return rec
        return compact_inverse_twelve_18q(builder, source)

    Seed.prefix = prefix_70b7
    PadA.forward = pad_forward_70b7
    PadA.closing = pad_closing_70b7
    EFP.compact_inverse_twelve = efp_compact_inv_70b7
    try:
        yield stats
        if events_out is not None:
            events_out["70B7"] = dict(stats)
    finally:
        EFP.compact_inverse_twelve = orig_efp_inv
        PadA.closing = orig_pad_cls
        PadA.forward = orig_pad_fwd
        Seed.prefix = orig_seed_prefix

