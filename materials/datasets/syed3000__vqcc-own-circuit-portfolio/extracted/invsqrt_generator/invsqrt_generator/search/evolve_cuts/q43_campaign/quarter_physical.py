"""Fit and validate reversible four-seed-bit numerator rows, including top-bit retirement."""
import json
import sys
from itertools import combinations_with_replacement

import numpy as np
from quarter_compact import allowed_intercepts
from quarter_weights import D, HERE, root_data


def pick_intercept(bits, original):
    pool = [(original+j-16)//2 for j in range(33) if int(bits) & (1 << j)]
    return min(pool, key=lambda n: abs(2*n-original))


def affine_fits(v, ws, original, q, guard, normal_dirs, mask_row):
    """Yield small, shared-rounding variations before the arbitrary digit changes."""
    odd = np.flatnonzero(ws & 1)
    passing = np.flatnonzero(mask_row)
    seen = set()
    for mask in sorted(passing, key=lambda m: (int(m).bit_count(), int(m))):
        pattern = int(normal_dirs) ^ int(mask)
        adjusted = ws // 2 + ((pattern >> np.arange(10)) & (ws & 1))
        key = tuple(adjusted)
        if key not in seen:
            seen.add(key)
            yield adjusted, mask_row[mask], 0
    # For an otherwise missed address, let at most two digit coefficients move
    # by an additional unit. Trying these linear changes avoids an h-dependent AND.
    opts = np.arange(1 << len(odd))
    digit_options = np.tile(ws // 2, (len(opts), 1))
    digit_options[:, odd] += (opts[:, None] >> np.arange(len(odd))) & 1
    qb = (q[:, None] >> np.arange(10)) & 1
    base = (2*digit_options-ws) @ qb.T
    par = np.uint64(sum(1 << j for j in range(int(original) & 1, 33, 2)))
    changes = [(i, s) for i in range(9, -1, -1) for s in (-1, 1)]
    corrections = [[one] for one in changes]
    corrections += list(combinations_with_replacement(changes, 2))
    for change in corrections:
        shift = sum(2 * s * qb[:, i] for i, s in change)
        fits = allowed_intercepts(guard, base + shift, par)
        for idx in np.flatnonzero(fits):
            adjusted = digit_options[idx].copy()
            for i, s in change:
                adjusted[i] += s
            key = tuple(adjusted)
            if key not in seen:
                seen.add(key)
                yield adjusted, fits[idx], len(change)


def split_rows(weights, target, q):
    """Construct integer row operands with valid wrap behaviour at each physical width."""
    bits = (q[:, None] >> np.arange(10)) & 1
    # At the end of row i the raw control bit is the sign of the new low word.
    # A zero control must leave [0,M); a one control must leave [-M,0).
    history = np.zeros(len(q), dtype=np.int64)
    lo = np.empty(10, dtype=np.int64)
    hi = np.empty_like(lo)
    for i in range(10):
        history += bits[:, i] * weights[i]
        width = 1 << (4+i)
        upper_half = bits[:, i] == 0
        lo[i] = np.max(history - width * ~upper_half)
        hi[i] = np.min(history + width * upper_half - 1)
    if np.any(lo > hi) or not lo[-1] <= target <= hi[-1]:
        return None
    # Prefer splits adjacent to half of each digit. If the exact Q4.10 port
    # tolerates several intercepts, stay close to the compact physical source.
    target_parts = np.empty(11, dtype=np.int64)
    target_parts[10] = target
    for i in range(9, -1, -1):
        mn, mx = (lo[i-1], hi[i-1]) if i else (-8, 7)
        target_parts[i] = np.clip(target_parts[i+1] - (weights[i]//2), mn, mx)
    return target_parts[0], np.diff(target_parts)


def forward_inverse(q, seed, weights, positive):
    h = q-512
    original = (seed & 15) | ((h & 1023) << 4)
    start = original ^ (1 << 13)
    word = start.copy()
    for inverse in (False, True):
        if inverse:
            word ^= 1 << 13
        for i in (range(9,-1,-1) if inverse else range(10)):
            bit = (word >> (4+i)) & 1
            mask = (1 << (4+i)) - 1
            addend = positive[i] - weights[i] * bit
            step = -addend if inverse else addend
            word = (word & ~mask) | ((word+step) & mask)
        word ^= 1 << 13
        if not inverse:
            result = word.copy()
    if not np.array_equal(word, original):
        raise AssertionError('row arithmetic inverse did not restore h and its seed')
    return result


def run(floor):
    ws, intercept, q, starts = root_data()
    saved = np.load(HERE / f'quarter_weights_{floor}.npz')
    masks, dirs = saved['mask'], saved['nominal_dirs']
    guard = np.load(HERE / f'coarse_allowed_{floor}.npy', mmap_mode='r')
    tables = np.zeros((4096, 22), dtype=np.int64)
    missing = []
    corrections = np.zeros(3, dtype=np.int32)
    nq = 0
    for v in range(4096):
        sl = slice(starts[v], starts[v+1])
        h = q[sl]
        qb = (h[:, None] >> np.arange(10)) & 1
        origin = intercept[v] - qb @ ws[v]
        for weights, passing, extra in affine_fits(v, ws[v], intercept[v], h, guard[sl], dirs[v], masks[v]):
            targets = [(intercept[v]+j-16)//2 for j in range(33) if int(passing) & (1 << j)]
            for target in sorted(targets, key=lambda n: abs(2*n-intercept[v])):
                form = split_rows(weights, target, h)
                if form is None:
                    continue
                seed, positive = form
                raw = forward_inverse(h, seed, weights, positive)
                candidate = ((raw+4096) & 8191)-4096
                if not np.array_equal(candidate, target-qb @ weights):
                    raise AssertionError(('physical/affine mismatch',v))
                if np.any((((raw >> 13) ^ (raw >> 12)) & 1) == 0):
                    continue
                delta = 2 * candidate - origin
                if np.max(abs(delta)) > 16 or np.any(((guard[sl] >> (16+delta).astype(np.uint64)) & 1) == 0):
                    raise AssertionError(('phase guard',v))
                tables[v] = [seed, target, *weights, *positive]
                corrections[extra] += 1
                nq += len(h)
                break
            else:
                continue
            break
        else:
            missing.append(v)
    np.savez_compressed(HERE / f'quarter_physical_{floor}.npz', chart=tables, missing=missing)
    result = dict(floor=floor, passing_roots=4096-len(missing), normalized_words=nq,
                  missing=missing, extra_digit_adjustments=corrections.tolist(),
                  all_checked_ports=['forward', 'arithmetic inverse', 'top-bit retirement', 'native phase guard'],
                  full_kickmix_circuit=False)
    (HERE / f'quarter_physical_{floor}.json').write_text(json.dumps(result, indent=1)+'\n')
    print('physical rows', result, flush=True)


if __name__ == '__main__':
    run(int(sys.argv[1]))
