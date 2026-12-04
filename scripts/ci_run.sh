#!/usr/bin/env bash
# Runs scripts/step.sh on a GitHub Actions runner and commits results back to the branch.
set -uo pipefail
git config user.name "arena-agent"
git config user.email "arena-agent@users.noreply.github.com"
mkdir -p research/ci
bash scripts/step.sh
rc=$?
echo "STEP_EXIT_CODE=$rc" >> research/ci/last_log.txt
git add -A
git commit -m "ci: results $(date -u +%FT%TZ) rc=$rc" || echo "nothing to commit"
git pull --rebase --autostash origin "${GITHUB_REF_NAME}" || true
git push origin "HEAD:${GITHUB_REF_NAME}" || echo "push failed"
exit 0
