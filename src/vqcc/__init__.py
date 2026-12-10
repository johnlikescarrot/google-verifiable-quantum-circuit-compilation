"""Shared constants and configuration for google-verifiable-quantum-circuit-compilation."""

COMPETITION_SLUG = "google-verifiable-quantum-circuit-compilation"
COMPETITION_ID = 161954

REF_COST = {
    "invsqrt": 2076774.233715282,
    "dqi": 24439463583672.93,
    "dfthcsos": 3355599588.3155365,
}

# Latest public leaderboard record observed by the read-only Kaggle probe on 2026-12-08.
TARGET_GM_SCORE = 35.66331
# Historical #1 mark that the earlier 33.62502 archive was measured against.
PRIOR_TARGET_GM_SCORE = 35.49916
# Stretch record requested for this session: strictly above TARGET_GM_SCORE.
RECORD_GM_SCORE = 35.66331
# Alias kept separate so a dispatch can name the threshold explicitly; both point
# at the live public #1 observed 2026-12-10T03:16Z (Entangled Team, 35.66331).
REQUESTED_TARGET_GM_SCORE = 35.66331
MAX_DAILY_SUBMISSIONS = 5
MAX_GIT_FILE_BYTES = 95 * 1024 * 1024
MIN_SUBMISSION_DELTA = 0.005

__all__ = [
    "COMPETITION_SLUG",
    "COMPETITION_ID",
    "REF_COST",
    "TARGET_GM_SCORE",
    "PRIOR_TARGET_GM_SCORE",
    "RECORD_GM_SCORE",
    "REQUESTED_TARGET_GM_SCORE",
    "MAX_DAILY_SUBMISSIONS",
    "MAX_GIT_FILE_BYTES",
    "MIN_SUBMISSION_DELTA",
]
