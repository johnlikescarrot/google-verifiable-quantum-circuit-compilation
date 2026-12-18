# Top-10 Kaggle Entries Analysis Report

- **Competition:** `google-verifiable-quantum-circuit-compilation` (`competitionId=161954`)
- **Analyzed (UTC):** `2026-12-18T12:29:43.767976+00:00`
- **Entries Analyzed:** `10`
- **Harvest coverage:** KNOWN GAPS — do not describe this as an all-files download.
  - datasets/manwithacat/vqcc-apache-public-picks: skipped_time_budget.
  - datasets/manwithacat/vqcc-hedge-wizardry: skipped_time_budget.
  - datasets/manwithacat/vqcc-chemistry-negative-results: skipped_time_budget.
  - datasets/prvsiyan/vqcc-verified-best-of-circuits-1106a: skipped_time_budget.
  - datasets/heliosli/qcc-circuits-live: skipped_time_budget.
  - datasets/maoxin123/qcc-dqi-392k-toffoli-decoder: skipped_time_budget.
  - datasets/syed3000/vqcc-own-circuit-portfolio: skipped_time_budget.
  - datasets/manwithacat/vqcc-apache-public-circuits: skipped_time_budget.
  - datasets/konradbhopenottaken/qcc-light-mu-selector-dqi: skipped_time_budget.
  - datasets/ozertuu/quantum-sim-linalg-cache: skipped_limit.
  - datasets/aaronflouro/vqcc-33-62172-bundle: skipped_limit.
  - kernels/atakanaldemir/qcc-cost-surface-and-phase-checks: skipped_time_budget.
  - kernels/manwithacat/dqi-salt-check-public-frontier: skipped_time_budget.
  - kernels/manwithacat/kickmix-tools: skipped_time_budget.
  - kernels/maoxin123/qcc-v25-coded-word-chemistry: skipped_time_budget.
  - kernels/atakanaldemir/qcc-gap-3-residue-repair-and-c43-native-compiler: skipped_time_budget.
  - kernels/mizeroluckygall/quantum-circuits-28-06-stack-4028-chemistry: skipped_time_budget.
  - kernels/atakanaldemir/qcc-terminal-readout-and-phase-folds: skipped_time_budget.
  - kernels/maoxin123/qcc-v27-a-44-qubit-invsqrt-on-the-28-09-frontier: skipped_time_budget.
  - kernels/asteriospanoras/qcc-28-18084-could-be-top-1-public-try-it: skipped_time_budget.
  - kernels/boristown/vqcc-33-102-lb-dag-splicing-visual-guide: skipped_time_budget.
  - kernels/leotang09/vqcc-t7421-submission: skipped_time_budget.
  - kernels/mizeroluckygall/qcc-chemistry-37q-invsqrt: skipped_time_budget.
  - kernels/maoxin123/qcc-33-314-37-qubit-invsqrt-at-60-639: skipped_limit.
  - kernels/konradbhopenottaken/qcc-best-per-task-merge-lb-33-31051: skipped_limit.
  - kernels/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-62285: skipped_limit.
  - kernels/manwithacat/vqcc-hedge-wizardry-notebook: skipped_limit.
  - kernels/dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction: skipped_limit.
  - kernels/kalidenaiarys/vqcc-verified-circuit-refinement-33-62699-lb: skipped_limit.
  - kernels/lightningv08/33-63281-inverse-sqrt-9-masks-phase-reuse: skipped_limit.
  - kernels/kalidenaiarys/vqcc-33-63299-lb-apex-adaptive-invsqrt-dqi: skipped_limit.
  - kernels/varianceofx/vqcc-eight-control-inverse-shift: skipped_limit.
  - kernels/omralinovtllama/vqcc-chemistry-refit-assignment-guard-c-u: skipped_limit.
  - kernels/evgendvorkin/google-quantum-ai-deep-eda-with-analogies: skipped_limit.
  - kernels/anazemcev/q26z-alder19: skipped_limit.
  - kernels/alexchilton/33-64-lb-which-circuits-survive-private-salt: skipped_limit.
  - kernels/kalidenaiarys/vqcc-33-64318-lb-seven-controls-dfthc-refit: skipped_limit.
  - kernels/avazaku/gauge-prox-sign-copy-qrom: skipped_limit.
  - kernels/ozertuu/google-quantum-ai-vqcc-apex-margin-search: skipped_limit.
- **Best Public Claimed Score:** `33.98300`
- **Target Private SOTA Score:** `> 35.66331`
- **Required Product Cost-Ratio Multiplier:** `1.1558x` (**`+15.58%`** combined across `invsqrt`, `dqi`, `dfthcsos`)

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
| 1 | `cosmorin/11-94676-busyaprime-public-verified-lab-x-glm-5-4` | 11.94676 | `ok` | 0 | 0 | 0 / 0 / 0 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 2 | `katsudonchan/road-to-259th-33-64356-quantum-verified-lab` | 33.64356 | `ok` | 6 | 0 | 0 / 0 / 0 | gauge rotation / one-norm refit, fused / Schur / MBUC DQI, private-salt / tightness audit |
| 3 | `youichwada/vqcc-33-64347-two-window-dqi-coset-dfthc` | 33.64347 | `ok` | 0 | 4 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 4 | `kozykappa/vqcc-33-6435605-lb-constrained-chemistry-refit` | 33.64356 | `ok` | 63 | 2 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 5 | `manwithacat/the-real-150k-was-the-friends-we-made` | 33.64353 | `ok` | 167 | 49 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 6 | `areebbb/qai-beyond-the-quantum-frontier-33-6435` | 33.64356 | `ok` | 142 | 4 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 7 | `mizeroluckygall/quantum-circuits-friends-best-public-picks-fast` | 33.64305 | `ok` | 68 | 4 | 0 / 0 / 0 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 8 | `goodpjw2008/qcc-past-the-one-norm-kink-lb-33-6436` | 33.59218 | `ok` | 103 | 2 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 9 | `fhjzwh/qai-beyond-the-quantum-frontier-33-64356` | 33.64356 | `ok` | 0 | 4 | 0 / 0 / 0 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 10 | `avazaku/matched-decoder-costs-with-gauge-prox-chemistry` | 33.98300 | `ok` | 0 | 4 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |

---

## 3. Unique Candidate Artifacts & Deduplication Summary

### `invsqrt` (1 unique SHA-256 artifact(s))
- `f926b359206a...` referenced by: `youichwada/vqcc-33-64347-two-window-dqi-coset-dfthc`, `kozykappa/vqcc-33-6435605-lb-constrained-chemistry-refit`, `manwithacat/the-real-150k-was-the-friends-we-made`, `areebbb/qai-beyond-the-quantum-frontier-33-6435`, `goodpjw2008/qcc-past-the-one-norm-kink-lb-33-6436`, `avazaku/matched-decoder-costs-with-gauge-prox-chemistry`

### `dqi` (2 unique SHA-256 artifact(s))
- `d692a63ab7bd...` referenced by: `youichwada/vqcc-33-64347-two-window-dqi-coset-dfthc`
- `3792b58e1a6c...` referenced by: `kozykappa/vqcc-33-6435605-lb-constrained-chemistry-refit`, `manwithacat/the-real-150k-was-the-friends-we-made`, `areebbb/qai-beyond-the-quantum-frontier-33-6435`, `goodpjw2008/qcc-past-the-one-norm-kink-lb-33-6436`, `avazaku/matched-decoder-costs-with-gauge-prox-chemistry`

### `dfthcsos` (4 unique SHA-256 artifact(s))
- `60c4dd240892...` referenced by: `youichwada/vqcc-33-64347-two-window-dqi-coset-dfthc`
- `0dcd8740fc24...` referenced by: `kozykappa/vqcc-33-6435605-lb-constrained-chemistry-refit`, `manwithacat/the-real-150k-was-the-friends-we-made`
- `d0911166d9b6...` referenced by: `areebbb/qai-beyond-the-quantum-frontier-33-6435`, `goodpjw2008/qcc-past-the-one-norm-kink-lb-33-6436`
- `21765733c932...` referenced by: `avazaku/matched-decoder-costs-with-gauge-prox-chemistry`

---

## 4. Per-Entry Technical Breakdown

### #1 — `cosmorin/11-94676-busyaprime-public-verified-lab-x-glm-5-4`
- **Title:** 11.94676 Busyaprime Public Verified Lab x GLM 5.4
- **Author:** `cosmorin` | **Votes:** `0` | **Output Status:** `ok`
- **Claimed Score:** `11.94676` | **Extracted Metrics:** `{"gm_score": 11.94676}`
- **Notebook:** `code_cells=9`, `markdown_cells=10`, `log_lines=7`, `output_files=0`
- **Data Sources:** `datasets=1`, `kernels=0`
- **Notebook Headings:** # 33 | LB 11.94676 · 78-Qubit invsqrt, All Verified | ## 1. How a cost becomes a score | ## 2. The three bills | ## 3. invsqrt: 82 to 78 qubits, one verified step at a time | ## 4. Verified in this run | ## 5. Reproduce

### #2 — `katsudonchan/road-to-259th-33-64356-quantum-verified-lab`
- **Title:** Road to 259th: 33.64356 Quantum Verified Lab
- **Author:** `udon` | **Votes:** `6` | **Output Status:** `ok`
- **Claimed Score:** `33.64356` | **Extracted Metrics:** `{"gm_score": 33.64356}`
- **Notebook:** `code_cells=1`, `markdown_cells=1`, `log_lines=26`, `output_files=0`
- **Data Sources:** `datasets=0`, `kernels=0`
- **Notebook Headings:** # Road to 259th: Quantum 33.64356 Verified Lab | ## What this is | ## Independent verification (ours) | ## Ladder

### #3 — `youichwada/vqcc-33-64347-two-window-dqi-coset-dfthc`
- **Title:** VQCC 33 64347 Two Window DQI Coset DFTHC
- **Author:** `youich wada` | **Votes:** `0` | **Output Status:** `ok`
- **Claimed Score:** `33.64347` | **Extracted Metrics:** `{"dqi_qubits": 900, "dfthcsos_qubits": 405, "gm_score": 33.64347}`
- **Notebook:** `code_cells=5`, `markdown_cells=1`, `log_lines=61`, `output_files=4`
- **Data Sources:** `datasets=0`, `kernels=2`
- **Notebook Headings:** # VQCC 33.64347 | Two-Window DQI (-10 Toffolis, Coset Min-Weight) + Tight-Slack DFTHC Refit | ## Key Improvements | ## Credits & Apache-2.0 Lineage
- **JSON Receipts/Audits:** `verification_sprint8.json`
- **DF-THC Factorization (`downloads/top10/03_youichwada__vqcc-33-64347-two-window-dqi-coset-dfthc/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=60c4dd240892`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #4 — `kozykappa/vqcc-33-6435605-lb-constrained-chemistry-refit`
- **Title:** VQCC | 33.6435605 LB | Constrained Chemistry Refit
- **Author:** `Kydyrbek Kozykorpesh` | **Votes:** `63` | **Output Status:** `ok`
- **Claimed Score:** `33.64356` | **Extracted Metrics:** `{"gm_score": 33.64356}`
- **Notebook:** `code_cells=7`, `markdown_cells=5`, `log_lines=43`, `output_files=2`
- **Data Sources:** `datasets=0`, `kernels=1`
- **Notebook Headings:** # VQCC | 33.64356 · Constrained chemistry refit | ### 1 · Match the three components | ### 2 · Score the unmodified table | ### 3 · Continue the fit at fixed angle words | ### 4 · Verify the loaders and package the archive | ## Source credits
- **JSON Receipts/Audits:** `VQCC_3364356_report.json`
- **DF-THC Factorization (`downloads/top10/04_kozykappa__vqcc-33-6435605-lb-constrained-chemistry-refit/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=0dcd8740fc24`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #5 — `manwithacat/the-real-150k-was-the-friends-we-made`
- **Title:** The Real $150K Was the Friends We Made
- **Author:** `manwithacat` | **Votes:** `167` | **Output Status:** `ok`
- **Claimed Score:** `33.64353` | **Extracted Metrics:** `{"gm_score": 33.64353}`
- **Notebook:** `code_cells=16`, `markdown_cells=11`, `log_lines=55`, `output_files=49`
- **Data Sources:** `datasets=5`, `kernels=2`
- **Notebook Headings:** ## How the public frontier developed | ## Public-circuits dataset frontier | ## New circuits in the dataset (latest day) | ## Chemistry: progress on the current word table | ### How the frontier moved between word tables | ## Where the heat is
- **JSON Receipts/Audits:** `check.json`, `frontier_commentary_facts.json`, `hedge_blend_used.json`, `kickmix_engine/kickmix_engine-0.6.0.dist-info/direct_url.json`, `kickmix_engine/kickmix_engine-0.6.0.dist-info/sboms/kickmix-engine.cyclonedx.json`, `receipt.json`
- **DF-THC Factorization (`downloads/top10/05_manwithacat__the-real-150k-was-the-friends-we-made/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=0dcd8740fc24`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #6 — `areebbb/qai-beyond-the-quantum-frontier-33-6435`
- **Title:** QAI | Beyond the Quantum Frontier | 33.6435
- **Author:** `Areeb Ali` | **Votes:** `142` | **Output Status:** `ok`
- **Claimed Score:** `33.64356` | **Extracted Metrics:** `{"gm_score": 33.64356}`
- **Notebook:** `code_cells=5`, `markdown_cells=6`, `log_lines=29`, `output_files=4`
- **Data Sources:** `datasets=5`, `kernels=30`
- **Notebook Headings:** # Keep the decoder, improve the chemistry | ## Audit the scored portfolio | ## Preserve the nine-product reuse decoder | ## Chemistry — two changes to the eigenvector assignment | ## Reproduce the result | ## Credits and references
- **JSON Receipts/Audits:** `verification.json`
- **DF-THC Factorization (`downloads/top10/06_areebbb__qai-beyond-the-quantum-frontier-33-6435/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=d0911166d9b6`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #7 — `mizeroluckygall/quantum-circuits-friends-best-public-picks-fast`
- **Title:** Quantum Circuits | Friends Best Public Picks Fast
- **Author:** `Mizero Lucky Gall` | **Votes:** `68` | **Output Status:** `ok`
- **Claimed Score:** `33.64305` | **Extracted Metrics:** `{"gm_score": 33.64305}`
- **Notebook:** `code_cells=3`, `markdown_cells=6`, `log_lines=49`, `output_files=4`
- **Data Sources:** `datasets=0`, `kernels=1`
- **Notebook Headings:** # Quantum Circuits | Friends Best Public Picks Fast | ## Licence and credit | ## What's in this release | ## What score to expect | ## Taking the published zip | ## A quick chemistry check
- **JSON Receipts/Audits:** `source_check.json`

### #8 — `goodpjw2008/qcc-past-the-one-norm-kink-lb-33-6436`
- **Title:** QCC | Past the One-Norm Kink | LB 33.6436
- **Author:** `goodpjw2008` | **Votes:** `103` | **Output Status:** `ok`
- **Claimed Score:** `33.592184` | **Extracted Metrics:** `{"gm_score": 33.592184}`
- **Notebook:** `code_cells=6`, `markdown_cells=7`, `log_lines=84`, `output_files=2`
- **Data Sources:** `datasets=3`, `kernels=3`
- **Notebook Headings:** # QCC | Past the One-Norm Kink | LB 33.6436 | ## 1. The leading public notebooks, member by member | ## 2. What one unit of each lever is worth | ## 3. Our improvement: a refit that smooths the one-norm | ## 4. Reproduction: the 18 files, the official verifiers, `submission.zip` | ## 5. The refit, runnable
- **JSON Receipts/Audits:** `receipt.json`
- **DF-THC Factorization (`downloads/top10/08_goodpjw2008__qcc-past-the-one-norm-kink-lb-33-6436/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=d0911166d9b6`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #9 — `fhjzwh/qai-beyond-the-quantum-frontier-33-64356`
- **Title:** QAI | Beyond the Quantum Frontier | 33.64356
- **Author:** `naminorin` | **Votes:** `0` | **Output Status:** `ok`
- **Claimed Score:** `33.64356` | **Extracted Metrics:** `{"gm_score": 33.64356}`
- **Notebook:** `code_cells=5`, `markdown_cells=6`, `log_lines=29`, `output_files=4`
- **Data Sources:** `datasets=5`, `kernels=30`
- **Notebook Headings:** # Keep the decoder, improve the chemistry | ## Audit the scored portfolio | ## Preserve the nine-product reuse decoder | ## Chemistry — two changes to the eigenvector assignment | ## Reproduce the result | ## Credits and references
- **JSON Receipts/Audits:** `verification.json`

### #10 — `avazaku/matched-decoder-costs-with-gauge-prox-chemistry`
- **Title:** Matched Decoder Costs with Gauge-Prox Chemistry
- **Author:** `Sargis Khachatryan` | **Votes:** `0` | **Output Status:** `ok`
- **Claimed Score:** `33.983` | **Extracted Metrics:** `{"gm_score": 33.983}`
- **Notebook:** `code_cells=6`, `markdown_cells=5`, `log_lines=24`, `output_files=4`
- **Data Sources:** `datasets=0`, `kernels=0`
- **Notebook Headings:** # Matched Decoder Costs with Gauge-Prox Chemistry | ## Native decoder checks | ## Chemistry precision and resource counts | ## Source notices and redistribution terms | ## Reproduce the fixed-input comparison
- **JSON Receipts/Audits:** `candidate-receipt.json`
- **DF-THC Factorization (`downloads/top10/10_avazaku__matched-decoder-costs-with-gauge-prox-chemistry/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=21765733c932`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

---

## 5. Bottlenecks, Private-Salt Risk & Optimization Strategy (`> 35.66331`)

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
  - `dqi` `0` failed shots across all tested salts; together with the other task costs this must yield `worst_salt_gm_score > 35.66331`.
