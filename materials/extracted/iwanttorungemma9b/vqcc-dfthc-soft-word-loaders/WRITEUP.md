# VQCC — DF-THC loader compilation: what we tested, what worked, what didn't

**Competition:** Google Quantum AI — Verifiable Quantum Circuit Compilation (Kaggle). **Submission:** three tasks
(`invsqrt`, `dqi`, `dfthcsos`); our own work is on **dfthcsos** (Benchmark III, FeMoCo DF-THC SOS). `invsqrt` and `dqi`
are the best **public** circuits (credited below), re-verified locally with the official verifiers.

All numbers below are **local official-verifier results** (the unmodified competition verifiers), not Kaggle scores.

## 1. Result

| Task | Circuit | Local official cost | Ratio (ref / cost) |
|---|---|---:|---:|
| dfthcsos | ours (this write-up) | **305,652,489.65** (T 15,175, Q 427, λ_eff 47.170596) | 10.9785 |
| invsqrt | best public (sha256 `0104d1b4…`) | 97,921.68 (Q 62, Toffolis 1,281.67) | 21.21 |
| dqi | best public (sha256 `748b01a7…`) | 375,374,174,093.81 (Q 891, T 396,919; 0 failed shots) | 65.11 |
| **local geometric mean** | | | **24.7491** |

dfthcsos progress: session-start public composition **311,465,857.07** → best public frontier (HW-16, manwithacat)
**310,821,125.36** → ours **305,652,489.65** (**-1.66 %** vs the public frontier).

score = λ_eff × T_total × Q_total, with T_total = 2 × Σ(forward ANGLE-loader Toffolis) + 6,741 and Q = 427. The 15
ANGLE_k loaders are the only lever with real headroom: removing **one Toffoli from one loader = −2 T = −0.013 %**.

| Loader k | 0 | 1 | 2 | 3 | 4–11 | 12 | 13 | 14 |
|---|---|---|---|---|---|---|---|---|
| public HW-16 (Toffolis) | 303 | 303 | 303 | 303 | 285 (7: 282) | 285 | 284 | 285 |
| ours | 296 | 296 | 295 | 295 | 276 | 276 | 276 | 275 |

## 2. The loader problem (exact)
Loader k XORs δ_k(a) = batch_k(a) ⊕ batch_{k−1}(a) (5 words × 8 bits; bit 7 ≡ bit 6 → 35 outputs) into the word
registers for every address a < 1220 (a = 16y + z). 80 infrastructure ANDs (69 y-basis + 11 z-monomials) make every
y-function and z-function free; each further Toffoli is a **product** (A(y)⊕a(z))(B(y)⊕b(z)) fanned out to an output set c,
contributing a rank-2 term A⊗b + B⊗a. Uncomputation is measurement-based (HMR + conditional CZ, 0 Toffolis).
Public "relation planner" view (Lera / matousakura): per output group of m bits, the 76 y-rows span S ⊂ F₂^(15m); choose
relations annihilating S and cover the annihilator with paired rank-1 features → products = (15m − codim)/2.

## 3. What worked (chronological, each step official-verified ×5 salts + exhaustive check)

| Step | Idea | dfthcsos score | Loaders (fwd) |
|---|---|---:|---|
| public HW-16 | starting point | 310,821,125.36 | 303×4, 282–285 |
| exact relation kernels | per-triple exact kernels + dead-word (exactly zero amplitude) flips, replanning 0–3 | 310,015,210.73 | 298×4 |
| global pairing | planner with exact kernels + global pairing on all loaders | 307,960,128.42 | 298×4, 280×11 |
| block partitions | different block partitions / pairing push on 0–3 | 305,945,341.84 → 305,864,750.38 | 296×4 |
| coded loaders | 5 LSB outputs split off, full 14-dim annihilator per triple, cross-group shared products, padding cells a ∈ [1220,1232) as don't-cares | (same) | 276×11 |
| weight refit | continuous W/H2_I refit, words/loaders fixed (public projected L-BFGS + orthogonal gauge, spending error_1 headroom) | 305,857,340.77 | — |
| priced soft words | exact price table of 975k non-dead single-word moves; a few NET-positive moves after re-refit, loaders replanned at equal cost | 305,852,784.17 | — |
| **LSB rank drop via soft words** | 837 priced word changes lower loader 14's LSB mixed rank 20 → 18 → 9 LSB products instead of 10 | 305,790,023.52 | 14: **275** |
| **near-zero-amplitude words** | 18 edits on entries with squared Givens parent amplitude 1e-33…3e-32 (metrics unchanged) create 3 new dependencies → loader 3 = 215 products | 305,749,732.33 | 3: **295** |
| refinements + merges | more soft-word refits (batches 4–12), second plain cut (loaders 2 & 3 = 295), loader 4 replanned on merged words | 305,652,489.65 | 2: 295, 3: 295, 14: 275 |

Why the soft-word lever works: the score trades accuracy budget (error_1, error_2 ≤ 20 mHa, E_gap floor) against λ_eff
and T. We measured the exact shadow price (≈1,900 score units per μHa of error_2, KKT; finite responses are steeper) — one
loader Toffoli is worth ≈40,300 units, i.e. ≈20 μHa. Word changes that cost less than that after a W/H2_I re-refit and
unlock a relation are net wins; entries with (near-)zero parent amplitude are essentially free.

## 4. What did not work (evidence-backed negative results)
- **Infrastructure savings:** 80 infrastructure ANDs are minimal for this architecture (every split needs ≥ 80).
- **Shape changes:** R = 7 infeasible (best joint continuous error_2 0.0239 > 0.02); C = 44 infeasible after quantisation
  (0.02106); C = 46/47 lose more in T than they gain in λ_eff; brot = 7 infeasible (error_2 0.28); B < 16 infeasible.
- **λ_eff:** provable floor 46.786 for any accepted submission (≤ 0.85 % headroom); first W-only refits gave −0.0009 %;
  the public gauge + error_1-spending continuation gave −0.0024 % in total (kept).
- **Coding batches 0–3 like 4–14:** dual lower bound error_2 ≥ 0.0417 → infeasible.
- **Local edits / LNS on the community decompositions:** rigid (no product removable by local edits; dimension proofs);
  generic greedy / ALS / annealing synthesisers stall far above (249–285 vs 223).
- **Symmetry re-emission, register-map tricks:** no gain (the XOR-oracle contract forbids linear maps on the word register).
- **Coded loaders with fixed words:** every coded LSB block needs ≥ 10 rank-2 products even with arbitrary dead words and
  padding (rank-20 minors), and with 10 products dead words cannot change actual LSB deltas; exhaustive coupled-relation
  search (106,485 relations over 11 loaders) reaches paired span 388 < 390 needed; CP-SAT pairing bound 181 < 185 needed.
- **Plain loaders with fixed words:** fixed-word searches plateau at feature rank 412–421/430 (430 needed for 215 products);
  one saved 94-relation space provably needs ≥ 216 products.
- **Chained ("deep") products** (Toffoli operands containing earlier products — escapes the rank-2 bound in principle):
  strict separation proved on synthetic targets (2 chained ANDs replace 3 products), but local replacements of up to 4
  existing products by fewer general ANDs are UNSAT on all 15 loaders; the coded LSB block needs ≥ 6 general ANDs;
  the 9-AND LSB question stayed unresolved (SAT timeouts). No real loader gain.
- **DQI qubit reduction by reuse/reordering:** the 51 workspace qubits (q840–q890) are simultaneously live across the whole
  compute/mirror spine (activation-refined liveness peak = 51), so any Q reduction needs a redesigned GF(2¹²) kernel.

## 5. Verification protocol (every candidate)
1. Official verifier, unmodified, salts "", robust-a, robust-b, lead-x, lead-y — identical metrics required (deterministic).
2. Exhaustive classical check of all 15 loaders: all 1,220 addresses, both passes (forward and reverse), every HMR outcome
   (each HMR must measure a clean AND followed by the matching conditional CZ), workspace returned to |0⟩.
3. Byte-level diffs vs the previous best (which arrays / loaders / words changed) and sha256 manifests; every verified
   best stored read-only. Accuracy metrics always inside the official limits (error_1, error_2 ≤ 20 mHa; E_gap > 3.914898).
No verifier weakness is used: circuits are correct for every address and measurement outcome, independent of the salt.

## 6. Credits (public inputs, Apache-2.0)
Lera / marculera (compact-group table, `tensorqrom` relation planner + emitter); James Barlow / manwithacat (HW-14/HW-16
loaders, constrained refit + gauge tool); Ayodeji (coded loaders 4–14, transport); matousakura (relation formula);
Agniv Banerjee / SomeJoint (weights lineage); Yoyo / yoyobar (DQI cache-edit lineage); the invsqrt lineage (Qiuqiu, Isabe,
Syed Asad Ali, Leo Tang, Malachi W. Moody, Heliosli and earlier authors listed in the public credits); Google Quantum AI
(kickmix, verifiers). Our work: the exact-kernel/pairing re-plans, coded-loader sharing + padding, soft-word pricing,
LSB rank-drop and near-zero-amplitude constructions, merges and the verification pipeline (multi-agent orchestration).
