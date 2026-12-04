#!/bin/bash
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# VM: run the loop (CONC=$1 slots, generation ends at epoch $2), then tar /content/out -> /content/loop_final.tgz, ALL_DONE.
cd /content/work
export TASKS=/content/work/windows/tasks_loop.json OUT=/content/out/loop CTL=/content/ctl CONC=${1:-4} HARD_END=$2 \
  ROUNDS=4 PUSHBACKS=2 CPUS=16 BASE=http://127.0.0.1:8094 MODEL=${MODEL:-edge0-145b-q3k} \
  ONLY=W03438,W03456,W02975,W02950,W02898,W02782,W01781,W00900,W02847,W00571,W03876,W03862,W03402,W00139,W03868,W03873,W02545,W02836,W03207 \
  SAMPLING='{"temperature": 1.0, "top_p": 0.95, "top_k": 20, "min_p": 0.0}'
python3 /content/work/colab/loop_edge0.py > /content/loop.log 2>&1
echo "loop rc=$?" >> /content/loop.log
cp /content/server_p*.log /content/run_p*.json /content/out/ 2>/dev/null
cd /content && tar czf /content/loop_final.tgz out loop.log && date -u > /content/ALL_DONE
