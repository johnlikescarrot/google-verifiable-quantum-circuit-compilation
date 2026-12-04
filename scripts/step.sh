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
echo "=== fetch competition data"
bash scripts/fetch_competition_data.sh || { echo "FETCH FAILED"; exit 1; }
echo "=== build circuits from source"
bash scripts/build_circuits.sh work/cand/sc
echo "=== verify the built circuits"
python3 scripts/score_submission.py work/cand/sc --tasks invsqrt dqi --salt '' \
        --json-out "$LOGDIR/built_scores.json" || echo "SCORE rc=$?"
echo "=== analyse every reference-submission member we can (bronze sanity)"
python3 scripts/analyze_circuit.py work/comp/sample_submission/invsqrt.kmb 2>&1 | head -3
echo "=== done $(date -u +%FT%TZ)"
# run token: 1796401715
