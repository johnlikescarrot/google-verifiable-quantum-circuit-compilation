# Session 2026-12-10 — arena/0b4f7da6 (run-ID checkpoint)

Branch `arena/0b4f7da6-google-verifiable-quantum-circ`, base `3ea051a`. Companion to
`analysis/SESSION_STUDY_2026-12-10_arena0b4f7da6.md` (the merged study) — this file records the
operational arc: what ran, what broke, what was fixed, and the final Kaggle state.

## Kaggle state at end of session (probe 2026-12-10T09:32:56Z, healthy)

- **Daily quota 5/5 used**, all five scored **exactly 33.57394**:
  refs 59633109 (03:29), 59634897 (04:26), 59636356 (05:14), 59636963 (05:32),
  59642949 (08:03). Descriptions cover both the bd8b/ee58 frontier archives and the
  fixed-word loader-sweep archives — **every** current archive scores 33.57394 today.
- Best remains **33.62520** (ref 59526548, submitted 2026-12-08T04:27:30Z, GM 33.62501924877879).
- **Gap: −16.18 % cost** to #1 35.66331 (Entangled Team, 12-09T23:50:50Z); #2 35.57662
  (Z³C¹oherence), #3 35.03188 (Cat with 2 Qubits).
- The 33.62520 → 33.57394 delta across identical local archives is evaluation-salt dependent
  (≈1 dqi failed shot: R 1.19126 → 1.19673, ×0.99847), not archive dependent.

## Runs dispatched this session (branch)

| Run | Workflow | Outcome |
|---|---|---|
| 48482808039 | kaggle_auth_diag | success — `both_transports_ok` (07:44:50Z) |
| 48501127432 | stage1 | failed: old-code heartbeat (`RC` unset) skipped upload (fixed in `3e5e061`) |
| 48501181944 | stage1 | cancelled as duplicate |
| 48505742165 | stage1 | job success but upload refused: `staged.summary: null` (finalize bug, fixed in `0ead80d`) |
| 48514032888 | stage1 (explicit tag `candidate-ee58ebd46329`) | upload step green; quota-full clean skip |
| 48501131827 | archive_top10_complete | **success** — full evidence pack committed at `research/top10/48501131827/` |
| 48467029596 | dfth_loader_sweep (brot 6,5,4) | sweep ran; receipts commit failed (push race); no GM improvement → submitted baseline-equivalent 13a9b0b334f7 (→ Kaggle 33.57394) |
| 48464734619 | arena_solve | failed at "Verify all portfolios and select the best" |
| probe | probe_kaggle | success — snapshot committed |

## Fixes landed (this branch → main)

1. **`3e5e061` stage1 heartbeat + always-upload** — `${RC:-0}` under `set -u`, and
   `Upload … if: always() && !cancelled()`. No auxiliary step can ever skip the submission.
2. **`0ead80d` finalize summary staging** — `discover_releases` only downloaded the
   `verification_summary.json` asset when the release body lacked `worst_salt_gm`; every
   well-documented Release therefore staged **no summary** and `arena_submit` refused with
   *"A full Stage B verification_summary.json is required before upload"*. The asset is now
   always fetched (body still drives ranking). Regression test added
   (`test_discover_releases_fetches_summary_asset_even_when_body_has_record`).
3. **`42ca6b4`** (earlier) diag commit push race fixed.

## Why 35.66331 was not reached (evidence, not opinion)

- Portfolio recombination: full cross-product measured **0.0001** GM span around 33.6250
  (26 runs, all pass, no gain) — PR #176.
- Refit/refinement: dead (ceiling 33.62521, 9 commits) — PR #178.
- Loader frontiers (invsqrt/dqi/dfthcsos): all measured dead — PR #175.
- `brot 4,5,6`: measured this session — no improvement (error_2 wall holds at coarser words).
- Arithmetic-only record paths (Q→840/864 etc.) remain **unverified** and unstartable without a
  DQI feasibility pass; see `analysis/STUDY_AND_CEILING_2026-12-10_arena0b4f7da6.md`.

## State artifacts

- `state/best_submission.json`: best Kaggle **33.62520**; last checked 09:32:56Z.
- `analysis/rounds/submission_result-48505742165.json` (refusal receipt that motivated `0ead80d`).
- `research/top10/48501131827/` — complete top-10 evidence pack (requirement 2).
