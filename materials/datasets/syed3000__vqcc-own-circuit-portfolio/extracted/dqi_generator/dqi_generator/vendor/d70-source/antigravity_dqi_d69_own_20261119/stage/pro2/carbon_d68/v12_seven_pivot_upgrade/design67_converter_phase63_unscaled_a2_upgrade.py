#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Design 67 100% Converter-Only Upgrade (`67A + 67B` on top of `D66` / `D65`, `--pivots 3` ONLY):
Width-Adaptive 18-Helper Paired Quotient Phase (`quotient_phase63`) Across Converter Local Closings (`67A`)
+ Unscaled-`A[2]` Fused `gamma`-Border `n = 2..1` Base-Case Converter Frame (`67B`)
(`Q = 890` in V12 and `Q = 877` standalone; **`-311` raw static Toffolis, `-311` net post-pass & MF
 static Toffolis, AND `-311.0` mean Toffolis** over `D66`: `363,593 -> 363,282` raw static T,
 `363,417 -> 363,106` final static T; cumulative **`-1,067` static & `-1,067.0` mean Toffolis** over `M2`
 and **`-644.0` mean Toffolis** `100%` Converter-Only with `65A + 67A + 67B`; `0` `retain_pass.py`
 cannibalization, `0` `Z_POW`, `0` domain relaxations).

Clean-Merge Scope (100% Converter-Only — Zero Key / Packet / CRT / Padding / Endpoint / Scan Overlap):
  - Exact V12 functions replaced:
      1. `transpose14_core.local` (`67A`: `14` Converter closing calls at `n = 16..3`, `-42` static & mean T;
         `research/common/dqi_source/src/controller_work/after_v3/k24/v5_transpose14/transpose14_core.py`)
      2. `transpose14_core.frame` (`67B + 67A`: base case `len(B) == 2`, subsuming `n = 2..1`, `-269` static & mean T
         = `-263` T from `67B` unscaled-`A[2]` `gamma` reduction + `-6` T from `67A` at `n = 2, 1`;
         `research/common/dqi_source/src/controller_work/after_v3/k24/v5_transpose14/transpose14_core.py`)
  - Is it Converter-Only? **YES (`100%` Converter-Only).** Touches ONLY `transpose14_core.{local, frame}`,
    leaving all `Key`, `Finish`, `Seam`, `Scan`, `Padding`, and `Endpoint` modules untouched.
"""
from __future__ import annotations
from contextlib import contextmanager
import inspect
import sys
import kickmix as km

REPLACED_V12_FUNCTIONS_67A = (
    'transpose14_core.local (18-helper quotient_phase63 closing across n=16..3; research/common/dqi_source/src/controller_work/after_v3/k24/v5_transpose14/transpose14_core.py)',
)
REPLACED_V12_FUNCTIONS_67B = (
    'transpose14_core.frame (len(B)==2 unscaled-A[2] fused n=2..1 base case; research/common/dqi_source/src/controller_work/after_v3/k24/v5_transpose14/transpose14_core.py)',
)
REPLACED_V12_FUNCTIONS = REPLACED_V12_FUNCTIONS_67A + REPLACED_V12_FUNCTIONS_67B

_DISABLED_D67_RAW_BUILDER_IDS: set[int] = set()


def _unwrap_builder(builder):
    rb = builder
    while hasattr(rb, 'builder'):
        rb = rb.builder
    return rb


@contextmanager
def without_d67(builder):
    bid = id(_unwrap_builder(builder))
    _DISABLED_D67_RAW_BUILDER_IDS.add(bid)
    try:
        yield
    finally:
        _DISABLED_D67_RAW_BUILDER_IDS.discard(bid)


def _is_d67_disabled(builder) -> bool:
    return id(_unwrap_builder(builder)) in _DISABLED_D67_RAW_BUILDER_IDS


def _get_max_q(real_b, default: int = 890) -> int:
    mq = getattr(real_b, 'max_qubits', default)
    if callable(mq):
        mq = mq()
    if not isinstance(mq, int) or mq <= 0 or mq > 1024:
        return default
    return mq


def _free_helpers(builder, max_q: int) -> int:
    from gauge_park_lender import GaugeLender
    from no_loan_axis_middle import NoLoanGaugeLender

    real_b = _unwrap_builder(builder)
    loan_bonus = 1 if (
        isinstance(builder, GaugeLender)
        and not isinstance(builder, NoLoanGaugeLender)
        and builder.enabled
        and builder.idle
    ) else 0
    return (max_q - real_b.num_allocated_qubits) + loan_bonus


def multiply_closing_18(builder, words, factor, inverse_mask):
    """67A: 18-helper paired `multiply_closing` using `quotient_phase63.phase_inverse_trace_twelve`
    (`63` T / `18` helpers on main branch; unchanged `27` T / `12` helpers on `2^-24` classical branch).
    """
    from low_cached_arithmetic import scale_words
    from quantum_reciprocal import xor_linear
    from tower_inverse import xor_product
    import paired_phase62 as PP62
    import quotient_phase63 as QP63

    masks = scale_words(builder, words, factor, defer=True)
    targets = list(zip(words, masks))
    assert len(targets) == 2 and len(factor) == len(inverse_mask) == 12
    (x, xmask), (y, ymask) = targets
    assert all(len(w) == 12 for w in (x, xmask, y, ymask))
    assert len(set(factor) | set(x) | set(y)) == 36
    polynomial, tower = PP62.trace_columns()
    mu = PP62.classical_word(builder)
    nu = PP62.classical_word(builder)
    alpha = PP62.classical_word(builder)
    xor_linear(builder, xmask, mu, polynomial)
    xor_linear(builder, ymask, nu, polynomial)
    xor_linear(builder, inverse_mask, alpha, tower)
    active = PP62.classical_word(builder, 1)
    builder.bit_store(active[0], True, control=km.array(list(mu) + list(nu)))
    first_active = PP62.classical_word(builder, 1)
    builder.bit_store(first_active[0], True, control=mu)
    swap = PP62.classical_word(builder, 1, True)
    builder.cx(first_active, swap)
    builder.push_condition(active[0])
    builder.push_condition(swap[0])
    builder.swap(x, y)
    builder.swap(mu, nu)
    builder.pop_condition()
    reciprocal, owned = PP62.classical_inverse(builder, mu)
    PP62.classical_scale(builder, x, mu, reciprocal)
    xor_product(builder, y, nu, x)
    builder.cx(alpha, x)
    QP63.phase_inverse_trace_twelve(builder, factor, x)
    builder.cx(alpha, x)
    xor_product(builder, y, nu, x)
    PP62.classical_scale(builder, x, reciprocal, mu)
    for word in owned:
        builder.free(word)
    builder.push_condition(swap[0])
    builder.swap(mu, nu)
    builder.swap(x, y)
    builder.pop_condition()
    builder.pop_condition()
    builder.x(active)
    builder.push_condition(active[0])
    PP62.phase_trace_classical27(builder, factor, alpha)
    builder.pop_condition()
    for word in (swap, first_active, active, alpha, nu, mu):
        builder.free(word)
    PP62.record_uniform_hmr_event('paired_dual63_18h_exclusive_overlap', 27, 0)
    PP62.record_uniform_hmr_event('paired_dual63_18h_rhs_zero', 36, 24)
    PP62.record_uniform_hmr_event('paired_dual63_18h_all_masks_zero', 27, 36)
    for mask in masks:
        builder.free(mask)
    builder.free(inverse_mask)


def make_d67a_local(TC_mod, prev_local):
    """67A (`-42` static & mean T across `n = 16..3`): width-adaptive `18`-helper `transpose14_core.local`."""
    def local_d67a(builder, A, B, rhss, previous, inverse, context=None, closing=False):
        if _is_d67_disabled(builder):
            return prev_local(builder, A, B, rhss, previous, inverse, context, closing)

        q1 = A[-1]
        heads = [r[-1] for r in rhss]

        def apply_factor(use_18: bool = False):
            if context is None:
                if inverse:
                    TC_mod.divide(builder, heads, q1)
                else:
                    TC_mod.scale_words(builder, heads, q1)
            elif closing:
                assert not inverse
                if use_18:
                    multiply_closing_18(builder, heads, q1, context.quotients.pop(len(B)))
                else:
                    TC_mod.paired_scale.multiply_closing(builder, heads, q1, context.quotients.pop(len(B)))
            else:
                assert inverse and len(B) not in context.quotients
                context.quotients[len(B)] = TC_mod.paired_scale.divide_prefix(builder, heads, q1)

        if previous is None:
            apply_factor(False)
            return
        h = builder.alloc_qubits(1)
        TC_mod.toggle_zero(builder, q1, h[0])
        prior_heads, prior_q0, prior_q1, prior_monic = previous

        def cross():
            masked = builder.alloc_qubits(12)
            builder.init_and(h[0], prior_q0, masked)
            for head, old_head in zip(heads, prior_heads):
                TC_mod.xor_product(builder, masked, old_head, head)
            builder.del_and(h[0], prior_q0, masked)
            builder.free(masked)

        def exchange():
            for head, old_head in zip(heads, prior_heads):
                builder.cswap(h[0], head, old_head)

        if inverse:
            cross()
        else:
            exchange()

        if prior_monic:
            TC_mod.invert_twelve(builder, q1)
            builder.ccx(h[0], B[-1], q1)
            if inverse:
                TC_mod.scale_words(builder, heads, q1)
            else:
                TC_mod.divide(builder, heads, q1)
            builder.ccx(h[0], B[-1], q1)
            TC_mod.invert_twelve(builder, q1)
        else:
            real_b = _unwrap_builder(builder)
            max_q = _get_max_q(real_b, 890)
            if inverse and len(B) == 16 and context is not None and hasattr(context, 'gauge_carrier'):
                context.gauge_carrier.clean_boundary()
                context.gauge_h_requeries += 1
            is_closing_paired = bool(closing and not inverse and context is not None)
            free_q = _free_helpers(builder, max_q)
            use_18 = is_closing_paired and (
                max(0, min(12, free_q - 18)) - max(0, min(12, free_q - 22)) >= 2
            )
            peak_helpers = 18 if use_18 else (22 if is_closing_paired else 24)
            avail = max(0, min(12, free_q - peak_helpers))
            if avail > 0:
                held = builder.alloc_qubits(avail)
                builder.init_and(h[0], prior_q1[:avail], held)
                builder.cx(held, q1[:avail])
                if avail < 12:
                    builder.ccx(h[0], prior_q1[avail:], q1[avail:])
                apply_factor(use_18)
                if avail < 12:
                    builder.ccx(h[0], prior_q1[avail:], q1[avail:])
                builder.cx(held, q1[:avail])
                builder.del_and(h[0], prior_q1[:avail], held)
                builder.free(held)
            else:
                builder.ccx(h[0], prior_q1, q1)
                apply_factor(use_18)
                builder.ccx(h[0], prior_q1, q1)

        if inverse:
            exchange()
        else:
            cross()
        TC_mod.defer_local_flag(builder, q1, h, len(B), context, closing)
        builder.free(h)

    return local_d67a


def _cond_scale_phase_a(builder, words, mult_on_1, ctrl_wire):
    from tower_inverse import xor_product

    masks = []
    for w in words:
        tmp = builder.alloc_qubits(12)
        xor_product(builder, w, mult_on_1, tmp)
        builder.cswap(ctrl_wire, w, tmp)
        m = builder.alloc_bits(12)
        builder.hmr(tmp, m)
        builder.free(tmp)
        masks.append(m)
    return masks


def _cond_scale_phase_b(builder, words, masks, mult_on_1, inv_on_1, ctrl_wire, max_helpers: int = 12):
    from tower_inverse import phase_product, kernel

    if max_helpers >= 12:
        sel = builder.alloc_qubits(12)
        builder.cx(mult_on_1, inv_on_1)
        builder.init_and(ctrl_wire, inv_on_1, sel)
        builder.cx(mult_on_1, inv_on_1)
        builder.cx(mult_on_1, sel)
        for w, m in zip(words, masks):
            phase_product(builder, w, sel, m, kernel(12))
            builder.free(m)
        builder.cx(mult_on_1, sel)
        builder.cx(mult_on_1, inv_on_1)
        builder.del_and(ctrl_wire, inv_on_1, sel)
        builder.cx(mult_on_1, inv_on_1)
        builder.free(sel)
    else:
        assert max_helpers == 11
        sel11 = builder.alloc_qubits(11)
        builder.cx(mult_on_1[:11], inv_on_1[:11])
        builder.init_and(ctrl_wire, inv_on_1[:11], sel11)
        builder.cx(mult_on_1[:11], inv_on_1[:11])
        builder.cx(mult_on_1[:11], sel11)
        builder.cswap(ctrl_wire, mult_on_1[11], inv_on_1[11])
        sel = km.array([*sel11, mult_on_1[11]])
        for w, m in zip(words, masks):
            phase_product(builder, w, sel, m, kernel(12))
            builder.free(m)
        builder.cswap(ctrl_wire, mult_on_1[11], inv_on_1[11])
        builder.cx(mult_on_1[:11], sel11)
        builder.cx(mult_on_1[:11], inv_on_1[:11])
        builder.del_and(ctrl_wire, inv_on_1[:11], sel11)
        builder.cx(mult_on_1[:11], inv_on_1[:11])
        builder.free(sel11)


def make_d67b_frame(TC_mod, prev_frame, general_fallback_frame, STP_mod=None, *, use_67a_in_tail: bool = True):
    """67B (`-263` static & mean T; `-269` T with `67A` in `n = 2, 1`): unscaled-`A[2]` `gamma`-border `n = 2..1` frame."""
    from monic_forney import scale
    from tower_inverse import xor_product, phase_product, kernel

    def frame_d67b(builder, A, B, rhss, monic, inverse, previous=None, context=None, closing=False):
        if _is_d67_disabled(builder):
            return prev_frame(builder, A, B, rhss, monic, inverse, previous, context, closing)
        if not (len(B) == 2 and not monic and previous is not None and context is not None):
            return general_fallback_frame(builder, A, B, rhss, monic, inverse, previous, context, closing)

        assert len(A) == 3 and len(rhss) == 2 and all(len(r) == 2 for r in rhss)
        heads2 = [r[1] for r in rhss]
        heads1 = [r[0] for r in rhss]
        prior_heads, prior_q0, prior_q1, prior_monic = previous
        assert not prior_monic

        real_b = _unwrap_builder(builder)
        max_q = _get_max_q(real_b, 890)

        def _prep_A_and_gam_border(inv_beta, with_lower_heads: bool, reverse: bool = False):
            gam = builder.alloc_qubits(12)
            xor_product(builder, B[0], inv_beta, gam)
            if not reverse:
                xor_product(builder, gam, A[2], A[1])
                xor_product(builder, gam, A[1], A[0])
                if with_lower_heads:
                    for h1, h2 in zip(heads1, heads2):
                        xor_product(builder, gam, h2, h1)
            else:
                if with_lower_heads:
                    for h1, h2 in zip(heads1, heads2):
                        xor_product(builder, gam, h2, h1)
                xor_product(builder, gam, A[1], A[0])
                xor_product(builder, gam, A[2], A[1])
            gm = builder.alloc_bits(12)
            builder.hmr(gam, gm)
            builder.free(gam)
            phase_product(builder, B[0], inv_beta, gm, kernel(12))
            builder.free(gm)

        def _cross_n1(g2_wire):
            masked = builder.alloc_qubits(12)
            builder.init_and(g2_wire, A[1], masked)
            for h1, h2 in zip(heads1, heads2):
                xor_product(builder, masked, h2, h1)
            builder.del_and(g2_wire, A[1], masked)
            builder.free(masked)

        def _exchange_n1(g2_wire):
            for h1, h2 in zip(heads1, heads2):
                builder.cswap(g2_wire, h1, h2)

        def _apply_div(div_word, alt_word, ctrl_wire, slot_key: int, is_prefix: bool):
            free_q = _free_helpers(builder, max_q)
            use_18 = (
                (not is_prefix)
                and use_67a_in_tail
                and (max(0, min(12, free_q - 18)) - max(0, min(12, free_q - 22)) >= 2)
            )
            need = 24 if is_prefix else (18 if use_18 else 22)
            avail = max(0, min(12, free_q - need))
            heads_target = heads2 if slot_key == 2 else heads1
            if slot_key == 1:
                builder.cx(div_word, alt_word)
            if avail > 0:
                held = builder.alloc_qubits(avail)
                builder.init_and(ctrl_wire, alt_word[:avail], held)
                builder.cx(held, div_word[:avail])
                if avail < 12:
                    builder.ccx(ctrl_wire, alt_word[avail:], div_word[avail:])
                if is_prefix:
                    context.quotients[slot_key] = TC_mod.paired_scale.divide_prefix(builder, heads_target, div_word)
                elif use_18:
                    multiply_closing_18(builder, heads_target, div_word, context.quotients.pop(slot_key))
                else:
                    TC_mod.paired_scale.multiply_closing(builder, heads_target, div_word, context.quotients.pop(slot_key))
                if avail < 12:
                    builder.ccx(ctrl_wire, alt_word[avail:], div_word[avail:])
                builder.cx(held, div_word[:avail])
                builder.del_and(ctrl_wire, alt_word[:avail], held)
                builder.free(held)
            else:
                builder.ccx(ctrl_wire, alt_word, div_word)
                if is_prefix:
                    context.quotients[slot_key] = TC_mod.paired_scale.divide_prefix(builder, heads_target, div_word)
                elif use_18:
                    multiply_closing_18(builder, heads_target, div_word, context.quotients.pop(slot_key))
                else:
                    TC_mod.paired_scale.multiply_closing(builder, heads_target, div_word, context.quotients.pop(slot_key))
                builder.ccx(ctrl_wire, alt_word, div_word)
            if slot_key == 1:
                builder.cx(div_word, alt_word)

        def _local2_cross(hz2_wire):
            masked = builder.alloc_qubits(12)
            builder.init_and(hz2_wire, prior_q0, masked)
            for h2, ph in zip(heads2, prior_heads):
                xor_product(builder, masked, ph, h2)
            builder.del_and(hz2_wire, prior_q0, masked)
            builder.free(masked)

        def _local2_exchange(hz2_wire):
            for h2, ph in zip(heads2, prior_heads):
                builder.cswap(hz2_wire, h2, ph)

        flag = builder.alloc_qubits(1)
        TC_mod.toggle_zero(builder, B[1], flag[0])
        if closing:
            incoming = context.flags.pop(2)
            builder.cz(incoming, flag)
            builder.free(incoming)
            assert context.beta.pop(1) is None

        builder.cswap(flag[0], B[0], B[1])
        beta = B[1]
        inv_beta = TC_mod.compact_inverse_twelve(builder, beta)
        TC_mod.accept_debt(builder, inv_beta, 2, context, closing)

        if inverse:
            _prep_A_and_gam_border(inv_beta, with_lower_heads=True, reverse=False)
            builder.cswap(flag[0], B[0], B[1])
            f_debt = builder.alloc_bits(1)
            builder.hmr(flag, f_debt)
            builder.free(flag)

            hz2 = builder.alloc_qubits(1)
            TC_mod.toggle_zero(builder, A[2], hz2[0])
            masks_h2 = _cond_scale_phase_a(builder, heads2, inv_beta, hz2[0])
            _cond_scale_phase_b(builder, heads2, masks_h2, inv_beta, B[1], hz2[0], max_helpers=12)
            debt = TC_mod.erase_inverse_word(builder, B[1], inv_beta, True)

            _local2_cross(hz2[0])
            _apply_div(A[2], prior_q1, hz2[0], 2, True)
            _local2_exchange(hz2[0])
            TC_mod.defer_local_flag(builder, A[2], hz2, 2, context, closing)
            builder.free(hz2)

            flag = builder.alloc_qubits(1)
            TC_mod.toggle_zero(builder, B[1], flag[0])
            builder.cz(f_debt, flag)
            builder.free(f_debt)
            builder.cswap(flag[0], B[0], B[1])
            _cross_n1(flag[0])
            _apply_div(A[0], A[2], flag[0], 1, True)
            _exchange_n1(flag[0])
            assert 1 not in context.beta
            context.beta[1] = None
            context.local_created.append((False, 2))
            context.local_retired.append((False, 2))

            inv_beta = TC_mod.compact_inverse_twelve(builder, B[1])
            TC_mod.repay_inverse_mask(builder, inv_beta, debt)
            _prep_A_and_gam_border(inv_beta, with_lower_heads=False, reverse=True)
            scale(builder, heads1, B[1], inv_beta, True)
            TC_mod.upper_border(builder, B, rhss)
            scale(builder, heads2, B[1], inv_beta, True)
        else:
            scale(builder, heads2, B[1], inv_beta, False)
            TC_mod.upper_border(builder, B, rhss)
            scale(builder, heads1, B[1], inv_beta, False)
            _prep_A_and_gam_border(inv_beta, with_lower_heads=False, reverse=False)
            debt = TC_mod.erase_inverse_word(builder, B[1], inv_beta, True)

            _exchange_n1(flag[0])
            _apply_div(A[0], A[2], flag[0], 1, False)
            _cross_n1(flag[0])

            hz2 = builder.alloc_qubits(1)
            TC_mod.toggle_zero(builder, A[2], hz2[0])
            _local2_exchange(hz2[0])
            _apply_div(A[2], prior_q1, hz2[0], 2, False)
            _local2_cross(hz2[0])

            masks_h2 = _cond_scale_phase_a(builder, heads2, B[1], hz2[0])
            inv_beta = TC_mod.compact_inverse_twelve(builder, B[1])
            TC_mod.repay_inverse_mask(builder, inv_beta, debt)
            free_for_b = min(12, _free_helpers(builder, max_q))
            _cond_scale_phase_b(builder, heads2, masks_h2, B[1], inv_beta, hz2[0], max_helpers=free_for_b)

            TC_mod.defer_local_flag(builder, A[2], hz2, 2, context, closing)
            builder.free(hz2)

            _prep_A_and_gam_border(inv_beta, with_lower_heads=True, reverse=True)
            context.local_created.append((True, 2))
            context.local_retired.append((True, 2))
            if closing and STP_mod is not None:
                STP_mod.CALLS.append(dict(
                    n=1, closing=True, mode='d67_unscaled_a2_lean_gamma_n2_n1',
                    static_saving_T_vs_d65=269 if use_67a_in_tail else 263,
                    mean_saving_T_vs_d65=269.0 if use_67a_in_tail else 263.0,
                ))

        TC_mod.finish_reciprocal(builder, B[1], inv_beta, 2, context, closing)
        builder.cswap(flag[0], B[0], B[1])
        if not closing:
            assert 2 not in context.flags
            mask = builder.alloc_bits(1)
            builder.hmr(flag, mask)
            context.flags[2] = mask
        else:
            TC_mod.erase_zero(builder, B[1], flag)
        builder.free(flag)

    return frame_d67b


def install(pipeline, key, *, include_67a: bool = True, include_67b: bool = True) -> dict:
    """Install Design 67 (`67A + 67B`, `100%` Converter-Only) onto `D66` / `D65`."""
    import transpose14_core as TC

    STP = sys.modules.get('scalar_tail_phase_three')
    replaced: list[str] = []
    saved = 0

    if include_67a:
        prev_local = TC.local
        TC.local = make_d67a_local(TC, prev_local)
        replaced.extend(REPLACED_V12_FUNCTIONS_67A)
        saved += 45

    if include_67b:
        prev_frame = TC.frame
        if prev_frame.__module__.startswith('design65_'):
            general_fb = inspect.getclosurevars(prev_frame).nonlocals['fallback_frame']
        else:
            general_fb = prev_frame
        TC.frame = make_d67b_frame(TC, prev_frame, general_fb, STP, use_67a_in_tail=include_67a)
        replaced.extend(REPLACED_V12_FUNCTIONS_67B)
        saved += 266 if include_67a else 263

    return dict(
        design=67,
        parts=[p for p, ok in (('67A', include_67a), ('67B', include_67b)) if ok],
        converter_only=True,
        replaced_v12_functions=replaced,
        incremental_raw_static_T_saved_over_d66=saved,
        incremental_net_postpass_static_T_saved_over_d66=saved,
        incremental_mean_T_saved_over_d66=float(saved),
        standalone_q877_supported=True,
        v12_q890_supported=True,
        domain_relaxations=0,
    )
