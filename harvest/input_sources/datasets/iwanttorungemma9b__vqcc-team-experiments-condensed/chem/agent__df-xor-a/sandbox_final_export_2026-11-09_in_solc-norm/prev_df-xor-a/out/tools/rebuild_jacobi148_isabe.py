#!/usr/bin/env python3
"""Replay the established seven-step Jacobi148 gauge search on the isabe NPZ."""
from __future__ import annotations
import hashlib, json, os, subprocess
from pathlib import Path
import numpy as np

ROOT = Path('/home/user/work')
PY = ROOT / 'prev_df-cx/out/venv/bin/python'
JACOBI = ROOT / 'out/tools/gauge_jacobi.py'
SOURCE = ROOT / 'bundle/df_isabe_npz/submission.npz'
OUT = ROOT / 'out/jacobi148_isabe_rebuild'
STEPS = [(1, 4), (2, 4), (3, 4), (4, 4), (5, 12), (6, 20), (7, 100)]

def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    prev = SOURCE
    with np.load(SOURCE, allow_pickle=False) as src:
        words = src['angle_words'].copy()
        fixed = {k: src[k].copy() for k in ('U', 'tree_edges', 'angle_words', 'brot')}
    summary = []
    for seed, sweeps in STEPS:
        dest = OUT / f'gauge_seed{seed}_{sweeps}.npz'
        log = OUT / f'gauge_seed{seed}_{sweeps}.log'
        cmd = [str(PY), str(JACOBI), '--input', str(prev), '--out', str(dest), '--sweeps', str(sweeps), '--grid', '41', '--seed', str(seed)]
        env = os.environ.copy()
        env['PYTHONPATH'] = '/home/user/quantum-competition/verifiers'
        with log.open('w') as fp:
            p = subprocess.run(cmd, stdout=fp, stderr=subprocess.STDOUT, env=env)
        if p.returncode:
            raise RuntimeError(f'Jacobi replay failed at seed {seed}; see {log}')
        with np.load(dest, allow_pickle=False) as got:
            invariants = {k: bool(np.array_equal(got[k], v)) for k, v in fixed.items()}
        if not all(invariants.values()):
            raise AssertionError(f'invariant arrays changed at seed {seed}: {invariants}')
        sha = hashlib.sha256(dest.read_bytes()).hexdigest()
        row = {'seed': seed, 'sweeps': sweeps, 'archive': str(dest), 'sha256': sha,
               'invariants_preserved': invariants,
               'metrics': json.loads(dest.with_suffix('.json').read_text()).get('metrics')}
        summary.append(row)
        (OUT / 'progress.json').write_text(json.dumps({'source': str(SOURCE), 'source_sha256': hashlib.sha256(SOURCE.read_bytes()).hexdigest(), 'steps': summary}, indent=2) + '\n')
        print(json.dumps(row), flush=True)
        prev = dest
    result = {'source': str(SOURCE), 'source_sha256': hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
              'final_archive': str(prev), 'final_sha256': hashlib.sha256(prev.read_bytes()).hexdigest(),
              'angle_words_sha256': hashlib.sha256(words.tobytes()).hexdigest(), 'steps': summary}
    (OUT / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2), flush=True)

if __name__ == '__main__': main()
