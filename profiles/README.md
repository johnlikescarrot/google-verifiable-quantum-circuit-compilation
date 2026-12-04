# Build profiles

Each profile names the generator line rebuilt by `scripts/vqcc_pipeline.py build`.

| Profile | Portfolio | Local score (claimed) | Source |
|---|---|---:|---|
| `tonylica_32853` | invsqrt 39q / dqi 900q / chem 405q | 32.85306 | tonylica Kaggle dataset (Apache-2.0), vendored in `maxoubvd/google-quantum-ai` |
| `syed_v12` (optional) | invsqrt 46q / dqi 889q / chem 427q | 27.0784 | Syed Asad Ali v12 builder sources (Apache-2.0) |

The pipeline always verifies every task with the competition's own verifiers before packing,
so a profile is only "good" if all three tasks PASS. Ratios are recomputed locally from the
published reference costs; the geometric mean is reported in `reports/verify_report.json`.

## Adding a profile

1. Copy `tonylica_32853.json`, change `name`, `description` and the `build` steps.
2. If a new upstream repository is needed, add it to `UPSTREAM` in
   `scripts/vqcc_pipeline.py` **with a commit hash and a member whitelist** so the download
   stays reproducible and small.
3. Record the credit chain in `docs/PROVENANCE.md` before the profile is used.
