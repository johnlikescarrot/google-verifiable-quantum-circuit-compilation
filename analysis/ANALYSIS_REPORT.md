# Top-10 Kaggle Entries Analysis Report

- **Competition:** `google-verifiable-quantum-circuit-compilation` (`competitionId=161954`)
- **Analyzed (UTC):** `2026-12-10T03:27:45.677600+00:00`
- **Entries Analyzed:** `10`
- **Harvest coverage:** KNOWN GAPS — do not describe this as an all-files download.
  - datasets/konradbhopenottaken/qcc-light-mu-selector-dqi: error.
  - datasets/aaronflouro/vqcc-33-62172-bundle: error.
  - datasets/prvsiyan/vqcc-verified-best-of-circuits-1106a: error.
  - datasets/heliosli/qcc-circuits-live: error.
  - datasets/maoxin123/qcc-dqi-392k-toffoli-decoder: error.
  - datasets/syed3000/vqcc-own-circuit-portfolio: error.
  - datasets/manwithacat/vqcc-apache-public-circuits: error.
  - datasets/mrmeows/qcc-1375-open-circuits: error.
  - datasets/alexchilton/qcc-schur-dqi-rebuild: error.
  - datasets/alexchilton/qcc-llm-gauge: error.
  - datasets/alexchilton/uncompute-dqi-port: error.
  - datasets/ahmedberatozer/vqcc-v8-components: error.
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
  - kernels/dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction: error.
  - kernels/kalidenaiarys/vqcc-verified-circuit-refinement-33-62699-lb: error.
  - kernels/kirilltym/quantum-circuits-exact-gauge-5-word-qrom: error.
  - kernels/syed3000/vqcc-24-43-portfolio: error.
  - kernels/ayodejiibrahimlateef/vqcc-24-56308-local: error.
  - kernels/kirilltym/quantum-circuits-four-loaders-eight-toffolis: error.
  - kernels/somejoint/quantum-circuits-24-65-local-gm-chem-refit: error.
  - kernels/alexahern/vqcc-v41-portfolio-24-69-local-21-21-65-11-10-91: error.
  - kernels/matousakura/best-of-public-portfolio-vqcc-24-0x-class: error.
  - kernels/malachiwmoody/vqcc-lb-24-7928-public-parts-our-refits: error.
  - kernels/maoxin123/lb-24-798-pi-gauge-loaders-refit-chem-weights: error.
  - kernels/daifanhao/lb-24-94096-c44-and-exact-dqi-product-reuse: error.
  - kernels/ahmedberatozer/quantum-ai-df-thc-group-compression: error.
  - kernels/samanyu1808/credited-public-portfolio: error.
  - kernels/dmitriigluzdov/quantum-circuit-compilation-from-source: error.
  - kernels/maoxin123/lb-25-09-syed-circuits-refit-chem-weights: error.
  - kernels/kirilltym/quantum-circuits-pi-gauge-weight-refinement: error.
  - kernels/maoxin123/lb-25-14-public-frontier-refit-chem-weights: error.
  - kernels/isabe11am00re/qcc-v66s33w-submission: error.
  - kernels/yoyobar/lb-22-99-invsqrt-101-62-qubits: error.
  - kernels/kirilltym/quantum-circuits-conditional-uncompute-audit: error.
  - kernels/gengsr/lb-25-2268-shifter-46-own-chemistry-loaders: error.
  - kernels/ibillxia/qcc-25-23789-v104-invsqrt-dqi-marculera-chem: error.
  - kernels/maoxin123/lb-25-303-combined-invsqrt-refit-chem: error.
  - kernels/wcao24/vqcc-deterministic-open-portfolio: error.
  - kernels/atakanaldemir/quantum-circuits-iso-gap-dqi-h5: error.
  - kernels/maoxin123/qcc-28-24-4-022-toffoli-chemistry-loaders: error.
  - kernels/sheroleg/quantum-circuits-from-zero-1-sqrt-x-explained: error.
  - kernels/syed3000/vqcc-own-circuit-portfolio-notebook: error.
  - kernels/atakanaldemir/qcc-shared-products-and-controlled-refits: error.
  - kernels/kozykappa/vqcc-33-32790-tightness-audit: error.
  - kernels/prvsiyan/verifier-guided-quantum-circuit-optimization: error.
  - kernels/manwithacat/the-real-150k-was-the-friends-we-made: error.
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
| 6 | `alexchilton/33-63-lb-which-circuits-survive-private-salt` | 24.59425 | `ok` | 122 | 1 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 7 | `mzishran/google-quantum-ai-verified-loader-refit` | 33.62525 | `ok` | 30 | 2 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 8 | `mizeroluckygall/quantum-circuits-33-62699-cost-surface-release` | 33.62699 | `ok` | 59 | 5 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 9 | `atakanaldemir/qcc-cost-surface-and-phase-checks` | N/A | `ok` | 30 | 7 | 0 / 0 / 0 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 10 | `goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62699` | 33.53209 | `ok` | 64 | 2 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |

---

## 3. Unique Candidate Artifacts & Deduplication Summary

### `invsqrt` (1 unique SHA-256 artifact(s))
- `19ac00a3612d...` referenced by: `ozertuu/google-quantum-ai-vqcc-33-63185-sota-apex`, `maoxin123/qcc-33-632-3-220-ccx-chemistry-loader`, `leoprovorov/the-unbearable-lightness-of-quantum-circuits`, `thomasgamet/quantum-attempt-reset`, `areebbb/qai-trim-the-loader-tune-the-circuit-33-62699`, `alexchilton/33-63-lb-which-circuits-survive-private-salt`, `mzishran/google-quantum-ai-verified-loader-refit`, `mizeroluckygall/quantum-circuits-33-62699-cost-surface-release`, `goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62699`

### `dqi` (1 unique SHA-256 artifact(s))
- `d856de9bbe02...` referenced by: `ozertuu/google-quantum-ai-vqcc-33-63185-sota-apex`, `maoxin123/qcc-33-632-3-220-ccx-chemistry-loader`, `leoprovorov/the-unbearable-lightness-of-quantum-circuits`, `thomasgamet/quantum-attempt-reset`, `areebbb/qai-trim-the-loader-tune-the-circuit-33-62699`, `alexchilton/33-63-lb-which-circuits-survive-private-salt`, `mzishran/google-quantum-ai-verified-loader-refit`, `mizeroluckygall/quantum-circuits-33-62699-cost-surface-release`, `goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62699`

### `dfthcsos` (6 unique SHA-256 artifact(s))
- `b324f7ea853e...` referenced by: `ozertuu/google-quantum-ai-vqcc-33-63185-sota-apex`, `ozertuu/google-quantum-ai-vqcc-33-63185-sota-apex`, `maoxin123/qcc-33-632-3-220-ccx-chemistry-loader`
- `972d6ecf2342...` referenced by: `leoprovorov/the-unbearable-lightness-of-quantum-circuits`, `alexchilton/33-63-lb-which-circuits-survive-private-salt`
- `b50bf8f81cdb...` referenced by: `thomasgamet/quantum-attempt-reset`, `thomasgamet/quantum-attempt-reset`
- `284ab4747408...` referenced by: `areebbb/qai-trim-the-loader-tune-the-circuit-33-62699`, `mzishran/google-quantum-ai-verified-loader-refit`
- `d93e4a85ad7d...` referenced by: `mizeroluckygall/quantum-circuits-33-62699-cost-surface-release`
- `597c176c8e0c...` referenced by: `goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62699`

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

### #6 — `alexchilton/33-63-lb-which-circuits-survive-private-salt`
- **Title:** 33.63 LB | Which Circuits Survive Private Salt?
- **Author:** `alex chilton` | **Votes:** `122` | **Output Status:** `ok`
- **Claimed Score:** `24.59425` | **Extracted Metrics:** `{"gm_score": 24.59425}`
- **Notebook:** `code_cells=4`, `markdown_cells=6`, `log_lines=117`, `output_files=1`
- **Data Sources:** `datasets=5`, `kernels=44`
- **Notebook Headings:** # 33.63 LB | Which Circuits Survive Private Salt? | ## Where we are | ## Board score by notebook version | ## The portfolio this notebook submits | ## Which circuits survive another salt | ## Credits
- **DF-THC Factorization (`downloads/top10/06_alexchilton__33-63-lb-which-circuits-survive-private-salt/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=972d6ecf2342`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #7 — `mzishran/google-quantum-ai-verified-loader-refit`
- **Title:** Google Quantum AI | Verified Loader Refit
- **Author:** `Mirza Ishran` | **Votes:** `30` | **Output Status:** `ok`
- **Claimed Score:** `33.62525` | **Extracted Metrics:** `{"gm_score": 33.62525}`
- **Notebook:** `code_cells=7`, `markdown_cells=5`, `log_lines=27`, `output_files=2`
- **Data Sources:** `datasets=0`, `kernels=1`
- **Notebook Headings:** # Google Quantum AI | Verified Loader Refit | ## What the experiment tests | ## Compare on paired verifier seeds | ## Export checks | ## Credits & References | ## License & Credits (Apache-2.0)
- **JSON Receipts/Audits:** `verification.json`
- **DF-THC Factorization (`downloads/top10/07_mzishran__google-quantum-ai-verified-loader-refit/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=284ab4747408`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #8 — `mizeroluckygall/quantum-circuits-33-62699-cost-surface-release`
- **Title:** Quantum Circuits | 33.62699 Cost Surface Release
- **Author:** `Mizero Lucky Gall` | **Votes:** `59` | **Output Status:** `ok`
- **Claimed Score:** `33.62699` | **Extracted Metrics:** `{"gm_score": 33.62699}`
- **Notebook:** `code_cells=3`, `markdown_cells=6`, `log_lines=55`, `output_files=5`
- **Data Sources:** `datasets=0`, `kernels=1`
- **Notebook Headings:** # Quantum Circuits | 33.62699 Cost Surface Release | ## Licence and credit | ## What's in this release | ## Why the default-salt score looks low | ## What score to expect | ## Taking the published zip
- **JSON Receipts/Audits:** `source_release_audit.json`
- **DF-THC Factorization (`downloads/top10/08_mizeroluckygall__quantum-circuits-33-62699-cost-surface-release/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=d93e4a85ad7d`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #9 — `atakanaldemir/qcc-cost-surface-and-phase-checks`
- **Title:** QCC: Cost Surface and Phase Checks
- **Author:** `Atakan Aldemir` | **Votes:** `30` | **Output Status:** `ok`
- **Claimed Score:** `None` | **Extracted Metrics:** `{"invsqrt_cost": 2005409.0, "gm_score": 244220560.2421286}`
- **Notebook:** `code_cells=3`, `markdown_cells=1`, `log_lines=29`, `output_files=7`
- **Data Sources:** `datasets=3`, `kernels=2`
- **Notebook Headings:** # QCC: Cost Surface and Phase Checks
- **JSON Receipts/Audits:** `dfthcsos-alternate-full.json`, `dfthcsos-full.json`, `dqi-alternate-full.json`, `dqi-full.json`, `release_audit.json`

### #10 — `goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62699`
- **Title:** QCC | Past the One-Norm Kink | LB 33.62699
- **Author:** `goodpjw2008` | **Votes:** `64` | **Output Status:** `ok`
- **Claimed Score:** `33.532094` | **Extracted Metrics:** `{"gm_score": 33.532094}`
- **Notebook:** `code_cells=6`, `markdown_cells=7`, `log_lines=78`, `output_files=2`
- **Data Sources:** `datasets=2`, `kernels=0`
- **Notebook Headings:** # QCC | Past the One-Norm Kink | LB 33.62699 | ## 1. The leading public notebooks, member by member | ## 2. What one unit of each lever is worth | ## 3. Our improvement: a refit that smooths the one-norm | ## 4. Reproduction: the 18 files, the official verifiers, `submission.zip` | ## 5. The refit, runnable
- **JSON Receipts/Audits:** `receipt.json`
- **DF-THC Factorization (`downloads/top10/10_goodpjw2008__qcc-past-the-one-norm-kink-lb-33-62699/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=597c176c8e0c`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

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
