#!/bin/bash
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# Mac: after HARD_END: wait for ALL_DONE (max ~2 min), download the tarball + logs, then STOP session edge0f by hand.
U=/Users/asad.ali/Quantum-Kaggle/tools/colab_ultra.sh; S=edge0f
cd /Users/asad.ali/Quantum-Kaggle/research/llm_edge0_fusion_20261117
for i in $(seq 1 8); do rm -f logs/ALL_DONE; $U download -s $S /content/ALL_DONE logs/ALL_DONE > /dev/null 2>&1; [ -f logs/ALL_DONE ] && break; sleep 15; done
echo "$(date '+%F %T %Z') ALL_DONE: $(cat logs/ALL_DONE 2>/dev/null)"
$U download -s $S /content/loop_final.tgz results/loop_final.tgz 2>&1 | grep -v "^\[colab\]" | tail -1
$U download -s $S /content/server_p4.log logs/server_p4.log 2>&1 | grep -v "^\[colab\]" | tail -1
$U download -s $S /content/loop.log logs/loop.log 2>&1 | grep -v "^\[colab\]" | tail -1
ls -la results/loop_final.tgz; shasum -a 256 results/loop_final.tgz
echo "$(date '+%F %T %Z') STOP session $S"
$U stop -s $S 2>&1 | grep -v "^\[colab\]"; echo "stop rc=$?"; touch logs/STOPPED_BY_HAND
date '+%F %T %Z'; $U sessions 2>&1 | grep -v "^\[colab\]"; $U usage 2>&1 | grep -v "^\[colab\]"
