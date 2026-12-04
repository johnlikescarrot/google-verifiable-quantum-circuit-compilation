"""Search 64-row and 128-row invsqrt tables (D13, H3) + 33/34 rotation angles by exact integer simulation + LP."""
from __future__ import annotations
import time
import numpy as np
from scipy.optimize import linprog
from generators.invsqrt_tools.parity_tail_model import N, REF_COST, run_integer_model, solve_angles

def eval_candidate(D13_fn, H3_fn, K=7, r_rot=34, j_tail=36, n_sample=60000, full=False):
    xs = np.arange(1, N + 1, dtype=np.int64)
    if not full:
        rng = np.random.default_rng(0)
        bind = np.unique(np.clip(np.r_[1:512, np.geomspace(512, N, 8000).astype(int),
                                       rng.integers(1, N + 1, n_sample)], 1, N))
        xs = bind
    w, y, r, d = run_integer_model(xs, j_tail=j_tail, K=K, r_rot=r_rot, D13_fn=D13_fn, H3_fn=H3_fn)
    res = solve_angles(xs, w, y, r_rot=r_rot)
    return res
