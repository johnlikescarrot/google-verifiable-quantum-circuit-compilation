# In-depth analysis of the top-10 highest-scoring notebooks

Competition: **Google Quantum AI – Verifiable Quantum Circuit Compilation**
(`google-verifiable-quantum-circuit-compilation`, Kaggle 161954)
URL: https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/code?competitionId=161954&sortBy=scoreDescending&excludeNonAccessedDatasources=true

Leaderboard (public, 2026-12-04):
- #1 **Entangled Team** 35.26648 (135 entries) — private notebooks, not in the public code list
- #2 Cat with 2 Qubits 35.03188
- #3 Z³Coherence 34.38385
- Public-notebook frontier: **33.62344** (many teams, same portfolio)

Score = geometric mean of `baseline_cost / submitted_cost` over the 3 tasks.
Baseline (sample_submission) scores 1.0. Halving every cost scores 2.0.

## The 10 highest-scoring public notebooks (scoreDescending)

All 10 score **33.62344** (or 33.62343/33.62341 in earlier versions) and ship
**the same 18-file portfolio**. They are credited forks / reproductions of
each other, not independent breakthroughs:

| Rank | Notebook | Score | Role |
|---|---|---|---|
| 1 | kozykappa/vqcc-33-62344-where-the-frontier-is-tight | 33.62344 | Credited fork of ozertuu V106; audit + re-draw (submission.zip unchanged) |
| 2 | dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction | 33.62344 | Byte-for-byte repack of ozertuu V106 (151,341,059 bytes) |
| 3 | areebbb/qai-trim-the-loader-tune-the-circuit-33-62344 | 33.62344 | Reproduces goodpjw2008 V4; chemistry refit isolation |
| 4 | alexchilton/33-62-lb-which-circuits-survive-private-salt | 33.62344 | Cheapest verified per task; 8-salt check |
| 5 | ozertuu/google-quantum-ai-vqcc-33-62344-sota-apex | 33.62344 | **Source portfolio** (V106); stages from `ozertuu/quantum-sim-linalg-cache` |
| 6 | mizeroluckygall/quantum-circuits-33-62344-one-norm-kink-refit | 33.62344 | Runnable walkthrough of goodpjw2008 V4 |
| 7 | jinusun/vqcc-lb-33-62344-slack-step-kink-audit | 33.62344 | Slack-step + 5 audits (all null on shipped table) |
| 8 | goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62344 | 33.62344 | **Weight refit** (OWL-QN on exact one-norm) → lambda_eff 46.861527872 |
| 9 | prvsiyan/verifier-guided-quantum-circuit-optimization | 33.62343 | Best-per-task scan with official verifiers |
| 10 | ghazarosbarseghyan91/vqcc-eda-errors-ablation-explainability-etc | 33.62343 | EDA / ablation |

## The 33.62344 portfolio (18 members)

| Task | File | SHA-256 prefix | Q | T / cost | Ratio |
|---|---|---|---|---|---|
| invsqrt | `invsqrt.kmb` | `19ac00a3` | 36–37 | 1433.25 Toffolis/shot, cost **60,127.79** | 34.54 |
| dqi | `dqi.kmb` | `3fb3bafb` | 900 | 316,113 Toffolis, cost **305,022,958,244** | 79.76 |
| chemistry | 15× `angle_k_*.kmb` | `f5edd890…` | 405 total | 12,872 Toffolis, lambda_eff **46.861527872**, cost **244,296,642.64** | 13.74 |

Geometric mean: `(34.5393 × 79.7572 × 13.7358)^(1/3) = 33.62344`.

Provenance (from the notebooks' credits):
- **invsqrt `19ac00a3`**: Aaron Flouro's bundle (`aaronflouro/pushing-the-limits-bundle-apache-2-0`, submission 59261581, 33.62172). Elias T.-H. Shieh's deferred phase repair + second pass on maoxin123's 36-qubit `c52e0b94`, re-implemented from goodpjw2008's published edits, plus Flouro's "Win A" edit. 33 rotations, 4.5 T/shot.
- **dqi `3fb3bafb`**: The Loose Goose's six-anchor selector with goodpjw2008's commuting-CX draw, on Tony Li's decoder. 900 qubits, 5-salt PASS, 0 phase errors on public salt (1–2 failed shots on empty salt → 33.57213 locally vs 33.62342 on board).
- **chemistry**: Aaron Flouro's table (R,B,C = 65,60,60 → C=45 in the newest table) + 15 loaders, refitted by goodpjw2008 (V4/V6) and prvsiyan. Weights `27ee56ef` (51,840 floats). Loaders 199–245 Toffolis each, 3,225 per pass.

## What the audits say (why 33.62 is a plateau)

- **Chemistry loaders**: kozykappa simulated all 15 loaders on all 1,219 addresses forward+reverse: **0 of 3,225 Toffolis removable** (no constant/equal/opposite controls, none never fires). Further gains need whole-loader re-synthesis.
- **Weights**: jinusun's slack-step, gauge sweep, kink-surface descent and zero-activation checks all find **nothing** on `27ee56ef` (stationary to ~4e-11). C=44 is infeasible (best error_2 ≈ 0.02055 > 0.020). Smaller ensembles break the 20 mHa limit.
- **invsqrt**: jinusun bit-packed all 3,133,452 inputs: **0 removable Toffolis**; 48 never-run gates cost 0. Phase-margin audit: 28 inputs tie at minimum margin (33 angles minimax-balanced). Rotation minimax leaves ~0.00014.
- **dqi**: jinusun dynamic liveness: peak stays **900** for 4.3M of 132M ops — no free qubit. prvsiyan: 0 of 403,125 Toffolis locally redundant (Atlas H042/H083/H111, later corrected by Pilny's shared denominator).
- **DQI draw**: The verifier seeds from `SHA-256(circuit_hash + salt)`. Public salt is fixed; private salt is secret. `3fb3bafb` draws 0 failures on the board but 1–2 on empty salt. Re-rolling by byte edits is gambling for the private board.

## Why the code list tops out at 33.62 while the leaderboard is at 35.27

Entangled Team (Maciej Sypetkowski, James Day, Geremie Yeo, Jack, Tony Li) and
Cat with 2 Qubits (Syed Asad Ali et al.) hold private notebooks / submissions
not linked to the public code list. RezOps briefings (manwithacat) track them:
- 2026-12-01: deferred phase repair → invsqrt 60,159; shared denominator for DQI
- 2026-12-02: Entangled Team **35.17**; one more deferred repair → invsqrt 60,146
- 2026-12-03: new chemistry table **−1.9%**; Entangled Team **35.27**

To beat 35.26648 from 33.62344 needs **+4.89%** geometric mean, i.e.
**+15.4% product** `(35.26648/33.62344)^3 = 1.154`. That is ~5% per task on
average, or 15% on one task. See `docs/OPTIMIZATION.md` for the levers.

## Datasets that carry the portfolio

The notebooks stage circuits from public datasets (all Apache-2.0):
- `ozertuu/quantum-sim-linalg-cache` — invsqrt.kmb, dqi.kmb, dfthcsos/
- `aaronflouro/vqcc-33-62172-bundle` — invsqrt, loaders, table
- `goodpjw2008` light MU selector DQI, `manwithacat/vqcc-apache-public-circuits`
- `sohier/verifiable-circuit-compilation-starter-kit` — dfthcsos starter
- Competition data itself: `verifiers/`, `kickmix/`, `sample_submission/`

`scripts/download_top10.py` downloads all of these via the Kaggle API.
