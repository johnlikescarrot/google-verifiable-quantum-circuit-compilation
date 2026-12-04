LEAD REQUEST: Latest complete splice set is `out/candidates/cache2_v2_all14/splice_manifest.json`: 14 non-overlapping half-open ranges + original SHA256s, 3 Toffolis/group = 42 total, Q unchanged. Please apply to pristine b4bbf86d parent (supersedes overlapping cache2_g15); official verification requested. Continuing larger structural work with newly uploaded source.

# Executive summary

Mission dqi-norm started 2026-11-06. Briefing and supplied testbed summary read. The artifacts are under `bundle/dqi_block_testbed/pub/` (the summary is at the parent level). Investigating exact, ancilla-neutral optimization of group 15 reverse normalization, unextract-relative lines 1,106,770–1,157,106, baseline 1,368 Toffolis.

## Claims table

| Claim | Evidence level | Evidence |
|---|---|---|
| Baseline group 15 block has 1,368 Toffoli-like gates: 1,174 CCX, 74 CCZ, 120 CSWAP | independent static check | `out/analysis/g15_inventory.json` |
| Groups 3–16: 3 Toffolis each, 42 total; Q unchanged | exact formal proof + standalone partial-check | Latest `out/candidates/cache2_v2_all14/`; 8,429,568 phase-sensitive comparisons, zero mismatches. Official verification pending. |
| Earlier group-15-only −2 splice accepted syntactically by lead | lead-reported static check | LEAD_NOTES 17:50: Q892, full static T395673; official run in progress. Superseded by latest −3/group. |

## Methods

Stream the decompressed circuit; inspect word-level structure, quantum and classical interfaces, and tower-field arithmetic. Develop exact local transformations and compare in kickmix with phase tracking and several measurement seeds before proposing splices. Preserve the 892-qubit peak.

## Results

- Decompressed text is available under `bundle/dqi_block_testbed/pub/`; all processing of the 5.8-million-line section streams from disk. The extracted 50,336-line group 15 block is small enough for local analysis.
- Standalone phase-sensitive kickmix comparison harness created (`out/analysis/compare.py`); self-check passed 1,024 shots, checking all quantum outputs, written classical bits, and global phases.
- Located canonical field encoding: u low qubits = [859,871,865,882,844,887,861,849,845,874,881,883], high = [848,875,856,873,868,867,863,854,879,851,841,877]. At the supplied start boundary high bits are complemented by the preceding 12 X gates. On all 256 supplied snapshots, final work field equals inverse(u), and S60/61 equals x times inverse(u).
- First concrete replacement: retain two temporary norm covectors in existing idle zero work qubits q852/q886, then replace a 15-Toffoli norm kernel with a rank-13 quotient kernel. All measurements/classical operations stay in order; caches are cleared with CNOTs. Candidate and provenance: `out/candidates/cache2_g15/`.
- Exact tensor-equality certificate and exhaustive 4,096-value scalar cache-coordinate check completed. Standalone random comparison: 100,352 shots per seed (1,19,507), all 892 quantum outputs, all touched classical bits, and global phase agree. This is not an official cost claim.
- Boundary clarification: S62/63 at the first stated line has already been square-root transformed by preceding Clifford gates. Its output is `(input_L * Df)^2 XOR h0`, independently confirmed on all 256 supplied snapshots.

## Negative results

- Generic Boolean-polynomial common-product reuse, cap 128: complete scan, zero removable CCX/CCZ gates. This is a bounded search, not an optimality claim.
- A 50-million-step rank search for the full 42-Toffoli multiplier found no reduction (with rank-44 intermediate states). Partial-output rank search succeeded: 14 initial terms -> 13.
- Five-bit retention around the final phase cleanup did not linearly reconstruct the later norm: sampled row spaces have different ranks (19 versus 18). This proposed larger rewrite was not emitted.
- Higher expansion caps (256 and 1,024) exhausted process memory before finishing; no savings before termination. Subsequent symbolic experiments must bound intermediates and caches more tightly.

## Resource log

Environment limit from briefing: 2 vCPU, approximately 1 GB RAM. All work stays under `/home/user/work/`. Created `/home/user/work/venv` with Python 3.13, kickmix 1.0.0, NumPy and SciPy. No official verification run. Current milestone: 2026-11-06 17:56 UTC. Re-read updated LEAD_NOTES in full; substitute lineage source and full forward extract are now available.

### Generalized milestone (17:56 UTC)

- The larger quotient basis [34,20,5,10,18,32] makes three original bilinear terms vanish; rank 12 is attained exactly (15 -> 12). A slice-rank/Griesmer certificate proves this quotient rank optimal, preventing wasted searches for rank 11 in the same model.
- All 14 source subcircuits (groups 3–16) are exactly isomorphic. Delivered per-group KMX files, interface specs, source/replacement hashes, splice ranges, exact formal identities, tensor certificate, and provenance in `cache2_v2_all14`.
- Validated all groups at three HMR seeds on both random and deliberate zero/one-scalar interfaces: 602,112 shots per group, all quantum/classical/phase outputs agree.
- Larger five-cache linear reconstruction did not work: retained inversion helpers are not linear combinations of the later norm. This candidate was rejected.
- A truth-table-guided general CSE pass (8,192 deliberately mixed random/edge shots) found no direct removable CCX/CCZ/CSWAP gates. No unproved sampled rewrite was emitted.
- Web research tools are unavailable (401 on both routes). Local source inspection continues; no outside facts are assumed.

## Next steps

1. Independently inventory the original block and establish a standalone simulation harness.
2. Inspect exact arithmetic and phase-correction structure for avoidable Toffolis.
3. Validate any replacements on at least 100,000 interface-consistent random inputs and multiple HMR seeds; then generalize.
