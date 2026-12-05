#!/usr/bin/env python3
"""Build the complete p=1 normalized Jacobi Hankel action as one circuit."""
import argparse, json, random, sys, time

import numpy as np
import kickmix as km
sys.modules["circ"] = km
import asymmetry_hankel_toeplitz_prs as ht
from asymmetry_bezoutian_symmetric_pivoting import random_B
from asymmetry_hankel_toeplitz_full_quotient_link import trim, eea
from asymmetry_toeplitz_jacobi_normalized import get_data, normalized_schedule
from asymmetry_toeplitz_jacobi_shear_circuit import shears_for_p1

sys.path.insert(0, "/home/user/work/bundle/dqi_kernel/bundle/public_source/lean_v3_source/parent/parent/parent/parent/packet/blocks/dqi/carry-q26-892/source/playbook/kit/decoder/exp/arithmetic")
import field as ar
sys.path.insert(0, "/home/user/work/bundle/dqi_kernel/bundle/tools")
import convert_harness as harness

F = km.GF2Field(12)
N = 17


def coefficient_data(Bcoef):
    frev = [Bcoef[35 - i] for i in range(36)]
    E, O = trim(frev[::2]), trim(frev[1::2])
    Ostar = list(reversed(O + [0] * max(0, 18 - len(O))))
    Estar = list(reversed(E + [0] * max(0, 18 - len(E))))
    qs = eea(Ostar, Estar)[1:]
    if len(qs) != N or any(len(q) != 2 or not q[1] for q in qs):
        return None
    a = [F.invert(q[1]) for q in qs]
    d = [F.mul(qs[i][0], a[i]) for i in range(N - 1)]
    b = [F.mul(a[i], a[i + 1]) for i in range(N - 1)]
    return d + [qs[-1][0]] + [a[0]] + b


def scale(b, x, a, ai):
    out = b.alloc_qubits(12)
    ar.mul_xor(b, x, a, out)
    ar.erase_product(b, ai, out, x)
    b.swap(x, out)
    b.free(out)


def build(slots, vals, ops):
    b = km.CircuitBuilder()
    coeff = [b.alloc_qubits(12) for _ in vals]
    payloads = [[b.alloc_qubits(12) for _ in range(N)] for _ in range(2)]
    d = coeff[:16]
    a0 = coeff[17]
    bs = coeff[18:34]
    shear_coeff = d + bs[:15]

    # C on both payloads.
    for payload in payloads:
        for i, j, ci in ops:
            ar.mul_xor(b, shear_coeff[ci], payload[j], payload[i])

    # D' recurrence, applying each scale to both payloads. Reuse a0 itself
    # as the running weight; preserve a reciprocal in wi for the in-place map.
    wi = b.alloc_qubits(12)
    invb = b.alloc_qubits(12)
    ar.inverse(b, a0, wi)
    for i in range(N):
        for payload in payloads:
            scale(b, payload[i], a0, wi)
        if i < N - 1:
            ar.inverse(b, bs[i], invb)
            scale(b, a0, bs[i], invb)
            scale(b, wi, invb, bs[i])
            ar.erase_inverse(b, bs[i], invb)
    for i in reversed(range(N - 1)):
        ar.inverse(b, bs[i], invb)
        scale(b, a0, invb, bs[i])
        scale(b, wi, bs[i], invb)
        ar.erase_inverse(b, bs[i], invb)
    ar.erase_inverse(b, a0, wi)
    b.free(wi)
    b.free(invb)

    # C^T: transpose each shear and reverse the order.
    for payload in payloads:
        for i, j, ci in reversed(ops):
            ar.mul_xor(b, shear_coeff[ci], payload[i], payload[j])

    c = b.finish_circuit()
    data = km.array([q for r in coeff + payloads[0] + payloads[1] for q in r])
    data_set = set(data)
    anc = km.array([km.q(k) for k in range(c.num_qubits) if km.q(k) not in data_set])
    return c, data, anc


def run(cases, seed):
    rng = random.Random(seed)
    Brows, crows, vectors, expected = [], [], [], []
    slots = [(i, i) for i in range(N - 1)] + [(i, i + 1) for i in range(N - 2)]
    ops = None
    attempts = 0
    while len(Brows) < cases:
        attempts += 1
        Bcoef = random_B(rng)
        H, W, Wi, J, D, blocks = get_data(Bcoef)
        if any(len(x) != 1 for x in blocks):
            continue
        rho, Jn, *_ = normalized_schedule(J)
        got_slots, vals, this_ops = shears_for_p1(Jn)
        if got_slots != slots:
            raise AssertionError("coefficient slot order drift")
        bank = coefficient_data(Bcoef)
        if bank is None:
            continue
        # Check coefficient-bank interpretation independently against Jn.
        if vals != bank[:16] + bank[18:33]:
            raise AssertionError("quotient bank does not supply normalized Jacobi shears")
        if ops is None:
            ops = this_ops
        elif this_ops != ops:
            raise AssertionError("p=1 structural shear schedule changed")
        x0 = [rng.randrange(4096) for _ in range(N)]
        x1 = [rng.randrange(4096) for _ in range(N)]
        y0 = [0] * N
        y1 = [0] * N
        for i in range(N):
            for j in range(N):
                if H[i][j]:
                    y0[i] ^= F.mul(H[i][j], x0[j])
                    y1[i] ^= F.mul(H[i][j], x1[j])
        Brows.append(Bcoef)
        crows.append(bank)
        vectors.append(x0 + x1)
        expected.append(y0 + y1)

    c, data, anc = build(slots, crows[0], ops)
    rows = [coeff + vec for coeff, vec in zip(crows, vectors)]
    sim = km.Simulator(batch_size=cases, debug_print=False, counting_operations=True, seed=seed)
    sim.use_same_registers_as(c)
    sim.write_across_shots(data, harness.to_bits(rows, 12))
    sim.do(c)
    outs = harness.from_bits(sim.read_across_shots(data), 34 + 2 * N, 12)
    dirty = sim.read_across_shots(anc).any(axis=0) if len(anc) else np.zeros(cases, dtype=bool)
    phase = sim.read_phase_flipped_across_shots()
    matches = sum(list(out[:34]) == bank and list(out[34:]) == want
                  for out, bank, want in zip(outs, crows, expected))
    stats = sim.operation_statistics()
    return {"kind": "complete kickmix p=1 normalized Jacobi Hankel action",
            "cases": cases, "seed": seed, "sampling_attempts": attempts,
            "matched": int(matches), "dirty_failures": int(np.count_nonzero(dirty)),
            "phase_failures": int(np.count_nonzero(phase)),
            "Toffoli_like_per_shot": stats.num_toffoli_like / cases,
            "structural_price_T": 4 * len(ops) * 42 + 7779,
            "shear_uses_per_C": len(ops), "payloads": 2,
            "work_qubits": c.num_qubits - len(data), "data_words": len(data) // 12,
            "pivot_pattern": "all scalar p=1",
            "caveat": "This is the complete H=C^T D' C action only, with the 34-word quotient-derived coefficient bank supplied. It covers no degree gaps and excludes coefficient-bank conversion, quotient generation/prefix, final H_B, and conversion cleanup. Structural cost treats all 256 shears per C as dynamic products."}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", type=int, default=32)
    ap.add_argument("--seed", type=int, default=2026111084)
    a = ap.parse_args()
    start = time.time()
    out = run(a.cases, a.seed)
    out["runtime_s"] = round(time.time() - start, 3)
    path = f"/home/user/work/out/asymmetry_toeplitz_jacobi_hankel_circuit_{a.cases}_seed{a.seed}.json"
    with open(path, "w") as f:
        json.dump(out, f, indent=2)
        f.write("\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
