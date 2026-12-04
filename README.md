# Google Verifiable Quantum Circuit Compilation — frontier audit

This branch is an incremental, reproducible audit of the ten highest-scoring
public Kaggle notebook submissions for
[Google Quantum AI — Verifiable Quantum Circuit Compilation](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation).

The objective is to assemble and validate a `submission.zip` that improves on
the public leaderboard target **35.26648**.  No pull request created from this
branch is to be merged automatically.

## Current status

- Exact ranking snapshot: [`materials/top10.json`](materials/top10.json)
- Initial analysis: [`docs/ANALYSIS.md`](docs/ANALYSIS.md)
- Actions downloader: [`.github/workflows/download-top10.yml`](.github/workflows/download-top10.yml)
- Kaggle credentials are **not** required for the public metadata/page scrape.
  Authenticated notebook/output downloads use repository secrets
  `KAGGLE_USERNAME` and `KAGGLE_KEY` (or `KAGGLE_TOKEN` for newer accounts).
- Large source outputs are uploaded as workflow artifacts. Git stores only
  manifests, hashes, source, logs, and analysis so the PR remains reviewable.

## Reproduce

```bash
python -m pip install -r requirements.txt
python tools/discover_top.py --competition google-verifiable-quantum-circuit-compilation --limit 10
python tools/download_top10.py --manifest materials/top10.json
python tools/analyze_materials.py --root materials
```

Run the complete download from GitHub Actions with **Run workflow** on
`.github/workflows/download-top10.yml`.

## Integrity policy

Every downloaded file is recorded with its byte length and SHA-256. Submission
assembly is hash-driven: a candidate component is accepted only when its digest
matches the selected provenance record. The packager refuses path traversal,
duplicate archive members, missing tasks, and incomplete chemistry loader
numbering.
