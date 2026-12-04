#!/bin/bash
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# Mac side (ULTRA identity only; light: one waiting network client): keep the keepalive4 exec attached, re-attaching if
# the client drops, until the VM has /content/ALL_DONE4, /content/STOP or /content/s4/FAILED. Never stops the session
# (the stop is done by hand after the downloads are verified).
U=/Users/asad.ali/Quantum-Kaggle/tools/colab_ultra.sh
D=/Users/asad.ali/Quantum-Kaggle/research/llm_scaleup_fusion_20261116
S=${S:-fus4cpu}
cd $D || exit 1
mkdir -p logs/s4
for attempt in $(seq 1 30); do
  echo "$(date '+%F %T %Z') keepalive4 attempt $attempt" >> logs/s4/driver.txt
  $U exec -s $S --timeout 14400 -f colab/s4/keepalive4.py >> logs/s4/keepalive4.txt 2>&1
  echo "$(date '+%F %T %Z') keepalive4 exited rc=$?" >> logs/s4/driver.txt
  rm -f logs/s4/ALL_DONE4 logs/s4/STOP logs/s4/FAILED
  $U download -s $S /content/ALL_DONE4 logs/s4/ALL_DONE4 >> logs/s4/driver.txt 2>&1
  $U download -s $S /content/STOP logs/s4/STOP >> logs/s4/driver.txt 2>&1
  $U download -s $S /content/s4/FAILED logs/s4/FAILED >> logs/s4/driver.txt 2>&1
  if [ -f logs/s4/ALL_DONE4 ] || [ -f logs/s4/STOP ] || [ -f logs/s4/FAILED ]; then break; fi
  sleep 20
done
echo "$(date '+%F %T %Z') DRIVER4_END $(ls logs/s4/ALL_DONE4 logs/s4/STOP logs/s4/FAILED 2>/dev/null | tr '\n' ' ')" >> logs/s4/driver.txt
