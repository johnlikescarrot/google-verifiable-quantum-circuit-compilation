# Top-10 Kaggle Entries Analysis Report

- **Competition:** `google-verifiable-quantum-circuit-compilation` (`competitionId=161954`)
- **Analyzed (UTC):** `2026-12-10T08:39:16.236068+00:00`
- **Entries Analyzed:** `2`
- **Harvest coverage:** KNOWN GAPS — do not describe this as an all-files download.
  - Requested 10 entries; recorded 2.
  - zhurunda/vqcc-verified-sota-portfolio: kernel skipped.
  - alexchilton/33-63-lb-which-circuits-survive-private-salt: kernel skipped.
  - ozertuu/google-quantum-ai-vqcc-33-63200-sota-apex: kernel skipped.
  - mizeroluckygall/quantum-circuits-33-63201-one-norm-kink-3-220: kernel skipped.
  - goodpjw2008/qcc-past-the-one-norm-kink-lb-33-63200: kernel skipped.
  - dennis6886/qcc-verified-circuit-refit-lab: kernel skipped.
  - abhirupdas10/re-optimization-of-a-quantum-chemp-33-63201: kernel skipped.
  - yiyanghhh/vqcc-kink-33-63200: kernel skipped.
  - abhirupdas10/vqcp-artifact-validation-and-submiss-lb-33-63189: kernel skipped.
  - kalidenaiarys/vqcc-apex-chemistry-offset-refit: kernel skipped.
  - maoxin123/qcc-33-632-3-220-ccx-chemistry-loader: kernel skipped.
  - ramprasadatluri/vqcc-verifier-audited-sota-portfolio: kernel skipped.
  - abhirupdas10/vqcp-artifact-validation-and-submission: kernel skipped.
  - manwithacat/the-real-150k-was-the-friends-we-made: kernel skipped.
  - leoprovorov/the-unbearable-lightness-of-quantum-circuits: kernel skipped.
  - thomasgamet/quantum-attempt-reset: kernel skipped.
  - areebbb/qai-trim-the-loader-tune-the-circuit-33-63201: kernel skipped.
  - mzishran/google-quantum-ai-constrained-chemistry-refit: kernel skipped.
  - ghazarosbarseghyan91/vqcc-eda-errors-ablation-explainability-etc: kernel skipped.
  - atakanaldemir/qcc-cost-surface-and-phase-checks: kernel skipped.
  - lestep/vqcc-hybrid-v36: kernel skipped.
  - kalidenaiarys/vqcc-verified-circuit-refinement-33-62699-lb: kernel skipped.
  - ranjeet258/google-quantum-ai: kernel skipped.
  - mos3santos/quantum-ai-vqcc-33-625: kernel skipped.
  - avazaku/gauge-prox-sign-copy-qrom: kernel skipped.
  - prvsiyan/verifier-guided-quantum-circuit-optimization: kernel skipped.
  - evgendvorkin/google-quantum-ai-deep-eda-with-analogies: kernel skipped.
  - prvsiyan/quantum-circuit-compilation-visual-guide: kernel skipped.
  - dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction: kernel skipped.
  - ranjeet258/qcc-final-verified-v31: kernel skipped.
  - jinusun/vqcc-lb-33-62524-slack-step-kink-audit: kernel skipped.
  - yiyanghhh/vqcc-verifier-guided: kernel skipped.
  - proamari/qcc-field-guide-inside-the-15-angle-loaders: kernel skipped.
  - mos3santos/google-quantum-ai-test2: kernel skipped.
  - kozykappa/vqcc-33-62521-sota-apex-tightness-audit: kernel skipped.
  - varianceofx/vqcc-36-qubit-chemistry-v74: kernel skipped.
  - mandavisingh/vqcc-33-62521-credited-apex-archive: kernel skipped.
  - qiuqiuh/qcc-verified-frontier-portfolio: kernel skipped.
  - abhirupdas10/public-lb-score-33-62521: kernel skipped.
  - nursrijan/qcc-33-62521-optimal-verified-sota-v9: kernel skipped.
  - mos3santos/quantum-ai-vqcc-33-62524: kernel skipped.
  - datasets/rdaccel/qcc-33-62699-bundle-areebbb: error.
- **Best Public Claimed Score:** `33.62699`
- **Target Private SOTA Score:** `> 35.66331`
- **Required Product Cost-Ratio Multiplier:** `1.1929x` (**`+19.29%`** combined across `invsqrt`, `dqi`, `dfthcsos`)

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
| 1 | `rdaccel/qcc-33-62699-reproduction-areebbb` | 33.62699 | `ok` | 0 | 1 | 1 / 1 / 1 | minimax / LP rotation tuning, qubit compaction / wire reuse, gauge rotation / one-norm refit |
| 2 | `hmnshudhmn24/google-quantum-ai-verifiable-quantum-circuit` | N/A | `ok` | 1 | 15 | 1 / 1 / 2 | qubit compaction / wire reuse, loader / QROM / tree compression, fused / Schur / MBUC DQI |

---

## 3. Unique Candidate Artifacts & Deduplication Summary

### `invsqrt` (2 unique SHA-256 artifact(s))
- `19ac00a3612d...` referenced by: `rdaccel/qcc-33-62699-reproduction-areebbb`
- `e2bf8eb64350...` referenced by: `hmnshudhmn24/google-quantum-ai-verifiable-quantum-circuit`

### `dqi` (2 unique SHA-256 artifact(s))
- `d856de9bbe02...` referenced by: `rdaccel/qcc-33-62699-reproduction-areebbb`
- `959471d05a26...` referenced by: `hmnshudhmn24/google-quantum-ai-verifiable-quantum-circuit`

### `dfthcsos` (2 unique SHA-256 artifact(s))
- `284ab4747408...` referenced by: `rdaccel/qcc-33-62699-reproduction-areebbb`
- `14d5cc25eb3b...` referenced by: `hmnshudhmn24/google-quantum-ai-verifiable-quantum-circuit`, `hmnshudhmn24/google-quantum-ai-verifiable-quantum-circuit`

---

## 4. Per-Entry Technical Breakdown

### #1 — `rdaccel/qcc-33-62699-reproduction-areebbb`
- **Title:** QCC 33.62699 reproduction (areebbb)
- **Author:** `RD_Accel` | **Votes:** `0` | **Output Status:** `ok`
- **Claimed Score:** `33.62699` | **Extracted Metrics:** `{"gm_score": 33.62699}`
- **Notebook:** `code_cells=3`, `markdown_cells=3`, `log_lines=27`, `output_files=1`
- **Data Sources:** `datasets=1`, `kernels=0`
- **Notebook Headings:** # QCC 33.62699 portfolio - reproduction of LB 33.62699 (areebbb) | #43), 16 of the 18 members changed - all 15 dfthcsos angle | ## What this notebook does | ## Score achieved with these bytes | ## Carrier-dataset note | ## Local verification record (official verifiers, unmodified)
- **DF-THC Factorization (`downloads/top10/01_rdaccel__qcc-33-62699-reproduction-areebbb/output/_unpacked/submission/dfthcsos`):** `angles=15`, `npz_sha256=284ab4747408`, `arrays={"U": [9, 127, 76], "W": [9, 127, 45], "H2_I": [9, 45], "H1_I": [], "Hsym_lower": [2926], "tree_edges": [75, 2], "angle_words": [1219, 75]}`

### #2 — `hmnshudhmn24/google-quantum-ai-verifiable-quantum-circuit`
- **Title:** Google Quantum AI - Verifiable Quantum Circuit
- **Author:** `Himanshu Dhiman` | **Votes:** `1` | **Output Status:** `ok`
- **Claimed Score:** `None` | **Extracted Metrics:** `{}`
- **Notebook:** `code_cells=2`, `markdown_cells=0`, `log_lines=64`, `output_files=15`
- **Data Sources:** `datasets=0`, `kernels=0`
- **DF-THC Factorization (`downloads/top10/02_hmnshudhmn24__google-quantum-ai-verifiable-quantum-circuit/output/_unpacked/submission/dfthcsos`):** `angles=10`, `npz_sha256=14d5cc25eb3b`, `arrays={"tree_edges": [75, 2], "angle_words": [3976, 75], "U": [65, 60, 76], "W": [65, 60, 60], "H2_I": [65, 60], "H1_I": [], "Hsym_lower": [2926]}`
- **DF-THC Factorization (`downloads/top10/02_hmnshudhmn24__google-quantum-ai-verifiable-quantum-circuit/output/sub/dfthcsos`):** `angles=10`, `npz_sha256=14d5cc25eb3b`, `arrays={"tree_edges": [75, 2], "angle_words": [3976, 75], "U": [65, 60, 76], "W": [65, 60, 60], "H2_I": [65, 60], "H1_I": [], "Hsym_lower": [2926]}`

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
