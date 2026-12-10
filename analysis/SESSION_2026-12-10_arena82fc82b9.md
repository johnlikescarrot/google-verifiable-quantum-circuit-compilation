# Session record — 2026-12-10 (branch `arena/82fc82b9-google-verifiable-quantum-circ`)

Task for this session, verbatim in substance:

1. examine the entire repository;
2. download **all ten** highest-scoring Kaggle code submissions (notebooks, outputs,
   logs, input/output data) **via GitHub Actions**;
3. conduct an in-depth analysis and generate `submission.zip` **via GitHub Actions**,
   aiming at a record-breaking score **above `35.66331`**;
4. **always** submit the highest-scoring `submission.zip` to the Kaggle
   competition `google-verifiable-quantum-circuit-compilation` (credential
   handled exclusively by the `KAGGLE_API_TOKEN` Actions secret — the token
   itself is never written to this repository);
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
  ref `59633109`, pending at snapshot time) → 4 slots appeared free; by `08:14Z`
  all five were gone to parallel sessions (§6.4 records this session's refused
  attempt and the resumable scheduled path);
* any upload made here will be recorded under `analysis/rounds/` and reflected in
  `state/best_submission.json` + `analysis/SCORE_LEDGER.md` by the same run.

## 6. Results (measured, 2026-12-10)

### 6.1 Top-10 download (requirement 2)

| Run | Outcome |
| :--- | :--- |
| `48463210723` (this branch, `limit=10`, aux on) | **Downloaded all ten entries + every listed output + analyzed** (steps 10–11 ✓), staged the complete content-addressed pack, **uploaded artifact `top10-complete-48463210723`** (30-day retention). The final *commit* step failed (`exit 1`) on a rebase race: `main` moved `analysis/ANALYSIS_REPORT.md` / `analysis/top10_manifest.json` mid-run (parallel session `9b1ae48`), so the readable `research/top10/<run>/` copy never landed **on this branch**. Kaggle `429` storms skipped several *auxiliary* kernels (annotations), not the ten entries themselves. |
| `48463204879` (parallel dispatch, landed on `main` as `0d63835`) | A complete top-10 evidence pack **is committed in the repository** from this window — `research/top10/48463204879/` (manifests, `RESTORE.md`, readable notebooks/logs). |
| `48505659928` (this branch, aux off) | 12-minute re-run: download/analyze/stage/upload all ✓ (artifact `top10-complete-48505659928`), but the readable-evidence commit lost the same rebase race (this time against this session's own doc push seconds earlier); full log recovered via `Fetch Run Log` → `diag/run-logs`, `analysis/RUN_LOG_48505659928.txt`. |
| `48512257831` (this branch, aux off, quiet branch) | **SUCCESS in 6 m 26 s** — artifact `top10-complete-48512257831` **and** the readable pack **committed to this branch**: `cd8b2c8` (`research/top10/48512257831/` + manifests + `ANALYSIS_REPORT.md`) + checkpoint `765b230`. Requirement satisfied end-to-end. |

### 6.2 Build (requirement 3)

`Build and Optimize Submission` run **`48463773279` succeeded** (3 h 6 m,
four salts, `target_gm=35.66331`):

| Field | Value |
| :--- | :--- |
| Release | **`candidate-5acedc51399e`** (published `2026-12-10T08:01:57Z`) |
| SHA-256 | `5acedc51399ecd9ad0cb69a99d4da8cb8f9a52da16c632ace05360440fbfd7f2` (151 414 691 B) |
| local worst-salt GM | **`33.62502832124868`**, `all_salts_pass=True` (`["", private-1, private-2, private-3]`) |
| gap to `35.66331` | `+2.03828` GM ⇒ cost product must fall **×1.19310** (−5.72 % per benchmark) — see the run's own `GAP_REPORT` in the Release notes |
| artifacts | `verification-summary` + `submission-bundle` uploaded by the run |

Caveat recorded by the run itself: the `top10-bundle` artifact had expired, so the
candidate pool fell back to the incumbent Release archive (`::warning::top-10 pool
empty; materializing the incumbent Release archive…`). The optimizers therefore
re-priced the known-best circuits; the new public kernels (§3) were not in this pool.

### 6.3 The record lever, measured (loader sweep)

`DF-THC Fixed-Word Loader Sweep` run `48484370289` (baseline
`candidate-38c9c78a3a5d`) — receipts committed as `analysis/loader_runs/48484370289/`:

* ANF `J`-sweep: **every candidate PASSes the verifier but prices worse** — best
  `J=5 → 4.054e8` vs the shipped family's `2.443e8` (≈1.66× more expensive);
  `optimizer_improved = false`.
* the re-packaged output (`ad130428c552…`) verifies `all_salts_pass=True` at
  `33.62501924877879` — byte-identical economics, **no improvement, not submitted**;
* corroborated on `main` the same day: *“the brot lever … fails by 81x”* and *“the J
  lever … is already optimal”* (`6123a25`, `abda349`, PRs #194/#195).

This closes lever #1 of `STRUCTURAL_LEVERS_2026-12-09.md` as a *measured negative*.

### 6.4 The always-submit attempt (requirement 4)

`Submit Best Archive (gated + recorded)` run **`48501827674`** (dispatch `08:07Z`):

* selection + all hard gates **passed** (Stage-B four-salt summary, SHA pin,
  `invsqrt.kmb`+`dqi.kmb` present, live history read OK);
* upload refused by Kaggle's **hard daily limit: `5/5` used on 2026-12-10 (UTC)** at
  `08:14:32Z` → `status: skipped_quota`, `submitted: false`, **nothing consumed**;
* evidence persisted on the branch: `analysis/rounds/SUBMIT_FAILURE_48501827674.md`,
  `analysis/rounds/submission-48501827674.json`, ledger refreshed (`fbd12ac`).

The five slots went to parallel sessions (fresh probe `08:24:25Z`, `degraded:false`):

| ref | UTC | archive | publicScore |
| ---: | :--- | :--- | ---: |
| 59633109 | 03:29 | `ee58ebd46329` | `33.57394` |
| 59634897 | 04:26 | loader-sweep upload | `33.57394` |
| 59636356 | 05:14 | `bd8b87975eeb` | `33.57394` |
| 59636963 | 05:32 | loader-sweep upload | `33.57394` |
| 59642949 | 08:03 | loader-sweep upload | pending |

Team best on Kaggle is unchanged: **`33.62520`** (ref `59526548`, 2026-12-08).
All of today's equal-cost re-packagings drew `33.57394` on the private salt — the
byte-level draw moves the board score by ≈0.05 at fixed cost, but never near `35.66331`.

**Resumable submit path (no session required):** the repository's own schedules
fire as soon as the UTC quota resets — `Build, Verify and Submit Best Archive`
(`17 */6 * * *` → `00:17Z` on 2026-12-11) and `Sign Off Best Archive`
(`41 3 * * *`) both re-select the *highest fully verified, not-yet-submitted*
Release and upload via `vqcc.arena_submit`; `candidate-5acedc51399e` is eligible
and pinned by a passing four-salt summary. Any attempt, success or refusal, is
recorded under `analysis/rounds/` by the same runs.

### 6.5 Record status (honest)

| Claim | Value | Evidence |
| :--- | ---: | :--- |
| Target for this session | `> 35.66331` | live public #1 (`Entangled Team`, probe `2026-12-10T03:28:47Z`) |
| Best Kaggle score, this account | **`33.62520`** | `COMPLETE`, ref `59526548` |
| Best archive produced this session | `33.62502832124868` (4/4 salts) | `candidate-5acedc51399e` |
| Uploaded today by this session | **no** (quota `5/5`, nothing consumed) | `SUBMIT_FAILURE_48501827674.md` |
| Record achieved | **NO** — cost product must still fall **×1.19310** | §6.2 gap report |

Nothing in the public corpus or this repository demonstrates a path above
`33.632` (best public claim), and the two cheapest levers (loader `J`, `brot`)
are now *measured shut*. A score above `35.66331` requires the `dqi` scheduling
project (`Q 900 → 840` or `T −16 %`) or a fundamentally better DF-THC
factorisation (`λ_eff 46.86 → 39.46`) — both unbuilt as of this session.

## 7. PR synchronization, merge and ranking

* The branch was kept synchronized with `main` three times during the session
  (`949131d`, `f63834d`, `2dd834e`) so no parallel-session change could strand it;
* ranking rule (from `analysis/PR_LEDGER_2026-12-09.md`): **score of each PR's
  `submission.zip`** — Kaggle `publicScore` for a `COMPLETE` upload preferred,
  else the passing local worst-salt GM from `verification_summary.json`, PRs that
  produce no archive first (they unblock the ones that do);
* the machine-readable order is produced by `PR Ranking (merge order by
  submission.zip score)` (`pr_ranking.yml`, runs on every PR event) and committed
  as `analysis/PR_RANKING.json` + `analysis/PR_RANKING.md`;
* this PR's own archive: `candidate-5acedc51399e`, local worst-salt GM
  `33.62502832124868` (4/4 salts PASS), Kaggle score pending the quota reset
  described in §6.4 — tagged `local` until Kaggle returns a `publicScore`.
