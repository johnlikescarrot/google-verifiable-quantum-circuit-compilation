# Google Verifiable Quantum Circuit Compilation — Kaggle agent workspace

Goal: build the highest-scoring `submission.zip` for the
[Kaggle competition](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation)
(Google Quantum AI — Verifiable Quantum Circuit Compilation, id 161954),
**beating the current #1 public-leaderboard score of 35.26648**, and submit it.

## How this repository works

| Path | Purpose |
| --- | --- |
| `.github/workflows/kaggle_collect.yml` | Downloads the top-10 highest-scoring public code submissions (notebooks, inputs, outputs, logs) + the competition metric + referenced datasets. Runs on `workflow_dispatch`; commits extracted sources back to this branch and uploads raw material as artifacts. |
| `.github/workflows/kaggle_submit.yml` | Validates + submits `submission/submission.zip` to Kaggle (`kaggle competitions submit`). Requires `KAGGLE_USERNAME` / `KAGGLE_KEY` repo secrets. |
| `scripts/collect_kaggle.py` | The collector used by the workflow (anonymous HTML strategy first, Kaggle API strategy when credentials exist). |
| `scripts/validate_submission.py` | Structural validation of a submission zip against the competition's required layout. |
| `kaggle_data/extracted/` | Notebook sources extracted from Kaggle (committed for review). |
| `submission/` | The built `submission.zip` + the circuit sources/factorization that produce it. |
| `docs/ANALYSIS.md` | In-depth analysis: metric, tasks, leaderboard, top submissions, optimization plan. |

## Kaggle credentials (needed for the final submit)

The collector works anonymously for public notebook pages. However, these need
an authenticated Kaggle account that has **joined the competition and accepted
the rules**:

- downloading the competition data (`verifiers/`, `sample_submission/`, `kickmix/`),
- pulling kernel *outputs* / attached datasets via the API,
- `kaggle competitions submit` (the final step).

Add them as **repository secrets** (Settings → Secrets and variables → Actions):

- `KAGGLE_USERNAME` — your Kaggle username
- `KAGGLE_KEY` — the API key from https://www.kaggle.com/settings (Create New Token)

Do not paste credentials into chat or commit them.

## Status log

- 2026-12-04 — Repo scaffolded: collector + submit workflows, submission
  validator, analysis doc. Kickmix 1.0.0 confirmed on PyPI; Qualtran/kickmix
  docs cloned for local circuit construction. First collection run pending.