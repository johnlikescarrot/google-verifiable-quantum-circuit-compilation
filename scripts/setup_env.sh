#!/usr/bin/env bash
# Set up competition data + a working kickmix on a GitHub Actions runner (CPython 3.13).
# Prefers the EXACT prebuilt competition kickmix.so (SHA c66b3216...) for API compatibility
# with the verifiers and byte-identical generator output. Falls back to a source build.
set -euo pipefail
WORK="${WORK:-/tmp/vqcc}"
mkdir -p "$WORK"

if [ ! -d "$WORK/cdata/.git" ]; then
  git clone --depth 1 https://github.com/maxoubvd/google-quantum-ai.git "$WORK/cdata"
fi
COMP_DATA="$WORK/cdata/google-verifiable-quantum-circuit-compilation"
echo "COMP_DATA=$COMP_DATA"

python -m pip install --upgrade pip
pip install numpy scipy

# Try the prebuilt competition kickmix.so first.
if python -c "import sys; sys.path.insert(0,'$COMP_DATA/kickmix'); import kickmix; print('prebuilt kickmix OK', kickmix.__version__)"; then
  echo "USING_PREBUILT_KICKMIX"
else
  echo "Prebuilt kickmix failed; building from source."
  pip install pybind11==2.12.0
  if [ ! -d "$WORK/qualtran/.git" ]; then
    git clone --depth 1 --filter=blob:none --sparse https://github.com/quantumlib/Qualtran.git "$WORK/qualtran"
    (cd "$WORK/qualtran" && git sparse-checkout set kickmix)
  fi
  (cd "$WORK/qualtran/kickmix" && python setup.py build_ext --inplace -j "$(nproc)")
  rm -f "$COMP_DATA/kickmix/kickmix.so"
  cp "$WORK/qualtran/kickmix"/kickmix*.so "$COMP_DATA/kickmix/"
  python -c "import sys; sys.path.insert(0,'$COMP_DATA/kickmix'); import kickmix; print('built kickmix OK', kickmix.__version__)"
fi

# Decompress baseline dqi + the dfthcsos reference FCIDUMP.
python - <<PY
import lzma, pathlib
s = pathlib.Path("$COMP_DATA/sample_submission")
xz = s/"dqi.kmb.xz"
if xz.exists() and not (s/"dqi.kmb").exists():
    (s/"dqi.kmb").write_bytes(lzma.decompress(xz.read_bytes()))
    print("decompressed dqi.kmb")
v = pathlib.Path("$COMP_DATA/verifiers/dfthcsos")
fxz = v/"FeMoCo76o113e.fcidump.xz"
fc = v/"FeMoCo76o113e.fcidump"
if fxz.exists() and not fc.exists():
    fc.write_bytes(lzma.decompress(fxz.read_bytes()))
    print("decompressed FeMoCo76o113e.fcidump", fc.stat().st_size)
PY
echo "SETUP_DONE COMP_DATA=$COMP_DATA"
