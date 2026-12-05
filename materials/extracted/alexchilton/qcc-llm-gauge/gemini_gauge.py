"""Reproducible exact DFTHC gauge from public numerical input, NumPy only.

SPDX-License-Identifier: Apache-2.0

Input and initial factorization: Dmitrii Gluzdov's public Apache-2.0 dataset
https://www.kaggle.com/datasets/dmitriigluzdov/vqcc-femoco-public-factorization/versions/2
The C30 factor and original sparse-factor work trace to k256.dev and
Kozykorpesh, as credited by the accompanying notebook/source notices.
The log-depth tree and vector decoding follow the organizers' reference.

Own optimization: simultaneous orthogonal Cayley moves reduce the squared
column L1 sum. The augmented [W; H2_I] Gram is preserved; no angle words,
Hamiltonian integrals, symmetry shifts, or acceptance thresholds are changed.
This file imports no research modules or previously saved factorization.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import time

import numpy as np

PUBLIC_SHA256 = "9afd0ca5e90dd1740fe713e4ac1c26736184ea9bc4d4b57a6eeefafd608ee193"
SHIFTS_SHA256 = "7b7facf63fe35a9d9d3d00787ffdb700c863fa845fe4724d7f7c54778151cd87"
FACTORIZATION_KEYS = ("U", "W", "H2_I", "H1_I", "Hsym_lower", "tree_edges")


def log_depth_tree_edges(n=76):
    """Parent-before-child breadth-first order of the official Givens tree."""
    edges, level, depth = [], [0], 0
    while len(edges) < n-1:
        nxt = []
        for label in level:
            nxt.append(label)
            child = label+(1 << depth)
            if child < n:
                edges.append((label, child))
                nxt.append(child)
        level, depth = nxt, depth+1
    return np.asarray(edges, dtype=np.int64)


def decode_words(words, edges, brot=10):
    """Apply the ordered rotations to e0, matching official vector decoding."""
    angles = np.asarray(words, dtype=np.float64)/(1 << (brot-1))
    vectors = np.zeros((len(words), words.shape[1]+1), np.float64)
    vectors[:, 0] = 1.0
    for j, (parent, child) in enumerate(edges):
        parent_value, child_value = vectors[:, parent].copy(), vectors[:, child].copy()
        theta = np.pi*angles[:, j]
        cosine, sine = np.cos(theta), np.sin(theta)
        vectors[:, parent] = cosine*parent_value-sine*child_value
        vectors[:, child] = sine*parent_value+cosine*child_value
    return vectors


# EVOLVE-BLOCK-START
def column_l1_square(a, epsilon=0.0):
    absolute = np.sqrt(a*a+epsilon*epsilon) if epsilon else np.abs(a)
    return np.sum(absolute.sum(axis=1)**2, axis=1)


def cayley_stage(a, iterations, epsilon):
    """Orthogonal right rotations with Riemannian Conjugate Gradient and accelerated selective solve."""
    r, _, c = a.shape
    base_eye = np.eye(c)
    eye = np.broadcast_to(base_eye, (r, c, c))
    q = eye.copy()
    a_init = a.copy()
    best_a = a.copy()
    best_loss = column_l1_square(a)
    rates = np.full(r, 0.5)
    history = []
    prev_g = None
    prev_d = np.zeros_like(eye)

    for iteration in range(iterations):
        absolute = np.sqrt(a*a + epsilon*epsilon)
        gradient = 2*absolute.sum(axis=1)[:, None, :]*a/absolute
        raw = a.swapaxes(1, 2) @ gradient
        g = 0.5*(raw - raw.swapaxes(1, 2))
        if prev_g is None or iteration % 20 == 0:
            d = g
        else:
            g_norm_sq = np.sum(prev_g * prev_g, axis=(1, 2))
            diff = g - prev_g
            beta = np.sum(g * diff, axis=(1, 2)) / np.maximum(g_norm_sq, 1e-12)
            beta = np.maximum(0.0, np.minimum(5.0, beta))
            d = g + beta[:, None, None] * prev_d

        initial_loss = column_l1_square(a, epsilon)
        next_a, trial_rates = a.copy(), rates.copy()
        best_rot = eye.copy()

        # Step 0: all slices
        matrix = d * (0.5 * trial_rates)[:, None, None]
        rotation = np.linalg.solve(eye + matrix, eye - matrix)
        trial = a @ rotation
        good = (column_l1_square(trial, epsilon) < initial_loss - 1e-13)
        next_a[good] = trial[good]
        best_rot[good] = rotation[good]
        accepted = good.copy()

        # Selective sub-solve only for slices that did not accept
        if not accepted.all():
            trial_rates[~accepted] *= 0.5
            for _ in range(11):
                idx = np.where(~accepted)[0]
                n_rem = len(idx)
                sub_eye = np.broadcast_to(base_eye, (n_rem, c, c))
                sub_d = d[idx]
                sub_rates = trial_rates[idx]
                sub_matrix = sub_d * (0.5 * sub_rates)[:, None, None]
                sub_rot = np.linalg.solve(sub_eye + sub_matrix, sub_eye - sub_matrix)
                sub_trial = a[idx] @ sub_rot
                sub_good = column_l1_square(sub_trial, epsilon) < initial_loss[idx] - 1e-13
                if np.any(sub_good):
                    good_idx = idx[sub_good]
                    next_a[good_idx] = sub_trial[sub_good]
                    best_rot[good_idx] = sub_rot[sub_good]
                    accepted[good_idx] = True
                if accepted.all():
                    break
                trial_rates[~accepted] *= 0.5

        a = next_a
        rates = np.minimum(4.0, np.maximum(1e-5, trial_rates * 1.25))

        q = q @ best_rot
        if iteration % 100 == 0:
            u, _, vt = np.linalg.svd(q)
            q = u @ vt
            a = a_init @ q

        prev_d = best_rot.swapaxes(1, 2) @ d @ best_rot
        prev_g = best_rot.swapaxes(1, 2) @ g @ best_rot

        actual = column_l1_square(a)
        improved = actual < best_loss
        best_a[improved], best_loss[improved] = a[improved], actual[improved]
        if iteration % 50 == 0:
            history.append({"iteration": iteration, "best_l1_square": float(best_loss.sum())})

    try:                                                     # the SVD can fail on a hard factor; then keep the best iterate
        u, _, vt = np.linalg.svd(q)
        clean_a = a_init @ (u @ vt)
        improved = column_l1_square(clean_a) < best_loss
        best_a[improved] = clean_a[improved]
    except np.linalg.LinAlgError:
        pass
    return best_a, history


def givens_coordinate_descent(a, max_sweeps=25):
    """Active-set multiscale Givens coordinate descent with parabolic vertex interpolation."""
    r, _, c = a.shape
    grid_coarse = np.linspace(-np.pi/4, np.pi/4, 65)
    d_th = grid_coarse[1] - grid_coarse[0]
    offsets = np.linspace(-d_th, d_th, 21)
    d_th2 = offsets[1] - offsets[0]
    offsets2 = np.linspace(-d_th2, d_th2, 21)
    h3 = offsets2[1] - offsets2[0]

    cos_c = np.cos(grid_coarse)[:, None, None]
    sin_c = np.sin(grid_coarse)[:, None, None]
    changed = np.ones((r, c), dtype=bool)

    for sweep in range(max_sweeps):
        imp_count = 0
        new_changed = np.zeros((r, c), dtype=bool)
        for p in range(c):
            for q_col in range(p + 1, c):
                active = changed[:, p] | changed[:, q_col]
                if not np.any(active):
                    continue

                u_col = a[active, :, p]
                v_col = a[active, :, q_col]
                f0 = np.sum(np.abs(u_col), axis=1)**2 + np.sum(np.abs(v_col), axis=1)**2

                # Coarse grid search
                un = u_col[None, :, :] * cos_c - v_col[None, :, :] * sin_c
                vn = u_col[None, :, :] * sin_c + v_col[None, :, :] * cos_c
                losses = np.sum(np.abs(un), axis=2)**2 + np.sum(np.abs(vn), axis=2)**2
                best_idx = np.argmin(losses, axis=0)
                th_coarse = grid_coarse[best_idx]

                # Fine grid refinement
                th_fine = th_coarse[None, :] + offsets[:, None]
                cos_f = np.cos(th_fine)[:, :, None]
                sin_f = np.sin(th_fine)[:, :, None]
                un_f = u_col[None, :, :] * cos_f - v_col[None, :, :] * sin_f
                vn_f = u_col[None, :, :] * sin_f + v_col[None, :, :] * cos_f
                losses_f = np.sum(np.abs(un_f), axis=2)**2 + np.sum(np.abs(vn_f), axis=2)**2
                best_idx_f = np.argmin(losses_f, axis=0)
                th_fine_best = np.take_along_axis(th_fine, best_idx_f[None, :], axis=0)[0]

                # Ultra-fine grid refinement
                th_uf = th_fine_best[None, :] + offsets2[:, None]
                cos_uf = np.cos(th_uf)[:, :, None]
                sin_uf = np.sin(th_uf)[:, :, None]
                un_uf = u_col[None, :, :] * cos_uf - v_col[None, :, :] * sin_uf
                vn_uf = u_col[None, :, :] * sin_uf + v_col[None, :, :] * cos_uf
                losses_uf = np.sum(np.abs(un_uf), axis=2)**2 + np.sum(np.abs(vn_uf), axis=2)**2
                best_idx_uf = np.argmin(losses_uf, axis=0)
                min_loss = np.take_along_axis(losses_uf, best_idx_uf[None, :], axis=0)[0]
                th_best = np.take_along_axis(th_uf, best_idx_uf[None, :], axis=0)[0]

                # Parabolic vertex interpolation
                n_act = len(u_col)
                act_idx = np.where(active)[0]
                interior = (best_idx_uf > 0) & (best_idx_uf < 20)
                if np.any(interior):
                    k = best_idx_uf[interior]
                    idx_int = np.arange(n_act)[interior]
                    f_p = losses_uf[k - 1, idx_int]
                    f_c = losses_uf[k, idx_int]
                    f_n = losses_uf[k + 1, idx_int]
                    denom = f_n - 2*f_c + f_p
                    pos_curv = denom > 1e-15
                    if np.any(pos_curv):
                        curv_idx = idx_int[pos_curv]
                        delta = -0.5 * h3 * (f_n[pos_curv] - f_p[pos_curv]) / denom[pos_curv]
                        delta = np.clip(delta, -h3, h3)
                        th_cand = th_best[curv_idx] + delta
                        c_c = np.cos(th_cand)[:, None]
                        s_c = np.sin(th_cand)[:, None]
                        un_c = u_col[curv_idx] * c_c - v_col[curv_idx] * s_c
                        vn_c = u_col[curv_idx] * s_c + v_col[curv_idx] * c_c
                        loss_c = np.sum(np.abs(un_c), axis=1)**2 + np.sum(np.abs(vn_c), axis=1)**2
                        better_c = loss_c < min_loss[curv_idx]
                        th_best[curv_idx[better_c]] = th_cand[better_c]
                        min_loss[curv_idx[better_c]] = loss_c[better_c]

                better = min_loss < f0 - 1e-12
                if np.any(better):
                    real_better = act_idx[better]
                    th = th_best[better]
                    cos_th = np.cos(th)[:, None]
                    sin_th = np.sin(th)[:, None]
                    u_old = a[real_better, :, p].copy()
                    v_old = a[real_better, :, q_col].copy()
                    a[real_better, :, p] = u_old * cos_th - v_old * sin_th
                    a[real_better, :, q_col] = u_old * sin_th + v_old * cos_th
                    imp_count += len(real_better)
                    new_changed[real_better, p] = True
                    new_changed[real_better, q_col] = True
        changed = new_changed
        if imp_count == 0:
            break
    return a


def optimise_gauge(a, iterations):
    """Rotate each factor slice a[r] (shape 61 x 30) on the right by an orthogonal matrix to minimise
    column_l1_square(a).sum(). Only right-multiplication by orthogonal matrices is allowed (the Gram a @ a.T
    must stay within 1e-8). Returns (a, stages)."""
    stages = []
    r, _, c = a.shape
    eye = np.eye(c)

    # 1. Main global annealing
    stage_iters = max(iterations, 900)
    sched_main = (0.005, 0.001, 0.0003, 0.0001, 0.00003, 0.00001, 0.000003, 0.000001, 0.0000002, 0.00000005)
    for epsilon in sched_main:
        a, history = cayley_stage(a, stage_iters, epsilon)
        stages.append({"epsilon": epsilon, "history": history,
                       "l1_square": float(column_l1_square(a).sum())})

    a = givens_coordinate_descent(a, max_sweeps=15)
    best_a = a.copy()
    best_loss = column_l1_square(best_a)
    stages.append({"epsilon": 0.0, "history": [], "l1_square": float(best_loss.sum())})

    # 2. Orthogonal Basin Hopping (Slice-by-slice Shake & Re-anneal)
    sched_shake = (0.0005, 0.00005, 0.000005, 0.0000002)
    np.random.seed(42)

    trials_cfg = ((0.02, 2), (0.04, 2), (0.06, 2), (0.08, 2), (0.11, 2))
    for scale, n_trials in trials_cfg:
        for _ in range(n_trials):
            rand_m = np.random.randn(r, c, c)
            k = scale * (rand_m - rand_m.swapaxes(1, 2))
            q_pert = np.linalg.solve(eye[None, :] + 0.5 * k, eye[None, :] - 0.5 * k)
            a_pert = best_a @ q_pert

            try:                                    # a shake can leave the descent non-finite: that trial is dropped
                for epsilon in sched_shake:
                    a_pert, _ = cayley_stage(a_pert, 350, epsilon)
                a_pert = givens_coordinate_descent(a_pert, max_sweeps=12)
            except np.linalg.LinAlgError:
                continue
            if not np.all(np.isfinite(a_pert)):
                continue

            pert_loss = column_l1_square(a_pert)
            better = pert_loss < best_loss - 1e-10
            if np.any(better):
                best_a[better] = a_pert[better]
                best_loss[better] = pert_loss[better]

    # 3. Final Givens polish
    best_a = givens_coordinate_descent(best_a, max_sweeps=25)
    stages.append({"epsilon": 0.0, "history": [], "l1_square": float(column_l1_square(best_a).sum())})
    return best_a, stages
# EVOLVE-BLOCK-END


def generate(public_npz, fixed_shifts_npz, *, copies=30, iterations=100):
    """Return (factorization, unchanged angle words, algebraic build report).

    Dependencies are NumPy, the checksummed public v2 NPZ, and the official
    fixed shifts NPZ. Fresh official verification is a separate caller step.
    """
    started = time.monotonic()
    source, shifts_source = Path(public_npz), Path(fixed_shifts_npz)
    assert hashlib.sha256(source.read_bytes()).hexdigest() == PUBLIC_SHA256
    assert hashlib.sha256(shifts_source.read_bytes()).hexdigest() == SHIFTS_SHA256
    with np.load(source, allow_pickle=False) as archive:
        words = archive["words"].astype(np.int64)
        w, h2 = archive["W"].copy(), archive["H2_I"].copy()
    assert words.shape == (3976, 75) and w.shape == (65, 60, 30) and h2.shape == (65, 30)
    assert np.all((words >= 0) & (words < 1024))
    assert np.isfinite(w).all() and np.isfinite(h2).all()
    original_words = words.copy()
    edges = log_depth_tree_edges()
    u = decode_words(words[76:], edges).reshape(65, 60, 76)
    assert np.max(np.abs(np.linalg.norm(u, axis=-1)-1)) < 1e-12
    a = np.concatenate([w, h2[:, None, :]], axis=1)
    original_gram = a @ a.swapaxes(1, 2)
    baseline = float(column_l1_square(a).sum())
    a, stages = optimise_gauge(a, iterations)
    final = float(column_l1_square(a).sum())
    drift = float(np.max(np.abs(a @ a.swapaxes(1, 2)-original_gram)))
    assert drift < 1e-8 and final < baseline
    # h1 is unchanged. Retain its original encoded eigenvectors: a redundant
    # eigendecomposition could choose different signs and alter angle words.
    assert np.array_equal(words, original_words), "all3976x75 integer angle words must be unchanged"
    with np.load(shifts_source, allow_pickle=False) as archive:
        fixed = {key: archive[key].copy() for key in ("H1_I", "Hsym_lower")}
    data = {"U": u, "W": a[:, :-1, :], "H2_I": a[:, -1, :],
            "tree_edges": edges, **fixed}
    report = {"public_input_sha256": PUBLIC_SHA256, "fixed_shifts_sha256": SHIFTS_SHA256,
              "R_B_C": [65, 60, 30], "brot": 10, "iterations_per_stage": iterations,
              "baseline_l1_square": baseline, "final_l1_square": final,
              "augmented_gram_max_drift": drift,
              "all_3976x75_angle_words_unchanged": True,
              "angle_words_sha256_int64": hashlib.sha256(words.astype("<i8").tobytes()).hexdigest(),
              "stages": stages, "seconds": time.monotonic()-started,
              "numpy_version": np.__version__,
              "correctness_label": "Algebraic invariants checked; full official verifier not invoked by generate()"}
    return data, words, report


def save_factorization(path, data):
    """Save only the public factorization contract and its organizer tree."""
    np.savez(path, **{key: data[key] for key in FACTORIZATION_KEYS})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("public_npz", type=Path)
    parser.add_argument("fixed_shifts_npz", type=Path)
    parser.add_argument("output_npz", type=Path)
    args = parser.parse_args()
    result, words, report = generate(args.public_npz, args.fixed_shifts_npz)
    args.output_npz.parent.mkdir(parents=True, exist_ok=True)
    save_factorization(args.output_npz, result)
    report["output_npz_sha256"] = hashlib.sha256(args.output_npz.read_bytes()).hexdigest()
    args.output_npz.with_suffix(".build.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2), flush=True)
