"""Shared-basis diagnostic for the FeMoCo DF-THC two-body tensor (card 2026-10-25-chemistry-shared-basis-diagnostic).

Evidence tier: local analysis of the official tensor. numpy/scipy only, local CPU, no network.
usage: python3 -I scripts/chemistry_shared_basis_diagnostic.py [--out DIR]

Steps 1-5 of the card:
 1. eigendecompose the pair-space target T (symmetric pair basis, sqrt2 off-diagonal scale); Eckart-Young floors.
 2. leading K eigen-factors X_k = sqrt(lambda_k) * unpack(v_k) (K=290, 384); normalized commutator statistics.
 3. joint approximate diagonalization (Cardoso-Souloumiac Jacobi, vectorized over k) of the X_k.
 4. one-object representation u_b (B=76) -> greedy growth to B=496, w refit by least squares, error_2 vs B.
 5. control: public Gluzdov v4 (B=496, C=384) through the same evaluator.
The target and the error_2 arithmetic use the OFFICIAL scoreinfra functions (reference.load_reference,
dfthc_math.symmetric_from_lower / reconstruct_x / reconstruct_h2), loaded via scripts/chemistry_campaign/scoring.py.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import sys
import time
from pathlib import Path

import numpy as np
from scipy.linalg import eigh, solve

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts" / "chemistry_campaign"))
import scoring  # noqa: E402

VD = REPO / "data/official_full/verifiers"
PUBLIC_NPZ = REPO / "outputs/chemistry-recipes-2026-10-25/datasets/anazemcev/thc_femoco_thc_r5.npz"
N = 76
B_LIST = [76, 100, 150, 200, 250, 300, 350, 400, 450, 496]


def sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(REPO / "outputs/chemistry-shared-basis-2026-10-25"))
    out_dir = Path(ap.parse_args().out)
    out_dir.mkdir(parents=True, exist_ok=False)  # never overwrite evidence
    t_start = time.time()
    res: dict = {"card": "experiments/2026-10-25-chemistry-shared-basis-diagnostic.md", "evidence_tier": "local analysis of the official tensor",
                 "environment": {"python": sys.version.split()[0], "numpy": np.__version__, "platform": platform.platform()}}
    wall: dict = {}

    # ---------------- inputs (official path) ----------------
    vd, ref, dm, _cp, ref_data = scoring.official(VD)
    shifts = ref.load_fixed_shifts(VD / "dfthcsos/FeMoCo76o113e.fixed_shifts.npz")
    S = np.asarray(dm.symmetric_from_lower(shifts["Hsym_lower"], N), float)
    tei = np.asarray(ref_data["tei"], float)
    d = np.arange(N)
    T_full = tei.copy()  # target the verifier compares sum X(x)X against: tei + (S(x)I + I(x)S)/2
    T_full[:, :, d, d] += 0.5 * S[:, :, None]
    T_full[d, d, :, :] += 0.5 * S[None, :, :]
    rows, cols = np.tril_indices(N)
    scale = np.where(rows == cols, 1.0, math.sqrt(2.0))
    pairs = rows * N + cols
    T = T_full.reshape(N * N, N * N)[np.ix_(pairs, pairs)] * np.outer(scale, scale)
    T = 0.5 * (T + T.T)
    T_fro2 = float(np.sum(T * T))
    res["inputs"] = {"fcidump_sha256": sha(VD / "dfthcsos/FeMoCo76o113e.fcidump"), "fixed_shifts_sha256": sha(VD / "dfthcsos/FeMoCo76o113e.fixed_shifts.npz"),
                     "public_gluzdov_v4_npz": str(PUBLIC_NPZ.relative_to(REPO)), "public_gluzdov_v4_sha256": sha(PUBLIC_NPZ),
                     "dfthc_math_sha256": sha(VD / "dfthcsos/scoreinfra/dfthc_math.py"), "reference_py_sha256": sha(VD / "dfthcsos/scoreinfra/reference.py"),
                     "scoring_py_sha256": sha(REPO / "scripts/chemistry_campaign/scoring.py"), "this_script_sha256": sha(__file__),
                     "verifiers_dir": str(VD.relative_to(REPO))}
    res["target_note"] = ("T_pair = (tei + shift) restricted to the symmetric pair basis with sqrt2 off-diagonal scale; ||T_pair||_F equals ||T_full||_F "
                          "(checked); tei is the float32-rounded FCIDUMP array from official reference.load_reference.")
    res["target_norm_check"] = {"pair_fro": math.sqrt(T_fro2), "full_fro": float(np.linalg.norm(T_full))}

    def unpack(vecs):  # (K,2926) pair vectors -> (K,N,N) symmetric matrices
        out = np.zeros((vecs.shape[0], N, N))
        m = vecs / scale
        out[:, rows, cols] = m
        out[:, cols, rows] = m
        return out

    def pack(X):
        return X[:, rows, cols] * scale

    # ---------------- step 1: spectrum ----------------
    t0 = time.time()
    lam, V = eigh(T)
    order = np.argsort(-np.abs(lam))
    a = np.abs(lam)[order]
    tail2 = np.cumsum((a ** 2)[::-1])[::-1]
    tail2 = np.append(tail2, 0.0)

    def floor_mHa(k):
        return float(1e3 * math.sqrt(max(tail2[k], 0.0)))

    def min_rank(tol_mHa):
        return int(np.argmax(1e3 * np.sqrt(np.maximum(tail2, 0)) < tol_mHa))

    res["step1_spectrum"] = {
        "dim": int(T.shape[0]), "fro_norm": math.sqrt(T_fro2), "n_negative_eigs": int(np.sum(lam < -1e-12)), "min_eig": float(lam.min()),
        "max_eig": float(lam.max()), "top10_eigs": [float(x) for x in lam[::-1][:10]],
        "eig_quantiles_by_index": {str(k): float(np.sort(lam)[::-1][k]) for k in (0, 10, 50, 100, 200, 290, 384, 496, 1000)},
        "rank_floor_min_rank": {"20mHa": min_rank(20), "15mHa": min_rank(15), "10mHa": min_rank(10)},
        "eckart_young_floor_mHa_at_k": {str(k): floor_mHa(k) for k in (76, 100, 200, 290, 300, 384, 400, 496)},
        "control_note": "design expectation: R*C >= 290 at 20 mHa",
    }
    wall["step1_s"] = time.time() - t0

    lead = order  # indices into lam/V by decreasing |lambda|

    def factors(K):
        idx = lead[:K]
        assert np.all(lam[idx] > 0), "negative eigenvalue among leading factors"
        return unpack((V[:, idx] * np.sqrt(lam[idx])).T), lam[idx]

    # ---------------- step 2: commutators ----------------
    t0 = time.time()
    rng = np.random.default_rng(0)

    def comm_stats(Xs, w):
        K = Xs.shape[0]
        nrm = np.linalg.norm(Xs.reshape(K, -1), axis=1)
        Xn = Xs / nrm[:, None, None]
        C = np.zeros((K, K))
        for k in range(K):
            P = np.matmul(Xn[k], Xn)  # X_k X_l
            diff = P - np.swapaxes(P, 1, 2)  # [X_k, X_l] since X symmetric: X_l X_k = (X_k X_l)^T
            C[k] = np.linalg.norm(diff.reshape(K, -1), axis=1)
        iu = np.triu_indices(K, 1)
        v = C[iu]
        ww = (w[:, None] * w[None, :])[iu]
        qs = [0.05, 0.25, 0.5, 0.75, 0.95]
        return {"K": K, "n_pairs": int(v.size), "mean": float(v.mean()), "weighted_mean_by_lambda_k_lambda_l": float(np.sum(v * ww) / ww.sum()),
                "min": float(v.min()), "max": float(v.max()), "quantiles": {str(q): float(np.quantile(v, q)) for q in qs},
                "frac_below_0.1": float(np.mean(v < 0.1)), "frac_below_0.5": float(np.mean(v < 0.5))}

    # null: random Gaussian symmetric 76x76 matrices, same normalization
    G = rng.standard_normal((200, N, N)); G = G + np.swapaxes(G, 1, 2)
    null = comm_stats(G, np.ones(200))
    res["step2_commutators"] = {"definition": "||[X_k,X_l]||_F / (||X_k||_F ||X_l||_F), X_k = sqrt(lambda_k) unpack(v_k)",
                                "random_symmetric_gaussian_null_n200": null}
    facs = {}
    for K in (290, 384):
        Xs, w = factors(K)
        facs[K] = (Xs, w)
        res["step2_commutators"][f"K{K}"] = comm_stats(Xs, w)
    wall["step2_s"] = time.time() - t0

    # ---------------- step 3: joint diagonalization ----------------
    def offmass(A):
        return float(np.sum(A * A) - np.sum(np.einsum("kii->ki", A) ** 2))

    def jacobi_jd(Xs, max_sweeps=50, tol=1e-6):
        A = Xs.copy()
        K = A.shape[0]
        Vj = np.eye(N)
        total = float(np.sum(A * A))
        hist = [offmass(A)]
        for sweep in range(1, max_sweeps + 1):
            for i in range(N - 1):
                for j in range(i + 1, N):
                    aii, ajj, aij = A[:, i, i], A[:, j, j], A[:, i, j]
                    dd, ee = aii - ajj, 2 * aij
                    gxx, gyy, gxy = dd @ dd, ee @ ee, dd @ ee
                    # (cos2t, sin2t) = principal eigenvector of [[gxx,gxy],[gxy,gyy]]; minimizes sum_k a'_ij^2
                    ang2 = 0.5 * math.atan2(2 * gxy, gxx - gyy)
                    x, y = math.cos(ang2), math.sin(ang2)
                    if x < 0:
                        x, y = -x, -y
                    r = 1.0
                    c = math.sqrt((x + r) / (2 * r))
                    s = y / (2 * r * c)
                    ci, cj = A[:, :, i].copy(), A[:, :, j].copy()
                    A[:, :, i] = c * ci + s * cj
                    A[:, :, j] = -s * ci + c * cj
                    ri, rj = A[:, i, :].copy(), A[:, j, :].copy()
                    A[:, i, :] = c * ri + s * rj
                    A[:, j, :] = -s * ri + c * rj
                    vi, vj = Vj[:, i].copy(), Vj[:, j].copy()
                    Vj[:, i] = c * vi + s * vj
                    Vj[:, j] = -s * vi + c * vj
            hist.append(offmass(A))
            if hist[-2] == 0 or (hist[-2] - hist[-1]) / hist[-2] < tol:
                break
        return Vj, A, hist, total

    res["step3_joint_diagonalization"] = {"method": "Cardoso-Souloumiac Jacobi, real symmetric, vectorized over k, factors scaled by sqrt(lambda_k) (so mass is weighted as in the Gram)",
                                          "stop": "relative decrease of off-diagonal mass per sweep < 1e-6 or 50 sweeps"}
    jd = {}
    for K in (290, 384):
        t0 = time.time()
        Xs, w = facs[K]
        Vj, A, hist, total = jacobi_jd(Xs)
        el = time.time() - t0
        # sanity: orthogonality and a monotonic decrease
        orth = float(np.linalg.norm(Vj.T @ Vj - np.eye(N)))
        recon = float(np.linalg.norm(np.einsum("pb,kbc,qc->kpq", Vj, A, Vj) - Xs) / np.linalg.norm(Xs))
        res["step3_joint_diagonalization"][f"K{K}"] = {
            "total_mass": total, "offdiag_mass_before": hist[0], "offdiag_fraction_before": hist[0] / total, "offdiag_mass_after": hist[-1],
            "offdiag_fraction_after": hist[-1] / total, "sweeps": len(hist) - 1, "offdiag_mass_per_sweep": hist, "monotone": bool(np.all(np.diff(hist) <= 1e-9 * hist[0])),
            "seconds": el, "orthogonality_error": orth, "reconstruction_rel_error": recon}
        jd[K] = Vj
        print(f"JD K={K}: off frac {hist[0]/total:.4f} -> {hist[-1]/total:.4f} in {len(hist)-1} sweeps, {el:.1f}s", flush=True)
    wall["step3_s"] = sum(res["step3_joint_diagonalization"][f"K{K}"]["seconds"] for K in (290, 384))

    # ---------------- error_2 evaluators ----------------
    def error2_official(u, w):
        """Official arithmetic: reconstruct_x -> lower-tri symmetrize -> reconstruct_h2 - T_full. u (R,B,N) w (R,B,C)."""
        X = dm.reconstruct_x(u, w)
        X = np.tril(X) + np.swapaxes(np.tril(X, k=-1), -1, -2)
        h2 = dm.reconstruct_h2(X)
        h2 -= T_full
        return float(np.linalg.norm(h2.ravel()))

    def error2_pair(Xfit):
        """Same quantity in pair space (fast): ||F^T F - T||_F with F = pack(X_k)."""
        F = pack(Xfit)
        Gm = F.T @ F
        e2 = float(np.sum(Gm * Gm)) - 2 * float(np.sum(Gm * T)) + T_fro2
        return math.sqrt(max(e2, 0.0))

    # ---------------- step 5 (first): control ----------------
    t0 = time.time()
    z = scoring.load_arrays(PUBLIC_NPZ)
    ev = scoring.evaluate(z, 11, J=10, verifiers=VD)  # decodes the quantized words: this is what the verifier scores
    e2_words = ev["metrics"]["error_2"]
    e2_float_official = error2_official(z["U"], z["W"])
    # cross-check my arithmetic against official evaluate_dfthc_vectors on the stored float U (identity one-body rows; only error_2 compared)
    Wc = z["H2_I"] - z["W"].sum(axis=1)
    u_all = np.vstack([np.eye(N), z["U"].reshape(-1, N)])
    mv = dm.evaluate_dfthc_vectors(u_all, z["W"], Wc, S, float(z["H1_I"]) - 0.5 * np.trace(S), ref_data, energy_upper=ref.UPPER_ENERGY)
    Xc = dm.reconstruct_x(z["U"], z["W"])[0]
    e2_pair_check = error2_pair(Xc)
    ctrl = {"public": "Gluzdov v4 thc_femoco_thc_r5.npz R=1 B=496 C=384", "error_2_mHa_decoded_words_official_evaluator": 1e3 * e2_words,
            "error_2_mHa_stored_float_U_my_official_arithmetic": 1e3 * e2_float_official,
            "error_2_mHa_stored_float_U_official_evaluate_dfthc_vectors": 1e3 * mv["error_2"], "error_2_mHa_pair_space_fast_path": 1e3 * e2_pair_check,
            "expected_mHa": 19.99, "reproduced_within_0.01mHa": bool(abs(1e3 * e2_words - 19.99) < 0.01),
            "note_float_vs_words": "the verifier scores angle-word-decoded (quantized) vectors; the float U path is the unquantized factorization",
            "offline_full_metrics_words": ev["metrics"]}
    res["step5_control"] = ctrl
    wall["control_s"] = time.time() - t0
    print("control:", {k: v for k, v in ctrl.items() if k.startswith("error_2")}, flush=True)
    assert abs(1e3 * e2_words - 19.99) < 0.05, "control failed to reproduce 19.99 mHa; aborting before trusting any other number"
    assert abs(e2_float_official - mv["error_2"]) < 1e-9 and abs(e2_pair_check - e2_float_official) < 1e-7, "evaluator cross-check failed"

    # ---------------- step 4: one object, greedy growth ----------------
    t0 = time.time()
    K = 384
    Xs, lam_k = facs[K]
    u = [jd[K][:, b] for b in range(N)]  # joint basis columns (B=76)
    U = np.array(u)

    def fit(Ub):
        Gm = (Ub @ Ub.T) ** 2
        rhs = np.einsum("bp,kpq,bq->kb", Ub, Xs, Ub)
        try:
            w = solve(Gm + 1e-13 * np.eye(len(Ub)), rhs.T, assume_a="pos")
        except Exception:
            w = np.linalg.lstsq(Gm, rhs.T, rcond=None)[0]
        return w.T  # (K,B)

    def recon(Ub, w):
        return np.einsum("kb,bp,bq->kpq", w, Ub, Ub)

    curve = []
    best_B_20 = None
    B_target = max(B_LIST)
    while True:
        B = len(U)
        wts = fit(U)
        Xfit = recon(U, wts)
        e2p = error2_pair(Xfit)
        row = {"B": B, "error_2_mHa_pair_space": 1e3 * e2p, "factor_fit_rel_residual": float(np.linalg.norm(Xs - Xfit) / np.linalg.norm(Xs))}
        if B in B_LIST:
            wo = wts.T[None]  # (R=1,B,C=K)
            row["error_2_mHa_official_arithmetic"] = 1e3 * error2_official(U[None], wo)
            row["woff_note"] = "error_2 does not depend on W^(rho c) / H2_I offsets; they only enter error_1, Lambda, E_gap"
        curve.append(row)
        if best_B_20 is None and e2p <= 0.020:
            best_B_20 = B
        if B >= B_target:
            break
        R_ = Xs - Xfit
        Mres = np.einsum("kpq,kqr->pr", R_, R_)  # sum_k R_k^2
        ev_, evec = np.linalg.eigh(Mres)
        newu = evec[:, -1]
        U = np.vstack([U, newu])
    wall["step4_s"] = time.time() - t0
    res["step4_error2_vs_B"] = {
        "construction": ("K=384 leading eigen-factors X_k (C=384, R=1). B=76: u_b = Jacobi joint basis columns, w_kb = u_b^T X_k u_b. Greedy growth: append the top "
                         "eigenvector of sum_k R_k^2 (R_k = X_k - sum_b w_kb u_b u_b^T) as a new direction, refit all w by least squares in span{u_b u_b^T} "
                         "(shared Gram (u_b.u_c)^2, per-k solve). error_2 = official arithmetic on the full N^4 tensor."),
        "B_values_tried_for_official_check": B_LIST, "all_B_scanned": f"76..{B_target} step 1 via pair-space fast path",
        "table": [r for r in curve if r["B"] in B_LIST], "smallest_B_with_error2_le_20mHa": best_B_20,
        "min_error_2_mHa_over_scan": min(r["error_2_mHa_pair_space"] for r in curve),
        "truncation_floor_K384_mHa": floor_mHa(384),
        "full_scan": [{"B": r["B"], "error_2_mHa": r["error_2_mHa_pair_space"]} for r in curve],
        "max_official_vs_pair_discrepancy_mHa": max(abs(r["error_2_mHa_official_arithmetic"] - r["error_2_mHa_pair_space"]) for r in curve if "error_2_mHa_official_arithmetic" in r),
        "offsets": "W^(rho c) = H2_I - sum_b w not needed for error_2 (verifier error_2 depends on X only); set free, unevaluated here; error_1/Lambda not computed."}

    wall["total_s"] = time.time() - t_start
    res["wall_seconds"] = wall
    (out_dir / "shared_basis_diagnostic.json").write_text(json.dumps(res, indent=1))
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.semilogy([r["B"] for r in curve], [r["error_2_mHa_pair_space"] for r in curve], label="greedy shared dictionary (K=384)")
        ax.axhline(20, color="r", ls="--", label="20 mHa")
        ax.axhline(1e3 * e2_words, color="g", ls=":", label="public B=496 (19.99)")
        ax.axhline(floor_mHa(384), color="gray", ls="-.", label="K=384 Eckart-Young floor")
        ax.set_xlabel("B"); ax.set_ylabel("error_2 (mHa)"); ax.legend(); fig.tight_layout()
        fig.savefig(out_dir / "error2_vs_B.png", dpi=110)
    except Exception as exc:  # optional
        print("plot skipped:", exc)
    print(json.dumps({"step1": res["step1_spectrum"]["rank_floor_min_rank"], "table": res["step4_error2_vs_B"]["table"], "B20": best_B_20, "wall": wall}, indent=1))


if __name__ == "__main__":
    main()
