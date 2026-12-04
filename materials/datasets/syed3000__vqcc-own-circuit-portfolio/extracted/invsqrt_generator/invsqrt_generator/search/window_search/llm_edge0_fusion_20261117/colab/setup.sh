#!/bin/bash
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# Colab VM only (copy of llm_scaleup_fusion_20261116/colab/setup.sh, new bundle layout): unpack the work bundle,
# install vLLM 0.33.0 (same recipe as last night) and download Qwen/Qwen3.8-27B-FP8, in parallel.
# Writes /content/PIP_READY and /content/models/qwen38.READY.
cd /content
date -u +"%F %T setup start"
mkdir -p /content/models /content/out /content/ctl /content/work /content/jobs
tar xzf /content/bundle.tgz -C /content/work && echo bundle unpacked
( pip install -q hf_xet >/dev/null 2>&1; t0=$(date +%s)
  HF_HUB_ENABLE_HF_TRANSFER=0 hf download Qwen/Qwen3.8-27B-FP8 --local-dir /content/models/qwen38 > /content/dl.log 2>&1
  echo "dl rc=$? secs=$(( $(date +%s) - t0 ))"; du -sb /content/models/qwen38; touch /content/models/qwen38.READY ) > /content/dl_status.log 2>&1 &
( pip install -q uv
  uv pip install --system --break-system-packages "vllm==0.33.0" --torch-backend=auto > /content/pip.log 2>&1; echo "pip rc=$?"
  pip uninstall -y torchaudio >> /content/pip.log 2>&1; echo "torchaudio removed rc=$?"
  python3 -c "import vllm,torch,transformers,aiohttp;print('vllm',vllm.__version__,'torch',torch.__version__,'tf',transformers.__version__,'aiohttp',aiohttp.__version__,torch.cuda.get_device_capability())"
  touch /content/PIP_READY ) > /content/pip_status.log 2>&1 &
python3 -c "import numpy, platform, os; print('numpy', numpy.__version__, platform.python_version(), 'cpus', os.cpu_count())"
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader
date -u +"%F %T setup launched (downloads continue in background)"
