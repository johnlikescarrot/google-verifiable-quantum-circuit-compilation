#!/usr/bin/env bash
# Exactly one command for the CI runner. Edit this file, then push; the push triggers the run.
# Everything that must survive goes under research/ci/ (work/ is git-ignored and Actions
# logs/artifacts are unreachable from the dev sandbox).
set -uo pipefail
LOGDIR=research/ci; mkdir -p "$LOGDIR"; LOG="$LOGDIR/last_log.txt"; : > "$LOG"
exec > >(tee -a "$LOG") 2>&1
echo "=== step.sh $(date -u +%FT%TZ) on $(uname -m), $(nproc) cpu ==="
python3 -V; free -g | head -2
python3 -m pip install --quiet numpy scipy 2>&1 | tail -2
bash scripts/fetch_competition_data.sh || { echo "FETCH FAILED"; exit 1; }

echo "=== assemble the candidate archive from the build outputs"
bash scripts/build_circuits.sh work/cand/sc || echo "BUILD rc=$?"

echo "=== score the built circuits"
python3 scripts/score_submission.py work/cand/sc --tasks invsqrt dqi --salt '' \
        --json-out "$LOGDIR/built_scores.json" || echo "SCORE rc=$?"

echo "=== package + self-check"
mkdir -p research/ci/archive
python3 scripts/make_submission.py research/ci/archive/submission.zip \
        --from-dir work/cand/inzainos --check \
        --report "$LOGDIR/archive_manifest.json" || echo "PACK rc=$?"

echo "=== score the SELF-BUILT archive (the deliverable), dqi only here (invsqrt is 8 min)"
python3 scripts/score_submission.py research/ci/archive/submission.zip --tasks dqi --salt '' \
        --json-out "$LOGDIR/archive_scores.json" || echo "SCORE2 rc=$?"

echo "=== done $(date -u +%FT%TZ)"
