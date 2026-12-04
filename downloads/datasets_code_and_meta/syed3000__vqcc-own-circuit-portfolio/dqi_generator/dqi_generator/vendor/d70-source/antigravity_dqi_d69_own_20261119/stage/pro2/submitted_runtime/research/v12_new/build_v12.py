#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""NEW V12 completion: exact V11 plus the saved scalar-tail closing.

This wrapper is newly authored; it is not the lost historical V12 wrapper.

The V9 gauge, converter, scan, and all other arithmetic remain configured by
the unchanged V9 builder. Native emission requires a separately authorized
resource slot; --census emits no gate tape. All delivery gates remain separate.
"""
from pathlib import Path
import argparse
import gc
import json
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'research'/folder) for folder in ('v12_new', 'v12_research', 'v11_endpoint', 'v10_endpoint', 'v9_build')]
import build_v9
import build_v5
import native_stream

NOTICE = Path(__file__).read_text().splitlines()[1][2:]
ENDPOINT_SOURCE_SHA256 = '1b885516e8c2697419098b0b53844d743672b112de98622e5ce6766e2edafbd6'
FOLD_SOURCE_SHA256 = 'e7f859e3febc7703f80fd3f3957c56b47a524ddf104948060b371862615e7107'
LAST_SEED_SOURCE_SHA256 = '1e8fb0c9002d9a8dba959da83915dbb14807ab5f583327f823943d21829d687a'


def configure():
    Full, pipeline, key, window_calls, scalar_calls, provider = build_v9.configure()
    import endpoint_frobenius_pair_deferred_inverse as Endpoint
    import endpoint_fold_puncture as Fold
    assert native_stream.digest(Endpoint.__file__) == ENDPOINT_SOURCE_SHA256
    assert native_stream.digest(Fold.__file__) == FOLD_SOURCE_SHA256
    Endpoint.install()
    Fold.install()
    import last_seed_closing as Last
    assert native_stream.digest(Last.__file__) == LAST_SEED_SOURCE_SHA256
    Last.install()
    calls = []
    old_prefix, old_closing = Endpoint.Current.Norm.prefix, Endpoint.Current.Norm.closing

    def record_call(function, kind, expected_live):
        def invoke(builder, u, v, source, *args):
            before = builder.num_allocated_qubits
            assert before == expected_live, (kind, before, expected_live)
            result = function(builder, u, v, source, *args)
            assert builder.num_allocated_qubits == before
            calls.append(dict(kind=kind, entry_live_Q=before,
                              exit_live_Q=builder.num_allocated_qubits,
                              source=[q.id for q in source],
                              targets=[[q.id for q in word] for word in (u, v)]))
            return result
        return invoke

    Endpoint.Current.Norm.prefix = record_call(old_prefix, 'prefix', 866)
    Endpoint.Current.Norm.closing = record_call(old_closing, 'closing', 867)
    fold_calls = []
    original_fold = Endpoint.Current.Fold.core_closing

    def fold_closing(builder, P, N, D, masks):
        before = builder.num_allocated_qubits
        assert before == 867
        source = [q.id for q in D[0]]
        targets = [[q.id for q in word] for word in P]
        other_words = [[q.id for q in word] for word in (N, D[1])]
        assert source == list(range(828, 840))
        assert targets == [list(range(840, 852)), list(range(804, 816))]
        assert other_words == [list(range(816, 828)), list(range(852, 864))]
        support = {q.id for word in (*P, N, *D) for q in word}
        assert len(support) == 60
        assert len(calls) == 1 and calls[0]['kind'] == 'prefix'
        assert calls[0]['source'] == list(range(792, 804))
        assert not support & set(calls[0]['source'])
        result = original_fold(builder, P, N, D, masks)
        assert builder.num_allocated_qubits == before
        fold_calls.append(dict(entry_live_Q=before, exit_live_Q=before,
                               source=source, targets=targets, other_words=other_words,
                               protected_normalizer_source=calls[0]['source'],
                               five_fold_words_pairwise_disjoint=True,
                               fold_support_disjoint_from_first_normalizer_source=True,
                               constructor_aliases_preserved=True))
        return result

    Endpoint.Current.Fold.core_closing = fold_closing
    last_seed_calls = []
    original_last_seed = Endpoint.Current.Seed.closing
    assert original_last_seed is Last.closing

    def last_seed_closing(builder, u, v, source, record):
        before = builder.num_allocated_qubits
        assert before == 867
        source_ids = [q.id for q in source]
        target_ids = [[q.id for q in word] for word in (u, v)]
        assert source_ids == list(range(816, 828))
        assert target_ids == [list(range(852, 864)), list(range(828, 840))]
        assert len(record) == 4 and len({q.id for word in (u, v, source) for q in word}) == 36
        result = original_last_seed(builder, u, v, source, record)
        assert builder.num_allocated_qubits == before
        last_seed_calls.append(dict(entry_live_Q=before, exit_live_Q=before,
                                    source=source_ids, targets=target_ids,
                                    inherited_prefix_mask_words=4,
                                    exact_provider_sha256=LAST_SEED_SOURCE_SHA256))
        return result

    Endpoint.Current.Seed.closing = last_seed_closing
    return Full, pipeline, key, window_calls, scalar_calls, provider, calls, fold_calls, last_seed_calls


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--receipt', type=Path, required=True)
    parser.add_argument('--census', action='store_true')
    args = parser.parse_args()
    print(NOTICE, flush=True)
    began = time.monotonic()
    Full, pipeline, key, window_calls, scalar_calls, provider, endpoint_calls, fold_calls, last_seed_calls = configure()
    import kickmix as km
    if args.census:
        from endpoint_allocation_counter import CountingBuilder
        builder = CountingBuilder(890)
    else:
        assert args.out.name.endswith('.kmb.gz') and not args.out.exists()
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
    assert [row['kind'] for row in endpoint_calls] == ['prefix', 'closing']
    assert endpoint_calls[0]['source'] == endpoint_calls[1]['source'] == list(range(792, 804))
    assert len(fold_calls) == 1
    assert len(last_seed_calls) == 1
    assert not set(fold_calls[0]['source']) & set(endpoint_calls[0]['source'])
    contract.update(
        exact_endpoint_changes_from_V9=['first_endpoint_frobenius_paired_scales',
                               'inverse_phase_deferred_across_proved_unchanged_source',
                               'original_target_mask_payment_timing_retained',
                               'unused_f0_HMR_retired_before_first_normalizer',
                               'one_reciprocal_with_zero_safe_coordinate_loan_in_fold_closing',
                               'last_seed_one_reciprocal_two_coordinate_loans_at_original_mask_values'],
        endpoint_source_sha256=ENDPOINT_SOURCE_SHA256,
        fold_source_sha256=FOLD_SOURCE_SHA256,
        endpoint_static_saving_T=22,
        endpoint_exact_mean_saving_fraction='3362959282203/68719476736',
        endpoint_exact_model_mean_saving_T=48.93749839106749,
        endpoint_source_preserved_by_actual_complete_emitter=True,
        endpoint_closing_heads_may_be_arbitrary=True,
        endpoint_source_zero_supported=True,
        fold_static_saving_T=12,
        fold_exact_mean_saving_fraction='48923/4096',
        fold_exact_mean_saving_T=11.944091796875,
        last_seed_source_sha256=LAST_SEED_SOURCE_SHA256,
        last_seed_exact_component_mean_saving_fraction='5290812362725/68719476736',
        last_seed_exact_model_mean_saving_T=76.99145299156953,
        last_seed_static_saving_T=104,
        last_seed_inherited_zero_source_channel_preserved=True,
        last_seed_four_original_mask_payment_points_preserved=True,
        source_freeze_identity='NEW_V12_RECOVERY_COMPLETION_20261114',
        historical_V12_wrapper_identity_claimed=False,
        combined_exact_mean_saving_vs_V10_fraction='972482529/8388608',
        combined_exact_model_mean_saving_vs_V10_T=115.92895138263702,
        gauge_candidate_count_per_family=4096, gauge_cap=None, gauge_families=3,
        pivot_choices=[70, 69, 68], strict_family_ties_keep_oldest=True,
        gauge_selector_peak_classical_bits=provider.SELECTOR_PEAK_BITS,
        point_test_count=4026,
        scan_executed_T_law='11*(4026-max(full_mode_G70,full_mode_G69,full_mode_G68))',
        delivery_requires_common_input_failure_checks=True,
        primary_mean_requires_complete_measurement=True,
        pending_postpasses=['unchanged_supplied_retention', 'fresh_exact_affine_fusion_certificate'])
    if args.census:
        receipt = builder.report()
        assert (receipt['Q'], receipt['T']) == (890, 369781), (receipt['Q'], receipt['T'])
        receipt.update(status='COMPLETE_NEW_V12_RAW_RESOURCE_CENSUS_ONLY')
    else:
        memory_points = [dict(stage='completed_builder_before_finish', **build_v9.memory())]
        circuit = builder.finish_circuit()
        memory_points.append(dict(stage='finished_circuit_and_builder_live', **build_v9.memory()))
        del builder
        del stage
        gc.collect()
        memory_points.append(dict(stage='completed_builder_released_before_serialization', **build_v9.memory()))
        assert circuit.num_qubits == 890
        stats = circuit.operation_statistics()
        assert stats.num_toffoli_like == 369781 and 'Z_POW' not in stats
        transfer_path = args.receipt.with_name('raw_stream_compression.json')
        circuit, streamed = native_stream.transfer(circuit, args.out, transfer_path, 'compress')
        memory_points.append(dict(stage='native_gzip_serialization_complete', **build_v9.memory()))
        receipt = dict(status='COMPLETE_NEW_V12_RAW_NATIVE_STREAM_EMITTED_PENDING_PROOFS_AND_COMMON_DRAWS',
                       Q=circuit.num_qubits, static_T=stats.num_toffoli_like,
                       instructions=len(circuit), bits=circuit.num_bits,
                       bytes=streamed['uncompressed_bytes'], sha256=streamed['uncompressed_sha256'],
                       compressed_bytes=streamed['compressed_bytes'],
                       compressed_sha256=streamed['compressed_sha256'], raw_path=str(args.out),
                       raw_storage_format='native_KMB_in_deterministic_gzip',
                       uncompressed_raw_cache_created=False,
                       completed_builder_released_before_serialization=True,
                       raw_stream_receipt_sha256=native_stream.digest(transfer_path),
                       memory_points=memory_points)
    receipt.update(notice=NOTICE, contract=contract, window_tail_calls=window_calls,
                   scalar_tail_calls=scalar_calls, endpoint_normalizer_calls=endpoint_calls,
                   fold_closing_calls=fold_calls, last_seed_closing_calls=last_seed_calls,
                   stages=stages, seconds=time.monotonic()-began,
                   own_production_sources=build_v5.source_manifest())
    native_stream.write_receipt(args.receipt, receipt)
    print(json.dumps({key: value for key, value in receipt.items()
                      if key not in ('stages', 'peak_events', 'own_production_sources', 'gate_counts')},
                     indent=2), flush=True)


if __name__ == '__main__':
    main()
