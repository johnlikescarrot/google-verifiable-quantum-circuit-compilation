# Joint zero-chart multiplication: 182 → 178 Toffolis

Base: the read-only team-best `bundle/dqi_best/dqi.kmb`, SHA-256
`e8b717389cb9b7c0bf61751ae0791aee436f5759e7aaf32cce6fa354c43a1290`.
Its existing SomeJoint / Agniv Banerjee, Syed Asad Ali, Ozertuu, Kirill Tym,
yoyobar, and other lineage notices remain applicable.

This candidate: SHA-256
`0c2676f04b8c6330c70ef5a9754d49df9d52547140edc59eeb020087c3706245`.
Q=892, static Toffoli count=394824, exactly 728 below the base. No extra
quantum scratch is used. The 182 substitutions are entirely in extract and
unextract; conversion/synthesis/scan are outside the edited regions. The
separate masked-pair width research component is not included.

Sol-C derived a new joint bilinear tensor for `(H*D, H_hi*D^2)` in the public
GF(4096) quadratic-extension coordinates (`K=2048`). A 99-term mixed-place
GF8/GF64 multiplier replaces the ordinary GF16 multiplier. One GF8 product
block is combined with the corresponding Frobenius-product block of the
84-term GF12 scalar multiplication. The shared block uses seven products
instead of twelve, giving 99+84−5=178 products. Field representations and
small-field multiplication tensors are from the supplied credited source
bundle; the mixed-place construction, shared-block decomposition, gate-level
interface recovery, and splice certificates were derived in this workspace.

`proofs/joint_zero178.json` certifies all 576 independent input basis pairs.
`proofs/pair3_exact.json` contains the exact seven-product GF8 construction.
`proofs/joint178_site_proofs.json` records every actual circuit interface.
`splice_manifest.json` gives old/new line ranges, hashes, and counts.
For every replacement, the emitter re-parsed both gate streams and checked
all input affine forms, each output contribution vector, and equality of the
full affine frames. Since the regions contain no measurements or phase
gates, these are exact all-input unitary identities and compose for every
measurement outcome elsewhere in the circuit.

The candidate is exactly equivalent to the base, including its known
low-weight decoder defect. It does not claim a repair or universal decoder
correctness. Official verification results and their observed errors are
recorded separately under `official/`; no verifier, reference data, or
anything under `bundle/` was modified.

Rebuild from the pinned base using Kickmix 1.0.0 (new output/scratch paths):

```bash
venv/bin/python -B out/candidates/joint_zero178_v1/tools/rebuild.py \
  --base bundle/dqi_best/dqi.kmb \
  --out /tmp/joint_zero178_rebuilt.kmb \
  --work /tmp/joint_zero178_rebuild_work
```

The standalone rebuild rechecks the original region hashes and all local
symbolic certificates, then requires the candidate's exact SHA-256.

Completed official evidence (2026-11-08 UTC): both salts
`solc-joint178-a` and `solc-joint178-b` PASS at 102400 shots, with zero value
and phase errors in both. Costs are 373964174118.2878 and
373964223972.6116. The packaged standalone rebuild completed with the exact
candidate SHA (`rebuild_check.json`). The standard mixed-place interpolation
background is described in [the primary projective-line construction paper](https://arxiv.org/abs/2007.16082);
the concrete GF8/GF64 tensor and shared seven-product block here were derived
and verified locally.
