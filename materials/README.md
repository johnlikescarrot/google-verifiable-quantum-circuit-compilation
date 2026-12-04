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

The workflow uploads the complete tree as `kaggle-top10-materials-<run_id>`.
A failed or authentication-gated item is recorded explicitly; it is never
silently treated as downloaded.
