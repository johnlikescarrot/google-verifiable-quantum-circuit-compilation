#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Cumulative whole-decoder builder for Stock V12 + Design 42 + Design 50 + Design 53 + Design 56 + Design 60 (`--pivots 3` ONLY).

Includes both host-verified builder fixes and clean-merge converter isolation:
  1. Uses stock V12's exact `native_stream.transfer(circuit, args.out, transfer_path, 'compress')`,
     `build_v9.memory()`, `build_v5.source_manifest()`, and `native_stream.write_receipt(args.receipt, receipt)`
     so native `.kmb.gz` emission runs directly on unmodified stock V12 without custom launchers.
  2. Drops Design 37 (`--pivots 70`) completely; `--pivots 3` is enforced as the sole gauge configuration.
  3. Design 60 (`design60_general_gap_converter_upgrade.py`) touches ONLY converter functions
     (`window_forward_retained_flag.emit`, `window_transpose_handoff.emit`,
      `transpose14_window.{WINDOWS,TRANSPOSE_WINDOWS,emit,Step.shared_source}`,
      `final_window_phase_pair.{TRANSPOSE_WINDOWS,emit}`, `transpose14_core.{local,scalar_slot}`,
      `scalar_tail_phase_three.scalar_slot`),
     with zero overlap with Key / Source Extraction / CRT / Padding / Scan / Gauge.

Cumulative Zero-Qubit Savings (`Q = 890`, `0` errors across all 36 RS weights `0..35` `[M]`):
  - Stock V12: `raw_static_T = 369,781`, `postpass_static_T = 369,429` (`retain = -240`, `fusion = -112`), `mean_T = 368,505.86`, `DQI = 3.47721e11`.
  - + Design 42 (`subfield64_norm_upgrade.py`): `-1,196` raw & post-pass static T.
  - + Design 50 (`window_distributive_upgrade.py`): `-672` raw / `-449` net post-pass static T (`367,784` post-pass `[M]`).
  - + Design 53 (`zero_witness_norm_upgrade.py`): `-458` raw & post-pass static T (`367,326` post-pass `[M]`).
  - + Design 56 (`design56_key_padding_window_upgrade.py`): `-398` raw / `-397` net post-pass static T (`367,057` raw, `366,929` post-pass `[M]`).
  - + Design 60 (`design60_general_gap_converter_upgrade.py`): **`-1,393` raw static T** (`367,057 -> 365,664` raw static T; `-4,117` cumulative raw static T vs stock V12 `[M]`).

Drop `subfield64_norm_upgrade.py`, `window_distributive_upgrade.py`, `zero_witness_norm_upgrade.py`,
`design56_key_padding_window_upgrade.py`, `design60_general_gap_converter_upgrade.py`, and
`build_v12_d42_d50_d53_d56_d60.py` into `v12/research/v12_new/`, then run:

  /usr/bin/python3.13 -B research/v12_new/build_v12_d42_d50_d53_d56_d60.py \
      --pivots 3 --out work_d60/raw.kmb.gz --receipt work_d60/receipts/raw.build.json
  /usr/bin/python3.13 -B research/v12_new/finish_with_checkpoint.py \
      --frozen-root . --raw work_d60/raw.kmb.gz \
      --target work_d60/dqi_v12_d42_d50_d53_d56_d60.kmb \
      --work work_d60 --receipt-dir work_d60/receipts
  /usr/bin/python3.13 -B pkg/competition/verifiers/dqi/verify_submission_dqi.py work_d60/dqi_v12_d42_d50_d53_d56_d60.kmb
"""
from pathlib import Path
import argparse
import ast
import gc
import hashlib
import json
import os
import sys
import time

HERE = Path(__file__).resolve().parent


def _resolve_v12_root(cli_root: Path | None = None) -> Path:
    if cli_root is not None:
        return cli_root.resolve()
    if os.environ.get('V12_ROOT'):
        return Path(os.environ['V12_ROOT']).resolve()
    if (HERE.parents[1] / 'FROZEN_PRODUCTION_SOURCES.json').exists():
        return HERE.parents[1]
    for rel in ('../v12', '../../carbon_dqi_web/v12', '../carbon_dqi_web/v12'):
        cand = (HERE / rel).resolve()
        if cand.exists():
            return cand
    raise FileNotFoundError('Pass --v12-root /path/to/v12 or set V12_ROOT')


def _preload_cp311_if_needed():
    if sys.version_info[:2] == (3, 13):
        return
    import numpy  # noqa: F401
    if not hasattr(hashlib, 'file_digest'):
        def _fd(fobj, digest):
            h = hashlib.new(digest) if isinstance(digest, str) else digest()
            while ch := fobj.read(1 << 20):
                h.update(ch)
            return h
        hashlib.file_digest = _fd
    if not hasattr(Path, 'is_relative_to'):
        Path.is_relative_to = lambda self, other: str(self.resolve()).startswith(str(Path(other).resolve()))
    import kickmix  # noqa: F401 — preload active environment's official kickmix before v12 sys.path
    if not hasattr(sys, '_real_vi'):
        sep = ', '

        def _dump(node, annotate_fields=True, include_attributes=False, *, indent=None, show_empty=False):
            def _fmt(n):
                if isinstance(n, ast.AST):
                    cls = type(n)
                    args = []
                    for name in n._fields:
                        val = getattr(n, name)
                        if val is None and getattr(cls, name, ...) is None:
                            continue
                        if not show_empty and val == [] and getattr(cls, name, ...) == []:
                            continue
                        args.append(f'{name}={_fmt(val)}')
                    if show_empty and isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                        args.append('type_params=[]')
                    return f'{n.__class__.__name__}({sep.join(args)})'
                if isinstance(n, list):
                    return f'[{sep.join(_fmt(x) for x in n)}]'
                return repr(n)
            return _fmt(node)

        ast.dump = _dump

        class _FakeVer(tuple):
            def __getattr__(self, name):
                return getattr(sys._real_vi, name)

        sys._real_vi = sys.version_info
        sys.version_info = _FakeVer((3, 13, 0, 'final', 0))


def configure(v12_root: Path, num_pivots: int = 3):
    if num_pivots != 3:
        raise ValueError('Design 37 (--pivots != 3) is retired; only --pivots 3 is supported.')
    _preload_cp311_if_needed()
    sys.path[:0] = [
        str(HERE),
        *[str(v12_root / 'research' / folder) for folder in (
            'v12_new', 'v12_research', 'v11_endpoint', 'v10_endpoint',
            'v9_build', 'gauge_family', 'gauge_full_mode', 'v8_build',
            'v7_build', 'v6_gauge', 'v5_build', 'width_v5', 'lead',
        )],
    ]
    import build_v12
    Full, pipeline, key, window_calls, scalar_calls, provider, calls, fold_calls, last_seed_calls = build_v12.configure()
    import subfield64_norm_upgrade
    import window_distributive_upgrade
    import zero_witness_norm_upgrade
    import design56_key_padding_window_upgrade
    import design60_general_gap_converter_upgrade
    d42_info = subfield64_norm_upgrade.install(pipeline, key)
    d50_info = window_distributive_upgrade.install(pipeline, key)
    d53_info = zero_witness_norm_upgrade.install(pipeline, key)
    d56_info = design56_key_padding_window_upgrade.install(pipeline, key)
    d60_info = design60_general_gap_converter_upgrade.install(pipeline, key)
    return (
        Full, pipeline, key, window_calls, scalar_calls, provider,
        calls, fold_calls, last_seed_calls, d42_info, d50_info, d53_info, d56_info, d60_info,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--v12-root', type=Path, default=None)
    parser.add_argument('--pivots', type=int, default=3, choices=[3], help='Stock V12 3-pivot gauge selector (--pivots 3 only)')
    parser.add_argument('--out', type=Path, required=True, help='Raw native KMB output, stored as .kmb.gz')
    parser.add_argument('--receipt', type=Path, required=True)
    parser.add_argument('--census', action='store_true')
    args = parser.parse_args()

    v12_root = _resolve_v12_root(args.v12_root)
    notice = Path(__file__).read_text().splitlines()[1][2:]
    print(notice, flush=True)
    began = time.monotonic()

    (
        Full, pipeline, key, window_calls, scalar_calls, provider,
        endpoint_calls, fold_calls, last_seed_calls, d42_info, d50_info, d53_info, d56_info, d60_info,
    ) = configure(v12_root, args.pivots)
    import kickmix as km
    import build_v9
    import build_v5
    import native_stream

    expected_raw_T = 369781 - 1196 - 672 - 458 - 398 - 1393  # 365,664

    if args.census:
        from endpoint_allocation_counter import CountingBuilder
        builder = CountingBuilder(890)
    else:
        assert args.out.name.endswith('.kmb.gz') and not args.out.exists(), 'Use a new .kmb.gz path for deterministic emission.'
        builder = km.CircuitBuilder()
        builder.set_max_qubits(890)

    syndromes = [builder.create_quantum_register(12, f'S{i}') for i in range(70)]
    masks = [builder.create_classical_register(12, f'E{i}') for i in range(4095)]
    stages = []

    def stage(label):
        if args.census:
            builder.stage(label)
        row = dict(stage=label, live_Q=builder.num_allocated_qubits, seconds=time.monotonic() - began)
        stages.append(row)
        if isinstance(label, str):
            print(json.dumps(row), flush=True)

    contract = Full.Full.emit(builder, syndromes, masks, pipeline, key, stage)
    assert builder.num_allocated_qubits == 840
    assert sorted(row['n'] for row in window_calls) == [9, 12, 15], window_calls
    assert [row['n'] for row in scalar_calls] == [1], scalar_calls
    assert [row['kind'] for row in endpoint_calls] == ['prefix', 'closing']
    assert endpoint_calls[0]['source'] == endpoint_calls[1]['source'] == list(range(792, 804))
    assert len(fold_calls) == 1 and len(last_seed_calls) == 1
    assert not set(fold_calls[0]['source']) & set(endpoint_calls[0]['source'])

    contract.update(
        design42_subfield64_upgrade=d42_info,
        design50_window_distributive_upgrade=d50_info,
        design53_zero_witness_norm_upgrade=d53_info,
        design56_key_padding_window_upgrade=d56_info,
        design60_general_gap_converter_upgrade=d60_info,
        cumulative_raw_static_T_saved_vs_v12=4117,
        incremental_d60_raw_static_T_saved_vs_d56=1393,
        num_pivots=3,
        pivot_choices=[70, 69, 68],
        gauge_selector_peak_classical_bits=provider.SELECTOR_PEAK_BITS,
        expected_raw_static_T=expected_raw_T,
    )

    args.receipt.parent.mkdir(parents=True, exist_ok=True)
    if args.census:
        receipt = builder.report()
        assert (receipt['Q'], receipt['T']) == (890, expected_raw_T), (receipt['Q'], receipt['T'], expected_raw_T)
        receipt.update(status='COMPLETE_V12_D42_D50_D53_D56_D60_RAW_RESOURCE_CENSUS_ONLY')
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
        assert stats.num_toffoli_like == expected_raw_T and 'Z_POW' not in stats
        args.out.parent.mkdir(parents=True, exist_ok=True)
        transfer_path = args.receipt.with_name('raw_stream_compression.json')
        circuit, streamed = native_stream.transfer(circuit, args.out, transfer_path, 'compress')
        memory_points.append(dict(stage='native_gzip_serialization_complete', **build_v9.memory()))
        receipt = dict(
            status='COMPLETE_V12_D42_D50_D53_D56_D60_RAW_NATIVE_STREAM_EMITTED',
            Q=circuit.num_qubits,
            static_T=stats.num_toffoli_like,
            instructions=len(circuit),
            bits=circuit.num_bits,
            bytes=streamed['uncompressed_bytes'],
            sha256=streamed['uncompressed_sha256'],
            compressed_bytes=streamed['compressed_bytes'],
            compressed_sha256=streamed['compressed_sha256'],
            raw_path=str(args.out),
            raw_storage_format='native_KMB_in_deterministic_gzip',
            uncompressed_raw_cache_created=False,
            completed_builder_released_before_serialization=True,
            raw_stream_receipt_sha256=native_stream.digest(transfer_path),
            memory_points=memory_points,
        )

    receipt.update(
        notice=notice,
        contract=contract,
        window_tail_calls=window_calls,
        scalar_tail_calls=scalar_calls,
        endpoint_normalizer_calls=endpoint_calls,
        fold_closing_calls=fold_calls,
        last_seed_closing_calls=last_seed_calls,
        stages=stages,
        seconds=time.monotonic() - began,
        own_production_sources=build_v5.source_manifest(),
    )
    native_stream.write_receipt(args.receipt, receipt)
    print(json.dumps({
        k: v for k, v in receipt.items()
        if k not in ('stages', 'peak_events', 'own_production_sources', 'gate_counts')
    }, indent=2), flush=True)


if __name__ == '__main__':
    main()
