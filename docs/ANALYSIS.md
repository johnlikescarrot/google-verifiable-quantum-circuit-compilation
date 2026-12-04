# VQCC In-Depth Analysis (2026-12-04)

## Score model
`Score = geomean_b(baseline_cost_b / cost_b)`, 3 benchmarks. Reference submission scores 1.0.

| Benchmark | Cost | Reference (baseline) |
|---|---|---|
| invsqrt | Q·C, C = Toffolis + T/4 | Q=260, C≈7988 → ~2.077e6 |
| dqi | R(ε+)·Q²·T, R(ε)=ln2/−ln(½+2√ε) | Q=1893, T≈5.73e6 → ~2.05e13 |
| dfthcsos | λ_eff·T·Q, λ_eff=E_gap(2Λ−E_gap) | Q=730, T≈93k |

## Leaderboard (public)
- #1 **Entangled Team** (tonylica, jsday96, yeoyunsianggeremie, jackvd, Maciej Sypetkowski): **35.26648** ← target to beat
- #2 Cat with 2 Qubits (syed3000 / Syed Asad Ali et al.): 35.03188
- #3 Z³C¹oherence: 34.38385
- Public NOTEBOOK plateau: **33.62344** (top ~8 notebooks tie; all repack one canonical archive).

## The canonical public-SOTA archive (33.62344)
Source: ozertuu/google-quantum-ai-vqcc-33-62344-sota-apex V106 (scriptVersionId 377907652).
`submission.zip`: 151,341,059 bytes, SHA-256 `9654da5bdfbd885c0e3f1c941094978d4e29a02df697899f792c91b3aa7b0364`,
tag `1204-verified-qcc-01-377907652`. 18 members. Most top-10 notebooks repack it byte-for-byte and re-verify.

Exact per-benchmark verifier costs (from ozertuu SOTA Apex):
| Task | Circuit SHA prefix | Metrics | Cost |
|---|---|---|---|
| invsqrt | `19ac00a3` | Q=37, Teq=1639.42, 200.5M shots | **60,127.79** |
| dqi | `3fb3bafb` | Q=900, T=316,113.35/shot, 0 phase errors | **305,022,958,244.03** |
| dfthcsos | `27ee56ef` (npz) | Q=405, T=12,872, λ_eff=46.8615278719, 15 loaders | **244,296,642.64** |

Implied ratios vs baseline: invsqrt≈34.5, dqi≈67.3, dfthcsos≈16.4 → geomean 33.62. ✓

## Circuit lineage (from mirror third_party/public-frontier-2026-11-29/PINS.md)
- **invsqrt 37Q**: Syed Asad Ali → ThemBones (family-C) → Rithvik Redrouthu (37Q layout) →
  varianceofx/evgendvorkin (T-gate phase folds) → maoxin123 (conditional-S phase fold, −0.5 Toffoli/shot).
  Best public invsqrt ≈ 60,127 (Q37). syed3000 v12 generator builds a Q46 variant (321aff83, ~72k) — WORSE.
- **dqi 900Q**: Syed Asad Ali → Atakan Aldemir/SomeJoint/James Day/ThemBones → **Tony Li/Entangled (4b572141)** →
  goodpjw2008/evgendvorkin/ozertuu (gate rewrites) → konradbhopenottaken (light GF(2^12) additive-FFT selector).
  syed3000 v12 builds Q889 (7cbe8ecf, 384,003 static T; cutoff-17 = 383,771).
- **dfthcsos**: Syed Asad Ali → ThemBones/Almond Labs/rupam2020/Rithvik/boristown/marculera/prvsiyan/maoxin123/
  goodpjw2008 (shorter loaders, dead words, live-word descent v40) → zhuangbility/evgendvorkin/ozertuu/kozykappa/
  Atakan Aldemir (V3 weight refit). Public best npz 27ee56ef (Q405, T12872, λeff46.86).

## Rebuildable portfolios available in the GitHub mirror (maxoubvd/google-quantum-ai)
All Apache-2.0, deterministic generators, CPython 3.13 + competition kickmix.so (SHA c66b3216…).
1. **syed3000 v12** (generators/): invsqrt Q46 (321aff83), dqi Q889 (7cbe8ecf), dfthcsos 15 loaders. Team LB #2 = 35.03.
2. **tonylica 32.85306** (third_party/tonylica-…): `python generate.py all` → full submission.zip.
   dqi 4b572141, invsqrt 68eb8c13, chem 3f95076d. Tony Li is on LB #1 Entangled Team.
3. **public-frontier 33.314** (maoxin123): invsqrt fb9f8e5a (Q37, 60,639), dqi 6f292c66 (Q900), chem 6a16f180.
4. **thembones milestone v2**: set_invsqrt/invsqrt.kmb (c639a045).

## Strategy to exceed 35.26648
**Best-of-breed combination**: the geomean rewards taking the minimum cost per benchmark across portfolios.
- invsqrt: best public 37Q (~60,127) beats syed3000 Q46 (~72k).
- dqi: syed3000 Q889 / tonylica 4b572141 / public Q900 — pick lowest R·Q²·T.
- dfthcsos: public 27ee56ef (2.44e8) vs syed3000 vs tonylica — pick lowest λ_eff·T·Q.
Then refine (dqi extractor cutoff, invsqrt phase folds, chemistry one-norm L-BFGS refit).
Rebuild syed3000 v12 + tonylica on GitHub Actions, score each, combine best, verify, submit.

## Private-split robustness (alexchilton, 85-chunk analysis)
The private board re-runs the official verifiers with a SECRET salt. A circuit that passes at the default
salt can FAIL at another salt; one failed task scores the ENTIRE submission 0. So the deciding question is
"which cheap circuit still passes on another salt", not just "which is cheapest". alexchilton checks each
pick at 8 salts. => My submission must be verified at MULTIPLE salts before submitting (the syed3000/tonylica
generators advertise multi-salt PASS, e.g. dqi "5-salt PASS").

Detailed invsqrt 19ac00a3 lineage (36Q, cost 60,127.7864 default salt): Aaron Flouro "Pushing the limits bundle"
→ Elias T.-H. Shieh deferred phase repair on maoxin123's 36-qubit c52e0b94 → goodpjw2008 edits (bit b1408 written
once, 279 ops/35 Toffolis under it never run; 9 Z_POW under if b2124 repay phase). 1,433.25 Toffolis + 4.5 T/shot,
33 rotations. This is the cheapest public invsqrt; syed3000 v12 Q46 is worse.

## Access constraints
- Kaggle captcha-blocks ALL anonymous GitHub Actions / sandbox HTTP access (scriptcontent, api, pages → reCAPTCHA).
- Only the Arena `fetch_page` tool renders Kaggle; notebook SOURCES captured via it.
- Full binary notebook outputs + competition data + SUBMISSION require Kaggle API credentials
  (KAGGLE_USERNAME / KAGGLE_KEY repo secrets) — currently NOT set. Needed for the final submit step.
- Competition data (kickmix.so, verifiers, sample_submission, FeMoCo) obtained from the public GitHub mirror.
