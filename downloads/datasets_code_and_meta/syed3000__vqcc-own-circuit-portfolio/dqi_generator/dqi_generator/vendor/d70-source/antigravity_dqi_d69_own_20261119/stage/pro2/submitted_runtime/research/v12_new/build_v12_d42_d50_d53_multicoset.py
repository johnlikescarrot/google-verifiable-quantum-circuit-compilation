#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Cumulative whole-decoder builder for V12 + Design 42 + Design 50 + Design 53 (+ Optional Design 37):
  - Design 42 (`subfield64_norm_upgrade.py`): `-1,196` raw & net post-pass static T (`-1,162.74` mean T).
  - Design 50 (`window_distributive_upgrade.py`): `-672` raw static T / `-400` true `finish_v12.py` net post-pass static & mean T
    (`retain_pass.py` holds shorten from `240 -> 80` T and `fusion` drops `112 -> 0` T inside the 4 window pairs).
  - Design 53 (`zero_witness_norm_upgrade.py`): **`-458` raw static T AND `-458` net post-pass static T** (`-442.00` mean T,
    100% orthogonal to `retain_pass.py = -80` T and `reopen_affine_product_fusion = 0` T!).
  - Cumulative (`--pivots 3`, D42 + D50 + D53):
    `Q = 890`, `raw_static_T = 367,455` (`-2,326` raw static T vs V12),
    `postpass_static_T = 367,375` (`-2,054` true `finish_v12.py` net post-pass static T vs V12's `369,429`),
    `mean_T = 366,501.12` (`-2,004.74` mean T vs V12, `DQI = 3.45830e11`).
  - Cumulative (`--pivots 70`, D42 + D50 + D53 + D37):
    `Q = 890`, `raw_static_T = 367,477`, `postpass_static_T = 367,397`,
    `mean_T = 366,484.85` (`-2,021.01` mean T vs V12, `DQI = 3.45814e11`).

Drop `subfield64_norm_upgrade.py`, `window_distributive_upgrade.py`, `zero_witness_norm_upgrade.py`,
`multicoset_pivot_mode.py`, and `build_v12_d42_d50_d53_multicoset.py` into `v12/research/v12_new/`, then run:

  /usr/bin/python3.13 -B research/v12_new/build_v12_d42_d50_d53_multicoset.py \
      --pivots 3 --out work_d53/raw.kmb.gz --receipt work_d53/receipts/raw.build.json
  /usr/bin/python3.13 -B research/v12_new/finish_v12.py \
      work_d53/raw.kmb.gz work_d53/dqi_v12_d42_d50_d53.kmb \
      --work work_d53 --receipt-dir work_d53/receipts
  /usr/bin/python3.13 -B pkg/competition/verifiers/dqi/verify_submission_dqi.py work_d53/dqi_v12_d42_d50_d53.kmb
"""
from pathlib import Path
import argparse
import ast
import gc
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
    import numpy  # noqa: F401 — preload before version_info shim on Python < 3.12
    if 'kickmix' not in sys.modules:
        for rel in ('../../carbon_dqi_web/runtime/kickmix_cp311/unpacked', '../carbon_dqi_web/runtime/kickmix_cp311/unpacked'):
            cand = (HERE / rel).resolve()
            if cand.exists():
                sys.path.insert(0, str(cand))
                import hashlib as _hl
                if not hasattr(_hl, 'file_digest'):
                    def _fd(fobj, digest):
                        h = _hl.new(digest) if isinstance(digest, str) else digest()
                        while ch := fobj.read(1 << 20):
                            h.update(ch)
                        return h
                    _hl.file_digest = _fd
                if not hasattr(Path, 'is_relative_to'):
                    Path.is_relative_to = lambda self, other: str(self.resolve()).startswith(str(Path(other).resolve()))
                import kickmix  # noqa: F401
                break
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
    d42_info = subfield64_norm_upgrade.install(pipeline, key)
    d50_info = window_distributive_upgrade.install(pipeline, key)
    d53_info = zero_witness_norm_upgrade.install(pipeline, key)
    if num_pivots != 3:
        import multicoset_pivot_mode
        provider = multicoset_pivot_mode.install(pipeline, num_pivots=num_pivots, use_compact_comparator=True)
    return (
        Full, pipeline, key, window_calls, scalar_calls, provider,
        calls, fold_calls, last_seed_calls, d42_info, d50_info, d53_info,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--v12-root', type=Path, default=None)
    parser.add_argument('--pivots', type=int, default=3, help='3 for D42+D50+D53 (default), or 2..70 for D42+D50+D53+D37')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--receipt', type=Path, required=True)
    parser.add_argument('--census', action='store_true')
    args = parser.parse_args()

    v12_root = _resolve_v12_root(args.v12_root)
    notice = Path(__file__).read_text().splitlines()[1][2:]
    print(notice, flush=True)
    began = time.monotonic()

    (
        Full, pipeline, key, window_calls, scalar_calls, provider,
        endpoint_calls, fold_calls, last_seed_calls, d42_info, d50_info, d53_info,
    ) = configure(v12_root, args.pivots)
    import kickmix as km
    import native_stream

    if args.census:
        from endpoint_allocation_counter import CountingBuilder
        _noop = lambda *a, **kw: None
        for _m in ('x', 'cx', 'cz', 'z', 'swap', 'hmr', 'bit_store', 'reset', 'info_tag'):
            setattr(CountingBuilder, _m, _noop)
        import compact_mode as _CM
        _orig_mwc = _CM.mode_with_count

        def _fast_census_mwc(bldr, words, ratios=None, *, stage=lambda _: None, label='mode', compact_comparator=True):
            if not isinstance(bldr, CountingBuilder):
                return _orig_mwc(bldr, words, ratios, stage=stage, label=label, compact_comparator=compact_comparator)
            tmp_peak = bldr.alloc_bits(_CM.SINGLE_MODE_PEAK_BITS - 24)
            stage(f'{label}_census_sort_peak')
            bldr.free(tmp_peak)
            return bldr.alloc_bits(12), bldr.alloc_bits(12), dict(
                label=label, candidate_count=4096, real_comparisons=_CM.REAL_COMPARISONS,
                peak_bits=_CM.SINGLE_MODE_PEAK_BITS, static_T=0, additional_qubits=0,
            )

        _CM.mode_with_count = _fast_census_mwc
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
        row = dict(stage=label, live_Q=builder.num_allocated_qubits, seconds=time.monotonic() - began)
        stages.append(row)
        if isinstance(label, str):
            print(json.dumps(row), flush=True)

    contract = Full.Full.emit(builder, syndromes, masks, pipeline, key, stage)
    assert builder.num_allocated_qubits == 840
    assert sorted(row['n'] for row in window_calls) == [12, 15]
    assert [row['n'] for row in scalar_calls] == [1]
    assert [row['kind'] for row in endpoint_calls] == ['prefix', 'closing']
    assert len(fold_calls) == 1 and len(last_seed_calls) == 1

    extra_cells = 0
    if args.pivots != 3:
        spec = provider.geometry()
        active_cosets = sorted({d['coset'] for d in spec['families']}, reverse=True)
        extra_cells = len(active_cosets) - 1
    expected_raw_T = 369781 - 1196 - 672 - 458 + 11 * extra_cells
    expected_postpass_T = expected_raw_T - 80

    contract.update(
        design42_subfield64_upgrade=d42_info,
        design50_window_distributive_upgrade=d50_info,
        design53_zero_witness_norm_upgrade=d53_info,
        cumulative_raw_static_T_saved_at_3pivots=2326,
        cumulative_finish_v12_postpass_static_T_saved_at_3pivots=2054,
        expected_retain_pass_saving_T=80,
        expected_affine_fusion_saving_T=0,
        num_pivots=args.pivots,
        expected_raw_static_T=expected_raw_T,
        expected_postpass_static_T=expected_postpass_T,
    )

    args.receipt.parent.mkdir(parents=True, exist_ok=True)
    if args.census:
        receipt = builder.report()
        assert (receipt['Q'], receipt['T']) == (890, expected_raw_T), (receipt['Q'], receipt['T'], expected_raw_T)
        receipt.update(
            notice=notice,
            status='COMPLETE_V12_D42_D50_D53_MULTICOSET_RAW_CENSUS_PASS',
            contract=contract,
            seconds=time.monotonic() - began,
        )
        args.receipt.write_text(json.dumps(receipt, indent=2) + '\n')
        print(json.dumps({k: v for k, v in receipt.items() if k not in ('stages', 'peak_events', 'gate_counts')}, indent=2))
    else:
        circuit = builder.finish_circuit()
        assert circuit.num_qubits == 890
        assert circuit.operation_statistics().num_toffoli_like == expected_raw_T
        del builder
        gc.collect()
        args.out.parent.mkdir(parents=True, exist_ok=True)
        stream_info = native_stream.write_gzip_kmb(circuit, args.out)
        receipt = dict(
            notice=notice,
            status='COMPLETE_V12_D42_D50_D53_MULTICOSET_RAW_EMISSION_PASS',
            Q=circuit.num_qubits,
            raw_static_T=circuit.operation_statistics().num_toffoli_like,
            expected_postpass_static_T=expected_postpass_T,
            bits=circuit.num_bits,
            instructions=len(circuit),
            stream=stream_info,
            contract=contract,
            seconds=time.monotonic() - began,
        )
        args.receipt.write_text(json.dumps(receipt, indent=2) + '\n')
        print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    main()
