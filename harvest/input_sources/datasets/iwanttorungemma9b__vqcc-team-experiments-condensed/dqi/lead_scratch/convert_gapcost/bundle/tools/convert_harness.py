#!/usr/bin/env python3
"""Exact test harness for the polynomial-conversion kernel of a Reed-Solomon DQI decoder.

Contract, over GF(2^w) with the polynomial basis of km.GF2Field(w), little-endian bits:
    A[0..d-1], B[0..d-1] are quantum words. B is monic of degree d (B[d] = 1 is implicit).
    forward:  A -> C, where C * B' == A (mod B). B is restored.
    reverse:  C -> A, where A == C * B' (mod B). B is restored.
All other qubits must return to |0> and the sign must be unchanged, for every measurement outcome.

The sign check matters: a kernel that returns the right values with an input-dependent phase is wrong.

Usage:
    python convert_harness.py --stock                         # the public kernel, d=35, w=12
    python convert_harness.py --candidate FILE [--d D --w W]  # your kernel

A candidate module defines  convert(builder, A, B, field, reverse=False)  where builder is a
km.CircuitBuilder, A and B are lists of d words (each a km.array of w qubits) and field is km.GF2Field(w).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import random
import sys
import time
from pathlib import Path

import numpy as np

import kickmix as km

STOCK_ROOT = (Path(__file__).resolve().parents[1] / 'public_source/lean_v3_source/parent/parent/parent/parent'
              / 'packet/blocks/dqi/carry-q26-892/source/playbook/kit/decoder')


def load_stock():
    sys.modules['circ'] = km
    for part in ('', 'exp', 'exp/decoder', 'exp/convert', 'exp/arithmetic'):
        sys.path.insert(0, str(STOCK_ROOT / part))
    import convert as stock  # noqa: E402  (public kernel, fixed at d=35, w=12)
    return lambda builder, A, B, field, reverse=False: stock.convert(builder, A, B, reverse=reverse)


def load_candidate(path):
    spec = importlib.util.spec_from_file_location('candidate_kernel', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.convert


def pmul(f, a, b):
    out = [0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            out[i + j] ^= f.mul(x, y)
    return out


def pmod(f, a, monic):
    a = list(a)
    d = len(monic) - 1
    while len(a) > d:
        c = a.pop()
        if c:
            for k in range(d):
                a[len(a) - d + k] ^= f.mul(c, monic[k])
    return a + [0] * (d - len(a))


def derivative(a):
    return [a[i] if i % 2 == 1 else 0 for i in range(1, len(a))]


def split_squarefree(f, d, rng, w):
    monic = [1]
    for beta in rng.sample(range(1, 1 << w), d):
        monic = pmul(f, monic, [beta, 1])
    return monic


def to_bits(rows, w):
    return np.array([[(row[i] >> k) & 1 for row in rows] for i in range(len(rows[0])) for k in range(w)], dtype=bool)


def from_bits(bits, d, w):
    return [[sum(int(bits[i * w + k, s]) << k for k in range(w)) for i in range(d)] for s in range(bits.shape[1])]


def run(build, mode, d, w, f, shots, seed):
    rng = random.Random(seed)
    builder = km.CircuitBuilder()
    A = [builder.alloc_qubits(w) for _ in range(d)]
    B = [builder.alloc_qubits(w) for _ in range(d)]
    if mode in ('forward', 'roundtrip_any_B'):
        build(builder, A, B, f, reverse=False)
    if mode in ('reverse', 'roundtrip_any_B'):
        build(builder, A, B, f, reverse=True)
    circuit = builder.finish_circuit()

    a_q = km.array([q for word in A for q in word])
    b_q = km.array([q for word in B for q in word])
    data = {q for word in A + B for q in word}
    ancilla = km.array([km.q(k) for k in range(circuit.num_qubits) if km.q(k) not in data])

    moduli, inputs = [], []
    for _ in range(shots):
        if mode == 'roundtrip_any_B':
            moduli.append([rng.randrange(1 << w) for _ in range(d)] + [1])
        else:
            moduli.append(split_squarefree(f, d, rng, w))
        inputs.append([rng.randrange(1 << w) for _ in range(d)])

    sim = km.Simulator(batch_size=shots, debug_print=False, counting_operations=True, seed=seed)
    sim.use_same_registers_as(circuit)
    sim.write_across_shots(a_q, to_bits(inputs, w))
    sim.write_across_shots(b_q, to_bits([m[:d] for m in moduli], w))
    t0 = time.time()
    sim.do(circuit)
    wall = time.time() - t0

    a_out = from_bits(sim.read_across_shots(a_q), d, w)
    b_out = from_bits(sim.read_across_shots(b_q), d, w)
    dirty = sim.read_across_shots(ancilla).any(axis=0) if len(ancilla) else np.zeros(shots, dtype=bool)
    flipped = sim.read_phase_flipped_across_shots()

    failures = {'value': 0, 'modulus': 0, 'dirty': 0, 'phase': 0}
    passed = 0
    for s in range(shots):
        deriv = derivative(moduli[s])
        if mode == 'forward':
            value_ok = pmod(f, pmul(f, a_out[s], deriv), moduli[s]) == inputs[s]
        elif mode == 'reverse':
            value_ok = a_out[s] == pmod(f, pmul(f, inputs[s], deriv), moduli[s])
        else:
            value_ok = a_out[s] == inputs[s]
        modulus_ok = b_out[s] == moduli[s][:d]
        failures['value'] += not value_ok
        failures['modulus'] += not modulus_ok
        failures['dirty'] += bool(dirty[s])
        failures['phase'] += bool(flipped[s])
        passed += value_ok and modulus_ok and not dirty[s] and not flipped[s]

    return {
        'mode': mode, 'shots': shots, 'passed': passed, 'failures': failures,
        'mean_toffoli_like': sim.operation_statistics().num_toffoli_like / shots,
        'num_qubits': circuit.num_qubits, 'work_qubits': circuit.num_qubits - 2 * d * w,
        'sim_seconds': round(wall, 2),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--stock', action='store_true')
    group.add_argument('--candidate')
    parser.add_argument('--d', type=int, default=35)
    parser.add_argument('--w', type=int, default=12)
    parser.add_argument('--shots', type=int, default=64)
    parser.add_argument('--seed', type=int, default=1)
    args = parser.parse_args()
    if args.stock and (args.d, args.w) != (35, 12):
        parser.error('the stock kernel is fixed at d=35, w=12')

    build = load_stock() if args.stock else load_candidate(args.candidate)
    field = km.GF2Field(args.w)
    results = [run(build, mode, args.d, args.w, field, args.shots, args.seed + i)
               for i, mode in enumerate(('forward', 'reverse', 'roundtrip_any_B'))]
    total = results[0]['mean_toffoli_like'] + results[1]['mean_toffoli_like']
    print(json.dumps({'d': args.d, 'w': args.w, 'results': results, 'forward_plus_reverse_toffoli_like': total}, indent=1))
    required = results[:2]
    ok = all(r['passed'] == r['shots'] for r in required)
    print(f'{"PASS" if ok else "FAIL"} forward and reverse contract; forward+reverse mean Toffoli-like = {total:,.1f}; '
          f'max qubits = {max(r["num_qubits"] for r in results)}')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
