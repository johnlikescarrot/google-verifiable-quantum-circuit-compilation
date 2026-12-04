"""Screen shorter native coefficient interpolators on the verified per-root phase lattice."""
import json
import sys
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent
ROUNDING = OUT.parent / 'q43_frontend' / 'rounding'
sys.path.insert(0, str(ROUNDING))
from care import A, B, D, S, coef, seedfull


def coefficient_options():
    roots = np.arange(4096)
    deltas = np.arange(-8, 9)
    native = np.full((4096, len(deltas)), -(1 << 60), np.int64)
    native[:, 4:13] = np.load(ROUNDING / 'table_margins.npz')['margins']
    best = native.copy()
    changes = np.load(ROUNDING / 'free_margins.npz')['margins']
    for toggle in range(8):
        ds = D ^ toggle
        ix = ds - D + 8
        best[roots, ix] = np.maximum(best[roots, ix], changes[:, toggle].max(axis=1))
        same = ((seedfull(roots, ds) // 2) ^ S) & 31
        valid = same < 8
        native[roots[valid], ix[valid]] = np.maximum(native[roots[valid], ix[valid]],
                                                       changes[roots[valid], toggle, same[valid]])
    free = np.load(ROUNDING / 'interpolate_margins.npz')['margins']
    best[:, 4:13] = np.maximum(best[:, 4:13], free.max(axis=2))
    native[:, 4:13] = np.maximum(native[:, 4:13], free[:, :, 2])
    assert np.all(native[:, 8] > 0) and np.all(best >= native)
    return native, best


def misses_for_pairs(options, floor):
    first = D[::2]
    step = np.arange(-8, 9)
    other = first[:, None] + step - D[1::2, None]
    good = (options[::2] > floor) & (abs(other) <= 8)
    good &= np.take_along_axis(options[1::2], np.clip(other + 8, 0, 16), axis=1) > floor
    return int((~good.any(axis=1)).sum())


def displacement(s, roots, skip):
    out = np.zeros((len(s), len(roots)), np.int64)
    for row in range(skip, 6):
        bit = roots >> row & 1
        shift = 5 - row
        carry = (s >> shift & 1) * (1 - bit)
        if shift:
            carry = carry + (s >> (shift - 1) & 1) * bit
        out += (1 - 2 * bit) * ((s >> (shift + 1)) + carry)
    return out


def fit_rows(options, floor, rows_removed, masks, address_control):
    records = []
    for group in range(64):
        v = np.arange(64 * group, 64 * group + 64)
        aa = np.arange(max(0, A[group] - 6), min(8191, A[group] + 6) + 1)
        ss = np.arange(max(0, B[group] - 9), min(127, B[group] + 9) + 1)
        tail = displacement(ss[:, None], v, rows_removed)
        assert np.array_equal((A[group] + displacement(np.array([[B[group]]]), v, 0))[0],
                              coef(A[group], B[group], v))
        best = None
        for mask in masks:
            # Each entry is an XOR into the intercept before the five/four remaining rows.
            # A zero mask on a tile allows a later controlled mask at the six-bit table loader.
            if not address_control and tuple(mask) != masks[0]:
                raise ValueError('global intercept mask must be fixed')
            inject = np.array(mask)[v & ((1 << rows_removed) - 1)]
            values = (aa[:, None, None] ^ inject) + tail
            delta = values - D[v]
            m = options[v, np.clip(delta + 8, 0, 16)]
            m[abs(delta) > 8] = -(1 << 60)
            failed = np.sum(m <= floor, axis=2)
            native_cost = np.abs(aa[:, None] - A[group]) + np.abs(ss - B[group])
            idx = np.lexsort((native_cost.ravel(), failed.ravel()))[0]
            i, j = np.unravel_index(idx, failed.shape)
            key = (int(failed[i, j]), int(native_cost[i, j]), tuple(mask))
            if best is None or key < best[0]:
                best = (key, dict(A=int(aa[i]), S=int(ss[j]), mask=list(mask),
                                  misses=v[m[i, j] <= floor].tolist()))
        records.append(best[1])
    return records


def main():
    native, free = coefficient_options()
    results = []
    for name, opt in [('native', native), ('flexible_seed', free)]:
        for floor in (0, 20_000_000, 28_660_648):
            pair_misses = misses_for_pairs(opt, floor)
            print(name, floor, 'incompatible adjacent pairs', pair_misses, flush=True)
            for masks, variable in [([(0, 0)], False), ([(0, 1)], False), ([(0, 2)], False),
                                     ([(0, j) for j in range(8)], True)]:
                rows = fit_rows(opt, floor, 1, masks, variable)
                missed = sum(len(z['misses']) for z in rows)
                print(' ', masks if not variable else 'per tile', missed, flush=True)
                results.append(dict(seed=name, floor=floor, masks=masks, per_tile=variable,
                                    incompatible_adjacent_pairs=pair_misses, missing=missed, rows=rows))
    (OUT / 'short_interpolation.json').write_text(json.dumps(results, separators=(',', ':')) + '\n')


if __name__ == '__main__':
    main()
