#!/usr/bin/env python3
"""Verify a Toeplitz + triangular-Toeplitz factorization of R."""
import json
import random
import sys
import time
from functools import reduce

import kickmix as km

sys.path.insert(0, "/home/user/work/out/tools")
import direct_forney_scan_small as ds
import probe_split_multiplier_pivots as mp
from check_split_R_krylov_displacement import rank


def reduce_U(f, U, V):
    n = len(V)-1
    return [U[i] ^ f.mul(U[n], V[i]) for i in range(n)]


def moments_from_R(R):
    return R[-1][:]


def toeplitz_part(f, Ubar, V, s):
    n = len(V)-1
    T = [[0]*n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            if i >= j:
                T[i][j] = Ubar[i-j]
            else:
                T[i][j] = f.mul(V[0], s[j-i-1])
    return T


def correction_matrix(f, V, s):
    n = len(V)-1
    S = [[0]*n for _ in range(n)]
    for i in range(1, n):
        for j in range(1, n):
            for k in range(1, min(i, j)+1):
                S[i][j] ^= f.mul(V[i-k+1], s[j-k])
    return S


def matvec(f, A, x):
    return [reduce(int.__xor__, (f.mul(A[i][j], x[j]) for j in range(len(x))), 0)
            for i in range(len(A))]


def triangular_formula(f, V, s, x):
    n = len(V)-1
    z = [0]*n
    for k in range(1, n):
        for j in range(k, n):
            z[k] ^= f.mul(s[j-k], x[j])
    y = [0]*n
    for i in range(1, n):
        for k in range(1, i+1):
            y[i] ^= f.mul(V[i-k+1], z[k])
    return y


def run(samples=512, seed=20261109):
    f = km.GF2Field(12)
    rng = random.Random(seed)
    edge_B = json.load(open("/home/user/work/out/analysis_V_constant_probe.json"))["first_example"]["B"]
    cases = [("saved_valid_V0_zero_edge", edge_B)]
    for _ in range(samples):
        B, _ = ds.split_B(f, 35, rng, 12)
        cases.append(("fresh_split_root", B))
    bad_matrix = bad_matvec = 0
    rank_hist = {}
    toeplitz_singular = 0
    toeplitz_rank_hist = {}
    first_bad = None
    for idx, (tag, B) in enumerate(cases):
        U, V = B[::2], B[1::2]
        Ubar = reduce_U(f, U, V)
        R = mp.remmul_matrix(f, U, V)
        s = moments_from_R(R)
        T = toeplitz_part(f, Ubar, V, s)
        S = correction_matrix(f, V, s)
        rdiff = [[R[i][j] ^ T[i][j] for j in range(17)] for i in range(17)]
        matrix_errs = sum(rdiff[i][j] != S[i][j] for i in range(17) for j in range(17))
        bad_matrix += matrix_errs
        r = rank(f, rdiff)
        rank_hist[str(r)] = rank_hist.get(str(r), 0)+1
        tr = rank(f, T)
        toeplitz_rank_hist[str(tr)] = toeplitz_rank_hist.get(str(tr), 0)+1
        if tr != 17:
            toeplitz_singular += 1
        x = [rng.randrange(1 << 12) for _ in range(17)]
        out = [a ^ b for a, b in zip(matvec(f, T, x), triangular_formula(f, V, s, x))]
        bad_matvec += sum(a != b for a, b in zip(out, matvec(f, R, x)))
        if (matrix_errs or tr != 17) and first_bad is None:
            first_bad = {"case": tag, "matrix_errors": matrix_errs, "toeplitz_rank": tr, "B": B}
    return {
        "status": "PASS" if not bad_matrix and not bad_matvec else "FAIL",
        "d": 35,
        "w": 12,
        "matrix_dimension": 17,
        "fresh_valid_split_samples": samples,
        "explicit_V0_zero_edge": True,
        "seed": seed,
        "matrix_decomposition_entry_errors": bad_matrix,
        "matvec_errors": bad_matvec,
        "R_minus_T_rank_histogram": rank_hist,
        "Toeplitz_T_rank_histogram": toeplitz_rank_hist,
        "singular_Toeplitz_T_count": toeplitz_singular,
        "first_singular_or_bad": first_bad,
        "identity": "R = T + Lplus(V[1..16]) Uplus(s[0..15]), T lower diagonals from Ubar and upper diagonals t_j=V_0*s_(j-1); s is the last row of R",
        "Toom_product_ledger_per_R": {
            "Toeplitz_17x17_matvec": 33,
            "upper_triangular_Toeplitz_matvec_16x16": 31,
            "lower_triangular_Toeplitz_matvec_16x16": 31,
            "total": 95,
        },
        "two_R_product_ledger": 190,
        "K_boundary_ledger": 35,
        "K_total_before_B_encode_and_storage": 225,
        "scope": "exact algebra check on sampled valid split-root moduli; Toom counts are conditional paper estimates; no Toom output alias, reversible streaming, B-state schedule, or full kernel is built",
    }


if __name__ == "__main__":
    start = time.time()
    result = run()
    result["wall_seconds"] = round(time.time()-start, 2)
    path = "/home/user/work/out/analysis_split_R_toeplitz_decomposition.json"
    with open(path, "w") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    print(json.dumps(result, indent=2))
