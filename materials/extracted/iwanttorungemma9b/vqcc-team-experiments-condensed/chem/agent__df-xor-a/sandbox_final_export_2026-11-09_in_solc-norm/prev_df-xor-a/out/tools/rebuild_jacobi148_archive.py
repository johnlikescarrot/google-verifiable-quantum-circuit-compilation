#!/usr/bin/env python3
"""Recreate df-shape's Jacobi148 factor archive from the public words."""
from __future__ import annotations
import hashlib
import json
import os
import subprocess
from pathlib import Path
import numpy as np

ROOT = Path('/home/user/work')
PY = ROOT / 'prev_df-cx/out/venv/bin/python'
JACOBI = ROOT / 'out/tools/gauge_jacobi.py'
SOURCE = ROOT / 'bundle/public_best/dfthcsos/submission.npz'
OUT = ROOT / 'out/jacobi148_rebuild'
EXPECTED_SHA = '4a65558f2086a75938086d4381bc9314d45789e5b5c4d8263d2c7715f222fafe'
STEPS = [(1, 4), (2, 4), (3, 4), (4, 4), (5, 12), (6, 20), (7, 100)]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    prev = SOURCE
    original = np.load(SOURCE, allow_pickle=False)['angle_words'].copy()
    summary = []
    for seed, sweeps in STEPS:
        dest = OUT / f'gauge_seed{seed}_{sweeps}.npz'
        log = OUT / f'gauge_seed{seed}_{sweeps}.log'
        cmd = [str(PY), str(JACOBI), '--input', str(prev), '--out', str(dest),
               '--sweeps', str(sweeps), '--grid', '41', '--seed', str(seed)]
        env = os.environ.copy()
        env['PYTHONPATH'] = '/home/user/quantum-competition/verifiers'
        with log.open('w') as fp:
            p = subprocess.run(cmd, stdout=fp, stderr=subprocess.STDOUT, env=env)
        if p.returncode:
            raise RuntimeError(f'Jacobi replay failed at seed {seed}; see {log}')
        with np.load(dest, allow_pickle=False) as got:
            same_words = bool(np.array_equal(got['angle_words'], original))
        if not same_words:
            raise AssertionError(f'angle_words changed at seed {seed}')
        sha = hashlib.sha256(dest.read_bytes()).hexdigest()
        row = {'seed': seed, 'sweeps': sweeps, 'archive': str(dest),
               'sha256': sha, 'angle_words_unchanged': same_words,
               'metrics': json.loads(dest.with_suffix('.json').read_text()).get('metrics')}
        summary.append(row)
        (OUT / 'progress.json').write_text(json.dumps({'steps': summary}, indent=2) + '\n')
        print(json.dumps(row), flush=True)
        prev = dest
    final_sha = hashlib.sha256(prev.read_bytes()).hexdigest()
    result = {'final_archive': str(prev), 'final_sha256': final_sha,
              'expected_sha256': EXPECTED_SHA, 'manifest_sha_match': final_sha == EXPECTED_SHA,
              'steps': summary}
    (OUT / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2), flush=True)
    if final_sha != EXPECTED_SHA:
        raise AssertionError('recreated archive differs from synchronized Jacobi148 manifest')


if __name__ == '__main__':
    main()
