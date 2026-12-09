# Kaggle upload is blocked by the credential, not by the pipeline

Snapshot: **2026-12-09T14:45Z**, branch `arena/5e07f641`, Actions run
[48326345819](https://github.com/johnlikescarrot/google-verifiable-quantum-circuit-compilation/actions/runs/48326345819).
Raw report: `analysis/CREDENTIAL_DIAG.log` (committed by that run; contains no secret).

## 1. What was measured

The `KAGGLE_API_TOKEN` repository secret is present, is `37` characters long and carries
the `KGAT` prefix, i.e. it is the current-format token. `KAGGLE_USERNAME` and
`KAGGLE_KEY` are **not** set, so the legacy basic-auth transport is unavailable by
construction.

Two independent clients were exercised inside the same job that was about to upload:

| transport | call | result |
| :--- | :--- | :--- |
| official `kaggle` SDK `2.2.5` | `KaggleApi().authenticate()` (live token introspection on `api.kaggle.com`) | `401 Client Error: Unauthorized for url: https://api.kaggle.com/v1/competitions.CompetitionApiService/ListSubmissions` |
| direct REST, `Authorization: Bearer <token>` | `GET /api/v1/competitions/submissions/list/<slug>` | HTTP `401`, body `{"code":401,"message":"Unauthenticated"}` |

The same conclusion is recorded independently by this repository's own
`Kaggle Auth Diagnosis` workflow on three other branches
(`arena/52b534e5`, `arena/7f493bd9`, `arena/62a8b7bc`, all 2026-12-09T14:41–14:44Z):
`verdict: both_transports_failed_token_or_network_problem`, with `401` on every REST
endpoint (`competition_data_list`, `kernels_list`, `competition_metadata`) and
`SystemExit: 1` from the SDK's `authenticate`.

## 2. What this rules out

* **Not a quota problem.** The guard never reached the quota check: it cannot list
  submissions, so it cannot count today's slots. (`probe/kaggle_state.json` reports the
  last authenticated snapshot as 2026-12-08 with `5/5` used; every later probe is
  `carried_forward_from` because all three endpoints return `401`.)
* **Not the code path.** `KaggleSubmissionClient.submit_file` has three transports
  (`kaggle_api` → `kagglesdk` resumable → REST resumable). All three authenticate with the
  same token, so all three fail together. The fallback repair in this PR is still correct
  and necessary — the SDK now reaches the bearer transports instead of aborting on the CLI
  banner — but it cannot make an unauthenticated token authenticate.
* **Not transient.** Seven probes and five diagnosis runs across four branches, spread
  over ~2 hours, all return `401` with sub-200 ms latency — the token is rejected by the
  auth service on arrival, not throttled.

## 3. What would unblock a submission

One of:

1. **Rotate `KAGGLE_API_TOKEN`** in GitHub → *Settings → Secrets and variables → Actions*
   (a token can be revoked when the Kaggle session that minted it ends, and a `401` on
   `api.kaggle.com/v1/security.OAuthService/IntrospectToken` is exactly that signature).
2. **Set `KAGGLE_USERNAME` + `KAGGLE_KEY`** (legacy API key from
   `kaggle.com/settings/api`). `KaggleSubmissionClient` now automatically retries 401/403
   REST calls with `Authorization: Basic`, so no code change is needed after the secret is
   added.

## 4. What is already proven, and does not depend on this

* The highest **verified** archive this pipeline can produce is
  `dec6310efcbc` — GM **33.625019**, 4/4 salts PASS, published in Release
  `record-dec6310efcbc` with a matching `verification_summary.json`.
* Its **Kaggle** score is known from the confirmed submission history:
  **33.62520** (refs `59500120`, `59525614`, `59526548`, all `COMPLETE`).
* The leaderboard record is **35.60678**, and the arithmetic in
  `analysis/STUDY_2026-12-09.md` §4 shows no archive assembled from the public top-10
  corpus can exceed `33.62521`.

So the credential fix changes **when** the archive is re-uploaded, not **what** it
scores. A `> 35.60678` submission still requires the new `dqi` decoder and/or DF-THC
factorisation described in §4 of the study.
