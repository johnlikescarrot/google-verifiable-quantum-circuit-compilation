# Norm-preserving GF(2^24) nested-norm closing (patch for gf24_nested_norm.emit_closing in Syed Asad Ali's v12/v13 DQI builder).
# Written by a second AI agent working for our team; exec'd by make_micro.py with the builder's imports. Apache-2.0.
def emit_closing_norm_preserving(builder, source, value, record):
    assert id(builder) == record.builder_id and not record.closed
    assert len(source) == len(value) == 24
    if record.guarded:
        return _orig_a24_emit_closing(builder, source, value, record)
    delta = record.delta
    info12 = quadratic_basis(12)
    info6 = quadratic_basis(6)

    # 1. 24-bit adjoint product: value <- conj(source) * value = N * v_orig (99 T, 24 helpers)
    temporary = builder.alloc_qubits(24)
    builder.cx(source[12:], source[:12])
    A24.product(builder, source, value, temporary, delta, record.tensor)
    builder.cx(source[12:], source[:12])
    builder.swap(value, temporary)
    old_product_mask = builder.alloc_bits(24)
    builder.hmr(temporary, old_product_mask)
    builder.free(temporary)

    # 2. Compute 12-bit norm N = N_12(source) (42 T, 12 helpers)
    norm = init_norm(builder, source[:12], source[12:], delta)

    # 3. Conjugate norm in tower basis to N_bar (0 T) and multiply value halves by N_bar (84 T, 12+12=24 helpers)
    # Now value holds U = N_bar * (N * v_orig) = C * v_orig, where C = N_6(N) in GF(2^6).
    apply_inplace_linear(builder, norm, info12['to_tower'])
    builder.cx(norm[6:], norm[:6])
    apply_inplace_linear(builder, norm, info12['from_tower'])

    temporary = builder.alloc_qubits(12)
    scaled_masks = []
    for half in (value[:12], value[12:]):
        xor_product(builder, half, norm, temporary)
        builder.swap(half, temporary)
        mask = builder.alloc_bits(12)
        builder.hmr(temporary, mask)
        scaled_masks.append(mask)
    builder.free(temporary)

    # 4. Un-conjugate norm back to N in tower basis (0 T)
    apply_inplace_linear(builder, norm, info12['to_tower'])
    builder.cx(norm[6:], norm[:6])

    # 5. Compute 6-bit child norm C = N_6(N) (15 T) and invert to C^{-1} (21 T, peak 12+6+6=24 helpers)
    child = init_norm(builder, norm[:6], norm[6:], info12['delta'])
    child_masks = Prior.inverse_six_deferred(builder, child)
    Prior.repay_norm_entry(builder, norm[:6], norm[6:], info12['delta'], child_masks)

    # 6. Multiply all 4 6-bit quarters of value (in tower basis) by child = C^{-1} (4 * 15 = 60 T, peak 12+6+6=24 helpers)
    temp6 = builder.alloc_qubits(6)
    q_masks = []
    for half in (value[:12], value[12:]):
        apply_inplace_linear(builder, half, info12['to_tower'])
        for q in (half[:6], half[6:]):
            xor_product(builder, q, child, temp6)
            builder.swap(q, temp6)
            mask = builder.alloc_bits(6)
            builder.hmr(temp6, mask)
            q_masks.append(mask)
        apply_inplace_linear(builder, half, info12['from_tower'])
    builder.free(temp6)

    # 7. Measure child = C^{-1} in 6-bit tower basis and free child (0 T)
    apply_inplace_linear(builder, child, info6['to_tower'])
    child_mask = builder.alloc_bits(6)
    builder.hmr(child, child_mask)
    builder.free(child)

    # 8. Recompute 6-bit C = N_6(N) (15 T, 12+6=18 helpers), pay child_mask (4 T static, 3.9375 T exec),
    # and pay the 4 quarter masks q_masks (dot(q_mask, C * v_{orig,q})) at 0 T.
    c_norm = init_norm(builder, norm[:6], norm[6:], info12['delta'])
    Narrow.phase_inverse_six(builder, c_norm, child_mask)
    builder.free(child_mask)
    idx = 0
    for half in (value[:12], value[12:]):
        apply_inplace_linear(builder, half, info12['to_tower'])
        for q in (half[:6], half[6:]):
            phase_product(builder, q, c_norm, q_masks[idx], kernel(6))
            builder.free(q_masks[idx])
            idx += 1
        apply_inplace_linear(builder, half, info12['from_tower'])
    erase_norm(builder, norm[:6], norm[6:], c_norm, info12['delta'])
    builder.free(c_norm)

    # 9. Switch norm back to polynomial basis (0 T), pay scaled_masks (dot(scaled_mask, N * v_orig)) at 0 T,
    # and erase norm against source (0 T).
    apply_inplace_linear(builder, norm, info12['from_tower'])
    for half, mask in zip((value[:12], value[12:]), scaled_masks):
        phase_product(builder, half, norm, mask, kernel(12))
        builder.free(mask)
    erase_norm(builder, source[:12], source[12:], norm, delta)
    builder.free(norm)

    # 10. Pay old_target_mask and old_product_mask (0 T)
    builder.cz(record.old_target_mask, value)
    builder.free(record.old_target_mask)
    phase_product(builder, source, value, old_product_mask, record.tensor)
    builder.free(old_product_mask)
    record.closed = True

