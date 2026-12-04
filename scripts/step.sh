#!/usr/bin/env bash
# Exactly one command for the CI runner to execute. Edit this file, then push (see
# scripts/ci_run.py); the push triggers the run.  Keep it short: the real work belongs in
# scripts/ or workflows/, which this file may call.
#
# The runner runs from the repository root with the competition data NOT pre-fetched, so this
# step must fetch it itself (scripts/fetch_competition_data.sh) when needed.
set -uo pipefail

echo "=== step.sh $(date -u +%FT%TZ) ==="
python3 -m pip install --quiet numpy scipy 2>&1 | tail -2
bash scripts/fetch_competition_data.sh 2>&1 | tail -5
echo "=== python $(python3 -V) ==="
