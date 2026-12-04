#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Exact submitted D56+724 parent with only the retained-child affine phase.

The changed function is the literal independently audited make_owner AST.
No width owner, older retiming, source chart, or consumer kernel is installed.
The full original70 Full.emit is counted or emitted once in a fresh process.
Fresh retention/fusion/measure-first and paired checks remain separate gates.
"""
from collections import Counter
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
import argparse
import ast
import gc
import hashlib
import json
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT/'agents/width_integration'))
import submitted_d56_packet_builder as Bank

NOTICE = Path(__file__).read_text().splitlines()[1][2:]
OWNER = ROOT/'agents/poles_gaps_collisions/nonsplit_retained_affine_norm.py'
OWNER_SHA = '46be7cd76c31049bc38c329f61f81c589e629e934226bd20673feb79cf22cd43'
OWNER_AST = '459b8c2a6d362dcef1087001f54b37bf5f3c31722b4e1ff20f1587406d729416'
PARENT_NATIVE_SHA = '4c4b3ffb6e7e877fbb918828316fbdfb74bf53d8c15af02d399b26a324749f12'
EXPECTED_RAW_T, EXPECTED_Q = 366213, 890
PINS = {
    'agents/width_integration/submitted_d56_packet_builder.py': 'e3cd29cdd1239d5913bb0787c4cc139fcadae46c049572af9f65c4ebf8c93428',
    'agents/width_integration/submitted_d56_packet_census.json': '34a25e55520b884eb7c9e642548d3334696b09b3a8316bff67740e2697cc368a',
    'agents/poles_gaps_collisions/nonsplit_retained_affine_norm.py': OWNER_SHA,
    'root_audits/audit_submitted_affine_child_norm.py': 'cbaf9071707e25197b21c5fa3dfdda01438b1de09c7c9ea90a746f6b57caa1e0',
    'root_audits/audit_submitted_affine_child_norm.json': '9dd75998f868c5af65c3b19b4f2cdc2f2db7117b08c8d740f9e9935a483a3c6c',
    'root_audits/audit_submitted_affine_child_norm_four_targets.py': '298026844db1211ebb598793438a3493c061f5b3f0e065b751adf1f19f3e8cb2',
    'root_audits/audit_submitted_affine_child_norm_four_targets.json': 'c49f01de1e5a592743dbc318c80c43180487e2ea6fd6ed3f21fe28a06f40fc84',
}


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def verify_pins():
    for relative, expected in PINS.items():
        assert sha(ROOT/relative) == expected, relative
    target_scopes = {}
    for name in ('audit_submitted_affine_child_norm.json',
                 'audit_submitted_affine_child_norm_four_targets.json'):
        receipt = json.loads((ROOT/'root_audits'/name).read_text())
        assert receipt['literal_function_AST_sha256'] == OWNER_AST
        for component in receipt['components']:
            assert component['byte_rebuilt']
            assert component['original_norm_and_retained_child_checked_at_phase_payment']
            assert not any(any(row['errors'].values()) for row in component['checks'])
            assert component['prior_T']-component['new_T'] == component['cut_T'] == 8
            if component['target_count'] in (2, 4):
                assert (component['prior_T'], component['new_T']) == (261, 253)
            target_scopes[component['target_count']] = component['native_sha256']
    assert {2, 4} <= set(target_scopes)
    return target_scopes


def retarget(env):
    """Load only the unchanged owned emitter into submitted-runtime primitives."""
    arithmetic = env.key.P.Seam.Div.A
    assert Path(arithmetic.__file__).resolve().is_relative_to(ROOT/'submitted_runtime')
    import tower_inverse as Tower
    from quantum_reciprocal import xor_linear
    from scalar_inverse_phase import phase_inverse_six
    namespace = dict(A=arithmetic, ORIGINAL=arithmetic.phase_affine_quotient,
        Packet=SimpleNamespace(CountingBuilder=env.Count), xor_linear=xor_linear,
        phase_inverse_six=phase_inverse_six)
    for name in ('quadratic_basis', 'apply_inplace_linear', 'init_norm', 'erase_norm',
                 'xor_product', 'phase_product', 'kernel'):
        namespace[name] = getattr(Tower, name)
    node = next(node for node in ast.parse(OWNER.read_text()).body
                if isinstance(node, ast.FunctionDef) and node.name == 'make_owner')
    digest = hashlib.sha256(ast.dump(node, include_attributes=False).encode()).hexdigest()
    assert digest == OWNER_AST
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(OWNER), 'exec'), namespace)
    return arithmetic, namespace['make_owner']


@contextmanager
def binding(env, events):
    arithmetic, make_owner = retarget(env)
    original = arithmetic.phase_affine_quotient
    inverse_before = arithmetic.Prior.inverse_twelve_deferred
    phase_before = arithmetic.Phase12.phase_inverse_twelve_polynomial
    arithmetic.phase_affine_quotient = make_owner(events, capture=False)
    try:
        yield dict(original=Bank.function_record(original), owner_AST_sha256=OWNER_AST,
                   actual_arithmetic_source=Bank.function_record(original)['file'])
    finally:
        arithmetic.phase_affine_quotient = original
    assert arithmetic.Prior.inverse_twelve_deferred is inverse_before
    assert arithmetic.Phase12.phase_inverse_twelve_polynomial is phase_before


def emit(env, builder, events, packet_events, stage):
    words = [builder.create_quantum_register(12, f'S{j}') for j in range(70)]
    masks = [builder.create_classical_register(12, f'E{j}') for j in range(4095)]
    with Bank.Packet.binding(env.key, packet_events):
        with binding(env, events) as proof:
            contract = env.Full.Full.emit(builder, words, masks, env.pipeline, env.key, stage)
    assert builder.num_allocated_qubits == 840
    Bank.verify_installed(env)
    assert Counter(row['targets'] for row in events) == Counter({4: 14, 2: 1})
    assert all(row['has_constant'] and row['entry_resident_Q'] == 865 for row in events)
    assert all(row['saving_T'] == 8 for row in events)
    return contract, proof


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--census', action='store_true')
    parser.add_argument('--receipt', type=Path, required=True)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--saved-gate', type=Path)
    parser.add_argument('--saved-gate-sha256')
    args = parser.parse_args()
    assert not args.receipt.exists()
    began = time.monotonic()
    scopes = verify_pins()
    saved_gate = None
    if not args.census:
        assert args.out is not None and args.out.name.endswith('.kmb.gz') and not args.out.exists()
        assert args.saved_gate is not None and args.saved_gate_sha256 is not None
        assert sha(args.saved_gate) == args.saved_gate_sha256
        gate = json.loads(args.saved_gate.read_text())
        assert 'SAVED' in gate['status'] and sha(__file__) in json.dumps(gate)
        saved_gate = dict(path=str(args.saved_gate.resolve().relative_to(ROOT)),
                          sha256=args.saved_gate_sha256, status=gate['status'])
    env = Bank.configure()
    if args.census:
        Bank.Prior.fast_counter(env)
        builder = env.Count(EXPECTED_Q)
    else:
        builder = env.km.CircuitBuilder()
        builder.set_max_qubits(EXPECTED_Q)
    events, packet_events, stages = [], {}, []
    def stage(label):
        if args.census:
            builder.stage(label)
        if isinstance(label, str):
            row = dict(stage=label, live_Q=builder.num_allocated_qubits,
                       seconds=time.monotonic()-began)
            if args.census:
                row['T'] = builder.T
            stages.append(row)
            print(json.dumps(row), flush=True)
    contract, proof = emit(env, builder, events, packet_events, stage)
    report = dict(notice=NOTICE, source_sha256=sha(__file__), bindings=PINS,
        frozen_parent_native_sha256=PARENT_NATIVE_SHA,
        frozen_parent_raw_T=Bank.EXPECTED_RAW_T, expected_raw_T=EXPECTED_RAW_T,
        expected_Q=EXPECTED_Q, exact_owner_AST_sha256=OWNER_AST,
        root_audited_target_scope_natives=scopes, affine_binding=proof,
        actual_affine_calls=events, actual_affine_call_count=len(events),
        actual_affine_targets=dict(Counter(row['targets'] for row in events)),
        actual_affine_static_cut_T=sum(row['saving_T'] for row in events),
        packet_binding=packet_events, contract=contract, stages=stages,
        input_Q=840, return_Q=840, exact_original70_input=True,
        D42_D53_D56_function_objects_preserved=True,
        D56E_retiming_and_724_packet_each_counted_once=True,
        no_width_or_other_arithmetic_patch_installed=True,
        original_MF8_sites_not_applied=True, fresh_finishing_required=True,
        preserved_pre_emission_harness_failure='submitted_d56_affine_only_failed_scope01.log: the auxiliary zero-target proof has tariff177/169, whereas the actual two/four-target scopes have261/253; no emitter changed.',
        whole_mean_saving=None, whole_failure_rate_claim=False,
        saved_gate=saved_gate)
    if args.census:
        assert (builder.T, builder.Q, builder.num_allocated_qubits) == (EXPECTED_RAW_T, EXPECTED_Q, 840)
        assert all(row['actual_T'] == 253 for row in events)
        report.update(status='PASS_SUBMITTED_D56_PACKET_PLUS_AFFINE_ONLY_FULL_CENSUS',
            classification='MEASURED_COMPLETE_FULL_EMIT_STATIC_AND_ALLOCATION_CENSUS_NO_NATIVE',
            measured_raw_T=builder.T, measured_Q=builder.Q,
            measured_raw_saving_vs_frozen_parent_T=Bank.EXPECTED_RAW_T-builder.T,
            resource=builder.report(), native_emitted=False)
    else:
        circuit = builder.finish_circuit()
        assert (circuit.operation_statistics().num_toffoli_like, circuit.num_qubits) == (EXPECTED_RAW_T, EXPECTED_Q)
        del builder
        gc.collect()
        import native_stream
        args.out.parent.mkdir(parents=True, exist_ok=True)
        _, stream = native_stream.transfer(circuit, args.out,
            args.receipt.with_name('raw_stream_compression.json'), 'compress')
        report.update(status='EMITTED_SUBMITTED_D56_PACKET_AFFINE_RAW_PENDING_FINISH_AND_PAIRED_CHECK',
            classification='MEASURED_COMPLETE_NATIVE_COUNTS_HASH_NO_NEW_FAILURE_QUALIFICATION',
            raw_static_T=circuit.operation_statistics().num_toffoli_like, Q=circuit.num_qubits,
            instructions=len(circuit), bits=circuit.num_bits, stream=stream, native_emitted=True)
    report['seconds'] = time.monotonic()-began
    args.receipt.parent.mkdir(parents=True, exist_ok=True)
    args.receipt.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({k: report[k] for k in ('status','source_sha256','actual_affine_call_count',
        'actual_affine_static_cut_T','seconds')} | {k: report[k] for k in
        ('measured_raw_T','measured_Q','raw_static_T','Q','stream') if k in report}), flush=True)


if __name__ == '__main__':
    main()
