#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Complete successor emission: three-family gauge and exact native FIFO I/O.

Release the completed builder before serialization. Store the raw native KMB
only as deterministic gzip, recording a SHA over its exact uncompressed bytes.
All component, postpass, byte reproduction and common-input gates remain.
"""
from pathlib import Path
import argparse
import gc
import hashlib
import json
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'research'/folder) for folder in ('v9_build', 'gauge_family', 'v8_build')]
import build_v8
import build_v5
import native_stream

NOTICE = Path(__file__).read_text().splitlines()[1][2:]
FAMILY_SOURCE_SHA256 = 'efeb74120f435aa221cbfe60cf1350add553ec8569eb44e56f7854bd921c89d3'
COMPACT_SOURCE_SHA256 = '6a5b460f4fcd3721d9fee016523510300ff1e5b41e5cc346d64a1e963572dbb5'


def configure():
    Full, pipeline, key, window_calls, scalar_calls, _ = build_v8.configure()
    import three_pivot_mode
    assert native_stream.digest(three_pivot_mode.__file__) == FAMILY_SOURCE_SHA256
    assert native_stream.digest(three_pivot_mode.Compact.__file__) == COMPACT_SOURCE_SHA256
    provider = three_pivot_mode.install(pipeline)
    assert provider.LABELS == 4096 and provider.LABEL_BITS == 12 and provider.CAP is None
    assert provider.SELECTOR_PEAK_BITS == 48378
    return Full, pipeline, key, window_calls, scalar_calls, provider


def memory():
    result = {}
    for line in Path('/proc/self/status').read_text().splitlines():
        if line.startswith(('VmRSS:', 'VmHWM:')):
            key, value, unit = line.split()
            assert unit == 'kB'
            result[key[:-1]+'_KiB'] = int(value)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True, help='Raw native KMB output, stored as .kmb.gz')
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
        assert args.out.name.endswith('.kmb.gz')
        assert not args.out.exists(), 'Use a new raw path for each deterministic emission.'
        builder = km.CircuitBuilder()
        builder.set_max_qubits(890)
    syndromes = [builder.create_quantum_register(12, f'S{i}') for i in range(70)]
    masks = [builder.create_classical_register(12, f'E{i}') for i in range(4095)]
    stages = []

    def stage(label):
        if args.census:
            builder.stage(label)
        row = dict(stage=label, live_Q=builder.num_allocated_qubits, seconds=time.monotonic()-began)
        stages.append(row)
        if isinstance(label, str):
            print(json.dumps(row), flush=True)

    contract = Full.Full.emit(builder, syndromes, masks, pipeline, key, stage)
    assert builder.num_allocated_qubits == 840
    assert sorted(row['n'] for row in window_calls) == [12, 15]
    assert [row['n'] for row in scalar_calls] == [1]
    contract.update(exact_changes_from_V8=['choose_largest_true_mode_at_pivots70_69_68',
                                          'proved_12bit_pruned_ascending_selector_with_inherited_comparator'],
                    gauge_candidate_count_per_family=4096, gauge_cap=None, gauge_families=3,
                    pivot_choices=[70, 69, 68], strict_family_ties_keep_oldest=True,
                    family_encoding='two_mutually_exclusive_alternative_flags',
                    gauge_selector_peak_classical_bits=provider.SELECTOR_PEAK_BITS,
                    point_test_count=4026,
                    scan_executed_T_law='11*(4026-max(full_mode_G70,full_mode_G69,full_mode_G68))',
                    family_source_sha256=FAMILY_SOURCE_SHA256,
                    compact_source_sha256=COMPACT_SOURCE_SHA256,
                    delivery_requires_common_input_failure_checks=True,
                    primary_mean_requires_complete_measurement=True,
                    pending_postpasses=['unchanged_supplied_retention', 'fresh_exact_affine_fusion_certificate'])
    if args.census:
        receipt = builder.report()
        assert (receipt['Q'], receipt['T']) == (890, 369919), receipt
        receipt.update(status='COMPLETE_V9_RAW_RESOURCE_CENSUS_ONLY')
    else:
        memory_points = [dict(stage='completed_builder_before_finish', **memory())]
        circuit = builder.finish_circuit()
        memory_points.append(dict(stage='finished_circuit_and_builder_live', **memory()))
        del builder
        del stage
        gc.collect()
        memory_points.append(dict(stage='completed_builder_released_before_serialization', **memory()))
        assert circuit.num_qubits == 890
        stats = circuit.operation_statistics()
        assert stats.num_toffoli_like == 369919 and 'Z_POW' not in stats
        transfer_path = args.receipt.with_name('raw_stream_compression.json')
        circuit, streamed = native_stream.transfer(circuit, args.out, transfer_path, 'compress')
        memory_points.append(dict(stage='native_gzip_serialization_complete', **memory()))
        receipt = dict(status='COMPLETE_V9_RAW_NATIVE_STREAM_EMITTED_PENDING_PROOFS_AND_COMMON_DRAWS',
                       Q=circuit.num_qubits, static_T=stats.num_toffoli_like,
                       instructions=len(circuit), bits=circuit.num_bits,
                       bytes=streamed['uncompressed_bytes'], sha256=streamed['uncompressed_sha256'],
                       compressed_bytes=streamed['compressed_bytes'],
                       compressed_sha256=streamed['compressed_sha256'],
                       raw_path=str(args.out), raw_storage_format='native_KMB_in_deterministic_gzip',
                       uncompressed_raw_cache_created=False,
                       completed_builder_released_before_serialization=True,
                       raw_stream_receipt_sha256=native_stream.digest(transfer_path),
                       memory_points=memory_points)
    receipt.update(notice=NOTICE, contract=contract, window_tail_calls=window_calls,
                   scalar_tail_calls=scalar_calls, stages=stages, seconds=time.monotonic()-began,
                   own_production_sources=build_v5.source_manifest())
    native_stream.write_receipt(args.receipt, receipt)
    print(json.dumps({key: value for key, value in receipt.items()
                      if key not in ('stages', 'peak_events', 'own_production_sources', 'gate_counts')},
                     indent=2), flush=True)


if __name__ == '__main__':
    main()
