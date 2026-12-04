#!/usr/bin/env python3
"""Kickmix prototype for one quotient-packed EEA transition and its inverse.

The circuit is specialized to a degree profile. It is a component experiment,
not a degree-controlled conversion kernel.
"""
import json
import random
import sys
import time
from pathlib import Path

import numpy as np
import kickmix as km

OUT = Path('/home/user/work/out')
SRC = Path('/home/user/work/bundle/dqi_kernel/bundle/public_source/lean_v3_source/parent/parent/parent/parent/packet/blocks/dqi/carry-q26-892/source/playbook/kit/decoder')
sys.path.insert(0, str(OUT))
sys.path.insert(0, str(SRC / 'exp/arithmetic'))
sys.modules['circ'] = km
import field as ar
import division as ardiv
from dqi_direct_map_pivot_screen import split_b
from dqi_reciprocal_bank34_rank_profile import reciprocal

W = 12
D = 35
N = D - 1
STEPS = 128


def trim(p):
    p = list(p)
    while len(p) > 1 and p[-1] == 0:
        p.pop()
    return p


def padd(a, b):
    z = [0] * max(len(a), len(b))
    for i, x in enumerate(a):
        z[i] ^= x
    for i, x in enumerate(b):
        z[i] ^= x
    return trim(z)


def pdiv(f, a, b):
    a = trim(a)
    b = trim(b)
    q = [0] * max(1, len(a) - len(b) + 1)
    inv = f.invert(b[-1]) if b[-1] else 0
    while a != [0] and len(a) >= len(b):
        s = len(a) - len(b)
        q[s] = f.mul(a[-1], inv)
        for j, bj in enumerate(b):
            a[s + j] ^= f.mul(q[s], bj)
        a = trim(a)
    return trim(q), trim(a)


def pad(poly):
    return list(poly) + [0] * (D - len(poly))


def swap_word(b, x, y):
    for k in range(W):
        b.swap(x[k], y[k])


def swap_poly(b, x, y):
    for a, c in zip(x, y):
        swap_word(b, a, c)


def erase_mixed_sum(b, target, linear_source, product_terms):
    """HMR erase target = linear_source XOR sum(x_i*y_i), with phase repair."""
    mask = b.alloc_bits(W)
    b.hmr(target, mask)
    ar.phase_linear(b, linear_source, mask, [1 << i for i in range(W)])
    for x, y in product_terms:
        ar.phase_product(b, x, y, mask)
    b.free(mask)
    b.free(target)


def eea_first_two(R, f):
    r0 = [0] * (N + 1)
    r0[N] = 1
    r1 = trim(R[:])
    t0, t1 = [0], [1]
    states = []
    for step in range(40):
        if r1 == [0]:
            return states
        a, b, v = len(r0) - 1, len(r1) - 1, len(t1) - 1
        q, rem = pdiv(f, r0, r1)
        t2 = padd(t0, [0])
        prod = [0] * (len(q) + len(t1) - 1)
        for i, qi in enumerate(q):
            for j, tj in enumerate(t1):
                prod[i + j] ^= f.mul(qi, tj)
        t2 = padd(t2, prod)
        states.append(({'a': a, 'b': b, 'v': v, 'L': max(1, a - b + 1)},
                       [pad(r0), pad(r1), pad(t0), pad(t1)],
                       [pad(r1), pad(rem), pad(t1), pad(t2)]))
        r0, r1, t0, t1 = r1, rem, t1, t2
        if b <= D // 2:
            break
    return states


def x35_plus1_state(f):
    B = [1] + [0] * (D - 1)
    R = trim(reciprocal(f, B, D)[:N])
    r0 = [0] * (N + 1)
    r0[N] = 1
    q, rem = pdiv(f, r0, R)
    t2 = pad(q)
    profile = {'a': N, 'b': len(R) - 1, 'v': 0, 'L': N - (len(R) - 1) + 1}
    assert profile == {'a': 34, 'b': 17, 'v': 0, 'L': 18}
    before = [pad(r0), pad(R), pad([0]), pad([1])]
    after = [pad(R), pad(rem), pad([1]), t2]
    return profile, [(profile, before, after, B)]


def rare_triangular_state(seed=91, tries=512):
    f = km.GF2Field(W)
    rng = random.Random(seed)
    wanted = (19, 17, 15, 3)
    for _ in range(tries):
        _, B = split_b(f, D, W, rng)
        R = reciprocal(f, B, D)[:N]
        for profile, before, after in eea_first_two(R, f):
            key = tuple(profile[k] for k in ('a', 'b', 'v', 'L'))
            if key == wanted:
                return profile, [(profile, before, after, B)]
    raise RuntimeError(f'profile {wanted} not found in {tries} split inputs')


def collect_samples(seed=20261109, tries=2048):
    f = km.GF2Field(W)
    rng = random.Random(seed)
    rows = []
    for _ in range(tries):
        _, B = split_b(f, D, W, rng)
        R = reciprocal(f, B, D)[:N]
        states = eea_first_two(R, f)
        if len(states) > 1:
            profile, before, after = states[1]
            if profile['v'] >= 1:
                rows.append((profile, before, after, B))
    counts = {}
    for profile, *_ in rows:
        key = tuple(profile[k] for k in ('a', 'b', 'v', 'L'))
        counts[key] = counts.get(key, 0) + 1
    if not counts:
        raise RuntimeError('no second-step EEA samples')
    key, count = max(counts.items(), key=lambda kv: kv[1])
    chosen = [row for row in rows if tuple(row[0][k] for k in ('a', 'b', 'v', 'L')) == key][:STEPS]
    if len(chosen) < STEPS:
        raise RuntimeError(f'only {len(chosen)} samples for profile {key}; increase tries')
    profile = dict(zip(('a', 'b', 'v', 'L'), key))
    return f, profile, chosen, tries, count


def forward_step(b, regs, p, compact=False, remainder_capacity=None):
    r0, r1, t0, t1 = regs
    a, db, v, L = p['a'], p['b'], p['v'], p['L']
    invr = ar.inverse(b, r1[db])
    # Polynomial long division: quotient occupies the dividend's cleared high slice.
    for i in reversed(range(L)):
        q = b.alloc_qubits(W)
        ar.mul_xor(b, r0[db + i], invr, q)
        for j in range(db):
            ar.mul_xor(b, q, r1[j], r0[i + j])
        ar.erase_product(b, q, r1[db], r0[db + i])
        swap_word(b, q, r0[db + i])
        b.free(q)
    ardiv.erase_inverse_releasing(b, r1[db], invr)
    # Replace t0 by t2=t0+q*t1 while q is packed in r0's high slice.
    for i in range(L):
        for j in range(v + 1):
            ar.mul_xor(b, r0[db + i], t1[j], t0[i + j])
    # Erase packed q low-to-high from t2/t1's triangular quotient identity.
    invt = ar.inverse(b, t1[v])
    for i in range(L):
        acc = b.alloc_qubits(W)
        b.cx(t0[v + i], acc)
        terms = []
        for j in range(i + 1, L):
            k = v + i - j
            if k >= 0:
                ar.mul_xor(b, r0[db + j], t1[k], acc)
                terms.append((r0[db + j], t1[k]))
        # The predicted digit is exactly the value already in this packed
        # slot, so accumulate the product directly into that slot to clear it.
        ar.mul_xor(b, acc, invt, r0[db + i])
        erase_mixed_sum(b, acc, t0[v + i], terms)
    ardiv.erase_inverse_releasing(b, t1[v], invt)
    if compact:
        assert remainder_capacity is not None
        regs[:] = [r1, r0[:remainder_capacity], t1[:v + 1], t0[:v + L]]
    else:
        swap_poly(b, r0, r1)
        swap_poly(b, t0, t1)


def reverse_step(b, regs, p, compact=False, old_t0_capacity=None):
    r0, r1, t0, t1 = regs
    db, v, L = p['b'], p['v'], p['L']
    invt = ar.inverse(b, t0[v])
    # Divide t2 by the previous denominator, storing q above the remainder.
    for i in reversed(range(L)):
        q = b.alloc_qubits(W)
        ar.mul_xor(b, t1[v + i], invt, q)
        for j in range(v):
            ar.mul_xor(b, q, t0[j], t1[i + j])
        ar.erase_product(b, q, t0[v], t1[v + i])
        swap_word(b, q, r1[db + i])
        b.free(q)
    ardiv.erase_inverse_releasing(b, t0[v], invt)
    # Move q to the high slice of t1, which is free after division has left the
    # low-degree remainder old_t0 there. This keeps q separate from the output
    # high coefficients being reconstructed in r1.
    for i in range(L):
        swap_word(b, r1[db + i], t1[v + i])
    # Add q*r0 back into the remainder to recover the previous dividend.
    for i in range(L):
        for j in range(db + 1):
            ar.mul_xor(b, t1[v + i], r0[j], r1[i + j])
    # Erase q from its temporary high slice using the restored dividend and
    # divisor. The low-to-high order leaves all higher q digits available.
    invr = ar.inverse(b, r0[db])
    for i in range(L):
        acc = b.alloc_qubits(W)
        b.cx(r1[db + i], acc)
        terms = []
        for j in range(i + 1, L):
            k = db + i - j
            if k >= 0:
                ar.mul_xor(b, t1[v + j], r0[k], acc)
                terms.append((t1[v + j], r0[k]))
        # The predicted digit equals the digit in this packed slice.
        ar.mul_xor(b, acc, invr, t1[v + i])
        erase_mixed_sum(b, acc, r1[db + i], terms)
    ardiv.erase_inverse_releasing(b, r0[db], invr)
    if compact:
        assert old_t0_capacity is not None
        regs[:] = [r1[:p['a'] + 1], r0[:db + 1], t1[:old_t0_capacity], t0[:v + 1]]
    else:
        swap_poly(b, r0, r1)
        swap_poly(b, t0, t1)


def bits(values):
    return np.asarray([[(x >> k) & 1 for x in values] for k in range(W)], dtype=bool)


def values(word):
    arr = word
    return [sum(int(arr[k, s]) << k for k in range(W)) for s in range(arr.shape[1])]


def predicted_forward_t(profile):
    bdeg, v, L = profile['b'], profile['v'], profile['L']
    triangular = sum(min(L - 1 - i, v) for i in range(L))
    products = 2 * L + L * bdeg + L * (v + 1) + triangular
    return 42 * products + 2 * 111


def build_circuit(profile, include_reverse):
    b = km.CircuitBuilder()
    regs = [[b.alloc_qubits(W) for _ in range(D)] for _ in range(4)]
    forward_step(b, regs, profile)
    if include_reverse:
        reverse_step(b, regs, profile)
    c = b.finish_circuit()
    return c, regs


def build_compact_circuit(profile, include_reverse):
    b = km.CircuitBuilder()
    a, db, v, L = profile['a'], profile['b'], profile['v'], profile['L']
    mem = [b.alloc_qubits(W) for _ in range(72)]
    r0 = mem[:a + 1]
    r1 = mem[a + 1:a + db + 2]
    t0 = mem[a + db + 2:a + db + 2 + v + L]
    t1 = mem[a + db + 2 + v + L:]
    assert len(t1) == v + 1
    regs = [r0, r1, t0, t1]
    input_regs = [r0, r1, t0[:v], t1]
    forward_step(b, regs, profile, compact=True, remainder_capacity=db)
    if include_reverse:
        # The cleared high dividend slice is the quotient buffer on the way back.
        regs[1] = mem[:a + 1]
        reverse_step(b, regs, profile, compact=True, old_t0_capacity=v)
    c = b.finish_circuit()
    return c, input_regs, regs, mem


def run_check(f, profile, samples, include_reverse, seed):
    c, regs = build_circuit(profile, include_reverse)
    shots = len(samples)
    sim = km.Simulator(batch_size=shots, seed=seed, counting_operations=True, debug_print=False)
    sim.use_same_registers_as(c)
    # Load every coefficient bank across the shot axis.
    for reg_i in range(4):
        for word_i in range(D):
            vals_in = [row[1][reg_i][word_i] for row in samples]
            sim.write_across_shots(regs[reg_i][word_i], bits(vals_in))
    t0 = time.time()
    sim.do(c)
    elapsed = time.time() - t0
    expected = [row[1 if include_reverse else 2] for row in samples]
    got = []
    for reg_i in range(4):
        coeffs = [values(sim.read_across_shots(regs[reg_i][i])) for i in range(D)]
        got.append([[coeffs[i][s] for i in range(D)] for s in range(shots)])
    mismatches = 0
    for s in range(shots):
        target = expected[s]
        for reg_i in range(4):
            if got[reg_i][s] != target[reg_i]:
                mismatches += 1
                break
    data = {q for bank in regs for word in bank for q in word}
    anc = km.array([km.q(i) for i in range(c.num_qubits) if km.q(i) not in data])
    dirty = sim.read_across_shots(anc).any(axis=0) if len(anc) else np.zeros(shots, dtype=bool)
    phase = sim.read_phase_flipped_across_shots()
    first = None
    if mismatches:
        s = next(i for i in range(shots) if any(got[reg_i][i] != expected[i][reg_i] for reg_i in range(4)))
        diffs = []
        for reg_i in range(4):
            for wi in range(D):
                if got[reg_i][s][wi] != expected[s][reg_i][wi]:
                    diffs.append([reg_i, wi, got[reg_i][s][wi], expected[s][reg_i][wi]])
                    if len(diffs) >= 8:
                        break
            if len(diffs) >= 8:
                break
        first = {
            'shot': s,
            'first_differences_reg_index_word_actual_expected': diffs,
            'dirty_indices': [i for i in range(c.num_qubits) if km.q(i) not in data and bool(sim.read_across_shots(km.q(i))[s])][:20],
            'phase': bool(phase[s]),
        }
    toffoli = int(c.operation_statistics().num_toffoli_like)
    predicted = predicted_forward_t(profile)
    return {
        'profile': profile, 'shots': shots, 'seed': seed,
        'mode': 'forward+reverse' if include_reverse else 'forward',
        'predicted_forward_T_from_shape': predicted,
        'forward_count_matches_shape': None if include_reverse else toffoli == predicted,
        'data_state_mismatches': mismatches,
        'first_mismatch': first,
        'dirty_ancilla_shots': int(dirty.sum()), 'phase_flips': int(phase.sum()),
        'Toffoli_like': toffoli,
        'circuit_qubits': int(c.num_qubits),
        'work_qubits_above_4_full_data_banks': int(c.num_qubits - 4 * D * W),
        'sim_seconds': round(elapsed, 3),
    }


def run_compact_check(profile, samples, include_reverse, seed):
    c, input_regs, output_regs, mem = build_compact_circuit(profile, include_reverse)
    shots = len(samples)
    sim = km.Simulator(batch_size=shots, seed=seed, counting_operations=True, debug_print=False)
    sim.use_same_registers_as(c)
    for reg_i, reg in enumerate(input_regs):
        for word_i, word in enumerate(reg):
            sim.write_across_shots(word, bits([row[1][reg_i][word_i] for row in samples]))
    t0 = time.time()
    sim.do(c)
    elapsed = time.time() - t0
    expected = [row[1 if include_reverse else 2] for row in samples]
    got = []
    for reg in output_regs:
        coeffs = [values(sim.read_across_shots(word)) for word in reg]
        got.append([[coeffs[i][s] for i in range(len(coeffs))] for s in range(shots)])
    mismatches = 0
    for s in range(shots):
        for reg_i, reg in enumerate(output_regs):
            target = expected[s][reg_i]
            if got[reg_i][s] != target[:len(reg)] or any(target[len(reg):]):
                mismatches += 1
                break
    active = {q for reg in output_regs for word in reg for q in word}
    anc = km.array([km.q(i) for i in range(c.num_qubits) if km.q(i) not in active])
    dirty = sim.read_across_shots(anc).any(axis=0) if len(anc) else np.zeros(shots, dtype=bool)
    phase = sim.read_phase_flipped_across_shots()
    return {
        'profile': profile, 'shots': shots, 'seed': seed,
        'mode': 'compact forward+reverse' if include_reverse else 'compact forward',
        'memory_words': len(mem),
        'Toffoli_like': int(c.operation_statistics().num_toffoli_like),
        'work_qubits_above_70_boundary_words': int(c.num_qubits - 70 * W),
        'qubits_above_72_word_pool': int(c.num_qubits - len(mem) * W),
        'state_mismatches': int(mismatches),
        'dirty_nonoutput_qubits': int(dirty.sum()),
        'phase_flips': int(phase.sum()),
        'sim_seconds': round(elapsed, 3),
    }


def main():
    t0 = time.time()
    f, profile, samples, tries, count = collect_samples()
    results = [run_check(f, profile, samples, False, 20261109),
               run_check(f, profile, samples, True, 20261110)]
    boundary_profile, boundary_samples = x35_plus1_state(f)
    boundary = [run_check(f, boundary_profile, boundary_samples, False, 20261111),
                run_check(f, boundary_profile, boundary_samples, True, 20261112)]
    rare_profile, rare_samples = rare_triangular_state()
    rare = [run_check(f, rare_profile, rare_samples, False, 20261113),
            run_check(f, rare_profile, rare_samples, True, 20261114)]
    compact_common = [run_compact_check(profile, samples[:128], False, 20261115),
                      run_compact_check(profile, samples[:128], True, 20261116)]
    compact_boundary = [run_compact_check(boundary_profile, boundary_samples, False, 20261117),
                        run_compact_check(boundary_profile, boundary_samples, True, 20261118)]
    compact_rare = [run_compact_check(rare_profile, rare_samples, False, 20261119),
                    run_compact_check(rare_profile, rare_samples, True, 20261120)]
    result = {
        'd': D, 'w': W, 'profile': profile,
        'classical_root_sets_examined': tries,
        'samples_with_selected_profile': count,
        'circuit_checks': results,
        'x35_plus1_18_word_quotient_checks': boundary,
        'rare_3_word_quotient_triangular_checks': rare,
        'compact_72_word_pool_checks': {
            'common_profile': compact_common,
            'x35_plus1_18_word_quotient': compact_boundary,
            'rare_triangular_profile': compact_rare,
        },
        'evidence': 'partial-check: exact kickmix step for one fixed degree profile; 128 actual split-modulus EEA states; this omits coherent profile selection and A-payload conversion.',
        'qualification': 'The 4×35 input coefficient banks exceed the conversion work budget and are treated as state data in this component check. The reported extra high-water count is temporary arithmetic workspace only.',
        'elapsed_seconds': round(time.time() - t0, 3),
    }
    path = OUT / 'dqi_eea_packed_step_kickmix.json'
    path.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
