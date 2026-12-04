#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Design 63 Whole-Decoder & Converter-Only V12 Upgrade (`63A` on top of Cumulative `D62`, `--pivots 3` ONLY):
Direct `third_flag` Window Handoff & 2-Bit Punctured 3-Flag Retention in `window_transpose_handoff`
(`Q = 890` in V12 and `Q = 877` standalone; **`-186` raw static Toffolis, `-186` net `finish_v12.py` post-pass
 static Toffolis, AND `-186.0` mean Toffolis** over `D62`; cumulative **`-471` raw & net post-pass static Toffolis
 / `-467.5` mean Toffolis** over `D60`, `365,664 -> 365,193` raw static T, `365,496 -> 365,025` post-pass static T,
 `0` `retain_pass.py` cannibalization, `0` `Z_POW`, `0` domain relaxations).

Clean-Merge Scope (100% Converter-Only — Zero Key / Source Extraction / CRT / Padding / Endpoint / Scan Overlap):
  Exact V12 functions replaced:
    1. `window_transpose_handoff.emit` (and `transpose14_window.transpose_tensor.emit`)
       (`research/common/dqi_source/src/controller_work/after_v3/blocks/window_transpose_handoff.py`)
    2. `transpose14_window.emit` (and `final_window_phase_pair.emit`)
       (`research/common/dqi_source/src/controller_work/after_v3/k24/v5_transpose14/transpose14_window.py`,
        `research/width_v5/final_window_phase_pair.py`)

Exact Mathematical & Engineering Summary (`63A`, `6` calls across `WINDOWS = {17, 14, 11}` x `2` directions):
  - At both `window_transpose_handoff.emit` call sites in `emit_d60_window` (`forward when not inverse`,
    `reverse when inverse`), `steps[2]` already holds `steps[2].flag = [G[-1] == 0]` on a live quantum wire (`1`q),
    at `entry_live_Q = 865 + 1 = 866` (`24` remaining helpers up to `Q = 890` in V12 and `Q = 877` standalone).
  - Previously, `emit_d60_window` called `step.release()` (`HMR + free`), forcing `emit_d60_wth` to re-query
    `third = query(2)` (`11` T); inside `emit_d60_wth`, `shared_source_form()` also queried and immediately
    released `f = query(0)` (`11` T), forcing Loop 1 (`for rhs in rhss`) to re-query `f = query(0)` twice (`22` T).
  - `63A` transfers `third_flag = steps[2].flag` directly into `emit_d63_wth` without releasing it and keeps all
    three 1-qubit flags `(third, f, middle)` (`3`q) live across `shared_source_form`, both RHS iterations of Loop 1,
    and the middle 3-flag routing block (`eliminating 3 x 11 = 33 T of redundant 12-bit toggle_zero calls`), while
    fitting strictly inside `3 + 22 = 25` helpers (`Q_peak = 890` exact in V12; `Q_peak = 877` exact standalone) via:
      (a) 2-bit `M_0` puncture (`x0_10` = `10`q + `x1` = `12`q = `22`q): pre- and post-conjugates `(h1[10:], h2[10:])`
          by `cswap(middle[0], h1[10:], h2[10:])` (`2 + 10 + 2 = 14` T vs `12` T = `+2` T/RHS = `+4` T/call) so bits
          `10..11` of `M_0 = sum_p F[p] * low[p]` accumulate directly into `h2[10:]` with zero HMR debt on bits `10..11`,
          while `x0_10` (`bits 0..9`) is HMR-reset and repaid via `phase_moment_10`.
      (b) 2-bit zero-witness `q1` puncture (`masked10` = `10`q + `x1` = `12`q = `22`q): uses `middle == 1 => F[-1] == 0`
          to park `q1[:2]` into `F[-1][:2]` via `cswap(middle[0], q1[:2], F[-1][:2])` while masking `q1[2:]` in `masked10`
          (`20 + 2 + 2 = 24` T across both RHSs vs `26` T = `-2` T/call).
  - Net per `WTH` call: `-33 + 4 - 2 = -31` static & mean T x `6` calls = **`-186` raw, post-pass static, & mean T**.
"""
from __future__ import annotations
from contextlib import contextmanager
import kickmix as km

REPLACED_V12_FUNCTIONS = (
    'window_transpose_handoff.emit (research/common/dqi_source/src/controller_work/after_v3/blocks/window_transpose_handoff.py)',
    'transpose14_window.emit (research/common/dqi_source/src/controller_work/after_v3/k24/v5_transpose14/transpose14_window.py)',
    'final_window_phase_pair.emit (research/width_v5/final_window_phase_pair.py)',
)

_DISABLED_D63_RAW_BUILDER_IDS: set[int] = set()


def _unwrap_builder(builder):
    rb = builder
    while hasattr(rb, 'builder'):
        rb = rb.builder
    return rb


@contextmanager
def without_d63(builder):
    bid = id(_unwrap_builder(builder))
    _DISABLED_D63_RAW_BUILDER_IDS.add(bid)
    try:
        yield
    finally:
        _DISABLED_D63_RAW_BUILDER_IDS.discard(bid)


def _is_d63_disabled(builder) -> bool:
    return id(_unwrap_builder(builder)) in _DISABLED_D63_RAW_BUILDER_IDS


def make_d63_wth(WTH_mod, fallback_wth_emit):
    """63A (`-31` T/call x `6` = `-186` static & mean T): retained `(third, f, middle)` transpose 3-step window tensor."""
    from raw_window_tensor import evaluate
    from monic_forney import add_scaled
    from coherent_border import toggle_zero
    from tower_inverse import xor_product, phase_product, kernel
    FIELD = WTH_mod.FIELD
    ThirdFlagHandoff = WTH_mod.ThirdFlagHandoff

    def emit_d63_wth(builder, F, G, q0, q1, rhss, record_flag, third_flag=None, *, pre_evaluated_F=False):
        if _is_d63_disabled(builder):
            assert third_flag is None
            return fallback_wth_emit(builder, F, G, q0, q1, rhss, record_flag, pre_evaluated_F=pre_evaluated_F)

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

        def release_combined_12(flag12):
            shared = builder.alloc_bits(1)
            builder.hmr(flag12, shared)
            builder.free(flag12)
            duplicate = builder.alloc_bits(1)
            builder.bit_store(duplicate, False)
            builder.cx(shared, duplicate)
            record_flag(1, shared)
            record_flag(2, duplicate)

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
        builder.cx(middle, third)
        release(1, middle)

        for rhs_index, rhs in enumerate(rhss):
            low = rhs[:m]
            h3, h2, h1 = rhs[m:]
            if rhs_index == 1:
                third = query(2)
                builder.cx(middle, third)
                release(1, middle)
            y1, y2 = builder.alloc_qubits(12), builder.alloc_qubits(12)
            for point, (c, y) in enumerate(zip(G[:m], low)):
                square = FIELD.mul(point, point)
                add_scaled(builder, h3, y1, point)
                add_scaled(builder, h3, y2, square)
                xor_product(builder, c, y, h3)
                add_scaled(builder, h3, y2, square)
                add_scaled(builder, h3, y1, point)
            builder.ccx(third[0], y1, h1)
            phase_moment(y1, G[:m], low, 1)
            release_combined_12(third)

            middle = query(1)
            masked = builder.alloc_qubits(12)
            builder.init_and(middle[0], q1, masked)
            xor_product(builder, masked, y2, h2)
            builder.del_and(middle[0], q1, masked)
            builder.free(masked)
            builder.cswap(middle[0], h1, h2)
            phase_moment(y2, G[:m], low, 2)

        f, third = query(0), query(2)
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

    return emit_d63_wth


def make_d63_window_emit(TW_mod, FWP_mod, fallback_win_emit):
    """63A 3-step window emitter passing live `steps[2].flag` directly into `window_transpose_handoff.emit`."""
    from raw_window_tensor import evaluate
    from monic_forney import evaluate_low, high_terms, add_scaled, F as FIELD, flat
    from tower_inverse import apply_inplace_linear
    from design60_general_gap_converter_upgrade import (
        _split_step2_extract_quotients_fwd,
        _split_step2_undo_quotients_rev,
        _split_step2_eval_products,
    )
    C = TW_mod.C

    def emit_d63_window(builder, A, B, rhss, inverse, previous, context, closing):
        if _is_d63_disabled(builder):
            return fallback_win_emit(builder, A, B, rhss, inverse, previous, context, closing)

        n = len(B)
        assert n >= 4 and context is not None
        m = n - 3
        steps = []
        a, b, rs, prior = A, B, rhss, previous

        def low_basis(reverse=False, transpose=False):
            for rhs in rhss:
                if transpose:
                    apply_inplace_linear(builder, flat(rhs[:m]), C.virtual.dual_evaluation_rows(m, reverse))
                else:
                    evaluate_low(builder, rhs[:m], reverse)

        def overflow(transpose=False):
            for rhs in rhss:
                if transpose:
                    for point, value in enumerate(rhs[:m]):
                        for degree, target in enumerate(rhs[m:], m):
                            add_scaled(builder, value, target, FIELD.pow(point, degree))
                else:
                    high_terms(builder, rhs[:m], list(enumerate(rhs[m:], m)))

        low_basis(transpose=not inverse)
        overflow(transpose=not inverse)
        for j in range(3):
            step = TW_mod.Step(builder, a, b, rs, prior, context, closing)
            steps.append(step)
            if j < 2:
                reciprocal = step.header(inverse, 2 - j)
                step.source(reciprocal)
            else:
                F_vec = A[:n - 1]
                G_vec = B[:n - 2]
                evaluate(builder, F_vec, m)
                reciprocal = step.header(inverse, 0)
                _split_step2_extract_quotients_fwd(step, reciprocal)
                step.merge('debt', C.erase_inverse_word(builder, step.B[-1], reciprocal, True))
                step.route(False)
                if inverse:
                    TW_mod.tensor.emit(
                        builder, F_vec, G_vec, B[n - 2], B[n - 1], rhss,
                        lambda slot, mask: steps[slot].merge('flagmask', mask),
                        step.flag, pre_evaluated_F=True,
                    )
                    low_basis(True, False)
                else:
                    tf = step.flag
                    step.flag = None
                    handoff = TW_mod.transpose_tensor.emit(
                        builder, F_vec, G_vec, B[n - 2], B[n - 1], rhss,
                        lambda slot, mask: steps[slot].merge('flagmask', mask),
                        third_flag=tf, pre_evaluated_F=True,
                    )
                    step.adopt(handoff)
                    low_basis(True, True)
                evaluate(builder, G_vec, m)
                _split_step2_eval_products(builder, G_vec[:m], F_vec[:m], F_vec[m], F_vec[m + 1], step.flag[0])
                evaluate(builder, G_vec, m, True)
                evaluate_low(builder, F_vec[:m], True)
                C.swap_low(builder, step.low, step.B[:-1], step.flag[0])
                step.release()
            a, b, rs, prior = step.B, step.low, [r[:-1] for r in rs], step.quotient

        if inverse:
            for step in steps:
                if n == 17 and step.n == 17:
                    context.gauge_carrier.unpark('top17 and16 prefix locals')
                step.local(True)
                if n == 17 and step.n == 16:
                    context.gauge_carrier.park(A[-1], 'park during lower recursion')

        C.frame(builder, a, b, rs, False, inverse, prior, context, closing)

        if not inverse:
            for step in reversed(steps):
                if n == 17 and step.n == 16:
                    context.gauge_carrier.unpark('top16 and17 closing locals')
                step.local(False)
                if n == 17 and step.n == 17:
                    context.gauge_carrier.park(A[-1], 'park through source restoration')

        step = steps[2]
        F_vec = A[:n - 1]
        G_vec = B[:n - 2]
        step.query(pay=True)
        C.swap_low(builder, step.low, step.B[:-1], step.flag[0])
        evaluate_low(builder, F_vec[:m])
        evaluate(builder, G_vec, m)
        _split_step2_eval_products(builder, G_vec[:m], F_vec[:m], F_vec[m], F_vec[m + 1], step.flag[0])
        evaluate(builder, G_vec, m, True)
        if not inverse:
            assert step.flagmask is None and step.n not in context.local_flags
            low_basis(transpose=False)
            TW_mod.tensor.emit(
                builder, F_vec, G_vec, B[n - 2], B[n - 1], rhss,
                lambda slot, mask: steps[slot].merge('flagmask', mask),
                step.flag, pre_evaluated_F=True,
            )
            assert step.flagmask is None and step.n not in context.local_flags
        else:
            tf = step.flag
            step.flag = None
            low_basis(transpose=True)
            handoff = TW_mod.transpose_tensor.emit(
                builder, F_vec, G_vec, B[n - 2], B[n - 1], rhss,
                lambda slot, mask: steps[slot].merge('flagmask', mask),
                third_flag=tf, pre_evaluated_F=True,
            )
            step.adopt(handoff, pay=True)

        step.route(True)
        reciprocal = C.compact_inverse_twelve(builder, step.B[-1])
        C.repay_inverse_mask(builder, reciprocal, step.debt)
        step.debt = None
        _split_step2_undo_quotients_rev(step, reciprocal)
        evaluate(builder, F_vec, m, True)
        step.finish(reciprocal, inverse, 0)
        if closing and not inverse and FWP_mod is not None:
            FWP_mod.CALLS.append(dict(
                n=step.n, window_top=n, closing=True, mode='d63_retained_3flag_wth_split_step2',
            ))

        for j in (1, 0):
            step = steps[j]
            step.finish(step.undo_source(2 - j, not inverse), inverse, 2 - j)
        overflow(transpose=inverse)
        low_basis(True, inverse)
        assert all(s.flag is None and s.flagmask is None and s.debt is None for s in steps)

    return emit_d63_window


def install(pipeline, key) -> dict:
    """Install Design 63 converter-only upgrades onto a configured V12+D42+D50+D53+D56+D60(+D61+D62) pipeline."""
    import sys
    import transpose14_window as TW
    import window_transpose_handoff as WTH

    FWP = sys.modules.get('final_window_phase_pair')
    prev_wth_emit = WTH.emit
    prev_win_emit = TW.emit

    WTH.emit = make_d63_wth(WTH, prev_wth_emit)
    TW.transpose_tensor = WTH

    win_emit = make_d63_window_emit(TW, FWP, prev_win_emit)
    TW.emit = win_emit
    if FWP is not None:
        FWP.emit = win_emit

    return dict(
        design='Design 63: Direct third_flag Window Handoff & 2-Bit Punctured 3-Flag Retention in WTH (63A)',
        windows=[17, 14, 11],
        wth_calls=6,
        static_and_mean_T_saved_per_wth_call=31,
        incremental_raw_static_T_saved_vs_d62=186,
        incremental_postpass_static_T_saved_vs_d62=186,
        incremental_mean_T_saved_vs_d62=186.0,
        converter_finish_raw_static_T_q890=118919,
        converter_finish_postpass_static_T_q890=118783,
        converter_finish_standalone_raw_static_T_q877=118930,
        replaced_v12_functions=list(REPLACED_V12_FUNCTIONS),
        touches_key_or_source_or_scan=False,
    )
