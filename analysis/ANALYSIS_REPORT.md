# Top-10 Kaggle Entries Analysis Report

- **Competition:** `google-verifiable-quantum-circuit-compilation` (`competitionId=161954`)
- **Analyzed (UTC):** `2026-12-10T05:26:14.085241+00:00`
- **Entries Analyzed:** `10`
- **Harvest coverage:** KNOWN GAPS — do not describe this as an all-files download.
  - alexchilton/33-63-lb-which-circuits-survive-private-salt: kernel skipped.
  - mizeroluckygall/quantum-circuits-33-62699-cost-surface-release: kernel skipped.
  - goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62699: kernel skipped.
  - ranjeet258/google-quantum-ai: kernel skipped.
  - mos3santos/quantum-ai-vqcc-33-625: kernel skipped.
  - datasets/konradbhopenottaken/qcc-light-mu-selector-dqi: error.
  - datasets/aaronflouro/vqcc-33-62172-bundle: error.
  - datasets/prvsiyan/vqcc-verified-best-of-circuits-1106a: error.
  - datasets/heliosli/qcc-circuits-live: error.
  - datasets/maoxin123/qcc-dqi-392k-toffoli-decoder: error.
  - datasets/syed3000/vqcc-own-circuit-portfolio: error.
  - datasets/manwithacat/vqcc-apache-public-circuits: error.
  - kernels/maoxin123/qcc-v25-coded-word-chemistry: error.
  - kernels/atakanaldemir/qcc-gap-3-residue-repair-and-c43-native-compiler: error.
  - kernels/mizeroluckygall/quantum-circuits-28-06-stack-4028-chemistry: error.
  - kernels/atakanaldemir/qcc-terminal-readout-and-phase-folds: error.
  - kernels/maoxin123/qcc-v27-a-44-qubit-invsqrt-on-the-28-09-frontier: error.
  - kernels/asteriospanoras/qcc-28-18084-could-be-top-1-public-try-it: error.
  - kernels/boristown/vqcc-33-102-lb-dag-splicing-visual-guide: error.
  - kernels/leotang09/vqcc-t7421-submission: error.
  - kernels/mizeroluckygall/qcc-chemistry-37q-invsqrt: error.
  - kernels/maoxin123/qcc-33-314-37-qubit-invsqrt-at-60-639: error.
  - kernels/konradbhopenottaken/qcc-best-per-task-merge-lb-33-31051: error.
  - kernels/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-62285: error.
  - kernels/manwithacat/vqcc-hedge-wizardry-notebook: error.
  - kernels/evgendvorkin/google-quantum-ai-deep-eda-with-analogies: error.
  - kernels/goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62699: error.
  - kernels/dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction: error.
  - kernels/alexchilton/33-63-lb-which-circuits-survive-private-salt: error.
  - kernels/manwithacat/dfthc-refit: error.
- **Best Public Claimed Score:** `33.63200`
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
| 1 | `ozertuu/google-quantum-ai-vqcc-33-63185-sota-apex` | 33.63185 | `ok` | 114 | 20 | 1 / 1 / 2 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 2 | `maoxin123/qcc-33-632-3-220-ccx-chemistry-loader` | 33.63200 | `ok` | 22 | 1 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 3 | `leoprovorov/the-unbearable-lightness-of-quantum-circuits` | 33.53209 | `ok` | 39 | 2 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 4 | `thomasgamet/quantum-attempt-reset` | 33.62700 | `ok` | 23 | 48 | 1 / 1 / 2 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 5 | `areebbb/qai-trim-the-loader-tune-the-circuit-33-62699` | 33.62699 | `ok` | 103 | 3 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 6 | `mzishran/google-quantum-ai-verified-loader-refit` | 33.62525 | `ok` | 30 | 2 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 7 | `atakanaldemir/qcc-cost-surface-and-phase-checks` | N/A | `ok` | 30 | 7 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 8 | `kalidenaiarys/vqcc-verified-circuit-refinement-33-62699-lb` | 33.62699 | `ok` | 43 | 2 | 1 / 1 / 1 | qubit compaction / wire reuse, gauge rotation / one-norm refit, loader / QROM / tree compression |
| 9 | `abhirupdas10/verified-quantum-compilation-lb-33-62697` | 33.62697 | `ok` | 1 | 20 | 1 / 1 / 2 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 10 | `avazaku/gauge-prox-sign-copy-qrom` | 22.70105 | `ok` | 16 | 17 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |

---

## 3. Unique Candidate Artifacts & Deduplication Summary

### `invsqrt` (1 unique SHA-256 artifact(s))
- `19ac00a3612d...` referenced by: `ozertuu/google-quantum-ai-vqcc-33-63185-sota-apex`, `maoxin123/qcc-33-632-3-220-ccx-chemistry-loader`, `leoprovorov/the-unbearable-lightness-of-quantum-circuits`, `thomasgamet/quantum-attempt-reset`, `areebbb/qai-trim-the-loader-tune-the-circuit-33-62699`, `mzishran/google-quantum-ai-verified-loader-refit`, `atakanaldemir/qcc-cost-surface-and-phase-checks`, `kalidenaiarys/vqcc-verified-circuit-refinement-33-62699-lb`, `abhirupdas10/verified-quantum-compilation-lb-33-62697`, `avazaku/gauge-prox-sign-copy-qrom`

### `dqi` (2 unique SHA-256 artifact(s))
- `d856de9bbe02...` referenced by: `ozertuu/google-quantum-ai-vqcc-33-63185-sota-apex`, `maoxin123/qcc-33-632-3-220-ccx-chemistry-loader`, `leoprovorov/the-unbearable-lightness-of-quantum-circuits`, `thomasgamet/quantum-attempt-reset`, `areebbb/qai-trim-the-loader-tune-the-circuit-33-62699`, `mzishran/google-quantum-ai-verified-loader-refit`, `atakanaldemir/qcc-cost-surface-and-phase-checks`, `kalidenaiarys/vqcc-verified-circuit-refinement-33-62699-lb`, `abhirupdas10/verified-quantum-compilation-lb-33-62697`
- `0af13d330e75...` referenced by: `avazaku/gauge-prox-sign-copy-qrom`

### `dfthcsos` (6 unique SHA-256 artifact(s))
- `b324f7ea853e...` referenced by: `ozertuu/google-quantum-ai-vqcc-33-63185-sota-apex`, `ozertuu/google-quantum-ai-vqcc-33-63185-sota-apex`, `maoxin123/qcc-33-632-3-220-ccx-chemistry-loader`
- `972d6ecf2342...` referenced by: `leoprovorov/the-unbearable-lightness-of-quantum-circuits`
- `b50bf8f81cdb...` referenced by: `thomasgamet/quantum-attempt-reset`, `thomasgamet/quantum-attempt-reset`
- `284ab4747408...` referenced by: `areebbb/qai-trim-the-loader-tune-the-circuit-33-62699`, `mzishran/google-quantum-ai-verified-loader-refit`
- `d93e4a85ad7d...` referenced by: `atakanaldemir/qcc-cost-surface-and-phase-checks`, `kalidenaiarys/vqcc-verified-circuit-refinement-33-62699-lb`
- `76fd7759de32...` referenced by: `abhirupdas10/verified-quantum-compilation-lb-33-62697`, `abhirupdas10/verified-quantum-compilation-lb-33-62697`, `avazaku/gauge-prox-sign-copy-qrom`

---

## 4. Per-Entry Technical Breakdown

### #1 — `ozertuu/google-quantum-ai-vqcc-33-63185-sota-apex`
- **Title:** Google Quantum AI VQCC 33.63185 SOTA Apex
- **Author:** `Ertuğrul Özer` | **Votes:** `114` | **Output Status:** `ok`
- **Claimed Score:** `33.63185` | **Extracted Metrics:** `{"gm_score": 33.63185}`
- **Notebook:** `code_cells=5`, `markdown_cells=2`, `log_lines=75`, `output_files=20`
- **Data Sources:** `datasets=1`, `kernels=0`
- **Notebook Headings:** # Google Quantum AI VQCC 33.63185 SOTA Apex | ### Portfolio Summary (Public LB: **33.63185**) | ### Progression Milestones | ### Credits & Acknowledgments
- **DF-THC Factorization (`downloads/top10/01_ozertuu__google-quantum-ai-vqcc-33-63185-sota-apex/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=b324f7ea853e`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`
- **DF-THC Factorization (`downloads/top10/01_ozertuu__google-quantum-ai-vqcc-33-63185-sota-apex/output/submission/dfthcsos`):** `angles=15`, `npz_sha256=b324f7ea853e`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #2 — `maoxin123/qcc-33-632-3-220-ccx-chemistry-loader`
- **Title:** QCC 33.632 | 3,220-CCX Chemistry Loader
- **Author:** `maoxin123` | **Votes:** `22` | **Output Status:** `ok`
- **Claimed Score:** `33.632` | **Extracted Metrics:** `{"invsqrt_cost": 60127.7864, "dqi_cost": 307617949593.16, "dfthcsos_cost": 244114635.98, "gm_score": 33.632}`
- **Notebook:** `code_cells=3`, `markdown_cells=4`, `log_lines=57`, `output_files=1`
- **Data Sources:** `datasets=2`, `kernels=0`
- **Notebook Headings:** # QCC 33.632 | 3,220-CCX Chemistry Loader (`244,114,636`) & `1e-6` BLAS Safety Margin | ### What Changed in Version 5 (`3,223 -> 3,220 CCX/pass`, `-106,366` Chemistry Cost vs Version 4 `33.62697`) | ## Live Official Verification (All Three Tasks, Unmodified Verifiers) | ## Package `submission.zip` & Attribution | ## License & Credits (Apache-2.0)
- **DF-THC Factorization (`downloads/top10/02_maoxin123__qcc-33-632-3-220-ccx-chemistry-loader/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=b324f7ea853e`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #3 — `leoprovorov/the-unbearable-lightness-of-quantum-circuits`
- **Title:** 🪶 The Unbearable Lightness of Quantum Circuits
- **Author:** `AlekseiProvorov` | **Votes:** `39` | **Output Status:** `ok`
- **Claimed Score:** `33.532094` | **Extracted Metrics:** `{"gm_score": 33.532094}`
- **Notebook:** `code_cells=6`, `markdown_cells=10`, `log_lines=56`, `output_files=2`
- **Data Sources:** `datasets=1`, `kernels=2`
- **Notebook Headings:** # 🪶 The Unbearable Lightness of Quantum Circuits | ## 1. Where the loss comes from | ## 2. Rebuilding the archive, plus our chemistry weights | ## 3. The official verifiers | ## 4. What the leaderboard number is made of | ## 5. invsqrt: why 36 qubits is a wall
- **JSON Receipts/Audits:** `receipt.json`
- **DF-THC Factorization (`downloads/top10/03_leoprovorov__the-unbearable-lightness-of-quantum-circuits/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=972d6ecf2342`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #4 — `thomasgamet/quantum-attempt-reset`
- **Title:** Quantum Attempt - Reset
- **Author:** `ThomasG` | **Votes:** `23` | **Output Status:** `ok`
- **Claimed Score:** `33.627` | **Extracted Metrics:** `{"gm_score": 33.627}`
- **Notebook:** `code_cells=4`, `markdown_cells=3`, `log_lines=123`, `output_files=48`
- **Data Sources:** `datasets=2`, `kernels=0`
- **Notebook Headings:** # Quantum Attempt · 33.62700 shared chemistry baseline | ## Credits and provenance | ## Optional cumulative micro-candidate: 600-trial chemistry margin refit
- **JSON Receipts/Audits:** `baseline_receipt.json`, `margin_refit_receipt.json`
- **DF-THC Factorization (`downloads/top10/04_thomasgamet__quantum-attempt-reset/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=b50bf8f81cdb`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`
- **DF-THC Factorization (`downloads/top10/04_thomasgamet__quantum-attempt-reset/output/margin-refit-verify/dfthcsos`):** `angles=15`, `npz_sha256=b50bf8f81cdb`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #5 — `areebbb/qai-trim-the-loader-tune-the-circuit-33-62699`
- **Title:** QAI | Trim the Loader, Tune the Circuit | 33.62699
- **Author:** `Areeb Ali` | **Votes:** `103` | **Output Status:** `ok`
- **Claimed Score:** `33.62699` | **Extracted Metrics:** `{"gm_score": 33.62699}`
- **Notebook:** `code_cells=5`, `markdown_cells=6`, `log_lines=23`, `output_files=3`
- **Data Sources:** `datasets=5`, `kernels=21`
- **Notebook Headings:** # Trim the loader, tune the circuit | ## Audit the archive first | ## Validate the chemistry on the exact archive | ## Error analysis and portfolio selection | ## Conclusions and fresh-run instructions | ## Credits and references
- **JSON Receipts/Audits:** `apex-v117-verification.json`
- **DF-THC Factorization (`downloads/top10/05_areebbb__qai-trim-the-loader-tune-the-circuit-33-62699/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=284ab4747408`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #6 — `mzishran/google-quantum-ai-verified-loader-refit`
- **Title:** Google Quantum AI | Verified Loader Refit
- **Author:** `Mirza Ishran` | **Votes:** `30` | **Output Status:** `ok`
- **Claimed Score:** `33.62525` | **Extracted Metrics:** `{"gm_score": 33.62525}`
- **Notebook:** `code_cells=7`, `markdown_cells=5`, `log_lines=27`, `output_files=2`
- **Data Sources:** `datasets=0`, `kernels=1`
- **Notebook Headings:** # Google Quantum AI | Verified Loader Refit | ## What the experiment tests | ## Compare on paired verifier seeds | ## Export checks | ## Credits & References | ## License & Credits (Apache-2.0)
- **JSON Receipts/Audits:** `verification.json`
- **DF-THC Factorization (`downloads/top10/06_mzishran__google-quantum-ai-verified-loader-refit/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=284ab4747408`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #7 — `atakanaldemir/qcc-cost-surface-and-phase-checks`
- **Title:** QCC: Cost Surface and Phase Checks
- **Author:** `Atakan Aldemir` | **Votes:** `30` | **Output Status:** `ok`
- **Claimed Score:** `None` | **Extracted Metrics:** `{"invsqrt_cost": 2005409.0, "gm_score": 244220560.2421286}`
- **Notebook:** `code_cells=3`, `markdown_cells=1`, `log_lines=29`, `output_files=7`
- **Data Sources:** `datasets=3`, `kernels=2`
- **Notebook Headings:** # QCC: Cost Surface and Phase Checks
- **JSON Receipts/Audits:** `dfthcsos-alternate-full.json`, `dfthcsos-full.json`, `dqi-alternate-full.json`, `dqi-full.json`, `release_audit.json`
- **DF-THC Factorization (`downloads/top10/07_atakanaldemir__qcc-cost-surface-and-phase-checks/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=d93e4a85ad7d`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #8 — `kalidenaiarys/vqcc-verified-circuit-refinement-33-62699-lb`
- **Title:** VQCC | Verified Circuit Refinement | 33.62699 LB
- **Author:** `Kaliden Aiarys` | **Votes:** `43` | **Output Status:** `ok`
- **Claimed Score:** `33.62699` | **Extracted Metrics:** `{"gm_score": 33.62699}`
- **Notebook:** `code_cells=6`, `markdown_cells=6`, `log_lines=20`, `output_files=2`
- **Data Sources:** `datasets=1`, `kernels=5`
- **Notebook Headings:** # VQCC · Verified Circuit Refinement | ## Verified source circuits | ## Version 6 loader compiler | ## Refit with fixed angle words | ## Official verification | ## Credits
- **DF-THC Factorization (`downloads/top10/08_kalidenaiarys__vqcc-verified-circuit-refinement-33-62699-lb/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=d93e4a85ad7d`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #9 — `abhirupdas10/verified-quantum-compilation-lb-33-62697`
- **Title:** Verified Quantum Compilation: LB 33.62697
- **Author:** `ABHIRUP DAS` | **Votes:** `1` | **Output Status:** `ok`
- **Claimed Score:** `33.62697` | **Extracted Metrics:** `{"gm_score": 33.62697}`
- **Notebook:** `code_cells=5`, `markdown_cells=7`, `log_lines=75`, `output_files=20`
- **Data Sources:** `datasets=1`, `kernels=0`
- **Notebook Headings:** # Quantum Compilation Portfolio: Verified Artifact Assembly | ## Executive overview | ## Portfolio snapshot | ## Recorded public-score trajectory | ## 1. Runtime discovery | ## 2. Artifact staging and identity checks
- **DF-THC Factorization (`downloads/top10/09_abhirupdas10__verified-quantum-compilation-lb-33-62697/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=76fd7759de32`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`
- **DF-THC Factorization (`downloads/top10/09_abhirupdas10__verified-quantum-compilation-lb-33-62697/output/submission/dfthcsos`):** `angles=15`, `npz_sha256=76fd7759de32`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #10 — `avazaku/gauge-prox-sign-copy-qrom`
- **Title:** Gauge-Prox + Sign-Copy QROM
- **Author:** `Sargis Khachatryan` | **Votes:** `16` | **Output Status:** `ok`
- **Claimed Score:** `22.70105` | **Extracted Metrics:** `{"gm_score": 22.70105}`
- **Notebook:** `code_cells=24`, `markdown_cells=25`, `log_lines=75`, `output_files=17`
- **Data Sources:** `datasets=1`, `kernels=0`
- **Notebook Headings:** # Gauge-Prox: Refitting a Shorter Chemistry Portfolio | ## Check the 3,223-CCX chemistry component as a unit | ## Count the guards before counting the savings | ## Bound the savings from another fixed-Gram refit | ## Isolate the cost of refitting the chemistry factor | ### What a guarded decoder actually saves
- **JSON Receipts/Audits:** `reader_assets/v1_evidence.json`
- **DF-THC Factorization (`downloads/top10/10_avazaku__gauge-prox-sign-copy-qrom/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=76fd7759de32`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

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
