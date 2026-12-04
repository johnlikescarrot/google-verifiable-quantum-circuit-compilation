#!/bin/bash
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# Mac (ULTRA identity only), pass 2: keep one exec client attached (keepalive2.py; queues behind the pass-1 keepalive
# until /content/ALL_DONE, then runs) until /content/ALL_DONE2; then download pass-1 and pass-2 results and STOP.
U=/Users/asad.ali/Quantum-Kaggle/tools/colab_ultra.sh
D=/Users/asad.ali/Quantum-Kaggle/research/llm_scaleup_fusion_20261116
S=${S:-fusq38}
cd $D || exit 1
for attempt in $(seq 1 60); do
  echo "$(date '+%F %T %Z') keepalive2 attempt $attempt" >> logs/driver2.txt
  $U exec -s $S --timeout 36000 -f colab/keepalive2.py >> logs/keepalive2.txt 2>&1
  echo "$(date '+%F %T %Z') keepalive2 exited rc=$?" >> logs/driver2.txt
  rm -f logs/ALL_DONE2 logs/STOP
  $U download -s $S /content/ALL_DONE2 logs/ALL_DONE2 >> logs/driver2.txt 2>&1
  $U download -s $S /content/STOP logs/STOP >> logs/driver2.txt 2>&1
  if [ -f logs/ALL_DONE2 ] || [ -f logs/STOP ]; then break; fi
  sleep 20
done
if [ -f logs/ALL_DONE2 ]; then
  echo "$(date '+%F %T %Z') ALL_DONE2 seen: downloading results, then STOPPING session $S" >> logs/driver2.txt
  for f in pipeline.log pipeline2.log run_final.tgz run_raw.tgz run2_final.tgz run2_raw.tgz; do
    case $f in *.log) dst=logs/$f;; *) dst=results/$f;; esac
    $U download -s $S /content/$f $dst >> logs/driver2.txt 2>&1
  done
  $U download -s $S /content/stageb/INDEX.jsonl results/stageb/INDEX.jsonl >> logs/driver2.txt 2>&1
  $U stop -s $S >> logs/driver2.txt 2>&1
  echo "$(date '+%F %T %Z') stop returned rc=$?" >> logs/driver2.txt
  $U usage >> logs/driver2.txt 2>&1
  $U sessions >> logs/driver2.txt 2>&1
  echo "$(date '+%F %T %Z') DRIVER2_DONE" >> logs/driver2.txt
fi
