#!/bin/bash
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# Colab VM only: install vLLM 0.33.0 (same as this morning) and download openai/gpt-oss-120b (MXFP4 safetensors only,
# no original/ or metal/ copies), in parallel. Writes /content/PIP_READY and /content/models/gptoss.READY.
cd /content
date -u +"%F %T setup start"
mkdir -p /content/models /content/out /content/ctl /content/work /content/jobs
( pip install -q hf_xet >/dev/null 2>&1; t0=$(date +%s)
  HF_HUB_ENABLE_HF_TRANSFER=0 hf download openai/gpt-oss-120b --exclude "original/*" --exclude "metal/*" --local-dir /content/models/gptoss > /content/dl.log 2>&1
  echo "dl rc=$? secs=$(( $(date +%s) - t0 ))"; du -sb /content/models/gptoss; touch /content/models/gptoss.READY ) > /content/dl_status.log 2>&1 &
( pip install -q uv
  uv pip install --system --break-system-packages "vllm==0.33.0" --torch-backend=auto > /content/pip.log 2>&1; echo "pip rc=$?"
  pip uninstall -y torchaudio >> /content/pip.log 2>&1; echo "torchaudio removed rc=$?"
  python3 -c "import vllm,torch,transformers,aiohttp;print('vllm',vllm.__version__,'torch',torch.__version__,'tf',transformers.__version__,'aiohttp',aiohttp.__version__,torch.cuda.get_device_capability())"
  python3 -c "import openai_harmony; print('openai_harmony ok')" 
  touch /content/PIP_READY ) > /content/pip_status.log 2>&1 &
python3 -c "import numpy, platform, os; print('numpy', numpy.__version__, platform.python_version(), 'cpus', os.cpu_count())"
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader
date -u +"%F %T setup launched (downloads continue in background)"
