# Strategic analysis — route to a record-breaking submission (> 35.49916)

Date: 2026-12-07 (UTC). Produced by direct study of the repository pipeline,
the closed-form score model (`src/vqcc/score_model.py`, verified against the
official verifiers to rel. error 1e-9), the top-10 Kaggle harvest
(`analysis/ANALYSIS_REPORT.md`, `analysis/top10_manifest.json`) and the prior
rounds' verified build (Actions run `47801417125`).

## 1. Exact scoring model

```
GM = (REF_invsqrt/C_invsqrt * REF_dqi/C_dqi * REF_dfthcsos/C_dfthcsos) ** (1/3)

C_invsqrt  = Q * (T_ccx + (T_t + n_rot*(0.56*log2(1/eps) + 5.3)) / 4)
             eps = pi * min_margin_units / 2^64 / n_rot
C_dqi      = R(eps_+) * Q^2 * T,  R(eps) = ln2 / -ln(1/2 + 2*sqrt(eps))
             eps_+ = one-sided Clopper-Pearson upper bound (delta = 2^-128)
C_dfthcsos = lambda_eff * T_total * Q_total
```

Hard gates (violation = zero score): dqi `eps_+ < 1/16` and syndrome `S`
restored with no `Z_POW`; dfthcsos `error_1, error_2 < 0.020`,
`Lambda > 49.0`, `E_gap > 3.914898`, `max_k Q <= 128`; invsqrt x-width 22,
scratch clean, pointwise tolerance `2^-24/sqrt(x)`.

## 2. Verified baseline and the record gap

| Task | Q | driver | cost | ratio (ref/cost) |
|---|---:|---|---:|---:|
| invsqrt | 36 | 1433.25 CCX + 33 rotations (235.8 TEQ) | 60,127.786 | 34.5393 |
| dqi | 900 | T=316,115.9, eps_+=8.66e-4 (0 failed shots) | 3.0503e11 | 80.1223 |
| dfthcsos | 405 (=9x45) | T_total=12,870, lambda_eff=46.8615 | 2.4426e8 | 13.7379 |

GM = **33.62502** (local, worst of salts `""`, `private-1..3`); the account's
best *Kaggle* public score is **33.62520** (ref `59482755`, archive
`40861bdd6de0`). The leaderboard record to beat is **35.49916**.

`GM 33.62502 -> 35.49916` requires the product of the three ratios to grow by
**(35.49916/33.62502)^3 = 1.1767x**, i.e. a **5.28% cost cut on every task**
(the geometric mean makes every benchmark equal in log space), or a single-task
cut of **15.0%**.

## 3. Saturation map — what is already exhausted

| Lever | Status | Evidence |
|---|---|---|
| invsqrt rotation re-tuning (LP minimax) | **exhausted** | margin 58,803,290 (2^-64 turns) is the equioscillation optimum; retuning gains 3.9e-6 TEQ |
| invsqrt greedy rotation dropping | **exhausted** | every dropped rotation collapses min_margin and raises total cost |
| dqi repetition factor R | **exhausted** | 0 failed shots across salts => R at the Clopper-Pearson floor 1.19126 |
| dqi naive ancilla compaction | **exhausted** | live-interval coloring is exact; peak concurrent live ancillas = 60 |
| dqi gate cancellation | **exhausted (locally)** | adjacent + windowed self-inverse cancellation at fixpoint |
| dfthcsos weight refits (gauge + SLSQP + OWL-QN) | **exhausted** | error_1/error_2 pinned at 0.0199999999 vs the 0.020 wall; E_gap at floor |
| dfthcsos compact re-factorizations (9,105,45)/(8,118,45)/(9,104,42)/(8,118,40) | **infeasible** | error_1 ~0.09, error_2 ~0.19-0.20 (10x over the gate) |

The 0.36 -> 33.625 journey was entirely structural rewrites. The remaining
17.67% product gain is likewise structural.

## 4. The three moves that are mathematically capable of the record

1. **dqi workspace reduction (9.0% cost cut = +3.0% GM alone).**
   `cost ~ Q^2`; `Q = 840 syndrome + 60 ancilla`. Syndrome wires are protected
   data; the 60 ancillas are peak-live workspace of the Reed-Solomon MBUC
   decoder. Shedding 18-22 ancillas (Q -> 878-882) with **at most 5% T-count
   growth** is a net win ((878/900)^2 = 0.9517). This needs decoder
   re-synthesis / re-scheduling, not compaction. The anatomy report measures
   where the peak comes from before any rewrite.
2. **invsqrt Toffoli-equivalent cut (~5.4% = +1.8% GM).**
   33 rotations cost 235.8 TEQ (7.15 each at eps ~ 3.0e-13). Dropping ~12
   rotations at a cost of <86 extra CCX is a net win (1 CCX = 1 TEQ << 7.15).
   Candidate route: piecewise-quadratic Chebyshev loader with deferred phase
   (the compact builder `build_compact_invsqrt_circuit` is the testbed).
3. **dfthcsos ANGLE loader family (~2-10% = +0.7-3.5% GM).**
   The verifier cost is `lambda_eff * T_total * Q_total` where, per the
   documented semantics (analysis/METRIC_INTERNALS_2026-12-07.md),
   `angles_toffoli` is the **mean per-shot loader Toffolis** over the
   ANGLE_k family (forward + reverse passes) and `Q_total` carries
   `angles_persistent = batch_size * brot` plus the family's max temporary
   qubits on top of the outer/inner state-prep widths. **Both score factors
   shrink with SMALLER batches J**, so the sweep leads narrow-first
   (`ANF_J_SWEEP = (1..8)`) at identical word content; every candidate is
   word-round-trip verified and multi-salt verified before it can replace
   the incumbent family, and the documented `T_total`/`Q_total` formulas
   give the pre-verify prediction (`dfth_cost.py`). The Bilinear-ANF
   compiler produces exact families at any J with multi-seed GF(2) basis
   search (`best_anf_plan`) minimising per-loader Toffolis.

Combined potential: `1.090 x 1.054 x 1.05` -> GM ≈ **35.79 > 35.49916**.

## 5. Risks and constraints

- **Private-salt fragility.** Kaggle injects an unknown `--salt`; margins must
  hold with strict safety (`error <= 0.019995`, `E_gap >= 3.914900`,
  `Lambda >= 49.0001`, dqi 0 failed shots on all of `""`, `private-1..3`).
  Any structural rewrite is gated by the multi-salt verifier before it can
  enter `submission.zip`.
- **Daily quota.** 5 Kaggle submissions/UTC day, shared across all work on the
  account. `vqcc.submission_guard` only submits strictly-monotonic candidates
  and reserves 2 slots unless delta >= 0.005 or the record target is beaten.
- **Actions crowd control.** Shared concurrency groups (`repo-sync-main`) get
  pending runs cancelled when the group is saturated; research workflows use
  private concurrency groups (`deep_frontier.yml`).
- **Score provenance.** A local worst-salt GM is not a Kaggle score. Claims of
  improvement require: verified archive -> submitted -> `COMPLETE` poll with a
  higher public score.

## 6. Execution plan for this session

1. Harvest the current top-10 code entries via Actions (`deep_frontier.yml`) and
   publish refreshed analysis + circuit anatomy (this document + generated reports).
2. Structural optimizer work in priority order: dqi ancilla scheduling,
   dfthcsos loader family, invsqrt loader/rotation trade — each candidate
   verified across 4 salts before entering the portfolio.
3. `build_and_optimize.yml` on the branch produces `submission.zip` +
   `verification_summary.json` + gap report; `submit_and_sync.yml` submits the
   highest-scoring archive under the monotonic guard and polls to completion.
4. Every work unit lands as a PR; PRs are merged in descending order of the
   verified score of the `submission.zip` they carry.
