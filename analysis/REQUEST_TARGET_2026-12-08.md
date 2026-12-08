# Requested score objective — 2026-12-08

The current run target is **35.60678**, as specified in the task. This is an
operator-provided objective, **not an independently verified Kaggle leaderboard
score**. Historical repository notes dated 2026-12-07 report a leader at 35.49916
and a best completed account submission of 33.62520 (Kaggle ref 59500120). Those
older numbers are retained in historical reports and must not be mistaken for a
current leaderboard poll.

## Evidence available before a new run

- The top-10 download/analysis, candidate build and official multi-salt verification
  workflows are already implemented. The checked-in analysis reports 10 public
  entries and a highest claimed score of 33.62521.
- The best recorded account result is 33.62520, not a record-breaking score.
- A local multi-salt verifier score is not a Kaggle public or private score. The
  exact archive must be uploaded and reach Kaggle `COMPLETE` before reporting its
  score.
- Public entries' reusable artifacts are already reported as heavily deduplicated:
  one `invsqrt`, one `dqi`, and two `dfthcsos` families. Repackaging those alone is
  not evidence of a score improvement; structural circuit changes need verifier
  evidence.

## Current configuration change

Operational target defaults in the score-gap report, submission-quota threshold,
workflow inputs, and README now use 35.60678. Historical analyses remain dated and
unchanged for traceability. This change does not claim that a better `submission.zip`
exists or has been submitted. The repository's Actions workflows must produce a
new archive, verify it on all configured salts, and provide a completed Kaggle
submission record before any score claim.

## Credential hygiene

Kaggle API credentials should be held only in the repository's Actions secret
store. Any token pasted into chat or another non-secret channel should be revoked
and replaced before the next authenticated run.
