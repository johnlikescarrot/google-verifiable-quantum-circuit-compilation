"""Shared constants and configuration for google-verifiable-quantum-circuit-compilation."""

COMPETITION_SLUG = "google-verifiable-quantum-circuit-compilation"
COMPETITION_ID = 161954

REF_COST = {
    "invsqrt": 2076774.233715282,
    "dqi": 24439463583672.93,
    "dfthcsos": 3355599588.3155365,
}

# Current operator-specified score objective (2026-12-08). This is a target, not a
# verified leaderboard value; only a completed Kaggle result establishes a score.
TARGET_GM_SCORE = 35.60678
MAX_DAILY_SUBMISSIONS = 5
MAX_GIT_FILE_BYTES = 95 * 1024 * 1024
MIN_SUBMISSION_DELTA = 0.005

__all__ = [
    "COMPETITION_SLUG",
    "COMPETITION_ID",
    "REF_COST",
    "TARGET_GM_SCORE",
    "MAX_DAILY_SUBMISSIONS",
    "MAX_GIT_FILE_BYTES",
    "MIN_SUBMISSION_DELTA",
]
