# Current status — 2026-11-07 UTC

**No candidate found yet.** The earlier screens below used Sol-B `hmr_tail_hoist_v1` / public `c17971af`, at cost 97,499.06; they do not establish results for the current base. Per the updated lead notes, the active base is `/home/user/work/bundle/inv_syed/syed_hoist.kmb` (Q=62, official full-domain PASS at two salts, cost 96,709.483–96,709.875; 41 rotation features). The current KMX is `/home/user/work/bundle/inv_syed/syed_hoist.kmx` (SHA-256 `dbe7da94d0a5ea79ba316221e6c85a1a2ebb71937f0eab6072fb5da2f995ed77`).

The old-base five-deletion sweep was stopped when the active base changed: approximately 31.5 million of 1.082 billion combinations had been checked, with no hit. It is **not complete** and is not a result about `syed_hoist`. No files in the circuit were changed and no candidate or official verifier run has been produced. Current work is remapping and exact-screening the Syed base's lookup and high phase; all detailed negative claims below are explicitly historical old-base findings unless they say otherwise.

---

# invsqrt high-stage and shared-lookup investigation

**Status:** no improved candidate yet; exact screens have ruled out several local families.

**Completed:** exact differential sweep of all 32,795,126 four-CCX lookup deletion sets; no boundary-preserving set was found.

**In progress:** exact differential sweep of all 1,082,239,158 five-CCX lookup deletion sets; about 29 million checked, no match.

## Executive summary

Starting from `hmr_tail_hoist_v1` (Q=62, cost 97,499.06), I investigated the 169-CCX shared lookup and high-stage phase logic. The lookup output contract has 39 independent Boolean functions over the 8-bit address, and the existing 169 products have no simple affine redundancy. Multi-output Shannon screens were far above the baseline (best 817 ANDs over random affine address bases; 812 with a low-degree output basis). The high-stage tests found no affine CSWAP simplification, no one-Toffoli compression of 16 paired swaps, and no one-product replacement for four two-CCX feature blocks. There is no candidate to verify.

## Claims table

| Claim | Evidence level | Result |
|---|---|---|
| Lookup boundary has 39 nonzero scratch functions; constant + 8 address bits + outputs have rank 48 | partial-check | Exact 256-address truth tables in `bundle/sol_decomp/builder/truth_14104.json` |
| Each of the 169 lookup AND products is independent of prior products modulo the 8 address inputs and constant | partial-check | Exact GF(2) rank 169 for products; rank 178 including address inputs and constant (`out/tools/analyze_lookup_rank.py`) |
| No lookup CCX product is affine in the then-live wires at its node | partial-check | Exact 256-address simulation (`out/tools/analyze_lookup.py`) |
| Fixed-order Shannon lookup synthesis is uncompetitive | estimate | 2,000 variable orders; best 820 ANDs (`out/analysis/shannon_lookup_random.json`) |
| Random affine-monomial lookup resynthesis does not shrink the shared monomial support | estimate | 2,000 affine input maps all retained 247 nonlinear monomials (`out/analysis/lookup_affine_monomial_basis.json`) |
| No affine replacement for 36 early high-stage CSWAPs | partial-check | Exact all-valid-input basis truth vectors, 15270–15639 (`out/analysis/external_affine_cswaps_early.json`) |
| No one-Toffoli affine compression for 16 paired high-stage q28 CSWAPs | partial-check | Pairwise nonlinear deltas have residual rank 2 modulo all live affine functions (`out/analysis/cswap_pair_residual_rank.json`) |
| Four two-CCX high-phase target blocks do not combine to one affine product with factors searched up to 3 wires | partial-check | Exact all-valid-input truth vectors (`out/analysis/high_pair_factor_w3_all.json`) |
| No affine output-basis/variable-order Shannon reduction | estimate | Best 817 ANDs under random GL(8) address bases; 812 for a basis with 2 degree-5, 28 degree-6, 8 degree-7, and 1 degree-8 outputs (`out/analysis/shannon_gl_lookup.json`, `out/analysis/shannon_lowdegree_basis.json`) |
| No affine update replaces those four blocks | partial-check | Exact all-valid-input span check (`out/analysis/high_affine_and_updates.json`) |
| No single or pair of lookup CCX gates is redundant by deletion | partial-check | Exact replay over all 256 addresses; all 62 boundary wires compared (`out/analysis/lookup_single_removal.json`, `out/analysis/lookup_pair_removal.json`) |
| No lookup CCX deletion set of size one, two, or three preserves the boundary | partial-check | All 790,244 triples plus all smaller sets checked exactly (`out/analysis/lookup_triple_removal.json`) |
| No lookup CCX deletion set of size four preserves the boundary | partial-check | All 32,795,126 quadruples checked by exact differential simulation (`out/analysis/lookup_quadruple_removal.json`) |
| Repeated high-phase q25/q26 target updates do not collapse to one affine-factor Toffoli | partial-check | Full valid domain; factor variables exclude the destination wire (`out/analysis/high_repeated_full_affine_factor_candidates.json`) |
| No one-Toffoli affine-factor replacement for 20 adjacent two-CCX windows or five four-CCX windows | partial-check | Full valid domain; exact affine-factor candidate enumeration (`out/analysis/high_adjacent_ccx_affine_factor.json`, `out/analysis/high_four_ccx_to_one_affine_factor.json`) |
| No one-Toffoli affine-factor replacement for ten three-CCX windows | partial-check | Full valid domain; exact affine-factor candidate enumeration (`out/analysis/high_three_ccx_to_one_affine_factor.json`) |
| No high-phase CCX product is affine in the then-live wires | partial-check | All 70 products checked over the full input domain, with conditional basis gates skipped (`out/analysis/high_affine_redundant_ccx.json`) |
| High-phase CCZ correction branches are live and form first-match selections | partial-check | Exhaustive 65,536 assignments to b388..b403; summed active count is about 1.979 CCZs per shot (`out/analysis/ccz_guard_probabilities.json`) |
| All 70 high-phase CCX gates are unconditional | partial-check | Condition-stack audit over lines 15270–20598 |
| Lower-cost exact candidate | none | No candidate yet |

## Methods

- Replayed the recovered affine/AND lookup over all 256 addresses using truth-table integers and checked it against the supplied boundary truth table.
- Checked each lookup product against the affine span of the other then-live registers; computed global product rank and output rank.
- Measured the nonlinear cost of a multi-output Shannon decomposition over 2,000 randomized address-variable orders.
- Applied a NIST-inspired affine-input monomial screen to the full output span; under 2,000 random affine maps, the union still contained all 247 nonconstant nonlinear monomials.
- Simulated the high-stage basis functions over every valid input `x=1..3,133,452`, ignoring diagonal phases and resetting HMR targets to zero. Checked affine replacement of the high-stage CSWAP swap deltas and factorizations of selected repeated CCX updates. No conditional basis gates occur in the early CSWAP range tested.
- Replayed the complete lookup program 169 times with each CCX omitted once, then 14,196 times with each pair omitted; compared every q0..q61 function at boundary 14104 against the exact supplied truth table.
- Replayed the lookup for every one of the 790,244 three-CCX omission sets, comparing all 62 boundary functions against the exact truth table.
- Exhaustively tested every four-CCX omission set with a 256-address differential simulator; the baseline simulator first matched all 62 supplied truth tables.
- For repeated q25/q26 target updates in the high phase, solved the full affine-factor necessary equations on each aggregate update's support, excluding the target, then checked every resulting affine factor against the full product equation.
- Checked every high-phase CCX product against the affine span of all other live wires at that gate over all 3,133,452 inputs.
- Enumerated all 65,536 assignments to the 16 raw high-stream measurement outcomes and evaluated BIT_STORE and nested PUSH_CONDITION semantics at each conditional CCZ.
- Audited the condition stack at every high-stage CCX; none occurs inside a classical condition block.
- Enumerated all adjacent same-target CCX pairs with no intervening use or reset of the target, then tested all affine factors over the other live wires. Also tested each four-CCX uninterrupted same-target run as a single product update.
- Tested all ten three-CCX subruns in those uninterrupted same-target blocks as single product updates over the full valid input domain.

## Results

No cost-reducing rewrite was found. All tests are exact for the finite truth-table/input domain specified above; none produces a circuit candidate or official-verifier result. The baseline 41 rotation features remain unchanged because no circuit was edited.

## Negative results

- Lookup rank: the 169 current AND products are linearly independent modulo the address inputs and constant (product rank 169). At each current lookup node, its product is not in the affine span of then-live wires. The 39 output functions span rank 48 with the eight address functions and constant, so a linear compression of the boundary is unavailable.
- The output ANFs contain 5,043 terms in total and use all 247 nonconstant monomials of degree at least two. A direct shared monomial network needs at least those 247 product monomials before output XORs.
- The output span contains no degree-0 through degree-4 function, only two independent degree-5 combinations, 30 degree-6 combinations, and 38 degree-7 combinations. This does not expose a cheap hidden basis.
- A randomized affine-input monomial resynthesis screen found no sparse basis: every one of 2,000 maps kept all 247 nonlinear monomials in the combined output support, so the direct monomial-network proxy remains 247 ANDs.
- A shared Shannon decomposition over 2,000 variable orders has best cost 820 ANDs. Random affine address-basis search improved this only to 817; a low-degree output basis plus 2,000 variable orders reached 812. These are screens, not lower bounds, and remain far above 169.
- Across 16 paired `CSWAP q20 q28 q2/q3; CSWAP q27 q28 q0` blocks, the two swap deltas have rank 2 modulo the full affine live-wire span. The pairs cannot be reduced to one Toffoli-equivalent gate plus affine updates in this family.
- No exact affine delta was found for the 36 early high-stage CSWAPs. Four feature-bit blocks with two CCX updates to a clean q28 target each did not factor as a single product of affine wire combinations when one factor was searched through XORs of up to three live wires and the other through the full live affine span. Their combined update was also not in that affine span.
- Deleting any one lookup CCX changes the 14104 boundary. Exhaustively deleting each pair among 169 CCX gates (14,196 pairs) also changes at least one boundary function; no one- or two-gate deletion is available.
- Exhaustively deleting each triple of lookup CCX gates (790,244 triples) also changes at least one of the 62 boundary functions. No one-, two-, or three-gate deletion preserves the current lookup contract.
- Exhaustively deleting each quadruple of lookup CCX gates (32,795,126 sets) also changes the boundary; no deletion set of size at most four preserves the lookup contract.
- The q25 (17178, 17255) and q26 (17728, 17821) repeated-product windows do not factor into a single Toffoli update with affine factors over the other 61 wires. An initial full-span result that included the target itself was discarded as a self-reference.
- None of 20 adjacent two-CCX windows on q20, q25–q28, q41, and q50 factors as one Toffoli with affine controls over the other live wires. The four-CCX runs on q20, q25, q26, q27, and q41 also have no such one-product representation.
- None of the ten three-CCX subruns on q20, q25, q26, q27, or q41 factors as one affine-product update.
- None of the 70 high-phase CCX products is an affine combination of the other live wires. Under the all-false branch for later classically conditioned basis gates, there are five repeated product functions, but their destination values are erased by intervening HMRs and no current live wire carries the product at the later use.
- The 14 high-phase conditional CCZs are not dead: their nested guards select the first active branch. Across the 16 raw measurement bits, their guards sum to approximately 1.979 CCZ executions per shot; the branch-phase screen found no direct Z/CZ replacement.
- All 70 CCX gates in the high-phase region are unconditional, so no conditional execution probability can reduce their Toffoli cost.
- These screens do not prove that the full lookup multiplicative complexity is 169, nor exclude higher-weight factors, whole-stage phase rewrites, or a different global AND basis.

## Resource log

- 2026-11-07 UTC: read briefing, baseline Sol-B documentation, and decompilation architecture.
- Exact lookup truth-table/rank screens: under 1 s each, negligible memory.
- Shannon variable-order screen: 2,000 orders, 23 s; randomized GL(8) input bases: 2,000 trials, 28 s; low-degree output-basis screen: 2,000 orders, 23 s.
- Random affine-monomial support screen: 2,000 transforms, 21 s.
- High-stage full-valid-domain CSWAP and CCX truth-table screens: under 1 s per simulation; four weight-3 factor searches, about 53 s total.
- Lookup CCX deletion tests: 169 single removals in under 1 s; all 14,196 pairs in 15 s. Full-span high-stage factor check: about 12 s for both windows.
- Lookup triple-deletion sweep: 790,244 exact replays in 847 s, no boundary-preserving deletion.
- Lookup quadruple-deletion sweep: 32,795,126 exact differential replays, no boundary-preserving deletion.
- Full-affine adjacent-pair scan: 20 windows in 79 s; four-CCX aggregation scan: five windows in 32 s.
- Full-affine three-CCX aggregation scan: ten windows in 58 s.
- High-phase live-span product check: 70 CCX products over the full input domain, about 1 s.
- Conditional CCZ guard enumeration: 65,536 outcome assignments, under 1 s.
- No official verification jobs launched because no candidate exists.

## Next steps

- Search for a wider exact Boolean factorization or an output-basis resynthesis with AND count below 169.
- Examine high-stage measurement-conditioned phase rewrites while preserving each rotation feature exactly.
- Check new instructions in `bundle/LEAD_NOTES.md` when its modification time changes.
