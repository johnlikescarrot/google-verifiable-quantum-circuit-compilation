# Top-10 Kaggle Entries Analysis Report

- **Competition:** `google-verifiable-quantum-circuit-compilation` (`competitionId=161954`)
- **Analyzed (UTC):** `2026-12-10T08:29:25.953873+00:00`
- **Entries Analyzed:** `10`
- **Harvest coverage:** KNOWN GAPS — do not describe this as an all-files download.
  - kalidenaiarys/vqcc-apex-chemistry-offset-refit: kernel skipped.
- **Best Public Claimed Score:** `33.63201`
- **Target Private SOTA Score:** `> 35.60678`
- **Required Product Cost-Ratio Multiplier:** `1.1867x` (**`+18.67%`** combined across `invsqrt`, `dqi`, `dfthcsos`)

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
| 1 | `ozertuu/google-quantum-ai-vqcc-33-63200-sota-apex` | 33.63200 | `ok` | 118 | 20 | 1 / 1 / 2 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 2 | `mizeroluckygall/quantum-circuits-33-63201-one-norm-kink-3-220` | 33.53710 | `ok` | 59 | 4 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 3 | `goodpjw2008/qcc-past-the-one-norm-kink-lb-33-63200` | 33.53710 | `ok` | 69 | 2 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 4 | `dennis6886/qcc-verified-circuit-refit-lab` | 33.63201 | `ok` | 0 | 2 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 5 | `abhirupdas10/re-optimization-of-a-quantum-chemp-33-63201` | 33.53710 | `ok` | 0 | 2 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 6 | `yiyanghhh/vqcc-kink-33-63200` | 33.53710 | `ok` | 0 | 2 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 7 | `abhirupdas10/vqcp-artifact-validation-and-submiss-lb-33-63189` | 33.63189 | `ok` | 1 | 20 | 1 / 1 / 2 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 8 | `maoxin123/qcc-33-632-3-220-ccx-chemistry-loader` | 33.63200 | `ok` | 25 | 1 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 9 | `ramprasadatluri/vqcc-verifier-audited-sota-portfolio` | 33.63185 | `ok` | 1 | 20 | 1 / 1 / 2 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 10 | `abhirupdas10/vqcp-artifact-validation-and-submission` | 33.63185 | `ok` | 0 | 20 | 1 / 1 / 2 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |

---

## 3. Unique Candidate Artifacts & Deduplication Summary

### `invsqrt` (1 unique SHA-256 artifact(s))
- `19ac00a3612d...` referenced by: `ozertuu/google-quantum-ai-vqcc-33-63200-sota-apex`, `mizeroluckygall/quantum-circuits-33-63201-one-norm-kink-3-220`, `goodpjw2008/qcc-past-the-one-norm-kink-lb-33-63200`, `dennis6886/qcc-verified-circuit-refit-lab`, `abhirupdas10/re-optimization-of-a-quantum-chemp-33-63201`, `yiyanghhh/vqcc-kink-33-63200`, `abhirupdas10/vqcp-artifact-validation-and-submiss-lb-33-63189`, `maoxin123/qcc-33-632-3-220-ccx-chemistry-loader`, `ramprasadatluri/vqcc-verifier-audited-sota-portfolio`, `abhirupdas10/vqcp-artifact-validation-and-submission`

### `dqi` (1 unique SHA-256 artifact(s))
- `d856de9bbe02...` referenced by: `ozertuu/google-quantum-ai-vqcc-33-63200-sota-apex`, `mizeroluckygall/quantum-circuits-33-63201-one-norm-kink-3-220`, `goodpjw2008/qcc-past-the-one-norm-kink-lb-33-63200`, `dennis6886/qcc-verified-circuit-refit-lab`, `abhirupdas10/re-optimization-of-a-quantum-chemp-33-63201`, `yiyanghhh/vqcc-kink-33-63200`, `abhirupdas10/vqcp-artifact-validation-and-submiss-lb-33-63189`, `maoxin123/qcc-33-632-3-220-ccx-chemistry-loader`, `ramprasadatluri/vqcc-verifier-audited-sota-portfolio`, `abhirupdas10/vqcp-artifact-validation-and-submission`

### `dfthcsos` (4 unique SHA-256 artifact(s))
- `1926d8705228...` referenced by: `ozertuu/google-quantum-ai-vqcc-33-63200-sota-apex`, `ozertuu/google-quantum-ai-vqcc-33-63200-sota-apex`, `dennis6886/qcc-verified-circuit-refit-lab`
- `29874860b2c1...` referenced by: `mizeroluckygall/quantum-circuits-33-63201-one-norm-kink-3-220`, `goodpjw2008/qcc-past-the-one-norm-kink-lb-33-63200`, `abhirupdas10/re-optimization-of-a-quantum-chemp-33-63201`, `yiyanghhh/vqcc-kink-33-63200`
- `39e4f5824653...` referenced by: `abhirupdas10/vqcp-artifact-validation-and-submiss-lb-33-63189`, `abhirupdas10/vqcp-artifact-validation-and-submiss-lb-33-63189`
- `b324f7ea853e...` referenced by: `maoxin123/qcc-33-632-3-220-ccx-chemistry-loader`, `ramprasadatluri/vqcc-verifier-audited-sota-portfolio`, `ramprasadatluri/vqcc-verifier-audited-sota-portfolio`, `abhirupdas10/vqcp-artifact-validation-and-submission`, `abhirupdas10/vqcp-artifact-validation-and-submission`

---

## 4. Per-Entry Technical Breakdown

### #1 — `ozertuu/google-quantum-ai-vqcc-33-63200-sota-apex`
- **Title:** Google Quantum AI VQCC 33.63200 SOTA Apex
- **Author:** `Ertuğrul Özer` | **Votes:** `118` | **Output Status:** `ok`
- **Claimed Score:** `33.632` | **Extracted Metrics:** `{"gm_score": 33.632}`
- **Notebook:** `code_cells=5`, `markdown_cells=2`, `log_lines=75`, `output_files=20`
- **Data Sources:** `datasets=1`, `kernels=0`
- **Notebook Headings:** # Google Quantum AI VQCC 33.63200 SOTA Apex | ### Portfolio Summary (Public LB: **33.63200**) | ### Progression Milestones | ### Credits & Acknowledgments
- **DF-THC Factorization (`downloads/top10/01_ozertuu__google-quantum-ai-vqcc-33-63200-sota-apex/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=1926d8705228`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`
- **DF-THC Factorization (`downloads/top10/01_ozertuu__google-quantum-ai-vqcc-33-63200-sota-apex/output/submission/dfthcsos`):** `angles=15`, `npz_sha256=1926d8705228`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #2 — `mizeroluckygall/quantum-circuits-33-63201-one-norm-kink-3-220`
- **Title:** Quantum Circuits | 33.63201 One-Norm Kink 3,220
- **Author:** `Mizero Lucky Gall` | **Votes:** `59` | **Output Status:** `ok`
- **Claimed Score:** `33.537096` | **Extracted Metrics:** `{"gm_score": 33.537096}`
- **Notebook:** `code_cells=7`, `markdown_cells=9`, `log_lines=77`, `output_files=4`
- **Data Sources:** `datasets=2`, `kernels=0`
- **Notebook Headings:** # Quantum Circuits | 33.63200 One-Norm Kink 3,220 | ## The headline figure | ## Licence and credit | ## How the notebook got here | ## Section 1. The leading notebooks, file by file (3 December) | ## Section 2. What each lever is worth
- **JSON Receipts/Audits:** `receipt.json`
- **DF-THC Factorization (`downloads/top10/02_mizeroluckygall__quantum-circuits-33-63201-one-norm-kink-3-220/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=29874860b2c1`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #3 — `goodpjw2008/qcc-past-the-one-norm-kink-lb-33-63200`
- **Title:** QCC | Past the One-Norm Kink | LB 33.63200
- **Author:** `goodpjw2008` | **Votes:** `69` | **Output Status:** `ok`
- **Claimed Score:** `33.537096` | **Extracted Metrics:** `{"gm_score": 33.537096}`
- **Notebook:** `code_cells=6`, `markdown_cells=7`, `log_lines=78`, `output_files=2`
- **Data Sources:** `datasets=2`, `kernels=0`
- **Notebook Headings:** # QCC | Past the One-Norm Kink | LB 33.63200 | ## 1. The leading public notebooks, member by member | ## 2. What one unit of each lever is worth | ## 3. Our improvement: a refit that smooths the one-norm | ## 4. Reproduction: the 18 files, the official verifiers, `submission.zip` | ## 5. The refit, runnable
- **JSON Receipts/Audits:** `receipt.json`
- **DF-THC Factorization (`downloads/top10/03_goodpjw2008__qcc-past-the-one-norm-kink-lb-33-63200/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=29874860b2c1`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #4 — `dennis6886/qcc-verified-circuit-refit-lab`
- **Title:** QCC | Verified Circuit Refit Lab
- **Author:** `奶龙` | **Votes:** `0` | **Output Status:** `ok`
- **Claimed Score:** `33.63201` | **Extracted Metrics:** `{"gm_score": 33.63201}`
- **Notebook:** `code_cells=2`, `markdown_cells=2`, `log_lines=23`, `output_files=2`
- **Data Sources:** `datasets=0`, `kernels=1`
- **Notebook Headings:** ## Full-spectrum refit with a tighter reconstruction margin
- **JSON Receipts/Audits:** `000-campaign-proof.json`
- **DF-THC Factorization (`downloads/top10/04_dennis6886__qcc-verified-circuit-refit-lab/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=1926d8705228`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #5 — `abhirupdas10/re-optimization-of-a-quantum-chemp-33-63201`
- **Title:** Re-Optimization of a Quantum ChemP 33.63201
- **Author:** `ABHIRUP DAS` | **Votes:** `0` | **Output Status:** `ok`
- **Claimed Score:** `33.537096` | **Extracted Metrics:** `{"gm_score": 33.537096}`
- **Notebook:** `code_cells=6`, `markdown_cells=9`, `log_lines=76`, `output_files=2`
- **Data Sources:** `datasets=2`, `kernels=0`
- **Notebook Headings:** # Crossing the One-Norm Kink: Feasible Re-Optimization of a Quantum Chemistry Portfolio | ## 1. Public leaderboard landscape and artifact lineage | ### Reading the comparison | ## 2. Score sensitivity: where optimization effort matters | ## 3. Method: move through the one-norm kink without losing feasibility | ### 3.1 Fixed circuit, constrained weight refit
- **JSON Receipts/Audits:** `receipt.json`
- **DF-THC Factorization (`downloads/top10/05_abhirupdas10__re-optimization-of-a-quantum-chemp-33-63201/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=29874860b2c1`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #6 — `yiyanghhh/vqcc-kink-33-63200`
- **Title:** VQCC Kink 33.63200
- **Author:** `yiyanghhh` | **Votes:** `0` | **Output Status:** `ok`
- **Claimed Score:** `33.537096` | **Extracted Metrics:** `{"gm_score": 33.537096}`
- **Notebook:** `code_cells=6`, `markdown_cells=7`, `log_lines=78`, `output_files=2`
- **Data Sources:** `datasets=2`, `kernels=0`
- **Notebook Headings:** # QCC | Past the One-Norm Kink | LB 33.63200 | ## 1. The leading public notebooks, member by member | ## 2. What one unit of each lever is worth | ## 3. Our improvement: a refit that smooths the one-norm | ## 4. Reproduction: the 18 files, the official verifiers, `submission.zip` | ## 5. The refit, runnable
- **JSON Receipts/Audits:** `receipt.json`
- **DF-THC Factorization (`downloads/top10/06_yiyanghhh__vqcc-kink-33-63200/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=29874860b2c1`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #7 — `abhirupdas10/vqcp-artifact-validation-and-submiss-lb-33-63189`
- **Title:** VQCP: Artifact Validation and Submiss: LB 33.63189
- **Author:** `ABHIRUP DAS` | **Votes:** `1` | **Output Status:** `ok`
- **Claimed Score:** `33.63189` | **Extracted Metrics:** `{"gm_score": 33.63189}`
- **Notebook:** `code_cells=5`, `markdown_cells=8`, `log_lines=75`, `output_files=20`
- **Data Sources:** `datasets=1`, `kernels=0`
- **Notebook Headings:** # Verified Quantum Circuit Portfolio: Artifact Validation and Submission | ## Portfolio snapshot | ## 1. Runtime and artifact discovery | ## 2. Build a clean submission tree | ## 3. Verify artifact identity | ## 4. Run the chemistry acceptance check
- **DF-THC Factorization (`downloads/top10/07_abhirupdas10__vqcp-artifact-validation-and-submiss-lb-33-63189/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=39e4f5824653`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`
- **DF-THC Factorization (`downloads/top10/07_abhirupdas10__vqcp-artifact-validation-and-submiss-lb-33-63189/output/submission/dfthcsos`):** `angles=15`, `npz_sha256=39e4f5824653`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #8 — `maoxin123/qcc-33-632-3-220-ccx-chemistry-loader`
- **Title:** QCC 33.632 | 3,220-CCX Chemistry Loader
- **Author:** `maoxin123` | **Votes:** `25` | **Output Status:** `ok`
- **Claimed Score:** `33.632` | **Extracted Metrics:** `{"invsqrt_cost": 60127.7864, "dqi_cost": 307617949593.16, "dfthcsos_cost": 244114635.98, "gm_score": 33.632}`
- **Notebook:** `code_cells=3`, `markdown_cells=4`, `log_lines=57`, `output_files=1`
- **Data Sources:** `datasets=2`, `kernels=0`
- **Notebook Headings:** # QCC 33.632 | 3,220-CCX Chemistry Loader (`244,114,636`) & `1e-6` BLAS Safety Margin | ### What Changed in Version 5 (`3,223 -> 3,220 CCX/pass`, `-106,366` Chemistry Cost vs Version 4 `33.62697`) | ## Live Official Verification (All Three Tasks, Unmodified Verifiers) | ## Package `submission.zip` & Attribution | ## License & Credits (Apache-2.0)
- **DF-THC Factorization (`downloads/top10/08_maoxin123__qcc-33-632-3-220-ccx-chemistry-loader/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=b324f7ea853e`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #9 — `ramprasadatluri/vqcc-verifier-audited-sota-portfolio`
- **Title:** VQCC: Verifier-Audited SOTA Portfolio
- **Author:** `Ramprasad Atluri` | **Votes:** `1` | **Output Status:** `ok`
- **Claimed Score:** `33.63185` | **Extracted Metrics:** `{"gm_score": 33.63185}`
- **Notebook:** `code_cells=5`, `markdown_cells=2`, `log_lines=75`, `output_files=20`
- **Data Sources:** `datasets=1`, `kernels=0`
- **Notebook Headings:** # Google Verifiable Quantum Circuit Compilation: Verifier-Audited 33.63185 Portfolio | ### Credits & Acknowledgments
- **DF-THC Factorization (`downloads/top10/09_ramprasadatluri__vqcc-verifier-audited-sota-portfolio/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=b324f7ea853e`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`
- **DF-THC Factorization (`downloads/top10/09_ramprasadatluri__vqcc-verifier-audited-sota-portfolio/output/submission/dfthcsos`):** `angles=15`, `npz_sha256=b324f7ea853e`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #10 — `abhirupdas10/vqcp-artifact-validation-and-submission`
- **Title:** VQCP: Artifact Validation and Submission
- **Author:** `ABHIRUP DAS` | **Votes:** `0` | **Output Status:** `ok`
- **Claimed Score:** `33.63185` | **Extracted Metrics:** `{"gm_score": 33.63185}`
- **Notebook:** `code_cells=5`, `markdown_cells=7`, `log_lines=75`, `output_files=20`
- **Data Sources:** `datasets=1`, `kernels=0`
- **Notebook Headings:** # Verified Quantum Compilation: A Multi-Artifact Optimization Study | ## 1. Portfolio at a glance | ## 2. Reproducibility and execution plan | ## 3. Runtime and input discovery | ## 4. Artifact staging and identity validation | ## 5. Chemistry verifier gate
- **DF-THC Factorization (`downloads/top10/10_abhirupdas10__vqcp-artifact-validation-and-submission/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=b324f7ea853e`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`
- **DF-THC Factorization (`downloads/top10/10_abhirupdas10__vqcp-artifact-validation-and-submission/output/submission/dfthcsos`):** `angles=15`, `npz_sha256=b324f7ea853e`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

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
