#!/usr/bin/env python3
"""Apply a deterministic low-bit amplitude mask to selected angle batches.

For an ANGLE batch k, its five angle columns are k*J:(k+1)*J.  Only the
two-body vector rows are changed.  Each selected entry has
floor(log2(AREF/|parent amplitude|)) low word bits declared free, capped by
brot; this helper assigns those free bits to zero so the loader compiler can
price the resulting exact word table.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

VERIFIER = Path('/home/user/quantum-competition/verifiers/dfthcsos')
import sys
sys.path.insert(0, str(VERIFIER))
from scoreinfra import dfthc_math as dm  # noqa: E402


def decode_parent_amplitudes(words: np.ndarray, edges: np.ndarray, brot: int) -> np.ndarray:
    nvec, nangle = words.shape
    if edges.shape != (nangle, 2):
        raise ValueError(f'tree_edges shape {edges.shape} does not match {nangle} angle columns')
    dim = nangle + 1
    u = np.zeros((nvec, dim), dtype=np.float64)
    u[:, 0] = 1.0
    amps = np.zeros_like(words, dtype=np.float64)
    scale = 1 << (brot - 1)
    for t, (parent, child) in enumerate(edges.astype(np.int64)):
        amps[:, t] = np.abs(u[:, parent])
        oldp = u[:, parent].copy()
        oldc = u[:, child].copy()
        theta = np.pi * words[:, t].astype(np.float64) / scale
        cosine, sine = np.cos(theta), np.sin(theta)
        u[:, parent] = cosine * oldp - sine * oldc
        u[:, child] = sine * oldp + cosine * oldc
    if not np.allclose(np.linalg.norm(u, axis=1), 1.0, atol=2e-12):
        raise AssertionError('tree replay did not preserve normalized vectors')
    return amps


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source_npz', type=Path)
    ap.add_argument('out_npz', type=Path)
    ap.add_argument('--aref', type=float, required=True)
    ap.add_argument('--loaders', type=int, nargs='+', required=True)
    ap.add_argument('--max-free-bits', type=int, default=None,
                    help='cap free bits per entry (default: brot)')
    ap.add_argument('--assignment', choices=('zero', 'random', 'path'), default='zero',
                    help='assign free bits to zero, randomly, or by a path DP minimizing total delta Hamming weight')
    ap.add_argument('--focus-weight', type=int, default=1,
                    help='delta-Hamming weight for the selected loader edges under --assignment path')
    ap.add_argument('--seed', type=int, default=0)
    args = ap.parse_args()
    src = np.load(args.source_npz, allow_pickle=False)
    arrays = {k: src[k].copy() for k in src.files}
    words = arrays['angle_words'].astype(np.int64)
    brot = int(np.asarray(arrays['brot']).reshape(-1)[0])
    j = words.shape[1] // 15
    if words.shape[1] != 15*j or words.shape[0] <= 76:
        raise ValueError(f'expected (76+two_body,15*J) words, got {words.shape}')
    if not np.isfinite(args.aref) or args.aref <= 0:
        raise ValueError('--aref must be finite and positive')
    if any(k < 0 or k >= 15 for k in args.loaders):
        raise ValueError('loader indices must be in 0..14')
    edges = arrays['tree_edges'].astype(np.int64)
    amps = decode_parent_amplitudes(words, edges, brot)
    selected_cols = sorted({c for k in args.loaders for c in range(k*j, (k+1)*j)})
    rows = np.arange(76, words.shape[0])
    ratio = args.aref / np.maximum(amps[np.ix_(rows, selected_cols)], np.finfo(np.float64).tiny)
    free_k = np.floor(np.log2(ratio)).astype(np.int64)
    max_free = brot if args.max_free_bits is None else int(args.max_free_bits)
    if not 0 <= max_free <= brot:
        raise ValueError('--max-free-bits must be in 0..brot')
    if args.focus_weight < 1:
        raise ValueError('--focus-weight must be positive')
    free_k = np.clip(free_k, 0, max_free)
    free_mask = ((1 << free_k) - 1).astype(np.int64)
    out_words = words.copy()
    view = out_words[np.ix_(rows, selected_cols)]
    original = view.copy()
    view &= ~free_mask
    if args.assignment == 'random':
        rng = np.random.default_rng(args.seed)
        random_bits = np.empty_like(view)
        for i in range(view.shape[0]):
            for jcol in range(view.shape[1]):
                k = int(free_k[i, jcol])
                random_bits[i, jcol] = rng.integers(0, 1 << k) if k else 0
        view |= random_bits
    elif args.assignment == 'path':
        # For each address, within-batch angle lane, and bit, delta[k] is the
        # XOR edge between words at rotation columns 5*k+lane and
        # 5*(k-1)+lane.  A two-state DP chooses all declared don't-care bits
        # jointly to minimize total delta Hamming weight on this path.
        free_all = np.zeros_like(words, dtype=np.int64)
        free_all[np.ix_(rows, selected_cols)] = free_k
        view_col = {int(col): local for local, col in enumerate(selected_cols)}
        for ri, row in enumerate(rows):
            for lane in range(j):
                cols = np.arange(lane, 15*j, j)
                for bit in range(brot):
                    allowed: list[tuple[int, ...]] = []
                    for col in cols:
                        if free_all[row, col] > bit:
                            allowed.append((0, 1))
                        else:
                            allowed.append(((int(words[row, col]) >> bit) & 1,))
                    costs = np.full((15, 2), np.inf, dtype=np.float64)
                    prev = np.full((15, 2), -1, dtype=np.int8)
                    edge_weights = [args.focus_weight if k in args.loaders else 1 for k in range(15)]
                    for value in allowed[0]:
                        costs[0, value] = edge_weights[0] * value
                    for k in range(1, 15):
                        for value in allowed[k]:
                            options = [(costs[k-1, before] + edge_weights[k] * (value ^ before), before)
                                       for before in (0, 1) if np.isfinite(costs[k-1, before])]
                            best_cost, best_before = min(options, key=lambda item: (item[0], item[1]))
                            costs[k, value] = best_cost
                            prev[k, value] = best_before
                    value = min((0, 1), key=lambda v: (costs[14, v], v))
                    path = [value]
                    for k in range(14, 0, -1):
                        value = int(prev[k, value])
                        path.append(value)
                    path.reverse()
                    for k, col in enumerate(cols):
                        if free_all[row, col] > bit:
                            local_col = view_col[int(col)]
                            if path[k]:
                                view[ri, local_col] |= 1 << bit
                            else:
                                view[ri, local_col] &= ~(1 << bit)
    out_words[np.ix_(rows, selected_cols)] = view
    arrays['angle_words'] = out_words.astype(arrays['angle_words'].dtype)
    decoded = dm.reconstruct_u_vectors(out_words / (1 << (brot-1)), edges)
    arrays['U'] = decoded[76:].reshape(arrays['U'].shape).astype(arrays['U'].dtype)
    args.out_npz.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(args.out_npz, **arrays)
    total_bits = int((words.shape[0]-76) * words.shape[1] * brot)
    selected_bits = int((words.shape[0]-76) * len(selected_cols) * brot)
    free_bits = int(free_k.sum())
    changed_words = int(np.count_nonzero(view != original))
    changed_bit_count = int(sum(int(x).bit_count() for x in (view ^ original).flat))
    def delta_hamming(table: np.ndarray) -> list[int]:
        counts = []
        for k in range(15):
            now = table[:, k*j:(k+1)*j].astype(np.int64)
            before = table[:, (k-1)*j:k*j].astype(np.int64) if k else np.zeros_like(now)
            counts.append(int(sum(int(x).bit_count() for x in (now ^ before).flat)))
        return counts
    result = {
        'source': str(args.source_npz), 'output': str(args.out_npz),
        'aref': args.aref, 'loaders': args.loaders, 'J': j, 'brot': brot,
        'max_free_bits_per_entry': max_free,
        'two_body_vectors': int(len(rows)), 'selected_angle_columns': selected_cols,
        'free_entries': int(np.count_nonzero(free_k)), 'free_angle_bits': free_bits,
        'free_fraction_of_selected_two_body_bits': free_bits / selected_bits,
        'free_fraction_of_all_two_body_bits': free_bits / total_bits,
        'changed_words': changed_words, 'changed_low_bits': changed_bit_count,
        'delta_hamming_before_per_loader': delta_hamming(words),
        'delta_hamming_after_per_loader': delta_hamming(out_words),
        'assignment': args.assignment, 'seed': args.seed,
        'focus_weight': args.focus_weight if args.assignment == 'path' else None,
        'free_k_histogram': {str(int(k)): int(np.count_nonzero(free_k == k))
                             for k in range(brot+1)},
        'note': 'benchmark table only; W/H2 are not refit',
    }
    args.out_npz.with_suffix('.mask.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
