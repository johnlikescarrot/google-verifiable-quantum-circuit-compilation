# Verifiable quantum circuit compilation

## Status

Work in progress. No top-10 collection has been verified, no circuit has been
analyzed or built, and no Kaggle submission or score has been obtained. A score
above 35.26648 cannot be guaranteed.

## Collection via GitHub Actions

The manually dispatched **Collect score-sorted Kaggle notebooks** workflow uses
Kaggle's official API to request 10 public kernels sorted by score, then pulls
their current source/metadata, output files and available logs. It records a
manifest and uploads even partial results as a seven-day Actions artifact. A
failed pull is recorded without leaking exception text and fails the job.
The workflow does not submit anything or execute downloaded notebook code.

Configure `KAGGLE_API_TOKEN` as a repository Actions secret in GitHub settings;
do not paste tokens into issues, logs, or chat. The Kaggle account may need to
join the competition and accept its rules and any dataset access terms. Run the
workflow on this branch and inspect its manifest and job status. Artifacts in a
public repository can be accessible to repository readers; do not distribute
material whose terms prohibit it.

Important limitations: the official client does not expose the page's
`excludeNonAccessedDatasources` filter, so API ordering may not exactly match
the linked page. Ranking is public code, not the private leaderboard entries.
The client retrieves current versions, which may differ from the scored versions.
Input dataset references are recorded in metadata but input data are **not**
downloaded automatically; permissions, licensing, volume, versioning and
provenance require separate investigation. Source and output access may be
restricted. The manifest and output must be reviewed before treating the
collection as complete. No workflow step constructs or submits an entry.

Local unit tests: `python -m unittest discover -s tests`.

## First run

The first [Actions run](https://github.com/johnlikescarrot/google-verifiable-quantum-circuit-compilation/actions/runs/47363380519)
failed at collection and produced no artifact. Job logs could not be retrieved
from this environment, so the exact failure has not been verified. No Kaggle
credentials are configured in this workspace; repository secret visibility is
also unavailable to this session. Check the run log and Kaggle secret/account
configuration before retrying.
