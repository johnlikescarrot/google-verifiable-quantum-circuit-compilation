#!/bin/bash
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# Mac: one status exec (90 s guard), output to logs/poll_last.txt and appended to logs/poll.txt.
cd /Users/asad.ali/Quantum-Kaggle/research/llm_edge0_fusion_20261117
( /Users/asad.ali/Quantum-Kaggle/tools/colab_ultra.sh exec -s edge0f -f colab/${1:-st6.py} > logs/poll_raw.txt 2>&1 & P=$!; for i in $(seq 1 45); do sleep 2; kill -0 $P 2>/dev/null || break; done; kill $P 2>/dev/null )
{ date '+%F %T %Z'; grep -v "^\[colab\]" logs/poll_raw.txt | cut -c1-600; } > logs/poll_last.txt; cat logs/poll_last.txt >> logs/poll.txt; cat logs/poll_last.txt
