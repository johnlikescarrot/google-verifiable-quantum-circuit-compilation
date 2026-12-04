#!/bin/bash
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# Mac safety net for the 12-unit cap and the 15:50 PKT hard stop: at epoch $1 (default) ask the VM to stop
# generation (upload STOP_GEN), wait up to 3 min for ALL_DONE, download what exists, then STOP session $S.
# Exits at once if logs/STOPPED_BY_HAND exists (the normal path: the agent stopped the session itself).
U=/Users/asad.ali/Quantum-Kaggle/tools/colab_ultra.sh
D=/Users/asad.ali/Quantum-Kaggle/research/llm_gptoss_fusion_20261117
S=${S:-gptoss}; DL=$1
cd $D || exit 1
echo "$(date '+%F %T %Z') watchdog armed for $(date -r $DL '+%F %T %Z')" >> logs/watchdog.txt
while [ $(date +%s) -lt $DL ]; do
  [ -f logs/STOPPED_BY_HAND ] && { echo "$(date '+%F %T %Z') stopped by hand: watchdog exits" >> logs/watchdog.txt; exit 0; }
  sleep 30
done
[ -f logs/STOPPED_BY_HAND ] && exit 0
echo "$(date '+%F %T %Z') DEADLINE: STOP_GEN upload" >> logs/watchdog.txt
echo stop > logs/STOP_GEN.txt; $U upload -s $S logs/STOP_GEN.txt /content/ctl/STOP_GEN >> logs/watchdog.txt 2>&1
for i in $(seq 1 6); do
  rm -f logs/wd_ALL_DONE; $U download -s $S /content/ALL_DONE logs/wd_ALL_DONE >> logs/watchdog.txt 2>&1
  [ -f logs/wd_ALL_DONE ] && break
  [ -f logs/STOPPED_BY_HAND ] && exit 0
  sleep 30
done
$U download -s $S /content/loop_final.tgz results/loop_final_wd.tgz >> logs/watchdog.txt 2>&1
$U download -s $S /content/pipeline.log logs/pipeline_wd.log >> logs/watchdog.txt 2>&1
[ -f logs/STOPPED_BY_HAND ] && exit 0
echo "$(date '+%F %T %Z') WATCHDOG STOP session $S" >> logs/watchdog.txt
$U stop -s $S >> logs/watchdog.txt 2>&1; echo "stop rc=$?" >> logs/watchdog.txt
touch logs/WATCHDOG_STOPPED
$U usage >> logs/watchdog.txt 2>&1; $U sessions >> logs/watchdog.txt 2>&1
echo "$(date '+%F %T %Z') watchdog done" >> logs/watchdog.txt
