# Source-owned generators

`scripts/gen/` holds notes and helpers for rebuilding circuits from the public
Apache-2.0 generator kits (as opposed to copying published `.kmb` files):

* `third_party/tonylica-32-85306-task-generators` (vendored in the
  `maxoubvd/google-quantum-ai` mirror): rebuilds the 32.85306 release
  deterministically.  Expected SHA-256 of every member in
  `expected_sha256.json`.  Needs CPython 3.13 and the official `kickmix.so`.
* `third_party/thembones-milestone-generators-v2`: generators for the
  ThemBones line (invsqrt `c639a045`, dqi `fileA`, chemistry loaders).

The `gen` workflow (`.github/workflows/gen.yml`) runs the kit on a CPython 3.13
runner (the official `kickmix.so` needs GLIBCXX_3.4.32, so ubuntu-24.04 +
python 3.13 is the right pairing) and verifies every produced file.
