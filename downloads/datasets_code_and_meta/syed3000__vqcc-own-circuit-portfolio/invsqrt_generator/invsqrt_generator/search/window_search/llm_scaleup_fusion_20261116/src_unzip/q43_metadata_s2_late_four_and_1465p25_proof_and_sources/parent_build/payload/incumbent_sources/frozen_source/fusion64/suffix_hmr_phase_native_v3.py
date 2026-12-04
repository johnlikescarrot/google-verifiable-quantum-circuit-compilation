# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro,
# Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science
# supporting the research.
"""Exact literal phase substitution after the unchanged qualified parent build.

All value operations, native HMR operations and parent source files are kept.
Only the row13 F diagonal network is replaced. The new free corrections use
one retained classical outcome; temporary removal of surrounding guards is
permitted only after checking that their control bits have not changed since
PUSH. The complete native checker remains the qualification authority.
"""
from pathlib import Path
from fractions import Fraction
import hashlib, json, shlex

NOTICE = ('Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. '
          'Credits: Syed Asad Ali, working with a team of AI agents '
          '(GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), '
          'with Claude Science supporting the research.')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def apply(raw_directory):
    from branch_prover import Program, generated_text
    from fourier_resource_expectation import exact_expectation
    import arithmetic_variant as variant
    raw_directory = Path(raw_directory)
    own = Path(__file__).resolve().parent
    bundle_path = own / 'suffix_hmr_phase_bundle_v3.json'
    envelope = json.loads(bundle_path.read_text())
    bundle = envelope['identity_bundle']
    audited_text = envelope['audited_identity_json_utf8']
    audit = envelope['full_domain_algebra_audit']
    assert json.loads(audited_text) == bundle
    assert hashlib.sha256(audited_text.encode()).hexdigest() == audit['bundle_sha256']
    assert audit['exact_phase_identity'] and audit['failed_original_inputs'] == 0
    assert audit['original_inputs'] == 3133452 and audit['every_other_HMR_symbolic']
    assert audit['circuit_sha256'] == bundle['parent_raw_sha256']
    text_path = raw_directory / 'study.kmx'
    old_text = text_path.read_text()
    assert hashlib.sha256(old_text.encode()).hexdigest() == bundle['parent_raw_sha256']
    parent_program = Program(old_text)
    parent_status_path = raw_directory / 'study.json'
    parent_status = json.loads(parent_status_path.read_text())
    assert parent_status['emitted'] and parent_status['Q'] == 44
    assert Fraction(parent_status['expectation']['mean']['toffoli_like']) == Fraction(bundle['parent_expected_raw_Toffoli'])
    expected_remove = {item['op']: item for item in bundle['removed_diagonal_operations']}
    for index, item in expected_remove.items():
        op = parent_program.operations[index]
        assert (op.kind, list(op.arguments), op.condition) == (item['kind'], item['owners'], None)
    at = {}
    for gate in bundle['correction_schedule']:
        assert gate['exponent_units_pi_over_two'] == 2 and gate['retained_row13_guard'] == 1
        assert gate['kind'] in ('constant', 'Z', 'CZ')
        line = 'NEG' if gate['kind'] == 'constant' else gate['kind'] + ' ' + ' '.join(gate['owners'])
        at.setdefault(gate['op'], []).append(line)
    at.setdefault(bundle['CCZ_before_operation'], []).extend(bundle['CCZ_literal_operations'])
    first = bundle['begin_operation'] + 1
    last = max(at)
    retained = bundle['retained_classical_owner']
    assert retained not in parent_program.wires
    assert parent_program.operations[bundle['begin_operation']].kind == 'HMR'
    assert parent_program.operations[bundle['begin_operation']].arguments[1] == 'b359'
    stack = []
    writes = {}
    output = []
    operation_count = 0
    index = 0
    op_map = {}
    guard_receipts = []

    def emit(line):
        nonlocal operation_count
        output.append(line)
        if line and line.split()[0] not in ('APPEND_TO_REGISTER', 'REGISTER', 'INFO_TAG', 'DEBUG_PRINT'):
            operation_count += 1

    for line in old_text.splitlines():
        tokens = shlex.split(line, comments=True)
        if not tokens or tokens[0] in ('APPEND_TO_REGISTER', 'REGISTER', 'INFO_TAG', 'DEBUG_PRINT'):
            output.append(line)
            continue
        op = parent_program.operations[index]
        assert tokens[0] == op.kind
        op_map[index] = operation_count
        if index == first:
            assert not stack
            emit(f'BIT_STORE0 {retained}')
            emit(f'BIT_INVERT {retained} if b359')
        if index in at:
            for bit, previous_write in stack:
                assert writes.get(bit) == previous_write, ('guard control changed', index, bit)
            guard_receipts.append(dict(parent_operation=index, native_guards=[b for b, _ in stack],
                                       controls_unchanged_since_push=True, correction_guard=retained))
            for _ in stack:
                emit('POP_CONDITION')
            emit(f'PUSH_CONDITION if {retained}')
            for addition in at[index]:
                emit(addition)
            emit('POP_CONDITION')
            if index == last:
                emit(f'BIT_STORE0 {retained}')
            for bit, _ in stack:
                emit(f'PUSH_CONDITION if {bit}')
        if index not in expected_remove:
            emit(line)
        if op.kind == 'PUSH_CONDITION':
            stack.append((op.condition, writes.get(op.condition)))
        elif op.kind == 'POP_CONDITION':
            stack.pop()
        elif op.kind == 'HMR':
            writes[op.arguments[1]] = index
        elif op.kind in ('BIT_STORE0', 'BIT_STORE1', 'BIT_INVERT', 'X', 'CX') and op.arguments[-1].startswith('b'):
            writes[op.arguments[-1]] = index
        index += 1
    assert index == len(parent_program.operations) and not stack
    op_map[index] = operation_count
    candidate_text = '\n'.join(output) + '\n'
    circuit = variant.old.common.km.Circuit(candidate_text)
    canonical = generated_text(circuit)
    program = Program(canonical)
    assert circuit.num_qubits == 44
    assert program.measurements == parent_program.measurements == bundle['parent_HMR_events']
    assert list(circuit.register_data) == ['x'] and len(circuit.register_data['x']) == 22
    resources = exact_expectation(canonical)
    assert Fraction(resources['mean']['toffoli_like']) == Fraction(bundle['expected_raw_Toffoli']), resources['mean']
    assert resources['mean']['T'] == '4' and resources['mean']['generic_rotations'] == '34'
    assert resources['static']['toffoli_like'] == parent_status['expectation']['static']['toffoli_like'] - 1
    circuit.to_file(str(raw_directory / 'study.kmb'), format='kmb')
    text_path.write_text(canonical)
    status = dict(parent_status)
    status.update(notice=NOTICE, status='FULL_DOMAIN_ALGEBRA_BOUND_NATIVE_PHASE_PASS_AWAITING_WHOLE_CIRCUIT_PROOF',
                  expectation=resources, kmb_sha256=sha(raw_directory / 'study.kmb'),
                  phase_substitution=dict(module_sha256=sha(__file__), bundle_sha256=sha(bundle_path),
                                          parent_raw_sha256=bundle['parent_raw_sha256'],
                                          exact_algebra_inputs=audit['original_inputs'], every_HMR_phase_identity_replayed=True,
                                          full_domain_qualified=False))
    status['parent_cuts_before_literal_phase_pass'] = parent_status['cuts']
    status['cuts'] = []
    for old_cut in parent_status['cuts']:
        cut = dict(old_cut)
        old_index = old_cut['instruction_cut']
        cut['parent_instruction_cut'] = old_index
        cut['instruction_cut'] = op_map[old_index]
        if 'cumulative_expected' in cut:
            cut['cumulative_expected'] = dict(cut['cumulative_expected'])
            if old_index > max(expected_remove):
                cut['cumulative_expected']['toffoli_like'] -= 0.5
        status['cuts'].append(cut)
    parent_status_path.write_text(json.dumps(status, indent=2) + '\n')
    ledger = dict(notice=NOTICE, status='LITERAL_NATIVE_PHASE_PASS_COMPLETE_FULL_DOMAIN_PROOF_PENDING',
                  module_sha256=sha(__file__), bundle_sha256=sha(bundle_path),
                  parent_raw_sha256=bundle['parent_raw_sha256'], native_raw_sha256=sha(text_path),
                  native_kmb_sha256=sha(raw_directory / 'study.kmb'),
                  retained_classical_owner=retained, copy_after_parent_operation=bundle['begin_operation'],
                  classical_clear_before_parent_operation=last,
                  quantum_owners=44, independent_HMR_events=program.measurements,
                  all_original_value_and_HMR_operations_retained=True,
                  original_component_ledgers_refer_to_parent_emission_operation_indices=True,
                  removed_diagonal_operations=bundle['removed_diagonal_operations'],
                  inserted_CCZ=1, inserted_free_phase_gates=len(bundle['correction_schedule']),
                  guard_receipts=guard_receipts, resources=resources,
                  exact_expected_Toffoli_saving= '1/2',
                  modelled_finished_expected_Toffoli=bundle['modelled_finished_expected_Toffoli'], qualified=False)
    (raw_directory.parent / 'TEMPORAL_PHASE_LEDGER.json').write_text(json.dumps(ledger, indent=2) + '\n')
    print(json.dumps(dict(status=ledger['status'], Q=44, exact_raw_resources=resources['mean'],
                          native_raw_sha256=ledger['native_raw_sha256'])), flush=True)
