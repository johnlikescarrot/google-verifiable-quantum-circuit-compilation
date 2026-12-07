# Public frontier map — anatomy of 33.62521 and the gap to 35.49916 (2026-12-07)

Read 2026-12-07 from the public notebooks (goodpjw2008 *QCC | Past the One-Norm Kink | LB
33.62521*, v8; maoxin123 *QCC 33.625 | 3,224-CCX Chemistry Loader*; the RezOps briefings and
discussion 764874), cross-checked against `analysis/ANALYSIS_REPORT.md` §3 deduplication
(SHA-256s of the top-10 harvest) and the official cost formulas in
`analysis/METRIC_INTERNALS_2026-12-07.md`.

## 1. The 18 files of the public SOTA (33.62521, goodpjw2008 v8, 6 Dec)

| Member | Provenance (Apache-2.0 lineage) | Identifier | Notes |
| :--- | :--- | :--- | :--- |
| `invsqrt.kmb` | Aaron Flouro's bundle (builds on Elias T.-H. Shieh) | `19ac00a3…` | Q = 36, 1,433 CCX, 33 rotations; cost 60,127.79; unique across all top-10 |
| `dqi.kmb` | Konrad's (The Loose Goose), on Tony Li's decoder + Syed Asad Ali's generator | `0af13d33…` (= `3fb3bafb` with one commuting-CX pair swapped, 8 bytes) | Q = 900 (840 syndrome + 60 ancilla), T = 316,116; cost 3.050e11; **byte re-draw of the same circuit** |
| `dfthcsos/` loaders ×15 | maoxin123's loader 11 | `f4c95d1e…` | 3,224 static CCX total, **238 mean Toffoli/pass** (one fewer than the previous 239; T_total 12,872 → 12,870) |
| `dfthcsos/submission.npz` weights | goodpjw2008 v6-v8 (smoothed one-norm + OWL-QN refit chain) | λ_eff **46.861527858** | 51,840 continuous parameters `W (9,127,45)`, `H2_I (9,45)`; 11k exact zeros |
| `dfthcsos/submission.npz` words/tree | Aaron Flouro's table (fixed across the whole community) | `angle_words (1219, 75)`, `tree_edges (75, 2)`, `U (9,127,76)` | the λ_eff plateau below is a property of **this word table** |

Chemistry cost of that set: **244,258,684.73** = 46.861527858 × 12,870 × 405.

## 2. The λ_eff refit lineage (same angle words, weight sets only)

| Weights | λ_eff | Chemistry cost |
| :--- | ---: | ---: |
| Aaron Flouro's own | 46.86564440 | 244,277,1xx |
| manwithacat HW-32 | 46.86271507 | 244,302,381 (jinusun slack-tightened: 46.862628693) |
| goodpjw2008 v50 | 46.86398286 | — |
| prvsiyan `e7e71e75` (OWL-QN, 11,253 exact zeros) | 46.86153273 | 244,296,668 |
| goodpjw2008 v4–v8 | **46.86152786** | **244,258,684.73** (with loader 11) |
| maoxin123 `f39f4d3b` (10⁻⁶ safety margin) | 46.86158679 | 244,258,991.93 (= **our current build**) |
| table `2324e5f4` (5 leading notebooks, 5·10⁻⁷ margins) | 46.86154756 | 244,258,787.43 |

The community ground λ_eff by **9 ppm** over 14 refit generations (continuation past one-norm
kinks, eigenvalue-at-zero equality moves, exact Givens gauge sweeps, OWL-QN on the exact
one-norm, zero-kick tests). The best 10⁻⁶-margin point (maoxin123, **our build**) is 5.9e-5
λ_eff above the 4·10⁻¹¹-margin optimum — worth **4·10⁻⁷ GM**. The weight-refit lever is
**exhausted**; the remaining spread between the leading notebooks is DQI draw luck (±3e-5).

## 3. Board anatomy (6 Dec → 7 Dec)

| Set | invsqrt | DQI | chemistry | Public LB |
| :--- | :--- | :--- | :--- | ---: |
| goodpjw2008 v8 (loader 11 + v6 weights) | `19ac00a3` | `0af13d33` | 244,258,684.73 | **33.62521** |
| kozykappa / areebbb / ozertuu / dennis6886 / mos3santos | `19ac00a3` | `0af13d33` | 244,258,787 (table `2324e5f4`) | 33.62520 |
| **our submission `59482755`** | `19ac00a3` | `0af13d33` | 244,258,991.93 (maoxin123 table) | **33.62520** |
| maoxin123's own set | `19ac00a3` | `3fb3bafb` | 244,258,991.93 | 33.62516 |
| goodpjw2008 v7 / copies | `19ac00a3` | `0af13d33` | 244,296,642 (T 12,872) | 33.62347 |

We are **within 1e-5 GM of the public frontier**; the differences left are (a) 2 loader
Toffolis (4·10⁻⁷ GM), (b) the 5.9e-5 λ_eff margin spend (4·10⁻⁷ GM), (c) DQI draw noise.

## 4. What the record (35.49916) requires — and why recombination cannot reach it

`GM 35.49916 = (r_inv · r_dqi · r_dft)^(1/3)` needs a **+17.66 % cost-ratio product** over the
plateau (34.5393 · 80.1294 · 13.7378). Every public artifact is deduplicated to **one** invsqrt,
**one** dqi and **two** dfthcsos families (±0.002 GM). Top-3 teams (35.49916 / 35.43960 /
35.03188) therefore run **structurally different circuits** that no public notebook, dataset or
briefing has disclosed in six weeks of daily public progress. Ranked structural levers (from
`analysis/GAP_TO_RECORD_2026-12-07.md` §5, arithmetic verified against the closed-form model):

| # | Lever | Mechanism | Best-case GM |
| ---: | :--- | :--- | ---: |
| 1 | invsqrt qubit compaction `Q: 36 → 23` | zero/one-ancilla phase synthesis (x + 1 phase qubit only) | **+18.3 %** |
| 2 | dqi ancilla elimination `Q: 900 → 840` | cost `R·Q²·T` is quadratic in qubits; in-place MBUC decoder | **+4.6 %** |
| 3 | dfthcsos new factorization family | break the 46.86 one-norm plateau of the *current word table* (new `U`/words at the same gates), or a cheaper XOR-oracle loader family | **+5.5 %** |
| 4 | invsqrt rotation-precision relaxation | bounded (~0.5 %), mostly consumed | +0.5 % |

Any two of (1)–(3) in measure would cross the record; none is reachable by re-fitting,
re-packaging or re-drawing the public files. Round-6 verification of (3): the whole public
lineage optimises weights **on one fixed word table**; a fresh `(U, words)` factorization
search at the frontier shape `(9,127,45)` (or `(R,B,C)` grid, comparing the full
`λ_eff · T(R,B,C,brot) · Q(R,B,C,brot)` product) is the only publicly unexplored dfthcsos
search direction and is what `vqcc.optimizers.dfthcsos_opt` executes inside the build.

## 5. Practical conclusion for this repository

1. Keep the pipeline at the frontier: loader 11 (`238` Toffoli/pass) + a ≥10⁻⁶-margin table
   (maoxin123 `f39f4d3b` or `2324e5f4`) is the **sensible submission**, not the 4·10⁻¹¹-margin
   v8 weights (BLAS-drift risk on the scoring image vs 4·10⁻⁷ GM).
2. Submit any strict worst-salt improvement (the monotonic guard implements this).
3. The record requires a structural discovery. The cheapest well-defined search with real
   upside is the dfthcsos shape/refactorization grid (lever 3) run inside
   `build_and_optimize`; the deepest upside is the invsqrt zero-ancilla synthesis (lever 1),
   a research project, not a patch.
