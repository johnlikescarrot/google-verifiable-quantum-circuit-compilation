#!/bin/bash
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# Mac: pack the VM work bundle (checker copies, loop driver, smoke, pipeline, task file).
B=/Users/asad.ali/Quantum-Kaggle/research/llm_gptoss_fusion_20261117
cd $B || exit 1
mkdir -p upload
COPYFILE_DISABLE=1 tar czf upload/bundle.tgz src/wcheck.py src/kmscan.py src/winlib.py src/loopfb.py \
  colab/loop_run.py colab/pipeline.py colab/smoke_gptoss.py colab/keepalive.py colab/jobrunner.py colab/launch.py colab/sh.py \
  windows/tasks_loop.json
ls -la upload; shasum -a 256 upload/bundle.tgz
