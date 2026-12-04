#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Complete V6 composition of V5, the 128-label gauge, and two phase tails.

Only the standalone baseline-V5 window optimization is installed. No width
experiment or altered quantum ceiling is imported. Native validation and
the fresh exact retention/fusion certificates remain separate build gates.
"""
from pathlib import Path
import argparse
import hashlib
import json
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'research'/folder)
               for folder in ('v6_gauge', 'v5_build', 'width_v5')]
import build_v5
NOTICE = Path(__file__).read_text().splitlines()[1][2:]


def configure():
    Full, pipeline, key = build_v5.configure()
    import adaptive_pool
    import final_window_phase_pair
    gauge = adaptive_pool.install(pipeline, 128)
    window_calls = final_window_phase_pair.install()
    assert gauge.CAP == 7 and gauge.LABEL_BITS == 7
    return Full, pipeline, key, window_calls


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--receipt', type=Path, required=True)
    parser.add_argument('--census', action='store_true')
    args = parser.parse_args()
    print(NOTICE, flush=True)
    began = time.monotonic()
    Full, pipeline, key, window_calls = configure()
    import kickmix as km
    if args.census:
        from endpoint_allocation_counter import CountingBuilder
        builder = CountingBuilder(890)
    else:
        builder = km.CircuitBuilder()
        builder.set_max_qubits(890)
    syndromes = [builder.create_quantum_register(12, f'S{i}') for i in range(70)]
    masks = [builder.create_classical_register(12, f'E{i}') for i in range(4095)]
    stages = []

    def stage(label):
        if args.census:
            builder.stage(label)
        row = dict(stage=label, live_Q=builder.num_allocated_qubits,
                   seconds=time.monotonic()-began)
        stages.append(row)
        if isinstance(label, str):
            print(json.dumps(row), flush=True)

    contract = Full.Full.emit(builder, syndromes, masks, pipeline, key, stage)
    assert builder.num_allocated_qubits == 840
    assert sorted(row['n'] for row in window_calls) == [12, 15], window_calls
    contract.update(exact_changes_from_V5=['classical_gauge_candidate_pool_64_to_128_cap7',
                                           'two_final_window_tails_use_existing_joint_phase'],
                    gauge_candidate_count=128, gauge_cap=7,
                    gauge_selector_peak_classical_bits=642,
                    pending_postpasses=['unchanged_supplied_retention', 'fresh_exact_affine_fusion_certificate'])
    if args.census:
        receipt = builder.report()
        assert (receipt['Q'], receipt['T']) == (890, 369922), receipt
        receipt.update(status='COMPLETE_V6_RAW_RESOURCE_CENSUS_ONLY')
    else:
        circuit = builder.finish_circuit()
        assert circuit.num_qubits == 890
        assert circuit.operation_statistics().num_toffoli_like == 369922
        args.out.parent.mkdir(parents=True, exist_ok=True)
        circuit.to_file(args.out, format='kmb')
        with args.out.open('rb') as stream:
            sha = hashlib.file_digest(stream, 'sha256').hexdigest()
        receipt = dict(status='COMPLETE_V6_RAW_EMITTED_PENDING_FAST_CHECKS',
                       Q=circuit.num_qubits, static_T=circuit.operation_statistics().num_toffoli_like,
                       instructions=len(circuit), bits=circuit.num_bits, bytes=args.out.stat().st_size,
                       sha256=sha)
    receipt.update(notice=NOTICE, contract=contract, window_tail_calls=window_calls,
                   stages=stages, seconds=time.monotonic()-began,
                   own_production_sources=build_v5.source_manifest())
    args.receipt.parent.mkdir(parents=True, exist_ok=True)
    args.receipt.write_text(json.dumps(receipt, indent=2)+'\n')
    print(json.dumps({k:v for k,v in receipt.items()
                      if k not in ('stages','peak_events','own_production_sources','gate_counts')}, indent=2), flush=True)


if __name__ == '__main__':
    main()
