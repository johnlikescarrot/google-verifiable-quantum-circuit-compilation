# Joint zero-chart candidate

- KMB SHA256: `0c2676f04b8c6330c70ef5a9754d49df9d52547140edc59eeb020087c3706245`
- Q: 892, unchanged.
- Static T: 394824, down 728 from 395552.
- Changes: 91 joint multiplication kernels in extract and 91 in unextract, 182→178 T each.
- Nominal cost reduction: approximately 0.184%; no width rewrite is included.

| Official salt | Shots | Value / phase errors | Mean T | Cost |
|---|---:|---:|---:|---:|
| solc-joint178-a | 102400 | 0 / 0 | 394542.2901171875 | 373964174118.2878 |
| solc-joint178-b | 102400 | 0 / 0 | 394542.34271484375 | 373964223972.6116 |

Both unmodified official runs PASS with `--max-workers 2`. The standalone
rebuild reproduces the KMB byte for byte (`rebuild_check.json`).

Every changed region has an exact all-input affine-frame and bilinear-tensor
certificate. The candidate preserves the base's known low-weight decoding
defect; it is an exact compilation improvement, not a decoder repair.

See `PROVENANCE.md`, `splice_manifest.json`, `proofs/`, and `tools/rebuild.py`.
