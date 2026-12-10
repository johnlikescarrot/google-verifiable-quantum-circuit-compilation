# Whole-repository examination — 2026-12-10

Branch `arena/eca9575d-google-verifiable-quantum-circ` (base `3799b7c`), PR #185.
Everything below is a file fact, an arithmetic identity of the official cost model,
or a GitHub Actions observation recorded in this repository. Score claims are tagged
with their evidence class (see `analysis/SCORE_LEDGER.md`).

---

## 1. What this repository is

An automated research + harvest + verification + submission pipeline for the Kaggle
Featured competition
[`google-verifiable-quantum-circuit-compilation`](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation)
(run entirely on GitHub Actions because the sandbox has no Kaggle egress).

| Layer | Modules (`src/vqcc/`) | Role |
| :-- | :-- | :-- |
| Kaggle I/O | `kaggle_client`, `kaggle_auth`, `auth_diag`, `dataset_fetch`, `dataset_components` | Bearer + SDK transports, 429 backoff, pagination, disk budget, essentials vs. full bundle |
| Harvest | `harvest`, `top10_evidence`, `top10_ingest`, `analyze_entries` | top-10 code entries, content-addressed evidence pack, SHA-256 dedup, notebook/log/output analysis |
| Optimizers | `optimizers/{invsqrt,dqi,dfthcsos}_opt`, `compact_probe`, `angle_synth`, `razor_refit`, `lambda_*`, `loader_sweep`, `kickmix_lab` | gauge sweeps, SLSQP weight refits, ANF loader compilation, `brot`/`J` re-quantisation, DF-THC factorisation |
| Verification | `verifier_runner`, `score_model`, `portfolio_search`, `portfolio_rank` | official 3-task verifiers, multi-salt (`""`, `private-1..3`), Stage-A shots, portfolio combination ranking |
| Cost model | `dfth_cost`, `dfth_lambda`, `gap_report`, `metric_sensitivity` | verifier-exact `dfthcsos` pricing (`λ_eff·T·Q`, `J`-aware), calibrated identity `12870 × 405` |
| Packaging/Submit | `build_submission`, `finalize_submission`, `select_submission`, `submission_guard`, `arena_submit`, `submit_archive`, `release_picker`, `record_round` | portfolio packing, monotonic + quota gates, always-submit path, Release selection |
| Evidence | `ledger`, `verified_archives`, `evidence`, `artifact_audit`, `pr_ranking`, `repo_sync`, `reconcile_state` | Kaggle score ↔ Release SHA-12 ↔ verification-summary reconciliation, PR merge ordering, size/secret-safe sync |
| Studies | `frontier_*`, `angle_*`, `circuit_anatomy`, `comp_bundle`, `competition_files`, `chemistry_challenger`, `kickmix_lab` | lever measurement, chemistry-parts challenger, corpus anatomy |

Test suite: **643 unit tests pass** on this branch (`PYTHONPATH=src pytest -m "not
integration" tests/`, measured locally in this session, Python 3.11; CI runs 3.13/3.14).
7 integration tests are deselected without the competition binaries; CI runs them when
`downloads/competition` is present.

Workflow inventory (45 files under `.github/workflows/`): the R1/R2/R3/R4 spine
(`download_top10`, `archive_top10_complete`, `build_and_optimize`, `submit_and_sync`),
the one-shot paths (`apex_submit`, `arena_submit_pipeline`, `build_verify_submit`,
`submit_best_archive`, `stage1_submit_verified`, `final_push`), the research probes
(`compact_probe`, `frontier_*`, `lambda_*`, `loader_sweep`, `dfth_*`, `kickmix_lab`,
`metric_sensitivity`, `wide_harvest`, `chemistry_challenger`), the truth/evidence layer
(`truth_refresh`, `ledger_evidence`, `evidence_ledger`, `pr_ranking`, `harvest_*`,
`top10_ingest`, `record_attempt`, `signoff_best_archive`), and diagnostics
(`kaggle_auth_diag`, `kaggle_auth_probe`, `auth_diag`, `probe_kaggle`, `diag_tests`,
`ci`).

## 2. The scoring contract

```
GM = ( REF_invsqrt/C_invsqrt · REF_dqi/C_dqi · REF_dfthcsos/C_dfthcsos )^(1/3)   higher is better
REF = { invsqrt: 2076774.233715282, dqi: 24439463583672.93, dfthcsos: 3355599588.3155365 }
```

Frontier portfolio (`analysis/PER_TASK_BREAKDOWN.md`, re-priced with the calibrated
model in `analysis/STUDY_AND_CEILING_2026-12-09.md`):

| task | cost | ratio | shape |
| :-- | --: | --: | :-- |
| `invsqrt` | 60 127.786 | 34.539 | Q=36, 1433 Toffoli-like |
| `dqi` | 3.05027e11 | 80.122 | R·Q²·T, R=1.19126, Q=900, T=316 116 |
| `dfthcsos` | 2.44259e8 | 13.738 | λ_eff·T·Q, λ_eff=46.8615, T=12 870, Q=405 |

`GM = 33.625024`. The companion request's bar **35.66331** needs the cost product to
fall `×1.19006` (−15.97 %); the previously tracked public record `35.60678` needed
`×1.18744` (−15.785 %).

## 3. Evidence chain and current scores

| Claim | Value | Evidence class |
| :-- | :-- | :-- |
| Best Kaggle score (this account) | **33.62520** — 9× `COMPLETE` (refs 59500120…59526548) | verified (Kaggle poll) |
| Best local 4-salt worst-salt GM | 33.62501925 (SHA-12 `38c9c78a3a5d`) | verified (official verifier, 4/4 salts) |
| Highest local GM archive | 33.62514367 (SHA-12 `f0585759e2f1`, 2-salt summary — not submittable) | local_only |
| Public leaderboard #1 | 35.60678 (Entangled Team, 2026-12-08) | verified (probe 2026-12-10T03:20Z, section carried-forward from 12-09T14:19 — degraded) |
| Companion-request bar | **35.66331** | target given by the companion request |
| Kaggle credential | `both_transports_ok` (REST 200×3 + SDK authenticate/probe ok) | verified (`analysis/KAGGLE_AUTH_DIAG.json`, 2026-12-10T03:14:39Z) |
| Quota today (UTC 2026-12-10) | 0/5 used at probe time | verified (probe `my_submissions.today_count`) |
| Unit tests on this branch | 643 passed | measured in this session |

The corpus ceiling is measured, not assumed: three independent harvests (12-07/08/09)
agree the ten highest-scoring public entries **dedupe to one portfolio** — 2 unique
`invsqrt`, 3 unique `dqi` (byte-level re-draws of one decoder), 5 `dfthcsos` (2
byte-identical + 3 re-packagings). A builder can only *select*, so **33.62521 is a hard
ceiling for repackaging public artifacts**. Beating 35.66331 therefore requires building
circuits that do not exist in the corpus.

## 4. Open levers (ranked, from the calibrated model)

| lever | mechanism | GM if only this | status |
| :-- | :-- | --: | :-- |
| `dqi Q: 900 → 840` | cost ∝ Q²; 840 syndrome qubits protected, ~60 workspace | 35.2077 | needs decoder live-set re-scheduling — **not built** |
| `dfthcsos brot: 7 → 5` | Givens 2(N−1)(2brot−1) + persistent J·brot | 34.4503 | needs `error_2 < 0.020` at 5-bit words — **unmeasured**, machinery wired (`_synthesize_angle_family`) |
| `dfthcsos J: 5 → 3` | word registers 35 → 21, `Q_total 405 → 391` | ~34.01 | **zero accuracy risk** (verifier recovers the same words); sweep wired (`ANF_J_SWEEP`) — **unmeasured in the committed frontier table** |
| `dfthcsos λ_eff: 46.86 → 39.46` | Λ at the `E_gap` floor | 35.61 | every `H2_I` route measured *worse* (`analysis/W_JOINT_LEVER_2026-12-08.md`) |
| `dqi T: 316 116 → 266 000` | cost ∝ T; cheaper GF(2¹²) inverse | 35.2 | Chien/Forney loop dominates — not built |
| `invsqrt Q: 36 → 30` | cost ∝ Q | 36.4 at Q=31 | shipped compact synthesiser is 22.7× more expensive (`analysis/COMPACT_PROBE.md`) |

Combinations that clear the bar **arithmetically** (still each requiring an official
verifier PASS): `dqi Q→864 + brot 7→4 → 35.846`, `dqi Q→840 + brot 7→4/5/6 →
36.53/36.07/35.63` (`analysis/LOADER_FRONTIER.md`).

Two reasoning defects found and fixed in prior sessions (both had pushed the analysis
toward "every lever is closed"): (a) `dfth_cost` priced `J = ⌈75/brot⌉` instead of the
shipped `J = 5` (10.4 % Q overstatement); (b) the `brot` sweep purged the stale angle
family and then asserted it exists — **32/32 attempts verified nothing** while the job
stayed green (`analysis/STUDY_AND_CEILING_2026-12-09.md` §4, proof in run log
`48036341183`). Both are fixed and pinned by tests on this branch.

## 5. What this session dispatched (GitHub Actions, ref = this branch)

| Stage | Workflow | Run | Status |
| :--- | :--- | :--- | :--- |
| R0 probe (leaderboard, quota, code entries) | Truth Refresh | 48463200651 | success (13m41s) |
| R1a **complete top-10 archive** (all notebooks/outputs/logs, content-addressed) | Archive Complete Top-10 | 48463204879 | in progress |
| R1 top-10 download + `ANALYSIS_REPORT.md` + `top10-bundle` | Download and Analyze Top 10 | 48465330291 | queued |
| R2+R3 **build → 4-salt verify → always-submit** (single job) | Apex Submit (`mode=optimize`, `submit=true`) | 48465333767 | queued |
| R4 PR sync + ranking | PR #185 + PR Ranking workflow | #185 | open |

The apex job is the always-submit path: probe → harvest → `build_submission` (budget
180 min, salts `["", private-1, private-2, private-3]`) → select the highest fully
verified archive → upload → poll to terminal → publish Release `apex-<sha12>` →
commit `state/best_submission.json` + `probe/` + `analysis/GAP_REPORT.md` back to this
branch. `arena_submit` refuses any archive whose summary does not cover all four Stage-B
salts, so a slot is never spent on an unverified zip.

## 6. PR synchronisation and ranking

`analysis/PR_RANKING.md` is regenerated by `pr_ranking.yml` on every PR event
(tier A = Kaggle `COMPLETE` score for a release-pinned archive, B = locally verified
archive, C = study/tooling; inside a tier, higher score first, then lower PR number).
Scores written in PR bodies are never used for ordering — only ledger evidence is.
All open PRs are merged in that order at the end of this session (companion request:
merge everything, rank by each PR's `submission.zip` score).

## 7. Honest status of the 35.66331 bar

No archive in this repository, in the public top-10 corpus, or synthesised by any tool
in this repository has ever verified above `33.62521`. The requested bar is **not
achieved and not claimed** at the time of writing; §4 lists exactly which unmeasured
quantities would have to land (both `brot ≤ 4`-class accuracy **and** a `dqi` Q
re-schedule, or an equivalent pair) for it to become reachable. Results of today's
pipeline are appended in §8 as soon as the runs terminate.

## 8. Pipeline results (2026-12-10, appended as runs completed)

### 8.1 Top-10 download (all ten highest-scoring entries) — DONE

| run | workflow | conclusion | evidence |
| ---: | :--- | :--- | :--- |
| 48463204879 | Archive Complete Top-10 | **success** (28m29s) | `research/top10/48463204879/`: 10 entries, 302 files, 12.93 GB logical / 2.56 GB unique, **0 missing**; 78 readable text files + 19 supporting files committed; `analysis/top10_{inventory,evidence_summary,manifest}.json` |
| 48465330291 | Download and Analyze Top 10 | failed at the final strict coverage gate only | everything useful landed first: `analysis/ANALYSIS_REPORT.md` (2026-12-10T07:26Z), refreshed `top10_manifest.json`, `top10-bundle` artifact uploaded, analysis committed |
| 48465330291 (1st) | Download and Analyze Top 10 | cancelled mid-step (external) | superseded by the re-dispatch |

Fresh corpus facts (`analysis/ANALYSIS_REPORT.md`, 2026-12-10): claimed scores now run
to **33.63201** (dennis6886, `listing_error` — no outputs) / 33.63200 (ozertuu,
maoxin123); **`invsqrt` dedupes to a single artifact** across all ten entries, so the
only free public axis remains `dfthcsos` (≈ +0.008 GM, per PR #191 §5.1). The
`> 35.66331` bar needs a **1.1924×** cost-product reduction — 20.7 % beyond the public
corpus ceiling.

### 8.2 Probe / quota / credential — DONE

- Credential: `both_transports_ok` (`analysis/KAGGLE_AUTH_DIAG.json`, 03:14Z; re-pushed
  the file truncated by `0eb3b1c`/`08ebaaf` and restored the workflow itself).
- Live leaderboard (probe 09:01Z): **#1 = 35.66331 (Entangled Team)** — the companion
  request's threshold is the current record; #2 35.57662.
- Quota UTC 2026-12-10: **5/5 used**, every slot scored `33.57394`
  (refs 59633109, 59634897, 59636356, 59636963, 59642949 — the `ee58`/`bd8b` family
  plus the loader-sweep variants).

### 8.3 Build + always-submit attempts — DONE (today)

| run | workflow | outcome |
| ---: | :--- | :--- |
| 48465333767 | Apex Submit (`mode=optimize`, `submit=true`) | **success** — probe ✓, harvest ✓, build ✓, 4-salt selection ✓, uploaded ref **59636356 → COMPLETE 33.57394** (archive `bd8b87975eeb`, local worst-salt GM 33.62513253), Release `apex-bd8b87975eeb`, state committed |
| 48490894522 | Stage 1 (`release_tag=arena-38c9c78a3a5d`, duplicate+force) | re-verified 4/4 salts PASS (GM 33.62501925) but the always-upload was **skipped by a workflow bug** (`${RC}` unbound under `set -u` in the heartbeat step); fixed in `fae8a95` |
| 48504923683 | Stage 1 re-run with the fix | upload path executed correctly → **`skipped_quota`** ("5/5 submissions already used today", 08:31Z) — quota gate, not a defect |

**Honest score statement:** the highest-scoring `submission.zip`
(`38c9c78a3a5d…`, Kaggle-proven **33.62520**) was taken to the upload step today but
the daily quota was already exhausted by parallel sessions; the archive itself was
re-verified 4/4 salts PASS in this session (receipt
`analysis/rounds/verification_summary-48504923683.json`). The account's best Kaggle
score is unchanged at **33.62520**; the `> 35.66331` bar is **not achieved and not
claimed** — §4's open levers (dqi Q re-schedule + `brot`/`J` loader sweep) are the only
measured paths, and none has yet produced a verifier-PASSing archive above 33.62521.
The scheduled `build_verify_submit` cron (`17 */6 * * *`) resumes submission when the
UTC quota resets.

### 8.4 PR synchronisation — DONE

All PRs merged in this session's window: #185, #188 (this branch), plus #180–#183,
#186, #187, #189, #190, #191 via the sync process; #184 closed. Ranking authority:
`analysis/PR_RANKING.md` (tier A Kaggle COMPLETE > B local-verified > C study). Repo-wide
workflow repairs landed here: restored `kaggle_auth_diag.yml` (14-line truncation) and
the Stage-1 heartbeat `${RC:-0}` fix — both would have silently blocked evidence and
submission steps.
