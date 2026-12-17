# Top-10 Kaggle Entries Analysis Report

- **Competition:** `google-verifiable-quantum-circuit-compilation` (`competitionId=161954`)
- **Analyzed (UTC):** `2026-12-17T12:51:46.577313+00:00`
- **Entries Analyzed:** `10`
- **Harvest coverage:** KNOWN GAPS — do not describe this as an all-files download.
  - datasets/cosmorin/quantum-sim-linalg-cache-v113: skipped_budget.
  - datasets/prvsiyan/vqcc-verified-best-of-circuits-1106a: skipped_budget.
  - datasets/syed3000/vqcc-own-circuit-portfolio: skipped_time_budget.
  - datasets/manwithacat/vqcc-apache-public-circuits: skipped_time_budget.
  - kernels/prvsiyan/verifier-guided-quantum-circuit-optimization: skipped_time_budget.
  - kernels/cosmorin/pinned-v26-chemistry-bundle-byte-identical: skipped_time_budget.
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
  - kernels/lightningv08/33-63281-inverse-sqrt-9-masks-phase-reuse: skipped_limit.
  - kernels/kalidenaiarys/vqcc-33-63299-lb-apex-adaptive-invsqrt-dqi: skipped_limit.
  - kernels/varianceofx/vqcc-eight-control-inverse-shift: skipped_limit.
  - kernels/omralinovtllama/vqcc-chemistry-refit-assignment-guard-c-u: skipped_limit.
  - kernels/ozertuu/google-quantum-ai-vqcc-apex-margin-search: skipped_limit.
  - kernels/goodpjw2008/qcc-past-the-one-norm-kink-lb-33-6390: skipped_limit.
  - kernels/evgendvorkin/google-quantum-ai-deep-eda-with-analogies: skipped_limit.
  - kernels/alexchilton/33-64-lb-which-circuits-survive-private-salt: skipped_limit.
  - kernels/kalidenaiarys/vqcc-33-63922-lb-seven-controls-direct-dqi: skipped_limit.
  - kernels/maoxin123/qcc-33-632-3-220-ccx-chemistry-loader: skipped_limit.
- **Best Public Claimed Score:** `33.64305`
- **Target Private SOTA Score:** `> 35.66331`
- **Required Product Cost-Ratio Multiplier:** `1.1912x` (**`+19.12%`** combined across `invsqrt`, `dqi`, `dfthcsos`)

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
| 1 | `cosmorin/how-to-reach-33-63922-in-quantum-direct-dqi` | 33.63922 | `ok` | 0 | 2 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 2 | `cosmorin/how-to-reach-33-63922-in-quantum-milestone` | 33.63922 | `ok` | 2 | 0 | 0 / 0 / 0 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 3 | `cosmorin/how-to-reach-33-63922-in-quantum-reader-q-a` | 33.63922 | `ok` | 2 | 0 | 0 / 0 / 0 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 4 | `avazaku/gauge-prox-sign-copy-qrom` | N/A | `ok` | 38 | 2 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 5 | `mizeroluckygall/quantum-circuits-gauge-prox-region-dqi` | 33.59200 | `ok` | 64 | 4 | 0 / 0 / 0 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 6 | `areebbb/qai-beyond-the-quantum-frontier-33-64305` | 33.64305 | `ok` | 126 | 7 | 0 / 0 / 0 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 7 | `banany338/vqcc-33-643-explained-circuits-costs-lineage` | 33.64300 | `ok` | 1 | 2 | 0 / 0 / 0 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 8 | `anazemcev/q26z-alder19` | N/A | `ok` | 6 | 7 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 9 | `atakanaldemir/qcc-cost-surface-and-phase-checks` | N/A | `ok` | 35 | 10 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 10 | `kozykappa/vqcc-33-64305-lb-chemistry-refit-5-815e-6` | 33.64305 | `ok` | 108 | 2 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |

---

## 3. Unique Candidate Artifacts & Deduplication Summary

### `invsqrt` (3 unique SHA-256 artifact(s))
- `8dddc177d4af...` referenced by: `cosmorin/how-to-reach-33-63922-in-quantum-direct-dqi`
- `f926b359206a...` referenced by: `avazaku/gauge-prox-sign-copy-qrom`, `atakanaldemir/qcc-cost-surface-and-phase-checks`, `kozykappa/vqcc-33-64305-lb-chemistry-refit-5-815e-6`
- `6b16f16c14ab...` referenced by: `anazemcev/q26z-alder19`

### `dqi` (3 unique SHA-256 artifact(s))
- `6c718bf4dc78...` referenced by: `cosmorin/how-to-reach-33-63922-in-quantum-direct-dqi`
- `d601314dfb34...` referenced by: `avazaku/gauge-prox-sign-copy-qrom`, `anazemcev/q26z-alder19`, `kozykappa/vqcc-33-64305-lb-chemistry-refit-5-815e-6`
- `e24f98be9045...` referenced by: `atakanaldemir/qcc-cost-surface-and-phase-checks`

### `dfthcsos` (5 unique SHA-256 artifact(s))
- `18cf91881913...` referenced by: `cosmorin/how-to-reach-33-63922-in-quantum-direct-dqi`
- `21765733c932...` referenced by: `avazaku/gauge-prox-sign-copy-qrom`
- `2b75c0d252b6...` referenced by: `anazemcev/q26z-alder19`
- `3097f3970f07...` referenced by: `atakanaldemir/qcc-cost-surface-and-phase-checks`
- `e6984b4a5788...` referenced by: `kozykappa/vqcc-33-64305-lb-chemistry-refit-5-815e-6`

---

## 4. Per-Entry Technical Breakdown

### #1 — `cosmorin/how-to-reach-33-63922-in-quantum-direct-dqi`
- **Title:** How to Reach 33.63922 in Quantum: Direct DQI
- **Author:** `cosmorin` | **Votes:** `0` | **Output Status:** `ok`
- **Claimed Score:** `33.63922` | **Extracted Metrics:** `{"gm_score": 33.63922}`
- **Notebook:** `code_cells=10`, `markdown_cells=6`, `log_lines=52`, `output_files=2`
- **Data Sources:** `datasets=1`, `kernels=3`
- **Notebook Headings:** # Seven Controls · Direct DQI and a tighter inverse square root | ## V4 · A quadratic flag with seven controls | ## V3 · How the inputs were chosen | ## Seven Controls V2 · A cheaper inverse shift | ## V1 as a reference | ## How the seventh control works
- **JSON Receipts/Audits:** `verification.json`
- **DF-THC Factorization (`downloads/top10/01_cosmorin__how-to-reach-33-63922-in-quantum-direct-dqi/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=18cf91881913`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #2 — `cosmorin/how-to-reach-33-63922-in-quantum-milestone`
- **Title:** How to Reach 33.63922 in Quantum: Milestone
- **Author:** `cosmorin` | **Votes:** `2` | **Output Status:** `ok`
- **Claimed Score:** `33.63922` | **Extracted Metrics:** `{"gm_score": 33.63922}`
- **Notebook:** `code_cells=10`, `markdown_cells=8`, `log_lines=7`, `output_files=0`
- **Data Sources:** `datasets=1`, `kernels=3`
- **Notebook Headings:** # 33.63922 | Quantum Circuit Compilation — Milestone | # Seven Controls · Direct DQI and a tighter inverse square root | ## V4 · A quadratic flag with seven controls | ## V3 · How the inputs were chosen | ## Seven Controls V2 · A cheaper inverse shift | ## V1 as a reference

### #3 — `cosmorin/how-to-reach-33-63922-in-quantum-reader-q-a`
- **Title:** How to Reach 33.63922 in Quantum: Reader Q&A
- **Author:** `cosmorin` | **Votes:** `2` | **Output Status:** `ok`
- **Claimed Score:** `33.63922` | **Extracted Metrics:** `{"gm_score": 33.63922}`
- **Notebook:** `code_cells=10`, `markdown_cells=8`, `log_lines=7`, `output_files=0`
- **Data Sources:** `datasets=1`, `kernels=3`
- **Notebook Headings:** # 33.63922 | Quantum Circuit Compilation — Reader Q&A | # Seven Controls · Direct DQI and a tighter inverse square root | ## V4 · A quadratic flag with seven controls | ## V3 · How the inputs were chosen | ## Seven Controls V2 · A cheaper inverse shift | ## V1 as a reference

### #4 — `avazaku/gauge-prox-sign-copy-qrom`
- **Title:** Gauge-Prox + Sign-Copy QROM
- **Author:** `Sargis Khachatryan` | **Votes:** `38` | **Output Status:** `ok`
- **Claimed Score:** `None` | **Extracted Metrics:** `{}`
- **Notebook:** `code_cells=5`, `markdown_cells=6`, `log_lines=19`, `output_files=2`
- **Data Sources:** `datasets=0`, `kernels=0`
- **Notebook Headings:** # Gauge-Prox | Region-based DQI and three-product inverse | ## Compare the two decoders on the same verifier inputs | ## Earlier work in V31 | ## Move the inverse phase correction into three existing products | ## Attribution for the V30 baseline | ## Pin both source versions
- **JSON Receipts/Audits:** `candidate-receipt.json`
- **DF-THC Factorization (`downloads/top10/04_avazaku__gauge-prox-sign-copy-qrom/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=21765733c932`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #5 — `mizeroluckygall/quantum-circuits-gauge-prox-region-dqi`
- **Title:** Quantum Circuits | Gauge-Prox Region DQI
- **Author:** `Mizero Lucky Gall` | **Votes:** `64` | **Output Status:** `ok`
- **Claimed Score:** `33.592` | **Extracted Metrics:** `{"gm_score": 33.592}`
- **Notebook:** `code_cells=3`, `markdown_cells=6`, `log_lines=46`, `output_files=4`
- **Data Sources:** `datasets=0`, `kernels=1`
- **Notebook Headings:** # Quantum Circuits | Gauge-Prox Region DQI Fast | ## Licence and credit | ## What's in this release | ## What score to expect | ## Taking the published zip | ## A quick chemistry check
- **JSON Receipts/Audits:** `candidate-receipt.json`

### #6 — `areebbb/qai-beyond-the-quantum-frontier-33-64305`
- **Title:** QAI | Beyond the Quantum Frontier | 33.64305
- **Author:** `Areeb Ali` | **Votes:** `126` | **Output Status:** `ok`
- **Claimed Score:** `33.64305` | **Extracted Metrics:** `{"gm_score": 33.64305}`
- **Notebook:** `code_cells=6`, `markdown_cells=6`, `log_lines=25`, `output_files=7`
- **Data Sources:** `datasets=5`, `kernels=28`
- **Notebook Headings:** # Combine the regional decoder with the Gauge-Prox fit | ## Audit the exact archive | ## Recheck chemistry and match the decoder receipt | ## Compare the measured costs | ## Reproduce the submission | ## Credits and references
- **JSON Receipts/Audits:** `candidate-receipt.json`, `verification.json`

### #7 — `banany338/vqcc-33-643-explained-circuits-costs-lineage`
- **Title:** VQCC 33.643 Explained: Circuits, Costs, Lineage
- **Author:** `banany338` | **Votes:** `1` | **Output Status:** `ok`
- **Claimed Score:** `33.643` | **Extracted Metrics:** `{"gm_score": 33.643}`
- **Notebook:** `code_cells=6`, `markdown_cells=6`, `log_lines=21`, `output_files=2`
- **Data Sources:** `datasets=0`, `kernels=2`
- **Notebook Headings:** # VQCC 33.643 explained: what each circuit is, how it is scored, who built it | ## Version history | ## The competition in one minute | ## What version 4 runs (in short) | ## How to read the version table later | ### Original introduction (avazaku, Gauge-Prox V32)
- **JSON Receipts/Audits:** `candidate-receipt.json`

### #8 — `anazemcev/q26z-alder19`
- **Title:** q26z-alder19
- **Author:** `Artem1410` | **Votes:** `6` | **Output Status:** `ok`
- **Claimed Score:** `None` | **Extracted Metrics:** `{"dqi_qubits": 900}`
- **Notebook:** `code_cells=9`, `markdown_cells=11`, `log_lines=50`, `output_files=7`
- **Data Sources:** `datasets=1`, `kernels=0`
- **Notebook Headings:** # Circuit compilation | Reusing an accumulator to correct a sign | ## Sources and changes | ## Inputs and license | ## Recover the reference files | ## Fixed-angle objective | ## Stabilize the chemistry weights
- **JSON Receipts/Audits:** `braid_receipt.json`, `guard.json`, `sources.json`, `validation.json`
- **DF-THC Factorization (`downloads/top10/08_anazemcev__q26z-alder19/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=2b75c0d252b6`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #9 — `atakanaldemir/qcc-cost-surface-and-phase-checks`
- **Title:** QCC: Cost Surface and Phase Checks
- **Author:** `Atakan Aldemir` | **Votes:** `35` | **Output Status:** `ok`
- **Claimed Score:** `None` | **Extracted Metrics:** `{"invsqrt_cost": 2005409.0, "gm_score": 244110470.21344382}`
- **Notebook:** `code_cells=4`, `markdown_cells=1`, `log_lines=40`, `output_files=10`
- **Data Sources:** `datasets=3`, `kernels=2`
- **Notebook Headings:** # Cost Surface and Phase Checks | ## Recover a measured sign using three existing products | ## Can a different 20-bit test recover a lost sign? | ## How much can a few parity bits tell us? | ## How the 27 products disappear | ## V23 baseline
- **JSON Receipts/Audits:** `dfthcsos-alternate-full.json`, `dfthcsos-full.json`, `dqi-alternate-full.json`, `dqi-full.json`, `invsqrt-alternate-full.json`, `invsqrt-full.json`, `release_audit.json`
- **DF-THC Factorization (`downloads/top10/09_atakanaldemir__qcc-cost-surface-and-phase-checks/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=3097f3970f07`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #10 — `kozykappa/vqcc-33-64305-lb-chemistry-refit-5-815e-6`
- **Title:** VQCC | 33.64305 LB | Chemistry Refit +5.815e-6
- **Author:** `Kydyrbek Kozykorpesh` | **Votes:** `108` | **Output Status:** `ok`
- **Claimed Score:** `33.64305` | **Extracted Metrics:** `{"gm_score": 33.64305}`
- **Notebook:** `code_cells=6`, `markdown_cells=5`, `log_lines=41`, `output_files=2`
- **Data Sources:** `datasets=0`, `kernels=1`
- **Notebook Headings:** # VQCC | 33.64305 · Gauge-Prox chemistry refit | ### 1 · Pin the source and check the archive | ### 2 · Score the unmodified table | ### 3 · Continue from the fitted weights | ### 4 · Verify and package | ## Attribution and changes
- **JSON Receipts/Audits:** `VQCC_3364305_report.json`
- **DF-THC Factorization (`downloads/top10/10_kozykappa__vqcc-33-64305-lb-chemistry-refit-5-815e-6/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=e6984b4a5788`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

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
