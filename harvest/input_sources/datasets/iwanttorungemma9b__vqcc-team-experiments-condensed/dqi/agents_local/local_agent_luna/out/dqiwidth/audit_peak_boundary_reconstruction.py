#!/usr/bin/env python3
"""Find exact affine work-wire spills using separate peak-edge recipes.

At peak entry, clear a dormant work wire from an XOR of then-current q/bit
values. At peak exit, restore it from a separately derived XOR of the
then-current q/bit values. Source wires may change inside the peak; only the
cleared target must be untouched. All identities are over the exact symbolic
Boolean functions tracked by profile_current.Symbolic.
"""
import ast
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCRATCH = Path('/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth')
SRC = SCRATCH / 'cd71c482.kmx'
PROFILE_PATH = SCRATCH / 'current_symbolic_profile.json'
OUT = ROOT / 'peak_boundary_reconstruction.json'
PROFILE = json.loads(PROFILE_PATH.read_text())
source_hash = hashlib.sha256(SRC.read_bytes()).hexdigest()
if source_hash != PROFILE['source_kmx_sha256']:
    raise RuntimeError('KMX hash mismatch')

tree = ast.parse((ROOT / 'profile_current.py').read_text())
symbolic_node = next(n for n in tree.body
                     if isinstance(n, ast.ClassDef) and n.name == 'Symbolic')
namespace = {}
exec(compile(ast.Module(body=[symbolic_node], type_ignores=[]),
             str(ROOT / 'profile_current.py'), 'exec'), namespace)
Symbolic = namespace['Symbolic']

events_start, events_end = {}, {}
for section, data in PROFILE['sections'].items():
    for run_index, run in enumerate(data['peak_runs']):
        meta = {'section': section, 'run_index': run_index,
                'start': run['start'], 'end': run['end'],
                'dormant_work': run['dormant_work']}
        events_start[run['start']] = meta
        events_end[run['end']] = meta

sym = Symbolic()
q = [sym.fresh() if i < 840 else 0 for i in range(892)]
bits = [0] * 101418
active_cond = 1
cond_stack = []
section_ends = {data['range'][1] for data in PROFILE['sections'].values()}
results = []
active = None

def val(token):
    i = int(token[1:])
    return q[i] if token[0] == 'q' else bits[i]

def cond(parts):
    if 'if' not in parts:
        return active_cond
    return sym.mul(active_cond, val(parts[parts.index('if') + 1]))

def apply(parts, line_no):
    global active_cond
    op = parts[0]
    if op == 'PUSH_CONDITION':
        cond_stack.append(active_cond)
        active_cond = sym.mul(active_cond, val(parts[parts.index('if') + 1]))
    elif op == 'POP_CONDITION':
        if not cond_stack:
            raise RuntimeError(f'unmatched POP at {line_no}')
        active_cond = cond_stack.pop()
    elif op in ('APPEND_TO_REGISTER', 'REGISTER', 'INFO_TAG', 'CZ', 'CCZ', 'Z', 'NEG'):
        return
    elif op == 'R':
        i = int(parts[1][1:]); c = cond(parts)
        q[i] ^= sym.mul(c, q[i])
    elif op == 'HMR':
        i, bi = int(parts[1][1:]), int(parts[2][1:]); c = cond(parts)
        oldq, oldb = q[i], bits[bi]
        outcome = sym.fresh()
        q[i] = oldq ^ sym.mul(c, oldq)
        bits[bi] = oldb ^ sym.mul(c, oldb ^ outcome)
    elif op in ('BIT_STORE0', 'BIT_STORE1'):
        bi = int(parts[1][1:]); c = cond(parts)
        bits[bi] ^= sym.mul(c, bits[bi] ^ int(op[-1]))
    elif op == 'BIT_INVERT':
        bi = int(parts[1][1:]); bits[bi] ^= cond(parts)
    elif op == 'X':
        i = int(parts[1][1:]); q[i] ^= cond(parts)
    elif op == 'CX':
        a, dst = parts[1], parts[2]
        value = val(dst) ^ sym.mul(cond(parts), val(a))
        if dst[0] == 'q': q[int(dst[1:])] = value
        else: bits[int(dst[1:])] = value
    elif op == 'CCX':
        a, b, dst = parts[1:4]; c = cond(parts)
        q[int(dst[1:])] ^= sym.mul(c, sym.mul(val(a), val(b)))
    elif op == 'CSWAP':
        ctrl, aa, bb = parts[1:4]; c = cond(parts)
        ia, ib = int(aa[1:]), int(bb[1:])
        delta = sym.mul(c, sym.mul(val(ctrl), q[ia] ^ q[ib]))
        q[ia] ^= delta; q[ib] ^= delta
    elif op == 'SWAP':
        aa, bb = parts[1:3]; c = cond(parts)
        ia, ib = int(aa[1:]), int(bb[1:])
        delta = sym.mul(c, q[ia] ^ q[ib])
        q[ia] ^= delta; q[ib] ^= delta
    else:
        raise RuntimeError(f'unsupported opcode {op!r} at {line_no}: {parts!r}')

def source_id(kind, idx=0):
    if kind == 'q': return idx
    if kind == 'b': return 892 + idx
    if kind == 'one': return 892 + len(bits)
    raise ValueError(kind)

def decode_combo(combo):
    qsrc, bsrc, one = [], [], False
    while combo:
        bit = combo & -combo
        sid = bit.bit_length() - 1
        combo ^= bit
        if sid < 892:
            qsrc.append(sid)
        elif sid < 892 + len(bits):
            bsrc.append(sid - 892)
        elif sid == 892 + len(bits):
            one = True
        else:
            raise RuntimeError(f'bad source index {sid}')
    return {'q_sources': qsrc, 'bit_sources': bsrc,
            'uses_constant_one': one,
            'primitive_gate_count': len(qsrc) + len(bsrc) + int(one),
            'implementation': 'CX q_source q_target for q_sources; X q_target if b_source for each bit source; X q_target for constant one'}

def endpoint_basis(qstate, bstate, dormant):
    """Return independent work sources and exact dependencies for each q."""
    basis = {}
    independent_work = set()
    dependencies = {}

    def insert(expr, sid):
        vector, combo = expr, 1 << sid
        while vector:
            pivot = vector.bit_length() - 1
            prior = basis.get(pivot)
            if prior is None:
                basis[pivot] = (vector, combo)
                return True, None
            vector ^= prior[0]
            combo ^= prior[1]
        # The residual is zero, so combo contains the target's own source bit
        # plus a source-only recipe; remove that target bit before returning.
        return False, combo ^ (1 << sid)

    # Interface q and classical bits are fixed resources, even if they change
    # during the peak. Their entry and exit values are handled separately.
    for i in range(840):
        if qstate[i]: insert(qstate[i], source_id('q', i))
    for i, expr in enumerate(bstate):
        if expr: insert(expr, source_id('b', i))
    insert(1, source_id('one'))

    # Prefer all noncandidate work wires as retained sources; then a minimal
    # greedy basis among dormant candidates. Dependent candidate targets are
    # recipes from this retained basis, so multiple clears compose.
    order = [i for i in range(840, 892) if i not in dormant]
    order += sorted(dormant)
    for i in order:
        expr = qstate[i]
        if not expr:
            continue
        is_independent, combo = insert(expr, source_id('q', i))
        if is_independent:
            if i >= 840:
                independent_work.add(i)
        else:
            dependencies[i] = decode_combo(combo)
    return independent_work, dependencies

line_no = 0
with SRC.open() as src:
    for line in src:
        line_no += 1
        parts = line.split()
        if not parts:
            continue
        if line_no in events_start:
            if active is not None:
                raise RuntimeError('overlapping peak runs not supported')
            active = events_start[line_no]
            active['q_before'] = q.copy()
            active['bits_before'] = bits.copy()
            active['entry_condition_depth'] = len(cond_stack)
            active['entry_condition'] = active_cond
            active['touched_q'] = set()
        if active is not None:
            active['touched_q'].update(
                int(p[1:]) for p in parts[1:]
                if len(p) > 1 and p[0] == 'q' and p[1:].isdigit())
        apply(parts, line_no)
        if line_no in events_end:
            if active is None or active['end'] != line_no:
                raise RuntimeError(f'peak end mismatch at {line_no}')
            active['q_after'] = q.copy()
            active['bits_after'] = bits.copy()
            active['exit_condition_depth'] = len(cond_stack)
            active['exit_condition'] = active_cond
            dormant = set(active['dormant_work'])
            unexpected_touches = sorted(dormant & active['touched_q'])
            if unexpected_touches:
                raise RuntimeError(f'dormant wires touched in run: {unexpected_touches}')
            for target in dormant:
                if not active['q_before'][target] or active['q_before'][target] != active['q_after'][target]:
                    raise RuntimeError(f'q{target} is not stable nonzero across run')

            safe_boundary_context = (
                active['entry_condition_depth'] == 0 and active['entry_condition'] == 1
                and active['exit_condition_depth'] == 0 and active['exit_condition'] == 1)
            if safe_boundary_context:
                start_basis, start_deps = endpoint_basis(
                    active['q_before'], active['bits_before'], dormant)
                end_basis, end_deps = endpoint_basis(
                    active['q_after'], active['bits_after'], dormant)
            else:
                start_basis, end_basis, start_deps, end_deps = set(), set(), {}, {}
            removable = (sorted(dormant - start_basis - end_basis)
                         if safe_boundary_context else [])
            recipes = []
            for target in removable:
                if target not in start_deps or target not in end_deps:
                    raise RuntimeError(f'missing endpoint dependency for q{target}')
                # Replay the XOR certificates against exact symbolic vectors.
                for qstate, bstate, recipe in (
                        (active['q_before'], active['bits_before'], start_deps[target]),
                        (active['q_after'], active['bits_after'], end_deps[target])):
                    expr = int(recipe['uses_constant_one'])
                    for i in recipe['q_sources']: expr ^= qstate[i]
                    for i in recipe['bit_sources']: expr ^= bstate[i]
                    expected = qstate[target]
                    if expr != expected:
                        raise RuntimeError(f'bad q{target} endpoint identity')
                recipes.append({
                    'target': target,
                    'entry': start_deps[target],
                    'exit': end_deps[target],
                    'added_T': 0,
                    'entry_gates': start_deps[target]['primitive_gate_count'],
                    'exit_gates': end_deps[target]['primitive_gate_count'],
                })
            results.append({
                'section': active['section'], 'run_index': active['run_index'],
                'start': active['start'], 'end': active['end'],
                'entry_condition_depth': active['entry_condition_depth'],
                'exit_condition_depth': active['exit_condition_depth'],
                'safe_unconditional_boundaries': safe_boundary_context,
                'candidate_dormant_count': len(dormant),
                'entry_basis_work': sorted(start_basis),
                'exit_basis_work': sorted(end_basis),
                'removable_count': len(removable),
                'removable_targets': removable,
                'added_cnot_like_gates': sum(x['entry_gates'] + x['exit_gates'] for x in recipes),
                'recipes': recipes,
            })
            active = None
        if line_no in section_ends:
            if cond_stack or active_cond != 1:
                raise RuntimeError(f'condition stack not clean at section boundary {line_no}')
            qbits, rank = sym.rebase(q + bits)
            q = qbits[:len(q)]
            bits = qbits[len(q):len(q) + len(bits)]
        if line_no % 5_000_000 == 0:
            print(f'processed {line_no:,}; completed peak runs={len(results)}',
                  file=sys.stderr, flush=True)

if active is not None:
    raise RuntimeError('unfinished peak run')
if len(results) != sum(len(x['peak_runs']) for x in PROFILE['sections'].values()):
    raise RuntimeError(f'captured {len(results)} peak runs')

by_section = {}
for section in PROFILE['sections']:
    group = [x for x in results if x['section'] == section]
    by_section[section] = {
        'peak_runs': len(group),
        'runs_with_boundary_reconstruction': sum(bool(x['removable_count']) for x in group),
        'max_removable_targets_per_run': max((x['removable_count'] for x in group), default=0),
        'total_removable_targets': sum(x['removable_count'] for x in group),
        'max_added_cnot_like_gates_per_run': max((x['added_cnot_like_gates'] for x in group), default=0),
    }

OUT.write_text(json.dumps({
    'source_kmx_sha256': source_hash,
    'method': 'at each peak, capture all q and classical-bit Boolean functions just before the first peak line and just after the last. Require unconditional condition-stack depth zero at both insertion boundaries. For each edge, Gaussian-eliminate all interface q values, all current classical bits, constant one, then work wires (noncandidate first); a dormant work q is clearable iff dependent on retained sources at both edges. Entry and exit recipes are separate. Recipes use CX q_source q_target, X q_target if b_source, and optional X q_target; they are exact symbolic XOR identities and use no target removed in the same run. The target is checked untouched through the peak, so intervening arbitrary gates/measurements do not depend on its cleared value.',
    'summary_by_section': by_section,
    'peak_runs': results,
}, indent=2) + '\n')
print(json.dumps(by_section, indent=2))
print(f'wrote {OUT}')
