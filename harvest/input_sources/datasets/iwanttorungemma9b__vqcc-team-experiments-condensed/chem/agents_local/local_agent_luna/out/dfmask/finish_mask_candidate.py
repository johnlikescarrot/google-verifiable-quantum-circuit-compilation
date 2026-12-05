"""Tune W to a safe gap, re-encode masked one-body rows, and officially score.

Usage: python finish_mask_candidate.py BASE.npz TWO_BODY_QAT.npz AREF KMAX POLICY SEED OUT_DIR
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, "/workspaces/Quantum1/data/verifiers")
import dfthcsos.verify as DV
from dfthcsos.scoreinfra import dfthc_math as dm

if len(sys.argv) != 8:
    raise SystemExit(__doc__)
base_path, qat_path = Path(sys.argv[1]), Path(sys.argv[2])
aref, kmax, policy, seed = float(sys.argv[3]), int(sys.argv[4]), sys.argv[5], int(sys.argv[6])
outdir = Path(sys.argv[7])
outdir.mkdir(parents=True, exist_ok=False)
base = np.load(base_path)
q = np.load(qat_path)
params = {key: base[key] for key in base.files}
words = q["angle_words"].astype(np.int64).copy()
w = q["w"].astype(np.float64)
params["W"] = w
params["offset_W"] = q["offset_W"].astype(np.float64) if "offset_W" in q.files else base["offset_W"]
params["H2_I"] = params["offset_W"] + w.sum(axis=1)
params["angle_words"] = words
edges = params["tree_edges"]
initial_inputs = DV.load_inputs(params)
N, brot = initial_inputs.num_orbitals, int(params["brot"])
base_step = math.pi / (1 << (brot - 1))

if policy == "zero":
    code = np.zeros((N, N - 1), dtype=np.int64)
elif policy == "ones":
    # Filled after computing k.
    code = None
elif policy == "random":
    rng = np.random.default_rng(seed)
    code = None
else:
    raise ValueError("POLICY must be zero, ones, or random")


def angle_mask(row_words):
    theta0 = np.pi * row_words.astype(np.float64) / 128.0
    v = np.zeros((row_words.shape[0], N), dtype=np.float64)
    v[:, 0] = 1.0
    amp = np.zeros(row_words.shape, dtype=np.float64)
    for t, (p, c) in enumerate(edges):
        amp[:, t] = np.abs(v[:, p])
        pv, cv = v[:, p].copy(), v[:, c].copy()
        v[:, p] = np.cos(theta0[:, t]) * pv - np.sin(theta0[:, t]) * cv
        v[:, c] = np.sin(theta0[:, t]) * pv + np.cos(theta0[:, t]) * cv
    k = np.clip(np.floor(np.log2(aref / np.maximum(amp, 1e-12))), 0, kmax).astype(np.int64)
    return k


k1 = angle_mask(params["angle_words"][:N])
if policy == "ones":
    code = (1 << k1) - 1
elif policy == "random":
    code = np.where(k1 > 0, rng.integers(0, 16, size=k1.shape) % (1 << np.maximum(k1, 1)), 0)


def with_offset(Woff):
    d = dict(params)
    d["W"] = w
    d["offset_W"] = np.asarray(Woff, dtype=np.float64)
    d["H2_I"] = d["offset_W"] + w.sum(axis=1)
    return d


target_gap = 3.9151
W0 = np.asarray(initial_inputs.W, dtype=np.float64)
alpha = 1.0


def gap_at(a):
    Wtry = a * W0
    return float(dm.evaluate_dfthc_angle_words(
        words,
        w,
        Wtry,
        initial_inputs.S,
        initial_inputs.beta_1,
        initial_inputs.ref,
        brot=brot,
        tree_edges=edges,
        energy_upper=initial_inputs.energy_upper,
    )["E_gap"])


gap_steps = []
gap_at_one = gap_at(alpha)
if gap_at_one <= DV.E_GAP_FLOOR:
    # Local gap behavior can be nonsmooth when eigenvalues cross zero. Search
    # a small deterministic scale grid instead of trusting a local derivative.
    scales = np.concatenate((np.linspace(0.98, 1.02, 41), np.linspace(0.90, 1.10, 41)))
    candidates = [(float(gap_at(a)), float(a)) for a in scales]
    feasible = [(g, a) for g, a in candidates if g > DV.E_GAP_FLOOR]
    if feasible:
        best_gap, alpha = min(feasible, key=lambda item: abs(item[0] - target_gap))
        gap_steps = [{"searched_scales": len(candidates), "selected_gap": best_gap, "selected_alpha": alpha}]
W = alpha * W0
gap_before_onebody = gap_at(alpha)
params = with_offset(W)

# Compute the exact h1' eigensystem from the modified factors and chosen offset.
fit_inputs = DV.load_inputs(params)
decoded = dm.reconstruct_u_vectors(words / (1 << (brot - 1)), edges)
onebody, ub = dm.split_u_vectors(decoded, w)
X = dm.reconstruct_x(ub, w)
X = np.tril(X) + np.swapaxes(np.tril(X, k=-1), -1, -2)
h1p = dm.build_h1_prime(
    fit_inputs.ref["h1_thc"],
    fit_inputs.S,
    fit_inputs.beta_1,
    fit_inputs.ref["electrons"],
    W,
    X,
)
_, eigvec_cols = np.linalg.eigh(h1p)
targets = eigvec_cols.T.copy()

# Invert the verifier's ordered Givens tree, then snap to the masked grid.
theta = np.zeros((N, N - 1), dtype=np.float64)
work = targets.copy()
for t in range(N - 2, -1, -1):
    p, c = edges[t]
    a = np.arctan2(work[:, c], work[:, p])
    theta[:, t] = a
    pv, cv = work[:, p].copy(), work[:, c].copy()
    work[:, p] = np.cos(a) * pv + np.sin(a) * cv
    work[:, c] = -np.sin(a) * pv + np.cos(a) * cv
high_step = (1 << k1)
raw = theta / base_step
words1 = (np.rint((raw - code) / high_step) * high_step + code).astype(np.int64) % (1 << brot)


def decode(word_table):
    ang = np.pi * word_table.astype(np.float64) / 128.0
    v = np.zeros((word_table.shape[0], N), dtype=np.float64)
    v[:, 0] = 1.0
    cs, sn = np.cos(ang), np.sin(ang)
    for t, (p, c) in enumerate(edges):
        pv, cv = v[:, p].copy(), v[:, c].copy()
        v[:, p] = cs[:, t] * pv - sn[:, t] * cv
        v[:, c] = sn[:, t] * pv + cs[:, t] * cv
    return v


def align_score(word_table):
    return np.abs(np.einsum("ij,ij->i", decode(word_table), targets))


if "words1" in q.files:
    words1 = q["words1"].astype(np.int64)
    print(f"loaded one-body QAT state; surrogate e1={float(q['e1_surrogate']):.9f}", flush=True)
else:
    best_score = align_score(words1)
    for sweep in range(4):
        changed = 0
        for t in range(N - 1):
            delta = high_step[:, t]
            plus, minus = words1.copy(), words1.copy()
            plus[:, t] = (plus[:, t] + delta) % (1 << brot)
            minus[:, t] = (minus[:, t] - delta) % (1 << brot)
            ps, ms = align_score(plus), align_score(minus)
            take_plus = (ps >= ms) & (ps > best_score + 1e-14)
            take_minus = (~take_plus) & (ms > best_score + 1e-14)
            words1[take_plus, t] = plus[take_plus, t]
            words1[take_minus, t] = minus[take_minus, t]
            improved = take_plus | take_minus
            changed += int(improved.sum())
            best_score[take_plus] = ps[take_plus]
            best_score[take_minus] = ms[take_minus]
        print(f"onebody sweep={sweep+1} changed={changed} min_abs_overlap={best_score.min():.9f}", flush=True)
        if changed == 0:
            break

words[:N] = words1
params["angle_words"] = words
inputs = DV.load_inputs(params)
metrics = DV.evaluate_words(inputs, words, edges, brot)
body_fraction = float(q["free_fraction"])
one_fraction = float(k1.sum() / (8 * k1.size))
passed = DV.passes_accuracy(metrics)
np.savez(outdir / "submission.npz", **params)
np.savez(outdir / "masks.npz", k_onebody=k1, code_onebody=code, k_twobody=q["k"], code_twobody=q["code"])
result = {
    "policy": policy,
    "seed": seed,
    "aref": aref,
    "kmax": kmax,
    "free_fraction_onebody": one_fraction,
    "free_fraction_twobody": body_fraction,
    "free_fraction_combined": float((k1.sum() + q["k"].sum()) / (8 * (k1.size + q["k"].size))),
    "gap_tuning": {"target": target_gap, "alpha": alpha, "gap_after": gap_before_onebody, "steps": gap_steps},
    "official_metrics": {k: (float(v) if isinstance(v, (np.floating, float)) else bool(v)) for k, v in metrics.items()},
    "official_passes_accuracy": bool(passed),
    "candidate": str(outdir / "submission.npz"),
    "masks": str(outdir / "masks.npz"),
}
(outdir / "metrics.json").write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps(result, indent=2), flush=True)
