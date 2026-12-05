#!/usr/bin/env python3
"""Re-emit every loader with cap8s and retain the verified affine z maps."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

import numpy as np

ROOT = Path('/workspaces/vqcc/df_pipe')
BUNDLE = Path('/workspaces/vqcc/bundle')
SOURCE = ROOT / 'out/candidates/dfthcsos_z_affine_k2k8_v1'
OUT = ROOT / 'out/candidates/dfthcsos_cap8s_affine_k2k8_v1'
DECOMP = BUNDLE / 'df_compiler/dfcx_decomp'
LEAD_PLANS = BUNDLE / 'df_mc_tools/plans'
sys.path.insert(0, str(ROOT / 'out/tools'))
from emit_affine_cap8s import emit  # noqa: E402


def main() -> None:
    if OUT.exists():
        raise FileExistsError(f'refusing to overwrite {OUT}')
    OUT.mkdir(parents=True)
    shutil.copy2(SOURCE / 'submission.npz', OUT / 'submission.npz')
    words = OUT / 'submission.npz'
    digest = hashlib.sha256((OUT / 'submission.npz').read_bytes()).hexdigest()
    affine = {
        2: ((1, 2, 4, 9), 8),
        8: ((1, 2, 4, 8), 1),
    }
    stats = []
    for k in range(15):
        decomp = DECOMP / (f'public_decomp{k}.npz' if k < 4 else f'public_lower{k}.npz')
        out_kmb = OUT / f'angle_k_{k}.kmb'
        plan_copy = OUT / f'plan_k{k}.json'
        if k in affine:
            shutil.copy2(SOURCE / f'plan_k{k}.json', plan_copy)
            plan = plan_copy
        elif (LEAD_PLANS / f'plan_k{k}.json').exists():
            shutil.copy2(LEAD_PLANS / f'plan_k{k}.json', plan_copy)
            plan = plan_copy
        else:
            plan = None
            os.environ.pop('PLAN_IN', None)
            os.environ['PLAN_OUT'] = str(plan_copy)
        rows, translation = affine[k] if k in affine else (None, 0)
        row = emit(k, decomp, out_kmb, words, rows, translation, plan, verbose=True)
        stats.append(row)
        os.environ.pop('PLAN_IN', None)
        os.environ.pop('PLAN_OUT', None)
    (OUT / 'build_stats.json').write_text(json.dumps(stats, indent=2) + '\n')
    ccx_per_pass = sum(int(row['n_ccx']) for row in stats)
    angles_both_passes = 2 * ccx_per_pass
    provenance = f'''# Provenance: dfthcsos_cap8s_affine_k2k8_v1

- Source submission: `{SOURCE.relative_to(ROOT)}/submission.npz`; the angle words are unchanged.
- Every loader was re-emitted with the lead's target-free, sequence-aware cap8s emitter. Loaders 2 and 8 retain the previously verified affine z maps and their exact 13-cache phase plans; all other loaders use the lead's saved phase plans where available, with the exact sequence planner for the remaining loaders.
- The emitter's full-grid GF(2) simulation checks each loader on all 1,220 valid addresses, both measurement branches, and clean workspace. Per-loader operations are in `build_stats.json`.
- Submission NPZ SHA-256: `{digest}`.
- This build is pending XOR-contract and official-verifier checks.
'''
    (OUT / 'PROVENANCE.md').write_text(provenance)
    summary = {
        'candidate': str(OUT),
        'submission_sha256': digest,
        'loaders': len(stats),
        'ccx_per_pass': ccx_per_pass,
        'angle_toffolis_both_passes': angles_both_passes,
        'all_emitter_checks_passed': True,
    }
    (OUT / 'status.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary, sort_keys=True), flush=True)


if __name__ == '__main__':
    main()
