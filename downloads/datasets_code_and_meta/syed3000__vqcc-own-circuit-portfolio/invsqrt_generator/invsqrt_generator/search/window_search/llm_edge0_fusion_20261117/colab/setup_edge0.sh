#!/bin/bash
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# Colab VM only: download Edge0/Edge0-145B-q3k (pinned revision; no images/vision/q4 dense) and build the vendor's
# edge0-strata engine (pinned commit) + its server venv, in parallel. Untrusted vendor code runs here only.
cd /content
mkdir -p /content/models /content/out /content/ctl /content/work /content/jobs
[ -f /content/bundle.tgz ] && tar xzf /content/bundle.tgz -C /content/work && echo bundle unpacked
date -u +"%F %T setup start"
( t0=$(date +%s)
  hf download Edge0/Edge0-145B-q3k --revision a19f88cc07d78047c273cdb88f3250f36c143999 --local-dir /content/models/e145 \
     --exclude "assets/*" "mmproj-BF16.gguf" "latent_dense_q4.bin" > /content/dl.log 2>&1
  echo "dl rc=$? secs=$(( $(date +%s) - t0 ))"; du -sb /content/models/e145; touch /content/models/e145.READY ) > /content/dl_status.log 2>&1 &
( t0=$(date +%s); set -x
  pip install -q ninja uv
  git clone -q https://github.com/Edge0-AI/Edge0.git /content/edge0 && cd /content/edge0 && git checkout -q 2843f8a881fc583b257e83649113c9b00fb60c97 && git log -1 --format='%H %cd'
  cd /content/edge0/edge0-strata && mkdir -p third_party/llama.cpp && \
  curl -sL https://github.com/ggml-org/llama.cpp/archive/3cf03257f219afbe7334045ff7c6a06ac68c627d.tar.gz | tar -xz --strip-components=1 -C third_party/llama.cpp
  export PATH=/usr/local/cuda-13.0/bin:$PATH
  cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_CUDA_COMPILER="$(command -v nvcc)" \
     -DCMAKE_CUDA_ARCHITECTURES=120 -DSTRATA_ENABLE_CUDA=ON -DSTRATA_GGML_DIR="$PWD/third_party/llama.cpp" > /content/cmake.log 2>&1
  echo "cmake rc=$?"
  cmake --build build --target strata -j 48 > /content/build.log 2>&1; echo "build rc=$? secs=$(( $(date +%s) - t0 ))"
  ls -la build/strata
  uv venv -q .venv && uv pip install -q --python .venv/bin/python -r requirements.txt; echo "venv rc=$?"
  touch /content/BUILD_DONE ) > /content/build_status.log 2>&1 &
date -u +"%F %T setup launched"
