# Kaggle circuit compilation: collection and analysis

This repository contains a **work-in-progress**, not a verified winning submission. The goal is to collect the ten highest-scoring public code entries for [Google Verifiable Quantum Circuit Compilation](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation), analyze their materials, and improve on 35.26648. No top-ten download, full analysis, qualifying submission, or Kaggle submission has yet been confirmed.

## GitHub Actions

1. Join the competition and accept its rules on Kaggle.
2. In repository Settings → Secrets and variables → Actions, add `KAGGLE_USERNAME` and `KAGGLE_KEY` from your Kaggle API credentials. Do not put credentials in chat or commit them.
3. Run **Collect and inspect Kaggle code** on this branch. A push to this branch also starts the workflow. GitHub may require the workflow to exist on the default branch for manual dispatch.
4. Inspect the `collected-data` and `analysis-and-candidate` artifacts and the workflow logs. Partial results are preserved on failure where possible.

The Kaggle API list call sorts by `scoreDescending`, but does not expose the code-page `excludeNonAccessedDatasources` filter. Compare `kernels_list.json` with the specified webpage; the tool does not claim an exact match. Public or private access restrictions, data versions, large downloads, storage quotas, and hosted-runner limits may prevent complete collection. The manifest records individual failures. The workflow fails instead of substituting the sample submission when credentials or downloads are missing.

`scripts/analyze.py` hashes collected files and inspects candidate submission archives. It selects a candidate automatically **only if all complete candidates have identical contents**, or when an explicit `--select` is provided. It does not prove a candidate is best, combine components, optimize circuits, inspect nested archives, or calculate a leaderboard score. Review all downloaded notebooks and inputs separately. An archive candidate is **unverified** until the official verifiers run.

The workflow runs chemistry verification by default; `verify_full` runs all three local verifiers with their default shot counts. A local pass with the default empty salt does not guarantee a pass or a score on Kaggle. No automatic submission is currently enabled: the requested optimization and score target have not been demonstrated.

## Local checks

```sh
python -m unittest discover -s tests -v
python scripts/download_top10.py --out-dir downloaded
python scripts/analyze.py --downloaded downloaded
python scripts/verify_submission.py --submission submission.zip --competition-data competition_data/unzipped --full
```

See [analysis notes](docs/ANALYSIS.md) and [optimization notes](docs/OPTIMIZATION.md). Large downloads and generated submissions belong in Actions artifacts, not Git. Respect each source's individual license and competition rules.
