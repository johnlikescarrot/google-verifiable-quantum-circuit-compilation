#!/bin/bash
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# Colab VM job: install pass-2 files and launch pipeline2.py detached (it waits for pass 1's /content/ALL_DONE).
cp /content/jobs/p2_run_scale.py /content/work/colab/run_scale2.py
cp /content/jobs/p2_make_pass2.py /content/work/colab/make_pass2.py
cp /content/jobs/p2_pipeline2.py /content/work/colab/pipeline2.py
cp /content/jobs/p2_keepalive2.py /content/work/colab/keepalive2.py
cp /content/jobs/p2_stageb_watch.py /content/stageb_kit/stageb_watch2.py
cd /content/work/colab && HARD_END=1794881700 nohup setsid python3 pipeline2.py > /content/pipeline2.log 2>&1 &
sleep 2; ps aux | grep -c '[p]ipeline2.py'
