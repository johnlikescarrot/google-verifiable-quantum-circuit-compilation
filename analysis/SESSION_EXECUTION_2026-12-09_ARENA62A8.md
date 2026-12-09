# Session execution record — 2026-12-09

Branch: `arena/62a8b7bc-google-verifiable-quantum-circ`
Requested target: **Kaggle public score strictly greater than `35.60678`**

## 1. Merged pull request

| PR | Score ordering | Commit | Result |
| :--- | :--- | :--- | :--- |
| [#131](https://github.com/johnlikescarrot/google-verifiable-quantum-circuit-compilation/pull/131) | `n/a` — research/evidence hardening, no archive claim | `cec94b65a8b25ba7ab80721876aa8b434eceb8dd` | Merged without approval |

PR #131 contains the whole-repository study, lossless top-10 bundle auditing,
on-demand archive materialization for the builder, stale-probe/quota suppression,
the recovered portfolio/DQI work, the exact `W` refit implementation, and the
four-salt always-submit solver contract.

## 2. Production Actions dispatches

All dispatches used the active branch and the real repository secret; none was a
dry run.

| Purpose | Workflow run | Outcome |
| :--- | :--- | :--- |
| Download all ten code entries, auxiliary sources, notebooks, logs and every output | [`48329904745`](https://github.com/johnlikescarrot/google-verifiable-quantum-circuit-compilation/actions/runs/48329904745) | Cancelled after repeated authenticated-download failures; no complete top-10 artifact was produced |
| Harvest, build, four-salt verify and always submit the best candidate | [`48329905275`](https://github.com/johnlikescarrot/google-verifiable-quantum-circuit-compilation/actions/runs/48329905275) | Failed at *Download competition essentials*; no candidate archive existed, so the submit step could not run |
| Always submit the best fully verified four-salt archive | [`48330710260`](https://github.com/johnlikescarrot/google-verifiable-quantum-circuit-compilation/actions/runs/48330710260) | Downloaded `record-dec6310efcbc`, passed the SHA/four-salt safety gate, then failed in `arena_submit`; no submission ref or score was created |
| Measure the Lambda gauge and run the exact razor-edge `W` search | [`48329905682`](https://github.com/johnlikescarrot/google-verifiable-quantum-circuit-compilation/actions/runs/48329905682) | Workflow concluded green only because the exact stages were allowed to degrade; it committed a model-only fallback and produced no exact gauge/razor report. This PR adds a fail-closed exact-measurement gate so future runs cannot report that as success. |
| Focused fixed-word DF-THC loader sweep | no run created | GitHub rejected the dispatch with HTTP 422 (`workflow_dispatch` not registered for workflow id `447069418`), despite the trigger being present on `main`; no loader candidate was synthesized in this session |

An earlier submit dispatch (`48329904858`) was cancelled before execution because
it named `solve-f0585759e2f1`, which has only two verified salts and is therefore
not eligible for the four-salt upload gate. It was replaced by run
`48330710260` using the fully verified `record-dec6310efcbc` archive.

## 3. Why production is blocked

The repository's `KAGGLE_API_TOKEN` is present but rejected by Kaggle:

- direct Bearer REST calls to competition data, kernels and metadata return HTTP
  `401 Unauthenticated`;
- official Kaggle SDK `2.2.5` `authenticate()` exits with `SystemExit: 1`;
- the read-only probe is degraded and carries every Kaggle section forward;
- the submit run reaches the real uploader but cannot list submissions or obtain a
  submission receipt.

This is an authentication failure, not a quota, archive-hash, salt-coverage or
score failure. The sandbox has no local Kaggle credential, and the GitHub
integration token receives HTTP 403 from the Actions secrets API, so the secret
cannot be rotated from this session.

## 4. Score state after the attempts

| Quantity | Value | Status |
| :--- | :--- | :--- |
| Best Kaggle-confirmed account score | `33.62520` | Unchanged; refs include `59526548` |
| Best fully verified four-salt archive | `record-dec6310efcbc`, local worst-salt GM `33.62501924877879` | Already represented in Kaggle history |
| Best local screening archive | `solve-f0585759e2f1`, GM `33.62514367311312` | Only 2/4 salts; not upload-eligible |
| Requested target | `>35.60678` | **Not achieved** |
| New submission reference | none | Authentication blocked the upload |

No notebook title, local estimate, fallback Lambda model or stale probe field is
promoted to a Kaggle score.

## 5. Exact resume sequence after the token is refreshed

```bash
# 1. Prove both Kaggle transports authenticate.
gh workflow run kaggle_auth_diag.yml \
  --ref arena/62a8b7bc-google-verifiable-quantum-circ

# 2. Download the complete ten-entry evidence corpus, including auxiliary sources.
gh workflow run archive_top10_complete.yml \
  --ref arena/62a8b7bc-google-verifiable-quantum-circ \
  -f limit=10 -f download_aux_sources=true -f retention_days=30

# 3. Generate, four-salt verify, and always submit the best candidate.
gh workflow run arena_solve.yml \
  --ref arena/62a8b7bc-google-verifiable-quantum-circ \
  -f kernels=10 -f salts=',private-1,private-2,private-3'

# 4. Re-run the exact gauge/refit now that official verifier sources can be fetched.
gh workflow run lambda_gauge.yml \
  --ref arena/62a8b7bc-google-verifiable-quantum-circ \
  -f release_tag=record-dec6310efcbc -f target_gm=35.60678
```

The score-bearing result must be a Kaggle `COMPLETE` response with
`public_score > 35.60678`; until then the target remains unachieved.
