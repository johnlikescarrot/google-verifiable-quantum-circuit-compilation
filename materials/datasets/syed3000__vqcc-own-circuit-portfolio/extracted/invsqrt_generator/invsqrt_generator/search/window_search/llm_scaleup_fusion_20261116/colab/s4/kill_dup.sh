#!/bin/bash
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# Colab VM: stop the pipeline's own gauge run (a duplicate of job_gauge_par.sh, output /content/gauge_stack4/) so it
# does not slow the parallel gauge kme before the 07:50 PKT pause. Leaves /content/gauge_stack4p/ untouched.
echo "$(date -u +'%F %T UTC') killing duplicate gauge run" >> /content/s4/pipeline.log
pkill -f s4_pipeline.sh; pkill -f job_gauge_stack4.sh; sleep 1; pkill -f "/content/gauge_stack4/"
ps aux | grep -E "kickmix|prove64|stack4|gauge" | grep -v grep | cut -c1-200
