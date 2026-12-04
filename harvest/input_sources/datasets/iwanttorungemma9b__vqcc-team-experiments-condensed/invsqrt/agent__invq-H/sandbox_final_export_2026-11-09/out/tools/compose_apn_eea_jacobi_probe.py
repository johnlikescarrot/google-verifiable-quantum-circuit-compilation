#!/usr/bin/env python3
"""Measure a regular-only full APN EEA plus the existing q-to-Jacobi map."""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import kickmix as km

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import test_shared_gap_apn_first_three_steps as apn
import test_packed_eea_regular as reg
import test_packed_eea_jacobi as jac


def run(shots, seed, output_name="apn_eea_jacobi_compose_regular.json",
        reuse_inverse_slopes=False):
    if reuse_inverse_slopes:
        import test_packed_eea_jacobi_reuse as fast_jac
        jac.jacobi_extract = fast_jac.jacobi_extract_reuse
    Bs, draws = jac.make_inputs(shots, seed)
    expected = [jac.expected_jacobi(B) for B in Bs]
    outputs = {}
    for name, roundtrip in (("forward", False), ("roundtrip", True)):
        b = km.CircuitBuilder()
        words = [b.alloc_qubits(12) for _ in range(35)]
        state = reg.B_view(words)
        code = b.alloc_qubits(9)
        reg.pair_prepare(b, state)
        apn.emit_forward(b, state, code, 16)
        apn.terminal_regular_step(b, state, code, False)
        jac.jacobi_extract(b, state)
        if roundtrip:
            jac.jacobi_extract(b, state, reverse=True)
            apn.terminal_regular_step(b, state, code, True)
            apn.emit_reverse(b, state, code, 16)
            reg.pair_prepare(b, state)
        circuit = b.finish_circuit()
        dataq = [q for word in state for q in word] + list(code)
        data = km.array(dataq)
        bank_inputs = [reg.B_view(B) for B in Bs]
        initial = np.array(
            [[(bank[w] >> bit) & 1 for bank in bank_inputs]
             for w in range(35) for bit in range(12)]
            + [[0 for _ in Bs] for _ in range(9)], dtype=bool)
        want = initial.copy()
        if not roundtrip:
            want[:420] = np.array(
                [[(expected[s][w] >> bit) & 1 for s in range(shots)]
                 for w in range(35) for bit in range(12)], dtype=bool)
        anc = km.array([km.q(i) for i in range(circuit.num_qubits)
                        if km.q(i) not in set(dataq)])
        sim = km.Simulator(batch_size=shots, debug_print=False,
                           counting_operations=True, seed=seed + int(roundtrip))
        sim.use_same_registers_as(circuit)
        sim.write_across_shots(data, initial)
        t0 = time.time(); sim.do(circuit); elapsed = time.time() - t0
        got = sim.read_across_shots(data)
        failures = {
            "value_or_history": int(np.any(got != want, axis=0).sum()),
            "dirty": int(sim.read_across_shots(anc).any(axis=0).sum()) if len(anc) else 0,
            "phase": int(sim.read_phase_flipped_across_shots().sum()),
        }
        outputs[name] = {
            "status": "PASS" if not any(failures.values()) else "FAIL",
            "shots": shots, "failures": failures,
            "mean_toffoli_like": sim.operation_statistics().num_toffoli_like / shots,
            "work_qubits": circuit.num_qubits - 420,
            "sim_seconds": round(elapsed, 3),
        }
    result = {
        "evidence": "regular APN packed EEA composed with the tested q-to-Jacobi transform",
        "seed": seed, "regular_input_draws": draws, "circuits": outputs,
        "status": "PASS" if all(x["status"] == "PASS" for x in outputs.values()) else "FAIL",
        "scope": "Regular linear-quotient profiles only. No gap selector, Hankel RHS apply, or full conversion.",
    }
    path = ROOT / "analysis" / output_name
    path.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--shots", type=int, default=64)
    parser.add_argument("--seed", type=int, default=20261450)
    parser.add_argument("--optimized-jacobi", action="store_true")
    args = parser.parse_args()
    output_name = ("apn_eea_jacobi_fused_regular.json"
                   if args.optimized_jacobi else "apn_eea_jacobi_compose_regular.json")
    raise SystemExit(0 if run(args.shots, args.seed, output_name,
                              args.optimized_jacobi)["status"] == "PASS" else 1)
