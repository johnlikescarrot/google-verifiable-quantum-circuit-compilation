# inv-fix research report

## Executive summary

## Latest lead baseline update

- Re-read `/home/user/work/bundle/LEAD_NOTES.md` after its mtime changed at 12:49 UTC. The team best is now `bundle/inv_syed/syed_hoist.kmx` (Q62, official cost 96,709.483/96,709.875 at two salts), and the notes direct fresh exact gains to be rebuilt there. The current prompt’s requested research baseline remains hmr_tail_hoist_v1; its negative certificates are retained as such. I have completed a fresh full-domain frequency map on syed_hoist before porting any search.

The requested research base is Sol-B `hmr_tail_hoist_v1` (Q62; official mean Toffoli 1277.47466/1277.47512 at two salts; cost 97499.06/97499.09). After the lead’s refreshed notes, fresh exact gains must be ported to current team base `syed_hoist`. The full conditional region on hmr_tail_hoist_v1 is instrumented. It contains 279 static conditional Toffoli-like operations: 271 inside `PUSH_CONDITION` scopes and 8 inline guarded CCZs. Over two full-domain one-shot-per-input sweeps, these gates contribute 85.46899 mean executed Toffolis. Several exact merge and zero-phase hypotheses have been rejected. No candidate change is claimed yet.

## Claims table

| Claim | Evidence level | Evidence |
|---|---|---|
| Baseline is the requested hoist_v1 candidate | inherited official-verify | `/home/user/work/bundle/inv_solb/candidates/hmr_tail_hoist_v1/verify_{a,b}.json` |
| Conditional execution frequencies and mean weighted count | partial-check / instrumented full domain | `/home/user/work/out/conditional_frequency.json`, 3,133,452 inputs per salt, two salts |
| Sampled-zero CCZ phase terms are removable | rejected exactly | All 32 screened CCZ phase terms have valid-domain, all-HMR-outcome counterexamples; `/home/user/work/out/zero_ccz_exact_certificate.json` |
| Direct CCZ fix-up merge/cancellation found by sampled signatures | none | All 15 sampled-equal guarded phase pairs have exact counterexamples; `/home/user/work/out/ccz_cancellation_exact.json` |
| Nearby-bit CCZ guard narrowing | no exact candidate yet | All 38 selected one-bit candidates, plus 30 alternate flags at the two high-value sites, have exact valid-domain counterexamples. |
| Any exact rewrite | none yet | Search ongoing |

## Methods

Read `/home/user/work/bundle/BRIEFING.md`, the Sol-B README/report, `sol_decomp/builder/ARCHITECTURE.md`, and refreshed `/home/user/work/bundle/LEAD_NOTES.md` (12:49 UTC). The initial search is on hoist_v1 per this mission prompt; fresh candidate work follows the refreshed instruction to use syed_hoist. The frequency instrument adds separate classical marker bits after conditional CCX/CCZ/CSWAP gates and resets each marker per shot; it does not change the source circuit or official verifier. Exact rewrite certificates must establish equivalence for every input and HMR outcome. Official verification is required at two salts.

## Results

### Price of candidate ideas

Prices below use full-domain guard-frequency measurements (averaged over two salts). `p` is the measured execution frequency for the specific gate. One Toffoli-equivalent costs 62 score units at Q62.

| Idea | Exact marginal price | Measured scope/cap on hoist_v1 |
|---|---:|---:|
| Merge two phase fix-ups for the same polynomial under guards `a,b` | Exact saving = `p(a)+p(b)-p(a XOR b)` mean Toffolis; independent fair guards give 0.5 mean / 31 cost units per pair | 126 conditional CCZs contribute 29.47671 mean (1827.56 cost units). A 50-pair idealization saves 25 mean / 1550 units. Only four duplicate physical CCZ operand triples exist, and each pair has intervening updates to those wires, so no direct merge is currently safe. |
| Reduce a conditional CCZ to conditional CZ | Save `p` mean / `62p` score units if a control is provably fixed in the active branch | All 126 conditional CCZs contribute 29.47671 mean; ideal ceiling 1827.56 score units if every cubic phase can be reduced exactly. |
| Reshape conditional branches | Exact saving = decrease in the sum of gate execution probabilities, times 62 | The entire conditional region contributes 85.46899 mean (5299.08 score units); this is the ceiling from eliminating all existing conditional Toffoli-like work. |
| Narrow a CCZ guard using a classical flag | Save `p(G)-p(G AND B)` if `G AND phase(q1q2q3)` implies `B` (or the complemented bit), proven for all valid inputs and HMR outcomes | A two-salt screen found 38 CCZ sites with a positive sampled saving, totaling 1.32069 mean if independently valid. Exact implication checks are running; this is not yet a gain claim. |
| Other exact conditional-block rewrite | Per removed gate: measured `62p` score units; total rewrite price is the sum of old-minus-new weighted gate counts | Same 279 gates and 85.46899 mean weighted budget. |

These are prices and ceilings, not gain claims. Frequency data is empirical across two salt streams; rewrite correctness will not rely on sampled outcomes.

### Conditional-gate frequency measurement

The two sweeps cover all 3,133,452 inputs once each at salts `inv-fix-frequency-a` and `inv-fix-frequency-b`. Mean conditional executions were 85.47002060 and 85.46795994; combined mean is 85.46899027. Adding the 1,192 unconditional static Toffolis gives 1,277.46899, close to the inherited official baseline mean 1,277.47466/1,277.47512.

| Public stage | Conditional static gates | Measured mean executed | Types |
|---|---:|---:|---|
| High phase | 14 | 1.97849 | 14 CCZ |
| Outer arithmetic | 195 | 68.99792 | 70 CCZ, 125 CCX |
| Inner uncompute | 7 | 2.99972 | 3 CCZ, 4 CCX |
| Uncompute / normalization reversal | 63 | 11.49286 | 9 CCZ, 54 CCX; includes 8 inline-guarded CCZs in addition to the 55 `PUSH_CONDITION` gates |
| **Total** | **279** | **85.46899** | **126 CCZ, 153 CCX** |

The detailed gate rows, exact guard stacks, and per-salt hit counts are in `out/conditional_frequency.json`; instrumentation source and marker-only KMX are in `out/`. The report's public-stage grouping follows the inherited stage boundaries; hoist_v1 source lines are retained per gate in the frequency JSON.

## Syed-hoist current-base measurements

- Two full-domain one-shot-per-input instrumentation runs on `bundle/inv_syed/syed_hoist.kmx` recorded 231 conditional Toffoli-like gates (134 CCX, 97 CCZ) and mean executed count 81.744596 (`out/syed_hoist_conditional_frequency.json`; per-salt 81.741524 and 81.747668).
- A full-domain q-control sample probe found nine rare CCZs with q23 apparently fixed to zero across 6,266,904 sampled input/shot pairs. Exact SAT found valid all-HMR counterexamples for all nine at x=11228 or 12357; none are safe deletions (`out/syed_control_probe.json`, `out/syed_fixed_controls_exact.json`).
- A broad 1,368-predicate all-control constant screen on hmr_tail_hoist_v1 refuted 612 predicates before the combined exact query returned unknown/canceled with 756 unresolved; no control was certified (`out/conditioned_known_controls_exact.json`). This is partial, not a proof that the rest are nonconstant.

## Current exact-search milestone

- Counterexample-guided affine synthesis for the high-value CCZ at hoist_v1 line 29037 found seven parity filters over classical bits b24320..b24338 and b61001/b61003. An exact SAT query proves each filter is 1 whenever the original gate guard and CCZ phase monomial are both 1 (`out/ccz_affine_filters_exact.json`, 3.24 s, 25,248 symbolic constraints). This makes each filter a valid guard for a phase-only narrowing rule. A second exact query proves each filter is already implied by the original guard (`valid_x AND guard AND NOT(filter)` UNSAT), so this transformation cannot narrow the branch. The two-salt full-domain probe agrees: every filter retained exactly the original count (1,565,941 and 1,567,488 hits per salt), with zero mean savings (`out/ccz_affine_filter_frequencies.json`). This candidate is a negative result.
- The affine candidates were seeded from 201 sampled phase-support patterns, but their safety claim is from SAT over every x in the valid domain and independent symbolic HMR outcomes, not from the sample. The projected DNF CEGIS search is continuing at 12 local bits.

## Negative results

- Direct identical-operand CCZ merge scan: four repeated CCZ operand triples among 126 conditional CCZ gates. In every pair, intervening operations update at least one operand, so the two physical monomials cannot be merged by merely XORing their guards. This excludes only direct duplicate-term merges, not Clifford-frame or algebraic relations.
- A full-domain sample screen found 32 conditional CCZ terms whose guarded phase contribution was zero on 6,266,904 sampled input/shot pairs. An exact SAT partition check then found valid counterexamples for all 32; there are no exact zero-phase deletions in that set. The counterexample x values are in `out/zero_ccz_exact_certificate.json`.
- Pairwise signature ranking gave sampled rank 94 for 126 conditional CCZ phase terms, with 32 zero rows and no other sampled linear dependencies. This is only a discovery screen, not a proof of independence outside the samples.
- The highest-value sampled-equal CCZ pair (lines 29046 and 48763) is not a valid direct merge. Exact one-sided checking found the counterexample `x=2`; the two guards and phase operands differ there. Four repeated physical CCZ triples were also checked in the intervening Clifford frame, and each set admitted a counterexample.
- A classical guard-narrowing probe covered all 153 conditional CCX gates and 2,542 nearby classical-bit snapshots over the full input domain at two salts. It found 184 sampled implications of the form “gate action implies bit polarity,” but every screen left the observed gate activation probability unchanged. These candidates do not lower the measured mean execution count.
- The screen was extended to all 279 conditional Toffoli-like gates, with 5,570 nearby classical-bit snapshots at two salts. It nominated 38 CCZ gates where adding a sampled-correlated bit would lower gate activation, with an independently summed screen ceiling of 1.32069 mean Toffoli (81.88 score units). Several nominated CCZ phase events appeared only 0–2 times across 6,266,904 shots, so every candidate is being checked symbolically before use.
- Exact checking rejected all 38 selected one-bit implications. The stage-limited set through line 29046 had 37 counterexamples, and the late line 48763 flag also failed at x=2. The top two high-value sites (28452 and 29037) additionally had 30 alternate sampled-correlated bit/polarity candidates checked; every one failed (witnesses x=8 and x=2 respectively). This excludes direct one-literal guard narrowing for the screened flags, but not more complex filters.
- The exact guarded-phase cancellation test checked all 15 sampled-equal CCZ pairs using `guard1*phase1 XOR guard2*phase2`. All 15 are invalid for at least one valid input and HMR assignment; counterexample x values are in `out/ccz_cancellation_exact.json` (590.7 s). The late-site pair at lines 29046/48763 fails at x=2.
- Repeated conditional CCX operand triples exist, but a structural commutation scan found no pair whose intervening quantum operations commute with the repeated Toffoli and whose condition bits stay stable. This rules out only the direct XOR-guard merge.

## Resource log

- 2026-11-07: Read required briefing and baseline documentation; read updated `LEAD_NOTES.md` (11:15 UTC). No official verifier or source circuit files modified.
- 2026-11-07: Added `out/instrument_conditional.py`; generated `out/hoist_v1_conditional_markers.kmx`. 256-input smoke pass verified marker execution.
- 2026-11-07: Two full-domain one-shot-per-input marker sweeps completed (two salts; 6,266,904 valid shots total), under 10 s combined local runtime. Detailed results are in `out/conditional_frequency.json`.
- 2026-11-07: Captured conditional CCZ phase signatures over 6,266,904 full-domain shots; screen artifacts are in `out/conditional_ccz_phase_signatures.json` and `out/ccz_sig_*`.
- 2026-11-07: Exact SAT rejected all 32 sampled-zero CCZ terms; 32 witnesses and query rounds are recorded in `out/zero_ccz_exact_certificate.json` (77.1 s).
- 2026-11-07: Exact checks rejected the top sampled CCZ merge and all four repeated physical CCZ triples; reports and witnesses are in `out/merge_pair_*` and `out/duplicate_ccz_frame_*`.
- 2026-11-07: Conditional CCX guard-narrowing sample screen completed on two full-domain salts; `/home/user/work/out/ccx_guard_screen.json` contains all sampled candidates and counts.
- 2026-11-07: Extended guard-narrowing probes to all conditional CCX/CCZ operations; two more full-domain salts completed. `out/toffoli_guard_screen.json` records 5,570 classical snapshots; the 38 positive-saving CCZ candidates are screened in `out/certify_ccz_guard_narrowing.py` and its exact-check log.
- 2026-11-07: Exact guard-narrowing checks rejected all 38 selected one-bit candidates (including line 48763 at x=2); 30 alternate candidates for lines 28452/29037 also failed. Witnesses are in `out/ccz_guard_narrowing_early_exact.json`, `out/ccz_guard_narrowing_48763_exact.json`, and `out/ccz_guard_alternates_exact.json`.
- 2026-11-07: Exact guarded-phase cancellation checks rejected all 15 sampled-equal CCZ pairs; `out/ccz_cancellation_exact.json` stores witnesses (590.7 s).
- 2026-11-07: Synthesized seven exact affine phase-support filters at line 29037 and proved all safe with one UNSAT query; all seven are also implied by the original guard and retained the same full-domain activation count on two salts, so no gain. Artifacts: `out/ccz_affine_filters_exact.json`, `out/ccz_affine_filter_frequencies.json`.
- 2026-11-07: The 1,368-predicate exact SAT screen on hmr_tail_hoist_v1 refuted 612 predicates, then returned `unknown (canceled)` on 756 remaining; no exact fixed control was certified. This is an incomplete screen, not a negative proof. Artifacts: `out/certify_conditioned_known_controls.py`, `out/conditioned_known_controls_exact.json`.
- 2026-11-07: Completed two full-domain frequency runs on the refreshed syed_hoist base: 231 conditional gates, mean 81.744596. `out/syed_hoist_conditional_frequency.json`.
- 2026-11-07: Syed control-value probe identified nine sample-constant q23 controls; exact SAT rejected all nine at x=11228/12357. Artifacts: `out/syed_control_probe.json`, `out/syed_fixed_controls_exact.json`.
- 2026-11-07: Full-domain q-control/classical-flag relation screening on syed_hoist examined 4,914 nearby classical snapshots for all 231 conditional gates. Three apparent equality relations were found in samples; exact SAT refuted all three at x=12768. `out/syed_control_bit_relation_probe.json`, `out/syed_control_bit_relations_exact.json`.
- 2026-11-07: Projected phase-support CEGIS at line 29037 is enumerating exact reachable local-bit patterns for k=12; after 715 s it had 1,334 patterns and remains active (`out/ccz_projected_filter_search.log`).

## Next steps

1. Continue the projected classical-support CEGIS search for line 29037; it has covered 1,334 unique exact phase-support patterns at 12 local bits so far.
2. Exact-screen every conditional Toffoli control for a constant value under its gate guard; if empty, test equality to nearby classical measurement flags to reduce CCX/CCZ degree.
3. For any exact candidate, save the KMB, patch, provenance/hash, local certificate, and two official full-domain verifier JSONs in `out/candidates/<name>/`.
