#!/usr/bin/env bash
# Set up the competition data + a working kickmix on a GitHub Actions runner.
# Produces COMP_DATA dir with kickmix/ (built), verifiers/, sample_submission/.
set -euo pipefail

WORK="${WORK:-/tmp/vqcc}"
mkdir -p "$WORK"

# 1. Competition data mirror (verifiers, sample_submission, prebuilt kickmix, FeMoCo data).
if [ ! -d "$WORK/cdata/.git" ]; then
  git clone --depth 1 https://github.com/maxoubvd/google-quantum-ai.git "$WORK/cdata"
fi
COMP_DATA="$WORK/cdata/google-verifiable-quantum-circuit-compilation"
echo "COMP_DATA=$COMP_DATA"

# 2. Python deps.
python -m pip install --upgrade pip
pip install pybind11==2.12.0 numpy scipy

# 3. Build kickmix from official Qualtran source (avoids prebuilt ABI/libstdc++ issues).
if [ ! -d "$WORK/qualtran/.git" ]; then
  git clone --depth 1 --filter=blob:none --sparse https://github.com/quantumlib/Qualtran.git "$WORK/qualtran"
  (cd "$WORK/qualtran" && git sparse-checkout set kickmix)
fi
(cd "$WORK/qualtran/kickmix" && python setup.py build_ext --inplace -j "$(nproc)")
# Install the freshly built module into COMP_DATA/kickmix (replace prebuilt).
rm -f "$COMP_DATA/kickmix/kickmix.so"
cp "$WORK/qualtran/kickmix"/kickmix*.so "$COMP_DATA/kickmix/"
python -c "import sys; sys.path.insert(0,'$COMP_DATA/kickmix'); import kickmix; print('kickmix built OK', kickmix.__version__)"

# 4. Decompress baseline dqi.
python - <<PY
import lzma, pathlib
s = pathlib.Path("$COMP_DATA/sample_submission")
xz = s/"dqi.kmb.xz"
if xz.exists() and not (s/"dqi.kmb").exists():
    (s/"dqi.kmb").write_bytes(lzma.decompress(xz.read_bytes()))
    print("decompressed dqi.kmb")
PY
echo "SETUP_DONE COMP_DATA=$COMP_DATA"
