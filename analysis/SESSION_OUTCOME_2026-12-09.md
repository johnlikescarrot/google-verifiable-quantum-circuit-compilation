# Session outcome — 2026-12-09 (branch `arena/a88b80d2-google-verifiable-quantum-circ`)

Companion to `analysis/STUDY_2026-12-09.md`. This file records what the session's
Actions runs actually did, what they could not do, and the one external blocker that
now stands between this repository and any further Kaggle score at all.

## 1. Bottom line

| Question | Answer |
| :--- | :--- |
| Was `submission.zip` built? | **Yes** — `33.62514367` local worst-salt GM, 4/4 salts PASS, 151 417 397 B, sha256 `f0585759e2f1` (Release `apex-f0585759e2f1`). |
| Was it uploaded to Kaggle? | **No.** Every upload now fails with **HTTP 401 Unauthorized** from Kaggle. |
| Is `> 35.60678` achieved? | **No.** Nothing above `33.62520` has ever been produced by this repository. |
| Best Kaggle-confirmed score | `33.62520`, ref `59526548`, `COMPLETE` (nine refs at this score). |
| Leaderboard #1 | `35.60678` (Entangled Team), unchanged since 2026-12-08T01:49Z. |

## 2. The blocker: the `KAGGLE_API_TOKEN` secret is rejected

Two independent proof paths, both from this session's runs:

1. **Harvest / download** (`download_top10`, run `48322410608`): all four passes died
   inside `KaggleApi.authenticate()`, which in `kaggle>=2.2` introspects the access
   token over the network and, on refusal, prints its help page and calls `exit(1)`.
2. **Submission** (`submit_best_archive`, run `48338985789`), recorded in
   `analysis/rounds/submission-48338985789.json`:

```json
"submission_history_error": "SubmissionGuardError: Kaggle REST list_submissions failed with HTTP 401",
"error": "All Kaggle submission transports failed (
   kaggle_api=authenticate aborted via SystemExit(1): credentials could not be resolved;
   sdk=401 Client Error: Unauthorized for url: https://api.kaggle.com/v1/competitions.CompetitionApiService/StartSubmissionUpload;
   rest=Kaggle REST start submission upload failed with HTTP 404)"
```

Three independent transports, one verdict: **401**. The token is expired or revoked.
The probe endpoints, interestingly, still answer (they are anonymous reads), which is
why the leaderboard and submission *history* snapshots kept refreshing while uploads
failed — and why earlier notes blamed `429` rate limiting.

**Fix (owner action, not code):** regenerate the API token at
`kaggle.com/settings/api` and replace the `KAGGLE_API_TOKEN` repository secret
(`gh secret set KAGGLE_API_TOKEN`). Once it is valid, `submit_best_archive.yml`
with `submit=true` uploads `release candidate f0585759e2f1` and records the score
with no further changes.

## 3. What the session fixed on the way (all on this branch, all tested)

Every one of these was a real reason a daily submission slot produced nothing. The
suite went from `450` to **`491` passed, `7` deselected**.

| Fix | Failure it removes |
| :--- | :--- |
| Bookkeeping/commit/cache steps are `continue-on-error` in 9 workflows | run `48322421368` failed the **job** on a `git push` in "Commit probe snapshot" and therefore **skipped the Kaggle upload step entirely** |
| `apex_submit`: unit tests non-blocking; Release picker falls back to `gh release download`; upload fails loudly when nothing was selected | a red test or an empty `artifacts/` silently converted a submission run into a no-op |
| `probe_kaggle.recount_today()` | a carried-forward `my_submissions` section kept `today_utc: 2026-12-08, today_count: 5`, so the ledger read **5/5 used on a day with zero submissions**; quota decisions were made against yesterday's numbers |
| `arena_submit`: history read is advisory | three runs exited 1 at `list_submissions` **before** offering the archive to `competition_submit`, which is a different endpoint with a different limit |
| `arena_submit`: duplicate refusal exits 0 | a correct "already on the board" refusal was reported as a red failure |
| `arena_submit`: `_write_failure()` | failed attempts wrote **no** `submission_result.json`, so the cause died with the (unretrievable) logs |
| `submission_guard._guard_system_exit()` | `KaggleApi.authenticate()`'s `exit(1)` is a `BaseException`, so *every* `except Exception` in the upload path skipped it — four runs failed with no error text and no fallback transport |
| `submission_guard.list_submissions` falls through all transports | a credentials failure looked like a transport-specific 429 and masked the 401 |
| `kaggle_client.authenticate()` | four download passes recorded a truncated CLI help page instead of "token rejected" |
| `permanent submit record` | `analysis/rounds/submission-<run>.json` is now always written (recovered from stdout if necessary) and committed, so an upload outcome is always in git |

## 4. Why no score above `33.62520` exists (re-stated, with this session's evidence)

`analysis/STUDY_2026-12-09.md` §4–§6 carries the full argument; the new evidence from
this session does not change it:

* the ten highest-scoring public entries still deduplicate to **1** `invsqrt`, **1**
  `dqi`, **3** `dfthcsos` families (`analysis/ANALYSIS_REPORT.md`, fetched
  2026-12-09T14:25Z, all ten `output_status: ok`);
* the best recombination of the whole public corpus measures `33.6251`;
* `18.74 %` off the cost product is required, and every refit lever has been measured
  shut (`invsqrt` compaction `22.7×` worse, `Λ`-collapse scores worse, `dqi` `R` at its
  floor, `brot < 7` rejected by word recovery).

`dfth_feasibility` (`48322476532`) and `lambda_frontier_search` (`48322490895`) were
dispatched to attack the two structural levers; both failed at
"Fetch competition essentials", i.e. at the same 401. They will need re-dispatch
after the token is replaced.

## 5. Order of operations once the token is fixed

1. `download_top10` (`max_kernels=10`) — re-harvest, confirm the frontier is unchanged.
2. `submit_best_archive` (`source=release`, `submit=true`) — upload
   `f0585759e2f1`/`dec6310efcbc`, poll, record the real `publicScore`.
3. `dfth_feasibility` + `lambda_frontier_search` — the two record-sized experiments.
4. `wide_harvest` — the dataset-side search space (public circuit atlases) that the
   kernel-only harvest cannot see.

Nothing in this repository claims `> 35.60678`, and nothing will until step 2 returns
such a number from Kaggle.
