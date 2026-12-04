#!/bin/bash
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# Mac (ULTRA identity): every 3 min download status.json + NEW_VALID (+ gate/run markers) beside the keepalive;
# EXIT when a new valid line appears, a gate marker appears, the run ends, or ALL_DONE (so the agent is woken).
U=/Users/asad.ali/Quantum-Kaggle/tools/colab_ultra.sh
D=/Users/asad.ali/Quantum-Kaggle/research/llm_scaleup_fusion_20261116
S=${S:-fusq38}
cd $D || exit 1
mkdir -p results/live
n0=$(wc -l < results/live/NEW_VALID 2>/dev/null || echo 0)
g0=$(ls results/live/GATE_* 2>/dev/null | wc -l)
while true; do
  $U download -s $S /content/out/run/status.json results/live/status.json > /dev/null 2>&1
  $U download -s $S /content/out/run/NEW_VALID results/live/NEW_VALID > /dev/null 2>&1
  for f in GATE_PASS GATE_FAIL RUN_DONE; do $U download -s $S /content/out/run/$f results/live/$f > /dev/null 2>&1; done
  $U download -s $S /content/ALL_DONE results/live/ALL_DONE > /dev/null 2>&1
  n1=$(wc -l < results/live/NEW_VALID 2>/dev/null || echo 0)
  g1=$(ls results/live/GATE_* 2>/dev/null | wc -l)
  echo "$(date '+%T') $(cut -c1-300 results/live/status.json 2>/dev/null)" >> logs/poll.txt
  if [ "$n1" -gt "$n0" ]; then echo "NEW_VALID $n0 -> $n1"; tail -n $((n1-n0)) results/live/NEW_VALID; exit 0; fi
  if [ "$g1" -gt "$g0" ]; then echo "GATE marker"; ls results/live/GATE_*; exit 0; fi
  if [ -f results/live/RUN_DONE ] || [ -f results/live/ALL_DONE ]; then echo "RUN_DONE/ALL_DONE"; exit 0; fi
  sleep 180
done
