#!/bin/bash
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# Redo of the model download: the first hf download read the --exclude values as file names. One --exclude per pattern.
rm -f /content/models/e145.READY /content/models/e145/mmproj-BF16.gguf /content/models/e145/latent_dense_q4.bin
t0=$(date +%s)
hf download Edge0/Edge0-145B-q3k --revision a19f88cc07d78047c273cdb88f3250f36c143999 --local-dir /content/models/e145 \
  --exclude 'assets/*' --exclude 'mmproj-BF16.gguf' --exclude 'latent_dense_q4.bin' > /content/dl.log 2>&1
echo "dl rc=$? secs=$(( $(date +%s) - t0 ))"; du -sb /content/models/e145; touch /content/models/e145.READY
