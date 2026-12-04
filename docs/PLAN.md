# VQCC top-10 collection, analysis, and submission plan

Branch: `arena/c88cc7b4-google-verifiable-quantum-circ`
Target: build and submit a verified `submission.zip` with public score > 35.26648.
Constraint: keep all progress synchronized to the same open PR; never merge it.

## Current status

- Repository started from an empty README.
- Added a GitHub Actions pipeline that can probe Kaggle credentials, collect the
  score-sorted top 10 public code entries, analyze collected materials, build a
  candidate, verify it, and submit only after an explicit confirmation gate.
- The collector is fail-closed: it does not substitute an unverified fallback
  top-10 list. It requires repository Actions secrets `KAGGLE_USERNAME` and
  `KAGGLE_KEY`, or `KAGGLE_API_TOKEN`.
- Large Kaggle downloads and circuit binaries are kept as Actions artifacts, not
  committed to Git. Small reports are synchronized back to the PR branch.

## Evidence rules

1. Top-10 ranking must come from authenticated Kaggle `scoreDescending` listing.
2. Every downloaded notebook/output/log/input must have a SHA-256 receipt.
3. No score is claimed unless produced by the official verifier or Kaggle.
4. A candidate is submitted only after the exact ZIP bytes pass verification.
5. The PR is updated continuously; it is never merged by this workflow.

## Blockers to watch

- Kaggle credentials are not visible to the local GitHub token. The first
  Actions probe records whether the repository secrets are present.
- If secrets are missing, add them in GitHub repository Settings -> Secrets and
  variables -> Actions. Do not paste credentials into chat or commits.
