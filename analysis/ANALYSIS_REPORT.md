# Top-10 Kaggle Entries Analysis Report

- **Competition:** `google-verifiable-quantum-circuit-compilation` (`competitionId=161954`)
- **Analyzed (UTC):** `2026-12-12T22:03:32.368992+00:00`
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
  - datasets/ozertuu/quantum-sim-linalg-cache: skipped_time_budget.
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
  - kernels/maoxin123/qcc-33-314-37-qubit-invsqrt-at-60-639: skipped_time_budget.
  - kernels/konradbhopenottaken/qcc-best-per-task-merge-lb-33-31051: skipped_limit.
  - kernels/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-62285: skipped_limit.
  - kernels/manwithacat/vqcc-hedge-wizardry-notebook: skipped_limit.
  - kernels/dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction: skipped_limit.
  - kernels/kalidenaiarys/vqcc-verified-circuit-refinement-33-62699-lb: skipped_limit.
  - kernels/atakanaldemir/qcc-cost-surface-and-phase-checks: skipped_limit.
  - kernels/evgendvorkin/google-quantum-ai-deep-eda-with-analogies: skipped_limit.
  - kernels/alexchilton/33-63-lb-which-circuits-survive-private-salt: skipped_limit.
  - kernels/goodpjw2008/qcc-past-the-one-norm-kink-lb-33-63202: skipped_limit.
  - kernels/omralinovtllama/vqcc-chemistry-refit-assignment-guard-c-u: skipped_limit.
  - kernels/prvsiyan/verifier-guided-quantum-circuit-optimization: skipped_limit.
- **Best Public Claimed Score:** `33.63239`
- **Target Private SOTA Score:** `> 35.66331`
- **Required Product Cost-Ratio Multiplier:** `1.1923x` (**`+19.23%`** combined across `invsqrt`, `dqi`, `dfthcsos`)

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
| 1 | `kirilltym/quantum-circuits-exact-gauge-5-word-qrom` | 22.79549 | `ok` | 68 | 22 | 1 / 1 / 2 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 2 | `robertwalkup/vqcc-33-62172-adopt-channel-gauge-refit` | 33.62172 | `ok` | 0 | 0 | 0 / 0 / 0 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 3 | `dionysuscamus/qcc-33-63237-dqi-reuse-clean` | 33.63237 | `ok` | 1 | 1 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 4 | `manwithacat/the-real-150k-was-the-friends-we-made` | 33.63237 | `ok` | 144 | 49 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 5 | `avazaku/gauge-prox-sign-copy-qrom` | N/A | `ok` | 20 | 2 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 6 | `areebbb/qai-trim-the-loader-tune-the-circuit-33-63239` | 33.63239 | `ok` | 111 | 5 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 7 | `ozertuu/google-quantum-ai-vqcc-33-63239-sota-apex` | 33.63239 | `ok` | 122 | 20 | 1 / 1 / 2 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 8 | `mizeroluckygall/quantum-circuits-33-63239-early-measure-dqi` | 33.63239 | `ok` | 62 | 22 | 1 / 1 / 2 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 9 | `mos3santos/quantum-ai-vqcc-33-625` | 33.62500 | `ok` | 27 | 20 | 1 / 1 / 2 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 10 | `kalidenaiarys/vqcc-33-63239-lb-apex-dqi-chemistry-refit` | 33.63239 | `ok` | 22 | 1 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |

---

## 3. Unique Candidate Artifacts & Deduplication Summary

### `invsqrt` (2 unique SHA-256 artifact(s))
- `9a8627c81283...` referenced by: `kirilltym/quantum-circuits-exact-gauge-5-word-qrom`
- `19ac00a3612d...` referenced by: `dionysuscamus/qcc-33-63237-dqi-reuse-clean`, `manwithacat/the-real-150k-was-the-friends-we-made`, `avazaku/gauge-prox-sign-copy-qrom`, `areebbb/qai-trim-the-loader-tune-the-circuit-33-63239`, `ozertuu/google-quantum-ai-vqcc-33-63239-sota-apex`, `mizeroluckygall/quantum-circuits-33-63239-early-measure-dqi`, `mos3santos/quantum-ai-vqcc-33-625`, `kalidenaiarys/vqcc-33-63239-lb-apex-dqi-chemistry-refit`

### `dqi` (2 unique SHA-256 artifact(s))
- `7a378f475560...` referenced by: `kirilltym/quantum-circuits-exact-gauge-5-word-qrom`
- `7bfa5695b582...` referenced by: `dionysuscamus/qcc-33-63237-dqi-reuse-clean`, `manwithacat/the-real-150k-was-the-friends-we-made`, `avazaku/gauge-prox-sign-copy-qrom`, `areebbb/qai-trim-the-loader-tune-the-circuit-33-63239`, `ozertuu/google-quantum-ai-vqcc-33-63239-sota-apex`, `mizeroluckygall/quantum-circuits-33-63239-early-measure-dqi`, `mos3santos/quantum-ai-vqcc-33-625`, `kalidenaiarys/vqcc-33-63239-lb-apex-dqi-chemistry-refit`

### `dfthcsos` (7 unique SHA-256 artifact(s))
- `fa84c57c00f1...` referenced by: `kirilltym/quantum-circuits-exact-gauge-5-word-qrom`, `kirilltym/quantum-circuits-exact-gauge-5-word-qrom`
- `45604eb24820...` referenced by: `dionysuscamus/qcc-33-63237-dqi-reuse-clean`
- `e98d4cd0e625...` referenced by: `manwithacat/the-real-150k-was-the-friends-we-made`
- `34fc73d6946f...` referenced by: `avazaku/gauge-prox-sign-copy-qrom`
- `17ab64d3a77b...` referenced by: `areebbb/qai-trim-the-loader-tune-the-circuit-33-63239`
- `e4fe563a6f99...` referenced by: `ozertuu/google-quantum-ai-vqcc-33-63239-sota-apex`, `ozertuu/google-quantum-ai-vqcc-33-63239-sota-apex`, `mizeroluckygall/quantum-circuits-33-63239-early-measure-dqi`, `mizeroluckygall/quantum-circuits-33-63239-early-measure-dqi`, `mos3santos/quantum-ai-vqcc-33-625`, `mos3santos/quantum-ai-vqcc-33-625`
- `a377d731a39e...` referenced by: `kalidenaiarys/vqcc-33-63239-lb-apex-dqi-chemistry-refit`

---

## 4. Per-Entry Technical Breakdown

### #1 — `kirilltym/quantum-circuits-exact-gauge-5-word-qrom`
- **Title:** Quantum Circuits | Exact Gauge + 5-Word QROM
- **Author:** `Kirill Tymchishin` | **Votes:** `68` | **Output Status:** `ok`
- **Claimed Score:** `22.79549` | **Extracted Metrics:** `{"gm_score": 22.79549}`
- **Notebook:** `code_cells=9`, `markdown_cells=8`, `log_lines=25`, `output_files=22`
- **Data Sources:** `datasets=0`, `kernels=1`
- **Notebook Headings:** # Smaller circuits, honest costs | ## 1. Why the smallest decoder can lose | ## 2. Authenticate data before using it | ## 3. Use complete checks, with an explicit scope | ## 4. Compare the whole bill | ## 5. Check phase for every measurement outcome
- **JSON Receipts/Audits:** `mac_audit_inputs/angle_kmxs.json`, `verified_release.json`
- **DF-THC Factorization (`downloads/top10/01_kirilltym__quantum-circuits-exact-gauge-5-word-qrom/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=fa84c57c00f1`, `arrays={"U": [8, 143, 76], "W": [8, 143, 60], "H2_I": [8, 60], "H1_I": [], "Hsym_lower": [2926], "angle_words": [1220, 75], "tree_edges": [75, 2], "brot": [], "offset_W": [8, 60]}`
- **DF-THC Factorization (`downloads/top10/01_kirilltym__quantum-circuits-exact-gauge-5-word-qrom/output/mac_audit_inputs`):** `angles=15`, `npz_sha256=fa84c57c00f1`, `arrays={"U": [8, 143, 76], "W": [8, 143, 60], "H2_I": [8, 60], "H1_I": [], "Hsym_lower": [2926], "angle_words": [1220, 75], "tree_edges": [75, 2], "brot": [], "offset_W": [8, 60]}`

### #2 — `robertwalkup/vqcc-33-62172-adopt-channel-gauge-refit`
- **Title:** VQCC 33.62172: adopt + channel-gauge refit
- **Author:** `Robert Walkup` | **Votes:** `0` | **Output Status:** `ok`
- **Claimed Score:** `33.62172` | **Extracted Metrics:** `{"gm_score": 33.62172}`
- **Notebook:** `code_cells=1`, `markdown_cells=6`, `log_lines=28`, `output_files=0`
- **Data Sources:** `datasets=0`, `kernels=0`
- **Notebook Headings:** # VQCC 33.62172 — adopt-and-improve portfolio: attribution & method | ## Adopted baseline (Apache-2.0) | ## Attribution (NOTICE, preserved verbatim from the adopted Apache-2.0 bundle) | ## Our contribution — `dfthcsos` channel-gauge lambda_eff refit | ### Verified result (`dfthcsos/verify.py`, default shots) | ### Honest assessment

### #3 — `dionysuscamus/qcc-33-63237-dqi-reuse-clean`
- **Title:** QCC 33.63237 DQI Reuse Clean
- **Author:** `Dionysus Camus` | **Votes:** `1` | **Output Status:** `ok`
- **Claimed Score:** `33.63237` | **Extracted Metrics:** `{"gm_score": 33.63237}`
- **Notebook:** `code_cells=9`, `markdown_cells=4`, `log_lines=31`, `output_files=1`
- **Data Sources:** `datasets=0`, `kernels=1`
- **Notebook Headings:** # DQI · Measure earlier, reuse the qubits | ## Where the saving comes from | ## What I measured | ## How I chose this change | ## Credits and source trail | ### Inherited notice
- **DF-THC Factorization (`downloads/top10/03_dionysuscamus__qcc-33-63237-dqi-reuse-clean/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=45604eb24820`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #4 — `manwithacat/the-real-150k-was-the-friends-we-made`
- **Title:** The Real $150K Was the Friends We Made
- **Author:** `manwithacat` | **Votes:** `144` | **Output Status:** `ok`
- **Claimed Score:** `33.63237` | **Extracted Metrics:** `{"gm_score": 33.63237}`
- **Notebook:** `code_cells=16`, `markdown_cells=11`, `log_lines=55`, `output_files=49`
- **Data Sources:** `datasets=5`, `kernels=2`
- **Notebook Headings:** ## How the public frontier developed | ## Public-circuits dataset frontier | ## New circuits in the dataset (latest day) | ## Chemistry: progress on the current word table | ### How the frontier moved between word tables | ## Where the heat is
- **JSON Receipts/Audits:** `check.json`, `frontier_commentary_facts.json`, `hedge_blend_used.json`, `kickmix_engine/kickmix_engine-0.6.0.dist-info/direct_url.json`, `kickmix_engine/kickmix_engine-0.6.0.dist-info/sboms/kickmix-engine.cyclonedx.json`, `receipt.json`
- **DF-THC Factorization (`downloads/top10/04_manwithacat__the-real-150k-was-the-friends-we-made/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=e98d4cd0e625`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #5 — `avazaku/gauge-prox-sign-copy-qrom`
- **Title:** Gauge-Prox + Sign-Copy QROM
- **Author:** `Sargis Khachatryan` | **Votes:** `20` | **Output Status:** `ok`
- **Claimed Score:** `None` | **Extracted Metrics:** `{}`
- **Notebook:** `code_cells=4`, `markdown_cells=2`, `log_lines=88`, `output_files=2`
- **Data Sources:** `datasets=0`, `kernels=1`
- **Notebook Headings:** # Gauge-Prox | Sign Copy QROM | ## Refit chemistry with a wider orbital assignment margin | ### Inherited notice | ## Replay the joint fit and full verification
- **JSON Receipts/Audits:** `v19-receipt.json`
- **DF-THC Factorization (`downloads/top10/05_avazaku__gauge-prox-sign-copy-qrom/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=34fc73d6946f`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #6 — `areebbb/qai-trim-the-loader-tune-the-circuit-33-63239`
- **Title:** QAI | Trim the Loader, Tune the Circuit | 33.63239
- **Author:** `Areeb Ali` | **Votes:** `111` | **Output Status:** `ok`
- **Claimed Score:** `33.63239` | **Extracted Metrics:** `{"gm_score": 33.63239}`
- **Notebook:** `code_cells=5`, `markdown_cells=6`, `log_lines=113`, `output_files=5`
- **Data Sources:** `datasets=5`, `kernels=24`
- **Notebook Headings:** # Trim the loader, tune the circuit | ## Audit the fixed circuit portfolio | ## Constrained coefficient model | ## Multi-start search and verification | ## Conclusion and reproducibility | ## Credits and references
- **JSON Receipts/Audits:** `chemistry-refit-receipt.json`
- **DF-THC Factorization (`downloads/top10/06_areebbb__qai-trim-the-loader-tune-the-circuit-33-63239/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=17ab64d3a77b`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #7 — `ozertuu/google-quantum-ai-vqcc-33-63239-sota-apex`
- **Title:** Google Quantum AI VQCC 33.63239 SOTA Apex
- **Author:** `Ertuğrul Özer` | **Votes:** `122` | **Output Status:** `ok`
- **Claimed Score:** `33.63239` | **Extracted Metrics:** `{"gm_score": 33.63239}`
- **Notebook:** `code_cells=5`, `markdown_cells=2`, `log_lines=75`, `output_files=20`
- **Data Sources:** `datasets=1`, `kernels=0`
- **Notebook Headings:** # Google Quantum AI VQCC 33.63239 SOTA Apex | ### Portfolio Summary (Public LB: **33.63239**) | ### Progression Milestones | ### Credits & Acknowledgments
- **DF-THC Factorization (`downloads/top10/07_ozertuu__google-quantum-ai-vqcc-33-63239-sota-apex/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=e4fe563a6f99`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`
- **DF-THC Factorization (`downloads/top10/07_ozertuu__google-quantum-ai-vqcc-33-63239-sota-apex/output/submission/dfthcsos`):** `angles=15`, `npz_sha256=e4fe563a6f99`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #8 — `mizeroluckygall/quantum-circuits-33-63239-early-measure-dqi`
- **Title:** Quantum Circuits | 33.63239 Early-Measure DQI
- **Author:** `Mizero Lucky Gall` | **Votes:** `62` | **Output Status:** `ok`
- **Claimed Score:** `33.63239` | **Extracted Metrics:** `{"gm_score": 33.63239}`
- **Notebook:** `code_cells=7`, `markdown_cells=10`, `log_lines=88`, `output_files=22`
- **Data Sources:** `datasets=1`, `kernels=0`
- **Notebook Headings:** # Quantum Circuits | 33.63239 Early-Measure DQI | ## Licence and credit | ## What's new, and what it's worth | ## Finding the inputs | ## Copying and checking the files | ## Official chemistry check
- **DF-THC Factorization (`downloads/top10/08_mizeroluckygall__quantum-circuits-33-63239-early-measure-dqi/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=e4fe563a6f99`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`
- **DF-THC Factorization (`downloads/top10/08_mizeroluckygall__quantum-circuits-33-63239-early-measure-dqi/output/submission/dfthcsos`):** `angles=15`, `npz_sha256=e4fe563a6f99`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #9 — `mos3santos/quantum-ai-vqcc-33-625`
- **Title:**  Quantum AI VQCC -33.625
- **Author:** `Márcio Santos` | **Votes:** `27` | **Output Status:** `ok`
- **Claimed Score:** `33.625` | **Extracted Metrics:** `{"gm_score": 33.625}`
- **Notebook:** `code_cells=6`, `markdown_cells=0`, `log_lines=150`, `output_files=20`
- **Data Sources:** `datasets=1`, `kernels=2`
- **DF-THC Factorization (`downloads/top10/09_mos3santos__quantum-ai-vqcc-33-625/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=e4fe563a6f99`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`
- **DF-THC Factorization (`downloads/top10/09_mos3santos__quantum-ai-vqcc-33-625/output/submission/dfthcsos`):** `angles=15`, `npz_sha256=e4fe563a6f99`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #10 — `kalidenaiarys/vqcc-33-63239-lb-apex-dqi-chemistry-refit`
- **Title:** VQCC | 33.63239 LB | Apex DQI + Chemistry Refit
- **Author:** `Kaliden Aiarys` | **Votes:** `22` | **Output Status:** `ok`
- **Claimed Score:** `33.63239` | **Extracted Metrics:** `{"gm_score": 33.63239}`
- **Notebook:** `code_cells=5`, `markdown_cells=6`, `log_lines=35`, `output_files=1`
- **Data Sources:** `datasets=1`, `kernels=2`
- **Notebook Headings:** # Apex V5 · DQI and chemistry refit | ### 1 · Rebuild the baseline | ### 2 · Fit the identity offsets | ### 3 · Refit the weights in a small subspace | ### 4 · Replay the recorded fit | ### 5 · Rebuild four DQI windows
- **DF-THC Factorization (`downloads/top10/10_kalidenaiarys__vqcc-33-63239-lb-apex-dqi-chemistry-refit/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=a377d731a39e`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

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
