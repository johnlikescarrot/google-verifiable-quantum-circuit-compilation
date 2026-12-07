# VQCC 33.62521: EDA, hypotheses, error analysis, ablation, drift and explainability

This notebook takes apart our best submission on the public leaderboard of
[Verifiable Quantum Circuit Compilation](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation),
**33.62521** (submission 59488083, 2026-12-07 10:49), and the chain of public parts that led to it from 33.17067.
Every cost below comes from the **official verifiers** shipped with the competition, run in this notebook, and the
notebook writes `submission.zip` only when all three verifiers pass (Section 10). Section 9 checks the public parts
published after this set and swaps in any that verify cheaper. Each daily version is one iteration of that loop
(this one: 2026-12-07 #2).

| task | file | from |
|---|---|---|
| inverse square root | `invsqrt.kmb` 19ac00a3 | public notebook lestep/vqcc-hybrid-v36 |
| DQI | `dqi.kmb` 0af13d33 | public notebook goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62347 |
| chemistry | `dfthcsos/submission.npz` c31683db | public notebook dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction |

Our previous best, **33.62520**, is kept as the newest predecessor. **None of the circuits is our design**:
our part is picking, checking and combining them, and the analysis below. Files: dataset
[vqcc-33-29009-portfolio-and-ablation](https://www.kaggle.com/datasets/ghazarosbarseghyan91/vqcc-33-29009-portfolio-and-ablation).

**Contents**
1. Score anatomy and leaderboard drift
2. EDA: the circuits and the chemistry word table
3. Hypotheses, stated before the experiments
4. Error analysis: inverse square root tolerance, DQI failures across salts, chemistry gates
5. Ablation and part drift: each part swapped for its predecessors
6. Explainability: what drives cost inside each task, and whether a coded-word gauge lowers it
7. Findings: each hypothesis against its result
8. Knowledge graph: from these results to the next experiment
9. Upgrade: the newest public parts, verified against ours
10. Submission: write `submission.zip` only if every verifier passes


---

## 1. Score anatomy

The leaderboard score is the geometric mean, over the three tasks, of `reference cost / submitted cost`. So each task adds
`ln(ratio) / 3` to `ln(score)`, and a relative cut of `x` in any one factor of any one task moves the score by about `x / 3`.

| task | cost formula |
|---|---|
| inverse square root | `Q × (Toffolis + (T + rotation T) / 4)` per shot |
| DQI | `R(ε⁺) × Q² × Toffolis`, `R = 1.191` at 0 failures, +0.46% per failure |
| chemistry | `λ_eff × Toffolis × Q` |

The first cell runs all three official verifiers on the 33.62521 files. The verifier's salt here is `notebook-verification`;
the leaderboard uses a secret salt, which only matters for DQI (Section 4.2).


---

### 1.1 Leaderboard drift

Our scored submissions in order, with the running best. The jumps are part swaps: a better public file in one task
replaces ours. The axis is broken into two panels because the 31.7 → 33.1 jump (a new chemistry family) would flatten
everything else.


---

## 2. EDA

### 2.1 The circuits

Static operation counts from kickmix. For DQI and the inverse square root many operations are conditioned on measurement
outcomes, so the scored per-shot Toffoli count is lower than the static count.


---

### 2.2 The chemistry word table

The chemistry state preparation applies 75 Givens rotations per row, for 1,219 rows. Each rotation angle is a `brot`-bit word
loaded by one of 15 `ANGLE_k` circuits (5 words each). Below: the table's shape, how dense each bit position is, and how
many rows are **dead** for each loader, meaning the amplitude reaching that rotation is below 1e-9, so the loaded value
cannot matter there.


---

## 3. Hypotheses

Written before the experiments below; Section 7 checks each one against its result.

| # | hypothesis | test |
|---|---|---|
| H1 | invsqrt is limited by a few tight inputs, so relaxing them would cut the rotation T cost | 4.1: tolerance sweep over all 3,133,452 inputs |
| H2 | DQI's leaderboard result depends on the salt, and the two DQI files differ in robustness | 4.2: replay of six salts for 3bfc0146 and b183c793 |
| H3 | chemistry has slack left on at least one accuracy gate | 4.3: gate slack; 6.1: one-bit column rounding |
| H4 | the gain since 33.17067 comes mainly from chemistry loaders, not from weights | 5: ablation |
| H5 | the swaps since 33.29009 are independent: each part's gain adds up | 5: one-at-a-time vs all-at-once |
| H6 | loader Toffolis follow the number of 1 bits loaded more than the number of free (dead) entries | 6.2 |
| H7 | invsqrt cost depends on the size of `x`; DQI cost depends on the error weight | 6.3, 6.4 |
| H8 | a pi gauge on a Givens column (a coded-word symmetry) keeps the chemistry gates and lowers the loaders' algebraic AND count | 6.5 |
| H9 | the set is a component portfolio: each part is the best verified file for its task, so every one-part swap lowers the score | 5 |


---

## 4. Error analysis

### 4.1 Inverse square root: where the phase tolerance goes

The verifier runs every `x` in `1..3,133,452` and needs `|phase − β/√x| ≤ tol(x) = 2⁻²⁴ β/√x` on every shot. Rotations
finer than T are priced from the **smallest margin left over any x**, so a handful of tight inputs can set the T cost of
all rotations. Each `x` is run once here and the signed `error / tol(x)` is kept.


---

### 4.2 DQI: which shots fail, and what the salt does

DQI is the only task with a stochastic penalty. Test cases and measurement outcomes are seeded from the circuit's SHA-256
plus a salt, and the leaderboard salt is secret. Replaying the verifier's batches under several salts shows the error
weight `k` of every failed shot and how far the score can move. Both DQI files scored with 0 failures on their
leaderboard draws (3bfc0146 in 59147425, b183c793 in 59105008), so the replay below decides between them. 3bfc0146 is
6f292c66 with two commuting gates swapped: the circuit is the same, but changing even one byte changes the draw.


---

### 4.3 Chemistry: how close the weights sit to the accuracy gates

Chemistry has no stochastic part. The verifier checks three gates (`error_1 ≤ 0.02`, `error_2 ≤ 0.02`, `E_gap > 3.914898`)
and scores `λ_eff`. Refits push `λ_eff` down until the gates bind, so the slack left on each gate shows which constraint
is holding the score up.


---

## 5. Ablation and part drift: swap one part back at a time

Each row replaces exactly one part of the 33.62521 set with a predecessor, re-runs the official verifier for that task
(same salt), and recomputes the geometric mean:

- **inverse square root**: c52e0b94 (36 qubits) → 6709af70 (33.31072 set, 37 qubits) → b08370f2 (33.29009) → 75e43352 (33.28871) → bb676b95 (33.17067)
- **chemistry**: cb4ff0b9 → 6a16f180 (33.31072 set) → 905b24bf (33.31053) → f2b6cc37 (33.29009) → 0395a644 (33.28871) → e337917c (33.17067, 3,357-Toffoli loaders per pass)
- **DQI**: 3bfc0146 → b183c793 (the 33.31072 set's DQI)

The DQI row uses this notebook's salt; on the leaderboard each file draws its own salt.


---

### 5.1 Part drift across the sets

The same verified costs, read the other way: how each task's `reference / cost` moved from the 33.17067 set to today's,
indexed to the 33.17067 set (one axis, percent change). DQI is 6f78ecdd in the first three sets, b183c793 in the 33.31072 set and 3bfc0146 now.


---

## 6. Explainability

### 6.1 Chemistry: which angle columns carry the error budget

For each of the 75 Givens columns, the lowest bit is rounded away and the table re-scored with the official
`evaluate_words`. The change in `error_1`, `error_2` and `λ_eff` shows how much of the budget rests on that column's last
bit. With the gates binding (4.3), any column whose rounding still passes would be a place to store one bit less.


---

### 6.2 Chemistry: what a loader's Toffoli count follows

Each `ANGLE_k` circuit XORs the change from the previous batch into the word registers (`delta_k = batch_k ⊕ batch_{k−1}`).
Its Toffoli count is set against the number of 1 bits it loads and the number of dead (free) entries it may set freely.


---

### 6.3 DQI: Toffolis per error weight

The test distribution puts most shots at high error weight. If the decoder's cost depends on `k`, the scored `T` is
`Σ_k P(k) T_k`, and a cut at common weights is worth far more than one at rare weights. One batch of 256 shots runs at
each `k`.


---

### 6.4 Inverse square root: Toffolis against the size of `x`

Conditioned Toffolis count only on shots that fire them, so the mean cost can depend on the input. Each row runs 1,024
random `x` of one bit length; since every `x` is weighted equally, the longest bit lengths dominate the scored mean.


---

### 6.5 Chemistry: does a coded-word symmetry make the loaders cheaper?

A Givens angle and the same angle plus π give the same rotation up to a sign on two amplitudes, so adding
`2^(brot−1)` to a whole column (a **π gauge**) may leave the Hamiltonian, the gates and `λ_eff` unchanged while flipping
the top bit of every word in it. If that bit pattern is easier to load, the loaders could shrink. For each column the
cell applies a π gauge, a negation and π−θ, re-scores with the official `evaluate_words`, and keeps the columns where
every gate passes and `λ_eff` does not rise. It then counts the loaders' **algebraic AND count**: for each `ANGLE_k`,
the GF(2) rank of every ANF monomial's coefficient table over the address bits (best split of 2–5 low bits). That count
uses no don't-care entries, so it is a reference to set against the Toffolis the shipped loaders actually use.
This test first ran on the 28.24396 component portfolio (chemistry 6ef06081, 8-bit words): only column 0 survived a
π gauge, and the count stayed at 1,522 ANDs per pass.


---

## 7. Findings

The cell below writes this section from the results above, so it always matches the run.


---

### Experiments run outside this notebook (same day, exact checks)

- **Rotation refit of invsqrt 6709af70.** A bit-parallel simulator over all 3,133,452 inputs (1402.379 Toffolis per shot
  against the verifier's 1402.375) fed a cutting-plane LP that refits all 33 sub-T angles. The minimum margin moves by
  a factor of 1.000 (0.0002 cost units), and dropping any one rotation is infeasible. The angles are already minimax.
- **Resynthesis bound for chemistry loader 14** (the last loader, 285 dead entries). Treating every dead entry and every
  unused address as free, and allowing any XOR rewiring, none of its 205 Toffoli products can be removed. A saving would
  need a new product basis.
- **Dead-word, rounding and weight-only refits** on the same chemistry table were closed earlier: the weights sit at a
  KKT point with all three gates active.

**What this means.** Inside the current circuits there is no free cost left: invsqrt angles are minimax, chemistry gates
and columns are tight, and loader products are irredundant. Further gains need new constructions or better public parts. The 36-qubit invsqrt in this set is
one: it removes a qubit (worth about +0.30 at equal gates) but needs 2.6% more Toffoli-equivalents per shot, so the net is about +0.017.
10% fewer loader Toffolis would be worth about +0.58.


---

## 8. Domain knowledge graph: from these results to the next experiment

Sections 4 to 6 answer questions about the current files. To decide what to try next, those answers have to be joined with
everything already tried. The graph below does that. It is built by `src/knowledge_graph.py` from the project's 161
experiment records and the floor's own cost factors. It has seven node kinds:

| kind | examples | edges |
|---|---|---|
| task | invsqrt, dqi, dfthcsos | |
| cost term | qubits, Toffolis, lambda_eff, failed shots | cost-of → task |
| component | chemistry loaders, DQI decoder, invsqrt Newton | drives → cost, part-of → task |
| constraint | invsqrt tolerance, chemistry gates, DQI salt | |
| technique | loader synthesis, weight refit, qubit reuse, public merge … | targets → component, limited-by → constraint, requires → technique |
| experiment | each recorded attempt, outcome success / closed / open | tests → technique, closes → technique (exact bounds) |
| evidence | this notebook's H1–H7 verdicts | closes / supports → technique |

**Ranking.** The ranking uses three quantities:

- *lever*: the GM gain if a technique's whole headroom were won, from d ln GM = ⅓ d ln cost.
- *p*: a Beta(1, 1) posterior on the technique's own record, with three adjustments:
  - ×0.1 when an exact bound closed the technique on the current files;
  - capped at the p of any technique it *requires*;
  - for public merges, the hit rate over the last six days.
- *EV* = lever × p.

The cell then folds in this run's evidence:

- A rejected hypothesis closes a technique (p × 0.1).
- A supported one that exposes slack raises p by half.


---

### Reading the graph

- **Most closed techniques.** Weight refits (27 closed) and loader synthesis (16 closed, plus the exact loader-14
  bound) have the largest records. H3 adds that all chemistry gates bind. Their EV is now near zero.
- **Chemistry shape.** A smaller factorization such as (8,136,44) was worth +0.13 to +0.24 GM. It *requires* new
  loaders at the public compilers' efficiency, so it inherits loader synthesis's low p. The `requires` edge is what
  removes it from the top of a naive ranking.
- **Public merges.** These have the steadiest record: 5 hits in the last 6 days, about +0.023 GM per day. They are the
  production path.
- **Largest open levers.** invsqrt arithmetic and width, at about 0.22 to 0.30 GM. maoxin123's 36-qubit file in this
  set is the first public hit on width; most of the qubit's value went into extra Toffolis. The tolerance is fully used
  (H1), so a saving must come from the arithmetic itself, not the angles. These are new constructions, not tweaks.
- **DQI failures.** About 23 of the roughly 25 failures seen over 40 × 102,400 shots are shared by all three
  decoder variants. They cost about 0.028 GM in expectation on the unseen half of the test draw. Fixing them helps
  the private score even though it cannot move the public one.


---

## 9. Upgrade: the newest public parts, checked against ours

Sections 4 to 8 point the same way. The invsqrt tolerance is fully used and every chemistry gate binds, so the parts
cannot get cheaper by retuning; the low-weight DQI failures are the decoder's design (all weights `k ≤ 17` lie
outside its rolling tail, and covering one more weight costs more than it saves); and public merges are still the
steadiest source of gains. So this section takes the public parts that appeared after the 33.62521 set and runs them
through the same official verifiers:

| task | candidate | from | claim |
|---|---|---|---|
| chemistry | `dfthcsos/submission.npz` bebd5348 | dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction | verified below |

The DQI file 3fb3bafb (in most of the 33.40 archives) was checked in version 16: 8 failures over the six salts
against 5 for 3bfc0146, a 0.19% higher mean cost, so it is not a candidate here.

Each task keeps whichever file has the lowest verified cost. invsqrt and chemistry are deterministic, so one verifier
run settles them. DQI is not: each file gets its own test draw, and one failure costs about 0.15% of its cost, which
is far more than the gap between the two files. So the DQI candidate is replayed on the same six salts as Section 4.2.
The leaderboard's salt is fixed, so every DQI file we have submitted also has a seventh draw: its leaderboard result,
read as LB cost / six-salt mean cost (`src/version_policy.py`, from all versions of this notebook). A file never
submitted gets the median draw of the files that were. The candidate replaces the current DQI file only if its mean
cost over these seven draws is lower. (Version 39 picked 5348a553 on six salts at -0.12%; its leaderboard draw was
+1.35% above the median, about 9 more failed shots, and the score fell from 33.62519 to 33.49151.) Section 10 submits the result only if
all three verifiers pass on the assembled set.


---

### 9a. invsqrt self-improvement: re-fit the fine rotations of every invsqrt, exactly

Section 4.1 showed the inverse square root uses its whole tolerance, so its cost is set by how well the 33 fine
`Z_POW` rotations use the margin: the verifier prices each one at about `0.56 log2(n / eps) + 5.3` T, with eps
proportional to the minimum margin over all inputs. Public invsqrt files are often edited (a phase repair, a moved
measurement) without re-fitting those angles, which leaves margin unused. For the main invsqrt and every invsqrt
candidate this cell:

1. simulates the circuit on **every** input `x <= 3,133,452` (bit-parallel, one shot, the verifier's own phase units);
2. re-fits all rotation angles by a cutting-plane minimax LP (maximise the smallest margin over all inputs) and tries
   dropping each rotation in turn;
3. writes the re-fitted circuit back to `.kmb` and adds it as a Section 9 candidate, so the official verifier decides.

A circuit whose angles are already minimax produces no candidate (the usual outcome for a file that was refitted).


---

## 10. Submission

The cell below writes `/kaggle/working/submission.zip` from the set Section 9 picked (the 33.62521 set if no
candidate won or the assembled set failed a verifier) only when:

- the three official verifiers above returned `PASS` for it;
- every part still matches its pinned SHA-256 prefix.

It runs even if an optional section above hit the wall-clock limit, because it verifies again where needed. A DQI shot
that fails on this notebook's salt is printed, not blocking: the leaderboard draws its own shots with its own salt.
