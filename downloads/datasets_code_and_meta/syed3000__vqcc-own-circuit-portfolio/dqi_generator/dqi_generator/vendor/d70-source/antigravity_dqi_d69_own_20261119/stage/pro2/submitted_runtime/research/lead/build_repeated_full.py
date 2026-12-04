#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Build the complete fifteen-pair decoder with exact terminal padding.

The generator uses only supplied source and our own derived components.
It does not run any verification panel or submit a circuit.
"""
from pathlib import Path
import argparse
import hashlib
import importlib
import json
import sys
import time
import build_hybrid as Full
from score_model import NOTICE

ROOT = Path(__file__).resolve().parents[2]


def configure():
    pipeline, _ = Full.configure('hybrid_key_fused_aligned18')
    key = importlib.import_module('reopen_full_repeated_key')
    pipeline.NewScan.geometry = key.geometry
    assert pipeline.Adaptive.OriginalScan is pipeline.NewScan
    return pipeline, key


def own_source_hashes():
    paths = {Path(__file__).resolve()}
    for module in tuple(sys.modules.values()):
        filename = getattr(module, '__file__', None)
        if not filename:
            continue
        path = Path(filename).resolve()
        if path.is_relative_to(ROOT / 'research') and '/dqi_source/' not in str(path) and path.suffix == '.py':
            paths.add(path)
    return {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(paths)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, default=ROOT / 'research/candidates/repeated_full_raw.kmb')
    parser.add_argument('--census', action='store_true')
    parser.add_argument('--ceiling', type=int, default=890)
    args = parser.parse_args()
    began = time.monotonic()
    pipeline, key = configure()
    import kickmix as km
    if args.census:
        from endpoint_allocation_counter import CountingBuilder
        builder = CountingBuilder(args.ceiling)
    else:
        builder = km.CircuitBuilder()
        builder.set_max_qubits(args.ceiling)
    syndromes = [builder.create_quantum_register(12, 'S' + str(i)) for i in range(70)]
    masks = [builder.create_classical_register(12, 'E' + str(i)) for i in range(4095)]
    stages = []

    def stage(label):
        if args.census:
            builder.stage(label)
        row = dict(stage=label, live_Q=builder.num_allocated_qubits,
                   seconds=time.monotonic() - began)
        stages.append(row)
        if len(stages) < 5 or (isinstance(label, str) and ('repeated_' in label or 'hybrid_' in label)):
            print(json.dumps(row), flush=True)

    contract = Full.emit(builder, syndromes, masks, pipeline, key, stage)
    contract['layout'] = '3 ordinary singletons + 15 repeated pairs + 0/infinity; fresh late padding factors'
    contract['early_zero_policy'] = 'The inherited weight<17 exclusion and finite nonterminal zero domains remain. Analytical numerator and tail-D bounds are separate from endpoint/converter risks.'
    args.out.parent.mkdir(parents=True, exist_ok=True)
    if args.census:
        result = builder.report()
        result.update(notice=NOTICE, status='COMPLETE_EMITTER_RESOURCE_CENSUS_ONLY',
                      contract=contract, seconds=time.monotonic() - began,
                      own_production_modules=own_source_hashes())
        destination = args.out.with_suffix('.census.json')
    else:
        circuit = builder.finish_circuit()
        circuit.to_file(args.out, format='kmb')
        with args.out.open('rb') as stream:
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        result = dict(notice=NOTICE, status='COMPLETE_BUILD_REQUIRES_FAST_CHECKS',
                      contract=contract, Q=circuit.num_qubits,
                      static_T=circuit.operation_statistics().num_toffoli_like,
                      instructions=len(circuit), bits=circuit.num_bits, sha256=digest,
                      bytes=args.out.stat().st_size, seconds=time.monotonic() - began,
                      stages=stages, own_production_modules=own_source_hashes())
        destination = args.out.with_suffix('.build.json')
    destination.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items()
                      if k not in ('stages', 'peak_events', 'gate_counts', 'own_production_modules')}, indent=2), flush=True)


if __name__ == '__main__':
    main()
