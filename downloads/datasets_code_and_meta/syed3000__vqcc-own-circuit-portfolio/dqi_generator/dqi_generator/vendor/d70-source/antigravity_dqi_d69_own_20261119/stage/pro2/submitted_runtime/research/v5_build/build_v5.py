#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Complete V5 composition of independently checked, exact V4 improvements.

The raw emitter composes the same V4 key/outer/scan with the matched padding
phase repayment and endpoint cache/direct-square wrapper. Retention and the
certified gate-fusion rewrite are explicit subsequent build stages. No board
draw, official salt panel, full 102400-shot panel, or submission is performed.
"""
from pathlib import Path
import argparse
import hashlib
import json
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / 'research' / folder)
               for folder in ('lead', 'algorithm', 'arithmetic', 'space')]
NOTICE = Path(__file__).read_text().splitlines()[1][2:]


def configure():
    import build_repeated_full as Full
    pipeline, key = Full.configure()
    import reopen_endpoint_cache_square_local as Endpoint
    import reopen_padding_norm_phase as PaddingPhase
    # The partial repeated key delegates the local polynomial chart here.
    # Its local_call still supplies the actual fresh padding coefficient.
    assert key.P.Base.Local.__name__ == 'two_endpoint_local_fused_aligned18'
    key.P.Base.Local = Endpoint
    PaddingPhase.install(key)
    assert pipeline.NewScan.geometry is key.geometry
    return Full, pipeline, key


def source_manifest():
    paths = {Path(__file__).resolve()}
    for module in tuple(sys.modules.values()):
        filename = getattr(module, '__file__', None)
        if not filename:
            continue
        path = Path(filename).resolve()
        if (path.is_relative_to(ROOT / 'research')
                and '/dqi_source/' not in str(path) and path.suffix == '.py'):
            paths.add(path)
    return {path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(paths)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--receipt', type=Path, required=True)
    parser.add_argument('--census', action='store_true')
    parser.add_argument('--ceiling', type=int, default=890)
    args = parser.parse_args()
    print(NOTICE, flush=True)
    began = time.monotonic()
    Full, pipeline, key = configure()
    import kickmix as km
    if args.census:
        from endpoint_allocation_counter import CountingBuilder
        builder = CountingBuilder(args.ceiling)
    else:
        builder = km.CircuitBuilder()
        builder.set_max_qubits(args.ceiling)
    syndromes = [builder.create_quantum_register(12, f'S{i}') for i in range(70)]
    masks = [builder.create_classical_register(12, f'E{i}') for i in range(4095)]
    stages = []

    def stage(label):
        if args.census:
            builder.stage(label)
        row = dict(stage=label, live_Q=builder.num_allocated_qubits,
                   seconds=time.monotonic() - began)
        stages.append(row)
        if isinstance(label, str):
            print(json.dumps(row), flush=True)

    contract = Full.Full.emit(builder, syndromes, masks, pipeline, key, stage)
    assert builder.num_allocated_qubits == 840
    contract.update(
        layout='3 ordinary singletons + 15 repeated pairs + 0/infinity; fresh late padding factors',
        exact_changes=['endpoint_shared_norm_cache_and_direct_squared_seed',
                       'eight_matched_padding_flags_repaid_on_existing_norm'],
        inherited_domains='V4 cutoff, exceptional charts, finite zero domains, converter and scan unchanged',
        pending_postpasses=['unchanged_supplied_retention', 'fresh_exact_affine_fusion_certificate'],
    )
    if args.census:
        receipt = builder.report()
        receipt.update(status='COMPLETE_V5_RAW_EMITTER_RESOURCE_CENSUS_ONLY')
        assert receipt['Q'] == 890
        assert receipt['T'] == 370353 - 153 - 272, receipt['T']
    else:
        circuit = builder.finish_circuit()
        args.out.parent.mkdir(parents=True, exist_ok=True)
        circuit.to_file(args.out, format='kmb')
        with args.out.open('rb') as stream:
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        receipt = dict(status='COMPLETE_V5_RAW_BUILD_REQUIRES_RETENTION_FUSION_AND_SHORT_CHECK',
                       Q=circuit.num_qubits,
                       static_T=circuit.operation_statistics().num_toffoli_like,
                       instructions=len(circuit), bits=circuit.num_bits,
                       sha256=digest, bytes=args.out.stat().st_size, stages=stages)
        assert receipt['Q'] == 890
        assert receipt['static_T'] == 370353 - 153 - 272, receipt['static_T']
    receipt.update(notice=NOTICE, contract=contract, seconds=time.monotonic() - began,
                   own_production_modules=source_manifest(),
                   baseline_v4_sha256='e79077afc4a1285249b9324bd1825d907b3afc8f495d878f1112de21e4619fa3',
                   baseline_v4_retained_static_T=370113,
                   baseline_v4_raw_static_T=370353,
                   expected_component_mean_saving_T=262.0151346321945)
    args.receipt.parent.mkdir(parents=True, exist_ok=True)
    args.receipt.write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps({k: v for k, v in receipt.items()
                      if k not in ('stages', 'peak_events', 'gate_counts', 'own_production_modules')},
                     indent=2), flush=True)


if __name__ == '__main__':
    main()
