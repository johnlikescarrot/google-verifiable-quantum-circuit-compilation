#!/bin/bash
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# Mac: pack the VM work bundle (sources, circuit, candidates, selected ids, controls, VM scripts) and the prove64 inputs.
B=/Users/asad.ali/Quantum-Kaggle/research/llm_scaleup_fusion_20261116
cd $B || exit 1
mkdir -p upload/p64
cp /Users/asad.ali/Quantum-Kaggle/research/pro_handoff_20261113/vqcc_pro_package_20261113.zip upload/p64/
cp /Users/asad.ali/Quantum-Kaggle/research/pro1_new_chat_20261116/checkpoints/vqcc_fusion_q43_metadata_s2_late_four_and_1465p25_proof_and_sources_20261116.zip upload/p64/proof_and_sources.zip
COPYFILE_DISABLE=1 tar czf upload/bundle.tgz src/kmscan.py src/xmsim.py src/winlib.py src/facts_run.py src/select_build.py \
  src/wcheck.py src/add_controls.py circuit/row25.kmx windows/windows_cand2.json windows/ids_pre.txt windows/controls.json \
  colab/run_scale.py colab/smoke.py colab/pipeline.py colab/keepalive.py colab/p64_setup.sh colab/launch.py colab/sh.py
ls -la upload upload/p64; shasum -a 256 upload/bundle.tgz
