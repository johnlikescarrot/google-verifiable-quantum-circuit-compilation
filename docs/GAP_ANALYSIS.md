# Gap analysis: 32.85306 → beyond 35.26648

## 1. Where we stand

Validated archive (`docs/SUBMISSION.md`): **32.85306** geometric mean, all three tasks PASS with
the competition's own verifiers. That is the best *fully source-rebuildable* public portfolio
reachable from this environment.

## 2. What "beyond 35.26648" costs

The score is `(r_invsqrt · r_dqi · r_dfthcsos)^(1/3)`. From 32.85306, a factor of
`(35.26648 / 32.85306)^3 = 1.237` in the *product* of the three ratios is needed — i.e. **−19.2 %
on the three costs combined**. Three independent ways to get there:

| Route | Required change | Public frontier known to reach it |
|---|---|---|
| invsqrt only | 61,696 → 49,870 (−19.2 %) | needs 35–36 qubits *and* <1,470 T-eq; public best 60,145.79 (36 Q) = −2.5 % |
| dqi only | 305.0e9 → 246.6e9 (−19.2 %) | needs Q 900 → 840 or T −19 %; public best 3.05e11 at 900 Q = 0 % |
| dfthcsos only | 255.2M → 206.3M (−19.2 %) | needs T 13,430 → 10,860 or Q 405 → 327; public best 244.3M = −4.3 % |
| realistic mix | invsqrt −8 %, dqi −7 %, chemistry −6 % | product −19.6 % → **35.2** |

### Known public frontier vs. ours (measured by other participants, 2026-12-03)

| Task | Public frontier | Q | ratio | vs. our cost |
|---|---|---:|---:|---:|
| invsqrt `19ac00a3` | 60,145.79 | 36 | 34.53 | −2.51 % |
| dqi `3fb3bafb` | ~3.05e11 | 900 | ~80.1 | ≈ 0 % |
| chemistry `6a16f180` + 3,225-T loaders | 244,298,424 | 405 | 13.735 | −4.28 % |
| **best public set** | | | **33.62315** | product −6.6 % |

So even a *perfect* harvest of the current public frontier only yields ≈33.62, still 4.7 % short of
35.27. Beating 35.27 requires **original work on top of the frontier**, most plausibly:
invsqrt width (one qubit at 36 Q is 2.8 % of the task ≈ 0.32 score) and chemistry loaders.

## 3. What blocks each route from this environment

| Lever | Blocker | Fix |
|---|---|---|
| Harvest the 33.62 frontier files | Kaggle-only datasets; sandbox cannot reach Kaggle; Actions has no credentials | add `KAGGLE_USERNAME`/`KAGGLE_KEY` repository secrets → the harvest workflow can pull all 10 top notebooks + frontier bundles |
| Submit to Kaggle | same | same secrets + accepted competition rules on that account |
| Original invsqrt 35-qubit generator | we hold only the *compiled* 37/36-qubit files upstream; the generator line (Syed v12) builds a 46-qubit circuit (80,162) | implement the width-reduction passes (measure-and-recompute digits, lent wires) on the 39-qubit generator we *can* rebuild → 38/37 Q at ≈1,620 T-eq would give 61,696 → 53,000 (−14 %) |
| Original chemistry λ_eff refit | 20 mHa error budget already ~exhausted (19.9999 mHa); Λ floor 49.0 | refit (W, H2_I) with the SQP/gauge moves documented publicly; each −0.1 in λ_eff is −0.2 % |
| Original DQI qubit reduction | 900-qubit decoder; every qubit is 0.22 % | cheapest real lever left; the in-place Berlekamp–Massey line has documented 901→900 and 889→888 reductions |

## 4. Order of work (highest value per unit effort)

1. **Credentials** (blocking, user action): repository secrets `KAGGLE_USERNAME`, `KAGGLE_KEY`.
   With them, one workflow run harvests the exact 10 top-scoring notebooks *and* the frontier
   bundles, writes `reports/harvest.json`, and can submit.
2. **Overlay the frontier files** on our validated archive (mechanical; gains to ≈33.62).
3. **Original work**, in this order: invsqrt width (documented passes), chemistry loaders
   (dead-word chain), DQI gate rewrites. Each is verified by the official verifiers before packing.
4. **Submit** (max 5/day, ~45 min per scoring run) and iterate.

## 5. Guardrails

* Never submit a zip that has not passed all three official verifiers at the default salt.
* One failing task rejects the whole submission, so the pipeline fails closed.
* Keep the salt fixed and report the salt with every measurement (DQI's ε⁺ is draw-dependent).
