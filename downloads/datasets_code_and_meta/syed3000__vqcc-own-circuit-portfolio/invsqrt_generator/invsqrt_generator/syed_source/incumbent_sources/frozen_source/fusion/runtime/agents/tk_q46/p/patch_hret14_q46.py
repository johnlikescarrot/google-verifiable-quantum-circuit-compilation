# Copyright 2026 Syed Asad Ali. SPDX-License-Identifier: Apache-2.0. Credits: Opus and Astra.
"""COPY by agent width of agents/divider/patches/patch_hret14.py for Q47: cap assert >= 47 and the relaxed top12 kernel
copy (src/top12_kernel_relaxed.py: (3,4,5) at cap 48 exactly as before, (4,4,4) final-row partition at cap 47).

Divider patch HRET: retire history signs 13..K after the phase endpoint, rebuild each one right before its
inverse row from root bits and the next sign (token.u[-1]); history12 retirement as in AR004.

Replaces only ctx.old.divider.cleanup_divider. Forward, endpoint and phase are unchanged.
Each retired sign is X-measured; its outcome is paid by a conditional Z on the rebuilt value. Helpers are
products of affine forms (one AND each) erased by HMR + quadratic phase; decoders are quadratic plans.
Formulas found by an exact don't-care search on all 3,133,452 inputs (scripts/mc_search.py, two_helper.py).
"""
import sys
import importlib.util
from pathlib import Path


def _relaxed_top12():
    """agent width: top12_kernel copy whose 48-only asserts accept 47 and whose final-row partition is (4,4,4) at 47."""
    name = 'width_top12_kernel_relaxed'
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, Path('/Users/asad.ali/codex quantum/fusion3_reduced_anchor/reference_build/incumbent_sources/frozen_source/fusion/runtime/agents/width/src/top12_kernel_relaxed.py'))
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]

# parents: list of ('v', i) or ('next',) ; helpers: polynomials over parents ; decoder over parents + helpers
FORMULAS = {
    13: dict(parents=[('v', 8), ('v', 9), ('v', 10), ('v', 11), ('next',)],
             helpers=[dict(width=5, constant=0, linear=2, edges=[(0, 1), (0, 2), (1, 2), (1, 3), (2, 3)])],
             decoder=dict(width=6, constant=0, linear=46, edges=[(1, 3), (1, 5), (3, 4), (4, 5)]), ands=2),
    14: dict(parents=[('v', 7), ('v', 8), ('v', 9), ('v', 10), ('v', 11), ('next',)],
             helpers=[dict(width=6, constant=0, linear=0, edges=[(1, 3)]),
                      dict(width=6, constant=0, linear=16, edges=[(0, 1), (0, 2), (0, 4), (1, 4), (1, 5), (2, 4), (2, 5), (4, 5)])],
             decoder=dict(width=8, constant=0, linear=186, edges=[(0, 2), (0, 3), (0, 4), (0, 5), (0, 7), (1, 2), (1, 4), (1, 6), (2, 3), (2, 4), (2, 5), (2, 6), (2, 7), (3, 4), (3, 5), (3, 6), (4, 5), (4, 7), (5, 7), (6, 7)]), ands=4),
}
RETIRE = (13, 14)


def _plan(d, p):
    return d.cb.factor_polynomial(p['width'], bool(p['constant']), p['linear'], set(map(tuple, p['edges'])))


def restore(d, b, token, k, outcome):
    f = FORMULAS[k]; v = token.v
    variables = [v[x[1]] if x[0] == 'v' else token.u[-1] for x in f['parents']]
    hplans = [_plan(d, h) for h in f['helpers']]
    dplan = _plan(d, f['decoder'])
    assert sum(p.and_count for p in hplans) + dplan.and_count == f['ands'], (k, [p.and_count for p in hplans], dplan.and_count)
    helpers = []
    for p in hplans:
        g = b.alloc_qubits(1)[0]; d.cb.emit_xor(b, variables, g, p); helpers.append(g)
    s = b.alloc_qubits(1)[0]
    d.cb.emit_xor(b, variables + helpers, s, dplan)
    b.push_condition(outcome); b.z(s); b.pop_condition(); b.free(outcome)
    for g, p in reversed(list(zip(helpers, hplans))):
        d._erase(b, g, variables, p)
    token.history[k] = s
    initial = list(token.initial_u); initial[25 - k] = s; token.initial_u = tuple(initial)
    return s


def cleanup_divider(d, b, token):
    base = _relaxed_top12()
    assert b.max_qubits >= 46 and b.num_allocated_qubits == 43
    assert not token.consumed and len(token.rows) == 24
    assert sorted(token.history) == list(range(12, 25))
    token.consumed = True; v = token.v
    old_sign = token.history.pop(12); next_sign = token.history[13]
    outcome = b.alloc_bits(1)[0]; b.hmr(old_sign, outcome); b.free(old_sign)
    b.push_condition(outcome); b.z(v[11]); b.z(v[10]); b.cz(v[10], next_sign); b.pop_condition()
    b.free(outcome)
    outcomes = {}
    for k in RETIRE:
        w = token.history.pop(k); o = b.alloc_bits(1)[0]; b.hmr(w, o); b.free(w); outcomes[k] = o
    data = 42 - len(RETIRE)
    assert b.num_allocated_qubits == data
    for j, k, debt in reversed(token.rows):
        if j in outcomes:
            restore(d, b, token, j, outcomes.pop(j)); data += 1
            assert b.num_allocated_qubits == data
        if j == 12:
            assert not token.history and not outcomes
            rebuilt = b.alloc_qubits(1)[0]
            b.cx(v[11], rebuilt); b.cx(v[10], rebuilt); b.ccx(v[10], token.u[-1], rebuilt)
            token.history[12] = rebuilt
            initial = list(token.initial_u); assert initial[13] == old_sign
            initial[13] = rebuilt; token.initial_u = tuple(initial)
            result = base.last_feed_and_initial(d, b, token, debt)
            assert all(x.consumed and not x.measurements for _, _, x in token.rows)
            return result
        u = token.u
        if j <= 24:
            low = u[0]; target = u[1:]; sign = token.history[j]; cur = token.P[23 - j] if j < 24 else None
            carry = d._feed_carry(b, v, low, cur, sign)
            d._frame(b, sign, target); d._leading_offset(b, target, inverse=True)
            released = d.inverse_add(b, v[1:], target, debt, carry_in=carry, dirty_wires=d._dirty(token),
                                     carry_lifecycle=(lambda value: d._feed_erase(b, value, v, low, cur, sign),
                                                      lambda: d._feed_carry(b, v, low, cur, sign)))
            d._frame(b, sign, target)
            if not released:
                d._feed_erase(b, carry, v, low, cur, sign)
            if cur is not None: b.cx(cur, low)
            b.cx(sign, low); b.cx(v[0], low)
            token.P[24 - j] = low; token.u = target + [sign]; del token.history[j]
        else:
            b.cx(v[0], u[0]); sign = u[0]; target = u[k + 1:]
            d._frame(b, sign, target); d._leading_offset(b, target, inverse=True)
            d.inverse_add(b, v[k + 1:], target, debt, carry_in=v[k], dirty_wires=d._dirty(token))
            d._frame(b, sign, target); token.u = u[1:] + u[:1]
        assert debt.consumed and not debt.measurements and b.num_allocated_qubits == data, (j, b.num_allocated_qubits)
    raise AssertionError('The final feed was not reached')


def apply(ctx):
    divider = ctx.old.divider
    def bound(b, token):
        return cleanup_divider(divider, b, token)
    divider.cleanup_divider = bound
