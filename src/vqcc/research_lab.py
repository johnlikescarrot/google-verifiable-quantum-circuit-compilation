"""Fast Experiment Lab #11:
1) dfthcsos 738527f3 factorization anatomy: Lambda_1 vs Lambda_2, per-(rho, b) weight norms (can B=127 be pruned?),
   eigenvalue/SVD spectrum of Tp and X^(rho,c), and brot=6 feasibility check.
2) C++ (g++ -O3) bitpacked Bilinear GF(2) Simulated Annealing / WalkSAT benchmark on angle_k_9 (N=1219, D=92, r=23).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path
from typing import Any

import numpy as np

from vqcc.research_audit import _redact
from vqcc.verifier_runner import VerifierPaths


def lab_dfthc_anatomy(dfth_dir: Path, vpaths: VerifierPaths) -> dict[str, Any]:
    sys.path.insert(0, str(vpaths.verifiers_dir))
    sys.path.insert(0, str(vpaths.kickmix_dir))
    from dfthcsos.verify import evaluate_words, load_inputs, load_tree_edges

    inp = load_inputs(dfth_dir / "submission.npz")
    z = np.load(dfth_dir / "submission.npz", allow_pickle=False)
    w = np.asarray(inp.w, dtype=np.float64)   # (9, 127, 45)
    W = np.asarray(inp.W, dtype=np.float64)   # (9, 45)
    aw = np.asarray(z["angle_words"], dtype=np.int64)
    tree = load_tree_edges(None, dfth_dir)

    # Check per-(rho, b) max/L1 weight norm across c=0..44!
    w_b_l1 = np.sum(np.abs(w), axis=2)  # (9, 127)
    w_b_max = np.max(np.abs(w), axis=2) # (9, 127)
    n_zero_b = int(np.sum(w_b_max == 0.0))
    n_tiny_1e4 = int(np.sum(w_b_l1 < 1e-4))
    n_tiny_1e2 = int(np.sum(w_b_l1 < 1e-2))
    per_rho_active = [int(np.sum(w_b_max[r] > 1e-5)) for r in range(w.shape[0])]

    # Check per-(rho, c) Lambda_2 contributions
    w_B = W + np.sum(w, axis=1)  # (9, 45)
    lam2_terms = 0.25 * (np.abs(w_B) + np.sum(np.abs(w), axis=1)) ** 2  # (9, 45)
    lam2_total = float(np.sum(lam2_terms))
    m_full = evaluate_words(inp, aw, tree, 7)
    lam_total = float(m_full["Lambda"])
    lam1_total = lam_total - lam2_total

    # Check if dropping bottom k b-vectors (setting w[:, idx, :] = 0) stays near 20 mHa
    prune_tests = {}
    for thr in (1e-4, 1e-3, 5e-3, 1e-2, 2e-2):
        w_p = w.copy()
        mask = w_b_l1 < thr
        w_p[mask] = 0.0
        # Evaluate via dfthc_math
        from dfthcsos.scoreinfra.dfthc_math import evaluate_dfthc_angle_words
        mp = evaluate_dfthc_angle_words(aw, w_p, W, inp.S, inp.beta_1, inp.ref, brot=7, tree_edges=tree, energy_upper=inp.energy_upper)
        prune_tests[f"l1<{thr}"] = {
            "pruned_b_entries": int(np.sum(mask)),
            "error_1": float(mp["error_1"]),
            "error_2": float(mp["error_2"]),
            "Lambda": float(mp["Lambda"]),
        }

    # Check Tp (2926 x 2926) top/tail singular values & rank truncation error!
    ref = inp.ref
    N = 76
    tei = np.asarray(ref["tei"], dtype=np.float64)
    S = np.asarray(inp.S, dtype=np.float64)
    I = np.eye(N)
    Tp = tei + 0.5 * (np.einsum("pq,rs->pqrs", S, I) + np.einsum("pq,rs->pqrs", I, S))
    tr, tc = np.tril_indices(N)
    mult = np.where(tr == tc, 1.0, np.sqrt(2.0))
    G = Tp[tr, tc][:, tr, tc] * mult[:, None] * mult[None, :]
    G = 0.5 * (G + G.T)
    evals = np.linalg.eigvalsh(G)[::-1]
    abs_ev = np.sort(np.abs(evals))[::-1]
    frob_total = float(np.sqrt(np.sum(abs_ev ** 2)))
    trunc_err = {}
    for rk in (100, 150, 200, 250, 300, 350, 380, 405, 450, 500):
        err_r = float(np.sqrt(np.sum(abs_ev[rk:] ** 2)))
        trunc_err[str(rk)] = round(err_r, 6)

    # Optimal L1 norm of Tp (without DF-THC restriction) = sum(|evals|)/4? Wait: trace norm of G!
    return {
        "Lambda_total": lam_total,
        "Lambda_1_h1p": lam1_total,
        "Lambda_2_2body": lam2_total,
        "lam2_per_rho": [round(float(np.sum(lam2_terms[r])), 3) for r in range(w.shape[0])],
        "w_shape": list(w.shape),
        "n_zero_b": n_zero_b,
        "n_tiny_1e4": n_tiny_1e4,
        "n_tiny_1e2": n_tiny_1e2,
        "per_rho_active_1e5": per_rho_active,
        "prune_tests": prune_tests,
        "G_frob": frob_total,
        "G_nuclear_norm": float(np.sum(abs_ev)),
        "G_rank_trunc_frob": trunc_err,
        "G_top10_abs_ev": [round(float(x), 4) for x in abs_ev[:10]],
        "G_ev_at_405": float(abs_ev[404]),
    }


def lab_cpp_bilinear(dfth_dir: Path, vpaths: VerifierPaths) -> dict[str, Any]:
    sys.path.insert(0, str(vpaths.verifiers_dir))
    sys.path.insert(0, str(vpaths.kickmix_dir))
    from dfthcsos.verify import load_tree_edges
    from vqcc.optimizers.dfthcsos_opt import _gf2_rank_insert, _gf2_solve_packed, _pack_vector

    z = np.load(dfth_dir / "submission.npz", allow_pickle=False)
    aw = np.asarray(z["angle_words"], dtype=np.int64)
    A, num_angles = aw.shape
    brot = 7
    tree = load_tree_edges(None, dfth_dir)

    # Build Phi_78 (1219 x 90)
    addr = np.arange(A, dtype=np.int64)
    X = np.stack([((addr >> i) & 1).astype(np.uint8) for i in range(11)], axis=1)
    cols = [np.ones(A, dtype=np.uint8)] + [X[:, i] for i in range(11)]
    pivots: dict[int, np.ndarray] = {}
    for c in cols:
        _gf2_rank_insert(pivots, _pack_vector(c))
    rng = np.random.default_rng(0)
    for i in range(1, 12):
        for j in range(i + 1, 12):
            if len(cols) - 12 >= 50:
                break
            v = cols[i] & cols[j]
            if _gf2_rank_insert(pivots, _pack_vector(v)):
                cols.append(v)
    while len(cols) - 12 < 78:
        Phi_cur = np.stack(cols, axis=1)
        a_v = rng.integers(0, 2, size=len(cols), dtype=np.uint8)
        b_v = rng.integers(0, 2, size=len(cols), dtype=np.uint8)
        if not np.any(a_v) or not np.any(b_v):
            continue
        cand = ((Phi_cur @ a_v) & 1) & ((Phi_cur @ b_v) & 1)
        if _gf2_rank_insert(pivots, _pack_vector(cand)):
            cols.append(cand)
    Phi = np.stack(cols, axis=1)  # (1219, 90)
    D = Phi.shape[1]

    # Target: k=9 delta (35 cols -> remove 5 zero cols -> 30 cols)
    dk = aw[:, 45:50] ^ aw[:, 40:45]
    Y_full = np.stack([(dk >> b) & 1 for b in range(brot)], axis=-1).reshape(A, 35)
    _, _, R_full = _gf2_solve_packed(Phi, Y_full)
    # Keep non-zero columns of R_full
    nz_cols = [j for j in range(35) if np.any(R_full[:, j])]
    R = R_full[:, nz_cols]  # (1219, 30)
    M = R.shape[1]

    # Write binary input for C++ solver
    cpp_src = r"""
#include <bits/stdc++.h>
using namespace std;

// Bitpacked GF(2) Bilinear solver:
// Minimize Hamming weight of E = R ^ (P * C) ^ (Phi * L) over A, B, C, L
// Actually we test:
// 1) Given T, random init A[T], B[T], C[T] (L=0 since R is reduced mod Phi, wait: Phi can absorb linear parts of P*C!)
// Wait: maintaining R_mod_Phi or just fixed T=160 coordinate descent on (a_t, b_t, c_t) AND periodic linear solve on L!
int main(int argc, char** argv) {
    if (argc < 4) return 1;
    ifstream fin(argv[1], ios::binary);
    int N, D, M;
    fin.read((char*)&N, 4);
    fin.read((char*)&D, 4);
    fin.read((char*)&M, 4);
    int T = atoi(argv[2]);
    double secs = atof(argv[3]);

    int W = (N + 63) / 64;
    vector<vector<uint64_t>> Phi(D, vector<uint64_t>(W, 0));
    for (int d = 0; d < D; ++d)
        for (int i = 0; i < N; ++i) {
            uint8_t bit; fin.read((char*)&bit, 1);
            if (bit) Phi[d][i >> 6] |= (1ULL << (i & 63));
        }
    vector<vector<uint64_t>> R(M, vector<uint64_t>(W, 0));
    for (int m = 0; m < M; ++m)
        for (int i = 0; i < N; ++i) {
            uint8_t bit; fin.read((char*)&bit, 1);
            if (bit) R[m][i >> 6] |= (1ULL << (i & 63));
        }

    mt19937_64 rng(12345);
    // State: A[t] (D bits -> two uint64), B[t], C[t] (M bits)
    vector<vector<uint8_t>> A_mat(T, vector<uint8_t>(D));
    vector<vector<uint8_t>> B_mat(T, vector<uint8_t>(D));
    vector<uint32_t> C_mask(T, 0);

    vector<vector<uint64_t>> U(T, vector<uint64_t>(W, 0));
    vector<vector<uint64_t>> V(T, vector<uint64_t>(W, 0));
    vector<vector<uint64_t>> P(T, vector<uint64_t>(W, 0));
    vector<vector<uint64_t>> E = R;

    for (int t = 0; t < T; ++t) {
        for (int d = 0; d < D; ++d) {
            A_mat[t][d] = rng() & 1;
            B_mat[t][d] = rng() & 1;
            if (A_mat[t][d]) for (int w = 0; w < W; ++w) U[t][w] ^= Phi[d][w];
            if (B_mat[t][d]) for (int w = 0; w < W; ++w) V[t][w] ^= Phi[d][w];
        }
        C_mask[t] = (uint32_t)(rng() & ((1ULL << M) - 1));
        if (C_mask[t] == 0) C_mask[t] = 1;
        for (int w = 0; w < W; ++w) P[t][w] = U[t][w] & V[t][w];
        for (int m = 0; m < M; ++m)
            if ((C_mask[t] >> m) & 1)
                for (int w = 0; w < W; ++w) E[m][w] ^= P[t][w];
    }

    auto calc_err = [&]() {
        int tot = 0;
        for (int m = 0; m < M; ++m)
            for (int w = 0; w < W; ++w) tot += __builtin_popcountll(E[m][w]);
        return tot;
    };

    int cur_err = calc_err();
    int best_err = cur_err;
    auto t0 = chrono::steady_clock::now();
    long long iters = 0;
    double temp = 15.0;
    uniform_real_distribution<double> uni(0.0, 1.0);

    vector<uint64_t> diff_p(W);
    while (true) {
        if ((iters & 4095) == 0) {
            double el = chrono::duration<double>(chrono::steady_clock::now() - t0).count();
            if (el >= secs) break;
            temp = max(0.01, 15.0 * pow(0.001, el / secs));
        }
        ++iters;
        int t = rng() % T;
        int kind = rng() % 3;
        if (kind == 2) {
            // Flip 1 bit of C_mask[t]
            int m = rng() % M;
            int delta = 0;
            for (int w = 0; w < W; ++w) {
                uint64_t old_e = E[m][w];
                uint64_t new_e = old_e ^ P[t][w];
                delta += __builtin_popcountll(new_e) - __builtin_popcountll(old_e);
            }
            if (delta <= 0 || uni(rng) < exp(-delta / temp)) {
                C_mask[t] ^= (1U << m);
                for (int w = 0; w < W; ++w) E[m][w] ^= P[t][w];
                cur_err += delta;
                if (cur_err < best_err) best_err = cur_err;
            }
        } else {
            // Flip 1 bit of A_mat[t] or B_mat[t]
            int d = rng() % D;
            auto& partner = (kind == 0) ? V[t] : U[t];
            for (int w = 0; w < W; ++w) diff_p[w] = Phi[d][w] & partner[w];
            int delta = 0;
            uint32_t cm = C_mask[t];
            for (int m = 0; m < M; ++m) {
                if (!((cm >> m) & 1)) continue;
                for (int w = 0; w < W; ++w) {
                    uint64_t old_e = E[m][w];
                    uint64_t new_e = old_e ^ diff_p[w];
                    delta += __builtin_popcountll(new_e) - __builtin_popcountll(old_e);
                }
            }
            if (delta <= 0 || uni(rng) < exp(-delta / temp)) {
                if (kind == 0) {
                    A_mat[t][d] ^= 1;
                    for (int w = 0; w < W; ++w) U[t][w] ^= Phi[d][w];
                } else {
                    B_mat[t][d] ^= 1;
                    for (int w = 0; w < W; ++w) V[t][w] ^= Phi[d][w];
                }
                for (int w = 0; w < W; ++w) P[t][w] ^= diff_p[w];
                for (int m = 0; m < M; ++m)
                    if ((cm >> m) & 1)
                        for (int w = 0; w < W; ++w) E[m][w] ^= diff_p[w];
                cur_err += delta;
                if (cur_err < best_err) best_err = cur_err;
            }
        }
    }
    cout << "{\"T\":" << T << ",\"init_err\":" << (N*M/2) << ",\"best_err\":" << best_err << ",\"cur_err\":" << cur_err << ",\"iters\":" << iters << "}\n";
    return 0;
}
"""
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        bin_in = td_p / "prob.bin"
        with bin_in.open("wb") as fh:
            fh.write(np.array([A, D, M], dtype=np.int32).tobytes())
            fh.write(np.ascontiguousarray(Phi.T, dtype=np.uint8).tobytes())
            fh.write(np.ascontiguousarray(R.T, dtype=np.uint8).tobytes())
        cpp_p = td_p / "sol.cpp"
        exe_p = td_p / "sol"
        cpp_p.write_text(cpp_src, encoding="utf-8")
        subprocess.run(["g++", "-O3", "-march=native", str(cpp_p), "-o", str(exe_p)], check=True)
        runs = {}
        for T_try in (160, 200):
            res = subprocess.run([str(exe_p), str(bin_in), str(T_try), "5.0"], capture_output=True, text=True, check=True)
            runs[f"T={T_try}"] = json.loads(res.stdout.strip())
    return {
        "N": A,
        "D": D,
        "M_nonzero": M,
        "R_init_nnz": int(np.sum(R)),
        "sa_runs": runs,
    }


def run_lab(work_dir: Path) -> dict[str, Any]:
    out: dict[str, Any] = {}
    try:
        vpaths = VerifierPaths.discover(work_dir)
    except Exception:
        out["setup_err"] = traceback.format_exc()
        return out

    rel_dir = work_dir / "downloads" / "release_candidate"
    try:
        out["dfthc_anatomy"] = lab_dfthc_anatomy(rel_dir / "dfthcsos", vpaths)
    except Exception:
        out["dfthc_anatomy_err"] = traceback.format_exc()
    try:
        out["cpp_bilinear"] = lab_cpp_bilinear(rel_dir / "dfthcsos", vpaths)
    except Exception:
        out["cpp_bilinear_err"] = traceback.format_exc()
    return out


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--work-dir", default=".")
    args = p.parse_args()
    work_dir = Path(args.work_dir).resolve()
    res = run_lab(work_dir)
    res_dir = work_dir / "research"
    res_dir.mkdir(parents=True, exist_ok=True)
    text = _redact(json.dumps(res, indent=2, default=str))
    (res_dir / "deep_anatomy.json").write_text(text + "\n", encoding="utf-8")
    print(f"Wrote research/deep_anatomy.json ({len(text):,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
