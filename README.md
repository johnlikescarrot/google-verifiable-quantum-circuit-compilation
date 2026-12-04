# Google Quantum AI — Verifiable Quantum Circuit Compilation (`VQCC`)

Automated harvesting, deep circuit-level & mathematical analysis, compilation optimization, verification, and Kaggle submission pipeline for [Google Quantum AI - Verifiable Quantum Circuit Compilation](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation).

## Pipeline Overview
- `.github/workflows/kaggle_pipeline.yml`: GitHub Actions runner pipeline triggered via `ci_action.json` to harvest the top-10 highest-scoring Kaggle code submissions (notebooks, metadata, execution logs, outputs, and referenced input datasets/upstream kernels), run multi-core verification/optimization, and submit `submission.zip`.
- `scripts/kaggle_auth.py`: Multi-format Kaggle authentication setup (`KAGGLE_API_TOKEN` / `KAGGLE_USERNAME`+`KAGGLE_KEY`).
- `scripts/harvest_kaggle.py`: Downloads official competition data (`verifiers/`, `sample_submission/`) and ALL 10 highest-scoring code submissions (`competitionId=161954&sortBy=scoreDescending&excludeNonAccessedDatasources=true`) into `kaggle_archive/` with deduplicated gzip-compressed content-addressed storage (`kaggle_archive/cas/`).
- `scripts/restore_from_cas.py`: Reconstructs archived directories and circuit artifacts from `kaggle_archive/cas/`.
- `scripts/submit_kaggle.py`: Validates `submission.zip` structure and submits to Kaggle.

## Progress Log
- **[In Progress]** Stage 1: Triggering GitHub Actions harvest of official verifiers, leaderboard, and all top-10 highest-scoring submissions + upstream datasets/kernels.
