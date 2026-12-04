# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""NEW reciprocal-carry packet on actual V12 arithmetic dependencies.

The unit source is consumed to its reciprocal at the cut.  Two normalized
head fields and up to two real following-input fields share its actual
reciprocal.  Closing owns every original-value and return-product mask in
one affine quotient phase.  This is a changed carry ABI, not a substitution
inside the original controller or a complete V12 circuit.
"""
from dataclasses import dataclass
from pathlib import Path
import hashlib
import io
import json
import random
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUNTIME = ROOT / 'work/first_milestone/v12_output_runtime'
sys.path.insert(0, str(RUNTIME / 'research/v12_new'))
import build_v12 as V12
Configured = V12.configure()
import reopen_full_repeated_key as Key
import reopen_quotient_pair_phase84 as PairPhase
from endpoint_allocation_counter import CountingBuilder
import numpy as np

A, B = Key.P.Seam.Div.A, Key.P.Seam.B
km = Key.km
NOTICE = Path(__file__).read_text().splitlines()[0][2:]
ARITHMETIC_SHA = 'e51535ecf80568d4a67b1406e3afeae718364587bec787f9aa7c6638d48d614a'


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def field_mul(a, b):
    result = 0
    while b:
        if b & 1:
            result ^= a
        b >>= 1
        a <<= 1
        if a & 4096:
            a ^= 4179
    return result


def field_pow(a, n):
    result = 1
    while n:
        if n & 1:
            result = field_mul(result, a)
        a = field_mul(a, a)
        n >>= 1
    return result


def mul(a, b):
    a0, a1, b0, b1 = a & 4095, a >> 12, b & 4095, b >> 12
    aa, bb = field_mul(a0, b0), field_mul(a1, b1)
    return (aa ^ field_mul(2048, bb)) | ((field_mul(a0 ^ a1, b0 ^ b1) ^ aa) << 12)


def inverse(a):
    if not a:
        return 0
    x, y = a & 4095, a >> 12
    norm = field_mul(x, x) ^ field_mul(x, y) ^ field_mul(2048, field_mul(y, y))
    r = field_pow(norm, 4094)
    return field_mul(x ^ y, r) | (field_mul(y, r) << 12)


@dataclass
class Record:
    builder_id: int
    source: tuple
    targets: tuple
    source_inverse: object
    head_products: tuple
    second_inverse: object
    input_products: tuple
    closed: bool = False


def scaled_product(b, source, target, exponent):
    assert exponent in (1, 2)
    if exponent == 2:
        B.square(b, source)
    record = A.emit_prefix(b, source, target)
    if exponent == 2:
        B.square(b, source, True)
    return record


def prefix(b, source, first, second, following=()):
    following = tuple(following)
    assert len(following) <= 2
    words = (source, first, second, *following)
    assert all(len(w) == 24 for w in words)
    assert len(set(q for w in words for q in w)) == 24 * len(words)
    source_inverse = A.inverse_deferred(b, source)
    first_product = scaled_product(b, source, first, 1)
    second_product = scaled_product(b, source, second, 2)
    b.cx(first[12:], second[:12])
    second_inverse = A.inverse_deferred(b, second)
    input_products = tuple(scaled_product(b, source, w, j+1) for j, w in enumerate(following))
    return Record(id(b), tuple(source), tuple(tuple(w) for w in words[1:]), source_inverse,
                  (first_product, second_product), second_inverse, input_products)


def closing(b, source, first, second, following, record):
    following = tuple(following)
    assert not record.closed and record.builder_id == id(b)
    assert record.source == tuple(source)
    assert record.targets == tuple(tuple(w) for w in (first, second, *following))
    A.inverse_closed(b, second)
    A.repay_source_masks(b, second, record.second_inverse)
    b.cx(first[12:], second[:12])
    inverse_return = A.inverse_deferred(b, source)
    A.repay_source_masks(b, source, record.source_inverse)
    words = (first, second, *following)
    exponents = (1, 2, *range(1, len(following)+1))
    forward_products = (*record.head_products, *record.input_products)
    returned = tuple(scaled_product(b, source, w, e) for w, e in zip(words, exponents))
    for w, r in zip(words, forward_products):
        A.repay_product_input(b, w, r)
    phases = []
    pulled = []
    for w, e, r in zip(words, exponents, returned):
        if e == 2:
            m = PairPhase.pull_square_mask(b, r.old_target_mask)
            pulled.append(m)
            B.square(b, w, True)
        else:
            m = r.old_target_mask
        phases.append((w, m))
    A.phase_affine_quotient(b, source, phases, constant_mask=A.source_mask(inverse_return))
    for w, e in zip(words, exponents):
        if e == 2:
            B.square(b, w)
    for m in pulled:
        b.free(m)
    for r in returned:
        A.free_product_mask(b, r)
    A.free_source_masks(b, inverse_return)
    record.closed = True


def build(next_count, count=False):
    b = CountingBuilder(890) if count else km.CircuitBuilder()
    if not count:
        b.set_max_qubits(890)
    words = [b.create_quantum_register(24, 'actual_packet_word_' + str(j)) for j in range(5)]
    context = b.create_quantum_register(745, 'all_actual_other_source_context')
    data = km.array([*(q for w in words for q in w), *context])
    dirty = b.alloc_bits(160)
    b.bit_store(dirty, True)
    b.free(dirty)
    probe = b.create_classical_register(865, 'actual_reciprocal_carry_cut_probe')
    before = b.T if count else None
    r = prefix(b, *words[:3], words[3:3+next_count])
    first = b.T if count else None
    assert b.num_allocated_qubits == 865
    b.cz(probe, data)
    closing(b, *words[:3], words[3:3+next_count], r)
    assert b.num_allocated_qubits == 865
    if count:
        expected = 1509 + 198*next_count
        assert (b.T, b.Q) == (expected, 889), (next_count, b.T, b.Q)
        return dict(next_count=next_count, T=b.T, prefix_T=first-before,
                    closing_T=b.T-first, Q=b.Q, resident_Q=865, private_Q=24,
                    cut_Q=865, return_Q=865)
    return b.finish_circuit(), words, context, data, probe


def bits(rows, width):
    return np.asarray([[(int(x) >> j) & 1 for x in rows] for j in range(width)], dtype=bool)


def native(next_count):
    census = build(next_count, True)
    circuit, words, context, data, probe = build(next_count)
    rng = random.Random(202611152062 + next_count)
    cases = 24
    original = np.asarray([[rng.randrange(2) for _ in range(cases)] for _ in range(865)], dtype=bool)
    expected = original.copy()
    probes = np.asarray([[rng.randrange(2) for _ in range(cases)] for _ in range(865)], dtype=bool)
    rows = []
    zero_second = 0
    for i in range(cases):
        n = rng.randrange(1, 1 << 24)
        if i % 6 == 0:
            n = rng.randrange(1, 4096)
        d, z = rng.randrange(1 << 24), rng.randrange(1 << 24)
        rho = inverse(n)
        h = mul(d, rho)
        if i % 4 == 0:
            z = mul(mul(n, n), h >> 12)
        vals = [n, d, z, rng.randrange(1 << 24), rng.randrange(1 << 24)]
        transformed = [rho, h, inverse(mul(z, mul(rho, rho)) ^ (h >> 12)), *vals[3:]]
        zero_second += transformed[2] == 0
        for j in range(next_count):
            transformed[3+j] = mul(vals[3+j], rho if j == 0 else mul(rho, rho))
        rows.append(vals)
        for j, (x, y) in enumerate(zip(vals, transformed)):
            original[24*j:24*(j+1), i] = bits([x], 24)[:, 0]
            expected[24*j:24*(j+1), i] = bits([y], 24)[:, 0]
    phases = ((expected & probes).sum(axis=0) & 1).astype(bool)
    for seed in (20261115206211, 20261115206221):
        sim = km.Simulator(batch_size=cases, seed=seed)
        sim.use_same_registers_as(circuit)
        sim.write_across_shots(data, original)
        sim.write_across_shots(probe, probes)
        sim.do(circuit)
        assert np.array_equal(sim.read_across_shots(data), original), ('values', next_count, seed)
        assert np.array_equal(sim.read_across_shots(probe), probes)
        assert np.array_equal(sim.read_phase_flipped_across_shots(), phases), ('phase', next_count, seed)
        assert not sim.read_across_shots([km.q(j) for j in range(circuit.num_qubits)
                                         if km.q(j) not in set(data)]).any()
    assert circuit.operation_statistics().num_toffoli_like == census['T']
    one, two = io.BytesIO(), io.BytesIO()
    circuit.to_file(one, format='kmb')
    build(next_count)[0].to_file(two, format='kmb')
    assert one.getvalue() == two.getvalue()
    path = HERE / (Path(__file__).stem + '_k' + str(next_count) + '.kmb')
    with path.open('xb') as f:
        f.write(one.getvalue())
    return dict(census, cases=cases, HMR_seeds=2, zero_second_denominators=zero_second,
                all865_data_phase_masks_helpers=True, dirty_classical_reuse=True,
                byte_reproduced=True, native_path=str(path.relative_to(ROOT)), native_sha256=sha(path))


def main():
    assert sha(A.__file__) == ARITHMETIC_SHA
    destination = HERE / (Path(__file__).stem + '.json')
    if destination.exists():
        raise FileExistsError(destination)
    start = time.monotonic()
    counts = [build(k, True) for k in range(3)]
    print(json.dumps(dict(stage='actual_packet_counts', counts=counts)), flush=True)
    natives = [native(k) for k in (0, 2)]
    out = dict(notice=NOTICE, status='PASS_NEW_RECIPROCAL_K24_CARRY_PACKET_ONLY',
               source_sha256=sha(__file__), counts=counts, natives=natives,
               unit_source_required=True, second_inverse_zero_allowed=True,
               changed_cut='(N,D,Z,Wj) -> (1/N,D/N,inv0(Z/N^2+high12(D/N)),Wj/N^(j+1))',
               actual_original_controller_bound=False, original_head_values_same_on_unit_source=True,
               conditional15_packet_model=dict(new=14*1905+1509, old=14*1965+1393,
                                               possible_executed_saving=724,
                                               late_controller_and_final_endpoint_owed=True),
               complete_decoder=False, qualified_mean_saving_claim=False,
               no_spare_or_cofactor_bank=True, new_official_draws=0,
               bindings={str(Path(m.__file__).resolve().relative_to(ROOT)): sha(m.__file__)
                         for m in (V12, Key, A, B, PairPhase)},
               seconds=time.monotonic()-start)
    with destination.open('x') as f:
        json.dump(out, f, indent=2)
        f.write('\n')
    print(json.dumps(out, indent=2), flush=True)


if __name__ == '__main__':
    main()
