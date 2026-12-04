#!/usr/bin/env bash
# Commit and push whatever the current job produced, so the branch always holds
# the latest state (progress is continuously synchronised into the same PR).
#
# Usage: bash scripts/ci_commit.sh "message"
set -uo pipefail

msg="${1:-ci: update $(date -u +%FT%TZ)}"

git config user.name  "vqcc-agent"
git config user.email "vqcc-agent@users.noreply.github.com"

# Stage tracked-file changes plus the small, useful reports.  Heavy artifacts
# (data/assets, data/comp, circuits) are git-ignored on purpose.
git add -A -- . \
  ':!data/assets' ':!data/comp' ':!data/work' ':!out' ':!submission.zip' \
  ':!*.kmb' ':!*.kmx' ':!*.npz' ':!*.so' 2>/dev/null || git add -A

if git diff --cached --quiet; then
  echo "nothing to commit"
  exit 0
fi

git commit -q -m "$msg"
for attempt in 1 2 3; do
  if git push -q origin "HEAD:${GITHUB_REF_NAME:-$(git rev-parse --abbrev-ref HEAD)}"; then
    echo "pushed: $msg"
    exit 0
  fi
  echo "push attempt $attempt failed; rebasing"
  git pull -q --rebase --autostash origin "${GITHUB_REF_NAME:-$(git rev-parse --abbrev-ref HEAD)}" || true
  sleep 3
done
echo "could not push" >&2
exit 1
