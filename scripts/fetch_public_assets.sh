#!/usr/bin/env bash
set -euo pipefail

# Public Kaggle datasets can be downloaded anonymously. Competition data is
# obtained from a pinned Apache-2.0 GitHub mirror because competition downloads
# require Kaggle authentication / rules acceptance.
mkdir -p work/public/datasets work/mirror reports

echo "Downloading public Kaggle dataset: aaronflouro/vqcc-33-62172-bundle"
kaggle datasets download -d aaronflouro/vqcc-33-62172-bundle -p work/public/datasets/aaronflouro --unzip --force

echo "Downloading public Kaggle dataset: konradbhopenottaken/qcc-light-mu-selector-dqi"
kaggle datasets download -d konradbhopenottaken/qcc-light-mu-selector-dqi -p work/public/datasets/konrad --unzip --force

echo "Downloading pinned competition verifier mirror: ${MIRROR_REPO}@${MIRROR_SHA}"
curl -fsSL "https://codeload.github.com/maxoubvd/google-quantum-ai/tar.gz/${MIRROR_SHA}" -o work/mirror.tar.gz
tar -xzf work/mirror.tar.gz -C work/mirror --strip-components=1
rm -f work/mirror.tar.gz

COMP=work/mirror/google-verifiable-quantum-circuit-compilation
test -d "$COMP/verifiers"
# Use the pinned PyPI kickmix wheel rather than the bundled .so, whose ABI may
# differ from the Actions Python version.
if [ -d "$COMP/kickmix" ]; then
  mv "$COMP/kickmix" "$COMP/kickmix.bundled"
fi
if [ -f "$COMP/verifiers/dfthcsos/FeMoCo76o113e.fcidump.xz" ]; then
  xz -dk "$COMP/verifiers/dfthcsos/FeMoCo76o113e.fcidump.xz"
fi

echo "Downloading pinned public notebook: ${NOTEBOOK_REPO}@${NOTEBOOK_SHA}"
curl -fsSL "https://raw.githubusercontent.com/priyanshuanubis/Google-Quantum-AI---Verifiable-Quantum-Circuit-Compilation/${NOTEBOOK_SHA}/qcc-cayley-gauge-refit-and-peephole.ipynb" -o work/public/notebook.ipynb

# Build a Kaggle-like input tree expected by the notebook.
sudo mkdir -p /kaggle/input/competitions /kaggle/input/datasets/aaronflouro /kaggle/input/datasets/konradbhopenottaken /kaggle/working
sudo ln -sfn "$PWD/$COMP" /kaggle/input/competitions/google-verifiable-quantum-circuit-compilation
sudo ln -sfn "$PWD/work/public/datasets/aaronflouro" /kaggle/input/datasets/aaronflouro/vqcc-33-62172-bundle
sudo ln -sfn "$PWD/work/public/datasets/konrad" /kaggle/input/datasets/konradbhopenottaken/qcc-light-mu-selector-dqi
sudo chmod -R a+rwX /kaggle

echo "Public assets ready."
