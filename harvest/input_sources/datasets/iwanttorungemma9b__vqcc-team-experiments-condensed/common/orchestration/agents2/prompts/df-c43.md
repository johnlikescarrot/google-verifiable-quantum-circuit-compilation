## Mission df-c43 (task dfthcsos): make C = 43 (or 42) feasible by re-optimizing the vectors, then rebuild loaders
Public best: /home/user/work/bundle/public_best/dfthcsos/ (299,672,192.42 = λ_eff 46.89352 × T 14,966 × Q 427; R,B,C = 8,143,44;
loaders 4152). Exact cost model: C 44→43 lowers the fixed state-prep Toffolis 6662→6584 (score ×0.9948, −1.56 M), C 42 → ×0.9895,
with loaders, Q and brot unchanged. Measured walls (lead + a previous agent, read bundle/LEAD_NOTES.md and bundle/prev_df-cl/):
at the public (fixed) vectors min error_2 over all w is 0.019745 at C=44 but 0.02129–0.02236 at C=43 (> 0.020 gate), and a same-C
weight refit cannot beat λ 46.8935. So C=43 needs CHANGED VECTORS (angle words, 8-bit, Givens tree): find word changes / a vector
re-optimization (joint over continuous Givens angles + w, then quantize to brot = 8 with lattice-aware/progressive rounding) that brings
min error_2 at C=43 below 0.020 with enough slack for λ_eff ≤ ~47.13 (break-even vs −0.52 % fixed T), THEN rebuild the 15 angle loaders
for the new words at ≤ the public cost (each extra loader Toffoli costs 0.0134 %; break-even ≈ +39 loader Toffolis in total).
Tools: our wave-1 refit/precompute/e2_min scripts (bundle/lead_scripts/), the public pipeline sources in
bundle/dqi_release_source/datasets/qcc-syed-c44-own-five-helper-compiler-v1/ (Syed's loader compiler: rebuild.py, emitter.py,
canonical.npz, factor.npz, plans/) and qcc-c39-somejoint30-compiled-v1/, marculera's public DF-THC pipeline (Kaggle notebooks/datasets
by marculera / manwithacat dfthc_refit), bundle/ours/ (our own loader planner + exact checker). First estimate feasibility cheaply
(how much error_2 a few hundred word changes can buy, priced by our wave-1 soft-word method: error_2 shadow price ≈ 1,892 score units per
µHa), report it, then build. Exhaustively check every rebuilt loader and official-verify (salts "", robust-a, robust-b).
Another agent (df-cx) cuts loader Toffolis of the public candidate by word changes — coordinate through REPORT.md.
