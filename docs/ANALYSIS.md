# VQCC competition analysis (working document)

Competition: [Google Quantum AI — Verifiable Quantum Circuit Compilation](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation) (id 161954).
Target: **> 35.26648** (current #1 public LB score, team "Entangled Team").
Timeline: final submission deadline 2027-01-20 23:59 UTC. 10,714 entrants, 71k submissions.

## Scoring (from the metric notebook, `kaggle.com/code/metric/google-quantum-ai-metric`, v10)

`score() = geometric mean over the 3 benchmarks of baseline_cost / cost`, higher is better.
- The reference `sample_submission` scores 1.0. Halving every benchmark's cost scores 2.0.
- Each benchmark × leaderboard split is verified with a **secret salt** (Fiat–Shamir):
  tests are seeded from `hash(submission) XOR salt`, so circuits must be *exactly* correct
  on the fuzz-tested input distribution, not tuned to a fixed test set.
- Public LB uses ~50% of test data; private LB the other 50% (final standings may differ).
- Hard structural gates in the metric: allowed instruction whitelist
  (`X CX CCX Z CZ CCZ Z_POW NEG SWAP CSWAP R HMR BIT_INVERT BIT_STORE0 BIT_STORE1
  PUSH_CONDITION POP_CONDITION INFO_TAG DEBUG_PRINT`), qubit/bit id cap
  `2**30 // 1536 ≈ 699,050`, npz ≤ 2^26 bytes, every register named,
  `dfthcsos` angle circuits ≤ 128 qubits each (verifier `QUBIT_CAP`).

### The three benchmarks

| Task | Contract | Cost (lower = better) |
| --- | --- | --- |
| `invsqrt` | Map \|x⟩\|0⟩ ↦ e^{2πi/x}\|x⟩\|0⟩ for x = 1..3,133,452 (22-qubit register `x`), phase within 2^{-24}/x turns; each input tested 64×; verifier spec `ProblemSpecInvSqrt.for_n_p(10)` | `Q × (Toffoli + T/4)` (rotations priced in T gates) |
| `dqi` | Reversible RS(4095, 4025)/GF(2^12) syndrome decoder: syndromes in `S0..S69`, classical record `M` in `E0..E4094`; restore syndromes, apply phase (−1)^{Σ popcount(e_j ∧ M_j)}; 102,400 shots; failures tolerated but priced | `R(ε⁺) × Q² × T`, R(ε)=ln2 − ln(½+2ε) repetition factor |
| `dfthcsos` | ANGLE_k circuits (k=0..n−1) loading Givens-rotation angles of a factorized FeMoCo (76o/113e) Hamiltonian + `submission.npz` (`U`:(R,B,ORBITALS), `W`:(R,B,C), `H2_I`:(R,C), `H1_I`:(), `Hsym_lower`:(ORBITALS·(ORBITALS+1)/2,), `tree_edges`:(ORBITALS−1,2) uint) | `λ_eff × T_total × Q_total` over the whole block encoding; rejected if >128 qubits/circuit, Hamiltonian >20 mHa from reference, Λ>49.0, Egap>3.914898 Ha |

## Public leaderboard snapshot (2026-12-04)

| # | Team | Score |
| --- | --- | --- |
| 1 | Entangled Team (Sypetkowski, Day, Yeo, Jack, Li) | **35.26648** |
| 2 | Cat with 2 Qubits | 35.03188 |
| 3 | Z³C¹oherence | 34.38385 |
| 4 | Md Boktiar Mahbub Murad | 34.16254 |
| 5 | Quinn Gao | 34.14833 |
| 6 | Jongwon | 34.11107 |
| 7 | SuperPosition | 34.10444 |
| 8 | David Pilný | 34.09100 |
| 9 | Remielle Dan | 34.07840 |
| 10 | Yuqi_Jiang_PSU | 34.04173 |
| 11 | NeuralCodeGolf Revenger | 33.96420 |
| 12 | codebeforework | 33.94019 |
| 13 | Christoffer Thimsen | 33.86322 |
| 14 | GoooLooo | 33.85169 |
| 15 | KEPLER | 33.84166 |

## Top-10 public notebooks (code tab, sortBy=scoreDescending, 2026-12-04)

All cluster at ≈33.6234 — the private-LB leaders (≥34) apparently keep better
circuits private. The public frontier is a shared "portfolio" ecosystem:

1. kozykappa — "VQCC 33.62344 | Where the Frontier Is Tight" (36 votes)
2. dennis6886 — "Quantum Circuits 21.37712 | Fused DQI Reproduction" (53)
3. areebbb — "QAI | Trim the Loader, Tune the Circuit | 33.62344" (91)
4. alexchilton — "33.62 LB | Which Circuits Survive Private Salt?" (104)
5. ozertuu — "Google Quantum AI VQCC 33.62344 SOTA Apex" (98)
6. mizeroluckygall — "Quantum Circuits | 33.62344 One-Norm Kink Refit" (57)
7. jinusun — "VQCC | LB 33.62344 | Slack Step + Kink Audit" (14)
8. goodpjw2008 — "QCC | Past the One-Norm Kink | LB 33.62344" (31)
9. prvsiyan — "Verifier-Guided Quantum Circuit Optimization" (75)
10. ghazarosbarseghyan91 — "VQCC EDA, errors, ablation, explainability, etc" (10)

Observations from areebbb's notebook (fetched anonymously):
- The community re-uses each other's `submission.zip` archives via datasets
  ("Circuits That Survived the Salt", "QCC circuits live", "QCC DQI 392k-Toffoli
  decoder", "VQCC Own-Circuit Portfolio"). goodpjw2008's archive (18 members:
  invsqrt.kmb, dqi.kmb, 15× angle_k_*.kmb, submission.npz) is a known-good base.
- Score movement comes from **dfthcsos chemistry refits**: a better tensor
  factorization of the FeMoCo Hamiltonian cut cost ×22.91 vs the stock baseline
  at 12,872 Toffolis/block and 405 qubits (QROM-based loaders).
- "One-norm kink" refit: orthant-wise L-BFGS on the exact one-norm objective so
  coefficients can sit exactly at zero (sparse factorization → fewer/smaller
  angle circuits, lower λ_eff).

## Local toolchain

- `kickmix` **1.0.0 is on PyPI** → build/simulate circuits locally
  (`pip install kickmix`).
- Qualtran repo has `kickmix/` (C++ core + generators) and `docs/kickmix/`
  (format v2, binary format, instruction set, API reference) — cloned for study.
- Competition data (authoritative verifiers + `sample_submission` reference
  circuits + `kickmix.so`) needs an authenticated Kaggle account that joined the
  competition → via `KAGGLE_USERNAME`/`KAGGLE_KEY` secrets in the collect workflow.
- Paper: arXiv:2610.23832 (Khattar, Rubin, Gidney, Broughton, Low, Babbush),
  "Leveraging verifiable structure in quantum circuits to find more efficient
  compilations with agentic AI" — §III.A/B/C define the three benchmarks.

## Optimization plan (toward > 35.26648)

1. **Collect** top-10 notebooks + metric + datasets (GitHub Actions, this branch).
2. **Extract** their circuits/factorizations; identify the best known
   invsqrt / dqi / dfthcsos cost triples; recompute implied per-task ratios.
3. **Reproduce baseline costs locally** with kickmix (cost = operation
   statistics; verifier scripts reconstructable from the paper + metric).
4. **Optimize each task**:
   - invsqrt: better 1/√x phasing (Newton + bit-level tricks, measured-phase
     polynomials, fewer Toffolis via carry-save/multi-bit recoding); cost = Q×(T+T_g/4).
   - dqi: smaller/faster RS decoder (syndrome → error-sign computation), trade
     ε (failure rate) against Q²·T·R(ε).
   - dfthcsos: better FeMoCo Hamiltonian factorization (sparse one-norm refits,
     orbit optimization), smaller Givens trees, fewer ANGLE circuits, tighter
     λ_eff under the Λ/Egap/Hamiltonian-accuracy constraints.
5. **Validate** locally (fuzz-test like the verifiers: all valid inputs or many
   random ones, check input restoration, scratch cleanliness, phases).
6. **Package** `submission/submission.zip` (exact required layout) and submit via
   the Kaggle Submit workflow once credentials are configured.

## Blockers / needs from the user

- `KAGGLE_USERNAME` + `KAGGLE_KEY` **repository secrets** (for competition-data
  download, kernel outputs, and the final submission). Not needed for the
  anonymous collection of public notebook pages.