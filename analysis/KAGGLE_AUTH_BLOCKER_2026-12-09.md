# Kaggle authentication blocker — 2026-12-09

Status: **open**. This note exists so that no future session mistakes the current
failures for rate limiting (HTTP 429) — the cause is different and only the
repository owner can fix it.

## 1. Symptom

Every Kaggle-touching step of every workflow fails with Kaggle's own message:

```text
Authentication required to call the Kaggle API.

First, you will need a Kaggle account. You can sign up at
  https://www.kaggle.com/account/login
...
```

The `KAGGLE_API_TOKEN` environment variable **is** present (Actions masks it as
`***` in the step environment), so the secret still exists; Kaggle is rejecting
its value. The failing step is the *first* step that talks to Kaggle, so this is
not a downstream symptom.

## 2. Evidence (runs on this repository, 2026-12-09)

| Run | Workflow | Branch | Failing step |
| ---: | :--- | :--- | :--- |
| 48322557816 | Wide Harvest | `arena/f275cbb9…` | `Download competition essentials` |
| 48323956769 | Wide Harvest (after 4 retries + release-asset fallback) | `arena/f275cbb9…` | same |
| 48321660379 | Download and Analyze Top 10 | `arena/f275cbb9…` | Kaggle download |
| 48322958997 | Wide Harvest | `arena/da1771c8…` | same |

The log for 48322557816 was bridged into `analysis/RUN_LOG_48322557816.txt` on the
`diag/run-logs` branch by `fetch_run_log.yml`; the verbatim lines are:

```text
wide-harvest  Download competition essentials (kickmix + verifier sources)
  ... KAGGLE_API_TOKEN: ***
  Authentication required to call the Kaggle API.
wide-harvest  Download competition essentials (kickmix + verifier sources)
  ##[error]Process completed with exit code 1.
```

### 2.1 Definitive confirmation: the guard is passed, Kaggle rejects the token

Run 48331446058 (`signoff_best_archive.yml`, submission-only) uploaded the
four-salt archive `38c9c78a3a5d` — SHA-256 re-verified against its pinned
`verification_summary.json`, all four Stage B salts `''/private-1/private-2/private-3`
passing — so every repository-side gate was satisfied. Kaggle's answer,
captured verbatim in `analysis/SUBMIT_ATTEMPT_4SALT.json`:

```text
Authentication required to call the Kaggle API.
If you'd rather not use OAuth, generate an API token at
  https://www.kaggle.com/settings/api  (click "Generate New Token" under "API")
```

This rules out the two alternative explanations: it is **not** an HTTP 429 and
**not** the local 4-salt guard. The stored token is not accepted.

## 3. What this blocks, and what it does not

| Path | Status today | Why |
| :--- | :--- | :--- |
| Competition data download (`kickmix.so`, official verifiers, FCIDUMP) | **blocked** | requires an authenticated Kaggle API call |
| Top-kernel harvest / dataset fetch (top-10, circuit atlases) | **blocked** | same |
| New submission upload + score polling | **blocked** | same |
| Reading already-published GitHub Releases and their `verification_summary.json` | works | GitHub token |
| Re-verifying an archive **if** the competition bundle is in the Actions cache | works | `vqcc.verifier_runner` reads local files only |
| Republishing `submission.zip` as a Release asset + Actions artifact | works | `signoff_best_archive.yml` |

The Actions cache still holds `competition-binaries-v1` entries (~61 MB, refreshed
throughout 2026-12-09), so verification-only runs can proceed whenever a cache
entry happens to contain the complete bundle (`vqcc.comp_bundle assert`).

## 4. Fix (repository owner)

```bash
# 1. Kaggle -> Settings -> API -> "Generate New Token" (a KGAT_* value)
# 2. update the repository secret
gh secret set KAGGLE_API_TOKEN      # paste the new token when prompted
# 3. prove it with the cheapest workflow
gh workflow run probe_kaggle.yml --ref main
```

Nothing else in the pipeline needs changing: `kaggle_client` handles 429 with
`Retry-After`, and `wide_harvest.yml` now retries the essentials pass four times
and can restore the verifier tree from the `verifier-bundle` Release, so the
first successful token regeneration should make the full path work again
without edits.

## 5. Effect on the record target (`> 35.60678`)

Two separate facts, kept separate:

1. **Deliverable:** the highest-scoring fully verified archive this repository
   holds is `f0585759e2f1` (local worst-salt GM **33.62514367**, better than the
   incumbent `38c9c78a3a5d` at 33.62501925 and than the Kaggle-confirmed
   33.62520 by 1.2e-4). `signoff_best_archive.yml` republishes it as
   `submission-<sha12>` so the operator has the file regardless of the token.
2. **Record:** no archive in this repository, and none in the public top-10 code
   corpus, verifies above ≈33.626. Crossing 35.60678 needs a cost-product cut of
   1.187x, which per `analysis/DEEP_STUDY_2026-12-09.md` §2.2/§6 requires new
   circuits (dqi `Q`/`T`, dfthcsos `Lambda` via a `W` refit, or an invsqrt gate
   cut). A working token is necessary but not sufficient for that.
