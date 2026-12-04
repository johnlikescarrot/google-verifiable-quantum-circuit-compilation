# Downloaded materials

`top10.json` is the immutable ranking snapshot used to select the ten notebooks.
The Actions workflow writes run-specific files below `materials/downloads/`,
which is intentionally ignored by Git:

```text
downloads/
  manifest.json                 # every attempted URL/file, status, size, SHA-256
  notebooks/<author>__<slug>/
    source/                     # notebook source and kernel metadata
    output/                     # Kaggle output archive, extracted when possible
    pages/                      # notebook/input/output/log HTML snapshots
    logs/                       # extracted or scraped logs
  inputs/<kind>/<owner>__<name>/ # deduplicated referenced competition/dataset/notebook inputs
  artifacts/                    # local archives before upload
```

The workflow uploads analysis, logs and notebook sources as
`kaggle-top10-analysis-<run_id>`. Output archives (`*.zip`, `*.npz`) are only
uploaded when the run is restricted with `only`, because the full ten-notebook
tree is about 14.8 GB; use `only=<author/slug substring>` to fetch a single
portfolio.

`component-analysis.json` is committed on every run. It records each portfolio
archive's SHA-256, required-member hashes and validity, so cross-notebook
component comparison and deduplication do not require re-downloading the
archives.

Download routes, in preference order: the Kaggle CLI/SDK when credentials are
present, then the public SDK output listing
(`POST https://api.kaggle.com/v1/kernels.KernelsApiService/ListKernelSessionOutput`),
then signed GCS URLs discovered in the public output page, then the public
`GET /api/v1/kernels/output` log endpoint. The public `scriptcontent` route
supplies the executed notebook JSON (source, outputs, verifier logs).

A failed or authentication-gated item is recorded explicitly; it is never
silently treated as downloaded.
