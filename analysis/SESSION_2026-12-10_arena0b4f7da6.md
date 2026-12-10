# Session checkpoint — 2026-12-10 (arena/0b4f7da6) — resumable

Created `2026-12-10T03:55Z`. If this session is interrupted, resume from here.

## Verified state (do not re-derive)

* Kaggle credential: **works** — `analysis/KAGGLE_AUTH_DIAG.json`
  (`generated 2026-12-10T03:14:39Z`, `verdict: both_transports_ok`).
* Probe (`probe/kaggle_state.json`, 03:16–03:20Z, `degraded:false`):
  * leaderboard #1 **35.66331** (Entangled Team), #2 35.57662, #3 35.03188;
  * our best **33.62520** (ref 59526548, COMPLETE);
  * UTC day 2026-12-10 quota at last read: **0 / 5 used**.
* All pull requests **merged or closed** as of 03:52Z: #176–#183, #185, #186
  merged; #184 closed (superseded by main's secret-only workflow policy).
  Zero open PRs; `analysis/PR_RANKING.md` regenerates on every PR event.
* PR #183 (this branch's study) merged in `ef21157`; the study document is on
  main as `analysis/SESSION_STUDY_2026-12-10_arena0b4f7da6.md`.

## GitHub Actions dispatched from this branch (resume by re-dispatching any that fail)

| Run | Workflow | Status at checkpoint | Purpose |
| ---: | :--- | :--- | :--- |
| 48463524331 | Kaggle Auth Diagnosis | queued | fresh credential evidence → commits `analysis/KAGGLE_AUTH_DIAG.*` |
| 48463664567 | Archive Complete Top-10 Kaggle Submissions | queued | **all ten** entries (notebooks, logs, outputs, submission ZIPs, aux) → `top10-complete-<run>` artifact |
| 48464200136 | Build and Optimize Submission | queued | optimizers + 4-salt verify + `artifacts/submission.zip` (target 35.66331) |
| 48464441883 | DF-THC Fixed-Word Loader Sweep (words fixed) | in_progress | ANGLE loader rebuild vs `candidate-ee58ebd46329` |
| 48467029596 | DF-THC Loader Sweep `brot_candidates=6,5,4` | pending | **the open lever**: coarser rotation words + refit, official 4-salt verify, submit if strictly better |
| 48464734619 | Arena Solve (`brot_sweep=6,5,4,3`) | pending | harvest → portfolios → 4-salt verify → brot sweep → always-submit |
| 48466531174 | Stage 2 – Deep Top-10 Harvest, Verify, Always Submit | in_progress | deep top-10 + build + always-submit |
| 48466531139 | Stage 1 – Verify and Always Submit Highest Archive | queued | verify best Release on 4 salts → **always upload** → record score |
| 48465175829 / 48465175824 | CI / PR Ranking | queued | unit tests + `analysis/PR_RANKING.md` |

Concurrency groups: `dfth-loader-sweep-<ref>` (both loader sweeps serialize on
this branch), global `arena-solve`. Runner queue was congested (40+ queued) at
checkpoint — runs wait rather than fail.

## Next actions in order

1. Let the runs finish; read their committed reports (`analysis/`,
   `state/best_submission.json`, `analysis/rounds/`).
2. **Always submit:** `Stage 1` and `Stage 2` already implement always-submit;
   if both have finished without a submission, dispatch
   `submit_best_archive.yml` (`source=release`, `submit=true`,
   `target_gm=35.66331`) — it picks the best all-salts-passing Release.
3. Record the Kaggle `publicScore` in `state/best_submission.json` (the
   workflows do this) and refresh the ledger (`truth_refresh.yml`).
4. Re-check leaderboard: any score **> 35.66331** is a record claim only if
   Kaggle returns `COMPLETE` for the recorded SHA-256.
5. Open/merge a final PR from this branch carrying the session results; rank by
   `analysis/PR_RANKING.md`.

## Known-good lever arithmetic (from `analysis/LOADER_FRONTIER.md`)

`dqi Q→864 + brot 7→4` = GM 35.846; `dqi Q→840 + brot 7→5` = 36.072 —
both clear 35.66331 **if** the official verifier accepts them. Everything else
in the repository has been measured closed (see the session study on main).
