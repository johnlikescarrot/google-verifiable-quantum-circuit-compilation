"""Cost proxies and legal row-permutation helpers for df-perm."""
from __future__ import annotations

import json
import random
from pathlib import Path

import numpy as np

ROOT = Path('/home/user/work')
BASE = ROOT / 'bundle/public_best/dfthcsos/submission.npz'


def gf2_rank(rows):
    pivots = {}
    for value in rows:
        v = int(value)
        while v:
            p = v.bit_length() - 1
            if p in pivots:
                v ^= pivots[p]
            else:
                pivots[p] = v
                break
    return len(pivots)


def table_permutation(group_order=None, within=None):
    if group_order is None:
        group_order = np.arange(8)
    else:
        group_order = np.asarray(group_order, dtype=int)
    if within is None:
        within = np.tile(np.arange(143), (8, 1))
    within = np.asarray(within, dtype=int)
    perm = np.arange(1220)
    for new_rho in range(8):
        old_rho = int(group_order[new_rho])
        perm[76 + 143 * new_rho:76 + 143 * (new_rho + 1)] = (
            76 + 143 * old_rho + within[new_rho]
        )
    return perm


def apply_perm(words, perm):
    return np.asarray(words)[np.asarray(perm, dtype=int)].copy()


def coded_proxy(words, ks=range(4, 15)):
    import sys
    sys.path.insert(0, str(ROOT / 'out/tools/bundle/public_code/lera_dfthc_refit'))
    import tensorqrom as tq

    out = []
    for k in ks:
        delta = words[:, 5 * k:5 * k + 5].astype(np.int64).copy()
        if k:
            delta ^= words[:, 5 * k - 5:5 * k]
        C = tq.anf_tensor(delta, 8, 4)[1:, 1:, :]
        ranks = []
        for o in range(C.shape[2]):
            rows = [sum(int(C[z, y, o]) << z for z in range(C.shape[0]))
                    for y in range(C.shape[1])]
            ranks.append(gf2_rank(rows))
        out.append({
            'k': int(k),
            'per_output_ranks': ranks,
            'sum_ranks': int(sum(ranks)),
            'sum_ceil_half': int(sum((r + 1) // 2 for r in ranks)),
        })
    return out


def score_proxy(per_loader):
    return sum(x['sum_ceil_half'] for x in per_loader)


def random_permutation(seed, groups=False, rows=True):
    rng = np.random.default_rng(seed)
    group_order = rng.permutation(8) if groups else np.arange(8)
    within = np.stack([rng.permutation(143) if rows else np.arange(143)
                       for _ in range(8)])
    return table_permutation(group_order, within)


def main():
    baseline = np.load(BASE)['angle_words'].astype(np.int64)
    records = []
    p = coded_proxy(baseline)
    records.append({'name': 'baseline', 'score': score_proxy(p), 'loaders': p})
    for seed in range(20):
        for groups, rows, kind in ((False, True, 'within'), (True, False, 'groups'), (True, True, 'combined')):
            perm = random_permutation(seed, groups, rows)
            q = coded_proxy(apply_perm(baseline, perm))
            records.append({'name': kind, 'seed': seed, 'score': score_proxy(q), 'loaders': q,
                            'perm': perm.tolist()})
            print(kind, seed, score_proxy(q), flush=True)
    records.sort(key=lambda x: x['score'])
    Path(ROOT / 'out/permutation_proxy.json').write_text(json.dumps(records, indent=2))
    print('BEST', [(r['name'], r.get('seed'), r['score']) for r in records[:10]])


if __name__ == '__main__':
    main()
