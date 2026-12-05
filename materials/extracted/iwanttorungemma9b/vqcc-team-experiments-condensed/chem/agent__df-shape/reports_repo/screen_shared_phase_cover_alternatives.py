"""Search alternate optimal phase covers under the shared-cache objective."""
from __future__ import annotations

import json
import sys
from itertools import permutations
from pathlib import Path

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import csc_matrix, vstack

ROOT = Path('/home/user/work')
sys.path.insert(0, str(ROOT / 'bundle/df_compiler/tools'))
import emit_compliant as e  # noqa: E402
from phase_cover import LABELS, derive_items, solve as solve_reference, variants_need  # noqa: E402
from emit_clean_target_shared import _best_phase_reuse_order  # noqa: E402

DECOMP = ROOT / 'bundle/df_compiler/dfcx_decomp'
CURRENT = ROOT / 'out/candidates/public_clean_cover_late_shared_outputbit/build_stats.json'
OUT = ROOT / 'out/experiments/shared_cache_phase_cover_alternatives.json'


def exact_cover_model(items):
    item_vars = [variants_need(frozenset(item)) for item in items]
    uniq = []
    for variants in item_vars:
        if variants not in uniq:
            uniq.append(variants)
    candidates = []
    for mask in range(1 << len(LABELS)):
        if mask.bit_count() <= 8 and any(
            any((v & ~mask) == 0 for v in variants) for variants in uniq
        ):
            candidates.append(mask)
    rows, cols = [], []
    for ri, variants in enumerate(uniq):
        for ci, mask in enumerate(candidates):
            if any((v & ~mask) == 0 for v in variants):
                rows.append(ri)
                cols.append(ci)
    A = csc_matrix((np.ones(len(rows)), (rows, cols)), shape=(len(uniq), len(candidates)))
    cardinality = np.asarray([x.bit_count() for x in candidates], dtype=float)
    return item_vars, candidates, A, cardinality


def phases_from_selected(items, item_vars, selected, rng=None):
    phase_live = [set() for _ in selected]
    phase_items = [[] for _ in selected]
    if rng is None:
        order = sorted(range(len(items)), key=lambda i: (-min(v.bit_count() for v in item_vars[i]),
                                                         -len(items[i]), i))
        for i in order:
            choices = []
            for p, mask in enumerate(selected):
                for v in item_vars[i]:
                    if (v & ~mask) == 0:
                        vm = {LABELS[j] for j in range(len(LABELS)) if (v >> j) & 1}
                        delta = len(phase_live[p] | vm) - len(phase_live[p])
                        choices.append((delta, len(phase_live[p] | vm), p, vm))
            if not choices:
                raise RuntimeError(f'no selected cache covers item {i}')
            _, _, p, vm = min(choices)
            phase_live[p] |= vm
            phase_items[p].append(i)
    else:
        options = []
        for vars_ in item_vars:
            opts = [(p, v) for p, mask in enumerate(selected) for v in vars_ if (v & ~mask) == 0]
            options.append(opts)
        for i, opts in enumerate(options):
            p, v = opts[int(rng.integers(len(opts)))]
            phase_live[p].update(LABELS[j] for j in range(len(LABELS)) if (v >> j) & 1)
            phase_items[p].append(i)
    return [
        {'live': tuple(sorted(live, key=lambda m: (m.bit_count(), m))),
         'items': idxs}
        for live, idxs in zip(phase_live, phase_items) if idxs
    ]


def shared_cost(phases):
    _, _, _, stats = _best_phase_reuse_order(
        [{'live': p['live'], 'idxs': [i for i in p['items'] if i < 3000]} for p in phases]
    )
    return stats['z_cache_computes']


def main(alternatives: int = 20, assignment_samples: int = 100) -> None:
    official_stats = json.loads(CURRENT.read_text())
    results = []
    for k in range(15):
        path = DECOMP / (f'public_lower{k}.npz' if k >= 11 else f'public_decomp{k}.npz')
        items, n_products, _gmonos = derive_items(k, path)
        item_vars, candidates, A, cardinality = exact_cover_model(items)
        ref = solve_reference(items)
        optimum = ref['mip_cost']
        current = official_stats[k]['z_cache_computes']
        best = current
        best_phases = None
        rng = np.random.default_rng(83000 + k)
        no_good_rows = []
        no_good_bounds = []
        selected_seen = set()
        alt_count = 0
        for attempt in range(alternatives):
            constraints = [LinearConstraint(A, np.ones(A.shape[0]), np.full(A.shape[0], np.inf)),
                           LinearConstraint(cardinality.reshape(1,-1), -np.inf, optimum)]
            if no_good_rows:
                NG = csc_matrix(np.vstack(no_good_rows))
                constraints.append(LinearConstraint(NG, -np.inf, np.asarray(no_good_bounds)))
            objective = cardinality + rng.uniform(0.0, 1e-5, len(cardinality))
            result = milp(objective, integrality=np.ones(len(candidates)),
                          bounds=Bounds(np.zeros(len(candidates)), np.ones(len(candidates))),
                          constraints=constraints,
                          options={'time_limit': 30.0, 'mip_rel_gap': 0.0})
            if result.x is None:
                break
            chosen = [i for i, x in enumerate(result.x) if x > 0.5]
            if int(round(cardinality[chosen].sum())) != optimum:
                continue
            key = tuple(chosen)
            if key in selected_seen:
                continue
            selected_seen.add(key)
            alt_count += 1
            row = np.zeros(len(candidates), dtype=float)
            row[chosen] = 1.0
            row[[i for i in range(len(candidates)) if i not in chosen]] = -1.0
            no_good_rows.append(row)
            no_good_bounds.append(float(len(chosen) - 1))
            selected = [candidates[i] for i in chosen]
            phase_options = [phases_from_selected(items, item_vars, selected)]
            for _ in range(assignment_samples):
                phase_options.append(phases_from_selected(items, item_vars, selected, rng))
            for phases in phase_options:
                cost = shared_cost(phases)
                if cost < best:
                    best = cost
                    best_phases = [
                        {'live': list(p['live']), 'items': p['items'],
                         'products': [i for i in p['items'] if i < n_products]}
                        for p in phases
                    ]
        row = {
            'k': k, 'products': n_products, 'minimum_phase_cover_cost': optimum,
            'current_shared_z_computes': current, 'best_alternative_shared_z_computes': best,
            'saved_z_computes': current - best, 'alternate_optimal_covers_examined': alt_count,
            'random_assignments_per_cover': assignment_samples,
            'best_phase_plan': best_phases,
        }
        results.append(row)
        print(json.dumps({key: value for key, value in row.items() if key != 'best_phase_plan'}), flush=True)
    OUT.write_text(json.dumps(results, indent=2) + '\n')


if __name__ == '__main__':
    main(alternatives=50, assignment_samples=100)
