# Joint arithmetic candidate v2

SHA256: `cd71c4822aa090ad859a826acd0d289e699f631d4c55f6337036cccce90fa671`.
Q892; static T394698. Saves854 T from the original base and126 T from
`joint_zero178_v1`. Only extract/unextract change. No extra scratch.

| Full official salt | Shots | Value / phase errors | Mean T | Cost |
|---|---:|---:|---:|---:|
| solc-jointall-v2-a | 102400 | 0 / 0 | 394415.946113 | 373844419830.195 |
| solc-jointall-v2-b | 102400 | 2 / 0 | 394416.278242 | 377023005343.702 |
| solc-jointall-v2-c | 102400 | 0 / 0 | 394416.350840 | 373844803447.461 |

All three return PASS. Salt B's exact failing shots66332 and66869 also fail
on the prior178-T candidate on identical sampler/simulator seeds. The lead
predictor identifies only66332 (pole node5);66869 is a weight25 counterexample
to that predictor. Full inputs, masks, seeds and paired replay are retained
under `official/`. No claim of decoder repair is made.

All224 substitutions have exact affine-frame and bilinear-tensor
certificates. The standalone rebuild reproduces the KMB byte for byte.
See `PROVENANCE.md`, `splice_manifest.json`, `proofs/`, and `tools/rebuild.py`.
