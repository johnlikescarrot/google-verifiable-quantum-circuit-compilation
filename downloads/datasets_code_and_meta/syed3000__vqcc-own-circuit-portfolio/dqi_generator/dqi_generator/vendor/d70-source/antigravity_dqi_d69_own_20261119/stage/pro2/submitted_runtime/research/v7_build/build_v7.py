#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Complete V7: verified V6 plus the true-mode gauge and scalar phase tail.

The full-alphabet selector is entirely classical. The only new quantum
change is the standalone, exactly matched closing n1 phase-tail component.
No width experiment, new exclusion, official panel or submission is used.
"""
from pathlib import Path
import argparse
import hashlib
import json
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'research'/folder)
               for folder in ('v7_build','v6_gauge','v5_build','width_v5','gauge_full_mode')]
import build_v6
import build_v5
NOTICE = Path(__file__).read_text().splitlines()[1][2:]


def configure():
    Full, pipeline, key, window_calls = build_v6.configure()
    import sorting_selector
    import scalar_tail_phase_three
    gauge = sorting_selector.install(pipeline)
    scalar_calls = scalar_tail_phase_three.install()
    assert gauge.LABELS == 4096 and gauge.LABEL_BITS == 12 and gauge.CAP is None
    return Full, pipeline, key, window_calls, scalar_calls


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--receipt', type=Path, required=True)
    parser.add_argument('--census', action='store_true')
    args = parser.parse_args()
    print(NOTICE, flush=True)
    began = time.monotonic()
    Full, pipeline, key, window_calls, scalar_calls = configure()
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
    assert sorted(row['n'] for row in window_calls) == [12,15], window_calls
    assert [row['n'] for row in scalar_calls] == [1], scalar_calls
    contract.update(exact_changes_from_V6=['classical_true_mode_over_all_4096_labels',
                                           'closing_n1_three_target_joint_phase'],
                    gauge_candidate_count=4096, gauge_cap=None,
                    gauge_selection='Smallest label with the true maximum multiplicity, including virtual zero',
                    gauge_selector_peak_classical_bits=53288,
                    pending_postpasses=['unchanged_supplied_retention', 'fresh_exact_affine_fusion_certificate'])
    if args.census:
        receipt = builder.report()
        assert (receipt['Q'], receipt['T']) == (890,369919), receipt
        receipt.update(status='COMPLETE_V7_RAW_RESOURCE_CENSUS_ONLY')
    else:
        circuit = builder.finish_circuit()
        assert circuit.num_qubits == 890
        assert circuit.operation_statistics().num_toffoli_like == 369919
        args.out.parent.mkdir(parents=True, exist_ok=True)
        circuit.to_file(args.out, format='kmb')
        with args.out.open('rb') as stream:
            sha = hashlib.file_digest(stream, 'sha256').hexdigest()
        receipt = dict(status='COMPLETE_V7_RAW_EMITTED_PENDING_FAST_CHECKS',
                       Q=circuit.num_qubits, static_T=circuit.operation_statistics().num_toffoli_like,
                       instructions=len(circuit), bits=circuit.num_bits,
                       bytes=args.out.stat().st_size, sha256=sha)
    receipt.update(notice=NOTICE, contract=contract, window_tail_calls=window_calls,
                   scalar_tail_calls=scalar_calls, stages=stages, seconds=time.monotonic()-began,
                   own_production_sources=build_v5.source_manifest())
    args.receipt.parent.mkdir(parents=True, exist_ok=True)
    args.receipt.write_text(json.dumps(receipt, indent=2)+'\n')
    print(json.dumps({k:v for k,v in receipt.items()
                      if k not in ('stages','peak_events','own_production_sources','gate_counts')}, indent=2), flush=True)


if __name__ == '__main__':
    main()
