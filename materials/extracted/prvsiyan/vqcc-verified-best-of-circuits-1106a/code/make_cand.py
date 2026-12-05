# Copyright 2026 prvsiyan (Kaggle). Licensed under the Apache License, Version 2.0.
# Written for the notebook prvsiyan/verifier-guided-quantum-circuit-optimization.
"""Build a chemistry candidate folder: the 15 fixed loaders (copied bytes) and a submission.npz that differs
from the base npz only in W and H2_I. usage: make_cand.py BASE_DFTHCSOS_DIR REFIT_NPZ OUT_DIR"""
import sys, os, shutil, hashlib, numpy as np
base, refit, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
for k in range(15):
    shutil.copyfile(f'{base}/angle_k_{k}.kmb', f'{out}/angle_k_{k}.kmb')
z = np.load(base + '/submission.npz', allow_pickle=False); r = np.load(refit)
d = {k: z[k] for k in z.files}
assert d['W'].shape == r['W'].shape and d['H2_I'].shape == r['H2_I'].shape
d['W'] = np.ascontiguousarray(r['W'], dtype=d['W'].dtype); d['H2_I'] = np.ascontiguousarray(r['H2_I'], dtype=d['H2_I'].dtype)
np.savez(out + '/submission.npz', **d)
print('npz sha256', hashlib.sha256(open(out + '/submission.npz', 'rb').read()).hexdigest())
