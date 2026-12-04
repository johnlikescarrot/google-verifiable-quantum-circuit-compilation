#!/bin/bash
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# Mac side (ULTRA identity only): keep one exec client attached (keepalive.py) until the VM writes
# /content/ALL_DONE, re-attaching if the client drops; then download results, STOP the session at once, record
# usage. A manual /content/STOP ends the keepalive without stopping the session (stop by hand then).
U=/Users/asad.ali/Quantum-Kaggle/tools/colab_ultra.sh
D=/Users/asad.ali/Quantum-Kaggle/research/llm_scaleup_fusion_20261116
S=${S:-fusq38}
cd $D || exit 1
for attempt in $(seq 1 60); do
  echo "$(date '+%F %T %Z') keepalive attempt $attempt" >> logs/driver.txt
  $U exec -s $S --timeout 36000 -f colab/keepalive.py >> logs/keepalive.txt 2>&1
  echo "$(date '+%F %T %Z') keepalive exited rc=$?" >> logs/driver.txt
  rm -f logs/ALL_DONE logs/STOP
  $U download -s $S /content/ALL_DONE logs/ALL_DONE >> logs/driver.txt 2>&1
  $U download -s $S /content/STOP logs/STOP >> logs/driver.txt 2>&1
  if [ -f logs/ALL_DONE ] || [ -f logs/STOP ]; then break; fi
  sleep 20
done
if [ -f logs/ALL_DONE ]; then
  echo "$(date '+%F %T %Z') ALL_DONE seen: downloading results, then STOPPING session $S" >> logs/driver.txt
  $U download -s $S /content/pipeline.log logs/pipeline.log >> logs/driver.txt 2>&1
  $U download -s $S /content/run_final.tgz results/run_final.tgz >> logs/driver.txt 2>&1
  $U download -s $S /content/run_raw.tgz results/run_raw.tgz >> logs/driver.txt 2>&1
  $U stop -s $S >> logs/driver.txt 2>&1
  echo "$(date '+%F %T %Z') stop returned rc=$?" >> logs/driver.txt
  $U usage >> logs/driver.txt 2>&1
  $U sessions >> logs/driver.txt 2>&1
  echo "$(date '+%F %T %Z') DRIVER_DONE" >> logs/driver.txt
fi
