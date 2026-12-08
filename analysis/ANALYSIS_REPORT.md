# Top-10 Kaggle Entries Analysis Report

- **Competition:** `google-verifiable-quantum-circuit-compilation` (`competitionId=161954`)
- **Analyzed (UTC):** `2026-12-08T04:25:17.706715+00:00`
- **Entries Analyzed:** `10`
- **Best Public Claimed Score:** `33.62521`
- **Target Private SOTA Score:** `> 35.49916`
- **Required Product Cost-Ratio Multiplier:** `1.1767x` (**`+17.67%`** combined across `invsqrt`, `dqi`, `dfthcsos`)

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
| 1 | `prvsiyan/verifier-guided-quantum-circuit-optimization` | 33.62502 | `ok` | 92 | 87 | 1 / 2 / 5 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 2 | `kozykappa/vqcc-33-62521-sota-apex-tightness-audit` | 33.62521 | `ok` | 50 | 20 | 1 / 1 / 2 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 3 | `dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction` | 21.37712 | `ok` | 63 | 2 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 4 | `areebbb/qai-trim-the-loader-tune-the-circuit-33-62521` | 33.62521 | `ok` | 102 | 10 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 5 | `alexchilton/33-63-lb-which-circuits-survive-private-salt` | 33.62347 | `ok` | 118 | 1 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 6 | `ozertuu/google-quantum-ai-vqcc-33-62521-sota-apex` | 33.62521 | `ok` | 111 | 20 | 1 / 1 / 2 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 7 | `mzishran/google-quantum-ai-short-loader-and-exact-refit` | 33.62502 | `ok` | 27 | 4 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 8 | `mizeroluckygall/quantum-circuits-33-62521-one-norm-kink-loader` | 33.62502 | `ok` | 57 | 4 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 9 | `ghazarosbarseghyan91/vqcc-eda-errors-ablation-explainability-etc` | 33.29009 | `empty_output` | 19 | 0 | 0 / 0 / 0 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 10 | `lestep/vqcc-hybrid-v36` | 33.29000 | `ok` | 4 | 97 | 1 / 1 / 4 | qubit compaction / wire reuse, gauge rotation / one-norm refit, loader / QROM / tree compression |

---

## 3. Unique Candidate Artifacts & Deduplication Summary

### `invsqrt` (1 unique SHA-256 artifact(s))
- `19ac00a3612d...` referenced by: `prvsiyan/verifier-guided-quantum-circuit-optimization`, `kozykappa/vqcc-33-62521-sota-apex-tightness-audit`, `dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction`, `areebbb/qai-trim-the-loader-tune-the-circuit-33-62521`, `alexchilton/33-63-lb-which-circuits-survive-private-salt`, `ozertuu/google-quantum-ai-vqcc-33-62521-sota-apex`, `mzishran/google-quantum-ai-short-loader-and-exact-refit`, `mizeroluckygall/quantum-circuits-33-62521-one-norm-kink-loader`, `lestep/vqcc-hybrid-v36`

### `dqi` (2 unique SHA-256 artifact(s))
- `0af13d330e75...` referenced by: `prvsiyan/verifier-guided-quantum-circuit-optimization`, `kozykappa/vqcc-33-62521-sota-apex-tightness-audit`, `dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction`, `areebbb/qai-trim-the-loader-tune-the-circuit-33-62521`, `alexchilton/33-63-lb-which-circuits-survive-private-salt`, `ozertuu/google-quantum-ai-vqcc-33-62521-sota-apex`, `mzishran/google-quantum-ai-short-loader-and-exact-refit`, `mizeroluckygall/quantum-circuits-33-62521-one-norm-kink-loader`, `lestep/vqcc-hybrid-v36`
- `3fb3bafb43fe...` referenced by: `prvsiyan/verifier-guided-quantum-circuit-optimization`

### `dfthcsos` (5 unique SHA-256 artifact(s))
- `c31683db370d...` referenced by: `prvsiyan/verifier-guided-quantum-circuit-optimization`, `prvsiyan/verifier-guided-quantum-circuit-optimization`, `prvsiyan/verifier-guided-quantum-circuit-optimization`
- `27ee56ef7383...` referenced by: `prvsiyan/verifier-guided-quantum-circuit-optimization`
- `91b65cdf2bee...` referenced by: `prvsiyan/verifier-guided-quantum-circuit-optimization`
- `738527f3287c...` referenced by: `kozykappa/vqcc-33-62521-sota-apex-tightness-audit`, `kozykappa/vqcc-33-62521-sota-apex-tightness-audit`, `areebbb/qai-trim-the-loader-tune-the-circuit-33-62521`, `alexchilton/33-63-lb-which-circuits-survive-private-salt`, `ozertuu/google-quantum-ai-vqcc-33-62521-sota-apex`, `ozertuu/google-quantum-ai-vqcc-33-62521-sota-apex`, `mzishran/google-quantum-ai-short-loader-and-exact-refit`, `mizeroluckygall/quantum-circuits-33-62521-one-norm-kink-loader`, `lestep/vqcc-hybrid-v36`, `lestep/vqcc-hybrid-v36`, `lestep/vqcc-hybrid-v36`, `lestep/vqcc-hybrid-v36`
- `556125f9099b...` referenced by: `dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction`

---

## 4. Per-Entry Technical Breakdown

### #1 — `prvsiyan/verifier-guided-quantum-circuit-optimization`
- **Title:** Verifier-Guided Quantum Circuit Optimization
- **Author:** `prvsiyan` | **Votes:** `92` | **Output Status:** `ok`
- **Claimed Score:** `33.62502` | **Extracted Metrics:** `{"gm_score": 33.62502}`
- **Notebook:** `code_cells=24`, `markdown_cells=26`, `log_lines=56`, `output_files=87`
- **Data Sources:** `datasets=2`, `kernels=2`
- **Notebook Headings:** # Verifier-Guided Quantum Circuit Optimization | ## How the score works | ## The three components | ## Engine 1 and 2: the inventory, by content | ## Engine 3: verification by the official verifiers | ## Engine 4: choosing the cheapest set
- **JSON Receipts/Audits:** `receipts/archive_members.json`, `receipts/chem-c9acd09670a8.json`, `receipts/chem-eeba4a216932.json`, `receipts/chem-f7b128e93247.json`, `receipts/dqi-0af7b819b629.json`, `receipts/dqi-7d9cf9ccaad7.json`, `receipts/invsqrt-6eb84a6c9fd8.json`, `receipts/ledger.json`, `receipts/verification.json`
- **DF-THC Factorization (`downloads/top10/01_prvsiyan__verifier-guided-quantum-circuit-optimization/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=c31683db370d`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`
- **DF-THC Factorization (`downloads/top10/01_prvsiyan__verifier-guided-quantum-circuit-optimization/output/candidates/c9acd09670a8/dfthcsos`):** `angles=15`, `npz_sha256=27ee56ef7383`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`
- **DF-THC Factorization (`downloads/top10/01_prvsiyan__verifier-guided-quantum-circuit-optimization/output/candidates/eeba4a216932/dfthcsos`):** `angles=15`, `npz_sha256=c31683db370d`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`
- **DF-THC Factorization (`downloads/top10/01_prvsiyan__verifier-guided-quantum-circuit-optimization/output/candidates/f7b128e93247/dfthcsos`):** `angles=15`, `npz_sha256=91b65cdf2bee`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`
- **DF-THC Factorization (`downloads/top10/01_prvsiyan__verifier-guided-quantum-circuit-optimization/output/final_check/dfthcsos`):** `angles=15`, `npz_sha256=c31683db370d`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #2 — `kozykappa/vqcc-33-62521-sota-apex-tightness-audit`
- **Title:** VQCC 33.62521 | SOTA Apex + Tightness Audit
- **Author:** `Kydyrbek Kozykorpesh` | **Votes:** `50` | **Output Status:** `ok`
- **Claimed Score:** `33.62521` | **Extracted Metrics:** `{"gm_score": 33.62521}`
- **Notebook:** `code_cells=10`, `markdown_cells=5`, `log_lines=85`, `output_files=20`
- **Data Sources:** `datasets=1`, `kernels=0`
- **Notebook Headings:** # VQCC 33.62521 | SOTA Apex + Tightness Audit (credited fork) | ## Where the frontier was tight (measured by kozykappa on the 33.62341 to 33.62347 files) | ## Parent notebook description (ozertuu's original text) | ### Google Quantum AI VQCC 33.62521 SOTA Apex | ### Portfolio Summary (Public LB: **33.62521**) | ### Progression Milestones
- **JSON Receipts/Audits:** `tightness_audit.json`
- **DF-THC Factorization (`downloads/top10/02_kozykappa__vqcc-33-62521-sota-apex-tightness-audit/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=738527f3287c`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`
- **DF-THC Factorization (`downloads/top10/02_kozykappa__vqcc-33-62521-sota-apex-tightness-audit/output/submission/dfthcsos`):** `angles=15`, `npz_sha256=738527f3287c`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #3 — `dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction`
- **Title:** Quantum Circuits 21.37712 | Fused DQI Reproduction
- **Author:** `奶龙` | **Votes:** `63` | **Output Status:** `ok`
- **Claimed Score:** `21.37712` | **Extracted Metrics:** `{"gm_score": 21.37712}`
- **Notebook:** `code_cells=2`, `markdown_cells=2`, `log_lines=22`, `output_files=2`
- **Data Sources:** `datasets=0`, `kernels=1`
- **Notebook Headings:** ## Short loader · reconstruction margin 7.5e-12 Ha
- **JSON Receipts/Audits:** `000-campaign-proof.json`
- **DF-THC Factorization (`downloads/top10/03_dennis6886__quantum-circuits-21-37712-fused-dqi-reproduction/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=556125f9099b`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #4 — `areebbb/qai-trim-the-loader-tune-the-circuit-33-62521`
- **Title:** QAI | Trim the Loader, Tune the Circuit | 33.62521
- **Author:** `Areeb Ali` | **Votes:** `102` | **Output Status:** `ok`
- **Claimed Score:** `33.62521` | **Extracted Metrics:** `{"gm_score": 33.62521}`
- **Notebook:** `code_cells=6`, `markdown_cells=6`, `log_lines=26`, `output_files=10`
- **Data Sources:** `datasets=5`, `kernels=20`
- **Notebook Headings:** # Trim the loader, tune the circuit | ## Audit the archive first | ## Validate the chemistry on the exact archive | ## Error analysis and portfolio selection | ## Conclusions and fresh-run instructions | ## Credits and references
- **JSON Receipts/Audits:** `chemistry-verification.json`, `crossover-verification.json`, `v8-verification.json`
- **DF-THC Factorization (`downloads/top10/04_areebbb__qai-trim-the-loader-tune-the-circuit-33-62521/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=738527f3287c`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #5 — `alexchilton/33-63-lb-which-circuits-survive-private-salt`
- **Title:** 33.63 LB | Which Circuits Survive Private Salt?
- **Author:** `alex chilton` | **Votes:** `118` | **Output Status:** `ok`
- **Claimed Score:** `33.62347` | **Extracted Metrics:** `{"gm_score": 33.62347}`
- **Notebook:** `code_cells=4`, `markdown_cells=6`, `log_lines=114`, `output_files=1`
- **Data Sources:** `datasets=5`, `kernels=43`
- **Notebook Headings:** # 33.63 LB | Which Circuits Survive Private Salt? | ## Where we are | ## Board score by notebook version | ## The portfolio this notebook submits | ## Which circuits survive another salt | ## Credits
- **DF-THC Factorization (`downloads/top10/05_alexchilton__33-63-lb-which-circuits-survive-private-salt/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=738527f3287c`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #6 — `ozertuu/google-quantum-ai-vqcc-33-62521-sota-apex`
- **Title:** Google Quantum AI VQCC 33.62521 SOTA Apex
- **Author:** `Ertuğrul Özer` | **Votes:** `111` | **Output Status:** `ok`
- **Claimed Score:** `33.62521` | **Extracted Metrics:** `{"gm_score": 33.62521}`
- **Notebook:** `code_cells=5`, `markdown_cells=2`, `log_lines=75`, `output_files=20`
- **Data Sources:** `datasets=1`, `kernels=0`
- **Notebook Headings:** # Google Quantum AI VQCC 33.62521 SOTA Apex | ### Portfolio Summary (Public LB: **33.62521**) | ### Progression Milestones | ### Credits & Acknowledgments
- **DF-THC Factorization (`downloads/top10/06_ozertuu__google-quantum-ai-vqcc-33-62521-sota-apex/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=738527f3287c`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`
- **DF-THC Factorization (`downloads/top10/06_ozertuu__google-quantum-ai-vqcc-33-62521-sota-apex/output/submission/dfthcsos`):** `angles=15`, `npz_sha256=738527f3287c`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #7 — `mzishran/google-quantum-ai-short-loader-and-exact-refit`
- **Title:** Google Quantum AI | Short Loader and Exact Refit
- **Author:** `Mirza Ishran` | **Votes:** `27` | **Output Status:** `ok`
- **Claimed Score:** `33.625024` | **Extracted Metrics:** `{"gm_score": 33.62521}`
- **Notebook:** `code_cells=3`, `markdown_cells=4`, `log_lines=59`, `output_files=4`
- **Data Sources:** `datasets=3`, `kernels=2`
- **Notebook Headings:** # Google Quantum AI | Short Loader and Exact Refit | ## What moved the score | ## Verify and export | ## Credits & References
- **JSON Receipts/Audits:** `verification.json`
- **DF-THC Factorization (`downloads/top10/07_mzishran__google-quantum-ai-short-loader-and-exact-refit/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=738527f3287c`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #8 — `mizeroluckygall/quantum-circuits-33-62521-one-norm-kink-loader`
- **Title:** Quantum Circuits | 33.62521 One-Norm Kink Loader
- **Author:** `Mizero Lucky Gall` | **Votes:** `57` | **Output Status:** `ok`
- **Claimed Score:** `33.625024` | **Extracted Metrics:** `{"gm_score": 33.625024}`
- **Notebook:** `code_cells=7`, `markdown_cells=9`, `log_lines=76`, `output_files=4`
- **Data Sources:** `datasets=2`, `kernels=0`
- **Notebook Headings:** # Quantum Circuits | 33.62521 One-Norm Kink Loader | ## The headline figure | ## Licence and credit | ## The weight sets | ## What's new in version 7: a re-draw of the DQI | ## What's new in version 8: maoxin123's loader 11
- **JSON Receipts/Audits:** `receipt.json`
- **DF-THC Factorization (`downloads/top10/08_mizeroluckygall__quantum-circuits-33-62521-one-norm-kink-loader/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=738527f3287c`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #9 — `ghazarosbarseghyan91/vqcc-eda-errors-ablation-explainability-etc`
- **Title:** VQCC EDA, errors, ablation, explainability, etc
- **Author:** `Ghazaros Barseghyan` | **Votes:** `19` | **Output Status:** `empty_output`
- **Claimed Score:** `33.29009` | **Extracted Metrics:** `{"gm_score": 33.29009}`
- **Notebook:** `code_cells=20`, `markdown_cells=23`, `log_lines=0`, `output_files=0`
- **Data Sources:** `datasets=1`, `kernels=0`
- **Notebook Headings:** # VQCC 33.62521: EDA, hypotheses, error analysis, ablation, drift and explainability | ## 1. Score anatomy | ### 1.1 Leaderboard drift | ## 2. EDA | ### 2.1 The circuits | ### 2.2 The chemistry word table

### #10 — `lestep/vqcc-hybrid-v36`
- **Title:** VQCC  Hybrid V36
- **Author:** `Leonid Stepanov` | **Votes:** `4` | **Output Status:** `ok`
- **Claimed Score:** `33.29` | **Extracted Metrics:** `{"gm_score": 244258684.73074841}`
- **Notebook:** `code_cells=1`, `markdown_cells=2`, `log_lines=311`, `output_files=97`
- **Data Sources:** `datasets=0`, `kernels=5`
- **JSON Receipts/Audits:** `_res_alexchilton_dfthcsos_default.json`, `_res_alexchilton_dfthcsos_private_alpha.json`, `_res_alexchilton_dfthcsos_private_beta.json`, `_res_alexchilton_dfthcsos_private_gamma.json`, `_res_alexchilton_dqi_default.json`, `_res_alexchilton_dqi_private_alpha.json`, `_res_alexchilton_dqi_private_beta.json`, `_res_alexchilton_dqi_private_gamma.json`, `_res_alexchilton_invsqrt_default.json`, `_res_alexchilton_invsqrt_private_alpha.json`, `_res_alexchilton_invsqrt_private_beta.json`, `_res_alexchilton_invsqrt_private_gamma.json`, `_res_goodpjw2008_dfthcsos_default.json`, `_res_goodpjw2008_dfthcsos_private_alpha.json`, `_res_goodpjw2008_dfthcsos_private_beta.json`, `_res_goodpjw2008_dfthcsos_private_gamma.json`, `_res_goodpjw2008_dqi_default.json`, `_res_goodpjw2008_dqi_private_alpha.json`, `_res_goodpjw2008_dqi_private_beta.json`, `_res_goodpjw2008_dqi_private_gamma.json`, `_res_goodpjw2008_invsqrt_default.json`, `_res_goodpjw2008_invsqrt_private_alpha.json`, `_res_goodpjw2008_invsqrt_private_beta.json`, `_res_goodpjw2008_invsqrt_private_gamma.json`, `_res_hybrid_dfthcsos_default.json`, `_res_hybrid_dfthcsos_private_alpha.json`, `_res_hybrid_dfthcsos_private_beta.json`, `_res_hybrid_dfthcsos_private_gamma.json`, `_res_hybrid_dqi_default.json`, `_res_hybrid_dqi_private_alpha.json`, `_res_hybrid_dqi_private_beta.json`, `_res_hybrid_dqi_private_gamma.json`, `_res_hybrid_invsqrt_default.json`, `_res_hybrid_invsqrt_private_alpha.json`, `_res_hybrid_invsqrt_private_beta.json`, `_res_hybrid_invsqrt_private_gamma.json`, `verified_cache.json`
- **DF-THC Factorization (`downloads/top10/10_lestep__vqcc-hybrid-v36/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=738527f3287c`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`
- **DF-THC Factorization (`downloads/top10/10_lestep__vqcc-hybrid-v36/output/hybrid/dfthcsos`):** `angles=15`, `npz_sha256=738527f3287c`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`
- **DF-THC Factorization (`downloads/top10/10_lestep__vqcc-hybrid-v36/output/portfolios/alexchilton/dfthcsos`):** `angles=15`, `npz_sha256=738527f3287c`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`
- **DF-THC Factorization (`downloads/top10/10_lestep__vqcc-hybrid-v36/output/portfolios/goodpjw2008/dfthcsos`):** `angles=15`, `npz_sha256=738527f3287c`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

---

## 5. Bottlenecks, Private-Salt Risk & Optimization Strategy (`> 35.49916`)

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
  - `dqi` `0` failed shots across all tested salts; together with the other task costs this must yield `worst_salt_gm_score > 35.49916`.
