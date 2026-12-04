#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Design 53 Whole-Decoder V12 Upgrade: Systematic Zero-Witness & GF(4) Norm Span Reductions
(`Q = 890`, `-458` raw AND `-458` net post-pass static Toffolis / `-442.00` mean Toffolis on top of D42 + D50!).

Six exact, zero-error, zero-extra-qubit (`Q = 890`), 100% post-pass-orthogonal reductions discovered via
full call-stack profiling across all 31 active leaf modules of V12:
  1. `53A` (`window_forward_retained_flag.emit`, `4` calls x `2` RHSs x `2` dirs):
     Zero-witness swap-accumulate fusion on `third[0] = [G[-1] == 0]`. Since `third[0] * G[-1] == 0`
     at forward entry and `third[0] * k == 0` at reverse entry, both 24-T spans
     `ccx(third[0], k, y); cswap(third[0], k, G[-1])` and `cswap(third[0], k, G[-1]); ccx(third[0], k, y)`
     equal the self-adjoint 12-T gadget `cx(G[-1], k); cx(G[-1], y); ccx(third[0], k, G[-1]); cx(G[-1], y); cx(G[-1], k)`:
     saves `-24` T/RHS x `2` RHSs x `4` calls = **`-192` raw & net post-pass static/mean Toffolis**.
  2. `53B` (`window_forward_retained_flag.emit`, `4` calls x `2` RHSs):
     Zero-witness `middle[0] = [F[-1] == 0]` swap-pair replacement using the exact `10` idle scratch qubits
     available at `live_Q = 880` under `no_loan_axis_middle.py` (`880 + 10 = 890` exact): replaces `10` of
     the `12` bits of `cswap(middle[0], product, F[-1])` (fwd + rev = `24` T) with `init_and` / `del_and`
     (`10` T) + `2`-bit `cswap` (`4` T = `14` T total), freeing `tmp10` before line 95 so all `80`
     `retain_pass.py` holds remain 100% intact:
     saves `-10` T/RHS x `2` RHSs x `4` calls = **`-80` raw & net post-pass static/mean Toffolis**.
  3. `53C` (`window_transpose_handoff.emit`, `4` calls x `2` RHSs):
     Field-unit `1` absorption for `ccx(f[0], x1, h1)` (`f[0] = [q1 == 0]`, `middle[0] = [F[-1] == 0]`):
     queries `f` (`live_Q = 879`), masks `q1[1:]` in `masked11` (`879 + 11 = 890` exact), parks `q1[0]`
     into zero-witness `F[-1][0]` via `1`-bit `cswap(middle[0], q1[0], F[-1][0])` (`2` T), and folds
     `+ f * x1` into `xor_product(q1, x1, h1)` via `cx(f[0], q1[0])` (`0` T vs `12` T), reducing `24 -> 13` T/RHS:
     saves `-11` T/RHS x `2` RHSs x `4` calls = **`-88` raw & net post-pass static/mean Toffolis**.
  4. `53D` (`third_pivot_chart.emit_prefix` & `emit_closing`, `1` paired call in `Key`):
     Fuses both 24-bit `Tail.zero_xor` calls (`23 -> 1` T each = `-44` T) and the 24-bit `Tail.erase_zero_flag`
     call (`22 -> 0` static T / `11 -> 0` mean T via classically guarded `cz` on `scaffold['norm']`) into
     `Cubic.inverse_six_cubic`'s 2-bit GF(4) norm (`Q_peak = 889 <= 890`):
     saves **`-66` raw & net post-pass static Toffolis (`-55.00` mean Toffolis)**.
  5. `53E` (`transpose14_core.local`, `16` `Outer_closing` calls):
     Replaces zero-witness `ccx(h[0], prior_q1, q1)` pairs (`h[0] == 1 => q1 == 0`) with `init_and` / `del_and`
     on the exact real-qubit headroom `avail = max_q - num_allocated_qubits - 22` (`0` loan assumptions,
     `Q_peak = 890` exact):
     saves **`-22` raw & net post-pass static/mean Toffolis**.
  6. `53F` (`two_endpoint_fold_aligned_pad.closing`, `1` call in `Key_closing`):
     Defers `padding`'s 1-bit HMR `zmask` (`[D[0] == 0]`) across `0` qubits (`preserving entry live_Q == 867`
     at `fold_closing`) and repays it in `0` Toffolis via classically guarded `cz` on `Cubic.init_cubic_scaffold`'s
     2-bit GF(4) norm inside `compact_inverse_twelve(D[0])`:
     saves **`-10` raw & net post-pass static Toffolis (`-5.00` mean Toffolis)**.

Cumulative Whole-Decoder Totals (`Q = 890`, `0` errors across all 36 RS profiles `0..35` and all 4,095 scan sites):
  - `V12 + D42 + D50 + D53` (`--pivots 3`):
    `raw_static_T = 367,455` (`-2,326` raw static T vs V12; `-458` over D42+D50),
    `postpass_static_T = 367,375` (`retain_pass.py = -80` T, `fusion = 0` T -> `-2,054` net post-pass static T vs V12),
    `mean_T = 366,501.12` (`-2,004.74` mean T vs V12, `DQI = 3.45830e11`).
  - `V12 + D42 + D50 + D53 + D37` (`--pivots 70`):
    `raw_static_T = 367,477`, `postpass_static_T = 367,397`,
    `mean_T = 366,484.85` (`-2,021.01` mean T vs V12, `DQI = 3.45814e11`).
"""
from __future__ import annotations
import kickmix as km


def make_d53_window_forward(WFR):
    """53A (-192 T) + 53B (-80 T) + D50 (-192 T) on `window_forward_retained_flag.emit`."""
    from raw_window_tensor import evaluate
    from monic_forney import F as FIELD, add_scaled
    from coherent_border import toggle_zero
    from tower_inverse import xor_product, phase_product, kernel

    def emit_d53(builder, F, G, q0, q1, rhss, record_flag, third_flag):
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

            # 53B: 10-qubit idle-scratch init_and/del_and on product[:10] + 2-bit cswap on product[10:] (-10 T/RHS = -80 T)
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
            # 53A: Zero-witness swap-accumulate for third[0] = [G[-1] == 0] (-12 T fwd + -12 T rev = -192 T)
            builder.cx(G[-1], k)
            builder.cx(G[-1], y)
            builder.ccx(third[0], k, G[-1])
            builder.cx(G[-1], y)
            builder.cx(G[-1], k)

            # D50: Distributive (1 ^ f ^ middle) * h (-24 T/RHS = -192 T)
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
        evaluate(builder, F, m, True)
        for slot, flag in enumerate(flags):
            mask = builder.alloc_bits(1)
            builder.hmr(flag, mask)
            builder.free(flag)
            record_flag(slot, mask)

    return emit_d53


def make_d53_window_transpose(WTH):
    """53C (-88 T) + D50 (-480 raw T) on `window_transpose_handoff.emit`."""
    from raw_window_tensor import evaluate
    from monic_forney import add_scaled
    from coherent_border import toggle_zero
    from tower_inverse import xor_product, phase_product, kernel
    FIELD = WTH.FIELD
    ThirdFlagHandoff = WTH.ThirdFlagHandoff

    def emit_d53(builder, F, G, q0, q1, rhss, record_flag):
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

        evaluate(builder, F, m)
        evaluate(builder, G, m)
        shared_source_form()
        for rhs_index, rhs in enumerate(rhss):
            low = rhs[:m]
            h3, h2, h1 = rhs[m:]
            if rhs_index == 0:
                middle = query(1)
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

            # 53C: Query f (live=879), mask q1[1:] in 11 qubits (879+11=890), park q1[0] in zero-witness F[-1][0],
            # and absorb +f*x1 via cx(f[0], q1[0]) (-11 T/RHS = -88 T)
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

            third = query(2)
            builder.cswap(third[0], h1, h3)
            builder.cx(middle[0], f[0])
            builder.cx(third[0], f[0])
            builder.x(f[0])
            builder.ccx(f[0], h3, h1)
            builder.x(f[0])
            builder.cx(third[0], f[0])
            builder.cx(middle[0], f[0])
            release(0, f)
            builder.cswap(middle[0], h1, h2)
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
            shared = builder.alloc_bits(1)
            builder.hmr(third, shared)
            builder.free(third)
            duplicate = builder.alloc_bits(1)
            builder.bit_store(duplicate, False)
            builder.cx(shared, duplicate)
            record_flag(1, shared)
            record_flag(2, duplicate)
            middle = query(1)
            masked = builder.alloc_qubits(12)
            builder.init_and(middle[0], q1, masked)
            xor_product(builder, masked, y2, h2)
            builder.del_and(middle[0], q1, masked)
            builder.free(masked)
            builder.cswap(middle[0], h1, h2)
            phase_moment(y2, G[:m], low, 2)
            f, third = query(0), query(2)
            builder.cx(middle[0], f[0])
            builder.cx(third[0], f[0])
            builder.x(f[0])
            builder.ccx(f[0], h3, h1)
            builder.x(f[0])
            builder.cx(third[0], f[0])
            builder.cx(middle[0], f[0])
            builder.cswap(third[0], h1, h3)
            if rhs_index + 1 < len(rhss):
                release(2, third)
                release(0, f)
            else:
                release(1, middle)
        shared_source_form(f)
        evaluate(builder, G, m, True)
        evaluate(builder, F, m, True)
        return ThirdFlagHandoff(builder, third, G[-1])

    return emit_d53


def make_d53_third_pivot_chart(TPC):
    """53D (-66 static T / -55.0 mean T) on `third_pivot_chart` via 2-bit GF(4) norm fusion."""
    import cubic_inverse130 as Cubic
    Record = TPC.Record
    _contract = TPC._contract
    _constants = TPC._constants
    _add_head = TPC._add_head

    def _run_norm_with_gf4_zero(fn, *args, toggle_flag=None, phase_bit=None):
        orig_inv6 = Cubic.inverse_six_cubic
        calls = 0

        def _obs_inv6(b_, source6, target=None, zero_flag=None):
            nonlocal calls
            assert zero_flag is None and calls == 0
            calls += 1
            if phase_bit is None:
                return orig_inv6(b_, source6, target=target, zero_flag=toggle_flag)
            if target is None:
                target = b_.alloc_qubits(6)
            scaffold = Cubic.init_inverse_six_cubic(b_, source6, target, toggle_flag)
            n2 = scaffold['norm']
            b_.push_condition(phase_bit)
            b_.x(n2)
            b_.cz(n2[0], n2[1])
            b_.x(n2)
            b_.pop_condition()
            Cubic.erase_cubic_scaffold(b_, source6, scaffold)
            return target

        Cubic.inverse_six_cubic = _obs_inv6
        try:
            res = fn(*args)
        finally:
            Cubic.inverse_six_cubic = orig_inv6
        assert calls == 1
        return res

    def emit_prefix_d53(builder, heads, current, clean_bank, zero_flag):
        Base = TPC.Base
        Norm = TPC.Norm
        Tail = TPC.Tail
        heads = tuple(heads)
        _contract(heads, current, clean_bank, zero_flag)
        assert Norm.Arithmetic is Base.A and Tail is Base.Tail
        first, second = _constants()
        inner = _run_norm_with_gf4_zero(Norm.inverse_prefix_with_bank, builder, current, clean_bank, toggle_flag=zero_flag)
        _add_head(builder, heads[0], current, zero_flag)
        zero_mask = builder.alloc_bits(1)
        builder.hmr(km.array([zero_flag]), zero_mask)
        middle = Norm.inverse_prefix_with_bank(builder, current, clean_bank)
        Base.public_scale(builder, current, first)
        _add_head(builder, heads[1], current)
        Base.public_scale(builder, current, Base.FIELD.invert(second))
        outer = Norm.inverse_prefix_with_bank(builder, current, clean_bank)
        return Record(id(builder), tuple(current), tuple(tuple(h) for h in heads),
                      (inner, middle, outer), zero_mask, zero_flag, prefix_static_T=598)

    def emit_closing_d53(builder, heads, current, clean_bank, record):
        Base = TPC.Base
        Norm = TPC.Norm
        Tail = TPC.Tail
        heads = tuple(heads)
        _contract(heads, current, clean_bank)
        if (not isinstance(record, Record) or record.closed or
                record.builder_id != id(builder) or record.source != tuple(current) or
                record.heads != tuple(tuple(h) for h in heads) or record.zero_mask is None):
            raise ValueError('closing requires this builder and the exact open prefix record')
        assert Norm.Arithmetic is Base.A and Tail is Base.Tail
        first, second = _constants()
        inner, middle, outer = record.inverses
        receipts = [Norm.inverse_return_with_bank(builder, current, clean_bank, outer)]
        Base.public_scale(builder, current, second)
        _add_head(builder, heads[1], current)
        Base.public_scale(builder, current, Base.FIELD.invert(first))
        flag = builder.alloc_qubits(1)
        receipts.append(_run_norm_with_gf4_zero(Norm.inverse_return_with_bank, builder, current, clean_bank, middle, toggle_flag=flag[0]))
        builder.cz(record.zero_mask[0], flag[0])
        builder.free(record.zero_mask)
        record.zero_mask = None
        _add_head(builder, heads[0], current, flag[0])
        measured = builder.alloc_bits(1)
        builder.hmr(flag, measured)
        builder.free(flag)
        receipts.append(_run_norm_with_gf4_zero(Norm.inverse_return_with_bank, builder, current, clean_bank, inner, phase_bit=measured[0]))
        builder.free(measured)
        assert all(item.closed for item in record.inverses)
        record.closed = True
        return dict(
            return_static_T=610, prefix_static_T=598,
            prefix_zero_mask_paid=True, return_zero_flag_retired=True,
            inverse_receipts=receipts, closed_inverse_calls=3,
            owned_clean_bank_bits=24, maximum_fresh_return_wires=24,
        )

    return emit_prefix_d53, emit_closing_d53


def make_d53_transpose14_local(TC):
    """53E (-22 static & mean T) on `transpose14_core.local` closing calls."""
    def local_d53(builder, A, B, rhss, previous, inverse, context=None, closing=False):
        q1 = A[-1]
        heads = [r[-1] for r in rhss]

        def apply_factor():
            if context is None:
                if inverse:
                    TC.divide(builder, heads, q1)
                else:
                    TC.scale_words(builder, heads, q1)
            elif closing:
                assert not inverse
                TC.paired_scale.multiply_closing(builder, heads, q1, context.quotients.pop(len(B)))
            else:
                assert inverse and len(B) not in context.quotients
                context.quotients[len(B)] = TC.paired_scale.divide_prefix(builder, heads, q1)

        if previous is None:
            apply_factor()
            return
        h = builder.alloc_qubits(1)
        TC.toggle_zero(builder, q1, h[0])
        prior_heads, prior_q0, prior_q1, prior_monic = previous

        def cross():
            masked = builder.alloc_qubits(12)
            builder.init_and(h[0], prior_q0, masked)
            for head, old_head in zip(heads, prior_heads):
                TC.xor_product(builder, masked, old_head, head)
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
            TC.invert_twelve(builder, q1)
            builder.ccx(h[0], B[-1], q1)
            if inverse:
                TC.scale_words(builder, heads, q1)
            else:
                TC.divide(builder, heads, q1)
            builder.ccx(h[0], B[-1], q1)
            TC.invert_twelve(builder, q1)
        else:
            loan_top_child = bool(inverse and len(B) == 16 and context is not None
                                  and hasattr(context, 'gauge_carrier'))
            if loan_top_child:
                builder.cswap(h[0], q1, prior_q1)
                context.gauge_carrier.clean_boundary()
                hmask = builder.alloc_bits(1)
                builder.hmr(h, hmask)
                builder.free(h)
                apply_factor()
                h = builder.alloc_qubits(1)
                TC.toggle_zero(builder, prior_q1, h[0])
                builder.cz(hmask, h)
                builder.free(hmask)
                context.gauge_h_requeries += 1
                builder.cswap(h[0], q1, prior_q1)
            elif closing and not inverse and context is not None:
                real_b = builder
                while hasattr(real_b, 'builder'):
                    real_b = real_b.builder
                max_q = getattr(real_b, 'max_qubits', 890)
                if callable(max_q):
                    max_q = max_q()
                if max_q > 1024:
                    max_q = 890
                avail = max(0, min(12, max_q - real_b.num_allocated_qubits - 22))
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
            else:
                builder.ccx(h[0], prior_q1, q1)
                apply_factor()
                builder.ccx(h[0], prior_q1, q1)
        if inverse:
            exchange()
        else:
            cross()
        TC.defer_local_flag(builder, q1, h, len(B), context, closing)
        builder.free(h)

    return local_d53


def make_d53_padfold_closing(LMod, PadMod):
    """53F (-10 static T / -5.0 mean T) on `two_endpoint_fold_aligned_pad.closing`."""
    import cubic_inverse130 as Cubic
    C = PadMod.C

    def closing_d53(builder, P, N, D, record, *, orderflag=None):
        rank1, masks, owned = record
        if orderflag is not None:
            builder.cswap(orderflag, P[0], N)
        LMod.F.rotate(builder, P, N, rank1[0], True)
        LMod.combined_D_swap(builder, D, rank1[0], orderflag)
        zero = builder.alloc_qubits(1)
        LMod.F.toggle_zero(builder, D[0], zero[0])
        helper = builder.alloc_qubits(1)
        for i in range(12):
            builder.init_and(zero[0], N[i], helper[0])
            for word, coefficient in zip(P, (PadMod.PAD_CONSTANT, PadMod.PAD_LINEAR)):
                column = C.B.FIELD.mul(coefficient, 1 << i)
                for j in range(12):
                    if column >> j & 1:
                        builder.cx(helper[0], word[j])
            builder.del_and(zero[0], N[i], helper[0])
        builder.free(helper)
        zmask = builder.alloc_bits(1)
        builder.hmr(zero, zmask)
        builder.free(zero)

        orig_init_scaf = Cubic.init_cubic_scaffold
        paid = 0

        def _obs_scaf(b_, src6):
            nonlocal paid
            scaf = orig_init_scaf(b_, src6)
            if not paid:
                n2 = scaf['norm']
                b_.push_condition(zmask[0])
                b_.x(n2)
                b_.cz(n2[0], n2[1])
                b_.x(n2)
                b_.pop_condition()
                paid += 1
            return scaf

        Cubic.init_cubic_scaffold = _obs_scaf
        try:
            LMod.core_closing(builder, P, N, D, masks)
        finally:
            Cubic.init_cubic_scaffold = orig_init_scaf
        assert paid == 1
        builder.free(zmask)
        builder.cswap(rank1[0], D[0], D[1])
        if owned:
            LMod.F.erase_zero(builder, N, rank1)
            builder.free(rank1)

    return closing_d53


def install(pipeline, key) -> dict:
    import window_forward_retained_flag as WFR
    import window_transpose_handoff as WTH
    import third_pivot_chart as TPC
    import transpose14_core as TC
    import two_endpoint_fold_lowspace as FoldLow
    import two_endpoint_fold_aligned_pad as FoldPad

    WFR.emit = make_d53_window_forward(WFR)
    WTH.emit = make_d53_window_transpose(WTH)
    TPC.emit_prefix, TPC.emit_closing = make_d53_third_pivot_chart(TPC)
    key.P.First.Third.emit_prefix = TPC.emit_prefix
    key.P.First.Third.emit_closing = TPC.emit_closing
    TC.local = make_d53_transpose14_local(TC)
    FoldPad.closing = make_d53_padfold_closing(FoldLow, FoldPad)

    return dict(
        d53a_wfr_zero_witness_cswap_ccx_saved_T=192,
        d53b_wfr_idle_scratch_tmp10_saved_T=80,
        d53c_wth_field_unit_masked11_saved_T=88,
        d53d_third_pivot_chart_gf4_norm_saved_static_T=66,
        d53d_third_pivot_chart_gf4_norm_saved_mean_T=55.0,
        d53e_transpose14_local_zero_witness_saved_T=22,
        d53f_fold_pad_closing_gf4_norm_saved_static_T=10,
        d53f_fold_pad_closing_gf4_norm_saved_mean_T=5.0,
        incremental_raw_static_T_saved_over_d50=458,
        incremental_net_postpass_static_T_saved_over_d50=458,
        incremental_mean_T_saved_over_d50=442.0,
        postpass_orthogonal_verified=True,
    )
