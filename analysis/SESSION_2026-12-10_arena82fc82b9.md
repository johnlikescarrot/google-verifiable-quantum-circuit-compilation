# Session record — 2026-12-10 (branch `arena/82fc82b9-google-verifiable-quantum-circ`)

Task for this session, verbatim in substance:

1. examine the entire repository;
2. download **all ten** highest-scoring Kaggle code submissions (notebooks, outputs,
   logs, input/output data) **via GitHub Actions**;
3. conduct an in-depth analysis and generate `submission.zip` **via GitHub Actions**,
   aiming at a record-breaking score **above `35.66331`**;
4. **always** submit the highest-scoring `submission.zip` to the competition
   (`KGAT_6f6d1e86d587dbef153343a0a1a1c4b5`);
5. keep every pull request synchronized, merge them all, and rank them by the
   scores of their respective `submission.zip` files.

Everything below is dated, sourced, and separated into *measured* versus *claimed*.
Scores are never quoted from a forecast.

---

## 1. What the repository is (whole-repo examination)

Three-benchmark circuit-compilation pipeline executed entirely on GitHub Actions
(52 workflow files), with an evidence discipline that only calls a number a score
when a Kaggle `COMPLETE` result and a Release-pinned `verification_summary.json`
agree on the archive's SHA-256 (`src/vqcc/ledger.py`, `src/vqcc/verified_archives.py`).

| Layer | Modules | Role |
| :--- | :--- | :--- |
| Kaggle I/O | `kaggle_client`, `harvest`, `dataset_fetch`, `top10_evidence` | top-N code entries, competition bundle, SHA-256 dedupe, content-addressed archives |
| Discovery | `portfolio_search`, `build_submission`, `select_submission` | cross-product portfolio space, official verification, release picking |
| Optimisation | `optimizers/{invsqrt,dqi,dfthcsos}_opt` | gauge sweeps, SLSQP weight refits, ANF loader compilation, re-quantisation |
| Measurement | `verifier_runner`, `score_model`, `dfth_cost`, `metric_sensitivity` | official three verifiers under salts `["", private-1, private-2, private-3]` |
| Submission | `submission_guard`, `arena_submit`, `record_round` | quota (5/UTC-day), duplicate-SHA refusal, poll to terminal |
| Research | `gap_report`, `lambda_*`, `compact_probe`, `frontier_*`, `angle_*` | bounded negative results that constrain where a better score can come from |

Prior-session studies (`analysis/STUDY_AND_CEILING_2026-12-09.md`,
`analysis/STRUCTURAL_LEVERS_2026-12-09.md`, `analysis/DEEP_STUDY_2026-12-09.md`)
measured the corpus ceiling of the 2026-12-09 top-10 at **33.62521** — the ten
entries deduped to a single portfolio — and ranked the remaining levers to the
then-record `35.60678`.

## 2. The threshold, confirmed against the live board

The session threshold `35.66331` is not an arbitrary number: the read-only probe
run on this branch (`Probe Kaggle State`, run `48463213384`,
`probe/kaggle_state.json`, taken `2026-12-10T03:28:47Z`, `degraded: false`)
shows the **current public #1**:

| Rank | Team | Score | Submitted (UTC) |
| ---: | :--- | ---: | :--- |
| 1 | Entangled Team | **`35.66331`** | 2026-12-09T23:50:50Z |
| 2 | Z³C¹oherence | `35.57662` | 2026-12-09T23:32:36Z |
| 3 | Cat with 2 Qubits | `35.03188` | 2026-12-09T19:36:54Z |
| 4 | Strusia | `34.50487` | 2026-12-08T08:09:43Z |
| 5 | Remielle Dan | `34.25719` | 2026-12-09T09:52:36Z |

The record moved twice while this repository was studying `35.60678`
(2026-12-08 observation): `35.60678 → 35.66331`. This session therefore raised
`vqcc.TARGET_GM_SCORE` / `RECORD_GM_SCORE` to `35.66331` and kept the old mark as
`PUBLIC_RECORD_GM_SCORE = 35.60678` (commit `d9d9124`, 643/643 unit tests pass).

### Arithmetic to the threshold

```
GM = ( REF_i/C_i · REF_d/C_d · REF_f/C_f )^(1/3)
REF = { invsqrt: 2076774.233715282, dqi: 24439463583672.93, dfthcsos: 3355599588.3155365 }
incumbent (verified frontier): GM 33.625024
```

| Quantity | to `35.60678` (old) | to `35.66331` (this session) |
| :--- | ---: | ---: |
| GM multiplier | 1.05894x | **1.06065x** |
| cost-product multiplier (must fall by) | ×1.18744 (−15.785%) | **×1.19310 (−16.185%)** |
| per-task cost reduction if carried by all three | −5.566% each | **−5.715% each** |

Single-task routes (cost must fall by 16.185% on that task alone):

| task | incumbent cost | threshold cost |
| :--- | ---: | ---: |
| `invsqrt` | 60 127.79 | ≤ 50 393.6 |
| `dqi` | 3.05027e11 | ≤ 2.55583e11 |
| `dfthcsos` | 2.44259e8 | ≤ 2.04734e8 |

## 3. What changed in the public corpus since the last study

The same probe's `code_frontier` (40 items, fresh) shows the public code
high-score mark has moved **past the old 33.62524 corpus ceiling**:

| Kernel | Claim in title | last run (UTC) |
| :--- | ---: | :--- |
| `ozertuu/google-quantum-ai-vqcc-33-63185-sota-apex` | `33.63185` | 2026-12-10T02:24Z |
| `maoxin123/qcc-33-632-3-220-ccx-chemistry-loader` | `33.632` | 2026-12-10T01:58Z |
| `areebbb/qai-trim-the-loader-tune-the-circuit-33-62699` | `33.62699` | 2026-12-09T18:53Z |
| `goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62699` | `33.62699` | 2026-12-10T02:10Z |
| `mizeroluckygall/quantum-circuits-33-62699-cost-surface-release` | `33.62699` | 2026-12-09T17:27Z |

Consequences for this session:

* the previous "recombination ceiling 33.62521" is **stale** — a fresh top-10
  download (dispatched in this session) is required before any portfolio claim;
* a portfolio assembled from the new entries could plausibly score in the
  `33.63x` band on Kaggle (a new record for this account, which stands at
  `33.62520`), but **nothing public demonstrates a path to `35.66331`** — the
  gap remains a *cost* problem (loader re-synthesis / `dqi` scheduling), not a
  packaging problem, exactly as `STRUCTURAL_LEVERS_2026-12-09.md` §2 ranked it.

## 4. Actions dispatched from this branch (GitHub Actions)

| # | Workflow | Run | Purpose | Status |
| :-: | :--- | :-: | :--- | :--- |
| 1 | `Probe Kaggle State` | `48463213384` | fresh leaderboard, quota, code frontier | **done**, committed `6a26a01` |
| 2 | `Archive Complete Top-10 Kaggle Submissions` (`limit=10`, `download_aux_sources=true`) | `48463210723` | download **all ten** highest-scoring entries incl. notebooks/outputs/logs + referenced inputs; commit `research/top10/<run>/` evidence; upload `top10-complete-<run>` artifact | running |
| 3 | `Build and Optimize Submission` (`run_optimizers=true`, `budget_minutes=270`, `target_gm=35.66331`, four salts, `allow_release=true`) | `48463773279` | harvest → optimise → official 4-salt verification → `artifacts/submission.zip` + `verification_summary.json` | running |

Credential state: `KAGGLE_API_TOKEN` was rotated back into service before this
session — `Kaggle Auth Diagnosis` run `48462794189` (2026-12-10T03:14:39Z)
returned `both_transports_ok` (REST 200 on data list/kernels/metadata, SDK
authenticate ok). The 2026-12-09 `401 Unauthenticated` blocker documented in
`analysis/KAGGLE_AUTH_BLOCKER_2026-12-09.md` is **resolved**.

## 5. Submission policy for this session

* upload path = `submit_best_archive.yml` → `vqcc.arena_submit`, which enforces
  the hard gates (Stage-B summary, **all four salts pass**, SHA-256 pin,
  duplicate-SHA refusal, 5/day quota) but **no local monotonic floor** — so the
  highest-scoring archive with a passing four-salt summary is always offered to
  Kaggle, exactly as the task requires;
* quota at session start (probe `2026-12-10T03:30:34Z`): **1/5 used today**
  (a parallel session uploaded `ee58ebd46329`, local worst-salt `33.6251325343872`,
  ref `59633109`, pending at snapshot time) → 4 slots remain for this session;
* any upload made here will be recorded under `analysis/rounds/` and reflected in
  `state/best_submission.json` + `analysis/SCORE_LEDGER.md` by the same run.

## 6. Results

_(filled in when runs 48463210723 / 48463773279 and the submission run complete)_

## 7. PR synchronization, merge and ranking

_(filled in at PR time; ranking rule = score of each PR's `submission.zip`,
Kaggle `publicScore` preferred, passing local worst-salt GM otherwise, PRs that
produce no archive first, per `analysis/PR_LEDGER_2026-12-09.md`)_
