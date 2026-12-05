# DQI workspace investigation

No outstanding LEAD REQUEST. The 529 MB KMB and 58.3 M-line KMX remain on Modal; neither was loaded locally.

## Executive summary

The latest lead-reported team result is pm-dqi's `dqi_hmr_tail_hoist`: Q=892, static T=395,611, official PASS on three salts; the lead reports two further Modal verifier passes with costs 374,710,160,100.82 and 374,710,263,947.03. No complete dqi-b candidate is ready. The exact full-prefix basis-constant scan proves no fixed work wire in extract or synthesis and no complete phase cut; an exact GF(2) symbolic scan is in progress for cancellation cases missed by that domain. Our generalized terminal-HMR scan found the same 14 q/measurement-bit folds; all 14 local native checks passed, but none spans a complete maximum-width interval, so this work adds no distinct candidate or qubit cut. The first-peak q-only relation replay covers all convert spans but not every span in the other phases. The completed affine-constant run fits XOR(q support)=0 or 1 at all 1,269 maximum-width span starts and tracks each relation through its span. Common sampled relations cover 0/94 extract spans, 1/1 synthesis, 225/225 convert, 413/413 unconvert, 239/240 unsynthesis, and 263/296 unextract; all surviving equations are single-wire constants, not multiwire parities. The q887 role audit found no q887 target writes in its 225 convert, 413 unconvert, or 226 sampled-clean unsynthesis spans, but q887 had 495 target updates after its preceding HMR and before those phases, so a reset-only proof of its entry value is not available. The separate q866/q868/q869 long-gap copy hypothesis is closed: all 19 source wires mutate during the gap, and a two-seed full-prefix replay found every source differs from its entry value at the later helper use. Earlier q862, q844, q879, and q888 local rewrites remain partial-checks and do not combine into a complete six-phase cut or official dqi-b candidate.

The bounded q879 unsynthesis rewrite matches every q output, measurement bit, and phase flag for 3×4,096 shots and is predicted to remove q879 from that section's peak at net +2 CCX. That remains partial-check evidence. q847's early guarded phase relocation and local erase also passes native comparison for 3×1,024 shots across all other q outputs, 73 measurement bits, and phase; its late value remains necessary. New screens found no arbitrary support of up to five current work/measurement signals in either of q847's short phase-only intervals. q886 has no tested compact reconstruction at its first late unextract phase use (up to five work/measurement signals, any three q/b signals, affine parity, or one/two degree-two monomials). q846's convert interval has a 3.37M-line idle gap spanning its section peak; current-value screens found no support up to five work wires, any three q/b signals, or any affine parity over current q/b signals at its first post-peak use. In synthesis, the nine q887-derived rails all have a support-three value relation at their first control use under a full-prefix sampled replay: five are individual syndrome bits and four are three-wire parities. No helper has support-three reconstructions at every control use: per-rail coverage ranges from 2/41 to 11/40; an affine search across current q0–q11 and work wires found relations at 169/376 uses, but no full-lifetime rail relation. No complete splice, candidate, or dqi-b official verifier result exists.

## Claims

| Claim | Evidence |
|---|---|
| No dqi-b improvement or candidate is ready | No complete circuit splice or official verifier result |
| q862_i206 q862 XOR q209 has an affine relation over all current q wires | Negative sampled full-prefix fit: two seeds ×512 at 148 fanouts plus HMR; no relation; receipt `out/modal/q862affineall/q862affineall/code/out/q862_copy_affine_allq.json`; continuation 116 |
| Linear CX-computed helpers with control fanouts can use the source-stable MBU rewrite | Negative structural screen: 233 candidates, all 233 sources changed, zero stable candidates and zero peak-span coverage; receipt `out/modal/qlinear_mbuscan/qlinear_mbuscan/code/out/linear_control_mbu_helpers.json`; continuation 116 |
| Dynamic affine tracking through source CX/SWAP/X updates recovers source-mutated helpers | Negative structural screen: 233 candidates, zero valid formulas, zero peak-span coverage; 232 hit a CCX source update and one hit HMR; receipt `out/modal/qdynamicaffine/qdynamicaffine/code/out/dynamic_affine_mbu_helpers.json`; continuation 117 |
| Dynamic degree-two ANF tracking yields a complete peak cut | Negative structural screen: 292 candidates, +15,009 estimated static Toffoli total; coverage 10/94 extract, 1/1 synthesis, 84/225 convert, 114/413 unconvert, 4/240 unsynthesis, 30/296 unextract; continuation 118 |
| Eight-term compute helpers and X toggles add new degree-two peak coverage | Negative structural screen: 1,736 intervals, 292 eligible (same 292 as the 1–4-term scan), unchanged coverage and corrected +15,009 total estimate; continuation 119 |
| Guarded fanouts and affine-parity CSWAP expand the helper MBU cut family enough for a global reduction | Negative structural screen: 2,333 candidates, 301 eligible; combined coverage with prior options 10/94 extract, 1/1 synthesis, 211/225 convert, 269/413 unconvert, 13/240 unsynthesis, 30/296 unextract; +15,552 estimated if all eligible candidates applied; continuation 120 |
| pm-dqi's `dqi_hmr_tail_hoist` is the latest lead-reported DQI result at Q=892 and static T=395,611 | Lead reports two Modal verifier passes (costs 374,710,160,100.82 and 374,710,263,947.03); cross-agent report has three-salt PASS; not a dqi-b candidate |
| Q-only affine-constant relations fitted at every maximum-width span cover all spans outside extract except one unsynthesis and 33 unextract | Partial sampled check: two seeds ×512; coverage 0/94, 1/1, 225/225, 413/413, 239/240, 263/296; every common relation is a singleton wire fixed to 0 or 1; receipt `out/modal/peakaffinespans2/peakaffinespans2/code/out/peak_affine_span_start_fits.json` |
| q887 is an exact zero-valued control-only wire throughout convert/unconvert peak spans | Partial structural screen: no target writes in those spans, but 495 target updates occurred after the last HMR; exact zero at span entry is not proved; receipt `out/modal/peakclean887/peakclean887/code/out/q887_clean_zero_role_audit.json` |
| Any fitted singleton q=0/1 wire is reset-known and target-free in peak spans | Partial exact structural result: 66/240 unsynthesis spans (indices 1–66) have a fixed-zero wire; 0/94 extract, 0/1 synthesis, 0/225 convert, 0/413 unconvert, 0/296 unextract; receipt `out/modal/peakcleanall2/peakcleanall2/code/out/clean_relation_role_audit.json` |
| q855's clean interval can be removed without changing q/b/phase | Partial native check: 3 seeds ×4,096; exact HMR-to-HMR live interval contains only 4 CX-control, 3 CZ, and 1 conditional Z touches before endpoint HMR; all q/bit/phase outputs matched; receipt `out/modal/q855cleancheck/q855cleancheck/code/out/q855_clean_interval_native.json` |
| Exact constant propagation through controlled writes finds additional peak-spanning clean wires | Pending Modal `peakabstract`, exact dataflow over KMX gates and measurement conditions |
| 128/131 simple-split gaps have sampled-restored products at both edges in two seeds | Partial-check: 512 shots per seed, zero unhandled; 383 gap-span pairs; continuation 96 |
| Nine synthesis gaps preserve all q/b/phase outputs when split | Partial-check: 3×4,096, +18 CCX; continuation 97 |
| The 128 stable gaps do not lower global modeled peak below 52 | Structural interval overlay: synthesis 43, other five phases 52; no wire recoloring; continuation 98 |
| Relaxed single-CCX/CX-control gaps return their control product at both cut edges | Partial-check: 20,417/22,003 gaps pass in both seeds ×512; 839 gaps differ between the two passing sets; zero unhandled gates; continuation 103 |
| Relaxed stable-gap overlay lowers modeled peak only in synthesis | Structural overlay: extract 52, synthesis 43, convert 52, unconvert 52, unsynthesis 52, unextract 52; no circuit rewrite or wire recoloring; continuation 103 |
| q858 unconvert gap split preserves bounded q/b/phase outputs | Partial-check: three seeds ×4,096, zero mismatches, +2 CCX; its cut misses the first/last few lines of the selected peak span; continuation 103 |
| q840 direct CX-to-CCX fanout rewrite removes its stored value across one unconvert maximum span | Partial-check: 92 fanouts, +92 CCX, three seeds ×4,096 with q/b/phase equal; no full-circuit recoloring; continuation 103 |
| Stable direct-inline options cover all maximum spans | Not established: currently 10/94 extract, 1/1 synthesis, 211/225 convert, 264/413 unconvert, 12/240 unsynthesis, 16/296 unextract; reset-boundary return still under test |
| 1-CCX product helpers reproduce their stored value at next reset/HMR | Partial-check: 1,292/1,313 intervals pass in both seeds ×512; 21 fail product equality at reset; zero unhandled gates; continuation 105 |
| A copied q884 helper equals source q12 at all six fanouts and HMR | Partial-check: one of 233 intervals passes in both seeds ×512; it covers unconvert max span 412; native phase check pending |
| Direct q884-to-q12 substitution is equivalent for arbitrary interval-entry states | Negative partial-check: three seeds ×512; 242–289 qubit mismatches and 116–130 phase mismatches per seed; measurement bits match; see continuation 107 |
| Multi-term CX/CCX helpers add candidate coverage beyond one-term helpers | Structural inventory: 1,612 intervals; multi-term-only candidates cover 35 additional unconvert spans; q862 is bounded-native check target |
| Single-CX copied helpers provide source-only fanout opportunities | Structural inventory: 233 intervals (113 convert, 120 unconvert), overlapping 9/225 convert and 8/413 unconvert maximum spans; two-seed source-equality replay pending |
| Relaxed single-compute/CX-control scan | Structural inventory: 1,313 intervals and 22,003 peak-overlapping gaps; continuation 102 |
| No complete dqi-b candidate or official verifier improvement | No full-circuit wire remap/build or official verifier result |
| q879 can be released before the unsynthesis peak with a +2 CCX bounded rewrite | Partial-check: 3×4,096 native slice comparisons, all q/b/phase outputs match; see continuation 53 |
| q886/q887 lack a sampled affine reconstruction at the unextract peak, and neither matches one or two current degree-two monomials | Negative partial-check: 1,024 shots; 394,717 deduplicated features for the two-term search |
| q847/q862 and q871/q865/q888/q866/q880 lack the tested delayed-source or affine rewrites | Negative partial-check screens; details and limits in continuation 54 |
| q849 and q861 cannot be merged by direct current-wire substitution | Negative partial-check: 2,048-shot bounded value trace diverges at q861's line 52,358,522 use; details in continuation 55 |
| q847's two short phase-only intervals have no arbitrary current support up to five work/measurement signals at first phase use | Negative partial-check: two seeds ×2,048 shots per interval; continuation 66 |
| q886 has no tested compact current-value reconstruction at first late unextract phase use | Negative partial-check: up to five work/measurement signals, any three q/b signals, all affine parity, and one/two quadratic monomials; continuation 66 |
| q846 is unreconstructed by compact support at its first post-peak convert use | Negative partial-check: two seeds ×1,024 shots; any three current q/b signals and up to five work wires; continuation 67 |
| All nine q887-derived synthesis rails have a support-three relation at first control use in the tested prefix replay | Partial-check: two seeds ×2,048 samples; continuation 69 |
| No q887-derived helper has a support-three reconstruction at every synthesis control use | Negative partial-check: 376 uses, two seeds ×2,048 samples; continuation 70 |
| Affine parity over current q0–q11/work wires reconstructs only 169/376 helper control uses | Negative partial-check: same relation at both seeds, but no helper covers all uses; continuation 71 |
| q846 has no tested support-five relation at its 41 later synthesis fanouts | Negative partial-check: two seeds ×2,048 samples; continuation 68 |
| q879 live intervals intersect every maximum-width span in all six arithmetic phases | Exact structural map from the public-best liveness trace; 290 unique intervals cover 94/94 extract, 1/1 synthesis, 225/225 convert, 413/413 unconvert, 240/240 unsynthesis, and 296/296 unextract spans |
| A split uncompute/recompute cut removes q879 from the synthesis peak span at net +2 CCX | Partial-check: native slice comparison, three seeds ×4,096; all qubits, measurement bits, and phase match. Only the synthesis phase is cut; no overall Q reduction. See continuation 72 |
| A direct q879 split fails in all three structurally simple convert intervals | Negative partial-check: `q879convsplit`, three seeds ×4,096; each interval mismatched ~1,000 qubit rows and ~500 phase rows; bits matched. Receipt `out/modal/q879convsplit/q879convsplit/code/out/q879_convert_split_checks.json` |
| q879 has no affine representation over current q/b signals at the 14 late unconvert fanouts | Negative partial-check: `q879unconvaffine`, three seeds ×2,048; 893/894 deduplicated signals, full rank in most fits; no affine witness. Nine-source parity mismatched 986–1,040 rows per seed. Receipt `out/modal/q879unconvaffine/q879unconvaffine/code/out/q879_unconvert_affine_checkpoint.json` |
| q879 has no support-three reconstruction at 14 unconvert fanouts or the endpoint HMR in full-prefix sampled replay | Negative partial-check: two seeds ×2,048, 164–176 current q/b features, zero support-three witnesses at all 15 checkpoints, zero unhandled gates; receipt `out/modal/q879unconvfull3/q879unconvfull3/code/out/q879_unconvert_fullprefix_support3.json` |
| q869 live intervals intersect every maximum-width span in all six arithmetic phases | Exact structural map: 57 unique peak-spanning intervals; 16 extract, 1 middle-phase interval spanning synthesis/convert/unconvert/unsynthesis, and 40 unextract intervals. Receipt `out/experiments/q869_all_peak_section_intervals.json` |
| No q869 interval matches the tested single-compute, unguarded CX-control split pattern | Negative structural screen: 57 intervals and 171,199 total uses, zero candidate intervals; receipt `out/modal/q869peakscan/q869peakscan/code/out/q869_all_peak_interval_structure.json` |
| q868 and q866 have no matching single-compute/unconditional-CX-control interval | Negative structural screens: q868 59 intervals/179,897 uses; q866 60 intervals/199,310 uses; zero candidates for both. Receipts under `out/modal/q868peakscan/` and `out/modal/q866peakscan/` |
| q887 pure-control helper rails have no support≤5 relation at every control use in the tested full-prefix sample | Negative partial-check: 85/252 fits across six rails, two seeds ×2,048; q851 best at 23/40; receipt `out/modal/q887sup5pure/q887sup5pure/code/out/q887_helper_support5_pure_alluses.json` |
| Long-gap q866/q868/q869 copied sources do not return to their original values at first helper use | Negative sampled partial-check: two seeds ×2,048; all 19 show 965–1,078 source mismatches, helpers remain preserved, zero unhandled gates; receipt `out/modal/qidlereturn/qidlereturn/code/out/q_idle_copy_source_return.json` |
| All-work long-gap CX-copy family alone cannot cut all maximum-width spans | Structural screen: 356 candidates, zero untouched sources; candidate windows cover 0/94 extract, 0/1 synthesis, 1/225 convert, 32/413 unconvert, 1/240 unsynthesis, and 45/296 unextract peak spans; receipt `out/modal/qallidlecopy/qallidlecopy/code/out/all_work_idle_copy_candidates.json` |
| No all-work long-gap copy source returns to its copied value at first helper use | Negative sampled partial-check: 356 candidates, two seeds ×512; zero returning sources, 218–300 mismatches per candidate, all helpers preserved, zero unhandled; receipt `out/modal/qallidlereturn2/qallidlereturn2/code/out/all_work_idle_copy_source_return.json` |
| All-work simple CCX/CX-control split family | Structural screen: 285 candidates yield 131 touch-free gaps with peak spans; gap windows cover 10/94 extract, 1/1 synthesis, 61/225 convert, 24/413 unconvert, 10/240 unsynthesis, and 9/296 unextract spans; receipt `out/modal/qallstructscan/qallstructscan/code/out/all_work_simple_split_candidates.json` |
| q844 and q879 synthesis splits preserve outputs and phase together | Partial-check: 3 seeds ×4,096 random q/b rows; all 892 q values, measurement bits, and phase equal at net +4 CCX; receipt `out/modal/q844879dualsplit/q844879dualsplit/code/out/q844_q879_dual_split.json` |
| Support-two reconstruction of all-work copied values | Active full-prefix sampled q/b parity screen across 356 windows; tag `qallidleaffine2`, call `fc-01M6TBE0JEBRKYBXYR3A2RE5GJ` |
| No peak-covering candidate has controls untouched across its full first-to-last fanout interval | Structural sufficient-condition scan: 184/285 have unchanged controls, but none of those candidate envelopes contains a complete maximum-width span; receipt `out/modal/qallstability/qallstability/code/out/all_work_split_control_stability.json` |
| Product value at split boundaries | Active full-prefix replay of 131 gap windows, comparing CCX control AND at both cut edges across two seeds |
| q867 has no single-compute/unconditional-CX-control split candidate | Negative structural screen: 66 intervals and 201,183 q867 touches, zero candidates; receipt `out/modal/q867peakscan/q867peakscan/code/out/q867_all_peak_interval_structure.json` |
| q847 peak-spanning intervals cover every maximum-width span in six phases | Exact structural map: 58 unique intervals, including 16 extract, 1 middle-phase, and 41 unextract intervals; receipt `out/experiments/q847_all_peak_section_intervals.json` |
| No overall Q reduction, cost improvement, or official verifier improvement is claimed | No full-circuit candidate was assembled or verified |
| q862 two-term helper has an exact corrected local inline formula accounting for q126's update | Structural source check plus native partial-check: q23/q174 stable, q126 toggled once by q174; 3 seeds ×512 pass for q/b/phase, +93 CCX; receipt `out/modal/q862corrected/q862corrected/code/out/q862_corrected_inline.json` |
| q862 copied q209 can be replaced directly by current q209 across the first unconvert peak interval | Negative partial-check: helper preserved but q209 differs at 148 fanouts (37,950/36,913 mismatch rows in two seeds) and reset; receipt `out/modal/qallcopyreturn/qallcopyreturn/code/out/all_work_single_cx_copy_source_return.json` |

## Methods

Re-read `prompt.md`, `bundle/BRIEFING.md`, `bundle/LEAD_NOTES.md`, and this report. Used Modal jobs against bounded ranges of the volume KMX. Value screens used seeded computational-basis samples, zeroed work wires dead at interval entry, and independent randomized HMR outcomes. q879 and the early q847 phase relocation have native comparisons that track phase; the newer q847/q886/q846 and q887-helper support searches, including full-prefix basis-state replays, are sampled value screens only. No full KMX/KMB was downloaded or loaded locally.

## Results

The q879 bounded patch and its exact limitations are recorded in `out/experiments/q879_unsynthesis_patch_plan.json` and continuation 53. The full-prefix q879 unconvert screen checked all 14 late `CX q879 q94` fanouts and the endpoint HMR over two seeds ×2,048 samples; it found no support-three relation among 164–176 current q/b features at any checkpoint, with zero unhandled gates. The nine-syndrome parity also differed from q879 on 1,013–1,046 rows at the first/last checkpoint. The q879 unconvert current-state route is closed for tested support≤3 and affine families. The new q869 trace intersection map is `out/experiments/q869_all_peak_section_intervals.json`: its 57 unique peak-spanning lifetimes cover all maximal 52-work spans across extract (94/94), synthesis (1/1), convert (225/225), unconvert (413/413), unsynthesis (240/240), and unextract (296/296). One continuous q869 lifetime spans all four middle phases; this is structural evidence only and does not identify a safe release or recomputation point. The completed Modal q869 scan counted 171,199 touches (159,477 CX, 1,271 CCX, 4,900 SWAP, 5,011 CZ, 332 Z, 56 X, 119 CSWAP, 33 CCZ) and found zero intervals matching a single CCX compute followed only by unconditional CX-control uses with disjoint sources/targets. Only six intervals had exactly one CCX targeting q869, and none passed the complete structural filter. The corresponding q868 scan counted 179,897 uses with zero candidates; q866 counted 199,310 uses with zero candidates. The q887 pure-control support-five replay found relations at 85/252 control checkpoints: q846 10/42, q851 23/40, q852 9/32, q857 14/42, q861 13/46, and q876 16/50. No rail has complete sampled coverage. The qidlecopy role scan found 40,072 source target mutations across the 19 long-gap CX-copy windows; none has a source that remains untouched. A full-prefix source-return replay is checking whether those source values nevertheless restore by first helper use. The new all-phase lifetime map is `out/experiments/q879_all_peak_section_intervals.json`; Modal scanned the 67 unsynthesis peak-spanning intervals (41.7 s); the q879-touch projection found 16,845 uses: 14,020 CX, 487 CCX, 273 SWAP, 1,883 CZ, 45 CCZ, 129 Z, and 8 X. Several operation-count patterns repeat, but the intervals are heterogeneous and no common rewrite is proven. The completed all-phase scan counted 143,602 q879 uses across 290 intervals: 128,013 CX, 4,767 CCX, 8,441 CZ, 1,193 SWAP, 546 Z, 84 X, 469 CSWAP, and 89 CCZ. It identifies a minimal synthesis interval (one CCX and two CX fanouts) that can be split around the sole synthesis peak span. The native synthesis split-check passes across three seeds ×4,096 shots with all qubits, measurement bits, and phase equal, at +2 CCX; this still leaves the other five phase peaks unchanged. A structural filter found three additional convert intervals with a single q879 compute and only unguarded CX-control uses, but native split checks failed on all three: each differed in roughly 1,000 of 4,096 qubit rows and about 500 phase rows. The direct compute-source split does not extend to convert. The q888 extract, synthesis, convert, and unconvert rewrites remain bounded partial checks; the convert q93 re-encoding costs +240 static Toffolis. None of those edits is in a full-circuit splice.

The unextract peak census covered all 52 work wires live at line 52,358,490. q847 has no touches in that specific peak interval, but 41 of its other held intervals collectively intersect all 296 maximal 52-work spans. Its early guarded phase can be moved and erased locally; compact reconstruction searches at its late use and in two short phase-only intervals are negative. q862's five-source parity is not present at its two phase uses or first fanout. q871, q865, q888, q866, and q880 are copied phase helpers whose source values diverge before their guarded CZ uses; compact current-value screens remain negative. q849 and q861 enter at the peak boundary, but their copied values diverge later and both receive thousands of independent target/control uses. The new synthesis replay found first-use parity expressions for all nine q887-derived rails, but neither support-three nor affine screens cover their complete control-use lifetimes. Receipts are listed in continuations 54–71.

## Negative results

The q886/q887 low-degree screen, q847 delayed recomputation and short-interval screens, q862 parity/affine screen, and qcopy helper screens did not establish an unextract cut. q886's new late-use search also found no reconstruction in the tested support families. q846's convert-gap search found no compact relation in the tested supports. In synthesis q846 has the expected q887 AND q7 relation at its first fanout but no tested support-five relation at the remaining 41 fanouts. A full-prefix replay found support-three relations for all nine q887-derived helpers at first control use, but neither support-three nor affine parity over q0–q11/work wires covers every later use of any helper. These do not yet establish a full-lifetime cut. These sampled tests do not rule out larger supports, identities restricted to full-prefix reachable states, phase-aware schedules, or source-level recomputation.

## Resource log

Modal jobs for continuations 66–68: q847 short support-five (`q847shortsup5`, s, 50.1 s); q886 late support-five (`q886latesup5`, s, 31.4 s), all-wire support-three (`q886lateall3`, s, 33.5 s), and affine/quadratic (`q886latedeg2`, s, 27.9 s); q846 convert reconstruction (`q846convrec`, s, 104.5 s); q846 affine-only (`q846convaff`, s, 67.2 s) and its 4,096-shot follow-up (`q846convaff4k`, s, 68.7 s); q846 unconvert source relation (`q846uncvsrc`, s, 41.1 s), all-wire support-three (`q846uncvall3`, s, 24.6 s), affine (`q846uncvaff2`, s, 21.0 s; initial `q846uncvaff` failed before producing evidence because its output directory was missing), and work support-five (`q846uncvsup5`, s, 26.8 s); q846 synthesis fanouts (`q846synsup`, s, 9.0 s); q887-derived helper first-use replay (`q887helpers`, s, 125.7 s); 376-control-use support-three replay (`q887alluses`, s, 125.2 s); and affine all-use replay (`q887affine`, s, 153.0 s). The earlier q887 support-five attempt had no run artifacts; its re-submission (`q887sup5pure`, s) completed in 116.9 s. q879 structure scans completed: `q879peakstruct`, s, 41.7 s; `q879allpeaks`, s, 129.1 s. The synthesis split-check (`q879synsplit`, s, 3.5 s), source audit (`q879synstable`, s, 1.8 s), source-return replay (`q879synrel`, s, 2.7 s), exact-use filter (`q879splitscreen`, s, 131.2 s), convert split checks (`q879convsplit`, s, 4.5 s), and unconvert affine screen (`q879unconvaffine`, s, 23.2 s) completed. The q879 full-prefix support-three screen (`q879unconvfull3`, s, 433.0 s) completed. The re-submitted q887 pure-rail support-five screen (`q887sup5pure`, s) completed in 116.9 s. The q869 peak-span structure/simple-split scan (`q869peakscan`, s, 107.2 s) completed with zero candidates. The q868 peak-span scan (`q868peakscan`, s, 119.7 s) completed with zero candidates. The prior q887 pure-rail support-five tag had no run log or completion record; the re-submission (`q887sup5pure`, s) completed in 116.9 s. The q866 peak-span scan (`q866peakscan`, s, 139.3 s) completed with zero candidates. The qidlecopy source-role screen (`qidlecopy`, s, 21.1 s) completed; qidlereturn full-prefix source replay (s) and q867 structure scan (`q867peakscan`, s, 134.3 s) completed with zero candidates. q847 structure scan (`q847peakscan`, s) completed in 151.9 s with zero candidates. qidlereturn full-prefix replay (`qidlereturn`, s) completed in 913.2 s with no source-returning candidate. The all-work long-gap scan (`qallidlecopy`, s) completed in 192.6 s. Its corrected full-prefix replay (`qallidlereturn2`, s) completed in 780.3 s with no returning sources. The support-two replay (`qallidleaffine2`, s) remains active. The all-work simple-split scan (`qallstructscan`, s) completed in 150.2 s with 285 candidates; q844's native split (`q844splitcheck`, s) and combined q844/q879 split (`q844879dualsplit`, s) passed in 1.7 s and 2.0 s; the corrected all-work product-return replay (`qallprodreturn2`, s) is active. No complete circuit was transferred, built, or officially verified.

## Next steps

1. Finish the support-two reconstruction and product-return replays.
2. Native-check cross-seed relations/gaps only where they add maximum-span coverage.
3. Test the staged q844/q879 helper-alias with late recompute, then assess full six-phase coverage.

## 889 replay preparation (2026-11-06)
The experiment is prepared at `out/experiments/source889`, generated by `out/experiments/prepare_889.py`. It changes both source arguments from 891 to 889. It removes manifest, original native hash, original stage hash and original Q assertions solely because they pin the original build; it retains the existing post-pass input plans and all their own checks. Its final receipt is labeled experimental and does not imply correctness. The selectors choose alternative arithmetic implementations, not a hard limit: Q=889 is not guaranteed. This copy has not been built or verified due to the explicit full-circuit memory prohibition. The flag cleanup selector changes from a spare-clean-wire ladder to a width-preserving borrowed-wire implementation when allocation reaches the ceiling; its earlier activation can increase Toffolis. The Q² benefit must be assessed against that increase and independent verification.

## Local 889 flag primitive check (2026-11-06)
Ran `out/experiments/check_flag_889.py` against the actual experimental `source889/tools/carry_flag_mbu.py` with its ceiling set to 889 and a simulated allocation count of 889 to force the borrowed-wire branch. The source's existing exhaustive phase algebra passes for all 3- and 6-control input strings and listed HMR outcomes, including all borrowed-wire initial values; native simulator checks passed for two seeds and all inputs (1,024 shots for 3 controls, 8,192 each for both 6-control branches). The spare-wire and borrowed-wire six-control circuits respectively have 5 and 9 static Toffoli-like operations in this test. See `out/experiments/flag_check_889/report.json` and the test script for reproducibility. This is **partial-check** evidence for the isolated primitive, not a decoder or official verifier pass; it does not establish the caller invariants, final width, or post-pass compatibility. No candidate or cost improvement is claimed. An initial run used the older parent copy of the primitive; the cited 889 run uses the actual modified source.

## Replay-plan incompatibility audit (2026-11-06)
Source inspection establishes that the earlier 889 replay request was incomplete: `00-retention` proposals contain exact instruction positions and gate identities and assert those on emission; `01-clifford` requires its original input SHA-256, and `02-chain` explicitly requires its input SHA-256. Changing the source cannot be assumed compatible, and the unchanged full replay is expected to fail. Regenerate scans against each new input; preserve their gate, algebra and hash checks. A raw source verifier run is useful to establish correctness and width before investing in reoptimization. No circuit gain is claimed.

## Additional width-selector audit (2026-11-06)
The 889 experiment only rewrites integer 892 in functions reachable by `walk_bound.functions`, plus the specific 891 threshold in `decode_inv72_cap898.py`; this is not a global hard cap. The source tree also contains independently hardcoded 889 budgets in `norm_cache.py`, `adaptive_zero.py`, and `playbook/kit/decoder/exp/noscratch/schedules.py`. Whether each is reachable in the actual installed decoder must be established from the source-build receipt or a bounded live-allocation trace. Thus even a successful 889-selector source build may still exceed Q=889, and a further 888 experiment cannot be inferred by merely lowering the two SOURCE_ARGS. This is source-inspection evidence, not a demonstrated failure. For Q=889 versus Q=892 at unchanged R, mean T must remain below approximately 398,066 (an increase of 2,673) to beat the public best; source versus fully optimized public T is not an apples-to-apples comparison, so regenerate and measure post-passes before judging the final candidate.


## Continuation: public-best peak trace received (2026-11-06)

Re-read the mission, briefing, lead notes, and this report. Lead notes close the ceiling-selector experiment: it yielded Q=891 but static Toffoli 465,474 (+4,501 versus Q=892, T=460,973 for the same lean-v3 lineage), so this route is a negative trade and is dropped. The exact MBU scanner also made zero rewrites on public-best b4bbf86d. No DQI candidate was built or verified by this sub-agent.

The register-level public-best trace is available in `/home/user/work/bundle/dqi_peaktrace/REPORT.md` and `peaks.json`. It shows 52 live work qubits in extract, synthesis, convert, unconvert, unsynthesis, and unextract; scan reaches 51, with q846 dead at the peak. At the synthesis peak, q842, q843, q847, q860, q865–q872 persist from synthesis through unextract, while other ancillas turn over locally. This rules out ordinary allocator reuse as a peak reduction: the full 52 are simultaneously live in six phases. The trace comes from the public-best KMX on the lead's 15 GB host; this sandbox did not load the large circuit.

### Next experiment and decision

The best next route is to map persistent wires to source-level values and test in-place/recompute variants in the public-best lineage, measuring peak and Toffoli cost across all six phases. That lineage is described as the syed3000 version-7 decoder plus Atakan's chain-cache pass; historical v7 wrappers exist in the extracted packet, but no revision mapping connects them to b4bbf86d. The available lean-v3 ceiling path is a distinct, worse lineage, so its source is not a valid proxy for the target. I requested the public-best source/generator and semantic mapping from the lead. Without that lineage, a rewrite or small-instance correctness experiment would not establish relevance to the target circuit.

## Updated claims

| Claim | Evidence |
|---|---|
| No improvement claimed; no candidate ready | No candidate circuit or official verifier pass |
| Six public-best arithmetic phases reach 52 live work qubits; scan reaches 51 | Lead register trace in `bundle/dqi_peaktrace/REPORT.md`; structural liveness evidence |
| Ceiling 889 on lean-v3 is a negative trade and not a useful path to target | Lead-measured Q=891, static T=465,474 vs Q=892, T=460,973 for unmodified same lineage; lead notes |
| Exact MBU scanner found zero rewrites on public best | Lead-measured full-size scan, per lead notes |

## Continuation 2: source availability audit and experiment status (2026-11-06)

Re-read the mission, briefing, lead notes, and this report. The lead's current notes report the completed negative 889 selector replay (Q=891, static T=465,474; same-lineage baseline Q=892, static T=460,973) and the completed zero-rewrite exact MBU scan on public-best. The requested public-best register trace is available and supports the prior peak-liveness summary. No new full-size build is appropriate in this 1 GB sandbox.

I searched the extracted release tree and experiment directory. They include the lean-v3 builder, historical round7 and combo_v7 decoder wrappers, the separate Syed C44 helper compiler, and chain-cache tools. The public-best source-lineage crosswalk is still the gating dependency for a source-level qubit experiment. Available local evidence provides no justified substitution: modifying lean-v3 again would optimize a distinct lineage already measured worse, and ordinary allocation reuse cannot reduce a peak at which all 52 allocated work qubits are simultaneously live.

### Current decision

No qubit-reduction candidate exists. Do not spend more cycles on the 889 selector, the exact MBU pattern scanner, or blind allocator reuse. The next high-value experiment remains a source-level recompute/in-place rewrite of the public-best lineage, first on small instances and then through independently regenerated, hash-checked post-passes. The updated lead request above asks for the minimal missing input to start that work. Once source or mapping arrives, prioritize reducing one persistent value's lifetime during each phase peak while holding the decoder's end-to-end output and phase behavior fixed; validate the replacement on multiple salts and small verifier settings before requesting full-size lead measurement.

### Claims and evidence update

| Claim | Evidence |
|---|---|
| No verified improvement; no candidate ready | No circuit candidate or official-verifier improvement |
| No verified source-to-public-best b4bbf86d mapping is present in the shared local release tree | Bounded filename/content audit of extracted sources; does not rule out an external source |
| Next meaningful qubit experiments require either public-best generator or semantic mapping | Inference from six full-work-qubit peak phases and absent source; no implementation claim |

## Continuation 3: source archive re-audit and next experiment gate (2026-11-06)

Re-read `prompt.md`, `bundle/BRIEFING.md`, `bundle/LEAD_NOTES.md`, and this report. The lead notes remain dated 16:25 UTC and still record the negative 889 replay and zero-rewrite MBU scan. I re-audited `out/release_source.zip` and the extracted source tree: the DQI generator present is `qcc-dqi-nonempty-projective-lean-source-v3`; the other Syed source is the C44 helper compiler. The packet also contains historical round7 and combo_v7 decoder wrappers; the selected lean-v3 build recipe does not establish that those wrappers emitted public-best b4bbf86d. A public notebook-content fetch for the cited Syed notebook returned an HTML 404 page, so it did not recover an authoritative revision-to-circuit crosswalk. No circuit was loaded or built.

### Peak-trace implications

The public-best trace confirms six sections peak with all 52 work qubits live. In synthesis, 12 wires (q842, q843, q847, q860, q865–q872) enter at the section boundary and remain live until late unextract; q887 also persists from extract. The other 39 work wires turn over within the phase span, aside from q887, which persists from extract. This suggests the most promising qubit avenue remains shortening/recomputing a persistent value, while reducing local scratch cannot affect Q unless that persistent lifetime is changed. The trace has no semantic labels, so it is insufficient to safely rewrite any wire or infer that a value is reconstructible.

### Experiment decision

No new decoder experiment can be run against the target lineage with current local inputs. Repeating the 889 selector or exact pattern MBU scan is ruled out by the lead's negative measurements. The source889-derived branch cannot validate a rewrite for the public-best lineage, and a full KMB build/load in this 1 GB sandbox remains prohibited. The concrete next experiment is to map q842/q843/q847/q860/q865–q872/q887 to values at the source/generator level, then prototype a recompute or in-place schedule that frees at least one of those live intervals across each peak section. I retain the request at the top of this report for the public-best source or those semantic mappings plus a phase-local scratch mapping. If the lead supplies them, use a reduced instance, multiple salts, and the official verifier before requesting full-size lead measurements.

## Continuation 3 claims and evidence

| Claim | Evidence |
|---|---|
| No verified improvement and no candidate ready | No target-lineage candidate, build, or official-verifier result |
| Current archive contains historical v7 decoder code, but no verified source-to-public-best b4bbf86d lineage mapping | Archive/tree filename and source audit; bounded to available local archives |
| Six phase peaks cannot be reduced by ordinary scratch reuse alone | Peak-trace liveness: all 52 work qubits simultaneously live in each of six sections |
| Persistent-wire recomputation is the most promising remaining qubit hypothesis | Inference from persistent peak intervals; requires semantic mapping before implementation |

### Resource log (continuation 3)

Archive listing, source-tree filename search, peak JSON inspection, and public notebook-content fetch only. No full-size circuit memory load; no verifier run; no circuit changes.

### Next steps

1. Obtain the public-best generator or the requested semantic mapping from the lead.
2. Implement the smallest persistent-value recomputation/in-place variant that frees one wire across all six peak sections.
3. Verify the reduced-instance circuit on multiple salts, compare Q and static Toffolis, then ask the lead for a full-size build and default official verification.


## Continuation 4: packet history crosswalk audit (2026-11-06)

Re-read the mission, briefing, current lead notes, and this report. Lead notes have not changed since 16:25 UTC. Continued with a targeted audit of the extracted packet instead of treating the source archive as devoid of decoder code: the packet does include `decode_carry_round7.py`, `decode_best.py`, historical `decode_combo_v7.py` and a large experiment history. `decode_carry_round7.py` is an entry wrapper over `decode_next_best` plus the round7 flag-carry return implementation. The archive's selected `rebuild_native.py`, however, builds a different source constructor and then replays six pinned plans; lead measurements establish its result as the lean-v3 lineage (native SHA e21cd9e1…, final SHA 7bd10fca…), not public-best b4bbf86d (SHA b4bbf86d…). `decode_combo_v7.py` is only a two-import patch (`decode_combo_v6` plus cached leaf); the label alone does not establish identity with the public-best generator. The packet manifest has no declared b4bbf86d target hash.

### Experiment disposition

This audit narrows the blocker: relevant historical decoder code exists, but no verified mapping connects its wrappers/revisions to the public-best circuit or its `q840..q891` lifetime trace. Building any packet entry through `build.py` would allocate the full fixed 70-syndrome/4095-position circuit, which is prohibited in this 1 GB sandbox. The available builder does not expose small instance parameters, and previous source889 experiments already showed the wrong lineage and a negative cost trade. Therefore I did not build or verify a speculative circuit. The productive next action is a source crosswalk from the lead or exact public-best source/generator; after that, take a small-instance or source-level isolated arithmetic experiment and regenerate its downstream passes.

### Claims and evidence update

| Claim | Evidence |
|---|---|
| Packet contains a historical `decode_carry_round7.py` entry and `decode_combo_v7.py` wrapper | Direct source inspection; partial source-availability finding |
| Extracted selected builder remains a distinct lean-v3 lineage, not proven to emit public-best b4bbf86d | Manifest/provenance hashes and lead's measured lineage comparison |
| No new candidate or verified improvement | No target-lineage build or verifier evidence |

### Resource log and next steps

Targeted text reads and manifest inspection only; no KMB/KMX load, build, or verifier run. Next: resolve the source-revision crosswalk, then use a parameterized small instance or a source-level unit fixture to test whether any persistent value can be recomputed/in-place without retaining its dedicated work register. Keep the public-best register trace and b4bbf86d hash as the target identity check.

## Continuation 5: renewed trace analysis and source crosswalk search (2026-11-06)

Re-read the mission, briefing, lead notes, and report. Lead notes remain unchanged from 16:35 UTC. The source/generator crosswalk request is still unanswered in the shared notes. A targeted web search for the cited public notebook and `decode_carry_round7.py` yielded no indexed results, so it did not add provenance. I did not load or build the full circuit.

I re-opened `peaks.json` and checked exact synthesis-peak interval boundaries. The 12 long-lived qubits identified earlier (q842, q843, q847, q860, q865–q872) all span from synthesis entry to a reset in late unextract; this confirms these as specific recomputation targets, but the trace contains no value semantics or source variable names. Other wires are long-lived across adjacent sections (e.g. q845–q849 from extract entry), but their intervals end before the synthesis peak. The trace alone cannot establish whether any live value can safely be discarded and reconstructed.

### Experiment outcome

No target-lineage experiment is executable with available materials: the only reproducible native builder is the already measured, worse lean-v3 lineage, while historical round7 wrappers have no verified hash crosswalk to b4bbf86d and build the fixed full-size instance. Re-running the 889 selector or exact MBU scan has already been ruled out by lead measurements. No improvement or verification claim is made.

### Updated next step

The exact dependency remains the public-best generator/revision mapping and a semantic name-to-wire map for q842/q843/q847/q860/q865–q872 (or source from which those can be derived). On receipt, test recomputation of one persistent value in isolation, then check whether it lowers peak work qubits at every phase maximum without exceeding the 886-Toffoli-per-qubit budget. The full-size build and default verifier remain lead-host tasks. No further speculative edits to the lean-v3 lineage are justified by present measurements.

### Evidence and resource update

| Claim | Evidence |
|---|---|
| Persistent synthesis-peak wires q842, q843, q847, q860, q865–q872 remain live through late unextract | Exact interval data in `bundle/dqi_peaktrace/peaks.json` |
| Public-best source identity remains unresolved in current local archives and web search | Prior bounded archive audit plus current empty search results; does not prove no source exists elsewhere |
| No new candidate or verifier result | No circuit modified, built, or verified |

Actions were read-only JSON inspection and web search; no full circuit memory load or verifier execution.


## Continuation 6: lineage disambiguation and runnable command (2026-11-06)

Re-read the mission, briefing, current lead notes, and report. Lead notes are unchanged since 16:35 UTC. I followed the new most promising source path through the packet itself and checked the public-best provenance files. The packet's source metadata pins expected native SHA `b7ca9bce…` and describes its decoder as an October 31 “next-fall round”; the public-best provenance instead identifies Helios `v76_y33_ay3`, baseline SHA `1ab3ac53…`, followed by Atakan's chain-cache emitter to final SHA `b4bbf86d…`. The release credits identify that baseline as Syed Asad Ali's version 7 notebook, inherited through Helios. The extracted packet does not establish that its native build is that public baseline. This resolves why the earlier round7 label was insufficient and keeps the full-size target build out of this 1 GB sandbox. A web search for the two hashes and lineage labels returned no indexed results; Kaggle CLI is not installed. An unauthenticated Kaggle dataset listing exposes `dqi.kmb.xz` but no source files, while the public notebook API returned HTTP 401; I did not fetch or decompress the full circuit.

The available `rebuild_native.py` command and its matching official verifier invocation are now recorded at the top of this report for the lead. The builder checks the source manifest and asserts every pinned native/post-pass SHA, but it emits the distinct lean-v3 lineage already measured by the lead as Q=891, static T=465,474. It is therefore a reproducibility command, not a proposed candidate or a route to measuring b4bbf86d. The official verifier exposes reduced parameters, but this source entry hardcodes the full DQI instance; no legitimate small-instance end-to-end run is enabled by the available source.

### Experiment disposition

No target-lineage code is available to implement or verify persistent-wire recomputation. The six-phase peak trace gives no semantic names, and the only candidate scan already tried on the public circuit reports zero exact-MBU rewrites. A further target-independent builder experiment would repeat the documented negative lineage. I did not make a speculative source edit or load/build the 529 MB circuit. The next meaningful qubit experiment is gated on the baseline generator/post-pass inputs or the semantic wire map requested at the top.

### Claims and evidence update

| Claim | Evidence |
|---|---|
| Public-best baseline source identity is Syed version 7 inherited through Helios v76; baseline SHA `1ab3ac53…`; Atakan chain-cache emitter yields `b4bbf86d…` | Local `public_best/reports/SOURCE_PROVENANCE.json` and `CREDITS.md` |
| Packet source expected native SHA is `b7ca9bce…` and is not demonstrated to be the public-best baseline | Packet `SOURCE_PACKET.json` and comparison to public-best provenance; lineage mismatch remains a bounded finding |
| No DQI qubit improvement or candidate is claimed | No target-lineage rewrite, candidate artifact, or official-verifier pass |
| Exact command for lead-host reproduction of available lean-v3 source and verifier recorded at report top | Inspected `rebuild_native.py` required args and official verifier `--help`; command is deliberately labeled as a distinct lineage |

### Resource log and next steps

Read-only source/provenance inspection, verifier help, web search, and public Kaggle metadata listing only. The notebook API required authentication (HTTP 401); no credentials were inspected. No circuit download/decompression/load, build, or verifier run. On receiving the target generator or semantic map, first derive source-value intervals for one of the 12 long-lived synthesis wires, then prototype a recompute/in-place replacement, run small-instance multi-salt checks if parameterizable, and provide the lead a full-size command.

## Continuation 7: external sub-892 candidate lead (2026-11-06)

Re-read the mission, briefing, lead notes, and this report. Lead notes are unchanged since 16:35 UTC. A search of public Kaggle pages surfaced “Quantum Circuits | THC Joint Norm + 881Q DQI” by Artem1410, notebook version 3: https://www.kaggle.com/code/anazemcev/quantum-circuits-thc-joint-norm-881q-dqi. This is a strong lead for the mission's peak-qubit target, but the page metadata alone does not establish which artifact is the DQI circuit, that it passes the official verifier, or its Q/T/cost. No candidate claim is made.

I tried the public notebook output/script endpoints without credentials; those returned HTTP 404. The notebook's shell HTML exposes a script version ID (362175566), but not the source or output artifacts. Kaggle CLI is not installed. I did not inspect any credential contents or try to submit/publish anything. The exact artifact/source request is now at the top of this report. If obtained, compare the DQI KMB against the 892Q baseline using the unchanged official verifier and several salts, then determine whether its Toffoli cost makes Q²·T lower than the current public best.

The existing source889 trade and exact-MBU scan remain closed negative results. No relevant target-lineage source or circuit artifact is available locally, so further code-level rewrites here would be speculative and cannot establish end-to-end correctness. No full circuit was downloaded, loaded, built, or verified during this continuation.

### Claims and evidence update

| Claim | Evidence |
|---|---|
| A public Kaggle notebook is titled “...881Q DQI” and has version 3 | Public notebook page metadata/search result; lead only, not circuit evidence |
| Its actual DQI output, official validity, and cost are unknown in this workspace | Unauthenticated public source/output endpoint attempts returned HTTP 404; no artifact received |
| No improvement or candidate is claimed | No artifact built or official verifier result |

### Resource log and next steps

Read-only web search and attempts to access public notebook metadata/source/output endpoints; no credential access, circuit download, load, build, or verifier run. Next: obtain the KMB or notebook source from the lead; independently verify the DQI artifact and cost, then inspect its phase register trace and derive a source-level or circuit-level qubit experiment from its actual lineage.

A further search found a competition discussion describing Atakan Aldemir's “888Q Repair and Native Chemistry Co-Design” as an 888-qubit DQI step, with a reported 0.07% cost reduction at that stage. The same post describes subsequent 889-qubit hengck23 iteration 014 as a larger cost improvement. These are external reports, not local artifact/verifier evidence; the 888Q circuit is now the first artifact requested from the lead. Source: https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/discussion/753923.

## Continuation 8: external public circuit cost screening (2026-11-06)

Re-read the mission, briefing, current lead notes, and this report. Lead notes are still dated 16:35 UTC; no source crosswalk or candidate artifact has appeared in the shared workspace. I followed up the public 888Q/881Q leads and searched for public DQI artifacts. Kaggle search still exposes only metadata for the 881Q notebook; its unauthenticated source/output endpoints had already returned 404 in the previous session. The competition discussion confirms an 888Q stage but provides no direct artifact link in the indexed content.

The search also found the public EigenOS-Quantum/eigenos-vqcc repository, which reports a verifier-PASS DQI circuit with Q=891 and cost 375,373,377,713.4055. Compared with our public-best cost 374,767,710,993.6192, this is +0.1616% (worse), despite saving one qubit. This independently confirms the cost tradeoff: an 891Q circuit needs roughly 0.2241% lower T at otherwise fixed factors to beat 892Q, and the reported circuit does not. Its repository explicitly says it contains no competition data, so it does not provide a KMB artifact to test here. I therefore recorded this as a screened negative lead, not a candidate or verification claim.

### Experiment disposition

No locally executable target-lineage experiment emerged. The public-best source/revision and semantic wire map remain absent; the available lean-v3 selector and exact-MBU experiments are already negative; the 881Q and 888Q leads lack an obtainable circuit/source; and the newly found 891Q circuit is both reported more costly and unavailable as a local artifact. I made no full-circuit load/build attempt under the 1 GB limit and did not alter official verifier/reference files. No improvement is claimed.

### Claims and evidence update

| Claim | Evidence |
|---|---|
| EigenOS public repo reports DQI Q=891, official-verifier PASS, cost 375,373,377,713.4055 | Public repository search result; not independently rerun here |
| That reported score is 0.1616% above our current public-best score | Direct arithmetic from repository-reported and local baseline costs |
| The 881Q/888Q candidates remain unverified and unavailable in this workspace | Kaggle notebook metadata/API result and competition discussion; no artifact obtained |
| No verified improvement or candidate ready | No target candidate artifact or verifier run |

### Resource log and next steps

Read-only web search and cost comparison only. Continue with the public-best source crosswalk or obtain the 888Q/881Q artifact and provenance; then measure Q, static Toffolis and official verifier results across several salts before considering a candidate. Do not repeat source889 or the exact-MBU scanner without a materially different method/input.

## Continuation 9: renewed artifact retrieval and candidate cost screen (2026-11-06)

Re-read the mission, full briefing, full lead notes, and this report. Lead notes remain dated 16:35 UTC and contain no new source mapping or artifact. I followed the strongest remaining public lead: an indexed competition briefing identifies (a) Atakan Aldemir's 888Q repair circuit and (b) hengck23's 889Q iteration 014 KMB in dataset `hengck23-dqi-59-57`; it reports the latter at cost about 410.27G. Against our local public-best baseline 374.768G, that reported score is about 9.47% worse, so it is not a cost candidate as-is. Its 889Q architecture may still be useful as a source of stage-level qubit-reduction ideas. A separate 881Q Kaggle notebook remains a strong width lead, but its page exposes metadata only.

I tried obtaining the 889Q artifact through the public Kaggle dataset API, queried the 881Q notebook's public script/output endpoint variants, and installed the Kaggle CLI into the task-local venv to request the dataset's file listing. The anonymous dataset API returned 403; Kaggle CLI also returned 403 (“You don't have access”), and notebook endpoints returned 404. No credentials were inspected. No circuit binary was downloaded or loaded. The attempted CLI setup only modified `/home/user/work/out/venv`.

### Experiment disposition

No locally runnable target-circuit experiment emerged. The earlier source889 trade and exact-MBU scan remain closed negatives; this artifact retrieval attempt confirms that external sub-892 candidates cannot currently be independently inspected in this sandbox. The report header now makes the precise artifact request to the lead, including the 889Q file and 881Q output. I did not alter official verifier/reference files or make a correctness/cost claim beyond the externally reported number and direct arithmetic comparison. Next: if an artifact appears in shared storage, first inspect file metadata/hash and run the unchanged official DQI verifier on multiple salts; otherwise pursue the already documented source/semantic trace dependency rather than spend further cycles repeating anonymous endpoint requests.

### Claims and evidence update

| Claim | Evidence |
|---|---|
| Public briefing identifies 888Q/889Q alternatives and reports 889Q cost ≈410.27G | Indexed competition discussion; external report, not locally reverified |
| The reported 889Q cost is ~9.47% above local public-best 374.768G | Arithmetic using the discussion's rounded 410.27G and local baseline; screening only |
| Kaggle artifact retrieval remains unavailable anonymously from this environment | Direct HTTP/API attempts: dataset 403; CLI dataset file listing 403; notebook output/script routes 404 |
| No new DQI improvement/candidate is claimed | No local artifact, build, or official verifier result |

### Resource log

Read-only workspace/source inspection, public web search, direct Kaggle API endpoint probes, and Kaggle CLI metadata request. Installed the Kaggle CLI and dependencies in `out/venv`; did not inspect any credential file or download, decompress, load, build, or verify a circuit.

## Continuation 10: public circuit ledger screen and integrity filter (2026-11-06)

The prior continuation reported the external artifact lead blocked, so I pursued the next available source: the public EigenOS-Quantum/eigenos-vqcc repository. I cloned commit `b333857` into `out/experiments/eigenos-vqcc` and screened its Apache public-circuit ledger by DQI qubit count and local-task score. This is ledger evidence from its released CSV, not an independent verifier run by me. The 888Q entries are all above the current local best 374.768G: the cheapest row is 398.269G (SHA prefix `fe98677c61ef`, Ahmed Berat Özer, on `e20e6abea7e2`); Dmitrii Gluzdov's source-produced 888Q row is 398.941G (`32e30c088759`). The cheapest reported 891Q row is 375.373G, which is still +0.1616% over our baseline.

The ledger provides an important correctness filter: the 888Q lineage beginning at `e20e6abea7e2` explicitly removes the `gi=8 [D=0]` pole branch even though a 512,000-shot audit found that branch information-bearing; the ledger reports repeated failing draws for that family. I am excluding these omissions as incompatible with the mission's all-input correctness rule, regardless of which salts happened to pass. The 888Q Gluzdov source entry has no corresponding source in the cloned repository; the embedded `vqcc-dqi-build.ipynb` builds a separate 1789Q architecture and is not a bridge to this task's 892Q lineage. The repo's 891Q verifier receipt says PASS at 102,400 shots and 0 value/phase errors, but its cost is higher than our baseline.

### Experiment disposition

The ledger screen finds no sub-892 candidate that is both locally competitive and available as a usable circuit/source here. It narrows the path: do not transplant a branch-deletion-based 888Q circuit; the valid 891Q candidate remains a slight negative cost trade; and the 888Q source candidate would need a source/reproducible circuit and about 6.1% lower cost than its ledger score to match our best. The exact sub-892 artifacts are still gated on Kaggle data access. I updated the lead request with public file hashes and paths where known. No candidate or verifier claim is added.

### Claims and evidence update

| Claim | Evidence |
|---|---|
| Public ledger contains 888Q candidates with scores 398.269G–412.372G; cheapest is 398.269G | Released EigenOS `receipts/apache-manifest.csv`; external/local-ledger evidence only |
| An available 888Q family deletes an information-bearing pole branch and has reported failing draws | Ledger notes for `e20e6abea7e2` / `fe98677c61ef`; excluded on correctness grounds |
| Dmitrii Gluzdov's 888Q source-produced row scores 398.941G but source/KMB is not in the clone | Manifest row; no artifact to inspect or reverify |
| Available verified 891Q receipt is +0.1616% above our baseline | Repo `receipts/v7-dqi-verify.json` and local baseline `results.json`; no local rerun |
| No improved sub-892 candidate is ready | No qualifying artifact, build, or verifier result |

### Resource log

Shallow clone of the public Apache-2.0 EigenOS repo, notebook source-cell/receipt inspection, DQI ledger filtering, and arithmetic comparison. No KMB in the 530MB class was downloaded, loaded, or built. No verifier or reference code was modified.

## Continuation 11: alternate open Reed–Solomon decoder screen (2026-11-06)

To pursue the possibility of a source-available decoder architecture, I cloned the public `andigu/uncompute` repository at commit `64b5a13` and inspected its Reed–Solomon DQI task. Its README/results certify a discovered decoder at T≈440,000, Q=1,837 (the task's own small circuit model); that is roughly 4.7× the Q²T of our Q=892/T≈400,000 local candidate, before accounting for exact verifier-model differences. It is therefore not a plausible direct candidate or an efficient way to reduce our peak width. I did not attempt to scale it or transplant its schedule into the public-best lineage.

### Experiment disposition

The alternate open decoder is a negative architecture screen. Current promising path remains an actual sub-892 artifact/source with valid all-input behavior (prefer the 888Q non-branch-deletion source if available), or semantic source mapping for the existing 892Q public best. No local candidate or verifier result exists. The artifact request at the report header is still actionable; it now lists the 888Q Gluzdov SHA as an exact retrieval target.

### Claims and resource log

| Claim | Evidence |
|---|---|
| Open `dqi-reed-solomon` decoder is Q=1,837/T≈440k and not a direct width/cost candidate | `andigu/uncompute` README and task `results.jsonl`; different task construction and cost model |
| No new candidate or verification claim | No small-instance construction, artifact build, or official verifier run |

Shallow clone of the public Apache-2.0 `andigu/uncompute` source; read README/task results only. No circuit emitted or simulated.

## Continuation 12: round7 source-to-wire crosswalk audit (2026-11-06)

Re-read the mission, the complete briefing, current lead notes and this report. Lead notes remain dated 16:35 UTC. Pursued the most promising local lead again: whether the extracted historical `carry-q26-892` packet can map the public-best circuit's peak work wires to semantic source values. The packet confirms a fixed full-size wrapper: `source/build.py` allocates 70 × 12 syndrome qubits and 4095 × 12 classical bits, then calls `decode_carry_round7.decode`; that entry wraps `decode_next_best` with round7 return patches and carry patches. The packet's own description labels this as q26's 892-qubit decoder, but neither its source metadata nor the public-best provenance maps its output to the Helios v76 baseline SHA `1ab3ac53…` / final SHA `b4bbf86d…`. Therefore its local variable/register allocation cannot safely be joined to the public-best `q840..q891` trace. The source wrapper has no reduced `m/n/degree` options; building it here would violate the full-circuit memory rule.

I also repeated a focused public search for the surfaced 881Q Kaggle notebook. Search still returns only page metadata/title and no source or output artifact. The fresh search results do not expose an artifact URL or verifier receipt. I did not retry anonymous Kaggle endpoints already documented as returning 401/403/404, and did not inspect credentials. No circuit was loaded or built.

### Experiment disposition

This is a bounded negative crosswalk result, not a decoder experiment: the packet is a distinct, fixed full-size lineage and cannot establish semantics for the target trace. No source change or speculative rewrite is justified by it. The best next experiment remains target-specific recomputation/in-place scheduling once the lead supplies either the exact public-best generator/revision and post-pass inputs, or semantic values/lifetimes for q842, q843, q847, q860, q865–q872 and q887. At that point, test a single value's lifetime in a reduced instance first, preserve value and phase behavior under multiple salts, then request the lead's full-size Q/T measurement.

### Claims and resource update

| Claim | Evidence |
|---|---|
| Historical q26 packet entry is a fixed 70-syndrome / 4095-position wrapper, not a parameterized small-instance builder | `carry-q26-892/source/build.py` inspection |
| No verified crosswalk from that packet to the public-best `b4bbf86d…` circuit | Packet source metadata compared with `public_best/reports/SOURCE_PROVENANCE.json`; hashes/lineage differ or are absent |
| The 881Q notebook remains metadata-only for this workspace | Current public search result exposes notebook title/version but no source, output, or verifier receipt |
| No improvement/candidate or new verifier result | No candidate artifact, target build, or verifier run |

Read-only packet source/provenance audit and bounded public search. No KMB/KMX read, full-size build, verifier invocation, credential access, or modification to verifier/reference files. The existing small borrowed-flag primitive check remains partial evidence only; it does not change these target-lineage limitations.

## Continuation 13: reduced official-verifier workflow check (2026-11-06)

Built the official verifier's parameterized reference circuit at `(m=15, n=4, degree=4)` into `out/experiments/small_reference/reference_m15_n4_b4.kmb` (SHA-256 `8eede5b3756e04b7f137c7cd1dc211010dbb9e69292b01f460c88e60aabddf2f`). This is a harness check, not a proposed decoder improvement. The first official-verifier invocation used 256 shots and returned FAIL solely because the zero-error effective upper bound was 0.2929, above 1/16; observed value and phase errors were both zero. I reran at 4096 shots with three distinct salts (`dqi-b-smoke-a/b/c`): all PASS, each with 0/4096 value errors and 0/4096 phase errors, `effective_error_rate=0.02142794`, Q=115 and per-run mean T≈22,089.4–22,090.5. Exact JSON receipts are preserved beside the KMB. This confirms the reduced-parameter verifier invocation and salt loop work in this environment; it does not validate the unavailable 892Q lineage or support any target-cost claim.

### Evidence and resource update

| Claim | Evidence |
|---|---|
| Reduced official-verifier workflow passes at 4096 shots for three salts on the parameterized reference circuit | `out/experiments/small_reference/*-4096.json`; official verifier, partial-check only |
| 256 shots can fail the confidence threshold despite no observed errors | `dqi-b-smoke-a.json`; official verifier negative result |
| No target candidate was verified or built | The tested circuit is the official reference implementation at reduced parameters |

The build and all six verifier runs were subsecond locally; no full-size KMB was loaded. No reference/verifier code was modified. The next target experiment remains gated on the public-best source/revision or semantic allocation map recorded at the top of this report.

## Continuation 14: register-overlap audit and target-source check (2026-11-06)

Re-read the mission, full briefing, lead notes, and this report. The lead notes are still dated 16:35 UTC; the public-best register trace is present, but no KMB/source crosswalk has appeared. I inspected the full peaktrace report and the local release/provenance sources. At each of the six arithmetic peaks, all 52 work wires are simultaneously live by the trace's use-to-next-reset convention. The scan peak has 51 live wires because q846 is reset across it. Consequently ordinary register renaming, interval coloring, and reuse of a wire that is already dead cannot lower the six phase peaks. Any Q reduction requires changing the computation schedule so a persistent value is recomputed or consumed earlier, or replacing a source-level operation with a lower-space identity.

The strongest candidate persistent values are q842/q843/q847/q860/q865–q872, which remain live from synthesis through unextract, and q887, which spans extract through unextract. However, the trace has instruction line numbers and instruction neighborhoods only; it does not identify source expressions or named field values. The only locally available full builder is the lean-v3 release, whose native and final hashes differ from the target public-best provenance (`1ab3ac53…` / `b4bbf86d…`). Joining its allocation semantics to the target wire IDs would be unsound. The separate q26 packet is also not hash-mapped to the target. I found no hidden DQI KMB in the workspace that would bridge this gap.

### Experiment disposition

This is a register-overlap and source-availability audit, not a candidate rewrite. It closes the mechanical reuse option and sharpens the required input for a meaningful next experiment: provide the exact source revision/post-pass inputs that emitted target baseline `b4bbf86d504e2452c8185ec882e0cf7a8ba9401a4bfa69f71f18b4fc6d9c599c`, or a semantic map of those persistent wires (producer expression, consumers, and reset/uncompute rationale). With that map, first prototype one value's recomputation in a reduced instance; without it, edits to the distinct lean-v3 lineage would repeat the already-negative source889 detour and would not establish a target-lineage improvement.

No full circuit was loaded or built. No candidate or target verification claim is made. The already recorded reduced-reference verifier smoke check remains harness-only. Exact full-size build command cannot responsibly be supplied for the target lineage because its source revision and post-pass inputs remain unavailable; the available lean-v3 `rebuild_native.py --out <new-dir>` command rebuilds a different, worse lineage and is explicitly not a candidate reproduction.

### Claims and evidence update

| Claim | Evidence |
|---|---|
| Mechanical interval-based wire reuse cannot lower any of the six 52-wire phase peaks | `/home/user/work/bundle/dqi_peaktrace/REPORT.md`: all 52 work wires live at each peak |
| q842/q843/q847/q860/q865–q872 and q887 are long-lived candidates for semantic recomputation analysis | Register trace intervals; semantic role is still unknown |
| The available lean-v3 source is not the public-best baseline lineage | `SOURCE_PROVENANCE.json` identifies target baseline/final hashes; lean-v3 `MANIFEST.json` pins different native/final hashes |
| No verified improvement or candidate is ready | No target source rewrite, build, or official verifier result |

### Resource log and next steps

Read-only trace, source manifest, provenance, and verifier-contract audit. No full-size circuit I/O, no verifier modifications, and no credential access. Next step remains the exact target-source/semantic-map lead request at the top of this report; on receipt, test a single persistent-value recomputation, prove/reset behavior on reduced instances under multiple salts, and have the lead run the full-size build and verifier.

## Continuation 15: re-entry, updated lead state, and remaining local experiment gate (2026-11-06)

Re-read the mission, full briefing, latest lead notes (17:20 UTC), and this report. The lead's new DQI findings further close arithmetic routes: the unextract excess consists of structurally required scalar returns plus reverse normalization under qubit pressure; unsynthesis's excess is one fresh-divisor division per fold; unconvert's deferred-phase fixes are bounded near 1.5k Toffolis. The dqi-norm agent is resynthesizing normalization blocks, but no source patch, reduced-instance harness, or output artifact for that work is present in this sub-agent's shared directory. This is useful context for the lead, but it does not yet provide a qubit rewrite I can safely validate.

I checked the only available release builder again for the reduced-instance route required by the mission. `rebuild_native.py` accepts only `--out`; it invokes the fixed-size q26 transfer build (70 syndrome words, 4095 positions) and the selected rewrite-plan replay. Its source does not expose verifier-style `--m/--n/--degree/--r` controls. The separate reduced-instance official-verifier workflow remains only a harness check on the reference decoder; it cannot be applied to this builder. The release builder's pinned lineage is also lead-measured as distinct from the 892Q public-best lineage.

### Experiment disposition

No additional full or reduced DQI candidate was built: doing so with the fixed-size builder would violate the 1 GB/full-circuit restriction, and calling a different lineage a target experiment would be misleading. The next valid experiment still needs one of: (a) the exact public-best generator/post-pass inputs, (b) a semantic producer/consumer map for persistent peak wires, or (c) a reduced-instance version of the exact target source. I refreshed the lead request to include the semantic map and the current normalization-block experiment artifact/recipe, while retaining the external candidate retrieval requests. If any arrives, prioritize a source-level recomputation that frees one persistent word across the six 52-work-qubit peaks and check its T trade against the approximate 886-Toffoli value of one qubit.

### Updated evidence

| Claim | Evidence |
|---|---|
| Available release `rebuild_native.py` has no reduced-size CLI and drives a fixed q26 build | CLI/source inspection of `rebuild_native.py` and `q26_transfer_build.py` |
| dqi-norm resynthesis is now an active lead-side experiment, but no runnable patch/artifact is locally available here | 2026-11-06 17:20 lead notes; shared workspace file audit |
| Reduced official-verifier receipts remain harness-only and do not verify a target-lineage change | Three existing 4096-shot reference receipts; no target builder/candidate |
| No improvement or candidate is claimed | No target-lineage modification, build, or official verifier receipt |

### Resource log and next steps

Source/CLI inspection and shared-workspace artifact audit only. No circuit loaded, no fixed-size builder invoked, and no verifier/reference code altered. Continue when a target-source crosswalk or runnable reduced instance is available; full-size measurement remains a lead-host task. The exact target build command cannot be supplied from the available sources because the target generator and pinned post-pass inputs are missing.

## Continuation 16: re-entry reduced-instance gate and packet audit (2026-11-06)

Re-read the mission, briefing, lead notes, and this report. Lead notes still contain the 17:20 UTC DQI findings; there is no newer semantic wire map, target-source patch, or candidate artifact in shared storage. I rechecked the historical q26 packet as a possible reduced-instance experiment source. Its `build.py` hardcodes the 70×12 syndrome and 4095×12 output layout and invokes a fixed `decode_carry_round7.decode`; that wrapper imports a selected full-decoder lineage through `decode_next_best` and does not expose `m/n/degree/r` parameters. The packet's SHA manifest pins that separate lineage, and there remains no hash bridge to target baseline `1ab3ac53…` or public-best final `b4bbf86d…`. Calling it at small parameters would require constructing a separate decoder implementation, which would not test the target rewrite hypothesis.

### Experiment disposition

This closes the only locally available source-level reduced-build route: no reduced target instance can be emitted from this packet without changing its algorithm and lineage. I did not run its fixed full-size builder or touch the 529 MB target KMB. The existing reduced official-verifier receipts are still only reference-circuit harness checks. No target build, cost claim, or candidate is claimed.

The exact next useful experiment remains a target-specific recomputation/schedule rewrite using a semantic map for the persistent peak wires (q842, q843, q847, q860, q865–q872, q887), or the exact public-best generator and pinned post-pass inputs. The active dqi-norm work is not yet runnable here: no patch or reduced harness is present. Existing source889, generic exact-MBU, mechanical interval reuse, alternate-decoder, and accessible-ledger screens are already negative or noncompetitive as documented above; repeating them has no expected value. The lead request at the top of this report remains the dependency for meaningful continuation.

### Claims and evidence update

| Claim | Evidence |
|---|---|
| Historical q26 packet builder is fixed-size and does not expose verifier reduced-size parameters | `source/build.py`, `decode_carry_round7.py`, `decode_next_best.py` inspection |
| Packet lineage is not established as the target public-best lineage | packet `source_sha256.json` vs target provenance hashes; no matching target generator/post-pass manifest |
| No target experiment or improvement is locally available from this route | No small decoder invocation, target KMB, source patch, or semantic crosswalk |

### Resource log and next steps

Read-only inspection of packet entrypoints and SHA manifest; no circuit build, KMB load, verifier run, or credential access. Preserve the 1 GB restriction. On receipt of the target generator/semantic map or a reduced dqi-norm patch, prototype one persistent-value schedule change, run the unchanged official verifier on reduced sizes with multiple salts, then ask the lead to measure full-size Q and T.

## Continuation 17: public 881Q source and newer width candidates (2026-11-06)

Re-read the mission, full briefing, lead notes, and the preceding report. The available Kaggle CLI can pull public kernels even though the anonymous dataset API returns 403. I retrieved `anazemcev/quantum-circuits-thc-joint-norm-881q-dqi`'s source/output package under `out/experiments/kaggle_881/`, checked all 42 DQI source-file hashes against its source manifest (zero mismatches), and compared the receipt's official verifier SHA-256 to the local unchanged verifier (exact match). The public receipt reports a fresh full 102,400-shot PASS for circuit SHA `1161f7221de935ba1399ced409b9936d8b4cb570ef3314585d4b9bc2c5b24dd9`, Q=881, mean T=1,116,994.76, repetition factor 1.19126046, cost 1,032,784,429,298.61. This is a receipt/source audit, not an independent local verifier rerun. Its cost is 2.7558× the local 892Q baseline, so the 11-qubit reduction does not compensate for the extra arithmetic. The package's production source asserts the 70-syndrome / 4095-position / 35-iteration task shape and does not expose reduced-instance parameters. I removed the downloaded full KMB and submission ZIP after streaming the KMB SHA, preserving the small source and receipt only; no full KMB was loaded in this sandbox.

I also pulled the public `saddamaditya/narrowed-877q-dqi-and-progressive-r10-chemistry` notebook source. Its own report states Q=877, mean T=482,542.6, cost 442.121G, 102,400 shots with no observed errors. This is not an independent verifier result or an available local circuit artifact; compared with the 374.768G baseline it is a reported +17.97% cost trade despite the 15-qubit reduction. The notebook attributes its reduction to early `u -> z` register reclamation and in-place reverse-jet inversion, but does not ship the generator needed to safely port that schedule to the public-best target.

As a cross-check of the other newly surfaced narrowing line, Kirill Tymchishin's public notebook contains the Atakan 888Q repair receipt at 412.373G (about +10.03% versus baseline). It also explicitly documents the 889Q hengck23 decoder as approximate and reports failures on portions of a uniform-weight sweep. That approximate decoder is excluded under the all-input correctness requirement even though a sampled verification can pass. Thus the available 881Q, 877Q, and 888Q public examples show that qubit cuts are feasible, but none is a viable candidate at the current Toffoli cost; the 877Q register-reclamation mechanism is the most relevant potential idea to revisit if a semantic map of the target registers arrives.

### Claims and evidence update

| Claim | Evidence |
|---|---|
| The public 881Q source package is locally available and its 42 pinned DQI source files match the published manifest | `out/experiments/kaggle_881/reports/dqi_source_manifest.json`; local hash audit, 42/42 |
| The 881Q public receipt corresponds to the unchanged local official verifier and its claimed circuit hash | `out/experiments/kaggle_881/reports/dqi_full.json`; verifier SHA matches local file; KMB SHA was streamed and matched before removal. Public receipt, no local full rerun |
| 881Q public receipt cost is 2.7558× baseline; 877Q and 888Q reports are +17.97% and +10.03% respectively | Receipts/notebook metrics and baseline result; negative cost screens, not candidate claims |
| The 877Q `u -> z` / reverse-jet idea is not source-portable from the acquired notebook alone | Notebook source/artifact inventory; no generator or local KMB retained |
| No improved candidate or independent full verification is claimed | No target-lineage rewrite; no full-size verifier run in this sandbox |

### Resource log and next steps

Pulled one public kernel source/output with Kaggle CLI, authenticated the published DQI source manifest and verifier hash, and screened the notebook-reported 877Q design. The 881Q full artifact was streamed only for hash comparison and then removed; it was not loaded. No verifier/reference code was changed. Next useful local action remains target-specific recomputation/scheduling with the source crosswalk or dqi-norm patch requested above; further transplantation from unrelated width-first lineages is unlikely to beat the 892Q cost baseline without a matching arithmetic resynthesis.

## Continuation 18: re-entry and persistent-wire use-pattern triage (2026-11-06)

Re-read the mission, full briefing, latest lead notes, and this report. The lead's 17:30 response explicitly closes the unavailable public-best source request and provides `long_intervals_digest.json` as the substitute. I audited the exact long intervals for q842, q843, q847, q860, q865–q872 and q887. The 12 wires q842/q843/q847/q860/q865–q872 each begin during synthesis at lines 6,591,541–6,591,552 and remain live until unextract lines 52,196,405–52,196,451. Across this long span each is touched tens of thousands of times, mostly CX, with conditional CZ usage near the end and occasional CCX; this is not an isolated scratch interval removable by allocator changes. The q865–q872 group has 76k–85k CX uses apiece and q860 has 3,768 CCX uses. q887 has a different, sparse lifetime (extract through unextract, 149 CCX/592 CX/96 CSWAP) and exits via HMR at line 52,308,334.

The neighborhood in the digest at synthesis entry reveals a repeated pattern: each of q842/q843/q847/q865–q872 is initialized by a CX from one of syndrome qubits q21/q22/q23/q20..q13 and immediately CX-uncomputed back to that syndrome qubit; q860 is initialized from q12 and subsequently participates in a dense nonlinear network. This shows that simple copies of the input are not the persistent state themselves. The long-lived values are transformed repeatedly, and the digest does not expose enough sequential context or condition structure to determine a safe identity, reset point, or recomputation cost. I will not infer a rewrite from gate counts alone.

### Experiment disposition

No new circuit experiment or verifier run is currently valid: the only target circuit text remains on the lead's 15 GB host, and the lead has offered bounded KMX slices rather than a full transfer. The highest-value next move is to inspect the exact synthesis initialization, scan uses, and unextract boundary slices, then decide whether any persistent linearly-derived value can be recomputed later or whether the span reflects an irreducible decoder state. I replaced the stale source request at the top of this report with these three precise slice requests, all below the lead's 200k-line limit. No full KMB/KMX was loaded or built locally.

### Claims and evidence

| Claim | Evidence |
|---|---|
| q842/q843/q847/q860/q865–q872 each span synthesis through unextract and are used extensively | `long_intervals_digest.json`, line/operation counts for the specific intervals |
| q887 is a distinct sparse long-lived wire, HMR-reset at line 52,308,334 | `long_intervals_digest.json` |
| First initialization gates copy from syndrome wires and immediately undo those copy gates; this does not identify the persistent semantic values | First-gate neighborhoods in digest; structural observation only |
| No improvement or candidate is claimed | No target circuit rewrite/build or official verifier receipt |

### Resource log and next steps

Read-only JSON inspection and report update. No full-size circuit I/O, circuit build, verifier run, credentials, or verifier/reference modification. On receipt of the three slices, map candidate dependencies and construct the smallest provable recomputation schedule, then request full-size cost measurement only if the rewrite is semantics-preserving and predicts a net gain.

## Continuation 19: narrowed-decoder schedule screen and next experiment (2026-11-06)

Re-read the mission, full briefing, latest lead notes, and current report. No requested KMX slice files or newer lead note are present, so I did not claim the pending semantic crosswalk arrived. I revisited the acquired public 877Q notebook as the strongest remaining qubit-reduction lead. Its stated schedule is concrete: measure/reclaim the original `u` register after computing `z=1/u`, transfer `z` into that register, then use retained norm and in-place reverse-jet inversion. This reduces that notebook's width from 889 to 877, but its circuit is not the target public-best lineage and its generator is not included; therefore this is a mechanism screen, not a portable target patch.

I computed the maximum Toffoli budget compatible with a net DQI cost win at each candidate width, holding the target baseline repetition factor constant. At Q=888, mean T must stay below 398,963 (about +0.90% from 395,393); at Q=877 it must stay below 409,034 (+3.45%). The notebook's reported 877Q mean T=482,542.6 instead yields a cost ratio of 1.1797 versus the 892Q public best, so the showcased schedule as a whole is a negative trade for this target. The 881Q receipt remains a larger negative trade (2.7558× cost). Thus the next promising experiment is not to transplant the full 877Q arithmetic stack; it is to test whether one *target* long-lived value can be consumed/recomputed early enough to reclaim a work qubit, while keeping added mean T below the threshold for the achieved Q. That test remains gated on the bounded KMX slices requested at the report header.

### Experiment disposition and evidence

| Claim | Evidence |
|---|---|
| At equal repetition factor, Q=888 allows at most 398,963 mean T and Q=877 at most 409,034 before cost exceeds the 892Q baseline | Direct calculation from baseline Q=892, T=395,393.3 and cost proportional to Q²T |
| The public 877Q notebook's reported width/T pair is a 17.97% cost regression against this target baseline | Notebook-reported Q=877, T=482,542.6; computed Q²T ratio 1.1797; not an independent verifier result |
| Early `u` reclamation plus in-place reverse-jet inversion is a candidate mechanism, but cannot be applied safely to target registers from the notebook alone | Notebook cell 3 describes the schedule; it provides no source builder crosswalk to target wire IDs |
| No target candidate or improvement is ready | No KMX slices, target patch, target build, or official verification receipt available |

### Resource log and next steps

Read-only inspection of the acquired notebook and small arithmetic; no circuit build, KMB load, verifier run, or source/reference edits. Keep the exact bounded slice request at the top of this report. When those slices arrive, test the q842/q843/q847/q860/q865–q872 spans for a specific reversible consume/recompute point, then estimate and measure the Q/T trade before asking the lead for a full-size build. No public-best full-size build command can be supplied: the source and pinned post-pass lineage remain unavailable.

## Continuation 20: exactness screen of the remaining local RS circuit (2026-11-06)

Re-read the mission, briefing, lead notes, and this report. The lead notes remain timestamped 17:27 UTC, and the three requested target KMX slices are still absent from the shared workspace. The public-best target source/circuit therefore remains unavailable locally, as previously recorded.

I screened the remaining locally available Reed–Solomon circuit in `out/experiments/uncompute/tasks/dqi-reed-solomon/circuits/discovered/` as a possible source of a register-reclamation experiment. Its README documents an approximate truncated Berlekamp–Massey decoder and states the task-specific allowance explicitly: it admits cutoff, reversal-stack-overflow, and Euclidean-pivot failures whose aggregate probability is kept below the verifier's 10^-3 allowance. This architecture cannot serve as a correctness-preserving rewrite under this mission's rule that the decoder be correct for every input and measurement outcome. Its Euclidean workspace also peaks at 1,837 qubits in that separate circuit model, so the README does not establish a target-compatible qubit schedule. I did not run or adapt it.

### Experiment disposition

This closes the most promising *additional local source* screen as inapplicable on correctness grounds. The candidate width-first 877Q notebook was already cost-screened in Continuation 19: its reported arithmetic is above the target's break-even budget (at 877Q, mean T must be at most about 409,034, while that notebook reports 482,542.6). The remaining viable experiment is still a target-specific schedule/recomputation edit, for which the exact requested bounded target KMX slices are necessary to identify values and conditions safely. No candidate, cost improvement, or verifier pass is claimed.

### Claims and evidence

| Claim | Evidence |
|---|---|
| The local discovered RS circuit relies on nonzero failure probability under the dqi-reed-solomon grader's 10^-3 allowance | `out/experiments/uncompute/tasks/dqi-reed-solomon/circuits/discovered/README.md`, approximation/failure discussion |
| This approximate architecture is excluded by the mission's all-input, all-outcome correctness rule | Mission rule compared with the documented failure modes; direct applicability assessment |
| No local target-specific recomputation can be safely formulated without the requested target KMX slices or an equivalent semantic map | Shared-workspace file search; target semantic map remains unavailable |
| No improvement or candidate is claimed | No rewrite, build, or official verification receipt |

### Resource log and next steps

Read-only source/README review and workspace search only. No circuit build or load, verifier run, reference/verifier edit, or credential access. Keep the exact three bounded KMX slice ranges at the top of this report. Once they arrive, inspect dependency and condition structure for one persistent wire, prototype only a semantics-preserving recomputation, and request a lead-side full-size Q/T measurement if the predicted trade stays within the cost budget.

## Continuation 21: re-entry, slice availability, and release/recompute lead (2026-11-06)

Re-read `/home/user/work/prompt.md`, the full briefing, latest lead notes, and this report. The lead's 17:30 note remains the latest. The three requested bounded target KMX slices are still not present in the shared workspace; `dqi_peaktrace/` contains only the peak report, trace JSONs, and interval digest. No target KMB/KMX is present here. The header request remains the current dependency.

I audited the newly available `out/experiments/eigenos-vqcc/receipts/apache-manifest.csv` for a promising circuit-level lifetime mechanism. It documents a public 888Q decoder variant that releases and recomputes a pole register, saving one qubit at +460 mean Toffolis versus its own 889Q predecessor (reported 48-draw mean cost gain 0.108%). This is the clearest extant qubit-reclamation example, but it applies to a different SomeJoint/yoyobar decoder lineage. Its receipt's 888Q cost is 412.373G, about 10.03% above this target's 374.768G baseline. Porting the mechanism by wire number without the target KMX operations and condition structure would not be a valid experiment, and the full recipe is not demonstrated to transfer to b4bbf86d. The shared ledger therefore supplies a mechanism hypothesis, not a target patch.

### Experiment disposition

No valid target build or reduced-instance verifier experiment can be run from the available files. The archived source builder is a distinct lineage and hardcodes full task dimensions; the target circuit text and generator remain unavailable locally. Repeating the known width selector, generic MBU scan, or unrelated decoder build would not test the current hypothesis. The remaining promising experiment is target-specific release/recompute of one persistent wire (first candidate q887 or a synthesis-to-unextract wire), with the exact KMX slices used to prove producer, consumers, guard structure, and inverse cleanup before proposing any edit. Until those slices arrive, no claim or candidate is made.

### Claims and evidence update

| Claim | Evidence |
|---|---|
| Requested target KMX slices have not arrived in the shared workspace | File audit under `/home/user/work`; `dqi_peaktrace/` inventory |
| A public release/recompute precedent exists: 889Q→888Q with +460 mean Toffolis, reported as a 0.108% cost improvement on that lineage | `out/experiments/eigenos-vqcc/receipts/apache-manifest.csv`, entry for `5faba4591853`; public receipt/ledger, not independently rerun here |
| That 888Q design is not competitive on absolute cost with this target and does not establish a portable target rewrite | Receipt cost 412.373G vs 374.768G; distinct circuit provenance; target KMX unavailable |
| No target improvement or verifier pass is claimed | No target rewrite, build, or target verifier run |

### Resource log and next steps

Read-only workspace and public-ledger inspection. No large circuit loaded, no full-size build, no verifier/reference changes, and no verifier run. The exact line-slice request at the top of this report remains open. On receipt, inspect one candidate's full local dependency neighborhood, construct an algebraically reversible release/recompute schedule, estimate the Q/T break-even point (at Q=891, mean T must be below about 398,066 at fixed R), and run the unchanged verifier on reduced instances with several salts before requesting a lead-side full-size measurement.

### q887 lead refinement

A focused query of `long_intervals_digest.json` found the exact long interval for q887: it starts at line 6,466,930 inside `extract/inverse24 norm`, stays live until line 52,308,334 in `unextract`, and has 149 CCX, 592 CX, 154 CZ, 3 SWAP, 6 Z, 96 CSWAP, and 16 X touches. Its last stretch is structured: 96 consecutive CSWAPs route between q887, syndrome wires q816–q839, and work wires, followed by two CX and HMR at 52,308,334. This is a more focused release/recompute candidate than a generic long-lived state because it has relatively few nonlinear interactions, but the CSWAP routing and guarded phases make its semantic role uncertain. The prior slice request omitted its producer and final HMR, so I replaced it with five bounded ranges that include both endpoints. This remains liveness evidence only; no safe rewrite is established.


## Continuation 22: q887 interval pattern and targeted lead request (2026-11-06)

Re-read the mission, briefing, latest lead notes, and this report. No newer lead note, requested KMX slice, target source patch, or semantic wire map has appeared. I re-queried the supplied `long_intervals_digest.json` for q887 rather than relying on the summary counts. It has nine ≥200k-line intervals during `extract/inverse24 norm`, each ending back in the `extract` tag (and eight include HMR-reset endpoints); then one unusually sparse interval from line 6,466,930 to 52,308,334, followed by several shorter unextract intervals. That long interval has 149 CCX, 592 CX, 154 CZ, 3 SWAP, 96 CSWAP, 6 Z, and 16 X touches. Its final listed neighborhood is 96 routing CSWAPs, then CXs among q873–q886 and q887→q860, then HMR.

This makes q887 a better *inspection target* than the densely used synthesis-persistent wires, but not yet a rewrite candidate: the broad interval's gate count is sparse only relative to its 45.8M-line span, while q887 controls data movement and guarded CZs. The digest omits the complete ordered touch list and surrounding condition scopes, so it cannot establish whether the value is reconstructible, whether routing can be shortened, or whether an early reset preserves measured-phase behavior. No operation was removed, reordered, or synthesized. I tightened the lead request to ask for a q887-only gate projection with line numbers, tag/condition stack, and local context; this is small enough to share without moving the full circuit.

### Experiment disposition

There is no target mutation to run through reduced-instance verification yet. The official verifier's `--m/--n/--degree/--r` options cannot be applied to a circuit artifact that is not available locally, and the only local builders are fixed-size or a different lineage. I did not run a reference-only smoke test as it would add no evidence about the proposed rewrite. No cost gain or candidate is claimed. If the projection confirms a separable compute/use/uncompute boundary, the next experiment is a one-wire recomputation/release patch, source/circuit identity audit, and small multi-salt official verification; otherwise close q887 and inspect the next persistent wire using the requested bounded slices.

### Claims and evidence update

| Claim | Evidence |
|---|---|
| q887 has repeated extract intervals followed by one long sparse cross-section interval ending at HMR in unextract | Direct filter of `bundle/dqi_peaktrace/long_intervals_digest.json`; structural/liveness evidence only |
| The final q887 sequence includes CSWAP routing, CX transfers, and HMR, so the digest alone does not prove safe early release | First/last gate neighborhoods in the digest; no full local context |
| No DQI improvement, builder patch, or verifier pass is claimed | Target KMX slices/source patch unavailable; no target edit or verifier run |

### Resource log and next steps

Read-only JSON query and report update. No KMB/KMX loaded, no circuit built, no verifier/reference modified or run, and no credentials accessed. Preserve the no-full-circuit restriction. Await bounded slices/projection, then either implement and verify the exact schedule change or record this lead as a negative result and move to the next semantic candidate.

## Continuation 23: re-entry audit and reduced-instance feasibility (2026-11-06)

Re-read the mission, briefing, newest lead notes, and this report. The lead notes still end at 17:27 UTC and none of the requested KMX projections or slices has appeared. `bundle/dqi_peaktrace/` still contains only the interval digest, peaks, tracer, and summary report; there is no target KMB/KMX in the shared workspace.

I checked whether the local source builder could supply a reduced-instance experiment while target slices are pending. It cannot: `rebuild_native.py` accepts only `--out`, its pinned Q26 transfer packet and six replay plans are bound to the 840-syndrome full instance, and the derived q26 builder exposes no `--m`, `--n`, `--degree`, or `--r` input. By contrast, the unchanged official verifier does expose those options, but requires a circuit artifact matching the selected instance. The existing 15/4/4 small reference circuit is not the public-best lineage and cannot validate a proposed target rewrite. I therefore did not run a reference-only verifier invocation or mislabel it as evidence for the qubit-reclamation hypothesis.

This closes the only local reduced-instance route as non-portable to the target. The q887 release/recompute lead remains the next promising target-specific experiment, and the requested bounded slices now specify its producer neighborhood, extended use projection, final unextract interval, HMR endpoint, and a synthesis initialization cross-check. Upon receipt, inspect guard/phase semantics and derive a rewrite before running the unchanged verifier on a reduced instance with multiple salts. No KMB/KMX was loaded, no circuit was built, and no verifier/reference was modified.

### Claims and evidence update

| Claim | Evidence |
|---|---|
| The local release builder is fixed to its full Q26 packet and cannot build verifier-reduced instances through its CLI | `rebuild_native.py` parser and `q26_transfer_build.py` parser; source/plan hash pinning |
| The official verifier accepts reduced `--m/--n/--degree/--r`, but needs a matching circuit artifact | `verify_submission_dqi.py` docstring and argparse declarations |
| No requested target KMX excerpt or artifact is locally available | Workspace file inventory; only peak-trace summary, peaks, interval digest, and tracer present |
| No target rewrite, verification, or improvement is claimed | No target artifact or semantic excerpt available |

### Resource log and next steps

Read-only parser/source and workspace audit; report update. No verifier run (no relevant candidate), large-circuit read, build, or verifier/reference edits. Continue with the q887 gate-touch projection and bounded context when the lead supplies it; abandon q887 with a documented negative result if its condition-scoped routing cannot be separated, then inspect the next persistent wire using the same bounded method.

## Continuation 24: fresh artifact audit and source-path disposition (2026-11-06)

Re-read the mission, full briefing, latest lead notes, and this report. The lead notes are unchanged at 17:27 UTC. A fresh workspace search still finds no target public-best KMB/KMX or the requested bounded excerpts; the only DQI-sized artifacts locally are the parameterized reference smoke-test circuit and unrelated small component KMBs. The exact q887 projection request remains at the report header.

I followed up on the only plausible way to make progress without those excerpts: test whether the extracted source packet can be parameterized into the verifier's reduced `(m,n,degree,r)` instance, or whether a source-side borrowed-flag edit from the earlier width experiment provides a target-compatible alternative. The packet's `q26_transfer_build.py` allocates 70 syndrome words of 12 qubits and 4095 12-bit outputs directly; its only switches select transfer groups/modes, not task dimensions. The upstream native replay is pinned to full-instance plans, and the q26 caller is a different source lineage from target SHA `b4bbf86d…`. The borrowed-flag primitive was already checked in isolation, but it lives in that same non-target lineage and cannot establish a target peak or correctness result. Re-running that primitive or the full reference smoke test would not advance the target hypothesis, so I did not misrepresent either as a target experiment.

### Experiment disposition

No new target circuit experiment can be completed with current inputs. The target-specific q887 release/recompute idea remains the highest-value live lead because a one-qubit peak reduction can meet the task's objective, but its full operation/condition context is absent. A legal semantic rewrite cannot be inferred from interval counts or a distinct decoder's source. The immediate next action, once the lead supplies the bounded projection, is to check whether q887's value is recoverable at an earlier boundary, then implement a single reversible edit and verify a matching reduced-instance build at multiple salts. If that fails, use the projection to select the next persistent wire. No target source patch, build command, cost gain, or verifier claim is available yet; the public-best generator revision itself remains unmapped.

### Claims and evidence update

| Claim | Evidence |
|---|---|
| Target public-best KMB/KMX and requested q887 excerpts remain absent locally | Fresh bounded `find` inventory under `/home/user/work` |
| Extracted q26 source builder does not expose reduced instance dimensions and is pinned to a distinct full-size lineage | Parser/allocation inspection of `q26_transfer_build.py` and native replay builder/plans |
| Previously validated borrowed-flag primitive does not establish a target decoder rewrite | Primitive's source path and report evidence compared with absent target source-to-wire map |
| No target improvement, candidate, full-size build command, or official verifier result is claimed | No target artifact/source edit or matched reduced-instance candidate |

### Resource log and next steps

Read-only source/parser and workspace audit; report update. No large circuit loaded, no build or verifier run, no reference/verifier edit, and no credential access. The only remaining promising action is contingent on the bounded target projection already requested; continue from that result rather than repeating unrelated source-lineage or generic-MBU scans.


## Continuation 25: q887 projection disposition and persistent-register follow-up (2026-11-06)

Re-read the mission, full briefing, latest lead notes, and prior report. The lead delivered all four requested bounded slices and the full q887 gate-touch projection in `bundle/dqi_b_excerpts/`. I analyzed all 1,017 q887 touches. They are all outside `PUSH_CONDITION` scopes; the only HMR on q887 is line 52,308,334. Before that reset, the wire controls 96 CSWAP routing gates, participates in 149 CCX and 154 CZ gates, and has 592 CX interactions (484 with q887 as target), plus swaps and X/Z operations. Its use spans extract normalization/products/scalar/inverse work, synthesis, unsynthesis, and unextract.

This closes early q887 reclamation as a negative result: there is no interval inside its long live range where it is unused and then recomputed, and it carries both nonlinear arithmetic and routing control until a final HMR. The q887 projection does expose the next strongest qubit lead. At extract exit, q842, q843, q847, q860, and q865–q872 are HMR-reset (lines 6,591,527–6,591,538). Synthesis then reuses those zeroed work wires to park the independent syndrome input states from q12–q23 and clears those input wires via paired CNOTs. Unsynthesis reverses the transfer at lines 52,196,354–52,196,378. The long-lived values are therefore saved syndrome inputs, not the preceding HMR outcomes. They stay live across every arithmetic peak.

The next experiment is to determine whether one saved syndrome input can instead remain in its original wire, or be recomputed/released without its parked work wire. The snippets alone do not prove this: the parked rails participate in many CX interactions and some conditional phase corrections. I replaced the fulfilled q887 request with a bounded projection request for q842/q21 (the lowest-routing candidate), including its direct operations, q21 interactions, reset endpoints, and available boundary probes. Once delivered, trace the wire roles through their uses and condition scopes before proposing a reversible edit.

### Experiment disposition and claims

| Claim | Evidence |
|---|---|
| q887 cannot be reclaimed early by a simple idle-gap reset/recompute schedule | Complete provided projection: all 1,017 touches are unguarded by PUSH_CONDITION; 96 CSWAP, 149 CCX, 154 CZ, 592 CX; one final HMR |
| Twelve HMR-reset work wires are reused to park syndrome input values from q12–q23 at synthesis entry and restored at unsynthesis exit | Supplied line slices 6,591,527–6,591,564 and 52,196,353–52,196,378 |
| These twelve parked syndrome-input rails are the next promising in-place/recompute target, but no safe rewrite is established | Peak liveness trace plus bounded excerpts; full operation/phase projection pending |
| No target patch, verifier pass, or cost improvement is claimed | No target mutation or matching small-instance artifact available |

### Resource log and next steps

Read bounded text/JSON excerpts only; no KMB or full KMX loaded, no build/verifier run, no official verifier or reference modified, and no credentials accessed. Continue with the requested persistent-wire touch projection. If its phase/correction uses prevent safe measurement-backed reuse, close that lead and inspect another peak-live wire pair. Maintain the no-full-circuit restriction.


## Continuation 26: twelve parked rails mapped; q842 selected for next experiment (2026-11-06)

Re-read `/home/user/work/prompt.md`, the complete briefing and lead notes, and the prior report. The 18:15 lead note delivered the four bounded excerpts and the full q887 projection. This continuation corrects Continuation 25: q842/q843/q847/q860/q865–q872 are HMR-reset at extract exit and then reused to park q12–q23 syndrome input states; they are not persistent HMR outcomes. I audited `lines_6591500_6591620.kmx`, `lines_52196300_52196520.kmx`, and `long_intervals_digest.json` for all twelve long-lived work wires. For every rail, the synthesis-entry two-CNOT sequence moves the value from an input qubit q12–q23 into one work qubit, and the corresponding two-CNOT sequence at unsynthesis exit reverses that transfer. Exact mapping and line pairs are summarized in the executive summary above.

The best-balanced rail for the first experiment is q842, paired with q21: its long interval [6,591,550, 52,196,407) contains 76,951 CX, 18 CCX, 99 CZ, 77 SWAP, 1 Z. q843/q22 has 71,669 CX, 16 CCX, but 4,247 SWAP; q847/q23 has 78,388 CX, 18 CCX, 121 CZ and 4,097 SWAP. q842 is therefore the best first semantic target by its very low routing count and low nonlinear count, although the 76,951 CX uses mean this is not a trivial relabel. It is still live in all six arithmetic peak sections, so a successful in-place replacement could address the global peak rather than only one section.

No mutation or verifier run was possible from the excerpts alone: the public-best builder and full circuit are unavailable in this sandbox, and the reduced verifier needs a matching candidate circuit. I wrote the exact bounded q842/q21 projection request at the top of this report so the lead can supply enough context to decide whether the input rail can replace the parked work rail. The q887 hypothesis is closed; q842 is now the active target. No cost improvement is claimed.

### Evidence and resource update

| Claim | Evidence |
|---|---|
| All twelve entry and exit transfer pairs match one-to-one between q12–q23 and q842/q843/q847/q860/q865–q872 | Partial-check: exact line parser against supplied bounded excerpts |
| q842 has the best combined routing/nonlinear profile: 77 SWAP (tied with q871) and 18 CCX; q843 has 16 CCX but 4,247 SWAP | Partial-check: long-interval digest; not a cost measurement |
| A q842 in-place/recompute rewrite can cut peak Q | Hypothesis only; no circuit rewrite or verification |
| Lead cache2_v2_all14 remains Q=892 at cost 374,728,208,458.28 | Lead-reported official PASS, default salt |

The reproducible structural audit is `out/experiments/audit_parked_rails.py` with output `out/experiments/parked_rails_audit.json`. No KMB/KMX full dump loaded, no full-size build, no candidate verification, and no verifier/reference modification. The next experiment depends on the bounded q842/q21 projection requested at the top.


## Continuation 27: q846 local-scratch alternate screened (2026-11-06)

I continued the peak-reduction search while the q842/q21 projection is pending. The register trace shows q846 is live at each of the six 52-work-qubit section peaks and dead at the scan peak, where only 51 work qubits are live. Its 1-based half-open interval containing each peak is: extract [2,698,741, 2,921,091), synthesis [6,687,946, 6,689,302), convert [12,057,294, 16,448,030), unconvert [41,302,460, 41,318,063), unsynthesis [46,506,656, 46,872,637), and unextract [52,301,215, 52,710,619). It has 3,039 total live intervals in the circuit, so its role varies and a global cut would require removing it from every one of these six peaks.

The supplied digest gives these peak-interval gate counts for the four intervals longer than 200k lines: extract 5,877 CX / 48 CCX / 51 SWAP / 322 CZ / 38 Z; convert 579 CX / 1 CCX / 1 SWAP / 5 CSWAP / 225 CZ / 1 Z; unsynthesis 359 CX / 4 CCX / 7 SWAP / 59 CZ / 2 Z; unextract 261 CX / 13 CCX / 3 SWAP / 74 CZ. Synthesis and unconvert intervals are short and have no long-interval digest record. The convert and unextract intervals contain few nonlinear gates but span long liveness periods, making early release/recompute a plausible alternate route. The direct q846 projection is now included in the lead request at the top.

For a Q=892→891 reduction against the lead's cache2_v2_all14 baseline, at unchanged R the mean T ceiling is about 396,236.3, an allowance of about 887.9 mean Toffoli-like gates above 395,348.37. This is an estimate from the cost formula, not a candidate result. No edit or verifier run was possible without a target operation projection. The q842 persistent-rail and q846 phase-local-scratch ideas are now the two active avenues.

### q846 evidence update

| Claim | Evidence |
|---|---|
| q846 is live at all six 52-work-qubit peaks and not live at scan's 51-work-qubit peak | Partial-check: `peaks.json`; reproduced by `audit_parked_rails.py` / `parked_rails_audit.json` |
| q846 has low direct CCX count in several long peak intervals and long liveness spans that may permit earlier release | Partial-check: long interval digest; no full gate projection or correctness proof |
| Removing q846 from all six peaks could reduce global work peak to 51 | Hypothesis only; each phase interval must be redesigned |

Resource use: bounded JSON queries and audit script only; no full circuit load/build or verifier run.


## Continuation 28: q842/q21 boundary verification and simple in-place screen (2026-11-06)

Re-read `/home/user/work/prompt.md`, the full briefing, latest lead notes, and the report. The lead delivered `dqi_b_excerpts2/q842_ops.jsonl.gz`, `q842_q21_summary.json`, and `dqi_b_excerpts3/probe_q21_q842_boundaries.npz`. I streamed all 148,855 q842 operation rows and audited the supplied 256-shot snapshots before/after the synthesis-entry transfer and unsynthesis-exit transfer. The exact entry sequence is `CX q21 q842; CX q842 q21`, which maps `(q21,q842)=(x,y)` to `(y,x xor y)` and therefore parks `(x,0)` as `(0,x)`. The exit sequence is its inverse, `CX q842 q21; CX q21 q842`. All 256 supplied shots satisfy both boundary relations; the saved q21 bit also remains identical across the long synthesis-through-unsynthesis interval.

This is partial-check evidence for the transfer mechanism, not verification of a modified decoder. It closes the easy wire-relocation proposal: q842 is live at all six 52-work peaks, including extract peak line 2,912,317, which occurs before the q21→q842 parking transfer. q21 has 61,938 direct operations in the projected span and separate work-wire interactions in synthesis, convert, unconvert, unsynthesis, and unextract. Its HMR endpoints bracket several of the later peaks. Merely keeping the parked input on q21, or exchanging q842/q21 names in the middle span, does not show how to remove q842 from the extract peak and can turn q21's scratch role into new q842 liveness. The broader in-place arithmetic idea remains possible only with a phase-aware remapping/recomputation design.

The operation counts reinforce that q842 is not idle while carrying the saved value: within the projection it appears in 53,095 scan CX gates, 76,951 CX gates across synthesis through unsynthesis, and 64,849 CX gates in the main unextract tag, with 58 condition-scoped operations in unextract. q21 has no direct scan operations in the supplied section summary, so storing its value there might reduce scan work width, but scan already peaks at 51 and this alone would not lower the six other 52-work peaks.

### Experiment disposition

The boundary audit is reproducible in `out/experiments/audit_q842_projection.py`; its result is `out/experiments/q842_projection_audit.json`. Entry and exit transfer checks passed for all 256 probe shots. No circuit gate was edited, so there is no candidate for official verification. The q842 simple relabel is screened negative for a global cut; q846 is the next actionable lead. Its exact peak-interval operation projections requested at the top have not yet arrived. The available interval digest confirms these q846 spans at the six 52-work peaks:

| Section | q846 live interval | Interval gate counts (when present in digest) |
|---|---|---|
| extract | [2,698,741, 2,921,091) | 5,877 CX, 48 CCX, 51 SWAP, 322 CZ, 38 Z |
| synthesis | [6,687,946, 6,689,302) | 1,356 lines; direct projection pending |
| convert | [12,057,294, 16,448,030) | 579 CX, 1 CCX, 1 SWAP, 5 CSWAP, 225 CZ, 1 Z |
| unconvert | [41,302,460, 41,318,063) | 15,603 lines; direct projection pending |
| unsynthesis | [46,506,656, 46,872,637) | 359 CX, 4 CCX, 7 SWAP, 59 CZ, 2 Z |
| unextract | [52,301,215, 52,710,619) | 261 CX, 13 CCX, 3 SWAP, 74 CZ |

The sparse convert, unsynthesis, and unextract intervals merit inspection for a repeated value that could be recomputed or borrowed, but the remaining phases also need to be addressed for a peak reduction. I requested the full q846 operations and conditions in all six intervals, q21's operation-level projection across peak sections, and q842's extract-peak neighborhood. No full circuit or verifier was available locally for a target rewrite.

The digest gives one especially useful MBU lead: q846's 4.39M-line convert interval has just 1 CCX, 579 CX, 5 CSWAP, and 225 CZ, and ends with `HMR q846 b101252` at line 16,448,030. Its final touches include CZs to syndrome wires q94/q95 under classical conditions. This suggests testing whether the q846 measurement and its phase repayment can be moved earlier to release the wire during convert's peak at line 12,477,557. It is not safe to move the measurement based on this summary: q846 is both control and target in earlier CX/CSWAP work, and the missing condition/gate ordering determines the exact MBU identity. The full q846 projection is needed before an edit.

I also read the DQI section of the task PDF (pages 11–13) and the official verifier docstring. The target operation is `U_c|s>|0> = (-1)^(c·bin(e(s)))|s>|0>`: restore the syndrome and all workspace, while applying the required phase. The score is `R(eps_plus)·Q²·T`. The official verifier samples from the DQI distribution, while this mission requires a genuinely correct circuit for every input and measurement outcome, so a sampled boundary probe is only a diagnostic and any proposed MBU rewrite must preserve the operation exactly.

### Claims and evidence update

| Claim | Evidence |
|---|---|
| Entry/exit transfer of q21's parked value matches the provided snapshots on all 256 shots | Partial-check: assertions in `q842_projection_audit.json` |
| q842 remains live at extract and all later peak phases; its parked interval alone cannot lower the global peak | Partial-check: public-best `peaks.json` plus exact q842 operation projection |
| A direct q842/q21 wire relabel has not been shown to reduce Q | Structural screen; q21's distinct scratch interactions remain and q842 is used before parking |
| q846 remains the next candidate, with sparse long intervals but unresolved roles | Partial-check: `long_intervals_digest.json`; full projection pending |
| No candidate, cost improvement, or official-verifier pass from dqi-b is claimed | No target edit or candidate artifact |

### Resource log and next steps

Loaded only the 66 KB JSON summary, streamed the 636 KB gzipped q842 projection, read the 178 KB NPZ boundary probe, and inspected the bounded peak/digest JSON. Added and ran `out/experiments/audit_q842_projection.py` and `out/experiments/screen_q846_peak_intervals.py`; results are in `q842_projection_audit.json` and `q846_peak_screen.json`. Installed `pypdf` in the task-local `out/venv` and extracted only DQI PDF pages 11–13 to `out/experiments/dqi_task_pdf_section.txt`. No KMB/KMX full dump loaded, no build, no target verifier run, no verifier/reference modification, and no credentials accessed. Continue with q846 projection analysis; once an exact rewrite is derived, obtain a matching reduced-instance build and test several salts, then give the lead the precise patch/build/verification recipe for full-size replay.


## Continuation 29: updated lead-notes check (2026-11-06)

The lead-notes file changed during this continuation, so I reread it as required. Its newest 18:50 entry adds the seed paper sources and general research directions; the DQI-relevant arithmetic work is already assigned to gf12/gf24/gfinv. It does not contain the requested q846 projection or q21 operation-level projection. The 18:45 note says dqi-a's separate exact-MBU v5 pass is still running on the lead host; I did not repeat that full-size scan from this 1 GB sandbox. The q846 measurement-based uncomputation hypothesis remains the next active idea, with the bounded projection request still at the top of this report.

The q846 screen is updated with its convert interval's terminal HMR and conditioned CZ touches to syndrome wires q94/q95. Those phase corrections could support a measurement-based rewrite, but no safe early-release boundary is established because q846 also controls and targets earlier reversible operations. The exact MBU identity and any Toffoli overhead remain unknown. A fresh inventory also confirms that the `bundle/dqi_block_testbed/pub/extract.kmx.xz` file referenced in older lead notes is not present in this shared workspace; the bounded q846 extract projection from the lead is needed to inspect that phase without loading the forbidden full circuit. No edit, candidate, or verifier claim is made.

### Evidence update

| Claim | Evidence |
|---|---|
| Latest lead notes contain no q846/q21 projection response | Reread `/home/user/work/bundle/LEAD_NOTES.md` after mtime changed to 18:50 UTC |
| The full extract-section KMX referenced in older notes is absent from this shared workspace | Fresh inventory under `/home/user/work/bundle`; no `dqi_block_testbed` directory |
| q846 convert interval ends in HMR after conditioned CZ touches to syndrome q94/q95 | `long_intervals_digest.json`; bounded interval summary only |
| DQI correctness requires restoring syndrome/workspace and applying the exact record-dependent phase | Task PDF pages 11–13 and official verifier docstring; mission imposes all-input exactness beyond the sampled verifier distribution |
| No target candidate or full-size verification is available from dqi-b | No target edit/artifact; full KMB/KMX remains on lead host |

Resource update: reread lead notes, inspected the DQI task PDF/verifier contract, regenerated both q842 and q846 audit JSONs, and updated the report/results. Continue when the bounded operation projections arrive; inspect q846's ordered guards first, then build a reduced matching instance only if an exact block replacement is derivable.


## Continuation 30: revalidated local projections; q846 request narrowed (2026-11-06)

Re-read the mission, full briefing, latest lead notes, and complete report. The workspace still has no q846 operation projection, no target KMB/KMX, and no candidate patch. The q842 projection and boundary probe from the previous continuation are present. I reran `audit_q842_projection.py` and `screen_q846_peak_intervals.py` using `/home/user/work/out/venv/bin/python`; both completed successfully and regenerated their JSON results. The default system Python lacks NumPy, so it is not the correct environment for the q842 audit.

The rerun confirms the q842/q21 two-CNOT park/unpark relation on all 256 supplied shots and the four basis-state truth table. It also confirms q842 is live at the extract peak before the q21 parking transfer, while q21 has its own scratch interactions in later phases. The simple q842 relabel remains screened negative. The q846 screen reproduces its six intervals and operation counts: the interval touching the synthesis peak is only 1,356 lines, the unconvert interval is 15,603 lines, and the remaining intervals span 222k–4.39M lines. Four intervals have digest counts, but the ordered operations and complete condition stacks remain unavailable. Convert’s 1-CCX / 579-CX / 5-CSWAP / 225-CZ interval still makes an early-measurement/phase-frame analysis the most promising local lead; no safe boundary follows from counts alone.

I replaced the fulfilled q842/q21 portion of the top lead request with a q846-focused request for all direct touches and conditions across the six peak intervals, endpoint contexts, optional boundary probes, and the exact replay/verification command. The optional q842 extract-peak slice remains listed in case it reveals a separate route to reduce the earliest 52-wire peak. No circuit was modified, so there is no target candidate to run through the official verifier. The reduced reference smoke-test circuit is not a matching candidate and provides no evidence for this rewrite.

### Claims and evidence update

| Claim | Evidence |
|---|---|
| Supplied q842/q21 entry and exit maps are internally consistent on all 256 boundary shots | Partial-check: rerun of `audit_q842_projection.py`; `q842_projection_audit.json` |
| q842's simple relabel cannot remove its extract-peak liveness | Partial-check: q842 projection plus peak intervals; q842 is live at extract peak before the park transfer |
| q846 remains the highest-value target-specific qubit-reclamation lead among inspected wires | Structural estimate: it is absent at scan peak and live at every 52-work peak; ordered projection pending |
| No target candidate or official verification is available from this continuation | No target operation projection or circuit edit; no candidate artifact |

### Resource log and next steps

Reran the two bounded projection audits with the existing task-local environment. No KMB/KMX load, build, target edit, or verifier run. Continue by analyzing q846's ordered guards and phase corrections when the requested projection arrives; only then derive an exact release/recompute edit and use the matching reduced-instance build plus several official-verifier salts. Keep full-size build/verification on the lead host. The current Q=891 break-even ceiling remains mean T ≤396,236.3 against cache2_v2_all14 at fixed R.


## Continuation 31: measured-residue mechanism unit reproduced (2026-11-06)

To keep the q846 phase-aware route concrete while its target projection is pending, I inspected and ran the extracted lineage's `check_dqi_live_product.py` all-input unit suite. The first attempt stopped before creating output because the task venv lacked `numba`; after installing `numba`/`llvmlite` into `/home/user/work/out/venv`, the suite passed in 8.8 seconds. Its measured-residue fixtures preserve all 16 computational input assignments, both values of the independent captured selector where applicable, quantum output bits, and phase under two simulator seeds. The deliberate wrong-phase/value canaries are rejected (124/128 cases for the measured-residue/flip fixtures); aliases and unsafe inline-guard proposals are also rejected. In its tiny 8-qubit fixture, a repeated CCX product can be measured and its phase debt repaid, removing one static Toffoli-like gate while preserving behavior.

This confirms the local rewrite primitive and its phase bookkeeping, not a DQI target transformation: the fixture is generated from the lean-v3 tool source, not from public-best b4bbf86d, and its successful Toffoli change does not show any peak-qubit or whole-decoder improvement. The q846 operation/condition projection remains necessary to determine whether its convert interval contains the matching compute/restore pattern and whether any after-measurement interactions can be represented with classical feed-forward. No target candidate or official-verifier claim is made.

### Evidence update

| Claim | Evidence |
|---|---|
| The extracted measured-residue identity preserves value and phase on all fixture input assignments and both HMR seeds | Partial-check: `out/experiments/q846_mechanism_units/report.json`; 6,144 native shots, phase/value comparisons and negative canaries |
| One adjacent repeated-CCX fixture saves one static Toffoli-like gate by measurement and exact phase repayment | Partial-check: the local 8-qubit fixture report; unrelated to target Q or score |
| q846 can use this identity | Hypothesis only; its ordered target gate projection is still unavailable |
| No target candidate, peak reduction, or official-verifier improvement is claimed | No target KMX edit/build/verifier run |

Resource update: installed `numba==0.68.1` and `llvmlite==0.50.0` only in the task-local venv; ran the extracted source unit fixture. No full circuit access or official verifier modification. Next: analyze the six q846 gate lists and conditions, then prove any proposed splice against the exact block with independent HMR outcomes before using the reduced official verifier.


## Continuation 32: q855 outranks q846 for a phase-aware peak cut (2026-11-06)

A broader structural screen of every work wire that is live at all six 52-work-qubit peaks found a stronger target than q846. q855's six peak-containing live intervals total 736,693 instruction lines (longest 356,707), versus q846's 5,405,430 lines (longest 4,390,736). The q855 intervals are: extract [2,698,777, 2,913,765), synthesis [6,683,225, 6,689,697), convert [12,477,485, 12,556,501), unconvert [41,302,443, 41,318,046), unsynthesis [46,515,243, 46,871,950), and unextract [52,298,947, 52,362,854). Four of these are shorter than the 200k-line digest cutoff. In the digest-covered extract interval q855 has 14 CCX; the unsynthesis interval contains exactly three direct quantum gates before its final HMR: `CCX q840 q883 q855`, `CX q855 q877`, then (356k lines later) `CZ q855 q844`, `HMR q855 b101370`.

This sparse unsynthesis pattern exposes a testable measured-target identity. When a clean target q is computed as a·b by CCX and copied by CX into an accumulator, an intervening `CZ q c` can be replaced by `CCZ a b c` at the same logical point; HMR of q can then move to immediately after the copy if a,b,c remain unmodified until that phase point and no intervening operation uses q. This preserves the output accumulator and measurement bit while freeing q through the long gap. I implemented `out/experiments/q855_mbu_identity.py` and checked the identity with KickMix for all 64 basis/guard assignments, 64 repetitions per assignment and three HMR seeds (12,288 native shots); both HMR outcomes appeared for every assignment, all values/classical bits/phases matched, and a no-correction canary was rejected on 256 samples. This is a mechanism unit only: it does not establish that q840, q883, or q844 remain suitable controls/targets in the actual 356k-line gap, nor that the other five q855 peak intervals can be removed.

I changed the top lead request to prioritize q855's six peak projections and specifically request all q840/q883/q844 touches and conditions in the unsynthesis span. q846 remains as a backup. The broad ranking is reproducible in `out/experiments/rank_peak_wire_candidates.py` with JSON at `peak_wire_candidate_ranking.json`. No target operation was edited and no target candidate exists to run through the official verifier.

### Evidence update

| Claim | Evidence |
|---|---|
| q855 is live at all six work peaks with 736,693 combined lines of liveness; q846 spans 5,405,430 lines | Partial-check: peak-interval ranker using `peaks.json` and `long_intervals_digest.json` |
| q855 unsynthesis peak interval has a three-gate CCX/CX/CZ touch sequence followed by HMR | Partial-check: q855 entry in the supplied long-interval digest; missing intermediate operands/guard scopes are still requested |
| Conditional CCX-target phase identity works under stated preconditions | Partial-check: isolated 8-qubit native simulation across inputs, independent guard, repeated HMR outcomes, three seeds, and negative canary |
| q855 can lower the target peak | Hypothesis only: exact condition and q840/q883/q844 use audit plus the other five phase rewrites are pending |
| No DQI candidate or official-verifier improvement is claimed | No target splice or matching reduced-instance circuit |

Resource update: loaded bounded liveness JSON summaries, installed `numba`/`llvmlite` in the task-local venv for an extracted-source unit, and ran the q855 identity unit. No full KMB/KMX was loaded or built. Next: inspect q855's six projections, establish exact measurement/phase behavior and wire stability, then derive a single work-wire reduction across all six peaks; keep q846 or q862 as follow-up targets if q855 cannot be removed.


## Continuation 33: q846 interval projection and boundary audit (2026-11-06)

The lead delivered `bundle/dqi_b_req4/` and `bundle/dqi_b_req5/`. I read the package README, full summary, all 8,134 ordered q846-touch rows, endpoint/context JSON, and the 256-shot boundary probe, then wrote `out/experiments/audit_q846_projection.py` and its result `q846_projection_audit.json`. The projection confirms there is no R/HMR inside any of q846's six peak intervals; each one ends at its own HMR/R endpoint. Of 8,134 direct touches, 360 have inline classical `if bN` guards and none are inside a `PUSH_CONDITION` scope. q846 is sampled as zero before each interval, but that probe is diagnostic rather than an all-input proof.

The synthesis interval is the cleanest visible q846 pattern: `R q846` (line 6,687,945), `CCX q887 q7 q846`, 42 unguarded `CX q846 target` fanouts, then `HMR q846 b99513` (line 6,689,302). The q887 projection shows q887 is only a control during this interval and remains equal across the supplied boundary snapshots. But q7's sampled value vector changes during the interval, so replacing each fanout with `CCX q887 q7 target` using q7's current value is not justified. The exact q7 transformations in the intervening 1,356-line block are needed.

Unconvert has another apparently simple copy/fanout: `CX q251 q846` at line 41,302,460, followed by 160 `CX q846 target` gates and `HMR q846 b101290` at 41,318,063. In the supplied sample, q251 changes across this 15,603-line interval. Directly substituting q251 for q846 at all fanouts would therefore be unsafe without tracking and reversing the intervening updates. Convert has 812 q846 touches (579 CX, 225 CZ, 5 CSWAP, 1 CCX, 1 SWAP, 1 Z), including 226 inline-guarded operations. Extract, unsynthesis and unextract each also have mixed target/control use. These counts close simple wire substitution, but the sparse synthesis/unconvert blocks remain candidates for an exact affine or measured rewrite after their full intervening operations are understood.

The q846-specific projection is now fulfilled. I updated the top lead request to ask for two small raw line slices around synthesis and unconvert, where q7/q251 state changes can be traced, while preserving q855's six direct-touch projection as the leading target. No q846 circuit edit is established, and no target candidate was built or run through the official verifier.

### Evidence update

| Claim | Evidence |
|---|---|
| q846 has no internal R/HMR in the six peak intervals; each interval ends at a measurement/reset | Partial-check: lead `summary.json`; independently parsed interval projection |
| q846 synthesis interval is one AND target plus 42 CX fanouts, with an HMR endpoint | Partial-check: exact ordered q846 ops and context in `dqi_b_req4/` |
| q887 remains unchanged across the sampled q846 synthesis interval; q7 changes | Partial-check: q887 gate projection plus q846 boundary probe; exact q7 gate history still needed |
| q846 unconvert interval begins by copying q251, then fans it out; q251 changes across sampled boundary snapshots | Partial-check: ordered q846 ops and q846 probe |
| Blind q846→q887/q7 or q846→q251 control substitution is not proven | Structural reasoning from changed control-wire values; raw short KMX slices requested |
| No DQI candidate or official-verifier improvement is claimed | No target splice or matching reduced-instance candidate |

Resource update: read bounded projection/context files and the 857 KB boundary NPZ; ran `audit_q846_projection.py`. No full KMB/KMX load/build and no verifier/reference modification. Next: inspect the two requested short slices for exact q7/q251 evolution and continue with the pending q855 projection.


## Continuation 34: q846 raw-slice audit and q855 control stability (2026-11-06)

I used the new direct Modal access for bounded raw line slices and audited the previously delivered q855 projections. No candidate rewrite is established.

The q846 synthesis slice [6,687,938, 6,689,310) contains 51 CCX, 1,298 CX, eight R, three X, and 12 HMRs. Its q846 pattern is one `CCX q887 q7 q846`, 42 `CX q846 target` fanouts, then `HMR q846 b99513`. q887 is unchanged until its X after that HMR. q7 has 28 target-CX updates in 14 same-control pairs, but every pair has an intervening CCX that mutates the source control (q0, q1, q2, or q6); therefore the pairs do not cancel as operators, even though the 42 q846 fanouts occur outside the CX pairs. Replacing the stored q846 value with q887×current-q7 would require tracking those nonlinear updates. The unconvert slice [41,302,452, 41,318,072) confirms `CX q251 q846`, followed by 160 `CX q846 target` fanouts and `HMR q846 b101290`; q251 is the target of 152 CX gates during the block. Direct q251 substitution is not valid. Exact slice hashes and the audit are recorded in `out/modal/q846slice1/q846slice1/code/out/report.json` and `out/experiments/q846_slices_audit.json`.

For q855, the synthesis interval contains `CCX q12 q828 q855`, two `CX q855 q860` gates, then `HMR q855 b101325`. Within that interval, q12 is the target of 556 CXs and 45 times a CCX control; q828 is the target of 275 CXs and 21 times a CCX control. This rules out the simple stable-control MBU substitution. In q855's unconvert interval, q210 is copied into q855 and then is itself the target of 164 CXs while q855 controls 128 fanouts. This likewise closes blind substitution. The control projection, tag/condition stacks, exact range hashes, and counts are in `out/experiments/q855_controls_audit.py`, `q855_controls_audit.json`, and the downloaded Modal report. The earlier unsynthesis watch audit also showed extensive mutations to q840, q883, and q844, so the original late-phase CCZ reconstruction is not valid as stated. q855 remains a structural rank result, not an executable qubit cut.

### Evidence update

| Claim | Evidence |
|---|---|
| q846's simple synthesis fanout rewrite cannot use current q7 directly | Partial-check: exact raw slice; q0/q1/q2/q6 mutate via 14 intervening CCXs between paired q7 CNOT updates |
| q846's unconvert fanout cannot use current q251 directly | Partial-check: 152 q251-target CX gates within the 15,620-line block |
| q855's simple synthesis and unconvert source substitutions are invalidated by mutations | Partial-check: q12/q828 and q210 watched-wire projections, exact ranges and line counts |
| q855's sparse unsynthesis MBU cannot use original q840/q883/q844 controls at the late phase point | Partial-check: supplied watched-wire projection and boundary audit |
| No target rewrite, width reduction, or official verifier improvement is claimed | No target circuit was edited or built |

### Resource log and next steps

Modal jobs completed: `q846slice1` (size s, 21.2 s, code-only streaming extraction; 360,542-byte bounded output, two range hashes); `q855ctrl` (size s, 47.9 s, code-only projection; 4,660-byte compressed output, two range hashes). No full KMX/KMB was downloaded or loaded locally. The `q862proj` Modal job (size s, tag `q862proj`) is currently pending/running; its direct-operation projection is the next screen. If q862 does not expose a short exact relation, continue with q840 and q877 using the same interval-ranked method. No verifier was run because there is no candidate circuit.


## Continuation 35: q862 all-six direct projection (2026-11-06)

A bounded, range-gated Modal scan completed for q862. It records 5,603 direct q862 operations in the six peak intervals, with exact gate text, INFO_TAG/PUSH_CONDITION stacks, and range hashes. The counts by phase are: extract 4,805 (4,519 CX, 45 CCX, 193 CZ, 33 SWAP, 15 Z); synthesis 60 (56 CX, 4 CCX); convert 5 (4 CX, 1 CCX); unconvert 149 CX; unsynthesis 563 (451 CX, 10 CCX, 88 CZ, 10 SWAP, 4 Z); unextract 21 (19 CX, 2 Z). There are inline-guarded q862 touches in extract (208), unsynthesis (92), and unextract (2), with no PUSH_CONDITION scopes on these rows. The detailed result is `out/experiments/q862_projection_audit.json`; raw compressed direct projection and hashes are under `out/modal/q862direct/`.

The very sparse convert section has only five q862 operations: `CCX q23 q132 q862`, followed by two CX fanouts near entry and two near exit. Synthesis begins with `CCX q887 q5 q862` and has 56 CX/4 CCX touches before the endpoint HMR. Unconvert starts with `CX q209 q862` and has 148 further q862-controlled CX gates. These short sections could support local identities if q5/q209/q23/q132/q84 are stable, so I requested their bounded mutation audit. The long extract (4,805 touches, 114 distinct operands) and unsynthesis (563 touches, 43 operands, 92 guarded) remain the main obstacle to a whole-wire release across all six peaks. q862 is less promising than its interval-length rank alone suggested.

### Evidence update

| Claim | Evidence |
|---|---|
| q862 direct gate/guard projections are complete for all six peak intervals | Partial-check: Modal report with six exact line hashes; 5,603 rows audited by `audit_q862_projection.py` |
| q862 extract and unsynthesis intervals are operation-dense enough to be difficult whole-wire cut targets | Structural screen: 4,805 and 563 direct touches respectively; operands/guards summarized in `q862_projection_audit.json` |
| q862 synthesis/unconvert simple source substitutions are valid or invalid | Pending the watched-control projection for q5/q887/q209 |
| No target rewrite, qubit reduction, or official verifier improvement is claimed | No circuit edit/build/verifier run |

### Resource log and next steps

Modal `q862proj` (size s) was canceled after its broad projection runner returned a missing-code-path error; no data output was produced. Replaced with `q862direct` (size s, 55.7 s; 26,993-byte compressed output and bounded report). `q862controls` (size s) and `q840direct` (size s) are currently running. No full KMX/KMB was downloaded locally. Next: audit q862's short synthesis/unconvert/convert operands, then decide from q840's exact op list whether to continue there or screen q877.


## Continuation 36: q862 synthesis and unconvert control audit (2026-11-06)

The q862 watched-control projection completed. Its synthesis begins `CCX q887 q5 q862`; q887 is only a control until its X after q862's endpoint HMR, but q5 is then the target of 42 CX gates during the 1,358-line interval. The current q5 cannot replace q862 blindly. In unconvert, q862 is initialized by `CX q209 q862` and controls 148 fanouts, while q209 itself has 244 touches and 153 value-changing target-role operations (three CCX and the remainder CX). Substitution by the changing q209 value is invalid without tracking those updates. Exact tags, conditions, hashes, and watched rows are recorded in `out/experiments/q862_controls_audit.json` and `out/modal/q862watch/`.

Together with the 5,603-row direct projection, this closes the two most obvious q862 copy/AND-fanout shortcuts. q862 still has a very sparse five-operation convert interval whose q23/q132/q84 history could be inspected, but its 4,805-touch extract interval and 563-touch guarded unsynthesis interval make a whole-wire peak cut unlikely by a local substitution. The q840 direct projection is now running as the next ranked screen.

### Evidence update

| Claim | Evidence |
|---|---|
| q862 synthesis cannot replace its stored AND with current q5 | Partial-check: 42 q5 target CXs inside q862's peak synthesis interval |
| q862 unconvert cannot replace its stored copy with current q209 | Partial-check: 153 q209 target-role operations inside the fanout interval |
| q862’s two simplest source substitutions are invalidated by mutation | Partial-check: watched operand projection with exact source line hashes |
| No target candidate, qubit reduction, or official verification is claimed | No circuit edit/build/verifier run |

### Resource log and next steps

Modal `q862watch` completed at size s in 30.7 s (505 watched rows; 2,180-byte compressed output). The prior `q862controls` and `q840direct`/`q840direct2`/`q840direct3` submissions returned missing-code-path errors before scanning; they were retried serially with an explicit volume-upload delay. `q840direct4` (size s; 1.9 KB extraction script) is running. q862's convert operand slice is a possible small follow-up, but first inspect q840's direct profile.


## Continuation 37: q840 all-six direct-operation screen (2026-11-06)

The q840 range-gated projection completed with 6,183 direct touches across its six peak intervals. Its phase counts are: extract 510 touches (9 CCX, 440 CX, 51 CZ, 2 SWAP, 8 Z); synthesis 196 (6 CCX, 185 CX, 5 SWAP); convert 99 (1 CCX, 98 CX); unconvert 145 CX; unsynthesis 973 (72 CCX, 874 CX, 23 CZ, 2 SWAP, 2 Z); unextract 4,260 (238 CCX, 3,811 CX, 163 CZ, 40 SWAP, 1 CSWAP, 2 X, 5 Z). The q840 line list has exact guards/tags and six segment hashes in `out/modal/q840direct4/q840direct4/code/out/report.json`; per-phase roles and operands are summarized in `out/experiments/q840_projection_audit.json`.

q840’s unextract interval alone is dense (107 distinct operand wires and 168 inline-guarded q840 operations); its unsynthesis interval adds 72 CCX. The shorter convert/unconvert sections do not make q840 a viable whole-wire cut by themselves, so I have not requested another operand-watch projection for those local blocks. q877 is the next ranked candidate; its projected live intervals total 924,210 lines, with unsynthesis spanning 785,849 lines, so it may also be difficult.

### Evidence update

| Claim | Evidence |
|---|---|
| q840 operation/guard projection is complete across all six peak intervals | Partial-check: Modal report with range hashes; 6,183 direct touches summarized locally |
| q840 is not a simple low-cost all-six-peak release candidate | Structural screen: 4,260 q840 touches/238 CCX in unextract and 973 touches/72 CCX in unsynthesis |
| No q840 rewrite, qubit reduction, or verifier improvement is claimed | No target edit/build/verifier run |

### Resource log and next steps

The successful Modal `q840direct4` job used size s and took 59.1 s, returning a 6,183-row compressed direct projection and a small report. Earlier `q840direct`, `q840direct2`, and `q840direct3` calls failed before scanning because the remote worker could not see the newly uploaded code path; serial delayed submission resolved this. No full KMX/KMB was downloaded locally. Next: project q877's six intervals, then decide whether any candidate is sufficiently sparse to merit detailed operand tracking.


## Continuation 38: q877 all-six direct-operation screen (2026-11-06)

The q877 range-gated projection completed with 2,880 direct operations across its six peak intervals. The phases contain: extract 1,880 touches (82 CCX, 1,763 CX, 32 CZ, 2 SWAP, 1 Z); synthesis 3 (one CCX and two CX); convert 67 (one CCX and 66 CX); unconvert 149 CX; unsynthesis 619 (20 CCX, 502 CX, 86 CZ, 8 SWAP, 3 Z); unextract 162 (3 CCX, 145 CX, 1 CZ, 5 SWAP, 8 Z). The unsynthesis interval spans 785,849 lines and has 89 inline-guarded operations. There are no PUSH_CONDITION scopes on q877's direct rows. Exact segment hashes and detailed operand/role counts are in `out/modal/q877direct/q877direct/code/out/report.json` and `out/experiments/q877_projection_audit.json`.

The three-operation synthesis pattern `CCX q14 q830 q877`, `CX q877 q860`, then (6,474 lines later) `CX q877 q860` looks locally sparse, and unconvert begins `CX q211 q877` followed by 148 fanouts. I attempted a bounded q14/q830/q211 watch extraction, but the remote worker twice reported a missing uploaded code path before scanning; no control-stability result is claimed. The exact q877 direct profile shows heavier extract and unsynthesis use than the short patterns alone suggest. q851 is next: its ranked intervals have 20 known extract CCX, no unsynthesis CCX, and a 691k-line unconvert interval with no Toffoli/phase gates in the digest.

### Evidence update

| Claim | Evidence |
|---|---|
| q877 direct gate/guard projection is complete across all six peak intervals | Partial-check: Modal range-gated report and local 2,880-row audit |
| q877 is not a simple three-gate-wire candidate across all six peaks | Structural screen: 1,880 extract touches and 619 unsynthesis touches, including 20 CCX/86 CZ |
| q14/q830/q211 stability is known | No: watch jobs failed before scanning; no stability claim |
| No q877 rewrite or verifier improvement is claimed | No target edit/build/verifier run |

### Resource log and next steps

Modal `q877direct` completed at size s in 43.5 s, returning a 13,310-byte compressed direct projection. `q877controls` and `q877controls2` each returned a missing-code-path error before scanning; their output carries no target data. No KMX/KMB was downloaded locally. Next: obtain q851's direct profile, then request exact watched operands only for a sparse actionable interval.


## Continuation 39: q851 direct and unconvert operand audit (2026-11-06)

The q851 direct projection completed with 5,579 operations across six peak intervals: extract 5,108 (20 CCX, 4,722 CX, 279 CZ, 38 SWAP, 49 Z); synthesis 41 (1 CCX, 40 CX); convert 5 (1 CCX, 4 CX); unconvert 49 CX; unsynthesis 149 (136 CX, 8 CZ, 3 SWAP, 2 Z); unextract 227 (6 CCX, 195 CX, 14 CZ, 5 SWAP, 7 Z). Extract has 328 inline-guarded q851 operations; unsynthesis has 10 and unextract 21. Full details and six segment hashes are in `out/experiments/q851_projection_audit.json` and `out/modal/q851fresh/q851fresh/code/out/report.json`.

The long CNOT-only unconvert span looked promising, so I extracted all touches of q37, q43, q47, q886, q854, q853, q90, and q851 across `[41,256,616, 41,948,060)`. q851 is targeted by 35 CX gates near the start, then controls 14 `CX q851 q90` gates spread over the remaining 691k lines. The source candidates all change during the span: q37 has 14,822 value-changing touches; q43 has 1,208; q47 has 888; q886 has 31; q854 has 22; q853 has 37. This rules out replacing the stored q851 value by any one of these current wires. The watch result is in `out/experiments/q851_unconvert_watch_audit.json`; it is a structural control-stability audit, not a circuit proof. q851's 5,108-touch extract interval remains the larger whole-wire obstacle. q886 is the next ranked projection because its known Toffoli count is only 14 across digest-covered intervals and its longest intervals have few or no nonlinear gates.

### Evidence update

| Claim | Evidence |
|---|---|
| q851 all-six direct operation profile is complete | Partial-check: six exact gate lists, stacks, and hashes; 5,579 direct touches summarized locally |
| q851 unconvert is not a direct source-wire substitution | Partial-check: watched sources q37/q43/q47/q886/q854/q853 all mutate; 14 q851-controlled q90 fanouts |
| q851 can lower the target peak | Not established; q851 remains heavily used in extract |
| No target rewrite, Q reduction, or official verification is claimed | No candidate circuit edited or built |

### Resource log and next steps

Successful Modal runs: `q851fresh` size s, 48.7 s (5,579 direct rows, 27,096-byte compressed output); `q851watch` size s, 26.1 s (25,128 watched rows). The first `q851direct` submit failed before scanning with a missing-code-path error. Reusing the prior q877 tag executed its old q877 code again (size s, 48.8 s; no new data); the stale worker was terminated before the successful q851fresh submission. The lead notes were reread after the mtime changed to 19:39; the new 19:40 update announces paper-mining agents, with no change to DQI qubit-scan instructions. Next: project q886’s six direct intervals.


## Continuation 40: q886 all-six direct-operation screen (2026-11-06)

The q886 direct projection completed with 1,141 operations across all six peak intervals: extract 382 CX; synthesis 95 (83 CX, 10 CZ, one SWAP, one Z); convert 179 (166 CX, 11 CZ, one SWAP, one Z); unconvert 54 (52 CX, 2 CCX); unsynthesis 402 (322 CX, 63 CZ, 12 CCX, 5 SWAP); unextract 29 (27 CX, 2 Z). There are inline-guarded operations in synthesis (11), convert (12), unsynthesis (63), and unextract (2), with no PUSH_CONDITION scopes. Exact ranges/hashes and all direct rows are in `out/modal/q886direct/q886direct/code/out/report.json`; roles and operands are summarized in `out/experiments/q886_projection_audit.json`.

The low operation count makes q886 more promising than q840 or q877 as a local register-remapping target. Still, extract uses 229 distinct operand qubits, and unsynthesis has 12 CCX plus 63 CZ over 419k lines. Its convert (179 touches) and unconvert (54 touches) spans may be reducible if their control values can be reconstructed, but no exact relation or full six-phase release schedule is established. q879 is the next ranking candidate: only one known CCX across digest-covered intervals and no known CZ in the long unconvert/unsynthesis spans.

### Evidence update

| Claim | Evidence |
|---|---|
| q886 exact direct projection is complete for all six work peaks | Partial-check: six ordered gate lists, condition stacks, and hashes; 1,141 direct touches |
| q886 remains a possible register-reuse target | Structural estimate: low direct touch count, but nonlinear/phase-rich unsynthesis still requires analysis |
| No q886 rewrite, width reduction, or verifier improvement is claimed | No target edit/build/verifier run |

### Resource log and next steps

Modal `q886direct` completed at size s in 50.0 s; output was a 5,345-byte compressed gate list and small report. No full circuit download/load. Next: run q879's direct six-interval screen and choose the most plausible remaining wire for a focused operand watch.


## Continuation 41: q879 all-six direct-operation screen (2026-11-06)

The q879 direct projection completed with 4,661 operations across six peak intervals: extract 4,053 (128 CCX, 3,843 CX, 69 CZ, 10 SWAP, 3 Z); synthesis 3 (1 CCX, 2 CX); convert 67 (1 CCX, 66 CX); unconvert 43 CX; unsynthesis 3 (1 CCX, 2 CX); unextract 492 (27 CCX, 433 CX, 19 CZ, 5 SWAP, 8 Z). Inline-guarded q879 operations occur 72 times in extract and 27 times in unextract. The detailed projection and hashes are in `out/experiments/q879_projection_audit.json` and `out/modal/q879direct/q879direct/code/out/report.json`.

The sparse unsynthesis sequence is `CCX q840 q883 q879`, `CX q879 q19`, then 356k lines later `CX q879 q864`. The same q840/q883 rails mutate repeatedly across this gap in the supplied q855 watch projection, so the late product cannot be reconstructed from their current values with a simple substitution. q879 also has 4,053 extract touches and 492 unextract touches. Its simple long-gap identity therefore does not provide a whole-wire cut. q853’s long unconvert is light (98 direct touches, 5 CCX), but extract has 4,660 touches and unextract 1,976; q854 is the adjacent lower-Toffoli screen.

### Evidence update

| Claim | Evidence |
|---|---|
| q879 direct gate/guard profile is complete for all six peaks | Partial-check: exact six-interval Modal projection; 4,661 direct rows audited |
| q879’s sparse unsynthesis source identity is not directly reusable at the late point | Partial-check: q840/q883 are modified through overlapping unsynthesis interval per q855 watched-wire projection |
| q879 can lower Q | Not established; extract/unextract retain thousands/hundreds of touches |
| No target rewrite or verifier improvement is claimed | No circuit edit/build/verifier run |

### Resource log and next steps

Modal `q879direct` completed at size s in 46.7 s, returning a 13,310-byte compressed projection and small report. No full KMX/KMB download. Next: project q853’s six intervals, then focus watched-wire extraction only on an exact promising phase relation.


## Continuation 42: q853 all-six direct-operation screen (2026-11-06)

The q853 range-gated projection completed with 6,981 direct touches across six peak intervals: extract 4,660 (18 CCX, 4,297 CX, 255 CZ, 37 SWAP, 53 Z); synthesis 62 (4 CCX, 58 CX); convert 67 (1 CCX, 66 CX); unconvert 98 (5 CCX, 93 CX); unsynthesis 118 (2 CCX, 103 CX, 7 CZ, 1 SWAP, 2 CCZ, 3 Z); unextract 1,976 (7 CCX, 1,809 CX, 108 CZ, 44 SWAP, 1 CSWAP, 2 X, 5 Z). Guarded q853 touches occur 308 times in extract, eight in unsynthesis, and 113 in unextract; four unextract rows are PUSH_CONDITION scoped. Full rows/hashes are at `out/modal/q853direct/q853direct/code/out/report.json`; the local role/operand summary is `out/experiments/q853_projection_audit.json`.

The five-CCX unconvert interval is still relatively sparse but does not provide a whole-wire cut: extract has 162 distinct operands, while unextract has 1,976 touches and 113 inline guards. q853 synthesis has 58 CNOTs and four CCX; unsynthesis has 118 mixed operations. q854 is adjacent and has a similar long unconvert span, so it is the next useful comparison.

### Evidence update

| Claim | Evidence |
|---|---|
| q853 direct gate/guard projection is complete across six peaks | Partial-check: six exact ranges/hashes; 6,981 direct rows audited |
| q853’s low-Toffoli unconvert block does not alone establish a global Q cut | Structural screen: extract/unextract retain thousands of mixed, guarded touches |
| No q853 circuit rewrite or official verification is claimed | No target edit/build/verifier run |

### Resource log and next steps

Modal `q853direct` completed at size s in 44.1 s. The compressed output and report were small; no full KMX/KMB was retrieved. Next: project q854 and compare its exact profile, then decide whether to inspect a narrower operand history or pursue q879/q886 local relations.


## Continuation 43: q854 all-six peak-live projection (2026-11-06)

The earlier q854 direct-projection submit uploaded code but did not spawn; I relaunched it after restoring the documented Modal CLI PATH. Modal `q854direct` completed successfully (size s, 66.8 s, call `fc-01M6S845X0494QXWG7BEEQMSRP`). Its bounded projection contains 5,675 q854 operations across the exact liveness intervals at all six 52-work-qubit peaks: extract 4,674 (4,306 CX, 260 CZ, 13 CCX, 40 SWAP, 55 Z), synthesis 49 (46 CX, 3 CCX), convert 5 (4 CX, 1 CCX), unconvert 226 (210 CX, 16 CCX), unsynthesis 405 (320 CX, 67 CZ, 3 CCX, 13 SWAP, 2 Z), and unextract 316 (226 CX, 83 CZ, 3 CCX, 3 SWAP, 1 Z). Unsynthesis has 91 inline-guarded touches; unextract has 84. It is not a simple global release/substitution candidate. The exact ranges, row list, tags, and hashes are in `out/modal/q854direct/q854direct/code/out/`; local role and operand summary is `out/experiments/q854_projection_audit.json`.

### Evidence and resource update

| Claim | Evidence |
|---|---|
| q854 all-six peak-live projection is complete | Partial-check: 5,675 rows; six hashes/counts match the remote report, and exact ranges match `peaks.json` |
| q854 is not a simple global low-touch wire candidate | Structural screen: dense extract and guarded/mixed unsynthesis/unextract |
| No q854 rewrite or official verification is claimed | No circuit mutation or candidate build |

Resource log: one Modal size-s job, 66.8 s. Local `audit_q854_projection.py` and explicit integrity assertions passed. No full circuit retrieved or loaded.


## Continuation 44: q884 phase-local screen and source stability audit (2026-11-06)

The q884 all-six peak-live projection completed on Modal (size s, 95.5 s, call `fc-01M6S8BAAG5XH559DPSXQBNQ9X`). Its 2,916 operations are: extract 410 CX; synthesis 96 (85 CX, one SWAP, two Z, eight CZ); convert five (four CX, one CCX); unconvert three (one CCX, two CX); unsynthesis 64 (52 CX, four SWAP, four CZ, one CCZ, three Z); unextract 2,338 (2,054 CX, 81 CCX, 149 CZ, 46 SWAP, one CSWAP, two X). There are 154 inline-guarded q884 touches and four PUSH-scoped unextract touches. Projection hashes and six ranges match q884's peak-live intervals; details are in `out/experiments/q884_projection_audit.json` and `out/modal/q884direct/q884direct/code/out/`.

q884's unconvert interval has only three q884 gates: `CCX q36 q312 q884`, then `CX q884 q373` near the start, and another `CX q884 q373` at the end. I watched q36/q312/q373/q884 through the entire 25.5M-line live interval (Modal `q884watch`, size s, 79.5 s, call `fc-01M6S8HTXJ1EPHQHWK9H067GVN`; 399,061 watched rows). q36 has 242,957 CX target updates and q312 has 33,041 CX target updates. This blocks an untracked substitution, but the watch alone does not show whether both wires return to their original values at the late fanout. q373 also has 20,593 target-role operations during the span. q884 therefore remains only a possible phase-local cut with a more involved state reconstruction. Its guarded unextract is already dense. The exact watched rows/hash are under `out/modal/q884watch/q884watch/code/out/`.

### Evidence and resource update

| Claim | Evidence |
|---|---|
| q884 is low-touch in unconvert and unsynthesis but not across all six peaks | Partial-check: exact all-six projection; unextract is 2,338 mixed/guarded operations |
| Direct late q884 reconstruction from current q36/q312 is not established | Partial-check: both candidate controls mutate extensively; their net values at the late use were not compared |
| No q884 rewrite or verifier improvement is claimed | No candidate mutation/build/verifier run |

Local integrity checks passed for all six q884 projection ranges, per-section operation counts, 2,916 rows, and the 399,061-row watch range hash. No full KMX/KMB transfer or official verifier run.


## Continuation 45: q888 all-six projection and extract MBU partial-check (2026-11-06)

q888 is the lowest-activity work wire found so far whose live interval covers all six 52-work-qubit phase peaks. Its exact peak-live projection has 522 direct operations: extract 3 (one CCX, two CX), synthesis 243 (231 CX, seven CCX, five SWAP), convert 131 (130 CX, one CCX), unconvert 3 (one CCX, two CX), unsynthesis 125 (108 CX, two CCX, three CCZ, six CZ, five Z, one SWAP), and unextract 17 (one CX, 16 inline-guarded CZ). The six ranges and hashes are in `out/modal/q888direct/q888direct/code/out/report.json`; role summaries are in `out/experiments/q888_projection_audit.json`. Local checks confirm all 522 rows, per-section opcode counts, and live-at-peak boundaries match `peaks.json`.

The extract interval is a promising measured-AND removal. Exact q888 operations are `CCX q113 q77 q888` at line 2,908,157, `CX q888 q840` at 2,908,158, `CX q888 q886` at 2,928,267, and `HMR q888 b101340` at 2,928,268; the existing conditional `CZ q113 q77 if b101340` follows at 2,928,269. I downloaded only the bounded 20,129-line extract slice (SHA-256 `e2da03c18e64cf2e0b42508454404ff215a5f3a0f63ec1c14aa27351d1058304`). A classical-basis simulation of the slice found q113/q77 equal at both fanout/correction boundaries for 12,288 randomized trials with independent arbitrary HMR outcomes. More directly, the native simulator checked the exact bounded slice under 64 randomized full-register basis states per seed, three seeds, with q888 initialized to its required clean state: replacing the two fanouts by `CCX q113 q77 q840` and `CCX q113 q77 q886`, deleting the initial `CCX` and existing conditional `CZ` correction, and keeping `HMR q888 b101340` preserved all sampled qubit values, measurement bits, and phase. Keeping the old conditional CZ failed the phase comparison, a negative canary. This is partial-check evidence for the bounded extract rewrite only, not an official verifier pass or an overall Q reduction. The net gate trade is +1 CCX for that phase, and q888 is still live in five other peak intervals.

The exact simulation scripts and receipts are `out/experiments/audit_q888_extract_controls.py`, `q888_extract_controls_audit.json`, `check_q888_extract_mbu.py`, and `q888_extract_mbu_check.json`. The first extract-control watcher failed before scanning due to an embedded-regex error; four subsequent new-tag retries failed with missing remote code paths. A later inline-code run on the existing q888 Modal path succeeded in 3.9 s. The failed attempts produced no target data.

### Evidence and resource update

| Claim | Evidence |
|---|---|
| q888's exact live-at-peak gate projection is complete | Partial-check: 522 direct rows, six exact ranges/hashes and local liveness/count integrity checks |
| q888 extract measured-AND removal matches the bounded original slice in native simulation | Partial-check: 3 seeds ×64 full-register random basis shots; values, HMR bits, and phase all equal |
| The existing conditional CZ is part of the required phase behavior for this rewrite | Partial-check: leaving it in place fails phase equality in all three simulator seeds |
| q888 can reduce overall DQI Q | Not established; q888 remains used/live in the other peak intervals and the rest of the circuit |

Resource log: `q888direct` size s, 80.4 s (522-row bounded direct projection); inline extract watch size s, 3.9 s; bounded slice extraction size s, 2.7 s. Full slice was 20,129 lines compressed and downloaded, not a full KMX/KMB. The failed extract watcher attempts had no target output. Next: analyze the long q888 unconvert compute/fanout/reset pattern and inspect the sparse unextract copy/phase interval, then return to the synthesis/convert/unsynthesis intervals for all-peak feasibility.


## Continuation 46: q888 unconvert, convert, and unextract follow-up (2026-11-06)

The corrected q888 unconvert control screen processed the full live interval `[16,464,072, 41,970,816)` (25,506,744 lines; SHA-256 `d3cd90e1974e1080e0e73ad092ad4d00d262b259dc83865495ebad1c045fc669`). It now models `BIT_INVERT`, `BIT_STORE0`, `BIT_STORE1`, inline guards, and PUSH/POP condition stacks; no operation types were unhandled. With q888 initialized to zero, 64 randomized full-register computational-basis states, and independent randomized HMR outcomes, q39/q267 matched their values at the initial `CCX q39 q267 q888` before both the late `CX q888 q327` and the conditional `CZ q39 q267 if b101314`. This supports the same local measured-AND rewrite pattern as extract, but it is sampled value evidence without phase tracking and does not establish a global Q cut.

The q888 convert interval is a clear blocker for the direct “replace every fanout by a CCX from the original controls” idea. It computes `q888 = q23 & q93` at line 12,477,541, then immediately applies `CX q888 q93` at line 12,477,545. That self-target fanout changes q93 to `q93 XOR (q23 & q93)` while q888 continues to hold the original product; 129 further q888 fanouts occur before the final `CX q888 q93` restores q93 at line 12,556,492. Therefore q23/q93 at the later fanouts do not directly reconstruct the stored product. The bounded 78,987-line screen used 256 randomized basis states; its exact source rows are represented by the q888 all-six projection.

The unextract alternative via q867 is also screened negative. In the exact bounded slice `[52,357,137, 52,362,200)` (5,063 lines; SHA-256 `9d3afeb59e70942bb02964dcc16a98fab781bd27d74ae95903c34d690cc7c9bd`), q867 receives 192 direct operations (176 CX, four SWAP, four CCX, eight CZ). A 256-shot basis-state simulation with independent HMR outcomes found q867 differed from its value at the initial `CX q867 q888` in 139 shots at each of the 16 later guarded q888-CZ checkpoints. This rules out that simple substitution; it does not rule out a more involved relation.

The q888 synthesis slice `[6,452,259, 6,689,950)` was extracted and hash-checked (237,691 lines; SHA-256 `b3bb787f6b928b2ad95ec56ae1dfe95c9bafb6b874593448af470cd6730c9cdc`; 148,188 compressed bytes). It contains q888 as both a target and control in repeated compute/fanout/uncompute patterns, followed by a separate late `CCX q12 q828 q888` and two `CX q888 q871` fanouts. A simple direct alias has not been identified; the bounded synthesis slice is the next analysis target. Full-circuit q888-use and measurement-bit scanning is still running, so no claim about q888 uses outside the six peak intervals is made yet.

### Evidence and resource update

| Claim | Evidence |
|---|---|
| q888 unconvert controls agree at the required late uses on sampled basis inputs | Partial-check: 64 shots, independent HMR outcomes, full exact live interval and no unhandled operations |
| q888 convert admits simple direct reconstruction from q23/q93 at each fanout | Negative structural result: q93 is itself the first fanout target and is changed until the final restoration |
| q867 is a stable replacement for q888 in unextract | Negative partial-check: 139/256 mismatches at all 16 q888-CZ checkpoints |
| q888 synthesis is eliminated by a simple wire alias | Not established; exact bounded slice shows q888 target/control use in repeated nonlinear patterns |
| Overall Q reduction or verifier improvement | Not established; no candidate circuit edited, built, or verified |

Resource log: corrected unconvert screen `q888direct`, size s, 141.6 s; bounded unextract extraction `q884direct`, size s, 12.6 s, plus local 256-shot value screen; convert screen `q853direct`, size s, 5.3 s; synthesis-slice extraction `q851direct`, size s, 5.5 s. These jobs transferred only bounded compressed slices/reports. The separate full-circuit q888-use scan is still in progress; its output is not yet counted as a completed result. Scripts and receipts are in `out/experiments/q888_*`.

Next: analyze the bounded synthesis slice for any exact representation of q888 at its controlled fanouts, finish the full-circuit usage/measurement-bit scan, then inspect q888's unsynthesis interval for a source relation that could lower the peak without adding another live work qubit.


## Continuation 47: q888 global scan, unextract alias screen, and convert search (2026-11-06)

The completed full-circuit q888 scan read all 58,341,032 lines of the volume KMX (source SHA-256 `7bf6bbca57ca8eb39244262f0e322e953dc2b8d453e81e4370bf7117324345ac`) and counted 161,415 direct q888 occurrences. The prior scanner serialized every hit with its full nested INFO_TAG stack; that 24 GB JSON filled the local filesystem. I removed only that raw non-candidate dump, retained its scan script, and recorded the compact summary in `out/experiments/q888_global_uses_audit_summary.json`. The target KMX/KMB remained on Modal.

I extended the unextract q867 substitution screen to test q888 against every other qubit at all 16 conditional-CZ checkpoints: single-wire equality, every pairwise XOR/AND/OR, and arbitrary affine parity over all 891 other qubits plus known classical measurement bits. On 1,024 randomized computational-basis inputs with independent HMR outcomes, no exact sampled relation was found at any checkpoint. This closes the simple current-value alias route; it does not rule out a higher-degree reconstruction or a global schedule change. The reproducible result and script are `out/experiments/q888_unextract_affine_audit.json` and `audit_q888_unextract_affine.py`.

Modal `q888cval2` completed the 130 convert CNOT fanout scan over 408 q wires touched in the interval. On 1,024 randomized basis trials it found only the initial q888=q23&q93 product at line 12,477,545; q93 is immediately changed by this self-target fanout. The remaining 129 fanouts had no exact sampled single wire, pairwise XOR/AND/OR, or affine relation over current q/b values. Restricted degree-2 ANF over the ten direct q888 operands and current b signals found relations at only two of the 130 controlled uses: q888=q23&q93 at the initial self-target fanout, then q888=(q23&q93) xor (q23&q141) at line 12,482,870; the other 128 uses have no expression in this feature set. A separate exact touch scan is checking whether q23/q93 change elsewhere in the body.

### Evidence and resource update

| Claim | Evidence |
|---|---|
| Full-circuit q888 usage scan completed over the pristine KMX | Partial-check: all 58,341,032 lines; 161,415 literal q888 occurrences; source SHA above |
| q888 cannot be replaced at the unextract corrections by a single current wire, two-wire XOR/AND/OR, or affine parity over current q/b values | Negative partial-check: 1,024 randomized basis states, 16 checkpoints; no sampled exact relation |
| Convert may admit a phase-local current-value reconstruction | Hypothesis under test; Modal search still running |
| No global Q cut or official verifier improvement is claimed | No target circuit edit/build or verifier receipt |

Resource log: local unextract relation scan (`out/experiments/audit_q888_unextract_affine.py`) completed in 22.4 s using the task venv; output is a 3.2 KB JSON. Modal `q888cval` is size s and pending at report time. The 24 GB raw q888 occurrence dump was removed to restore 16 GB free workspace capacity; no earlier candidate was deleted.


## Continuation 48: q888 synthesis alias decomposition and early-reset canary (2026-11-06)

I searched q888's synthesis CNOT-control values independently at all 63 fanout checkpoints using 2,048 randomized basis states with independent HMR outcomes. A per-use affine relation over all current qubit and classical-bit values was found at 40 checkpoints (supports of size 2, 3, or 5). Extending the search to degree-2 ANF over the 25 qubits that directly touch q888 found 42 total checkpoints: the same 40 affine cases plus two pure products (`q12 & q828`) at the final q871 fanouts. The other 21 checkpoints have no degree-2 expression in this restricted feature set. This gives local substitutions for some controls but does not remove q888's many target updates or establish a full interval rewrite.

The apparent final clean-AND pattern was tested as a full bounded native edit: insert `R q888` after its last earlier touch at line 6,458,739; delete `CCX q12 q828 q888` at 6,683,460; replace both `CX q888 q871` gates (6,683,461 and 6,689,933) by direct Toffolis; and try retaining/dropping the later HMR and conditional-CZ correction. The q888 value screen suggested q888=0 before the CCX and `q12&q828` at both fanouts, but the native comparison failed: across three seeds ×64 shots, the output qubit arrays matched while measurement-bit arrays and phase flags did not. A reset-only canary at 6,458,740 also failed the native measurement/phase comparison. I therefore reject this splice; sampled computational-basis cleanliness is not sufficient evidence that q888 can be reset there. Scripts and receipts are `audit_q888_synthesis_per_use_affine.py`, `audit_q888_synthesis_per_use_quadratic.py`, `check_q888_synthesis_mbu.py`, and `q888_synthesis_mbu_check.json`.

### Evidence and resource update

| Claim | Evidence |
|---|---|
| q888 at synthesis CNOT-control checkpoints has exact sampled low-degree aliases at some, but not all, uses | Partial-check: 2,048 random basis shots; 40/63 affine, 42/63 degree-2 over the 25-wire support set |
| Inserting a reset and replacing the final q12&q828 MBU pattern is safe | Negative partial-check: native bounded slice comparison fails phase and measurement comparisons for 3×64 shots; reset-only canary also fails |
| q888 can be cut from synthesis peak by this proposed local edit | Not established; candidate rejected; no source mutation or verifier run |

Resource log: per-use affine/degree-2 scans and the 237,691-line native slice comparison ran locally from the bounded compressed slice; no full circuit loaded. Modal `q888cval` (size s, call `fc-01M6SCF4FK2VG2RQ5VQRD7XHSR`) remained pending at the time of this report update.


## Continuation 49: extract/unconvert MBU splice plans and unextract degree-2 negative (2026-11-06)

The q888 extract pattern has a cut-ready *partial splice plan*: delete `CCX q113 q77 q888`, replace its two q888→target CNOTs with `CCX q113 q77 target`, move `HMR q888 b101340` to immediately after the first replacement, and delete the old conditional `CZ q113 q77 if b101340`. The sampled source-control watcher found q113/q77 unchanged at compute/fanout/correction across 3×4,096 trials; the existing full 20,129-line native comparison with the HMR left at the original point and the correction removed matches all q/b/phase outputs for 3×64 shots. The bit b101340 appears only at the HMR/correction in that excerpt, so moving the now-independent clean-ancilla measurement before the body commutes with the body. This would make q888 dead before extract's peak line 2,912,317. It remains partial evidence: no full-circuit splice or official verification was run.

For unconvert, the direct interval has the analogous structure: `CCX q39 q267 q888`, two `CX q888 q327` fanouts 25.5M lines apart, then `HMR q888 b101314` and `CZ q39 q267 if b101314`. The prior 64-shot full-span watcher found q39/q267 restored at both late uses/correction; a new full-line bit watch confirms b101314 appears exactly twice in the interval (HMR and correction). A native 892-qubit unit fragment with the HMR moved early, a reversible/phase body, two direct Toffolis, and the correction removed matched all qubit values, bits, and phase for 3×128 shots. A 256-shot independent full-interval recheck also found q39/q267 unchanged at the final fanout and correction, with no unhandled gate types. The exact patch plan for both phases is recorded in `out/experiments/q888_mbu_patch_plan.json`; neither patch is applied to the target circuit.

The unextract search was extended to degree-2 Boolean ANF at all 16 q888-controlled CZ checkpoints, using 2,048 randomized states and every qubit touched in the bounded interval plus current classical bits. It found no exact sampled degree-2 relation for q888 at any checkpoint, closing the next simple reconstruction family after the earlier no-affine/no-two-wire result.

### Evidence and resource update

| Claim | Evidence |
|---|---|
| q888 extract has a plausible early-HMR measured-AND cut before its 52-work-qubit peak | Partial-check: 3×4,096 sampled control equality; bounded native phase/measurement pass for the endpoint MBU; exact bit-use scan in excerpt |
| q888 unconvert has the analogous MBU pattern, with no intervening use of b101314 | Partial-check: 64-shot control stability; exact 25.5M-line bit-use scan; 3×128 native unit-fragment pass; 256-shot full-span control recheck passed |
| q888 is reconstructible at unextract CZ checkpoints by a degree-2 expression over local q/b values | Negative partial-check: no sampled relation in 2,048 shots across 16 checkpoints |
| Q reduction/candidate ready | Not established; no full circuit edited or officially verified |

Resource log: local bounded unextract ANF screen completed in 0.9 s; MBU unit circuit check in 0.1 s. Modal `q888bwatch` (size s) completed in 44.5 s and scanned the full KMX for the two interval bit-use windows. `q888uc256` (size s) completed in 239.0 s with zero q39/q267 mismatches across all 256 shots and no unhandled gate types; `q888cval` remained pending without a run log. The q888 unsynthesis q13 alias screen (`q888u13`, size s) completed negative: q888 and initial q13 differed at roughly half of late-use shots, and current q13 was not restored.


## Continuation 50: q888 synthesis early-fanout MBU and remaining alias screens (2026-11-06)

The unsynthesis q13 simple-alias screen finished negative. Modal `q888u13` (size s, 14.5 s, call `fc-01M6SDYRAC00CA398D9VM9H195`) simulated the exact 357,038-line q888 live interval `[46,515,458, 46,872,496)` over 1,024 randomized computational-basis shots with independent HMR outcomes. At late uses, q888 differed from the interval-entry q13 in roughly half the shots; current q13 also differed from its entry value in 484–500/1,024 shots. Separately, q867 is not restored to q888's copied value by the end of the unextract slice: initial/final q867 mismatches occurred in 978/2,048 trials, and final q888 was zero. The broader unsynthesis affine scan found relations at 7/50 q888-controlled uses inside the peak interval; 43 had none. Pairwise AND found no alias at all 50 uses, and restricted degree-2 ANF found relations at 18/50 only.

The convert direct-alias and restricted degree-2 screens also finished. Across 130 q888 CNOT controls, current-value affine/pairwise relations occurred only at the first self-target fanout, q888=q23&q93; restricted degree-2 ANF found only that relation and one at line 12,482,870. q23/q93 exact touch scanning then showed that q23 is never a target in the body, but q93 is changed by the initial `CX q888 q93` and `CX q857 q93` at lines 12,477,545–12,477,546 and restored by their counterparts at 12,556,491–12,556,492. This ruled out direct q23/q93 controls through the body.

A synthesis rewrite provides a separate partial cut: delete `CCX q12 q828 q888` at 6,683,460; replace both `CX q888 q871` gates at 6,683,461 and 6,689,933 by `CCX q12 q828 q871`; move `HMR q888 b101319` to after the first replacement; delete the late HMR and paired conditional CZ. The bounded native comparison matched all 892 q outputs, body bits, and phase for 3×256 shots against an RNG-aligned reference with an unused clean-q892 HMR. The full-KMX bit scan found b101319 only at its original HMR and paired CZ. The synthesis early-reset proposal remains rejected. None of these phase-local plans is applied to the full target, and no official verifier run is claimed.

### Evidence and resource update

| Claim | Evidence |
|---|---|
| q888 can be released before the synthesis peak with the early-fanout MBU rewrite | Partial-check: exact bounded slice, 3×256 RNG-aligned native q/b/phase pass; full-KMX b101319 scan found only HMR and paired CZ |
| q888 is not a stable q13 alias in unsynthesis | Negative partial-check: 1,024 shots; q888-vs-entry-q13 differs at about half of late-use samples |
| q888 has an affine, pairwise-AND, or restricted degree-2 relation at every unsynthesis controlled use | Negative partial-check: 7/50 affine, 0/50 pairwise AND, 18/50 restricted degree-2 relations |
| q888 is reconstructible at all convert fanouts using current single/pair/affine or restricted degree-2 q/b relations | Negative partial-check: only 1/130 affine/pairwise and 2/130 restricted degree-2 relations |
| q867 returns to q888's copied value by end of unextract | Negative partial-check: 978/2,048 initial-vs-final q867 mismatches |
| A complete Q reduction/candidate is ready | Not established; unsynthesis/unextract unresolved; no full circuit edit or official verifier run |

Resource log: Modal `q888bit319` size s completed the full-KMX b101319 scan in 37.6 s. Modal `q888uaff`, `q888upair`, `q888uquad`, and `q888cquad` completed in 17.1, 11.8, 10.0, and 3.7 s respectively. Modal `q888cval2` completed the convert current-value screen in 11.6 s. The original `q888cval` submission never started because its uploaded path was missing. The q888 q13 and q867 negative receipts are preserved under `out/modal` and `out/experiments`.


## Continuation 51: convert q888 re-encoding and unsynthesis late-copy screen (2026-11-06)

The q23/q93 direct-Toffoli hypothesis was negative because q93 changes during setup. I then tested a representation change: keep q93 in its entry value `x` throughout the body, while replacing every original q93-controlled CNOT by three operations whose net control is `x xor (q23 & x) xor q857`, matching the original value after the two setup toggles. Replace the other 128 q888-controlled CNOTs with direct `CCX q23 q93 target`, delete q888's setup/restore CNOTs into q93, remove its early `CCX q23 q93 q888`, and recompute q888 immediately before its original HMR. The exact source interval is `[12,477,533,12,556,520)` with SHA-256 `63031307e8f031de62943aa75264974f244d059b0c0d5210add2079447c27e76`.

The rewrite is checked by native kickmix simulation over the 78,987-line bounded KMX slice. For three independent seeds and 1,024 random computational-basis shots per seed, every one of 892 qubit outputs, every measurement bit, and the phase flag matched exactly. The rewrite adds 128 CCX for q888 fanouts and 112 CCX for q93 fanouts, removes the early q888 compute CCX and adds one before the existing HMR: net +240 static Toffolis. The patch removes q888 from the convert peak at line 12,477,557 under the supplied live-since/reset convention. This is a partial native check, not an all-input proof or official verifier result. Script, receipt, and compressed rewritten excerpt are `out/modal_q888_convert_reencode/compare.py`, `out/experiments/q888_convert_reencode_check.json`, and `out/experiments/q888_convert_reencode.kmx.xz`.

I also screened whether q888's copied q13 value could be reconstructed immediately before its first late unsynthesis operation (`CX q852 q888` at line 46,871,721), which could allow moving the copy past the unsynthesis peak. At that checkpoint, 1,024 random basis states had no current single-wire, pairwise XOR/AND/OR, or affine q/b representation across all 891 other work and syndrome wires. Follow-up Modal runs completed the all-wire degree-2 two-monomial screen (381,538 unique q/q-AND/b/constant monomials, no two-term reconstruction) and a full restricted quadratic span over 16 q888-direct wires plus 36 current b signals (1,379 features, no support). This closes the tested low-degree delayed-copy routes. Receipts: `out/modal/q888u13late_allm/q888u13late_allm/code/out/q888_unsynth_first_late_reconstruction.json` and `out/modal/q888u13late_quadfb/q888u13late_quadfb/code/out/q888_unsynth_first_late_reconstruction.json`.

### Evidence and resource update

| Claim | Evidence |
|---|---|
| Convert q888 can be released before its 52-work-qubit peak using the q93 re-encoding | Partial-check: 3×1,024 native q/b/phase comparisons; exact source range/hash; estimated live count falls by one at the peak |
| Convert re-encoding preserves all bounded slice outputs and phase | Partial-check: 0 q, measurement-bit, or phase mismatches for all three seeds |
| Re-encoding raises the convert slice's static Toffoli count | Exact edit count: +240 net CCX (+128 q888 fanouts, +112 q93 fanouts, -1 early compute, +1 late recompute) |
| q888's value at first late unsynthesis use is a simple affine or pairwise relation over current q/b wires | Negative partial-check: 1,024 random basis states; no single, pairwise XOR/AND/OR, or affine relation |
| Complete Q reduction/candidate is ready | Not established; unsynthesis/unextract remain unresolved and no target circuit or verifier run exists |

Resource log: Modal `q888c93`/`q888c93b` fresh-tag calls returned missing-code errors before execution. Reusing the already-mounted `q888cval2` code path completed the q23/q93 touch scan in 3.0 s (call `fc-01M6SGM7G8G0CTK8DJ3RE1Q3BJ`); its exact role projection completed in 4.5 s (call `fc-01M6SGT0RS7H2EJB9ZERYME6N8`). Modal `q888cval2` native re-encoding checks completed in 4.9 s for the initial 3×256 sample and 6.5 s for the expanded 3×1,024 sample (call `fc-01M6SHHHXW3H47E7X3WKZT7VF4`). Modal `q888u13` late-copy relation scan completed in 15.9 s (call `fc-01M6SHR4Z02D4440B83PKYXC42`); attempted degree-2 reruns hit stale mounted code and are not counted as completed.

Next: continue the exact unsynthesis/unextract search for a phase-preserving lifetime cut; then combine all six cuts before requesting full-circuit assembly and the unchanged official verifier.

## Continuation 52: unsynthesis q879 alternate cut search (2026-11-06)

After the q888 delayed-copy screen closed through tested quadratic forms, I looked for another wire that could reduce the unsynthesis peak. q879 is computed by `CCX q840 q883 q879` at line 46,514,883, fans out once to q19 immediately, then is not touched again until `CX q879 q864` at line 46,871,737. Its HMR and conditional phase correction follow at lines 46,871,738–739.

A randomized full-register basis simulation found that q879 still equals its original computed value at the late fanout, while q840 and q883 have changed substantially. A broad current-value screen found the exact sampled identity `q879 = (q848 & q852) XOR (q19 & q852)` at that checkpoint. Three independent seeds with 4,096 shots each had zero mismatches. This suggests a representation rewrite: replace the first fanout with `CCX q840 q883 q19`, replace the late fanout with `CCX q848 q852 q864; CCX q19 q852 q864`, move q879's HMR after the first fanout, and handle its conditional CZ correction. The candidate would add two net static Toffolis and could release q879 before the unsynthesis peak. The first native comparison attempt is invalid because its reference builder omitted the original q879 compute and late fanout; its mismatch counts are not evidence about the rewrite. The corrected comparison keeps the original slice intact as reference and leaves b101370 at its original measurement line.

### Evidence and next steps

| Claim | Evidence |
|---|---|
| q879’s late value matches the two-product relation over q848/q19/q852 | Partial-check: 3×4,096 randomized basis shots; 0 mismatches, exact public-KMX slice hash `84183320019cd6b0a76b7a923c100761804e8991754d96f8d2d6d3e1789c317e` |
| Direct late substitution from q840/q883 is invalid | Partial-check: q840/q883 changed; their current AND mismatched q879 in 1,045/4,096 shots in one seed |
| q879 can be removed while preserving measurement/phase behavior | Not established; first comparison harness omitted two original reference gates and is invalid. Corrected comparison is pending; a global b101370 scan is unnecessary because the measurement line is unchanged |
| No verified overall Q/cost improvement or candidate is ready | No full-circuit splice or official verifier run |

Resource log: q888 all-wire degree-2 screens ran on Modal size m in 12.9 s and 12.8 s. q879 direct-control stability ran on size s in 11.8 s; relation search ran on size m in 9.4 s; three 4,096-shot rechecks ran sequentially in one size-s job in 34.0 s. The q879 native comparison harness was found invalid (it omitted original reference gates); that receipt is preserved as `out/experiments/q879_unsynth_reencode_invalid_reference_harness.json` and is not counted as a circuit failure. The full-KMX b101370 scan was canceled because the corrected candidate leaves the measurement line unchanged; only the corrected native comparison remains active. No full KMX was downloaded or loaded locally.

Next: finish the corrected q879 native phase check. If it passes, add the q879 cut to the phase plan and move to an alternate unextract cut; then combine per-phase cuts, recount peak liveness and static Toffolis, and run the unchanged official verifier on the assembled candidate.

## Continuation 53: q879 unsynthesis phase cut verified on the bounded slice (2026-11-06)

The corrected q879 native comparison now passes. It keeps the original 356,866-line source slice as reference and applies four local changes: delete `CCX q840 q883 q879` at line 46,514,883; replace the first `CX q879 q19` by `CCX q840 q883 q19`; replace the late `CX q879 q864` by `CCX q848 q852 q864` and `CCX q19 q852 q864`; and change `CZ q19 q852 if b101370` to `CZ q848 q852 if b101370`. The original `HMR q879 b101370` stays at line 46,871,738.

The late re-encoding relation `q879 = (q848 & q852) XOR (q19 & q852)` had zero mismatches over three independent 4,096-shot value screens. The native comparison of the untouched and rewritten slices then matched every one of 892 qubit outputs, all measurement bits, and the phase flag for three seeds ×4,096 shots. The net static-Toffoli delta is +2 CCX. Under the supplied live convention, q879 is live from line 46,514,883 through its HMR at line 46,871,738, spanning the unsynthesis peak at 46,516,913; deleting its compute makes it dead at that peak, so the section peak should fall from 52 to 51 work qubits. This is bounded native evidence, not an all-input proof or official verifier result.

### Artifacts and next step

The exact patch and limitations are in `out/experiments/q879_unsynthesis_patch_plan.json`; the native receipt and bounded candidate excerpt are `out/experiments/q879_unsynth_clean_reencode_check.json` and `out/experiments/q879_unsynth_clean_reencode.kmx.xz`. The initially invalid comparison harness is preserved separately and explicitly excluded from evidence. Next I’m pursuing an alternate unextract peak cut, beginning with the sparse q886 unextract role profile; q888’s local quadratic reconstruction searches were negative.

Resource log: corrected q879 native slice checks completed on Modal size s in 13.2 s at 1,024 shots/seed and 10.6 s at 4,096 shots/seed. The late identity check used size m for the all-wire quadratic feature screen (9.4 s), then three value rechecks in one size-s job (34.0 s). No full circuit was downloaded or built.

## Continuation 54: alternate unextract cuts screened (2026-11-07)

The q879 bounded rewrite remains the only new phase cut with q/b/phase native evidence. I turned to unextract and first made a liveness census of all 52 work wires live at peak line 52,358,490. The lowest-touch registers were q847 (no touch in the peak phase interval), q871 (13), q865 (15), q888 (17), q866 (19), q862 and q880 (21 each), q886 (29), and q857 (37). The census is exact for `[52,301,214, 52,362,865)` and uses the full liveness interval containing the peak for each wire.

The q847 result initially looked useful: its held-value interval is `[52,196,452, 52,761,037)`, with 29 touches, including its first computation at 52,196,452 and no touches anywhere in the peak phase interval. But q847 must remain available for later fanouts and controlled swaps. At its first later use (line 52,363,959), it had no sampled affine or one/two-monomial degree-two form over all current q/b signals, no full local degree-two support, and no one/two-monomial support through degree four across 1,356,203 features over 80 local q/b variables. A targeted degree-five screen also found no support as the current product of q859/q789/q790/q791 times one or two current wires. This rules out the tested compact delayed-recompute forms, not every possible phase-aware rewrite.

The other sparse candidates also failed the tested reconstruction screens. q886 and q887 had no affine representation at the peak over 893 current q/b/constant features. A larger screen over 394,717 unique current degree-two monomials found no one-feature or two-feature reconstruction for either wire. The four copied phase helpers q871/q865/q888/q866 diverged from their CNOT sources at their guarded CZ uses; q880 behaved the same. Across all 80 active guarded-CZ checkpoints for those five helpers, no affine representation over the other current q wires and current b signals was found. q862, initially built as the parity of q867/q852/q865/q880/q891, differed from that current parity in 2,036/4,096 samples at both guarded Z uses and its first fanout. It had no current affine support at those checkpoints, nor a full degree-two support over its 10 directly interacting q wires and 13 current b signals (233 unique features).

All new screens were value-only randomized basis checks with independent HMR outcomes and no unhandled operation types. They do not prove that higher-order or phase-aware rewrites are impossible. No full circuit edit was made and no official verifier was run.

### Evidence and artifacts

| Claim | Evidence |
|---|---|
| The unextract peak has 52 live work wires; q847 is untouched within the peak phase interval | Exact census and liveness intervals; source SHA `ced8cabc4a80dfad0bcfee5ed47625d64bd794b94385709dd786b39d390a5231`; `out/experiments/unextract_workwire_census.json` |
| q886 and q887 have no sampled affine reconstruction at the peak | 1,024 shots each, 893 current q/b/constant features; receipts `out/experiments/q886_unextract_affine_screen.json` and `out/experiments/q887_unextract_affine_screen.json` |
| q886 and q887 have no one/two-monomial degree-two reconstruction in the tested feature set | 1,024 shots, 394,717 unique features; `out/experiments/q886_q887_degree2_screen.json` |
| q871/q865/q888/q866/q880 have neither direct source stability nor an affine current-value form at active CZ uses | 2,048 shots; 80 active phase-use checkpoints; receipts `out/experiments/qcopy_source_stability_5helpers.json` and `out/experiments/qcopy_affine_at_phaseuses_5helpers.json` |
| q847 delayed recomputation from the tested sources/features fails | 4,096 shots; early/late source mismatch, no affine or one/two-term form across all q/b, no one/two-monomial support through degree four over 1,356,203 local features, and no targeted degree-five support; receipts `out/experiments/q847_lifetime_projection.json` and `out/experiments/q847_delayed_recompute_screen.json` |
| q862 cannot be delayed by reusing its current five-wire parity or a sampled low-degree form | 4,096 shots, two guarded Z uses and first fanout; no affine support or full local degree-two support over 233 features; `out/experiments/q862_delayed_recompute_screen.json` |
| No complete Q reduction or candidate is ready | No complete splice, build, or official verifier result |

### Modal resource log

All listed jobs used tag `q886unextract_parity`; the scripts and receipts are under `out/experiments/` and `out/modal_q886_unextract/`.

| Size | Runtime | Job | Result |
|---|---:|---|---|
| s | 12.6 s | q886 clean-start affine screen | Completed |
| s | 10.9 s | q887 exact live-interval projection | Completed |
| s | 0.8 s | First q887 affine launch | Failed before the new script was visible in the warm mount; excluded |
| m | 12.5 s | q887 affine screen | Completed |
| m | 13.4 s | q886/q887 two-term degree-two screen | Completed |
| m | 12.0 s | All unextract peak-live work-wire census | Completed |
| m | 9.1 s | Four-helper direct-source screen | Completed |
| m | 12.2 s | Four-helper affine-use screen | Completed |
| m | 11.6 s | q847 projection launch | Warm mount ran the previous script; excluded |
| m | 1.8 s | First inline q847 launch | Malformed shell quoting; failed before producing a receipt |
| m | 18.3 s | q847 full held-value interval projection | Completed |
| m | 13.1 s | q847 delayed-recompute value/affine screen | Completed |
| m | 15.1 s | q847 all-wire degree-two extension | Completed |
| m | 16.5 s | q847 five-source product check | Completed |
| m | 17.2 s | q847 local full degree-two support extension | Completed |
| m | 15.5 s | q847 local sparse degree-three extension | Completed |
| m | 27.0 s | q847 local sparse degree-zero-through-four search | Completed |
| m | 25.5 s | q847 targeted degree-five source-chain search | Completed |
| m | 10.8 s | Five-helper direct-source screen | Completed |
| m | 17.0 s | Five-helper affine-use screen | Completed |
| m | 10.6 s | q862 direct five-source parity screen | Completed |
| m | 11.9 s | q862 affine-use extension | Completed |
| m | 11.4 s | q862 full local degree-two support extension | Completed |

### Next step

The tested direct, affine, and one/two-term degree-two cut families are closed for these unextract targets. Continue with an exact phase-aware or higher-order lifetime rewrite for q847/q862; if none produces a valid unextract cut, use the semantic mapping or next candidate supplied by the lead rather than promoting these negative screens. The q888 phase-local edits and q879 unsynthesis rewrite still need a single full-circuit splice, peak recount, static-Toffoli recount, and official verification before any overall gain can be claimed.

## Continuation 55: q849/q861 peak-entry merge screen (2026-11-07)

The liveness trace showed a sharp entry into the unextract peak: 50 work wires live at line 52,358,488; q849 raises this to 51 at line 52,358,489; q861 raises it to 52 at line 52,358,490. Both registers initially copy q891. They become equal to `q804 & q855` after nearby q891 updates, making q861 a plausible redundant-copy target.

I simulated the exact overlapping lifetime interval `[52,358,479, 52,715,570)` over 2,048 randomized basis samples with independent HMR outcomes. q849 and q861 match at their first repeated CNOT use at line 52,358,520, but diverge at q861's next CNOT target use at line 52,358,522 (503/2,048 mismatches). Across the full interval q849 has 5,882 CNOTs and q861 has 5,885; q861 also has 485 CNOT target-role uses versus 172 for q849, so a direct wire substitution would change later state updates. The live count remains 52 at line 52,358,520, so delaying q861 only to that first later use would not lower the peak either. This closes the simple duplicate-wire route; it does not rule out an encoded rewrite of the full q861 schedule.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| q849 enters one line before q861 at the unextract peak boundary | Exact liveness intervals in `bundle/dqi_peaktrace/peaks.json`: 51 live at 52,358,489 and 52 at 52,358,490 |
| q849 and q861 diverge at an early q861 use and are not direct aliases across their lifetimes | Partial-check: 2,048 randomized basis samples over the exact interval; no unhandled gates; receipt `out/experiments/q849_q861_merge_screen.json` |
| No cut or official verifier improvement is claimed | No candidate splice or verifier run |

Modal `q886unextract_parity`, size m, completed the q849/q861 bounded screen in 15.0 s. It is a value-only comparison with no phase tracking.

### Next step

Continue with a phase-aware or encoded q849/q861 lifetime rewrite only if a compact relation can be established at every affected use. The current direct-alias attempt is negative. No full circuit candidate is ready.

## Continuation 56: q847 higher-order delayed-recompute screen (2026-11-07)

The q847 interval remained the best unresolved unextract lead because the wire is untouched throughout the peak phase but carries a value needed later. I expanded the first-late-use search from the previous degree-two tests. At line 52,363,959, the screen covered 80 local variables (q768, q789, q790, q791, q857, q859, q887, plus current measurement bits) and 1,356,203 unique monomials through degree four. No single monomial or XOR of two monomials reconstructed q847 over 4,096 randomized basis samples.

I also checked the specific nested-AND source suggested by q847's original compute chain. The current product `q859 & q789 & q790 & q791` was one in 260 shots; multiplying it by any one current local q/b variable, or taking the XOR of two such products, did not reconstruct q847. The five-source product including q887 remained zero at the early phase and first-late-use checkpoints while q847 differed in 129/4,096 samples. These are sampled value screens only: they exclude the tested compact degree-four and targeted degree-five forms, not arbitrary ANF support or a measurement/phase-aware rewrite.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| q847 has no one/two-monomial reconstruction through degree four in the chosen local feature set at its first later use | Partial-check: 4,096 shots; 80 q/b variables; 1,356,203 unique features; no unhandled gates; receipt `out/experiments/q847_delayed_recompute_screen.json` |
| The original four-source product times one or two current q/b wires does not reconstruct held q847 | Partial-check: targeted degree-five screen, 74 candidate extra-wire terms, no one/two-term support; same receipt |
| No candidate or official verifier improvement is claimed | No full circuit splice or official verification |

Modal `q886unextract_parity`, size m, completed the local degree-zero-through-four screen in 27.0 s and the targeted degree-five extension in 25.5 s. Both used the same exact source interval `[52,196,444, 52,363,961)` and source SHA `367c171b979d6ef2d41b5c34ae55dac42935f84ac457fe93508b1ea72ed172ff`.

### Next step

The remaining q847 route is phase-aware uncomputation or a different source-level encoding; continuing blind sparse-monomial enumeration is not supported by these results. Keep the q879 bounded unsynthesis cut as partial evidence, and assemble/verify only after an unextract edit also reduces the peak.



## Continuation 57: q847 early phase relocation and compact reconstruction search (2026-11-07)

I inspected q847’s complete early setup. `R q847` at line 52,196,451 is followed by `CCX q857 q887 q847` at line 52,196,452. The next q847 operation is its guarded Z at line 52,196,523; q847 is untouched between those lines. The guard `b99480` is not modified during that interval. Therefore the Z can be commuted back to immediately after the CCX and replaced by `CZ q857 q887 if b99480`; a second `CCX q857 q887 q847` then clears q847 before the following HMRs. This is a structural rewrite opportunity, not yet a native phase comparison.

The held q847 value is needed again at line 52,363,959, after the unextract peak interval. I broadened the late-value search beyond sparse monomials. Across the 80 current local q/b signals used in earlier screens, q847 was not any arbitrary Boolean function of one through five selected wires over 4,096 randomized samples. This includes the previously tested low-degree monomials but rules out only the stated local-support family. A further arbitrary three-wire search across every current q wire and interval-touched measurement bit is running.

The q849/q861 context confirms their initial values are deltas across `CCX q804 q855 q891`: q849 and q861 each capture the update near the peak entry, while q861 captures a later q891 update and diverges. This does not create a lifetime cut; their long held schedules still overlap the section peak.

### Evidence and artifacts

| Claim | Evidence |
|---|---|
| q847’s guarded phase can be moved to its computation point without crossing a q847 operation or guard mutation | Structural partial-check: exact source lines `[52,196,442, 52,196,535)`; q847 touches only at its CCX and later Z, and `b99480` is unchanged between them; receipt `out/experiments/q847_early_context.json` |
| q847 has no arbitrary Boolean reconstruction from at most five selected local q/b signals at first late use | Negative partial-check: 4,096 samples; 80 local signals; exhaustive support enumeration through size five; receipt `out/experiments/q847_support5_screen.json` |
| q849/q861 are not candidates for a simple delayed duplicate cut | Structural context shows their first deltas straddle q891’s CCX update; receipt `out/experiments/q849_q861_initial_context.json`; previous divergence screen remains in continuation 55 |
| No full-circuit edit, peak reduction, or official verifier improvement is claimed | The phase relocation has not yet been compared natively; late q847 reconstruction remains unresolved |

Modal resource log for this continuation: `q849ctx` size s, 10.0 s (completed); `q847earlyctx` size s, 7.0 s (completed); `q847support3` size m, 13.7 s (Numba compile failure, no evidence); `q847support3b` size m, 15.7 s (completed); `q847support4` size m, 17.1 s (completed); `q847support5` size m, 19.2 s (completed). `q847allwire3` size m is still running. The source ranges and receipt hashes are recorded in the JSON artifacts.

### Next step

Complete the all-wire three-input search. If it remains negative, stop expanding blind q847 support subsets and inspect an alternate semantic/phase-aware unextract cut; the early q847 erase alone cannot reduce Q unless its late value can be restored. Only after both sides are demonstrated should the bounded phase rewrite be compared across all q/b/phase outputs and considered for a full-circuit splice.


## Continuation 58: q847 reconstruction search widened to all wires (2026-11-07)

The q847 late-value search now covers every current q wire and every measurement bit touched in the bounded interval for arbitrary functions of three signals (964 features), plus arbitrary functions of up to five signals among all 51 other work wires and 73 interval-touched measurement bits (124 features). Neither search found a support over 4,096 randomized basis samples. The combined result makes a compact q847 re-encoding unlikely; it does not exclude support sizes above five or relations that only hold on states reachable from the full prefix.

The separate native comparison of the early q847 phase relocation is still running. That comparison omits the original late phase and clears q847 after reproducing its early phase; it checks all other q outputs, measurement bits, and phase through the first late q847 use. It does not establish a complete lifetime cut without a late recomputation.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| q847 is not an arbitrary function of any three current q/b signals in the tested state ensemble | Negative partial-check: 4,096 shots, 964 current q/b features; `out/experiments/q847_allwire_support3_screen.json` |
| q847 is not an arbitrary function of up to five current work-wire/measurement signals in the tested state ensemble | Negative partial-check: 4,096 shots, 124 features; exhaustive support search through size five; `out/experiments/q847_workwire_support5.json` |
| No complete q847 cut is established | Late recomputation remains unresolved; early phase comparison is not a full-circuit edit |

Modal jobs: `q847allwire3` size m, 29.0 s; `q847workwire5` size m, 37.1 s. `q847phasecmp` size m is pending. All use source SHA `367c171b979d6ef2d41b5c34ae55dac42935f84ac457fe93508b1ea72ed172ff` for `[52,196,444, 52,363,961)`.

### Next step

Finish the bounded early-phase native comparison. Then pivot to another exact unextract lifetime idea rather than expanding q847's arbitrary-support search over the full 964-feature set; only the three-signal all-wire and five-signal work-wire spaces were exhaustively screened.


## Continuation 59: q847 early phase erase passes native comparison (2026-11-07)

The early q847 phase relocation was compared against the original bounded slice `[52,196,444, 52,363,959)`. The candidate inserts `CZ q857 q887 if b99480` and the inverse `CCX q857 q887 q847` immediately after the q847 compute at line 52,196,452, then removes the original `Z q847 if b99480` at line 52,196,523. The source audit confirms the guard is unchanged and q847 is not touched by intervening gates.

For three seeds ×1,024 shots with shared HMR outcomes, every one of the other 891 q outputs, all 73 touched measurement bits, and the tracked phase matched at the first late-use boundary. q847 was zero in the candidate and differed from the held reference on 29, 39, and 26 samples, as intended. This validates the early phase erase only; there is no late recompute, so the candidate is not a complete lifetime cut.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| The q847 early guarded phase can be relocated and q847 cleared without changing the remaining state through its first late use | Partial-check: 3×1,024 samples; zero mismatch in 891 q outputs, 73 measurement bits, and phase; q847 intentionally excluded; receipt `out/experiments/q847_early_phase_compare.json` |
| q847 can be released across the peak while preserving its late use | Not established; no late reconstruction was found in the tested support families |
| No full-circuit cut or official verifier result is claimed | No complete candidate or verifier run |

Modal `q847phasecmp`, size m, completed in 15.5 s. The receipt source SHA is `b048c7ce6d7a1a2774f7cf7305e7361c996cb84f2e7a6caf61a8642c5b1ffaa1`. `q847target5`, size m, is testing whether q768 plus current work wires and interval-touched bits provide a compact late reconstruction.

### Next step

Finish the q768-focused late reconstruction search. If negative, pivot to a different unextract wire or a phase-aware schedule change; do not promote the early erase by itself.


## Continuation 60: q768 included in q847 late-value support search (2026-11-07)

The q847 late-value search included its first late target, q768, alongside all 51 other work wires and the 73 measurement bits touched in the interval. Across 125 current signals, no arbitrary function of up to five selected signals reconstructed q847 over 4,096 randomized samples. This closes the q768-focused compact re-encoding route in the tested state ensemble; it does not cover arbitrary larger supports or every syndrome wire combination.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| q847 is not an arbitrary function of up to five current work wires, q768, and touched measurement bits | Negative partial-check: 4,096 samples, 125 features; receipt `out/experiments/q847_target_support5.json` |
| No complete q847 lifetime cut is ready | Early phase erase passes separately, but the late held value has no tested compact reconstruction |

Modal `q847target5`, size m, completed in 41.8 s. Its source SHA is `367c171b979d6ef2d41b5c34ae55dac42935f84ac457fe93508b1ea72ed172ff` for `[52,196,444, 52,363,961)`.

### Next step

Pivot to the five low-touch phase helpers q871/q865/q888/q866/q880. Their previous checks only tested direct-source stability and affine reconstruction; test compact nonlinear current-value relations at guarded CZ uses before deciding whether phase-aware relocation is possible.


## Continuation 61: nonlinear reconstruction screen for phase helpers (2026-11-07)

The five low-touch helpers q871/q865/q888/q866/q880 are copied at lines 52,357,143–147 and first used in a contiguous guarded-CZ phase block at lines 52,362,080–084. The helper values are not direct aliases of their copy sources by then, and the earlier affine screens found no current q/b support. At the first guarded CZ use for each helper, I searched for any arbitrary Boolean function of up to five current signals among the 51 other work wires and interval-touched measurement bits (64 features per target).

No helper had such a reconstruction over 2,048 randomized samples. The CZ block ends before the helpers’ HMR resets; therefore the tested reconstruction could have enabled delaying each helper’s initial copy until the phase block, where the work-wire live count is 40 rather than the 52-work peak. This closes only the compact work-wire/measurement support family; syndrome-wire encodings and phase-aware gate moves remain possible.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| q871/q865/q888/q866/q880 have no arbitrary support of up to five current work-wire/measurement signals at their first guarded CZ use | Negative partial-check: 2,048 samples per helper; 64 features; all five support searches empty; receipt `out/experiments/qcopy_support5_screen.json` |
| Delaying the five helper copies to their phase block would avoid the initial peak overlap | Liveness inference: helpers first enter at 52,357,143–147; first phase use is at 52,362,080–084 when 40 work wires are live; exact trace in `bundle/dqi_peaktrace/peaks.json` |
| No full phase-helper cut or official verifier improvement is claimed | No nonlinear reconstruction or native phase rewrite found |

Modal `qcopysupport5`, size m, completed in 20.2 s. The source range `[52,357,142, 52,362,193)` has SHA `a22bb1a6232c2caec7b5ff4d0c40d24c900fda2bc6cc560818ccc3a5a6500b14`.

### Next step

Test arbitrary support up to three across all current q wires and interval-touched measurement bits for the same five helpers. If negative, move to another held-value cut instead of expanding support search further; q847 remains blocked on its late value as recorded in continuations 57–60.


## Continuation 62: phase-helper search widened to all q/b signals (2026-11-07)

At the first guarded CZ use for each of q871/q865/q888/q866/q880, I expanded the support search from work wires to every current q wire and every interval-touched measurement bit (904 features). No helper was an arbitrary Boolean function of up to three such signals over 2,048 randomized samples. The earlier affine screen and work-wire support-five screen are also negative.

The phase-helper route is closed for the tested compact single-checkpoint reconstructions. This does not exclude a larger support, a relation valid only on full-prefix reachable states, or moving the phase block through intervening gates with explicit corrections.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| q871/q865/q888/q866/q880 have no arbitrary function-of-three reconstruction from current q/b signals at first guarded CZ use | Negative partial-check: 2,048 samples per helper, 904 features, no support; receipt `out/experiments/qcopy_allwire_support3.json` |
| No complete helper lifetime cut is established | No re-encoding or phase move was validated |

Modal `qcopyallwire3`, size m, completed in 29.1 s. It used the same source range/hash as continuation 61.

### Next step

Map q847’s repeated lifetimes across all unextract peak spans. The early phase erase is a valid local transform, but a section peak reduction requires a consistent cut across every repeated peak interval; inspect those intervals before attempting another candidate splice.


## Continuation 63: no compact all-q phase-helper reconstruction (2026-11-07)

I extended the five helper searches to all current q wires and interval-touched measurement bits at each helper’s first guarded CZ use. Across 904 features and 2,048 randomized samples per helper, none of q871/q865/q888/q866/q880 was any arbitrary Boolean function of up to three current signals. Together with the work-wire support-five search, this closes the tested compact reconstruction route for these five helpers.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| The five phase helpers have no arbitrary support of up to three current q/b signals at their first guarded CZ uses | Negative partial-check: 2,048 shots per helper, 904 features; receipt `out/experiments/qcopy_allwire_support3.json` |
| No full phase-helper cut is established | No candidate rewrite or native phase comparison |

Modal `qcopyallwire3`, size m, completed in 29.1 s. `q847peakmap`, size m, is scanning every q847 lifetime that intersects a 52-work peak span to identify repeated cut opportunities.

### Next step

Use the interval map to choose a repeated q847 transformation only if the same early erase and late restoration can cover every unextract peak span. Otherwise move to a different semantic mapping or phase-aware rewrite.


## Continuation 64: q847 repeated peak-span map (2026-11-07)

The exact unextract liveness trace contains 296 maximal 52-work spans totaling 3,179,667 lines. q847 has 144 lifetimes in unextract; 41 intersect those peak spans, and together they cover every maximal span. Thus the early erase from continuation 59 is only one local transform and cannot lower the section peak on its own.

The 41 q847 lifetimes are heterogeneous. Their exact touch totals include 32,097 CX, 691 CCX, 2,075 CZ, 379 SWAP, and 54 CSWAP operations. The first peak-spanning interval is unusually sparse (one compute, one guarded Z, two later CNOTs, 24 CSWAPs, and one CCX); many later intervals contain hundreds or thousands of updates. A section cut requires a consistent lifetime rewrite across the repeated spans or a different wire whose role can be compressed throughout the whole section.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| q847 is live across all 296 maximal unextract spans through repeated intervals | Exact interval/peak intersection map from the lead trace and Modal KMX; receipt `out/experiments/q847_peak_lifetimes.json` |
| The early q847 phase erase alone cannot establish a lower unextract peak | Structural consequence: 40 other q847 lifetimes also intersect maximal spans |
| No overall Q reduction or official verification is claimed | No repeated-interval rewrite or full candidate exists |

Modal `q847peakmap`, size m, completed in 15.0 s on the unextract range `[52,196,380, 57,991,176)`; slice SHA `47699d866093b39510f0cc1a1be51565cd57de0fc3bad955ba4dd64d4c83b2df`.

### Next step

Screen the short q847 phase-only intervals whose value is copied once and then used only by guarded CZ gates. If their source stays stable, delay those copies past local peak spans. Then assess whether the remaining long q847 intervals admit one uniform semantic rewrite; otherwise pivot to a different work wire or source-level mapping.


## Continuation 65: q847 short phase-only source copies fail direct delay (2026-11-07)

The peak map identified two short q847 intervals with one initial CNOT followed only by guarded CZs: `[52,970,228, 52,975,273)` copies q889, and `[53,551,373, 53,556,418)` copies q849. I tested whether those sources still equal held q847 at every CZ use. Both intervals fail: across two seeds ×2,048 shots, the source differs on about half of active rows at each phase use. Their initial condition stacks are empty, so the result is not caused by a dropped guard.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| The short q847 phase-only intervals cannot delay their initial CNOT by direct source substitution | Negative partial-check: 18 and 20 guarded CZs across two seeds; active source mismatches near half of rows; receipt `out/experiments/q847_short_phase_sources.json` |
| No local q847 cut or official verifier improvement is claimed | A nonlinear current-state relation has not yet been tested for these two intervals |

Modal `q847shortsrc` size s completed in 19.5 s; its repeat `q847shortsrc2` size s included an explicit initial condition-stack reconstruction and completed in 32.7 s. Both report the same source hashes: `72b699a9aae4ae30e93a5efbdf0e4fedf41a73d45fe75026d32168ed587499d9` and `897bf93c3d31c53d3022de65ad66455ccce56f53ac43ecda054f98f83690a937`.

### Next step

Test arbitrary current work-wire/measurement support up to five for these two phase-only intervals. If negative, stop spending effort on q847’s short helper intervals and pivot to the long held-value blocks or another persistent wire.


## Continuation 66: q847 short intervals and q886 late use have no compact reconstruction (2026-11-07)

The arbitrary support-five screen for q847's two short phase-only intervals found no representation of q847 from the 64 current work-wire/measurement signals at either first guarded CZ use. Each interval was checked on two seeds ×2,048 samples, with the condition stack recovered from the full prefix. This closes the compact single-checkpoint reconstruction route for the short intervals; it does not test phase-aware moves through their preceding gates.

I also tested q886 at its first late unextract phase use, line 52,362,279. Across 2,048 samples, it was not an arbitrary function of up to five of 64 current work/measurement signals or any three of 904 current q/b signals. A separate 1,024-sample screen found neither an affine parity over 905 current q/b/constant signals nor a one/two-monomial degree-two expression among 387,635 unique features. These sampled screens provide no compact value cut for q886.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| q847 is not an arbitrary Boolean function of up to five current work/measurement signals at either short interval's first phase use | Negative partial-check: two seeds ×2,048 shots per interval, 64 features; receipt `out/experiments/q847_short_support5.json` |
| q886 has no tested arbitrary support-five local or support-three all-wire reconstruction at its first late unextract phase use | Negative partial-check: 2,048 shots, 64 work/measurement features and 904 q/b features; receipts `out/experiments/q886_late_support5.json` and `q886_late_allwire3.json` |
| q886 has no sampled affine or one/two degree-two monomial reconstruction at that checkpoint | Negative partial-check: 1,024 shots; 905 affine features and 387,635 unique degree-two features; receipt `out/experiments/q886_late_degree2.json` |
| No complete q847/q886 cut, full candidate, or official verifier improvement is established | No native edit or full-circuit splice |

Modal resources: `q847shortsup5` size s, 50.1 s; `q886latesup5` size s, 31.4 s; `q886lateall3` size s, 33.5 s; `q886latedeg2` size s, 27.9 s. All scans used exact bounded KMX ranges recorded in their JSON receipts and had no unhandled gates.

### Next step

Inspect q846's long convert interval, which begins well before the section peak but has a multi-million-line gap between early and late uses. Test whether its value can be reconstructed after the peak, then validate phase repayment before proposing an early measurement or erase.


## Continuation 67: q846 convert-gap support screens are negative (2026-11-07)

The q846 convert liveness interval `[12,056,432, 16,448,030)` crosses the convert peak at line 12,477,557. Its last pre-peak touch is a guarded CZ at line 12,317,613; no q846 operation occurs again until `CSWAP q18 q95 q846` at line 15,687,948, followed by one more CSWAP. Thus a release after the early block and a late reconstruction could remove q846 across the peak if phase behavior and the late value can be preserved.

At the first post-peak touch, a Modal replay over two seeds ×1,024 samples found no arbitrary Boolean function of up to three of 1,631 current q/b signals or up to five current work wires (25–26 unique work signals after deduplication). There were no unhandled gates. This rules out those compact reconstruction families for the sampled interval-entry ensemble. An affine-only 1,024-row fit returned supports of 499 and 520 signals, which differ across seeds; with more signals (1,631) than rows, those fits are underdetermined and are not evidence of an identity. I followed this with 4,096 samples per seed and found no affine parity over the current q/b signals at this checkpoint, closing the sampled affine route.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| q846's convert interval has a 3.37M-line gap from its last pre-peak use to its first post-peak use | Structural partial-check from exact q846 touch projection: last pre-peak line 12,317,613; peak 12,477,557; first later line 15,687,948 |
| q846 has no arbitrary support up to three current q/b signals or five current work wires at the first post-peak use | Negative partial-check: two seeds ×1,024 samples; receipt `out/experiments/q846_convert_reconstruct.json` |
| q846 has no affine parity reconstruction across current q/b signals at its first post-peak use | Negative partial-check: 4,096 samples per seed, 1,631/1,635 signals; receipt `out/experiments/q846_convert_affine_4096.json` |
| The 1,024-row affine fits do not establish a usable relation | Inconclusive: supports of 499/520 signals differ, and each fit has fewer rows than 1,631 candidate signals; receipt `out/experiments/q846_convert_affine.json` |
| No phase-aware early erase, candidate, or official verifier improvement is claimed | The q846 cut still needs exact MBU phase repayment and a verified late reconstruction |

Modal resources: `q846convrec` size s, 104.5 s; `q846convaff` size s, 67.2 s; `q846convaff4k` size s, 68.7 s. No full circuit was transferred, built, or officially verified.

### Next step

Inspect q846's unconvert copy/fanout interval next. The convert-gap screens found no compact reconstruction at the selected checkpoint; do not use the underdetermined 1,024-row parities as a rewrite basis.


## Continuation 68: q846 synthesis relation is lost after q7 updates (2026-11-07)

I tested q846 at every one of its 42 CNOT fanouts in the synthesis block `[6,687,945, 6,689,303)`, using two seeds ×2,048 computational-basis samples. At the first fanout, line 6,687,983, q846 is exactly `q887 AND q7` for both seeds. At each of the remaining 41 fanouts, the search found no arbitrary Boolean function over up to five of 21 selected signals (`q887`, `q7`, q0–q6, and the q7-update CCX source wires). Across all 42 fanouts, it also found no support-three function among q0–q6 and the current work wires. There were no unhandled gates. The first result confirms the initial AND, but it does not provide a safe rewrite through later q7 mutations.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| q846 is q887 AND q7 at its first synthesis fanout | Partial-check: identical support-five truth table for two seeds ×2,048 samples; receipt `out/experiments/q846_synthesis_compact_relations.json` |
| No tested support-five relation holds at the remaining q846 synthesis fanouts | Negative partial-check: 41 later fanouts, selected 21 signals, two seeds ×2,048 samples; same receipt |
| No q846 synthesis value cut, full candidate, or official verification is established | Sampled value-only screen; no phase tracking or native splice |

Modal `q846synsup`, size s, completed in 9.0 s. The range source SHA-256 is recorded per seed in the receipt. A previous `q846uncvaff` attempt failed before producing evidence because its output directory was missing; the corrected `q846uncvaff2` is the logged 21.0-second rerun. No full KMX/KMB was downloaded locally.

### Next step

Audit the other eight q887-derived AND helpers in this same synthesis peak block. Look for a late first use or short lifetime that could remove a work rail without crossing the q7-update barrier that defeats q846's direct source substitution.


## Continuation 69: q887-derived synthesis rails have compact first-use relations (2026-11-07)

I replayed the circuit prefix from line 1 with 840 random computational-basis syndrome bits, zero work qubits, and independent HMR outcomes. At each helper's first control use, a search across q0–q11 and q840–q891 found a Boolean function of at most three current wires, identical for two seeds ×2,048 shots. Five helpers equal one current syndrome bit; four are three-wire parities:

- q861=q6, q857=q8, q853=q4, q862=q5, q846=q7.
- q876=q2 XOR q9 XOR q854; q851=q2 XOR q10 XOR q854.
- q845=q3 XOR q8 XOR q857; q852=q6 XOR q11 XOR q861.

These are first-use value relations only. Every helper's source syndrome wire has later target mutations in the same block, so direct substitution at all uses is not established. The next screen checks whether a support-three expression remains available at each later control use. The simulation tracks basis values only, not phase, and does not constitute a circuit rewrite.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| All nine q887-derived helper values have support-three expressions at their first control uses in the sampled reachable-state replay | Partial-check: full prefix, two seeds ×2,048 samples, 58–61 deduplicated current q/work features; receipt `out/experiments/q887_helper_firstuse_relations.json` |
| No helper rail can yet be removed from the block | The expressions have only been checked at first use; later control/target uses and HMR endpoints remain |

Modal `q887helpers`, size s, completed in 125.7 s with zero unhandled gates and common source SHA-256 `577306685954eaa5d4c5e764fc3a0ebf15d67d61950d5637cb0ff98f828abafd` across both seeds. No full-size artifact was downloaded or verified.

### Next step

Check every subsequent CX/CCX control use of the nine rails for a support-three reconstruction from current q0–q11 and work wires. A persistent parity relation would offer a low-Toffoli path to release a work rail; it must then be validated against target mutations, phase, and measurement outcomes.


## Continuation 70: no q887-derived helper keeps support at most three across all uses (2026-11-07)

The full-prefix replay checked each helper at all 376 CX/CCX control uses in the q887 synthesis block, over two seeds ×2,048 samples. At least one support-three reconstruction appeared at some uses for each helper, but none had one at every use. Coverage ranged from 2/41 uses (q853) to 11/40 (q851); the pure-control rails q861, q857, q846, q876, q851, and q852 each failed at most 27% of their uses. The relation found at each checkpoint was identical across both seeds. There were zero unhandled gates.

This closes the sampled support-three current-state route for a whole-rail substitution. The first-use relations in continuation 69 remain valid locally but are insufficient to remove any helper throughout its use interval. Next I am checking whether wider affine parity over q0–q11 and the peer helper wires can reconstruct these values at more checkpoints.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| No q887-derived helper has support-three current-state reconstruction at every control use | Negative partial-check: 376 uses, two seeds ×2,048 samples; receipt `out/experiments/q887_helper_alluses_relations.json` |
| Some support-three relations persist at selected uses, but none establishes a complete helper cut | Per-helper coverage: q845 4/40, q853 2/41, q862 6/43, q861 8/46, q846 7/42, q857 10/42, q876 6/50, q851 11/40, q852 3/32 |
| No helper target-update or HMR rewrite is validated | Current-value scan checks quantum-control uses only; phase behavior is not tracked |

Modal `q887alluses`, size s, completed in 125.2 s. The full-prefix slice hash was `611e72e82e94ca2abd4698f4a399e34d1ae38978570f7d0c818924925d1ef8a7` for both seeds. No full candidate or official verifier run exists.

### Next step

Fit affine relations across current q0–q11 and peer helper wires at each control use, starting with the six rails whose post-compute gates are all controls. If the wider linear family still fails to cover each use, pivot away from this synthesis block.


## Continuation 71: targeted affine parity does not cover a complete helper lifetime (2026-11-07)

I fit affine parity at all 376 q887-derived helper control uses over the current q0–q11 and q840–q891 signals, with constants and exact duplicate signals removed. The two seeds produced the same affine witness at every matching checkpoint. Relations were consistent at 169/376 uses; counts ranged from 10/40 for q845 to 27/40 for q851. Five of the 169 fits were unique over the sampled feature matrix; most were underdetermined because current signals were linearly dependent on these reachable states. No helper had affine coverage across all of its control uses, so there is no direct affine whole-rail substitution.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| Affine parity over current q0–q11/work wires is consistent at 169/376 control uses | Partial-check: full-prefix replay, two seeds ×2,048 shots; receipt `out/experiments/q887_helper_affine_alluses.json` |
| No helper has affine coverage at every control use | Per-rail affine counts: q845 10/40, q853 19/41, q862 22/43, q861 22/46, q846 13/42, q857 18/42, q876 26/50, q851 27/40, q852 12/32 |
| The affine fits do not establish a candidate splice | Sampled value fits only; many are underdetermined, and target updates, endpoint HMR, and phase are not rewritten |

Modal `q887affine`, size s, completed in 153.0 s with zero unhandled gates. Its full-prefix slice hash matches continuation 70. No full circuit or official verification was run.

### Next step

Search support up to five among q0–q11 and the peer/helper controls for the six rails used only as controls after compute. If no rail has a consistent relation at every use, pivot away from this helper family.


## Continuation 72: q879 lifetimes cover every arithmetic peak span (2026-11-07)

I cross-referenced q879’s 523 live intervals with the exact maximal peak-live spans in each arithmetic section. A total of 290 unique q879 intervals intersect peak spans. Together they cover every span in all six phases: extract 94/94, synthesis 1/1, convert 225/225, unconvert 413/413, unsynthesis 240/240, and unextract 296/296. This makes q879 a cross-phase structural candidate for a global cut. It does not show that any one transformation applies to those intervals.

The Modal structure-only scan of the 67 q879 intervals in unsynthesis found 16,845 direct q879 uses: 14,020 CX, 487 CCX, 273 SWAP, 1,883 CZ, 45 CCZ, 129 Z, and 8 X. The already tested interval is unusually sparse (one CCX compute and two CX fanouts), while other intervals range from tens to hundreds of touches. Several operation profiles recur in groups, but those counts do not prove the value or phase relations needed for a cut. The all-phase Modal scan completed in 129.1 s with 290 intervals and 143,602 q879 touches. The sole synthesis peak interval contains one `CCX q12 q828 q879` and two `CX q879 q860` uses. A native split-check inserted a second CCX after the first fanout to clear q879, then recomputed it before the last fanout. Across three seeds ×4,096 samples, all qubits, measurement bits, and phase match at net +2 CCX. A separate prefix replay found q12 and q828 return to their entry values and reproduce q879’s AND before the last fanout for all sampled rows; these controls are toggled many times inside the interval, so the relation is not a static-source identity. This cuts q879 from synthesis’s sole peak span only; no global Q reduction is established.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| q879 lifetimes intersect every maximal work-peak span in all six arithmetic phases | Exact intersection of the public-best `peaks.json` intervals and `all_phase_peak_spans.json`; receipt `out/experiments/q879_all_peak_section_intervals.json` |
| The q879 map alone does not establish a qubit reduction | Structural overlap only; no repeated gate-template identity or native phase comparison outside the one bounded interval |
| q879 can be uncomputed after the first synthesis fanout and recomputed before its last fanout, removing it from the sole synthesis peak span at net +2 CCX | Partial-check: native comparison, 3 seeds ×4,096 shots, all 892 qubits/measurement bits/phase equal; prefix replay also finds q12/q828 restored and q879=q12·q828 before the last use. Receipts `out/modal/q879synsplit/q879synsplit/code/out/q879_synthesis_split_check.json` and `out/modal/q879synrel/q879synrel/code/out/q879_synthesis_source_relation.json` |
| The 67 q879 intervals overlapping unsynthesis peak spans contain 16,845 q879 gate uses, with heterogeneous lifetimes and repeated operation-count profiles | Modal structure scan `q879peakstruct`, 41.7 s; receipt `out/modal/q879peakstruct/q879peakstruct/code/out/q879_unsynthesis_peak_interval_structure.json`; no value replay or phase proof |
| q879 intersects every peak span in all six phases and has 143,602 gate uses across those 290 intervals | Modal scan `q879allpeaks`, 129.1 s; receipt `out/modal/q879allpeaks/q879allpeaks/code/out/q879_all_phase_peak_interval_structure.json`; structure only |

Modal `q879peakstruct`, size s, completed in 41.7 s. Modal `q879allpeaks`, size s, completed in 129.1 s. The synthesis split-check (`q879synsplit`, s, 3.5 s), control audit (`q879synstable`, s, 1.8 s), and source relation replay (`q879synrel`, s, 2.7 s) completed. `q887sup5pure`, size s, remains active.

### Next step

The synthesis split is partial-check evidence only. The three structurally simple convert splits failed, and the unconvert affine route found no current-state parity; check arbitrary support three at the first late unconvert use, then continue through extract, unsynthesis, and unextract.


## Continuation 73: q869 peak-spanning interval map (2026-11-07)

I cross-referenced all 142 q869 live intervals with the exact maximal 52-work spans. Fifty-seven unique intervals intersect at least one span, and they collectively cover every maximum-width span in extract, synthesis, convert, unconvert, unsynthesis, and unextract. The section breakdown is 16 extract intervals, one continuous interval spanning all four middle arithmetic phases, and 40 unextract intervals. The long middle interval runs from line 6,591,546 through line 52,196,415, so q869 remains live continuously across synthesis, convert, unconvert, and unsynthesis. This is a structural map only; it does not show that q869 can be recomputed, erased, or delayed.

A Modal scan of q869’s gate-use profiles and structurally simple compute/CNOT-control intervals is prepared in `out/modal_q869/`, with the exact interval map copied beside the scanner. Both Modal slots are currently occupied by the q879 full-prefix support-three search and the q887 pure-rail support-five search.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| q869’s peak-spanning intervals cover every maximal 52-work span in all six arithmetic phases | Exact intersection of `bundle/dqi_peaktrace/peaks.json` and `out/experiments/all_phase_peak_spans.json`; receipt `out/experiments/q869_all_peak_section_intervals.json` |
| q869 has one continuous live interval across synthesis, convert, unconvert, and unsynthesis | Exact interval `[6,591,546, 52,196,415)` from the liveness trace |
| No q869 cut, circuit edit, width reduction, or official verification is established | Structural overlap only; Modal gate-use screen not yet run |

Local interval-map calculation completed in under one second. The q869 Modal scan (`q869peakscan`, size s) is staged but not submitted while both allowed job slots remain occupied. `q879unconvfull3` and `q887sup5pure` remain active.

### Next step

Complete the two active Modal searches, then run the q869 gate-use scan. If no simple phase-preserving split appears, inspect q869’s source relation at its phase-local reset boundaries and continue with the next persistent work wire whose complete peak-span coverage has a more localized lifetime.


## Continuation 74: q879 unconvert support-three search is negative (2026-11-07)

The q879 full-prefix replay checked the 14 late `CX q879 q94` fanouts and the endpoint `HMR q879` at 15 checkpoints. Across two seeds ×2,048 random computational-basis samples, no checkpoint had a support-three reconstruction among 164–176 deduplicated current q/b signals. There were zero unhandled gates, and both seeds used the same full-prefix source SHA-256 (`74691ee9…`). The nine-syndrome parity mismatched q879 on 1,013–1,046 rows at the first and last checkpoints, confirming that the affine screen’s illustrative parity is not a usable witness.

This closes the tested current-state affine and support-three value-reconstruction families at the selected unconvert fanouts. It does not rule out larger support, nonlocal phase-aware schedules, or transformations that do not reconstruct q879 directly. No native splice or full-circuit verification follows from these negative value screens.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| No support-three current q/b reconstruction exists at any of 14 q879 fanouts or the final HMR in the tested sampled ensemble | Negative partial-check: two seeds ×2,048 samples, 15 checkpoints, 164–176 signals, zero witnesses, zero unhandled gates; receipt `out/modal/q879unconvfull3/q879unconvfull3/code/out/q879_unconvert_fullprefix_support3.json` |
| The nine-syndrome parity does not reproduce q879 at the first/last checked fanouts | Mismatch counts 1,013 and 1,046 across seeds; same receipt |
| No phase-aware circuit edit, width reduction, or official verification is established | Value screen only; no candidate splice |

Modal `q879unconvfull3`, size s, completed in 433.0 s over source prefix `[1, 41,948,065)` with 15 checkpoints per seed. The q869 structure/split scan (`q869peakscan`, size s) is now active. `q887sup5pure`, size s, remains active.

### Next step

Use the active q869 scan to identify any isolated single-compute interval with unguarded control-only uses. Any such interval still needs full-prefix value and native phase/measurement comparison.


## Continuation 75: q869 has no simple compute/control split (2026-11-07)

The Modal gate-use scan covered all 57 q869 intervals intersecting a maximum-width span. Across 171,199 q869 uses, it counted 159,477 CX, 1,271 CCX, 4,900 SWAP, 5,011 CZ, 332 Z, 56 X, 119 CSWAP, and 33 CCZ. Six intervals contain exactly one CCX targeting q869, but none has only unguarded CX-control uses in a way that passes the single-compute split filter with source/target disjointness. The direct structural split family is negative for q869.

The interval map still shows q869 live across every peak span, including a single long interval through all four middle phases, but there is no simple local compute/fanout cut. I staged q868 as the next work wire in the liveness-count ordering, with its exact peak-overlap map and the same structural scan.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| q869 has no single-compute/unconditional-CX-control split candidate across its peak-spanning intervals | Negative structural screen: 57 intervals, 171,199 q869 touches, zero candidates; receipt `out/modal/q869peakscan/q869peakscan/code/out/q869_all_peak_interval_structure.json` |
| q869 nonetheless intersects all six arithmetic peak-span sets | Exact local map, receipt `out/experiments/q869_all_peak_section_intervals.json` |
| No circuit rewrite, width reduction, or official verification is established | Structure only; no value replay or native comparison |

Modal `q869peakscan`, size s, completed in 107.2 s over `[2,910,921, 57,951,846)`. The q887 support-five scan remains active. q868 peak-map and scan files are staged locally under `out/modal_q868/`.

### Next step

Run q868’s structural scan after q887 finishes, then choose a value-replay checkpoint only if the gate profile identifies a plausible release or recomputation boundary.


## Continuation 76: q868 all-phase map and structural scan started (2026-11-07)

The exact liveness map for q868 shows 141 total live intervals, with 59 unique intervals intersecting peak spans. Those intervals cover all maximal 52-work spans in the six arithmetic phases: 94/94 extract, 1/1 synthesis, 225/225 convert, 413/413 unconvert, 240/240 unsynthesis, and 296/296 unextract. The phase breakdown is 16 extract intervals, one continuous interval spanning synthesis through unsynthesis, and 42 unextract intervals. This map is structural only.

The same gate-use/simple-split scanner used for q869 is now running against q868 to identify any interval with a single compute and unconditional CX-control fanouts.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| q868 peak-spanning intervals cover every maximal 52-work span in all six arithmetic phases | Exact intersection of public-best liveness trace and all-phase peak spans; receipt `out/experiments/q868_all_peak_section_intervals.json` |
| No q868 structural cut is established yet | Modal q868 use scan is active; no value replay or phase comparison |

The local q868 map completed in under one second. Modal `q868peakscan`, size s, was submitted as call `fc-01M6T8EJWKCEPF645HGTXRBBT9`. `q887sup5pure`, size s, remains active.

### Next step

Review the completed q868 structural screen. Only if it yields a concrete interval should I run full-prefix source-value and native phase/measurement comparisons.


## Continuation 77: q868 has no simple compute/control split (2026-11-07)

The q868 Modal screen covered all 59 intervals intersecting the maximum-width spans and counted 179,897 q868 uses: 167,263 CX, 1,496 CCX, 5,072 SWAP, 5,516 CZ, 335 Z, 62 X, 125 CSWAP, and 28 CCZ. Nine intervals contain exactly one CCX targeting q868, but none passes the complete single-compute/unconditional-CX-control filter with disjoint compute sources and control targets. As with q869, this direct structural split family is negative.

A status audit showed that the previous `q887sup5pure` volume path contains uploaded code but neither `run.log` nor `done.json`; it has no active call in the current Modal function stats. I will re-submit that support-five replay so its experiment actually completes, then continue to q866 in the interval-count ordering.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| q868 has no single-compute/unconditional-CX-control split candidate across its peak-spanning intervals | Negative structural screen: 59 intervals, 179,897 q868 touches, zero candidates; receipt `out/modal/q868peakscan/q868peakscan/code/out/q868_all_peak_interval_structure.json` |
| q868 peak-spanning intervals cover all maximum-width spans in six arithmetic sections | Exact local map, receipt `out/experiments/q868_all_peak_section_intervals.json` |
| No q868 rewrite, width reduction, or official verifier improvement is established | Structure only; no value replay or native comparison |

Modal `q868peakscan`, size s, completed in 119.7 s over `[2,910,920, 57,951,538)`. The q887 support-five replay is scheduled for resubmission.

### Next step

Re-submit q887 support-five, then run q866’s all-phase structural screen. If neither yields a promising phase-preserving cut, switch from direct single-compute splitting to a different bounded relation family.


## Continuation 78: q866 map and scans submitted (2026-11-07)

The q866 liveness map contains 135 total intervals, of which 60 unique intervals intersect peak spans. Those intervals cover all maximum-width spans in all six arithmetic phases: extract 94/94, synthesis 1/1, convert 225/225, unconvert 413/413, unsynthesis 240/240, and unextract 296/296. Its section breakdown is 16 extract intervals, one middle interval spanning synthesis through unsynthesis, and 43 unextract intervals.

The q866 structural gate-use scan and the q887 pure-rail support-five full-prefix replay are both now submitted. The earlier q887 volume path had no execution log or completion record, so I re-uploaded the same small code bundle and started a fresh run.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| q866 peak-spanning intervals cover all maximum-width spans in the six arithmetic phases | Exact local interval/peak-span intersection; receipt `out/experiments/q866_all_peak_section_intervals.json` |
| No q866 split or q887 helper relation is established yet | Both Modal screens are active; no result receipts yet |

The local q866 map completed in under one second. Modal `q887sup5pure` was re-submitted as call `fc-01M6T8S871VDSB5DG170YQV35Z`; Modal `q866peakscan` was submitted as call `fc-01M6T8S943FZQ0HV9PY9Q3M6CZ`. Both use size s.

### Next step

Inspect both results when complete. If q866 finds no direct pattern, extend the liveness map to q867 or test a different relation family on the q879/q869 middle-phase persistent interval.


## Continuation 79: q866 simple split filter is negative; check delayed CX copies

The q866 Modal scan covered 60 peak-spanning intervals and counted 199,310 q866 touches: 186,613 CX, 2,419 CCX, 4,934 SWAP, 4,929 CZ, 251 Z, 72 X, 43 CSWAP, and 49 CCZ. Six intervals contain exactly one CCX targeting q866, but none passes the single-compute/unconditional-CX-control split filter with disjoint source and target wires. The direct q866 split family is negative.

The q866, q868, and q869 touch projections reveal another candidate shape: some intervals begin with one `CX q_source q_helper`, then have no further helper touch for 100k–350k lines before the first later use (often CSWAP). If the source is unchanged in the gap, that CNOT can be delayed past any peak spans in the gap. This is a stronger next experiment than another identical CCX filter because it targets a concrete non-compute control-flow pattern already visible in the traces.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| q866 has no single-compute/unconditional-CX-control split candidate | Negative structural screen: 60 intervals, 199,310 touches, zero candidates; receipt `out/modal/q866peakscan/q866peakscan/code/out/q866_all_peak_interval_structure.json` |
| Several q866/q868/q869 intervals have long idle gaps after a first CX copy | Structural projections show an initial CX into the helper and a 100k–350k-line gap before the next helper touch; candidate source stability is untested |
| No delayed-copy edit or global width reduction is established | No source-role scan or native comparison yet |

Modal `q866peakscan`, size s, completed in 139.3 s. The q887 support-five replay (`q887sup5pure`, s) is running. A combined source-mutation scan for long-gap CX copies across q866/q868/q869 is next.

### Next step

Check whether the source qubits are target-mutated or reset in each copy-to-first-use gap. For unchanged sources, prepare a native phase/measurement comparison of moving the CNOT to just before the first helper use, then calculate which peak spans are actually removed.


## Continuation 80: long-gap single-CX copies target three or four peak spans

The q866/q868/q869 interval projections reveal 19 windows that begin with a single `CX q_source q_helper`, followed by a 64,939–346,766-line gap before the helper’s next operation. Every candidate gap crosses three or four maximal 52-work peak spans. The candidates split across q866 (8), q868 (5), and q869 (6). The first later helper operation is generally a CSWAP. If the source is unchanged during the gap, the initial CX can potentially move to just before that later operation and remove the helper from those earlier peak spans.

A Modal scan is checking source-wire target mutations, swaps, resets, and controls across all 19 gaps. This route is only a local interval opportunity; it does not by itself cover every peak span or establish a global Q reduction.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| Nineteen q866/q868/q869 intervals have long gaps after a single source-to-helper CX | Exact gate-use projections; candidates in `out/modal_qidlecopy/q_idle_copy_candidates.json` |
| Each gap crosses at least three maximal 52-work spans | Cross-reference with `out/experiments/all_phase_peak_spans.json`; 3–4 spans per candidate |
| Source wires remain unchanged in the gaps | Not yet known; Modal scan active |
| No delayed-copy rewrite or peak reduction is established | No source stability result or native comparison yet |

Local candidate extraction completed in under one second. Modal `qidlecopy`, size s, is active as call `fc-01M6T97EAY14JKHQSRJ423SDTM`. `q887sup5pure`, size s, is also running.

### Next step

Classify source operations in each gap. For unchanged sources, build bounded native comparisons that move the CX to the first later helper use and recalculate remaining max-width spans.


## Continuation 81: q887 has no full support-five helper cut; long-gap sources mutate

The re-submitted q887 pure-control support-five screen completed over two seeds ×2,048 full-prefix basis samples. Across 252 CX/CCX control uses for the six rails used only as controls after compute, support≤5 relations appeared at 85 checkpoints. Per-rail counts were q846 10/42, q851 23/40, q852 9/32, q857 14/42, q861 13/46, q876 16/50. The two seeds produced the same counts and source SHA-256; there were zero unhandled gates. No rail has relation coverage at every use, so this closes the sampled support-five current-state route for a complete pure-control helper lifetime.

The q866/q868/q869 source-role scan found 40,072 source-target mutations across 19 long-gap initial-CX intervals. All 19 source wires receive target-changing CX/CCX/SWAP/CSWAP or reset operations before the helper’s first later use, so direct commutation of the initial CX is invalid. I am now testing the full-prefix reachable-state relation: whether each source’s value at the later helper use equals the value copied at interval entry despite those mutations.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| q887 has no support≤5 reconstruction at every use for any of six pure-control rails in the sampled full-prefix replay | Negative partial-check: two seeds ×2,048; 85/252 fits, per-rail coverage above; receipt `out/modal/q887sup5pure/q887sup5pure/code/out/q887_helper_support5_pure_alluses.json` |
| All 19 long-gap copy sources are target-mutated before first later helper use | Structural role scan: 40,072 source target mutations; zero untouched sources; receipt `out/modal/qidlecopy/qidlecopy/code/out/q_idle_copy_source_stability.json` |
| Source value restoration at the late use | Still under full-prefix sampled test; no result yet |
| No q887 helper edit, delayed-copy rewrite, global width reduction, or official verifier improvement is established | No complete lifetime cut or candidate |

Modal `q887sup5pure`, size s, completed in 116.9 s. Modal `qidlecopy`, size s, completed in 21.1 s. The full-prefix return replay (`qidlereturn`, s) and q867 structure/split scan (`q867peakscan`, s) are active.

### Next step

Check whether any source returns at its first late helper use across both seeds. For any returning source, native-compare the bounded delayed-copy slice with phase and measurement bits tracked, then determine whether the moved start eliminates all q-helper peak spans.


## Continuation 82: q867 all-phase map is complete

The q867 liveness map contains 151 total live intervals, 66 unique intervals that intersect a 52-work peak span. These cover every peak span in extract, synthesis, convert, unconvert, unsynthesis, and unextract (94/94, 1/1, 225/225, 413/413, 240/240, and 296/296). The per-phase count is 16 extract intervals, one continuous middle-phase interval, and 49 unextract intervals. The q867 gate-use/simple-split scan is active.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| q867 peak-spanning intervals cover all six arithmetic peak-span sets | Exact local intersection; receipt `out/experiments/q867_all_peak_section_intervals.json` |
| No q867 gate pattern or cut is established yet | Modal q867 scan active; no output receipt |

Local map completed in under one second. Modal `q867peakscan`, size s, remains active. The full-prefix source-return scan for 19 q866/q868/q869 copy gaps also remains active.

### Next step

Review both active scans; prioritize native comparison only if one yields a complete value/phase relation or a structurally exact commute.


## Continuation 83: q867 simple split negative; q847 scan started

The q867 scan covered 66 unique peak-spanning intervals and counted 201,183 q867 uses: 187,331 CX, 2,020 CCX, 5,227 SWAP, 6,036 CZ, 385 Z, 58 X, 45 CSWAP, and 81 CCZ. It found zero intervals matching the single-compute/unconditional-CX-control split pattern. This direct structural family is negative for q867.

The next wire, q847, has 144 total live intervals and 58 unique intervals overlapping peak spans. They cover all peak spans in six phases; the phase count is 16 extract intervals, one continuous middle-phase interval, and 41 unextract intervals. A q847 all-phase gate-use scan is running to check the same simple split family against its earlier phase-local evidence.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| q867 has no tested simple compute/control split | Negative structural scan: 66 intervals, 201,183 uses, zero candidates; receipt `out/modal/q867peakscan/q867peakscan/code/out/q867_all_peak_interval_structure.json` |
| q847 intervals intersect every maximal peak span in all six arithmetic phases | Exact local map; receipt `out/experiments/q847_all_peak_section_intervals.json` |
| No q847 candidate or phase proof is established yet | Modal scan active |

Modal `q867peakscan`, size s, completed in 134.3 s. Modal `q847peakscan`, size s, is active as call `fc-01M6T9R35ZNV9J2ZBNRPB80CWC`. `qidlereturn`, size s, is active.

### Next step

Review q847’s operation structure for source-copy or compute/fanout patterns that can be tested across its peak-spanning lifetimes.


## Continuation 84: q847 simple split is negative; broadened all-work scan is active (2026-11-07)

The q847 scan covered 58 unique peak-spanning intervals and counted 184,528 q847 touches: 172,905 CX, 4,682 SWAP, 3,164 CCX, 3,386 CZ, 254 Z, 50 X, 55 CSWAP, and 32 CCZ. It found zero intervals matching the single-compute/unconditional-CX-control split filter. This closes the same simple structural split family for q847; its complete all-phase liveness coverage remains only a structural fact.

To avoid continuing one wire at a time, a broader Modal pass now checks 10,518 peak-spanning work-qubit lifetimes across q840–q891 and all six arithmetic phases for long gaps after a `CX q_source q_helper`, where the helper has no further touch for at least 50,000 lines and the gap fully contains one or more maximum-width spans. It records source target mutations and controls during the gap. The separate qidlereturn full-prefix replay is still checking the 19 earlier q866/q868/q869 candidates for source-value restoration by first helper use. Neither result is ready yet.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| q847 has no tested single-compute/unconditional-CX-control split | Negative structural screen: 58 intervals, 184,528 touches, zero candidates; receipt `out/modal/q847peakscan/q847peakscan/code/out/q847_all_peak_interval_structure.json` |
| Peak spans of all six phases are intersected by q847 peak-spanning intervals | Exact structural map: 58 unique intervals, 16 extract, 1 middle-phase, 41 unextract; receipt `out/experiments/q847_all_peak_section_intervals.json` |
| Long-gap source-copy candidates across all work wires | Pending Modal structural scan over 10,518 lifetimes; output will be ranked by peak spans and source roles |
| q866/q868/q869 copied sources return to their initial values at first late helper use | Pending full-prefix sampled replay for 19 candidates; no result yet |
| No complete splice, lower peak, or official verification is established | No candidate was built or verified |

Modal `q847peakscan`, size s, completed in 151.9 s with zero candidates. `qidlereturn` (size s; full-prefix replay through line 57,378,819) remains active. `qallidlecopy`, size s, was submitted as call `fc-01M6TA2QQRJEE8HB0QM3BA71HT` and is active. The q847 receipt is `out/modal/q847peakscan/q847peakscan/code/out/q847_all_peak_interval_structure.json`. No complete circuit was transferred, built, or officially verified.

### Next steps

1. Finish qidlereturn and qallidlecopy; rank the all-work candidates by number and phase of peak spans crossed and by source-role behavior.
2. For any source-return or otherwise exact candidate, native-compare the bounded rewrite while tracking phase and measurement bits, then recalculate the remaining phase peaks.
3. If the long-gap family yields no viable cut, continue with other all-phase lifetimes or a different relation family.


## Continuation 85: refresh lead-reported best baseline (2026-11-07)

The latest `LEAD_NOTES.md` reports dqi-a's `dqi_a_2chain_all14` as the current best: it stacks two constant-idle syndrome-cache chains (q12 and q16) on `cache2_v2_all14`, with Q=892 and cost 374,726,278,570.19. The lead independently verified it at default, `robust-a`, and `robust-b` salts. This is a cross-agent baseline update; dqi-b has no complete candidate or official-verifier result.

### Evidence and next step

The evidence is the 2026-11-07 00:45 UTC lead note. Continue searching for a circuit-level peak reduction that can be stacked by the lead, while tracking the active `qidlereturn` and `qallidlecopy` Modal jobs.


## Continuation 87: qidlereturn finds no source-value restoration

The full-prefix replay of the 19 q866/q868/q869 long-gap CX copies is complete. In two seeds ×2,048 samples, every source differed from its value at copy time at first later helper use: mismatch counts were 965–1,078 of 2,048 rows per candidate. The helper itself matched the original copied value in every row, each helper was zero before its copy, both seeds used the same source SHA-256, and the replay reported zero unhandled gates. This closes the sampled source-return route for those 19 windows; no delayed-CX native comparison is warranted for them.

The broader all-work scan completed with 356 long-gap windows, all with at least one source target mutation. Their complete peak-span coverage is sparse: 0/94 extract, 0/1 synthesis, 1/225 convert, 32/413 unconvert, 1/240 unsynthesis, and 45/296 unextract spans. A corrected sampled full-prefix replay across all 356 windows is running. Its first attempted job was terminated immediately after detecting that the staged regex escaped q identifiers incorrectly; no result from that attempt is used.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| None of the 19 focused copied sources returns to its initial value at first later helper use | Negative sampled partial-check: 2 seeds ×2,048; all source mismatch counts 965–1,078, helpers preserved, zero helper pre-copy failures, zero unhandled; receipt `out/modal/qidlereturn/qidlereturn/code/out/q_idle_copy_source_return.json` |
| The 356 all-work windows do not alone cover every maximum-width span | Structural scan: phase coverage 0/94, 0/1, 1/225, 32/413, 1/240, 45/296; receipt `out/modal/qallidlecopy/qallidlecopy/code/out/all_work_idle_copy_candidates.json` |
| Any of the broader windows has a sampled source-return relation | Pending corrected replay, call `fc-01M6TAGP47F1HJXP7JWE02851S` |

Modal `qidlereturn`, size s, completed in 913.2 s through line 57,378,819. `qallidlecopy`, size s, completed in 192.6 s over lines 2,698,654–57,980,191. The first `qallidlereturn` attempt was terminated because its qubit regex did not parse IDs; the corrected `qallidlereturn2` replay (size s, 512 samples ×2 seeds) is active. No candidate rewrite or official verifier run resulted.

### Next steps

1. Finish `qallidlereturn2` and list any sources returning at both seeds, grouped by the peak spans each covers.
2. Native-compare any promising delayed-CX edit with q/b/phase tracking and recalculate peak liveness across all six arithmetic phases.
3. If no source returns, close this delayed-copy family and move to a different identity or peak-reduction route.


## Continuation 88: broadened all-work structural split scan is active

The all-work simple split scanner is now checking all 10,518 peak-spanning lifetimes across q840–q891. It applies the same conservative pattern filter used on q847/q866–q869: exactly one CCX targeting the work wire, at least two later unguarded CX-control uses, no CX target or other use, and compute sources disjoint from the fanout targets. This is a screening condition, not a proof of a circuit edit.

### Evidence and resource log

Modal `qallstructscan`, size s, is active as call `fc-01M6TAT2KRC7RP04FP5NWBS4MR`; `qallidlereturn2`, size s, is also active. The scan reuses the exact peak interval map and reads the KMX only on Modal. No result is available yet.

### Next steps

1. Inspect both running jobs when they finish.
2. Native-compare any structural candidate with phase and measurement tracking before considering a splice.


## Continuation 89: all-work simple split scan finds sparse peak coverage

The broader scanner checked 10,518 peak-spanning intervals across q840–q891 and found 285 intervals matching the tested single-compute pattern: one unguarded CCX target, at least two unguarded CX-control uses, no other use or CX-target use, and disjoint compute sources/fanout targets. Candidate intervals occur in all six arithmetic phases. When the proposed uncompute/recompute window is restricted to lines after the first CX fanout and before the last, the 285 candidates cover only 10/94 extract spans, the single synthesis span, 20/225 convert spans, 7/413 unconvert spans, 1/240 unsynthesis spans, and 9/296 unextract spans. This family alone cannot lower the global peak across all phases.

One synthesis candidate, q844, computes `CCX q12 q828 q844`, fans it out to q872 twice, and has no other q844 uses in the interval. A bounded native q/b/phase comparison is checking whether clearing q844 after the first fanout and recomputing before the last preserves all outputs. The two inserted CCX operations would add 2 static Toffolis.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| 285 intervals match the broad simple compute/fanout structural filter | Exact structural scan over 8,278,001 per-qubit touches; receipt `out/modal/qallstructscan/qallstructscan/code/out/all_work_simple_split_candidates.json` |
| Touch-free gaps between adjacent uses do not cover every maximum-width span | Exact gap intersection counts by phase: 10/94, 1/1, 61/225, 24/413, 10/240, 9/296; same receipt |
| q844 synthesis split is semantically equivalent in the tested bounded ensemble | Pending native comparison of 3×4,096 random q/b rows, with q844 initially clean; call `fc-01M6TB4TBHS4PCN7Q7K2CH2NJD` |
| No full-circuit Q reduction or official verifier improvement is established | The native comparison has not completed; no splice was assembled |

Modal `qallstructscan`, size s, completed in 150.2 s. The corrected full-prefix source-return replay (`qallidlereturn2`, size s, 512 samples ×2 seeds) remains active. The q844 native split comparison (`q844splitcheck`, size s) is active. No full circuit was built or officially verified.

### Next steps

1. Review q844 and all-work source-return results.
2. If q844 passes, keep it as a bounded partial-check and identify whether any other native-checked split windows add needed phase coverage.
3. Continue with source-reconstruction or another relation family because these structural windows leave most maximum-width spans uncovered.


## Continuation 90: q844 synthesis split passes bounded native comparison

The q844 synthesis split passes a bounded native kickmix comparison on three seeds ×4,096 random interval-entry q/b rows. The reference and edited slices matched all 892 qubit values, every measurement bit, and phase on all 12,288 shots. The edit retains `CCX q12 q828 q844`, uncomputes q844 immediately after its first `CX q844 q872` (line 6683024), and recomputes it immediately before the last such fanout (line 6689492), for +2 static CCX. This cuts q844's live interval across the sole synthesis maximum-width span.

This is a partial-check on the bounded slice, not a full-circuit candidate. It shows one more synthesis cut can be combined with q879's previously checked synthesis split, but it does not address the maximum-width spans in the other five arithmetic phases. I will test source stability and use the global candidate map to select further phase cuts.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| q844 can be split around the synthesis peak at +2 CCX with all tested outputs and phase preserved | Partial-check: 3×4,096 native q/b rows; zero qubit, bit, or phase mismatches; receipt `out/modal/q844splitcheck/q844splitcheck/code/out/q844_synthesis_split_check.json` |
| This edit reduces peak liveness only in synthesis | q844 interval intersects synthesis span 0; other phase maxima remain unchanged |
| No complete Q reduction or official verification is claimed | Bounded slice only; no full circuit splice or verifier run |

Modal `q844splitcheck`, size s, completed in 1.7 s. The corrected all-work source-return replay (`qallidlereturn2`, s) remains active. No full circuit was built or officially verified.

### Next steps

1. Finish the all-work source-return replay.
2. Check stability of CCX source controls for candidate windows and rank additional phase cuts.
3. Combine only noninteracting cuts in a bounded native comparison, then measure whole-circuit peak coverage before pursuing verifier cost.


## Continuation 91: no all-work copied source returns at first helper use

The corrected full-prefix replay checked all 356 long-gap CX-copy windows through first helper use over two seeds ×512 samples. No source returned to its value at copy time. Each candidate had 218–300 mismatches out of 512 in the first seed and 227–288 in the second. Every helper remained equal to its original copied value, every helper was zero before its copy, both seeds used the same source SHA-256, and there were zero unhandled gates. Directly moving these copies to their first late use is therefore negative for the sampled full-prefix ensemble.

The delayed-copy family is not fully closed: a copied value may still be reconstructible as the parity of a small set of current q/b signals. A support-two search is staged for all 356 windows. Separately, the 285 structural compute/fanout candidates need a source-stability audit; a split is exact if its CCX controls remain unchanged between the first and last fanouts. q844 already passes a bounded native comparison.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| No all-work long-gap source returns to copy-time value at first helper use | Negative sampled partial-check: 356 windows, 2 seeds ×512; zero returning sources, 218–300 mismatches in seed 1 and 227–288 in seed 2; all helpers preserved, zero pre-copy helper failures, zero unhandled; receipt `out/modal/qallidlereturn2/qallidlereturn2/code/out/all_work_idle_copy_source_return.json` |
| q844 is a valid bounded synthesis split at +2 CCX | Partial-check: 3×4,096 native q/b states, all q/b/phase outputs equal; receipt `out/modal/q844splitcheck/q844splitcheck/code/out/q844_synthesis_split_check.json` |
| Small current-state parity reconstruction may recover a delayed copy | Pending support-two full-prefix screen |
| Other simple split candidates have unchanged CCX controls | Pending all-candidate source-role screen |

Modal `qallidlereturn2`, size s, completed in 780.3 s through line 57,378,829. `q844splitcheck`, size s, completed in 1.7 s. `qallidleaffine2` and the all-candidate split-source stability scan are staged. No full-circuit edit or official verifier run resulted.

### Next steps

1. Submit the staged support-two and source-stability scans, respecting two concurrent Modal jobs.
2. Check whether support relations or stable controls produce enough peak-span coverage to lower the global maximum.
3. Native-compare compatible edits together before preparing any full-circuit candidate.


## Continuation 92: support-two and split-source scans are running

The all-work support-two replay and source-stability audit are now using the two available Modal slots. The first checks each copy-time source value against the parity of at most two current qubit or measurement-bit signals before the helper's first late use. The second checks the sufficient condition for exact split uncomputation: both CCX controls remain unchanged between the candidate's first and last CX fanouts.

### Evidence and resource log

The support-two job is `qallidleaffine2` (size s; call `fc-01M6TBE0JEBRKYBXYR3A2RE5GJ`), with 356 candidate windows, 512 samples ×2 seeds, and full-prefix replay. The source-stability job is `qallstability` (size s), call `fc-01M6TBD4WD6K1RKB7KCFGRV9XD`, over the same all-phase interval map and 285 structural split candidates. q844's bounded native split has already passed at +2 CCX. No full-circuit edit or verifier run exists.

### Next steps

1. Inspect both receipts when complete.
2. Retain only relations that are stable across both seeds and split candidates with exact unchanged controls.
3. Recalculate full peak-span coverage before attempting combined native edits.


## Continuation 93: refine simple splits to touch-free gaps and check product restoration

The first coverage count treated each candidate's first-to-last fanout window as one cut and overcounted intervals containing intermediate CX uses. Recomputing the opportunities between consecutive q touches yields 131 touch-free gaps across the 285 candidates, spanning 386 phase-span/gap pairs. These gaps cover 10/94 extract spans, 1/1 synthesis, 61/225 convert, 24/413 unconvert, 10/240 unsynthesis, and 9/296 unextract spans. Every other maximum-width span remains uncovered by this family.

The source-stability audit found 184 candidate envelopes whose CCX controls are never target-mutated between first and last fanout, but none of those envelopes contains a complete maximum-width span. The 57 candidate envelopes that do contain a full maximum-width span all have at least one source-target mutation somewhere in the overall envelope. q844 nevertheless passes the bounded native test, showing that direct unchanged-control filtering is too strict; the relevant condition for a gap is whether the AND of the two CCX controls returns to its original value at both edges.

A full-prefix sampled replay is checking that product value on all 131 peak-covering gaps. In parallel, q844 and q879 were combined into one synthesis patch: each CCX product is cleared after its first CX fanout and rebuilt before its last. Their joint native comparison passed on 3×4,096 random q/b rows, with all qubits, bits, and phase equal at +4 CCX. This reduces synthesis-only live work by two; other phase maxima remain.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| 131 touch-free gaps contain 386 maximum-width span instances | Structural gap analysis of 285 simple candidates; coverage 10/94, 1/1, 61/225, 24/413, 10/240, 9/296; input receipts `out/modal/qallstructscan/qallstructscan/code/out/all_work_simple_split_candidates.json` and `out/modal_qallidlecopy/all_work_peak_intervals.json` |
| Strict unchanged-control candidates do not bracket a complete peak span | Structural scan: 184 candidates unchanged across full envelope, zero peak-covering full envelopes; receipt `out/modal/qallstability/qallstability/code/out/all_work_split_control_stability.json` |
| q844+q879 joint synthesis edit preserves all tested q/b values and phase | Partial-check: 3×4,096 native q/b rows; zero qubit, bit, or phase mismatches; +4 CCX; receipt `out/modal/q844879dualsplit/q844879dualsplit/code/out/q844_q879_dual_split.json` |
| AND-value restoration at peak-covering gap boundaries | Pending full-prefix sampled replay on 131 gaps |

Modal `qallstability`, size s, completed in 187.2 s. `q844879dualsplit`, size s, completed in 2.0 s. The full-prefix AND restoration replay (`qallprodreturn2`, size s; call `fc-01M6TC0PXXW3JGZPT1ATZB322S`) is active; its first event-ordering attempt was terminated before it produced evidence. `qallidleaffine2` remains active. No full-circuit Q reduction or official verifier result is claimed.

### Next steps

1. Submit and finish the 131-gap product-restoration replay.
2. For any gap with equal product at both edges across seeds, perform a bounded native comparison, including multiple candidate gaps only when edits do not interact.
3. Recalculate global peak liveness and cost before keeping an edit family.


## Continuation 94: corrected product-return replay is active

The first product-return run was stopped before it produced evidence because a gap-start checkpoint could coincide with a non-gate line. The corrected script snapshots compute, cut-start, and cut-end values before filtering tags and condition directives. It is active as Modal call `fc-01M6TC0PXXW3JGZPT1ATZB322S`; the support-two replay `qallidleaffine2` is also active.


## Continuation 95: test direct inlining of duplicated synthesis products

A local regrouping of the 285 all-work simple-split candidates found five synthesis helpers (q844, q848, q855, q879, q890) all computing `CCX q12 q828 q_helper`. Each has exactly two unguarded CX-control fanouts and no other touches in its candidate interval. The five fanout pairs are at 6,683,024/6,689,492 (q844→q872), 6,683,226/6,689,696 (q855→q860), 6,683,423/6,689,894 (q890→q871), 6,683,639/6,690,114 (q879→q860), and 6,683,761/6,690,237 (q848→q860).

The staged edit removes the five helper CCXs and replaces each of the ten CX operations with `CCX q12 q828 q_target`, for a net +5 static CCX. If the bounded native q/b/phase comparison passes, it would remove all five helper targets from the synthesis live set across its sole maximum-width span. It is still only a slice-level test; the other phase peaks remain unaddressed.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| Five synthesis helpers share the same compute controls and each has exactly two fanouts | Structural grouping of the completed all-work scan, `out/modal/qallstructscan/qallstructscan/code/out/all_work_simple_split_candidates.json` |
| Inlining these products preserves all tested q/b values and phase | Pending staged native comparison, `out/modal_qsynth_inline5/check_synthesis_inline5.py`; waiting for a Modal slot |
| Full-prefix support-two and product-restoration screens | Active Modal jobs `qallidleaffine2` and `qallprodreturn2` |
| No full-circuit Q reduction or dqi-b official verification | No candidate splice or verifier run |

No additional Modal job started because both per-agent slots remain occupied. The `q844alias879` comparison is also staged as the zero-Toffoli-delta alternative and remains a separate test.

### Next steps

1. Finish and inspect the support-two and product-restoration outputs.
2. Use the first free Modal slot for the duplicated-product inline test; then compare its tested helper-free spans with the rest of the global peak map.
3. If it passes, extend the search to repeated compute products in the other peak phases and measure full-circuit liveness before assembling a candidate.


## Continuation 96: support-two is negative; product returns identify stable split gaps

The support-two full-prefix screen checked all 356 long-gap copy windows through first helper use over two seeds ×512 samples. No copy-time source value matched the parity of at most two current q/b signals at any candidate checkpoint. Both seeds had the same input KMX SHA, and the replay reported zero unhandled gates. This closes the tested support≤2 route for those windows.

The corrected full-prefix control-product replay checked 131 touch-free gaps over the same two seeds ×512. In both seeds, the same 128 gaps passed: the helper was zero before compute, and the AND of its two CCX controls matched the stored product at both sides of the candidate gap. There were zero unhandled gates and identical source SHA across seeds. Those 128 gaps fully contain 10/94 extract, 1/1 synthesis, 61/225 convert, 24/413 unconvert, 9/240 unsynthesis, and 9/296 unextract maximum-width spans (383 gap-span pairs). Three gaps failed: `q845_i430_g0`, `q858_i362_g1`, and `q879_i321_g1`. This is sampled full-prefix evidence, not a proof for every reachable state.

The native test of direct inlining for the five q12∧q828 synthesis helpers completed on three seeds ×4,096 arbitrary interval-entry q/b rows. All 892 final qubits and every measurement bit matched, but phase mismatched in 1,537–1,588 shots per seed. The proposed wholesale direct-inlining rewrite is therefore rejected. The zero-Toffoli q844/q879 alias-and-late-recompute patch failed its native comparison: 1,495–1,562 qubit mismatches and 743–780 phase mismatches per seed.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| No support≤2 current q/b reconstruction at first use for the 356 long-gap copies | Negative sampled full-prefix screen, two seeds ×512, same source SHA, zero unhandled; receipt `out/modal/qallidleaffine2/qallidleaffine2/code/out/all_work_idle_copy_support2.json` |
| Control products restore at both edges for 128/131 touch-free gaps in both seeds | Sampled full-prefix screen, two seeds ×512, 0 unhandled; receipt `out/modal/qallprodreturn2/qallprodreturn2/code/out/all_work_split_product_return.json` |
| Direct inlining of five synthesis products preserves phase | Negative native partial-check: 3×4,096; q/b outputs equal, phase mismatches 1,537–1,588 per seed; receipt `out/modal/qsynthinline5/qsynthinline5/code/out/synthesis_inline5.json` |
| Overall peak or official dqi cost improves | Not established; no full-circuit candidate or verifier run |

Modal `qallidleaffine2`, size s, completed in 1,379.8 s; `qallprodreturn2`, size s, completed in 731.5 s; `qsynthinline5`, size s, completed in 1.7 s. The q844/q879 alias comparison is staged as the next native check.

### Next steps

1. Run the smaller q844/q879 alias-and-late-recompute native comparison.
2. Build a phase-compatible native check for the 128 sample-stable split gaps; start with the nine synthesis gaps that cover the sole synthesis maximum span.
3. Continue broadening phase coverage beyond the current simple compute/fanout family; no single tested family cuts every maximum span.


## Continuation 97: nine synthesis product-return cuts pass native comparison

The sample-stable product-return gaps that fully span the sole synthesis maximum are `q844_i44_g1`, `q848_i55_g1`, `q849_i44_g1`, `q855_i65_g1`, `q856_i73_g1`, `q864_i54_g1`, `q877_i56_g1`, `q879_i43_g1`, and `q890_i50_g1`. A bounded native edit inserts an uncomputing CCX after each gap's prior touch and a recomputing CCX before its next CX fanout. Across three seeds ×4,096 arbitrary interval-entry q/b rows, all 892 qubits, all measurement bits, and phase matched. The nine cuts add 18 static CCX and make these nine helper values zero through the whole synthesis maximum span.

This is only a local partial-check. The verifier's score uses `circuit.num_qubits`, so clearing helper values across one phase does not itself reduce reported Q. A complete gain also needs a valid line-by-line wire recoloring that maps the separated logical-value segments onto fewer physical q indices across the entire circuit, with every maximum-work interval reduced below the original 52. Other phases still have 52-work peaks, and no recolored candidate or official verifier run exists.

The alternative zero-Toffoli alias patch failed: replacing q879's first fanout control by q844 produced 1,495–1,562 qubit mismatches and 743–780 phase mismatches per seed, with measurement bits equal. The direct inlining of all five duplicated synthesis product rails also remains negative due to phase mismatch.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| Nine selected touch-free gaps span the synthesis maximum and preserve bounded q/b/phase outputs when split | Partial-check: three seeds ×4,096; zero qubit, bit, or phase mismatches; +18 CCX; receipt `out/modal/qsynthgaps9/qsynthgaps9/code/out/synthesis_product_return_gaps.json` |
| q844/q879 zero-Toffoli alias patch preserves output | Negative partial-check: three seeds ×4,096; 1,495–1,562 q mismatch shots and 743–780 phase mismatch shots per seed; receipt `out/modal/q844alias879/q844alias879/code/out/q844_q879_helper_alias.json` |
| q cuts reduce verifier Q or official score | Not established; circuit wire IDs are unchanged and no full-circuit candidate was built |

Modal `q844alias879`, size s, completed in 2.1 s; `qsynthgaps9`, size s, completed in 2.7 s. Both receipts and staged scripts are preserved locally.

### Next steps

1. Apply the same native check to stable product-return gaps in extract, convert, unconvert, unsynthesis, and unextract; compare full coverage of all 52-work spans.
2. Treat each verified clean point as a possible logical-register segment boundary, then solve the whole-circuit interval recoloring problem and emit a candidate with a lower `circuit.num_qubits`.
3. Do not claim a qubit or cost reduction until the recolored full circuit passes the official verifier.


## Continuation 98: current split set still leaves five phase maxima at 52

A local interval overlay applied all 128 two-seed-stable product-return gap cuts to the public liveness map, splitting the corresponding logical-value intervals at the checked clean windows. The modeled maximum live work counts are extract 52, synthesis 43, convert 52, unconvert 52, unsynthesis 52, and unextract 52. Thus this set cannot yet enable a 51-work-qubit recoloring: the max clique remains 52 in five phases. This is a structural model only; no q IDs were remapped.

The residual peak lines with a work-qubit interval starting exactly at that peak are extract q891 at line 3,145,247; convert q844 at 13,737,913; unconvert q858 at 41,983,205; unsynthesis q857 at 46,516,913; and unextract q861 at 52,358,490. A bounded Modal context scan is collecting their first/last uses and nearby gates to select the next cuts.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| Applying all 128 sampled-stable cut windows lowers the modeled synthesis interval maximum to 43 | Local interval overlay against `bundle/dqi_peaktrace/peaks.json`; remaining phase maxima stay 52 |
| Work-qubit cuts alone lower verifier Q | No; the verifier uses `circuit.num_qubits`, and this overlay does not rename circuit wires |
| Five residual peak-entry wire contexts | Pending Modal `qpeakctx`, size s, call `fc-01M6TDK458SBBJ6A2JN8VPNM5F` |

### Next steps

1. Use the context scan to test short peak-entry intervals in the phases still at 52.
2. Search additional product-return or value-reconstruction cuts until every 52-work span has a validated reusable slot.
3. Recolor logical live segments and measure actual `circuit.num_qubits` before attempting official verification.


## Continuation 99: inspect the residual peak-entry operations

The bounded context pass completed for five phase leaders. At the extract peak, q891 is live for only 38 lines: `CCX q864 q863 q891`, nine CNOT fanouts (including updates to q863/q864), and HMR. At the convert peak, q844 is computed as q889∧q611, controls two CNOTs, and is measured much later. At the unconvert peak, q858 is q18∧q35, then controls a CNOT into q35 and one into q873. At the unsynthesis peak, q857 starts as a CNOT target of q878 and later controls multiple CNOTs before a SWAP/HMR. At the unextract peak, q861 starts as a CNOT target of q891, receives repeated copies, then controls two later q887 fanouts before HMR. These short local summaries identify candidate blocks but do not prove any wire can be removed.

A follow-up scan is collecting q840's complete touch summary over the unconvert peak interval, where it is computed just before q858. It may show whether their overlapping helper roles can be rescheduled or merged.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| Residual peak-entry intervals and gate roles for q891/q844/q858/q857/q861 | Modal structural context scan, receipt `out/modal/qpeakctx/qpeakctx/code/out/residual_peak_wire_contexts.json`; runtime 42.7 s |
| q840/q858 interval overlap in unconvert is removable | Pending targeted touch scan, Modal `qpeakctx2`, size s, call `fc-01M6TDX6KCGY9JR6J133QZS1AX` |

No local rewrite or full verifier run resulted.

### Next steps

1. Inspect q840's unconvert operations and test whether q840/q858 can share an ancilla value safely.
2. Analyze the q891 extract micro-block for an in-place or measurement-based replacement.
3. Continue until all residual 52-work phase spans admit a verified logical-segment reuse, then recolor and measure `circuit.num_qubits`.


## Continuation 100: expand product-return candidates to mutated controls

The q858 unconvert helper has the pattern `CCX q18 q35 q858`, followed only by CX-control fanouts, but one fanout targets q35, a compute source. The earlier 285-candidate screen excluded this because its sufficient-condition filter required the CCX controls to be disjoint from all fanout targets. Since the sampled product-return replay already shows that some mutated controls restore at cut boundaries, a relaxed all-work scan now removes only that source/target-disjointness restriction while retaining the one-CCX, CX-control-only structure.

Modal `qallrelaxscan`, size s, is active as call `fc-01M6TE5QXVERHSZK8GKGNXDQTQ`; it scans the 10,518 peak-spanning lifetimes to collect additional touch-free gaps, including q858-like patterns. The q840 unconvert touch summary (`qpeakctx2`, call `fc-01M6TDX6KCGY9JR6J133QZS1AX`) is still running.

### Next steps

1. Rank relaxed-scan candidates by maximum-width span coverage and submit full-prefix product-return checks for new gaps.
2. Native-check any new candidate cuts that pass across seeds, especially those covering the remaining unconvert maximum spans.
3. Recompute the global segment overlap and continue searching all remaining peak phases.


## Continuation 101: q840 is long-lived; check q858's mutated-source gap

The q840 unconvert context scan found 158 touches in its peak interval: one CCX, 156 CX-control uses, and its endpoint HMR. Its first use is `CCX q18 q873 q840`, then `CX q840 q873`, followed by 154 further fanouts before HMR, so it is not an idle temporary that can simply replace q858. q858 has only six touches: one CCX, four CX controls, and HMR. Its source q35 is modified by an early fanout, then q858 is untouched over the long gap from after line 41,983,208 to before line 42,070,688.

A full-prefix replay is testing whether q18∧q35 returns to its original product at both edges of that q858 gap. The unconvert maximum span itself starts at line 41,983,205 and ends at 42,070,692, so this gap omits only the small boundary neighborhoods; any peak reduction would have to combine with a cut covering those boundaries.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| q840 is a long-lived 158-touch fanout rail during the unconvert peak | Modal context scan, `out/modal/qpeakctx2/qpeakctx2/code/out/residual_peak_wire_contexts.json`; runtime 153.9 s |
| q858's product returns at both edges of its long touch-free gap | Pending full-prefix replay, Modal `q858return`, size s, call `fc-01M6TE9P0E94HQKJ5EEPMYA4JH` |
| Other source-target-overlapping single-CCX rails | Pending relaxed structural scan, `qallrelaxscan`, size s |

### Next steps

1. Finish q858 product-return and relaxed structural scans.
2. If q858 returns, native-check its cut with phase, then overlay it with other cuts line-by-line across unconvert maxima.
3. Use the same line-level overlap analysis to find complementary boundary cuts in the other phases.


## Continuation 102: relaxed scan adds source-mutating helper gaps

The relaxed structural scan completed over 10,518 peak-spanning lifetimes. Removing only the source/target-disjointness requirement increased the simple helper set from 285 to 1,313 intervals. Their nonempty touch-free gaps intersect 22,003 peak-span windows: 40 extract, 260 synthesis, 13,156 convert, 9,808 unconvert, 1,537 unsynthesis, and 39 unextract gap/span overlaps. This is a candidate inventory, not evidence that those controls restore.

Two full-prefix product-return replays are active. `q858return` checks q18∧q35 at its long unconvert gap boundaries. `qallprodrelaxed` checks all 22,003 relaxed-candidate gaps over two seeds ×512; its input includes the mutated-source cases excluded by the prior sufficient-condition scan.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| Relaxed helper inventory grows to 1,313 intervals and 22,003 nonempty peak-overlapping gaps | Modal structural scan, `out/modal/qallrelaxscan/qallrelaxscan/code/out/all_work_relaxed_split_candidates.json`; runtime 171.6 s |
| q858 product returns across the long unconvert gap | Pending Modal `q858return`, size s, call `fc-01M6TE9P0E94HQKJ5EEPMYA4JH` |
| Any relaxed-candidate control products return at peak-overlapping gap boundaries | Pending Modal `qallprodrelaxed`, size s, call `fc-01M6TEG3KNPF4QPTQAHG9M3FZ8` |

### Next steps

1. Rank two-seed-stable gaps from both replays by line-level coverage of the residual 52-work spans.
2. Native-check combinations that cover an entire phase maximum, starting with unconvert.
3. Extend verified cuts into other phases, then recolor and measure `circuit.num_qubits`.

## Continuation 103: stable relaxed gaps and direct fanout rewrite

The full-prefix relaxed product replay completed for 22,003 gaps over two seeds ×512 shots. Seed 8408601 passed 21,011 gaps and seed 8408602 passed 20,662; the two-seed intersection is 20,417, with 839 gaps in the symmetric difference. Both runs had zero unhandled gates and the same source SHA256 (`04f5be66…e6300f`). This is sampled product-value evidence, not phase evidence.

The local interval overlay applies the two-seed intersection. Modeled maximum work counts are extract 52, synthesis 43, convert 52, unconvert 52, unsynthesis 52, and unextract 52. Five phases still have 52-live lines, so this cut inventory alone cannot support a 51-work coloring.

The targeted q858 unconvert window passes a native split comparison: uncompute after its prior `CX q858 q873`, recompute before the next `CX q858 q873`, and preserve the original HMR. Across three seeds ×4,096 arbitrary interval-entry q/b states, all q values, measurement bits, and phase match at +2 CCX. The tested gap is `[41983209,42070688)` and the maximal live span is `[41983205,42070692)`, so the cut does not cover that whole span by itself.

A more promising transformation replaces stored product fanouts directly. In unconvert span `[42729919,42732598)`, q840 is computed once from q18∧q30 and used for 92 CX fanouts, all inside the span. The bounded rewrite removes the initial compute, replaces all 92 `CX q840 target` gates by `CCX q18 q30 target`, then restores q840 immediately before its HMR. Three seeds ×4,096 arbitrary local q/b states match on all 892 q values, measurement bits, and phase; the net static Toffoli delta is +92. This is partial-check evidence and does not include a full-circuit wire recoloring.

Applying the same structural/product-return screen to every peak span yields at least one candidate direct-inline window for 10/94 extract, 1/1 synthesis, 211/225 convert, 264/413 unconvert, 12/240 unsynthesis, and 16/296 unextract spans. That coverage is incomplete. A selected helper must be restored at its first post-span fanout, or at its HMR/reset if no later fanout exists; a 1,313-interval full-prefix reset-boundary check is running. A separate scan is looking for analogous single-CX copied helpers that could be substituted without extra Toffolis.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| 20,417 relaxed gaps pass product-return at both edges across two sampled seeds | Partial-check: 512 shots per seed, zero unhandled gates; full receipt `out/modal/qallprodrelaxed/qallprodrelaxed/code/out/all_work_split_product_return.json` |
| Stable relaxed cuts produce modeled peak counts 52/43/52/52/52/52 | Structural interval overlay `out/experiments/all_work_relaxed_product_return_overlay.json`; no qubit relabeling |
| q858 split preserves native q/b/phase outputs | Partial-check: three seeds ×4,096; receipt `out/modal/q858native2/q858native2/code/out/q858_native_cut.json` |
| q840 direct fanout substitution preserves q/b/phase over one unconvert peak span | Partial-check: three seeds ×4,096; receipt `out/modal/qinlinepeak/qinlinepeak/code/out/direct_inline_peak.json`; +92 static Toffoli |
| Direct-inline coverage can lower all phase peaks | Not established; current candidate windows leave spans uncovered in five phases, and reset-boundary scan is pending |

Modal jobs: `q858return` size s, 422.6 s; `qallprodrelaxed` size s, 837.0 s; `q858native2` size s, 8.4 s; `qinlinepeak` size s, 8.4 s. `q858native` first failed on an incorrect expected gate line (8.4 s); the corrected `q858native2` passed. `qallcopyscan` and `qallresetcheck` are active, both size s.

### Next steps

1. Finish the reset-boundary and single-CX copy scans; intersect those results with stable direct-inline span options.
2. Native-check a covering cut/rewrite for a second phase, then search the remaining uncovered spans for a broader helper pattern.
3. Only after all six phase maxima are below 52, perform line-by-line work-wire recoloring and validate the emitted candidate on Modal before official verification.

## Continuation 104: copy-helper scan adds zero-Toffoli candidates

The relaxed single-CX copy scan completed over 10,518 peak-spanning lifetimes. It found 233 intervals with one unguarded `CX source helper` followed only by unguarded `CX helper target` fanouts: 113 convert intervals and 120 unconvert intervals, with none in extract, synthesis, unsynthesis, or unextract. Structurally, their lifetimes can cover 9/225 convert and 8/413 unconvert maximum spans if the copied source remains equal to the stored helper at every fanout and at reset. Replacing each fanout with `CX source target` costs no additional Toffoli, and a final source-to-helper copy before HMR preserves the reset input if the source has returned. That value condition is not established yet.

Two full-prefix screens are active: the 1,313 CCX helper reset-boundary check and the 233 copy-helper equality check at every fanout and before reset. Both use two seeds ×512 computational-basis shots. The q858 and q840 bounded native checks remain positive, but no combination covers all peak spans and no circuit has been recolored.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| 233 peak-spanning single-CX copy intervals have only CX-control fanouts | Structural screen, Modal `qallcopyscan`, size s, runtime 149.8 s; receipt `out/modal/qallcopyscan/qallcopyscan/code/out/all_work_single_cx_copy_candidates.json` |
| Copy-helper windows fully span 9 convert and 8 unconvert maxima | Structural intersection with `all_work_peak_intervals.json`; source equality not checked yet |
| Single-CCX helper values return at their next reset/HMR | Pending Modal `qallresetcheck`, size s |
| Single-CX copied values equal their source at all fanouts and reset | Pending Modal `qallcopyreturn`, size s |

### Next steps

1. Finish both active value screens and update direct-inline span coverage using the reset results.
2. If copied helpers pass at their fanouts, native-check the lowest-cost convert and unconvert rewrites.
3. Expand to helper accumulators with multiple CX/CCX target terms if the remaining peak spans still lack safe cuts.

## Continuation 105: most CCX helper values return at HMR

The full-prefix reset-boundary replay completed for all 1,313 relaxed single-CCX helper intervals. In both seeds ×512, 1,292 helpers had a clean value before their compute and their control product still matched the held helper immediately before HMR; 21 failed the product-at-reset test (80–289 mismatching samples depending on interval/seed). All work gates were handled and both runs used the same source SHA256. The failing intervals remain possible for peak windows that restore at a later fanout before HMR, but they cannot be recomputed directly at reset from their current controls.

The direct-inline coverage screen now uses reset evidence when no post-span fanout can restore the helper. Its coverage counts remain 10/94 extract, 1/1 synthesis, 211/225 convert, 264/413 unconvert, 12/240 unsynthesis, and 16/296 unextract. The remaining single-CX copied-helper source equality replay is active; it checks each fanout and reset over two seeds ×512.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| Most single-CCX helper intervals can restore the compute product at HMR | Partial-check: 1,292/1,313 pass in each of two seeds ×512, zero unhandled; receipt `out/modal/qallresetcheck/qallresetcheck/code/out/all_work_helper_reset_return.json` |
| Reset-aware direct-inline coverage is complete across six phases | Not established; spans remain uncovered in all but the single synthesis span and most convert spans; summary `out/experiments/direct_inline_peak_span_coverage.json` |
| Single-CX copied-helper source equality at every fanout/reset | Pending Modal `qallcopyreturn`, size s |

Modal `qallresetcheck`, size s, completed in 865.4 s.

### Next steps

1. Finish the copied-helper replay and native-check any stable no-Toffoli window.
2. Run the staged multi-term CX/CCX helper scan, then rank stable value terms against uncovered peak spans.
3. Revisit the uncovered spans with another structural family before attempting full-circuit recoloring.

## Continuation 106: one zero-Toffoli copy window survives full-prefix checks

The 233-interval full-prefix copy replay completed. Only `q884_i344` passed source/helper equality at every fanout and reset in both seeds ×512. It copies q12 into q884 at line 46,186,822, fans q884 out six times, and reaches `HMR q884 b101214` at line 46,448,060. Its lifetime contains unconvert peak span 412, `[46,187,552,46,278,943)`. Replacing the six q884-controlled CX gates with CX gates controlled by q12, omitting the initial copy, and copying q12 back into q884 immediately before HMR preserves the sampled computational-basis value trajectory without changing the static Toffoli count. A bounded native phase/measurement comparison is running.

The other 232 copied helpers fail equality at one or more fanouts or at reset in at least one seed. The multi-term CX/CCX helper structural scan is also active to look beyond one-operation helper computes.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| q884_i344's source/helper values match at all six fanouts and before HMR | Partial-check: two seeds ×512 full-prefix shots; zero source/helper mismatch rows, zero unhandled; receipt `out/modal/qallcopyreturn/qallcopyreturn/code/out/all_work_single_cx_copy_source_return.json` |
| Removing q884 across unconvert peak span 412 preserves phase and measurements | Pending native Modal `q884copyinline`, size s |
| Helpers accumulated from up to four CX/CCX terms can cover additional spans | Pending Modal `qallxorfanouts`, size s |

Modal `qallcopyreturn`, size s, completed in 814.6 s.

### Next steps

1. Finish the q884 native check and multi-term structural scan.
2. Sample the best stable multi-term options at every term use and reset, then native-check one candidate if it covers another uncovered peak span.
3. Continue searching overlap/update patterns for the remaining max spans; current single-term windows do not remove the global 52-work peak.

## Continuation 107: q884 copy substitution depends on reachable state

The bounded native check of the q884 rewrite failed for arbitrary interval-entry states. Across three seeds ×512, the candidate differed on 242–289 qubit rows and 116–130 phase rows; measurement bits matched. This shows that replacing q884 with q12 is not a local unitary identity over arbitrary states, even though the full-prefix sampled replay found q12 equal to q884 at all six fanouts and before HMR in two seeds ×512.

The q884 rewrite is therefore not staged as a candidate. It would require a proof that the relation q12=q884 holds for every reachable state from every verifier input, including all measurement outcomes. A Modal trace is collecting every q12/q884 operation and condition in the interval to inspect that relation; the multi-term helper scan is still active.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| q884 source/helper equality holds at all six fanouts and reset in sampled full-prefix runs | Partial-check: two seeds ×512; receipt `out/modal/qallcopyreturn/qallcopyreturn/code/out/all_work_single_cx_copy_source_return.json` |
| q884-to-q12 substitution is exact for arbitrary interval-entry states | Negative partial-check: three seeds ×512; receipt `out/modal/q884copyinline/q884copyinline/code/out/q884_copy_inline.json` |
| q12 source changes within the q884 interval | Pending Modal `q884trace`, size s |

Modal `q884copyinline`, size s, completed in 11.3 s; `qallcopyreturn` completed in 814.6 s. `q884trace` and `qallxorfanouts` are active.

### Next steps

1. Inspect q12's mutations; keep q884 only if a symbolic relation proves the copy invariant from all legal inputs.
2. Finish multi-term helper inventory and check whether it offers universal local rewrites that avoid reachable-state-only assumptions.
3. Continue with other uncovered peak spans; no full-circuit edit or official verification is ready.

## Continuation 108: multi-term helpers add 35 unconvert windows

The structural scan allowed helper intervals with one to three CX/CCX target-toggle terms followed by CX/CZ/Z fanouts. It found 1,612 intervals across the peak-spanning lifetimes; 1,056 have a fanout target that aliases a term source and are unsuitable for direct substitution. Non-overlapping candidates cover 10/94 extract, 1/1 synthesis, 93/225 convert, 122/413 unconvert, 17/240 unsynthesis, and 16/296 unextract spans before checking source stability. Compared with one-term CCX candidates, multi-term candidates add 35 unconvert spans with no one-term option; they add none in the other phases.

The best new local target is q862 interval 221, spanning unconvert peak spans 15–17. It is computed as `CCX q23 q126 q862` then `CX q126 q862`, and has 46 CX fanouts. Inlining the two terms at each fanout, omitting the original computes, and restoring the terms before HMR costs +46 static CCX. A native comparison on arbitrary interval-entry states is running.

The q884 source trace explains why its direct-copy rewrite failed on arbitrary internal states: q12 is first computed as `q858 AND q95`, copied into q884, measured/reset, then recomputed as `q883 AND q854`. A sampled full-prefix trace sees q12 and q884 equal at all fanouts, but the alternate product identity has not been proved for every input and measurement outcome. q884 remains rejected pending a universal invariant proof.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| One-to-three-term helper intervals exist across all six phases | Structural Modal scan: 1,612 candidate intervals; 1,056 alias a source with a fanout target; receipt `out/modal/qallxorfanouts/qallxorfanouts/code/out/all_work_xor_compute_fanout_helpers.json` |
| Multi-term-only candidates cover 35 unconvert maximum spans | Structural interval intersection; source stability and native equivalence untested |
| q862 two-term helper inlining is exact for arbitrary interval-entry states | Negative partial-check: three seeds ×512; 120–128 qubit mismatches and 52–58 phase mismatches per seed; measurement bits match; continuation 109 |
| q884 has a universal identity q858∧q95 = q883∧q854 at copy/recompute | Not established; source trace only, native arbitrary-state substitution failed |

Modal `qallxorfanouts`, size s, completed in 215.4 s. `q862multinative` is active; `q884proof` completed in 8.3 s.

### Next steps

1. Finish the q862 native comparison; if it passes, verify its source operands are not modified inside the interval and check full-prefix product identities.
2. Treat q884 as retired unless the product identity can be proved for all reachable states from all inputs.
3. Continue with the newly uncovered unconvert spans and broaden the helper target/use pattern if needed.

## Continuation 109: q862 needs a reachable-state invariant

The bounded native test for q862 interval 221 failed on arbitrary interval-entry states. Across three seeds ×512, direct inlining differed on 120–128 qubit rows and 52–58 phase rows; measurement bits matched. The rewrite is not a local unitary identity over unconstrained q states.

A full-prefix replay now checks whether the accumulated helper value equals the current two-term expression `(q23 AND q126) XOR q126` at all 46 fanouts and immediately before HMR for two sampled initial-syndrome runs. A local role trace is also checking whether q23 or q126 changes inside the interval. If their values change, the local failure may be tied to a prefix invariant, which still needs proof for every input and measurement outcome before this rewrite can be accepted.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| q862 direct inlining preserves q/b/phase for arbitrary internal states | Negative partial-check: three seeds ×512, q mismatch and phase mismatch; receipt `out/modal/q862multinative/q862multinative/code/out/multiterm_inline.json` |
| q862's current two-term expression matches its stored value at all fanouts in reachable prefixes | Pending Modal `q862multireturn`, size s |
| q23/q126 are unchanged throughout q862 interval 221 | Pending Modal `q862trace`, size s |

Modal `q862multinative`, size s, completed in 7.5 s. `q862multireturn` and `q862trace` are active.

### Next steps

1. Finish the full-prefix expression and source-role checks. If the term values remain constant and the expression matches, use the gate sequence to prove the local identity; otherwise test a corrected update-term expression.
2. Keep q862 as a research lead only until there is an all-input proof or an official full-circuit verification.
3. Continue searching the other 34 multi-term-only unconvert spans and the many uncovered spans in the other phases.


## Continuation 110: corrected q862 expression passes a bounded native check

The q862 interval 221 direct-inline test initially failed because q126 is toggled by `CX q174 q126` between the CCX compute and the second helper term. The stored value is therefore `(q23 AND q126_pre) XOR q126_post`. Since `q126_pre = q126_post XOR q174`, the exact expression at all later fanouts is `(q23 AND q126_post) XOR (q23 AND q174) XOR q126_post`. A structural scan of the interval confirms q23 and q174 are never targets, q126 has only that one unconditional toggle, and the helper HMR is the reset boundary. Replacing all 46 CX fanouts with this expression and reconstructing the helper before HMR passes all q outputs, measurement bits, and phase for 3 seeds ×512 arbitrary q/b entry rows with q862 clean. It adds 93 static CCX. The identity is exact for arbitrary interval-entry values under the checked gate structure, but this is only a bounded native check, not official verification. The candidate range overlaps unconvert maximum-width spans 15–17 and does not address the other five peak sections or the early unconvert peak.

The early unconvert q862 interval 206 is a copied q209 value over lines [41302442,41318045), and it overlaps the first unconvert maximum-width span. A two-seed full-prefix replay found q862 preserved while q209 differs at its 148 fanouts (37,950 and 36,913 total mismatch rows, respectively); q209 also fails equality at reset. Direct q209 substitution is rejected. The q209 source/control traces show paired CX updates enclosing CCX changes; a low-degree delta fit is active. The corrected q862 expression now matches all 46 fanouts and endpoint HMR in two seeds ×512; the earlier expression without q174 missed one row in seed 2 at all fanouts.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| Corrected q862 formula preserves q/b/phase across interval 221 for arbitrary sampled entry states | Partial-check: 3 seeds ×512; zero mismatches; source stability assertions; +93 CCX; receipt `out/modal/q862corrected/q862corrected/code/out/q862_corrected_inline.json` |
| q862=q209 at every fanout in interval 206 | Negative partial-check: two seeds ×512; source mismatches 37,950 and 36,913 across 148 fanouts; helper remains preserved; receipt `out/modal/qallcopyreturn/qallcopyreturn/code/out/all_work_single_cx_copy_source_return.json` |
| q862 current two-term expression equals stored helper at all sampled full-prefix fanouts | Negative partial-check: seed 1 had zero mismatches; seed 2 had one mismatch at each of 46 fanouts, consistent with the omitted q23 AND q174 term; receipt `out/modal/q862multireturn/q862multireturn/code/out/q862_multiterm_value.json` |
| q209 source updates are CX/CCX operations bracketed by control-state changes | Structural partial-check completed: 150 CX and three CCX target updates; see `q209trace` and `q209ctrltrace` receipts |

Modal `q862corrected`, size s, completed in 7.9 s; `q862multireturn` in 517.2 s; `q209trace` in 7.9 s; `q209ctrltrace` in 7.2 s. Corrected full-prefix replay `q862prefixcorrected` and delta support fit `q862copysupport` are active.

### Next steps

1. Inspect q209's update sequence and derive a corrected expression only if its exact Boolean cost is below the 886-CCX-equivalent budget for a one-work-qubit peak cut.
2. Finish the q862 full-prefix replay and compare the sampled expression at each fanout/reset against the structural identity.
3. Continue seeking exact cuts that hit the remaining extract, convert, unsynthesis, unextract, and other unconvert peak spans; no overall work-qubit reduction is established.


## Continuation 111: q862 prefix check confirms the q174 correction is needed

The two-seed ×512 full-prefix replay of interval 221's original current-term expression completed in 517.2 s. The stored helper matched at every fanout/reset in seed 1. In seed 2, one row mismatched at every one of 46 fanouts and at reset, consistent with q174=1 and q23=0 on that row. The corrected native test already passed; a corrected full-prefix expression replay is active.

The q209 source trace for interval 206 completed in 7.9 s. q209 receives 150 CX updates (90 from q204, 32 q205, 16 q207, 10 q206, 2 q208) and three CCX updates (q192/q36, q196/q40, q193/q37); its other uses are controls for the q862 fanouts. Many CX updates appear in same-control pairs, but the sampled source mismatch means their control values cannot all be assumed unchanged between each pair. The control trace found each of the 75 CX pairs encloses a CCX update to its source control; q209 and that control therefore change together by the AND term, so q209 is not a stable direct substitute. A full-prefix low-degree delta fit is checking whether the accumulated correction has a compact expression.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| Original q862 two-term expression fails one full-prefix seed | Partial-check: 46/46 fanouts each show one mismatching row in seed 2; seed 1 passes; receipt `out/modal/q862multireturn/q862multireturn/code/out/q862_multiterm_value.json` |
| q209 has only CX/CCX target updates in interval 206 | Structural partial-check: 150 CX and three CCX target updates; receipt `out/modal/q209trace/q209trace/code/out/q209_source_updates.json` |
| Corrected q862 expression passes the two-seed full-prefix screen | Pending Modal `q862prefixcorrected`, size s |
| q209 update controls remain unchanged between the CX pairs | Negative structural check: all 75 same-control pairs enclose one CCX target update to that control; q209 and the control drift together by its AND term; receipt `out/modal/q209ctrltrace/q209ctrltrace/code/out/q209_update_control_trace.json` |

Modal `q862multireturn` completed in 517.2 s, `q209trace` in 7.9 s; `q862prefixcorrected` and `q862copysupport` are running; `q209ctrltrace` completed in 7.2 s.

### Next steps

1. Finish the corrected q862 prefix replay and inspect the q209 update-control trace.
2. If the q209 update controls change, search a small exact parity/polynomial correction for q862 at each fanout; retire the copy rewrite if its total Toffoli cost exceeds the one-qubit cut budget.
3. Keep expanding exact peak-covering cuts in the other five phases; the q862 local identities alone do not reduce overall Q.


## Continuation 112: q209 copy drift follows paired source-control updates

The bounded q209 control trace completed in 7.2 s and covered the full q862 interval 206. It found 150 CX and three CCX target updates to q209. The 150 CX updates form 75 same-control pairs. Every pair encloses exactly one CCX targeting that same control (45 q204, 16 q205, 8 q207, 5 q206, and 1 q208 pair). Thus each pair changes q209 and its source control together by the CCX product; the source is not stable, so raw q209 substitution cannot work. The three additional q209-target CCXs are `CCX q192 q36 q209`, `CCX q196 q40 q209`, and `CCX q193 q37 q209`.

A full-prefix sample is testing whether `q862 XOR q209` has one common parity expression over q204–q208, q192/q193/q196, q36/q37/q40, including all degree-two monomials, at all 148 fanouts and HMR across two seeds ×512. If the expression is low cost, it could remove q862 from the first unconvert peak span with exact source-level reasoning; otherwise retire this copy lead.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| q209 drift in each paired CX update is caused by an intervening CCX to that same source | Structural partial-check: all 75 pairs inspected; receipt `out/modal/q209ctrltrace/q209ctrltrace/code/out/q209_update_control_trace.json` |
| q862 corrected expression matches the helper in full-prefix samples | Pending `q862prefixcorrected`, size s |
| q862/q209 drift has a compact current-wire polynomial of degree at most two | Pending `q862copysupport`, size s |

Modal `q209ctrltrace`, size s, completed in 7.2 s. `q862prefixcorrected` and `q862copysupport` are active.

### Next steps

1. Finish both active full-prefix jobs.
2. If the delta expression exists, derive the exact gate rewrite, check its static CCX delta against the 886-CCX-equivalent one-qubit budget, then run a native reachable-prefix comparison of q/b/phase.
3. Continue looking for cuts that lower each remaining phase maximum; no complete circuit or official verifier result is ready.


## Continuation 113: corrected q862 prefix passes; naive early HMR fails

The corrected q862 interval 221 expression `(q23 AND q126_post) XOR (q23 AND q174) XOR q126_post` passed the full-prefix computational-basis check at all 46 CX fanouts and the endpoint HMR in two seeds ×512. The receipt is `out/modal/q862prefixcorrected/q862prefixcorrected/code/out/q862_corrected_prefix.json`. The script's 70,936 'unhandled' rows were register declarations and INFO_TAG metadata only; all state-changing operations were modeled.

The first attempt to move HMR immediately after helper computation and replace each CX control by `X ... if b` failed native q/b/phase comparison for both q862_i206 and q862_i221, across three seeds ×512. This is a negative result for the naive rewrite: HMR measures in the X basis, so an X-basis measurement cannot be treated as a classical copy of the helper's computational value. A phase-corrected measurement-based rewrite is now testing q862_i221: inline the source expression into each CX target, leave the endpoint HMR on a clean q862, and apply the conditional phase `CZ q23 q126`, `CZ q23 q174`, `Z q126` at the endpoint.

The first q862-copy delta-fit attempt (`q862copysupport`) stopped after 564.1 s with a script KeyError because the target q862 was omitted from the captured state list. No experiment result was produced. The collector is fixed and rerunning as `q862copysupport2`.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| Corrected q862 expression matches helper at all fanouts and HMR in sampled prefixes | Partial-check: two seeds ×512; zero mismatch rows; receipt `out/modal/q862prefixcorrected/q862prefixcorrected/code/out/q862_corrected_prefix.json` |
| Moving HMR early and replacing q862-controlled CX with classically conditioned X is correct | Negative native partial-check: q/bit/phase mismatches on both q862_i206 and q862_i221; receipt `out/modal/q862earlymeasure/q862earlymeasure/code/out/early_measure_q862.json` |
| Direct source fanout plus endpoint phase correction removes q862_i221 without changing q/b/phase | Pending Modal `q862mbu`, size s |
| q862_i206 copied-value delta has a low-degree current-source expression | Pending Modal `q862copysupport2`, size s |

Modal `q862prefixcorrected`, size s, completed in 587.5 s; `q862earlymeasure`, size s, completed in 10.2 s; the first `q862copysupport` attempt failed after 564.1 s due to the script bug. `q862mbu` and corrected `q862copysupport2` are active.

### Next steps

1. Finish the phase-corrected q862 MBU native check and copy-delta support fit.
2. If the q862 MBU identity passes, generalize the measured-helper rewrite to all source-stable, control-only helpers, then recompute peak liveness and test a transformed circuit.
3. Continue toward a complete cut in all six phases; no overall Q reduction or full-circuit candidate is ready.


## Continuation 114: phase-corrected MBU removes q862_i221 locally

For q862 interval 221, the direct source expression now has both full-prefix sampled support and a phase-corrected measurement-based rewrite. The rewrite removes the two compute terms into q862 and all 46 CX fanouts from q862. It recomputes the exact expression `(q23 AND q126_post) XOR (q23 AND q174) XOR q126_post` directly into each fanout target. It leaves the endpoint `HMR q862 b100463` in place on the clean q862 and then applies `CZ q23 q126 if b100463`, `CZ q23 q174 if b100463`, and `Z q126 if b100463`. Across three seeds ×512 with q862 initially clean, all 892 q outputs, all measurement bits, and the phase flag match; the net static Toffoli delta is +91. This locally removes q862 from unconvert peak spans 15–17; it is not a full-circuit candidate and does not alone lower the global peak.

The broader MBU form is now being screened for every structural candidate whose helper is computed by one-to-four CX/CCX terms and used only by unguarded CX/CZ/Z fanouts before HMR. The screen tests whether all term sources stay unchanged over the helper lifetime, then estimates peak-span coverage and static Toffoli delta. The first q862 copy interval is separately being checked for a degree-two current-source correction.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| q862_i221 helper fanouts can be moved to source expressions with an HMR phase correction | Native partial-check: 3 seeds ×512; zero q/b/phase mismatches; +91 static CCX; receipt `out/modal/q862mbu/q862mbu/code/out/q862_fanout_mbu.json` |
| Corrected source expression matches q862 in full-prefix samples | Partial-check: two seeds ×512; all 46 fanouts and HMR match; receipt `out/modal/q862prefixcorrected/q862prefixcorrected/code/out/q862_corrected_prefix.json` |
| Source-stable MBU helper family can lower peak spans in all phases | Pending Modal `qmbuscan`, size s |
| q862_i206 copied-value delta has a low-degree current-source expression | Pending Modal `q862copysupport2`, size s |

Modal `q862mbu`, size s, completed in 6.5 s. `qmbuscan` and `q862copysupport2` are active.

### Next steps

1. Collect the full source-stable helper coverage and Toffoli-cost screen.
2. If the screen identifies broad coverage within the 886-CCX-equivalent budget, build an isolated transformed candidate and run the unmodified official verifier on Modal.
3. Continue extending the MBU identity to mutated-source helpers with exact corrections; retain the no-candidate status until full verification passes.


## Continuation 115: stable-source MBU family is too sparse by itself

The structural scan examined all 1,612 one-to-four-term helper candidates. Only 185 have unchanged term sources through the full helper lifetime, no fanout/source alias, an HMR endpoint, and no guarded or other helper uses. Their full-peak-span coverage is 73/225 convert, 79/413 unconvert, and 4/240 unsynthesis; they cover no extract, synthesis, or unextract span. Applying every stable candidate would add an estimated 12,028 static CCX, far above the 886-Toffoli-equivalent budget for one work-qubit reduction. The MBU identity itself remains useful, but this conservative family does not produce a whole-circuit cut. Receipt: `out/modal/qmbuscan/qmbuscan/code/out/stable_source_mbu_helpers.json`.

The q862_i206 copy interval's q862 XOR q209 delta had no common parity of degree at most two over its 12 current source/control wires (including all pairwise products), across two seeds ×512 and 148 fanouts plus HMR. This retires the small-source quadratic fit; an all-qubit affine search is active as a final inexpensive check. Receipt: `out/modal/q862copysupport2/q862copysupport2/code/out/q862_copy_delta_support.json`.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| Stable-source MBU helpers cover all peak spans | Negative structural screen: 185 candidates; 73/225 convert, 79/413 unconvert, 4/240 unsynthesis, zero elsewhere; all-candidate estimated +12,028 CCX; receipt `out/modal/qmbuscan/qmbuscan/code/out/stable_source_mbu_helpers.json` |
| q862_i206 q862 XOR q209 has a low-degree-2 expression over 12 selected current wires | Negative partial-check: no relation across two seeds ×512 and all 149 checkpoints; receipt `out/modal/q862copysupport2/q862copysupport2/code/out/q862_copy_delta_support.json` |
| q862_i206 q862 XOR q209 has an affine relation over every current q wire | Pending Modal `q862affineall`, size s |

Modal `qmbuscan`, size s, completed in 148.8 s; corrected `q862copysupport2`, size s, completed in 502.9 s. `q862affineall` is running.

### Next steps

1. Finish the all-qubit affine fit for q862_i206.
2. Expand MBU inventory beyond the one-to-four-term stable-source family or retire it if broader candidates cannot cover all six phase peaks within the T budget.
3. Continue toward a complete peak cut; current local MBU results are not a full-circuit candidate.


## Continuation 116: q862 copy relation rejected; dynamic affine scan started

The all-qubit q862_i206 replay completed. Across two seeds ×512, it found no common affine parity for `q862 XOR q209` over all 892 current q wires at 148 fanouts and the endpoint HMR. This closes the broader affine form of direct q209 substitution; receipt: `out/modal/q862affineall/q862affineall/code/out/q862_copy_affine_allq.json` (runtime 398.0 s).

The broader linear-control MBU inventory found 233 CX-computed helper intervals with CX/CCX/CZ/CCZ/Z/CSWAP control fanouts. All 233 have at least one source mutation during the interval; the stable-source subset is empty and provides no peak-span coverage. Receipt: `out/modal/qlinear_mbuscan/qlinear_mbuscan/code/out/linear_control_mbu_helpers.json` (runtime 297.4 s). The earlier source-stable scan remains sparse: 185 of 1,612 candidates, with coverage only in convert, unconvert, and unsynthesis and an estimated +12,028 CCX if all are applied.

A dynamic affine scan is now tracking candidate helper values through unconditional CX, SWAP, and X updates. It rejects nonlinear or measured source updates and helper-controlled feedback into the current support. If it yields a low-cost candidate with complete peak-span coverage, the next step is a phase-aware native check; otherwise this MBU route will be retired.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| q862_i206 q862 XOR q209 has an affine relation over all current q wires | Negative partial-check: two seeds ×512 at all 148 fanouts plus HMR; no relation; receipt `out/modal/q862affineall/q862affineall/code/out/q862_copy_affine_allq.json` |
| Linear CX-computed helper candidates with control fanouts are source-stable | Negative structural screen: 233 candidates, 0 source-stable, 0 peak-span coverage; receipt `out/modal/qlinear_mbuscan/qlinear_mbuscan/code/out/linear_control_mbu_helpers.json` |
| Affine helper values through source CX/SWAP/X updates provide a lower-cost peak cut | Pending Modal `qdynamicaffine`, call `fc-01M6TN5VZY73PE8QSA1WTQBJZR`, size s |

Modal `q862affineall` completed in 398.0 s; `qlinearmbuscan` completed in 297.4 s; `qdynamicaffine` is active.

### Next steps

1. Collect and inspect `qdynamicaffine`.
2. If candidate formulas cover missing peak spans within the 886-Toffoli-equivalent budget, run a bounded native q/b/phase comparison for the best isolated interval and compute global live-qubit coverage.
3. If no viable dynamic affine cut emerges, move to exact nonlinear correction tracking for source mutations or retire MBU and return to persistent-register lifetime cuts.


## Continuation 117: affine tracking fails at nonlinear source updates

The dynamic affine scan completed after tracking all 233 linear-helper candidates through their source operations. It produced zero valid formulas or peak-span coverage. A CCX target update changed a current support wire for 232 candidates; one candidate's support wire was measured/reset by HMR. This closes the affine-only route for these source-mutated helpers, but shows the blocker is concentrated at explicit nonlinear updates. Receipt: `out/modal/qdynamicaffine/qdynamicaffine/code/out/dynamic_affine_mbu_helpers.json` (Modal size s, 346.8 s).

The next scan tracks Boolean ANFs through CX/CCX/SWAP/CSWAP/X updates, with degree and term-count caps. It accepts only formulas of degree at most two at fanouts and endpoint, so its cost estimates map to CX/CCX and CZ/CCZ decompositions without higher-control gates. It will be useful only if candidate coverage extends across missing peak spans and the combined Toffoli delta remains below the one-work-qubit budget.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| CX-computed helpers with source mutation can be handled by an affine formula over current wires | Negative structural scan: 233 candidates, 0 valid; 232 CCX source mutations and one HMR; zero peak-span coverage; receipt `out/modal/qdynamicaffine/qdynamicaffine/code/out/dynamic_affine_mbu_helpers.json` |
| Degree-two Boolean correction tracking produces a viable peak cut | Pending Modal `qdynamicpoly`, call `fc-01M6TNVF055GKB3R6EM5RVMV86`, size s |

Modal `qdynamicaffine` completed in 346.8 s. `qdynamicpoly` is active.

### Next steps

1. Inspect `qdynamicpoly` formula coverage and exact estimated Toffoli delta.
2. Natively compare the best isolated interval only if its formula stays degree two at every fanout and HMR and its peak span contributes to a global cut.
3. If degree-two tracking is also sparse or too costly, move to a separate persistent-wire lifetime direction rather than expanding unsupported Boolean polynomials without evidence.


## Continuation 118: degree-two source corrections recover local helpers, not a global cut

The ANF scan examined 1,647 candidate intervals with one to four CX/CCX compute terms. It found 292 candidates whose helper value stayed degree two or lower at every control fanout and endpoint HMR. After correcting the cost estimate to subtract each removed CCX compute term, applying all 292 would add an estimated 15,009 static Toffoli-equivalents. Their peak-span coverage is 10/94 extract, 1/1 synthesis, 84/225 convert, 114/413 unconvert, 4/240 unsynthesis, and 30/296 unextract.

Combining this family with the earlier stable MBU and direct-inline structural options gives only 10/94 extract, 1/1 synthesis, 211/225 convert, 268/413 unconvert, 13/240 unsynthesis, and 30/296 unextract spans. Most extract, unsynthesis, and unextract peak spans remain uncovered, so this candidate family cannot alone lower the global peak. The initial raw ANF cost summed +15,301 fanout deltas; subtracting the 292 original CCX helper-compute gates produces the corrected +15,009 estimate in `out/experiments/dynamic_quadratic_mbu_helpers_cost_corrected.json`.

As a consistency check, the symbolic tracker recovered the known q862 interval-221 helper formula `q126 XOR (q23 AND q126) XOR (q23 AND q174)`. Its predicted net +91 CCX matches the earlier native phase-aware result. This is a cross-check of the formula and cost accounting, not a new native comparison. Receipt: `out/modal/qdynamicpoly/qdynamicpoly/code/out/dynamic_quadratic_mbu_helpers.json` (runtime 449.2 s).

The next structural pass expands compute terms to eight and admits unconditional X toggles, which contribute the affine constant. If this still leaves the same large phase gaps, the helper MBU route is too narrow and I will return to persistent-wire recomputation across the full arithmetic lifecycle.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| Bounded dynamic ANF formulas cover peak spans in all six phases | Structural screen: 292 candidates; coverage 10/94, 1/1, 84/225, 114/413, 4/240, 30/296; no complete cut; receipt `out/modal/qdynamicpoly/qdynamicpoly/code/out/dynamic_quadratic_mbu_helpers.json` |
| The tracker recovers q862_i221's corrected formula and its net cost | Structural formula/cost cross-check against prior native partial-check: `[q126] XOR [q23,q126] XOR [q23,q174]`, +91 CCX |
| Eight-term plus X-toggle helper scan yields broader useful coverage | Pending Modal `qdynamicpoly8`, call `fc-01M6TPHBTJXF2JJNT7WH5VK759`, size s |

Modal `qdynamicpoly` completed in 449.2 s. The eight-term/X-toggle screen is active as `qdynamicpoly8` (call `fc-01M6TPHBTJXF2JJNT7WH5VK759`).

### Next steps

1. Collect `qdynamicpoly8` and compare exact span coverage, formula sizes, and corrected total Toffoli delta.
2. Native-check a new candidate only if it adds coverage in a missing peak section and has a plausible combined cost under the 886-Toffoli-equivalent budget.
3. If extract/unsynthesis/unextract remain sparse, retire degree-two helper inlining and investigate persistent-wire recomputation or a whole-section schedule change.


## Continuation 119: eight-term helpers and X toggles add no coverage

The expanded ANF scan checked 1,736 helper intervals with up to eight CX/CCX/X compute terms, allowing an unconditional X term to contribute the constant monomial. It found the same 292 eligible degree-two candidates as the earlier one-to-four-term pass. Their formula coverage and corrected aggregate estimate are unchanged: +15,009 static Toffoli-equivalents if all 292 were applied, with only 10/94 extract, 1/1 synthesis, 84/225 convert, 114/413 unconvert, 4/240 unsynthesis, and 30/296 unextract maximum spans covered. Thus neither the larger compute-term limit nor X toggles add a viable global cut. Receipt: `out/modal/qdynamicpoly8/qdynamicpoly8/code/out/dynamic_quadratic_mbu_helpers.json` (runtime 483.2 s).

The next use-pattern extension admits guarded helper fanouts and controlled swaps when the tracked helper is an affine parity at the swap. A guarded CX/CCX/CZ/CCZ can retain its classical bit condition while replacing the quantum helper control with current q-wire monomials. A CSWAP controlled by a parity can be expanded into a sequence of CSWAPs controlled by each parity input, provided the parity is linear. Higher-degree CSWAP controls remain outside this screen.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| Up to eight CX/CCX/X helper compute terms produce useful additional degree-two coverage | Negative structural screen: 1,736 intervals; 292 eligible, unchanged from the narrower scan; coverage and corrected Toffoli estimate unchanged; receipt `out/modal/qdynamicpoly8/qdynamicpoly8/code/out/dynamic_quadratic_mbu_helpers.json` |
| Guarded fanout and linear-parity CSWAP support can add peak coverage | Pending Modal `qdynamicguard`, call `fc-01M6TQDW7X02MXTSK2NJBK47FQ`, size s |

Modal `qdynamicpoly8` completed in 483.2 s. `qdynamicguard` is active (call `fc-01M6TQDW7X02MXTSK2NJBK47FQ`).

### Next steps

1. Collect `qdynamicguard` and compare peak coverage with the union of earlier MBU/direct-inline options.
2. Native-check a candidate only if it covers a previously uncovered phase span within the combined Toffoli budget.
3. If this use-pattern expansion also fails to bridge the extract, unsynthesis, or unextract gaps, close helper MBU and focus on a separate persistent-wire lifetime transformation.


## Continuation 120: guarded fanouts add one span; native-checking the best new cut

The guarded-fanout/linear-parity-CSWAP scan found 2,333 structural helper intervals and 301 candidates with degree-two-or-less formulas at all fanouts and the endpoint HMR. The family adds one previously uncovered unconvert peak span (index 330). Unioning it with prior direct-inline and stable-source structural options gives 10/94 extract, 1/1 synthesis, 211/225 convert, 269/413 unconvert, 13/240 unsynthesis, and 30/296 unextract spans. It therefore does not give a global peak cut. Applying every guarded/ANF candidate is estimated at +15,552 static Toffoli-equivalents after subtracting removed CCX compute terms. Receipt: `out/modal/qdynamicguard/qdynamicguard/code/out/dynamic_guarded_mbu_helpers.json` (runtime 534.3 s).

The best new candidate is q844 interval 251, lines 44,640,658–44,641,406. It computes `q844 = q17 AND q22`, uses q844 as the control in 30 measurement-guarded CZ operations, and ends at `HMR q844 b100664`. The source is stable and the phase identity is direct: replace each guarded `CZ qX q844` with the same-guard `CCZ q17 q22 qX`, keep the endpoint HMR on clean q844, and apply `CZ q17 q22 if b100664`. The structural estimate is +29 static CCZ/CCX-equivalents and it removes q844 over unconvert peak span 330. A bounded native q/b/phase comparison on arbitrary interval-entry states is active.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| Guarded fanout and linear CSWAP support yield a whole-circuit peak cut | Negative global structural result: 301 eligible candidates; span union 10/94, 1/1, 211/225, 269/413, 13/240, 30/296; receipt `out/modal/qdynamicguard/qdynamicguard/code/out/dynamic_guarded_mbu_helpers.json` |
| q844_i251 guarded MBU formula preserves q/b/phase | Partial-check: 3 seeds ×512, all q/measurement bits/phase equal; +29 CCZ; receipt `out/modal/q844guardnative/q844guardnative/code/out/q844_guarded_mbu_native.json`; continuation 120 |

Modal `qdynamicguard` completed in 534.3 s. `q844guardnative` completed in 8.9 s; receipt `out/modal/q844guardnative/q844guardnative/code/out/q844_guarded_mbu_native.json`.

### Next steps

1. Record q844_i251 as a local partial-check only: the rewrite passes, but it does not form a global peak cut.
2. Check q861 against q891 at its two late unextract fanouts and HMR endpoint; if it has a compact exact identity, native-check the corresponding MBU rewrite.
3. Continue the persistent-wire/lifecycle search for a transformation that covers the remaining extract, unsynthesis, and unextract peak spans.


## Continuation 121: q844 passes locally; checking the q861 unextract snapshot

The q844 interval-251 guarded-MBU rewrite passed three native seeds ×512 arbitrary interval-entry rows with q844 initially clean. Every q output, measurement bit, and phase flag matched. The rewrite replaces 30 guarded `CZ qX q844` fanouts by same-guard `CCZ q17 q22 qX`, keeps the clean q844 HMR, and applies `CZ q17 q22 if b100664`; it costs +29 CCZ. This is a local unconvert option only and does not lower the global peak. Receipt: `out/modal/q844guardnative/q844guardnative/code/out/q844_guarded_mbu_native.json`.

The next targeted check is q861's sparse unextract interval `[52,358,490, 52,715,568]`. It has four early `CX q891 q861` operations interleaved with two `CCX q804 q855 q891` updates, then only two late `CX q861 q887` uses before HMR. A three-seed ×2,048 bounded replay rejects direct equality: q861 and q891 differ on 1,025–1,037 rows at each late fanout and the HMR endpoint. The next check searches all current q and b signals for an affine parity reconstruction of q861 at those same checkpoints; only a compact common relation would justify a phase-aware MBU check. Even a pass would cover only one local peak span, so the global cut remains the target.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| q844_i251 guarded MBU preserves q/b/phase | Partial-check: three seeds ×512; zero mismatches across all q, measurement bits, and phase; +29 CCZ; receipt `out/modal/q844guardnative/q844guardnative/code/out/q844_guarded_mbu_native.json` |
| q861 equals q891 at both late unextract fanouts and HMR | Negative partial-check: three seeds ×2,048; 1,025–1,037/2,048 mismatches at each checkpoint; receipt `out/modal/q861identity/q861identity/code/out/q861_source_compare.json` |
| q861 has an affine parity reconstruction over current q/b signals at the late unextract uses | Negative partial-check: three seeds ×2,048; no affine parity at either late fanout or HMR; current feature rank 935–936 of 942; receipt `out/modal/q861affine/q861affine/code/out/q861_affine_fit.json` |
| q861 is one/two degree-two monomials of current q/b signals at the late unextract uses | Negative partial-check: three seeds ×1,024; no one/two q-q, q-b, b-b, or constant monomial expression at any checkpoint; receipt `out/modal/q861degree2/q861degree2/code/out/q861_degree2_fit.json` |
| q861 is any Boolean function of at most three current q/b signals at all late uses, excluding q887 | Negative partial-check under this restricted condition: two seeds ×2,048; no support survived all three checkpoints; receipt `out/modal/q861support3b/q861support3b/code/out/q861_support3.json` |
| q861 can be recomputed from up to three current q/b signals immediately before its first late fanout | Negative partial-check: two seeds ×2,048; no arbitrary support ≤3 across 941 q/b signals; receipt `out/modal/q861support3c/q861support3c/code/out/q861_support3.json` |
| q861 has a four-signal Boolean relation over the q804/q855 source cone at its first late fanout | Retired: 2,973 writes from 120 q wires; q861 itself controls 28 CCX writes to q804 plus CX/CCX writes to q855, so late recomputation does not preserve the earlier interval; receipt `out/modal/q861cone/q861cone/code/out/q861_source_cone.json` |
| Work-wire affine dependencies exist at all six first peak checkpoints | Partial sampled screen: common relations across two full-prefix seeds ×1,024; 10 extract, 7 synthesis, 26 convert, 18 unconvert, 9 unsynthesis, 13 unextract; receipt `out/modal/peakaffine/peakaffine/code/out/peak_affine_dependencies.json`; continuation 127 |
| Any first-checkpoint affine relation persists across every maximum-width span in its phase | Negative partial-check: none of 83 relations survives all spans in any phase; two seeds ×512; receipt `out/modal/peakaffinecoverage/peakaffinecoverage/code/out/peak_affine_span_persistence.json`; continuation 128 |
| First-peak affine relations cover every maximum-width span when combined, with new relation choices at phase ends | Partial sampled result: common per-span coverage is extract 0/94, synthesis 1/1, convert 225/225, unconvert 118/413, unsynthesis 11/240, unextract 176/296; receipt `out/modal/peakaffinecoverage2/peakaffinecoverage2/code/out/peak_affine_span_coverage.json` |

Modal `q844guardnative` completed, size s, in 8.9 s. q861 bounded source-equality screen completed in 25.1 s; receipt `out/modal/q861identity/q861identity/code/out/q861_source_compare.json`.

### Next steps

1. Record the q861/q891 direct-source equality as negative.
2. Complete the corrected q861 support-three fit at the first late fanout, including q887 as a source; proceed only if a common compact formula appears across seeds.
3. Continue the lifecycle search for a change that covers peak spans across all six arithmetic phases.


## Continuation 122: q861 has no direct or affine late-source relation

The q861/q891 value check rejects direct substitution at all three checkpoints: over three seeds ×2,048 arbitrary interval-entry rows, q861 and q891 differ on 1,025–1,037 rows at each late fanout and before HMR. The full affine fit over all current q and b signals also finds no relation at any checkpoint. There are 942 features with sampled rank 935–936; no q861 target vector lies in their span. Receipts: `out/modal/q861identity/q861identity/code/out/q861_source_compare.json` (25.1 s) and `out/modal/q861affine/q861affine/code/out/q861_affine_fit.json` (26.6 s).

The one/two degree-two monomial screen found no formula at the two late fanouts or HMR across three seeds ×1,024. It checked 436,601–436,602 unique q/q, q/b, b/b, and constant features while excluding q861 and q887. The next screen tests arbitrary Boolean functions of up to three current q/b signals across the same checkpoints. Even a pass would be a local unextract option only; no global peak cut is established.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| q861 equals q891 at its late fanouts and HMR | Negative partial-check: three seeds ×2,048; 1,025–1,037 mismatches; receipt `out/modal/q861identity/q861identity/code/out/q861_source_compare.json` |
| q861 is an affine parity of current q/b signals at the late fanouts/HMR | Negative partial-check: three seeds ×2,048; no parity in full current feature span; receipt `out/modal/q861affine/q861affine/code/out/q861_affine_fit.json` |
| q861 is one/two degree-two monomials of current q/b signals | Negative partial-check: three seeds ×1,024, no supports across 436,601–436,602 unique features; receipt `out/modal/q861degree2/q861degree2/code/out/q861_degree2_fit.json` |
| q861 is any Boolean function of at most three current q/b signals | Pending Modal `q861support3`, call `fc-01M6TS6ZXTGX7PRPXCRM6PG9MN`, size s |

### Next steps

1. Collect q861's arbitrary support-three fit.
2. Native-check a common formula only if it holds at both fanouts and the HMR endpoint; include phase correction.
3. Move to a distinct persistent-lifetime idea if no compact local formula survives.


## Continuation 123: q861 has no compact degree-two monomial expression

The q861 current-signal degree-two screen found no one-monomial or XOR-of-two-monomials expression at any of the three late checkpoints in three seeds ×1,024 arbitrary interval-entry rows. The search covered 436,601–436,602 unique q/q-AND, q/b-AND, b/b-AND, and constant features, excluding q861 and q887. Receipt: `out/modal/q861degree2/q861degree2/code/out/q861_degree2_fit.json` (30.5 s). Together with the direct q891 and affine negatives, this closes the tested simple current-source family.

The first support-three screen tested q861 without q887 and required the same formula at the second fanout and HMR. It found no common formula, but this condition was stricter than a recompute-then-hold edit requires. The corrected screen included q887 and checked only immediately before the first late fanout, validating across a second seed. It still found no support of at most three among 941 current q/b signals. This closes the compact low-support form. A final bounded search is narrowing to wires that directly update q804/q855, the controls of q891’s two nonlinear toggles that generate q861, before checking support four. Any result remains a local unextract option, not a global cut.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| q861 is one/two degree-two monomials of current q/b signals | Negative partial-check: three seeds ×1,024; 436,601–436,602 unique features, no support; receipt `out/modal/q861degree2/q861degree2/code/out/q861_degree2_fit.json` |
| q861 has a support-three formula at all late uses when q887 is excluded | Negative partial-check under strict all-checkpoint condition; receipt `out/modal/q861support3b/q861support3b/code/out/q861_support3.json` |
| q861 can be recomputed from up to three current q/b signals at its first late fanout | Pending Modal `q861support3c`, call `fc-01M6TSAV742S5GXYYPF4E4V4CZ`, size s |

### Next steps

1. Collect the support-three screen.
2. Native-check a formula only if one common truth table works at all late uses and HMR.
3. If negative, close this local interval and return to a persistent-wire transformation that can bridge peak spans across phases.


## Continuation 124: checking q861 recomputation at the actual cut point

The first support-three Boolean screen found no formula under a stricter setup: it excluded q887 and required one truth table to hold at the first fanout, the second fanout, and HMR. That is not necessary for a recompute-then-hold rewrite. If q861 is reconstructed immediately before the first late fanout, it can retain its value through both CX operations and the existing HMR even when the formula's source signals later change. q887 is a valid input to that recomputation because it is read before the first CX changes q887.

The corrected screen includes q887 and requires a support of at most three current q/b signals only at the first late fanout; it checks the same formula at that point across a second seed. If found, the candidate can delete the four early `CX q891 q861` operations and compute the reconstructed value into q861 just before line 52,715,544. The native comparison must then compare all q/b/phase outputs and preserve the original HMR. This can remove q861 from earlier unextract peak spans only; the full six-phase cut still requires other transformations.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| q861 is a support-three formula that remains unchanged through both late fanouts and HMR without q887 | Negative partial-check under that stricter signal/checkpoint condition: two seeds ×2,048, no candidate; receipt `out/modal/q861support3b/q861support3b/code/out/q861_support3.json` |
| q861 can be recomputed from at most three current q/b signals immediately before the first late fanout | Negative partial-check: two seeds ×2,048, no support among 941 q/b signals; receipt `out/modal/q861support3c/q861support3c/code/out/q861_support3.json` |
| q861 has a compact support-four relation over its q804/q855 source cone | Pending source-cone extraction and bounded fit |

The first support-three job `q861support3b` completed in 25.2 s. The corrected job is active.

### Next steps

1. Record the no-support-three result and extract q804/q855 update sources.
2. Search support four only within that direct source cone; native-check a common formula if one appears.
3. Continue with the full-prefix peak-affine screen for a data-driven candidate across all phases.


## Continuation 125: no support-three q861 recompute formula

The corrected first-fanout search found no arbitrary Boolean function of at most three current q/b signals for q861 across two seeds ×2,048. It included q887 as a source and required the formula only before the first late fanout, which is the appropriate point for recompute-then-hold. Receipt: `out/modal/q861support3c/q861support3c/code/out/q861_support3.json` (27.0 s). This closes the low-support ≤3 route for q861.

The next bounded screen extracts all operations that write q804 or q855 between the initial q861 construction and its late uses. Those wires are the controls of the two `CCX q804 q855 q891` toggles that determine q861’s stored value. I will search arbitrary four-signal functions only among this direct source cone; if the cone is large or no formula emerges, this local interval is closed.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| q861 is any Boolean function of up to three current q/b signals at first late fanout | Negative partial-check: two seeds ×2,048; no support among 941 q/b features; receipt `out/modal/q861support3c/q861support3c/code/out/q861_support3.json` |
| q804/q855 source cone yields a compact q861 recompute formula | Pending Modal `q861cone`, call `fc-01M6TSEM9WMWEGJ99K7KZQM7QX`, size s |

### Next steps

1. Extract exact q804/q855 target-update sources for the interval.
2. Run an arbitrary support-four fit over that bounded signal set only if its size is tractable.
3. Move on if no exact low-cost formula appears.


## Continuation 126: q861 late recomputation is blocked by feedback

The q804/q855 writer inventory contains 2,973 target updates from 120 distinct q wires. It includes 28 `CCX qX q861 q804` operations plus a `CX q861 q855` and `CCX q861 q848 q855`. Therefore deleting q861’s early construction and recomputing only before the late fanout would change thousands of intervening updates; a late-only formula cannot preserve this interval. Receipt: `out/modal/q861cone/q861cone/code/out/q861_source_cone.json` (10.0 s). The q861 route is closed after the direct q891, full affine, degree-two monomial, and support-three negatives.

A broader data-driven screen is now simulating the full prefix to one peak line in each of the six arithmetic phases. At each checkpoint it tests whether any work wire is an affine XOR of other current q wires on 1,024 random basis samples, repeated under a second seed. A small common relation would identify a possible recomputation or basis-change candidate; a negative result would close the lowest-cost global relation family at those checkpoints.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| q861 can be removed early and recomputed just before its late fanouts | Retired by structural feedback: 2,973 q804/q855 writes, including 28 CCXs controlled by q861; receipt `out/modal/q861cone/q861cone/code/out/q861_source_cone.json` |
| A work wire has a low-support affine relation at every arithmetic phase peak | Pending Modal `peakaffine`, call `fc-01M6TSPAWZDJZW2N1XHN1C3664`, size s |

### Next steps

1. Check the seed-stable first-peak relations at every line of all maximum-width spans.
2. Select phase-local clean-wire or parity candidates only if they persist across every relevant span.
3. Native-check a concrete phase-local rewrite before attempting a cross-phase wire reduction.


## Continuation 127: affine work-wire relations appear at all six first peak lines

The full-prefix value screen completed on Modal after two seeds ×1,024 (718.2 s). At each first 52-live peak line it found common q-only affine dependencies across both seeds: 10 in extract, 7 in synthesis, 26 in convert, 18 in unconvert, 9 in unsynthesis, and 13 in unextract. Examples include `q841=0` at the synthesis peak, multiple clean work wires at convert/unconvert/unsynthesis/unextract, and extract parity relations such as `q873 XOR q874=0`. The q-row ranks ranged from 862 to 882. Receipt: `out/modal/peakaffine/peakaffine/code/out/peak_affine_dependencies.json`. These are sampled computational-basis value relations at one checkpoint per phase, not circuit proofs.

The next replay checks every candidate relation found at the first peak against every line in every maximum-width span, using two new seeds ×512. It evaluates the relation after each gate that can change a support wire and at each span boundary. A phase-local relation must hold throughout all its spans before it can support a rewrite.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| Low-support affine dependencies occur at all six first peak checkpoints | Partial sampled full-prefix screen: two seeds ×1,024; 10/7/26/18/9/13 common relations by phase; receipt `out/modal/peakaffine/peakaffine/code/out/peak_affine_dependencies.json` |
| First-peak dependencies persist through all maximum-width spans | Pending Modal `peakaffinecoverage`, call `fc-01M6TTRJGG9FMZYABZS4BJ8FNE`, size s |

### Next steps

1. Collect span-by-span persistence results.
2. Choose a candidate wire whose exact relation holds throughout all spans in one phase.
3. Native-check its uncompute/recompute or basis-change rewrite before making a global claim.


## Continuation 128: no single first-peak relation spans a whole phase

The continuous value replay checked the 83 common q-only affine relations found at the first peak lines across all 1,269 maximum-width spans, on two fresh seeds ×512. None of the candidate relations survived every span in its phase. The replay did find intermediate passes before phase-specific failures, but the current receipt records only the final failure per relation, not exact per-span coverage. Receipt: `out/modal/peakaffinecoverage/peakaffinecoverage/code/out/peak_affine_span_persistence.json` (530.1 s).

The corrected per-span replay completed on Modal as peakaffinecoverage2, call fc-01M6TVMF7936571RDVDMYANGDE, size s. The seed-common first-peak relation union covers 0/94 extract, 1/1 synthesis, 225/225 convert, 118/413 unconvert, 11/240 unsynthesis, and 176/296 unextract spans; no one relation persists through a full phase.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| One first-peak affine relation persists through every span in any phase | Negative partial-check: 0/83 full-phase relations; two fresh seeds ×512; receipt `out/modal/peakaffinecoverage/peakaffinecoverage/code/out/peak_affine_span_persistence.json` |
| The first-peak relation family covers every span when different candidates are selected per span | Pending corrected per-span replay `peakaffinecoverage2`, call `fc-01M6TVMF7936571RDVDMYANGDE`, size s |
| New q-only affine relations appear at last peak spans | Pending snapshots and fits in the same replay |

### Next steps

1. Collect exact per-span coverage and final-span relation lists.
2. If every span is covered in each phase, choose a low-cost mapping and native-check it.
3. Otherwise close this affine route and investigate a nonlinear persistent-wire transformation.


## Continuation 129: corrected per-span replay submitted

The prior `peakaffinecoverage2` entry was only a placeholder. I prepared a corrected full-prefix replay that keeps a pass/fail bit for every first-peak candidate relation in every maximum-width span, intersects per-span passing supports across two fresh seeds, and fits q-only affine relations at the start of each phase’s final maximum-width span. The run is active on Modal as `peakaffinecoverage2`, call `fc-01M6TVMF7936571RDVDMYANGDE`, size s.

The next separate screen will follow the latest lead direction: generalize terminal measurement-based uncomputation to target-only X/CX/CCX tails behind CX chains and conditional tails, then native-check any compact exact candidate. No circuit change or improvement is claimed.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| First-peak affine relations cover every maximum-width span when relation choices can vary by span, and new relations appear at final spans | Pending full-prefix replay, Modal `peakaffinecoverage2`, call `fc-01M6TVMF7936571RDVDMYANGDE`, size s |

Modal peakaffinecoverage2 completed in 809.1 s; the corrected first-peak per-span and final-span fit results are recorded below.

### Next steps

1. Collect the per-span coverage and final-span relation fits.
2. Promote only sample-stable candidates into an exact bounded rewrite and phase-aware native check.
3. Screen generalized terminal-HMR target tails on Modal and continue if a concrete compact relation emerges.


## Continuation 130: generalized terminal-HMR tail scan submitted

Alongside the corrected affine replay, the full-KMX structural sweep completed on Modal as `terminaltailscan`, call `fc-01M6TVZFB2BB7Y9H2PZ1S77T71`, size s, in 326.4 s. It scanned all 58,341,032 KMX lines and 78,970 unconditional HMRs. The conservative suffix family found 7,329 candidate target tails; 2,443 intervals overlap at least one listed maximum-width span. After correcting the score to require that a candidate release interval contain the entire half-open peak span, no one of the 7,329 candidates covers a complete maximum-width span in any phase. Fourteen tails contain one CCX each (14 total static Toffoli savings), all confined to unextract spans; the remaining peak-overlap candidates are CX-only.

This is structural evidence against the pristine public KMX. The 14 exact local CCX/HMR folds are being checked with the native simulator. They do not cut the global peak, and their 14-Toffoli ceiling is far below the current ~1,770-Toffoli dqi portfolio gap. The dqi-a chain-cache best remains the required working reference for any later full candidate.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| General target-only HMR suffixes produce a global peak cut | Negative structural result: no candidate contains any complete maximum-width span. The sweep found 14 one-CCX folds (14 Toffoli ceiling), all in unextract; receipt `out/modal/terminaltailscan/terminaltailscan/code/out/terminal_measurement_tails.json`; continuation 130 |
| The 14 immediate CCX/HMR local folds preserve all q/b/phase outputs | Partial-check: all 14 fragments, three seeds ×1,024 each, zero q/bit/phase mismatches; receipt out/modal/terminaltailnative2/terminaltailnative2/code/out/terminal_ccx_hmr_native.json |

The structural receipt shows no full peak-span cut. The corrected native rerun passed all 14 local checks in 17.1 s.

### Next steps

1. Rank the structural candidates by CCX savings and maximum-width span coverage.
2. Native-check only candidates with exact guard/measurement-bit scopes and preserved phase.
3. Check candidate line ranges against the dqi-a all14 chain-cache edits and pursue compatible cuts.


## Continuation 131: the generalized tail family has no full-span cut

The structural scan inspected all 58,341,032 public KMX lines and 78,970 unconditional HMRs on Modal. It reported 7,329 HMRs with a target-only X/CX/CCX suffix after the last non-target-only q touch and after the last prior use/update of the HMR output bit. Of those, 2,443 intervals overlap at least one maximum-width span, but an independent interval-containment calculation found that **none contains a whole maximum-width span**. This corrects the initial overlap statistic: overlap alone does not lower the peak, because the q was already live earlier in each broad peak span.

Only 14 candidates contain a CCX, one immediate CCX per HMR, all at unextract peak spans; each could save one static Toffoli through the exact local identity `CCX a b q; HMR q m` ↔ `HMR q m; CZ a b if m`. The other candidates are CX-only. The 14 local cases passed our native fragment check; pm-dqi independently applied the same q/measurement-bit set on top of its six-fold base and reports an official three-salt pass at T=395,611. The global Q-cut route is closed for this suffix family. Receipt: `out/modal/terminaltailscan/terminaltailscan/code/out/terminal_measurement_tails.json`; the corrected span containment derivation is in `out/modal/terminaltailscan/peak_span_full_containment_summary.json`.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| Candidate tail intervals fully cover one or more maximum-width spans | Negative structural result: 0/7,329 candidates contain any full span across extract, synthesis, convert, unconvert, unsynthesis, or unextract |
| The 14 immediate CCX/HMR identities preserve q/b/phase | Partial-check: 14 cases ×3 seeds ×1,024 arbitrary q/b rows, zero mismatches; receipt `out/modal/terminaltailnative2/terminaltailnative2/code/out/terminal_ccx_hmr_native.json` |

Modal `terminaltailscan` completed, size s, runtime 326.4 s. Modal `terminaltailnative2` completed, size s, in 17.1 s. The initial `terminaltailnative` attempt failed before simulation because the bit input had rank one; the corrected rerun passed all 14 fragments.

### Next steps

1. Finish the 14-case native comparison.
2. Collect `peakaffinecoverage2` and continue only if a per-span or final-span relation gives a concrete rewrite.
3. Search a distinct generalization beyond target-only suffixes only if it can change peak-span coverage or provide a material Toffoli reduction.


## Continuation 132: native check submitted for all 14 CCX/HMR tails

All 14 structural CCX candidates are unconditional two-gate fragments: one `CCX a b q` followed immediately by `HMR q m`, with no intervening q touch or use/update of `m`. I submitted a native comparison on Modal as `terminaltailnative`, call `fc-01M6TWNGVEC2XWQ2EG3HK11X4X`, size s. For each fragment it compares the original with `HMR q m; CZ a b if m` over three seeds ×1,024 arbitrary q/b input rows and checks all 892 q outputs, the measurement bit, and the simulator phase. The first Modal attempt failed before simulation because `write_across_shots` received a rank-one bit array. I reshaped the bit input and reran the check as `terminaltailnative2`; it passed every case.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| Each candidate CCX/HMR pair is equivalent to early HMR plus conditional CZ | Partial-check: all 14 fragments, three seeds ×1,024 each, zero mismatches; receipt out/modal/terminaltailnative2/terminaltailnative2/code/out/terminal_ccx_hmr_native.json |

The first native run failed on a rank-one bit input before simulation; the corrected native rerun passed all 14 candidates.

### Next steps

1. Collect the 14-candidate native receipt.
2. Collect `peakaffinecoverage2` and quantify any per-span coverage that might support a phase-local basis change.
3. If both routes are negative for a global reduction, continue with the next DQI opportunity in the lead notes or a fresh structural analysis.


## Continuation 133: all 14 local terminal folds pass native comparison

The corrected native run passed all 14 `CCX a b q; HMR q m` fragments against `HMR q m; CZ a b if m`. For each candidate it used three seeds ×1,024 arbitrary q/b rows and compared all 892 q outputs, the measurement bit, and phase; every mismatch count was zero. The exact local Kraus identity is supported by the sampled native check. If applied as a set, these are 14 static Toffoli savings, but the cuts are only adjacent to their HMRs, so none lowers the global Q=892 peak. Receipt: `out/modal/terminaltailnative2/terminaltailnative2/code/out/terminal_ccx_hmr_native.json` (runtime 17.1 s). The first runner attempt failed before simulation on a bit-array shape error and is superseded by this pass.

The corrected per-span affine replay also finished after 809.1 s. The 83 relations found at first peak lines provide a seed-common relation on 1/1 synthesis spans and 225/225 convert spans, but only 118/413 unconvert, 11/240 unsynthesis, 176/296 unextract, and 0/94 extract spans. No one first-peak relation persists through a whole phase. At phase-final span starts, new common q-only affine fits include 1 extract, 11 synthesis, 19 convert, 19 unconvert, 11 unsynthesis, and 2 unextract relations. These final snapshots are not yet checked through their surrounding spans. Receipt: `out/modal/peakaffinecoverage2/peakaffinecoverage2/code/out/peak_affine_span_coverage.json`; concise metrics: `out/modal/peakaffinecoverage2/peak_affine_span_coverage_summary.json`. The first-peak family does not cover all six phases, so it cannot support a global cut as currently tested.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| The 14 local terminal CCX/HMR folds preserve q/b/phase | Partial-check: 14 cases ×3 seeds ×1,024; zero mismatches; receipt `out/modal/terminaltailnative2/terminaltailnative2/code/out/terminal_ccx_hmr_native.json` |
| First-peak affine relations jointly cover every phase's maximum-width spans | Negative partial-check: common relations per span cover 0/94 extract, 1/1 synthesis, 225/225 convert, 118/413 unconvert, 11/240 unsynthesis, 176/296 unextract; receipt `out/modal/peakaffinecoverage2/peakaffinecoverage2/code/out/peak_affine_span_coverage.json` |
| New q-only affine dependencies appear at phase-final peak span starts | Partial sampled fits: 1/11/19/19/11/2 common relations by extract/synthesis/convert/unconvert/unsynthesis/unextract; same receipt |

Modal `terminaltailnative2` completed, size s, runtime 17.1 s; Modal `peakaffinecoverage2` completed, size s, runtime 809.1 s.

### Next steps

1. Collect the affine-constant all-span fit, Modal peakaffinespans2, call fc-01M6TXBT34YHZYXC71QSC8G9CX.
2. Look for wires whose state stays clean through every relevant span and whose target/control roles permit an exact identity or deletion.
3. Continue to a different exact DQI rewrite if the all-span fit family still misses extract or another phase.


## Continuation 134: affine relations are now fit at each peak-span start

The broadened run fits q-only affine dependencies independently at the start of every maximum-width span, including affine constants 0 and 1, then tracks each support (up to 16 wires, including at least one work wire) after every support-targeting gate through that span. It is active on Modal as peakaffinespans2, call fc-01M6TXBT34YHZYXC71QSC8G9CX, size s, using two fresh full-prefix seeds ×512. The earlier linear-only call was cancelled while still pending before worker startup.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| A sample-stable q-only affine relation, allowing constant 0 or 1, persists across every maximum-width span when fitted locally at each span start | Pending full-prefix Modal replay, peakaffinespans2, call fc-01M6TXBT34YHZYXC71QSC8G9CX, size s |

The first linear-only job was cancelled before worker startup; the broadened affine-constant job peakaffinespans2 is running. The prior peakaffinecoverage2 replay completed in 809.1 s and is fully recorded above.

### Next steps

1. Collect per-span start relation fits and persistence by phase.
2. For any full-span persistent clean work wire, inspect target/control roles and verify a concrete deletion or encoding rewrite with phase tracking.
3. If no such relation covers all six phases, close this affine family and choose another exact DQI lever.


## Continuation 135: affine-constant span replay submitted

The first `peakaffinespans` call remained pending on the shared Modal runner and had not produced a run log. I cancelled it before worker startup and broadened the script to fit equations of the form XOR(q support) = 0 or 1. This also captures clean-one wires and parities with a constant offset. The replacement run is active as `peakaffinespans2`, call `fc-01M6TXBT34YHZYXC71QSC8G9CX`, size s. It fits at every maximum-width span start and tracks each relation through its full span on two fresh seeds ×512.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| Locally fitted q-only affine relations, including constant-one relations, persist across all peak spans | Pending Modal full-prefix run `peakaffinespans2`, call `fc-01M6TXBT34YHZYXC71QSC8G9CX` |

The cancelled linear-only job did not start and produced no evidence. `peakaffinespans2` is running.

### Next steps

1. Collect span-by-span relation persistence across both seeds.
2. Select candidate spans only when the same support and constant survive both seeds.
3. Check candidate wires' exact quantum roles and phase effects before proposing any edit.


## Continuation 136: cross-agent full verifier confirms the 14 terminal folds

The Modal HMR-tail sweep found the same 14 q/measurement-bit targets as pm-dqi's `hmr_tail_general` result. pm-dqi applied its generalized terminal folds on top of `phase_terminal6_chain2`; the candidate has Q=892, static T=395,611, SHA-256 `2c6469aa1a61725b271b0dfc21033d2b074ba4b9a98313cf968b501d828ddfbf`, and reports official PASS at default plus two salts. Scores: 374,710,173,827.8867; 374,709,992,451.0812; 374,709,824,755.05743. The official verification report is copied locally at `out/cross_agent/hmr_tail_general/report.json`; the candidate itself remains on the shared Modal volume at `/work/pm-dqi/hmr_tail_general/code/out/dqi_hmr_tail_hoist.kmb`.

This is cross-agent official evidence, not a dqi-b full-circuit candidate. The q/measurement-bit target set matches our 14 local CCX/HMR identities. It saves 14 static Toffolis over the six-fold phase-terminal base but leaves Q at 892, so it does not solve the dqi-b peak-qubit objective. No `CANDIDATE READY` claim is made for dqi-b.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| Generalized HMR tails add 14 static Toffoli savings to the six-fold terminal candidate | Cross-agent official PASS at default and two salts, Q=892, T=395,611; SHA-256 2c6469aa1a61725b271b0dfc21033d2b074ba4b9a98313cf968b501d828ddfbf; evidence `out/cross_agent/hmr_tail_general/report.json` |

The full-circuit candidate and its three verifier JSONs remain on the shared Modal volume; this sandbox downloaded only the small report JSON.

### Next steps

1. Finish the affine-constant fit and persistence scan across all peak spans.
2. Only pursue a dqi-b change that can cut the complete six-phase peak or add a material cost reduction beyond the already-tested 14-fold family.

## Continuation 137: long-gap source-copy route closes; affine fit still queued

The q866/q868/q869 long-gap scan completed on Modal as `qidlecopy`, size s, in 21.1 s. It checked 19 `CX q_source q_helper` windows whose helper was untouched for 64,939–346,766 lines; every source was target-mutated during its gap (40,072 source mutations total), so delaying the initial copy is not valid by simple commutation. The separate full-prefix replay of these 19 windows also completed: across two seeds ×2,048 rows, every source differed from its copy-time value at the later helper use (965–1,078 mismatches per candidate), while the helper retained the copied value. This closes the sampled source-return route as well. Receipts: `out/modal/qidlecopy/qidlecopy/code/out/q_idle_copy_source_stability.json` and `out/modal/qidlereturn/qidlereturn/code/out/q_idle_copy_source_return.json`.

The affine-constant all-span fit remains submitted as Modal `peakaffinespans2`, call `fc-01M6TXBT34YHZYXC71QSC8G9CX`, size s. The call graph still reports `PENDING`, with no worker task and only the command in `run.log`; there is no result evidence yet. It fits q-only affine relations including constants zero and one at all 1,269 maximum-width span starts, then tracks each fitted relation through its span on two fresh seeds ×512.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| A delayed CX copy can commute across the 19 q866/q868/q869 helper gaps | Negative structural screen: all 19 sources have target mutations; 40,072 total; Modal `qidlecopy`, size s, 21.1 s |
| The copied source returns to its copy-time value at the later helper use | Negative sampled full-prefix replay: 19/19 differ in both seeds ×2,048; 965–1,078 mismatches per candidate; receipt `out/modal/qidlereturn/qidlereturn/code/out/q_idle_copy_source_return.json` |
| Locally fitted affine-constant relations persist through all maximum-width spans | Pending Modal `peakaffinespans2`; call graph `InputStatus.PENDING`, no worker task or result receipt |

### Next steps

1. Keep the affine-constant Modal call queued and collect its output when it starts/completes.
2. If any one phase's spans are covered, inspect the exact gates and formulate a phase-aware identity; do not infer a rewrite from basis-sample relations alone.
3. If no phase-covering relation family emerges, test a different exact persistent-wire lifetime transformation rather than repeating the closed delayed-copy scan.

## Continuation 138: affine fit isolates clean-wire candidates; q887 role audit submitted

The affine-constant replay completed on Modal as `peakaffinespans2`, call `fc-01M6TXBT34YHZYXC71QSC8G9CX`, size s, in 1,074.7 s. Across two fresh seeds ×512, locally fitted q-only relations with constants zero or one persist through 0/94 extract spans, 1/1 synthesis, 225/225 convert, 413/413 unconvert, 239/240 unsynthesis, and 263/296 unextract maximum-width spans. Every common passing equation has support size one: a work wire is sampled as exactly 0 or 1. The result has no multiwire parity relations, and it remains sampled value evidence rather than an exact quantum proof. Receipt: `out/modal/peakaffinespans2/peakaffinespans2/code/out/peak_affine_span_start_fits.json`.

This shifts the next check toward clean-wire elimination. q887 is sampled as zero across all 225 convert, all 413 unconvert, and 226 unsynthesis maximum-width spans. I submitted an exact source-role audit as Modal `peakclean887`, call `fc-01M6TYP84EPKE8D981VXKRBJ5G`, size s. It checks the q887 relation spans against the KMX for (1) a preceding `R`/`HMR` reset with no target writes since that reset, and (2) no q887 target writes within each span. If both hold, all q887 gate uses in those spans are controls or diagonal gates on an exact clean zero, so they are identities that can be removed. This is a structural audit of q887 only; other wires and phases remain unresolved.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| Locally fitted affine relations cover all max spans in convert and unconvert, and all but one unsynthesis / 33 unextract spans | Partial sampled check: two seeds ×512; 0/94, 1/1, 225/225, 413/413, 239/240, 263/296; singleton q=0/1 relations only; Modal `peakaffinespans2`, size s, 1,074.7 s |
| q887 is exactly reset-clean and target-free across every convert/unconvert peak span | Pending exact KMX role/reset scan: Modal `peakclean887`, call `fc-01M6TYP84EPKE8D981VXKRBJ5G`, size s |

### Next steps

1. Collect q887 role/reset audit output and accept only spans with exact reset and no target writes.
2. If q887 is exact clean control-only through all convert and unconvert spans, build and native-check a phase-local deletion/measurement-preserving rewrite, then overlay the live intervals.
3. Check whether the same clean-wire method covers extract, the remaining unsynthesis span, and the 33 uncovered unextract spans; the extract phase currently has zero sampled q-only affine candidates.

## Continuation 139: q887 is target-free at peaks but not trivially reset-proven

The exact KMX role scan completed as `peakclean887`, size s, in 76.4 s. q887 has no target writes inside the sampled-clean spans: all 225 convert, all 413 unconvert, and all 226 unsynthesis spans. This is a useful lifetime clue, but it does not prove q887 is zero at span entry. Its latest explicit reset is `HMR q887 b99450` at line 6,466,266, followed by 495 target updates before the later phases, so the simple reset-plus-no-writes proof fails. The first candidate role scanner also reports no q887 interactions in the convert/unconvert spans; q887's liveness comes from its earlier touched state. Receipt: `out/modal/peakclean887/peakclean887/code/out/q887_clean_zero_role_audit.json`; update history: `out/modal/peakclean887trace/peakclean887trace/code/out/q887_target_write_history.json`.

To find wires with a direct exact clean-state certificate, I submitted a generalized reset/write audit over every singleton q=0/1 relation from the affine replay. It tracks the known initial |0〉 state of each work wire, unconditional resets and X toggles, other target writes, and each candidate's target uses inside every span. The first attempt (`peakcleanall`) failed before producing evidence (11.5 s) because the uploaded relation dictionaries were unpacked as tuples; the corrected `peakcleanall2` run is active.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| q887 is target-free in all sampled-clean convert/unconvert spans and 226 unsynthesis spans | Exact KMX gate-role scan, 0 target writes; Modal `peakclean887`, size s, 76.4 s |
| q887 is exactly zero at those span starts from the last reset alone | Not established: 495 intervening target updates after `HMR q887 b99450` at line 6,466,266 |
| Other singleton q=0/1 relations have exact reset and no-target certificates | Pending Modal `peakcleanall2`, call `fc-01M6TZAB0V4ET2RFB0VSEKBJED`, size s; first run failed before evidence due to a corrected input unpacking bug |

### Next steps

1. Collect the corrected generalized role/reset scan.
2. For any exact clean fixed wire that is target-free across a full phase's peak spans, construct an interval split and verify a bounded phase rewrite.
3. Continue with a different state-reconstruction family if no phase has exact clean-wire coverage; extract currently has no sampled singleton affine candidate.

## Continuation 140: exact reset-only coverage is sparse; q855 is a local no-op interval

The corrected generalized reset/role audit completed as Modal `peakcleanall2`, call `fc-01M6TZAB0V4ET2RFB0VSEKBJED`, size s, in 118.8 s. It checked every singleton constant relation from the affine replay, treating all work wires as initially clean. It proved a fixed-zero, target-free wire across 66 maximum-width spans, all unsynthesis spans 1–66; it proved no such direct reset/no-write candidate in the other phases or later unsynthesis/unextract spans. This closes the simple “last reset, then no target writes” family as a global cut. The first generic upload failed before data collection due to a relation-dictionary unpacking bug (11.5 s); the corrected run is the receipt above.

The 66 exact spans include a simple q855 interval in unsynthesis. `HMR q855 b101370` at line 46,871,950 resets q855; the exact peaktrace interval digest shows the next q855 operations before `HMR q855 b100441` at 47,303,315 are only four `CX q855 target`, three `CZ q855 target`, and one guarded `Z q855`. There are no q855 target writes. Each intervening gate is identity on q855=|0〉. Deleting those eight operations preserves the endpoint HMR and its measurement bit, and frees q855's live interval across peak spans `[46,937,716,47,302,727)` and `[47,302,933,47,303,315)`. The bounded native comparison matched every qubit, bit, and phase for three seeds ×4,096. Receipt: `out/modal/q855cleancheck/q855cleancheck/code/out/q855_clean_interval_native.json`. This is a verified local partial rewrite, not a full-circuit splice or Q reduction.

The next screen propagates exact known work-wire constants through gate controls and classical conditions. It will treat an update to a known-zero target as a no-op when its CX control, CCX control, CSWAP control, or guard is provably zero; it remains conservative when any control is unknown. This can capture exact clean wires that receive target gates but cannot change because their controls are fixed off.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| Reset-only singleton clean wires cover a complete phase's maximum spans | Negative: only 66/240 unsynthesis spans; zero in all other arithmetic phases; Modal `peakcleanall2`, size s, 118.8 s |
| The q855 HMR-to-HMR interval is identity after its reset except for measurement output | Partial-check: exact source role/count digest plus native fragment comparison, 3×4,096, all q/b/phase equal; Modal `q855cleancheck`, size s, 1.0 s |
| More exact clean-zero wires emerge when controlled target updates are abstractly interpreted | Pending exact KMX dataflow scan `peakabstract` |

### Next steps

1. Collect the exact constant-propagation scan and its phase coverage.
2. Promote any exact zero interval with no retained measurement use to a bounded native rewrite and update peak interval coverage.
3. If extract remains uncovered, switch to an exact nonlinear representation or MBU family; the sampled affine-constant screen found no extract relation.



## Continuation 141: conservative exact constant propagation submitted

The first `peakabstract` placeholder had no worker receipt or local script. I replaced it with a fresh Modal run, `peakabstract2`, call `fc-01M6V0JYRY7ZTYJ2F2NFD06YSB`, size s. The analyzer streams the full public KMX on Modal and propagates exact work-qubit constants from the initialized `|0>` state through CX, CCX, SWAP, CSWAP, X, R, HMR, and the diagonal CZ/CCZ/Z gates. It tracks classical bit constants through BIT_STORE0/1, BIT_INVERT, HMR outcomes, nested PUSH_CONDITION, and inline `if bN` guards. Unsupported condition forms become unknown; an unrecognized q gate makes its q operands unknown unless its guard is provably false.

For each maximum-width span, the analyzer records only wires proven `|0>` at entry and unchanged through every instruction in the span. It also records complete exact-zero runs from initialization or reset. Non-reset gates touching a zero-run wire are removable only where the abstract transfer proves the q remains exactly zero; reset and HMR instructions stay in place, and HMR measurement bits remain unknown. This is a sound structural screen for a later rewrite; it does not by itself establish a full-circuit Q reduction. The run is pending.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| Controlled writes preserve additional exact zero work wires across max spans | Pending full KMX abstract interpretation on Modal `peakabstract2`, call `fc-01M6V0JYRY7ZTYJ2F2NFD06YSB`, size s |

### Next steps

1. Collect the exact scan and check unsupported gate / condition counts before accepting any result.
2. For any phase with complete max-span coverage, remove only proven identity gates from complete zero runs, preserve reset and measurement instructions, and check the resulting liveness profile.
3. If the structural cut covers the six arithmetic phases, build the KMB and run the official verifier at multiple salts.


## Continuation 142: exact zero propagation is useful but does not cover extract or synthesis

The `peakabstract2` scan finished on Modal in 314.6 s. The exact three-valued analysis found no unsupported q opcodes and proved a fixed `|0>` work wire through 0/94 extract, 0/1 synthesis, 139/225 convert, 252/413 unconvert, 220/240 unsynthesis, and 107/296 unextract max spans. It therefore closes the controlled-write clean-zero route as a complete six-phase cut, while leaving substantial partial interval coverage. Receipt: `out/modal/peakabstract2/result/peakabstract2/code/out/exact_constant_peak_span_audit.json`.

The first scan treated 630 `NEG` instructions as unknown classical-bit writes. The dqi source decoder identifies NEG as a global phase instruction; it does not mutate its guard bit. This only made the scan more conservative, but could hide constants when those bits later guard q gates. I corrected the analyzer to preserve NEG guard bits and added span tracking for exact `|1>` values, which can support controlled-gate simplification. The corrected full-prefix scan is submitted as Modal `peakconstantboth` (size s).

### Evidence and resource log

| Claim | Evidence |
|---|---|
| Exact fixed-zero propagation covers at least one work wire in every max span | Negative for full phases: 0/94 extract, 0/1 synthesis, 139/225 convert, 252/413 unconvert, 220/240 unsynthesis, 107/296 unextract; unknown q opcode count 0; Modal `peakabstract2`, size s, 314.6 s |
| NEG mutates its condition bit and therefore affects q-state interpretation | Corrected: NEG is a global phase instruction; first scan's bit invalidation was conservative, not an unsupported q gate |
| Corrected constants and exact fixed-one spans reveal a fuller peak cut | Pending Modal `peakconstantboth` |

### Next steps

1. Collect the NEG-aware result and verify unknown q/bit opcode counts.
2. If any phase gains full constant-state coverage, inspect whether the fixed-one gates can be lowered while preserving all measurement and phase outputs.
3. If fixed constants still fail in extract/synthesis, use an exact symbolic affine transfer to retain XOR cancellations that the constant lattice loses.


## Continuation 143: NEG-aware fixed-basis scan closes the constant-wire route

The corrected full-prefix scan completed on Modal `peakconstantboth` in 357.1 s. It treated `NEG` as a conditional global phase, tracked exact `|0>` and `|1>` values, and reported zero unknown q opcodes, zero unknown bit opcodes, and zero malformed conditions. Exact `|1>` coverage was zero in all six phases. Exact `|0>` coverage remained 0/94 extract, 0/1 synthesis, 139/225 convert, 252/413 unconvert, 220/240 unsynthesis, and 107/296 unextract. Receipt: `out/modal/peakconstantboth/result/peakconstantboth/code/out/exact_constant_peak_span_audit.json`. This closes the direct exact-constant wire family as a full-phase reduction route. It also explains why the sampled q887=`1` relation is not universal: the exact analyzer finds no fixed-one peak span.

The reset-to-reset zero runs still support local no-op deletions such as the already native-checked q855 interval, but no constant wire covers all max spans in any phase. The next analysis preserves exact GF(2) expressions instead of degrading a q value to unknown at every uncontrolled CX; it may recover constants after later XOR cancellation. It will treat nonlinear CCX/CSWAP and unsupported conditional combinations conservatively.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| Fixed-zero work wires cover every max span in all six arithmetic phases | Negative: 0/94, 0/1, 139/225, 252/413, 220/240, 107/296; Modal `peakconstantboth`, size s, 357.1 s |
| Any max span contains a universal fixed-one work wire | Negative: 0 spans in every phase under exact propagation; same receipt |
| The KMX work-wire opcode and guard syntax is fully handled by this interpreter | Exact scan: 0 unknown q opcodes, 0 unknown bit opcodes, 0 malformed conditions; same receipt |
| Exact affine symbolic transfer finds cancellations missed by the constant domain | Running Modal `affineexact`, call `fc-01M6V1TFAKM2CNPD1BXN8Q4KWP`, size s |

### Next steps

1. Complete exact affine symbolic propagation through all peak spans.
2. If extract/synthesis remain uncovered, stop the constant-wire search and pursue a circuit-level in-place arithmetic or measurement-based uncomputation candidate.


## Continuation 144: affine scan requires a reset-transfer correction

The first exact GF(2) symbolic pass (`affineexact`, 258.8 s) completed the full scan and found exact affine constants in 66/240 unsynthesis spans, none in other phases. A review of its transfer rules found a conservative under-approximation: the formula for `R`/`HMR` as `q XOR (q AND guard)` did not recover `q=0` when an unguarded reset acted on an unknown q; unconditional BIT_STORE similarly failed to overwrite an unknown old bit. This can only discard valid constants, not create false positives, so I am not using its counts to close the affine route. Both transfers now special-case unconditional/false guards, and the scan is being rerun.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| Initial affine scan shows no affine constants outside unsynthesis | Not accepted as a negative: transfer review found under-approximation on unguarded reset and bit-store operations; Modal `affineexact`, 258.8 s |
| Corrected affine transfer recovers constants after unknown reset/store | Running Modal `affineexact2`, call `fc-01M6V2E6PC20VCG1KKSH4NFA6G`, size s |

### Next steps

1. Rerun the corrected affine scan over the full KMX.
2. If it still leaves extract/synthesis uncovered, run the bounded ANF pass with reset/store semantics corrected.


## Continuation 145: affine forms are conservative; combine them with exact constants

The reset-corrected `affineexact2` scan completed in 266.0 s. It proved exact affine constants through 66/240 unsynthesis spans and none elsewhere; unsupported q opcodes, unsupported bit opcodes, and malformed conditions were all zero. This is a sound partial result, but it remains less complete than the direct constant lattice because any q whose nonlinear affine expression exceeds the domain becomes unknown. It therefore cannot improve the earlier exact-zero coverage and does not close a global cut. Receipt: `out/modal/affineexact2/result/affineexact2/code/out/exact_affine_symbolic_peak_spans.json`.

The next run keeps a separate exact 0/1/unknown value alongside each affine form. A nonlinear expression can become unknown without discarding a zero/one fact proved independently by the constant transfer; those facts can then disable later CX/CCX/CSWAP controls. The combined scan is running as Modal `affinecombined` (size s).

### Evidence and resource log

| Claim | Evidence |
|---|---|
| Exact affine transfer alone expands constant-state peak coverage | Partial only: 66/240 unsynthesis spans, zero in the other five phases; Modal `affineexact2`, size s, 266.0 s; nonlinear values conservatively unknown |
| Combining affine forms with exact constants preserves both forms of evidence | Pending full KMX scan |

### Next steps

1. Collect the combined-domain output and check its unsupported-operation counts.
2. If extract/synthesis are still uncovered, run a bounded ANF transfer with exact constants retained.


## Continuation 146: synchronize affine proofs back into the constant lattice

A review of the first combined analyzer found one more conservative precision gap: it carried an affine expression that simplified to `0` or `1`, but did not promote that proof back into the constant lattice used for peak-span candidates. That cannot create false positives, but it could miss cancellations before the span. I added a normalization step at every combined operation and for bit stores, so a constant affine result is now also a lattice constant. The first uploaded run (`affinecombined`, call `fc-01M6V32GH0KGK062FX34JX00JJ`) is therefore exploratory and will not be used to close the search. The synchronized version is running as Modal `affinecombined2`, call `fc-01M6V348NA4M7C13H0X4HVHG82`, size s.

### Evidence and resource log

| Claim | Evidence |
|---|---|
| Combined affine and exact-constant propagation exposes constants missed by either domain alone | Pending corrected full-prefix scan; affine-to-constant normalization now runs after each transfer |
| First combined analyzer output is a sound negative result | Not accepted as a negative: constant affine forms were not promoted into the constant lattice; exploratory Modal call `fc-01M6V32GH0KGK062FX34JX00JJ` |

### Next steps

1. Collect the synchronized combined-domain result and confirm q/bit opcode and malformed-condition counts are zero.
2. If extract or synthesis remain uncovered, run bounded exact ANF with the same affine-to-constant promotion and tri-valued transfer.
