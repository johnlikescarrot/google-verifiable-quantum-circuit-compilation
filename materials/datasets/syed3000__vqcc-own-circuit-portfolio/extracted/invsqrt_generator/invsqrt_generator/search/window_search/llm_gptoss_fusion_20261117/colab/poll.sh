#!/bin/bash
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# Mac (ULTRA identity, light): every 3 min download status/valid markers beside the keepalive; EXIT (to wake the
# agent) on a new valid line (NEW_VALID or CONTROL_VALID), on RUN_DONE/ALL_DONE, or after $1 minutes (default 30).
U=/Users/asad.ali/Quantum-Kaggle/tools/colab_ultra.sh
D=/Users/asad.ali/Quantum-Kaggle/research/llm_gptoss_fusion_20261117
S=${S:-gptoss}; MAXM=${1:-30}
cd $D || exit 1
mkdir -p results/live
n0=$(cat results/live/NEW_VALID results/live/CONTROL_VALID 2>/dev/null | wc -l)
t0=$(date +%s)
while true; do
  for f in status.json NEW_VALID CONTROL_VALID RUN_DONE; do $U download -s $S /content/out/loop/$f results/live/$f > /dev/null 2>&1; done
  $U download -s $S /content/ALL_DONE results/live/ALL_DONE > /dev/null 2>&1
  n1=$(cat results/live/NEW_VALID results/live/CONTROL_VALID 2>/dev/null | wc -l)
  echo "$(date '+%T') $(tr -d '\n' < results/live/status.json 2>/dev/null | cut -c1-500)" >> logs/poll.txt
  if [ "$n1" -gt "$n0" ]; then echo "VALID lines $n0 -> $n1"; cat results/live/NEW_VALID results/live/CONTROL_VALID 2>/dev/null; exit 0; fi
  if [ -f results/live/RUN_DONE ] || [ -f results/live/ALL_DONE ]; then echo "RUN_DONE/ALL_DONE"; exit 0; fi
  if [ $(( $(date +%s) - t0 )) -ge $(( MAXM * 60 )) ]; then echo "timer $MAXM min"; tr -d '\n' < results/live/status.json | cut -c1-1500; exit 0; fi
  sleep 180
done
