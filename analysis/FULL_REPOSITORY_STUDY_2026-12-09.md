# Full repository study + record plan — 2026-12-09

Session request: study the whole repository, download the ten highest-scoring
Kaggle code entries through GitHub Actions, analyse them, and produce a
`submission.zip` scoring **above 35.60678**, submit it, and keep every step
moving through merged Pull Requests.

This document is the entry point for the session. It restates the *verified*
facts (not estimates), the exact arithmetic of the gap, and the execution plan
that the follow-up PRs implement. Nothing here claims a record that Kaggle has
not returned.

## 1. What the repository is

| Layer | Modules | Role |
| :--- | :--- | :--- |
| Grader model | `score_model`, `dfth_cost`, `dfth_lambda`, `metric_sensitivity` | Exact closed-form re-implementation of the three official cost functions and their gates; used to invert "what has to move" before spending Actions minutes or a Kaggle slot |
| Kaggle I/O | `probe_kaggle`, `kaggle_client`, `arena_submit`, `submission_guard`, `submit_archive` | Read-only state probe, top-10 downloader, always-submit uploader, monotonic guard, quota accounting |
| Optimizers | `optimizers/{invsqrt,dqi,dfthcsos}_opt` (274k lines combined) | LP/minimax rotation re-tuning, gate cancellation, ancilla compaction, ANF loader synthesis, Gram-gauge one-norm refit |
| Verification | `verifier_runner`, `verified_archives`, `evidence`, `ledger` | Multi-salt official-verifier adapter; Release audit; truthful score ledger |
| Analysis | 31 workflow files | Probes, frontier studies, Λ levers, feasibility sweeps, submission paths |

Every score in the repository is classified as `verified` (Kaggle `COMPLETE`
score whose archive SHA-12 appears in a Release with a readable
`verification_summary.json`), `local` (the multi-salt verifier's estimate) or
`claimed` (text extracted from a public notebook title). Only the first may be
compared with the leaderboard.

## 2. Where we actually stand (verified)

| Item | Value | Source |
| :--- | :--- | :--- |
| Our best Kaggle score | **33.62520** | refs `59526548` / `59526421` / `59525614`, `COMPLETE` |
| Local worst-salt GM of that archive | **33.62501925** | 4/4 salts PASS (`analysis/rounds/build-47986214968.json`) |
| Live #1 | **35.60678** | Entangled Team, probe 2026-12-09 |
| Live #2 | 35.51231 | Z³C¹oherence |
| Daily submission quota | 5 per UTC day | `state/best_submission.json`, probe |

Per-benchmark measured costs of the incumbent archive:

| task | cost | ratio | Q | T | binding gate |
| :--- | ---: | ---: | ---: | ---: | :--- |
| `invsqrt` | 60,127.786 | 34.539 | 36 | 1,433 CCX + 33 rotations (1,670.2 TEQ) | 22-qubit `x` register + clean scratch |
| `dqi` | 3.0503e11 | 80.122 | 900 | 316,115.9 | `R = 1.19126` = zero-failure Clopper-Pearson floor |
| `dfthcsos` | 2.4426e8 | 13.738 | 405 | 12,870 | `error_1 = error_2 = 0.0199995` vs `0.020`; `E_gap` at floor; `Λ = 282.4` |

`GM = (34.539 · 80.122 · 13.738)^(1/3) = 33.62502`.

## 3. The gap, exactly

```
GM 33.62502 -> 35.60678          = ×1.058936
product of the three costs must fall by 1.058936³ = 1.187437   (−15.78 %)
```

Because `d log GM / d log C_b = −1/3` for every benchmark, the work is
interchangeable in log space:

| route | physical requirement |
| :--- | :--- |
| even split | **−5.566 %** on each of the three |
| `invsqrt` only | `Q 36 → 34.0`, or −263 Toffoli-equivalents of 1,670 |
| `dqi` only | `Q 900 → 830` at equal `T` (quadratic), or `T` −15.8 % |
| even split, `dqi` | `Q 900 → 874.6` |
| even split, `dfthcsos` | `λ_eff 46.862 → 44.253` at equal `T·Q` |

## 4. What has already been measured closed (do not re-litigate)

These are measurements in `analysis/`, each reproduced by a module in
`src/vqcc/`, and each one rules out a "free" route:

1. **Recombination cannot reach it.** Deduplicating the top-10 by SHA-256 yields
   1 unique `invsqrt` (`19ac00a3…`), 1–3 byte-level re-draws of one `dqi`, and
   2–5 copies of one `dfthcsos` factorisation. The 30 nominal portfolios span
   0.0001 in GM (`FRONTIER_ANALYSIS_2026-12-08.md` §2).
2. **`invsqrt` compact synthesis is 22.7× worse.** The fresh Chebyshev family
   builds at `Q = 40` with 34,170 Toffoli-like gates, static cost 1.37e6 vs the
   frontier's 6.01e4 (`COMPACT_INVSQRT_VERDICT_2026-12-08.md`).
3. **`invsqrt` rotations are exhausted.** 33 rotations = 235.8 of 1,670.2 TEQ
   (14.1 %); the minimax LP gain is ~4e-6.
4. **`dqi` `R` is at its floor** and `Q` has zero renumbering headroom (peak live
   ancillas 60 against 840 protected syndrome qubits).
5. **`dqi` measurement-based cleanup is impossible.** `hmr` is an X-basis
   measurement and `bit_store` writes only Python constants, so the syndrome
   cannot be copied to classical bits and the reverse EEA cannot be deleted
   (`MECHANISM_AUDIT_2026-12-08.md`).
6. **`dfthcsos` is at a joint wall.** `Λ` reduction via `H2_I` is blocked by
   `E_gap` (anti-correlated through the same variable); every `w` sign flip moves
   `error_2` by 43 %, i.e. 10⁷× the 5e-9 headroom; the neighbouring shapes
   `(9,105,45)`, `(8,118,45)`, `(9,104,42)`, `(8,118,40)` are infeasible at
   `error_1 ≈ 0.09` (`RECORD_CEILING_PROOF_2026-12-08.md`).

## 5. The open lever, precisely stated

The only place where a single *structural* change has record-sized magnitude
that has **not** been exhausted by measurement is the `dfthcsos` loader:

```
C_dfthcsos = λ_eff · T_total · Q_total ,   T_total = 12,870 ,   Q_total = 405
```

`T_total` is dominated by the `ANGLE_k` family (6,448 Toffolis for 15 circuits
of 1,219 addresses × 35 bits) plus `2(N−1)(2·brot−1)` Givens rotations. A
−15.78 % cut here is worth the entire record and touches no acceptance gate.
The repository already contains the right tool (`synthesize_anf_table`,
`best_anf_plan`, the `ANF_J_SWEEP`, `requantize_angle_words`) — what has not
been done in one place is a **joint `(J, brot, N)` loader sweep priced by the
official `costs_prepare` module with the words held fixed**, i.e. spending
verification only on the predicted argmin. That is what the next PR builds.

Secondary, smaller-magnitude but additive levers kept live for the same run:

* `dqi` `Q 900 → 874` (−5.6 % on `dqi` alone = +1.9 % GM).
* `dfthcsos` `λ_eff` refit at `brot = 8` (quantization relief) under the
  1e-6 BLAS-safe margins.

## 6. Execution plan (one PR per stage, merged in score order)

| Stage | PR | What it does | Exit criterion |
| :--- | :--- | :--- | :--- |
| **S0** | this document | Full repository study; verified-vs-claimed ledger; the gap arithmetic above | merged |
| **S1** | `deploy/download-top10` | Download **all ten** highest-scoring code entries with every output (notebooks, logs, `submission.zip`, unpacked `invsqrt.kmb` / `dqi.kmb` / `dfthcsos/*`, JSON receipts); publish a bounded evidence bundle + manifest | a merged PR containing the fresh manifest/report and downloaded artifacts (binaries in Release, not git) |
| **S2** | `deploy/loader-sweep` | Joint loader sweep priced by the official cost module; emit the predicted-argmin candidate family | a `verification_summary.json` from the official verifier |
| **S3** | `deploy/build-submit` | Build `submission.zip`, multi-salt verify 4/4, upload to Kaggle, poll to `COMPLETE`, record the real score | a Kaggle ref + score in `state/best_submission.json` |

Ordering of merges is by the **score of the archive each PR produces**: S1
produces no archive (infrastructure), S2 produces a verified candidate, S3
produces the scored archive. The PR bodies carry the score table so the merge
order is auditable.

## 7. Honest success criterion

A record is claimed only when Kaggle returns `publicScore > 35.60678` with
status `COMPLETE` for the exact archive whose SHA-256 is recorded. A local
worst-salt GM, however high, is a forecast. Every stage above keeps that rule:
S3 submits unconditionally (the user's instruction), but the *claim* is gated on
the returned number.

## 8. Reproduction

```bash
# verified state of this account
PYTHONPATH=src python -m vqcc.probe_kaggle --out probe/kaggle_state.json

# the exact gap and the per-lever budget
PYTHONPATH=src python -c "from vqcc.score_model import *; print(plan_for_target(35.60678))"

# truthful reconciliation of probes, state and Releases
PYTHONPATH=src python -m vqcc.ledger --markdown analysis/SCORE_LEDGER.md
```
