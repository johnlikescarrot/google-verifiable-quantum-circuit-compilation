"""Exact weighted set cover for clean-target-aware z-cache phases."""
from functools import lru_cache
from itertools import combinations
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import csc_matrix

LABELS = (3, 5, 6, 7, 9, 10, 11, 12, 13, 14, 15)
LMAP = {m: i for i, m in enumerate(LABELS)}


@lru_cache(None)
def variants_m(m):
    if m in (1, 2, 4, 8):
        return (0,)
    out = set()
    a = (m - 1) & m
    while a:
        b = m ^ a
        if a < b:
            for x in variants_m(a):
                for y in variants_m(b):
                    out.add(x | y | (1 << LMAP[m]))
        a = (a - 1) & m
    return tuple(sorted(out, key=lambda x: (x.bit_count(), x)))


def variants_need(need):
    states = {0}
    for m in sorted(need, key=lambda x: (x.bit_count(), x)):
        states = {x | y for x in states for y in variants_m(m)}
    return tuple(sorted(states, key=lambda x: (x.bit_count(), x)))


def solve(items, item_caps):
    """Minimize computed AND count; each item needs a phase with an idle target
    slot iff its cap is 7. Cache size is at most its item's stated cap.
    Returns phases as (live_masks, item_indices) records.
    """
    if len(items) != len(item_caps):
        raise ValueError('items and item_caps must have equal length')
    if any(cap not in (7, 8) for cap in item_caps):
        raise ValueError('phase caps must be 7 or 8')
    item_vars = [variants_need(frozenset(x)) for x in items]
    # Equal requirements with different capacities are distinct cover rows.
    uniq = []
    for variants, cap in zip(item_vars, item_caps):
        key = (variants, cap)
        if key not in uniq:
            uniq.append(key)
    candidates = []
    for s in range(1 << len(LABELS)):
        n = s.bit_count()
        if n > 8:
            continue
        if any(n <= cap and any((v & ~s) == 0 for v in variants)
               for variants, cap in uniq):
            candidates.append(s)
    rows, cols = [], []
    for ri, (variants, cap) in enumerate(uniq):
        for ci, s in enumerate(candidates):
            if s.bit_count() <= cap and any((v & ~s) == 0 for v in variants):
                rows.append(ri)
                cols.append(ci)
    A = csc_matrix((np.ones(len(rows)), (rows, cols)),
                    shape=(len(uniq), len(candidates)))
    costs = np.array([s.bit_count() for s in candidates], float)
    res = milp(costs, integrality=np.ones(len(candidates)),
               bounds=Bounds(np.zeros(len(candidates)), np.ones(len(candidates))),
               constraints=LinearConstraint(A, np.ones(len(uniq)),
                                            np.full(len(uniq), np.inf)),
               options={'time_limit': 60.0, 'mip_rel_gap': 0.0})
    if res.x is None:
        raise RuntimeError(f'milp failed: {res.message}')
    selected = [candidates[i] for i, x in enumerate(res.x) if x > 0.5]
    # Greedily assign each requirement to the selected phase that adds the
    # fewest actual live monomials, respecting each item's maximum cache size.
    phase_live = [set() for _ in selected]
    phase_items = [[] for _ in selected]
    order = sorted(range(len(items)),
                   key=lambda i: (-min(v.bit_count() for v in item_vars[i]),
                                  -len(items[i]), -item_caps[i], i))
    for i in order:
        choices = []
        for p, s in enumerate(selected):
            if s.bit_count() > item_caps[i]:
                continue
            for v in item_vars[i]:
                if (v & ~s) == 0:
                    vm = {LABELS[j] for j in range(len(LABELS)) if (v >> j) & 1}
                    merged = phase_live[p] | vm
                    choices.append((len(merged) - len(phase_live[p]),
                                    len(merged), p, vm))
        if not choices:
            raise RuntimeError(f'no selected cache covers item {i}: {items[i]} cap={item_caps[i]}')
        _, _, p, vm = min(choices)
        phase_live[p] |= vm
        phase_items[p].append(i)
    phases = []
    for live, indices in zip(phase_live, phase_items):
        if indices:
            phases.append((tuple(sorted(live, key=lambda m: (m.bit_count(), m))), indices))
    for live, indices in phases:
        got = set(live)
        assert all(len(got) <= item_caps[i] for i in indices)
        for i in indices:
            assert any({LABELS[j] for j in range(len(LABELS)) if (v >> j) & 1} <= got
                       for v in item_vars[i])
    return {'phases': phases, 'selected_cache_sets': selected,
            'mip_cost': int(round(res.fun)), 'live_cost': sum(len(p[0]) for p in phases),
            'unique_requirements': len(uniq), 'solver_status': res.message,
            'optimality_gap': getattr(res, 'mip_gap', None)}
