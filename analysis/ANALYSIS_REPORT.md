# Top-10 Kaggle Entries Analysis Report

- **Competition:** `google-verifiable-quantum-circuit-compilation` (`competitionId=161954`)
- **Analyzed (UTC):** `2026-12-19T11:51:53.795195+00:00`
- **Entries Analyzed:** `10`
- **Harvest coverage:** KNOWN GAPS — do not describe this as an all-files download.
  - datasets/manwithacat/vqcc-apache-public-picks: skipped_time_budget.
  - datasets/manwithacat/vqcc-hedge-wizardry: skipped_time_budget.
  - datasets/manwithacat/vqcc-chemistry-negative-results: skipped_time_budget.
  - datasets/evgendvorkin/proba-2: skipped_time_budget.
  - datasets/kozykappa/vqcc-33-64372-baseline-circuits: skipped_time_budget.
  - kernels/ozertuu/vqcc-33-64372-verifier-margin-dqi-risk-lab: skipped_time_budget.
  - kernels/manwithacat/dqi-salt-check-public-frontier: skipped_time_budget.
  - kernels/manwithacat/kickmix-tools: skipped_time_budget.
  - kernels/areebbb/qai-beyond-the-quantum-frontier-33-64356: skipped_time_budget.
  - kernels/youichwada/vqcc-33-64372-two-window-dqi-coset-dfthc: skipped_time_budget.
- **Best Public Claimed Score:** `33.64708`
- **Target Private SOTA Score:** `> 35.66331`
- **Required Product Cost-Ratio Multiplier:** `1.1908x` (**`+19.08%`** combined across `invsqrt`, `dqi`, `dfthcsos`)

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
| 1 | `ayman0al0araishi/notebook3639cceb7f` | N/A | `ok` | 1 | 3 | 1 / 1 / 0 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 2 | `sabreenelkamash/vqcc-slack-step-kink-audit-upstream-ops` | 33.62285 | `ok` | 0 | 0 | 0 / 0 / 0 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 3 | `rdaccel/qcc-33-64372-reproduction-goodpjw2008` | 33.64372 | `ok` | 0 | 1 | 1 / 1 / 1 | minimax / LP rotation tuning, gauge rotation / one-norm refit, loader / QROM / tree compression |
| 4 | `manwithacat/the-real-150k-was-the-friends-we-made` | 33.64688 | `ok` | 181 | 49 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 5 | `areebbb/qai-hidden-costs-of-quantum-circuits-33-64708` | 33.64708 | `ok` | 45 | 4 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 6 | `banany338/vqcc-33-643-explained-circuits-costs-lineage` | 33.64300 | `ok` | 17 | 3 | 0 / 0 / 0 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 7 | `helloromiro/vqcc-two-adders-earlier-lb-33-64708` | 33.64708 | `ok` | 10 | 3 | 0 / 0 / 0 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 8 | `abhirupdas10/measurement-first-carry-reduction` | 33.64708 | `ok` | 0 | 3 | 0 / 0 / 0 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 9 | `evgendvorkin/google-quantum-ai-deep-eda-with-analogies` | 22.00900 | `ok` | 181 | 1 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 10 | `kozykappa/vqcc-33-6437211106-lb-deep-chemistry-refit` | 33.64372 | `ok` | 76 | 2 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |

---

## 3. Unique Candidate Artifacts & Deduplication Summary

### `invsqrt` (3 unique SHA-256 artifact(s))
- `abe4fa9b7902...` referenced by: `ayman0al0araishi/notebook3639cceb7f`
- `f926b359206a...` referenced by: `rdaccel/qcc-33-64372-reproduction-goodpjw2008`, `evgendvorkin/google-quantum-ai-deep-eda-with-analogies`, `kozykappa/vqcc-33-6437211106-lb-deep-chemistry-refit`
- `6b4fea0dd9f2...` referenced by: `manwithacat/the-real-150k-was-the-friends-we-made`, `areebbb/qai-hidden-costs-of-quantum-circuits-33-64708`

### `dqi` (2 unique SHA-256 artifact(s))
- `022f70a5dc55...` referenced by: `ayman0al0araishi/notebook3639cceb7f`
- `52c16613d889...` referenced by: `rdaccel/qcc-33-64372-reproduction-goodpjw2008`, `manwithacat/the-real-150k-was-the-friends-we-made`, `areebbb/qai-hidden-costs-of-quantum-circuits-33-64708`, `evgendvorkin/google-quantum-ai-deep-eda-with-analogies`, `kozykappa/vqcc-33-6437211106-lb-deep-chemistry-refit`

### `dfthcsos` (4 unique SHA-256 artifact(s))
- `90c4a533db33...` referenced by: `rdaccel/qcc-33-64372-reproduction-goodpjw2008`
- `ac5f68042447...` referenced by: `manwithacat/the-real-150k-was-the-friends-we-made`
- `0d58cb083ec2...` referenced by: `areebbb/qai-hidden-costs-of-quantum-circuits-33-64708`
- `38fd6649d7d0...` referenced by: `evgendvorkin/google-quantum-ai-deep-eda-with-analogies`, `kozykappa/vqcc-33-6437211106-lb-deep-chemistry-refit`

---

## 4. Per-Entry Technical Breakdown

### #1 — `ayman0al0araishi/notebook3639cceb7f`
- **Title:** notebook3639cceb7f
- **Author:** `Ayman Al-Araishi` | **Votes:** `1` | **Output Status:** `ok`
- **Claimed Score:** `None` | **Extracted Metrics:** `{}`
- **Notebook:** `code_cells=4`, `markdown_cells=0`, `log_lines=138`, `output_files=3`
- **Data Sources:** `datasets=0`, `kernels=0`

### #2 — `sabreenelkamash/vqcc-slack-step-kink-audit-upstream-ops`
- **Title:** VQCC | Slack Step + Kink Audit (Upstream + Ops)
- **Author:** `Sabreen Elkamash` | **Votes:** `0` | **Output Status:** `ok`
- **Claimed Score:** `33.62285` | **Extracted Metrics:** `{"gm_score": 33.62285}`
- **Notebook:** `code_cells=14`, `markdown_cells=14`, `log_lines=7`, `output_files=0`
- **Data Sources:** `datasets=2`, `kernels=1`
- **Notebook Headings:** # VQCC | Slack Step + Kink Audit (Upstream + Ops) | ## 1. The portfolio, checked by SHA-256 | ## 2. The official verifiers, unmodified | ## 3. Audit 1 (ours): are the chemistry weights done? | ### Audit 1b (ours): can ozertuu's kind of move be found by a gauge search? | ### Our contribution: spend the safety slack of a weight table (shipped only if the official verifier confirms it)

### #3 — `rdaccel/qcc-33-64372-reproduction-goodpjw2008`
- **Title:** QCC 33.64372 reproduction (goodpjw2008)
- **Author:** `RD_Accel` | **Votes:** `0` | **Output Status:** `ok`
- **Claimed Score:** `33.64372` | **Extracted Metrics:** `{"gm_score": 33.64372}`
- **Notebook:** `code_cells=3`, `markdown_cells=3`, `log_lines=27`, `output_files=1`
- **Data Sources:** `datasets=1`, `kernels=0`
- **Notebook Headings:** # QCC 33.64372 portfolio - reproduction of LB 33.64372 (goodpjw2008) | ## What this notebook does | ## Score achieved with these bytes | ## Carrier-dataset note | ## Local verification record (official verifiers, unmodified) | # Credits
- **DF-THC Factorization (`downloads/top10/03_rdaccel__qcc-33-64372-reproduction-goodpjw2008/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=90c4a533db33`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #4 — `manwithacat/the-real-150k-was-the-friends-we-made`
- **Title:** The Real $150K Was the Friends We Made
- **Author:** `manwithacat` | **Votes:** `181` | **Output Status:** `ok`
- **Claimed Score:** `33.64688` | **Extracted Metrics:** `{"gm_score": 33.64688}`
- **Notebook:** `code_cells=16`, `markdown_cells=11`, `log_lines=55`, `output_files=49`
- **Data Sources:** `datasets=5`, `kernels=2`
- **Notebook Headings:** ## How the public frontier developed | ## Public-circuits dataset frontier | ## New circuits in the dataset (latest day) | ## Chemistry: progress on the current word table | ### How the frontier moved between word tables | ## Where the heat is
- **JSON Receipts/Audits:** `check.json`, `frontier_commentary_facts.json`, `hedge_blend_used.json`, `kickmix_engine/kickmix_engine-0.6.0.dist-info/direct_url.json`, `kickmix_engine/kickmix_engine-0.6.0.dist-info/sboms/kickmix-engine.cyclonedx.json`, `receipt.json`
- **DF-THC Factorization (`downloads/top10/04_manwithacat__the-real-150k-was-the-friends-we-made/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=ac5f68042447`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #5 — `areebbb/qai-hidden-costs-of-quantum-circuits-33-64708`
- **Title:** QAI | Hidden Costs of Quantum Circuits | 33.64708
- **Author:** `Areeb Ali` | **Votes:** `45` | **Output Status:** `ok`
- **Claimed Score:** `33.64708` | **Extracted Metrics:** `{"gm_score": 33.64708}`
- **Notebook:** `code_cells=11`, `markdown_cells=8`, `log_lines=38`, `output_files=4`
- **Data Sources:** `datasets=0`, `kernels=4`
- **Notebook Headings:** # Why does a larger circuit cost less? | ## What changes when a carry is erased earlier? | ### Counting the branches | ## What does the chemistry trade cost? | ## What the angle loaders actually do | ## Do both circuits pass?
- **JSON Receipts/Audits:** `verification.json`
- **DF-THC Factorization (`downloads/top10/05_areebbb__qai-hidden-costs-of-quantum-circuits-33-64708/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=0d58cb083ec2`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #6 — `banany338/vqcc-33-643-explained-circuits-costs-lineage`
- **Title:** VQCC 33.643 Explained: Circuits, Costs, Lineage
- **Author:** `banany338` | **Votes:** `17` | **Output Status:** `ok`
- **Claimed Score:** `33.643` | **Extracted Metrics:** `{"gm_score": 33.643}`
- **Notebook:** `code_cells=13`, `markdown_cells=13`, `log_lines=36`, `output_files=3`
- **Data Sources:** `datasets=0`, `kernels=1`
- **Notebook Headings:** # VQCC | 33.64708 · Two adders earlier (port) | # Two adders earlier | ## 01  /  Check the starting circuit | ## 02  /  Pay for the carry while its inputs are still live | ## 03  /  Move the measurement across two adders | ## 04  /  Why the larger circuit costs less

### #7 — `helloromiro/vqcc-two-adders-earlier-lb-33-64708`
- **Title:** VQCC | Two Adders Earlier | LB 33.64708
- **Author:** `Roman M` | **Votes:** `10` | **Output Status:** `ok`
- **Claimed Score:** `33.64708` | **Extracted Metrics:** `{"gm_score": 33.64708}`
- **Notebook:** `code_cells=13`, `markdown_cells=12`, `log_lines=36`, `output_files=3`
- **Data Sources:** `datasets=0`, `kernels=1`
- **Notebook Headings:** # Two adders earlier | ## 01  /  Check the starting circuit | ## 02  /  Pay for the carry while its inputs are still live | ## 03  /  Move the measurement across two adders | ## 04  /  Why the larger circuit costs less | ## 05  /  Test every input and measurement branch

### #8 — `abhirupdas10/measurement-first-carry-reduction`
- **Title:** Measurement-First Carry Reduction
- **Author:** `ABHIRUP DAS` | **Votes:** `0` | **Output Status:** `ok`
- **Claimed Score:** `33.64708` | **Extracted Metrics:** `{"gm_score": 33.64708}`
- **Notebook:** `code_cells=13`, `markdown_cells=12`, `log_lines=36`, `output_files=3`
- **Data Sources:** `datasets=0`, `kernels=1`
- **Notebook Headings:** # Measurement-First Carry Reduction in a Verified Quantum Adder | ## 1. Reconstruct the baseline circuit | ## 2. Repair carry measurement while the operands remain available | ## 3. Move the measurement boundary across two adders | ## 4. Explain the static-versus-executed gate trade-off | ## 5. Exhaustive phase and branch validation

### #9 — `evgendvorkin/google-quantum-ai-deep-eda-with-analogies`
- **Title:** 🧠 Google Quantum AI | Deep EDA with Analogies
- **Author:** `Дворкин Евгений Владимирович` | **Votes:** `181` | **Output Status:** `ok`
- **Claimed Score:** `22.009` | **Extracted Metrics:** `{"gm_score": 22.009}`
- **Notebook:** `code_cells=16`, `markdown_cells=37`, `log_lines=47`, `output_files=1`
- **Data Sources:** `datasets=1`, `kernels=0`
- **Notebook Headings:** ## <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;bo | ## <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;bo | ## <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;bo | ## <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;bo | # <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;bor | ## <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;bo
- **DF-THC Factorization (`downloads/top10/09_evgendvorkin__google-quantum-ai-deep-eda-with-analogies/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=38fd6649d7d0`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #10 — `kozykappa/vqcc-33-6437211106-lb-deep-chemistry-refit`
- **Title:** VQCC | 33.6437211106 LB | Deep Chemistry Refit
- **Author:** `Kydyrbek Kozykorpesh` | **Votes:** `76` | **Output Status:** `ok`
- **Claimed Score:** `33.64372` | **Extracted Metrics:** `{"gm_score": 33.64372}`
- **Notebook:** `code_cells=7`, `markdown_cells=5`, `log_lines=46`, `output_files=2`
- **Data Sources:** `datasets=1`, `kernels=0`
- **Notebook Headings:** # VQCC | 33.64372 baseline · Extended third eigenvector swap | ### 1 · Verify the input files | ### 2 · Score the unmodified table | ### 3 · Compare continuous refinement with a third swap | ### 4 · Verify the loaders and package the archive | ## Source credits
- **JSON Receipts/Audits:** `VQCC_3364372_Deep_report.json`
- **DF-THC Factorization (`downloads/top10/10_kozykappa__vqcc-33-6437211106-lb-deep-chemistry-refit/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=38fd6649d7d0`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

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
