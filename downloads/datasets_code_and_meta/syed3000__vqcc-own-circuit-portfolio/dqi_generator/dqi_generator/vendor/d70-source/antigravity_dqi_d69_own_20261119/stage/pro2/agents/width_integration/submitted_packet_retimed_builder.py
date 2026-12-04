#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Exact submitted runtime with reciprocal extraction and actual-D53 retiming.

The unchanged cumulative configure installs Designs42,50,53 first. Only the
two extraction entry points and the separately proved Core.frame schedule are
then wrapped. All submitted window/local arithmetic owners stay installed.

One complete Full.emit per fresh process. Native emission requires a saved
source gate binding this exact builder. Finishing and fresh measure-first site
analysis are separate steps; no old postpass or mean refund is assumed here.
"""
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
import argparse
import ast
import gc
import hashlib
import importlib.util
import json
import sys
import time

import submitted_reciprocal_packet_binding as Packet

ROOT, HERE = Packet.ROOT, Path(__file__).resolve().parent
RUNTIME = ROOT / 'submitted_runtime'
NOTICE = Path(__file__).read_text().splitlines()[1][2:]
EXPECTED_RAW_T = 366611
EXPECTED_Q = 890
PINS = {
    'agents/width_integration/submitted_linux_install_census.json': '8d0c318cab5031c49555ce36ac45c6f28422c0189d1a48ae44cce39732828ab5',
    'agents/width_integration/submitted_reciprocal_packet_binding.py': '0c1a3260efda74a6eb5f40bf873c85d6fd14cee151834b203f29736b504ff15f',
    'agents/width_integration/submitted_reciprocal_packet_census.json': '554cebb4c59b2e20bf384ee30accb4d3fa6484bfff040f699e5de40949669975',
    'agents/width_integration/submitted_reciprocal_packet_proof.json': '1ba5be52ce3495ec768aca22414d8e6e20995395ae36f2d167de2d041abbed63',
    'root_research/submitted_d53_retiming.py': '05b20a33fab54a9badede427751f539113c03e20c4e1be7cf5372b5d2511de7c',
    'root_research/submitted_d53_retiming_isolated_audit.py': 'c960e0be4e9ee41d81f29ce02b6a110ddba5e9ff06d6477047e1f0ee244632b1',
    'root_research/submitted_d53_retiming_isolated_audit.json': '73728ec46cc1b93c72e314c54e5f59beb83ff79a0085b85929c040b70dd792d7',
    'agents/padding_amplitude/retimed_gap2_local.py': '69a7d9901df25a6f5311b21c0b4693cbe0648f8caafaaa44d98c0607f8c7c38f',
}


def verify_sources():
    for path, expected in PINS.items():
        assert Packet.sha(ROOT / path) == expected, path
    baseline = json.loads((ROOT / 'agents/width_integration/submitted_linux_install_census.json').read_text())
    for path, expected in baseline['imported_runtime_bindings'].items():
        assert Packet.sha(ROOT / path) == expected, path
    assert baseline['actual_raw_T'] == 367455 and baseline['actual_Q'] == 890
    assert sys.version_info[:2] == (3, 13) and 'kickmix' not in sys.modules
    return baseline


def configure():
    baseline = verify_sources()
    sys.path.insert(0, str(RUNTIME / 'research/v12_new'))
    import build_v12_d42_d50_d53_multicoset as Carbon
    configured = Carbon.configure(RUNTIME, 3)
    Full, pipeline, key = configured[:3]
    import kickmix as km
    from endpoint_allocation_counter import CountingBuilder
    Core = sys.modules['transpose14_core']
    Forward = sys.modules['window_forward_retained_flag']
    Transpose = sys.modules['window_transpose_handoff']
    retained = {
        'D42_arithmetic_closing': (key.P.Base.Synthesis.Arithmetic, 'emit_closing'),
        'D42_padding_closing': (key.Padding, 'closing'),
        'D42_controller_inverse': (key.Controller, 'inverse_with_zero'),
        'D53_forward_window': (Forward, 'emit'),
        'D53_transpose_window': (Transpose, 'emit'),
        'D53_local': (Core, 'local'),
        'D53_third_prefix': (key.P.First.Third, 'emit_prefix'),
        'D53_third_closing': (key.P.First.Third, 'emit_closing'),
        'D53_fold_closing': (sys.modules['two_endpoint_fold_aligned_pad'], 'closing'),
    }
    retained_objects = {label: getattr(module, name) for label, (module, name) in retained.items()}
    for label, function in retained_objects.items():
        assert function.__module__ == ('subfield64_norm_upgrade' if label.startswith('D42') else 'zero_witness_norm_upgrade'), label
    retime_path = ROOT / 'root_research/submitted_d53_retiming.py'
    spec = importlib.util.spec_from_file_location('owned_submitted_d53_schedule_binding', retime_path)
    Retime = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = Retime
    spec.loader.exec_module(Retime)
    # Do not call Retime.setup(): this process has already configured exactly once.
    node = next(n for n in ast.parse((ROOT/'agents/padding_amplitude/retimed_gap2_local.py').read_text()).body
                if isinstance(n, ast.FunctionDef) and n.name == 'retimed')
    namespace = {'__name__': 'owned_submitted_combined_frame_schedule', 'sys': sys}
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(ROOT/'agents/padding_amplitude/retimed_gap2_local.py'), 'exec'), namespace)
    R = SimpleNamespace(Core=Core, retimed=namespace['retimed'])
    return SimpleNamespace(baseline=baseline, configured=configured, Full=Full, pipeline=pipeline, key=key,
                           km=km, Count=CountingBuilder, R=R, Retime=Retime,
                           retained=retained, retained_objects=retained_objects,
                           retimed_AST_sha256=hashlib.sha256(ast.dump(node, include_attributes=False).encode()).hexdigest())


def fast_counter(env):
    # Exact T/Q-neutral census shortcut used by the unchanged owner call census.
    noop = lambda *args, **kwargs: None
    for name in ('x', 'cx', 'cz', 'z', 'swap', 'hmr', 'bit_store', 'reset', 'info_tag'):
        setattr(env.Count, name, noop)
    import compact_mode as CM
    original = CM.mode_with_count
    def fast_mode(builder, words, ratios=None, *, stage=lambda _: None, label='mode', compact_comparator=True):
        if not isinstance(builder, env.Count):
            return original(builder, words, ratios, stage=stage, label=label, compact_comparator=compact_comparator)
        temporary = builder.alloc_bits(CM.SINGLE_MODE_PEAK_BITS-24)
        stage(f'{label}_census_sort_peak')
        builder.free(temporary)
        return builder.alloc_bits(12), builder.alloc_bits(12), dict(
            label=label, candidate_count=4096, real_comparisons=CM.REAL_COMPARISONS,
            peak_bits=CM.SINGLE_MODE_PEAK_BITS, static_T=0, additional_qubits=0)
    CM.mode_with_count = fast_mode


def saved_gate(path, expected_sha256):
    assert path is not None and expected_sha256 is not None, 'Native emission requires the saved source gate.'
    assert Packet.sha(path) == expected_sha256
    record = json.loads(path.read_text())
    assert 'SAVED' in record['status']
    # The root gate must explicitly bind this wrapper's bytes, at any depth.
    def values(value):
        if isinstance(value, dict):
            for child in value.values():
                yield from values(child)
        elif isinstance(value, list):
            for child in value:
                yield from values(child)
        else:
            yield value
    assert Packet.sha(__file__) in set(v for v in values(record) if isinstance(v, str)), 'Gate does not bind this builder.'
    return dict(path=str(path.resolve().relative_to(ROOT)), sha256=expected_sha256, status=record['status'])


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
        assert args.out is not None and not args.out.exists()
        gate = saved_gate(args.saved_gate, args.saved_gate_sha256)
    began = time.monotonic()
    env = configure()
    if args.census:
        fast_counter(env)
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
        stages.append(row)
        if not args.census and isinstance(label, str):
            print(json.dumps(row), flush=True)
    with ExitStack() as stack:
        stack.enter_context(Packet.binding(env.key, packet_event))
        stack.enter_context(env.Retime.binding(env.R, True))
        contract = env.Full.Full.emit(builder, words, masks, env.pipeline, env.key, stage)
        assert builder.num_allocated_qubits == 840
        for label, (module, name) in env.retained.items():
            assert getattr(module, name) is env.retained_objects[label], label
    _, _, _, window_calls, scalar_calls, provider, endpoint_calls, fold_calls, last_seed_calls, *_ = env.configured
    assert sorted(row['n'] for row in window_calls) == [12, 15]
    assert [row['n'] for row in scalar_calls] == [1]
    assert [row['kind'] for row in endpoint_calls] == ['prefix', 'closing']
    assert len(fold_calls) == len(last_seed_calls) == 1
    common = dict(notice=NOTICE, source_sha256=Packet.sha(__file__), bindings=PINS,
                  runtime_bindings=env.baseline['imported_runtime_bindings'],
                  packet_binding=packet_event, retimed_function_AST_sha256=env.retimed_AST_sha256,
                  unchanged_installed_functions={label: function.__module__+'.'+function.__qualname__
                                                 for label, function in env.retained_objects.items()},
                  actual_D53_windows_and_local_preserved=True, pivots=3,
                  optional_Design37_or_fourth_family=False, Deep_binding_installed=False,
                  expected_raw_T=EXPECTED_RAW_T, expected_Q=EXPECTED_Q,
                  return_Q=840, exact_original70_input=True, contract=contract,
                  finished_delta_not_assumed=True, original_MF8_sites_not_applied=True,
                  mean_or_failure_claim=False, saved_gate=gate,
                  seconds=time.monotonic()-began)
    if args.census:
        resource = builder.report()
        assert (resource['T'], resource['Q'], resource['live_Q']) == (EXPECTED_RAW_T, EXPECTED_Q, 840)
        report = dict(common, status='PASS_COMBINED_SUBMITTED_PACKET_RETIMING_WHOLE_RESOURCE_CENSUS',
                      classification='MEASURED_COMPLETE_FULL_EMIT_STATIC_AND_ALLOCATION_CENSUS_NO_NATIVE',
                      measured_raw_T=resource['T'], measured_Q=resource['Q'],
                      measured_static_saving_vs_submitted_raw=367455-resource['T'],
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
        report = dict(common, status='EMITTED_COMBINED_SUBMITTED_PACKET_RETIMING_RAW_PENDING_FINISH_AND_PAIRED_CHECK',
                      classification='MEASURED_COMPLETE_NATIVE_COUNTS_HASH_NO_NEW_FAILURE_QUALIFICATION',
                      Q=circuit.num_qubits, raw_static_T=circuit.operation_statistics().num_toffoli_like,
                      instructions=len(circuit), bits=circuit.num_bits, stream=stream,
                      native_emitted=True)
    args.receipt.parent.mkdir(parents=True, exist_ok=True)
    report['seconds'] = time.monotonic()-began
    args.receipt.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({k: v for k, v in report.items() if k in ('status', 'classification', 'measured_raw_T',
        'measured_Q', 'measured_static_saving_vs_submitted_raw', 'raw_static_T', 'Q', 'stream', 'seconds')}, indent=2), flush=True)


if __name__ == '__main__':
    main()
