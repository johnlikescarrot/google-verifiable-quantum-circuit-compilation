#!/bin/bash
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# Colab VM job (via jobrunner): rerun the prove64 workspace rebuild; the first try failed because /content/p64 did not
# exist (setup.sh used to create it). Unchanged p64_setup.sh.
mkdir -p /content/p64
cd /content && bash /content/work/colab/p64_setup.sh > /content/p64_setup2.log 2>&1
echo "$(date -u +'%F %T UTC') p64_setup (retry) exit $? READY=$(ls /content/p64/READY 2>/dev/null) FAILED=$(ls /content/p64/FAILED 2>/dev/null)" >> /content/s4/pipeline.log
