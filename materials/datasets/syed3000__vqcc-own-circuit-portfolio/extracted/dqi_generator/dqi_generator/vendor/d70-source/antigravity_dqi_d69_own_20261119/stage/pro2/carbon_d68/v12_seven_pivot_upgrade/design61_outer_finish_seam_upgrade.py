#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Design 61 Whole-Decoder V12 Upgrade (`61A + 61B` on top of Cumulative `D60`, `--pivots 3` ONLY):
Unscaled `Outer <-> Finish` Degree-34 Handoff, Deferred Quotient-Mask Seam & Shielded Idle-Qubit Norm Retention
(`Q = 890`, **`-179` raw static Toffolis AND `-179` net `finish_v12.py` post-pass static Toffolis** over `D60`;
 `-149` raw & post-pass static Toffolis in `--converter-only-d61` mode with `Q = 877` standalone support).

Includes verified `D60` site census confirming `0` remaining un-upgraded `gf24_nested_norm.emit_closing` copies
(`D42`'s `subfield64_norm_upgrade.py` already replaced all `41` unguarded copies = `25` in `fused_crt_synthesis` +
`16` in `projective_finish_infinity3` plus all `8` late-padding copies in `reopen_late_pair_padding`, and `D56`'s
`56A` further upgraded all `8` late-padding copies).

Exact Mathematical & Engineering Summary:
  1. `61A` — `Outer <-> Finish` Unscaled `H = N[34]` Handoff & Deferred `q = D[34]` Quotient Mask
     (`-149` raw & post-pass static T, `Q = 890` in V12 and `Q = 877` standalone, `0` domain relaxation,
      Converter/Finish/Seam ONLY):
     - In stock `transpose_handoff_outer.emit_prefix` (odd degree `35`), after `core.emit`, V12 constructed
       a second `reciprocal = compact_inverse_twelve(s)` (`65` T, `s = sqrt(D[35])`), executed
       `scale([q], s, reciprocal, False)` (`42` T) and `scale([H], s, reciprocal, True)` (`42` T), and
       deferred `erase_inverse_word(s, reciprocal, True)`.
     - In `projective_finish_infinity3.geometry()`, column `34` (`X[34] = H`) of `pre_matrix` is `0` in all
       `34` rows `r != 32` (`32` finite CRT rows + `Z_1` at row `33` + `Z_0` at row `34`) and `M[32] = 1`
       in row `32` (`Z_2`). Immediately afterward, `unit_jet_tensor` multiplied `Z_2 ^ high_lift(Z_0, Z_1)`
       by `D[35]`, undoing the division of `H` by `D[35]` (`wasting 42 T in Outer_prefix and 42 T in Seam`).
     - `61A` keeps `H` unscaled (`s^2 * H_div_s = D[35] * X_34_old`) across `Outer -> Finish -> Scan -> Finish -> Seam`,
       updates row `32` of `pre_matrix` to `[0, ..., 0, 1]` (`invertible over GF(2^12)`), folds
       `D[35] * (Z2_rest ^ high_lift(Z_0, Z_1))` into `X[32]` in `Finish.emit_prefix` (`42` T, `0` HMR debt,
       replacing `Jet`'s `i = 2` `42`-T product) and undoes `D[35] * Z2_rest` in `Finish.emit_closing` (`42` T),
       and replaces `compact_inverse_twelve(s) + scale([q], s, reciprocal, False)` (`107` T) in `Outer_prefix`
       with `xor_product(q, s, tmp); swap(q, tmp); hmr(tmp, q_mask)` (`42` T, `-65` T), repaying `q_mask` in
       `0` Toffolis via `phase_product(q, reciprocal, q_mask, kernel(12))` against `Finish`'s already-live
       `reciprocal = inv(sqrt(D[35]))` in `finish_outer_seam.outer_closing_with_inverse`.
     - Total `61A`: `-107` T (`Outer_prefix`) + `0` T (`Finish`) `- 42` T (`Seam`) = **`-149` static & mean T**.

  2. `61B` — CNOT- & Condition-Shielded Idle-Qubit Norm-Product Retention (`-30` raw & net post-pass static T,
     `Q = 890` exact, `0` cannibalization of `retain_pass.py`, optional via `include_key_d61b=True`):
     - `retain_pass.py` misses repeated `init_norm` bilinear products whenever `parity_pivot` / intermediate CNOTs
       (`cx(N[12:], N[:12])`, `square(N)`) temporarily flip and restore source wires (`updating last_write`)
       or whenever calls occur inside classical conditions (`push_condition`, `depth > 0`).
     - `61B-1` (`reopen_repeated_seam_shared.closing`, all `15` calls in `Key_closing` at `entry_live_Q == 865`,
       `peak_helpers = 24`, using `1` idle qubit `q889 -> Q_peak = 890` exact): holds one rank-1 `kernel(12)`
       parity-pivot AND product across both `(N[:12], N[12:])` `init_norm` calls (`+1` `init_and` `- 2` `ccx -> cx`
       `= -1` T/call x `15` calls = **`-15` raw & net post-pass static T**).
     - `61B-2` (`quotient_phase84_mask_guard.phase_quotients12`, all `15` calls in `Key_closing` at
       `entry_live_Q == 877`, `peak_helpers = 12`, using `1` idle qubit `q889 -> Q_peak = 890` exact): lifts
       `to_tower`/`from_tower` outside `push_condition(active[0])` and holds one rank-1 `kernel(6)` parity-pivot
       AND product across both `(left, right)` `init_norm` calls unconditionally (`0`-T `del_and`:
       `+1 - 2 = -1` T/call x `15` calls = **`-15` raw & net post-pass static T**).

Exact V12 Functions Replaced:
  - `61A` (Converter/Finish/Seam ONLY — `0` Key / Source Extraction / Padding / Scan overlap):
    1. `transpose_handoff_outer.emit_prefix`
    2. `projective_finish_infinity3.{emit_prefix, emit_closing, emit_closing_keep_inverse}`
    3. `finish_outer_seam.outer_closing_with_inverse`
  - `61B` (Key `Seam.closing` & `quotient_phase84_mask_guard.phase_quotients12`; disable with
     `install(..., include_key_d61b=False)` or `--converter-only-d61` if replacing Key externally):
    4. `reopen_repeated_seam_shared.closing`
    5. `quotient_phase84_mask_guard.phase_quotients12`
"""
from __future__ import annotations
from contextlib import contextmanager
from functools import cache
import kickmix as km

_DISABLED_61B_BUILDER_IDS: set[int] = set()


@contextmanager
def without_d61b(builder):
    bid = id(builder)
    _DISABLED_61B_BUILDER_IDS.add(bid)
    try:
        yield
    finally:
        _DISABLED_61B_BUILDER_IDS.discard(bid)


@cache
def _finish_d61_tables():
    import projective_finish_infinity3 as FinishMod
    import unit_jet_tensor as JetMod
    from field_tensor import invert_field_matrix
    from fused_crt_synthesis import field_rows

    F = FinishMod.F
    spec = FinishMod.geometry()
    pre_mat = [list(row) for row in spec['pre_matrix']]
    assert all(pre_mat[r][34] == (1 if r == 32 else 0) for r in range(35))
    pre_un_mat = [row[:] for row in pre_mat]
    pre_un_mat[32] = [1 if j == 34 else 0 for j in range(35)]
    pre_un_inv_mat = invert_field_matrix(pre_un_mat, F)
    assert all(pre_un_inv_mat[j][32] == (1 if j == 34 else 0) for j in range(35))

    pre_un_rows = field_rows(pre_un_mat)
    pre_un_inv_rows = field_rows(pre_un_inv_mat)
    y34_indices = (*range(32), 33, 34)
    M_poly = spec['M']
    hl_cols = JetMod.high_lift_columns()
    r_cols_prefix = []
    r_cols_closing = []
    for y_word_idx in y34_indices:
        for bit in range(12):
            val = 1 << bit
            x_orig = [F.mul(pre_un_inv_mat[j][y_word_idx], val) for j in range(34)]
            z2_rest = 0
            for j in range(32):
                z2_rest ^= F.mul(M_poly[j], x_orig[j + 2])
            hl_val = hl_cols[bit] if y_word_idx == 34 else (hl_cols[12 + bit] if y_word_idx == 33 else 0)
            r_cols_prefix.append(z2_rest ^ hl_val)
            r_cols_closing.append(z2_rest)
    return dict(
        spec=spec,
        pre_un_rows=pre_un_rows,
        pre_un_inv_rows=pre_un_inv_rows,
        r_cols_prefix=tuple(r_cols_prefix),
        r_cols_closing=tuple(r_cols_closing),
        jet_tensor=JetMod.product_tensor(3, 2, 3),
    )


def make_d61a_outer_finish_seam(OuterMod, FinishMod, SeamMod):
    """Build 61A (`-149` static & mean T) replacements for Outer, Finish, and Seam."""
    from compact_inverse import compact_inverse_twelve
    from field_tensor import accumulate_product
    from monic_forney import flat, scale
    from projective_carry import erase_inverse_word
    from quantum_reciprocal import xor_linear
    from tower_inverse import apply_inplace_linear, kernel, phase_product, xor_product

    tables = _finish_d61_tables()
    spec = tables['spec']
    pre_un_rows = tables['pre_un_rows']
    pre_un_inv_rows = tables['pre_un_inv_rows']
    r_cols_prefix = tables['r_cols_prefix']
    r_cols_closing = tables['r_cols_closing']
    jet_tensor = tables['jet_tensor']
    orig_outer_prefix = OuterMod.emit_prefix

    def emit_outer_prefix_d61a(builder, locator, numerator, histories=(), *,
                               gauge_flag, gauge_other, fused=False, stage=lambda _: None):
        if len(numerator) != 35 or histories or fused:
            return orig_outer_prefix(
                builder, locator, numerator, histories,
                gauge_flag=gauge_flag, gauge_other=gauge_other, fused=fused, stage=stage,
            )
        original_builder = builder
        builder = OuterMod.GaugeLender(builder, gauge_flag)
        D, O, E, X = OuterMod._shape(locator, numerator, histories, fused)
        d = len(O)
        assert d == 35 and not E and not fused
        assert len(gauge_other) == 12
        assert not set([gauge_flag, *gauge_other]) & set(q_w for word in D + O for q_w in word)
        context = OuterMod.core.PhaseContext(builder)
        context.gauge_carrier = OuterMod.GaugeCarrier(builder, gauge_flag, gauge_other)
        context.gauge_h_requeries = 0
        OuterMod._basis(builder, D + O + E, 2048)
        A, B = D[::2], D[1::2]
        even, odd, H = O[::2][:-1], O[1::2], O[-1]
        s, q = B[-1], A[-1]
        context.outer['night_odd_leading'] = OuterMod.paired_scale.divide_prefix(builder, [H, q], s)
        for coefficient, target in zip(B[:-1], even):
            xor_product(builder, H, coefficient, target)
        for coefficient, target in zip(B[:-1], A[:-1]):
            xor_product(builder, q, coefficient, target)
        stage('odd_border_and_elimination')
        OuterMod.core.emit(builder, B, A[:-1], [even, odd], True, context, False)
        for coefficient, target in zip(B[:-1], A[:-1]):
            xor_product(builder, q, coefficient, target)
        tmp_q = builder.alloc_qubits(12)
        xor_product(builder, q, s, tmp_q)
        builder.swap(q, tmp_q)
        q_mask = builder.alloc_bits(12)
        builder.hmr(tmp_q, q_mask)
        builder.free(tmp_q)
        context.outer['night_q_div_s_mask'] = q_mask
        for coefficient, value in zip(B[:-1], odd):
            xor_product(builder, coefficient, value, H)
        OuterMod._swap_halves(builder, even, odd)
        stage('odd_full_preimage')
        OuterMod._basis(builder, D + O + E, 2)
        stage('raw_boundary')
        context.gauge_carrier.clean_boundary()
        assert context.gauge_h_requeries == 1
        return OuterMod.Context(context, d, len(E), fused, X, builder, id(original_builder))

    def emit_finish_prefix_d61a(builder, D, X):
        assert len(D) == 36 and len(X) == 35
        assert len(set(flat(D + X))) == 852
        apply_inplace_linear(builder, flat(X), pre_un_rows)
        y34_flat = flat([*X[:32], X[33], X[34]])
        tmp_r = builder.alloc_qubits(12)
        xor_linear(builder, y34_flat, tmp_r, r_cols_prefix)
        xor_product(builder, D[35], tmp_r, X[32])
        xor_linear(builder, y34_flat, tmp_r, r_cols_prefix)
        builder.free(tmp_r)
        records = []
        for i in range(16):
            FinishMod.source_view(builder, D, i)
            records.append(FinishMod.Arithmetic.emit_prefix(builder, flat(D[:2]), flat(X[2 * i : 2 * i + 2])))
            FinishMod.source_view(builder, D, i, True)
        tmp24 = builder.alloc_qubits(24)
        out36 = km.array([*tmp24, *X[32]])
        accumulate_product(builder, flat([D[35], D[34], D[33]]), flat([X[34], X[33]]), out36, jet_tensor)
        builder.swap(flat([X[34], X[33]]), tmp24)
        jet_masks = (builder.alloc_bits(12), builder.alloc_bits(12))
        for i_m in range(2):
            builder.hmr(tmp24[12 * i_m : 12 * (i_m + 1)], jet_masks[i_m])
        builder.free(tmp24)
        apply_inplace_linear(builder, flat(X), spec['crt_inverse_rows'])
        return FinishMod.Record(id(builder), records, jet_masks, tuple(flat(D)), tuple(flat(X)))

    def emit_finish_closing_d61a(builder, D, X, record, *, keep_inverse=False):
        assert record.builder_id == id(builder) and not record.closed
        assert tuple(flat(D)) == record.source and tuple(flat(X)) == record.targets
        apply_inplace_linear(builder, flat(X), spec['crt_rows'])
        for i in reversed(range(16)):
            FinishMod.source_view(builder, D, i)
            FinishMod.Arithmetic.emit_closing(builder, flat(D[:2]), flat(X[2 * i : 2 * i + 2]), record.quadratic_records[i])
            FinishMod.source_view(builder, D, i, True)
        src_inf = [D[35], D[34], D[33]]
        tgt_inf = [X[34], X[33], X[32]]
        rec_inv = compact_inverse_twelve(builder, src_inf[0])
        jet_masks = record.infinity_record
        tmp12 = builder.alloc_qubits(12)
        for i_j in (0, 1):
            for j_s in range(1, i_j + 1):
                xor_product(builder, src_inf[j_s], tgt_inf[i_j - j_s], tgt_inf[i_j])
            xor_product(builder, rec_inv, tgt_inf[i_j], tmp12)
            builder.swap(tgt_inf[i_j], tmp12)
            m_j = builder.alloc_bits(12)
            builder.hmr(tmp12, m_j)
            phase_product(builder, src_inf[0], tgt_inf[i_j], m_j, kernel(12))
            builder.free(m_j)
            builder.cz(jet_masks[i_j], tgt_inf[i_j])
            builder.free(jet_masks[i_j])
        xor_product(builder, src_inf[1], tgt_inf[1], tgt_inf[2])
        xor_product(builder, src_inf[2], tgt_inf[0], tgt_inf[2])
        y34_flat_c = flat([*X[:32], X[33], X[34]])
        xor_linear(builder, y34_flat_c, tmp12, r_cols_closing)
        xor_product(builder, src_inf[0], tmp12, tgt_inf[2])
        xor_linear(builder, y34_flat_c, tmp12, r_cols_closing)
        builder.free(tmp12)
        apply_inplace_linear(builder, flat(X), pre_un_inv_rows)
        record.closed = True
        if keep_inverse:
            return rec_inv
        erase_inverse_word(builder, src_inf[0], rec_inv)
        return None

    def emit_finish_closing_keep_inverse_d61a(builder, D, X, record):
        return emit_finish_closing_d61a(builder, D, X, record, keep_inverse=True)

    def outer_closing_with_inverse_d61a(builder, locator, numerator, record, reciprocal,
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
        erase_inverse_word(builder, s, reciprocal)
        for coefficient, target in zip(B[:-1], A[:-1]):
            xor_product(builder, q, coefficient, target)
        stage('shared_seam_undo_odd_full_preimage')
        Outer.core.emit(builder, B, A[:-1], [even, odd], False, context, True)
        for coefficient, target in zip(B[:-1], A[:-1]):
            xor_product(builder, q, coefficient, target)
        for coefficient, target in zip(B[:-1], even):
            xor_product(builder, H, coefficient, target)
        Outer.paired_scale.multiply_closing(builder, [H, q], s, context.outer.pop('night_odd_leading'))
        Outer._basis(builder, D + O, 2)
        assert not context.beta and not context.flags and not context.quotients and not context.outer
        stage('shared_seam_restored_raw_inputs')

    return (
        emit_outer_prefix_d61a,
        emit_finish_prefix_d61a,
        emit_finish_closing_d61a,
        emit_finish_closing_keep_inverse_d61a,
        outer_closing_with_inverse_d61a,
    )


def emit_standalone_q877_converter_d61a(raw_b, D, X, pipeline):
    """Standalone `Q = 877` (`852` data + `25` helpers, no gauge wires) converter+finish roundtrip with `61A`."""
    from no_loan_axis_middle import NoLoanGaugeLender, NoOpGaugeCarrier
    import transpose14_core as TC
    from projective_carry import erase_inverse_word, power_rows
    from tower_inverse import apply_inplace_linear, kernel, phase_product, xor_product
    from monic_forney import scale
    import gauge_park_paired as paired_scale

    b = NoLoanGaugeLender(raw_b, D[0][0])
    for w in D + X:
        apply_inplace_linear(b, w, power_rows(2048))
    A, B = D[::2], D[1::2]
    even, odd, H = X[::2][:-1], X[1::2], X[-1]
    s_w, q_w = B[-1], A[-1]
    ctx = TC.PhaseContext(b)
    ctx.gauge_carrier = NoOpGaugeCarrier(b, D[0][0], D[0])
    ctx.gauge_h_requeries = 0
    ctx.outer['night_odd_leading'] = paired_scale.divide_prefix(b, [H, q_w], s_w)
    for coef, tgt in zip(B[:-1], even):
        xor_product(b, H, coef, tgt)
    for coef, tgt in zip(B[:-1], A[:-1]):
        xor_product(b, q_w, coef, tgt)
    TC.emit(b, B, A[:-1], [even, odd], True, ctx, False)
    for coef, tgt in zip(B[:-1], A[:-1]):
        xor_product(b, q_w, coef, tgt)
    tmp_q = b.alloc_qubits(12)
    xor_product(b, q_w, s_w, tmp_q)
    b.swap(q_w, tmp_q)
    q_mask = b.alloc_bits(12)
    b.hmr(tmp_q, q_mask)
    b.free(tmp_q)
    ctx.outer['night_q_div_s_mask'] = q_mask
    for coef, val in zip(B[:-1], odd):
        xor_product(b, coef, val, H)
    for u_w, v_w in zip(even, odd):
        b.swap(u_w, v_w)
    for w in D + X:
        apply_inplace_linear(b, w, power_rows(2))
    fin = pipeline.P.Finish.emit_prefix(raw_b, D, X)
    recip = pipeline.P.Finish.emit_closing_keep_inverse(raw_b, D, X, fin)
    for w in D + X + [recip]:
        apply_inplace_linear(b, w, power_rows(2048))
    q_mask_pop = ctx.outer.pop('night_q_div_s_mask')
    phase_product(b, q_w, recip, q_mask_pop, kernel(12))
    b.free(q_mask_pop)
    for u_w, v_w in zip(even, odd):
        b.swap(u_w, v_w)
    for coef, val in zip(B[:-1], odd):
        xor_product(b, coef, val, H)
    scale(b, [q_w], s_w, recip, True)
    erase_inverse_word(b, s_w, recip)
    for coef, tgt in zip(B[:-1], A[:-1]):
        xor_product(b, q_w, coef, tgt)
    TC.emit(b, B, A[:-1], [even, odd], False, ctx, True)
    for coef, tgt in zip(B[:-1], A[:-1]):
        xor_product(b, q_w, coef, tgt)
    for coef, tgt in zip(B[:-1], even):
        xor_product(b, H, coef, tgt)
    paired_scale.multiply_closing(b, [H, q_w], s_w, ctx.outer.pop('night_odd_leading'))
    for w in D + X:
        apply_inplace_linear(b, w, power_rows(2))


@cache
def _any_term_kernel_split(n_bits: int):
    import tower_inverse as TI
    ker = tuple(TI.kernel(n_bits))
    chosen = 0
    for idx, (fa, fb, wt) in enumerate(ker):
        if fa != 0 and fb != 0 and wt != 0 and (fa.bit_count() > 1 or fb.bit_count() > 1):
            chosen = idx
            break
    fa, fb, wt = ker[chosen]
    assert fa != 0 and fb != 0 and wt != 0
    reduced = tuple(t for j, t in enumerate(ker) if j != chosen)
    return fa, fb, wt, reduced


def _emit_parity_and(builder, left, right, fa: int, fb: int, wire, *, uncompute: bool = False):
    import field_tensor as FT
    pa = FT.parity_pivot(builder, left, fa)
    pb = FT.parity_pivot(builder, right, fb)
    if uncompute:
        builder.del_and(pa, pb, wire)
    else:
        builder.init_and(pa, pb, wire)
    FT.parity_pivot(builder, right, fb)
    FT.parity_pivot(builder, left, fa)


def _can_hold_1q(builder, peak_helpers: int) -> bool:
    if id(builder) in _DISABLED_61B_BUILDER_IDS:
        return False
    max_q = getattr(builder, 'max_qubits', getattr(builder, '_max_qubits', 890))
    if not isinstance(max_q, int) or max_q <= 0:
        max_q = 890
    return builder.num_allocated_qubits + peak_helpers + 1 <= max_q


def make_d61b_shielded_norm_retention(SeamShared, Q84G):
    """Build 61B (`-30` raw & net post-pass static T: `-15` T in `Seam.closing` + `-15` T in `phase_quotients12`)."""
    import tower_inverse as TI
    import field_tensor as FT
    from lowspace_field import inverse_three

    fa12, fb12, wt12, red12 = _any_term_kernel_split(12)
    fa6, fb6, wt6, red6 = _any_term_kernel_split(6)

    @contextmanager
    def _intercept_xor_product(left_ref, right_ref, and_wire, n_bits, wt, reduced_ker):
        orig_xp = TI.xor_product
        l_tup = tuple(left_ref)
        r_tup = tuple(right_ref)
        hits = [0]

        def _xp_hook(b_, l_, r_, tgt_):
            if len(l_) == n_bits and tuple(l_) == l_tup and tuple(r_) == r_tup:
                hits[0] += 1
                for bit in range(n_bits):
                    if (wt >> bit) & 1:
                        b_.cx(and_wire, tgt_[bit])
                FT.accumulate_product(b_, l_, r_, tgt_, reduced_ker)
                return
            orig_xp(b_, l_, r_, tgt_)

        TI.xor_product = _xp_hook
        try:
            yield hits
        finally:
            TI.xor_product = orig_xp

    orig_seam_closing = SeamShared.closing
    orig_phase_q12 = Q84G.phase_quotients12

    def seam_closing_d61b(b, N, D, Z, record, next_words=(), next_inputs=(), *, retain_child=False):
        if not _can_hold_1q(b, 24):
            return orig_seam_closing(b, N, D, Z, record, next_words, next_inputs, retain_child=retain_child)
        assert len(next_words) == len(next_inputs) <= 2
        assert not retain_child or not next_words
        mD, mZ, halvesD, halvesZ, mask = record
        Ar = SeamShared.Ar
        B = SeamShared.B
        Div = SeamShared.Div
        F_mod = SeamShared.F
        Phase12 = SeamShared.Phase12
        square12 = SeamShared.square12
        init_norm = SeamShared.init_norm
        erase_norm = SeamShared.erase_norm
        phase_product = SeamShared.phase_product
        kernel = SeamShared.kernel

        retD = Ar.emit_prefix(b, N, D)
        B.square(b, N)
        retZ = Ar.emit_prefix(b, N, Z)
        B.square(b, N, True)
        old_next = []
        for j, w in enumerate(next_words):
            if j:
                B.square(b, N)
            old_next.append(Div._adjoint_consume(b, N, w, 2048))
            if j:
                B.square(b, N, True)

        and_q = b.alloc_qubits(1)
        _emit_parity_and(b, N[:12], N[12:], fa12, fb12, and_q[0], uncompute=False)
        with _intercept_xor_product(N[:12], N[12:], and_q[0], 12, wt12, red12) as hits:
            if retain_child:
                inverse_norm = init_norm(b, N[:12], N[12:], 2048)
                norm_masks, child = B.Binding.Last.inverse_twelve_keep_child(b, inverse_norm)
                Div.A._repay_norm_source_masks(b, N, norm_masks, 2048)
            else:
                inverse_norm = Div._inverse_norm(b, N, 2048)
            halves_next = []
            for j, w in enumerate(next_words):
                if j:
                    square12(b, inverse_norm)
                halves_next.append(Div._consume_halves(b, inverse_norm, w))
                if j:
                    square12(b, inverse_norm, True)
            b.cz(mD, D)
            b.free(mD)
            b.cz(mZ, Z)
            b.free(mZ)
            b.cx(N[12:], N[:12])
            phase_product(b, N, D, km.array([*halvesD[0], *halvesD[1]]), Ar.tensor24())
            b.cx(N[12:], N[:12])
            B.square(b, N)
            b.cx(N[12:], N[:12])
            phase_product(b, N, Z, km.array([*halvesZ[0], *halvesZ[1]]), Ar.tensor24())
            b.cx(N[12:], N[:12])
            B.square(b, N, True)
            for part in (*halvesD, *halvesZ):
                b.free(part)
            b.cz(mask, inverse_norm)
            b.free(mask)
            F_mod.P.phase_pair(b, N, inverse_norm, D, Z, retD.old_target_mask, retZ.old_target_mask)
            Ar.free_product_mask(b, retD)
            Ar.free_product_mask(b, retZ)
            for j, (w, old, rec) in enumerate(zip(next_words, old_next, next_inputs)):
                if j:
                    B.square(b, N)
                phase_product(b, N, w, old, Ar.tensor24())
                b.free(old)
                if j:
                    B.square(b, N, True)
                Ar.repay_product_input(b, w, rec)
            if retain_child:
                B.Binding.Last._repay_inverse_and_child(b, N, inverse_norm, child, 2048)
            else:
                mask2 = b.alloc_bits(12)
                b.hmr(inverse_norm, mask2)
                b.free(inverse_norm)
                norm = init_norm(b, N[:12], N[12:], 2048)
                Phase12.phase_inverse_twelve_polynomial(b, norm, mask2)
                b.free(mask2)
                for j, (w, masks_w) in enumerate(zip(next_words, halves_next)):
                    if j:
                        square12(b, norm)
                    for half, m_h in zip((w[:12], w[12:]), masks_w):
                        phase_product(b, norm, half, m_h, kernel(12))
                        b.free(m_h)
                    if j:
                        square12(b, norm, True)
                erase_norm(b, N[:12], N[12:], norm, 2048)
                b.free(norm)
        assert hits[0] == 2, f'Expected 2 held 12-bit init_norm products in Seam.closing, got {hits[0]}'
        _emit_parity_and(b, N[:12], N[12:], fa12, fb12, and_q[0], uncompute=True)
        b.free(and_q)

    def phase_quotients12_d61b(builder, source, targets):
        if not _can_hold_1q(builder, 12):
            return orig_phase_q12(builder, source, targets)
        targets = tuple(targets)
        assert len(source) == 12 and targets
        assert all(len(value) == len(mask) == 12 for value, mask, _ in targets)
        masks = km.array([bit for _, mask, _ in targets for bit in mask])
        assert all(isinstance(bit, km.b) for bit in masks)
        Unguarded = Q84G.Unguarded
        Original = Q84G.Original
        Nested = Q84G.Nested
        quantum = [*source, *(wire for value, _, _ in targets for wire in value)]
        assert all(isinstance(wire, km.q) for wire in quantum)
        assert len(set(quantum)) == len(quantum)

        info = Original.quadratic_basis(12)
        Original.apply_inplace_linear(builder, source, info['to_tower'])
        left, right = source[:6], source[6:]
        and_q = builder.alloc_qubits(1)
        _emit_parity_and(builder, left, right, fa6, fb6, and_q[0], uncompute=False)

        active = builder.alloc_bits(1)
        builder.bit_store(active, False)
        builder.bit_store(active[0], True, control=masks)
        builder.push_condition(active[0])
        with _intercept_xor_product(left, right, and_q[0], 6, wt6, red6) as hits:
            inverse_norm = Original.init_norm(builder, left, right, info['delta'])
            child_masks, child = Unguarded.inverse_six_keep_child(builder, inverse_norm)
            Nested.repay_norm_entry(builder, left, right, info['delta'], child_masks)
            Unguarded.inverse_component_phases(builder, left, right, inverse_norm, targets)
            Original.record_uniform_hmr_event(
                'retained_child30_selected_target_parities', 30, 12 * len(targets),
            )
            child_info = Original.quadratic_basis(6)
            Original.apply_inplace_linear(builder, inverse_norm, child_info['to_tower'])
            inverse_mask = builder.alloc_bits(6)
            builder.hmr(inverse_norm, inverse_mask)
            builder.free(inverse_norm)
            norm = Original.init_norm(builder, left, right, info['delta'])
            Original.apply_inplace_linear(builder, norm, child_info['to_tower'])
            x, y = norm[:3], norm[3:]
            builder.cx(y, x)
            Original.phase_product(builder, x, child, inverse_mask[:3], Original.kernel(3))
            builder.cx(y, x)
            Original.phase_product(builder, y, child, inverse_mask[3:], Original.kernel(3))
            builder.free(inverse_mask)
            inverse_three(builder, child)
            Original.erase_norm(builder, x, y, child, child_info['delta'])
            builder.free(child)
            Original.apply_inplace_linear(builder, norm, child_info['from_tower'])
            Original.erase_norm(builder, left, right, norm, info['delta'])
            builder.free(norm)
        assert hits[0] == 2, f'Expected 2 held 6-bit init_norm products in phase_quotients12, got {hits[0]}'
        builder.pop_condition()
        builder.bit_store(active, False)
        builder.free(active)

        _emit_parity_and(builder, left, right, fa6, fb6, and_q[0], uncompute=True)
        builder.free(and_q)
        Original.apply_inplace_linear(builder, source, info['from_tower'])
        Original.record_uniform_hmr_event('retained_child_outer_zero_guard_extra', 52, 12 * len(targets))

    return seam_closing_d61b, phase_quotients12_d61b


def install(pipeline, key, *, include_key_d61b: bool = True) -> dict:
    """Install Design 61 (`61A` always; `61B` when `include_key_d61b=True`) onto configured V12."""
    import transpose_handoff_outer as OuterMod
    import projective_finish_infinity3 as FinishMod
    import finish_outer_seam as SeamMod

    if getattr(OuterMod.emit_prefix, '_d61_installed', False):
        return getattr(OuterMod.emit_prefix, '_d61_info')

    assert pipeline.NewOuter is OuterMod
    assert pipeline.P.Finish is FinishMod
    assert pipeline.P.Seam is SeamMod

    (
        emit_outer_p,
        emit_fin_p,
        emit_fin_c,
        emit_fin_cki,
        outer_close_inv,
    ) = make_d61a_outer_finish_seam(OuterMod, FinishMod, SeamMod)

    emit_outer_p._d61_installed = True
    OuterMod.emit_prefix = emit_outer_p
    FinishMod.emit_prefix = emit_fin_p
    FinishMod.emit_closing = emit_fin_c
    FinishMod.emit_closing_keep_inverse = emit_fin_cki
    SeamMod.outer_closing_with_inverse = outer_close_inv

    replaced = [
        'transpose_handoff_outer.emit_prefix',
        'projective_finish_infinity3.emit_prefix',
        'projective_finish_infinity3.emit_closing',
        'projective_finish_infinity3.emit_closing_keep_inverse',
        'finish_outer_seam.outer_closing_with_inverse',
    ]

    if include_key_d61b:
        import reopen_repeated_seam_shared as SeamShared
        import quotient_phase84_mask_guard as Q84G
        assert key.P.Seam is SeamShared and key.Controller.Seam is SeamShared
        seam_c_61b, pq12_61b = make_d61b_shielded_norm_retention(SeamShared, Q84G)
        SeamShared.closing = seam_c_61b
        Q84G.phase_quotients12 = pq12_61b
        replaced.extend([
            'reopen_repeated_seam_shared.closing',
            'quotient_phase84_mask_guard.phase_quotients12',
        ])

    static_saved = 149 + (30 if include_key_d61b else 0)
    info = dict(
        design='Design 61 (61A + 61B)' if include_key_d61b else 'Design 61 (61A Converter/Finish/Seam Only)',
        include_key_d61b=include_key_d61b,
        sub_upgrades=dict(
            d61a_unscaled_H_handoff_and_deferred_q_mask_T_saved=149,
            d61b_seam_closing_shielded_norm_hold_T_saved=15 if include_key_d61b else 0,
            d61b_phase_quotients12_shielded_norm_hold_T_saved=15 if include_key_d61b else 0,
        ),
        raw_static_T_saved_over_d60=static_saved,
        net_postpass_static_T_saved_over_d60=static_saved,
        peak_Q_v12=890,
        standalone_converter_Q=877,
        domain_relaxations=0,
        replaced_v12_functions=replaced,
    )
    emit_outer_p._d61_info = info
    return info
