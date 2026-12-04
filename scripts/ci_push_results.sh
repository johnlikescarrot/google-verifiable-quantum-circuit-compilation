#!/usr/bin/env bash
# Commit all changes and push back to the current PR branch (with rebase-retry).
set -euo pipefail
BRANCH="${BRANCH:?branch required}"
MSG="${COMMIT_MSG:-ci: sync results}"
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
git add -A
if git diff --cached --quiet; then
  echo "Nothing to commit."
  exit 0
fi
git commit -m "$MSG [skip ci]"
for i in 1 2 3 4 5; do
  if git pull --rebase origin "$BRANCH" && git push origin "HEAD:$BRANCH"; then
    echo "Pushed."
    exit 0
  fi
  echo "Retry $i..."
  sleep 5
done
echo "Push failed after retries." >&2
exit 1
