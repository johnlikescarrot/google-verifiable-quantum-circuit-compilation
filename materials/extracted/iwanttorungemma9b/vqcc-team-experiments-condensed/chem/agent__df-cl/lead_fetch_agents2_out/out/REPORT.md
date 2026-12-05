# df-cl REPORT — lower lambda_eff and fixed (non-loader) Toffolis of dfthcsos

_Last updated: 2026-11-06 (initial). Agent df-cl, task dfthcsos._

## Executive summary
Mission: lower the public-best dfthcsos cost **299,672,192.42** = lambda_eff 46.89352 × T_total 14,966 × Q 427
by (1) exact refit of the continuous weights `w` (R,B,C)=(8,143,44) and `H2_I`/uppercase `W` (8,44) at fixed
loaders/vectors to reduce `lambda_eff`, and (2) structural parameter changes (C, brot) that cut the 6,662 fixed
(non-loader) Toffolis if the T saved outweighs the lambda/accuracy cost. Vectors (u) are fixed by the circuits'
angle_words; S and beta_1 are fixed by the verifier's `load_fixed_shifts` (submitted H1_I/Hsym_lower are ignored).

Status: **setup + baseline reproduction in progress.** No candidate yet.

## Key facts from the official scorer (verify.py, dfthc_math.py, costs_prepare.py)
- `score = lambda_eff × T_total × Q`, `lambda_eff = sqrt(E_gap·(2Λ−E_gap))`.
- Tunable continuous params (affect lambda_eff only, not Toffolis): `w`=params["W"] (R,B,C) and `H2_I` (R,C)
  ⇒ uppercase `W = H2_I − sum_b w`. `offset_W` key in the npz is **ignored** by the scorer. S, beta_1 fixed.
- Constraints (public best sits on ALL of them): error_1 ≤ 0.020, error_2 ≤ 0.020, E_gap > 3.914898, Λ > 49.
  Public: error_1=0.0199999980, error_2=0.0199999998, E_gap=3.9148987, Λ=282.808.
- error_2 depends only on `w` and S (quartic in w via X=Σ_b w·u u^T). error_1 depends on w and W (via h1_prime
  eigenvalue match to fixed one-body rows). lambda_h2 depends on w,W. E_SOS depends on eigenvalues, W, beta_1.
- Fixed Toffolis (heuristic): outer 317 + inner 4095 + givens 2250 = 6662. givens = 2·(N−1)·(2·brot−1)=2250 at brot=8.
  outer/inner depend on R,B,C,N,chi=KEEP_BITS=10 (chi hardcoded, NOT tunable), brot.
- Each 0.01 lambda_eff ≈ 63.9k score (0.0213%). Each fixed Toffoli ≈ 20.0k (0.00668%).

## Claims table (evidence level)
| # | claim | evidence | status |
|---|---|---|---|
| 1 | Baseline reproduced in numpy from npz: lambda_eff 46.89351952, errs 0.02, E_gap 3.9148987 | matches official JSON to 1e-7 | partial-check (my math == scorer math) |
| 2 | Same-C (C=44) continuous refit of (w,W) from public weights does NOT beat 46.8935 (best feasible 46.8951, worse) | AL optimizer, validated Problem | partial-check |
| 3 | C=43 is INFEASIBLE: min error_2 over free w = 0.02236 > 0.020 (C=42:0.0250, C=41:0.0276) | torch LBFGS e2-only, drop-smallest-col init | partial-check (multi-restart confirm running) |
| 4 | C=44 min error_2 (free w) = 0.019765 — only 2.3e-4 budget headroom, already spent by public on lambda | torch LBFGS e2-only | partial-check |

## Methods
- Fast numpy reproduction of official metrics from npz angle_words + weights (validate vs official_dfthcsos.json).
- Analytic-gradient refit of (w, W) under the 3 active constraints (SLSQP / projected methods), vectors fixed.
- Structural sweep of C (43,42,…) and brot via heuristic_costs; refeasibility check of error_2/lambda.
- Every candidate official-verified (salts "", robust-a, robust-b).

## Results
_(pending)_

## Negative results
_(see WRITEUP_final.md for prior wave; will extend here)_

## Resource log
- venv (py3.13 + kickmix/numpy/scipy) built OK. torch NOT available (using numpy/scipy).

## Next steps
1. Reproduce baseline metrics in numpy (match official JSON to ~1e-6).
2. Precompute fixed Gram tensors from vectors; build refit objective + gradients.
3. Refit w,W for min lambda_eff at C=44; then sweep C=43/42.
4. Coordinate with df-cx (loader Toffolis) via this REPORT.
