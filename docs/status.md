# Competition investigation and status

As of 2026-12-04. No competition files or notebook submissions have been downloaded, evaluated, or submitted. No score has been achieved or verified.

## Known facts

* The [competition overview](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/overview) describes a geometric mean of three baseline-to-candidate cost ratios. A submission requires `invsqrt.kmb` or `.kmx`, `dqi.kmb` or `.kmx`, and `dfthcsos/` containing consecutively numbered angle circuits and `submission.npz`. All three tasks must pass their verifiers.
* The [public leaderboard](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/leaderboard) showed 35.26648 when researched. This value can change and is not a guarantee of what is necessary to lead later.
* The [rules](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/rules) state a maximum of five submissions per day and require registration and agreement to the rules. They also restrict access to competition data to persons who have formally agreed to the rules; review the complete rules and each notebook's and dataset's license before reusing or redistributing materials.
* The [Kaggle API documentation](https://www.kaggle.com/docs/mcp) documents sorting notebooks by public score, but the API's listing is not necessarily identical to the Code page's `excludeNonAccessedDatasources=true` filter. Notebook rank is not necessarily team leaderboard rank, and the API may not expose the actual score. Results and selection must be independently checked against the requested page.

## Blockers and next steps

1. This execution environment cannot directly access Kaggle hosts. GitHub Actions can provide network access, but no Kaggle credentials are available here and access to GitHub Actions secret configuration is restricted for this integration. The user must personally join the competition and accept its rules, then configure `KAGGLE_USERNAME` and `KAGGLE_KEY` as GitHub Actions secrets through GitHub; do not paste credentials into chat or commit them.
2. This repository is public. Do not place competition data, input datasets, notebook outputs, or logs that may contain restricted material in Git or publicly accessible Actions artifacts. Before retaining materials, provide a private, access-controlled storage location whose readers are authorized under the applicable rules, and review all third-party licenses. A private repository alone does not prove all its users are authorized.
3. After access and storage are resolved, use an Actions job to snapshot the score-sorted list and reconcile it with the exact page filter, then fetch available source, metadata, output and logs for each of the ten; inventory and separately fetch authorized input dependencies and record inaccessible or unavailable material and versions. Never execute third-party notebooks in a privileged job with Kaggle credentials.
4. Analyze all retrieved materials and provenance, implement and independently verify candidate circuits against the official verifiers, then build and check the archive and submit only a verified candidate. Check the result on Kaggle. A score above 35.26648 cannot be promised without measurement.

The `Competition access preflight` workflow checks only whether the two credential secrets are present and whether the repository is public. It does not access Kaggle, validate credentials, download anything, or create a submission. On this non-default branch it runs on pushes; GitHub's manual workflow dispatch normally requires a workflow present on the default branch. No merge is required or requested.
