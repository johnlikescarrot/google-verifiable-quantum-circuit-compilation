#!/usr/bin/env bash
# Fetch the Kaggle competition data (verifiers/, kickmix/, sample_submission/) from a
# public GitHub mirror, because the dev sandbox cannot reach kaggle.com.
#
# Competition rules (B.4.b) restrict redistribution of competition data, so it is NOT committed.
# It is fetched at run time into work/comp/ which is git-ignored.
#
# Source: maxoubvd/google-quantum-ai mirrors the 161954 competition dataset verbatim
# (Apache-2.0 per the dataset metadata). A second mirror (Inzainos/quantum-circuit-compilation)
# is kept as a fallback.
set -euo pipefail

DEST="${1:-work/comp}"
MIRROR_REPO="${MIRROR_REPO:-maxoubvd/google-quantum-ai}"
MIRROR_PATH="google-verifiable-quantum-circuit-compilation"

mkdir -p "$DEST"
if [ -d "$DEST/verifiers" ] && [ -d "$DEST/kickmix" ] && [ -d "$DEST/sample_submission" ]; then
  echo "already present in $DEST"
  exit 0
fi

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

echo "cloning $MIRROR_REPO (depth 1, blob-filtered)..."
git clone --quiet --depth 1 --filter=blob:none --sparse "https://github.com/$MIRROR_REPO" "$TMP/repo"
git -C "$TMP/repo" sparse-checkout set "$MIRROR_PATH"

cp -r "$TMP/repo/$MIRROR_PATH"/{verifiers,kickmix,sample_submission} "$DEST"/ 2>/dev/null || true
# The host's PDF is a 1 MB doc; only grab it if it came along.
[ -f "$TMP/repo/$MIRROR_PATH/verifiable_circuit_compilation.pdf" ] && \
  cp "$TMP/repo/$MIRROR_PATH/verifiable_circuit_compilation.pdf" "$DEST"/ || true

# The mirror keeps two large files xz-compressed; the verifiers want them raw.
if [ -f "$DEST/sample_submission/dqi.kmb.xz" ] && [ ! -f "$DEST/sample_submission/dqi.kmb" ]; then
  xz -dk "$DEST/sample_submission/dqi.kmb.xz"
fi
# dfthcsos.scoreinfra.reference.check_fcidump verifies this file's size and sha256 before reading it.
if [ -f "$DEST/verifiers/dfthcsos/FeMoCo76o113e.fcidump.xz" ] \
   && [ ! -f "$DEST/verifiers/dfthcsos/FeMoCo76o113e.fcidump" ]; then
  xz -dk "$DEST/verifiers/dfthcsos/FeMoCo76o113e.fcidump.xz"
fi

echo "--- fetched:"
ls -la "$DEST"
du -sh "$DEST"/* 2>/dev/null
