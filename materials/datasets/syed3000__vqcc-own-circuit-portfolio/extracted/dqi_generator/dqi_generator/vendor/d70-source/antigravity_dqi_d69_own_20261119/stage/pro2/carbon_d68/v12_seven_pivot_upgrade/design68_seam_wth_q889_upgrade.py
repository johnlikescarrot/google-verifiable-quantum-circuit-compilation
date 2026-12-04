#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Design 68 Merged-Base Upgrade (`68A + 68B` + Width-Adaptive `Q <= 889` Readiness `68W`, `--pivots 3` ONLY):
`100%` Non-Key Converter + Outer/Finish/Seam Upgrade Saving **`-111` Raw Static, `-111` Final Static, and `-111.0` Mean Toffolis**
Over `Design 67` (`363,282 -> 363,171` raw T `[M]`, `363,106 -> 362,995` final static T `[Mo]`, `362,319.58 -> 362,208.58` mean T `[Mo]`):

  1. `68A` (`Outer/Finish/Seam` — `finish_outer_seam.outer_closing_with_inverse`, Converter/Seam-Only, Non-Key: **YES**):
     Defers `rec_s_mask = erase_inverse_word(builder, s, reciprocal, True)` (`0` T vs `27` T) across the
     `s`-preserving `Outer.core.emit(..., closing=True)` call and merges `builder.cx(rec_s_mask, odd_lead_mask)`
     into `Outer.paired_scale.multiply_closing(builder, [H, q], s, odd_lead_mask)` (`0` extra T):
     saves **`-27` raw static T, `-27` final static T, and `-27.0` mean T** (`27 * 4095 / 4096 = 26.9934` uniform-HMR mean T).

  2. `68B` (`Converter Window Transpose` — `window_transpose_handoff.emit`, `100%` Converter-Only, Non-Key: **YES**):
     Retains the combined quantum predicate `c12 = middle ^ third` (`1`q) coherently across both RHS iterations
     of Loop 2 (`G[:m]` moment pass + `(middle & q1) * y2` pass) in all `6` calls to `window_transpose_handoff.emit`
     (`WINDOWS = {17, 14, 11}` x `2` directions), fitting `(middle & q1) * y2` inside the remaining `11` helper qubits
     (`879 + 11 = 890` exact; and `10` or `6` helper qubits at `Q <= 889`) via an `11`-helper `GF(64)`-Karatsuba
     masked multiplier (`58` T vs `54` T = `+4` T/RHS = `+8` T/call) while eliminating **both** redundant `12`-bit
     `third = query(2)` (`toggle_zero`) re-queries (`-22` T/call) and both `release_combined_12` HMR rounds:
     saves **`-14` T/call x `6` calls = `-84` raw static T, `-84` final static T, and `-84.0` mean T**
     (`0` `retain_pass.py` or MF overlap).

  3. `68W` (`Zero-Overhead Width-Adaptive Q <= 889 Readiness` — `0` T at `Q = 890`, automatic at `--max-qubits 889`):
     - `66A` (`phase_affine_quotient`): `24`-helper mode (`232` T vs `231` T = `+15` T across `15` calls at `Q = 889`),
       eliminating all `90` Packet-return `Q = 890` allocations.
     - `68B` (`window_transpose_handoff.emit`): `10`-helper (`59` T) / `6`-helper (`63` T) `GF(64)`-Karatsuba mode when
       `max_q - resident < 11`, eliminating all `12` `WTH` `masked` `Q = 890` allocations.
     - `67B` (`_cond_scale_phase_b`): supports `max_helpers` down to `8` (`10`-helper mode costs `+1` T at `Q = 889`,
       removing the `assert max_helpers == 11` crash).
     - `62A` (`phase_quotients12`): `12`-helper (`24` total helpers, `Q = 889`) `3`-bit `GF(8)` norm puncture (`x ^ 6*y`,
       `12` terms out of `15` in `kernel(6)` = `81` static T vs `84` T fallback, saving `-45` T at `Q = 889`).
"""
from __future__ import annotations
from contextlib import contextmanager
from functools import cache
import inspect
import kickmix as km

REPLACED_FUNCTIONS_68A = (
    'finish_outer_seam.outer_closing_with_inverse (100% Outer/Finish/Seam; Non-Key: YES; -27 static & -27.0 mean T)',
)
REPLACED_FUNCTIONS_68B = (
    'window_transpose_handoff.emit (100% Converter-Only; Non-Key: YES; -14 T/call x 6 = -84 static & -84.0 mean T)',
    'transpose14_window.transpose_tensor.emit (alias synchronized with window_transpose_handoff.emit)',
)


def _unwrap_builder(builder):
    rb = builder
    while hasattr(rb, 'builder'):
        rb = rb.builder
    return rb


def _get_max_q(builder, default: int = 890) -> int:
    rb = _unwrap_builder(builder)
    mq = getattr(rb, 'max_qubits', None)
    if callable(mq):
        mq = mq()
    if isinstance(mq, int) and 0 < mq <= 1024:
        return mq
    mq2 = getattr(rb, '_max_qubits', None)
    if isinstance(mq2, int) and 0 < mq2 <= 1024:
        return mq2
    if hasattr(rb, 'b'):
        mq3 = getattr(rb.b, '_max_qubits', None)
        if isinstance(mq3, int) and 0 < mq3 <= 1024:
            return mq3
    return default


def _free_helpers(builder, default_max: int = 890) -> int:
    from gauge_park_lender import GaugeLender
    from no_loan_axis_middle import NoLoanGaugeLender

    rb = _unwrap_builder(builder)
    max_q = _get_max_q(rb, default_max)
    loan_bonus = 1 if (
        isinstance(builder, GaugeLender)
        and not isinstance(builder, NoLoanGaugeLender)
        and builder.enabled
        and builder.idle
    ) else 0
    return (max_q - rb.num_allocated_qubits) + loan_bonus


def _can_hold(builder, extra_q: int, default_max: int = 890) -> bool:
    return _free_helpers(builder, default_max) >= extra_q


# ============================================================================
# 1. Part 68A: Deferred 1/s Inverse-Mask Fusion in `finish_outer_seam` (-27.0 mean T)
# ============================================================================
def make_d68a_seam_closing(SeamMod, prev_seam_closing):
    """68A (`-27` static & `-27.0` mean T, `100%` Outer/Finish/Seam): fuse `1/s` inverse mask into `night_odd_leading`."""
    from monic_forney import flat, scale
    from projective_carry import erase_inverse_word
    from tower_inverse import kernel, phase_product, xor_product

    def outer_closing_with_inverse_d68a(builder, locator, numerator, record, reciprocal,
                                        *, stage=lambda _: None):
        Outer = SeamMod.Outer
        D, O, E, X = Outer._shape(locator, numerator, (), False)
        assert len(O) == record.degree == 35 and record.histories == 0
        assert not record.fused and record.values == X
        assert len(reciprocal) == 12
        assert not set(reciprocal).intersection(flat(D + O))
        context = record.core
        assert context.builder_id == id(builder)
        Outer._basis(builder, D + O, 2048)
        Outer._basis(builder, [reciprocal], 2048)
        A, B = D[::2], D[1::2]
        s = B[-1]
        even, odd, H = O[::2][:-1], O[1::2], O[-1]
        q = A[-1]
        q_mask = context.outer.pop('night_q_div_s_mask')
        phase_product(builder, q, reciprocal, q_mask, kernel(12))
        builder.free(q_mask)
        Outer._swap_halves(builder, even, odd)
        for coefficient, value in zip(B[:-1], odd):
            xor_product(builder, coefficient, value, H)
        scale(builder, [q], s, reciprocal, True)
        rec_s_mask = erase_inverse_word(builder, s, reciprocal, True)
        for coefficient, target in zip(B[:-1], A[:-1]):
            xor_product(builder, q, coefficient, target)
        stage('shared_seam_undo_odd_full_preimage')
        Outer.core.emit(builder, B, A[:-1], [even, odd], False, context, True)
        for coefficient, target in zip(B[:-1], A[:-1]):
            xor_product(builder, q, coefficient, target)
        for coefficient, target in zip(B[:-1], even):
            xor_product(builder, H, coefficient, target)
        odd_lead_mask = context.outer.pop('night_odd_leading')
        builder.cx(rec_s_mask, odd_lead_mask)
        builder.free(rec_s_mask)
        Outer.paired_scale.multiply_closing(builder, [H, q], s, odd_lead_mask)
        Outer._basis(builder, D + O, 2)
        assert not context.beta and not context.flags and not context.quotients and not context.outer
        stage('shared_seam_restored_raw_inputs')

    return outer_closing_with_inverse_d68a


# ============================================================================
# 2. Part 68B: Converter WTH Retained-`c12` 11-Helper GF(64)-Karatsuba Loop 2 (-84.0 mean T)
# ============================================================================
@cache
def _d68b_karatsuba64_tables():
    from tower_inverse import kernel, quadratic_basis

    F6 = km.GF2Field(6)
    info12 = quadratic_basis(12)
    delta12 = info12['delta']
    k6 = kernel(6)
    return dict(
        info12=info12,
        terms_p0=tuple((la, lb, w | (w << 6)) for la, lb, w in k6),
        terms_p1=tuple((la, lb, F6.mul(delta12, w)) for la, lb, w in k6),
    )


def masked_mul_karatsuba64(builder, middle_wire, q1, y2, h2, *, max_helpers: int = 11):
    """Compute `h2 ^= (middle_wire & q1) * y2` in GF(2^12):
      - `max_helpers >= 12`: standard `54` T, `12` helpers
      - `max_helpers == 11`: `58` T, `11` helpers (`879 + 11 = 890` exact!)
      - `max_helpers == 10`: `59` T, `10` helpers (`879 + 10 = 889` exact!)
      - `6 <= max_helpers <= 9`: `63` T, `6` helpers (`879 + 6 = 885` exact!)
    """
    from field_tensor import accumulate_product
    from tower_inverse import apply_inplace_linear, xor_product

    if max_helpers >= 12:
        masked = builder.alloc_qubits(12)
        builder.init_and(middle_wire, q1, masked)
        xor_product(builder, masked, y2, h2)
        builder.del_and(middle_wire, q1, masked)
        builder.free(masked)
        return

    tabs = _d68b_karatsuba64_tables()
    info12 = tabs['info12']
    to_t = info12['to_tower']
    from_t = info12['from_tower']
    terms_p0 = tabs['terms_p0']
    terms_p1 = tabs['terms_p1']

    apply_inplace_linear(builder, q1, to_t)
    apply_inplace_linear(builder, y2, to_t)
    apply_inplace_linear(builder, h2, to_t)
    a0, a1 = q1[:6], q1[6:]
    b0, b1 = y2[:6], y2[6:]
    c0, c1 = h2[:6], h2[6:]

    if max_helpers in (10, 11):
        k_hi = max_helpers - 6  # 5 at Q=890 (58 T), 4 at Q=889 (59 T)
        m0 = builder.alloc_qubits(6)
        builder.init_and(middle_wire, a0, m0)
        accumulate_product(builder, m0, b0, h2, terms_p0)

        m1_lo = builder.alloc_qubits(k_hi)
        builder.init_and(middle_wire, a1[:k_hi], m1_lo)
        builder.cx(m1_lo, m0[:k_hi])
        builder.ccx(middle_wire, a1[k_hi:], m0[k_hi:])
        builder.cx(b0, b1)
        xor_product(builder, m0, b1, c1)
        builder.cx(b0, b1)

        builder.cx(a1, a0)
        builder.del_and(middle_wire, a0, m0)
        builder.cx(a1, a0)
        builder.free(m0)

        m1_rem = builder.alloc_qubits(6 - k_hi)
        builder.init_and(middle_wire, a1[k_hi:], m1_rem)
        m1_full = km.array([*m1_lo, *m1_rem])
        accumulate_product(builder, m1_full, b1, c0, terms_p1)
        builder.del_and(middle_wire, a1[k_hi:], m1_rem)
        builder.free(m1_rem)
        builder.del_and(middle_wire, a1[:k_hi], m1_lo)
        builder.free(m1_lo)
    else:
        assert max_helpers >= 6, f'Unsupported max_helpers={max_helpers}'
        m6 = builder.alloc_qubits(6)
        builder.init_and(middle_wire, a0, m6)
        accumulate_product(builder, m6, b0, h2, terms_p0)
        builder.ccx(middle_wire, a1, m6)
        builder.cx(b0, b1)
        xor_product(builder, m6, b1, c1)
        builder.cx(b0, b1)
        builder.cx(a1, a0)
        builder.del_and(middle_wire, a0, m6)
        builder.cx(a1, a0)
        builder.init_and(middle_wire, a1, m6)
        accumulate_product(builder, m6, b1, c0, terms_p1)
        builder.del_and(middle_wire, a1, m6)
        builder.free(m6)

    apply_inplace_linear(builder, h2, from_t)
    apply_inplace_linear(builder, y2, from_t)
    apply_inplace_linear(builder, q1, from_t)


def make_d68b_wth(WTH_mod, D63_mod, prev_d63_wth):
    """68B (`-14` T/call x `6` = `-84` static & mean T, `100%` Converter-Only):
    Retain `c12 = middle ^ third` coherently across Loop 2 of `window_transpose_handoff.emit`.
    """
    from raw_window_tensor import evaluate
    from monic_forney import add_scaled
    from coherent_border import toggle_zero
    from tower_inverse import xor_product, phase_product, kernel
    FIELD = WTH_mod.FIELD
    ThirdFlagHandoff = WTH_mod.ThirdFlagHandoff

    def emit_d68b_wth(builder, F, G, q0, q1, rhss, record_flag, third_flag=None, *, pre_evaluated_F=False):
        if D63_mod._is_d63_disabled(builder):
            return prev_d63_wth(builder, F, G, q0, q1, rhss, record_flag, third_flag=third_flag, pre_evaluated_F=pre_evaluated_F)

        m = len(G) - 1
        assert m >= 1 and len(F) == m + 2 and len(rhss) == 2
        assert all(len(rhs) == m + 3 for rhs in rhss)
        words = [*F, *G, q0, q1, *rhss[0], *rhss[1]]
        assert all(len(word) == 12 for word in words)
        wires = [wire for word in words for wire in word]
        assert all(isinstance(wire, km.q) for wire in wires)
        assert len(set(wires)) == len(wires), 'source, head, or target views overlap'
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
                        builder, c, y, mask,
                        tuple((a, b, FIELD.mul(out, factor)) for a, b, out in kernel(12)),
                    )
            builder.free(mask)

        def phase_moment_10(moment10, coefficients, low):
            mask10 = builder.alloc_bits(10)
            builder.hmr(moment10, mask10)
            builder.free(moment10)
            z2 = builder.alloc_bits(2)
            builder.bit_store(z2, False)
            mask12 = km.array([*mask10, z2[0], z2[1]])
            for point, (c, y) in enumerate(zip(coefficients, low)):
                phase_product(builder, c, y, mask12, kernel(12))
            builder.free(z2)
            builder.free(mask10)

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

        third = query(2) if third_flag is None else third_flag
        f = query(0)
        shared_source_form_with_f(f)
        middle = query(1)

        # Loop 1 (`F[:m]` pass, unchanged from 63A):
        for rhs_idx, rhs in enumerate(rhss):
            low = rhs[:m]
            h3, h2, h1 = rhs[m:]
            x0_10 = builder.alloc_qubits(10)
            x1 = builder.alloc_qubits(12)
            builder.cswap(middle[0], h1[10:], h2[10:])
            x0_view = km.array([*x0_10, h2[10], h2[11]])
            for point, (c, y) in enumerate(zip(F[:m], low)):
                add_scaled(builder, x0_view, x1, point)
                xor_product(builder, c, y, x0_view)
                add_scaled(builder, x0_view, x1, point)
            builder.cx(h1[:10], h2[:10])
            builder.ccx(middle[0], x0_10, h1[:10])
            builder.cx(h1[:10], h2[:10])
            builder.cx(x0_10, h2[:10])
            builder.cswap(middle[0], h1[10:], h2[10:])
            phase_moment_10(x0_10, F[:m], low)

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
        builder.cx(middle, third)  # `third` now holds `c12 = middle ^ third` coherently across Loop 2!
        release(1, middle)
        c12 = third

        # 68B Loop 2: keep `c12` (1q) live across both RHSs (`0` `third = query(2)` re-queries = `-22` T,
        # `+4` T/RHS via `11`-helper `GF(64)`-Karatsuba masked multiply = `-14` T/call x `6` = `-84` T)!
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
            mh_avail = min(12, _free_helpers(builder, 890))
            masked_mul_karatsuba64(builder, middle[0], q1, y2, h2, max_helpers=mh_avail)
            builder.cswap(middle[0], h1, h2)
            phase_moment(y2, G[:m], low, 2)
            if rhs_index == 0:
                release(1, middle)

        # Both `middle` and `c12` are already live: recover `third = c12 ^ middle` in 0 T!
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

    return emit_d68b_wth


# ============================================================================
# 3. Part 68W: Zero-Overhead Width-Adaptive Q<=889 Readiness (`62A`, `66A`, `67B`)
# ============================================================================
@cache
def _d68w_gf8_puncture_tables():
    import tower_inverse as TI
    from field_tensor import apply_linear

    F3 = km.GF2Field(3)
    info12 = TI.quadratic_basis(12)
    info6 = TI.quadratic_basis(6)
    to_t6 = info6['to_tower']
    c_gf8 = 6  # x_tilde = x ^ (6 * y) in GF(8) has 12/15 nonzero terms in kernel(6)!

    def proj3(z_poly6: int) -> int:
        zt = apply_linear(to_t6, z_poly6)
        zx, zy = zt & 7, zt >> 3
        return zx ^ F3.mul(c_gf8, zy)

    tr3_terms_12 = []
    for fa6, fb6, w6 in TI.kernel(6):
        out3 = proj3(w6)
        if out3 != 0:
            tr3_terms_12.append((fa6, fb6, out3))
    assert len(tr3_terms_12) == 12

    sq_a6, sq_b6 = TI.norm_columns(6, info12['delta'])
    cols_a3 = tuple(proj3(col) for col in sq_a6)
    cols_b3 = tuple(proj3(col) for col in sq_b6)
    cols_6y = tuple(F3.mul(c_gf8, 1 << i) for i in range(3))
    return dict(
        info12=info12,
        info6=info6,
        tr3_terms_12=tuple(tr3_terms_12),
        cols_a3=cols_a3,
        cols_b3=cols_b3,
        cols_6y=cols_6y,
    )


def make_d68w_phase_quotients12(Q84G, prev_pq12_62a, fallback_pq12):
    """Wrap `62A` so `>=13` helpers runs `62A` (`78` T) unchanged, and `12` helpers (`Q=889`) runs `81`-T `GF(8)` 3-bit puncture (`-3` T/call vs `84`-T fallback)."""
    from field_tensor import accumulate_product
    from lowspace_field import inverse_three
    from quantum_reciprocal import xor_linear
    from tower_inverse import phase_linear

    tabs3 = _d68w_gf8_puncture_tables()
    info12 = tabs3['info12']
    info6 = tabs3['info6']
    tr3_terms_12 = tabs3['tr3_terms_12']
    cols_a3 = tabs3['cols_a3']
    cols_b3 = tabs3['cols_b3']
    cols_6y = tabs3['cols_6y']

    def phase_quotients12_d68w(builder, source, targets):
        if _can_hold(builder, 13):
            return prev_pq12_62a(builder, source, targets)
        if not _can_hold(builder, 12):
            return fallback_pq12(builder, source, targets)

        targets = tuple(targets)
        assert len(source) == 12 and targets
        assert all(len(value) == len(mask) == 12 for value, mask, _ in targets)
        masks = km.array([bit for _, mask, _ in targets for bit in mask])
        Unguarded = Q84G.Unguarded
        Original = Q84G.Original

        Original.apply_inplace_linear(builder, source, info12['to_tower'])
        left, right = source[:6], source[6:]

        active = builder.alloc_bits(1)
        builder.bit_store(active, False)
        builder.bit_store(active[0], True, control=masks)
        builder.push_condition(active[0])

        norm = Original.init_norm(builder, left, right, info12['delta'])
        Original.apply_inplace_linear(builder, norm, info6['to_tower'])
        x, y = norm[:3], norm[3:]
        child = Original.init_norm(builder, x, y, info6['delta'])
        inverse_three(builder, child)

        u0 = builder.alloc_qubits(3)
        builder.cx(y, x)
        Original.xor_product(builder, x, child, u0)
        builder.cx(y, x)

        xor_linear(builder, y, x, cols_6y)
        m_x3 = builder.alloc_bits(3)
        builder.hmr(x, m_x3)
        builder.free(x)
        Original.phase_product(builder, left, right, m_x3, tr3_terms_12)
        phase_linear(builder, left, m_x3, cols_a3)
        phase_linear(builder, right, m_x3, cols_b3)
        builder.free(m_x3)

        u1 = builder.alloc_qubits(3)
        Original.xor_product(builder, y, child, u1)
        inv_norm = km.array([*u0, *u1])
        Original.apply_inplace_linear(builder, inv_norm, info6['from_tower'])
        Unguarded.inverse_component_phases(builder, left, right, inv_norm, targets)
        Original.record_uniform_hmr_event(
            'retained_child30_selected_target_parities', 30, 12 * len(targets),
        )

        Original.apply_inplace_linear(builder, inv_norm, info6['to_tower'])
        m_u1 = builder.alloc_bits(3)
        builder.hmr(u1, m_u1)
        builder.free(u1)
        Original.phase_product(builder, y, child, m_u1, Original.kernel(3))
        builder.free(m_u1)

        x_rec = builder.alloc_qubits(3)
        accumulate_product(builder, left, right, x_rec, tr3_terms_12)
        xor_linear(builder, left, x_rec, cols_a3)
        xor_linear(builder, right, x_rec, cols_b3)
        xor_linear(builder, y, x_rec, cols_6y)

        m_u0 = builder.alloc_bits(3)
        builder.hmr(u0, m_u0)
        builder.free(u0)
        builder.cx(y, x_rec)
        Original.phase_product(builder, x_rec, child, m_u0, Original.kernel(3))
        builder.cx(y, x_rec)
        builder.free(m_u0)

        inverse_three(builder, child)
        Original.erase_norm(builder, x_rec, y, child, info6['delta'])
        builder.free(child)
        norm_full = km.array([*x_rec, *y])
        Original.apply_inplace_linear(builder, norm_full, info6['from_tower'])
        Original.erase_norm(builder, left, right, norm_full, info12['delta'])
        builder.free(norm_full)

        builder.pop_condition()
        builder.bit_store(active, False)
        builder.free(active)

        Original.apply_inplace_linear(builder, source, info12['from_tower'])
        Original.record_uniform_hmr_event('retained_child_outer_zero_guard_extra', 51, 12 * len(targets))

    return phase_quotients12_d68w


def make_d68w_phase_affine_quotient(ArMod, d66a_fn, event_sink=None):
    """Wrap `66A` so `>=25` free helpers (`Q=890`) delegates directly to `d66a_fn` (`231` T, byte-identical),
    and `24` free helpers (`Q=889`) omits the 1-qubit `q_held` (`232` T, `24` helpers, 0 `Q=890` hits).
    """
    import nested_norm_inverse as Nested
    from field_tensor import apply_linear, parity_pivot
    from quantum_reciprocal import xor_linear
    from scalar_inverse_phase import phase_inverse_six
    from tower_inverse import (
        apply_inplace_linear, erase_norm, erase_product, init_norm,
        kernel, phase_product, quadratic_basis, xor_product,
    )

    info12 = quadratic_basis(12)
    info6 = quadratic_basis(6)
    to_t12 = info12['to_tower']
    from_t12 = info12['from_tower']
    delta12 = info12['delta']
    terms6 = kernel(6)
    F6 = km.GF2Field(6)

    def mask_rows_68w(delta, epoch_idx, component, weight6):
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

    def phase_affine_quotient_68w(builder, source, targets=(), constant_mask=None,
                                  delta=ArMod.DEFAULT_DELTA, *, norm_mask12=None):
        if _can_hold(builder, 25):
            return d66a_fn(builder, source, targets, constant_mask, delta, norm_mask12=norm_mask12)

        assert len(source) == 24
        targets = tuple(targets)
        assert targets or constant_mask is not None or norm_mask12 is not None
        words = [word for word, _ in targets]
        resident = builder.num_allocated_qubits
        assert _can_hold(builder, 24), f'68W 24-helper affine quotient requires 24 helpers, resident={resident}'
        t_before = getattr(builder, 'T', None)

        nu = init_norm(builder, source[:12], source[12:], delta)
        apply_inplace_linear(builder, nu, to_t12)
        L, R_half = nu[:6], nu[6:]

        sigma = init_norm(builder, L, R_half, delta12)
        child_masks = Nested.inverse_six_deferred(builder, sigma)
        Nested.repay_norm_entry(builder, L, R_half, delta12, child_masks)
        mu = sigma

        apply_inplace_linear(builder, source[:12], to_t12)
        apply_inplace_linear(builder, source[12:], to_t12)

        nm_tow = None
        if norm_mask12 is not None:
            assert len(norm_mask12) == 12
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
                        rows24 = mask_rows_68w(delta, epoch_idx, component, weight6)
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

        apply_inplace_linear(builder, mu, info6['to_tower'])
        mask_mu = builder.alloc_bits(6)
        builder.hmr(mu, mask_mu)
        builder.free(mu)

        sigma2 = init_norm(builder, L, R_half, delta12)
        phase_inverse_six(builder, sigma2, mask_mu)
        builder.free(mask_mu)
        erase_norm(builder, L, R_half, sigma2, delta12)
        builder.free(sigma2)

        apply_inplace_linear(builder, nu, from_t12)
        erase_norm(builder, source[:12], source[12:], nu, delta)
        builder.free(nu)
        assert builder.num_allocated_qubits == resident
        if event_sink is not None:
            t_after = getattr(builder, 'T', None)
            event_sink.append(dict(
                targets=len(targets),
                has_constant=constant_mask is not None,
                has_norm_mask12=norm_mask12 is not None,
                entry_resident_Q=resident,
                actual_T=(None if t_before is None else t_after - t_before),
                saving_vs_affine135_T=20,
                saving_vs_stock261_T=29,
                mode='68W_24helper',
            ))

    return phase_affine_quotient_68w


def patch_d67b_cond_scale_phase_b_q889(D67_mod):
    """Extend `D67._cond_scale_phase_b` to support `max_helpers` down to `8` (`+1` T per fewer helper via `cswap`)."""
    from tower_inverse import kernel, phase_product

    orig_cspb = D67_mod._cond_scale_phase_b

    def _cond_scale_phase_b_68w(builder, words, masks, mult_on_1, inv_on_1, ctrl_wire, max_helpers: int = 12):
        if max_helpers >= 11:
            return orig_cspb(builder, words, masks, mult_on_1, inv_on_1, ctrl_wire, max_helpers=max_helpers)
        assert 8 <= max_helpers <= 10, f'Unsupported max_helpers={max_helpers}'
        k = max_helpers
        sel_k = builder.alloc_qubits(k)
        builder.cx(mult_on_1[:k], inv_on_1[:k])
        builder.init_and(ctrl_wire, inv_on_1[:k], sel_k)
        builder.cx(mult_on_1[:k], inv_on_1[:k])
        builder.cx(mult_on_1[:k], sel_k)
        builder.cswap(ctrl_wire, mult_on_1[k:], inv_on_1[k:])
        sel = km.array([*sel_k, *mult_on_1[k:]])
        for w, m in zip(words, masks):
            phase_product(builder, w, sel, m, kernel(12))
            builder.free(m)
        builder.cswap(ctrl_wire, mult_on_1[k:], inv_on_1[k:])
        builder.cx(mult_on_1[:k], sel_k)
        builder.cx(mult_on_1[:k], inv_on_1[:k])
        builder.del_and(ctrl_wire, inv_on_1[:k], sel_k)
        builder.cx(mult_on_1[:k], inv_on_1[:k])
        builder.free(sel_k)

    D67_mod._cond_scale_phase_b = _cond_scale_phase_b_68w


def install(env, *, include_68a: bool = True, include_68b: bool = True, enable_q889_adaptivity: bool = True) -> dict:
    """Install selected Design 68 upgrades (`68A`, `68B`, and `68W` Q<=889 adaptivity) onto `env`."""
    replaced: list[str] = []
    raw_saved = 0
    mean_saved = 0.0

    if include_68a:
        import finish_outer_seam as SeamMod
        prev_seam = SeamMod.outer_closing_with_inverse
        new_seam = make_d68a_seam_closing(SeamMod, prev_seam)
        SeamMod.outer_closing_with_inverse = new_seam
        env.pipeline.P.Seam.outer_closing_with_inverse = new_seam
        replaced.extend(REPLACED_FUNCTIONS_68A)
        raw_saved += 27
        mean_saved += 27.0

    if include_68b:
        assert '63A' in getattr(env, 'merge_parts', ('63A',)), '68B requires 63A'
        import transpose14_window as TW
        import window_transpose_handoff as WTH
        D63_mod = env.merge_modules['63']
        prev_wth = WTH.emit
        new_wth = make_d68b_wth(WTH, D63_mod, prev_wth)
        WTH.emit = new_wth
        TW.transpose_tensor = WTH
        replaced.extend(REPLACED_FUNCTIONS_68B)
        raw_saved += 84
        mean_saved += 84.0

    if enable_q889_adaptivity:
        if '67' in getattr(env, 'merge_modules', {}):
            patch_d67b_cond_scale_phase_b_q889(env.merge_modules['67'])
        if '62A' in getattr(env, 'merge_parts', ()):
            import quotient_phase84_mask_guard as Q84G
            prev_62a = Q84G.phase_quotients12
            fb_pq12 = inspect.getclosurevars(prev_62a).nonlocals['fallback_pq12']
            pq12_68w = make_d68w_phase_quotients12(Q84G, prev_62a, fb_pq12)
            pq12_68w._d62_installed = True
            Q84G.phase_quotients12 = pq12_68w

    return dict(
        design=68,
        parts=[p for p, ok in (('68A', include_68a), ('68B', include_68b)) if ok],
        q889_adaptivity_enabled=bool(enable_q889_adaptivity),
        converter_only=True,
        non_key_only=True,
        replaced_functions=replaced,
        incremental_raw_static_T_saved_over_d67=raw_saved,
        incremental_final_static_T_saved_over_d67=raw_saved,
        incremental_mean_T_saved_over_d67=mean_saved,
        domain_relaxations=0,
    )


@contextmanager
def runtime_binding_66_with_68w(env, enable_66a: bool, enable_66b: bool, events_out: dict):
    """Drop-in replacement for `D66.runtime_binding` that wraps `66A` with `68W` 24-helper Q<=889 support."""
    import sys as _sys
    D66 = env.merge_modules['66']
    assert not enable_66b or enable_66a, '66B requires 66A'
    ArMod = env.key.P.Seam.Div.A
    orig_paq = ArMod.phase_affine_quotient
    affine_calls = []
    slot31_calls = []
    events_out['enable_66a'] = bool(enable_66a)
    events_out['enable_66b'] = bool(enable_66b)
    events_out['affine_66a_calls'] = affine_calls
    events_out['slot31_66b_calls'] = slot31_calls

    packet_mod = _sys.modules.get('owned_submitted_reciprocal_packet2062')
    changed_mod = _sys.modules.get('owned_submitted_reciprocal_extraction2068')
    orig_lp = getattr(changed_mod, 'late_prefix', None) if changed_mod is not None else None
    orig_lc = getattr(changed_mod, 'late_closing', None) if changed_mod is not None else None

    try:
        if enable_66a:
            paq_66a = D66.make_d66a_phase_affine_quotient(ArMod, event_sink=affine_calls)
            paq_68w = make_d68w_phase_affine_quotient(ArMod, paq_66a, event_sink=affine_calls)
            ArMod.phase_affine_quotient = paq_68w
            if enable_66b:
                assert packet_mod is not None and changed_mod is not None
                lp_66b, lc_66b = D66.make_d66b_slot31_handlers(
                    env.key, packet_mod, changed_mod, paq_68w, slot31_sink=slot31_calls,
                )
                changed_mod.late_prefix = lp_66b
                changed_mod.late_closing = lc_66b
        yield events_out
    finally:
        ArMod.phase_affine_quotient = orig_paq
        if changed_mod is not None and orig_lp is not None:
            changed_mod.late_prefix = orig_lp
            changed_mod.late_closing = orig_lc
