Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.

QUALIFIED Q43 METADATA S2 LATE_FOUR-AND RELEASE

This is the complete proof-and-sources companion to
vqcc_submission_q43_metadata_s2_late_four_and_1465p25_20261116.zip
Submission ZIP SHA-256: 2a136c80e2284e7dfffd6eb211f0b07b64b44bc8bb26d6937c2af6667a4084b8
Circuit SHA-256: 38a1ccdc78e00971f7bf933e47af95a08812c6daac741e9cdafc877c122f782e

Measured exactly: Q=43, expected Toffolis=5861/4=1465.25,
one T gate, 34 generic rotations. Every one of 3,133,452 legal original
inputs and every independent HMR outcome is covered by the unchanged
complete prover. All scratch is zero and the original input register is
restored. The fractional angles, complete phase digest and exact worst
error margin are unchanged from the qualified Q44 incumbent.

Modelled with the official formula and the unchanged proved error margin:
rotation plus T charge=250.17299149115894,
Q43 fusion cost=73763.18863411983, compared with
73864.361625611 for Q44 at1428.5625.
No salt panels were run and no submission was made.

Reproduction
------------
Requirements: Python3.13, NumPy, and the authenticated official pkg from
vqcc_pro_package_20261113.zip. The parent driver verifies pkg/SHA256SUMS.
PROMPT.md is not used. No historical checkpoints or omitted research
caches are needed. See parent_build/BUILD_GUIDE.txt for the one checked
historical runtime compatibility symlink used by an unchanged source.

Run from this directory, substituting your real package and new paths:

python3.13 -B reproduce.py --package /path/to/pkg --workspace /fresh/build-one
python3.13 -B reproduce.py --package /path/to/pkg --workspace /fresh/build-two --rebuild-only

The first command performs the entire source build and unchanged proof.
The second independently repeats every source stage, literal emission,
complete physical allocation and native compilation for the byte-rebuild
gate. It intentionally does not claim a new proof. Compare the two
_release/late_four/compiled/candidate.kmb files; both must have the circuit
hash above. --extend-completed-parent is a recorded diagnostic continuation
option only: it checks all30 immutable parent boundaries before extending.

Included sources and evidence
-----------------------------
parent_build/: all277 owned sources/fixed witnesses, including the203
unchanged original combined-release source files; full30-stage build DAG;
portable driver. The small window1114_replacement.kmx is a frozen literal
source fragment. No complete native intermediate is a build input.
extra_sources/: the fixed metadata emitter, literal witness construction,
whole-domain physical allocator and unchanged full-prover invocation.
RELEASE.json and SOURCE_MANIFEST.json bind all build inputs and all nine
expected final outputs. All sources remained byte-identical throughout.
evidence/: both complete fresh parent builds, both final release builds,
the original full proof and an unchanged full proof from the portable
reproduction path, root acceptance, literal factor/phase witness and
all-input/all-HMR physical allocation. The original acceptance's historical
parent-source-freezing flag is superseded by COMPLETE_SOURCE_BUILD_ROOT_ACCEPTANCE.
release/: the qualified changed circuit and native text, for review only;
neither is consumed as an input by the reproduction driver.

The 18-file submission ZIP leaves the other17 files unchanged. Its exact
payload hashes and preservation of their compressed records are included
in evidence/RELEASE_PACKAGE_RECEIPT.json. This proof/source archive omits
those unchanged large payloads, keeping the durable research bundle small.
