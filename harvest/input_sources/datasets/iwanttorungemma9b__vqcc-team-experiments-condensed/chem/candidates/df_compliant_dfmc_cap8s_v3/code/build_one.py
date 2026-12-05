"""Emit one loader from a decomposition with df-xor-a's clean-target-shared emitter (paths adapted to W)."""
import sys, json
sys.path.insert(0, '/workspaces/dfthc_work/df_mc/tools')
import os
if os.environ.get('EMITTER')=='cap8s':
    from emit_cap8s import emit
elif os.environ.get('EMITTER')=='cap8':
    from emit_cap8 import emit
else:
    from emit_clean_target_shared import emit
k = int(sys.argv[1]); src = sys.argv[2]; out = sys.argv[3]
words = sys.argv[4] if len(sys.argv) > 4 else '/workspaces/dfthc_work/candidates/df_compliant_clean_target_shared/submission.npz'
os.environ.setdefault('PLAN_OUT', out + '.plan.json')
r = emit(k, src, out, words, verbose=True)
print(json.dumps({kk: (vv if isinstance(vv, (int, float, str)) else str(vv)) for kk, vv in r.items()}))
