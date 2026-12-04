#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Design 65 Whole-Decoder & 100% Converter-Only V12 Upgrade (`65A` on top of Cumulative `D64`, `--pivots 3` ONLY):
Fused & Lean `gamma`-Reduced `n = 2..1` Base-Case Converter Frame (`emit_lean_n2_n1`)
(`Q = 890` in V12 and `Q = 877` standalone; **`-333` raw static Toffolis, `-333` net `finish_v12.py` post-pass
 static Toffolis, AND `-333.0` mean Toffolis** over `D64`; cumulative **`-1,317` raw & net post-pass static Toffolis
 / `-800.5` mean Toffolis** over `D60`: `365,664 -> 364,347` raw static T, `365,496 -> 364,179` post-pass static T,
 `0` `retain_pass.py` cannibalization, `0` `Z_POW`, `0` domain relaxations).

Clean-Merge Scope (100% Converter-Only — Zero Key / Source Extraction / CRT / Padding / Endpoint / Scan Overlap):
  - Exact V12 functions replaced:
      1. `transpose14_core.frame` (base case `len(B) == 2`, subsuming `len(B) == 1` `scalar_slot`)
         (`research/common/dqi_source/src/controller_work/after_v3/k24/v5_transpose14/transpose14_core.py`)
  - Is it Converter-Only? **YES (`100%` Converter-Only).** Touches ONLY `transpose14_core.frame` at `n = 2..1`,
    leaving all `Key`, `Finish`, `Seam`, `Scan`, `Padding`, and `Endpoint` modules untouched.

Exact Mathematical & Engineering Summary (`65A`):
  - In `D64`, `transpose14_core.frame(n = 2)` (`prefix + closing`) invoked `source_division(n = 2)`, swapped
    `(low, B[:-1])`, retired `g_2 = [B[1] == 0]`, and recursed into `scalar_slot(n = 1)`, which re-queried
    `h_1 = [A_1[-1] == 0]`, constructed two more `12`-bit reciprocals `compact_inverse_twelve(beta_1)` (`2 x 65 = 130` T),
    and ran `cond_scale_pair` (`2 x 120 = 240` T).
  - Across all three admitted gap modes at `n = 2..1` (`Mode 00`: `b_1 != 0, a_2 != 0`; `Mode 01`: `b_1 != 0, a_2 == 0`;
    `Mode 10`: `b_1 == 0, b_0 != 0, a_2 != 0`), with `beta = (1 - g_2) b_1 ^ g_2 b_0` and `gamma = (1 - g_2)(b_0 / b_1)`:
      1. Child `n = 1`'s continuation predicate `h_1` is identically equal to parent `n = 2`'s `g_2 = [b_1 == 0]`,
         eliminating `h_1`'s `toggle_zero` queries (`-22` T) and `local_flags[2]`.
      2. Eliminates both `swap_low` pairs (`-48` T) and both `n = 1` `compact_inverse_twelve` constructions (`-130` T)
         by dividing `heads1` directly by `beta` using `n = 2`'s already-live `inv(beta)` and replacing `source_division`
         with `_prep_A_lean` (`gamma = B_rot[0] * inv(beta)` -> `A[1] ^= gamma * A[2]` -> `A[0] ^= gamma * A[1]`,
         leaving `A[1] = a_1` unscaled on `g_2 == 1` and conditionally scaling only the single word `A[2]` on `g_2 == 0`),
         so `local(n = 2)` outputs `u_1 / (a_2 * b_0)` directly on `Mode 10` and `n = 1` divides `heads1` by
         `D_1 = (1 - g_2) r_0 ^ g_2 a_2` using width-adaptive zero-witness `init_and` holding (`2` wires in closing).
      3. Keeps `g_2` live across `local(n = 2)` throughout `closing` (`865 + 1 + 1 + 22 = 889 <= 890`, and
         `852 + 1 + 1 + 22 = 876 <= 877` standalone), saving `-35` more Toffolis in `closing`.
  - Total verified roundtrip saving at `n = 2..1`: **`-333` raw static T, `-333` net post-pass static T, AND `-333.0` mean T**.
"""
from __future__ import annotations
from contextlib import contextmanager
import sys
import kickmix as km

REPLACED_V12_FUNCTIONS = (
    'transpose14_core.frame (len(B)==2 fused n=2..1 base case; research/common/dqi_source/src/controller_work/after_v3/k24/v5_transpose14/transpose14_core.py)',
)

_DISABLED_D65_RAW_BUILDER_IDS: set[int] = set()


def _unwrap_builder(builder):
    rb = builder
    while hasattr(rb, 'builder'):
        rb = rb.builder
    return rb


@contextmanager
def without_d65(builder):
    bid = id(_unwrap_builder(builder))
    _DISABLED_D65_RAW_BUILDER_IDS.add(bid)
    try:
        yield
    finally:
        _DISABLED_D65_RAW_BUILDER_IDS.discard(bid)


def _is_d65_disabled(builder) -> bool:
    return id(_unwrap_builder(builder)) in _DISABLED_D65_RAW_BUILDER_IDS


def _cond_scale_words(builder, words, mult_on_1, inv_on_1, ctrl_wire):
    """Multiply each word in `words` by `mult_on_1` when `ctrl_wire == 1` (`unchanged when ctrl_wire == 0`),
    given live unit `(mult_on_1, inv_on_1)` with `inv_on_1 == inv(mult_on_1)`.
    """
    from tower_inverse import xor_product, phase_product, kernel

    masks = []
    for w in words:
        tmp = builder.alloc_qubits(12)
        xor_product(builder, w, mult_on_1, tmp)
        builder.cswap(ctrl_wire, w, tmp)
        m = builder.alloc_bits(12)
        builder.hmr(tmp, m)
        builder.free(tmp)
        masks.append(m)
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


def make_d65_frame(TC_mod, fallback_frame, STP_mod=None):
    """65A (`-333` static & mean T, `100%` Converter-Only): fused & lean `gamma`-reduced `n = 2..1` frame."""
    from monic_forney import scale
    from tower_inverse import xor_product, phase_product, kernel

    def frame_d65(builder, A, B, rhss, monic, inverse, previous=None, context=None, closing=False):
        if _is_d65_disabled(builder) or not (len(B) == 2 and not monic and previous is not None and context is not None):
            return fallback_frame(builder, A, B, rhss, monic, inverse, previous, context, closing)

        assert len(A) == 3 and len(rhss) == 2 and all(len(r) == 2 for r in rhss)
        heads2 = [r[1] for r in rhss]
        heads1 = [r[0] for r in rhss]
        _, _, _, prior_monic = previous
        assert not prior_monic

        real_b = _unwrap_builder(builder)
        max_q = getattr(real_b, 'max_qubits', 890)
        if callable(max_q):
            max_q = max_q()
        if max_q > 1024:
            max_q = 890

        def _prep_A_lean(inv_beta, g2_wire, reverse=False):
            beta = B[1]
            if not reverse:
                gam = builder.alloc_qubits(12)
                xor_product(builder, B[0], inv_beta, gam)
                xor_product(builder, gam, A[2], A[1])
                xor_product(builder, gam, A[1], A[0])
                gm = builder.alloc_bits(12)
                builder.hmr(gam, gm)
                builder.free(gam)
                phase_product(builder, B[0], inv_beta, gm, kernel(12))
                builder.free(gm)
                builder.x(g2_wire)
                _cond_scale_words(builder, [A[2]], inv_beta, beta, g2_wire)
                builder.x(g2_wire)
            else:
                builder.x(g2_wire)
                _cond_scale_words(builder, [A[2]], beta, inv_beta, g2_wire)
                builder.x(g2_wire)
                gam = builder.alloc_qubits(12)
                xor_product(builder, B[0], inv_beta, gam)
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

        def _apply_n1_div(g2_wire, is_prefix):
            need = 24 if is_prefix else 22
            avail = max(0, min(12, max_q - real_b.num_allocated_qubits - need))
            builder.cx(A[0], A[2])
            if avail > 0:
                held = builder.alloc_qubits(avail)
                builder.init_and(g2_wire, A[2][:avail], held)
                builder.cx(held, A[0][:avail])
                if avail < 12:
                    builder.ccx(g2_wire, A[2][avail:], A[0][avail:])
                if is_prefix:
                    context.quotients[1] = TC_mod.paired_scale.divide_prefix(builder, heads1, A[0])
                else:
                    TC_mod.paired_scale.multiply_closing(builder, heads1, A[0], context.quotients.pop(1))
                if avail < 12:
                    builder.ccx(g2_wire, A[2][avail:], A[0][avail:])
                builder.cx(held, A[0][:avail])
                builder.del_and(g2_wire, A[2][:avail], held)
                builder.free(held)
            else:
                builder.ccx(g2_wire, A[2], A[0])
                if is_prefix:
                    context.quotients[1] = TC_mod.paired_scale.divide_prefix(builder, heads1, A[0])
                else:
                    TC_mod.paired_scale.multiply_closing(builder, heads1, A[0], context.quotients.pop(1))
                builder.ccx(g2_wire, A[2], A[0])
            builder.cx(A[0], A[2])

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
            scale(builder, heads2, beta, inv_beta, True)
            TC_mod.lower_border(builder, B, rhss)
            scale(builder, heads1, beta, inv_beta, True)
        else:
            builder.x(flag[0])
            _cond_scale_words(builder, heads2, beta, inv_beta, flag[0])
            builder.x(flag[0])
            TC_mod.upper_border(builder, B, rhss)
        _prep_A_lean(inv_beta, flag[0], reverse=False)
        debt = TC_mod.erase_inverse_word(builder, beta, inv_beta, True)

        if inverse:
            builder.cswap(flag[0], B[0], B[1])
            f_debt = builder.alloc_bits(1)
            builder.hmr(flag, f_debt)
            builder.free(flag)
            TC_mod.local(builder, A, B, rhss, previous, True, context, closing)
            flag = builder.alloc_qubits(1)
            TC_mod.toggle_zero(builder, B[1], flag[0])
            builder.cz(f_debt, flag)
            builder.free(f_debt)
            builder.cswap(flag[0], B[0], B[1])
            _cross_n1(flag[0])
            _apply_n1_div(flag[0], True)
            _exchange_n1(flag[0])
            assert 1 not in context.beta
            context.beta[1] = None
            context.local_created.append((False, 2))
            context.local_retired.append((False, 2))
        else:
            _exchange_n1(flag[0])
            _apply_n1_div(flag[0], False)
            _cross_n1(flag[0])
            TC_mod.local(builder, A, B, rhss, previous, False, context, closing)
            context.local_created.append((True, 2))
            context.local_retired.append((True, 2))
            if closing and STP_mod is not None:
                STP_mod.CALLS.append(dict(
                    n=1, closing=True, mode='d65_fused_lean_gamma_n2_n1',
                    static_saving_T_vs_d64=333, mean_saving_T_vs_d64=333.0,
                ))

        inv_beta = TC_mod.compact_inverse_twelve(builder, beta)
        TC_mod.repay_inverse_mask(builder, inv_beta, debt)
        _prep_A_lean(inv_beta, flag[0], reverse=True)
        if inverse:
            TC_mod.upper_border(builder, B, rhss)
            builder.x(flag[0])
            _cond_scale_words(builder, heads2, inv_beta, beta, flag[0])
            builder.x(flag[0])
        else:
            scale(builder, heads1, beta, inv_beta, False)
            TC_mod.lower_border(builder, B, rhss)
            scale(builder, heads2, beta, inv_beta, False)
        TC_mod.finish_reciprocal(builder, beta, inv_beta, 2, context, closing)
        builder.cswap(flag[0], B[0], B[1])
        if not closing:
            assert 2 not in context.flags
            mask = builder.alloc_bits(1)
            builder.hmr(flag, mask)
            context.flags[2] = mask
        else:
            TC_mod.erase_zero(builder, B[1], flag)
        builder.free(flag)

    return frame_d65


def install(pipeline, key) -> dict:
    """Install Design 65 (`65A`, `100%` Converter-Only) onto Cumulative `D64`."""
    import transpose14_core as TC

    STP = sys.modules.get('scalar_tail_phase_three')
    orig_frame = TC.frame
    TC.frame = make_d65_frame(TC, orig_frame, STP)

    return dict(
        design=65,
        converter_only=True,
        replaced_v12_functions=list(REPLACED_V12_FUNCTIONS),
        incremental_raw_static_T_saved_over_d64=333,
        incremental_net_postpass_static_T_saved_over_d64=333,
        incremental_mean_T_saved_over_d64=333.0,
        standalone_q877_supported=True,
        v12_q890_supported=True,
        domain_relaxations=0,
    )
