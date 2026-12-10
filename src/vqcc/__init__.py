"""Shared constants and configuration for google-verifiable-quantum-circuit-compilation."""

COMPETITION_SLUG = "google-verifiable-quantum-circuit-compilation"
COMPETITION_ID = 161954

REF_COST = {
    "invsqrt": 2076774.233715282,
    "dqi": 24439463583672.93,
    "dfthcsos": 3355599588.3155365,
}

# User-specified acceptance threshold for this session (strictly greater).
# The older 35.60678 leaderboard observation remains historical evidence only.
TARGET_GM_SCORE = 35.66331
OBSERVED_PUBLIC_RECORD_GM_SCORE = 35.60678
# Historical #1 mark that the earlier 33.62502 archive was measured against.
PRIOR_TARGET_GM_SCORE = 35.49916
# Alias used by record-oriented callers; keep it equal to the active threshold.
RECORD_GM_SCORE = TARGET_GM_SCORE
# Compatibility alias for workflows that name the requested target explicitly.
REQUESTED_TARGET_GM_SCORE = TARGET_GM_SCORE
MAX_DAILY_SUBMISSIONS = 5
MAX_GIT_FILE_BYTES = 95 * 1024 * 1024
MIN_SUBMISSION_DELTA = 0.005

__all__ = [
    "COMPETITION_SLUG",
    "COMPETITION_ID",
    "REF_COST",
    "TARGET_GM_SCORE",
    "OBSERVED_PUBLIC_RECORD_GM_SCORE",
    "PRIOR_TARGET_GM_SCORE",
    "RECORD_GM_SCORE",
    "REQUESTED_TARGET_GM_SCORE",
    "MAX_DAILY_SUBMISSIONS",
    "MAX_GIT_FILE_BYTES",
    "MIN_SUBMISSION_DELTA",
]
