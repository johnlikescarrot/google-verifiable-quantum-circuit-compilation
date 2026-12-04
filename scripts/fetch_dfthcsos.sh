#!/usr/bin/env bash
# Fetch a complete dfthcsos submission (angle_k_* circuits + submission.npz) at run time from the
# public Apache-2.0 repository that publishes it, rather than committing the circuit files here
# (competition rule B.4.b restricts redistribution of competition data and circuit assets).
#
# Source: Inzainos/quantum-circuit-compilation, submission/final_submission.zip.
# That archive's dfthcsos leg is weak (its own CHANGELOG records a verified Kaggle score of
# 5.00379 overall), so it is a *placeholder* for the third task, not a competitive member.
#
# Usage: bash scripts/fetch_dfthcsos.sh DEST_DIR
set -euo pipefail

DEST="${1:-work/cand/inzainos}"
REPO="${DFTHC_SOURCE_REPO:-Inzainos/quantum-circuit-compilation}"
ZIP_PATH="${DFTHC_SOURCE_ZIP:-submission/final_submission.zip}"

if [ -d "$DEST/dfthcsos" ]; then
  echo "dfthcsos already present in $DEST"
  exit 0
fi

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
git clone --quiet --depth 1 --filter=blob:none --sparse "https://github.com/$REPO" "$TMP/repo"
git -C "$TMP/repo" sparse-checkout set "$(dirname "$ZIP_PATH")"
mkdir -p "$DEST"
unzip -q -o "$TMP/repo/$ZIP_PATH" 'dfthcsos/*' -d "$DEST"
ls -la "$DEST/dfthcsos" | head
du -sh "$DEST/dfthcsos"
