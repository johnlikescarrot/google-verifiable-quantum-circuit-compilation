# Copyright 2026 Syed Asad Ali. SPDX-License-Identifier: Apache-2.0.
# Credits: Opus and Astra.
"""COMPOSER patch COEF12D12 (Q46 line, NO-PACK body): BOTH coefficient forwards at cap 46, one extra Toffoli each.

Same construction as patch_coef2_d12.py (below), applied to the first call too (CALLS = (1, 2)): with the h0 pack removed
(first loader at work cap 20) the FIRST coefficient forward also needs one wire more than cap 46 gives. H4 = D12 xor H3 xor
D11*H3 is the pinned H4 plan itself (slope_h3_h4_retirement_v3.json: inputs D11, D12, H3; linear D12+H3; edge D11*H3),
so the relation holds in both calls by construction. Use INSTEAD of patch_coef2_d12.py, after patch_coefdisp.py.

Original description of the second-call construction:

Measured on the full domain (tools/audit_quadmap.py on the Q46 study build agents/width2/it75/m.kmx, every 8 ops
over the whole block, agents/composer/qmap_coef2_it75.json): from the moment H4 is prepared until the five rows end,
    D[12] = H[3] xor H[4] xor H[3]*D[11]        (one product; H4 = prepare_H4(D[11], D[12], H3)).
The rows only add into D[:7] and read S = [v8] + H, so D[12] is idle there. At cap 46 the rows AND the overflow step
each need one wire more than is free (a true --Q 46 build fails in forward_add_disposable -> _compute_carry with 46
allocated, first in the rows, then in the overflow). So, for the second call only and only when the cap is <= 46:
  1. D[12] is retired by HMR right before the rows (its sign is kept in a classical bit s);
  2. after the rows, the H4 wire is turned into D[12] IN PLACE: CX H3, CCX(H3, D11)  (1 Toffoli), and Z on it
     conditioned on s pays the HMR sign (divider history-restore pattern). H4 no longer exists as a wire, so the
     overflow step (wrap added into D[7:13]) runs with one wire fewer live;
  3. the later erase_high_H skips H4 (it was never measured: nothing to pay) and erases H3 exactly as before.
Net +1 Toffoli (the CCX of step 2; H4's own erase was a free HMR before). Everything else is COEFDISP
(agents/prodcoef/patch_coefdisp.py, copied below unchanged); the first call and every call at cap >= 47 emit exactly
the COEFDISP gates. List this patch AFTER patch_coefdisp.py (replaces baseline.coefficient_forward and wraps
baseline.erase_high_H). The exact full-domain prover decides correctness.
"""

CALLS = (1, 2)
STATE = dict(calls=0, retired=0, h4_gone=False)


def make(baseline):
    km = baseline.km

    def forward_add_disposable(arithmetic, builder, source, target, *, carry_in, erase_input):
        assert isinstance(carry_in, km.q) and callable(erase_input)
        a, b, preserve = arithmetic._inputs(source, target, carry_in, False)
        width = len(b); debts = {}; released = False
        assert preserve is None
        if not width:
            return arithmetic.CarryDebt(debts, width), False
        if width == 1:
            builder.cx(a[0], b[0]); builder.cx(carry_in, b[0])
            return arithmetic.CarryDebt(debts, width), False

        def measure(carry, position):
            if carry is False:
                return
            outcome = builder.alloc_bits(1)[0]; builder.hmr(carry, outcome); builder.free(carry)
            debts[position] = outcome

        carry = carry_in
        for index, (aa, bb) in enumerate(zip(a[:-2], b[:-2])):
            frame = arithmetic._compute_carry(builder, aa, bb, carry, preserve=preserve)
            arithmetic._sum_keep_carry(builder, frame)
            if index == 0:
                assert frame.incoming == carry_in and frame.outgoing is not False and frame.outgoing != carry_in
                erase_input(carry_in); released = True
            if index:
                measure(carry, index)
            carry = frame.outgoing
        arithmetic._finish_top(builder, a, b, carry, preserve)
        if width > 2:
            measure(carry, width - 2)
        return arithmetic.CarryDebt(debts, width), released

    def overflow_forward_disposable(builder, residual, source, target, token):
        if token.saved_bit is None:
            return
        assert not token.plan.signed_source
        sigma = residual[token.plan.last - 1]; top = target[token.window - 1]; saved = token.saved_bit
        builder.cx(sigma, saved); builder.cx(sigma, top); builder.x(top)
        wrap = builder.alloc_qubits(1)[0]; builder.ccx(saved, top, wrap)
        high = target[token.window:]
        for wire in high:
            builder.cx(sigma, wire)

        def erase_wrap(value):
            builder.del_and(saved, top, value); builder.free(value)

        token.overflow_debt, released = forward_add_disposable(baseline.ar, builder, [], high,
                                                               carry_in=wrap, erase_input=erase_wrap)
        for wire in high:
            builder.cx(sigma, wire)
        if not released:
            erase_wrap(wrap)
        builder.x(top); builder.cx(sigma, top); builder.cx(sigma, saved)

    def coefficient_forward(builder, v, D, H):
        STATE['calls'] += 1
        retire = STATE['calls'] in CALLS and builder.max_qubits <= 46
        if retire:
            assert len(D) == 13 and len(H) == 5
            d12 = D[12]
            sign = builder.alloc_bits(1)[0]; builder.hmr(d12, sign); builder.free(d12)
            D[12] = None
        S = [v[8]] + list(H); snapshot = builder.alloc_qubits(1)[0]; builder.cx(D[6], snapshot)
        token = baseline.ar.DeferredBoundedToken(baseline.SimpleNamespace(last=5, signed_source=False), snapshot, 7, [])
        for i in range(5):
            k = 4 - i; carry = baseline._coefficient_carry(builder, S, v[i], k)
            for q in D[:7]:
                builder.cx(v[i], q)
            debt, released = forward_add_disposable(
                baseline.ar, builder, S[k + 1:], D[:7], carry_in=carry,
                erase_input=lambda value, i=i, k=k: baseline._clear_coefficient_carry(builder, S, v[i], k, value))
            token.row_debts.append(debt)
            for q in D[:7]:
                builder.cx(v[i], q)
            if not released:
                baseline._clear_coefficient_carry(builder, S, v[i], k, carry)
        if retire:
            w = H[4]
            builder.cx(H[3], w); builder.ccx(H[3], D[11], w)
            builder.push_condition(sign); builder.z(w); builder.pop_condition(); builder.free(sign)
            D[12] = w; H[4] = None
            STATE['retired'] += 1; STATE['h4_gone'] = True
        overflow_forward_disposable(builder, v[:5], S, D, token)
        return token
    return coefficient_forward


def apply(ctx):
    STATE['calls'] = 0; STATE['retired'] = 0; STATE['h4_gone'] = False
    bl = ctx.baseline
    bl.coefficient_forward = make(bl)
    original_erase = bl.erase_high_H

    def erase_high_H(builder, v, D, H, *, initial=False):
        if STATE['h4_gone']:
            assert not initial and H[4] is None
            STATE['h4_gone'] = False
            variables = [D[i] for i in (9, 10, 11, 12)] + [H[2], v[10]]
            bl._erase(builder, H[3], variables, bl.H3_CURRENT)
            return list(H[:3])
        return original_erase(builder, v, D, H, initial=initial)
    bl.erase_high_H = erase_high_H
