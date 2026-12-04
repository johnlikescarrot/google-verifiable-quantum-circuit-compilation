#!/bin/bash
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# Colab VM, background: rebuild the qualified Q43 release from its proof-and-sources zip (reproduce.py, full
# source build + unchanged complete proof) so prove64.py can be re-run on spliced candidates. Writes
# /content/p64/READY when the reproduction passes, /content/p64/FAILED otherwise.
set -x
cd /content/p64
unzip -q -o /content/work/p64/vqcc_pro_package_20261113.zip -d pkgzip
unzip -q -o /content/work/p64/proof_and_sources.zip -d src
D=$(ls -d src/q43_metadata_s2_late_four_and_1465p25_proof_and_sources)
PY=$(command -v python3.13 || command -v python3)
[ -x /usr/bin/python3.13 ] || ln -sf "$PY" /usr/bin/python3.13
$PY -c "import numpy; print('numpy', numpy.__version__)"
t0=$(date +%s)
if $PY -B $D/reproduce.py --package /content/p64/pkgzip/pkg --workspace /content/p64/ws > /content/p64/reproduce.log 2>&1; then
  echo "reproduce PASS secs=$(( $(date +%s) - t0 ))"; touch /content/p64/READY
else
  echo "reproduce FAIL rc=$? secs=$(( $(date +%s) - t0 ))"; tail -40 /content/p64/reproduce.log; touch /content/p64/FAILED
fi
