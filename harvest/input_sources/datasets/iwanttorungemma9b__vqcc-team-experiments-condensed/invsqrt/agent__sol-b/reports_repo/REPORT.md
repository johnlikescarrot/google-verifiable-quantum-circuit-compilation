CANDIDATE READY: /workspaces/dfthc_work/sol_inv2/out/candidates/lead_13b5bf7a_base/invsqrt.kmb cost 95492.83570623
LEAD REQUEST: resync sol_a with the current lean_factored_q56_v2 builder for integration of the new clean 22-bit normalizer.
LEAD RESULT: out/analysis/compact_normalization/normalize22_mbu.kmb — exact clean 22-bit code, q23 cleared, 91.75 forward / 189.75 paired mean Toffolis (latest reuse/cone variant); full-domain/all-outcome zero-phase proofs included. Module, not a complete invsqrt submission.

# 61-qubit invsqrt research

_Started 2026-11-07 03:04 UTC; updated 2026-11-08 01:52 UTC. New lead base locally verified; Q61 work resumed._

## Executive summary

**Best complete submission:** `out/candidates/lead_13b5bf7a_base/invsqrt.kmb`, Q62, local official costs **95,492.83350004 / 95,492.83791243** at two full-domain salts (mean 95,492.83570623). SHA-256 `13b5bf7a18bce52a19c17e929869b852c0a1bb58d1d49bd7781570cc9ca762c9`. Its exact all-input/all-outcome basis and 41-feature audit passes 3,133,452 inputs and 858 HMR outcomes, with no rotation errors, final basis errors, or dirty resets.

The staged 95621d7e public baseline passes both local full-domain salts at 96,020.14794686 / 96,019.24689013. Its full-input/all-outcome audit covers 869 HMR outcomes and all 41 rotation features. A structurally certified retiming moves 541 terminal measurements and reduces 62-live intervals from 99 to 67. Six retained-carry caches then pass exact full-domain/all-outcome identity checks with zero rejects and save exactly 1.75 mean Toffolis, or 108.4048 official score points versus the new baseline mean. The composed candidate passes all 3,133,452 inputs at both official salts and an exact 875-outcome basis/feature audit. Attribution for Syed Asad Ali V11, Hosen42, and the Maoxin/Ozer credit chain is preserved in the candidate directory.

No complete Q61 circuit exists yet. The 13b5 base is now the width target. Its long prefix peak `[2487,14767]` remains unresolved: 78 sampled idle-wire nominations were exact-certified, but none spans that interval. The q20 retime is exact and costs +2 Toffolis; it removes one later peak, but remains Q62. The old encoded lookup module fails exact transfer to V11, and the fresh compiler has not produced a module. The prior 61-wire suffix and clean 22-bit adaptive normalizer remain components.

## Claims table

| Claim | Evidence level | Evidence |
|---|---|---|
| 13b5bf7a base costs 95,492.83 / 95,492.84 at Q62 | official-verify | Local full-domain `verify_{a,b}.json`; both 3,133,452 inputs, matching KMB SHA |
| 13b5bf7a base preserves basis and all 41 rotation features for every input/outcome | partial-check | `lead_13b5bf7a_base/exact_basis_and_features.json`: 3,133,452 inputs, 858 HMR outcomes, zero errors or dirty resets |
| q20 target-only retime preserves basis/features and removes the first q20 peak for +2 Toffolis | partial-check | `lead_13b5bf7a_q20_retime_v1_basis_full.json` and exact liveness; all 3,133,452 inputs / 858 outcomes; Q62 |
| q20 target-only retime passes two official full-domain salts | official-verify | `lead_13b5bf7a_q20_retime_v1/verify_{a,b}.json`: 95,617.07416305 / 95,617.04632347, matching KMB SHA |
| q29 late eviction preserves the full contract and removes four late 62-live intervals | partial-check | `lead_13b5bf7a_q29_v1/exact_basis_and_features.json`, `exact_liveness.json`; 3,133,452 inputs, 859 outcomes, 101 to 97 intervals; +1 Toffoli, Q62 |
| q29 late eviction passes two official full-domain salts | official-verify | `lead_13b5bf7a_q29_v1/verify_{a,b}.json`: 95,554.99105982 / 95,554.54954420, matching KMB SHA |
| q58 high-phase eviction passes exact audit and two official salts | partial-check + official-verify | `lead_13b5bf7a_q58_v1/exact_basis_and_features.json`, `exact_liveness.json`, `verify_{a,b}.json`; 3,133,452 inputs, 859 outcomes, 101 to 90 intervals; scores 95,926.92924684 / 95,927.21888140, +7 Toffolis |
| q29 + q58 composition passes two official salts at Q62 | official-verify | `lead_13b5bf7a_q29_q58_combo_v1/verify_{a,b}.json`: 95,989.11161887 / 95,989.16690231; exact SHA match |
| q58 + q29 + q20 releases compose exactly, reduce full-width intervals 101 to 85, and cost +10 Toffolis | partial-check | `lead_13b5bf7a_q20_q29_q58_combo_v1/exact_basis_and_features.json` and `exact_liveness.json`; 3,133,452 inputs, 860 outcomes, zero errors |
| q58 + q29 + q20 width composition passes two official salts at Q62 | official-verify | `lead_13b5bf7a_q20_q29_q58_combo_v1/verify_{a,b}.json`: 96,113.16421135 / 96,113.07875352; exact SHA match |
| Packed suffix after boundary 35,366 uses q0–q60 and preserves the full contract | partial-check + official-verify | `lead_13b5bf7a_q20_q29_q58_packed_v1/exact_basis_and_features.json`, `exact_liveness.json`, `verify_{a,b}.json`; 3,133,452 inputs, 860 outcomes; full circuit remains Q62; scores 96,113.12725019 / 96,112.65249328 |
| 78 nominated idle-wire releases on 13b5bf7a pass exact boundary checks | partial-check | `lead_13b5bf7a_width_exact_certificates.json`, all inputs and independent outcomes, 78 certified / 0 rejected |
| The first long peak has only q56=q58 as an affine relation at entry; rank reaches 63 after line 2572 | partial-check | `lead_13b5bf7a_prefix_rank_liveness_full.json`: rank 62 at 2487/2571, rank 63 at 2572/2573; no always-zero wire |
| Old encoded lookup module transfers to V11 | rejected | `lookup61_13b5_port_seed31_proof.json`: 39 basis mismatches and 2 phase terms over the 256-address/all-outcome interface |
| Lead-stacked 3d28bec6 candidate costs 95,849.60 / 95,849.50 at Q62 | official-verify | Local full-domain `verify_{a,b}.json`; matching KMB SHA and 3,133,452 inputs each |
| Lead-stacked candidate preserves basis and all 41 rotation features for every input/outcome | partial-check | `lead_3d28bec6_basis_full.json`: 3,133,452 inputs, 875 HMR outcomes, zero errors or dirty resets |
| The q29 late-eviction component passes both official salts and removes four 62-live intervals | official-verify + partial-check | `lead_stacked_q29_width_v1/verify_{a,b}.json`, `exact_basis_and_features.json`, and `exact_liveness.json`; +1 expected Toffoli, Q62 |
| The q58 prefix-release component passes both official salts and keeps q58 zero through the first 649 peak instructions | official-verify + partial-check | `lead_stacked_q58_prefix_v2/verify_{a,b}.json` and `exact_basis_and_features.json`; 876 outcomes; rank-five reload nets +4 expected Toffolis, Q62 |
| No additional retained-carry cache found on lead-stacked base | estimate | `lead_3d28bec6_cache_screen_routed_quadratic_branch_screen.json`, 9,237 trajectories, zero nominations |
| All 40 sampled free-quadratic CCZ rewrites fail exact identity on lead-stacked base | partial-check | `lead_3d28bec6_free_quadratic_phase_certificate.json`, full input domain/all outcomes; 40 counterexamples |
| 97 sampled idle-wire width nominations on lead-stacked base pass exact boundary checks | partial-check | `lead_3d28bec6_width_certificates.json`, all inputs/outcomes; 97 certified, 0 rejected |
| No sampled idle-wire nomination spans the long prefix peak on lead-stacked base | estimate | `lead_3d28bec6_width_screen.json`; 283 intervals screened, 97 nominations, none cover 2,535–14,398 |
| Lookup address registers q14–q21 match all 256 selected rows at lines 14,700, 15,270, and 15,584 | partial-check | `public_95621d7e_lookup_truth_extract.json`; selected representative inputs, all HMR outcomes; q16 differs at 14,104, q20/q21 are consumed by 15,964 |
| New 95621d7e plus six-cache candidate costs 95,910.94 / 95,911.64 at Q62 | official-verify | `v11_hosen_carry_cache_v1/verify_{a,b}.json`, each 3,133,452 inputs; exact 875-outcome basis/features proof and six phase identities included |
| Staged 95621d7e baseline costs 96,020.15 / 96,019.25 at Q62 | official-verify | `v11_hosen_public_base/verify_{a,b}.json`; both full-domain salts PASS |
| Six new retained-carry identities save 1.75 mean Toffolis | partial-check, exact all-input/all-outcome identities | `pub95621_hoist_cache_exact_disjoint_certificates.json`, 6 certified, 0 rejected, 3,133,452 inputs |
| 541 additional HMR retimings preserve basis/features and reduce 62-live intervals from 99 to 67 | partial-check | `public_95621d7e_extra_hoist_proof.json`, `pub_95621d7e_extra_hoist_basis_full.json`, and liveness companion |
| q29 idle-wire eviction frees four late peaks for +1 mean Toffoli | partial-check | `public_95621d7e_q29_eviction_proof.json`, exact 3,133,452-input/all-outcome basis and feature audit; 67 to 63 peak intervals, still Q62 |
| 121 scoped HMR retimings preserve the 41 features and final basis | partial-check | `pub_95621d7e_scoped_hoist_proof.json` and `pub_95621d7e_scoped_hoist_basis_full.json`; no change to the 67 peak count and no CCX removed |
| 95621d7e preserves the 48-angle sequence from Syed hoist but substantially rewrites the circuit | partial-check | Rotation-anchored comparison in `public_95621d7e_vs_syed_hoist_diff.json`; 53,801 vs 47,889 KMX lines, 869 vs 871 HMRs |
| Staged baseline has Q62 and 47,042 instructions | partial-check | Native kickmix load and dump in `out/public.kmx` |
| Lookup at 14,104 has 39 nonzero scratch functions, all independent modulo address and constant | partial-check | Exact 256-entry truth tables; rank 48 for constant + 8 address + 39 lookup functions |
| Lookup at 15,270 has 35 nonzero scratch functions | partial-check | Exact staged truth table; rank 44 including address and constant |
| Public replay passes all inputs at two salts | official-verify (inherited) | `sol_a/builder/verify_decompile-replay-{a,b}.json`; fresh baseline checks also PASS in `out/analysis/verify_sol2-baseline-{a,b}.json` |
| Even-curvature coefficient family has positive fitted margin | estimate (inherited) | Lead notes and sibling fitted table; arbitrary lookup/frame resynthesis required |
| Q61 lookup module is exactly correct | partial-check | `lookup61_lookahead_seed3_proof.json`: all addresses/outcomes; +26 Toffolis |
| Terminal-measurement retiming saves four unconditional Toffolis | official-verify | `out/candidates/hmr_tail_hoist_v1/verify_{a,b}.json`: PASS, 3,133,452 inputs each, costs 97,499.0599551 / 97,499.0886257, Q62 |
| Coupled lookup/high-phase prefix uses 61 physical qubits | partial-check + official-verify of Q62 bridge | `coupled_prefix61_v3.kmb`; full all-input/all-outcome basis and 41 features exact; Q62 bridge passes two salts |
| Retained carry caches save two additional mean Toffolis at Q62 | official-verify | `hmr_carry_cache_v1/verify_{a,b}.json`, both full-domain PASS; exact seven-cache identities in `measurement_phase_cache_selected_certificates.json` |
| New whole-circuit Q61 improvement | none | No complete Q61 candidate exists yet |

## Methods

Only workspace and /tmp files are used. No network. Official verifier sources are read only. All circuit changes must preserve every input and outcome; sampled traces guide searches but are never called proofs. Full-domain verification at multiple salts is required before claiming a gain.

Build exact register liveness from the recovered stages and symbolic HMR basis analysis. Price scheduling changes by executed Toffoli equivalents and retain immutable artifacts with provenance. Large scratch belongs under `/tmp/sol2scratch`.

## 13b5 base promotion and Q61 continuation (2026-11-08 01:52 UTC)

The lead-supplied `13b5bf7a` KMB is now packaged as `out/candidates/lead_13b5bf7a_base`. Two local official full-domain salts pass at Q62, with scores 95,492.83350004 and 95,492.83791243. The exact basis/feature audit covers all 3,133,452 inputs and 858 independent HMR outcomes. This replaces 3d28bec6 as the best complete circuit in this workspace.

The q20 retiming moves four target-only CCXs and associated CX writes after HMR q25. It passes the exact all-input/all-outcome basis and 41-feature audit, removes the `[17330,17675]` peak from the 13b5 profile, and costs +2 Toffolis. It is a Q62 width component, not a standalone score gain. The q29 idle-window eviction at lines 34,999–36,349 passes the full audit and two official salts (95,554.99105982 / 95,554.54954420); it reduces full-width intervals from 101 to 97 for +1 Toffoli. The q58 high-phase eviction also passes the full audit and two salts (95,926.92924684 / 95,927.21888140), clears 11 intervals for +7. The q58 + q29 + q20 composition passes two local official salts at 96,113.16421135 / 96,113.07875352 and remains Q62.

The refreshed screen covers 227 idle intervals, with 78 nominations exact-certified and none rejected. No nomination covers the long prefix peak `[2487,14767]`. Exact rank snapshots give the only affine relation at entry as `q56=q58` (rank-with-constant 62); the q56 target CCX at line 2572 raises rank to 63, and no wire is zero across all measurement branches. The q58 relation at lines 16,129–16,846 factors into seven reload CCXs and clears 11 high-phase peaks. Composing it with the q29 one-CCX late release and q20 two-CCX retime passes the full audit and leaves 85 full-width intervals, including the original prefix peak. A subsequent physical allocation uses only q0–q60 after boundary 35,366; it preserves the full contract but cannot lower overall width while the prefix remains.

The previous encoded lookup module from the older c179 base does not transfer: its V11 interface check reports 40 basis mismatches, two residual phase terms, and differing HMR counts. The V11 compiler now simulates CSWAP exactly and applies conservative lookahead constraints, but the attempted five-reload schedules fail terminal reconstruction and have not yielded a candidate. These are negative results for the tested module and schedule families, not a general impossibility proof.

Q61 break-even for this base is `C <= 95,492.98 / 61 = 1,565.46`, around +25.25 Toffoli-equivalents over its current `C = 1,540.21`. Current exact releases cost +2 (q20), +1 (q29 late window), and +7 (q58 high-phase window), for +10 total and about 15.25 C left. The lead bridge prices the lookup at +13 and q43 recovery at +5; together with q29/q58/q20 these total +28, about 2.75 over the Q61 break-even budget. Those bridge prices are estimates, and the tested local lookup port is not yet exact. No Q61 cost claim is made.

## New-base transfer and width resumption (2026-11-07 21:44 UTC)

The 95621d7e source is credited in `inputs/pub_95621d7e/SOURCE.md`, `MAOXIN_V3_CREDITS.md`, and `OZER_V23_CREDITS.md`. Its KMB SHA-256 is `95621d7ee3e13d91d27b2ee8627cd96d861a2ce696a0fa3afee2e1e01465316d`. The exact basis/rotation audit passes all 3,133,452 inputs, all 869 HMR outcomes, and all 41 features with no basis errors or dirty resets. Against `inv_syed/syed_hoist.kmx`, the 48 Z_POW angles match in order; rotation wires 23–45 differ (the new stream uses q28 through that range, while the prior stream mostly uses q50). Coarse operation-count differences and hash/rotation details are saved in `public_95621d7e_vs_syed_hoist_diff.json`; large rewrites make a line-by-line diff misleading.

The extra structural pass retimes 541 more unconditional HMRs across target-only X/CX/CCX writes. It converts no CCX on this base, but exact liveness reduces 62-live intervals from 99 to 67. The six carried functions around source lines 29,232–30,096 eliminate six later CCZs; five have 1/4 expected weight and one has 1/2, for an exact total of 1.75 mean Toffolis. Since two cache lifetimes overlapped, the cache at source origin 29,801 was moved from q61 to the independently clean q57 slot and re-certified. The completed candidate scores improve the new public baseline mean by 108.4048.

The refreshed width screen over the retimed base examined 275 idle intervals across the full 0–40,000 line range and produced 97 sampled nominations. Most cover the high-phase peak family and require 6–7 formal ANDs per erase/reload. The low-cost outer relation q29 = q21*q22 is now materialized as an HMR with outcome-conditioned CZ repair and one CCX reload. Its exact all-input/all-outcome basis/feature audit passes; it removes four late 62-live intervals (67 to 63) for +1 mean Toffoli, while the circuit remains Q62. A further 121 HMRs retimed within stable conditional scopes pass the basis/feature audit but do not reduce the 67-peak count or remove a CCX. A long 62-live interval from 2,535 through 14,398 remains uncovered, so no whole-circuit Q61 result is claimed.

The earlier q50 compact-normalization continuation is now recorded: the paired `roundtrip22_q50` module used by `compact_normalization_identity_bridge_v5` has exact full-domain basis and zero-phase proofs and costs 186.75 mean Toffolis. The bridge passes both official salts but is only a validation artifact. A later retained-flag reuse-cone paired module costs 189.75. Exact GF(2) screening of the 256-row adaptive lookup shows target A/R/K table rank 53, joint address/constant/table rank 61, and only 1 of 53 target bits in the existing 35-function lookup span. The screen rejects the current reuse route, not arbitrary table resynthesis; details are in `adaptive_lookup_span_screen.json` and `q50_address_compatibility.json`.

## Lead-stacked base audit and follow-up (2026-11-07 22:14 UTC)

The lead supplied `out/lead_results/inv_3d28bec6.kmb`, derived from the six-cache candidate by atakanaldemir's domain-aware inverse compiler, which removed the identity `CSWAP q23 q6 q28`. The KMB SHA-256 is `3d28bec65de39391dd01da773b02fd13816219ccc32adeec05927d17918b97c2`. It is preserved in `out/candidates/lead_stacked_3d28bec6/` with the lead's provenance, exact local audit, cost profile, liveness, and two local verifier outputs. Local full-domain salts pass at 95,849.60067694 and 95,849.50109157; the lead separately reports 95,849.35 / 95,849.73. The mean of the local salts, 95,849.55088426, is the candidate-ready score above.

The independent exact basis/feature audit covers all 3,133,452 inputs and 875 HMR outcomes. All 41 rotation features and final basis bits match, and there are no dirty resets. The exact liveness profile has 68 intervals with all 62 wires live; the lead's domain-aware deletion did not remove the long 2,535–14,398 prefix interval. A cache screen found zero additional carry caches. A full-domain/all-outcome batch certificate rejected all 40 sampled free-quadratic CCZ replacements, with witnesses in `lead_3d28bec6_free_quadratic_phase_certificate.json`. These results direct the next search back to register scheduling and lookup reuse rather than another screened phase identity.

The cheapest lead-base width relation, q29 = q21*q22, is now materialized in `out/candidates/lead_stacked_q29_width_v1/`. Its phase-repaired HMR release and one-CCX reload preserve all 41 features and the final basis over every input and outcome. It lowers the exact 62-live interval count from 68 to 64 at +1 expected Toffoli. Both official salts pass at 95,911.23846556 / 95,911.01966661; this validates a width component but is not a score improvement. The full 97-candidate certificate shows the other low-cost nominations overlap the same four late intervals; prefix coverage remains zero.

A separate q58 component uses the equality q56=q58 at line 2535 and q58's idle gap before its first later control use. The value needed at line 3144 is a quadratic function with alternating-form rank five on the surviving wires. The exact synthesis holds q58 zero through line 3183, then reloads it with five CCXs while replacing one original CCX, for a net +4 mean Toffolis. A second exact relation shows q58 was already zero before the source copy, so the final form directly HMRs that zero and removes the single full-width gate at the peak start. Full-domain basis/feature checks and two official salts pass; exact liveness still has 68 full-width intervals and the long prefix resumes at lines 3,184–14,811. Both q29 and q58 are validated Q62 width components, not Q61 submissions or score improvements.

## Results

**Historical c17971af result: retained-carry caches.** Seven caches preserve values that the public measures before they are needed again as phase products. The original result m is generated by HMR of the vacated zero wire, with Z(cache) if m preserving the original instrument. Exact identities replace seven later CCZs by CZ/Clifford affine corrections. Each cache is then HMR-erased with quadratic phase repair. Six removed CCZs have expected cost 1/4 each and one costs 1/2, for exactly two mean Toffolis. Full-domain/all-outcome certificates cover all seven, including overlapping lifetimes assigned to distinct physical wires. Both official salts PASS, approximately 97,375. Parent improvement plus caches saves exactly six mean Toffolis versus public.

**Historical c17971af result: terminal-measurement tail retiming.** For arbitrary quantum data and every outcome, `<m_X| X^F = (-1)^(m F) <m_X|`. Move an unconditional HMR before its target-only X/CX/CCX tail, replace those writes by measurement-conditioned NEG/Z/CZ at their original positions, and copy the fresh classical result to the old destination only at the original assignment. A source-structural certificate excludes every intervening read of the measured target. All guards are preserved. This hoists 520 measurements and removes unconditional CCXs at original lines 29,393; 29,601; 30,185; 30,457. The 41 rotation features and angles are unchanged. Both official full-domain salts pass; the resulting Q62 candidate costs 97,499.06 / 97,499.09. This is a systematic four-Toffoli saving, not Monte Carlo noise. Exact whole-schedule liveness and feature proof are next. The rewrite releases q44 before the long reverse-lookup peak and q57/q61 through much of outer arithmetic.

**Coupled Q61 prefix completed.** `coupled_lookup_high_v3` has +16 Toffolis for the initial encoded lookup and +6 for recovery. Both Q62-bridge salts pass at 99,110.98746 / 99,111.05875. Exact all-input/all-independent-outcome checks restore the lookup function and all 41 rotation features. `out/analysis/coupled_prefix61_v3.kmb` is a native Q61 prefix ending at original boundary 16,247, SHA-256 `930e62a0681413fd1e1233042c262eae531baf07bca4e612a22b2901e864892a`; it is not a complete submission.

**Coefficient words streamed.** `streamed_coefficient_words_v1` passes two full official salts; first cost 98,056.83019, Q62. Five coefficient outputs are reconstructed after measuring the previous word with five ANDs instead of four (+5 total). The small helper retiming and last coefficient window cost zero additional Toffolis. The last window has formal quadratic rank four (two ANDs required for its independent-input map); its separate exact two-AND rewrite also passes both salts. These components remove all seven coefficient-decode peaks.

The detailed logical register map is `out/analysis/REGISTER_LIVENESS.md`; options and exact/estimated prices are in `out/analysis/OPTIONS.md`. Exact full-domain basis liveness is in `out/analysis/liveness_full.json`: 99 all-62-nonzero intervals. The first is 3,491..14,104 and a later long interval is 32,625..34,384. Inner curvature arithmetic has spare wires, so curvature-LSB removal does not solve these peaks.

Fresh official baseline checks at salts `sol2-baseline-a,b` both pass all 3,133,452 inputs: costs 97,746.6645024 and 97,746.6821124. Their hashes match the staged public input.

Implemented a **61-wire lookup module** preserving every one of the 43 address/lookup outputs (the other 15 wires are untouched spectators). An exact truth-table/independent-measurement proof has zero basis or phase differences for all 256 addresses and every outcome. The first complete module uses 195 Toffolis versus 169 public (+26). An interval-DP schedule improves this to **186 Toffolis (+17)**, with a second exact module proof (`lookup61_planned_seed7_proof.json`). This exceeds the entire Q61 budget even before other peaks are fixed. A Q62 bridge circuit is retained under `out/candidates/lookup61_bridge_lookahead_s3` for official end-to-end validation, both full-domain salts pass at costs 99,358.5628 and the value retained in the second verifier JSON; it is a negative-cost validation artifact, not a gain.

The module uses HMR to erase a value expressed as a quadratic function of surviving wires, then exact conditioned Z/CZ repair. Those repairs add no Toffolis. Reloading a missing value currently takes five Toffolis; five reloads plus output restoration dominate cost. A target-word eviction schedule skips 73 original updates but reloads 29 times, costing 246 total, worse than the lookahead schedule.

A new early-carry checkpoint releases one register before the next carry is computed. Exact polynomial proofs cover all four full-adder/half-adder combinations and every input/outcome. A full/full checkpoint at 23,543 passes both official full-domain salts, costing 97,777.7079 and 97,778.0627 at Q62, consistent with +0.5 mean Toffoli. It frees a wire over the first outer peak; it does not solve the whole circuit. A full/tail checkpoint at 23,932 also passes two official full-domain salts at 97,777.7151 / 97,778.0734, consistent with +0.5. The first generalized search enumerated 131 placements; extending classical-bit handling and allowing intervening diagonal phases gives 178 candidate placements. Thirty-eight original peak intervals (correct endpoint convention) are covered by at least one candidate checkpoint. New generalized placements still require composition validation.

**A low-phase register reduction is officially validated:** q41 holds `(q21*q29) XOR q21*(q29 XOR q48) = q21*q48`. Remove its four capture CXs, recompute that product only at its sole use with one CCX, and omit its exact HMR/CZ identity. Both official full-domain salts pass (97,809.2294 / 97,808.7285), with 41 unchanged rotations and +1 Toffoli. This releases q41 across **all 15 central low-phase peak intervals**. The validation circuit remains Q62 because other stages still have peaks.

A composed bridge `register_plan_v1` combines the +17 lookup, +1 low stream and 20 disjoint carry checkpoints (two have free borrowed-flag phase identities). It targets 36 original peak intervals. Both official full-domain salts now pass at 99,374.5795 / 99,374.4397. Its exact full-domain/all-887-outcome basis proof passes with no dirty reset or output error. The new schedule has **63** peak intervals, down from 99, exactly the 36 targeted intervals removed; this remains Q62 and is not a gain.

**The high-phase interval has a second validated register reduction.** Lookup q43 is unused from 15,270 through 16,247. Erase it with free exact quadratic phase repair, move q61 into its physical slot, and reconstruct q43 at the first newly clean coefficient wire. A six-Toffoli reload is fitted across all 4,351 reachable address / low-coordinate / flag classes. The whole Q62 bridge `highphase_recompute_q43_v2` passes both official full-domain salts at 98,118.8547 / 98,119.2430. Its high-phase block uses 61 physical wires. Exact all-outcome reconstruction certification is being prepared.

A formal direction analysis finds a 21-dimensional family of lookup-value combinations that the high-phase block does not read nonlinearly or phase individually. This allows an encoded missing word to pass through the stream. A coupled initial-lookup/high-phase schedule has a +16-Toffoli estimated initial schedule versus +17 for the independently restored module; construction and validation are queued. It does not yet establish a target-capable whole Q61 circuit.

Exact function-rank and classical-branch checks cover all peak starts. Twenty-eight have a simple affine relation at their start; most become independent during the interval. None has an always available zero wire across all classical branches. This strengthens the liveness negative result without ruling out nonlinear rescheduling.

## Negative results

- Exact full-domain/all-outcome affine replacement search for every CSWAP nominates zero replacements (`cswap_affine_nominations.json`).
- Thirty finite screens trying to erase coordinate bits 4..13 with quadratic measurement repair fail at three outer boundaries (`input_recycle_screen.json`). This excludes the screened family, not all input encodings.
- Ten exact constant HMR specializations pass both official salts (`constant_measurements_v1`), but give no systematic Toffoli saving. Small apparent score differences among cost-identical circuits are sampling noise.
- The proposed one-AND final coefficient window was rejected by formal quadratic rank four. The implemented two-AND 61-wire window is valid at zero extra cost.
- A CNOT-only removal of one lookup wire at 14,104 cannot preserve the listed interface: the constant and 47 live functions are linearly independent.
- The even-curvature fit alone does not remove the earlier 39-function lookup peak; it needs a compatible lookup schedule as well as narrower arithmetic.
- Direct retained-cache screening on the unretimed 95621d7e source produced no candidate. The 541-measurement pass on this base saves no CCX by itself; its value here is the lower width profile and the six subsequently certified cache identities.
- The current width-eviction screen has not resolved the 62-live prefix interval at lines 2,535–14,398. The 97 nominations are sampled estimates and do not establish a lower-width circuit.
- The q29 = q21*q22 rewrite is a certified width component, not a whole-circuit qubit reduction; Q61 still has 63 peak intervals to resolve.
- On the lead-stacked candidate, a full-domain cache screen found no further retained-carry cache. All 40 sampled free-quadratic phase rewrites were rejected by exact all-input/all-outcome witnesses; no phase rewrite was applied.
- The refreshed lead-base idle-wire screen found no nomination covering the 2,535–14,398 prefix. The 97 exact certified nominations cluster in later lookup and outer intervals, with the cheapest costing one mean Toffoli per erase/reload pair.
- The 256-row lookup extraction confirms q14–q21 are row address bits at selected boundaries 14,700–15,584, but q16 is still a lookup function at 14,104 and q20/q21 have already been repurposed by 15,964. This does not yet provide a schedule that frees a wire through the prefix peak.
- On 13b5, the exact idle-wire screen certifies 78/78 nominations, but none covers `[2487,14767]`; the q29 component only removes four late peaks. The exact rank probe shows q56=q58 at entry but full affine rank by line 2572, so the entry relation alone cannot release a wire across the interval.
- The older c179 encoded lookup module fails on the V11 segment with 39 basis mismatches and two residual phase terms. The new V11 lookahead compiler does not yet produce an exact module; its tested builds fail at terminal reconstruction or quadratic reload fitting.

## Resource log

- New-base jobs completed: lead-stacked, q29, and q58 exact all-input/all-outcome basis/feature audits; six local official full-domain salt runs; exact cost profiles; the follow-up cache and free-quadratic screens (0 further caches; all 40 phase nominations rejected); a 283-interval finite width scan and exact checks of all 97 width nominations (97 certified, 0 rejected); both width-component builds and verifications; the q58 reload synthesis; and the 256-row lookup truth extraction. Peak exact-audit RSS was about 1.04 GiB, within the 11-GB cap; no more than three compute workers ran concurrently. No verifier or research task is active. Logs and status JSONs remain under `out/jobs`; the verifier is pristine and no network was used.
- 2026-11-08 continuation: two local full-domain verifier salts pass for 13b5bf7a, q20, q29, q58, q29/q58, q20/q29/q58, and the packed suffix (one worker per verifier); all corresponding full-domain/all-outcome audits pass. The 227-interval/78-nomination width screen and exact rank probe completed; lookup module transfer checks failed as recorded. Peak exact-audit RSS was under 1 GB. No verifier changes or network use.
- Historical session resource records follow; they describe prior work on older bases and are retained for provenance.
- Python libraries run through `W/py`; numerical thread counts will be pinned to one.
- Read-only baseline extraction and finite lookup truth/rank checks use negligible resources.
- Resumed session (10:49–12:18 UTC): at most three compute workers; numerical thread counts pinned to one. Full exact checks peaked near 1.1 GB RSS; no network or credential access and no verifier edits. All research jobs completed or were explicitly canceled with unknown results. Final active-status audit found zero running/queued jobs. Total retained output is approximately 61 MB.

## Next steps

1. Preserve `lead_13b5bf7a_base` as the current best complete submission; it has two local official salts, an exact all-outcome basis/feature proof, provenance, and matching KMB SHA.
2. Preserve the two-salt official JSONs for the exact q20/q29/q58 width composition and its individual components; use the measured cost in the integration table.
3. Resolve the remaining long prefix interval `[2487,14767]`. The exact idle-wire scan and old encoded-module transfer do not cover it; continue with a V11-compatible lookup/high-phase schedule or register-level recomputation that saves roughly three additional Toffoli-equivalents from the current estimated bridge price.
4. Only claim Q61 after every remaining 62-live interval is removed, the combined cost stays within the Q61 break-even budget, and the complete circuit passes exact all-input/all-outcome checks plus two official full-domain salts.

<!-- LIVE_RESEARCH_BEGIN -->

### Historical session: older c17971af base

Updated 2026-11-07 12:18 UTC. All old jobs completed; the two ANF reload searches ended with unknown/timeouts. The final exact all-input/all-outcome basis/41-feature check of `hmr_tail_hoist_v1` passed (3,133,452 inputs, 864 independent outcomes, 61 remaining peak intervals).

New negative results, all scoped to the implemented search families:

- Conditional/same-scope terminal HMR retiming finds only the four already removed CCXs. Allowing terminal Z gates adds no CCX removal. Simultaneous X-basis measurement cones with CNOT/SWAP contacts add none.
- A structural Pauli propagation scan permits affine Clifford frames, active-control reductions of target Z supports, conditional commuting gates, and multiple X measurements. It finds no additional free terminal CCX and no shared-factor pair in its admitted family. Source and stop reasons are in `out/tools/scan_pauli_tails.py` and `out/analysis/pauli_*_screen.json`.
- Sampled trajectory scans produced 53 affine CCX/CCZ nominations. All 53 were rejected by full-domain/all-independent-outcome exact Boolean certificates, with witnesses retained in `affine_toffoli_certificates.json`. A stronger exact-outcome screen over 768 inputs, allowing all live quantum values and classical bits as affine sources, produced eight nominations; all eight also failed full-domain certification. No circuit was changed on this evidence.
- Retained-product analysis after measurement hoisting still finds 20 repeated-product groups and no eligible fixed clean cache wire spanning a repeated pair. A late measured-function cache screen finds no additional helper reuse.
- The late ten-coefficient cleanup retains 19 address functions: eight address variables and 11 monomials. Their quadratic truth span has rank 86. No coefficient is directly erasable from that final span; a 57-state erasure-order search fails to erase all ten for free. This is an exact 256-representative-address synthesis screen; prefix independence has not been certified for this new use.

The complete one-product SAT attempt was deprioritized after 46 one-minute timeouts and no SAT/UNSAT results; remaining queued jobs were canceled explicitly. All 84 records are unknown, with the 38 interrupted/unstarted jobs distinguished by duration/cancellation logs. No impossibility is inferred. A separate corrected finite factor search exhausts first-factor basis weights through four for all 84 windows (second factor unrestricted) and finds no identity. The first weight-three implementation had a nonlinear quotient projection bug; its results were invalidated and retained with `_invalid_projection`, the corrected implementation passed four independent planted examples, and weight four was rerun from scratch.

The broader quadratic phase scan nominated 61 free CCZ replacements; all 61 failed exact full-domain/all-outcome certification, with witnesses retained. Cache-assisted quadratic phase fitting recovered exactly the same seven proven caches. Branch-specific clean slots and longer (1,500-instruction) cache spans add no new caches. Pulling diagonal corrections back to an original CCX when the classical guard is already known gives no complete additional tail rewrite in the tested family.

New lookup resynthesis family: at each step, compute an AND of affine functions common to a window's input/output spans, replacing one obsolete input direction with a desired output direction. Every physical linear frame is invertible on 62 wires; exact address truth functions retain independent borrowed spectators. Complete weight-two scans of 1,054 windows (2–12 ANDs) at seven basis orders, and a weight-three scan, found no complete reductions (43 windows admitted partial bridges). Two independent planted bridge identities validate the kernel. The weight-four scan also completed all 1,054 windows with no complete reduction (629.3 s). Durable logs/status are under `out/jobs/lookup_bridge_w4*`.

Direct transfer of a measured product into a future dirty CCX target was also screened, preserving intervening phases: no single-function or multi-function affine restoration nomination was found in the admitted same-scope, target-only family.

A new affine-output CCX/MBU screen initially produced six false nominations. All six failed independent full-domain certification (some at tiny inputs already present in the screen). This exposed an interpreter bug: erase-target screening advanced the sampled source state with the candidate output expression rather than the actual original CCX toggle. The bug was corrected, a final full-basis-restoration invariant was added to the screening interpreter, and the screen was rerun with 252,491 trajectories, including small inputs and powers-of-two boundaries. The corrected trace restores the full basis and nominates zero CCX erasures. No candidate or gain was based on the invalid nominations. The newly verified seven-cache candidate saves exactly two additional mean Toffolis; exact whole-schedule basis/feature checking passed: all 3,133,452 inputs, 871 independent HMR outcomes, restored basis, and all 41 features; no dirty resets. The pure-affine phase-product cache scan and every chosen cache's clean wire, phase identity, and quadratic cleanup passed full-domain/all-outcome certificates before building the candidate.

The best official candidate is now `hmr_carry_cache_v1`, verified at two full-domain salts. Target remains <=97,040 per the newest lead note. The two-product hidden-intermediate variant completed 31 eligible rank-one windows with no reduction. Its emitted physical frame machinery independently passed a planted two-product example over all 256 addresses and 53 arbitrary spectators (`lookup_twoand_planted_check.json`). The broader hidden-product scan completed all 1,013 windows: zero complete reductions, 57 windows with partial bridges. It admits a first product using input directions later discarded at the output, followed by common-control bridges, and tests at most three target-complement choices for each admitted original product pair. These are finite-family negative results, not a general lower bound on lookup complexity.

### Historical handoff at 12:18 UTC

No task-owned job remains running or queued. The best complete submission is `out/candidates/hmr_carry_cache_v1/invsqrt.kmb`; both full official salts and its 871-outcome exact basis/41-feature proof pass. Its directory includes self-contained proof copies and a builder snapshot. The Q61 prefixes/bridges remain research artifacts and are not complete Q61 submissions.

No unvalidated positive nomination remains from the resumed session. Broad arithmetic/table resynthesis or a new phase/storage identity would be needed for the remaining approximately 5.24 mean Toffoli-equivalents to the mission target. Known finite families and their limitations are recorded above to avoid repeating the same searches. No target achievement is claimed.

<!-- LIVE_RESEARCH_END -->

## New-base continuation (2026-11-07 12:23 UTC)

Read and incorporated the 11:45 lead note. No previous task-owned jobs survived. This execution environment also discards detached processes when the launching command exits, so new setsid/nohup jobs retain a waiting execution session plus logs/status files. No more than three compute workers used.

- `syed_hoist` passes exact full-domain basis cleanup and all 41 feature checks for all 871 independent outcomes (`syed_hoist_basis_full.json`).
- Seven original carry caches transfer after line mapping and exact recertification. The overlapping pair uses separate clean q57/q61 slots. New candidate passes both official salts as recorded above.
- Structural affine-Pauli tail scan on the new base admits no additional CCX/pair rewrite. A fresh domain-aware affine scan and joint-cache extension are in progress; nominations are estimates until exact certificates and official checks.

### Wider arithmetic resynthesis, 12:34 UTC

The exact composed new-base candidate passes all 3,133,452 inputs and 878 independent HMR outcomes: restored basis, 41 unchanged rotation features, no dirty resets. Exact expected mean Toffolis are 1262.7460899353027, exactly 2 below `syed_hoist`. Two official salts PASS at 96,585.73707284 / 96,585.62816803. Original target achieved; broader research continues.

Negative screens on the new base: all 28 affine CCX/CCZ/CSWAP nominations fail exact full-domain/all-outcome certification; joint two-retained-value phase fitting tests 409 pairs with no nomination. A paired-Pauli merger finds no eligible pair. Initial lookup has identical pre-AND states at all 169 ANDs to the prior network; no full lookup rescan was spent there.

New generic phase-free window synthesis supports spare/linearly dependent wires through fully invertible physical frames. The factor kernel now handles arbitrary sample widths. Six planted two-to-one identities (including full and partially zero registers), ten independent dependent-frame checks, and three unequal-rank allocation/erasure identities validate the new machinery. The initial equal-rank weight-two scan finished 435 windows with no rewrite. Three at-most-one-thread workers now scan 2–16-AND windows with first-factor weights through three, also admitting clean-wire allocation and nonlinear erasure. These are sampled screens; any nomination must pass exact window proof and official two-salt verification before any gain claim.

### Arithmetic-window search update, 12:40 UTC

The weight-three scan completes all 1,234 admitted phase-free windows (2–16 nonlinear gates), including clean-wire allocation/erasure: zero nominations. All windows have at least 48 independent common control directions, so the dynamic kernel's small-dimension weight-loop edge cannot affect these runs. The rank distribution and exact sample setup are recorded in `syed_general_window_statistics.json`. The 126 relative-rank-one windows are now receiving weight-four scans with three workers; these are the strongest remaining one-AND cuts in this family. No additional gain claimed.

The fresh new-base affine screen above used `--erase-target`, so it covered affine CCX output values; a plain CCX-toggle scan on the cached base remains to close that coverage gap. This is the next small independent search when a worker is free. A 256-bit GF(2)-linear projection of quotient constraints has been implemented for faster follow-up factor scans; it acts only after multiplication and canonical linear quotient reduction, and every returned factor is checked against unprojected functions. Planted validation is still pending; no result relies on this acceleration yet.

### Coverage and acceleration, 12:52 UTC

All 126 relative-rank-one cuts complete the unprojected weight-four search with zero nominations. The plain affine-toggle screen on the composed cached base nominates no CCX or CSWAP. Its 24 CCZ nominations have identical expressions and identical source prefixes to previously certified failures; exact counterexamples were reused only after instruction/expression and full-prefix hash equality checks (`syed_cached_toggle_certificates.json`).

The projected factor kernel passes six independent planted comparisons, including expected positive and negative cases; every emitted positive was checked against unprojected functions. This is a GF(2)-linear map of canonical product residuals, applied **after** multiplication, so exact zero constraints remain zero. Every returned projected solution is checked without projection; failed projected solutions trigger rehashing and are never admitted as a rewrite. The window certifier independently accepts an unchanged block and rejects an omitted-AND mutant with a concrete witness.

The speedup now permits weight-four searches of the other 1,108 arithmetic windows (relative rank 2–12), running with three workers. No new improvement beyond the verified 96,585.74 candidate is claimed.

### New storage identity prepared, 13:00 UTC

A new idle-wire cache family is ready to screen after a worker frees. Copy a soon-measured f into an otherwise untouched wire g; compensate a later phase `(f XOR L)*c` by an early `g*c` phase and a later `(g XOR f)*c + L*c`, then use g's existing terminal HMR outcome k with quadratic repair k*f. The exact Kraus phase algebra was checked over all 256 assignments of independent f,g,a,b,c,m,k,p (`idle_cache_identity_algebra.json`). This admits dirty g, provided the early phase guard is already available; clean g requires no early phase. Unlike the earlier immediate-cleanup caches, cleanup is delayed to g's existing HMR/R boundary. Candidate-specific idle intervals, early guards/third-bit relations, product relations, and final quadratic cleanup all still require exact certification. No gain is claimed for this untested family.

### Follow-up results, 13:15 UTC

All 1,234 windows finish the admitted weight-four campaign with zero complete reductions. Of the 1,108 higher-rank windows, 355 admit partial bridges; 46 are exactly one bridge short. Those 46 are receiving a targeted weight-five search (two workers). The partial count for the older weight-three run was not recorded and must not be interpreted as zero. Summary: `syed_general_search_summary.json`. No lower bound on arbitrary resynthesis is claimed.

The new idle/dirty-wire phase-cache screen finishes with zero eligible phase fits in its admitted family (2,000-instruction origin-to-phase span, up to 12,000 to terminal cleanup, unconditioned origin and terminal, no intervening cache contact). Its exact proof engine passes an independent full-domain positive fixture and rejects the unavailable-guard fixture at x=12 with the expected measurement witness; phase algebra exhausts all 256 abstract assignments. This validates the new mechanism, not the existence of a gain in this circuit.

The cached-base quadratic phase screen nominates 34 CCZ replacements and no further retained-cache rewrite. All 34 phase nominations fail full-domain/all-outcome certification, with exact witnesses in `syed_cached_quadratic_certificates.json`. No candidate was changed on sampled evidence.

The 46 near-complete arithmetic cuts are also receiving an alternative common-control basis order and a different obsolete-direction pivot (weight four, one worker), while two workers run the stronger weight-five factors. This tests whether the greedy initial bridge choice caused the observed final-step failures.

## Qubit mission resumed (2026-11-07 13:30 lead directive)

The lead independently passed the retained-cache candidate at 200,540,928 shots, cost 96,585.815 (inherited official-verify, per LEAD_NOTES.md). The new target is large width reduction: an invsqrt cost <=85,770 would alone meet the revised team goal. Q61/Q60 improvements below 96,585.8 also qualify. At Q61, about 25.5 extra Toffoli-equivalents are affordable relative to the current cached base.

Session recovery: no previous task-owned processes survived. The alternative-basis arithmetic scan completed 46/46 windows without a nomination. Two weight-five scans were interrupted at 9/23 and 10/23; their remaining jobs are canceled under the new priority, with no inference about unscreened windows.

Fresh full-domain/all-878-outcome basis and 41-feature audit of the saved best passes (`syed_width_audit_basis_full.json`), no dirty resets, 64 width peaks. Syed hoist alone has 62 peaks; the retained caches add two. These counts are exact partial-check liveness evidence, not new score claims.

Next: investigate long inactive derivative-bit intervals as a shared width release across outer arithmetic, and compose/port the existing Q61 lookup/high-phase/word-decoder components before optimizing their total cost. Every complete candidate still requires exact checks and two official full-domain salts.


## Recovery and width integration (2026-11-07 16:00 UTC)

Read the latest 14:48 lead note and `invq_share/README.md`. This line will integrate reductions of the existing Syed outer arithmetic and late cleanup; the separate lookup/high-phase and Sol-A column-streaming lines remain complementary. No earlier process survived. The stale eviction status is marked interrupted; its full rerun completes 134 intervals with 21 nominations.

All 21 idle-wire erase/reload identities pass exact full-domain/all-871-outcome certification (`syed_width_evictions_exact_certificates.json`). Several one-AND reloads span seven late cleanup peaks; these are component proofs, not a complete Q61 result or score gain. A broader 205-interval screen allows HMR phase repair to be deferred until exact reconstruction: 75 nominations, currently receiving exact certification. The algebra is `<m_X|f> = (-1)^(m*f)/sqrt(2)`, canceled by `Z(restored_f) if m` when f is reconstructed before its next contact. This admits arbitrary intermediate coherence and independent outcomes, provided the idle-wire and reconstruction obligations hold.

Best complete candidate remains `syed_hmr_carry_cache_v1` at official cost 96,585.73707284. No new score improvement claimed.


### Outer/cleanup width component completed (2026-11-07 16:24 UTC)

`out/candidates/syed_outer61_bridge_v1/invsqrt.kmb` passes two official full-domain salts: 97,678.6592054 / 97,679.0192056 at Q62. This is a validation bridge and is **worse than the saved team-best 96,585.74**. Its remaining 27 width peaks are all before boundary 18,785; **all outer arithmetic, phase repair, inner reverse, and cleanup after that decoder fit 61 live wires**. Exact full-domain/all-874-outcome proof restores every basis bit and all 41 features with no dirty resets (`syed_outer_width_stage3_basis_full.json`, liveness companion). Rotations and margin are unchanged.

Composition: seven early carry checkpoints (generalized to all classical measurement destinations), streamed q41 low product, one-AND delayed flag restoration, one-AND late lookup-product reload, the free diagonal AND-cone factorization, and four custom local arithmetic identities. The custom sum identity uses four CCXs instead of two and eliminates its carry wire; an adjacent flag/carry rewrite and dirty-borrowed three-control tail remove the last specialized peaks. A temporary AND used by CZ and sum fanout is replaced with one CCX and a three-T controlled-S identity (half-turn decimal literals). Initial test code used the wrong angle convention; the feature audit caught that before candidate creation, and both the corrected local phase proof and official runs pass. No invalid-angle candidate was published.

The exact expected mean Toffoli count is 1,279.996088027954, +15.2499980926514 versus Syed hoist; the three new T gates are under a half-probability guard, so expected T/4 adds 0.375. Total component overhead is **+15.6249980926514 C** versus Syed hoist. This price is exact partial-check evidence; the official bridge results above establish correctness. The other lookup/high-phase/coefficient decoder components still need to remove all 27 earlier peaks, so no whole-circuit Q61 result is claimed.

The resumed broad idle-reconstruction screens also finish: 75 delayed and 80 short-interval nominations all pass exact full-domain/all-outcome identities. Those overlap and are component options, not separate width or score gains. Fresh structural fixed-control CCZ parity merging is now screening the saved cached best; it allows intervening affine data updates and pair-controlled nonlinear updates, unlike a same-block diagonal scan (which finds zero pairs).


### New clean 22-bit normalization module (2026-11-07 17:10 UTC)

Built the invq-c adaptive row partition using the existing Syed reflection network, rather than the negative 101-CSWAP barrel. The row labels differ from invq-c by XOR128; the fourteen coordinate slots use new affine prefix codes. Exact all-domain encoding has 3,133,452 unique 22-bit states, maximum 16,384 states per row, 256 rows, and exact decoder/inverse recovery. The old flag is now `q23 = q0 XOR q21*(q20 XOR q0)` and is cleared. Only q0..q21 remain live at the module exit; temporary wire indices extend to q52 (53 qubits).

Forward module: `out/analysis/compact_normalization/normalize22_mbu.kmb`, SHA-256 `3b857a50906c0b4b3d2d243fa19ad8255bdb8185143ae40c85127cebc351b201`, expected **93.5** Toffolis. Paired forward/inverse: `roundtrip22_mbu.kmb`, SHA-256 `44e11f713136639bae4714a70b8495ae2c94c377de90c3eac03fdf92b2144334`, expected **195.5** Toffolis. Both are exact partial-checks: every official x, all 35 forward / 60 paired independent outcomes, no dirty reset, no basis mismatch, and zero sign-phase polynomial. The inverse clears all scratch. Initial decoder failure and correction are documented in the module provenance.

The official identity bridge prepends the paired module to the saved best with disjoint classical bits; it is validating at two full salts. It is intentionally more expensive and is not a scoring candidate. Full Q61 phase-oracle integration still needs the adaptive coefficient table/datapath, so the normalizer alone does not establish a gain. Request the current Sol-A builder to make that integration concrete; independent module optimization continues here.

Additional completed screens: no cheaper direct in-place XOR overwrite in the five word windows or seven saved lookup reloads (1,024 factor attempts each); no single fixed missing direction survives all coefficient-decode words in the tested structural family; no stable-control CCZ parity merger nomination; no physical-pair/affine-third cubic reload for derivative LSB q49 at boundary 31,620. Positive and negative independent-variable fixtures validate the cubic quotient kernel. These finite negatives do not establish general lower bounds.

The physically packed 61-wire suffix also passes both official salts and exact all-outcome basis/features checks (`syed_outer61_packed_v1`). The deeper cleanup bridge passes both full-domain salts at ~98,267.89 and all 883 outcomes; it releases six / five values at the inherited seven late peaks for +9.5 C over the single-release version. Both are component research artifacts and remain worse than the best complete submission.


### Adaptive precision and native module validation (2026-11-07 17:30 UTC)

The normalizer identity bridge passes both official full-domain salts, costs 108,706.4573 / 108,707.2212 at Q62. It prepends the exact 195.5-Toffoli paired identity to the saved best using disjoint classical names; it is intentionally a negative-cost validation artifact, not a new candidate improvement. Forward and inverse module proofs and native official JSONs are retained. This validates the modules, not an adaptive phase oracle.

A new full-domain precision screen of the invq-c per-row fits gives a useful **36-bit final phase word (33 arbitrary rotations)**. Even plain Q27 coefficients pass all x at worst ratio 0.9222; Q31 reaches estimated T/4 224.54. Unlike the original ideal Q41 model, these checks explicitly truncate after exponent rescaling, so the rotation count corresponds to the actual global phase word.

Narrow fixed-point coefficients were then refit against exact verifier integer margins. The uniform 17-bit slope / 9-bit curvature / 27-bit intercept table passes all x: worst ratio 0.93464, margin 71,586,370 units at 2^-64 turns. Its intercept bit 26 is constant one, leaving 26 variable intercept bits. Table entries are `R=-C1/8`, `K=C2/32`, `A=C0`; numeric model is `F=A-round(R*D/2048)+round(K*D^2/2^23)`, followed by exponent scaling and global truncation to 36 bits. A 33-angle full-domain max-min LP, followed by exact 64-bit angle verification, improves margin to 120,784,166 units and estimated T/4 to **231.2931**. These are numeric partial checks, not circuit or cost gains.

The analogous 17/8-curvature families (Q27 and Q28) fail the admitted finite table fits, and their fixed-feature max-min LP optima are negative. Rounded Horner 18/9 has two failing rows before angle refitting; its refit is running. Two independently fixture-validated bounded XOR/AND synthesis jobs are trying to reduce the inverse counter preparation from fourteen ANDs. Each has a 15-minute bound, under the 3-worker / 11-GB limits; timeouts will remain unknown results.

The proposed local cleanup of the *old* normalization counter is correct in the full basis/feature audit but costs exactly +1 C. The old deferred bank has no executed Toffoli saving to recover. It is retained as a negative mechanism check; no improvement was claimed.


### Counter and flag reuse; bounded Horner models (2026-11-07 18:22 UTC)

The inverse exponent-counter decoder was reduced from fourteen to eleven ANDs. Exact product-span synthesis and independent truth checks cover all 128 seven-bit assignments; the native paired module passes every official x and all 65 outcomes with zero phase. `compact_normalization_identity_bridge_v2` passes both official full-domain salts at 108,520.86366677 / 108,520.02693591. These intentionally costlier identity bridges validate components and are not improved invsqrt submissions. Decoder plan: `out/analysis/counter_decoder_plan11.json`. Earlier bounded Z3 runs returned unknown (timeout), not lower bounds.

A further retained-flag identity avoids recomputing `Fe=(1+odd)*q0`: the old flag equals `Fe XOR C`, with `C=odd*row20`. Keep C through h's measurement, replacing the cubic repair with CZ(C,q0). A dynamic diagonal parity factor replaces the odd*J temporary AND, expected cost 3/4 instead of 1. The inverse also reuses Fe and C to restore the old flag. Current modules `normalize22_reuse_cone` / `roundtrip22_reuse_cone` cost exactly **91.75 / 189.75** mean Toffolis (partial-check), native Q53, only 22 live data bits at the boundary. Full-domain basis and zero-sign-phase proof passes all 33 forward / 63 paired outcomes, with no dirty reset. Paired SHA `cfc9920391bf10c739960a690031059043d0429535028aa4c8cf8360b95512f6`. The first 190.75-Toffoli variant's identity bridge v3 passes both official salts; the final 189.75 version awaits a separate native bridge.

Two rounded-Horner models now pass numeric full-domain/33-angle checks: family-scaled 18/9 coefficients, margin 22,832,926 units at 2^-64 turns and estimated T/4 242.3961; uniform shifts (rs=2, cs=5), margin 17,852,251 and T/4 244.0362. Initial joint intercept updates exceeded 27 bits at row128; explicit bounds `[2^26,2^27-1]` fix that without changing either positive margin. Use `adaptive_horner_bounded_{family,uniform}_i1_{table,lp}.json`, not the unbounded predecessor tables. These remain numeric models, not compiled arithmetic or score gains.

Resource audit: stale earlier jobs are not running. All recent model fits and exact proofs completed under one-thread BLAS limits. No network or verifier changes. Next independent checks: exact certification of three sampled inverse-normalizer affine nominations, refresh source/proof package and native verification of its final variant; then integrate normalization and adaptive arithmetic when the current builder becomes available.
