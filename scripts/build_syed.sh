#!/usr/bin/env bash
# Rebuild Syed Asad Ali's v12 portfolio (invsqrt Q46, dqi Q889, dfthcsos 15 loaders)
# from the mirror generators, using the exact competition kickmix.so + CPython 3.13.
set -uo pipefail
WORK="${WORK:-/tmp/vqcc}"
COMP_DATA="$WORK/cdata/google-verifiable-quantum-circuit-compilation"
ENGINE="$COMP_DATA/kickmix"
VER="$COMP_DATA/verifiers"
GEN="$WORK/cdata/generators"
OUT="$WORK/built/syed"
LOGS="$WORK/build_logs"
mkdir -p "$OUT" "$LOGS"
export PY=python3
export WORK

echo "=== python ==="; python3 --version
echo "=== kickmix hash ==="; sha256sum "$ENGINE/kickmix.so"

build_task() {
  local task="$1"
  echo "===== BUILD $task ====="
  ( cd "$GEN/$task" && bash build.sh "$ENGINE" "$VER" "$OUT" ) > "$LOGS/$task.log" 2>&1
  local rc=$?
  echo "$task exit=$rc"
  tail -25 "$LOGS/$task.log"
  return $rc
}

build_task invsqrt
build_task dqi
build_task dfthcsos

echo "=== built files ==="
ls -la "$OUT" "$OUT/dfthcsos" 2>/dev/null
echo "=== hashes ==="
find "$OUT" -type f -name "*.kmb" -o -type f -name "*.npz" 2>/dev/null | while read f; do sha256sum "$f"; done
echo "BUILD_SYED_DONE"
