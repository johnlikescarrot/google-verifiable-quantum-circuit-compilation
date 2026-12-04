#!/usr/bin/env bash
# Exactly one command for the CI runner. Edit this file, then push; the push triggers the run.
# Everything this step produces that must survive MUST be written under a tracked path
# (research/ci/), because work/ is git-ignored and Actions logs/artifacts are unreachable here.
set -uo pipefail

LOGDIR=research/ci
mkdir -p "$LOGDIR"
LOG="$LOGDIR/last_log.txt"
: > "$LOG"
exec > >(tee -a "$LOG") 2>&1

echo "=== step.sh $(date -u +%FT%TZ) on $(uname -m), $(nproc) cpu ==="
python3 -V
free -g | head -2

python3 -m pip install --quiet numpy scipy 2>&1 | tail -2

echo "=== fetch competition data"
bash scripts/fetch_competition_data.sh || { echo "FETCH FAILED"; exit 1; }

echo "=== build circuits from source"
bash scripts/build_circuits.sh work/cand/sc

echo "=== verify built circuits (official verifiers, competition kickmix)"
python3 scripts/score_submission.py work/cand/sc --tasks dqi --salt '' \
        --json-out "$LOGDIR/built_scores.json" || echo "SCORE FAILED rc=$?"

echo "=== done $(date -u +%FT%TZ)"
