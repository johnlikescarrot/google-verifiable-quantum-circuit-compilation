# Kaggle access: what works, what does not, and how to switch it on

The task asks for the top-scoring public notebooks of

    https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/code
        ?competitionId=161954&sortBy=scoreDescending&excludeNonAccessedDatasources=true

and for a `submission.zip` uploaded back to the competition.  Both need Kaggle.
Measured facts about the two environments we have:

| environment | kaggle.com page GET | `/api/v1/...` | credentials |
|---|---|---|---|
| agent sandbox | blocked by egress proxy (`000`) | blocked | none |
| GitHub Actions `ubuntu-24.04` | 200 (HTML) | **401 Unauthenticated**; internal RPC returns a **reCAPTCHA challenge page** | none (no repository secrets) |

So `kaggle kernels list/output` and `kaggle competitions submit` cannot run
today, and scraping around the bot protection would breach Kaggle's terms.

## What we built for the moment credentials exist

Everything is already wired; nothing else needs writing.

1. Add **repository secrets** `KAGGLE_USERNAME` and `KAGGLE_KEY`
   (Kaggle → Settings → "Create New Token" gives exactly this pair; a `KGAT_`
   token also works as `KAGGLE_API_TOKEN`).
2. Push a commit touching `TRIGGER_KAGGLE` (or run the `kaggle` workflow
   manually).  The workflow then:
   * `scripts/kaggle_fetch.py list-top --n 10` — the API equivalent of the
     score-descending code page, saved to `data/manifests/top_notebooks.json`;
   * `scripts/kaggle_fetch.py pull` — downloads **all outputs** of those ten
     notebooks (each `submission.zip`, plus their logs/data) into
     `data/assets/kaggle_outputs/`;
   * downloads the official competition data (verifiers + kickmix + FCIDUMP);
   * inventories every circuit, and commits the report to this branch;
   * optionally `submit submission.zip` (dispatch input `submit=true`).
3. Verification of anything fetched runs with `scripts/verify_submission.py`
   (official verifiers, exact costs).

## Without credentials

The reachable, licence-clean material is harvested from public GitHub mirrors
instead (`scripts/fetch_public_assets.py`): the official bundle, four complete
verified submission zips, two public generator kits, and the vendored frontier
pins.  Every number quoted in this repository comes from the official verifiers
running on those files, so they are the same numbers Kaggle would produce.
