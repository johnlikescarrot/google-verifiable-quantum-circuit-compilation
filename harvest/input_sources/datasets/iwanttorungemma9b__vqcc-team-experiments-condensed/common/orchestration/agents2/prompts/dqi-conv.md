## Mission dqi-conv (task dqi): cut the deferred-phase repayment in the convert / unconvert sections of the public-best DQI circuit
Public best: Q 892, static Toffolis 395,675 (mean 395,393), cost 374,767,710,993.6 (sha b4bbf86d…; source not public). Testbed in
/home/user/work/bundle/dqi_conv_testbed/: convert.kmx.xz and unconvert.kmx.xz (the two sections as text, full-circuit line ranges in
section_lines.txt; decompress with `xz -dk`, stream them — never load all lines as Python objects), convert.segs.json / unconvert.segs.json
(chunk-by-chunk Toffoli breakdown by a previous agent), unsynth_agent_negative_result.json (its findings). Facts: convert 60,687 vs
unconvert 62,558 Toffolis; both visit levels in the same order (aligned_route sizes 192…48…48…192); single-inverse level steps match within
+1 Toffoli/level, but TWO-inverse level steps cost +106–128 more per level in unconvert (≈ +1.5 k over 13 levels; ends +476, middle +334).
Likely cause: the forward pass defers the phase fix for each measured inverse/flag (measurement-based uncomputation) and settles it when
the value is recomputed; unconvert is the last recomputation and must pay those fixes and flag clears immediately. Your job: find a cheaper
exact way to settle those phases (e.g. folding them into Clifford corrections where the needed values are still available, merging fixes
across levels, using phase-kickback on values held anyway), without adding qubits (all 52 work qubits are live at the section peaks;
1 qubit ≈ 886 Toffolis). Prove block equivalence (algebra + standalone simulation of original vs new blocks on ≥ 10^5 random
interface-consistent inputs and several HMR seeds). Deliver replacement blocks as kmx text with exact line ranges; the lead splices them into
the full circuit and runs the official verifier at full size (write `LEAD REQUEST: …` at the top of REPORT.md when ready).
