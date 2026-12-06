# Top-10 Kaggle Entries Analysis Report

- **Competition:** `google-verifiable-quantum-circuit-compilation` (`competitionId=161954`)
- **Analyzed (UTC):** `2026-12-06T14:27:40.298474+00:00`
- **Entries Analyzed:** `10`
- **Best Public Claimed Score:** `33.62520`
- **Target Private SOTA Score:** `> 35.36103`
- **Required Product Cost-Ratio Multiplier:** `1.1630x` (**`+16.30%`** combined across `invsqrt`, `dqi`, `dfthcsos`)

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
| 1 | `kozykappa/vqcc-33-6252-apex-refit-tightness-audit` | 33.62520 | `ok` | 19 | 20 | 1 / 1 / 2 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 2 | `dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction` | 21.37712 | `ok` | 57 | 2 | 1 / 1 / 1 | minimax / LP rotation tuning, gauge rotation / one-norm refit, loader / QROM / tree compression |
| 3 | `areebbb/qai-trim-the-loader-tune-the-circuit-33-62520` | 33.62520 | `ok` | 96 | 8 | 0 / 0 / 0 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 4 | `ozertuu/google-quantum-ai-vqcc-33-62520-sota-apex` | 33.62520 | `ok` | 105 | 20 | 1 / 1 / 2 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 5 | `mos3santos/quantum-ai-vqcc-33-62520` | 33.62520 | `ok` | 2 | 20 | 1 / 1 / 2 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 6 | `ghazarosbarseghyan91/vqcc-eda-errors-ablation-explainability-etc` | 33.29009 | `empty_output` | 12 | 0 | 0 / 0 / 0 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 7 | `zhurunda/vqcc-verified-sota-portfolio` | 33.62347 | `ok` | 2 | 19 | 1 / 1 / 2 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 8 | `evgendvorkin/google-quantum-ai-deep-eda-with-analogies` | 22.00900 | `ok` | 138 | 2 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 9 | `maoxin123/qcc-33-625-3-224-ccx-chemistry-loader` | 33.62500 | `ok` | 17 | 1 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 10 | `alexchilton/33-63-lb-which-circuits-survive-private-salt` | 33.62347 | `ok` | 112 | 1 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |

---

## 3. Unique Candidate Artifacts & Deduplication Summary

### `invsqrt` (1 unique SHA-256 artifact(s))
- `19ac00a3612d...` referenced by: `kozykappa/vqcc-33-6252-apex-refit-tightness-audit`, `dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction`, `ozertuu/google-quantum-ai-vqcc-33-62520-sota-apex`, `mos3santos/quantum-ai-vqcc-33-62520`, `zhurunda/vqcc-verified-sota-portfolio`, `evgendvorkin/google-quantum-ai-deep-eda-with-analogies`, `maoxin123/qcc-33-625-3-224-ccx-chemistry-loader`, `alexchilton/33-63-lb-which-circuits-survive-private-salt`

### `dqi` (2 unique SHA-256 artifact(s))
- `0af13d330e75...` referenced by: `kozykappa/vqcc-33-6252-apex-refit-tightness-audit`, `dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction`, `ozertuu/google-quantum-ai-vqcc-33-62520-sota-apex`, `mos3santos/quantum-ai-vqcc-33-62520`, `zhurunda/vqcc-verified-sota-portfolio`, `alexchilton/33-63-lb-which-circuits-survive-private-salt`
- `3fb3bafb43fe...` referenced by: `evgendvorkin/google-quantum-ai-deep-eda-with-analogies`, `maoxin123/qcc-33-625-3-224-ccx-chemistry-loader`

### `dfthcsos` (3 unique SHA-256 artifact(s))
- `2324e5f4447d...` referenced by: `kozykappa/vqcc-33-6252-apex-refit-tightness-audit`, `kozykappa/vqcc-33-6252-apex-refit-tightness-audit`, `dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction`, `ozertuu/google-quantum-ai-vqcc-33-62520-sota-apex`, `ozertuu/google-quantum-ai-vqcc-33-62520-sota-apex`, `mos3santos/quantum-ai-vqcc-33-62520`, `mos3santos/quantum-ai-vqcc-33-62520`, `alexchilton/33-63-lb-which-circuits-survive-private-salt`
- `f39f4d3bdb00...` referenced by: `zhurunda/vqcc-verified-sota-portfolio`, `zhurunda/vqcc-verified-sota-portfolio`, `maoxin123/qcc-33-625-3-224-ccx-chemistry-loader`
- `47553ebb648f...` referenced by: `evgendvorkin/google-quantum-ai-deep-eda-with-analogies`

---

## 4. Per-Entry Technical Breakdown

### #1 — `kozykappa/vqcc-33-6252-apex-refit-tightness-audit`
- **Title:** VQCC 33.6252 | Apex Refit + Tightness Audit
- **Author:** `Kydyrbek Kozykorpesh` | **Votes:** `19` | **Output Status:** `ok`
- **Claimed Score:** `33.6252` | **Extracted Metrics:** `{"gm_score": 33.6252}`
- **Notebook:** `code_cells=10`, `markdown_cells=5`, `log_lines=85`, `output_files=20`
- **Data Sources:** `datasets=1`, `kernels=0`
- **Notebook Headings:** # VQCC 33.6252 | SOTA Apex + Tightness Audit (credited fork) | ## Where the frontier was tight (measured by kozykappa on the 33.62341 to 33.62347 files) | ## Parent notebook description (ozertuu's original text) | ### Google Quantum AI VQCC 33.62520 SOTA Apex | ### Portfolio Summary (Public LB: **33.62520**) | ### Progression Milestones
- **JSON Receipts/Audits:** `tightness_audit.json`
- **DF-THC Factorization (`downloads/top10/01_kozykappa__vqcc-33-6252-apex-refit-tightness-audit/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=2324e5f4447d`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`
- **DF-THC Factorization (`downloads/top10/01_kozykappa__vqcc-33-6252-apex-refit-tightness-audit/output/submission/dfthcsos`):** `angles=15`, `npz_sha256=2324e5f4447d`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #2 — `dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction`
- **Title:** Quantum Circuits 21.37712 | Fused DQI Reproduction
- **Author:** `奶龙` | **Votes:** `57` | **Output Status:** `ok`
- **Claimed Score:** `21.37712` | **Extracted Metrics:** `{"gm_score": 21.37712}`
- **Notebook:** `code_cells=2`, `markdown_cells=2`, `log_lines=18`, `output_files=2`
- **Data Sources:** `datasets=0`, `kernels=1`
- **Notebook Headings:** ## Short loader with a 5e-7 chemistry fitting margin
- **JSON Receipts/Audits:** `000-campaign-proof.json`
- **DF-THC Factorization (`downloads/top10/02_dennis6886__quantum-circuits-21-37712-fused-dqi-reproduction/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=2324e5f4447d`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #3 — `areebbb/qai-trim-the-loader-tune-the-circuit-33-62520`
- **Title:** QAI | Trim the Loader, Tune the Circuit | 33.62520
- **Author:** `Areeb Ali` | **Votes:** `96` | **Output Status:** `ok`
- **Claimed Score:** `33.6252` | **Extracted Metrics:** `{"gm_score": 33.6252}`
- **Notebook:** `code_cells=3`, `markdown_cells=6`, `log_lines=23`, `output_files=8`
- **Data Sources:** `datasets=5`, `kernels=20`
- **Notebook Headings:** # Trim the loader, tune the circuit | ## Audit the archive first | ## Validate the chemistry on the exact archive | ## Error analysis and portfolio selection | ## Conclusions and fresh-run instructions | ## Credits and references
- **JSON Receipts/Audits:** `chemistry-verification.json`

### #4 — `ozertuu/google-quantum-ai-vqcc-33-62520-sota-apex`
- **Title:** Google Quantum AI VQCC 33.62520 SOTA Apex
- **Author:** `Ertuğrul Özer` | **Votes:** `105` | **Output Status:** `ok`
- **Claimed Score:** `33.6252` | **Extracted Metrics:** `{"gm_score": 33.6252}`
- **Notebook:** `code_cells=5`, `markdown_cells=2`, `log_lines=75`, `output_files=20`
- **Data Sources:** `datasets=1`, `kernels=0`
- **Notebook Headings:** # Google Quantum AI VQCC 33.62520 SOTA Apex | ### Portfolio Summary (Public LB: **33.62520**) | ### Progression Milestones | ### Credits & Acknowledgments
- **DF-THC Factorization (`downloads/top10/04_ozertuu__google-quantum-ai-vqcc-33-62520-sota-apex/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=2324e5f4447d`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`
- **DF-THC Factorization (`downloads/top10/04_ozertuu__google-quantum-ai-vqcc-33-62520-sota-apex/output/submission/dfthcsos`):** `angles=15`, `npz_sha256=2324e5f4447d`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #5 — `mos3santos/quantum-ai-vqcc-33-62520`
- **Title:** Quantum AI VQCC -33.62520
- **Author:** `Márcio Santos` | **Votes:** `2` | **Output Status:** `ok`
- **Claimed Score:** `33.6252` | **Extracted Metrics:** `{"gm_score": 33.6252}`
- **Notebook:** `code_cells=6`, `markdown_cells=0`, `log_lines=127`, `output_files=20`
- **Data Sources:** `datasets=1`, `kernels=0`
- **DF-THC Factorization (`downloads/top10/05_mos3santos__quantum-ai-vqcc-33-62520/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=2324e5f4447d`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`
- **DF-THC Factorization (`downloads/top10/05_mos3santos__quantum-ai-vqcc-33-62520/output/submission/dfthcsos`):** `angles=15`, `npz_sha256=2324e5f4447d`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #6 — `ghazarosbarseghyan91/vqcc-eda-errors-ablation-explainability-etc`
- **Title:** VQCC EDA, errors, ablation, explainability, etc
- **Author:** `Ghazaros Barseghyan` | **Votes:** `12` | **Output Status:** `empty_output`
- **Claimed Score:** `33.29009` | **Extracted Metrics:** `{"gm_score": 33.29009}`
- **Notebook:** `code_cells=20`, `markdown_cells=23`, `log_lines=0`, `output_files=0`
- **Data Sources:** `datasets=1`, `kernels=3`
- **Notebook Headings:** # VQCC 33.62347: EDA, hypotheses, error analysis, ablation, drift and explainability | ## 1. Score anatomy | ### 1.1 Leaderboard drift | ## 2. EDA | ### 2.1 The circuits | ### 2.2 The chemistry word table

### #7 — `zhurunda/vqcc-verified-sota-portfolio`
- **Title:** VQCC Verified SOTA Portfolio
- **Author:** `ZhuRunda` | **Votes:** `2` | **Output Status:** `ok`
- **Claimed Score:** `33.62347` | **Extracted Metrics:** `{"gm_score": 33.62347}`
- **Notebook:** `code_cells=4`, `markdown_cells=1`, `log_lines=134`, `output_files=19`
- **Data Sources:** `datasets=1`, `kernels=0`
- **Notebook Headings:** # Google Quantum AI - Verifiable Quantum Circuit Compilation (33.62347 SOTA Portfolio)
- **DF-THC Factorization (`downloads/top10/07_zhurunda__vqcc-verified-sota-portfolio/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=f39f4d3bdb00`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`
- **DF-THC Factorization (`downloads/top10/07_zhurunda__vqcc-verified-sota-portfolio/output/submission/dfthcsos`):** `angles=15`, `npz_sha256=f39f4d3bdb00`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #8 — `evgendvorkin/google-quantum-ai-deep-eda-with-analogies`
- **Title:** 🧠 Google Quantum AI | Deep EDA with Analogies
- **Author:** `Дворкин Евгений Владимирович` | **Votes:** `138` | **Output Status:** `ok`
- **Claimed Score:** `22.009` | **Extracted Metrics:** `{"gm_score": 22.009}`
- **Notebook:** `code_cells=16`, `markdown_cells=37`, `log_lines=56`, `output_files=2`
- **Data Sources:** `datasets=1`, `kernels=0`
- **Notebook Headings:** ## <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;bo | ## <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;bo | ## <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;bo | ## <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;bo | # <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;bor | ## <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;bo
- **JSON Receipts/Audits:** `ASTRA_HANDOFF.json`
- **DF-THC Factorization (`downloads/top10/08_evgendvorkin__google-quantum-ai-deep-eda-with-analogies/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=47553ebb648f`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #9 — `maoxin123/qcc-33-625-3-224-ccx-chemistry-loader`
- **Title:** QCC 33.625 | 3,224-CCX Chemistry Loader
- **Author:** `maoxin123` | **Votes:** `17` | **Output Status:** `ok`
- **Claimed Score:** `33.625` | **Extracted Metrics:** `{"invsqrt_cost": 60127.7864, "dqi_cost": 306423123329.59, "dfthcsos_cost": 244258991.93, "gm_score": 33.625}`
- **Notebook:** `code_cells=3`, `markdown_cells=4`, `log_lines=51`, `output_files=1`
- **Data Sources:** `datasets=2`, `kernels=0`
- **Notebook Headings:** # QCC 33.625 | 3,224-CCX Chemistry Loader & 1e-6 Margin | ## Live Official Verification (All Three Tasks, Unmodified Verifiers) | ## Package `submission.zip` & Attribution | ## License & Credits (Apache-2.0)
- **DF-THC Factorization (`downloads/top10/09_maoxin123__qcc-33-625-3-224-ccx-chemistry-loader/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=f39f4d3bdb00`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #10 — `alexchilton/33-63-lb-which-circuits-survive-private-salt`
- **Title:** 33.63 LB | Which Circuits Survive Private Salt?
- **Author:** `alex chilton` | **Votes:** `112` | **Output Status:** `ok`
- **Claimed Score:** `33.62347` | **Extracted Metrics:** `{"gm_score": 33.62347}`
- **Notebook:** `code_cells=4`, `markdown_cells=6`, `log_lines=112`, `output_files=1`
- **Data Sources:** `datasets=5`, `kernels=44`
- **Notebook Headings:** # 33.63 LB | Which Circuits Survive Private Salt? | ## Where we are | ## Board score by notebook version | ## The portfolio this notebook submits | ## Which circuits survive another salt | ## Credits
- **DF-THC Factorization (`downloads/top10/10_alexchilton__33-63-lb-which-circuits-survive-private-salt/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=2324e5f4447d`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

---

## 5. Bottlenecks, Private-Salt Risk & Optimization Strategy (`> 35.36103`)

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
  - `dqi` `0` failed shots across all tested salts (`worst_salt_gm_score > 35.36103`).
