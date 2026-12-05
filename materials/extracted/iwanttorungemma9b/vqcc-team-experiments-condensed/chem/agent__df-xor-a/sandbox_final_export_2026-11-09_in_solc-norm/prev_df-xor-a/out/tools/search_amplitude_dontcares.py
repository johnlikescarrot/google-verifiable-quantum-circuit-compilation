#!/usr/bin/env python3
"""One-sweep exact compiler-proxy search over amplitude-declared low bits."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
VERIFIER = Path('/home/user/quantum-competition/verifiers/dfthcsos')
sys.path.insert(0, str(VERIFIER))
from scoreinfra import dfthc_math as dm  # noqa: E402

ROOT = Path('/home/user/work')
sys.path[:0] = [str(ROOT / 'out/tools'), str(ROOT / 'out/tools/dfmc_cap8')]
from compile_xor_loaders import (OPTIMIZED, _delta, _heuristic_phase_plan,
                                 _mixed_anf_decomposition)
import emit_cap8s as emitter

BASE_WORDS = np.load(OPTIMIZED / 'submission.npz', allow_pickle=False)['angle_words'].astype(np.int64)
BASE_DECOMP: dict[int, dict[str, np.ndarray]] = {}


def loader_proxy(words: np.ndarray, k: int, j: int, brot: int) -> int:
    """The compiler's exact product/cache count without physical simulation."""
    delta = _delta(words, k, j, brot)
    direct = _mixed_anf_decomposition(delta)
    direct_clean = emitter.cleanup(direct['Ay'], direct['az'], direct['By'], direct['bz'], direct['c'])
    chosen = direct
    if words.shape[0] == 1220 and j == 5 and brot == 8:
        base_delta = _delta(BASE_WORDS, k, j, brot)
        correction = _mixed_anf_decomposition(delta ^ base_delta)
        if k not in BASE_DECOMP:
            source_name = f'source_public_lower{k}.npz' if k >= 11 else f'source_public_decomp{k}.npz'
            with np.load(OPTIMIZED / 'decompositions' / source_name, allow_pickle=False) as base_npz:
                BASE_DECOMP[k] = {name: base_npz[name].astype(np.uint8).copy()
                                  for name in ('Ay', 'az', 'By', 'bz', 'c')}
        base = BASE_DECOMP[k]
        hybrid = {name: np.concatenate([base[name], correction[name]], axis=0)
                  for name in ('Ay', 'az', 'By', 'bz', 'c')}
        hybrid_clean = emitter.cleanup(hybrid['Ay'], hybrid['az'], hybrid['By'], hybrid['bz'], hybrid['c'])
        if len(hybrid_clean[0]) <= len(direct_clean[0]):
            chosen = hybrid
    clean = emitter.cleanup(chosen['Ay'], chosen['az'], chosen['By'], chosen['bz'], chosen['c'])
    plan = _heuristic_phase_plan(delta, chosen)
    return int(len(clean[0]) + plan['z_cache_computes'] + len(emitter.YBASIS))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source_npz', type=Path)
    ap.add_argument('out_npz', type=Path)
    ap.add_argument('--aref', type=float, required=True)
    ap.add_argument('--loaders', type=int, nargs='+', required=True)
    ap.add_argument('--max-free-bits', type=int, default=4)
    ap.add_argument('--initial', choices=('source', 'zero', 'random'), default='source')
    ap.add_argument('--seed', type=int, default=123)
    args = ap.parse_args()
    src = np.load(args.source_npz, allow_pickle=False)
    arrays = {k: src[k].copy() for k in src.files}
    words = arrays['angle_words'].astype(np.int64)
    brot = int(np.asarray(arrays['brot']).reshape(-1)[0])
    j = words.shape[1] // 15
    n, nangle = words.shape
    if j * 15 != nangle or n != 1220 or j != 5 or brot != 8:
        raise ValueError('this search currently targets the full 1220-address J=5, brot=8 family')
    emitter.configure_output_shape(j, brot, n)
    edges = arrays['tree_edges'].astype(np.int64)
    u = np.zeros((n, nangle+1), dtype=np.float64)
    u[:, 0] = 1.0
    amps = np.zeros_like(words, dtype=np.float64)
    for t, (parent, child) in enumerate(edges):
        amps[:, t] = np.abs(u[:, parent])
        p, c = u[:, parent].copy(), u[:, child].copy()
        theta = np.pi * words[:, t] / (1 << (brot-1))
        co, si = np.cos(theta), np.sin(theta)
        u[:, parent], u[:, child] = co*p-si*c, si*p+co*c
    rows = np.arange(76, n)
    mask = np.zeros_like(words, dtype=np.int64)
    for k in args.loaders:
        cols = np.arange(k*j, (k+1)*j)
        free_k = np.floor(np.log2(args.aref / np.maximum(amps[np.ix_(rows, cols)], np.finfo(float).tiny))).astype(int)
        free_k = np.clip(free_k, 0, args.max_free_bits)
        mask[np.ix_(rows, cols)] = free_k
    if args.initial == 'zero':
        words &= ~((1 << mask) - 1)
    elif args.initial == 'random':
        rng0 = np.random.default_rng(args.seed ^ 0x5A17)
        for row, col in zip(*np.nonzero(mask)):
            kfree = int(mask[row, col])
            words[row, col] = ((int(words[row, col]) >> kfree) << kfree) | int(rng0.integers(0, 1 << kfree))
    variables = [(int(row), int(col), bit) for row in rows for col in range(nangle)
                 for bit in range(int(mask[row, col]))]
    rng = np.random.default_rng(args.seed)
    rng.shuffle(variables)
    affected = {}
    for _, col, _ in variables:
        k = col // j
        affected[col] = tuple(sorted(set(([k] if k < 15 else []) + ([k+1] if k < 14 else []))))
    touched = sorted({k for col in affected for k in affected[col]})
    scores = {k: loader_proxy(words, k, j, brot) for k in touched}
    start_scores = dict(scores)
    accepted = 0
    for index, (row, col, bit) in enumerate(variables):
        old = int(words[row, col])
        words[row, col] ^= 1 << bit
        new_scores = {k: loader_proxy(words, k, j, brot) for k in affected[col]}
        if sum(new_scores.values()) < sum(scores[k] for k in affected[col]):
            scores.update(new_scores)
            accepted += 1
        else:
            words[row, col] = old
        if (index+1) % 500 == 0:
            print(json.dumps({'tested': index+1, 'variables': len(variables),
                              'accepted': accepted,
                              'proxy_touched': sum(scores.values()),
                              'proxy_before': sum(start_scores.values())}), flush=True)
    arrays['angle_words'] = words.astype(arrays['angle_words'].dtype)
    decoded = dm.reconstruct_u_vectors(words / (1 << (brot-1)), edges)
    arrays['U'] = decoded[76:].reshape(arrays['U'].shape).astype(arrays['U'].dtype)
    args.out_npz.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(args.out_npz, **arrays)
    out = {
        'source': str(args.source_npz), 'output': str(args.out_npz),
        'aref': args.aref, 'loaders': args.loaders,
        'max_free_bits': args.max_free_bits, 'seed': args.seed, 'initial': args.initial,
        'free_bits': len(variables), 'changed_words': int(np.count_nonzero(words != src['angle_words'])),
        'changed_bits': int(sum(int(x).bit_count() for x in np.bitwise_xor(
            words, src['angle_words'].astype(np.int64)).flat)),
        'accepted_bit_flips': accepted,
        'proxy_before': start_scores, 'proxy_after': scores,
        'proxy_touched_sum_before': int(sum(start_scores.values())),
        'proxy_touched_sum_after': int(sum(scores.values())),
        'proxy_model': 'same direct-vs-source-correction product choice and deterministic cache closure count as compile_xor_loaders.py; no KMB simulation',
    }
    args.out_npz.with_suffix('.search.json').write_text(json.dumps(out, indent=2)+'\n')
    print(json.dumps(out, indent=2))


if __name__ == '__main__':
    main()
