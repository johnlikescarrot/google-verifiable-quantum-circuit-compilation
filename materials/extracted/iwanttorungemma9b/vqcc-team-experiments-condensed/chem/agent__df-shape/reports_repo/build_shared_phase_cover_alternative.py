"""Rebuild loaders whose alternative optimal cover reduces shared-cache cost."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

ROOT = Path('/home/user/work')
BASE = ROOT / 'out/candidates/public_clean_cover_late_shared_outputbit'
OUT = ROOT / 'out/candidates/public_clean_cover_late_shared_phaseopt'
WORDS = ROOT / 'bundle/df_compiler/candidate_late/submission.npz'
DECOMP = ROOT / 'bundle/df_compiler/dfcx_decomp'
PLANS = ROOT / 'out/experiments/shared_cache_phase_cover_alternatives.json'
OUT.mkdir(parents=True, exist_ok=True)
for src in BASE.glob('angle_k_*.kmb'):
    shutil.copyfile(src, OUT / src.name)
shutil.copyfile(BASE / 'submission.npz', OUT / 'submission.npz')
base_stats = json.loads((BASE / 'build_stats.json').read_text())
for row in base_stats:
    row['out'] = str(OUT / f"angle_k_{row['k']}.kmb")
plans = json.loads(PLANS.read_text())
sys.path.insert(0, str(ROOT / 'out'))
from emit_compliant_shared import emit  # noqa: E402

rebuilt = []
for k, record in enumerate(plans):
    plan = record.get('best_phase_plan')
    if not record['saved_z_computes'] or plan is None:
        continue
    src = DECOMP / (f'public_lower{k}.npz' if k >= 11 else f'public_decomp{k}.npz')
    result = emit(k, src, OUT / f'angle_k_{k}.kmb', WORDS, verbose=True, phase_override=plan)
    result['decomposition'] = str(src)
    base_stats[k] = result
    rebuilt.append(k)
(OUT / 'build_stats.json').write_text(json.dumps(base_stats, indent=2) + '\n')
print(json.dumps({
    'candidate': str(OUT),
    'rebuilt_loaders': rebuilt,
    'forward_ccx_total': sum(row['n_ccx'] for row in base_stats),
    'forward_infra_total': sum(row['infra'] for row in base_stats),
    'forward_z_cache_computes': sum(row.get('z_cache_computes', 0) for row in base_stats),
    'max_qubits': max(row['qubits'] for row in base_stats),
}, indent=2), flush=True)
