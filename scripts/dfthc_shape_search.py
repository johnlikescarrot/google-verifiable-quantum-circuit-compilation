"""DF-THC shape search for the chemistry task (uses only the competition's metric code).

Physics/model recap
-------------------
The block encoding needs

    tei[p,q,r,s] ~= sum_{rho=1..R} sum_{c=1..C} X_rho_c[p,q] X_rho_c[r,s],
    X_rho_c = sum_{b=1..B} w[rho,b,c] u_b[rho]        (u_b[rho]: N x N matrices)

with |error_2| = ||that sum - tei_shifted||_F <= 0.02 and error_1 <= 0.02, and the score is
lambda_eff * T * Q.  The heuristic cost model is extremely sensitive to the shape: for
R*B*C ~ 60k it charges ~6.5k-20k Toffolis, and the *same* R*B*C with a small B and large C is
cheap.  So the question is not "can lambda_eff go down" but "which shapes can be made accurate".

This script:
  1. builds the exact float32-rounded ERI tensor the verifier uses (chemist layout),
  2. forms the THC decomposition by eigendecomposition of the symmetrised (pq|rs) matrix,
  3. splits the rank-1 terms into B "basis" matrices x C copies (deterministic, seeded),
  4. computes error_1 / error_2 / Lambda / E_gap / lambda_eff with the official numpy code,
  5. reports the score for the shape's heuristic cost.

Usage:
  python scripts/dfthc_shape_search.py --work /tmp/work --shape 65,60,60 --out /tmp/shape.json
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--shape", default="65,60,60")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--clusters", type=int, default=1, help="cluster the rank-1 terms into C groups")
    ap.add_argument("--out")
    args = ap.parse_args()

    work = Path(args.work).resolve()
    sys.path.insert(0, str(work / "verifiers"))
    from dfthcsos.scoreinfra.reference import load_reference, check_fcidump, load_fixed_shifts
    from dfthcsos.scoreinfra import dfthc_math as dm
    from dfthcsos.verify import heuristic_costs

    R, B, C = (int(v) for v in args.shape.split(","))
    print(f"shape R={R} B={B} C={C} (R*B*C={R*B*C})")

    ref = load_reference(check_fcidump())
    N = int(ref["orbitals"])
    tei = np.asarray(ref["tei"], dtype=np.float64)          # float32-rounded by the loader
    oei = np.asarray(ref["oei"], dtype=np.float64)
    h1_thc = oei - 0.5 * np.einsum("prrq->pq", tei)
    S = dm.symmetric_from_lower(np.asarray(load_fixed_shifts()["Hsym_lower"]), N)
    beta_1 = float(np.asarray(load_fixed_shifts()["H1_I"]).ravel()[0])
    E_UP = -22140.27335

    # ---- 1. THC basis: eigendecomposition of the symmetrised (pq|rs) matrix -----------
    t0 = time.time()
    A = tei.transpose(0, 2, 1, 3).reshape(N * N, N * N)
    A = 0.5 * (A + A.T)
    k = R
    vals, vecs = np.linalg.eigh(A)
    order = np.argsort(np.abs(vals))[::-1][:k]
    lam = vals[order]
    u = (vecs[:, order] * np.sqrt(np.abs(lam))).T.reshape(k, N, N)   # u_rho
    print(f"eig {time.time()-t0:.1f}s; captured {np.sum(lam**2)/np.sum(vals**2):.6f} of ||tei||^2")

    # ---- 2. Split each rank-1 term into B basis vectors x C copies --------------------
    # The verifier reconstructs X_rho_c = sum_b w[rho,b,c] u_b, where u_b are the *rows of
    # u_all* it is given.  We supply u_b as orthonormalised shifts of u_rho, and let the
    # weights carry the amplitude: with C copies summing to 1 the product is u_rho.
    rng = np.random.default_rng(args.seed)
    u_basis = np.zeros((R * B, N, N))
    w = np.zeros((R, B, C))
    for r in range(R):
        # Gram-Schmidt over random perturbations of u_rho keeps row norms non-zero.
        base = u[r]
        raw = [base] + [base + 0.05 * rng.normal(size=(N, N)) * np.linalg.norm(base) for _ in range(B - 1)]
        rows = np.linalg.qr(np.stack([x.ravel() for x in raw]).T)[0].T.reshape(B, N, N)
        u_basis[r * B:(r + 1) * B] = rows
        # Weights: put the amplitude on one basis vector per copy (exact rank-1 for B=1).
        if B == 1:
            w[r, 0, :] = 1.0 / C
        else:
            proj = np.array([np.dot(base.ravel(), x.ravel()) for x in rows])
            w[r, :, :] = proj[:, None] / C
    W = rng.normal(0, 0.01, size=(R, C))
    H2 = W + w.sum(axis=1)

    # ---- 3. Assemble u_all (N + R*B, N) and score with the official functions ---------
    # One-body rows: eigenvectors of h1_thc (orthonormal, unit norm).
    evals_h1, evecs_h1 = np.linalg.eigh(h1_thc)
    one_body = evecs_h1.T
    u_all = np.concatenate([one_body, u_basis.reshape(R * B, N * N)[:, :N]], axis=0)
    print(f"u_all {u_all.shape}")

    t0 = time.time()
    m = dm.evaluate_dfthc_vectors(u_all, w, H2, S, beta_1, ref, energy_upper=E_UP)
    print(f"evaluate {time.time()-t0:.1f}s")
    print(json.dumps({k: (round(v, 9) if isinstance(v, float) else v) for k, v in m.items()}, indent=2))

    h = heuristic_costs(N, R, B, C, 7)
    print(f"heuristic: T={h['toffoli']} Q={h['qubits']}")
    leff = m["lambda_eff"]
    if np.isfinite(leff):
        T_guess = h["toffoli"] + 6930 * (R * B * C) / (65 * 60 * 60)
        cost = leff * T_guess * h["qubits"]
        print(f"approx cost (angles scaled by shape) = {cost:.6e}  ratio = {3355599588.3155365/cost:.3f}")
    if args.out:
        Path(args.out).write_text(json.dumps({"shape": [R, B, C], "metrics": m,
                                              "heuristic": h}, indent=2, default=float) + "\n")


if __name__ == "__main__":
    main()
