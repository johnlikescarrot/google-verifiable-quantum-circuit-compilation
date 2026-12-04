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

echo "=== 1. build invsqrt + dqi from vendored sources"
bash scripts/build_circuits.sh work/cand/sc || echo "BUILD rc=$?"
ls -la work/cand/sc/*.kmb; sha256sum work/cand/sc/*.kmb

echo "=== 2. fetch a dfthcsos leg (public Apache-2.0 source; placeholder, weak)"
bash scripts/fetch_dfthcsos.sh work/cand/df || echo "DFTHC FETCH rc=$?"

echo "=== 3. verify the two built circuits at the official sizes"
python3 scripts/score_submission.py work/cand/sc --tasks invsqrt dqi --salt '' \
        --json-out "$LOGDIR/built_scores.json" || echo "SCORE rc=$?"

echo "=== 4. assemble the complete archive from the built members"
mkdir -p work/final research/ci/archive
cp work/cand/sc/invsqrt.kmb work/cand/sc/dqi.kmb work/final/
cp -r work/cand/df/dfthcsos work/final/dfthcsos
python3 scripts/make_submission.py research/ci/archive/submission.zip --from-dir work/final --check \
        --report "$LOGDIR/archive_manifest.json" || echo "PACK rc=$?"

echo "=== 5. score the assembled archive end to end"
python3 scripts/score_submission.py research/ci/archive/submission.zip --salt '' \
        --json-out "$LOGDIR/archive_scores.json" || echo "SCORE2 rc=$?"

echo "=== done $(date -u +%FT%TZ)"
# token 1796407480
# token 1796408705
