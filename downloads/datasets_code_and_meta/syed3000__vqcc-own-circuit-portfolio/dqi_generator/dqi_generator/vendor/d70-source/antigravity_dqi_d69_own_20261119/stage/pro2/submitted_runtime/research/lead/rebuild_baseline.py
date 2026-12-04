#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Relocatable, unchanged cutoff-17 reconstruction with stage observations."""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import sys
import time

NOTICE = "Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research."
ROOT = Path(__file__).resolve().parents[2]

def initialize():
    src = ROOT / 'research/common/dqi_source/src'
    official = src / 'pro1_controller_bundle/1_task/official'
    verifier = src / 'pro1_controller_bundle/1_task/verifiers/dqi'
    official.mkdir(parents=True, exist_ok=True)
    verifier.mkdir(parents=True, exist_ok=True)
    for old, new in [(ROOT/'pkg/competition/kickmix/kickmix.so', official/'kickmix.so'),
                     (ROOT/'pkg/competition/verifiers/dqi/verify_submission_dqi.py', verifier/'verify_submission_dqi.py')]:
        if not new.exists():
            shutil.copyfile(old, new)
        assert hashlib.sha256(old.read_bytes()).digest() == hashlib.sha256(new.read_bytes()).digest()
    sys.path.insert(0, str(official))
    sys.path.insert(0, str(src/'controller_work/after_v3/integration_v7'))
    import v7_pipeline as pipeline
    pipeline.configure()
    return pipeline

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', type=Path, default=ROOT/'research/common/cut17.kmb')
    p.add_argument('--cutoff', type=int, default=17)
    p.add_argument('--ledger-only', action='store_true')
    args = p.parse_args()
    pipeline = initialize()
    if args.ledger_only:
        print(json.dumps({'notice': NOTICE, 'source_ledger': pipeline.source_ledger()}, indent=2))
        return
    import kickmix as km
    original = pipeline.First3.emit_prefix
    def cutoff_prefix(builder, words, carry, *, j_min=15, **kwargs):
        return original(builder, words, carry, j_min=args.cutoff, **kwargs)
    pipeline.First3.emit_prefix = cutoff_prefix
    builder = km.CircuitBuilder()
    builder.set_max_qubits(889)
    syndromes = [builder.create_quantum_register(12, f'S{i}') for i in range(70)]
    masks = [builder.create_classical_register(12, f'E{i}') for i in range(4095)]
    begun = time.monotonic()
    stages = []
    def stage(label):
        row = {'stage': label, 'live_Q_at_boundary': builder.num_allocated_qubits,
               'elapsed_seconds': time.monotonic()-begun}
        stages.append(row)
        if len(stages) < 8 or 'scan' in label or 'restored' in label:
            print(json.dumps(row), flush=True)
    pipeline.emit(builder, syndromes, masks, j_min=15, scan_positions=4095, stage=stage)
    assert builder.num_allocated_qubits == 840
    circuit = builder.finish_circuit()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    circuit.to_file(args.out, format='kmb')
    with args.out.open('rb') as f:
        digest = hashlib.file_digest(f, 'sha256').hexdigest()
    result = {'notice': NOTICE, 'status':'MEASURED_BUILD_ONLY', 'cutoff':args.cutoff,
              'Q':circuit.num_qubits, 'static_T':circuit.operation_statistics().num_toffoli_like,
              'instructions':len(circuit), 'bits':circuit.num_bits,
              'sha256':digest, 'bytes':args.out.stat().st_size,
              'elapsed_seconds':time.monotonic()-begun, 'stages':stages}
    args.out.with_suffix('.build.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='stages'}), flush=True)
    if args.cutoff==17:
        assert digest=='cc0d7d25db72e90130c7c739f874a7ac611751791ee6e6c765d4d881c01b7a52'

if __name__ == '__main__':
    main()
