"""Infer affine GF(2) encodings of g15 fields from row-aligned Modal probes."""
import json
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0, str(Path('bundle/dqi_block_testbed/scripts').resolve()))
from g15model import group_model
from explain import candidates

ROOT = Path('out/modal/normb_g15_paired_probe_result/g15paired7/code/out')
OUT = Path('out/g15_paired_field_basis.json')
SEEDS = (1, 2, 3)

def pack(snap, qubits):
    return sum((snap[q].astype(np.uint32) << i) for i, q in enumerate(qubits))

def field_columns(values):
    values = np.asarray(values, dtype=np.uint32)
    return np.stack([((values >> i) & 1).astype(np.uint8) for i in range(24)], axis=1)

def feature_matrix(fields):
    return np.concatenate([field_columns(v) for v in fields.values()] + [np.ones((len(next(iter(fields.values()))), 1), np.uint8)], axis=1)

def solve_many(A, Q):
    """Gauss-Jordan solve A*C=Q for all Q columns over GF(2)."""
    m, n = A.shape
    M = np.concatenate([A.copy().astype(np.uint8), Q.copy().astype(np.uint8)], axis=1)
    row = 0
    pivots = []
    for col in range(n):
        candidates = np.flatnonzero(M[row:, col])
        if not len(candidates):
            continue
        p = row + int(candidates[0])
        if p != row:
            M[[row, p]] = M[[p, row]]
        mask = M[:, col].astype(bool)
        mask[row] = False
        M[mask] ^= M[row]
        pivots.append(col)
        row += 1
        if row == m:
            break
    residual = M[row:, n:]
    solved = ~residual.any(axis=0)
    coeff = np.zeros((n, Q.shape[1]), dtype=np.uint8)
    for rr, col in enumerate(pivots):
        coeff[col] = M[rr, n:]
    return {'rank': row, 'full_feature_rank': row == n, 'coefficients': coeff, 'solved': solved}

def prep(seed):
    folder = ROOT / f'seed{seed}'
    st = np.load(folder / 'forward_start.npz')['qubits']
    en = np.load(folder / 'reverse_entry.npz')['qubits']
    ex = np.load(folder / 'post_reverse_checkpoint.npz')['qubits']
    mod = group_model(st, st, 15, st.shape[1])
    c = candidates(st, st, 15, st.shape[1])
    inp = {
        'x': c['x'],
        'iDf': np.asarray([__import__('gfmodel').einv(int(v)) for v in mod['Df']], np.uint32),
        'nsc': c['nsc'],
        'lsc': c['lsc'],
    }
    out = {'Df': mod['Df'], 'Nf': mod['Nf'], 'L0P': mod['Lf']}
    h0 = sum((st[12 + b].astype(np.uint32) << b) for b in range(12))
    return {'start': st, 'entry': en, 'exit': ex, 'inputs': inp, 'outputs': out, 'h0': h0}

all_data = {seed: prep(seed) for seed in SEEDS}
shots = all_data[1]['entry'].shape[1]
# Model value stability across HMR seeds is required before fitting a shared basis.
model_stability = {}
for region in ('inputs', 'outputs'):
    model_stability[region] = {}
    names = all_data[1][region].keys()
    for name in names:
        base = all_data[1][region][name]
        model_stability[region][name] = {
            f'seed{seed}': int(np.count_nonzero(all_data[seed][region][name] != base))
            for seed in SEEDS
        }

train = all_data[1]
summary = {'shots': shots, 'simulator_seeds': list(SEEDS), 'model_stability_mismatches': model_stability,
           'input_features': list(train['inputs']), 'output_features': list(train['outputs']), 'regions': {},
           'row_alignment': {f'seed{seed}': {
               'sv_match_seed1': bool(np.array_equal(np.load(ROOT / f'seed{seed}' / 'forward_start.npz')['sv'],
                                                     np.load(ROOT / 'seed1' / 'forward_start.npz')['sv'])),
               'gauge_label_changes_forward_to_entry': int(np.count_nonzero(
                   np.load(ROOT / f'seed{seed}' / 'reverse_entry.npz')['gauge'] !=
                   np.load(ROOT / f'seed{seed}' / 'forward_gauge.npz')['gauge'])),
           } for seed in SEEDS}}
for region, fields, snapshots, allowed in (
    ('reverse_entry', train['inputs'], train['entry'], range(840, 892)),
    ('reverse_exit', train['outputs'], train['exit'], range(840, 892)),
    ('entry_S60', {'nsc': train['inputs']['nsc']}, train['entry'], range(720, 744)),
    ('entry_S62', {'lsc': train['inputs']['lsc']}, train['entry'], range(744, 768)),
    ('exit_S60', {'Nf': train['outputs']['Nf']}, train['exit'], range(720, 744)),
    ('exit_S62', {'L0P': train['outputs']['L0P']}, train['exit'], range(744, 768)),
    ('entry_h0', {'h0': train['h0']}, train['entry'], range(12, 24)),
):
    A = feature_matrix(fields)
    qlist = list(allowed)
    sol = solve_many(A, snapshots[qlist].T)
    mappings = []
    for qi, ok in zip(qlist, sol['solved']):
        if ok:
            coeff = sol['coefficients'][:, qlist.index(qi)]
            active = []
            offset = int(coeff[-1])
            cursor = 0
            for name in fields:
                bits = [i for i in range(24) if coeff[cursor + i]]
                if bits:
                    active.append({'field': name, 'bits': bits})
                cursor += 24
            mappings.append({'qubit': qi, 'fields': active, 'offset': offset})
    summary['regions'][region] = {
        'feature_rank': sol['rank'], 'feature_count': A.shape[1], 'solved_qubits': mappings,
        'seed_cross_validation': {},
    }
    for seed in SEEDS:
        data = all_data[seed]
        snap = data['entry'] if 'entry' in region else data['exit']
        # Refit coefficients from seed1, validate against each seed's own model values.
        fields_s = fields if seed == 1 else (
            data['inputs'] if region in ('reverse_entry', 'entry_S60', 'entry_S62') else data['outputs']
        )
        if region.endswith('_S60'):
            fields_s = {'nsc' if region.startswith('entry') else 'Nf': fields_s['nsc' if region.startswith('entry') else 'Nf']}
        if region.endswith('_S62'):
            fields_s = {'lsc' if region.startswith('entry') else 'L0P': fields_s['lsc' if region.startswith('entry') else 'L0P']}
        if region == 'entry_h0':
            fields_s = {'h0': data['h0']}
        As = feature_matrix(fields_s)
        tests = []
        for mapping in mappings:
            qi = mapping['qubit']
            # Recover the same basis coefficients from the stored train solution.
            coeff = sol['coefficients'][:, qlist.index(qi)]
            pred = (As @ coeff) & 1
            tests.append(int(np.count_nonzero(pred.astype(bool) != snap[qi])))
        summary['regions'][region]['seed_cross_validation'][f'seed{seed}'] = {
            'mapped_wire_count': len(mappings), 'total_bit_mismatches': int(sum(tests)),
        }
OUT.write_text(json.dumps(summary, indent=2) + '\n')
print(json.dumps(summary, indent=2))
