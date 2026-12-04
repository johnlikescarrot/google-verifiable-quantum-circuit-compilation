#!/usr/bin/env bash
# Build the dqi and invsqrt circuits from vendored, Apache-2.0 generator sources, then apply the
# QV-DQI-1 inverse pass. No public .kmb/.kmx file is read: everything is generated.
#
# Both upstream build scripts match the hash of the competition's own kickmix.so and verifier
# files before building, so the vendored copies are checked against the real host files.
#
# Usage:  bash scripts/build_circuits.sh [OUT_DIR]        (default: work/cand/sc)
# Requires: CPython 3.13 with numpy on PATH as `python3.13` (override with PY=...).
set -euo pipefail

HERE="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${1:-$HERE/work/cand/sc}"
COMP="$HERE/work/comp"
PY="${PY:-python3.13}"
mkdir -p "$OUT"

if [ ! -d "$COMP/verifiers" ]; then
  echo "competition data missing; run scripts/fetch_competition_data.sh first" >&2
  exit 1
fi

# The reference build scripts insist on CPython 3.13 (the pinned sources check version_info).
"$PY" -c 'import sys; assert sys.version_info[:2]==(3,13) and __debug__, "need CPython 3.13, no -O"' \
  || { echo "PY=$PY is not CPython 3.13 without optimisation" >&2; exit 1; }

echo "=== dqi: Syed Asad Ali v12 generator (unchanged) + QV-DQI-1 inverse pass"
ENGINE_DIR="$COMP/kickmix" VERIFIERS_DIR="$COMP/verifiers" PY="$PY" \
  bash "$HERE/vendor/qvcc-voodoo/build/build_dqi.sh" "$OUT" \
       "$HERE/vendor/qvcc-voodoo/releases/2026-11-19-qv-dqi-1.json"

echo "=== invsqrt: Syed Asad Ali v12 generator (unchanged)"
WORK="$OUT/work_invsqrt" PY="$PY" bash "$HERE/vendor/syed-asad-ali-v12/build.sh" \
  "$COMP/kickmix" "$COMP/verifiers" "$OUT" <<<"" || {
    # invsqrt_source.zip is vendored as a zip, not unpacked; unpack and run from there.
    TMP="$(mktemp -d)"
    unzip -q "$HERE/vendor/syed-asad-ali-v12/invsqrt_source.zip" -d "$TMP"
    WORK="$OUT/work_invsqrt" PY="$PY" bash "$TMP/invsqrt_source/build.sh" \
      "$COMP/kickmix" "$COMP/verifiers" "$OUT"
    rm -rf "$TMP"
  }

echo "=== built:"
ls -la "$OUT"/*.kmb 2>/dev/null
sha256sum "$OUT"/*.kmb 2>/dev/null
