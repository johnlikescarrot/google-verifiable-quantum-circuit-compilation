"""Shared constants and configuration for google-verifiable-quantum-circuit-compilation."""

COMPETITION_SLUG = "google-verifiable-quantum-circuit-compilation"
COMPETITION_ID = 161954

REF_COST = {
    "invsqrt": 2076774.233715282,
    "dqi": 24439463583672.93,
    "dfthcsos": 3355599588.3155365,
}

# Historical public leaderboard observation retained only for comparison; it is
# not a score for an archive built or submitted by this branch.
OBSERVED_PUBLIC_RECORD_GM_SCORE = 35.60678
# User-requested strict threshold: a record attempt must score above 35.66331.
TARGET_GM_SCORE = 35.66331
REQUESTED_TARGET_GM_SCORE = TARGET_GM_SCORE
PRIOR_TARGET_GM_SCORE = 35.49916
RECORD_GM_SCORE = TARGET_GM_SCORE
MAX_DAILY_SUBMISSIONS = 5
MAX_GIT_FILE_BYTES = 95 * 1024 * 1024
MIN_SUBMISSION_DELTA = 0.005

__all__ = [
    "COMPETITION_SLUG",
    "COMPETITION_ID",
    "REF_COST",
    "OBSERVED_PUBLIC_RECORD_GM_SCORE",
    "TARGET_GM_SCORE",
    "REQUESTED_TARGET_GM_SCORE",
    "PRIOR_TARGET_GM_SCORE",
    "RECORD_GM_SCORE",
    "MAX_DAILY_SUBMISSIONS",
    "MAX_GIT_FILE_BYTES",
    "MIN_SUBMISSION_DELTA",
]
