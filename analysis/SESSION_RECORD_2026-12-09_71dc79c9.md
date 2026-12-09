# Session record — 2026-12-09 (branch `arena/71dc79c9`)

Two merged PRs (#140, #158). Everything below is a measured fact with a committed
artefact behind it. **No score is claimed: the account's Kaggle-confirmed best is
`33.62520`, and the requested `> 35.60678` was not achieved.**

## 1. What was found

| Finding | Evidence |
| :-- | :-- |
| The `dfthcsos` cost model derived the loader width from the word size (`J = ⌈75/brot⌉`), but `J` is a free knob. The shipped archive is `J=5, brot=7`, which the official model prices at `T·Q = 12870·405`; the model reported `447` (`+10.4%`). | `analysis/LOADER_FRONTIER.md` (calibration reproduces the measurement exactly) |
| The `brot` sweep purged the stale `angle_k_*` family and never wrote a replacement, so **32 candidates × 0 verifications** while the job stayed green. | archived log `diag/run-logs:analysis/RUN_LOG_48036341183.txt`, run `48036341183` |
| `vqcc.verified_archives` only accepted `candidate-/arena-/submission-` tags, so the **highest-GM archive in the repository** (`apex-f0585759e2f1`, 33.62514) was invisible to the ledger and to `vqcc.select_submission`. | `tests/test_verified_archives.py::test_every_pipeline_release_prefix_is_eligible` |
| The Kaggle credential is dead: every endpoint returns `401 {"code":401,"message":"Unauthenticated"}` for a present `KGAT…` token. | `analysis/KAGGLE_AUTH_PROBE_20261209T143819Z.md` (run `48325964924`) |

## 2. What the corrected arithmetic says (`analysis/LOADER_FRONTIER.md`)

`GM` must rise `1.05893×`, i.e. the **cost product must fall `15.785 %`**.

| `dfthcsos` loader | `T_total` | `Q_total` | cost | GM if only this |
| --: | --: | --: | --: | --: |
| `brot=7, J=5` (shipped) | 12 870 | 405 | `2.4426e8` | 33.6250 |
| `brot=6` | 12 570 | 400 | `2.3562e8` | 34.0311 |
| `brot=5` | 12 270 | 395 | `2.2712e8` | 34.4503 |
| `brot=4` | 11 970 | 390 | `2.1876e8` | 34.8836 |

No single lever clears the target; two together do (`dqi Q 900→840` + `brot 7→5`
→ `36.07`; `dqi Q 900→864` + `brot 7→4` → `35.85`). `J` is the only lever with
**zero** accuracy risk (it cannot change `angle_words`, `U`, `W`, `H2_I`, `Λ` or
`E_gap`). That reframes the earlier "ceiling proof": the *refit* path is closed, the
*cost* path is not.

## 3. The submission round, executed and diagnosed end to end

Both dispatches passed selection and the safety gate, and failed at upload — for two
different, now-recorded reasons:

| run | archive | gate | upload result |
| :-- | :-- | :-- | :-- |
| `48336895599` | `apex-f0585759e2f1` (highest GM 33.62514) | **rejected**: 2-salt summary, four salts required | `analysis/rounds/SUBMIT_FAILURE_48336895599.md` |
| `48337989172` | `arena-38c9c78a3a5d` (4/4 salts, 33.62502) | passed | **`401`** on `list_submissions` → `analysis/rounds/SUBMIT_FAILURE_48337989172.md` |
| `48333942881` | auto-selected | passed | failed at upload before the persistence fix landed |

So the only remaining blocker is the credential. The pipeline itself is sound: it
selects the best verified archive, re-hashes it, refuses a summary that does not
cover all four Stage B salts, persists why, and refreshes the ledger.

## 4. What is queued for the moment the token is rotated

1. Re-verify `apex-f0585759e2f1` across the remaining three salts (its summary covers
   only two). It is the highest-GM archive on hand (`33.62514367`), but the gain over
   `33.62502` is draw luck — it cannot move a leaderboard position.
2. Submit the best 4/4-salt archive (`arena-38c9c78a3a5d` family) and poll to
   `COMPLETE`.
3. Land the real content: a `dqi` re-schedule toward `Q ≈ 840`, and a measured
   `dfthcsos` `(brot, J)` sweep. Those are code, not dispatch.

## 5. Repository state reached

* `574` unit tests pass; `CI` (Python 3.13 **and** 3.14), `diag-tests` and
  `PR Ranking` are green on the merged commits.
* Open PRs: none. The merge order used is the one `vqcc.pr_ranking` derives from
  each PR's release-pinned archive score (`analysis/PR_RANKING.md`), with the
  archive-ranked inventory in `analysis/SUBMISSION_INVENTORY_2026-12-09.md`.
