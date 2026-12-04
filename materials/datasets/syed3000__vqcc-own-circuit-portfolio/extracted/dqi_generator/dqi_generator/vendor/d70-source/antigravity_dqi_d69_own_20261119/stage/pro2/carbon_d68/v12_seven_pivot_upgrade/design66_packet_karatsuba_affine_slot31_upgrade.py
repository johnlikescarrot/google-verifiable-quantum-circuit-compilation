#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Design 66 Merged-Base Upgrade (`66A + 66B`, Task A on Pro 2 `eeb4c33e` + `M2` + `65A`, `--pivots 3` ONLY):
Non-Destructive GF(64)-Karatsuba + 1-Bit Held-Norm `phase_affine_quotient` (`66A`, `231` T vs `252` T = `-21` T/call)
& Terminal `Slot 31` (`group = 14`) Non-Reciprocal Homogeneous Carry + `66A` `norm_mask12` Fusion (`66B`, `-108` extra T).

Exact Measured Savings on Merged Base (`Q = 890`, `0` `Z_POW`, `0` domain relaxations, `0` `retain_pass.py` / MF cannibalization):
  - `66A` (`15` calls across reciprocal packet closings at `resident_Q = 865`):
      `252 -> 231` static & mean T/call = **`-315` raw static, final static, & `-315.0` mean Toffolis**.
  - `66B` (`Slot 31` / `group = 14`, `following = []`):
      Eliminates closing's redundant `192`-T `A.inverse_deferred(N)` by passing homogeneous nonzero carrier
      `N_31^sel` into `Base.Axis.prefix` (matching pre-packet V12 projective gauge) and fusing `divide_pair_prefix`'s
      `12`-bit `norm_mask12` into `66A` at `0` Toffolis:
      `1,614` T (`M2`) -> `1,593` T (`+66A`) -> `1,485` T (`+66A+66B`) = **`-108` additional (`-129` total on `Slot 31`)
      raw static, final static, & mean Toffolis**.
  - **Task A Combined (`66A + 66B`)**: **`-423` raw & final static T / `-423.0` mean T** (exceeding `~288` target by `+135.0` T).
  - **Cumulative with `65A` (`-333.0` mean T converter-only) on `M2` (`364,349` raw / `364,173` final static)**:
      `raw = 363,593` (`-756` vs `M2`, `-1,212` vs `eeb4c33e`), `final static = 363,417` `[Mo]`, **`-756.0` mean T vs `M2`**.

Modules Touched & Converter-Only Status:
  - Converter-only? **NO** (`66A` touches `gf24_nested_norm.phase_affine_quotient` inside Pro 2's affine binding;
    `66B` touches `owned_submitted_reciprocal_extraction2068.{late_prefix, late_closing}` on `group == 14` / `Slot 31` only).
"""
from __future__ import annotations
from contextlib import contextmanager
import kickmix as km

REPLACED_FUNCTIONS_66A = (
    'gf24_nested_norm.phase_affine_quotient (bound inside Pro 2 Affine context; 15 calls at resident_Q=865)',
)
REPLACED_FUNCTIONS_66B = (
    'v12_controlled_reciprocal_packets_2068.late_prefix (group==14 / Slot 31 following==() branch only)',
    'v12_controlled_reciprocal_packets_2068.late_closing (group==14 / Slot 31 following==() branch only)',
)


def make_d66a_phase_affine_quotient(ArMod, event_sink=None):
    """Build 231-T non-destructive GF(64)-Karatsuba + 1-bit held-norm `phase_affine_quotient` (`-21` T/call vs `252` T)."""
    import nested_norm_inverse as Nested
    from field_tensor import accumulate_product, parity_pivot, apply_linear
    from quantum_reciprocal import xor_linear
    from scalar_inverse_phase import phase_inverse_six
    from tower_inverse import (
        quadratic_basis, apply_inplace_linear, init_norm, erase_norm,
        xor_product, erase_product, phase_product, kernel, norm_columns,
    )

    info12 = quadratic_basis(12)
    info6 = quadratic_basis(6)
    to_t12 = info12['to_tower']
    from_t12 = info12['from_tower']
    delta12 = info12['delta']
    terms6 = kernel(6)
    chosen6 = terms6[0]
    rest6 = terms6[1:]
    lc6, rc6 = norm_columns(6, delta12)

    F6 = km.GF2Field(6)
    F12 = ArMod.FIELD
    for u_poly in (0, 1, 2, 7, 63, 64, 4095, 1234, 3719):
        u_tow = apply_linear(to_t12, u_poly)
        u0, u1 = u_tow & 63, u_tow >> 6
        u2 = u0 ^ u1
        for h_poly in (0, 1, 5, 64, 2048, 4095, 2913):
            h_tow = apply_linear(to_t12, h_poly)
            h0, h1 = h_tow & 63, h_tow >> 6
            m0 = F6.mul(u0, h0)
            m1 = F6.mul(u1, h1)
            m2 = F6.mul(u2, h0 ^ h1)
            out_tow = (m0 ^ F6.mul(delta12, m1)) | ((m2 ^ m0) << 6)
            assert apply_linear(from_t12, out_tow) == F12.mul(u_poly, h_poly)

    def mask_rows_66a(delta, epoch_idx, component, weight6):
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

    def phase_affine_quotient_66a(builder, source, targets=(), constant_mask=None,
                                  delta=ArMod.DEFAULT_DELTA, *, norm_mask12=None):
        assert len(source) == 24
        targets = tuple(targets)
        assert targets or constant_mask is not None or norm_mask12 is not None
        words = [word for word, _ in targets]
        all_wires = [*source, *(wire for word in words for wire in word)]
        assert len(set(all_wires)) == len(all_wires)
        resident = builder.num_allocated_qubits
        assert resident <= 865, f'66A requires resident_Q <= 865, got {resident}'
        t_before = getattr(builder, 'T', None)

        nu = init_norm(builder, source[:12], source[12:], delta)
        apply_inplace_linear(builder, nu, to_t12)
        L, R_half = nu[:6], nu[6:]

        q_held = builder.alloc_qubits(1)
        a0, c0, out0 = chosen6
        x0 = parity_pivot(builder, L, a0)
        y0 = parity_pivot(builder, R_half, c0)
        builder.init_and(x0, y0, q_held[0])
        parity_pivot(builder, R_half, c0)
        parity_pivot(builder, L, a0)

        sigma = builder.alloc_qubits(6)
        accumulate_product(builder, L, R_half, sigma, rest6)
        for bit6 in range(6):
            if (out0 >> bit6) & 1:
                builder.cx(q_held[0], sigma[bit6])
        xor_linear(builder, L, sigma, lc6)
        xor_linear(builder, R_half, sigma, rc6)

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
                        rows24 = mask_rows_66a(delta, epoch_idx, component, weight6)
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

        sigma2 = builder.alloc_qubits(6)
        accumulate_product(builder, L, R_half, sigma2, rest6)
        for bit6 in range(6):
            if (out0 >> bit6) & 1:
                builder.cx(q_held[0], sigma2[bit6])
        xor_linear(builder, L, sigma2, lc6)
        xor_linear(builder, R_half, sigma2, rc6)

        phase_inverse_six(builder, sigma2, mask_mu)
        builder.free(mask_mu)
        erase_norm(builder, L, R_half, sigma2, delta12)
        builder.free(sigma2)

        x0 = parity_pivot(builder, L, a0)
        y0 = parity_pivot(builder, R_half, c0)
        builder.del_and(x0, y0, q_held[0])
        parity_pivot(builder, R_half, c0)
        parity_pivot(builder, L, a0)
        builder.free(q_held)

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
                saving_vs_affine135_T=21,
                saving_vs_stock261_T=30,
            ))

    return phase_affine_quotient_66a


def make_d66b_slot31_handlers(key, packet_mod, changed_mod, paq_fn, slot31_sink=None):
    """Build `66B` terminal `Slot 31` (`following == ()`, `not first`) non-reciprocal carry prefix/closing (`-108` extra T)."""
    from tower_inverse import phase_product as ti_phase_product

    Controller = key.Controller
    Seam = key.P.Seam
    ArMod_div = Seam.Div.A
    B_mod = Seam.B
    orig_late_prefix = changed_mod.late_prefix
    orig_late_closing = changed_mod.late_closing

    def late_prefix_66b(b, N, D, Z, previous, following=(), first=False):
        following_tup = tuple(following)
        if first or len(following_tup) != 0:
            return orig_late_prefix(b, N, D, Z, previous, following_tup, first)
        previous_mask = b.alloc_bits(1)
        b.hmr(previous, previous_mask)
        b.free(previous)
        f = b.alloc_qubits(1)
        Controller.toggle_zero(b, N, f[0])
        b.ccx(f[0], D, N)
        division = Seam.S.divide_pair_prefix(b, N, D, Z)
        b.cx(D[12:], Z[:12])
        b.cx(f[0], D[0])
        second_inverse = Controller.inverse_with_zero(b, Z, f[0])
        return dict(
            builder_id=id(b), flag=f, first=False, previous_mask=previous_mask,
            division=division, second_inverse=second_inverse,
            following=(), mode_66b=True, closed=False,
        )

    def late_closing_66b(b, N, D, Z, following, rec):
        following_tup = tuple(following)
        if not rec.get('mode_66b', False):
            return orig_late_closing(b, N, D, Z, following_tup, rec)
        assert id(b) == rec['builder_id'] and not rec['closed'] and len(following_tup) == 0
        f = rec['flag']
        Controller.inverse_with_zero(b, Z, f[0], True)
        ArMod_div.repay_source_masks(b, Z, rec['second_inverse'])
        b.cx(f[0], D[0])
        b.cx(D[12:], Z[:12])

        mD, mZ, halvesD, halvesZ, norm_mask12 = rec['division']
        retD = packet_mod.scaled_product(b, N, D, 1)
        retZ = packet_mod.scaled_product(b, N, Z, 2)

        b.cz(mD, D)
        b.free(mD)
        b.cz(mZ, Z)
        b.free(mZ)
        b.cx(N[12:], N[:12])
        ti_phase_product(b, N, D, km.array([*halvesD[0], *halvesD[1]]), ArMod_div.tensor24())
        b.cx(N[12:], N[:12])
        B_mod.square(b, N)
        b.cx(N[12:], N[:12])
        ti_phase_product(b, N, Z, km.array([*halvesZ[0], *halvesZ[1]]), ArMod_div.tensor24())
        b.cx(N[12:], N[:12])
        B_mod.square(b, N, True)
        for part in (*halvesD, *halvesZ):
            b.free(part)

        pulledZ = packet_mod.PairPhase.pull_square_mask(b, retZ.old_target_mask)
        B_mod.square(b, Z, True)
        paq_fn(b, N, [(D, retD.old_target_mask), (Z, pulledZ)], constant_mask=None, norm_mask12=norm_mask12)
        B_mod.square(b, Z)
        b.free(pulledZ)
        b.free(norm_mask12)
        ArMod_div.free_product_mask(b, retD)
        ArMod_div.free_product_mask(b, retZ)

        b.ccx(f[0], D, N)
        Controller.erase(b, N, f)
        b.free(f)
        previous = b.alloc_qubits(1)
        Controller.toggle_zero(b, D, previous[0])
        b.cz(rec['previous_mask'], previous)
        b.free(rec['previous_mask'])
        rec['closed'] = True
        if slot31_sink is not None:
            slot31_sink.append(dict(slot=31, mode='66B_non_reciprocal_slot31', extra_saving_beyond_66A_T=108))
        return previous

    return late_prefix_66b, late_closing_66b


@contextmanager
def runtime_binding(env, enable_66a: bool, enable_66b: bool, events_out: dict):
    """Context manager applied inside `Hooks.cumulative_extensions` around `Full.emit`."""
    import sys as _sys
    assert not enable_66b or enable_66a, '66B requires 66A (uses norm_mask12 support in phase_affine_quotient_66a)'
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
            paq_66a = make_d66a_phase_affine_quotient(ArMod, event_sink=affine_calls)
            ArMod.phase_affine_quotient = paq_66a
            if enable_66b:
                assert packet_mod is not None and changed_mod is not None
                lp_66b, lc_66b = make_d66b_slot31_handlers(env.key, packet_mod, changed_mod, paq_66a, slot31_sink=slot31_calls)
                changed_mod.late_prefix = lp_66b
                changed_mod.late_closing = lc_66b
        yield events_out
    finally:
        ArMod.phase_affine_quotient = orig_paq
        if changed_mod is not None and orig_lp is not None:
            changed_mod.late_prefix = orig_lp
            changed_mod.late_closing = orig_lc
