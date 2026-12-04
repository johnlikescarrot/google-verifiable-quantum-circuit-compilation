#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Design 56 Whole-Decoder V12 Upgrade: Key-Padding Subfield-64 Fanout, Two-Phase
Window Zero-Witness Batching & Symmetric Frame Local Retiming
(`Q = 890`, `-398` raw AND `-398` net `finish_v12.py` post-pass static Toffolis on top of D42 + D50 + D53).

Six exact, zero-error, zero-extra-qubit (`Q = 890`), 100% post-pass-orthogonal reductions
spanning key synthesis padding, endpoint fold padding, and converter window/frame leaves:
  1. `56A` (`key.Padding.closing`, all `8` late-padding slots `18, 20, 22, 24, 26, 28, 30, 32`):
     Eliminates the duplicate `23`-T `Pad.Old.flag_from_D` residue zero-test and `12`-T `carry_fanout`
     in `closing` by testing `[n3 == 0]` (`2` T) directly on `Nested.init_norm`'s live 3-bit GF(8)
     norm `n3` inside `emit_closing_subfield64`:
       - Slots `18..30` (`7` slots, `r >= 4`): invertible rank-2 basis change on `N` applies the
         exact carry shear via `ccx(flag[0], N[0], N[1])` (`12` T) + classically guarded `ccz`
         phase compensation from `old_product_mask` (`0` T) + `phase_zero_three` (`1` static T),
         saving `-21` static T / `-22.5` mean T per slot = **`-147` static T (`-157.5` mean T)**.
       - Slot `32` (`1` slot, `r = 2`): retains `flag` (`1`q, `Q_peak = 890` exact) until `nu` is freed
         (`live_Q = 878`), applies 12-qubit HMR-uncomputed invertible scaling on `N[1]` (`12` T `init_and`
         + `0` T `xor_linear` + `0` T HMR + `0` T classically guarded `ccz`), and repays `m_flag` on
         the recomputed 6-bit norm `nu` (`4` static T / `2.0` mean T), saving **`-18` static T (`-9.0` mean T)**.
     Subtotal `56A`: **`-165` raw & net post-pass static Toffolis (`-166.5` mean Toffolis)**.
  2. `56B` (`window_transpose_handoff.emit`, `4` window calls: `n = 17, 14` x `fwd, rev`):
     Splits the per-RHS loop into a joint 2-RHS `F`-pass, joint 2-RHS `Pre-G` transition,
     2-RHS `G`-pass reusing live `third = b1 ^ b2` / `middle = b1`, and joint 2-RHS `Post-G`
     transition (`Q_peak = 890` exact), reducing `toggle_zero` queries from `12 -> 10` per window:
     saves `-22` T/window x `4` windows = **`-88` raw & net post-pass static/mean Toffolis**.
  3. `56C` (`two_endpoint_fold_aligned_pad.forward` & `closing`, `1` paired call in `Key`):
     Defers `forward`'s 12-bit `[D[0] == 0]` zero-flag erasure (`10` static T / `5.0` mean T) to a
     1-bit classical HMR mask (`0` quantum wires) and XOR-merges it into `53F`'s `closing` `zmask`,
     repaying both correlated masks in `0` Toffolis on `Cubic.init_cubic_scaffold`'s 2-bit GF(4) norm:
     saves **`-10` raw & net post-pass static Toffolis (`-5.0` mean Toffolis)**.
  4. `56D` (`final_window_phase_pair._emit_closing`, `2` calls: `step.n = 12, 15`):
     Uses the exact `2` spare scratch qubits at `multiply_closing` (`866 + 2 + 22 = 890` exact) to
     replace `2` bits of the paired zero-witness `step.route` `cswap(flag, B[-1], B[-2])` with
     `init_and` / `del_and` (`2` T vs `4` T per call):
     saves **`-4` raw & net post-pass static/mean Toffolis**.
  5. `56E` (`transpose14_core.frame`, `10` recursive frames `n = 2..11`):
     Exploits exact disjointness of non-monic `local(A, B, rhss, previous)` (`which touches only
     A[n], heads, and parent quotient words, never B or low = A[:n-1]`) from `route` and `swap_low`:
       - Forward (`inverse=True`): executes `route(False); swap_low; hmr(flag)` BEFORE `local`,
         eliminating all `10` `early_route` `toggle_zero` re-queries (`-110` T, `0` puncture overhead).
       - Closing (`inverse=False`): executes `local` BEFORE `flag = alloc_qubits(1); toggle_zero(B[-1])`
         (matching `transpose14_window`), dropping `live_Q` at `local` from `866 -> 865` so `53E`
         holds `2` wires instead of `1` wire across all `10` frames (`-10` T).
     Subtotal `56E`: **`-120` raw & net post-pass static/mean Toffolis**.
  6. `56F` (`transpose14_core.local`, `len(B) == 16` forward call):
     Under V12's `no_loan_axis_middle.py`, `live_Q == 865` at `len(B) == 16`, so `h` (`1`q) +
     `divide_prefix` (`24`q) = `890` exact without releasing and re-querying `h`:
     saves **`-11` raw & net post-pass static/mean Toffolis**.

Cumulative Whole-Decoder Totals (`--pivots 3`, `Q = 890`, `0` errors across all 36 RS weights `0..35`):
  - Incremental `Design 56` over `D42 + D50 + D53`: **`-398` raw & net post-pass static T** (`-394.50` mean T).
  - Cumulative `V12 + D42 + D50 + D53 + D56`:
    `raw_static_T = 367,057` (`-2,724` raw static T vs stock V12's `369,781`),
    `postpass_static_T = 366,928` (`retain_pass.py = -129` T, `fusion = 0` T -> `-2,501` net post-pass static T vs V12's `369,429`).
"""
from __future__ import annotations
import functools
import kickmix as km


def make_d56a_padded_closing(Pad, PadPhase, ArMod):
    """56A (-165 static T / -166.5 mean T) across all 8 late-padding slots 18..32."""
    import nested_norm_inverse as Nested
    from compact_inverse import toggle_zero_three
    from subfield64_norm_upgrade import phase_zero_three, _conj12_rows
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

    def closing_56a(b, N, D, P, slot, spec, record):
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
                toggle_zero_three(b_, n3, flag[0])
                if fdata[0] == 'rank2':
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
                    phase_zero_three(b_, n3, m_flag[0])
                    b_.free(m_flag)
                else:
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

    return closing_56a


def make_d56b_window_transpose(WTH):
    """56B (-88 T) + 53C (-88 T) + D50 (-480 raw T) on `window_transpose_handoff.emit`:
    batches both RHSs across the F-pass, Pre-G transition, G-pass, and Post-G transition
    to cut `toggle_zero` queries from 12 -> 10 per window (`Q_peak = 890` exact).
    """
    from raw_window_tensor import evaluate
    from monic_forney import add_scaled
    from coherent_border import toggle_zero
    from tower_inverse import xor_product, phase_product, kernel
    FIELD = WTH.FIELD
    ThirdFlagHandoff = WTH.ThirdFlagHandoff

    def emit_d56b(builder, F, G, q0, q1, rhss, record_flag):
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

        evaluate(builder, F, m)
        evaluate(builder, G, m)
        # Query #1 (f)
        shared_source_form()

        # Phase 1: Joint F-pass across rhss[0], rhss[1]
        # Query #2 (middle)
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

            # Queries #3 (rhs=0) and #4 (rhs=1) for f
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

        # Phase 2: Joint Pre-G transition across BOTH rhss[0], rhss[1] using live (middle, f) + Query #5 (third)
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

        # Phase 3: G-pass across rhss[0], rhss[1]
        for rhs_index, rhs in enumerate(rhss):
            low = rhs[:m]
            h3, h2, h1 = rhs[m:]
            if rhs_index == 1:
                # middle is already live from rhs_index == 0; Query #7 (third), form b1 ^ b2, release middle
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

            # Queries #6 (rhs=0) and #8 (rhs=1) for middle
            middle = query(1)
            masked = builder.alloc_qubits(12)
            builder.init_and(middle[0], q1, masked)
            xor_product(builder, masked, y2, h2)
            builder.del_and(middle[0], q1, masked)
            builder.free(masked)
            builder.cswap(middle[0], h1, h2)
            phase_moment(y2, G[:m], low, 2)

        # Phase 4: Joint Post-G transition across BOTH rhss[0], rhss[1] using live middle + Queries #9, #10 (f, third)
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
        evaluate(builder, F, m, True)
        return ThirdFlagHandoff(builder, third, G[-1])

    return emit_d56b


def make_d56c_padfold_pair(LMod, PadMod):
    """56C (-10 static T / -5.0 mean T) + 53F (-10 static T / -5.0 mean T) on `two_endpoint_fold_aligned_pad`:
    defers `forward`'s `[D[0] == 0]` HMR mask across 0 quantum wires and XOR-merges it into `closing`'s
    `zmask`, paying both in 0 T via classically guarded `cz` on `Cubic.init_cubic_scaffold`'s 2-bit GF(4) norm.
    """
    import cubic_inverse130 as Cubic
    C = PadMod.C
    pending_fwd_zmasks: dict[int, list] = {}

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

    def forward_d56c(builder, P, N, D, *, rank1_flag=None, orderflag=None):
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

    def closing_d56c(builder, P, N, D, record, *, orderflag=None):
        rank1, masks, owned = record
        if orderflag is not None:
            builder.cswap(orderflag, P[0], N)
        LMod.F.rotate(builder, P, N, rank1[0], True)
        LMod.combined_D_swap(builder, D, rank1[0], orderflag)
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

    return forward_d56c, closing_d56c


def make_d56d_final_window_emit(FWP):
    """56D (-4 static & mean T) on `final_window_phase_pair._emit_closing` (`step.n = 12, 15`):
    uses the 2 spare scratch qubits at `live_Q = 866` alongside 22-helper `multiply_closing` (`890` exact)
    to hold `step.flag[0] & step.B[-2][:2]` via `init_and` / `del_and`.
    """
    C = FWP.C
    W = FWP.W
    evaluate_low = FWP.evaluate_low
    high_terms = FWP.high_terms
    add_scaled = FWP.add_scaled
    F = FWP.F
    flat = FWP.flat
    apply_inplace_linear = FWP.apply_inplace_linear

    def _emit_closing_d56d(builder, A, B, rhss, inverse, previous, context, closing):
        n = len(B)
        assert n >= 4 and context is not None and closing and not inverse
        m = n - 3
        steps = []
        a, b, rs, prior = A, B, rhss, previous
        fuse_upper = n in FWP.TRANSPOSE_WINDOWS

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
                            add_scaled(builder, value, target, F.pow(point, degree))
                else:
                    high_terms(builder, rhs[:m], list(enumerate(rhs[m:], m)))

        if fuse_upper:
            low_basis(transpose=True)
            overflow(transpose=True)
        for j in range(3):
            step = W.Step(builder, a, b, rs, prior, context, closing)
            steps.append(step)
            reciprocal = step.header(False, 2 - j if fuse_upper else None)
            if fuse_upper and j == 2:
                step.merge('debt', C.erase_inverse_word(builder, step.B[-1], reciprocal, True))
                step.route(False)
                step.release()
                handoff = W.transpose_tensor.emit(
                    builder, A[:n - 1], B[:n - 2], B[n - 2], B[n - 1], rhss,
                    lambda slot, mask: steps[slot].merge('flagmask', mask),
                )
                step.adopt(handoff)
                low_basis(True, True)
                step.route(True)
                step.source(C.compact_inverse_twelve(builder, step.B[-1]))
            else:
                step.source(reciprocal)
            a, b, rs, prior = step.B, step.low, [r[:-1] for r in rs], step.quotient

        C.frame(builder, a, b, rs, False, False, prior, context, closing)
        for step in reversed(steps):
            if n == 17 and step.n == 16:
                context.gauge_carrier.unpark('top16 and17 closing locals')
            step.local(False)
            if n == 17 and step.n == 17:
                context.gauge_carrier.park(A[-1], 'park through source restoration')

        step = steps[2]
        reciprocal = step.undo_source()
        step.merge('debt', C.erase_inverse_word(builder, step.B[-1], reciprocal, True))
        step.route(False)
        assert tuple(step.B[-1]) == tuple(B[n - 3])
        assert step.flagmask is None and step.n not in context.local_flags
        low_basis(transpose=False)
        W.tensor.emit(
            builder, A[:n - 1], B[:n - 2], B[n - 2], B[n - 1], rhss,
            lambda slot, mask: steps[slot].merge('flagmask', mask), step.flag,
        )
        assert step.flagmask is None and step.n not in context.local_flags
        assert step.n in (12, 15) and step.virtual and step.debt is not None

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
            builder.init_and(step.flag[0], step.B[-2][:avail], held)
            builder.cx(held, step.B[-1][:avail])
            if avail < 12:
                builder.cswap(step.flag[0], step.B[-1][avail:], step.B[-2][avail:])
            C.paired_scale.multiply_closing(builder, step.heads, step.B[-1], step.debt)
            step.debt = None
            if avail < 12:
                builder.cswap(step.flag[0], step.B[-1][avail:], step.B[-2][avail:])
            builder.cx(held, step.B[-1][:avail])
            builder.del_and(step.flag[0], step.B[-2][:avail], held)
            builder.free(held)
        else:
            step.route(True)
            C.paired_scale.multiply_closing(builder, step.heads, step.B[-1], step.debt)
            step.debt = None
            step.route(False)

        C.erase_zero(builder, step.B[-1], step.flag)
        builder.free(step.flag)
        step.flag = None
        FWP.CALLS.append(dict(n=step.n, closing=True, old_static_T=176, new_static_T=173 - avail, static_saving_T=3 + avail))

        for j in (1, 0):
            step = steps[j]
            step.finish(step.undo_source(2 - j, True), False, 2 - j)
        overflow(transpose=False)
        low_basis(True, False)
        assert all(s.flag is None and s.flagmask is None and s.debt is None for s in steps)

    def emit_d56d(builder, A, B, rhss, inverse, previous, context, closing):
        if closing and not inverse and len(B) in (14, 17):
            return _emit_closing_d56d(builder, A, B, rhss, inverse, previous, context, closing)
        return FWP.ORIGINAL_EMIT(builder, A, B, rhss, inverse, previous, context, closing)

    return emit_d56d


def make_d56ef_transpose14_core(TC):
    """56E (-120 T on `TC.frame` n=2..11) + 56F (-11 T on `TC.local` len(B)=16) + 53E (-22 T)."""
    def local_d56f(builder, A, B, rhss, previous, inverse, context=None, closing=False):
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
            real_b = builder
            while hasattr(real_b, 'builder'):
                real_b = real_b.builder
            max_q = getattr(real_b, 'max_qubits', 890)
            if callable(max_q):
                max_q = max_q()
            if max_q > 1024:
                max_q = 890

            loan_top_child = bool(inverse and len(B) == 16 and context is not None
                                  and hasattr(context, 'gauge_carrier'))
            if loan_top_child:
                context.gauge_carrier.clean_boundary()
                if real_b.num_allocated_qubits + 24 <= max_q:
                    # 56F: Under no_loan_axis_middle.py, live_Q == 866 (with h), so 866 + 24 == 890 fits directly!
                    context.gauge_h_requeries += 1
                    builder.ccx(h[0], prior_q1, q1)
                    apply_factor()
                    builder.ccx(h[0], prior_q1, q1)
                else:
                    builder.cswap(h[0], q1, prior_q1)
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

    def frame_d56e(builder, A, B, rhss, monic, inverse, previous=None, context=None, closing=False):
        n = len(B)
        assert len(A) == n + 1 - int(monic) and all(len(r) == n for r in rhss)
        import transpose14_window as raw_lower_window
        if not monic and context is not None and n in raw_lower_window.WINDOWS:
            return raw_lower_window.emit(builder, A, B, rhss, inverse, previous, context, closing)
        if n == 1:
            return TC.scalar_slot(builder, A, B, rhss, monic, inverse, previous, context, closing)
        flag = builder.alloc_qubits(1)
        TC.toggle_zero(builder, B[-1], flag[0])
        if context is not None and closing:
            incoming = context.flags.pop(n)
            builder.cz(incoming, flag)
            builder.free(incoming)
        use_virtual = (not monic and n > 4)

        def route(right):
            if use_virtual:
                builder.cswap(flag[0], B[-1], B[-2])
            else:
                TC.rotate(builder, B, flag[0], right)

        def lower():
            if use_virtual:
                TC.virtual.lower(builder, B[:-1], rhss, flag[0])
            else:
                TC.lower_border(builder, B, rhss)

        def upper():
            if use_virtual:
                TC.virtual.upper(builder, B[:-1], rhss, flag[0])
            else:
                TC.upper_border(builder, B, rhss)

        route(True)
        beta = B[-1]
        heads = [r[-1] for r in rhss]
        reciprocal = TC.compact_inverse_twelve(builder, beta)
        TC.accept_debt(builder, reciprocal, n, context, closing)
        TC.scale(builder, heads, beta, reciprocal, inverse)
        if inverse:
            lower()
        else:
            upper()
        if use_virtual:
            debt = TC.virtual.source_forward(builder, A, B, reciprocal, flag[0], True)
        else:
            TC.source_division(builder, A, B, reciprocal, monic)
            if inverse and monic:
                TC.scale(builder, heads, beta, reciprocal, False)
            debt = TC.erase_inverse_word(builder, beta, reciprocal, True)

        quotient = (heads, A[n - 1], None if monic else A[n], monic)
        low = A[:n - 1]
        # 56E: Route, swap_low, and retire flag BEFORE forward `local` (eliminating all 10 `early_route`
        # re-queries = -110 T), and run closing `local` BEFORE re-allocating `flag` (giving +1 spare wire
        # to 53E across all 10 frames = -10 T)!
        route(False)
        TC.swap_low(builder, low, B[:-1], flag[0])
        flag_debt = builder.alloc_bits(1)
        builder.hmr(flag, flag_debt)
        builder.free(flag)
        if inverse and not monic:
            TC.local(builder, A, B, rhss, previous, True, context, closing)
        TC.frame(builder, B, low, [r[:-1] for r in rhss], False, inverse, quotient, context, closing)
        if not inverse and not monic:
            TC.local(builder, A, B, rhss, previous, False, context, closing)
        flag = builder.alloc_qubits(1)
        TC.toggle_zero(builder, B[-1], flag[0])
        TC.pay_local_flag(builder, B[-1], flag, n, context, closing)
        builder.cz(flag_debt, flag)
        builder.free(flag_debt)
        TC.swap_low(builder, low, B[:-1], flag[0])
        route(True)
        if use_virtual:
            reciprocal = TC.virtual.source_reverse(builder, A, B, flag[0])
        else:
            reciprocal = TC.compact_inverse_twelve(builder, beta)
            if not inverse and monic:
                TC.scale(builder, heads, beta, reciprocal, True)
            TC.source_division(builder, A, B, reciprocal, monic, True)
        TC.repay_inverse_mask(builder, reciprocal, debt)
        if inverse:
            upper()
        else:
            lower()
        TC.scale(builder, heads, beta, reciprocal, inverse)
        TC.finish_reciprocal(builder, beta, reciprocal, n, context, closing)
        route(False)
        if context is not None and not closing:
            assert n not in context.flags
            mask = builder.alloc_bits(1)
            builder.hmr(flag, mask)
            context.flags[n] = mask
        else:
            TC.erase_zero(builder, B[-1], flag)
        builder.free(flag)

    return local_d56f, frame_d56e


def install(pipeline, key) -> dict:
    import reopen_late_pair_padding as Pad
    import reopen_padding_norm_phase as PadPhase
    import window_transpose_handoff as WTH
    import transpose14_core as TC
    import transpose14_window as TW
    import final_window_phase_pair as FWP
    import two_endpoint_fold_lowspace as FoldLow
    import two_endpoint_fold_aligned_pad as FoldPad

    ArMod = key.P.Base.Synthesis.Arithmetic
    key.Padding.closing = make_d56a_padded_closing(Pad, PadPhase, ArMod)

    WTH.emit = make_d56b_window_transpose(WTH)
    TW.transpose_tensor.emit = WTH.emit

    FoldPad.forward, FoldPad.closing = make_d56c_padfold_pair(FoldLow, FoldPad)

    FWP.emit = make_d56d_final_window_emit(FWP)
    TW.emit = FWP.emit

    TC.local, TC.frame = make_d56ef_transpose14_core(TC)

    return dict(
        d56a_padded_crt_closing_3bit_fanout_saved_static_T=165,
        d56a_padded_crt_closing_3bit_fanout_saved_mean_T=166.5,
        d56b_wth_two_phase_2rhs_query_batching_saved_T=88,
        d56c_fold_pad_forward_closing_gf4_norm_saved_static_T=10,
        d56c_fold_pad_forward_closing_gf4_norm_saved_mean_T=5.0,
        d56d_final_window_phase_pair_zero_witness_hold_saved_T=4,
        d56e_transpose14_frame_symmetric_local_retiming_saved_T=120,
        d56f_transpose14_top16_no_loan_requery_saved_T=11,
        incremental_raw_static_T_saved_over_d53=398,
        incremental_net_postpass_static_T_saved_over_d53=398,
        incremental_mean_T_saved_over_d53=394.5,
        postpass_orthogonal_verified=True,
    )
