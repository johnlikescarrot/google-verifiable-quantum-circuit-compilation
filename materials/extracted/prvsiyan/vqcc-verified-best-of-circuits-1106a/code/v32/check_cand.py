"""Make the full chemistry table from a refit (W, H2_I) on the ThemBones base table, then measure it with the official
metric code (dfthcsos.scoreinfra) natively. usage: check_cand.py BASE_NPZ REFIT_NPZ OUT_DIR -> OUT_DIR/submission.npz, native_check.json"""
import sys, os, json, hashlib
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chemlib import *
base, refit, out = sys.argv[1:4]
os.makedirs(out, exist_ok=False)
z = np.load(base, allow_pickle=False); r = np.load(refit, allow_pickle=False)
d = {k: z[k] for k in z.files}
d['W'] = np.ascontiguousarray(r['W'], dtype=d['W'].dtype); d['H2_I'] = np.ascontiguousarray(r['H2_I'], dtype=d['H2_I'].dtype)
p = os.path.join(out, 'submission.npz')
with open(p, 'xb') as f:
    np.savez(f, **d)
P = Problem(p)
m = P.official(P.z['W'].astype(np.float64), P.z['H2_I'].astype(np.float64))
TQ = float(os.environ.get('TQ', str(13436 * 405)))
m = {k: (float(v) if not isinstance(v, bool) else v) for k, v in m.items()}
m['cost'] = m['lambda_eff'] * TQ
m['npz_sha256'] = hashlib.sha256(open(p, 'rb').read()).hexdigest()
m['base_sha256'] = hashlib.sha256(open(base, 'rb').read()).hexdigest()
for k in z.files:
    m.setdefault('unchanged', {})[k] = bool(np.array_equal(P.z[k], z[k]))
json.dump(m, open(os.path.join(out, 'native_check.json'), 'w'), indent=2)
print(json.dumps(m))
