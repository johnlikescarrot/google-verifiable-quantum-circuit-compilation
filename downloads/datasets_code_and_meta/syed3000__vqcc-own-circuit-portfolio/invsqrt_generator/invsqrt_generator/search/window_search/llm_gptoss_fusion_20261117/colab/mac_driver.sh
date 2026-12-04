#!/bin/bash
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# Mac side (ULTRA identity only; light: one waiting network client): keep the keepalive exec attached, re-attaching
# if the client drops, until the VM writes /content/ALL_DONE (or /content/STOP); then download the results.
# It does NOT stop the session: the stop is done by hand (watchdog.sh is the safety net for the units cap).
U=/Users/asad.ali/Quantum-Kaggle/tools/colab_ultra.sh
D=/Users/asad.ali/Quantum-Kaggle/research/llm_gptoss_fusion_20261117
S=${S:-gptoss}
cd $D || exit 1
for attempt in $(seq 1 60); do
  echo "$(date '+%F %T %Z') keepalive attempt $attempt" >> logs/driver.txt
  $U exec -s $S --timeout 14400 -f colab/keepalive.py >> logs/keepalive.txt 2>&1
  echo "$(date '+%F %T %Z') keepalive exited rc=$?" >> logs/driver.txt
  rm -f logs/ALL_DONE logs/STOP
  $U download -s $S /content/ALL_DONE logs/ALL_DONE >> logs/driver.txt 2>&1
  $U download -s $S /content/STOP logs/STOP >> logs/driver.txt 2>&1
  if [ -f logs/ALL_DONE ] || [ -f logs/STOP ]; then break; fi
  [ -f logs/WATCHDOG_STOPPED ] && break
  sleep 20
done
if [ -f logs/ALL_DONE ]; then
  echo "$(date '+%F %T %Z') ALL_DONE seen: downloading results" >> logs/driver.txt
  $U download -s $S /content/pipeline.log logs/pipeline.log >> logs/driver.txt 2>&1
  $U download -s $S /content/loop_final.tgz results/loop_final.tgz >> logs/driver.txt 2>&1
  ls -la results/loop_final.tgz >> logs/driver.txt 2>&1
fi
echo "$(date '+%F %T %Z') DRIVER_DONE" >> logs/driver.txt
