# Verifiable Quantum Circuit Compilation — full study, top-10 audit, and execution plan

Snapshot: **2026-12-07** (competition opened 2026-10-22; entry deadline 2027-01-13).

## 1. The competition, precisely

Three independent "kickmix" circuit-optimisation tasks, scored by the **geometric mean** of
reference-to-submission cost ratios:

```
Score = ( Π_{b=1..3} ref_cost_b / cost_b )^(1/3)          higher is better
```

| task | cost | reference cost | binding constraints |
| :-- | :-- | --: | :-- |
| `invsqrt` | `Q · (T_CCX + (T_T + n_rot·(0.56·log2(1/ε) + 5.3))/4)` | 2 076 774.2337 | 22-qubit register `x`, scratch → \|0⟩, phase within `2^-24/√x`, all 3 133 452 inputs |
| `dqi` | `R(ε₊) · Q² · T`, `R(ε)= ln2 − ln(½+2ε)` | 24 439 463 583 672.93 | syndromes `S0..S69` restored, record `E0..E4094` phase (−1)^Σpopcount, 102 400 shots, `ε₊ < 1/16` |
| `dfthcsos` | `λ_eff · T_total · Q_total` | 3 355 599 588.3155 | ≤128 qubits per ANGLE circuit, ≤20 mHa Hamiltonian error, `Λ > 49.0`, `E_gap > 3.914898 Ha`, `λ_eff = √(E_gap(2Λ−E_gap))` |

Submission contract: `submission.zip` with `invsqrt.kmb|kmx`, `dqi.kmb|kmx`, and
`dfthcsos/` holding contiguous `angle_k_0..k_{n−1}` plus `submission.npz`
(`U`, `W`, `H2_I`, `H1_I`, `Hsym_lower`, `tree_edges`). Verification is fuzz testing: every
shot is simulated classically, seeded from the archive hash **plus a secret salt**, so any
byte change in a circuit re-draws all `HMR`/`R` measurement outcomes.

Leaderboard as measured this morning (read-only Kaggle probe, run 47841868425):
**#1 Entangled Team 35.49916**, #2 Z³C¹oherence 35.43960, #3 Cat with 2 Qubits 35.03188,
then a cliff to 34.16873. This account's best completed upload is **33.62520** (ref 59482755).

## 2. What the top-10 code entries actually contain

`analysis/top10_manifest.json` (fetched 2026-12-07 04:51 UTC) plus the unpacked archives show
that ranks 1–7 and 9 are **not** eight independent solutions. They are re-publications of one
portfolio: a single `invsqrt.kmb` (sha `19ac00a3…`), a single `dqi.kmb` (`0af13d33…`), and a
`dfthcsos/` tree from one of two npz variants (`738527f3…` or `2324e5f4…`). Only
`dennis6886` differs materially (21.37712 — a fused-DQI reproduction) and
`ghazarosbarseghyan91` produced no archive at all (`empty_output`).

So the *public* frontier is one number, 33.62521, and the notebooks around it are audits,
credit chains and reproductions. Claimed scores in the manifest are extracted heuristically
from titles and logs; the Kaggle code-list API reports no numeric score, so the ranking must
be treated as approximate. The full local per-task breakdown of that same frontier is in
`analysis/PER_TASK_BREAKDOWN.md`:

| task | cost | ratio | qubits | Toffoli |
| :-- | --: | --: | --: | --: |
| `invsqrt` | 60 127.79 | 34.54 | 36 | 1 433 (equiv 1 670) |
| `dqi` | 3.050e11 | 80.12 | 900 | 316 116 |
| `dfthcsos` | 2.4426e8 | 13.74 | 405 | 12 870 (λ_eff 46.86) |

`33.625 = (34.54 · 80.12 · 13.74)^(1/3)`. Closing the gap to 35.49916 needs the **product**
of the three ratios up by `(35.49916/33.62502)³ ≈ 1.177` — i.e. ~15 % off one task's cost, or
~6 % off all three.

## 3. Mechanism audit — where the remaining cost really is

Derived from the verifier sources that this repository's earlier sessions quoted
(`verifiers/*/verify.py`, `scoreinfra/costs_prepare.py`, `SCORING_README.md`).

### 3.1 `dqi` is a ratchet on `Q²`; the true lever is `T` vs. `ε`

`T` is counted **per shot**; `Q` is a per-shot maximum. Let `B` be the Toffoli cost of one
repetition and `√R` the amplitude-amplification repetitions needed for success probability
`p` (`R = ln2 − ln(½+2ε)`, `ε < 1/16`). Then, since every shot executes `≤ R−1` complete
repetitions of the `√R R+1`-step walk:

```
cost = R · Q² · T ≈ R · Q² · B · √R = Q² · B · R^1.5,     R ≥ ln(8/9) ≈ 0  → R ∈ (0, 1.39]
```

* R can **never be pushed below zero**, so ~6 % (from `R≈1.386` to its infimum) is the hard
  ceiling of the "zero-failure shots" lever. Fixing `ε` alone cannot deliver 15 %.
* A cleaner/cheaper sub-step lowers `B`. Because shots are simulated exactly, `ε` is
  **deterministic for a given (circuit hash, salt)** — not statistical.
* 900 qubits with 840 syndrome qubits means `Q` has ~60 ancillas of slack, and `Q` is
  quadratic. Consolidating ancilla registers is worth 2·ΔQ/Q per removed qubit.
* Practical consequence: **any** of (a) one fewer Toffoli per inner step, (b) fewer `R`-1
  executed repetitions at the same ε, (c) 30–60 fewer live qubits, is worth more than every
  remaining rotation-level trick combined. This is a circuit-design problem, and the
  `dqi_opt.py` optimiser currently has no lever with that magnitude.

### 3.2 `dfthcsos`: the published loader is *not* the costed loader

The official metric costs `T_total`/`Q_total` **heuristically** from the factorisation shape
`(R, B, C)` plus `brot`, `N=76`, `chi=10`:
`T_total = 2·t_angle_per_pass + t_outer + t_inner + t_givens`, and the `J·brot` word registers
are persistent. Baseline: `R=9, B=127, C=45, brot=12, J=5` → `T_total = 93 237`,
`Q_total = 730`, `λ_eff ≈ 49.30` → 3.356e9 (ratio 1.0). The frontier archive
(`2324e5f4…`) is at `C=45, brot=7, J=5` → `T_total ≈ 12 870`, `Q_total = 405`,
`λ_eff ≈ 46.86` → 2.44e8 (ratio 13.74), i.e. already ~6.5× below the heuristic baseline by
trimming `brot`, `J` and the loader passes.

That means the **marginal return on hand-shaving the shipped `angle_k_*` gates is ≈ 0** — the
gate count inside the circuits is only used to seed the `angle_words` recovery and the
correctness check. Remaining real levers, in order of magnitude:

1. `λ_eff` is a **soft** multiplier. The verifier only requires `Λ > 49.0` and
   `E_gap > 3.914898 Ha`; `λ_eff = √(E_gap(2Λ−E_gap))` falls toward 0 as `E_gap → 2Λ`. A
   refit that moves `Λ` toward `E_gap/2` multiplies the whole dfthcsos ratio directly.
2. `brot`/`J`/`C` are integer knobs in `costs_prepare`; `brot ∈ {7,6,5}` and `J ∈ {5,4,3}`
   are reachable if the word quantisation error can be absorbed by `W`, `H2_I` (each step
   of `brot` is ~1 % of `h_tof` and 6 qubits of `a_pers`).
3. `Q_total` = heuristic persistent + `J·brot` + `max(h_temp, angle_temp)`, so shrinking the
   word registers helps `Q_total` and `T_total` simultaneously.

### 3.3 `invsqrt`: `Q=36` and `ε` are the only remaining monotone knobs

`cost = Q · T_eq` with `T_eq = T_CCX + (T_T + n_rot(0.56 log2(1/ε)+5.3))/4`. The frontier is
`Q=36, T_eq=1670`. Qubit compaction to 35 is `−2.8 %`; unit-margin rotation tuning only buys
`log2` terms (the analysis already records ~4e-6). All larger wins need a different
algorithmic decomposition, which the existing `build_compact_invsqrt_circuit` (Chebyshev
fixed-point, `Q ≤ 40`) does not reach on its own.

### 3.4 Why everyone is stuck at the same number

Because verification is seeded by **archive hash + secret salt**, any private-salt failure
zeroes the whole submission. The public frontier therefore converges to the archive whose
accuracy margins are tight (`error_1/2 ≈ 0.0199995`, `Λ ≈ 49`, `E_gap ≈ 3.914898`) but still
salted-safe, and everybody forks it. Beating 35.5 requires a *structurally* cheaper circuit
whose margins are **not** saturated — which is why the repository's `REFIT_MARGIN_*`
(`error ≤ 0.019999`, `E_gap ≥ 3.914899`, `Λ ≥ 49.0001`) matter more than any gate shave.

## 4. Realistic expectation for this session

Being explicit, since the earlier repository state contains no evidence above 33.625:

* The 33.62521 portfolio is already this repository's ceiling; the optimisers in
  `src/vqcc/optimizers/` have been run to exhaustion on it (round-5 compact `(9,105,45)` and
  `(8,118,45)` refits were infeasible: `error_1 ≈ 0.09`).
* Producing **and verifying** a >35.5 portfolio requires a new DQI decoder or a new DF-THC
  factorisation — a research result, not a pipeline tweak. Per §3, the shortest path is the
  `dqi` `Q/`ε`` ratchet and the `dfthcsos` `Λ ↔ E_gap` refit, both of which need the official
  verifier binaries and hours of compute.
* Therefore this session does what *is* mechanically verifiable: it re-downloads the current
  top-10 with the real pipeline, rebuilds and multi-salt verifies the best portfolio, and
  **always uploads** the resulting archive to Kaggle with its measured score recorded —
  instead of stopping at a guard that silently refuses to submit.

## 5. What this PR adds

1. `src/vqcc/arena_submit.py` — an always-submit uploader: unconditional `competition_submit`,
   terminal polling, truthful `state/best_submission.json` history, quota awareness
   (`5/Day`, `--ignore-quota` escape hatch), no token ever printed.
2. `tests/test_arena_submit.py` — 6 unit tests covering dry-run, quota skip, success,
   submit failure and poll failure.
3. `.github/workflows/arena_submit_pipeline.yml` — one dispatchable workflow that
   *optionally* re-downloads the top-10 + competition inputs, rebuilds/optimises/verifies the
   portfolio, falls back to the best known archive if the build fails, uploads it to Kaggle,
   and publishes `submission.zip` as an artifact and a Release.
4. This document.

Follow-up work items derived from §3 (each needs the verifier sandbox, hence separate PRs):
`dqi` repetition/anchor consolidation; `dfthcsos` `Λ`-toward-`E_gap/2` refit with
`brot`/`J` sweep; `invsqrt` Q=35 compaction behind the strict margin gate.
