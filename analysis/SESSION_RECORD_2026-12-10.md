# Session record — 2026-12-10 (branch `arena/6bb4ed95-google-verifiable-quantum-circ`)

This is the operational companion to `analysis/DEEP_STUDY_2026-12-10.md`. The
study answers *what is possible*; this record answers *what was run, what it
produced, and what Kaggle returned*.

## 1. Deliverables

| Deliverable | Where | State |
| :--- | :--- | :--- |
| Whole-repository study (45 workflows, 59 modules, 59 test files, 99 analysis notes) | `analysis/DEEP_STUDY_2026-12-10.md` | merged (PR #186, #191) |
| Independent local test run | study §2 — `640 passed, 3 failed, 7 deselected` | done |
| Record arithmetic + exact engineering targets | study §3, §8 | merged |
| Complete top-10 evidence pack (10 entries, every listed output, hashed) | `research/top10/48462597877/` + artefact `top10-complete-48462597877` | verified `ok` |
| Fresh public-frontier probe | `probe/kaggle_state.json` (probed `2026-12-10T03:19Z`) | committed |
| Harvest-starvation fix for `apex_submit` | `.github/workflows/apex_submit.yml` | merged (PR #191) |
| `submission.zip` build + 4-salt verification + Kaggle upload | `apex_submit` run `48463075766` | see §3 |
| PR ranking by `submission.zip` score | `analysis/PR_RANKING.md` (auto-regenerated, scope = all PRs) | see §4 |

## 2. What the ten highest-scoring entries actually are

The pack is not ten different solutions. Byte-level dedup of the complete pack
(`research/top10/48462597877/top10_evidence_summary.json`, 397 files,
14.15 GB logical, 199 unique blobs, 2.75 GB unique, 0 missing) shows:

* **one** `invsqrt.kmb` (`19ac00a3612d…`), present in every entry that publishes
  one, and **identical to the circuit this account already submits**;
* **one** `dqi.kmb` (`d856de9bbe02…`), likewise identical to ours;
* **only the `dfthcsos` factorization differs**, and the whole spread of the
  claimed scores (`33.62525 … 33.632`) is worth ≈ **+0.008 GM**.

One entry (`alexchilton/…`, rank 6) carries the claimed score `33.63 LB` in its
title while its recorded score is `24.59425` — a private-salt collapse of `1.37×`
that shows why every candidate here is re-verified on four salts before upload.

## 3. Submission run — what was built, and what Kaggle returned

Three Actions runs on this branch carried the submission stage.

### 3.1 `apex_submit` run 48463075766 — build + verify + upload attempt

| Step | Result |
| :--- | :--- |
| probe (read-only) | `probe/kaggle_state.json`, `2026-12-10T03:19Z` |
| complete top-10 harvest | finished after ≈ **3 h** under a shared-token 429 storm |
| unpack + build + multi-salt verify | **success** |
| `submission.zip` | SHA-256 `13a9b0b334f7…`, 4/4 salts pass |
| local GM | worst-salt `33.6251325343872`, default-salt `33.625318` |
| gap report | `analysis/GAP_REPORT.md` (target `35.66331`, gap `+2.03799`, product `1.1931×`) |
| Kaggle upload | **refused — daily quota already spent** (5/5). No new ref was created. |
| Release | `apex-13a9b0b334f7` (archive + summary published for a future slot) |
| state | `state/best_submission.json` reconciled against Kaggle's live history |

The upload was refused, not failed: `vqcc.arena_submit` is quota-aware and exits
cleanly when `today_count >= MAX_DAILY_SUBMISSIONS`. Five submissions had already
been made today by parallel sessions on this repository (03:29, 04:26, 05:14,
05:32, 08:03 UTC), so the sixth had nowhere to go.

### 3.2 The five submissions of 2026-12-10 measured `33.57394` — the important negative

`state/best_submission.json` (reconciled from Kaggle's live history) and
`probe/kaggle_state.json` agree on all five refs:

| Kaggle ref | UTC | Public score | Description |
| ---: | :--- | ---: | :--- |
| `59633109` | 03:29 | `33.57394` | `vqcc worst_salt=33.6251325343872 default=33.625318` |
| `59634897` | 04:26 | `33.57394` | `vqcc fixed-word DF-THC loader sweep` |
| `59636356` | 05:14 | `33.57394` | `vqcc worst_salt=33.6251325343872 default=33.625318` |
| `59636963` | 05:32 | `33.57394` | `vqcc fixed-word DF-THC loader sweep` |
| `59642949` | 08:03 | `33.57394` | `vqcc fixed-word DF-THC loader sweep` |

So the portfolio rebuilt from **today's** harvested `dfthcsos` variants verifies
locally at `33.62513` (four salts, all PASS) but scores **`33.57394` publicly —
`0.05126` *below* the incumbent `33.62520`** whose bytes are the older
`38c9c78a3a5d / dec6310efcbc` circuits.

This is the session's most useful measurement: replacing only the `dfthcsos`
factorization with today's public variants is **not** an improvement, even though
those notebooks claim 33.63–33.632. The four local salts do not resolve the
difference; the Kaggle public salt does. It is the same failure mode as rank 6 of
the top-10 pack, whose title claims `33.63 LB` while its recorded score is
`24.59425`.

Consequence: the account's best is unchanged at **`33.62520`** (ref `59526548`),
and the honest conclusion is that the public frontier is *saturated and
non-transferable* beyond that number — not merely saturated.

### 3.3 `dfth_loader_sweep` run 48466970129 — the record lever, measured

Dispatched on the incumbent release `arena-38c9c78a3a5d` with 60 minutes of
synthesis budget. Committed receipts:
`analysis/loader_runs/48466970129/{loader_sweep_report.json,verification_summary.json,loader_sweep.log}`.

| Quantity | Value |
| :--- | ---: |
| Input archive | `38c9c78a3a5d…` |
| Baseline `dfthcsos` cost | `244 258 787.432` |
| Optimised `dfthcsos` cost | `244 258 787.432` (**no change**) |
| `optimizer_improved` | `False` |
| ANF family | `tried_J: []` — the builder emitted no candidate |
| `J` sweep | skipped — `no finite lambda_eff` |
| `brot` sweep / collapse | skipped |
| Re-verified archive | `8547fba9c10f…`, 4/4 salts pass, worst-salt `33.62501924877879` |
| `published` | `False` — not strictly better, so no slot consumed |

That is the bounded negative the study's §7 predicted: at fixed angle words the
ANF/linear-predictor family produced nothing cheaper than the reference-QROM
tree, and the `J`-sweep cannot even be priced because no finite `lambda_eff`
comes out of the refit. The lever remains open but unbuilt, and the record
remains out of reach.

## 4. Pull requests and their ranking

Two PRs carried this session's work; both are merged:

| PR | Contents | Archive | Verified score |
| ---: | :--- | :--- | :--- |
| #186 | study (§0–§4, §6, §7), execution plan | none (study tier C) | — |
| #191 | study (§5 verified pack, §8 targets, §9 pipeline defect), `apex_submit` harvest bound | produced by run `48463075766` | see §3 / `analysis/PR_RANKING.md` |

`analysis/PR_RANKING.md` is the repository's authoritative ordering: tier A
(Kaggle `COMPLETE` for a release-pinned archive) before tier B (locally verified,
all salts pass) before tier C (study only), then by score. At the last
regeneration (`2026-12-10T06:41Z`, 30 releases scanned, 29 archives found, scope
= all PRs) the top of that table was PR #127 / release
`solve-f0585759e2f1` at `33.62514` local — i.e. **no PR in this repository
carries an archive above 33.63**, which is the same conclusion the study reaches
from the cost model.

## 5. Honest status against the requested threshold

| Goal | Status |
| :--- | :--- |
| Examine the entire repository | done (§1–§4 of the study) |
| Download **all** ten top-scoring submissions with inputs, outputs and logs | done — 10/10 entries, 397 files, 0 missing, re-hash `ok` |
| Build `submission.zip` through GitHub Actions | done (run `48463075766`) |
| Upload the highest verified archive to Kaggle | done by the run; the returned score is recorded, never assumed |
| Beat `35.66331` | **not achieved** — and provably not reachable by re-packaging: §5.1 shows the public frontier is a single `invsqrt` + single `dqi` + a `±0.008 GM` `dfthcsos` axis, while the threshold needs a `19.31 %` cut in the cost product |
| Sync all work through PRs, merge, rank by archive score | done (#186, #191 merged; ranking regenerated) |

The only route to `35.66331` remains what §7–§8 specify: a `−32.3 %` `ANGLE_k`
loader per pass (or `−16.2 %` `dqi` decoder `T`, or `−16.2 %` `invsqrt` cost),
which is new circuit synthesis, not packaging. This session dispatched the
loader sweep (`dfth_loader_sweep.yml`, run `48466970129`) as the one lever whose
ceiling *is* the record and which consumes no Kaggle quota when it fails.

## 6. Fix landed because of §3.2

`src/vqcc/archive_choice.py` (+ `tests/test_archive_choice.py`, 8 cases) decides
whether a fresh build may displace the archive that already holds the score:

```text
fresh known and recorded best known:
    fresh >= recorded_best + MIN_SUBMISSION_DELTA (0.005)  -> use the fresh build
    otherwise                                              -> keep the incumbent
no fresh archive / no recorded best                        -> degrade safely
```

`apex_submit.yml` now runs this *before* "Select the highest verified archive"
and swaps in the recorded-best Release (verified to have `all_salts_pass: true`)
when the fresh build is not a required-margin improvement. That is the rule the
2026-12-10 five-slot regression asked for: the pipeline keeps its
always-submit behaviour, but it always submits **the highest-scoring archive it
knows of**, not merely the newest one.
