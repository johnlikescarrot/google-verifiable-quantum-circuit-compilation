#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Design 60 General Degree-Gap Polynomial Converter Upgrade (`Q = 890` in V12; `Q = 877` standalone):
`-1,393` raw static Toffolis vs `V12 + D42 + D50 + D53 + D56` (`120,647 -> 119,254` T `[M]`),
`-2,738` raw static Toffolis vs stock V12's converter (`121,992 -> 119,254` T `[M]`).

Clean-Merge Scope (Converter-Only — Zero Key / Source / CRT / Padding / Scan / Gauge Overlap):
  Exact V12 functions/globals replaced by `install(pipeline, key)`:
    1. `window_forward_retained_flag.emit`
       (`research/common/dqi_source/src/controller_work/after_v3/blocks/window_forward_retained_flag.py`)
    2. `window_transpose_handoff.emit`
       (`research/common/dqi_source/src/controller_work/after_v3/blocks/window_transpose_handoff.py`)
    3. `transpose14_window.WINDOWS`, `transpose14_window.TRANSPOSE_WINDOWS`,
       `transpose14_window.emit`, `transpose14_window.Step.shared_source`
       (`research/common/dqi_source/src/controller_work/after_v3/k24/v5_transpose14/transpose14_window.py`)
    4. `final_window_phase_pair.TRANSPOSE_WINDOWS`, `final_window_phase_pair.emit`
       (`research/width_v5/final_window_phase_pair.py`)
    5. `transpose14_core.local` (preserves `56E` `transpose14_core.frame` + `56F` + `22`-helper closing mask)
       (`research/common/dqi_source/src/controller_work/after_v3/k24/v5_transpose14/transpose14_core.py`)
    6. `transpose14_core.scalar_slot`
       (`research/common/dqi_source/src/controller_work/after_v3/k24/v5_transpose14/transpose14_core.py`)
    7. `scalar_tail_phase_three.scalar_slot`
       (`research/width_v5/scalar_tail_phase_three.py`)
"""
from __future__ import annotations
import kickmix as km

REPLACED_V12_FUNCTIONS = (
    'window_forward_retained_flag.emit (research/common/dqi_source/src/controller_work/after_v3/blocks/window_forward_retained_flag.py)',
    'window_transpose_handoff.emit (research/common/dqi_source/src/controller_work/after_v3/blocks/window_transpose_handoff.py)',
    'transpose14_window.{WINDOWS,TRANSPOSE_WINDOWS,emit,Step.shared_source} (research/common/dqi_source/src/controller_work/after_v3/k24/v5_transpose14/transpose14_window.py)',
    'final_window_phase_pair.{TRANSPOSE_WINDOWS,emit} (research/width_v5/final_window_phase_pair.py)',
    'transpose14_core.local (research/common/dqi_source/src/controller_work/after_v3/k24/v5_transpose14/transpose14_core.py; preserves 56E frame)',
    'transpose14_core.scalar_slot (research/common/dqi_source/src/controller_work/after_v3/k24/v5_transpose14/transpose14_core.py)',
    'scalar_tail_phase_three.scalar_slot (research/width_v5/scalar_tail_phase_three.py)',
)


def make_d60_wfr(WFR_mod):
    """60A + 60B + 53B + D50 forward 3-step window tensor (`pre_evaluated_F`-capable, zero-witness G[-1] swap)."""
    from raw_window_tensor import evaluate
    from monic_forney import F as FIELD, add_scaled
    from coherent_border import toggle_zero
    from tower_inverse import xor_product, phase_product, kernel

    def emit_d60_wfr(builder, F, G, q0, q1, rhss, record_flag, third_flag, *, pre_evaluated_F=False):
        m = len(G) - 1
        assert m >= 1 and len(F) == m + 2 and len(rhss) == 2
        assert all(len(rhs) == m + 3 for rhs in rhss)
        words = [*F, *G, q0, q1, *rhss[0], *rhss[1]]
        assert all(len(word) == 12 for word in words)
        wires = [wire for word in words for wire in word]
        assert all(isinstance(wire, km.q) for wire in wires)
        assert len(set(wires)) == len(wires), 'source, head, or target views overlap'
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

            tmp10 = builder.alloc_qubits(10)
            builder.init_and(middle[0], product[:10], tmp10)
            builder.cx(tmp10, product[:10])
            builder.cswap(middle[0], product[10:], F[-1][10:])
            builder.cswap(middle[0], h, y)
            for point, (coefficient, target) in enumerate(zip(F[:m], low)):
                add_scaled(builder, product, y, point)
                xor_product(builder, coefficient, y, target)
                add_scaled(builder, product, y, point)
            builder.cswap(middle[0], h, y)
            builder.cswap(middle[0], product[10:], F[-1][10:])
            builder.cx(tmp10, product[:10])
            builder.del_and(middle[0], product[:10], tmp10)
            builder.free(tmp10)

            builder.ccx(middle[0], h, y)
            # Zero-witness `G[-1] == 0` under `third == 1`: replaces 24-T `ccx + cswap` with 12-T `ccx` (-288 T total)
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
            builder.ccx(middle[0], h, y)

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

    return emit_d60_wfr


def make_d60_wth(WTH_mod):
    """60B + 56B + 53C + D50 transpose 3-step window tensor (`pre_evaluated_F`-capable, 0-T 3-flag XOR)."""
    from raw_window_tensor import evaluate
    from monic_forney import add_scaled
    from coherent_border import toggle_zero
    from tower_inverse import xor_product, phase_product, kernel
    FIELD = WTH_mod.FIELD
    ThirdFlagHandoff = WTH_mod.ThirdFlagHandoff

    def emit_d60_wth(builder, F, G, q0, q1, rhss, record_flag, *, pre_evaluated_F=False):
        m = len(G) - 1
        assert m >= 1 and len(F) == m + 2 and len(rhss) == 2
        assert all(len(rhs) == m + 3 for rhs in rhss)
        words = [*F, *G, q0, q1, *rhss[0], *rhss[1]]
        assert all(len(word) == 12 for word in words)
        wires = [wire for word in words for wire in word]
        assert all(isinstance(wire, km.q) for wire in wires)
        assert len(set(wires)) == len(wires), 'source, head, or target views overlap'
        assert callable(record_flag)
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

        def shared_source_form(f=None):
            if f is None:
                f = query(0)
            masked = builder.alloc_qubits(12)
            builder.init_and(f[0], q0, masked)
            builder.cx(masked, q0)
            for rhs in rhss:
                xor_product(builder, q0, rhs[-2], rhs[-1])
            builder.cx(masked, q0)
            builder.del_and(f[0], q0, masked)
            builder.free(masked)
            release(0, f)

        if not pre_evaluated_F:
            evaluate(builder, F, m)
        evaluate(builder, G, m)
        shared_source_form()

        middle = query(1)
        for rhs_index, rhs in enumerate(rhss):
            low = rhs[:m]
            h3, h2, h1 = rhs[m:]
            x0, x1 = builder.alloc_qubits(12), builder.alloc_qubits(12)
            for point, (c, y) in enumerate(zip(F[:m], low)):
                add_scaled(builder, x0, x1, point)
                xor_product(builder, c, y, x0)
                add_scaled(builder, x0, x1, point)
            builder.cx(h1, h2)
            builder.ccx(middle[0], x0, h1)
            builder.cx(h1, h2)
            builder.cx(x0, h2)
            phase_moment(x0, F[:m], low, 0)

            f = query(0)
            masked11 = builder.alloc_qubits(11)
            builder.init_and(middle[0], q1[1:], masked11)
            builder.cx(masked11, q1[1:])
            builder.cswap(middle[0], q1[0], F[-1][0])
            builder.cx(f[0], q1[0])
            xor_product(builder, q1, x1, h1)
            builder.cx(f[0], q1[0])
            builder.cswap(middle[0], q1[0], F[-1][0])
            builder.cx(masked11, q1[1:])
            builder.del_and(middle[0], q1[1:], masked11)
            builder.free(masked11)
            phase_moment(x1, F[:m], low, 1)
            if rhs_index == 0:
                release(0, f)

        third = query(2)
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
        shared_source_form(f)
        evaluate(builder, G, m, True)
        if not pre_evaluated_F:
            evaluate(builder, F, m, True)
        return ThirdFlagHandoff(builder, third, G[-1])

    return emit_d60_wth


def _split_step2_extract_quotients_fwd(step, reciprocal):
    from monic_forney import scale
    from tower_inverse import xor_product
    b = step.b
    m = len(step.B) - 1
    q0, q1 = step.A[m], step.A[m + 1]
    C = step.B[:-1]
    beta = step.B[-1]
    scale(b, [q1], beta, reciprocal, True)
    masked = b.alloc_qubits(12)
    b.init_and(step.flag[0], C[-2], masked)
    b.cx(masked, C[-1])
    xor_product(b, q1, C[-1], q0)
    b.cx(masked, C[-1])
    b.del_and(step.flag[0], C[-2], masked)
    b.free(masked)
    scale(b, [q0], beta, reciprocal, True)


def _split_step2_undo_quotients_rev(step, reciprocal):
    from monic_forney import scale
    from tower_inverse import xor_product
    b = step.b
    m = len(step.B) - 1
    q0, q1 = step.A[m], step.A[m + 1]
    C = step.B[:-1]
    beta = step.B[-1]
    scale(b, [q0], beta, reciprocal, False)
    masked = b.alloc_qubits(12)
    b.init_and(step.flag[0], C[-2], masked)
    b.cx(masked, C[-1])
    xor_product(b, q1, C[-1], q0)
    b.cx(masked, C[-1])
    b.del_and(step.flag[0], C[-2], masked)
    b.free(masked)
    scale(b, [q1], beta, reciprocal, False)


def _split_step2_eval_products(b, G_eval, F_eval, q0, q1, g):
    from monic_forney import add_scaled, F as FIELD
    from tower_inverse import xor_product
    masked0 = b.alloc_qubits(12)
    masked1 = b.alloc_qubits(12)
    b.init_and(g, q0, masked0)
    b.init_and(g, q1, masked1)
    for point, (coefficient, target) in enumerate(zip(G_eval, F_eval)):
        def expose():
            add_scaled(b, q1, q0, point)
            add_scaled(b, masked0, q0, point ^ 1)
            add_scaled(b, masked1, q0, FIELD.mul(point, point ^ 1))
        expose()
        xor_product(b, coefficient, q0, target)
        expose()
    b.del_and(g, q1, masked1)
    b.del_and(g, q0, masked0)
    b.free(masked1)
    b.free(masked0)


def make_d60_window_emit(TW_mod, FWP_mod=None):
    """60B + 60C split-`Step(2)` single-reciprocal 3-step window emitter (`WINDOWS = {17, 14, 11}`)."""
    from raw_window_tensor import evaluate
    from monic_forney import evaluate_low, high_terms, add_scaled, scale, F as FIELD, flat
    from tower_inverse import apply_inplace_linear
    C = TW_mod.C

    orig_shared_source = TW_mod.Step.shared_source

    def _shared_source_standalone_aware(self, reciprocal=None, reverse=False):
        if self.n == 17 and getattr(self.context, 'standalone_no_gauge', False):
            b = self.b
            beta = self.B[-1]
            q0, q1, low = self.A[-2], self.A[-1], self.A[:-2]
            evaluate_low(b, low)
            if reverse:
                C.virtual.products(b, self.B[:-1], low, q0, q1, self.flag[0])
                reciprocal = C.compact_inverse_twelve(b, beta)
                scale(b, [q0], beta, reciprocal, False)
                self.shared_neighbor(q0, q1, low)
                scale(b, [q1], beta, reciprocal, False)
            else:
                scale(b, [q1], beta, reciprocal, True)
                self.shared_neighbor(q0, q1, low)
                scale(b, [q0], beta, reciprocal, True)
                debt = C.erase_inverse_word(b, beta, reciprocal, True)
                C.virtual.products(b, self.B[:-1], low, q0, q1, self.flag[0])
            evaluate_low(b, low, True)
            return reciprocal if reverse else debt
        return orig_shared_source(self, reciprocal, reverse)

    TW_mod.Step.shared_source = _shared_source_standalone_aware

    def emit_d60_window(builder, A, B, rhss, inverse, previous, context, closing):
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
                    step.release()
                    handoff = TW_mod.transpose_tensor.emit(
                        builder, F_vec, G_vec, B[n - 2], B[n - 1], rhss,
                        lambda slot, mask: steps[slot].merge('flagmask', mask),
                        pre_evaluated_F=True,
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
            step.release()
            low_basis(transpose=True)
            handoff = TW_mod.transpose_tensor.emit(
                builder, F_vec, G_vec, B[n - 2], B[n - 1], rhss,
                lambda slot, mask: steps[slot].merge('flagmask', mask),
                pre_evaluated_F=True,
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
                n=step.n, window_top=n, closing=True, mode='d60_split_step2_single_reciprocal',
            ))

        for j in (1, 0):
            step = steps[j]
            step.finish(step.undo_source(2 - j, not inverse), inverse, 2 - j)
        overflow(transpose=inverse)
        low_basis(True, inverse)
        assert all(s.flag is None and s.flagmask is None and s.debt is None for s in steps)

    return emit_d60_window


def make_d60_local(TC_mod):
    """Width-adaptive `transpose14_core.local` (`max_q <= 890` in V12, `max_q <= 877` standalone)."""
    def local_d60(builder, A, B, rhss, previous, inverse, context=None, closing=False):
        q1 = A[-1]
        heads = [r[-1] for r in rhss]

        def apply_factor():
            if context is None:
                if inverse:
                    TC_mod.divide(builder, heads, q1)
                else:
                    TC_mod.scale_words(builder, heads, q1)
            elif closing:
                assert not inverse
                TC_mod.paired_scale.multiply_closing(builder, heads, q1, context.quotients.pop(len(B)))
            else:
                assert inverse and len(B) not in context.quotients
                context.quotients[len(B)] = TC_mod.paired_scale.divide_prefix(builder, heads, q1)

        if previous is None:
            apply_factor()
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
            real_b = builder
            while hasattr(real_b, 'builder'):
                real_b = real_b.builder
            max_q = getattr(real_b, 'max_qubits', 890)
            if callable(max_q):
                max_q = max_q()
            if max_q > 1024:
                max_q = 890
            if inverse and len(B) == 16 and context is not None and hasattr(context, 'gauge_carrier'):
                context.gauge_carrier.clean_boundary()
                context.gauge_h_requeries += 1
            peak_helpers = 22 if (closing and not inverse) else 24
            avail = max(0, min(12, max_q - real_b.num_allocated_qubits - peak_helpers))
            if avail > 0:
                held = builder.alloc_qubits(avail)
                builder.init_and(h[0], prior_q1[:avail], held)
                builder.cx(held, q1[:avail])
                if avail < 12:
                    builder.ccx(h[0], prior_q1[avail:], q1[avail:])
                apply_factor()
                if avail < 12:
                    builder.ccx(h[0], prior_q1[avail:], q1[avail:])
                builder.cx(held, q1[:avail])
                builder.del_and(h[0], prior_q1[:avail], held)
                builder.free(held)
            else:
                builder.ccx(h[0], prior_q1, q1)
                apply_factor()
                builder.ccx(h[0], prior_q1, q1)

        if inverse:
            exchange()
        else:
            cross()
        TC_mod.defer_local_flag(builder, q1, h, len(B), context, closing)
        builder.free(h)

    return local_d60


def make_d60_scalar_slot(TC_mod, STP_mod=None):
    """60D (`-223` T): single-reciprocal beta-cancellation `scalar_slot` at `n = 1`."""
    from tower_inverse import xor_product, phase_product, kernel
    from monic_forney import scale

    def cond_scale_pair(builder, words, mult, inv_mult, h_wire):
        masks = []
        for w in words:
            tmp = builder.alloc_qubits(12)
            xor_product(builder, w, mult, tmp)
            builder.cswap(h_wire, w, tmp)
            m = builder.alloc_bits(12)
            builder.hmr(tmp, m)
            builder.free(tmp)
            masks.append(m)
        sel = builder.alloc_qubits(12)
        builder.cx(mult, inv_mult)
        builder.init_and(h_wire, inv_mult, sel)
        builder.cx(mult, inv_mult)
        builder.cx(mult, sel)
        for w, m in zip(words, masks):
            phase_product(builder, w, sel, m, kernel(12))
            builder.free(m)
        builder.cx(mult, sel)
        builder.cx(mult, inv_mult)
        builder.del_and(h_wire, inv_mult, sel)
        builder.cx(mult, inv_mult)
        builder.free(sel)

    def scalar_slot_d60(builder, A, B, rhss, monic, inverse, previous, context=None, closing=False):
        heads = [r[0] for r in rhss]
        beta = B[0]
        if monic:
            if inverse:
                TC_mod.divide(builder, heads, beta)
            else:
                TC_mod.scale_words(builder, heads, beta)
            return
        assert previous is not None
        q1 = A[-1]
        prior_heads, prior_q0, prior_q1, prior_monic = previous
        assert not prior_monic

        h = builder.alloc_qubits(1)
        TC_mod.toggle_zero(builder, q1, h[0])

        def cross():
            masked = builder.alloc_qubits(12)
            builder.init_and(h[0], prior_q0, masked)
            for head, old_head in zip(heads, prior_heads):
                xor_product(builder, masked, old_head, head)
            builder.del_and(h[0], prior_q0, masked)
            builder.free(masked)

        def exchange():
            for head, old_head in zip(heads, prior_heads):
                builder.cswap(h[0], head, old_head)

        real_b = builder
        while hasattr(real_b, 'builder'):
            real_b = real_b.builder
        max_q = getattr(real_b, 'max_qubits', 890)
        if callable(max_q):
            max_q = max_q()
        if max_q > 1024:
            max_q = 890

        if inverse:
            reciprocal = TC_mod.compact_inverse_twelve(builder, beta)
            TC_mod.accept_debt(builder, reciprocal, 1, context, closing)
            scale(builder, heads, beta, reciprocal, True)
            cross()
            cond_scale_pair(builder, prior_heads, reciprocal, beta, h[0])
            TC_mod.finish_reciprocal(builder, beta, reciprocal, 1, context, closing)

            avail = max(0, min(12, max_q - real_b.num_allocated_qubits - 24))
            if avail > 0:
                held = builder.alloc_qubits(avail)
                builder.init_and(h[0], prior_q1[:avail], held)
                builder.cx(held, q1[:avail])
                if avail < 12:
                    builder.ccx(h[0], prior_q1[avail:], q1[avail:])
                context.quotients[1] = TC_mod.paired_scale.divide_prefix(builder, heads, q1)
                if avail < 12:
                    builder.ccx(h[0], prior_q1[avail:], q1[avail:])
                builder.cx(held, q1[:avail])
                builder.del_and(h[0], prior_q1[:avail], held)
                builder.free(held)
            else:
                builder.ccx(h[0], prior_q1, q1)
                context.quotients[1] = TC_mod.paired_scale.divide_prefix(builder, heads, q1)
                builder.ccx(h[0], prior_q1, q1)
            exchange()
        else:
            exchange()
            avail = max(0, min(12, max_q - real_b.num_allocated_qubits - 22))
            if avail > 0:
                held = builder.alloc_qubits(avail)
                builder.init_and(h[0], prior_q1[:avail], held)
                builder.cx(held, q1[:avail])
                if avail < 12:
                    builder.ccx(h[0], prior_q1[avail:], q1[avail:])
                TC_mod.paired_scale.multiply_closing(builder, heads, q1, context.quotients.pop(1))
                if avail < 12:
                    builder.ccx(h[0], prior_q1[avail:], q1[avail:])
                builder.cx(held, q1[:avail])
                builder.del_and(h[0], prior_q1[:avail], held)
                builder.free(held)
            else:
                builder.ccx(h[0], prior_q1, q1)
                TC_mod.paired_scale.multiply_closing(builder, heads, q1, context.quotients.pop(1))
                builder.ccx(h[0], prior_q1, q1)

            reciprocal = TC_mod.compact_inverse_twelve(builder, beta)
            TC_mod.accept_debt(builder, reciprocal, 1, context, closing)
            cond_scale_pair(builder, prior_heads, beta, reciprocal, h[0])
            cross()
            scale(builder, heads, beta, reciprocal, False)
            TC_mod.finish_reciprocal(builder, beta, reciprocal, 1, context, closing)
            if closing and STP_mod is not None:
                STP_mod.CALLS.append(dict(
                    n=1, closing=True, mode='d60_single_reciprocal_beta_cancel',
                    old_roundtrip_static_T=1418, new_roundtrip_static_T=1195, static_saving_T=223,
                ))

        TC_mod.defer_local_flag(builder, q1, h, 1, context, closing)
        builder.free(h)

    return scalar_slot_d60


def install(pipeline, key) -> dict:
    """Install Design 60 converter-only upgrades onto a configured V12+D56 (or D56+reciprocal) pipeline."""
    import sys
    import transpose14_core as TC
    import transpose14_window as TW
    import window_forward_retained_flag as WFR
    import window_transpose_handoff as WTH

    FWP = sys.modules.get('final_window_phase_pair')
    STP = sys.modules.get('scalar_tail_phase_three')

    WFR.emit = make_d60_wfr(WFR)
    WTH.emit = make_d60_wth(WTH)
    TW.tensor = WFR
    TW.transpose_tensor = WTH

    TW.WINDOWS.clear()
    TW.WINDOWS.update({17, 14, 11})
    TW.TRANSPOSE_WINDOWS.clear()
    TW.TRANSPOSE_WINDOWS.update({17, 14, 11})
    if FWP is not None and FWP.TRANSPOSE_WINDOWS is not TW.TRANSPOSE_WINDOWS:
        FWP.TRANSPOSE_WINDOWS.clear()
        FWP.TRANSPOSE_WINDOWS.update({17, 14, 11})

    win_emit = make_d60_window_emit(TW, FWP)
    TW.emit = win_emit
    if FWP is not None:
        FWP.emit = win_emit

    TC.local = make_d60_local(TC)
    sc_emit = make_d60_scalar_slot(TC, STP)
    TC.scalar_slot = sc_emit
    if STP is not None:
        STP.scalar_slot = sc_emit

    return dict(
        design='Design 60: General Degree-Gap Polynomial Converter Upgrade (60A+60B+60C+60D)',
        windows=[17, 14, 11],
        admitted_window_modes=['000', '100', '010', '001'],
        within_window_101_exclusions=['{17,15}', '{14,12}', '{11,9}'],
        within_window_101_rate_per_window=2.0 ** -24,
        converter_raw_static_T_d56=120647,
        converter_raw_static_T_d60=119254,
        incremental_raw_static_T_saved_vs_d56=1393,
        cumulative_converter_raw_static_T_saved_vs_stock_v12=2738,
        sub_upgrades=dict(
            d60ab_split_step2_and_zero_witness_swap_n17_n14_T_saved=702,
            d60c_third_window_n11_T_saved=468,
            d60d_scalar_slot_beta_cancel_n1_T_saved=223,
        ),
        replaced_v12_functions=list(REPLACED_V12_FUNCTIONS),
        touches_key_or_source_or_scan=False,
    )
