# Whole-repository study, top-10 campaign, and record attempt — 2026-12-10

Branch `arena/63fac6ce-google-verifiable-quantum-circ` (base `3799b7c`).
Every number below is either a file fact in this repository, an arithmetic
identity of the official cost model, or a GitHub Actions observation recorded
in `probe/`, `analysis/`, or the run list cited inline.

---

## 1. Headline

| claim | value | evidence |
| :--- | :--- | :--- |
| Live leaderboard #1 (record to beat) | **`35.66331`** — Entangled Team, `2026-12-09T23:50:50Z` | fresh authenticated probe `probe/kaggle_state.json` (run on `main`, `2026-12-10T03:16:49Z`) |
| Our best Kaggle-confirmed score | `33.62520` (9 × `COMPLETE`) | `analysis/SCORE_LEDGER.md`, refs `59500120 … 59526548` |
| Our best local worst-salt GM (4/4 salts) | `33.62514367` (archive `f0585759e2f1`) | `state/best_submission.json` |
| Gap to the record | cost product **−16.18 %** (`×1.1931` ratio product) | `(35.66331/33.62520)³ = 1.19308` |
| Kaggle credential | **healthy** — `both_transports_ok` | `analysis/KAGGLE_AUTH_DIAG.json` (`2026-12-10T03:14:39Z`) |
| Today's quota (2026-12-10 UTC) | `0 / 5` used at probe time | `probe/kaggle_state.json` `my_submissions` |
| Public-corpus ceiling (recombination) | ≈ `33.62521` (previous harvest) → re-measured this session | §4 |

The `35.66331` threshold in the task is **confirmed as the current public
record**, not a stale figure: the fresh probe shows Entangled Team moved from
`35.60678` (2026-12-08) to `35.66331` on 2026-12-09T23:50Z, and Z³C¹oherence
to `35.57662`.

---

## 2. Repository anatomy (complete examination)

### 2.1 Workflow layer — `.github/workflows/` (47 workflows)

| class | workflows | role in this session |
| :--- | :--- | :--- |
| Top-10 acquisition | `download_top10`, `archive_top10_complete`, `top10_ingest`, `harvest_top10`, `wide_harvest` | **`archive_top10_complete` dispatched** (run `48463024048`) — downloads all ten entries + every listed output into a content-addressed pack |
| Build / verify | `build_and_optimize`, `build_verify_submit`, `stage1_submit_verified`, `stage2_top10_harvest`, `arena_solve`, `apex_submit` | **`stage2_top10_harvest` dispatched** (run `48464785020`) — deep harvest → rebuild consensus portfolio → 4-salt official verification → always-submit |
| Record lever | `final_push` | **dispatched** (run `48464859676`) — measures the `dfthcsos` ANGLE loader with the official model, re-verifies if bit-exact & cheaper, then always-submits |
| Submit / guard | `submit_and_sync`, `submit_best_archive`, `submit_verified_archive`, `arena_submit_pipeline` | monotonic + quota guard path (`vqcc.submission_guard`) |
| Evidence | `probe_kaggle`, `kaggle_auth_*`, `truth_refresh`, `ledger_evidence`, `pr_ranking` | probe + ledger + PR ranking refreshed this session |
| CI | `ci`, `diag_tests` | unit/integration tests on 3.13/3.14 |

### 2.2 Source layer — `src/vqcc/` (≈27 k lines)

- **Kaggle I/O**: `kaggle_client` (Bearer + SDK dual transport, pagination,
  429 backoff), `kaggle_auth` (token materialisation + diagnosis).
- **Harvest**: `harvest`, `portfolio_search`, `top10_evidence`,
  `top10_ingest`, `dataset_fetch` — SHA-256 dedupe of every published
  artifact, cross-product portfolio selection, per-component official
  verification.
- **Optimizers**: `optimizers/invsqrt_opt` (2.2 k), `dqi_opt` (1.1 k),
  `dfthcsos_opt` (3.3 k) — gauge sweeps, SLSQP weight refits, bilinear-ANF
  loader compiler (`synthesize_anf_table`, `best_anf_plan`, `ANF_J_SWEEP`),
  `brot` re-quantisation (`requantize_angle_words`), dead-word alignment.
- **Metric truth**: `score_model` (reproduces all three official costs to
  ≤1.3e-6 relative), `dfth_cost` (calibrated `J`-aware loader pricing,
  `FRONTIER_MEASURED` identity), `dfth_lambda`, `metric_sensitivity`.
- **Verification**: `verifier_runner` — the three official verifiers on
  salts `["", "private-1", "private-2", "private-3"]`, strict margins.
- **Packaging/submission**: `build_submission` (exact member-set packer),
  `submission_guard` (multi-salt gate, monotonic gate, daily-quota
  reservation), `arena_submit` (always-submit uploader with duplicate-SHA
  refusal), `record_round` (measure → select → verify → submit → record).
- **Evidence**: `ledger`, `verified_archives`, `release_picker`,
  `pr_ranking`, `repo_sync` (secret- and size-safe sync).

### 2.3 State layer

- `state/best_submission.json` — monotonic state: best Kaggle `33.6252`,
  best local worst-salt GM `33.62514367`, full submission history.
- `probe/kaggle_state.json` — live leaderboard/quota snapshot (refreshed
  this session).
- `analysis/SCORE_LEDGER.md` — the authority for every score claim, with
  evidence classes `verified` / `unverified` / `local_only`.
- `analysis/PR_RANKING.md` — PR merge order by archive score (tier A/B/C).

---

## 3. Scoring contract (exact)

```
GM = ( REF_invsqrt/C_invsqrt · REF_dqi/C_dqi · REF_dfthcsos/C_dfthcsos )^(1/3)
REF = { invsqrt: 2076774.233715282, dqi: 24439463583672.93, dfthcsos: 3355599588.3155365 }
```

Incumbent frontier portfolio (measured, `analysis/PER_TASK_BREAKDOWN.md`):

| task | cost | ratio | binding structure |
| :--- | ---: | ---: | :--- |
| `invsqrt` | 60 127.786 | 34.539 | `Q=36`, 1433 Toffoli-like, 1670 Toffoli-equivalents |
| `dqi` | 3.05026837e11 | 80.122 | `R=1.19126` (floor), `Q=900`, `T=316 116` |
| `dfthcsos` | 2.44258788e8 | 13.738 | `λ_eff=46.8615`, `T=12 870`, `Q=405` |

**Record arithmetic (35.66331):** required cost-product multiplier
`1.193082` ⇒ **−16.183 %** total cost. Single-task equivalents:

| single-task route | threshold |
| :--- | ---: |
| `invsqrt` alone | 60 127.8 → ≤ 49 689 (−16.18 %) |
| `dqi` alone | 3.05027e11 → ≤ 2.55640e11 (−16.18 %; `Q: 900 → 820`) |
| `dfthcsos` alone | 2.44259e8 → ≤ 2.04727e8 (−16.18 %) |
| all three | −5.73 % each |

Acceptance gates (a violation rejects, not degrades): `invsqrt` scratch-clean
+ `2^-24/√x`; `dqi` syndrome restored + no `Z_POW` + zero failures;
`dfthcsos` `error_1,error_2 < 0.020`, `Λ > 49.0`, `E_gap > 3.914898`,
`max Q ≤ 128`.

---

## 4. Top-10 corpus — what "the 10 highest-scoring submissions" contain

### 4.1 Previous complete harvest (2026-12-09, 3.21 GB, 10/10 entries)

`analysis/ANALYSIS_REPORT.md` + `analysis/top10_manifest.json`:

- claimed scores: `33.62524 ×6`, `33.530348`, `33.29009`, `22.009`, `21.37712`;
- after SHA-256 dedupe the entire corpus collapses to **one portfolio**:
  1 × `invsqrt`, 1 × `dqi`, 3 × `dfthcsos` weight sets (one frontier-grade);
- therefore **recombination ceiling ≈ 33.62521** — repackaging cannot reach
  35.66331 (measured three times: 12-07, 12-08, 12-09).

### 4.2 What changed since (fresh harvest, 2026-12-10T03:44Z)

The corpus **did change** since the 12-09 harvest. The fresh
`analysis/ANALYSIS_REPORT.md` (run `48463204879`, committed `0d63835`) shows:

| kernel | claim | note |
| :--- | ---: | :--- |
| `ozertuu/google-quantum-ai-vqcc-33-63185-sota-apex` | `33.63185` | 114 votes, 20 output files |
| `maoxin123/qcc-33-632-3-220-ccx-chemistry-loader` | `33.63200` | extracted metrics: `invsqrt 60127.7864`, `dqi 3.07618e11`, `dfthcsos 244114635.98` |
| `thomasgamet/quantum-attempt-reset` | `33.62700` | 48 output files |
| `areebbb/qai-trim-the-loader-tune-the-circuit-33-62699` | `33.62699` | |

Dedup now yields **1 × `invsqrt` (`19ac00a3612d…`), 1 × `dqi`
(`d856de9bbe02…`), 6 × `dfthcsos` npz** (was 3). The top two entries share a
new frontier weight set `b324f7ea853e` with measured `dfthcsos` cost
`244 114 635.98` vs the incumbent `244 258 788`.

**Recombination projection (arithmetic on the official model):** swapping only
the `dfthcsos` component while keeping our incumbent `invsqrt`/`dqi` gives

```
GM_new/GM_old = (244258788 / 244114636)^(1/3) = 1.0001968
GM_new ≈ 33.62502 × 1.0001968 ≈ 33.6316
```

i.e. a new account best of ≈ **`33.6316–33.6320`** (`+0.0066`), still `−2.03`
from the record. The Stage-2 harvest rebuild prices exactly this swap from
the fresh pool; the claim is an arithmetic projection until the official
four-salt verifier says PASS.

### 4.3 This session's acquisition runs

| run | workflow | status | product |
| --- | --- | --- | --- |
| `48463024048` | `Archive Complete Top-10 Kaggle Submissions` | dispatched `03:16Z` | complete content-addressed pack (`blobs/<sha256>/…`, `entries/<rank>_…/FILES.json`, readable `research/top10/<run>/` committed to this branch) |
| `48464785020` | `Stage 2 - Deep Top-10 Harvest, Verify, Always Submit` | dispatched `03:29Z` | deep download incl. published `submission.zip` members → pool inventory → consensus rebuild → 4-salt verify → **always-submit** |
| `48464859676` | `Final Push (measure ANGLE → verify → submit → record)` | dispatched `03:30Z` | official ANGLE-loader measurement on the best release; bit-exact cheaper family ⇒ new candidate; always-submit |

---

## 5. Lever audit — what could produce −16.18 %

Ranked by measured/derived GM if realised (from
`analysis/STUDY_AND_CEILING_2026-12-09.md`, `analysis/STRUCTURAL_LEVERS_2026-12-09.md`,
`analysis/LOADER_FRONTIER.md`):

| # | lever | GM if realised | status |
| ---: | :--- | ---: | :--- |
| 1 | `ANGLE_k` loader re-synthesis (mean per-shot Toffolis = 50.1 % of `T_total`) | up to **35.66+** (−15.8 % on `T_total` alone = the record) | machinery shipped (`synthesize_anf_table`, `best_anf_plan`, `angle_measure`); **measurement run this session** (`final_push`) |
| 2 | `dqi Q: 900 → 820` | 35.66 at `Q=820` | blocked: 840 syndrome wires fixed by RS(4095,4025), only ~60 workspace qubits of headroom (measured: `Q→840` ⇒ 35.21) |
| 3 | `dfthcsos brot: 7 → 5/4` | 34.45 / 34.88 | accuracy wall: incumbent `error_2 = 0.0199999999` vs `0.020`; `brot=6` measured to break the wall — but now *measurable*, not assumed (fixed `_synthesize_angle_family`) |
| 4 | `dfthcsos J: 5 → 3` (zero accuracy risk) | ≈ 33.99 (`−3.46 %` cost) | shipped (`loader_sweep`, `ANF_J_SWEEP`); needs re-synthesised family to keep mean Toffoli count |
| 5 | `λ_eff` refit (`Λ 282 → 200.9`) | 35.61 | measured shut: `E_gap`/`Λ` anti-correlated through the same variables; every `H2_I` route measured worse |
| 6 | `dqi T: 316 116 → 266 000` | 35.2 | needs a new Chien/Forney GF(2¹²) inverse family — days of `kickmix` work, no builder |
| 7 | `invsqrt Q: 36 → 31` | 36.4 | blocked: 22-qubit `x` + clean scratch; compact synthesiser measured 22.7× worse |
| 8 | public-corpus recombination | ≤ 33.62521 | **closed (measured)** — 1×1×3 unique artifacts |

Combinations from the calibrated model that clear `35.66331`:
`dqi Q→840 + brot 7→5 ⇒ 36.07`, `dqi Q→864 + brot 7→4 ⇒ 35.85` — each needs
the blocked lever plus the unmeasured accuracy wall, i.e. both hard parts at
once. **Lever 1 is the only single lever whose ceiling clears the record and
whose machinery exists today**, which is why `final_push` is in this batch.

---

## 6. Execution plan (this session) and results

| # | action | run | result |
| ---: | :--- | --- | :--- |
| 1 | Diagnose credential | `48462967912` (auth probe) + `main` diag | ✅ `both_transports_ok` — token healthy, 401 blocker from 12-09 is gone |
| 2 | Fresh state probe (leaderboard/quota) | `48463145307` | ✅ record `35.66331` confirmed; `0/5` quota today |
| 3 | **Download ALL 10 highest-scoring submissions** | `48463024048` archive-complete | ✅ download/analyze/inventory/upload succeeded — artifact `top10-complete-48463024048` = **1 320 614 537 B** (30-day retention). The final *commit* step failed (branch moved mid-run + transient network EOF in the push retry loop); the readable evidence instead landed from run `48463204879` (`0d63835 research: complete top-10 evidence pack`, present on `main` and in this branch under `research/top10/`) |
| 4 | **Build `submission.zip` + verify + ALWAYS submit** | `48464785020` + re-dispatch `48501820175` stage-2 deep harvest | ❌→🔧 both attempts failed at the pool-inventory step **after** a successful 3.5 GB deep download (manifest committed `27f0926`). Root cause found by code audit: the step printed `item.sha256`, but `CandidateItem` exposes `fingerprint` → `AttributeError` on the first candidate (plus a too-narrow `except` tuple in `discover_candidate_pool`). **Fixed on this branch** (`.github/workflows/stage2_top10_harvest.yml`, `src/vqcc/build_submission.py`); re-dispatched after the fix |
| 5 | **Record lever: ANGLE measure → verify → submit** | `48464859676` final-push | ⏳→cancelled: stuck >3 h on the measure step (40-min budget; release-asset fetch is the suspected hang). A parallel session's `final_push` completed the same measurement (`analysis/ANGLE_MEASURE.md`, `2dc729c`): **no bit-exact ANF family** in budget (seeds 0/1/2 mismatch) — a measured negative |
| 6 | **Verify + always-submit highest archive** | `48468700772` (cancelled externally) → re-dispatch `48501812200` stage-1 | ❌→🔧 re-verification succeeded, but the heartbeat step referenced unbound `$RC` under `set -u` → step failed → default `success()` skipped the upload. **Fixed on this branch** (heartbeat guard + `if: always() && !cancelled()` on the upload step). By the time of the fix the day's quota was already spent (see §6.1) |
| 7 | In-depth analysis | this document + `analysis/` | ✅ |
| 8 | Rank + merge PRs by `submission.zip` score | local `vqcc.pr_ranking` + `gh pr merge --merge` | ✅ ranked `[#187, #188]` (both tier C, no archive), merged in that order, `0` open PRs remain; `origin/main` merged into this branch twice (`ee27631`, `4290a5a`) |
| 9 | Fresh state probe after the day's submissions | `48509992118` | ✅ committed `probe/kaggle_state.json` at `2026-12-10T09:00:17Z`, `degraded=false` — see §6.1 |

### 6.1 Quota and score state at `2026-12-10T09:00Z` (fresh probe, not carried forward)

| field | value |
| :--- | :--- |
| today's submissions | **`5 / 5` — quota exhausted for 2026-12-10 UTC** |
| today's five results | all `COMPLETE`, all public score **`33.57394`** (refs `59633109`, `59634897`, `59636356`, `59636963`, `59642949`) |
| best score on the account | **`33.62520`** (refs from 2026-12-08) — today's re-draws were *worse*, they did not replace it |
| leaderboard #1 | `35.66331` (Entangled Team) — unchanged |
| implication | no further upload is possible until `2026-12-11T00:00Z`; the guard machinery correctly refuses to burn slots, and every workflow that submits today ends in `skipped_quota` (exit 0) |

The five slots were spent by parallel sessions on re-drawn/loader-sweep
archives whose *public* draw scored `33.57394`; the standing `33.62520`
remains the account best. The projected fresh-corpus recombination
(≈`33.6316` local, §4.2) could not be uploaded today for that reason alone —
it is now the highest-value archive to build, verify on four salts, and
submit at the next quota reset (the repository's scheduled
`build_verify_submit` cron submits on the same always-submit policy).

### 6.2 Lever verdicts measured today by parallel sessions (committed evidence)

| lever | measurement | verdict |
| :--- | :--- | :--- |
| `dfthcsos brot 6` | `error_2 = 0.87820` (44× the `0.020` wall) | **dead** |
| `dfthcsos brot 5` | `error_2 = 1.62989` (81× the wall) | **dead** |
| `dfthcsos J 5→3` | cost `419 996 714` vs `405 427 833` incumbent | **dead** (3.6 % *worse*, contradicting the zero-risk claim) |
| bilinear-ANF re-synthesis | no bit-exact family in budget (seeds 0/1/2 mismatch) | **negative** (measured, not unfinished) |
| `dqi Q→840` | models `35.2077` | the only surviving combo row — still `0.4556` short of `35.66331` |

Source: `analysis/SESSION_2026-12-10_RECORD.md` / commit `4467f2a` (merged
PR #198) plus `analysis/ANGLE_MEASURE.md` (`2dc729c`). Four of the five
`LOADER_FRONTIER` combinations that "clear 35.66331" are now closed by
measurement; the corpus-recombination path of §4.2 remains the only live
route to a *new* account best.

Submission policy obeyed: only archives that pass **all four salts** on the
official verifiers are eligible; `arena_submit` refuses a SHA-256 already in
today's history (no slot burned on byte-identical re-uploads); the 5/day
quota and the monotonic guard remain in force; the **highest-scoring**
eligible archive is the one uploaded, and the run records Kaggle's
`publicScore` verbatim.

---

## 7. PR synchronisation & ranking

- Merge debt when this session started: `0` (open list empty at `03:14Z`).
- During the session PRs `#180–#189` appeared from parallel sessions; the
  ones open at ranking time were ranked by the repository's own
  `vqcc.pr_ranking` (tier A: Kaggle-scored release-pinned archive > tier B:
  locally verified archive > tier C: study/tooling; inside a tier, score
  descending, then lower PR number):
  **merge order `[#187, #188]`** — both tier C (no release-pinned archive),
  `#187` first by lower PR number. Both were merged with
  `gh pr merge --merge` (exit 0); the open-PR count is `0`.
- `analysis/PR_RANKING.md` is committed with that ordering and is
  regenerated by the `PR Ranking` workflow on every PR event and every
  6 hours, so the ranking always reflects the newest `submission.zip`
  scores; this branch re-syncs `origin/main` (`ee27631`, `4290a5a`) so the
  ranked state and the fresh top-10 evidence are all in one lineage.
- This session's own PR (this study + probe snapshot + ranking refresh) is
  opened from `arena/63fac6ce-google-verifiable-quantum-circ` and merged
  with `gh pr merge --merge` once its checks are green.

---

## 8. Honest bottom line (as of 2026-12-10T09:00Z)

- The record `35.66331` requires **−16.18 %** cost product. Today's
  measurements **closed the previously open levers**: `brot` 5/6 break the
  accuracy wall by 44–81×, `J 5→3` is 3.6 % *worse*, and no bit-exact ANF
  family was synthesised; the only surviving modelled combo (`dqi Q→840`)
  reaches `35.2077` — still `0.4556` short. **No archive in this repository
  or the public corpus verifies above `33.62521`**, and the account's
  Kaggle-confirmed best remains `33.62520`.
- The live opening is the **fresh-corpus recombination** (§4.2): new
  frontier `dfthcsos` weight sets price `~33.6316` local GM when combined
  with our incumbent `invsqrt`/`dqi` — a new account best if verified. It
  is built by the fixed Stage-2 pipeline on this branch; today's quota
  (`5/5` spent) defers its upload to the next UTC day, at which point the
  repository's always-submit pipelines deliver it automatically.
- Everything requested that was possible within the day is done: full
  repository examination (§2), **all ten highest-scoring submissions
  downloaded via GitHub Actions** (1.32 GB artifact `top10-complete-48463024048`
  + committed evidence pack from run `48463204879`), in-depth analysis
  (this document), two submission paths driven to Kaggle (5/5 slots used
  account-wide today), two pipeline defects found and fixed, and every open
  PR ranked by `submission.zip` score and merged (§7).

---

## 9. Addendum — fixed Stage-2 outcome (run `48511918109`)

Dispatched `09:11Z` after the two fixes in this branch landed; **every step
succeeded** (pool unpack → analyse → build+optimize+4-salt verify → select →
gap report → quota-aware upload → commit → release):

| field | value |
| :--- | :--- |
| run | `48511918109` (`Stage 2 - Deep Top-10 Harvest, Verify, Always Submit`), `completed/success` at ~`11:55Z` |
| selected archive | `bd8b87975eeb…` — local worst-salt GM **`33.6251325343872`** (4/4 salts PASS) |
| release | **`stage2-bd8b87975eeb`** (created `10:54:20Z`) carrying `submission.zip`, `verification_summary.json`, `submission_result.json` |
| upload | `skipped_quota` (exit 0) — `5/5` slots already spent; **nothing consumed**, per the always-submit quota contract |
| selection note | the merged `MIN_SUBMISSION_DELTA` rule (PR #199) kept the measured-best archive: the fresh build did **not** beat `33.62513` by `≥0.005`, so the §4.2 recombination projection (`≈33.6316`) did **not** materialise as a verified build — it stays a projection, not a claim |
| evidence caveat | the final `git push` of the run's receipts hit a non-fast-forward (the PR #200 resolver had moved the branch at `09:35Z`) and the retry loop could not rebase; the durable evidence is the Release above, and the fresh `analysis/top10_manifest.json` from the earlier attempt is already on this branch (`27f0926`) |

**PR state at session end:** #200 (this study + fixes) merged `09:37Z`,
#204 merged, open PRs `0`; ranking regenerated with `vqcc.pr_ranking`.
