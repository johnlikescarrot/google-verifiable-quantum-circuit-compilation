#!/usr/bin/env bash
# Runs scripts/step.sh on a GitHub Actions runner and commits everything back to the branch.
# Actions logs and artifacts are NOT reachable from the dev sandbox, so the runner's only channel
# is `git push`; whatever a run produces must land in a committed file to be observable.
set -uo pipefail

git config user.name "arena-agent"
git config user.email "arena-agent@users.noreply.github.com"

# Free disk: the hosted runner has ~70 GB; these are the big consumers.
if [ -n "${CI_DISK_CLEAN:-}" ]; then
  sudo rm -rf /usr/share/dotnet /opt/ghc /usr/local/lib/android /opt/hostedtoolcache/CodeQL 2>/dev/null || true
  df -h /
fi

bash scripts/step.sh 2>&1 | tee "work/ci_log.txt" || echo "STEP_EXIT=$?" >> work/ci_log.txt
mkdir -p work
echo "STEP_EXIT_CODE=${PIPESTATUS[0]:-0}" >> work/ci_log.txt

git add -A
git commit -m "ci: results $(date -u +%FT%TZ) [skip ci]" || echo "nothing to commit"
git pull --rebase --autostash origin "${GITHUB_REF_NAME}" || true
git push origin "HEAD:${GITHUB_REF_NAME}" || echo "push failed"
