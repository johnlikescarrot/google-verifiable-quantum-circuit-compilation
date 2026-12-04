# Google Verifiable Quantum Circuit Compilation research

This repository is the working record for constructing and submitting an optimized
`submission.zip` for Kaggle's **Google Quantum AI - Verifiable Quantum Circuit
Compilation** competition.

## Competition

- Competition: <https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation>
- Public code ranking: <https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/code?competitionId=161954&sortBy=scoreDescending&excludeNonAccessedDatasources=true>
- Target score: **greater than 35.26648**

## Workflow

`.github/workflows/download-kaggle-top10.yml` is manually dispatched. It downloads
the ten highest-scoring public notebooks, their source and metadata, all exposed
output files and execution logs, and linked public input data. The complete
archive is retained as a GitHub Actions artifact; compact manifests and summaries
are committed to `research/kaggle_top10/` on this same task branch.

No Kaggle credentials are embedded in this repository. Public resources are
accessed through Kaggle's unauthenticated SDK client. Any inaccessible linked
input is recorded explicitly in the snapshot manifest rather than silently
omitted.

## Current status

See [`research/kaggle_top10/SUMMARY.md`](research/kaggle_top10/SUMMARY.md) once the
first archive workflow completes.
