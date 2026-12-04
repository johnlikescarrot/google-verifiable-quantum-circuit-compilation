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

# The mirror keeps these large files xz-compressed; the verifiers want them raw. Do this with an
# explicit loop and fail loudly: a silent skip here costs an hour of rebuilds before the score step
# dies on a missing 128 MB FCIDUMP.
need_raw() {
  local xz="$1" raw="${1%.xz}"
  if [ -f "$raw" ]; then return 0; fi
  if [ ! -f "$xz" ]; then
    echo "MISSING: neither $raw nor $xz exists" >&2
    return 1
  fi
  echo "decompressing $(basename "$xz")"
  if command -v xz >/dev/null 2>&1; then
    xz -dk "$xz"
  else
    python3 - "$xz" "$raw" <<'PYEOF'
import lzma, shutil, sys
with lzma.open(sys.argv[1], 'rb') as src, open(sys.argv[2], 'wb') as dst:
    shutil.copyfileobj(src, dst, 1 << 24)
PYEOF
  fi
  [ -f "$raw" ] || { echo "FAILED to produce $raw" >&2; return 1; }
}

need_raw "$DEST/sample_submission/dqi.kmb.xz" || exit 1
# dfthcsos.scoreinfra.reference.check_fcidump checks this file's size and sha256 before reading it.
need_raw "$DEST/verifiers/dfthcsos/FeMoCo76o113e.fcidump.xz" || exit 1

echo "--- fetched:"
ls -la "$DEST"
du -sh "$DEST"/* 2>/dev/null
