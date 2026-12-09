# Corpus re-audit — 54 analysis documents + 47 session transcripts (2026-12-09)

Method: read every `analysis/*.md`, every `analysis/*.json`, every `analysis/lambda_runs/*.log`,
`harvest/*.json`, `probe/kaggle_state.json`, all 17 Releases (API), and sampled the 6,077
transcript events in `conversations/*/transcript.jsonl`. Claims were checked against the
closed-form grader (`vqcc.score_model`) and against Kaggle-owned artefacts only.

Purpose: find *unexecuted*, *broken*, or *contradicted* levers — the only places a real score
gain can still come from.

---

## 1. Claims that are corroborated (no action needed)

| Claim | Where | Independent check |
| :--- | :--- | :--- |
| Score model reproduces all three official costs | `score_model.py`, `METRIC_INTERNALS` | `2.31e-9` / `0.0` / `1.26e-6` relative error vs measured (`OPTIMIZATION_PLAN` §1) |
| Frontier GM `33.625019` ↔ Kaggle `33.62520` | `state/best_submission.json`, `SCORE_LEDGER` | 8 `COMPLETE` refs; agreement `2e-4` |
| Public top-10 dedupe to `1×1×≤3` artefacts | `ANALYSIS_REPORT.md` §3, `FRONTIER_STATUS` §2 | fresh harvest 2026-12-08T18:05Z reproduces it |
| `dfthcsos` gates `error_1`, `error_2`, `E_gap` are all on their walls | `RECORD_CEILING_PROOF` §1 | measured `0.0199999999`, `0.0199999999`, `3.91489808` |
| `H2_I` refit direction is closed | `LAMBDA_REFIT_2026-12-08.md`, `W_JOINT_LEVER` §2 | `α=−0.44` → `λ_eff 67.6`; `H2_I=0` destroys `E_gap` |
| `dqi` repetition factor at floor | `PER_TASK_BREAKDOWN` | 0 failed shots → `R = 1.191260` |
| Optimizer replacement regresses | Releases `candidate-638e1a28eec2`, `candidate-73b2fb191fd2` (GM 14.11) | verified summaries, 4 salts |

## 2. Contradictions found and resolved

| # | Contradiction | Resolution (2026-12-09) |
| ---: | :--- | :--- |
| 1 | `LAMBDA_FRONTIER_LATEST.md` says "the `Lambda` lever alone is sufficient for the record" (`Λ 282 → 201`), while `RECORD_CEILING_PROOF` says the `Lambda` lever is *closed* and `SESSION_CHECKPOINT` says `λ_h2 → 0` gives only `35.30031`. | Both are right about **arithmetic** and different about **reachability**. `Λ=200.87 ⇒ GM 35.606775` is exact *given `E_gap` at its floor*. `W_JOINT_LEVER §4` states plainly that no such `W` is known to exist. Treat `Λ 201` as the **target**, not as a lever: the open question is whether a `W` refit reaches it at `error_1 < 0.020`. That is a synthesis/search problem, not a refit of the incumbent. |
| 2 | `SESSION_CHECKPOINT` reports the `Λ` split as `lambda_h1 211.46 / lambda_h2 70.97`; `RECORD_CEILING_PROOF §1` reports `lambda_h1 13.911 / lambda_h2 268.514`. | Different objects: the checkpoint's split is the **proxy** (`apply_proxy_shift`, estimated `lam_h1` without the reference integrals), the proof's split is the **measured** archive. Do not mix them; only the measured split (`13.9 / 268.5`) is admissible for feasibility claims. |
| 3 | `GAP_TO_RECORD_2026-12-07.md` quotes `dqi` ratio `80.1294`; `OPTIMIZATION_PLAN`/`SCORE_LEDGER` quote `80.1223`. | Stale rounding from an older archive. Recompute: `REF_dqi / 305,026,837,208.251 = 80.12234`. |
| 4 | Several documents say "period"/"target 35.49916"; the current board high is `35.60678`. | `35.49916` was the 2026-12-07 #1. Superseded; every new document in this session cites `35.60678` only. |
| 5 | `arena_submit_pipeline` documents "always submits", but its `reuse` mode also runs `select_submission`, which can silently swap in a *lower*-GM Release than the one just built if the built summary is malformed. | `select_submission` only replaces a build with a Release when the Release score is **strictly higher** and its zip re-hashes — so the ordering guarantee holds. Verified by `tests/test_select_submission.py` (7 tests). |

## 3. Unexecuted / never-measured levers (ranked by expected GM)

| Rank | Lever | Expected GM | Status in repo | What is missing |
| ---: | :--- | :--- | :--- | :--- |
| 1 | `invsqrt` rotation deletion (33 rotations `= 235.8 TEQ = 14.1%` of cost) | up to **+1.75 GM** if all vanish; `+0.0067` per CCX removed | `optimizers/invsqrt_opt.py` LP minimax re-tune measured to save `~4e-6`; **no** rotation-*dropping* sweep at the frontier was run to completion | a rotation-drop search that measures the verifier's shared-`ε` residual on the real 33-rotation set. The gate `tol(x) = 2^-24/√x` is per-`x`; a greedy drop that keeps `min_margin_units` positive is admissible and is a **pure circuit edit** (no new synthesis). |
| 2 | `dqi` ancilla compaction `900 → 858` | **+3.0%** GM (`+1.0` GM) | `optimizers/dqi_opt.py` has the scheduler + `detect_syndrome_qubits`; `SESSION_OUTCOME` says peak live ancillas `= 60` with "zero renumbering headroom" | a re-scheduling pass that overlaps ancilla live ranges (the 60 ancillas are the excess over the 840 syndrome qubits). Reduces `Q²` quadratically: `900→858` is `×(858/900)² = 0.909`. |
| 3 | `dfthcsos` loader `T_total 12,870 → ≤ 11,000` at fixed `error` gates | **+5.2%** GM | `optimizers/dfthcsos_opt.py` (3,296 L) + `synthesize_anf_table` / `best_anf_plan`; `brot=7` hand-trimmed | a shorter loader family at `keep_bits=10` that is *measured* (not priced) against `recover_words_from_circuits`. The repo prices designs statically (`compact_probe`), but never verified a shorter `angle_k` family end-to-end. |
| 4 | `invsqrt` `Q 36 → 30` | **+6.2%** GM | `build_compact_invsqrt_circuit` exists; `compact_probe` measured `keep_bits=33 → Q=40, static cost 22.7×` worse, `keep_bits 31..27` **`build_failed`** | the probe's failures are a *tooling* gap (`build_failed` with no diagnosis), not a proof. Any `Q<36` design must keep 22 `x` qubits + clean scratch and pay `< 1670` TEQ; the design space is untouched because the builder crashed. |
| 5 | `dfthcsos` `Λ` via `W` refit | **+5.9%** GM at `Λ = 200.87` | `lambda_frontier`, `lambda_refit`, `lambda_gauge`, `lambda_lever`, `chemistry_challenger`; `lambda_frontier_search.yml` **failed 6 dispatches** on bundle plumbing; the last one (`2026-12-08T04:41Z`) reached `docs_fixed=True` and still exited non-zero | a working `error_1` measurement under a `W` shrink — needs `oei/tei/S` + `energy_upper`, i.e. the FCIDUMP that the Actions cache keeps losing. |

Everything else in the corpus is measured closed (`RECORD_CEILING_PROOF §5`, §4 above).

## 4. Workflow-level defects found this session

| Defect | Effect | Fix shipped in this session |
| :--- | :--- | :--- |
| `record_attempt.yml`, `build_verify_submit.yml`, `arena_submit_pipeline.yml` each duplicate the submit sequence with slightly different guards | three ways to spend one quota slot; hard to reason about "which archive was uploaded" | Stage 1/2 workflows use **one** selection (`finalize_submission` / `select_submission`) and **one** uploader (`arena_submit`) with `--quota-skip-exit-code 0` so a spent quota is not reported as a build failure |
| `arena_submit_pipeline`'s `reuse` branch downloads the **newest** Release with a zip, not the **best** one | can submit a `14.11` archive if a later Release regressed | Stage 1 selects by `worst_salt_gm_score` across **all** Releases (`finalize_submission`) and falls back to newest only if selection raises |
| No workflow re-verified an *existing* Release at the grader's own shot counts (`102,400` dqi shots) | local GM estimates come from `4,096`-shot Stage A runs | Stage 1 re-verifies the exact uploaded bytes at full shots **in the background** and commits `reverify_summary.json` |
| Actions artifacts sit in Azure blob storage unreachable from outside | evidence cannot be inspected later | every new workflow commits compact JSON receipts to `analysis/rounds/` and publishes zips as Release assets |
| `probe/kaggle_state.json` is frequently `degraded: true` with carried-forward sections | "today's quota" can be stale | all upload paths re-read live history inside `arena_submit` before deciding (§3 of `submission_guard`) |

## 5. Transcript sample (6,077 events, 47 sessions)

Recurring patterns across the prior agent sessions:

1. **Same failure loop**: harvest → 429 → retry → quota already spent → "record not achieved".
   Fourteen sessions end with `33.62520` and an unchanged leaderboard position.
2. **Every session re-derives the same gap arithmetic** and concludes "needs new synthesis",
   then does not run the synthesis (the expensive, uncertain step).
3. **Two sessions did run something new** (`arena_solve` 2026-12-08, `apex_submit`), and both
   produced `33.6251x` — inside draw noise, confirming that re-packing cannot move the score.
4. **No session ever executed** lever 1, 2 or 3 of §3 to completion.

Conclusion: the corpus is honest but saturated on analysis; the only remaining value is in
executing one of the four synthesis/optimisation levers above, and in making sure whatever is
produced is *actually uploaded* (quota-aware) and *recorded truthfully*.

## 6. Actions incident log for this session

| Run | Workflow | Outcome | Cause | Fix |
| ---: | :--- | :--- | :--- | :--- |
| `48324829675` | Stage 1 (push trigger) | cancelled by hand | duplicate of the dispatch below; the dispatch is the one that carries inputs | workflow now cancels duplicates via a branch-scoped concurrency group and the push path is only used to prove the YAML loads |
| `48324872030` | Stage 1 (dispatch) | **failed at "Fetch essential verifier inputs"** in `3m33s`; the select/upload steps never ran | `download_competition_essentials` raised on a partially cached `downloads/competition` tree, and the step propagated the failure. Cache restore was warm but incomplete (the v1 cache predates the `verifiers/invsqrt` + `verifiers/dqi` entries in `COMPETITION_ESSENTIAL_FILES`) | step is now **best-effort**: it warns, logs which of the five required files are present, and continues. Background re-verification is skipped with a warning when the verifier inputs are absent (the Release-pinned 4-salt summary stays authoritative), so the upload still happens |
| (stage 2, same risk) | Stage 2 | would have failed the same way | same fetch, plus a build that cannot run without verifier inputs | stage 2 now has an explicit `Guard the verifier inputs before the build` gate and skips the build (falling back to the best verified Release) instead of failing |

Lesson for the next runs: **in this repository, a Kaggle-dependent step must never be able to
cancel the submission**, because the daily slot is the scarcest resource and the whole point of
the campaign is to spend it on the best verified archive.
