#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Design 62 Whole-Decoder V12 Upgrade (`62A + 62B + 62C` on top of Cumulative `D61`, `--pivots 3` ONLY):
2-Bit GF(4)-Trace Norm Puncture in `phase_quotients12`, Merged 2-CSWAP Endpoint-Fold Permutation &
Retained 3-Bit Zero-Witness AND Wire in Late-Padding Closing
(`Q = 890`, **`-106` raw static Toffolis AND `-106` net `finish_v12.py` post-pass static Toffolis** over `D61`,
 `-102.5` mean Toffolis over `D61`; cumulative **`-285` raw AND `-285` net post-pass static Toffolis** over `D60`,
 `365,664 -> 365,379` raw static T, `365,496 -> 365,211` post-pass static T, `0` `retain_pass.py` cannibalization,
 `0` `Z_POW`, `0` domain relaxations).

Exact Mathematical & Engineering Summary:
  1. `62A` — 2-Bit GF(4)-Trace Norm Puncture in `quotient_phase84_mask_guard.phase_quotients12`
     (`-75` raw & net post-pass static & mean T over `D61`, `-90` T over `D60`, `15` calls in `Key_closing`):
     - At all `15` calls (`7` early in `reopen_full_repeated_key.extraction_closing` + `8` late in
       `reopen_late_pair_controller_batched.closing`), `entry_live_Q == 877` (`13` helper qubits available up to `Q = 890`).
     - Keeping 6-bit `norm` (`6`q) + 3-bit `child` (`3`q) + 6-bit `inv_norm` (`6`q) = `15`q overflows `890` by only `2` qubits.
     - Over `GF(64) = GF(2)[z]/(z^6 + z + 1)` (`modulus = 0x43`), the relative trace pairing `<u, v> = Tr_{GF(64)/GF(4)}(2 * u * v)`
       has an exact `GF(4)`-orthonormal basis `B = (1, 3, 39)` (`Tr_{GF(64)/GF(4)}(2 * e_i * e_j) = delta_{ij}`) whose 2-bit
       projection restricted to `x = to_tower(norm)[:3]` has full binary rank `2` (`rows_x = (1, 4, 2)` = single swap `x[1] <-> x[2]`).
     - Schedule (`13` peak helpers -> `Q_peak = 890` exact, `0` domain relaxations, exact for all `4,096` inputs including `0`):
       (a) `norm = init_norm(left, right, delta12)` (`15` T, `6`q -> `883`q), convert to `GF(8)^2` tower `(x, y)`.
       (b) `child = init_norm(x, y, delta6)` (`6` T, `3`q -> `886`q), `inverse_three(child)` (`3` T, `887`q).
       (c) Allocate `u0` (`3`q -> `889`q), compute `u0 = (x ^ y) * child` (`6` T).
       (d) Transform `x` in-place (`leaving y untouched`) so `x[:2]` holds `Tr_{GF(64)/GF(4)}(2 * norm_poly)`,
           `hmr(x[:2], m_tr2); free(x[:2])` (`0` T, drops `889 -> 887`q), and repay `m_tr2` immediately on `(left, right)`
           via the 9-term `GF(4)`-trace bilinear kernel + linear square columns (`0` T).
       (e) Allocate `u1` (`3`q -> `890`q exact), compute `u1 = y * child` (`6` T), convert `(u0, u1)` from tower, and run
           `inverse_component_phases(left, right, inv_norm, targets)` (`30` T, `890`q).
       (f) Convert `inv_norm` back to tower `(u0, u1)`; `hmr(u1, m_u1); free(u1)` (`887`q) and repay `m_u1` on `(y, child)` (`0` T).
       (g) Reallocate `x[:2]` (`2`q -> `889`q), restore `Tr_{GF(64)/GF(4)}(2 * norm_poly)` via `3 x 3 = 9` Toffolis
           (proved globally minimal over `GF(2)` since all `63` non-zero slices of `to_tower(a * b)` have rank `6`,
           giving `2r >= 6 + 6 + 6 => r >= 9`), and undo the `(x, y)` basis transform to restore full 6-bit `norm`.
       (h) `hmr(u0, m_u0); free(u0)` (`886`q), repay `m_u0` on `(x ^ y, child)` (`0` T), `inverse_three(child)` (`3` T),
           `erase_norm(x, y, child)` (`0` T), `erase_norm(left, right, norm)` (`0` T).
     - Total per call = `15 + 6 + 3 + 6 + 6 + 30 + 9 + 3 = 78` static T (vs `83` T in `61B-2` = **`-5` T/call x `15` = `-75` T**).

  2. `62B` — Merged 2-CSWAP `(rank1, order)` Permutation in `two_endpoint_fold_lowspace` & `closing_d56c`
     (`-24` raw & net post-pass static & mean T, `1` paired call in `Key`):
     - Replaces the 3-`cswap` permutation `rotate(P, N, rank1)` (`24` T) + `cswap(order, P[0], N)` (`12` T) = `36` T per direction
       with the exact 2-`cswap` identity `cswap(rank1, P[0], P[1]); cswap(rank1 ^ order, P[0], N)` (`24` T per direction),
       fusing the `cx(order, rank1)` conjugation directly with `combined_D_swap` in both `forward` and `closing`.

  3. `62C` — Retained 3-Bit Zero-Witness AND Wire in `design56.closing_56a` (`7` `rank2` Late-Padding Slots `18..30`)
     (`-7` raw & net post-pass static T, `-3.5` mean T):
     - Holds the `1`-qubit `(~n3[0]) & (~n3[1])` AND wire (`live_Q <= 888`, leaving `q889` untouched so all `168`
       `retain_pass.py` holds remain `100%` intact) across the 12-line rank-2 carry shear on `N`, repaying `m_flag[0]`
       in `0` Toffolis via `ccz(m_flag[0], and01[0], n3[2])` and eliminating `phase_zero_three` completely.

Exact V12 / Upgrade Functions Replaced:
  1. `quotient_phase84_mask_guard.phase_quotients12` (`62A`, supersedes `61B-2`)
  2. `two_endpoint_fold_lowspace.{forward, closing}` and `two_endpoint_fold_aligned_pad.closing` (`62B`, preserves `53F + 56C`)
  3. `key.Padding.closing` (`62C`, preserves `D42 + 56A`)
"""
from __future__ import annotations
from contextlib import contextmanager
from functools import cache
import functools
import kickmix as km

_DISABLED_D62_BUILDER_IDS: set[int] = set()


@contextmanager
def without_d62(builder):
    bid = id(builder)
    _DISABLED_D62_BUILDER_IDS.add(bid)
    try:
        yield
    finally:
        _DISABLED_D62_BUILDER_IDS.discard(bid)


def _can_hold_nq(builder, peak_helpers_needed: int) -> bool:
    if id(builder) in _DISABLED_D62_BUILDER_IDS:
        return False
    real_b = builder
    while hasattr(real_b, 'builder'):
        real_b = real_b.builder
    max_q = getattr(real_b, 'max_qubits', getattr(real_b, '_max_qubits', 890))
    if callable(max_q):
        max_q = max_q()
    if not isinstance(max_q, int) or max_q <= 0 or max_q > 1024:
        max_q = 890
    return real_b.num_allocated_qubits + peak_helpers_needed <= max_q


@cache
def _d62a_trace_puncture_tables():
    import tower_inverse as TI
    from field_tensor import apply_linear, invert_binary_columns, symmetric_tensor

    F6 = km.GF2Field(6)
    F2 = km.GF2Field(2)
    assert F6.modulus == 0x43
    info12 = TI.quadratic_basis(12)
    info6 = TI.quadratic_basis(6)

    def tr64_to_4(z: int) -> int:
        return z ^ F6.pow(z, 4) ^ F6.pow(z, 16)

    b_gf4 = next(z for z in range(2, 64) if F6.pow(z, 4) == z)
    gf4_to_2 = {0: 0, 1: 1, b_gf4: 2, 1 ^ b_gf4: 3}
    c_tr = 2
    basis_on = (1, 3, 39)
    for i in range(3):
        for j in range(3):
            assert tr64_to_4(F6.mul(c_tr, F6.mul(basis_on[i], basis_on[j]))) == int(i == j)

    cols6 = []
    for e in basis_on:
        cols6.append(e)
        cols6.append(F6.mul(b_gf4, e))
    to_on = invert_binary_columns(cols6)

    gf4_terms = symmetric_tensor(2, F2)
    assert len(gf4_terms) == 3
    tr2_terms_9 = []
    for comp in range(3):
        r0, r1 = to_on[2 * comp], to_on[2 * comp + 1]

        def _comb(m2: int, r0_=r0, r1_=r1) -> int:
            return (r0_ if (m2 & 1) else 0) ^ (r1_ if (m2 & 2) else 0)

        for fa2, fb2, out2 in gf4_terms:
            tr2_terms_9.append((_comb(fa2), _comb(fb2), out2))
    assert len(tr2_terms_9) == 9

    def proj2(z_poly: int) -> int:
        return gf4_to_2[tr64_to_4(F6.mul(c_tr, z_poly))]

    sq_a_cols, sq_b_cols = TI.norm_columns(6, info12['delta'])
    cols_a2 = tuple(proj2(col) for col in sq_a_cols)
    cols_b2 = tuple(proj2(col) for col in sq_b_cols)

    x_cols2 = tuple(proj2(apply_linear(info6['from_tower'], 1 << i)) for i in range(3))
    y_cols2 = tuple(proj2(apply_linear(info6['from_tower'], 1 << (3 + i))) for i in range(3))

    rx0 = sum(((x_cols2[i] >> 0) & 1) << i for i in range(3))
    rx1 = sum(((x_cols2[i] >> 1) & 1) << i for i in range(3))
    rx2 = next(1 << i for i in range(3) if (1 << i) not in (0, rx0, rx1, rx0 ^ rx1))
    rows_x = (rx0, rx1, rx2)
    cols_of_rows_x = [apply_linear(rows_x, 1 << j) for j in range(3)]
    undo_rows_x = tuple(invert_binary_columns(cols_of_rows_x))
    for v in range(8):
        assert apply_linear(undo_rows_x, apply_linear(rows_x, v)) == v

    return dict(
        info12=info12,
        info6=info6,
        tr2_terms_9=tuple(tr2_terms_9),
        cols_a2=cols_a2,
        cols_b2=cols_b2,
        y_cols2=y_cols2,
        rows_x=rows_x,
        undo_rows_x=undo_rows_x,
    )


def make_d62a_phase_quotients12(Q84G, fallback_pq12):
    """Build 62A (`78` static T, `13` helpers -> `-75` T over `D61`, `-90` T over `D60`) for `phase_quotients12`."""
    from field_tensor import accumulate_product
    from quantum_reciprocal import xor_linear
    from lowspace_field import inverse_three
    from tower_inverse import phase_linear

    tabs = _d62a_trace_puncture_tables()
    info12 = tabs['info12']
    info6 = tabs['info6']
    tr2_terms_9 = tabs['tr2_terms_9']
    cols_a2 = tabs['cols_a2']
    cols_b2 = tabs['cols_b2']
    y_cols2 = tabs['y_cols2']
    rows_x = tabs['rows_x']
    undo_rows_x = tabs['undo_rows_x']

    def phase_quotients12_d62a(builder, source, targets):
        if not _can_hold_nq(builder, 13):
            return fallback_pq12(builder, source, targets)
        targets = tuple(targets)
        assert len(source) == 12 and targets
        assert all(len(value) == len(mask) == 12 for value, mask, _ in targets)
        masks = km.array([bit for _, mask, _ in targets for bit in mask])
        assert all(isinstance(bit, km.b) for bit in masks)
        Unguarded = Q84G.Unguarded
        Original = Q84G.Original
        quantum = [*source, *(wire for value, _, _ in targets for wire in value)]
        assert all(isinstance(wire, km.q) for wire in quantum)
        assert len(set(quantum)) == len(quantum)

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

        Original.apply_inplace_linear(builder, x, rows_x)
        xor_linear(builder, y, x[:2], y_cols2)
        x_rem = km.array([x[2]])
        m_tr2 = builder.alloc_bits(2)
        builder.hmr(x[:2], m_tr2)
        builder.free(x[:2])
        Original.phase_product(builder, left, right, m_tr2, tr2_terms_9)
        phase_linear(builder, left, m_tr2, cols_a2)
        phase_linear(builder, right, m_tr2, cols_b2)
        builder.free(m_tr2)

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

        x2 = builder.alloc_qubits(2)
        accumulate_product(builder, left, right, x2, tr2_terms_9)
        xor_linear(builder, left, x2, cols_a2)
        xor_linear(builder, right, x2, cols_b2)
        xor_linear(builder, y, x2, y_cols2)
        x_full = km.array([x2[0], x2[1], x_rem[0]])
        Original.apply_inplace_linear(builder, x_full, undo_rows_x)

        m_u0 = builder.alloc_bits(3)
        builder.hmr(u0, m_u0)
        builder.free(u0)
        builder.cx(y, x_full)
        Original.phase_product(builder, x_full, child, m_u0, Original.kernel(3))
        builder.cx(y, x_full)
        builder.free(m_u0)

        inverse_three(builder, child)
        Original.erase_norm(builder, x_full, y, child, info6['delta'])
        builder.free(child)
        norm_full = km.array([*x_full, *y])
        Original.apply_inplace_linear(builder, norm_full, info6['from_tower'])
        Original.erase_norm(builder, left, right, norm_full, info12['delta'])
        builder.free(norm_full)

        builder.pop_condition()
        builder.bit_store(active, False)
        builder.free(active)

        Original.apply_inplace_linear(builder, source, info12['from_tower'])
        Original.record_uniform_hmr_event('retained_child_outer_zero_guard_extra', 48, 12 * len(targets))

    return phase_quotients12_d62a


def make_d62b_merged_fold_pair(LMod, PadMod):
    """Build 62B (`-24` static & mean T) + 56C + 53F on `two_endpoint_fold_lowspace` and `two_endpoint_fold_aligned_pad`."""
    import cubic_inverse130 as Cubic
    C = PadMod.C
    pending_fwd_zmasks: dict[int, list] = {}
    orig_l_fwd = LMod.forward
    orig_l_close = LMod.closing

    def _merged_perm_forward(builder, P, N, D, rank1_wire, orderflag):
        if orderflag is None or id(builder) in _DISABLED_D62_BUILDER_IDS:
            LMod.combined_D_swap(builder, D, rank1_wire, orderflag)
            LMod.F.rotate(builder, P, N, rank1_wire)
            if orderflag is not None:
                builder.cswap(orderflag, P[0], N)
            return
        builder.cswap(rank1_wire, P[0], P[1])
        builder.cx(orderflag, rank1_wire)
        builder.cswap(rank1_wire, D[0], D[1])
        builder.cswap(rank1_wire, P[0], N)
        builder.cx(orderflag, rank1_wire)

    def _merged_perm_closing(builder, P, N, D, rank1_wire, orderflag):
        if orderflag is None or id(builder) in _DISABLED_D62_BUILDER_IDS:
            if orderflag is not None:
                builder.cswap(orderflag, P[0], N)
            LMod.F.rotate(builder, P, N, rank1_wire, True)
            LMod.combined_D_swap(builder, D, rank1_wire, orderflag)
            return
        builder.cx(orderflag, rank1_wire)
        builder.cswap(rank1_wire, P[0], N)
        builder.cswap(rank1_wire, D[0], D[1])
        builder.cx(orderflag, rank1_wire)
        builder.cswap(rank1_wire, P[0], P[1])

    def lowspace_forward_d62b(builder, P, N, D, *, rank1_flag=None, orderflag=None):
        if id(builder) in _DISABLED_D62_BUILDER_IDS:
            return orig_l_fwd(builder, P, N, D, rank1_flag=rank1_flag, orderflag=orderflag)
        owned = rank1_flag is None
        rank1 = builder.alloc_qubits(1) if owned else C.km.array([rank1_flag])
        if owned:
            LMod.F.toggle_zero(builder, N, rank1[0])
        builder.cswap(rank1[0], D[0], D[1])
        masks = LMod.core_forward(builder, P, N, D)
        LMod.padding(builder, P, N, D)
        _merged_perm_forward(builder, P, N, D, rank1[0], orderflag)
        return rank1, masks, owned

    def lowspace_closing_d62b(builder, P, N, D, record, *, orderflag=None):
        if id(builder) in _DISABLED_D62_BUILDER_IDS:
            return orig_l_close(builder, P, N, D, record, orderflag=orderflag)
        rank1, masks, owned = record
        _merged_perm_closing(builder, P, N, D, rank1[0], orderflag)
        LMod.padding(builder, P, N, D)
        LMod.core_closing(builder, P, N, D, masks)
        builder.cswap(rank1[0], D[0], D[1])
        if owned:
            LMod.F.erase_zero(builder, N, rank1)
            builder.free(rank1)

    def _apply_pad_shear(builder, P, N, zero_wire):
        helper = builder.alloc_qubits(1)
        for i in range(12):
            builder.init_and(zero_wire, N[i], helper[0])
            for word, coefficient in zip(P, (PadMod.PAD_CONSTANT, PadMod.PAD_LINEAR)):
                column = C.B.FIELD.mul(coefficient, 1 << i)
                for j in range(12):
                    if column >> j & 1:
                        builder.cx(helper[0], word[j])
            builder.del_and(zero_wire, N[i], helper[0])
        builder.free(helper)

    def padfold_forward_d62b(builder, P, N, D, *, rank1_flag=None, orderflag=None):
        def _deferred_padding(b_, P_, N_, D_):
            zero = b_.alloc_qubits(1)
            LMod.F.toggle_zero(b_, D_[0], zero[0])
            _apply_pad_shear(b_, P_, N_, zero[0])
            fmask = b_.alloc_bits(1)
            b_.hmr(zero, fmask)
            b_.free(zero)
            pending_fwd_zmasks.setdefault(id(b_), []).append((tuple(D_[0]), fmask))

        old_pad = LMod.padding
        LMod.padding = _deferred_padding
        try:
            return LMod.forward(builder, P, N, D, rank1_flag=rank1_flag, orderflag=orderflag)
        finally:
            LMod.padding = old_pad

    def padfold_closing_d62b(builder, P, N, D, record, *, orderflag=None):
        rank1, masks, owned = record
        _merged_perm_closing(builder, P, N, D, rank1[0], orderflag)
        zero = builder.alloc_qubits(1)
        LMod.F.toggle_zero(builder, D[0], zero[0])
        _apply_pad_shear(builder, P, N, zero[0])
        zmask = builder.alloc_bits(1)
        builder.hmr(zero, zmask)
        builder.free(zero)

        stack = pending_fwd_zmasks.get(id(builder))
        if stack:
            d0_wires, fmask = stack.pop()
            assert d0_wires == tuple(D[0])
            if not stack:
                pending_fwd_zmasks.pop(id(builder), None)
            builder.cx(fmask, zmask)
            builder.free(fmask)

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

    return lowspace_forward_d62b, lowspace_closing_d62b, padfold_forward_d62b, padfold_closing_d62b


def make_d62c_padded_closing(Pad, PadPhase, ArMod, orig_closing_56a):
    """Build 62C (`-7` static T / `-3.5` mean T over `56A`) retaining `(~n3[0]) & (~n3[1])` across `rank2` late-padding slots."""
    import nested_norm_inverse as Nested
    from compact_inverse import toggle_zero_three
    from subfield64_norm_upgrade import _conj12_rows
    from tower_inverse import (
        quadratic_basis, apply_inplace_linear, init_norm, erase_norm,
        xor_product, phase_product, kernel,
    )
    from field_tensor import invert_field_matrix
    from quantum_reciprocal import xor_linear
    from scalar_inverse_phase import phase_inverse_six
    from zero_erasure import phase_zero

    F = Pad.R.F
    conj_rows = _conj12_rows()

    def _eval_poly(poly, x):
        return functools.reduce(lambda acc, c: F.mul(acc, x) ^ c, reversed(poly), 0)

    def _slot_crt_fanout_data(r, slot, spec):
        place = spec['slots'][slot]
        pad_place = Pad.R.padding_place(spec, slot)
        shape = Pad.R.shape(spec, slot)
        assert len(shape) == r and r >= 2
        kp = Pad.R.K.q_constant(place)
        kpad = Pad.R.K.q_constant(pad_place)
        delta = kpad ^ kp
        assert delta != 0

        v_raw, v_adj = [], []
        for beta in range(r):
            sb = _eval_poly(shape, beta)
            q_pad_b = F.mul(beta, beta) ^ beta ^ kpad
            q_plc_b = F.mul(beta, beta) ^ beta ^ kp
            v_raw.append(F.mul(q_pad_b, sb))
            v_adj.append(F.mul(q_plc_b, sb))

        S = Pad.S
        pows = S.residue_powers(place, r)
        sa0, sa1 = 0, 0
        for k_idx, sk in enumerate(shape):
            sa0 ^= F.mul(sk, pows[k_idx][0])
            sa1 ^= F.mul(sk, pows[k_idx][1])
        c0, c1 = F.mul(delta, sa0), F.mul(delta, sa1)

        if r == 2:
            assert v_raw[0] == 0 and v_adj[0] == 0 and v_raw[1] != 0 and v_adj[1] != 0
            inv_craw = F.invert(v_raw[1])
            ratio = F.mul(v_adj[1], inv_craw)
            inv_ratio = F.invert(ratio)
            scale_xor1_cols = tuple(F.mul(ratio ^ 1, 1 << b_bit) for b_bit in range(12))
            mt_to_n1new_cols = []
            for m_bit in range(12):
                col12 = 0
                for b_bit in range(12):
                    if (F.mul(inv_ratio, 1 << b_bit) >> m_bit) & 1:
                        col12 |= 1 << b_bit
                mt_to_n1new_cols.append(col12)
            inv_cadj = F.invert(v_adj[1])
            opm_to_n1new_cols = []
            for m_bit in range(24):
                col12 = 0
                for b_bit in range(12):
                    lam_v = F.mul(inv_cadj, 1 << b_bit)
                    y_val = F.mul(c0, lam_v) | (F.mul(c1, lam_v) << 12)
                    if (y_val >> m_bit) & 1:
                        col12 |= 1 << b_bit
                opm_to_n1new_cols.append(col12)
            return ('r2_hmr', scale_xor1_cols, tuple(mt_to_n1new_cols), tuple(opm_to_n1new_cols))

        v_diff = [a ^ b_ for a, b_ in zip(v_raw, v_adj)]
        cols = [v_raw, v_diff]
        for e_idx in range(r):
            cand = [int(j == e_idx) for j in range(r)]
            aug = [c_vec[:] for c_vec in (cols + [cand])]
            pivs = {}
            ok = True
            for vec in aug:
                cur = vec[:]
                for p_col, p_vec in pivs.items():
                    if cur[p_col]:
                        fac = cur[p_col]
                        cur = [x ^ F.mul(fac, y) for x, y in zip(cur, p_vec)]
                nz = next((idx for idx, val in enumerate(cur) if val != 0), None)
                if nz is None:
                    ok = False
                    break
                inv_v = F.invert(cur[nz])
                pivs[nz] = [F.mul(x, inv_v) for x in cur]
            if ok:
                cols.append(cand)
                if len(cols) == r:
                    break
        assert len(cols) == r
        M_mat = [[cols[col][row] for col in range(r)] for row in range(r)]
        M_inv = invert_field_matrix(M_mat, F)
        to_basis = S.field_rows(M_inv)
        from_basis = S.field_rows(M_mat)

        mask_to_lambda_cols = []
        for m_bit in range(24):
            col12 = 0
            for b_bit in range(12):
                y_val = F.mul(c0, 1 << b_bit) | (F.mul(c1, 1 << b_bit) << 12)
                if (y_val >> m_bit) & 1:
                    col12 |= 1 << b_bit
            mask_to_lambda_cols.append(col12)
        return ('rank2', to_basis, from_basis, tuple(mask_to_lambda_cols))

    cache_data = {}

    def closing_d62c(b, N, D, P, slot, spec, record):
        if id(b) in _DISABLED_D62_BUILDER_IDS:
            return orig_closing_56a(b, N, D, P, slot, spec, record)
        prefix_mask = getattr(record, PadPhase.DEBT)
        assert prefix_mask is not None
        S = Pad.S
        r, i = record.r, record.node_index
        key_c = (r, slot)
        if key_c not in cache_data:
            cache_data[key_c] = _slot_crt_fanout_data(r, slot, spec)
        fdata = cache_data[key_c]

        apply_inplace_linear(b, S.flat(N + P), S.crt_rows(r, i))
        apply_inplace_linear(b, S.flat(D), S.residue_view_rows(r, i))

        source = S.flat(D[:2])
        value = S.flat(P)
        pair_rec = record.pair_record
        assert id(b) == pair_rec.builder_id and not pair_rec.closed
        delta24 = pair_rec.delta

        temporary = b.alloc_qubits(24)
        b.cx(source[12:], source[:12])
        ArMod.product(b, source, value, temporary, delta24, pair_rec.tensor)
        b.cx(source[12:], source[:12])
        b.swap(value, temporary)
        old_product_mask = b.alloc_bits(24)
        b.hmr(temporary, old_product_mask)
        b.free(temporary)

        norm = ArMod.init_norm(b, source[:12], source[12:], delta24)
        apply_inplace_linear(b, norm, conj_rows)
        tmp12 = b.alloc_qubits(12)
        masks_A = []
        for half in (value[:12], value[12:]):
            xor_product(b, half, norm, tmp12)
            b.swap(half, tmp12)
            mA = b.alloc_bits(12)
            b.hmr(tmp12, mA)
            masks_A.append(mA)
        b.free(tmp12)
        apply_inplace_linear(b, norm, conj_rows)

        info12 = quadratic_basis(12)
        apply_inplace_linear(b, norm, info12['to_tower'])
        apply_inplace_linear(b, value[:12], info12['to_tower'])
        apply_inplace_linear(b, value[12:], info12['to_tower'])

        nu = init_norm(b, norm[:6], norm[6:], info12['delta'])
        orig_n_init = Nested.init_norm
        handled_3 = 0
        held_r2_flag = []

        def _obs3(b_, l3, r3, d3):
            nonlocal handled_3
            n3 = orig_n_init(b_, l3, r3, d3)
            if len(l3) == 3 and not handled_3:
                handled_3 += 1
                flag = b_.alloc_qubits(1)
                if fdata[0] == 'rank2':
                    # 62C: Hold (~n3[0]) & (~n3[1]) across the 12-line rank-2 shear (peak Q = 888 <= 890),
                    # repaying m_flag[0] via 0-T classically controlled CZ and eliminating phase_zero_three (-1 T/slot x 7 = -7 T)!
                    b_.x(n3)
                    and01 = b_.alloc_qubits(1)
                    b_.init_and(n3[0], n3[1], and01[0])
                    b_.ccx(and01[0], n3[2], flag[0])
                    _, to_basis, from_basis, mask_to_lambda_cols = fdata
                    apply_inplace_linear(b_, S.flat(N), to_basis)
                    coeff12 = b_.alloc_bits(12)
                    b_.bit_store(coeff12, False)
                    xor_linear(b_, old_product_mask, coeff12, mask_to_lambda_cols)
                    for bit_k in range(12):
                        b_.ccz(coeff12[bit_k], flag[0], N[0][bit_k])
                    b_.free(coeff12)
                    b_.ccx(flag[0], N[0], N[1])
                    apply_inplace_linear(b_, S.flat(N), from_basis)
                    m_flag = b_.alloc_bits(1)
                    b_.hmr(flag, m_flag)
                    b_.free(flag)
                    b_.cx(prefix_mask, m_flag)
                    b_.free(prefix_mask)
                    b_.ccz(m_flag[0], and01[0], n3[2])
                    b_.free(m_flag)
                    b_.del_and(n3[0], n3[1], and01[0])
                    b_.free(and01)
                    b_.x(n3)
                else:
                    toggle_zero_three(b_, n3, flag[0])
                    held_r2_flag.append(flag)
            return n3

        Nested.init_norm = _obs3
        try:
            child_masks = Nested.inverse_six_deferred(b, nu)
        finally:
            Nested.init_norm = orig_n_init
        assert handled_3 == 1
        Nested.repay_norm_entry(b, norm[:6], norm[6:], info12['delta'], child_masks)

        tmp6 = b.alloc_qubits(6)
        quarters = (value[:6], value[6:12], value[12:18], value[18:24])
        masks_B = []
        for q in quarters:
            xor_product(b, q, nu, tmp6)
            b.swap(q, tmp6)
            mB = b.alloc_bits(6)
            b.hmr(tmp6, mB)
            masks_B.append(mB)
        b.free(tmp6)

        info6 = quadratic_basis(6)
        apply_inplace_linear(b, nu, info6['to_tower'])
        mask_mu = b.alloc_bits(6)
        b.hmr(nu, mask_mu)
        b.free(nu)

        if held_r2_flag:
            flag = held_r2_flag.pop()
            _, scale_xor1_cols, mt_to_n1new_cols, opm_to_n1new_cols = fdata
            t12 = b.alloc_qubits(12)
            b.init_and(flag[0], N[1], t12)
            xor_linear(b, t12, N[1], scale_xor1_cols)
            mt = b.alloc_bits(12)
            b.hmr(t12, mt)
            b.free(t12)
            c_n1 = b.alloc_bits(12)
            b.bit_store(c_n1, False)
            xor_linear(b, mt, c_n1, mt_to_n1new_cols)
            xor_linear(b, old_product_mask, c_n1, opm_to_n1new_cols)
            for bit_k in range(12):
                b.ccz(c_n1[bit_k], flag[0], N[1][bit_k])
            b.free(c_n1)
            b.free(mt)
            m_flag = b.alloc_bits(1)
            b.hmr(flag, m_flag)
            b.free(flag)
            b.cx(prefix_mask, m_flag)
            b.free(prefix_mask)
        else:
            m_flag = None

        nu = init_norm(b, norm[:6], norm[6:], info12['delta'])
        if m_flag is not None:
            phase_zero(b, nu, m_flag[0])
            b.free(m_flag)
        phase_inverse_six(b, nu, mask_mu)
        b.free(mask_mu)
        for q, mB in zip(quarters, masks_B):
            phase_product(b, q, nu, mB, kernel(6))
            b.free(mB)
        erase_norm(b, norm[:6], norm[6:], nu, info12['delta'])
        b.free(nu)

        apply_inplace_linear(b, value[12:], info12['from_tower'])
        apply_inplace_linear(b, value[:12], info12['from_tower'])
        apply_inplace_linear(b, norm, info12['from_tower'])
        for half, mA in zip((value[:12], value[12:]), masks_A):
            phase_product(b, half, norm, mA, kernel(12))
            b.free(mA)
        erase_norm(b, source[:12], source[12:], norm, delta24)
        b.free(norm)

        b.cz(pair_rec.old_target_mask, value)
        b.free(pair_rec.old_target_mask)
        phase_product(b, source, value, old_product_mask, pair_rec.tensor)
        b.free(old_product_mask)
        pair_rec.closed = True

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

    return closing_d62c


def install(pipeline, key, *, include_key_d62: bool = True) -> dict:
    """Install Design 62 (`62A + 62B + 62C`) onto a configured `V12 + D42 + D50 + D53 + D56 + D60 + D61` pipeline."""
    import quotient_phase84_mask_guard as Q84G
    import two_endpoint_fold_lowspace as FoldLow
    import two_endpoint_fold_aligned_pad as FoldPad
    import reopen_late_pair_padding as Pad
    import reopen_padding_norm_phase as PadPhase

    if getattr(Q84G.phase_quotients12, '_d62_installed', False):
        return getattr(Q84G.phase_quotients12, '_d62_info')

    replaced = []
    if include_key_d62:
        prev_pq12 = Q84G.phase_quotients12
        pq12_62a = make_d62a_phase_quotients12(Q84G, prev_pq12)
        pq12_62a._d62_installed = True
        Q84G.phase_quotients12 = pq12_62a

        lf_62b, lc_62b, pf_62b, pc_62b = make_d62b_merged_fold_pair(FoldLow, FoldPad)
        FoldLow.forward = lf_62b
        FoldLow.closing = lc_62b
        FoldPad.forward = pf_62b
        FoldPad.closing = pc_62b

        ArMod = key.P.Base.Synthesis.Arithmetic
        orig_pad_closing = key.Padding.closing
        key.Padding.closing = make_d62c_padded_closing(Pad, PadPhase, ArMod, orig_pad_closing)
        replaced.extend([
            'quotient_phase84_mask_guard.phase_quotients12',
            'two_endpoint_fold_lowspace.forward',
            'two_endpoint_fold_lowspace.closing',
            'two_endpoint_fold_aligned_pad.forward',
            'two_endpoint_fold_aligned_pad.closing',
            'key.Padding.closing',
        ])

    saved_static = 106 if include_key_d62 else 0
    saved_mean = 102.5 if include_key_d62 else 0.0
    info = dict(
        design='Design 62 (62A + 62B + 62C)' if include_key_d62 else 'Design 62 (Key Hooks Disabled)',
        include_key_d62=include_key_d62,
        sub_upgrades=dict(
            d62a_gf4_trace_norm_puncture_phase_quotients12_static_T_saved=75 if include_key_d62 else 0,
            d62a_gf4_trace_norm_puncture_phase_quotients12_mean_T_saved=75.0 if include_key_d62 else 0.0,
            d62b_merged_2cswap_endpoint_fold_permutation_static_T_saved=24 if include_key_d62 else 0,
            d62b_merged_2cswap_endpoint_fold_permutation_mean_T_saved=24.0 if include_key_d62 else 0.0,
            d62c_rank2_padding_retained_n3_zero_and_static_T_saved=7 if include_key_d62 else 0,
            d62c_rank2_padding_retained_n3_zero_and_mean_T_saved=3.5 if include_key_d62 else 0.0,
        ),
        raw_static_T_saved_over_d61=saved_static,
        net_postpass_static_T_saved_over_d61=saved_static,
        mean_T_saved_over_d61=saved_mean,
        cumulative_raw_static_T_saved_over_d60=179 + saved_static if include_key_d62 else 149,
        cumulative_net_postpass_static_T_saved_over_d60=179 + saved_static if include_key_d62 else 149,
        peak_Q_v12=890,
        retain_pass_cannibalization_T=0,
        domain_relaxations=0,
        replaced_v12_functions=replaced,
    )
    if include_key_d62:
        Q84G.phase_quotients12._d62_info = info
    return info
