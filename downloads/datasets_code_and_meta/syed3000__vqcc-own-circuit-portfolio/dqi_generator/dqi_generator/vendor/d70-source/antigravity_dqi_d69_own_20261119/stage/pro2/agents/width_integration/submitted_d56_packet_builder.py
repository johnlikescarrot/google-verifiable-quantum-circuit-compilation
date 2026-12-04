#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Pinned submitted D42/D50/D53 runtime, literal D56 install, reciprocal packets.

Design56E already contains the proved frame retiming. The previous retiming
wrapper is neither imported nor installed. Only the two extraction functions
are overridden after the owner's unchanged Design56.install call.

One complete Full.emit per fresh Python3.13 process. Native emission requires
a saved gate binding this file. Retention, fusion, and measure-first savings
must be established on the new native; old finishing refunds are not reused.
"""
from pathlib import Path
from types import SimpleNamespace
import argparse
import ast
import gc
import hashlib
import importlib.util
import inspect
import json
import sys
import textwrap
import time

import submitted_packet_retimed_builder as Prior
import submitted_reciprocal_packet_binding as Packet

ROOT = Packet.ROOT
HERE = Path(__file__).resolve().parent
RUNTIME = ROOT / 'submitted_runtime'
D56_PATH = ROOT / 'carbon_d56/v12_seven_pivot_upgrade/design56_key_padding_window_upgrade.py'
NOTICE = Path(__file__).read_text().splitlines()[1][2:]
EXPECTED_RAW_T, EXPECTED_Q = 366333, 890
PINS = {
    'agents/width_integration/submitted_packet_retimed_builder.py': '7367daa98198f30c5575715d34cfa1bb5603ae3ee0290c6070ceeb867dc64fb1',
    'agents/width_integration/submitted_reciprocal_packet_binding.py': '0c1a3260efda74a6eb5f40bf873c85d6fd14cee151834b203f29736b504ff15f',
    'agents/width_integration/submitted_linux_install_census.json': '8d0c318cab5031c49555ce36ac45c6f28422c0189d1a48ae44cce39732828ab5',
    'agents/width_integration/submitted_reciprocal_packet_proof.json': '1ba5be52ce3495ec768aca22414d8e6e20995395ae36f2d167de2d041abbed63',
    'root_audits/audit_submitted_reciprocal_packets.py': '35aa0779ba0a28e7f68624b7fbf06e2ada6049e18244173b777857f77dbc7e31',
    'root_audits/audit_submitted_reciprocal_packets.json': '7fa9aad73dc225617ad637d2e60169aba3c96e32a90b68457c8f384fc1d0b61b',
    'agents/width_integration/independent_carbon_d56_archive_audit.json': '4bf38dbea491d393e4d9e8ed3542ac9b8c5b153cdb9269685fe8bb1ec650ac59',
    'carbon_d56/BUILD_COMMANDS.md': 'b58cd8b53dd68d590614ca14061d71bea60b202049a46f54de7075a6d4c0643e',
    'carbon_d56/v12_seven_pivot_upgrade/build_v12_d42_d50_d53_d56.py': 'dd4d788800b4e7a58a4a0b6df86d7565233a82d04949c1b5256f2ce249c32222',
    'carbon_d56/v12_seven_pivot_upgrade/design56_key_padding_window_upgrade.py': '958f7fd9995cdf659fc45b0d69e865b0ab86488a1b4f78b5388694959f64b4c4',
    'carbon_d56/v12_seven_pivot_upgrade/subfield64_norm_upgrade.py': '07b8fb3896912efc8f106b3879ca4163864533a206b2bcb0e29258a92323a124',
    'carbon_d56/v12_seven_pivot_upgrade/window_distributive_upgrade.py': 'e22b06d0d745f67b2e562ccf0ec629d9bb2f79fafd814098cca3a4869425a5f8',
    'carbon_d56/v12_seven_pivot_upgrade/zero_witness_norm_upgrade.py': '67f14104ee2411fe6473a2d370a07b4e993b04671fb82d70012420e264e00cd4',
}


def function_record(function):
    path = Path(inspect.getsourcefile(function)).resolve()
    source = textwrap.dedent(inspect.getsource(function))
    tree = ast.parse(source)
    return dict(module=function.__module__, qualname=function.__qualname__,
                file=str(path.relative_to(ROOT)), file_sha256=Packet.sha(path),
                function_AST_sha256=hashlib.sha256(ast.dump(tree, include_attributes=False).encode()).hexdigest())


def sites(key):
    Core = sys.modules['transpose14_core']
    Window = sys.modules['transpose14_window']
    Forward = sys.modules['window_forward_retained_flag']
    Transpose = sys.modules['window_transpose_handoff']
    Final = sys.modules['final_window_phase_pair']
    Fold = sys.modules['two_endpoint_fold_aligned_pad']
    return {
        'D42_arithmetic_closing': (key.P.Base.Synthesis.Arithmetic, 'emit_closing'),
        'D42_controller_inverse': (key.Controller, 'inverse_with_zero'),
        'padding_prefix': (key.Padding, 'prefix'),
        'padding_closing_D56A': (key.Padding, 'closing'),
        'D53_forward_window': (Forward, 'emit'),
        'transpose_window_D56B': (Transpose, 'emit'),
        'transpose_alias_D56B': (Window.transpose_tensor, 'emit'),
        'fold_forward_D56C': (Fold, 'forward'),
        'fold_closing_D56C': (Fold, 'closing'),
        'final_window_D56D': (Final, 'emit'),
        'window_alias_D56D': (Window, 'emit'),
        'core_frame_D56E': (Core, 'frame'),
        'core_local_D56F': (Core, 'local'),
        'D53_third_prefix': (key.P.First.Third, 'emit_prefix'),
        'D53_third_closing': (key.P.First.Third, 'emit_closing'),
        'extraction_prefix_before_packet': (key, 'extraction_prefix'),
        'extraction_closing_before_packet': (key, 'extraction_closing'),
    }


def configure():
    for path, expected in PINS.items():
        assert Packet.sha(ROOT/path) == expected, path
    # This verifies the exact 190-file submitted runtime and prior packet proof.
    # It does not install or import the prior retiming function.
    baseline = Prior.verify_sources()
    sys.path.insert(0, str(RUNTIME/'research/v12_new'))
    import build_v12_d42_d50_d53_multicoset as Carbon
    configured = Carbon.configure(RUNTIME, 3)
    Full, pipeline, key = configured[:3]
    import kickmix as km
    from endpoint_allocation_counter import CountingBuilder
    binding_sites = sites(key)
    before = {label: getattr(module, name) for label, (module, name) in binding_sites.items()}
    for name in ('subfield64_norm_upgrade', 'window_distributive_upgrade', 'zero_witness_norm_upgrade'):
        actual = Path(sys.modules[name].__file__).resolve()
        assert actual == RUNTIME/'research/v12_new'/f'{name}.py'
        assert Packet.sha(actual) == Packet.sha(D56_PATH.parent/f'{name}.py')
    assert 'design56_key_padding_window_upgrade' not in sys.modules
    spec = importlib.util.spec_from_file_location('design56_key_padding_window_upgrade', D56_PATH)
    D56 = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = D56
    spec.loader.exec_module(D56)
    install_metadata = D56.install(pipeline, key)
    after = {label: getattr(module, name) for label, (module, name) in binding_sites.items()}
    changed = {
        'padding_closing_D56A', 'transpose_window_D56B', 'transpose_alias_D56B',
        'fold_forward_D56C', 'fold_closing_D56C', 'final_window_D56D',
        'window_alias_D56D', 'core_frame_D56E', 'core_local_D56F',
    }
    for label in binding_sites:
        assert (before[label] is not after[label]) == (label in changed), label
        if label in changed:
            assert after[label].__module__ == 'design56_key_padding_window_upgrade', label
    assert after['transpose_window_D56B'] is after['transpose_alias_D56B']
    assert after['final_window_D56D'] is after['window_alias_D56D']
    assert not any(name in sys.modules for name in (
        'owned_submitted_d53_schedule_binding', 'owned_submitted_combined_frame_schedule',
        'submitted_d53_retiming', 'retimed_gap2_local'))
    installed_map = {
        label: dict(changed_by_D56=label in changed, before=function_record(before[label]),
                    after=function_record(after[label])) for label in binding_sites
    }
    return SimpleNamespace(baseline=baseline, configured=configured, Full=Full, pipeline=pipeline, key=key,
                           km=km, Count=CountingBuilder, D56=D56,
                           binding_sites=binding_sites, before=before, after=after,
                           installed_map=installed_map, supplied_install_metadata=install_metadata)


def verify_installed(env):
    for label, (module, name) in env.binding_sites.items():
        assert getattr(module, name) is env.after[label], label
    # The fold forward/return pair must discharge the newly deferred zero mask.
    pending = inspect.getclosurevars(env.after['fold_closing_D56C']).nonlocals['pending_fwd_zmasks']
    assert not pending
    assert Packet.sha(D56_PATH) == PINS[str(D56_PATH.relative_to(ROOT))]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--census', action='store_true')
    parser.add_argument('--receipt', type=Path, required=True)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--saved-gate', type=Path)
    parser.add_argument('--saved-gate-sha256')
    args = parser.parse_args()
    assert not args.receipt.exists()
    gate = None
    if not args.census:
        assert args.out is not None and args.out.name.endswith('.kmb.gz') and not args.out.exists()
        assert args.saved_gate is not None and args.saved_gate_sha256 is not None
        assert Packet.sha(args.saved_gate) == args.saved_gate_sha256
        value = json.loads(args.saved_gate.read_text())
        assert 'SAVED' in value['status']
        assert Packet.sha(__file__) in json.dumps(value), 'Saved gate must bind this exact builder.'
        gate = dict(path=str(args.saved_gate.resolve().relative_to(ROOT)), sha256=args.saved_gate_sha256,
                    status=value['status'])
    began = time.monotonic()
    env = configure()
    if args.census:
        Prior.fast_counter(env)
        builder = env.Count(EXPECTED_Q)
    else:
        builder = env.km.CircuitBuilder()
        builder.set_max_qubits(EXPECTED_Q)
    words = [builder.create_quantum_register(12, f'S{j}') for j in range(70)]
    masks = [builder.create_classical_register(12, f'E{j}') for j in range(4095)]
    stages, packet_event = [], {}
    def stage(label):
        if args.census:
            builder.stage(label)
        row = dict(stage=label, live_Q=builder.num_allocated_qubits, seconds=time.monotonic()-began)
        if args.census:
            row['T'] = builder.T
        stages.append(row)
        if not args.census and isinstance(label, str):
            print(json.dumps(row), flush=True)
    with Packet.binding(env.key, packet_event):
        contract = env.Full.Full.emit(builder, words, masks, env.pipeline, env.key, stage)
        assert builder.num_allocated_qubits == 840
    verify_installed(env)
    _, _, _, window_calls, scalar_calls, provider, endpoint_calls, fold_calls, last_seed_calls, *_ = env.configured
    assert sorted(row['n'] for row in window_calls) == [12, 15]
    assert [row['n'] for row in scalar_calls] == [1]
    assert [row['kind'] for row in endpoint_calls] == ['prefix', 'closing']
    assert endpoint_calls[0]['source'] == endpoint_calls[1]['source'] == list(range(792, 804))
    assert len(fold_calls) == len(last_seed_calls) == 1
    assert not set(fold_calls[0]['source']) & set(endpoint_calls[0]['source'])
    # Packet.binding preserves whichever padding owner was actually installed;
    # after D56 that owner is D56A, rather than the superseded D42 padding body.
    packet_event['actual_padding_owner_preserved'] = 'design56_key_padding_window_upgrade.make_d56a_padded_closing.<locals>.closing_56a'
    common = dict(notice=NOTICE, source_sha256=Packet.sha(__file__), bindings=PINS,
                  runtime_bindings=env.baseline['imported_runtime_bindings'],
                  installed_function_map=env.installed_map, packet_binding=packet_event,
                  D56_install_called_once=True, old_retiming_wrapper_imported_or_installed=False,
                  D56E_retiming_120_counted_once=True, D56_source_file_unmodified=True,
                  D42_arithmetic_and_controller_preserved=True, D53_forward_and_third_preserved=True,
                  supplied_D56_install_metadata=env.supplied_install_metadata,
                  supplied_postpass_and_mean_metadata_not_used=True,
                  pivots=3, optional_Design37_or_fourth_family=False, Deep_binding_installed=False,
                  input_Q=840, return_Q=840, exact_original70_input=True, contract=contract,
                  window_calls=window_calls, scalar_calls=scalar_calls, endpoint_calls=endpoint_calls,
                  fold_calls=fold_calls, last_seed_calls=last_seed_calls, stages=stages,
                  expected_raw_T=EXPECTED_RAW_T, expected_Q=EXPECTED_Q,
                  finished_delta_not_assumed=True, original_MF8_sites_not_applied=True,
                  mean_or_failure_claim=False, saved_gate=gate)
    if args.census:
        resource = builder.report()
        assert (resource['T'], resource['Q'], resource['live_Q']) == (EXPECTED_RAW_T, EXPECTED_Q, 840)
        report = dict(common, status='PASS_SUBMITTED_D56_AND_RECIPROCAL_PACKET_COMPLETE_RESOURCE_CENSUS',
                      classification='MEASURED_COMPLETE_FULL_EMIT_STATIC_AND_ALLOCATION_CENSUS_NO_NATIVE',
                      measured_raw_T=resource['T'], measured_Q=resource['Q'],
                      measured_raw_saving_vs_submitted=367455-resource['T'],
                      measured_raw_saving_vs_delivered_candidate_raw=366611-resource['T'],
                      resource=resource, native_emitted=False)
    else:
        circuit = builder.finish_circuit()
        assert (circuit.operation_statistics().num_toffoli_like, circuit.num_qubits) == (EXPECTED_RAW_T, EXPECTED_Q)
        del builder
        gc.collect()
        import native_stream
        args.out.parent.mkdir(parents=True, exist_ok=True)
        _, stream = native_stream.transfer(circuit, args.out,
                                           args.receipt.with_name('raw_stream_compression.json'), 'compress')
        report = dict(common, status='EMITTED_SUBMITTED_D56_PACKET_RAW_PENDING_FINISH_AND_PAIRED_CHECK',
                      classification='MEASURED_COMPLETE_NATIVE_COUNTS_HASH_NO_NEW_FAILURE_QUALIFICATION',
                      Q=circuit.num_qubits, raw_static_T=circuit.operation_statistics().num_toffoli_like,
                      instructions=len(circuit), bits=circuit.num_bits, stream=stream,
                      native_emitted=True)
    args.receipt.parent.mkdir(parents=True, exist_ok=True)
    report['seconds'] = time.monotonic()-began
    args.receipt.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({key: value for key, value in report.items() if key in (
        'status', 'classification', 'measured_raw_T', 'measured_Q', 'measured_raw_saving_vs_submitted',
        'measured_raw_saving_vs_delivered_candidate_raw', 'raw_static_T', 'Q', 'stream', 'seconds')}, indent=2), flush=True)


if __name__ == '__main__':
    main()
