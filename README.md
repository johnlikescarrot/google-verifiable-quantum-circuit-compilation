# Google Verifiable Quantum Circuit Compilation

## Status

No submissions have been downloaded, analyzed, verified, or submitted yet. A score over 35.26648 is a goal, not a result. The collector is an initial step, not an optimizer or a submission generator.

## Collection

The GitHub Actions workflow `.github/workflows/collect.yml` asks the Kaggle API for the first ten competition notebooks ordered by `scoreDescending`, pulls each source and available output/logs, and downloads declared dataset inputs and competition files. The manifest records ranks, current version numbers, references, dependencies, and errors. Results are stored as a short-lived Actions artifact, not committed to this public repository. GitHub Actions artifact access follows repository permissions; do not use this workflow if the competition terms or the data's license prohibit such storage. Never execute downloaded notebooks blindly.

**Limitations:** the official Kaggle API does not expose the page's `excludeNonAccessedDatasources` filter, nor the numeric scores in its notebook-list metadata. Thus this cannot guarantee the exact browser top ten or their scores. Kaggle may hide sources, logs, data or old versions; missing resources are reported rather than silently treated as complete. Model and notebook dependencies are listed, not recursively downloaded. Dataset versions may not be pinned by Kaggle metadata. A failed collection is not a complete collection. Artifact retention and storage limits may also prevent full capture.

To run it, accept the competition rules with the intended Kaggle account, then configure repository Actions secrets `KAGGLE_USERNAME` and `KAGGLE_KEY` privately in GitHub settings (do not paste credentials in chat). Push a change to the workflow or collector on this branch to trigger it. `workflow_dispatch` is available only when GitHub recognizes the workflow on the default branch, so it may not be usable while this PR remains unmerged. Inspect the action log and manifest; an artifact can contain partial results on failure.

## Evaluation

The official score is the geometric mean of the three benchmark cost improvements. A valid archive needs `invsqrt.kmb` or `.kmx`, `dqi.kmb` or `.kmx`, and `dfthcsos/` with contiguous `angle_k_*` circuits and `submission.npz`. See the [official competition overview](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/overview) and rules. Future work must inspect rights and provenance, evaluate all three tasks with the official verifier, validate the complete archive and only then submit it. Scores and successful submission must be confirmed by Kaggle; never infer them from source code alone.
