"""Price a shared dyadically rounded slope and test two corrections at the exceptional roots."""
from itertools import combinations, combinations_with_replacement
import json
import sys

import numpy as np

from quarter_weights import D, HERE, root_data


def allowed_intercepts(guard, displacement, parity):
    hi = np.maximum(displacement, 0).astype(np.uint64)
    lo = np.maximum(-displacement, 0).astype(np.uint64)
    options = (guard << hi) >> lo
    return np.bitwise_and.reduce(options, axis=-1) & parity


def cheap_slopes(floor):
    guard = np.load(HERE / f'coarse_allowed_{floor}.npy', mmap_mode='r')
    w, intercept, q, starts = root_data()
    denominator = 1 << np.arange(9, -1, -1, dtype=np.int64)
    menus = [(delta, theta) for delta in [0, -1, 1, -2, 2, -3, 3, -4, 4, -5, 5]
             for theta in [4, 3, 5, 2, 6, 1, 7, 0, 8]]
    slope = D[None, :, None] + np.array([delta for delta, _ in menus])[:, None, None]
    bias = np.array([theta for _, theta in menus])[:, None, None]
    scaled = (8 * slope + bias * denominator) // (8 * denominator)
    scaled[:, :, 9] = slope[:, :, 0]
    errors = 2 * scaled - w[None, :, :]
    valid = np.zeros((len(intercept), len(menus)), dtype=np.uint64)
    parity_masks = [np.uint64(sum(1 << j for j in range(p, 33, 2))) for p in (0, 1)]
    expanded = (np.arange(1024)[:, None] >> np.arange(10)) & 1
    for v in range(len(intercept)):
        sl = slice(starts[v], starts[v+1])
        pat, rev = np.unique(errors[:, v, :], axis=0, return_inverse=True)
        drift = pat @ expanded[q[sl]].T
        valid[v] = allowed_intercepts(guard[sl], drift, parity_masks[intercept[v] & 1])[rev]
    covered = valid.any(axis=1)
    left = covered.copy()
    greedy = []
    while left.any():
        j = int(np.argmax(np.count_nonzero(valid[left], axis=0)))
        hits = left & (valid[:, j] != 0)
        greedy.append([menus[j], int(hits.sum())])
        left &= ~hits
    idx = int(np.argmax(np.count_nonzero(valid, axis=0)))
    result = dict(floor=floor, policies=len(menus), covered=int(covered.sum()),
                  missing=np.flatnonzero(~covered).tolist(), best_fixed_policy=menus[idx],
                  best_fixed_count=int(np.count_nonzero(valid[:, idx])), greedy_cover=greedy)
    (HERE / f'quarter_slopes_{floor}.json').write_text(json.dumps(result, indent=1)+'\n')
    np.savez_compressed(HERE / f'quarter_slopes_{floor}.npz', valid=valid, menus=menus)
    print(floor, 'affordable slope form', result['covered'], 'fixed coverage', result['best_fixed_count'],
          'greedy cover', greedy[:12], flush=True)


def exceptional(floor):
    one = json.loads((HERE / f'quarter_curvature_{floor}.json').read_text())
    guard = np.load(HERE / f'coarse_allowed_{floor}.npy', mmap_mode='r')
    weights, intercept, q, starts = root_data()
    pairs = [(i, i) for i in range(9, -1, -1)] + list(combinations(range(10), 2))
    features = [(a, b, s) for a, b in pairs for s in (-1, 1)]
    evidence = {}
    pop = np.bitwise_count(np.arange(1024, dtype=np.uint16)).astype(np.int8)
    for v in one['unserved']:
        sl = slice(starts[v], starts[v+1])
        h = q[sl]
        odd = np.flatnonzero(weights[v] & 1)
        sig = sum(((h >> k) & 1) << j for j, k in enumerate(odd))
        par = np.uint64(sum(1 << j for j in range(intercept[v] & 1, 33, 2)))
        p = np.arange(1 << len(odd))
        base = 2*pop[p[:, None] & sig] - pop[sig]
        fs = np.asarray([2 * s * ((h >> a) & (h >> b) & 1) for a, b, s in features])
        # Try two affine digit adjustments first, then one nonlinear product, then two.
        order = sorted(combinations_with_replacement(range(len(features)), 2),
                       key=lambda z: sum(features[i][0] != features[i][1] for i in z))
        for i, j in order:
            opts = allowed_intercepts(guard[sl], base+fs[i]+fs[j], par)
            if np.any(opts):
                k = int(np.flatnonzero(opts)[0])
                bit = int(opts[k])
                evidence[v] = dict(corrections=[features[i], features[j]], odd=odd.tolist(),
                                   mask=k, intercept_delta=(bit & -bit).bit_length()-1-16)
                break
    report = dict(floor=floor, rootwise_feasible=4096-len(one['unserved'])+len(evidence),
                  remaining=[v for v in one['unserved'] if v not in evidence], examples=evidence)
    (HERE / f'quarter_two_corrections_{floor}.json').write_text(json.dumps(report, indent=2)+'\n')
    print(report, flush=True)


if __name__ == '__main__':
    mode, floor = sys.argv[1], int(sys.argv[2])
    (cheap_slopes if mode == 'slopes' else exceptional)(floor)
