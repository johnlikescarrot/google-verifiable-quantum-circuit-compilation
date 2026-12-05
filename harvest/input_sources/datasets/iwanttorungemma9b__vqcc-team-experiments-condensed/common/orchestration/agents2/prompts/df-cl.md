## Mission df-cl (task dfthcsos): lower lambda_eff and the fixed (non-loader) Toffolis of the public best candidate
Public best: /home/user/work/bundle/public_best/dfthcsos/ (299,672,192.42 = lambda_eff 46.89352 × T_total 14,966 × Q 427;
T_total = 2 × 4152 (angle loaders) + 6,662 (outer state prep 317 + inner state prep 4,095 + Givens 2,250); see
reports/official_dfthcsos.json `resources`/`metrics`: error_1 and error_2 both at the 20 mHa limit, E_gap 3.91490 vs required
> 3.914898). Read the official scorer (/home/user/quantum-competition/verifiers/dfthcsos/verify.py, SCORING_README.md,
scoreinfra/costs_prepare.py, dfthc_math.py) to get the exact dependence of every cost term on the submission (W rank — public uses
44 columns vs our 45, which already cut the fixed part from 6,741 to 6,662 —, brot, keep_bits, offset_W, H2_I, angle words).
Levers: (1) exact KKT/LP/QP refit of W, H2_I, offset_W (and allowed scalars) to reduce lambda_eff at fixed loaders — every 0.01 of
lambda_eff = 0.0213 % ≈ 63.9 k; (2) structural parameters: rank 43 or lower, other brot/keep_bits, if the fixed T saved outweighs
the lambda/accuracy cost (each fixed Toffoli = 0.00668 % ≈ 20.0 k); (3) word (angle_words) changes that lower lambda without
changing loader Toffoli counts (loaders depend on words: words in batch k affect loaders k and k+1 — any changed loader must be
re-built and exhaustively checked). Tools from our previous wave are in bundle/ours/prev_codex_bundle.tgz (refit scripts, exact
loader checker) and bundle/ours/WRITEUP_final.md. Another agent (df-cx) cuts loader Toffolis via word changes — coordinate through
REPORT.md. Official-verify every candidate (salts "", robust-a, robust-b).
