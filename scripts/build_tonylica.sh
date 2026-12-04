#!/usr/bin/env bash
# Rebuild Tony Li's (Entangled Team, #1) 32.85306 portfolio via its own generate.py.
set -uo pipefail
WORK="${WORK:-/tmp/vqcc}"
TP="$WORK/cdata/third_party/tonylica-32-85306-task-generators"
OUT="$WORK/built/tonylica"
LOGS="$WORK/tonylica_logs"
mkdir -p "$LOGS"
rm -rf "$OUT"   # generate.py refuses an existing output dir
echo "=== tonylica dir ==="; ls "$TP"
echo "=== runtime ==="; ls "$TP/runtime" 2>/dev/null | head
cd "$TP"
python generate.py all --output "$OUT" > "$LOGS/tonylica.log" 2>&1
echo "tonylica exit=$?"
tail -30 "$LOGS/tonylica.log"
echo "=== built ==="; ls -la "$OUT" "$OUT/dfthcsos" 2>/dev/null
echo "BUILD_TONYLICA_DONE"
