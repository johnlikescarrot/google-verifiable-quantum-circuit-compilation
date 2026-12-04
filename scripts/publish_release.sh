#!/usr/bin/env bash
# Attach a zip to the submission release, creating the release if needed.
set -uo pipefail
ZIP="${1:-/tmp/submission.zip}"
TAG="${TAG:-submission-v32.85306}"
NOTES="submission.zip, rebuilt from source (tonylica 32.85306 kit, Apache-2.0; all 18 members byte-identical). Official verifiers PASS: invsqrt 61,696.23 (33.66x), dqi 305,041,647,011.4 (80.12x), dfthcsos 255,214,794.21 (13.15x) -> geomean 32.85306. See reports/gen_verify.json."
if ! gh release view "$TAG" >/dev/null 2>&1; then
  gh release create "$TAG" --title "submission.zip - verified geomean 32.85306" --notes "$NOTES" || exit 1
fi
gh release upload "$TAG" "$ZIP" --clobber
