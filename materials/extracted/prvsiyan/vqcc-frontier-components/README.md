# VQCC verified components: the cheapest set per task

The cheapest verified circuit for each of the three tasks of the Google Quantum AI Verifiable Quantum Circuit Compilation competition, as found on 2026-12-03, with their sources, licences and credits.
Each file is a zip with one top folder; the folder is laid out like a submission, so a program can find the circuits by content. They are the fallback inputs of our notebook [Verifier-Guided Quantum Circuit Optimization](https://www.kaggle.com/code/prvsiyan/verifier-guided-quantum-circuit-optimization), which re-verifies everything it finds.

## Contents

| File | Task | Official local cost, empty salt | Source |
|---|---|---:|---|
| `invsqrt_19ac00a3.zip` | Inverse square root | 60,127.7864 | aaronflouro/pushing-the-limits-bundle-apache-2-0 v3 |
| `dqi_3fb3bafb.zip` | DQI decoder | 306,423,123,329.5878 | alexchilton/33-62-lb-which-circuits-survive-private-salt v71 |
| `chem_e7e71e75.zip` | Chemistry loaders | 244,296,667.9700 | ours: q1203-chem-refit-2760a45ba1 vq1203-chem-refit-2760a45ba1 |

The three together score 33.57213 (geometric mean of the three reference-cost ratios, local, empty salt).
`sources.csv` lists every file with size, SHA-256, source notebook and version, the licence shown on the source page and what we changed.

## How it was verified

Every component was run through the competition's official local verifiers at default shots and the empty salt; the DQI component was also run on four further salts (`draw-01` to `draw-04`). The notebook re-verifies every component it finds before it packs anything.

## Sources and credits

- [aaronflouro/pushing-the-limits-bundle-apache-2-0](https://www.kaggle.com/code/aaronflouro/pushing-the-limits-bundle-apache-2-0) (inverse square root, version 3), licence shown on the page: Apache 2.0 (notebook page, read 2026-12-02).
- [alexchilton/33-62-lb-which-circuits-survive-private-salt](https://www.kaggle.com/code/alexchilton/33-62-lb-which-circuits-survive-private-salt) (dqi decoder, version 71), licence shown on the page: Apache 2.0 (notebook page, read 2026-12-03).
- [ours: q1203-chem-refit-2760a45ba1](https://www.kaggle.com/code/ours: q1203-chem-refit-2760a45ba1) (chemistry loaders, version q1203-chem-refit-2760a45ba1), licence shown on the page: ours.

## How to use it

Attach the dataset to a notebook, open the zip you need and run the official verifier on its folder. Older archives of ours are a separate dataset, `prvsiyan/vqcc-verified-best-of-circuits-1106a`, and are not repeated here.

## Limits

Costs are local, at the empty salt; the leaderboard uses hidden salts, and a DQI circuit can fail a shot on some salts, which raises its cost by about 0.46 percent per failed shot. Licences are per file; the dataset is released as "other" with the credits above.

## Changelog

2026-12-03: components rebuilt by our recipe from the cheapest verified circuits of the public notebooks and our archive; zips instead of nested folders.
