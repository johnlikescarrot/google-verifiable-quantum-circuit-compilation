#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Exact, installer-independent hooks for a future audited D60 cumulative build.

This module does not import or guess a D60 installer. A caller must first obtain
the actual supplied runtime, audit its compatibility with the two owned bindings,
and pass the exact approved installed-function map. The current-lineage probe
does not construct or count a circuit. A full census is an explicit separate call.

Packet.binding owns only the two extraction entries. Affine135.binding owns only
phase_affine_quotient and already includes the 120-T retained-child improvement.
No window, local, frame, padding, source geometry, or scan body is replaced here.
"""
from collections import Counter
from contextlib import contextmanager
from pathlib import Path
import inspect
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
NOTICE = Path(__file__).read_text().splitlines()[1][2:]
PACKET_ENTRIES = frozenset((
    'extraction_prefix_before_packet', 'extraction_closing_before_packet'))
AFFINE_ENTRY = 'affine_phase_quotient'
ALIASES = (
    ('transpose_window_D56B', 'transpose_alias_D56B'),
    ('final_window_D56D', 'window_alias_D56D'),
)


def sites(env, Bank):
    """Refresh actual installed objects; do not use Bank's pre-D60 snapshot."""
    result = dict(Bank.sites(env.key))
    arithmetic = env.key.P.Seam.Div.A
    result.update({
        'complete_emit': (env.Full.Full, 'emit'),
        AFFINE_ENTRY: (arithmetic, 'phase_affine_quotient'),
        'affine_inverse12_callback': (arithmetic.Prior, 'inverse_twelve_deferred'),
        'affine_phase12_callback': (arithmetic.Phase12, 'phase_inverse_twelve_polynomial'),
    })
    return result


def objects(env, Bank):
    return {label: getattr(owner, name)
            for label, (owner, name) in sites(env, Bank).items()}


def records(values, Bank):
    cache = {}
    result = {}
    for label, value in values.items():
        if value not in cache:
            cache[value] = Bank.function_record(value)
        result[label] = cache[value]
    return result


def alias_checks(values):
    for first, second in ALIASES:
        assert values[first] is values[second], (first, second)
    return [{'entries': [first, second], 'same_function_object': True}
            for first, second in ALIASES]


def unchanged_except(before, after, changed):
    assert before.keys() == after.keys()
    actual = {label for label in before if before[label] is not after[label]}
    assert actual == set(changed), (sorted(actual), sorted(changed))
    alias_checks(after)
    return sorted(actual)


@contextmanager
def cumulative_extensions(env, Bank, Affine, approved_installed_map,
                          packet_events, affine_events):
    """Fail closed unless the audited pre-binding functions match literally.

    The approved map is a function/file/AST map, not a list of exempted labels.
    It must be regenerated and independently audited after the actual D60
    installation. Passing the old D56 map to changed D60 functions fails.
    """
    before = objects(env, Bank)
    before_records = records(before, Bank)
    assert before_records == approved_installed_map, 'Unaudited installed owner map'
    aliases = alias_checks(before)
    trace = dict(before=before_records, aliases=aliases,
                 packet_changed_entries=None, affine_changed_entries=None,
                 original_objects_restored=False)
    with Bank.Packet.binding(env.key, packet_events):
        packet = objects(env, Bank)
        trace['packet_changed_entries'] = unchanged_except(before, packet, PACKET_ENTRIES)
        trace['packet_active'] = records(packet, Bank)
        with Affine.binding(env, affine_events) as proof:
            both = objects(env, Bank)
            trace['affine_changed_entries'] = unchanged_except(packet, both, (AFFINE_ENTRY,))
            trace['cumulative_active'] = records(both, Bank)
            trace['affine_proof'] = proof
            yield trace
        unchanged_except(packet, objects(env, Bank), ())
    unchanged_except(before, objects(env, Bank), ())
    trace['original_objects_restored'] = True


def configured_contract(env):
    """Check the unchanged three-pivot whole interface after one emission."""
    (_, _, _, window_calls, scalar_calls, provider, endpoint_calls,
     fold_calls, last_seed_calls, *_) = env.configured
    assert sorted(row['n'] for row in window_calls) == [12, 15]
    assert [row['n'] for row in scalar_calls] == [1]
    assert [row['kind'] for row in endpoint_calls] == ['prefix', 'closing']
    assert endpoint_calls[0]['source'] == endpoint_calls[1]['source'] == list(range(792, 804))
    assert len(fold_calls) == len(last_seed_calls) == 1
    assert not set(fold_calls[0]['source']) & set(endpoint_calls[0]['source'])
    return dict(window_calls=window_calls, scalar_calls=scalar_calls,
                endpoint_calls=endpoint_calls, fold_calls=fold_calls,
                last_seed_calls=last_seed_calls)


def census_once(env, Bank, Affine, approved_installed_map, *, max_Q=890,
                expected_affine_targets=None, audited_final_checks):
    """Count one actual complete Full.emit, only after actual D60 audit.

    audited_final_checks is mandatory: the supplied D60 may own new deferred
    masks or closure state. Those must have an explicit checked return, rather
    than inheriting Bank.verify_installed's pre-D60 assumptions.
    This function does not know an expected D60 T count and grants no mean gain.
    """
    assert sys.version_info[:2] == (3, 13)
    assert callable(audited_final_checks)
    assert not getattr(env, '_owned_cumulative_full_emit_started', False), 'Use a fresh process'
    env._owned_cumulative_full_emit_started = True
    before = objects(env, Bank)
    assert records(before, Bank) == approved_installed_map
    Bank.Prior.fast_counter(env)
    builder = env.Count(max_Q)
    words = [builder.create_quantum_register(12, f'S{j}') for j in range(70)]
    masks = [builder.create_classical_register(12, f'E{j}') for j in range(4095)]
    assert builder.num_allocated_qubits == 840
    began = time.monotonic()
    stages, packet_events, affine_events = [], {}, []

    def stage(label):
        builder.stage(label)
        if isinstance(label, str):
            stages.append(dict(stage=label, T=builder.T,
                               live_Q=builder.num_allocated_qubits,
                               seconds=time.monotonic()-began))

    with cumulative_extensions(env, Bank, Affine, approved_installed_map,
                               packet_events, affine_events) as binding_trace:
        contract = env.Full.Full.emit(builder, words, masks, env.pipeline, env.key, stage)
        assert builder.num_allocated_qubits == 840
    final_checks = audited_final_checks(env)
    assert final_checks is not None
    unchanged_except(before, objects(env, Bank), ())
    calls = Counter(row['targets'] for row in affine_events)
    if expected_affine_targets is not None:
        assert calls == Counter(expected_affine_targets), (calls, expected_affine_targets)
    proof = binding_trace['affine_proof']
    assert len(proof['norm_product_events']) == len(affine_events)
    assert all(row['has_constant'] for row in affine_events)
    assert all(row['saving_T'] == 8 for row in affine_events)
    assert all(row['raw_static_saving_T'] == 1 for row in proof['norm_product_events'])
    return dict(
        notice=NOTICE, status='COMPLETE_CUMULATIVE_FULL_EMIT_CENSUS_REQUIRES_ROOT_REVIEW',
        measured_raw_T=builder.T, measured_Q=builder.Q, input_Q=840, return_Q=840,
        resource=builder.report(), contract=contract, stages=stages,
        installed_function_map=approved_installed_map, binding_trace=binding_trace,
        configured_contract=configured_contract(env), final_debt_checks=final_checks,
        packet_events=packet_events, affine_events=affine_events,
        actual_affine_target_counts=dict(calls),
        actual_affine_cut_T=sum(row['saving_T'] for row in affine_events)
            + sum(row['raw_static_saving_T'] for row in proof['norm_product_events']),
        source_geometry_changed_by_this_module=False, whole_function_override_by_this_module=False,
        native_emitted=False, expected_finished_T=None, expected_mean_T=None,
        actual_D60_compatibility_is_a_separate_required_proof=True,
        seconds=time.monotonic()-began)


def current_lineage_probe(Bank, Affine):
    """Check current exact installation and nested binding/restoration, no gates."""
    Affine.verify_pins()
    env = Bank.configure()
    before = objects(env, Bank)
    approved = records(before, Bank)
    packet_events, affine_events = {}, []
    with cumulative_extensions(env, Bank, Affine, approved,
                               packet_events, affine_events) as trace:
        assert not affine_events
        assert not trace['affine_proof']['norm_product_events']
    Bank.verify_installed(env)
    unchanged_except(before, objects(env, Bank), ())
    assert not affine_events
    return dict(
        current_installed_function_map=approved, binding_trace=trace,
        packet_events=packet_events, exact_runtime_bindings=env.baseline['imported_runtime_bindings'],
        affine_function_calls=0, Full_emit_calls=0, circuits_constructed=0,
        D60_installer_imported=False, D60_compatibility_claim=False,
        current_context_restoration_passed=True)
