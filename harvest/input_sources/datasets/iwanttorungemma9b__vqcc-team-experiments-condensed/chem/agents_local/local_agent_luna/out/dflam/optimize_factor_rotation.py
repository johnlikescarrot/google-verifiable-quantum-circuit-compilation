"""Search the exact C-column orthogonal-rotation symmetry of DF-THC factors.

For each rho, an orthogonal O transforms X_c, w_c and W_c together. This
preserves sum_c X_c tensor X_c, sum_c W_c X_c and sum_c W_c^2, while changing
the one-norm penalty. The script uses random orthogonal starts and pairwise
Givens coordinate descent, then checks the best result with evaluate_words.

Usage: optimize_factor_rotation.py INPUT.npz RESULT_DIR [seeds...]
"""
import json
import sys
import time
from dataclasses import replace
from pathlib import Path

import numpy as np

sys.path.insert(0, "/workspaces/Quantum1/data/verifiers")
import dfthcsos.verify as DV

from dfthcsos.scoreinfra.dfthc_math import lambda_h2


source = Path(sys.argv[1])
result_dir = Path(sys.argv[2])
n_sweeps = int(sys.argv[3]) if len(sys.argv) > 3 else 3
seeds = [int(x) for x in sys.argv[4:]] or [74140, 74141, 74142, 74143]
result_dir.mkdir(parents=True, exist_ok=True)
z = np.load(source, allow_pickle=False)
base = DV.load_inputs(source)
R, B, C = base.w.shape
w0 = np.asarray(base.w, dtype=np.float64).copy()
v0 = np.asarray(base.W + base.w.sum(axis=1), dtype=np.float64).copy()
base_lam2 = lambda_h2(w0, base.W)
base_full = {k: np.array(z[k]) for k in z.files}


def pair_cost(theta, x, y, vx, vy):
    ca, sa = np.cos(theta), np.sin(theta)
    xr = ca[:, None] * x[None, :] + sa[:, None] * y[None, :]
    yr = -sa[:, None] * x[None, :] + ca[:, None] * y[None, :]
    vrx = ca * vx + sa * vy
    vry = -sa * vx + ca * vy
    ax = np.abs(xr).sum(axis=1) + np.abs(vrx)
    ay = np.abs(yr).sum(axis=1) + np.abs(vry)
    return 0.25 * (ax * ax + ay * ay)


def rotate_start(w, v, seed):
    if seed is None:
        return w.copy(), v.copy()
    rng = np.random.default_rng(seed)
    wr, vr = np.empty_like(w), np.empty_like(v)
    for r in range(R):
        q, _ = np.linalg.qr(rng.standard_normal((C, C)))
        wr[r] = w[r] @ q.T
        vr[r] = q @ v[r]
    return wr, vr


def sweep(w, v, rng, grid_size=256, refine_size=33):
    angles = np.linspace(0.0, np.pi / 2, grid_size + 1)
    step = np.pi / (2 * grid_size)
    changed, delta = 0, 0.0
    pairs = [(r, c, d) for r in range(R) for c in range(C) for d in range(c + 1, C)]
    rng.shuffle(pairs)
    for r, c, d in pairs:
        x = w[r, :, c].copy()
        y = w[r, :, d].copy()
        vx, vy = v[r, c], v[r, d]
        old = float(pair_cost(np.array([0.0]), x, y, vx, vy)[0])
        costs = pair_cost(angles, x, y, vx, vy)
        idx = int(np.argmin(costs))
        theta, value = float(angles[idx]), float(costs[idx])
        lo, hi = max(0.0, theta - step), min(np.pi / 2, theta + step)
        fine = np.linspace(lo, hi, refine_size)
        fine_costs = pair_cost(fine, x, y, vx, vy)
        fine_idx = int(np.argmin(fine_costs))
        if float(fine_costs[fine_idx]) < value:
            theta, value = float(fine[fine_idx]), float(fine_costs[fine_idx])
        if value < old - 1e-11:
            ca, sa = np.cos(theta), np.sin(theta)
            w[r, :, c] = ca * x + sa * y
            w[r, :, d] = -sa * x + ca * y
            v[r, c] = ca * vx + sa * vy
            v[r, d] = -sa * vx + ca * vy
            changed += 1
            delta += old - value
    return changed, delta


trials = []
best = {"lambda_h2": base_lam2, "seed": None, "w": w0, "v": v0}
start = time.time()
for seed in [None, *seeds]:
    w, v = rotate_start(w0, v0, seed)
    rng = np.random.default_rng(0 if seed is None else seed + 1234)
    initial_lam2 = lambda_h2(w, v - w.sum(axis=1))
    sweep_log = []
    for sweep_i in range(n_sweeps):
        changed, delta = sweep(w, v, rng)
        l2 = lambda_h2(w, v - w.sum(axis=1))
        sweep_log.append({"sweep": sweep_i + 1, "changed_pairs": changed, "sum_local_reduction": delta, "lambda_h2": l2})
        if changed == 0:
            break
    final_lam2 = lambda_h2(w, v - w.sum(axis=1))
    trials.append({"seed": seed, "initial_lambda_h2": initial_lam2, "final_lambda_h2": final_lam2, "sweeps": sweep_log})
    if final_lam2 < best["lambda_h2"]:
        best = {"lambda_h2": final_lam2, "seed": seed, "w": w.copy(), "v": v.copy()}

Woff = best["v"] - best["w"].sum(axis=1)
params = dict(base_full)
params["W"] = best["w"]
params["H2_I"] = Woff + best["w"].sum(axis=1)
params["offset_W"] = Woff
npz_path = result_dir / "best_rotation_factorization.npz"
np.savez(npz_path, **params)
rot_inputs = DV.load_inputs(npz_path)
metrics = DV.evaluate_words(rot_inputs, z["angle_words"], z["tree_edges"], int(z["brot"]))
out = {
    "source": str(source),
    "seeds": seeds,
    "sweeps_per_start": n_sweeps,
    "base_lambda_h2": base_lam2,
    "best_seed": best["seed"],
    "best_lambda_h2": best["lambda_h2"],
    "lambda_h2_reduction": base_lam2 - best["lambda_h2"],
    "relative_lambda_h2_reduction": (base_lam2 - best["lambda_h2"]) / base_lam2,
    "official_metrics": {k: (bool(v) if isinstance(v, (bool, np.bool_)) else float(v)) for k, v in metrics.items()},
    "official_passes_accuracy": DV.passes_accuracy(metrics),
    "runtime_seconds": round(time.time() - start, 3),
    "trials": trials,
    "factorization_npz": str(npz_path),
}
(result_dir / "rotation_search.json").write_text(json.dumps(out, indent=2))
print(json.dumps(out, indent=2))
