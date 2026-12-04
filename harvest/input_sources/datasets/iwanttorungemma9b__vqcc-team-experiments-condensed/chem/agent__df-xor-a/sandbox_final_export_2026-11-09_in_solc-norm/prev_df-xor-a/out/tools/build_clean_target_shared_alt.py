from pathlib import Path
import json
import shutil
import sys

ROOT = Path('/home/user/work')
OUT = ROOT / 'out/candidates/public_clean_target_shared_alt'
OUT.mkdir(parents=True, exist_ok=True)
search = json.loads((ROOT / 'out/shared_phase_cover_search.json').read_text())
overrides = {str(r['k']): r['phases'] for r in search['records']
             if isinstance(r.get('trial'), int) and r.get('phases')}
(OUT / 'phase_cover_overrides.json').write_text(json.dumps(overrides, indent=2) + '\n')
override_map = json.loads((OUT / 'phase_cover_overrides.json').read_text())
sys.path.insert(0, str(ROOT / 'out/tools'))
from emit_clean_target_shared_override import emit

stats = []
for k in range(15):
    src = ROOT / 'prev_df-cx/out' / (f'public_lower{k}.npz' if k >= 11 else f'public_decomp{k}.npz')
    record = emit(k, src, OUT / f'angle_k_{k}.kmb',
                  ROOT / 'bundle/public_best/dfthcsos/submission.npz', verbose=True,
                  phase_override=override_map.get(str(k)))
    record['decomposition'] = str(src)
    stats.append(record)
shutil.copyfile(ROOT / 'bundle/public_best/dfthcsos/submission.npz', OUT / 'submission.npz')
(OUT / 'build_stats.json').write_text(json.dumps(stats, indent=2) + '\n')
print(json.dumps({'n': len(stats), 'ccx_total': sum(r['n_ccx'] for r in stats),
                  'max_qubits': max(r['qubits'] for r in stats)}, indent=2))
