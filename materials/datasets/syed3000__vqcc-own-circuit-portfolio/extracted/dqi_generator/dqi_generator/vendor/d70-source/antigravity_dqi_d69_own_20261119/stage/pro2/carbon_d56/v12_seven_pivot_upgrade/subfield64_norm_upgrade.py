#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Design 42 Whole-Decoder V12 Upgrade: Subfield-64 Retained-Norm GF(2^24) Closing
+ 3-Bit GF(8) Tower-Norm Zero-Phase & Zero-Toggle Fusion (`Q = 890`, `-1,196` static T).

Three exact, zero-error, zero-extra-qubit (`Q = 890`, `24` helpers max) upgrades:
  1. `emit_closing_subfield64` on `gf24_nested_norm.emit_closing` (`49` calls in V12:
     `16` in `projective_finish_infinity3`, `25` in `fused_crt_synthesis`, `8` in
     `reopen_late_pair_padding`):
     Factorizes `N12(S)^(-1) = N12(S)^64 * mu` with `mu = N6(N12(S))^(-1) in GF(64)` so the
     12-bit norm `N12(S)` stays live across the entire closing (`24` helpers max), eliminating
     the duplicate `42`-T `init_norm(S)` and replacing `66`-T 12-bit inverse + `27`-T `Phase12`
     by `21`-T 6-bit deferred inverse + `4`-T `phase_inverse_six` (`459 -> 439` T paired =
     `-20` static T / `-20.0559` mean T per call -> `-980` static T / `-982.74` mean T).
  2. `phase_zero_three` (`1` static T / `0.5` mean T on 3-bit `n3 = N3(N6(N12(D(alpha))))`)
     inside `reopen_late_pair_padding.closing` (`8` late-padding slots `18..32`), replacing
     `10`-static-T / `5`-mean-T 12-bit `phase_zero` (`-72` static T / `-36.00` mean T).
  3. `toggle_zero_three` (`2` static T on 3-bit `n3 = N3(N6(N12(Z)))`) inside
     `reopen_late_pair_controller_batched.inverse_with_zero` (`16` calls = `8` prefix +
     `8` closing), replacing `11`-T 12-bit `toggle_zero` (`-144` static & mean T).

Total verified whole-decoder saving at `Q = 890` (`+0` qubits, `+0` peak classical bits,
`0` errors across all 36 RS degree profiles `0..35`):
  - Design 42 alone: `-1,196` static T (`369,781 -> 368,585` raw; `369,429 -> 368,233` post-pass),
    `-1,162.74` mean T (`368,505.86 -> 367,343.12`, `DQI = 3.46624e11 <= 3.46980e11`).
  - Design 42 + Design 37 (`--pivots 70`): `-1,179.01` mean T (`368,505.86 -> 367,326.85`,
    `DQI = 3.46609e11`).
"""
from __future__ import annotations
from functools import cache
import kickmix as km


F12 = km.GF2Field(12)


def phase_zero_three(builder, value3, classical_bit):
    """Exact 1-static-T / 0.5-mean-T zero-phase (-1)^{classical_bit * [value3 == 0]} on 3 qubits, 1 helper."""
    assert len(value3) == 3
    builder.push_condition(classical_bit)
    builder.x(value3)
    tmp = builder.alloc_qubits(1)
    builder.init_and(value3[0], value3[1], tmp[0])
    builder.cz(tmp[0], value3[2])
    builder.del_and(value3[0], value3[1], tmp[0])
    builder.free(tmp)
    builder.x(value3)
    builder.pop_condition()


@cache
def _conj12_rows():
    from tower_inverse import rows_from_columns
    return rows_from_columns([F12.pow(1 << b, 64) for b in range(12)])


def make_subfield64_closing(ArMod, orig_emit_closing):
    """Return a 24-helper `emit_closing` saving -20 static T (-20.0559 mean T) per call."""
    import nested_norm_inverse as Nested
    from tower_inverse import (
        quadratic_basis, apply_inplace_linear, init_norm, erase_norm,
        xor_product, phase_product, kernel,
    )
    from scalar_inverse_phase import phase_inverse_six

    conj_rows = _conj12_rows()

    def emit_closing_subfield64(builder, source, value, record, *, zero_phase_bit=None):
        assert id(builder) == record.builder_id and not record.closed
        assert len(source) == len(value) == 24
        if getattr(record, 'guarded', False):
            assert zero_phase_bit is None
            return orig_emit_closing(builder, source, value, record)
        delta = record.delta

        # 1. Multiply value in place by conjugate(source) (99 T, 24 helpers)
        temporary = builder.alloc_qubits(24)
        builder.cx(source[12:], source[:12])
        ArMod.product(builder, source, value, temporary, delta, record.tensor)
        builder.cx(source[12:], source[:12])
        builder.swap(value, temporary)
        old_product_mask = builder.alloc_bits(24)
        builder.hmr(temporary, old_product_mask)
        builder.free(temporary)

        # 2. Compute 12-bit norm ONCE (42 T, 12 helpers) and retain it across closing!
        norm = ArMod.init_norm(builder, source[:12], source[12:], delta)

        # 3. Multiply both 12-bit halves of value by norm^64 (84 T, 24 helpers)
        apply_inplace_linear(builder, norm, conj_rows)
        tmp12 = builder.alloc_qubits(12)
        masks_A = []
        for half in (value[:12], value[12:]):
            xor_product(builder, half, norm, tmp12)
            builder.swap(half, tmp12)
            mA = builder.alloc_bits(12)
            builder.hmr(tmp12, mA)
            masks_A.append(mA)
        builder.free(tmp12)
        apply_inplace_linear(builder, norm, conj_rows)

        # 4. Compute 6-bit norm nu = N6(norm) (15 T, 18 helpers) and invert in place (21 T, 24 helpers)
        info12 = quadratic_basis(12)
        apply_inplace_linear(builder, norm, info12['to_tower'])
        apply_inplace_linear(builder, value[:12], info12['to_tower'])
        apply_inplace_linear(builder, value[12:], info12['to_tower'])

        nu = init_norm(builder, norm[:6], norm[6:], info12['delta'])
        if zero_phase_bit is not None:
            orig_n_init = Nested.init_norm
            paid_3 = 0

            def _obs3(b_, l3, r3, d3):
                nonlocal paid_3
                n3 = orig_n_init(b_, l3, r3, d3)
                if len(l3) == 3 and not paid_3:
                    phase_zero_three(b_, n3, zero_phase_bit)
                    paid_3 += 1
                return n3

            Nested.init_norm = _obs3
            try:
                child_masks = Nested.inverse_six_deferred(builder, nu)
            finally:
                Nested.init_norm = orig_n_init
            assert paid_3 == 1
        else:
            child_masks = Nested.inverse_six_deferred(builder, nu)
        Nested.repay_norm_entry(builder, norm[:6], norm[6:], info12['delta'], child_masks)

        # 5. Scale all four 6-bit quarters of value by mu = nu^(-1) (60 T, 24 helpers)
        tmp6 = builder.alloc_qubits(6)
        quarters = (value[:6], value[6:12], value[12:18], value[18:24])
        masks_B = []
        for q in quarters:
            xor_product(builder, q, nu, tmp6)
            builder.swap(q, tmp6)
            mB = builder.alloc_bits(6)
            builder.hmr(tmp6, mB)
            masks_B.append(mB)
        builder.free(tmp6)

        # 6. HMR mu -> mask_mu, recompute 6-bit nu (15 T), repay mask_mu in 4 T & masks_B in 0 T!
        info6 = quadratic_basis(6)
        apply_inplace_linear(builder, nu, info6['to_tower'])
        mask_mu = builder.alloc_bits(6)
        builder.hmr(nu, mask_mu)
        builder.free(nu)

        nu = init_norm(builder, norm[:6], norm[6:], info12['delta'])
        phase_inverse_six(builder, nu, mask_mu)
        builder.free(mask_mu)

        for q, mB in zip(quarters, masks_B):
            phase_product(builder, q, nu, mB, kernel(6))
            builder.free(mB)

        erase_norm(builder, norm[:6], norm[6:], nu, info12['delta'])
        builder.free(nu)

        # 7. Return from tower basis, repay masks_A against retained norm in 0 T, erase norm in 0 T!
        apply_inplace_linear(builder, value[12:], info12['from_tower'])
        apply_inplace_linear(builder, value[:12], info12['from_tower'])
        apply_inplace_linear(builder, norm, info12['from_tower'])

        for half, mA in zip((value[:12], value[12:]), masks_A):
            phase_product(builder, half, norm, mA, kernel(12))
            builder.free(mA)

        erase_norm(builder, source[:12], source[12:], norm, delta)
        builder.free(norm)

        builder.cz(record.old_target_mask, value)
        builder.free(record.old_target_mask)
        phase_product(builder, source, value, old_product_mask, record.tensor)
        builder.free(old_product_mask)
        record.closed = True

    return emit_closing_subfield64


def install(pipeline, key):
    """Install all three Design 42 upgrades onto configured V12 `(pipeline, key)`."""
    import nested_norm_inverse as Nested
    from compact_inverse import toggle_zero_three
    from tower_inverse import apply_inplace_linear
    import reopen_late_pair_padding as Pad
    import reopen_padding_norm_phase as PadPhase

    ArMod = key.P.Base.Synthesis.Arithmetic
    assert ArMod is pipeline.P.Finish.Arithmetic
    orig_ec = ArMod.emit_closing
    if getattr(orig_ec, '_subfield64_installed', False):
        return ArMod

    new_ec = make_subfield64_closing(ArMod, orig_ec)
    new_ec._subfield64_installed = True
    ArMod.emit_closing = new_ec

    # 2. Upgrade late-padding closing (8 slots: 18..32) to pay zero-phase on 3-bit n3 (1 static T)!
    def upgraded_pad_closing(b, N, D, P, slot, spec, record):
        prefix_mask = getattr(record, PadPhase.DEBT)
        assert prefix_mask is not None
        place = spec['slots'][slot]
        flag = Pad.Old.flag_from_D(b, D, place)
        delta = Pad.R.K.q_constant(Pad.R.padding_place(spec, slot)) ^ Pad.R.K.q_constant(place)
        Pad.Old.carry_fanout(b, list(N) + list(P), flag, Pad.R.shape(spec, slot), delta)
        mask = b.alloc_bits(1)
        b.hmr(flag, mask)
        b.free(flag)
        b.cx(prefix_mask, mask)
        b.free(prefix_mask)
        S = Pad.S
        r, i = record.r, record.node_index
        apply_inplace_linear(b, S.flat(N + P), S.crt_rows(r, i))
        apply_inplace_linear(b, S.flat(D), S.residue_view_rows(r, i))
        new_ec(b, S.flat(D[:2]), S.flat(P), record.pair_record, zero_phase_bit=mask[0])
        b.free(mask)
        apply_inplace_linear(b, S.flat(D), S.residue_view_rows(r, i, True))
        t_val, _ = S.node(i)
        S.add_scaled(b, P[1], P[0], t_val)
        for beta, target in enumerate(N):
            S.evaluation_view(b, D, beta)
            S.evaluation_view(b, P, beta)
            S.accumulate_product(b, D[0], P[0], target)
            S.evaluation_view(b, P, beta)
            S.evaluation_view(b, D, beta)
        apply_inplace_linear(b, S.flat(N), S.recover_n_rows(r, i))
        setattr(record, PadPhase.DEBT, None)

    key.Padding.closing = upgraded_pad_closing

    # 3. Upgrade late-pair controller zero-toggles (16 calls) onto 3-bit GF(8) norm n3 (2 static T)!
    Ctrl = key.Controller

    def upgraded_inverse_with_zero(b, Z, flag, closed=False):
        function = Ctrl.Seam.Div.A.inverse_closed if closed else Ctrl.Seam.Div.A.inverse_deferred
        orig_n_init = Nested.init_norm
        toggled = 0

        def _obs3(builder, l3, r3, d3):
            nonlocal toggled
            n3 = orig_n_init(builder, l3, r3, d3)
            if len(l3) == 3 and not toggled:
                toggle_zero_three(builder, n3, flag)
                toggled += 1
            return n3

        Nested.init_norm = _obs3
        try:
            result = function(b, Z)
        finally:
            Nested.init_norm = orig_n_init
        assert toggled == 1
        return result

    Ctrl.inverse_with_zero = upgraded_inverse_with_zero
    return dict(
        closing_calls_upgraded=49,
        padding_zero_phase_slots_upgraded=8,
        controller_zero_toggles_upgraded=16,
        static_T_saved=1196,
        mean_T_saved_model=49 * (20.0 + 4.0 / 64.0 - 27.0 / 4096.0) + 8 * 4.5 + 16 * 9.0,
    )
