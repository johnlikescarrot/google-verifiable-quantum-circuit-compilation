# Top-10 Kaggle Entries Analysis Report

- **Competition:** `google-verifiable-quantum-circuit-compilation` (`competitionId=161954`)
- **Analyzed (UTC):** `2026-12-08T18:05:09.953942+00:00`
- **Entries Analyzed:** `10`
- **Best Public Claimed Score:** `33.62524`
- **Target Private SOTA Score:** `> 35.60678`
- **Required Product Cost-Ratio Multiplier:** `1.1874x` (**`+18.74%`** combined across `invsqrt`, `dqi`, `dfthcsos`)

---

## 1. Reference Baselines & Official Scoring Model

The competition leaderboard score (higher is better) is the geometric mean of reference-to-submission cost ratios:

$$\text{GM} = \left(\frac{C_{\text{ref, invsqrt}}}{C_{\text{invsqrt}}} \cdot \frac{C_{\text{ref, dqi}}}{C_{\text{dqi}}} \cdot \frac{C_{\text{ref, dfthcsos}}}{C_{\text{dfthcsos}}}\right)^{1/3}$$

| Benchmark | Reference Cost (`REF_COST`) | Cost Formula | Key Acceptance Gates |
|---|---:|---|---|
| `invsqrt` | `2076774.2337` | `Q * (T_CCX + (T_T + n_rot*(0.56*log2(1/eps) + 5.3))/4)` | `x` width=22, scratch clean, tol `<= 2^-24/sqrt(x)`, `eps > 0` |
| `dqi` | `24439463583672.93` | `R(eps_+) * Q^2 * T` | No `Z_POW`, syndrome `S` restored, `eps_+ < 1/16` (`delta=2^-128`) |
| `dfthcsos` | `3355599588.3155` | `lambda_eff * T_total * Q_total` | `max_k Q <= 128`, `error_1, error_2 < 0.020`, `Lambda > 49.0`, `E_gap > 3.914898` |

---

## 2. Top-10 Entries Comparison Matrix

| Rank | Kernel (`owner/slug`) | Claimed Score | Output Status | Votes | Output Files | Candidates (`inv`/`dqi`/`dft`) | Key Techniques |
|---:|---|---:|---|---:|---:|---|---|
| 1 | `evgendvorkin/google-quantum-ai-deep-eda-with-analogies` | 22.00900 | `ok` | 145 | 2 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 2 | `dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction` | 21.37712 | `ok` | 65 | 2 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 3 | `areebbb/qai-trim-the-loader-tune-the-circuit-33-62524` | 33.62524 | `ok` | 102 | 2 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 4 | `alexchilton/33-63-lb-which-circuits-survive-private-salt` | 33.62172 | `ok` | 119 | 1 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 5 | `ozertuu/google-quantum-ai-vqcc-33-62524-sota-apex` | 33.62524 | `ok` | 111 | 20 | 1 / 1 / 2 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 6 | `mzishran/google-quantum-ai-stress-tested-chemistry-refit` | 33.62524 | `ok` | 28 | 2 | 0 / 0 / 0 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 7 | `mizeroluckygall/quantum-circuits-33-62524-guarded-dqi-refit` | 33.62524 | `ok` | 58 | 4 | 0 / 0 / 0 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 8 | `ranjeet258/qcc-final-verified-v31` | 33.62524 | `ok` | 8 | 3 | 0 / 0 / 0 | minimax / LP rotation tuning, gauge rotation / one-norm refit, loader / QROM / tree compression |
| 9 | `ghazarosbarseghyan91/vqcc-eda-errors-ablation-explainability-etc` | 33.29009 | `ok` | 24 | 1 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 10 | `goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62524` | 33.53035 | `ok` | 64 | 2 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |

---

## 3. Unique Candidate Artifacts & Deduplication Summary

### `invsqrt` (1 unique SHA-256 artifact(s))
- `19ac00a3612d...` referenced by: `evgendvorkin/google-quantum-ai-deep-eda-with-analogies`, `dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction`, `areebbb/qai-trim-the-loader-tune-the-circuit-33-62524`, `alexchilton/33-63-lb-which-circuits-survive-private-salt`, `ozertuu/google-quantum-ai-vqcc-33-62524-sota-apex`, `ghazarosbarseghyan91/vqcc-eda-errors-ablation-explainability-etc`, `goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62524`

### `dqi` (1 unique SHA-256 artifact(s))
- `d856de9bbe02...` referenced by: `evgendvorkin/google-quantum-ai-deep-eda-with-analogies`, `dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction`, `areebbb/qai-trim-the-loader-tune-the-circuit-33-62524`, `alexchilton/33-63-lb-which-circuits-survive-private-salt`, `ozertuu/google-quantum-ai-vqcc-33-62524-sota-apex`, `ghazarosbarseghyan91/vqcc-eda-errors-ablation-explainability-etc`, `goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62524`

### `dfthcsos` (3 unique SHA-256 artifact(s))
- `738527f3287c...` referenced by: `evgendvorkin/google-quantum-ai-deep-eda-with-analogies`, `areebbb/qai-trim-the-loader-tune-the-circuit-33-62524`, `ozertuu/google-quantum-ai-vqcc-33-62524-sota-apex`, `ozertuu/google-quantum-ai-vqcc-33-62524-sota-apex`, `goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62524`
- `b34ade9a3f74...` referenced by: `dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction`, `alexchilton/33-63-lb-which-circuits-survive-private-salt`
- `c355cb0963ff...` referenced by: `ghazarosbarseghyan91/vqcc-eda-errors-ablation-explainability-etc`

---

## 4. Per-Entry Technical Breakdown

### #1 — `evgendvorkin/google-quantum-ai-deep-eda-with-analogies`
- **Title:** 🧠 Google Quantum AI | Deep EDA with Analogies
- **Author:** `Дворкин Евгений Владимирович` | **Votes:** `145` | **Output Status:** `ok`
- **Claimed Score:** `22.009` | **Extracted Metrics:** `{"gm_score": 22.009}`
- **Notebook:** `code_cells=16`, `markdown_cells=37`, `log_lines=56`, `output_files=2`
- **Data Sources:** `datasets=1`, `kernels=0`
- **Notebook Headings:** ## <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;bo | ## <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;bo | ## <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;bo | ## <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;bo | # <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;bor | ## <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;bo
- **JSON Receipts/Audits:** `ASTRA_HANDOFF.json`
- **DF-THC Factorization (`downloads/top10/01_evgendvorkin__google-quantum-ai-deep-eda-with-analogies/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=738527f3287c`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #2 — `dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction`
- **Title:** Quantum Circuits 21.37712 | Fused DQI Reproduction
- **Author:** `奶龙` | **Votes:** `65` | **Output Status:** `ok`
- **Claimed Score:** `21.37712` | **Extracted Metrics:** `{"gm_score": 21.37712}`
- **Notebook:** `code_cells=2`, `markdown_cells=2`, `log_lines=25`, `output_files=2`
- **Data Sources:** `datasets=0`, `kernels=1`
- **Notebook Headings:** ## Guarded DQI · reconstruction headroom at 5e-12 Ha
- **JSON Receipts/Audits:** `000-campaign-proof.json`
- **DF-THC Factorization (`downloads/top10/02_dennis6886__quantum-circuits-21-37712-fused-dqi-reproduction/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=b34ade9a3f74`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #3 — `areebbb/qai-trim-the-loader-tune-the-circuit-33-62524`
- **Title:** QAI | Trim the Loader, Tune the Circuit | 33.62524
- **Author:** `Areeb Ali` | **Votes:** `102` | **Output Status:** `ok`
- **Claimed Score:** `33.62524` | **Extracted Metrics:** `{"gm_score": 33.62524}`
- **Notebook:** `code_cells=4`, `markdown_cells=6`, `log_lines=25`, `output_files=2`
- **Data Sources:** `datasets=5`, `kernels=21`
- **Notebook Headings:** # Trim the loader, tune the circuit | ## Audit the archive first | ## Validate the chemistry on the exact archive | ## Error analysis and portfolio selection | ## Conclusions and fresh-run instructions | ## Credits and references
- **JSON Receipts/Audits:** `dqi-verification.json`
- **DF-THC Factorization (`downloads/top10/03_areebbb__qai-trim-the-loader-tune-the-circuit-33-62524/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=738527f3287c`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #4 — `alexchilton/33-63-lb-which-circuits-survive-private-salt`
- **Title:** 33.63 LB | Which Circuits Survive Private Salt?
- **Author:** `alex chilton` | **Votes:** `119` | **Output Status:** `ok`
- **Claimed Score:** `33.62172` | **Extracted Metrics:** `{"gm_score": 33.62172}`
- **Notebook:** `code_cells=4`, `markdown_cells=6`, `log_lines=1`, `output_files=1`
- **Data Sources:** `datasets=5`, `kernels=44`
- **Notebook Headings:** # 33.63 LB | Which Circuits Survive Private Salt? | ## Where we are | ## Board score by notebook version | ## The portfolio this notebook submits | ## Which circuits survive another salt | ## Credits
- **DF-THC Factorization (`downloads/top10/04_alexchilton__33-63-lb-which-circuits-survive-private-salt/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=b34ade9a3f74`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #5 — `ozertuu/google-quantum-ai-vqcc-33-62524-sota-apex`
- **Title:** Google Quantum AI VQCC 33.62524 SOTA Apex
- **Author:** `Ertuğrul Özer` | **Votes:** `111` | **Output Status:** `ok`
- **Claimed Score:** `33.62524` | **Extracted Metrics:** `{"gm_score": 33.62524}`
- **Notebook:** `code_cells=5`, `markdown_cells=2`, `log_lines=75`, `output_files=20`
- **Data Sources:** `datasets=1`, `kernels=0`
- **Notebook Headings:** # Google Quantum AI VQCC 33.62524 SOTA Apex | ### Portfolio Summary (Public LB: **33.62524**) | ### Progression Milestones | ### Credits & Acknowledgments
- **DF-THC Factorization (`downloads/top10/05_ozertuu__google-quantum-ai-vqcc-33-62524-sota-apex/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=738527f3287c`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`
- **DF-THC Factorization (`downloads/top10/05_ozertuu__google-quantum-ai-vqcc-33-62524-sota-apex/output/submission/dfthcsos`):** `angles=15`, `npz_sha256=738527f3287c`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #6 — `mzishran/google-quantum-ai-stress-tested-chemistry-refit`
- **Title:** Google Quantum AI | Stress-Tested Chemistry Refit
- **Author:** `Mirza Ishran` | **Votes:** `28` | **Output Status:** `ok`
- **Claimed Score:** `33.62524` | **Extracted Metrics:** `{"gm_score": 33.62524}`
- **Notebook:** `code_cells=5`, `markdown_cells=5`, `log_lines=41`, `output_files=2`
- **Data Sources:** `datasets=0`, `kernels=1`
- **Notebook Headings:** # Google Quantum AI | Stress-Tested Chemistry Refit | ## Hypotheses and tests | ## Trial results | ## Submission checks | ## Credits & References
- **JSON Receipts/Audits:** `verification.json`

### #7 — `mizeroluckygall/quantum-circuits-33-62524-guarded-dqi-refit`
- **Title:** Quantum Circuits | 33.62524 Guarded DQI + Refit
- **Author:** `Mizero Lucky Gall` | **Votes:** `58` | **Output Status:** `ok`
- **Claimed Score:** `33.62524` | **Extracted Metrics:** `{"gm_score": 33.62524}`
- **Notebook:** `code_cells=4`, `markdown_cells=7`, `log_lines=57`, `output_files=4`
- **Data Sources:** `datasets=0`, `kernels=1`
- **Notebook Headings:** # Quantum Circuits | 33.62524 Guarded DQI + Refit | ## Licence and credit | ## Background: what gets scored | ## Improvement 1: the guarded DQI (kalidenaiarys) | ## Improvement 2: the chemistry refit to fixed margins (dennis6886) | ## What score to expect
- **JSON Receipts/Audits:** `000-campaign-proof.json`

### #8 — `ranjeet258/qcc-final-verified-v31`
- **Title:** QCC Final Verified V31
- **Author:** `RanJeet Gupta` | **Votes:** `8` | **Output Status:** `ok`
- **Claimed Score:** `33.62524` | **Extracted Metrics:** `{"gm_score": 33.62524}`
- **Notebook:** `code_cells=5`, `markdown_cells=5`, `log_lines=85`, `output_files=3`
- **Data Sources:** `datasets=0`, `kernels=1`
- **Notebook Headings:** # QCC Final Verified V31 | ## Reproduce the scored reference | ## Exhaustive phase fit | ## Verify and export
- **JSON Receipts/Audits:** `verification.json`

### #9 — `ghazarosbarseghyan91/vqcc-eda-errors-ablation-explainability-etc`
- **Title:** VQCC EDA, errors, ablation, explainability, etc
- **Author:** `Ghazaros Barseghyan` | **Votes:** `24` | **Output Status:** `ok`
- **Claimed Score:** `33.29009` | **Extracted Metrics:** `{"gm_score": 33.29009}`
- **Notebook:** `code_cells=20`, `markdown_cells=23`, `log_lines=410`, `output_files=1`
- **Data Sources:** `datasets=1`, `kernels=3`
- **Notebook Headings:** # VQCC 33.62521: EDA, hypotheses, error analysis, ablation, drift and explainability | ## 1. Score anatomy | ### 1.1 Leaderboard drift | ## 2. EDA | ### 2.1 The circuits | ### 2.2 The chemistry word table
- **DF-THC Factorization (`downloads/top10/09_ghazarosbarseghyan91__vqcc-eda-errors-ablation-explainability-etc/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=c355cb0963ff`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #10 — `goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62524`
- **Title:** QCC | Past the One-Norm Kink | LB 33.62524
- **Author:** `goodpjw2008` | **Votes:** `64` | **Output Status:** `ok`
- **Claimed Score:** `33.530348` | **Extracted Metrics:** `{"gm_score": 33.530348}`
- **Notebook:** `code_cells=6`, `markdown_cells=7`, `log_lines=78`, `output_files=2`
- **Data Sources:** `datasets=2`, `kernels=0`
- **Notebook Headings:** # QCC | Past the One-Norm Kink | LB 33.62524 | ## 1. The leading public notebooks, member by member | ## 2. What one unit of each lever is worth | ## 3. Our improvement: a refit that smooths the one-norm | ## 4. Reproduction: the 18 files, the official verifiers, `submission.zip` | ## 5. The refit, runnable
- **JSON Receipts/Audits:** `receipt.json`
- **DF-THC Factorization (`downloads/top10/10_goodpjw2008__qcc-past-the-one-norm-kink-lb-33-62524/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=738527f3287c`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

---

## 5. Bottlenecks, Private-Salt Risk & Optimization Strategy (`> 35.60678`)

### 5.1 Benchmark Bottlenecks
1. **`invsqrt` (Benchmark I):** Current public frontier sits near `~60,128` (`Q=37`, ratio `~34.54`).
   - Cost scales linearly in `Q` and rotation-synthesis overhead `n_rot * (0.56 * log2(1/eps) + 5.3) / 4`.
   - **Lever:** Minimax LP rotation angle re-tuning to maximize `min_margin` (`eps`), dead-control / redundant-gate elimination, and qubit compaction (`Q < 37`).
2. **`dqi` (Benchmark II):** Current public frontier sits near `~305.0e9` (`Q=900`, `T~316k`, ratio `~80.12`).
   - **Crucial quadratic scaling (`R(eps_+) * Q^2 * T`):** `840` syndrome qubits leave `60` ancillas (`Q=900`). Reducing `Q` by wire reuse / ancilla compaction yields quadratic cost reduction `(Q_new / 900)^2`, while preserving `0` failed shots across private salts (`R(0)` minimum).
3. **`dfthcsos` (Benchmark III):** Current public frontier sits near `~244.3e6` (`Q=405`, `T=13,108`, `lambda_eff=46.86`, ratio `~13.74`).
   - **Weakest link & highest leverage:** Ratio is only `13.74` vs `34.54` (`invsqrt`) and `80.12` (`dqi`).
   - **Lever:** Jointly optimize DF-THC tensor weights / Gram-preserving gauge rotation (`U`, `W`, `H1_I`, `H2_I`, `Hsym_lower`) to lower `lambda_eff` (one-norm) while compressing the `ANGLE_k` QROM/tree loader `T_total` and `Q_total` (`max_k Q <= 128`).

### 5.2 Private-Salt Fragility & Safety Margins
- The Kaggle evaluation backend injects an unknown private `--salt` affecting randomized `HMR`/`R` checks and DQI shot draws.
- Notebooks running right at `error_1 ~ 0.019999` or `Lambda ~ 49.00001` risk silent `0` score on private salts.
- **Mandatory Gate for M2/M3:** Every candidate portfolio must pass `[""] + ["private-1", "private-2", "private-3"]` with strict safety margins:
  - `error_1 <= 0.019995` and `error_2 <= 0.019995` (strictly below `0.020` Ha)
  - `E_gap >= 3.914900` Ha (strictly above `3.914898` Ha)
  - `Lambda >= 49.0001` (strictly above `49.0`)
  - `dqi` `0` failed shots across all tested salts; together with the other task costs this must yield `worst_salt_gm_score > 35.60678`.
