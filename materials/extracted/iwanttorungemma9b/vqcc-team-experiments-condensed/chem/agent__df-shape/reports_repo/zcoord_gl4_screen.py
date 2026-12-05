"""Exhaustively screen all affine GL(4,2) changes of the low address bits.

For a transformed product decomposition, z truth tables are pulled back by an
invertible linear map.  Product count is unchanged.  This reports whether any
basis change can break the current all-pairs z-monomial co-occurrence pattern,
which would lower the proven cache-compute floor for an eight-slot loader.
"""
from __future__ import annotations

import itertools
import json
import os
import time
from pathlib import Path

import numpy as np

ROOT = Path('/home/user/work')
K = int(os.environ.get('DF_ZK', '4'))
DECOMP = ROOT / 'bundle/df_compiler/dfcx_decomp' / (
    f'public_decomp{K}.npz' if K < 11 else f'public_lower{K}.npz')
OUT = ROOT / f'out/zcoord_affine_k{K}'
OUT.mkdir(parents=True, exist_ok=True)
NL = (3, 5, 6, 7, 9, 10, 11, 12, 13, 14, 15)
LIN = (1, 2, 4, 8)


def invertible(cols: tuple[int, ...]) -> bool:
    piv: dict[int, int] = {}
    for x in cols:
        v = x
        while v:
            p = v.bit_length() - 1
            if p in piv:
                v ^= piv[p]
            else:
                piv[p] = v
                break
        if not v:
            return False
    return len(piv) == 4


def affine_index_map(cols: tuple[int, ...], offset: int = 0) -> np.ndarray:
    return np.array([
        (cols[0] if z & 1 else 0) ^ (cols[1] if z & 2 else 0) ^
        (cols[2] if z & 4 else 0) ^ (cols[3] if z & 8 else 0)
        ^ offset for z in range(16)], dtype=np.int64)


def anf(rows: np.ndarray) -> np.ndarray:
    a = np.asarray(rows, dtype=np.uint8).copy()
    for bit in range(4):
        lo = [z for z in range(16) if (z >> bit) & 1]
        hi = [z ^ (1 << bit) for z in lo]
        a[:, lo] ^= a[:, hi]
    return a


def need_masks(az: np.ndarray, bz: np.ndarray) -> np.ndarray:
    aa, bb = anf(az), anf(bz)
    idx = {m: i for i, m in enumerate(NL)}
    out = np.zeros(len(az), dtype=np.uint16)
    for bit, m in enumerate(NL):
        out |= ((aa[:, m] | bb[:, m]).astype(np.uint16) << bit)
    return out


def pair_count(needs: np.ndarray) -> tuple[int, int, int]:
    pairset = set()
    total_items = 0
    for mask in map(int, needs):
        members = [i for i in range(len(NL)) if (mask >> i) & 1]
        total_items += len(members)
        for i, a in enumerate(members):
            for b in members[i + 1:]:
                pairset.add((a, b))
    return len(pairset), total_items, len(set(map(int, needs)))


d = np.load(DECOMP)
az, bz = np.asarray(d['az'], np.uint8), np.asarray(d['bz'], np.uint8)
base_needs = need_masks(az, bz)
base_pair, base_total, base_uniq = pair_count(base_needs)
t0 = time.time()
hist: dict[str, int] = {}
best_pair = 100
best_total = 10**9
best_maps: list[dict[str, object]] = []
valid = 0
tested = 0
for cols in itertools.product(range(1, 16), repeat=4):
    if not invertible(cols):
        continue
    valid += 1
    for offset in range(16):
        idx = affine_index_map(cols, offset)
        needs = need_masks(az[:, idx], bz[:, idx])
        pc, total, uniq = pair_count(needs)
        hist[str(pc)] = hist.get(str(pc), 0) + 1
        row = {'columns': list(cols), 'offset': offset, 'pair_count': pc,
               'need_terms': total, 'unique_need_sets': uniq}
        if (pc, total) < (best_pair, best_total):
            best_pair, best_total = pc, total
            best_maps = [row]
        elif (pc, total) == (best_pair, best_total) and len(best_maps) < 32:
            best_maps.append(row)
        tested += 1
        if tested % 16_000 == 0:
            state = {'tested': tested, 'valid_expected': 322560,
                     'base': {'pair_count': base_pair, 'need_terms': base_total,
                              'unique_need_sets': base_uniq},
                     'best_pair_count': best_pair, 'best_need_terms': best_total,
                     'histogram': hist, 'elapsed_s': time.time() - t0}
            (OUT / 'progress.json').write_text(json.dumps(state, indent=2) + '\n')
            print(json.dumps({'tested': tested, 'best_pair_count': best_pair,
                              'best_need_terms': best_total,
                              'elapsed_s': state['elapsed_s']}), flush=True)

summary = {
    'status': 'complete_exhaustive_affine_gl4_screen',
    'loader': K, 'affine_maps_tested': tested,
    'baseline': {'pair_count': base_pair, 'need_terms': base_total,
                 'unique_need_sets': base_uniq},
    'best': {'pair_count': best_pair, 'need_terms': best_total,
             'maps': best_maps},
    'histogram_by_pair_count': hist,
    'maps_with_pair_breaks': sum(v for k, v in hist.items() if int(k) < base_pair),
    'elapsed_s': time.time() - t0,
    'interpretation': 'Products and exact function are preserved by coordinate conjugation; this screen only tests whether the cache pair lower-bound premise can improve.'
}
(OUT / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
print(json.dumps(summary, indent=2), flush=True)
