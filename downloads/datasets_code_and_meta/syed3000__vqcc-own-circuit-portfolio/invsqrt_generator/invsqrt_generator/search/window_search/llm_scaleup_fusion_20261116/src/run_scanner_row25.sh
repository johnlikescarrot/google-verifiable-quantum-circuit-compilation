#!/bin/bash
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# Mac, one worker, nice 10: rerun the rewrite scanner families (a-f) on the row25 Q43 circuit so harvested windows can skip scanner-covered sites.
B=/Users/asad.ali/Quantum-Kaggle/research/llm_scaleup_fusion_20261116
PY="/usr/bin/arch -arm64 /Users/asad.ali/Quantum-Kaggle/.venv/bin/python"
K=$B/circuit/row25.kmx
cd $B/src
for s in famf linprod relmerge2 groupmerge; do
  echo "$(date '+%F %T') start $s"
  /usr/bin/time -l nice -n 10 $PY $s.py $K 43 22 3133452 $B/results/scanner_row25_$s.json > $B/logs/scanner_row25_$s.log 2>&1
  echo "$(date '+%F %T') end $s rc=$?"
done
