#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Actual full D60 after D56, with the exact packet and cumulative affine135.

The owner's latest explicit decision enables all supplied windows17/14/11.
The newly constructed within-window10111/9 exclusions are acknowledged; this
builder does not assert unchanged admission or infer their distribution rate.
No safe-window edit, older retiming, width owner, or failure patch is installed.
Native emission requires the root's saved gate binding these exact bytes.
"""
from collections import Counter
from pathlib import Path
import argparse
import gc
import importlib.util
import inspect
import json
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT/'agents/padding_amplitude'))
import submitted_d56_packet_builder as Bank
import submitted_d56_affine_norm_product_builder as Affine
import submitted_d60_counter_hooks as Hooks

NOTICE = Path(__file__).read_text().splitlines()[1][2:]
D60_PATH = ROOT/'carbon_d60/v12_seven_pivot_upgrade/design60_general_gap_converter_upgrade.py'
EXPECTED_RAW_T, EXPECTED_Q = 364805, 890
PINS = {
    'agents/width_integration/submitted_d56_packet_builder.py': 'e3cd29cdd1239d5913bb0787c4cc139fcadae46c049572af9f65c4ebf8c93428',
    'agents/padding_amplitude/submitted_d56_affine_norm_product_builder.py': '1d6e93ab53e0b9f88725e6bd49a0a891de83baceea0c09ae45ae69eabb73c515',
    'agents/width_integration/submitted_d60_counter_hooks.py': 'c6f46ea4460f9694ee056b0fd2ab6efa9c8302fcd33bf7ff20a3029d9f452de3',
    'agents/width_integration/submitted_d60_readiness.json': '3b662338e0d73aff5761318bcec33bef59240cab247933b0df82dd9c1cc2841b',
    'root_audits/carbon_d60_archive_verification.json': '442262659e8ea507e08ecfb9f4bee406b1d269dd452e614547f9513e5e38066b',
    'carbon_d60/v12_seven_pivot_upgrade/design60_general_gap_converter_upgrade.py': '8850301c0787e926a8328af53a682c90f12442093f1f6cb3e16c97a932ad7e54',
    'root_audits/d60_tensor_and_scalar_algebra.json': 'deb2a90a65f8dc023491f70ea0dc0cad06bba94840a6b97ef12478dd7c53d260',
    'root_audits/d60_split_step2_polynomial_identity.json': 'b5b0a611299c6a1abcb2371007f469d4227103ef92f37a8ba4a83834171d9d94',
    'root_audits/submitted_d56_affine135_full_census.json': '840bac5be893467ccfc1e3607caa6186277ce1a01c6533ec2c720d433a9f3b6f',
}


def sha(path):
    return Bank.Packet.sha(path)


def all_sites(env):
    result = Hooks.sites(env, Bank)
    TW = sys.modules['transpose14_window']
    TC = sys.modules['transpose14_core']
    STP = sys.modules['scalar_tail_phase_three']
    result.update(Step_shared_source=(TW.Step, 'shared_source'),
                  core_scalar_slot=(TC, 'scalar_slot'),
                  scalar_slot_alias=(STP, 'scalar_slot'))
    return result


def function_objects(env):
    return {label: getattr(owner, name) for label, (owner, name) in all_sites(env).items()}


def window_state():
    TW = sys.modules['transpose14_window']
    FWP = sys.modules['final_window_phase_pair']
    return dict(WINDOWS=sorted(TW.WINDOWS), TRANSPOSE_WINDOWS=sorted(TW.TRANSPOSE_WINDOWS),
                final_TRANSPOSE_WINDOWS=sorted(FWP.TRANSPOSE_WINDOWS),
                final_transpose_set_is_window_set=FWP.TRANSPOSE_WINDOWS is TW.TRANSPOSE_WINDOWS,
                tensor_is_forward_module=TW.tensor is sys.modules['window_forward_retained_flag'],
                transpose_is_handoff_module=TW.transpose_tensor is sys.modules['window_transpose_handoff'])


def configure():
    for relative, expected in PINS.items():
        assert sha(ROOT/relative) == expected, relative
    archive_audit = json.loads((ROOT/'root_audits/carbon_d60_archive_verification.json').read_text())
    assert archive_audit['status'] == 'PASS_D60_ARCHIVE_AND_ALL_INTERNAL_SHA256SUMS'
    assert archive_audit['archive_sha256'] == '56b1ca01f57271f058cf6f6ae8f7d61c45ac140f391005f3f9878382a6dc43fa'
    for row in archive_audit['verified_files']:
        path = ROOT/'carbon_d60'/row['path']
        assert sha(path) == row['sha256'] and path.stat().st_size == row['bytes']
    Affine.verify_pins()
    env = Bank.configure()
    readiness = json.loads((HERE/'submitted_d60_readiness.json').read_text())
    assert Hooks.records(Hooks.objects(env, Bank), Bank) == readiness['current_lineage_probe']['current_installed_function_map']
    before = function_objects(env)
    before_windows = window_state()
    assert before_windows['WINDOWS'] == before_windows['TRANSPOSE_WINDOWS'] == before_windows['final_TRANSPOSE_WINDOWS'] == [14, 17]
    assert 'design60_general_gap_converter_upgrade' not in sys.modules
    spec = importlib.util.spec_from_file_location('design60_general_gap_converter_upgrade', D60_PATH)
    D60 = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = D60
    spec.loader.exec_module(D60)
    metadata = D60.install(env.pipeline, env.key)
    after = function_objects(env)
    expected_changed = {
        'D53_forward_window', 'transpose_window_D56B', 'transpose_alias_D56B',
        'final_window_D56D', 'window_alias_D56D', 'core_local_D56F',
        'Step_shared_source', 'core_scalar_slot', 'scalar_slot_alias',
    }
    assert {label for label in before if before[label] is not after[label]} == expected_changed
    for label in expected_changed:
        assert after[label].__module__ == 'design60_general_gap_converter_upgrade', label
    Hooks.alias_checks(after)
    assert after['core_scalar_slot'] is after['scalar_slot_alias']
    assert after['core_frame_D56E'] is before['core_frame_D56E']
    assert inspect.getclosurevars(after['Step_shared_source']).nonlocals['orig_shared_source'] is before['Step_shared_source']
    actual_windows = window_state()
    assert actual_windows['WINDOWS'] == actual_windows['TRANSPOSE_WINDOWS'] == actual_windows['final_TRANSPOSE_WINDOWS'] == [11, 14, 17]
    assert actual_windows['tensor_is_forward_module'] and actual_windows['transpose_is_handoff_module']
    env.D60 = D60
    env.d60_before, env.d60_after = before, after
    env.d60_before_windows, env.d60_windows = before_windows, actual_windows
    env.d60_metadata = metadata
    env.d60_installed_map = {
        label: dict(changed_by_D60=label in expected_changed,
                    before=Bank.function_record(before[label]), after=Bank.function_record(after[label]))
        for label in before}
    env.d60_hook_map = Hooks.records(Hooks.objects(env, Bank), Bank)
    env.d60_archive_bindings = {'carbon_d60/'+row['path']: row['sha256']
                                for row in archive_audit['verified_files']}
    return env


def verify_return(env):
    current = function_objects(env)
    assert all(current[label] is owner for label, owner in env.d60_after.items())
    assert window_state() == env.d60_windows
    Hooks.alias_checks(current)
    assert current['core_scalar_slot'] is current['scalar_slot_alias']
    assert current['core_frame_D56E'] is env.d60_before['core_frame_D56E']
    pending = inspect.getclosurevars(env.after['fold_closing_D56C']).nonlocals['pending_fwd_zmasks']
    assert not pending
    assert sha(D60_PATH) == PINS[str(D60_PATH.relative_to(ROOT))]
    (_, _, _, window_calls, scalar_calls, provider, endpoint_calls,
     fold_calls, last_seed_calls, *_) = env.configured
    # Explicit full-D60 contract; the frozen hooks retain their older [12,15] ABI.
    assert sorted(row['n'] for row in window_calls) == [9, 12, 15], window_calls
    assert [row['n'] for row in scalar_calls] == [1]
    assert [row['kind'] for row in endpoint_calls] == ['prefix', 'closing']
    assert endpoint_calls[0]['source'] == endpoint_calls[1]['source'] == list(range(792, 804))
    assert len(fold_calls) == len(last_seed_calls) == 1
    assert not set(fold_calls[0]['source']) & set(endpoint_calls[0]['source'])
    return dict(window_calls=window_calls, scalar_calls=scalar_calls,
                endpoint_calls=endpoint_calls, fold_calls=fold_calls,
                last_seed_calls=last_seed_calls, D56_fold_pending_masks=0,
                full_D60_window_steps_discharge_local_flag_and_inverse_debts_by_supplied_assertions=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--census', action='store_true')
    parser.add_argument('--receipt', type=Path, required=True)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--saved-gate', type=Path)
    parser.add_argument('--saved-gate-sha256')
    args = parser.parse_args()
    assert not args.receipt.exists()
    began, saved_gate = time.monotonic(), None
    if not args.census:
        assert args.out is not None and args.out.name.endswith('.kmb.gz') and not args.out.exists()
        assert args.saved_gate is not None and args.saved_gate_sha256 is not None
        assert sha(args.saved_gate) == args.saved_gate_sha256
        gate = json.loads(args.saved_gate.read_text())
        assert 'SAVED' in gate['status'] and sha(__file__) in json.dumps(gate)
        saved_gate = dict(path=str(args.saved_gate.resolve().relative_to(ROOT)),
                          sha256=args.saved_gate_sha256, status=gate['status'])
    env = configure()
    if args.census:
        Bank.Prior.fast_counter(env)
        builder = env.Count(EXPECTED_Q)
    else:
        builder = env.km.CircuitBuilder()
        builder.set_max_qubits(EXPECTED_Q)
    words = [builder.create_quantum_register(12, f'S{j}') for j in range(70)]
    masks = [builder.create_classical_register(12, f'E{j}') for j in range(4095)]
    stages, packet_events, affine_events = [], {}, []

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

    with Hooks.cumulative_extensions(env, Bank, Affine, env.d60_hook_map,
                                     packet_events, affine_events) as binding_trace:
        contract = env.Full.Full.emit(builder, words, masks, env.pipeline, env.key, stage)
        assert builder.num_allocated_qubits == 840
    return_checks = verify_return(env)
    assert Counter(row['targets'] for row in affine_events) == Counter({4: 14, 2: 1})
    assert all(row['has_constant'] and row['entry_resident_Q'] == 865 and row['saving_T'] == 8
               for row in affine_events)
    products = binding_trace['affine_proof']['norm_product_events']
    assert len(products) == 15 and all(row['raw_static_saving_T'] == 1 for row in products)
    common = dict(
        notice=NOTICE, source_sha256=sha(__file__), bindings=PINS,
        runtime_bindings=env.baseline['imported_runtime_bindings'],
        D60_archive_payload_bindings=env.d60_archive_bindings,
        installed_function_map=env.d60_installed_map, before_windows=env.d60_before_windows,
        actual_windows=env.d60_windows, supplied_D60_install_metadata=env.d60_metadata,
        supplied_D60_breakdown_labels_not_credited_separately=True,
        binding_trace=binding_trace, packet_binding=packet_events,
        actual_affine_calls=affine_events, actual_affine_targets=dict(Counter(row['targets'] for row in affine_events)),
        actual_affine_static_cut_T=sum(row['saving_T'] for row in affine_events)
            + sum(row['raw_static_saving_T'] for row in products),
        return_checks=return_checks, contract=contract, stages=stages,
        expected_raw_T=EXPECTED_RAW_T, expected_Q=EXPECTED_Q,
        input_Q=840, return_Q=840, exact_original70_input=True,
        D56E_frame_unchanged=True, D56E120_packet724_and_affine135_counted_once=True,
        D42_arithmetic_controller_D56_padding_source_scan_gauge_unchanged=True,
        full_D60C_n11_enabled_by_latest_explicit_owner_decision=True,
        new_constructed_n11_n9_101_boundary_failures_acknowledged=True,
        unchanged_domain_or_new_failure_rate_claim=False,
        source_or_width_or_failure_research_not_installed=True,
        original_MF8_indices_not_applied=True, fresh_finishing_and_MF_required=True,
        whole_finished_static_T=None, whole_mean_T=None, saved_gate=saved_gate)
    if args.census:
        resource = builder.report()
        observed = (resource['T'], resource['Q'], resource['live_Q'])
        expected = (EXPECTED_RAW_T, EXPECTED_Q, 840)
        assert all(row['actual_T'] == 252 for row in affine_events)
        report = dict(common,
            status='PASS_FULL_D60_PACKET_AFFINE135_COMPLETE_CENSUS' if observed == expected
                else 'FAIL_FULL_D60_PACKET_AFFINE135_EXPECTED_CENSUS',
            classification='MEASURED_COMPLETE_FULL_EMIT_STATIC_AND_ALLOCATION_CENSUS_NO_NATIVE',
            measured_raw_T=resource['T'], measured_Q=resource['Q'], resource=resource,
            raw_static_cut_vs_4c4_parent=366333-resource['T'],
            native_emitted=False)
    else:
        circuit = builder.finish_circuit()
        stats = circuit.operation_statistics()
        assert (stats.num_toffoli_like, circuit.num_qubits) == (EXPECTED_RAW_T, EXPECTED_Q)
        assert 'Z_POW' not in stats
        del builder
        gc.collect()
        import native_stream
        args.out.parent.mkdir(parents=True, exist_ok=True)
        _, stream = native_stream.transfer(circuit, args.out,
            args.receipt.with_name('raw_stream_compression.json'), 'compress')
        report = dict(common, status='EMITTED_FULL_D60_PACKET_AFFINE135_RAW_PENDING_FRESH_FINISH_AND_CHECKS',
            classification='MEASURED_COMPLETE_NATIVE_HASH_AND_COUNTS_NOT_YET_MEAN_QUALIFIED',
            raw_static_T=stats.num_toffoli_like, Q=circuit.num_qubits,
            instructions=len(circuit), bits=circuit.num_bits, stream=stream, native_emitted=True)
    report['seconds'] = time.monotonic()-began
    args.receipt.parent.mkdir(parents=True, exist_ok=True)
    args.receipt.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({key: value for key, value in report.items() if key in (
        'status', 'source_sha256', 'measured_raw_T', 'measured_Q', 'raw_static_T', 'Q',
        'raw_static_cut_vs_4c4_parent', 'actual_affine_static_cut_T', 'stream', 'seconds')}), flush=True)
    assert report['status'].startswith(('PASS_', 'EMITTED_')), report['status']


if __name__ == '__main__':
    main()
