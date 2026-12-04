# google-verifiable-quantum-circuit-compilation

Research and submission pipeline for the Kaggle competition
`google-verifiable-quantum-circuit-compilation`.

See [docs/PLAN.md](docs/PLAN.md) for the current evidence-gated plan and
`.github/workflows/vqcc-pipeline.yml` for the GitHub Actions workflow.

The pipeline is designed to:

1. authenticate to Kaggle through repository Actions secrets;
2. collect the actual score-sorted top 10 public code entries, including
   notebooks, outputs, logs, metadata, and referenced inputs;
3. analyze the collected materials and circuit artifacts;
4. build a candidate `submission.zip`;
5. verify the exact candidate bytes with the official competition verifiers;
6. submit only after verification and an explicit submission confirmation.

Large downloaded materials are stored as GitHub Actions artifacts. Small
progress reports are synchronized back to the working branch / PR.
