# Exact joint arithmetic compilation

Original read-only base: `bundle/dqi_best/dqi.kmb`, SHA256
`e8b717389cb9b7c0bf61751ae0791aee436f5759e7aaf32cce6fa354c43a1290`.
Existing SomeJoint/Agniv Banerjee, Syed Asad Ali, Ozertuu, Kirill Tym,
yoyobar and other upstream notices remain applicable. The previous Sol-C
178-T component is included unchanged in mathematical action.

Output SHA256:
`cd71c4822aa090ad859a826acd0d289e699f631d4c55f6337036cccce90fa671`.
Q892, static T394698,854 below the original base and126 below current
team best0c2676f0. Changes are182 zero-chart regions (182→178 T) and42
nonzero-chart regions (189→186 T), entirely in extract/unextract.
The width handoff and all conversion/synthesis/scan regions are excluded.

The zero-chart tensor uses a99-term mixed GF8/GF64 multiplier and a
seven-product GF8 product/Frobenius pair, as documented in the prior
candidate. This package adds a chart-specific GF16 polynomial generator
for each of the seven remaining189-T charts. If the generator has relative
trace t and norm n, the two-place sharing determinant is
`c²*n*(n+t+1)=t³`. Two Artin–Schreier solves in GF4096 construct t,n and
lift them to a full-degree GF24 generator. A99-product field multiplication
then shares two GF16 product/Frobenius blocks, each costing12 rather than18:
`198−2*6=186`. All576 input basis pairs are checked for both outputs.

The concrete tensors, frame/generator construction, actual gate-interface
matching, and splice certificates were derived by Sol-C in this workspace.
Small-field arithmetic/tensor conventions come from the supplied credited
source bundle. Frozen old189-T tensors come from the supplied
`exp/next/a23/joint_mixed{,_extra}_tensors.json`. All seven new tensors are
included, even where an actual interface matches another chart by exact
linear input/output maps. Such matching is certified rather than inferred
from a chart label or source position.

`proofs/site_proofs.json` gives all224 actual affine interfaces.
`proofs/old_tensors.json` and `new_tensors.json` are standalone tensor data.
The rebuild independently checks all4608 basis-pair identities, then
re-parses every old/new emitted stream to certify each control form,
nonlinear output contribution and final affine frame. Changed regions
contain no measurements or phase operations. Thus these are all-input
unitary identities, composing for every measurement outcome elsewhere.
The source/new line bounds and hashes are in `splice_manifest.json`.

Rebuild using Kickmix1.0.0 and new output/scratch paths:

```bash
venv/bin/python -B out/candidates/joint_all_v2/tools/rebuild.py \
  --base bundle/dqi_best/dqi.kmb \
  --out /tmp/joint_all_v2_rebuilt.kmb \
  --work /tmp/joint_all_v2_rebuild_work
```

The rebuild pins the base SHA, refuses existing outputs, checks every
region hash and identity, and requires the output SHA in `build.json`.
`rebuild_check.json` records the completed byte-exact independent rebuild.

Official verification used the unchanged verifier, full102400 shots and
two workers at each of three salts. A/C have zero errors. B has two value
errors; both exact failing shots also fail on the prior team best under
the same RNG/simulator seeds. Shot66332 is the predicted pole at node5.
Shot66869 has weight25 and no pole in the supplied final-geometry model;
it is preserved as a counterexample to the model. These are inherited
failures, not a repair or a universal-correctness claim for the decoder.
All observations, including the higher salt-B score, are retained.

No official verifier, reference data or file under `bundle/` was modified.
