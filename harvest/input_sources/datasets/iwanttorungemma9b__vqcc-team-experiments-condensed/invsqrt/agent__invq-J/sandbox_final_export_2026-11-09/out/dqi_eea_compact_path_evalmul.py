#!/usr/bin/env python3
"""Chain quotient-packed fixed-profile EEA steps in a 72-word pool."""
import json
import random
import sys
import time
from pathlib import Path

import numpy as np
import kickmix as km

OUT = Path('/home/user/work/out')
sys.path.insert(0, str(OUT))
import dqi_eea_packed_step_evalmul as step

D = step.D
W = step.W
POOL = 72


def degree(p):
    return len(step.trim(p)) - 1 if step.trim(p) != [0] else -1


def poly_mul(f, a, b):
    z = [0] * max(1, len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            if x and y:
                z[i + j] ^= f.mul(x, y)
    return step.trim(z)


def full_path(f, R):
    r0 = [0] * D
    r0[D - 1] = 1
    r1 = step.trim(R[:])
    t0, t1 = [0], [1]
    profiles = []
    snapshots = []
    while degree(r0) > D // 2:
        a, b, v = degree(r0), degree(r1), degree(t1)
        if b < D // 2:
            raise AssertionError(f'degree crossed below17 before hitting17: {a},{b}')
        p = {'a': a, 'b': b, 'v': v, 'L': a - b + 1}
        q, rem = step.pdiv(f, r0, r1)
        t2 = step.padd(t0, poly_mul(f, q, t1))
        before = [r0[:], r1[:], t0[:], t1[:]]
        after = [r1[:], rem[:], t1[:], t2[:]]
        profiles.append(p)
        snapshots.append({'before': before, 'after': after, 'remainder_degree': degree(rem)})
        r0, r1, t0, t1 = after
        if degree(r0) == D // 2:
            break
    if degree(r0) != D // 2 or degree(t1) != D // 2:
        raise AssertionError((degree(r0), degree(t1), profiles))
    return profiles, snapshots, [r0, r1, t0, t1]


def free_words(mem, regs):
    # A reverse-step output may be a freshly allocated array over wires that
    # were previously held in a pool word. Track physical qubit ids so the old
    # pool object cannot be mistaken for free workspace when aliases differ.
    active_qubits = {str(q) for reg in regs for word in reg for q in word}
    return [word for word in mem if all(str(q) not in active_qubits for q in word)]


def initial_case(f, kind):
    if kind == 'x35_plus1':
        B = [1] + [0] * (D - 1)
    else:
        _, B = step.split_b(f, D, W, random.Random(20261122))
    R = step.reciprocal(f, B, D)[:D - 1]
    return B, step.trim(R)


def build_case(f, B, R, include_reverse):
    profiles, snapshots, final_state = full_path(f, R)
    b = km.CircuitBuilder()
    mem = [b.alloc_qubits(W) for _ in range(POOL)]
    r0 = mem[:D]
    r1 = mem[D:D + len(R)]
    t0 = []
    t1 = [mem[D + len(R)]]
    for p, snap in zip(profiles, snapshots):
        regs = [r0, r1, t0, t1]
        free = free_words(mem, regs)
        pad_t0 = p['v'] - len(t0)
        if pad_t0 < 0:
            raise AssertionError(('t0 overcapacity', p, len(t0)))
        need = pad_t0 + p['L']
        if len(free) < need:
            raise AssertionError(('pool ledger before forward', p, len(free), need))
        extended_t0 = list(t0) + free[:need]
        regs = [r0, r1, extended_t0, t1]
        step.forward_step(b, regs, p, compact=True, remainder_capacity=p['b'])
        r0, r1, t0, t1 = regs
        rem_degree = snap['remainder_degree']
        r1 = r1[:rem_degree + 1]

    if include_reverse:
        for p in reversed(profiles):
            regs = [r0, r1, t0, t1]
            free = free_words(mem, regs)
            invr_scratch = None
            if p['v'] == 0:
                # The v=0 inverse reuses its quotient words for the L restored
                # high dividend coefficients, so it needs only enough pool
                # words to pad a short low remainder up to degree b-1.
                need = max(0, p['b'] - len(r1))
                if len(free) < need:
                    raise AssertionError(('pool ledger before v=0 reverse', p, len(free), need))
                r1_extended = list(r1) + free[:need]
                if len(free) > need:
                    invr_scratch = free[-1]
            else:
                need = p['a'] + 1 - len(r1)
                if need < 0 or len(free) < need:
                    raise AssertionError(('pool ledger before reverse', p, len(free), need))
                r1_extended = list(r1) + free[:need]
            regs = [r0, r1_extended, t0, t1]
            step.reverse_step(b, regs, p, compact=True, old_t0_capacity=p['v'],
                              invr_scratch=invr_scratch)
            r0, r1, t0, t1 = regs

    c = b.finish_circuit()
    output_regs = [r0, r1, t0, t1]
    return c, mem, output_regs, profiles, final_state


def check_case(kind, include_reverse):
    f = km.GF2Field(W)
    B, R = initial_case(f, kind)
    c, mem, output_regs, profiles, final_state = build_case(f, B, R, include_reverse)
    sim = km.Simulator(batch_size=1, seed=20261124, counting_operations=True, debug_print=False)
    sim.use_same_registers_as(c)
    # Allocation order matches the initial state layout.
    for i, value in enumerate([0] * (D - 1) + [1]):
        if value:
            sim.write_across_shots(mem[i], step.bits([value]))
    r1_start = D
    for i, value in enumerate(R):
        if value:
            sim.write_across_shots(mem[r1_start + i], step.bits([value]))
    sim.write_across_shots(mem[r1_start + len(R)], step.bits([1]))
    started = time.time()
    sim.do(c)
    elapsed = time.time() - started

    if include_reverse:
        target_state = [
            [0] * (D - 1) + [1],
            R[:],
            [],
            [1],
        ]
    else:
        target_state = final_state
    target_padded = [step.pad(poly) for poly in target_state]
    mismatches = 0
    for idx, reg in enumerate(output_regs):
        got = [step.values(sim.read_across_shots(word))[0] for word in reg]
        expected = target_padded[idx]
        if got != expected[:len(reg)] or any(expected[len(reg):]):
            mismatches += 1
    active_q = {q for reg in output_regs for word in reg for q in word}
    dirty = []
    for word_i, word in enumerate(mem):
        if all(q not in active_q for q in word):
            if bool(sim.read_across_shots(word).any()):
                dirty.append(word_i)
    anc = km.array([km.q(i) for i in range(c.num_qubits) if km.q(i) not in active_q])
    dirty_anc = sim.read_across_shots(anc).any(axis=0) if len(anc) else np.zeros(1, dtype=bool)
    phase = sim.read_phase_flipped_across_shots()
    expected_forward = sum(step.predicted_forward_evalmul_t(p) for p in profiles)
    measured = int(c.operation_statistics().num_toffoli_like)
    return {
        'kind': kind,
        'mode': 'forward+reverse' if include_reverse else 'forward',
        'initial_R_degree': degree(R),
        'steps': len(profiles),
        'profile_path_divisor_degrees': [p['b'] for p in profiles],
        'predicted_forward_T_sum': expected_forward,
        'forward_shape_matches': None if include_reverse else measured == expected_forward,
        'Toffoli_like': measured,
        'circuit_qubits': int(c.num_qubits),
        'work_qubits_above_70_boundary_words': int(c.num_qubits - 70 * W),
        'state_mismatches': mismatches,
        'dirty_unused_pool_words': dirty,
        'dirty_nonoutput_qubits': int(dirty_anc.sum()),
        'phase_flips': int(phase.sum()),
        'sim_seconds': round(elapsed, 3),
    }


def main():
    started = time.time()
    f = km.GF2Field(W)
    cases = {}
    for kind in ('random_split', 'x35_plus1'):
        cases[kind] = [check_case(kind, False), check_case(kind, True)]
    result = {
        'd': D,
        'w': W,
        'pool_words': POOL,
        'cases': cases,
        'evidence': 'partial-check: a classical degree path is hard-coded; no coherent profile selection or A payload',
        'elapsed_seconds': round(time.time() - started, 3),
    }
    (OUT / 'dqi_eea_compact_path_evalmul.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
