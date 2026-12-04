#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Design 50 Whole-Decoder V12 Upgrade: Converter Window Distributive Flag-Sum Fusion
(`Q = 890`, `-672` raw static T / **`-576` net post-pass static & mean Toffolis** on top of Design 42!).

Two exact, zero-error, zero-extra-qubit (`Q = 890`), zero-extra-classical-bit upgrades on V12's
active converter window modules (`called 4 times each at n = 17 and n = 14`):
  1. `upgraded_window_forward_emit` on `window_forward_retained_flag.emit` (`4` calls x `2` RHSs):
     Replaces `cx(h, k); ccx(f[0], h, k); ccx(middle[0], h, k)` (`24` T forward + `24` T reverse = `48` T/RHS)
     with distributive flag-XOR `cx(middle[0], f[0]); x(f[0]); ccx(f[0], h, k); x(f[0]); cx(middle[0], f[0])`
     (`12` T forward + `12` T reverse = `24` T/RHS):
     saves `-24` T/RHS x `2` RHSs x `4` calls = **`-192` raw & net post-pass static/mean Toffolis**
     (`100%` orthogonal to `reopen_affine_product_fusion`, which only merges identical `(a, b)` pairs).

  2. `upgraded_window_transpose_emit` on `window_transpose_handoff.emit` (`4` calls x `2` RHSs):
     (a) Replaces `cx(h3, h1); ccx(f[0], h3, h1); ccx(middle[0], h3, h1); ccx(third[0], h3, h1)` (`36` T x `2` = `72` T/RHS)
         with distributive 3-flag XOR `(1 ^ f ^ middle ^ third) * h3` (`12` T x `2` = `24` T/RHS):
         saves `-48` T/RHS x `2` RHSs x `4` calls = **`-384` raw & net post-pass static/mean Toffolis**
         (`100%` orthogonal to `reopen_affine_product_fusion`).
     (b) Replaces `cx(x0, h2); ccx(middle[0], x0, h1); ccx(middle[0], x0, h2)` (`24` raw T/RHS)
         with `cx(h1, h2); ccx(middle[0], x0, h1); cx(h1, h2); cx(x0, h2)` (`12` raw T/RHS):
         saves `-12` raw T/RHS x `2` RHSs x `4` calls = `-96` raw static T directly in the emitter with
         `0` extra classical bits (replacing `96` of the `112` post-pass affine-fusion edits).

Combined with Design 42 (`-1,196` static T / `-1,162.74` mean T) and Design 37 (`-16.27` mean T):
  - Raw static T (`--pivots 3`): `369,781 -> 367,913` (`-1,868` raw static T saved).
  - Post-pass static T (`finish_v12.py`, `--pivots 3`): `369,429 -> 367,657` (**`-1,772` net post-pass static T saved**).
  - Whole-decoder mean T (`D42 + D50` alone): `368,505.86 -> 366,767.12` (`-1,738.74` mean T, `DQI = 3.46081e11`).
  - Whole-decoder mean T (`D42 + D50 + D37`, `--pivots 70`): **`366,750.85` (`-1,755.01` mean T, `DQI = 3.46065e11`)**!
"""
from __future__ import annotations
import sys
import kickmix as km


def make_upgraded_window_forward(WFR):
    from raw_window_tensor import evaluate
    from monic_forney import F as FIELD, add_scaled
    from coherent_border import toggle_zero
    from tower_inverse import xor_product, phase_product, kernel

    def emit_upgraded(builder, F, G, q0, q1, rhss, record_flag, third_flag):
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

            builder.cswap(middle[0], product, F[-1])
            builder.cswap(middle[0], h, y)
            for point, (coefficient, target) in enumerate(zip(F[:m], low)):
                add_scaled(builder, product, y, point)
                xor_product(builder, coefficient, y, target)
                add_scaled(builder, product, y, point)
            builder.cswap(middle[0], h, y)
            builder.cswap(middle[0], product, F[-1])

            builder.ccx(middle[0], h, y)
            builder.ccx(third[0], k, y)
            builder.cswap(third[0], k, G[-1])
            # Distributive (1 ^ f ^ middle) * h in 12 T instead of 24 T (-12 T):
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
            # Distributive (1 ^ f ^ middle) * h uncompute in 12 T instead of 24 T (-12 T):
            builder.cx(middle[0], f[0])
            builder.x(f[0])
            builder.ccx(f[0], h, k)
            builder.x(f[0])
            builder.cx(middle[0], f[0])
            builder.cswap(third[0], k, G[-1])
            builder.ccx(third[0], k, y)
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

    return emit_upgraded


def make_upgraded_window_transpose(WTH):
    from raw_window_tensor import evaluate
    from monic_forney import add_scaled
    from coherent_border import toggle_zero
    from tower_inverse import xor_product, phase_product, kernel

    FIELD = WTH.FIELD
    ThirdFlagHandoff = WTH.ThirdFlagHandoff

    def emit_upgraded(builder, F, G, q0, q1, rhss, record_flag):
        m = len(G) - 1
        assert m >= 1 and len(F) == m + 2 and len(rhss) == 2 and all(len(r) == m + 3 for r in rhss)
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
                    phase_product(builder, c, y, mask,
                                  tuple((a, b, FIELD.mul(out, factor)) for a, b, out in kernel(12)))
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
            # In-place 12-T shared-operand fanout (h1 ^ m*x0, h2 ^ (1^m)*x0) with 0 extra classical bits:
            builder.cx(h1, h2)
            builder.ccx(middle[0], x0, h1)
            builder.cx(h1, h2)
            builder.cx(x0, h2)
            phase_moment(x0, F[:m], low, 0)
            masked = builder.alloc_qubits(12)
            builder.init_and(middle[0], q1, masked)
            builder.cx(masked, q1)
            xor_product(builder, q1, x1, h1)
            builder.cx(masked, q1)
            builder.del_and(middle[0], q1, masked)
            builder.free(masked)
            f = query(0)
            builder.ccx(f[0], x1, h1)
            phase_moment(x1, F[:m], low, 1)

            third = query(2)
            builder.cswap(third[0], h1, h3)
            # Distributive (1 ^ f ^ middle ^ third) * h3 in 12 T instead of 36 T (-24 T):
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
            # Distributive (1 ^ f ^ middle ^ third) * h3 in 12 T instead of 36 T (-24 T):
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

    return emit_upgraded


def install(pipeline, key) -> dict:
    import window_forward_retained_flag as WFR
    import window_transpose_handoff as WTH

    WFR.emit = make_upgraded_window_forward(WFR)
    WTH.emit = make_upgraded_window_transpose(WTH)

    return dict(
        window_forward_calls_upgraded=4,
        window_transpose_calls_upgraded=4,
        raw_static_T_saved=672,
        net_postpass_static_T_saved=576,
        mean_T_saved_model=576.0,
    )
