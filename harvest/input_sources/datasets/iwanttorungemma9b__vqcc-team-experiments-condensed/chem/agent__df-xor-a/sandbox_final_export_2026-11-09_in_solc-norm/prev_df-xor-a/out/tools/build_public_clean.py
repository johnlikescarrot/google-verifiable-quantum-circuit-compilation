from pathlib import Path
import json, sys
ROOT=Path('/home/user/work')
sys.path.insert(0,str(ROOT/'out/tools'))
from emit_compliant import emit
OUT=ROOT/'out/candidates/public_clean'
RECS=[]
for k in range(15):
    stats=emit(k, ROOT/'prev_df-cx/out'/f'public_decomp{k}.npz', OUT/f'angle_k_{k}.kmb', OUT/'submission.npz', verbose=True)
    RECS.append(stats)
(OUT/'build_stats.json').write_text(json.dumps(RECS,indent=2)+'\n')
print(json.dumps({'n':len(RECS),'ccx_total':sum(r['n_ccx'] for r in RECS),'max_qubits':max(r['qubits'] for r in RECS)},indent=2))
