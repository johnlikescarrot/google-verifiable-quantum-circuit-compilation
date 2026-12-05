# Provenance and status

This is a standalone-checked group 15 replacement, **not an officially verified improvement**. No submission or publication has been made.

Source: supplied public-best unextract section, attributed in `bundle/dqi_block_testbed/log_summary.json` to syed3000 v7 with Atakan chain-cache rewrites. Full parent circuit SHA256: `b4bbf86d504e2452c8185ec882e0cf7a8ba9401a4bfa69f71f18b4fc6d9c599c`.

Splice half-open unextract-relative lines **[1,106,770, 1,157,106)**. These are 1-based text lines: replace 1,106,770 through 1,157,105 inclusive. Original segment SHA256: `d7c7e3ab7c8bdf4d929136f1109e043423e070b15612427d4b9b9585cf4ab60d`.

Replacement SHA256: `9916cb5c9714e708fe9fd2a01b044a2c84df94aa079b343ae01f6120c8367219`.

Build: `out/analysis/extract_tensor.py`, `norm_tensor.py`, `flipplus.cpp`, and `build_cache2.py`. Rank search seed 3781 yielded a 13-term decomposition of the four-output quotient of the six-output norm multiplier. Exact GF(2) tensor equality is checked in the builder and recorded in `proof.json`.

The rewrite copies two temporary norm bits to q852 and q886 before their original HMRs. Both cache wires are already zero and have no original uses between capture and consumption. All original HMRs and classical-bit operations remain in the same order. The later norm computation uses the two cached covectors (coordinates 1 XOR 5, and 2 XOR 4) and computes the remaining four coordinates with 13 Toffolis. CNOTs restore the cache wires to zero. Original norm computation: 15 Toffolis. Replacement: 13. Full group: 1,368 -> 1,366, with no added qubit.

The cache identity follows the quadratic-tower field norm identity N(z^-1) = N(z)^-1, with inverse(0)=0. The exact coordinate identities were checked over all 4,096 scalar-field values by `cache_probe.py` and recorded in `cache_fit.json` in the analysis directory. Other field inputs and the 24 incoming classical gauges were randomized independently.

Standalone kickmix validation: 100,352 random interface shots at each HMR seed 1, 19, 507 (301,056 total), zero quantum-value, written-classical-bit, or global-phase mismatches. See `random_301056.json`. Full-circuit official verification is required before claiming a score gain.
