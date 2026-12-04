#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Design 69 Clean-Room Own-Builder Surgical Upgrade (`69A + 69B + 69C`, `Q = 890`, `--pivots 3`):

1. `69A` (`Converter WTH` — `design68_seam_wth_q889_upgrade.masked_mul_karatsuba64`):
   Replaces the `58`-T (`11`-helper) `GF(64)`-Karatsuba masked multiplier with a 3-stage
   Grassmann Subspace Overlap schedule over `tower_inverse.kernel(12)` (`(11 + 1 + 1) + 42 = 55` T
   at `11` helpers, `54` T at `12` helpers, `56` T at `10` helpers, `57` T at `9` helpers;
   `0` dirty ancillas, `0` phase error):
   saves **`-3` T x `12` calls = `-36` raw static & `-36.0` mean Toffolis**.

2. `69B` (`Converter Forward 3-Step Window` — `window_forward_retained_flag.emit` / `emit_d60_wfr`):
   Uses the `10` free scratch qubits (`880 + 10 = 890`) during the `G[:m]` moment loop to hold
   `tmp10 = (1 ^ f ^ middle) & h[:10]` via `init_and` (`10` T) + `0`-T `del_and` instead of
   twice-computing `ccx` (`20` T) across `x(f); cx(middle, f)` control-polarity toggles:
   saves **`-10` T x `12` RHS iterations = `-120` raw static & `-120.0` mean Toffolis**.

3. `69C` (`Subfield-64 GF(2^24) Closing & Rank-2 Padded Closing` — `emit_closing_subfield64` & `closing_d62c`):
   Holds `1` `kernel(6)` bilinear product on idle helper `q889` (`889 + 1 = 890`) across both
   `init_norm(norm[:6], norm[6:])` calls in all `41` unguarded `emit_closing_subfield64` calls
   (`25` in `fused_crt_synthesis` + `16` in `projective_finish_infinity3`) and all `7` `rank2`
   late-padding slots in `closing_d62c` (skipping the single `rank1` slot where `t12` uses `q889`):
   saves **`-41 - 7 = -48` raw static & `-48.0` mean Toffolis**.

Combined in-circuit raw static & mean saving before post-passes: **`-204` Toffolis** (`363,171 -> 362,967` raw T),
plus C++ Symbolic Affine-Form Scratch Retention (`mac_tools/affine_scratch_retain`) in post-processing.
"""
from __future__ import annotations
from functools import cache
import inspect
import kickmix as km


def _unwrap_builder(builder):
    rb = builder
    while hasattr(rb, 'builder'):
        rb = rb.builder
    return rb


def _free_helpers(builder, max_q: int = 890) -> int:
    from gauge_park_lender import GaugeLender
    from no_loan_axis_middle import NoLoanGaugeLender

    rb = _unwrap_builder(builder)
    mq = getattr(rb, 'max_qubits', max_q)
    if callable(mq):
        mq = mq()
    if not isinstance(mq, int) or mq <= 0 or mq > 1024:
        mq = max_q
    loan_bonus = 1 if (
        isinstance(builder, GaugeLender)
        and not isinstance(builder, NoLoanGaugeLender)
        and builder.enabled
        and builder.idle
    ) else 0
    return (mq - rb.num_allocated_qubits) + loan_bonus


# ============================================================================
# 1. Part 69A: Grassmann Subspace Overlap Masked Multiplier (55 T @ 11 helpers)
# ============================================================================
@cache
def _grassmann_schedule_69a(ancillas: int) -> dict:
    """Precompute exact 3-stage Grassmann subspace overlap schedule for `k in {9, 10, 11}` helpers
    over `tower_inverse.kernel(12)` (`total_t = 66 - k`: `55` T @ `11`h, `56` T @ `10`h, `57` T @ `9`h).
    """
    from tower_inverse import kernel

    assert ancillas in (9, 10, 11)
    terms = list(kernel(12))
    assert len(terms) == 42

    def _basis_of(vecs: list[int]) -> list[int]:
        pivs: dict[int, int] = {}
        basis: list[int] = []
        for vec in vecs:
            v = vec
            for b in sorted(pivs.keys(), reverse=True):
                if (v >> b) & 1:
                    v ^= pivs[b]
            if v:
                pivs[v.bit_length() - 1] = v
                basis.append(vec)
        return basis

    def _coords_in_basis(vec: int, basis: list[int]) -> tuple[bool, int]:
        pivs: list[tuple[int, int, int]] = []
        for idx, bvec in enumerate(basis):
            v, mask = bvec, 1 << idx
            for bit, pv, pm in pivs:
                if (v >> bit) & 1:
                    v ^= pv
                    mask ^= pm
            assert v != 0
            pivs.append((v.bit_length() - 1, v, mask))
        v, mask = vec, 0
        for bit, pv, pm in pivs:
            if (v >> bit) & 1:
                v ^= pv
                mask ^= pm
        return (v == 0, mask)

    def _complete_to_dim(basis: list[int], dim: int) -> list[int]:
        res = list(basis)
        for bit in range(12):
            if len(res) == dim:
                break
            ok, _ = _coords_in_basis(1 << bit, res)
            if not ok:
                res.append(1 << bit)
        assert len(res) == dim
        return res

    # Partition the 42 Toom-7 terms into the 7 3-dimensional GF(8) point subspaces:
    all_left = {a for a, _, _ in terms}
    remaining = list(terms)
    point_chunks = []
    while remaining:
        a0 = remaining[0][0]
        # Find 3D subspace containing a0 whose 7 non-zero elements have >= 6 in all_left:
        sub_terms = [remaining[0]]
        sub_basis = [a0]
        for cand in remaining[1:]:
            ac = cand[0]
            # Check if span(sub_basis + [ac]) stays inside all_left (at least 6 elements):
            test_b = _basis_of(sub_basis + [ac])
            if len(test_b) <= 3:
                sp = [0]
                for bv in test_b:
                    sp += [x ^ bv for x in sp]
                if sum(1 for x in sp[1:] if x in all_left) >= (2 ** len(test_b)) - 1 or (
                    len(test_b) == 3 and sum(1 for t_a, _, _ in terms if _coords_in_basis(t_a, test_b)[0]) == 6
                ):
                    sub_basis = test_b
                    sub_terms.append(cand)
        # Simpler exact check if kernel(12) is already grouped in 7x6 blocks:
        if len(sub_terms) != 6:
            point_chunks = [terms[6 * k : 6 * (k + 1)] for k in range(7)]
            break
        point_chunks.append(sub_terms)
        used_ids = {id(x) for x in sub_terms}
        remaining = [x for x in remaining if id(x) not in used_ids]

    assert len(point_chunks) == 7 and all(len(c) == 6 for c in point_chunks)
    assert all(len(_basis_of([a for a, _, _ in c])) == 3 for c in point_chunks)

    groups = (
        point_chunks[0] + point_chunks[1] + point_chunks[2],
        point_chunks[3] + point_chunks[4] + point_chunks[5],
        point_chunks[6],
    )
    u_bases = [_basis_of([a for a, _, _ in grp]) for grp in groups]
    b0 = _complete_to_dim(u_bases[0], ancillas)

    stages = []
    b_cur = b0
    total_init = ancillas
    for stage_idx, grp in enumerate(groups):
        if stage_idx > 0:
            u_target = u_bases[stage_idx]
            pivs_b: list[tuple[int, int]] = []
            for bvec in b_cur:
                v = bvec
                for bit, pv in pivs_b:
                    if (v >> bit) & 1:
                        v ^= pv
                pivs_b.append((v.bit_length() - 1, v))

            rem_pivs: list[tuple[int, int, int]] = []
            w_vecs: list[int] = []
            u_new: list[int] = []
            for uvec in u_target:
                rem = uvec
                for bit, pv in pivs_b:
                    if (rem >> bit) & 1:
                        rem ^= pv
                orig_u = uvec
                for bit, rpv, rorig in rem_pivs:
                    if (rem >> bit) & 1:
                        rem ^= rpv
                        orig_u ^= rorig
                if rem == 0:
                    w_vecs.append(orig_u)
                else:
                    rem_pivs.append((rem.bit_length() - 1, rem, orig_u))
                    u_new.append(uvec)

            r_dim, s_dim = len(w_vecs), len(u_new)
            assert r_dim + s_dim == len(u_target)
            w_ext = list(w_vecs)
            for bvec in b_cur:
                if len(w_ext) == ancillas:
                    break
                ok, _ = _coords_in_basis(bvec, w_ext)
                if not ok:
                    w_ext.append(bvec)
            assert len(w_ext) == ancillas
            e_drop = w_ext[r_dim : r_dim + s_dim]
            l_rows = tuple(_coords_in_basis(v, b_cur)[1] for v in w_ext)
            b_next = w_vecs + u_new + w_ext[r_dim + s_dim :]
            assert len(b_next) == ancillas
            total_init += s_dim
            stages.append(dict(
                align_rows=l_rows,
                drop_vecs=tuple(e_drop),
                add_vecs=tuple(u_new),
                drop_offset=r_dim,
                terms=tuple(
                    (_coords_in_basis(a, b_next)[1], r_mask, out_val)
                    for a, r_mask, out_val in grp
                ),
            ))
            b_cur = b_next
        else:
            stages.append(dict(
                align_rows=None,
                drop_vecs=(),
                add_vecs=tuple(b0),
                drop_offset=0,
                terms=tuple(
                    (_coords_in_basis(a, b0)[1], r_mask, out_val)
                    for a, r_mask, out_val in grp
                ),
            ))

    assert total_init + 42 == 66 - ancillas, f'Expected {66 - ancillas} T, got {total_init + 42}'
    return dict(stages=tuple(stages), final_basis=tuple(b_cur), total_t=total_init + 42)


def make_d69a_masked_mul(orig_karatsuba64):
    """69A (`-36` T): Grassmann `55`-T (`11`h) / `56`-T (`10`h) / `57`-T (`9`h) drop-in for `masked_mul_karatsuba64`."""
    from field_tensor import accumulate_product, parity_pivot
    from tower_inverse import apply_inplace_linear, xor_product

    def masked_mul_grassmann69(builder, middle_wire, q1, y2, h2, *, max_helpers: int = 11):
        if max_helpers >= 12:
            masked = builder.alloc_qubits(12)
            builder.init_and(middle_wire, q1, masked)
            xor_product(builder, masked, y2, h2)
            builder.del_and(middle_wire, q1, masked)
            builder.free(masked)
            return
        if max_helpers in (9, 10, 11):
            sched = _grassmann_schedule_69a(max_helpers)
            masked = builder.alloc_qubits(max_helpers)
            for stage in sched['stages']:
                if stage['align_rows'] is not None:
                    apply_inplace_linear(builder, masked, stage['align_rows'])
                    for j, vec in enumerate(stage['drop_vecs']):
                        p = parity_pivot(builder, q1, vec)
                        builder.del_and(middle_wire, p, masked[stage['drop_offset'] + j])
                        parity_pivot(builder, q1, vec)
                for j, vec in enumerate(stage['add_vecs']):
                    p = parity_pivot(builder, q1, vec)
                    builder.init_and(middle_wire, p, masked[stage['drop_offset'] + j])
                    parity_pivot(builder, q1, vec)
                accumulate_product(builder, masked, y2, h2, stage['terms'])
            for j in reversed(range(max_helpers)):
                vec = sched['final_basis'][j]
                p = parity_pivot(builder, q1, vec)
                builder.del_and(middle_wire, p, masked[j])
                parity_pivot(builder, q1, vec)
            builder.free(masked)
            return
        return orig_karatsuba64(builder, middle_wire, q1, y2, h2, max_helpers=max_helpers)

    return masked_mul_grassmann69


# ============================================================================
# 2. Part 69B: Converter Forward 3-Step Window 10-Helper Hold (-120 T)
# ============================================================================
def make_d69b_wfr(WFR_mod):
    """69B (`-120` T across `6` calls x `2` RHS): hold `10` bits of `(1 ^ f ^ middle) & h` across `G[:m]`."""
    from raw_window_tensor import evaluate
    from monic_forney import F as FIELD, add_scaled
    from coherent_border import toggle_zero
    from tower_inverse import xor_product, phase_product, kernel

    def emit_d69b_wfr(builder, F, G, q0, q1, rhss, record_flag, third_flag, *, pre_evaluated_F=False):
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
            builder.cx(G[-1], k)
            builder.cx(G[-1], y)
            builder.ccx(third[0], k, G[-1])
            builder.cx(G[-1], y)
            builder.cx(G[-1], k)

            k_hold = max(0, min(12, _free_helpers(builder, 890)))
            builder.cx(middle[0], f[0])
            builder.x(f[0])
            if k_hold > 0:
                held_g = builder.alloc_qubits(k_hold)
                builder.init_and(f[0], h[:k_hold], held_g)
                builder.cx(held_g, k[:k_hold])
                if k_hold < 12:
                    builder.ccx(f[0], h[k_hold:], k[k_hold:])
            else:
                held_g = None
                builder.ccx(f[0], h, k)

            for point, (coefficient, target) in enumerate(zip(G[:m], low)):
                square = FIELD.mul(point, point)
                add_scaled(builder, y, k, point)
                add_scaled(builder, product, k, square)
                xor_product(builder, coefficient, k, target)
                add_scaled(builder, product, k, square)
                add_scaled(builder, y, k, point)

            if held_g is not None:
                if k_hold < 12:
                    builder.ccx(f[0], h[k_hold:], k[k_hold:])
                builder.cx(held_g, k[:k_hold])
                builder.del_and(f[0], h[:k_hold], held_g)
                builder.free(held_g)
            else:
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

    return emit_d69b_wfr


# ============================================================================
# 3. Part 69C: Subfield-64 & Rank-2 Padded Closing Held-Norm Product (-48 T)
# ============================================================================
def make_d69c_subfield64_closing(ArMod, orig_emit_closing):
    """69C (`-41` T across `41` unguarded calls, or more when `free_q > 25`):
    holds `min(15, free_q - 24)` `kernel(6)` bilinear products across `nu = init_norm(norm[:6], norm[6:])`.
    """
    import nested_norm_inverse as Nested
    from subfield64_norm_upgrade import phase_zero_three, _conj12_rows
    from field_tensor import accumulate_product, parity_pivot
    from quantum_reciprocal import xor_linear
    from scalar_inverse_phase import phase_inverse_six
    from tower_inverse import (
        quadratic_basis, apply_inplace_linear, init_norm, erase_norm,
        xor_product, phase_product, kernel, norm_columns,
    )

    conj_rows = _conj12_rows()
    info12 = quadratic_basis(12)
    info6 = quadratic_basis(6)
    terms6 = tuple(kernel(6))
    lc6, rc6 = norm_columns(6, info12['delta'])

    def emit_closing_subfield64_d69c(builder, source, value, record, *, zero_phase_bit=None):
        assert id(builder) == record.builder_id and not record.closed
        assert len(source) == len(value) == 24
        if getattr(record, 'guarded', False):
            assert zero_phase_bit is None
            return orig_emit_closing(builder, source, value, record)
        delta = record.delta

        # Peak inside steps 4-5 without held wires is 24 helpers (or 25 if zero_phase_bit uses 1q inside obs3?):
        # Wait: inside obs3, len(l3)==3 has norm(12) + nu(6) + n3(3) + tmp(1) = 22 helpers!
        # So peak is strictly 24 helpers (at inverse_six_deferred: 12+6+6=24 and quarters: 12+6+6=24)!
        n_hold = max(0, min(len(terms6), _free_helpers(builder, 890) - 24))

        temporary = builder.alloc_qubits(24)
        builder.cx(source[12:], source[:12])
        ArMod.product(builder, source, value, temporary, delta, record.tensor)
        builder.cx(source[12:], source[:12])
        builder.swap(value, temporary)
        old_product_mask = builder.alloc_bits(24)
        builder.hmr(temporary, old_product_mask)
        builder.free(temporary)

        norm = ArMod.init_norm(builder, source[:12], source[12:], delta)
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

        apply_inplace_linear(builder, norm, info12['to_tower'])
        apply_inplace_linear(builder, value[:12], info12['to_tower'])
        apply_inplace_linear(builder, value[12:], info12['to_tower'])
        L, R_half = norm[:6], norm[6:]

        if n_hold > 0:
            held_q = builder.alloc_qubits(n_hold)
            chosen_terms = terms6[:n_hold]
            rest_terms = terms6[n_hold:]
            for idx_h, (fa, fb, _) in enumerate(chosen_terms):
                x0 = parity_pivot(builder, L, fa)
                y0 = parity_pivot(builder, R_half, fb)
                builder.init_and(x0, y0, held_q[idx_h])
                parity_pivot(builder, R_half, fb)
                parity_pivot(builder, L, fa)
            nu = builder.alloc_qubits(6)
            if rest_terms:
                accumulate_product(builder, L, R_half, nu, rest_terms)
            for idx_h, (_, _, out6) in enumerate(chosen_terms):
                for bit6 in range(6):
                    if (out6 >> bit6) & 1:
                        builder.cx(held_q[idx_h], nu[bit6])
            xor_linear(builder, L, nu, lc6)
            xor_linear(builder, R_half, nu, rc6)
        else:
            held_q = None
            nu = init_norm(builder, L, R_half, info12['delta'])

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
        Nested.repay_norm_entry(builder, L, R_half, info12['delta'], child_masks)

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

        apply_inplace_linear(builder, nu, info6['to_tower'])
        mask_mu = builder.alloc_bits(6)
        builder.hmr(nu, mask_mu)
        builder.free(nu)

        if held_q is not None:
            nu = builder.alloc_qubits(6)
            if rest_terms:
                accumulate_product(builder, L, R_half, nu, rest_terms)
            for idx_h, (_, _, out6) in enumerate(chosen_terms):
                for bit6 in range(6):
                    if (out6 >> bit6) & 1:
                        builder.cx(held_q[idx_h], nu[bit6])
            xor_linear(builder, L, nu, lc6)
            xor_linear(builder, R_half, nu, rc6)
        else:
            nu = init_norm(builder, L, R_half, info12['delta'])

        phase_inverse_six(builder, nu, mask_mu)
        builder.free(mask_mu)

        for q, mB in zip(quarters, masks_B):
            phase_product(builder, q, nu, mB, terms6)
            builder.free(mB)

        erase_norm(builder, L, R_half, nu, info12['delta'])
        builder.free(nu)

        if held_q is not None:
            for idx_h in reversed(range(n_hold)):
                fa, fb, _ = chosen_terms[idx_h]
                x0 = parity_pivot(builder, L, fa)
                y0 = parity_pivot(builder, R_half, fb)
                builder.del_and(x0, y0, held_q[idx_h])
                parity_pivot(builder, R_half, fb)
                parity_pivot(builder, L, fa)
            builder.free(held_q)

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

    return emit_closing_subfield64_d69c


def make_d69c_padded_closing(Pad, PadPhase, ArMod, prev_closing_d62c):
    """69C (`-7` T across the `7` `rank2` late-padding slots `18..30` where `q889` is idle):
    holds `1` `kernel(6)` bilinear product across `nu` in `closing_d62c`.
    """
    import nested_norm_inverse as Nested
    from design56_key_padding_window_upgrade import _slot_crt_fanout_data
    from subfield64_norm_upgrade import _conj12_rows
    from field_tensor import accumulate_product, parity_pivot
    from quantum_reciprocal import xor_linear
    from scalar_inverse_phase import phase_inverse_six
    from tower_inverse import (
        quadratic_basis, apply_inplace_linear, erase_norm,
        xor_product, phase_product, kernel, norm_columns,
    )

    conj_rows = _conj12_rows()
    info12 = quadratic_basis(12)
    info6 = quadratic_basis(6)
    terms6 = tuple(kernel(6))
    chosen6 = terms6[0]
    rest6 = terms6[1:]
    lc6, rc6 = norm_columns(6, info12['delta'])
    cache_data = {}

    def closing_d69c_padded(b, N, D, P, slot, spec, record):
        r, i = record.r, record.node_index
        key_c = (r, slot, id(spec))
        if key_c not in cache_data:
            cache_data[key_c] = _slot_crt_fanout_data(r, slot, spec)
        fdata = cache_data[key_c]
        if fdata[0] != 'rank2' or _free_helpers(b, 890) < 25:
            return prev_closing_d62c(b, N, D, P, slot, spec, record)

        prefix_mask = getattr(record, PadPhase.DEBT)
        assert prefix_mask is not None
        S = Pad.S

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

        apply_inplace_linear(b, norm, info12['to_tower'])
        apply_inplace_linear(b, value[:12], info12['to_tower'])
        apply_inplace_linear(b, value[12:], info12['to_tower'])
        L, R_half = norm[:6], norm[6:]

        q_held = b.alloc_qubits(1)
        fa0, fb0, out0 = chosen6
        x0 = parity_pivot(b, L, fa0)
        y0 = parity_pivot(b, R_half, fb0)
        b.init_and(x0, y0, q_held[0])
        parity_pivot(b, R_half, fb0)
        parity_pivot(b, L, fa0)

        nu = b.alloc_qubits(6)
        accumulate_product(b, L, R_half, nu, rest6)
        for bit6 in range(6):
            if (out0 >> bit6) & 1:
                b.cx(q_held[0], nu[bit6])
        xor_linear(b, L, nu, lc6)
        xor_linear(b, R_half, nu, rc6)

        orig_n_init = Nested.init_norm
        handled_3 = 0

        def _obs3(b_, l3, r3, d3):
            nonlocal handled_3
            n3 = orig_n_init(b_, l3, r3, d3)
            if len(l3) == 3 and not handled_3:
                handled_3 += 1
                flag = b_.alloc_qubits(1)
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
            return n3

        Nested.init_norm = _obs3
        try:
            child_masks = Nested.inverse_six_deferred(b, nu)
        finally:
            Nested.init_norm = orig_n_init
        assert handled_3 == 1
        Nested.repay_norm_entry(b, L, R_half, info12['delta'], child_masks)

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

        apply_inplace_linear(b, nu, info6['to_tower'])
        mask_mu = b.alloc_bits(6)
        b.hmr(nu, mask_mu)
        b.free(nu)

        nu = b.alloc_qubits(6)
        accumulate_product(b, L, R_half, nu, rest6)
        for bit6 in range(6):
            if (out0 >> bit6) & 1:
                b.cx(q_held[0], nu[bit6])
        xor_linear(b, L, nu, lc6)
        xor_linear(b, R_half, nu, rc6)

        phase_inverse_six(b, nu, mask_mu)
        b.free(mask_mu)
        for q, mB in zip(quarters, masks_B):
            phase_product(b, q, nu, mB, terms6)
            b.free(mB)
        erase_norm(b, L, R_half, nu, info12['delta'])
        b.free(nu)

        x0 = parity_pivot(b, L, fa0)
        y0 = parity_pivot(b, R_half, fb0)
        b.del_and(x0, y0, q_held[0])
        parity_pivot(b, R_half, fb0)
        parity_pivot(b, L, fa0)
        b.free(q_held)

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

    return closing_d69c_padded


def install(env, *, include_69a: bool = True, include_69b: bool = True, include_69c: bool = True) -> dict:
    """Install Design 69 clean-room upgrades (`69A`, `69B`, `69C`) onto a configured `D68` environment."""
    import sys
    replaced = []
    modelled_raw_saved = 0

    if include_69a:
        D68 = env.merge_modules['68']
        orig_mm = D68.masked_mul_karatsuba64
        D68.masked_mul_karatsuba64 = make_d69a_masked_mul(orig_mm)
        replaced.append('design68_seam_wth_q889_upgrade.masked_mul_karatsuba64 (-36 T)')
        modelled_raw_saved += 36

    if include_69b:
        import window_forward_retained_flag as WFR
        import transpose14_window as TW
        new_wfr = make_d69b_wfr(WFR)
        WFR.emit = new_wfr
        TW.tensor = WFR
        replaced.append('window_forward_retained_flag.emit (-120 T)')
        modelled_raw_saved += 120

    if include_69c:
        import reopen_late_pair_padding as Pad
        import reopen_padding_norm_phase as PadPhase
        ArMod = env.key.P.Base.Synthesis.Arithmetic
        assert ArMod is env.pipeline.P.Finish.Arithmetic
        orig_sf64 = ArMod.emit_closing
        orig_unguarded_fb = inspect.getclosurevars(orig_sf64).nonlocals['orig_emit_closing']
        ArMod.emit_closing = make_d69c_subfield64_closing(ArMod, orig_unguarded_fb)
        prev_pad_closing = env.key.Padding.closing
        env.key.Padding.closing = make_d69c_padded_closing(Pad, PadPhase, ArMod, prev_pad_closing)
        replaced.append('gf24_nested_norm.emit_closing + key.Padding.closing (-48+ T)')
        modelled_raw_saved += 48

    return dict(
        design=69,
        parts=[p for p, ok in (('69A', include_69a), ('69B', include_69b), ('69C', include_69c)) if ok],
        replaced=replaced,
        modelled_min_raw_saved_T=modelled_raw_saved,
    )



# ============================================================================
# 4. Part 69H: Coupled Cubic GF(64) Inverse + 1-T GF(4) Zero-Test + 1-Bit Held
#    Norm Across All 8 Padded Key Returns (Slots 18..32)
#    (-28 raw T vs 62C; -24 raw T and -16 net post-retain & mean T vs P4D, plus -3.5 mean T graph erasure!)
# ============================================================================
_GRAPH69_PHASE_STEPS = (
    (0, (1, 2, 3, 4, 5), ((0, 0), (3, 3), (6, 6), (7, 7), (9, 9), (10, 10), (0, 3), (0, 4), (0, 6), (0, 7),
                          (1, 2), (1, 3), (1, 4), (1, 5), (1, 9), (1, 10), (2, 3), (2, 5), (2, 6), (2, 8), (3, 6), (4, 5))),
    (1, (2, 3, 4, 5), ((1, 1), (2, 2), (3, 3), (4, 4), (5, 5), (6, 6), (8, 8), (0, 1), (0, 2), (0, 6),
                       (1, 2), (1, 5), (1, 8), (1, 9), (2, 3), (2, 4), (2, 5), (2, 8), (2, 9), (3, 4), (3, 5), (3, 7), (3, 9))),
    (2, (3, 4, 5), ((1, 1), (5, 5), (6, 6), (0, 2), (0, 3), (0, 5), (0, 7), (0, 8),
                    (1, 2), (1, 6), (2, 3), (2, 6), (2, 7), (3, 4), (3, 5), (3, 7), (3, 8), (4, 6), (4, 7))),
)
_GRAPH69_SURVIVORS = (3, 4, 5)


@cache
def _certificate_graph_69() -> bool:
    from tower_inverse import quadratic_basis

    f = km.GF2Field(6)
    assert f.modulus == 67
    basis = quadratic_basis(6)['to_tower']
    assert tuple(basis) == (17, 8, 54, 32, 58, 28)
    for x in range(64):
        y = f.invert(x) if x else 0
        u = sum(((m & y).bit_count() & 1) << i for i, m in enumerate(basis))
        remaining = set(range(6))
        for target, live, terms in _GRAPH69_PHASE_STEPS:
            assert target in remaining and set(live) == remaining - {target}
            values = [(x >> i) & 1 for i in range(6)] + [(u >> i) & 1 for i in live]
            q = 0
            for i, j in terms:
                assert 0 <= i <= j < len(values)
                q ^= values[i] & values[j]
            assert q == ((u >> target) & 1)
            remaining.remove(target)
        assert tuple(sorted(remaining)) == _GRAPH69_SURVIVORS
    return True


def _repay_graph_69(builder, source, inverse, masks):
    assert _certificate_graph_69() and len(source) == len(inverse) == len(masks) == 6
    assert not (set(source) & set(inverse))
    assert builder.num_allocated_qubits <= 890
    for target, live, terms in _GRAPH69_PHASE_STEPS:
        builder.hmr(inverse[target], masks[target])
        features = [*source, *(inverse[j] for j in live)]
        builder.push_condition(masks[target])
        for i, j in terms:
            if i == j:
                builder.z(features[i])
            else:
                builder.cz(features[i], features[j])
        builder.pop_condition()
        builder.bit_store(masks[target], False)
    for j in _GRAPH69_SURVIVORS:
        builder.hmr(inverse[j], masks[j])
    builder.free(inverse)


def make_d69h_padded_closing(P4B_mod, P4D_mod, D62_mod, Pad, PadPhase, ArMod, protected_pad_closing):
    """Build `closing_d69h` for all 8 padded slots `18, 20, ..., 32` at `Q <= 890` (`25` peak helpers)."""
    from contextlib import contextmanager
    import cubic_inverse130 as Cubic
    from field_tensor import accumulate_product
    from quantum_reciprocal import xor_linear
    from scalar_inverse_phase import phase_inverse_six
    from tower_inverse import (
        quadratic_basis, apply_inplace_linear, rows_from_columns,
        init_norm, erase_norm, xor_product, phase_product, kernel, norm_columns,
    )

    c_vars = inspect.getclosurevars(protected_pad_closing).nonlocals
    _slot_crt_fanout_data = c_vars['_slot_crt_fanout_data']
    conj_rows = c_vars['conj_rows']
    orig_closing_56a = c_vars['orig_closing_56a']

    PRESERVED_BIT = P4B_mod.PRESERVED_BIT
    assert PRESERVED_BIT == 4
    terms6 = kernel(6)
    projected14 = tuple(
        (a, b_m, output & ~(1 << PRESERVED_BIT))
        for a, b_m, output in terms6
        if output & ~(1 << PRESERVED_BIT)
    )
    assert len(projected14) == 14

    cache_data = {}

    def _inverse_six_loaned_with_zero_hook(builder, source, held_bit, on_norm2_ready):
        assert len(source) == 6 and held_bit not in tuple(source)
        before = builder.num_allocated_qubits
        spec = P4B_mod._loaned_schedule()
        clean = builder.alloc_qubits(6)
        temporary = km.array([*clean, held_bit])
        for position, gate in enumerate(spec['early']):
            left, right = Cubic.QUADRATIC_GATES[gate]
            view, undo = Cubic._view_pair(builder, list(source), left, right)
            if position == 6:
                builder.ccx(view[0], view[1], held_bit)
            else:
                builder.init_and(view[0], view[1], temporary[position])
            apply_inplace_linear(builder, view, undo)
        wires = km.array([*source, *temporary])
        apply_inplace_linear(builder, wires, spec['initial_rows'])
        norm2, retained = temporary[:2], temporary[2:]
        weight = sum(((row >> P4B_mod.LAST_QUADRATIC) & 1) << j for j, row in enumerate(spec['quadratic_rows']))
        P4B_mod.xor_parity_product(builder, retained, km.array([*source, *norm2]), *spec['final_controls'], weight)
        signals = km.array([*source, *retained])
        for left, right, w_m, constant in spec['norm_terms']:
            P4B_mod.xor_parity_product(builder, signals, norm2, left, right, w_m, constant)
        apply_inplace_linear(builder, retained, spec['cache_rows'])
        for target, beta, constant in ((retained[2], 20, True), (retained[3], 61, False)):
            for j, q in enumerate(source):
                if beta >> j & 1:
                    builder.cx(q, target)
            if constant:
                builder.x(target)
        assert retained[4] == held_bit

        masks = builder.alloc_bits(7)
        builder.hmr(held_bit, masks[6])
        # held_bit is now clean |0> while norm2 holds the exact 2-bit GF(4) cubic norm of original nu!
        on_norm2_ready(builder, norm2, held_bit)

        builder.cx(retained[1], held_bit)
        builder.cx(retained[3], held_bit)
        for j, q in enumerate(source):
            if 61 >> j & 1:
                builder.cx(q, held_bit)

        info_c = Cubic.cubic_data()
        apply_inplace_linear(builder, source, info_c['to_cubic'])
        for j in range(3):
            first, second = source[2 * j], source[2 * j + 1]
            builder.cx(norm2[0], norm2[1])
            builder.ccx(norm2[1], second, first)
            builder.cx(norm2[0], norm2[1])
            builder.ccx(norm2[1], first, second)
            builder.ccx(norm2[0], second, first)
        apply_inplace_linear(builder, source, rows_from_columns(info_c['columns']))

        builder.hmr(norm2, masks[:2])
        caches = retained[:4]
        for j, (left, right) in enumerate(((1, 4), (2, 8), (3, 12))):
            w_m = sum(((form >> (15 + j)) & 1) << bit for bit, form in enumerate(Cubic.NORM_OUTPUTS))
            P4B_mod.xor_parity_product(builder, caches, masks[:2], left, right, w_m, measured=True)
        builder.hmr(caches, masks[2:6])
        builder.free(clean)
        assert builder.num_allocated_qubits == before
        return P4B_mod.QuadraticDebt(id(builder), tuple(source), masks, spec['phase_anfs'], spec['phase_truth_tables'])

    def closing_d69h(b, N, D, P, slot, spec, record):
        if id(b) in D62_mod._DISABLED_D62_BUILDER_IDS:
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
        held = b.alloc_qubits(1)
        b.cx(nu[PRESERVED_BIT], held[0])

        def _on_norm2_ready(b_, norm2, flag_wire):
            b_.x(norm2)
            b_.init_and(norm2[0], norm2[1], flag_wire)
            if fdata[0] == 'rank2':
                _, to_basis, from_basis, mask_to_lambda_cols = fdata
                apply_inplace_linear(b_, S.flat(N), to_basis)
                coeff12 = b_.alloc_bits(12)
                b_.bit_store(coeff12, False)
                xor_linear(b_, old_product_mask, coeff12, mask_to_lambda_cols)
                for bit_k in range(12):
                    b_.ccz(coeff12[bit_k], flag_wire, N[0][bit_k])
                b_.free(coeff12)
                b_.ccx(flag_wire, N[0], N[1])
                apply_inplace_linear(b_, S.flat(N), from_basis)
            else:
                assert fdata[0] == 'r2_hmr'
                _, scale_xor1_cols, _, opm_to_n1new_cols = fdata
                columns = tuple(c ^ (1 << j) for j, c in enumerate(scale_xor1_cols))
                P4D_mod.Linear.controlled_linear(b_, flag_wire, N[1], columns)
                coeff = b_.alloc_bits(12)
                b_.bit_store(coeff, False)
                xor_linear(b_, old_product_mask, coeff, opm_to_n1new_cols)
                for j in range(12):
                    b_.ccz(coeff[j], flag_wire, N[1][j])
                b_.free(coeff)
            m_flag = b_.alloc_bits(1)
            b_.hmr(flag_wire, m_flag)
            b_.cx(prefix_mask, m_flag)
            b_.free(prefix_mask)
            b_.ccz(m_flag[0], norm2[0], norm2[1])
            b_.free(m_flag)
            b_.x(norm2)

        debt = _inverse_six_loaned_with_zero_hook(b, nu, held[0], _on_norm2_ready)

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
        inverse_for_graph = nu

        nu = b.alloc_qubits(6)
        b.cx(held[0], nu[PRESERVED_BIT])
        accumulate_product(b, norm[:6], norm[6:], nu, projected14)
        a_columns, b_columns = norm_columns(6, info12['delta'])
        xor_linear(b, norm[:6], nu, tuple(col & ~(1 << PRESERVED_BIT) for col in a_columns))
        xor_linear(b, norm[6:], nu, tuple(col & ~(1 << PRESERVED_BIT) for col in b_columns))
        P4B_mod.repay_quadratic_debt(b, nu, debt)
        b.cx(nu[PRESERVED_BIT], held[0])
        b.free(held)

        mask_mu = b.alloc_bits(6)
        _repay_graph_69(b, nu, inverse_for_graph, mask_mu)
        phase_inverse_six(b, nu, mask_mu)
        b.free(mask_mu)
        for q, mB in zip(quarters, masks_B):
            phase_product(b, q, nu, mB, terms6)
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

    return closing_d69h


def install_69h(env):
    """Scoped runtime context manager installing `closing_d69h` on `key.synthesis_closing` (superseding P4D)."""
    from contextlib import contextmanager
    from functools import update_wrapper
    from types import FunctionType
    import reopen_late_pair_padding as Pad
    import reopen_padding_norm_phase as PadPhase

    key = env.key
    D62 = env.merge_modules['62']
    P4B = env.merge_modules['P4B']
    P4D = env.merge_modules['69H_P4D_HELPER']
    ArMod = key.P.Base.Synthesis.Arithmetic
    original = key.synthesis_closing
    protected_pad_closing = Pad.closing
    private_closing = make_d69h_padded_closing(P4B, P4D, D62, Pad, PadPhase, ArMod, protected_pad_closing)

    @contextmanager
    def ctx():
        events = []

        class PaddingFacade69H:
            def __getattr__(self, name):
                return getattr(Pad, name)

            def closing(self, b, N, D, P, slot, spec, record):
                assert spec is key.SPEC and slot in range(18, 33, 2)
                assert Pad.closing is protected_pad_closing
                before = b.num_allocated_qubits
                before_T = getattr(b, 'T', None)
                res = private_closing(b, N, D, P, slot, spec, record)
                assert record.pair_record.closed and getattr(record, PadPhase.DEBT) is None
                assert b.num_allocated_qubits == before
                row = dict(slot=slot, r=len(N), entry_live_Q=before, returned_live_Q=b.num_allocated_qubits)
                if before_T is not None:
                    row['raw_T'] = b.T - before_T
                    if slot == 32:
                        assert row['raw_T'] == 435, f"Expected 435 raw T on slot 32, got {row['raw_T']}"
                events.append(row)
                return res

        namespace = dict(original.__globals__)
        namespace['Padding'] = PaddingFacade69H()
        replacement = FunctionType(original.__code__, namespace, original.__name__, original.__defaults__, original.__closure__)
        replacement.__kwdefaults__ = original.__kwdefaults__
        update_wrapper(replacement, original)
        key.synthesis_closing = replacement
        try:
            yield dict(status='RUNNING_69H', calls=events)
        finally:
            assert key.synthesis_closing is replacement
            assert Pad.closing is protected_pad_closing
            key.synthesis_closing = original
        assert len(events) == 8 and sorted(r['slot'] for r in events) == list(range(18, 33, 2))

    return ctx()



# ============================================================================
# 5. Part 69I: Coupled 20-T Cubic GF(64) Inverse + 1-Bit Held Norm in `66A`
#    (`phase_affine_quotient`, 15 calls: 231 -> 230 T = -15 raw/post/mean T!)
# ============================================================================
def make_d69i_phase_affine_quotient(ArMod, P4B_mod, event_sink=None):
    """Build 230-T `phase_affine_quotient_69i` (`-1` T/call x `15` calls = `-15` T over `66A`, peak `Q = 890`)."""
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
    PRESERVED_BIT = P4B_mod.PRESERVED_BIT
    assert PRESERVED_BIT == 4
    projected14 = tuple(
        (a, b_m, output & ~(1 << PRESERVED_BIT))
        for a, b_m, output in terms6
        if output & ~(1 << PRESERVED_BIT)
    )
    assert len(projected14) == 14
    lc6, rc6 = norm_columns(6, delta12)
    lc6_proj = tuple(col & ~(1 << PRESERVED_BIT) for col in lc6)
    rc6_proj = tuple(col & ~(1 << PRESERVED_BIT) for col in rc6)
    F6 = km.GF2Field(6)

    def mask_rows_69i(delta, epoch_idx, component, weight6):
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

    def phase_affine_quotient_69i(builder, source, targets=(), constant_mask=None,
                                  delta=ArMod.DEFAULT_DELTA, *, norm_mask12=None):
        assert len(source) == 24
        targets = tuple(targets)
        assert targets or constant_mask is not None or norm_mask12 is not None
        words = [word for word, _ in targets]
        all_wires = [*source, *(wire for word in words for wire in word)]
        assert len(set(all_wires)) == len(all_wires)
        resident = builder.num_allocated_qubits
        assert resident <= 865, f'69I requires resident_Q <= 865, got {resident}'
        t_before = getattr(builder, 'T', None)

        nu = init_norm(builder, source[:12], source[12:], delta)
        apply_inplace_linear(builder, nu, to_t12)
        L, R_half = nu[:6], nu[6:]

        sigma = init_norm(builder, L, R_half, delta12)
        q_held = builder.alloc_qubits(1)
        builder.cx(sigma[PRESERVED_BIT], q_held[0])
        debt = P4B_mod.inverse_six_deferred_loaned_bit4(builder, sigma, q_held[0])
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
                        rows24 = mask_rows_69i(delta, epoch_idx, component, weight6)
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

        sigma2 = builder.alloc_qubits(6)
        builder.cx(q_held[0], sigma2[PRESERVED_BIT])
        accumulate_product(builder, L, R_half, sigma2, projected14)
        xor_linear(builder, L, sigma2, lc6_proj)
        xor_linear(builder, R_half, sigma2, rc6_proj)
        P4B_mod.repay_quadratic_debt(builder, sigma2, debt)
        builder.cx(sigma2[PRESERVED_BIT], q_held[0])
        builder.free(q_held)

        mask_mu = builder.alloc_bits(6)
        _repay_graph_69(builder, sigma2, mu, mask_mu)
        phase_inverse_six(builder, sigma2, mask_mu)
        builder.free(mask_mu)
        erase_norm(builder, L, R_half, sigma2, delta12)
        builder.free(sigma2)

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
                saving_vs_affine135_T=22,
                saving_vs_stock261_T=31,
                mode='69I_coupled230',
            ))

    return phase_affine_quotient_69i


# ============================================================================
# 6. Part 69J: Complete Certified Asymmetric Elliptic `pair_query` Tensors (-66 T vs P4BS)
# ============================================================================
def install_69j_elliptic(key, json_path):
    """Scoped runtime context manager installing all 11 remaining 576-basis-pair certified
    `183`-T public elliptic `pair_query` tensors (`q in {269, 614, 939, 965, 1676, 2207, 2973, 3017, 3785, 3851, 4078}`),
    saving `-66` raw/post/mean Toffolis over `P4BS` (`0` extra qubits).
    """
    from contextlib import contextmanager
    import json
    from pathlib import Path

    @contextmanager
    def ctx():
        partial = key.P
        data = json.loads(Path(json_path).read_text())
        orbit = partial.Orbit
        tables = {}
        expected = {}
        for q_s, raw_terms in data['tables'].items():
            q = int(q_s)
            exp_c = int(data['expected_calls'][q_s])
            terms = tuple((int(l), int(r), int(o)) for l, r, o in raw_terms)
            alpha = 1 ^ partial.F.invert(q)
            for i in range(24):
                h = 1 << i
                upper = orbit.mul(alpha, h) ^ orbit.U.conjugate(h)
                for j in range(24):
                    n = 1 << j
                    gold = orbit.mul(h, n) ^ (orbit.mul(upper, orbit.mul(n, n)) << 24)
                    assert orbit.E.value(terms, h, n) == gold
            tables[q] = terms
            expected[q] = exp_c

        old = partial.tensor
        counts = dict.fromkeys(tables, 0)

        def choose(h):
            q = partial.F.invert(h) if h else None
            if q not in tables:
                return old(h)
            counts[q] += 1
            return tables[q]

        partial.tensor = choose
        try:
            saved_t = sum((186 - len(tables[q])) * expected[q] for q in tables)
            rec = dict(status='RUNNING_69J', calls=counts, terms={q: len(tables[q]) for q in tables}, saved_T=saved_t)
            yield rec
            assert counts == expected, (counts, expected)
            rec['status'] = 'PASS_69J_ELLIPTIC_QUERY'
        finally:
            assert partial.tensor is choose
            partial.tensor = old

    return ctx()

