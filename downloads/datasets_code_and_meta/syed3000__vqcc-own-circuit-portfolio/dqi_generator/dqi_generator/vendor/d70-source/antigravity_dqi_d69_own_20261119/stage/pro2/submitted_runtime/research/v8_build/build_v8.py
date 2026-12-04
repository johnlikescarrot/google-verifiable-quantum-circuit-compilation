#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Complete V8: delivered V7 with the proved two-pivot classical gauge.

Both full modes include the virtual-zero vote. Family 1 is selected only
for a strictly larger count; all family ties keep the V7 primary family.
The new point-cell wrapper also clears its private classical workspace.
Complete postpass proofs and common-input failure checks remain mandatory.
"""
from pathlib import Path
import argparse
import hashlib
import json
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'research'/folder)
               for folder in ('v8_build', 'gauge_family', 'v7_build')]
import build_v7
import build_v5
NOTICE = Path(__file__).read_text().splitlines()[1][2:]
FAMILY_SOURCE_SHA256 = 'f5441c9f2b5f7c2811a0e3b37e4eba68266a779cf4bf99b73621d43ae6b6c8f3'


def configure():
    Full, pipeline, key, window_calls, scalar_calls = build_v7.configure()
    import two_pivot_mode
    assert hashlib.sha256(Path(two_pivot_mode.__file__).read_bytes()).hexdigest() == FAMILY_SOURCE_SHA256
    provider = two_pivot_mode.install(pipeline)
    assert provider.LABELS == 4096 and provider.LABEL_BITS == 12 and provider.CAP is None
    assert provider.SELECTOR_PEAK_BITS == 53312
    return Full, pipeline, key, window_calls, scalar_calls, provider


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--receipt', type=Path, required=True)
    parser.add_argument('--census', action='store_true')
    args = parser.parse_args()
    print(NOTICE, flush=True)
    began = time.monotonic()
    Full, pipeline, key, window_calls, scalar_calls, provider = configure()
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
    assert [row['n'] for row in scalar_calls] == [1], scalar_calls
    contract.update(exact_changes_from_V7=['choose_larger_true_mode_at_pivots_70_and_69',
                                           'clear_private_classical_point_cell_workspace'],
                    gauge_candidate_count_per_family=4096, gauge_cap=None,
                    gauge_families=2, pivot_choices=[70, 69],
                    strict_family_ties_keep_primary=True,
                    gauge_selection='Smallest true mode in each family, each with virtual zero; choose family 1 only if its maximum count is strictly larger',
                    gauge_selector_peak_classical_bits=provider.SELECTOR_PEAK_BITS,
                    point_test_count=4026,
                    scan_executed_T_law='11*(4026-max(full_mode_G70,full_mode_G69))',
                    component_source_sha256=FAMILY_SOURCE_SHA256,
                    delivery_requires_common_input_failure_checks=True,
                    primary_mean_requires_complete_measurement=True,
                    pending_postpasses=['unchanged_supplied_retention',
                                        'fresh_exact_affine_fusion_certificate'])
    if args.census:
        receipt = builder.report()
        assert (receipt['Q'], receipt['T']) == (890, 369919), receipt
        receipt.update(status='COMPLETE_V8_RAW_RESOURCE_CENSUS_ONLY')
    else:
        circuit = builder.finish_circuit()
        assert circuit.num_qubits == 890
        assert circuit.operation_statistics().num_toffoli_like == 369919
        args.out.parent.mkdir(parents=True, exist_ok=True)
        circuit.to_file(args.out, format='kmb')
        with args.out.open('rb') as stream:
            sha = hashlib.file_digest(stream, 'sha256').hexdigest()
        receipt = dict(status='COMPLETE_V8_RAW_EMITTED_PENDING_PROOFS_AND_COMMON_INPUT_DRAWS',
                       Q=circuit.num_qubits, static_T=circuit.operation_statistics().num_toffoli_like,
                       instructions=len(circuit), bits=circuit.num_bits,
                       bytes=args.out.stat().st_size, sha256=sha)
    receipt.update(notice=NOTICE, contract=contract, window_tail_calls=window_calls,
                   scalar_tail_calls=scalar_calls, stages=stages,
                   seconds=time.monotonic()-began,
                   own_production_sources=build_v5.source_manifest())
    args.receipt.parent.mkdir(parents=True, exist_ok=True)
    args.receipt.write_text(json.dumps(receipt, indent=2)+'\n')
    print(json.dumps({k: v for k, v in receipt.items()
                      if k not in ('stages', 'peak_events', 'own_production_sources', 'gate_counts')},
                     indent=2), flush=True)


if __name__ == '__main__':
    main()
