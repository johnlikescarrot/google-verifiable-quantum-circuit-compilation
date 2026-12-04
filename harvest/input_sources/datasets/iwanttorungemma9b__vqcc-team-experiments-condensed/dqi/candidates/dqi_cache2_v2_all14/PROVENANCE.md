# Status and origin

**Standalone verified; full-circuit official verification pending.** This replaces the earlier two-Toffoli cache candidate. Apply to the pristine public-best parent, not on top of an overlapping older cache splice.

Source parent SHA256: `b4bbf86d504e2452c8185ec882e0cf7a8ba9401a4bfa69f71f18b4fc6d9c599c`. Origin and attribution: supplied syed3000 v7 decoder with Atakan chain-cache rewrites, as described by `bundle/dqi_block_testbed/log_summary.json`.

`splice_manifest.json` lists 14 non-overlapping, 1-based half-open unextract-relative ranges, replacement filenames, and SHA256 of every original segment and replacement. Groups 3 through 16 each save 3 static Toffolis: **42 total**, with no additional qubit and no changed measurement ordering. The repeated 289-Toffoli subblocks become 286. Group 15's full 1,368-Toffoli normalization block becomes 1,365.

The two cached covectors are norm coordinates 1 XOR 5 and 2 XOR 4. Existing idle zero work qubits hold them from just before their original HMRs through the later norm kernel. Original HMRs remain, including phase corrections. The new quotient basis is [34,20,5,10,18,32]. Its last four coordinates require only 12 bilinear terms instead of the original 15. A reversible linear transform recovers the six norm coordinates; CNOTs clear both caches. All gates use original qubit IDs.

# Exact evidence

- `formal_cache_proof.json`: for all 4,096 values of the selected 12-bit chart scalar, and unrestricted formal Boolean polynomials in every other qubit and every HMR outcome, the two cache identities hold exactly. No sampling of those other inputs and no expression truncation. The proof used 238 formal variables, maximum 145 polynomial terms.
- `generalization_proof.json`: all 14 relevant 8,562-line source subcircuits are isomorphic under qubit and classical-bit renaming. Cache source identities transport exactly. Cache wires are certified zero/idle by control-flow-aware constant propagation; the original syndrome target wires of the new kernel are reset before use.
- `tensor_proof.json`: exact GF(2) tensor equality in the quotient basis and the inverse linear output transform.
- `quotient_lower_bound.json`: all 15 nonzero output slices have binary matrix rank six. The induced binary linear code has dimension four and distance at least six, so the Griesmer bound gives rank at least 6+3+2+1=12. The 12-term quotient is optimal within this bilinear two-cache model; this does not establish optimality of the full normalization circuit.

# Simulation

`validation_summary.json`: each of 14 groups passed 100,352 random shots and 100,352 chart/zero-scalar edge shots at each of HMR seeds 7, 83, 1439: **602,112 comparisons per group; 8,429,568 total**. Every quantum output (all 892), every written classical bit, and global phase matched. These are standalone checks on the stated exact local interfaces. No official score gain is claimed.

Build/proof tools are in `out/analysis/`: `formal_cache_proof_short.py`, `check_isomorphisms.py`, `norm_tensor.py`, `quotient_search.py`, `build_cache2_v2.py`, `build_generalized_v2.py`, `compare_generic.py`, `test_all14_v2.py`. The structural rank-12 quotient does not require the random tensor walk to reproduce it.
