# Deep Analysis of Top-10 Public Submissions & Optimization Roadmap

**Competition:** [Google Quantum AI – Verifiable Quantum Circuit Compilation](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation) (ID `161954`, closes `2027-01-20`, `arXiv:2610.23832`)  
**Branch / PR:** `arena/9fb2c980-google-verifiable-quantum-circ` (**PR #17**, open — never merged)  
**Data Snapshot:** 2026-12-04 (GitHub Actions Run #2 `47364628913`, raw artifact `vqcc-9fb2c980-top10-raw-2` id `15856664514`, `4.30 GiB`; frontier circuit profiler Run `47367545734`).

---

## 1. Scoring Formula & Leaderboard Gap

$$\text{Score} = \left(\frac{\text{cost}^{\text{ref}}_{\text{invsqrt}}}{\text{cost}_{\text{invsqrt}}} \cdot \frac{\text{cost}^{\text{ref}}_{\text{dqi}}}{\text{cost}_{\text{dqi}}} \cdot \frac{\text{cost}^{\text{ref}}_{\text{dfthcsos}}}{\text{cost}_{\text{dfthcsos}}}\right)^{1/3}$$

| Benchmark | Formula | Reference Cost | Public Frontier (`33.62344`) | Ratio vs Ref | Headroom Rank |
|---|---|---:|---:|---:|---|
| **`invsqrt`** (Fusion) | $Q \cdot (\text{Tof} + T/4 + T_{\text{rot}}/4)$ | `2,076,774.23` | **`60,127.79`** (`Q=36, C=1,670.22`) | `34.54×` | #2 |
| **`dqi`** (Comb. Opt.) | $R(\varepsilon_+) \cdot Q^2 \cdot T$ | `24,439,463,583,672.93` | **`~305.023e9`** (0 fail; `Q=900, T=316,111.1`) | `80.12×` | #3 |
| **`dfthcsos`** (Chemistry) | $\lambda_{\text{eff}} \cdot T \cdot Q$ | `3,355,599,588.32` | **`244,296,642.57`** (`Q=405, T=12,872, λ=46.8615`) | **`13.74×`** | **#1 (largest!)** |
| **Combined Geomean** | cube root of product | `1.00000` | **`33.62344`** | `33.62×` | — |

- **Leaderboard #1 (2026-12-04):** Entangled Team **`35.26648`** (#2 Cat with 2 Qubits `35.03188`, #3 Z³C¹oherence `34.38385`, #4 Md Boktiar Mahbub Murad `34.16254`, #5 Quinn Gao `34.14833`).
- **Required multiplicative cost reduction to beat #1 LB:**
  $$\left(\frac{35.26648}{33.62344}\right)^3 = 1.15388 \implies \text{cost}_{\text{new}} < \mathbf{0.86664} \times \text{cost}_{\text{base}} \quad (\mathbf{-13.34\%} \text{ combined}).$$
  Equivalently, moving `dfthcsos` alone below **`211,717,905`** (from `244,296,643`) surpasses `35.26648`.

---

## 2. Deduplication & Structural Audit of All 10 Top Public Notebooks

All 10 highest-scoring public notebooks (`submissions/top10/01_*` .. `10_*`), the official metric notebook (`submissions/metric/metric_extracted.py`, v10), 7/15 accessible datasets, and 53/53 upstream kernels were downloaded in Actions Run #2 (`docs/KAGGLE_DOWNLOAD_REPORT.md`).

**Key discovery:** Every single one of the 9 output `submission.zip` archives among the top 10 notebooks carries the **exact same 17 `.kmb` circuits byte-for-byte**:
- `invsqrt.kmb` (`19ac00a3612d1d20`, `300,783 B`, 35,426 ops) — Aaron Flouro's CCZ fold on Elias T.-H. Shieh's deferred phase repair of `maoxin123`'s 36-qubit `c52e0b94` (Apache-2.0).
- `dqi.kmb` (`3fb3bafb43fe78f5`, `1,014,609,960 B`, CRC `f135a70a`, 132,046,043 ops) — Konrad's 6-anchor light MU selector on Tony Li's decoder (Apache-2.0).
- `dfthcsos/angle_k_0..14.kmb` (`f5edd890…`..`0c795ad2…`, 5,414,440 B total, 587,606 ops) — Aaron Flouro's `(R=9, B=127, C=45, brot=7, J=5)` paired-product / dead-word loaders (`3,225` Toffolis/pass; Apache-2.0).

The **only differing file** across the entire top-10 is `dfthcsos/submission.npz` (continuous weight refit `(W, H2_I)` holding the exact same fixed `angle_words` table):
- **`#08 goodpjw2008` V6 (`738527f3`)** — tightest public weights: `lambda_eff = 46.861527858`, `Lambda = 282.42488304` (`lambda_h1 = 13.910859`, `lambda_h2 = 268.514024`), `E_gap = 3.914898000`, `error_1 = 0.020000000`, `error_2 = 0.020000000`, **cost = `244,296,642.57`** (reproduced locally to the cent with the unmodified official Apache-2.0 verifier!).
- **`#01–#07, #10` (`27ee56ef`)** — `244,296,642.64` (`+0.07` cost delta).
- **`#09` (`e7e71e75`)** — `244,296,667.97` (`+25.40` cost delta; streaming selector without `submission.zip` in top output cap).

Functional roles across the 10 notebooks: `#01` campaign-proof audit & redraw; `#02` clean repack; `#03` verification audit; `#04` multi-salt variance study (44 upstreams); `#05` bundle assembler; `#06/#08` OWL-QN + channel-gauge kink refit (`W, H2_I`); `#07` dead-end refutation audits; `#09` streaming archive selector & 5-salt receipt logger; `#10` deep EDA.

---

## 3. Exact Verifier Contracts & Circuit Anatomy

Full profiles are recorded in `data/profiles/{invsqrt,dfthcsos_angles,dfthcsos_npz,dqi}_profile.json`.

### 3.1 `invsqrt.kmb` (`19ac00a3`)
- **Contract:** 1 public register `x` (`22` qubits), `max_x = 3,133,452`, `64` shots/input, tolerance `tol(x) = 2^-24 / sqrt(x)` turns (`2^-23` down to `2^-33.79` half-turns). Arbitrary `Z_POW` rotations priced at `0.56 * log2(1/eps) + 5.3` T gates (`eps` split evenly across `n_rot` from `2*pi*min_x(tol(x) - |err(x)|)`). Clifford free, `T/Tdg = 1 T = 0.25 Tof-eq`.
- **Anatomy:** `Q = 36` (`22` input + `14` ancilla `q22..q35`), `B = 2,142` classical bits, `35,426` ops:
  - `CCX = 1,700`, `CSWAP = 54`, `CCZ = 8` (`1,762` static Toffoli-like; **`1,433.2505`** mean executed/shot → **`~328.75`** mean dynamic Toffolis come from conditioned `HMR` phase-repair branches!).
  - `HMR = 1,606`, `PUSH_CONDITION / POP_CONDITION = 1,343` each, `CX = 19,812`, `CZ = 1,592`.
  - `Z_POW = 46`: `5` Clifford (`S/Sdg/Z`), `8` `T/Tdg` (`4.50` mean T/shot), **`33` arbitrary rotations** clustered at ops `10,577..11,619`, encoding the binary phase bits `-2^-3` down to `-2^-35.148` half-turns (`eps = 3.0347e-13`, `943.36` T = **`235.84` Tof-eq**!).
  - Worst-case margin: `worst_err / tol = 0.99882` (at `x = 484`).
- **Marginal LB levers:** `-1 Q` (`36→35`) = **`+0.31674` LB** (`-2.78%`); `-1 C` = `+0.00670` LB (`-100 C` = `+0.67` LB).

### 3.2 `dqi.kmb` (`3fb3bafb`)
- **Contract:** Reed–Solomon syndrome decoder over $\mathrm{GF}(2^{12})$, `m=4095, n=70, b=12, r=2016, l=35`, `102,400` shots, `log2_delta = -128`. Public registers `S0..S69` (`12Q` each = `840` fixed qubits), classical `E0..E4094` (`12b`). No `Z_POW` allowed. Phase `(-1)**sum_j popcount(e_j & M_j)`. Repetition factor `R(eps_plus) = ln(2) / -ln(1/2 + 2*sqrt(eps_plus))`.
- **Anatomy:** `Q = 900` (`840` syndrome + **`60` ancilla**), `B = 691,866` classical bits, `132,046,043` ops (`1,014,609,960 B`, loads in `1.06s`):
  - `CCX = 312,246`, `CCZ = 6,716`, `CSWAP = 0` (`318,962` static; `316,111.135` mean dynamic/shot).
  - `HMR = 80,632`, `R = 40,741`, `CX = 38,856,026`, `CZ = 1,773,985`, `PUSH/POP_CONDITION = 11,287,062`.
  - **Salt risk:** `0` failures on Kaggle's public salt (`305.023e9`), but **1–2 rare failures per 102,400 shots** on `#09`'s 5-salt audit (`306.4e9`–`307.6e9`, `+0.45%`–`+0.85%` penalty per draw).
- **Marginal LB levers:** `-1 Q` = **`+0.02489` LB** (`-0.222%`, $Q^2$ scaling); `-1,000 Tof` = `+0.035` LB; `1 → 0` decode fails = **`+0.05` LB** on private LB.

### 3.3 `dfthcsos` (`angle_k_0..14.kmb` + `submission.npz` `738527f3`)
- **Contract:** `N = 76` orbitals, `113` electrons (`FeMoCo76o113e.fcidump`, SHA-256 `e5a48af7…`), fixed symmetry shifts `S` and `beta_1 = 4.955104997` (overwritten from verifier constants regardless of NPZ). Constraints: `QUBIT_CAP = 128` per `angle_k`, no `Z_POW`, `error_1 <= 0.020`, `error_2 <= 0.020`, `Lambda > 49.0`, `E_gap >= 3.914898`. Circuit `k` XORs `batch(k-1) XOR batch(k)` into `word_0..word_{J-1}` (`brot` qubits each); addresses `>= N + R*B` are full don't-cares (including measurement phase kickback, which `angle_k_0` actively exploits!).
- **Anatomy of `angle_k_0..14.kmb` (`R=9, B=127, C=45, brot=7, J=5, K=15, A=1219, sel=11`):**
  - Uses **`GF(2)` paired-product / bilinear synthesis**: `(h1 ^ l2)(h2 ^ l1) = h1*l1 ^ h2*l2 ^ h1*h2 ^ l1*l2` (1 `CCX` covers **2** mixed terms; pure-high/pure-low terms cancelled by zero-cost `CX` gates, ~`36,000` `CX`/circuit!).
  - **5 group-start loaders** (`k = 0, 1, 5, 7, 11`): **`239–245 CCX`**, `HMR = 144–147`, `CZ = 5,179–5,367` (sliding window over `144` high functions in `82` ancillas + `~98` output `CCX`s).
  - **10 interior loaders** (`k = 2, 3, 4, 6, 8, 9, 10, 12, 13, 14`): **`199–205 CCX`**, `HMR = 82`, `CZ = 82` (`82` static cache ancillas + `117–123` output `CCX`s, exploiting `2,400` dead zero-amplitude words + kernel relations + low-degree LSB monomials `[2..13]/15`).
  - Total: `3,225` Toffolis/pass (`6,450` two-pass) + `6,422` `SpinFreeData_V1` helper (`outer=335`, `inner=4,137`, `givens=1,950`) = **`T = 12,872`**, **`Q = 405`** (`118` persistent + `287` temp).
- **Anatomy of baseline `FeMoCo76o113e` DF-THC (`U, W, H2_I`):**
  - `lambda_h1 = 13.910859`, `lambda_h2 = 268.514024`, `0.25 * sum_{r,c} ||w_{r,c}||_1^2 = 130.5137`, `0.5 * sum W_{r,c}^2 = 537.0280`.
  - Baseline `U[r]` (`r=0..7`) are **spatially localized on 22–37 orbitals** (99% variance; `avg_supp(>0.05) = 8.4–9.7` orbitals!), reflecting FeMoCo's 7 Fe + 1 Mo metal centers plus `r=8` as a residual catch-all (`55` orbitals).
  - **Crucial quantization finding:** `U` in `submission.npz` matches exact 7-bit `reconstruct_u_vectors(aw/64, tree)` to `3.1e-16`. Naive bottom-up rounding of `evec(h1_prime)` gives `error_1 = 0.108` at `brot=7` and `0.215` at `brot=6`; baseline reaches `error_1 = 0.020` via discrete angle optimization exploiting the `5,700` angles vs `2,926` symmetric matrix entries (`2×` overparameterization).

---

## 4. Confirmed Dead Ends (Do Not Repeat)

1. **Fixed-word weight/gauge/kink polish on `(9, 127, 45)` `738527f3`:** Already right on all three verifier boundaries (`e1 = e2 = 0.020000`, `E_gap = 3.914898`); residual gain is `< 1e-4` LB.
2. **Dropping `C` on fixed `U` (`C=44`: `e2=20.55 mHa`, `C=43`: `21.97 mHa`):** Fails without jointly re-optimizing `U`.
3. **Local peephole / dead-gate deletion on `invsqrt.kmb` (`19ac00a3`):** 0 dead/implied/linear Toffolis; minimax rotation tuning yields only `3.85e-6` Tof-eq.
4. **Local commutation / quadratic phase reduction on `dqi.kmb`:** Dynamic peak `900/900` Q; public `42-CCX` $\mathrm{GF}(2^{12})$ multipliers beat naive `54-CCX` Karatsuba; naive `salt`/`CX`-swap lottery does not transfer to private LB.

---

## 5. Physics Breakthrough: `FeMoCo76o113e` `M2` Spectrum & Pivoted Cholesky

Exact `2926 × 2926` eigendecomposition + pivoted Cholesky of shifted $M_2 = \text{TEI} + \frac{1}{2}(S \otimes I + I \otimes S)$:
- Exact SVD truncation floors (`error_2`): `K=250: 36.86 mHa`, **`K=300: 16.70 mHa`**, `K=340: 8.62 mHa`, `K=380: 5.23 mHa`, `K=405: 3.90 mHa`, `K=500: 1.30 mHa`.
- **Pivoted Cholesky** (0.3s!) slashes nuclear-norm energy from `566.44` (delocalized SVD) straight down to **`147.95`** (close to baseline `130.51`!) and median eigenvector rank (99% energy) from **`50` → `11`**:
  - `K=340`: `16.37 mHa` | `K=384`: `9.46 mHa` | `K=405`: **`7.47 mHa`** | `K=420`: `6.40 mHa`.
- **Huge `SpinFreeData_V1` cost cliffs at smaller `B` (`31, 47, 63, 79`) and `A = 76 + R*B <= 1024` (`sel = 10`):**

| `(R, B, C)` | `RC` | `A` (`sel`) | `brot` | Helper Tof | `Q` | Est. Total `T` | `TQ / base` | Est. LB (same `λ`) | Max `λ_eff` to beat `35.27` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `(9, 127, 45)` *(base)* | 405 | 1219 (11) | 7 | 6,422 | 405 | 12,872 | `1.000` | `33.62` | `40.61` |
| `(9, 105, 45)` | 405 | 1021 (10) | 7 / 6 | 5,973 / 5,673 | 405 / 400 | 11,375 / 10,304 | `0.884 / 0.791` | `35.04 / 36.36` | `45.96 / 51.37` |
| `(12, 79, 34)` | 408 | 1024 (10) | 7 / 6 | 5,127 / 4,827 | 404 / 399 | 10,529 / 9,471 | `0.816 / 0.725` | `35.99 / 37.43` | `49.77 / 56.02` |
| **`(15, 63, 27)`** | 405 | 1021 (10) | 7 / 6 | **4,649 / 4,349** | **386 / 381** | **10,051 / 8,980** | **`0.744 / 0.656`** | **`37.10 / 38.69`** | **`54.57 / 61.88`** |
| **`(14, 63, 29)`** | 406 | 958 (10) | 7 / 6 | **4,653 / 4,353** | **386 / 381** | **9,722 / 8,698** | **`0.720 / 0.636`** | **`37.52 / 39.10`** | **`56.42 / 63.89`** |
| **`(12, 63, 32)`** | 384 | 832 (10) | 7 / 6 | **4,546 / 4,246** | **386 / 381** | **8,948 / 8,019** | **`0.663 / 0.586`** | **`38.57 / 40.18`** | **`61.26 / 69.29`** |
| **`(20, 47, 20)`** | 400 | 1016 (10) | 7 / 6 | **4,187 / 3,887** | **387 / 382** | **9,563 / 8,495** | **`0.710 / 0.622`** | **`37.68 / 39.38`** | **`57.15 / 65.24`** |
| **`(24, 31, 17)`** | 408 | 820 (10) | 6 | **3,419** | **363** | **7,138** | **`0.497`** | **`42.45`** | **`81.71`** |

Because $\lambda_{\text{eff}} = \sqrt{E_{\text{gap}}(2\Lambda - E_{\text{gap}})} \propto \sqrt{\Lambda}$, shrinking $B$ and $A$ produces massive net cost reductions even if $\Lambda$ increases moderately.

---

## 6. Execution Plan Targeting `> 35.26648`

1. **Track A (`dfthcsos` Factorization — primary breakthrough):** Run 12-shape parallel GitHub Actions L-BFGS-B sweep (`scripts/train_dfthc_shape.py`, exact $O(M K^2)$ Gram gradient against $M_2$'s top-600 factors) covering warm-started `R=9` and pivoted-Cholesky-initialized `B ∈ {94, 79, 63, 47, 31}`. Then quantize the winning shapes to `brot=7` (and test `brot=6`) with discrete C coordinate descent + joint `(W, H2_I)` OWL-QN polish.
2. **Track C (`dfthcsos` General `angle_k` Compiler):** Build a clean, fast, exact paired-product + kernel-relation + sliding-window + dead-word `GF(2)` QROM compiler (`sel ∈ {10, 11}`, `brot ∈ {6, 7}`, flexible `J`), verifying on all addresses with `kickmix`.
3. **Track B (`invsqrt` Structural Optimization):** Audit all 1,343 `PUSH_CONDITION` `HMR` phase-repair blocks (`328.75` mean dynamic Toffolis/shot!) for deferred Clifford/`T`-polynomial repayment, and evaluate a sub-36-qubit (`34Q–35Q`) / lower-Toffoli piecewise minimax compilation.
4. **Track E (`dqi` Zero-Fail + Width/Toffoli Audit):** Inspect `3fb3bafb`'s `60` ancilla qubits and rare decoding failure causes on 16 GB CI runners.
5. **Multi-salt Verification & Assembly:** Verify every modified component across multiple random salts with the unmodified official Apache-2.0 verifiers, package `submission.zip` passing Metric v10 checks, and wait only on user-supplied Kaggle API credentials for `kaggle competitions submit`.
