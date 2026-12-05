# df-cx loader research — active

## Executive summary
The public baseline is score 299,672,192.42 (lambda_eff 46.8935195217, T_total 14,966, Q 427). Disjoint Givens boundary swaps preserve vectors and metrics while changing loader deltas. Existing [14,19] loader-3 exact plans save one CCX at loader 3 but loader 2 costs one extra, so they cancel. The strongest loader-4 target-194 relation screen remains [19,24] + `combined_nearfree_k3_06`, rank 372/388; two independent full-budget searches on this schedule found no plan. A 58-table sweep across all seven nonempty boundary subsets {14,19,24} confirmed that geometry as the best exact screen. No whole-candidate cost improvement exists. Next, vary the five-group relation allocation for this top geometry, then production-screen and run the strongest exact state. Readiness still requires compatible plans for all changed loaders, exact checks of all 15 loaders at 1,220 addresses and both HMR outcomes, and official verification at salts `""`, robust-a, and robust-b.
## Claims table
| Claim | Evidence |
|---|---|
| Public baseline cost 299,672,192.42 | Official default verifier PASS; exact loader check PASS |
| Sparse11 equal-cost calibration | Official default verifier PASS; not an improvement |
| Priced rank-18 batch-14 195-product calibration | Official default verifier PASS; worse score 299,709,629.59 |
| Loader 3, boundaries 14/19, 215 products | Exact all-address/two-pass/HMR check PASS; 291 CCX, equal to public loader |
| Loader 3, boundaries 14/19, 214 products | Exact all-address/two-pass/HMR check PASS; 290 CCX vs public 291; component only, whole schedule unverified |
| Improved candidate | None |

## Methods
Download the four specified public notebooks; compare loader architecture and NPZ schema (including offset_W and W rank 44). Transfer exact/near-dead word constraints and priced LSB rank reductions. Exhaustive loader checking and official salts empty, robust-a, robust-b are required before a gain claim.

## Results
Public loader emitter and exact checker implemented; baseline and re-emission calibrations reproduced. Search/refit outcomes and checkpoints are logged below.

## Negative results
Bounded relation searches did not produce a lower-product verified loader for late batch 14, priced batch 12, deep batch 3, or priced batch 13; details and achieved ranks are recorded below.

## Resource log
Work remains under `/home/user/work`; no submissions or external writes. Loader-5 aligned-table target-194 retry seed 45484 is active (PID 25639, supervised session 59072), `sample=128`, `pair_trials=8`, 1,200-search-second budget; reached step 40 at rank 364/388 after 1,056.86 search seconds. The full 58-variant exact geometry screen completed in 202.33 s. Best rank was 364/388, tied across 14 variants; saved best is `aligned_k3_g2_n1_s1`. Its [14,19] full-schedule bases and word-metric/vector comparison are under `out/research/commute_nfalignedg2_b14b19/`.
## Next steps
The 128 affine padding completions preserved all valid entries and tied at best rank 372/388; seed 45800 has 346,422 plane candidates, a distinct high-coverage relation geometry. A full target-194 search is now running from that state.
### Baseline milestone
Official default-salt verification PASS: score 299672192.42007244, lambda_eff 46.8935195217, T_total14966, Q427, 78080 shots (out/baseline_verify/default.json). Exhaustive all15 loaders/all1220 addresses/both passes/all HMR outcomes PASS (out/baseline_exact.json). Adapted checker validates the actual AND value at every HMR against its conditional CZ, allowing public compute/erase scheduling.

Public construction recovered: 217 products in loader0,216 in1–3,195 in4–14. Five carried low monomials are bit7 XOR bit6: masks3,5,6,9,10. Helpers disappear progressively: batch10 loses5, batch12 loses3, batch13 loses9,10. True infra cost80 for0,75 for1–9,76 for10,75 for11,77 for12,79 for13–14. These explain all supplied counts. Five triple blocks recovered per loader; feature ranks434(0),432(1–3),390(coded). No words changed. Near-dead mask has1385 cells with parent²<1e-30; batches0–3 have[6,6,4,51], later batches[61,87,34,84,120,109,135,207,124,185,172].

Downloaded requested four public notebooks to out/notebooks; Syed notebook publishes compiled circuits and method narrative, not compiler source. Dataset listing confirms compiled artifacts only. Old tools need a new emitter to retain helper carry; naive older emission incurs5+ excess Toffolis and is rejected as a route to gains.

### Emitter and initial soft-word experiments
Implemented out/research/emitter.py, preserving carried helpers and borrowing only top bits that are zero in BOTH reachable preload states. Low-monomial introduction is optimized by subset DP; independent compute/erase factorizations retain the128-qubit cap on loader0. All15 re-emitted baseline circuits reproduce the original Toffoli counts and pass exact all-address/both-pass/all-HMR checks (out/reemitted/exact.json). Official re-emission check running. No improvement claimed.

Initial near-free construction (out/research/nearfree.py) finds9–14 edits in batch3, columns15–19, imposing one additional physical-y row dependency in chosen low-coordinate triples. Word0–2 and all other batches unchanged. These are experimental tables only, NOT merge-ready: loaders3and4 need replanning and official verification. Exact masks/changed cells saved in out/research/nearfree_results.json. A stronger linear solve fixes relation coefficients on mutable y rows and jointly solves remaining relation coefficients and word changes, attempting several new dependencies at once. A fixed-word loader0 search also runs, targeting216products/296CCX.

### Product-plan milestone and cap limitation
Fixed-word loader0 reached216products with exact mixed-tensor equality, but that particular pairing needs131qubits with the current lifetime schedule and is NOT a valid candidate. Baseline can be emitted at128. Restricting its new pairing to the baseline8-cache schedule leaves feature rank403<432 (100 tested schedule seeds, all same recovered pattern). No gain claimed. The incomplete plain0_296 directory contains baseline copies only and is NOT READY.

Stronger near-free solve succeeded: out/research/linear_k3_g4_n2_s0_words.npy changes21 words in batch3 (columns15–19; cells recorded in nearfree_linear_results.json), reduces the [10,13,14] triple rank75→73 while preserving every coded LSB and helper gauge. Replanning affected loaders3(target215products/290CCX) and4(target195products/270CCX). All other batches/words unchanged. No weight refit needed in principle because all changed parent²<1e-30; official metrics still required.

Official re-emission calibration PASS, exactly baseline score299672192.42007244, all15counts and Q427 unchanged (out/reemitted/verify_default.json). This validates the new carry-preserving emitter independently of the exhaustive proof.

### Accuracy and sparse near-free milestone (15:26 UTC)
Official evaluate_words at fixed weights confirms dense21-edit batch3 table unchanged lambda_eff46.8935195217, error_2=0.01999999978022112, error_1=0.01999999799799507; max decoded-vector delta2.6333e-16 (out/research/near_metrics.json). This is official metric evaluation, NOT a complete candidate-verification claim.

A sparse construction improves conditioning: sparse_k3_t161_words.npy changes11 words across just5 y-blocks, preserving83/93 original local relation generators in intersection while imposing the same rank75→73 drop in triple[10,13,14]. Exact changed cells: (58,16),(58,17),(58,18),(58,19),(300,17),(300,18),(683,16),(893,16),(893,17),(1046,15),(1053,18). All in batch3. Sparse loader3 replan running. Dense loader4 replan reached feature rank389/390 after adding controlled relation-rank drops; still no valid improved circuit.

New source: nearfree_aligned.py also constructs rank75→72 using31 near-free edits (aligned_k3_g4_n3_s0), not yet planned. Sparse constructions and full exact word lists logged under out/research. No candidate READY yet.

### Priced LSB transfer milestone (15:35 UTC)
Implemented exact single-LSB error_2 pricing via packed symmetric residual tensor / rank-one Gram updates (price_lsb.py, baseline packed residual agrees official error_2 within1.3e-16). Enumerated all65535 nonzero relations compatible with frozen one-body rows, then7140 pairs among120 cheapest, using per-y/per-word affine-code flips and4-state dynamic programming. Batch14 rank20→18 candidate uses296 flips with additive price11.8615µHa; batch13 uses288 flips/13.0981µHa; batch12 uses232/11.8606µHa; batch4 uses84.8211µHa and is less promising. Pair search is finite, not global optimality.

Official combined-word evaluation: batch14 error_2=0.02001159813523095 (actual +11.5984µHa, close to estimate), error_1=0.02033225388683841; lambda_eff46.8956850056. Not accepted without refit. At1892 score units/µHa, error_2 price~22k vs40k/Toffoli suggests headroom, but error_1/refit and actual loader cost remain unresolved. NumPy analytic-gradient W/H2_I refit running (refit_priced.py); directional derivative checked. Loader14 replanner now includes the2 global LSB relations in addition to local triple relations. Batch14 table is separate from batch3 near-free tables; no merged table yet.

Sparse batch3 adjacent loader4 successfully rebuilt at195products/270CCX (sparse_found_k4_t195_s8704.npz; exact tensor). Loader3 continuation:217products found,216 search currently430/432 feature rank; target215 still pending. Dense batch3 loader4 also195products. None is a complete improved candidate yet.

### Public lever transfer verified, cost cut still pending (15:50 UTC)
Sparse11 near-free table + loaders3/4 at baseline counts PASS official default verifier, exactly299672192.42007244; all15 exact loader checks also pass (out/calibration/sparse11). This is a complete, valid equal-cost calibration, not a claimed improvement.

For priced batch14 rank18: analytic W/H2_I refit plus exact-Jacobian feasibility polishing gives official evaluate_words PASS bounds: error_1=0.0199999967998786,error_2=0.0199999967962733,E_gap=3.9148984100029,lambda_eff46.899566966194. Releasing originally zero weights improves the model further to46.8993777911 (official metric recheck pending). A194-product/273CCX loader14 would estimate score~299669578 (gain~2614); a195-product loader only validates the transfer and does NOT improve cost.

Joint multi-block plane-forcing moves overcame the rank384 local-coordinate plateau and found a195-product plan for the rank18 batch14 table (guided_found_k14_t195_s9414.npz). Emitted126qubits,274CCX, exhaustive all15/all-address/both-pass/all-HMR check PASS. Full official default calibration running under out/calibration/lsb14_195. Target194 now being searched from exact added-relation spaces.

Deeper near-free construction: deep_sparse_k3_t644 changes20 batch3 words across10 y-blocks, triple rank75→72 (3 new dependencies), all parent²<1e-30. A217-product loader3 plan already found;216 continuation running, then215. Exact changed-cell list in nearfree_deep_sparse_results.json. Adjacent loader4 must also be rebuilt. No weight changes needed for these near-free tables.

Official full-circuit calibration for the priced LSB table PASSES: score299709629.58551246,lambda_eff46.89937779114509,T14966,Q427 (out/calibration/lsb14_195/verify_default.json). This is worse than public baseline and is not READY. With the same verified weights and one removed product in loader14, the score would be299669577.99 (estimate only). Current194-product search has not reached a covering plane space.

### Strong final-loader near-free lever (15:56 UTC)
nearfree_late.py transfers the no-cost word lever directly to loader14. Best new table late_k14_g4_n10_s0 changes126 words in batch14 ONLY, all parent²<1e-30, preserving LSBit0 and bit7 XOR bit6 helper gauge. Triple[11,13,14] rank75→66 (9 additional dependencies); other triples become rank76, losing2 old dependencies, so NET7 extra exact local-kernel dimensions. Kernel dimensions become[29,29,29,29,39] vs[29,29,30,30,30]. No neighboring loader changes and no weight refit is needed in principle. Replanning at195products first, then194/193/192 if possible. Word-only official accuracy check still pending.

Deep batch3 table deep_sparse_k3_t644 has now reached216products via coordinate/transfer search;215 continuation running. Sparse11 and priced-rank18 calibrations remain preserved and verified; no reduced-cost candidate is READY yet.

Negative finite experiment:1000 structured LSBrank16 subspaces (each admits8 rank-two products and contains frozen one-body LSB rows) have cheapest additive price53.3175µHa/616flips, above~42µHa budget for2 saved products. Not pursued before the stronger free final-loader lever. This is a finite sampled bound only.

### Continuation after session restart (2026-11-06)
Re-read mission, full briefing, lead notes, and this report. Confirmed no research jobs survived the prior session. The strongest outstanding path remains `late_k14_g4_n10_s0`: its 126 batch-14 word edits are all on parent-amplitude-squared <1e-30 cells; official `evaluate_words` gives the exact baseline error and lambda metrics (max vector delta 3.12e-16). The prior 195-product loader plan adds no score gain, so it is only an equal-cost exact calibration.

Restarted targeted relation search for a 194-product batch-14 plan using that edited table and prior 195-plan checkpoint (`out/research/search_late14_194_s10014.log`, 7200-second cap). Earlier 194 search from the rank-18 priced table stalled at rank363/388 after 345 steps; that is a finite negative result, not a proof of infeasibility. If late-table target 194 is found, it must be emitted, exhaustively checked on all addresses and HMR outcomes, then officially verified at salts `""`, `robust-a`, and `robust-b`. The net projected gain for removing one product is about 40k cost units, pending complete verifier evidence.

**Current status:** no improved candidate. Current new search is in progress; inspect/checkpoint its log before pursuing another seed or the deep batch-3 route. Do not claim estimated savings as verified.

### 194-product continuation checkpoint
The corrected continuation starts from the saved rank-380 checkpoint (`late194_search_k14_s10014_best.npz`). Seed 10015 has held at rank 380/388 through 30 iterations (about 200 s); no loader plan found yet. Checkpoint `late194b_search_k14_s10015_best.npz` is being refreshed. This route remains promising but difficult; continue if its rank improves, otherwise explore different relation allocations/seeds and the deep batch-3 candidate route.

Search seed 10015 improved the late-table relation rank from 380 to the 194-product target rank 388 (checkpoint `late194b_search_k14_s10015_best.npz`) after 1785 s. However, the code's exact `paired_basis` plus `finish` stage did not find a 194-term plan during that run. This is now a pairing/emission search from a target-rank checkpoint; no product-count gain is established.

Pairing seed 10016 is exploring alternate exact decompositions from the same rank-388 relation checkpoint (`search_public.py`, 1200-second budget). At 460 steps it has not emitted a 194-term plan. The checkpoint retains rank 388; if this pairing search also fails, record it as a bounded negative result and return effort to the deep batch-3 path or larger-rank plans.

### Restarted next-lever search and current handoff
The alternate 194-product pairing seed 10016 completed its 1200-second budget without emitting a plan. The deep near-free batch-3 route was then resumed from its rank-391 checkpoint for 600 seconds (seed 10003). Best rank reached 399/430, far short of the 215-product target; no candidate plan was emitted. This run is a bounded negative for the tested checkpoint/seed, not infeasibility of all deep-table decompositions. No changed words were incorporated into a candidate.

**Current outcome:** the equal-cost near-free calibration and the priced-LSB calibration described above remain the only fully verified variants. The latter is worse cost; the former is equal cost. Thus there is still no improvement and no `CANDIDATE READY` entry. All newly generated search checkpoints and logs remain under `out/research/` for continuation. Promising next experiments: use new initial relation allocations (rather than more seeds from the same plateau) for late-loader rank-388 pairing; search a distinct deep sparse table/word realization for batch 3; or apply the priced rank-18 refit on batch 13/12 and search their loader plans, where other batches may offer different kernel geometry. Every resulting loader must still undergo exhaustive address/HMR checking and official verification at all three salts before any score claim.

### Priced batch-12 follow-up
Refit `lsb_rank18_k12_words.npy` with the existing W/H2_I optimizer (12 rounds + feasibility polish). Official metrics now pass: error_1=0.0199999968000, error_2=0.0199999968008, E_gap=3.9148984100, lambda_eff=46.9023383366 (`refit_lsb12_best_model.json`, full weights `refit_lsb12_best.npz`). This is feasible but λ is higher than baseline, so loader savings must repay about 56k score units; a 2-product reduction is the minimum plausible net gain. Starting a rank-18 batch-12 search at the 194-product target, using the public batch-12 checkpoint for its initial allocation. No score gain claimed until a loader plan and official full circuit verification exist.

Batch-12 194-product search ran its full 720-second budget from the public allocation checkpoint and plateaued at rank 382/388; no pair plan was emitted (`lsb12_194_search_k12_s10112_best.npz`). This tested allocation/seed does not reach the break-even 2-product requirement. It does not establish impossibility. The fitted batch-12 weights themselves remain a valid feasible refit, but without a re-planned loader it cannot be combined with the altered words.

### Batch-12 second seed and batch-13 refit
Second batch-12 rank-388 search seed (10113, 600-second budget) resumed from rank 382 but plateaued at 382/388 and emitted no plan. The paired seed outcomes leave this branch without a circuit candidate.

Batch-13 W/H2_I refit also converged to official feasibility after polishing: error_1=0.0199999967992, error_2=0.0199999967993, E_gap=3.9148984100, lambda_eff=46.9031050288 (`refit_lsb13_best_model.json`). This λ is above baseline by about 0.00959, a larger penalty than batch 12; it would need at least 3 loader-product removals to break even. No batch-13 loader search has started because the required larger saving is less promising than the tested batch-12 route.

The two new batch-12 searches (10112/10113) did not reach target rank; the deep batch-3 continuation topped at 399/430; the late batch-14 pairing-only continuation found no 194-term output. These are bounded search results, not proofs of nonexistence. Current report has no READY candidate; preserve existing equal-cost and worse-cost full verifier evidence as calibration only.

Batch-13 target-192 search with checkpoint13 and seed10113 ran the full 600-second budget and plateaued at rank368/384 (`lsb13_192_search_k13_s10113_best.npz`), with no emitted product plan. The batch-13 refit plus this initial relation allocation is not a candidate. Further work would need a different initialization/allocation, since this run remained 16 rank units short.

## Final continuation status (2026-11-06)
All work remains under `/home/user/work/out/`. No external submissions or publication. There is no improved official score and no `CANDIDATE READY` line. The public baseline and prior equal-cost sparse11 calibration remain the only baseline-score verified loaders; the priced-LSB14 195-product full verifier result is worse cost, and newly refitted batch-12/13 models have no compatible re-planned loaders. All claims above distinguish feasible metric/refit checks from exhaustive loader and full-circuit verification. The lead should independently review the preserved logs/checkpoints before selecting new relation initializations.

### New relation allocation experiment (2026-11-06, continuation)
Restarted the near-free batch-14 194-product search from the original loader-14 relation checkpoint, with a new allocation `27,27,27,27,29` that gives two more relations to the enlarged batch-14 kernel (`late_k14_g4_n10_s0`); this differs from the prior 194 searches that continued from their own rank-380/388 states. Run: `search_public.py --k 14 --target 194 --seed 12014 --sample 256`, log `out/research/latealloc_194_s12014.log`. Initial allocation quickly reached rank 380/388 by step 70; it is still searching. No loader plan or score claim yet. If it cannot complete, preserve the checkpoint and pivot to a distinct batch-3 table/allocation rather than repeating the same late-table start.
Allocation-search update: seed 12014 broke above the previous rank-380 plateau, reaching 383/388 by step 180 (696 s search time). It remains active; no 194-term pairing is established yet. This makes the distinct allocation a promising live line and it is allowed to finish its 1800-second budget.

Late-table allocation outcome: seed 12014 used its full 1800-second budget and peaked at rank 384/388, without reaching target or emitting a 194-product plan (`latealloc_search_k14_s12014_best.npz`, log `latealloc_194_s12014.log`). This is a bounded negative for this allocation/annealing run. New next line: deep sparse batch-3 table `deep_sparse_k3_t644` with relation allocation `19,19,19,19,19` (target rank 430 for 215 products), started as seed 13003; log `deepalloc_215_s13003.log`. This tests a distinct table and allocation, not the previous 399/430 continuation. No candidate or cost claim yet.
Deep batch-3 allocation update: seed 13003 rapidly reached rank 386/430 (step 645, 143 s) from the new even allocation after kernel constraints reshaped it to `[19,16,18,19,23]`. This is better than the previous 399/430? No: it is currently below that previous best, so it is only a distinct allocation checkpoint, not yet a stronger result. Run remains active for its full budget.
Deep batch-3 search later reached best rank 391/430 (step 1010, 216 s); still short of 215-product target and below the prior deep-table best of 399. Annealing continues, with no loader output.
The deep batch-3 new-allocation run peaked at 391/430 by step 1010 and later fluctuated lower; as of 1685 steps / 359 s it has not improved beyond that. It remains within budget, though this branch currently looks weaker than the prior 399 checkpoint.
Deep search has now improved its best to rank 394/430 (step 3890, 815 s). It remains far from 430 but is moving beyond the previous 391 checkpoint; continue until budget ends.
Best rank on deep batch-3 allocation is now 397/430 (step 4580, 957 s). This is still below the earlier 399 best but trend is improving from 391; no plan found.

Distinct-table follow-up: `deep_sparse_k3_t318` has the same rank-72 triple target and better retained relation intersections than t644 (checkpoint generation records retain `[12,12,16,15,11]` vs `[11,12,16,16,12]`). Its relation search starts from baseline checkpoint3 with allocation `19,19,19,19,19`, seed 13004, target 215; log `deep318alloc_215_s13004.log`. The t644 allocation run finished at best rank 399/430 and no plan; t318 is the next different word realization. Neither is official-check candidate material yet.
Deep t318 relation run has reached a best of 397/430 (step 2110, 427 s), matching the previous table's run without approaching target; it remains active within budget. The two tested word tables thus share a search ceiling near 397 so far. Next useful branch after this bounded run: relax target to 216 products (rank 428) for the better retained table; this is a practical one-product gain and was the explicit previous deep-table route.
Deep t318 search matched the prior relation-search high of 399/430 at step 3860 (783 s), and has not exceeded it since; no plan. This suggests the rank-430 target is not reached by the tested relation allocation on either table. Finish budget, then use a 216-product target (rank 428) from the best checkpoint as a less aggressive, still useful product-saving search.
Deep t318 search has edged above the prior ceiling to best rank 401/430 (step 7965, 1615 s), with the 1800 s budget nearly complete. Still no 215-product plan; inspect the final checkpoint for possible 216-product pairing if rank improves further.
The t318 215-product run completed its 1800-second budget at rank 401/430, no plan. Started the less aggressive 216-product target from its saved best checkpoint (`deep318alloc_search_k3_s13004_best.npz`), with 93 relations allocated `19,18,18,19,19` (target rank 432); log `deep318_216_s13005.log`. A found plan would still need loader-4 replanning, exact checking, official verification, and all salts.
The t318 216-product target search quickly reached rank 424/432 by step 370 (46 s), substantially closer than 215-target runs. It remains active; exact plan needed at rank 432 and loader-4 would also need replanning.
Milestone: t318 reached rank 432/432 at step 1005 (155 s), so the exact relation-rank threshold for 216 products is met. Pairing/emission is now being attempted in-loop; no `found` plan has been emitted yet. This is promising and requires continuing pairing attempts before treating as negative.
The 216-product search has held rank 432 repeatedly since step 1005; in-loop `paired_basis`/`finish` has not emitted a plan through step 2375 (1107 s). It is still within its run budget. The relation rank alone is not sufficient evidence of a loader candidate.
The t318 216-product rank search completed its 1800-second budget at best 432/432, with no `found` output (bounded negative for seed 13005's pairing attempts). A fresh pairing/annealing seed 13006 is now continuing from that exact best checkpoint, target 216, sample 512; log `deep318_216b_s13006.log`. No loader has yet been emitted.
Fresh seed 13006 begins at the rank-432 checkpoint and has continued pairing attempts for 800+ s without a plan. It has not improved the best rank; keep searching through the configured budget, then classify as a bounded pairing negative if no output appears.
Fresh seed 13006 completed its 1800-second run with best rank 432/432 but no emitted 216-product plan, despite repeated in-loop pairing attempts. A third search seed 13007 starts from the same best checkpoint with a larger plane sample (1024 vs 512) to increase alternate pairing coverage; log `deep318_216c_s13007.log`. The exact-rank result remains promising, but still requires a realizable plan.
Third t318 216-product seed 13007 completed 1800 s with best 432/432, no plan despite 1024 sampled planes. Its three seeds now bound the tested t318 pairing path. Started the distinct t70 near-free table at target 216, seed 13008, allocation `19,17,19,19,19`, sample 512; log `deep70_216_s13008.log`. This remains an estimate-stage loader search only.
The t70 table also reached the 216-product relation-rank threshold 432/432 (step 280), and continues pairing attempts with no plan so far. This confirms rank attainment across distinct tables, but the pairing/emission stage is the bottleneck; no candidate claims or verifications are warranted until a tensor-equal product plan is emitted.
The t70 216-product run finished its 1800-second budget at 432/432, no plan. Started a new batch-12 rank-18 194-product search from the public relation checkpoint with changed allocation `[28,27,27,27,28]` (seed 10114, sample 512), against the already feasible fitted weights; log `lsb12alloc_194_s10114.log`. The target remains rank 388 to realize two product removals and cover the refit's score penalty.
Batch-12 new allocation search is currently at best rank 376/388 (step 320, 145 s), below the earlier 382 checkpoint. It remains active for the budget; no loader plan yet.
Batch-12 allocation seed 10114 has plateaued at best 377/388 through 1135 steps / 602 s, below both prior 382 checkpoints. It remains active for its capped budget, but this allocation currently looks worse.

### Continuation outcome summary
The new late-loader allocation run completed at best rank 384/388 (no 194-product plan). The deep t644 and t318 215-product runs ended at 399/430 and 401/430 respectively; no plans. Three t318 216-product runs each reached rank 432/432 but none emitted a plan, including the larger 1024-sample run. The t70 216-product run likewise reached 432/432 without a plan. The new batch-12 allocation search completed at best 380/388 (versus 382/388 in prior runs), no plan. Logs and best relation checkpoints are preserved under `out/research/`.

No experiment from this continuation produced a loader to exhaustively check, and no new official verifier run was justified. No claims changed: public baseline and sparse11 equal-cost calibration remain default-salt official PASS plus exhaustive all-loader exact checks; priced14 remains a verified worse-cost calibration. There is still no improved-cost candidate and no `CANDIDATE READY` entry. Next highest-value work is to change the pairing/finish method for rank-432 spaces (rather than more annealing seeds), or reallocate/refine near-free words to produce a relation space that `paired_basis` can realize; every emitted plan still requires loader-4 coordination for batch 3, full exact checks, and three-salt official verification.

### Stronger near-free relation search and composition (2026-11-06 22:28 UTC)
Tested whether one triple can support more than the previously achieved three forced relations. A control run with the same solver at `ndep=3` solved 45/1000 random systems and reproduced rank-72 tables, validating the setup. The expanded `ndep=4..8` search tested 5000 sampled systems and found 0 solvable systems. This is a bounded negative for that cell set and linear parameterization, not a proof that deeper edits are impossible. Script/log: `nearfree_deeper.py`, `nearfree_deeper.log`.

Combined pair/triple/quadruple XORs among 34 existing near-free batch-3 tables (52,000 combinations) and recomputed exact local GF(2) ranks. The best combination had rank vector `[76,76,75,75,74]`, total local nullity 4, below the existing standalone deep tables' nullity 6. No combined table was retained as a loader candidate. Full ranking and changed-cell list are in `combine_nearfree_results.json`; script/log: `combine_nearfree.py`, `combine_nearfree.log`.

### Two-body row-order scan (2026-11-06 22:33 UTC)
The updated lead notes identify exact score-invariant permutations of each two-body group when angle-word rows, `U` rows, and `W` rows move together. Exhaustively scanned all 81,224 single transpositions among the eight 143-row factor groups, screening loader-3's local GF(2) ranks over its five triple partitions. Baseline local ranks were `[76,76,75,75,75]` (total nullity 3); no swap increased nullity. This does not bound pairing quality or other loaders. Exact scan: `scan_row_swaps.py`, `row_swap_scan_k3.json`.

Selected factor group 0's swap (loader addresses 76 and 140; local row indices 0 and 64) for an exact planner trial despite unchanged local rank, since it changes the relation vectors and pairing geometry. Applied the swap to rows of `angle_words`, `U[0]`, and `W[0]`; `H2_I` is unchanged because it sums over the permuted row axis. The `evaluate_words` path returns metrics identical to the unswapped input within 5e-13, confirming the permutation invariance numerically. Files: `row_swap_g0_76_140_submission.npz`, `row_swap_g0_76_140_base{3,4}.npz`. Loader-3 target 215 relation search is running (seed 15103, target rank 430); log `rowswap_k3_215_s15103.log`. No circuit or score gain is claimed yet.

Exhaustively scanned all 40,320 permutations of the eight two-body row blocks for loader-3 local ranks. None changed the baseline rank vector `[76,76,75,75,75]`; report/log: `group_permutation_scan_k3.json`, `scan_group_permutations.log`. Prepared the reverse order as a distinct exact-pairing probe (`group_reverse_submission.npz`, `group_reverse_base{3,4}.npz`); `evaluate_words` metrics again match the original within 5e-13. The two single-swap exact searches are still active: at 22:43 UTC, best ranks were 382/430 (seed 15103) and 374/430 (seed 15137); neither has emitted a loader.

At 22:45 UTC the same exact searches reached best ranks 383/430 and 379/430, respectively, after roughly 12 minutes combined wall time. Both remain below the target and have not emitted a plan; they are running to their configured limits.

### Resource log update (2026-11-06 22:33 UTC)
CPU-only local experiments in the supplied Python 3.13 venv. Deeper near-free screening: 5000 linear systems, 31 s; table composition: 52,000 combinations, 156 s, peak RSS about 65 MB; within-group row-swap screening: 81,224 transpositions, 37 s; all group-order permutations: 40,320, 35 s. Two exact relation searches for row swaps are active.

### Loader-3 padding-only relation construction (2026-11-06 22:50 UTC)
The 12 invalid addresses `a=1220..1231` are independent don't-cares per loader. For loader 3, the 15 low-monomial features partition into five local triples. Only the first two triples include fixed low masks (`1,2` and `3`); their y=76 values lie in the span of the first 75 physical rows on those fixed components. Solved exact GF(2) row-combination witnesses, then set each free high-mask coefficient at y=76 to the corresponding combination. This changes only the padding words, leaves all 1220 valid rows and all 75 angle-word columns unchanged, and changes local rank vector `[76,76,75,75,75]` to `[75,75,75,75,75]`. That adds two local relation dimensions at zero accuracy cost. Construction/check: `optimize_padding.py`, `padforced_k3_results.json`, `padforced_k3_base.npz`.

Started the exact loader-3 215-product relation search from the original checkpoint against the new pad extension (seed 16003, target rank 430). At step 670 / 145 s it reached rank 380; continue through the configured budget. Log: `padforced_k3_215_s16003.log`. This is still search-stage evidence only: no loader plan or score claim yet.

Padding-search progress update (23:01 UTC): seed 16003 has advanced to rank 387/430 after 350 s; no loader plan has been emitted. The factor-group 0 row-swap search is at 393/430 after 1,621 s, and the factor-group 7 row-swap search is at 389/430 after 1,500 s. Both row-swap runs are approaching their 1,750 s caps and remain below target. A follow-up padding-family screen is being prepared: the first padding construction chose one witness per local triple, while each triple actually has a large affine family of valid witnesses. Sampling those exact families may preserve more old relation directions and improve initialization for another relation search. No score or loader claim changes.

### Padding-family search and row-order outcome (23:03 UTC)
The factor-group 0 swap search finished its 1,750 s budget at rank 399/430 with no product plan. The factor-group 7 search remains active near its cap at rank 391/430. The first padding-completion search is at rank 390/430 after 573 s.

Expanded the padding-only construction to sample the affine witness spaces for all five triples. Their witness nullities are `[5,40,75,75,75]`; every completion keeps valid addresses `0..1219` byte-identical and forces local ranks `[75,75,75,75,75]`. A 512-variant retained-dimension screen tied at 93/95 retained relations. A second screen ranked variants by the exact initial plane-feature span after relation allocation: 128 variants, 9.2 s, best seed 20006 with rank 358 (the first deterministic padding completion starts at rank 340). Preserved candidate data as `padfamily_rank_best_base.npz` / `_meta.npz`, with full screen in `padfamily_rank_screen.json`; generator and screen scripts are `padding_family.py` and `screen_padding_rank.py`. Next, run the exact 215-product relation search on seed 20006's padding assignment after the current searches finish. This is still exact-search initialization evidence only; no loader plan or score gain is established.

### Stronger padding completion relation search started (23:05 UTC)
The 128-variant plane-rank screen selected seed 20006. Its exact initialized relation state has allocation `[17,18,19,22,19]` and rank 358, 18 points above the first deterministic padding extension (340). Confirmed the saved relation vectors are valid for this completion and launched seed 16004 against them, target 215 products, 1,750 s cap; log `padfamily_k3_215_s16004.log`. It has reached rank 364 in its first 10 steps. The earlier padding completion search (seed 16003) remains active at 390/430 after 653 s. Row-swap searches ended at 399/430 (group 0) and 391/430 (group 7), with no emitted plan. No candidate or score improvement is claimed.

### Padding assignment and allocation screens (23:14 UTC)
A fixed balanced allocation `[19,19,19,19,19]` screened 256 padding variants and peaked at initial plane-feature rank 339 (seed 22220), so it is weaker than the 386-rank alternative. A 256-variant screen over padding witnesses and moderate random relation allocations (each group 13–26 relations) found seed 23141 with rank 386 and allocation `[20,14,19,20,22]` across 3,202 planes. Its exact base and relation state are preserved as `padfamily_seed23141_base.npz` and `_meta.npz`. The wider allocation screen (group counts 8–29) was killed with exit 137 on its first sample; this is consistent with memory pressure from the much larger plane set, so that range is retired.

Three exact 215-product searches are now live: deterministic padding seed 16003 (rank 392/430 after 1,142 s), affine-family padding seed 20006 (best 386/430 after 494 s), and seed 23141/allocation `[20,14,19,20,22]` (started at 386/430, log `pad23141_k3_215_s16005.log`). No plan has been emitted. The balanced and wide screens are bounded negatives for those tested parameterizations; no accuracy or score claim changes.

Progress at 23:15 UTC: seed 16005 on padding seed 23141 has reached rank 394/430 in 15 steps (45 s), above both earlier searches; no plan emitted yet. Deterministic-padding seed 16003 remains at best 392/430 after 1,209 s, and padding seed 20006 remains at best 386/430 after 562 s. The moderate-allocation screen is still running; its current top initial rank is 387 at seed 24058 (153/512 trials).

Progress at 23:16 UTC: the seed-23141 relation run improved to rank 396/430 at step 30 (109 s). The medium-range random screen is at 369/512 and has found initial rank 391 (seed 24312). The deterministic padding run remains at 392/430 after 1,256 s; the seed-20006 run remains at 386/430 after 609 s. Relation rank alone is not a product plan; all three searches continue.

Critical progress at 23:17 UTC: the seed-23141 search jumped to rank 421/430 at step 50 (162 s), nine below the 215-product rank target. It has not emitted a plan yet. The moderate 512-variant screen completed: best initial rank 391 at seed 24312, allocation `[21,13,19,20,22]`, 11,553 planes; preserved as `padfamily_seed24312_base.npz` / `_meta.npz` for a possible follow-up search. Current other runs: deterministic padding seed 16003 at 392/430 (1,318 s) and seed 20006 at 386/430 (670 s). The target-ranking branch is now clearly seed 23141; continue all runs through their configured budgets.

Progress at 23:19 UTC: seed 16005 reached rank 423/430 at step 95 (292 s), seven below target. It continues annealing and will attempt exact pairing/emission if it reaches 430. The other two runs remain at 392/430 after 1,427 s and 386/430 after 779 s. No product plan or verifier claim yet.

Progress at 23:21 UTC: the leading seed-23141 search is at rank 426/430, four below target. Added `pairing_sweep.py` so that if an exact rank-430 checkpoint is reached without emission, alternate independent GF(256) weightings can be tried against its full plane list. The deterministic-padding run is at 392/430 after 1,554 s with about 200 s remaining; seed 20006 is at 386/430 after 908 s. No candidate file has been emitted yet.

Progress at 23:22 UTC: seed 16005 is now at 427/430 after 140 steps (468 s). The original padding seed 16003 has improved to 394/430 after 1,614 s; seed 20006 has improved to 388/430 after 965 s. The first is still the only branch within single-digit rank distance of target. No plan emitted.

Outcome update (23:25 UTC): deterministic padding seed 16003 completed its 1,750 s budget at best rank 394/430 without a plan; this is a bounded negative for that exact completion/allocation/annealing seed. The seed-23141 line is at 428/430 (step 165, 597 s), still two shy; the seed-20006 line is at 388/430 (1,101 s). No product or official score claim.

Rank-target milestone (23:26 UTC): seed 16005 on padding seed 23141 reached rank 430/430 at step 190 (684 s), and the search has entered its `paired_basis` / exact tensor-finish path. It has continued through step 195 with rank 430; no product plan has been emitted yet. This is the first active line to meet the relation-rank threshold. Deterministic padding seed 16003 finished its 1,750 s run at rank 394/430 with no plan. Seed 20006 remains active at rank 392/430 after 1,188 s. The rank-430 result is not itself a loader candidate; continue pairing attempts and then run the independent pairing sweep if needed.

Pairing-stage update (23:27 UTC): seed 16005 has held feature rank 430 through step 210 (742 s); the built-in two-weighting attempts still have not emitted a plan. Started an independent 32-weighting sweep from the saved rank-430 plane set (`pairing_sweep.py`, log `pairing_sweep_23141_s25001.log`); first 13 independent GF(256) weightings did not produce a perfect pairing. The separate seed-20006 relation run reached 394/430 at 1,239 s and continues. No plan, exact-loader verification, or score claim yet.

Pairing sweep outcome (23:27 UTC): all 32 independent GF(256) weightings on the seed-23141 rank-430 plane set returned no perfect pairing (`pairing_sweep_s25001`, 20.1 s). The in-loop annealer has now held rank 430 through step 220 (778 s) and is still mutating/retesting relation spaces, with no plan. The seed-20006 run is at 394/430 after 1,265 s and continues. This bounds one fixed plane set's random-weighting sweep only; it does not rule out a changed relation space. Next method after current budgets: guided joint moves that force alternate compatible planes, then retry pairability.

Progress at 23:27 UTC: seed 16005 continues to hold rank 430 (step 235, 805 s) while pairing attempts still return no plan. Seed 16004 reached 395/430 (step 5,630, 1,292 s). The independent 32-weighting sweep remains a bounded negative only for its fixed rank-430 plane set.

Guided-plane continuation (23:29 UTC): started `guided_planes.py` seed 25002 from the saved rank-430 seed-23141 checkpoint, target 215 products, 1,750 s cap. It began at rank 430 with 3,149 planes and relation allocation `[20,14,20,20,21]`; early forced-plane trials preserve those relation dimensions. No plan has been emitted. The standard seed-16005 annealer remains at 430/430 through step 265 (892 s), with no `FOUND`. The seed-20006 annealer improved to 398/430 (step 6,215, 1,400 s). The separate 32-weighting fixed-plane sweep remains 0/32.

Progress at 23:30 UTC: the rank-430 annealer is still at 430 through step 285 (993 s) with no plan; guided plane search is at step 40 (84 s), rank 430, no plan. Seed 16004/20006 peaked at 399/430 after 1,489 s and is nearing its limit. Once it finishes, launch the preserved seed-24312 table/allocation (`initial rank 391`, `[21,13,19,20,22]`) as another distinct exact 215-product search.

Progress at 23:32 UTC: seed 16004 rose again, now at 401/430 (step 6,905; 1,566 s) with about 184 s remaining. Seed 16005 remains at rank 430 through step 295 (1,065 s), with no plan; guided-plane seed 25002 is at step 80 (169 s), rank 430, no plan. Keep all active branches through their budgets.

Seed-20006 outcome and next table (23:35 UTC): the seed-16004 search completed its 1,750 s budget at rank 402/430, no plan (bounded negative for that start/annealing run). Launched seed 16006 on the preserved padding/allocation seed 24312 (`[21,13,19,20,22]`), which starts at rank 392/430; log `pad24312_k3_215_s16006.log`. The lead seed-23141 search remains at 430 through step 335 (1,267 s), with no plan; guided-plane moves remain rank 430 through step 180 (371 s), no plan.

Progress at 23:36 UTC: seed 24312 rose from rank 392 to 400/430 in its first five steps (23 s). Seed 23141 remains at rank 430 through step 345 (1,308 s); guided-plane search is at step 200 (413 s), rank 430. Neither rank-430 path has emitted a product plan yet.

Progress at 23:38 UTC: seed 23141 remains at rank 430 through step 365 (1,416 s); the built-in paired search has not emitted a plan. Guided seed 25002 remains rank 430 through step 240 (501 s), with no plan. Seed 24312 remains active at rank 400 after step 5; its 11,553-plane search makes later updates substantially slower than the smaller-plane runs, but it is still consuming CPU and remains within its cap.

Progress at 23:39 UTC: the larger-plane seed 24312 search advanced to 414/430 by step 15 (195 s), after reaching 404 at step 10. The seed-23141 relation search is still holding 430 at step 375 (1,448 s), with no plan; guided search is at step 270 (566 s), rank 430, no plan. The next relation-search checkpoint to keep watching is seed 24312, since it is advancing quickly despite its heavier plane set.

Progress at 23:40 UTC: seed 23141 continues at rank 430 through step 385 (1,509 s), with no paired plan; its 1,750 s budget is nearing completion. Guided-plane search is at step 290 (609 s), rank 430, no plan. Seed 24312 remains at 414/430 after step 15; the next iteration is computationally expensive due its 11,553-plane candidate set, but the process remains CPU-active.

Progress at 23:41 UTC: seed 23141 remains at rank 430 through step 405 (1,615 s), no plan, with about 135 s left. Seed 24312 reached 415/430 at step 40 (325 s). Guided-plane seed 25002 remains at rank 430 through step 340 (718 s), no plan. After seed 23141 reaches its cap, try an explicit balanced 19-per-triple relation allocation from its best rank-430 checkpoint to change pairability.

Seed-23141 annealer outcome (23:44 UTC): seed 16005 used its full 1,750 s and held rank 430 through step 440, but never emitted a 215-term plan despite the built-in pairing attempts. This is a bounded negative for that relation space and seed, not nonexistence of a plan. From its saved rank-430 checkpoint, seed 16007 started with explicit `[19,19,19,19,19]` local relation allocation; the reallocated plane rank began at 178 and rose to 250 by step 5, so allow this new geometry its full run. The seed-24312 search is at 420/430 (step 60, 501 s), and guided-plane seed 25002 is at rank 430 through step 430 (891 s), no plan.

Progress at 23:45 UTC: seed 24312 reached rank 423/430 by step 75 (577 s), seven short of target. The balanced reallocation from the saved rank-430 checkpoint improved from 178 to 358/430 by step 260 (61 s), confirming that the redistribution changes plane geometry usefully; it remains in search. Guided-plane seed 25002 continues at rank 430 through step 460 (952 s), no product plan.

Progress at 23:46 UTC: seed 24312 has best 423/430 at step 80 (669 s), currently fluctuating at 421. Balanced checkpoint reallocation improved to 372/430 by step 645 (149 s). Guided-plane search has held rank 430 through step 500 (1,043 s) without a plan. The completed seed-23141 anneal remains a rank-430/no-plan bounded result.

Progress at 23:48 UTC: seed 24312 remains at best rank 423/430 through step 85 (772 s), seven short. The balanced checkpoint reallocation is at rank 372 through step 1,100 (251 s), currently plateaued. Guided-plane seed 25002 holds rank 430 through step 550 (1,142 s) without a plan. The rank-430 seed-23141 checkpoint remains saved for alternate allocation/plane construction.

Allocation screen from the rank-430 checkpoint (23:50 UTC): 128 random allocations screened against the saved seed-23141 relation spaces; best initial plane-feature rank was 403 at seed 26038, allocation `[21,21,13,19,21]`, across 11,413 planes. The stronger exact search is launched as seed 16008 (`realloc26038_k3_215_s16008.log`); initialization is still building its larger plane set. Concurrent status: seed 24312 is at 425/430 (step 100, 870 s), balanced `[19]*5` allocation at 374/430 (step 1,580, 361 s), guided-plane seed 25002 at rank 430 through step 600 (1,248 s), no plan.

Allocation outcomes at 23:50 UTC: the explicit balanced reallocation from the rank-430 checkpoint used its full 1,750 s and peaked at rank 374/430 without a plan (bounded negative for that allocation/seed). The random reallocation screen's seed 26038 exact search has reached 423/430 by step 5 (37 s). Seed 24312 reached 426/430 at step 105 (934 s). Guided-plane search remains at rank 430 through step 620 (1,299 s), no plan. The 26038 allocation is `[21,21,13,19,21]`; keep that and seed 24312 running.

Distinct triple-partition experiment (23:52 UTC): screened 128 random partitions of the 15 physical coordinates into five triples on the seed-23141 padding table, with 19 relations per triple. Best initial plane-feature rank was only 174 (seed 27091; 102 planes), far below the established partition, so this tested random-partition route is deprioritized. Concurrent searches: reallocation seed 26038 is at 429/430 by step 10 (60 s); seed 24312 is at best 428/430 by step 115 (993 s); balanced checkpoint reallocation is at 375/430 (step 2,030; 491 s); guided-plane seed 25002 remains rank 430 through step 650 (1,383 s), no plan.

Rank-target milestone for the new allocation (23:54 UTC): seed 16008 reached rank 430/430 at step 15 (211 s) on the seed-26038 allocation `[21,21,13,19,21]`. Its built-in paired-basis and exact finish attempts are now active; no loader plan has been emitted yet. Seed 24312 remains at best 428/430 (step 115, 993 s); balanced reallocation is at 379/430 (step 2,430, 602 s); guided search is at rank 430 through step 690 (1,489 s), no plan.

Pairing follow-up on the new allocation (23:55 UTC): seed 16008 remains at rank 430 after step 15; the in-loop pairing/finish has not emitted a plan. Started a separate 32-weighting sweep on this allocation's saved rank-430 plane set (11,500 planes); first 13 weightings did not find a perfect pairing, and the sweep continues. Seed 24312 remains at 428/430; balanced checkpoint reallocation is at 383/430 (step 2,645; 672 s); guided plane search remains rank 430 through step 710 (1,548 s), no plan.

Pairing screen outcome for allocation 26038 (23:56 UTC): all 32 independent weightings on its saved rank-430 plane set failed to produce a perfect pairing (`pairing_sweep_realloc26038_s26039`, 82.6 s). The in-loop search has moved to a neighboring rank-430 state by step 20 and continues its own pairing attempts; no plan. Guided search is at step 720 (1,582 s), rank 430, no plan. Seed 24312 remains the second near-target relation search at 428/430.

Progress at 23:57 UTC: seed 26038 is at rank 429 on step 25, with best 430 and continued built-in pair attempts; no plan. Seed 24312 is at 428/430 by step 120 (1,222 s). Balanced allocation climbed to 387/430 (step 2,975; 774 s). Guided seed 25002 is at rank 430 through step 750 (1,666 s) with no plan and is near its cap. Updated `search_public.py` to snapshot rank-target relation states every five steps for future pairing/guided continuation.

Guided-search outcome and reallocation follow-up (23:59 UTC): the original guided run from seed 23141 used its full 1,750 s at rank 430, no plan. Started guided seed 25003 from the stronger seed-26038 allocation checkpoint; it begins at rank 430 with 11,500 planes and allocation `[21,21,13,19,21]`. The updated script now snapshots rank-target states every 10 steps, and it already saved step 0. The standard seed-16008 reallocation search still holds rank 430 through step 30 (460 s); no product plan. Seed 24312 remains at best rank 428/430.

### Continuation update (2026-11-07 00:02 UTC)
Resumed the exact searches from the prior checkpoint. The seed-24312 padding/allocation search is at best 428/430 after 130 steps and 1,641 s of its 1,750 s budget, with no plan. The explicit balanced reallocation is plateaued at 387/430 (step 4,085; 1,138 s). The seed-26038 `[21,21,13,19,21]` exact search has held 430/430 through step 35 (614 s) with no plan; guided plane moves from that state remain 430/430 through step 40 (209 s).

Copied the guided run's step-30 rank-430 state and ran another independent 32-weighting matroid-parity sweep. It found no perfect pairing (`pairing_guided26038_step30_s26050.log`, 82.8 s). This is a bounded negative for that saved plane state. The guided search continues to alter its exact relation geometry, so its later checkpoints remain distinct experiments. No candidate plan, exhaustive-check result, or score claim has been produced.

### Pairability diagnostic and seed-24312 outcome (2026-11-07 00:06 UTC)
The seed-24312 exact search completed its 1,750 s budget at best rank 428/430 without a plan. This is a bounded negative for that padding/allocation/seed. The balanced `[19,19,19,19,19]` reallocation reached best rank 391/430 at 1,522 s and continues to its cap; the seed-26038 exact search remains at 430/430 through step 60 (1,152 s), and its guided search remains at rank 430 through step 140 (610 s), without a plan.

A targeted pairing diagnostic found that the one-pass GF(256) pairing sweep on the guided step-30 checkpoint was unsuccessful; a repeated-deletion variant had 0 nonsingular weighted matrices in 16 GF(256) trials. To reduce false negatives from the small extension field, added `pairing_gf16.py`, which tests weighted alternating matrices over GF(2^16) and can extract a matching if one is found. Two independent GF(2^16) weightings were singular on the guided step-30 plane set and two were singular on the later step-140 state. These are strong but bounded negatives for those saved plane sets; a rank-430 feature span alone still does not imply a 215-product plan. The guided run continues to mutate the relation geometry.

### New guided branch from the second padding table (2026-11-07 00:13 UTC)
The balanced `[19,19,19,19,19]` continuation used its full 1,750 s budget and peaked at rank 391/430, without a plan. The seed-24312 base itself peaked at 428/430. Started guided plane moves from that distinct seed-24312 rank-428 checkpoint (seed 25004); it begins with 11,419 planes and retains rank 428 through its first 20 steps. This can change both local relation geometry and plane choices, and will attempt pairing if it reaches rank 430.

The ongoing GF(2^16) monitor on guided seed 25003 has checked saved steps 190, 200, 210, and 220; each independent weighted alternating matrix was singular. The seed-26038 standard relation search is at rank 430 through step 70 (1,370 s), while its guided branch is at rank 430 through step 220 (890 s). All are search-stage results; no candidate plan or score improvement exists.

### Guided-search continuation (2026-11-07 00:14 UTC)
The seed-24312 guided branch is at step 520, current rank 427 and best rank 428/430 after 86 s; it has not reached the target rank or emitted a plan. The seed-26038 exact relation search is still at best 430 through step 85 (1,476 s), and guided seed 25003 is at 430 through step 250 (988 s), both without a plan. The GF(2^16) monitor tested steps 230, 240, and 250 on the guided seed-25003 line; all were singular. No exact product-count improvement exists.

### Expanded allocation screen and next exact search (2026-11-07 00:17 UTC)
Screened 256 more relation allocations from the seed-23141 rank-430 kernel checkpoint. The best initial plane-feature rank rose from 403 to 415 at seed 26210, allocation `[21,20,20,21,13]`, 11,355 planes (`realloc_rank_screen_256_s26128.log` and `realloc_rank_screen.json`). Launched the exact 215-product search on this allocation; its reconstructed initial rank is 418/430 (step 0), with the same allocation. This is the strongest new allocation screen so far and is now a live branch.

Seed-24312 guided plane moves improved to best rank 429/430 by step 1,160; current rank is 423. It remains one rank short and has not emitted a plan. The seed-26038 exact search remains at rank 430 through step 90 (1,576 s); guided seed 25003 remains rank 430 through step 280 (about 1,100 s). The GF(2^16) monitor has checked guided seed-25003 steps 260 and 270, also singular. No candidate or cost claim has changed.

### Two near-target branches (2026-11-07 00:18 UTC)
The new seed-26210 exact search jumped from its reconstructed initial rank 418 to rank 429/430 by step 5 (41.7 s); no plan has been emitted yet. The seed-24312 guided search also reached best rank 429/430, with current rank 426 by step 1,610. These are distinct states from the rank-430 seed-26038 family and are the strongest current branches; keep both through their budgets and pairability checks. The seed-26038 exact search remains at 430/430 at step 90; its guided branch is at 430 through step 300. GF(2^16) checks through guided step 300 remain singular.

### Seed-26210 reaches target rank (2026-11-07 00:20 UTC)
The exact search from allocation seed 26210 reached rank 430/430 at step 10 (238.5 s), triggering the built-in pairing/finish path; no plan has appeared yet. Its saved step-10 state was singular in one GF(2^16) weighting, and the checkpoint monitor is checking subsequent saved target states. The prior seed-16008 exact process has exited after reaching rank 430 by step 90; it left no `FOUND` plan or target candidate. This is a no-plan outcome for the observed run, with its last printed rank checkpoint at 1,576 s.

The seed-24312 guided branch remains best 429/430, currently 424 at step 2,480 (470 s). Guided seed 25003 remains at rank 430 through step 320 (1,284 s), no plan. No official candidate validation or cost improvement is available.

### Guided-best relation continuation started (2026-11-07 00:23 UTC)
Started a second exact relation search from the saved rank-429 best guided state for the seed-24312 padding table (seed 16010). Reconstructing/intersecting its relation spaces yields initial feature rank 427/430 and allocation `[20,13,20,20,22]`; it is now searching toward rank 430. A GF(2^16) monitor is attached to its target checkpoints. The seed-26210 run remains at rank 430 through step 20; its three checked target states (steps 10, 15, 20) have each been singular under one independent GF(2^16) weighting. The earlier seed-26038 best state also returned singular under two GF(2^16) weightings. The two guided branches and both exact searches continue; no plan has been emitted.

### GF(2^16) pairing extraction calibration (2026-11-07 00:26 UTC)
Validated the new large-field pairing/extraction path against the already-known baseline loader-3 relation checkpoint: rank 432, 346 planes, one nonsingular GF(2^16) weighting; repeated edge deletion produced exactly 216 terms and `finish()`'s exact mixed-tensor assertion passed (`pairing_gf16_found_k3_t216_s28001.npz`). This is a baseline reproduction only, not a score gain. The GF(2^16) singular screens on the rank-430 search states are therefore exercising the same field/matrix code successfully, while retaining their stated random-screen limitations.

Current searches: seed-26210 remains at rank 430 through step 30 (482 s); its target snapshots through step 30 were singular in one GF(2^16) weighting each. The seed-24312 guided-best exact continuation is rank 429 at step 10 (91 s), no plan. Guided seed 25003 is rank 430 at step 410 (1,652 s) and approaching its cap; guided seed 25004 has best 429 and current 421 at step 3,840. No loader plan or official cost claim has emerged.

### Pairability-rank objective experiment started (2026-11-07 00:36 UTC)
Added an exact GF(2^16) row-rank score for the weighted alternating matroid-parity matrix and screened 33 saved full-feature-rank states under the same deterministic weighting (seed 31111). Best saved score was 218/430 at guided seed-25003 steps 210–250; the baseline loader-3 checkpoint scores 432/432 under the same weighting. Started `guided_pairability.py` from step 210 (seed 29001), with initial feature rank 430 and parity-matrix rank 218. Unlike earlier guided runs, this search accepts relation-plane moves based on the parity-matrix rank after feature rank reaches 430; a full-rank score triggers exact GF(2^16) extraction and the tensor equality assertion.

This is a new search objective, not a candidate claim. Other live paths remain: seed-26210 exact search is at rank 430 through step 75, seed-24312 guided-best exact continuation reached rank 430 through step 45, and seed-24312 guided search has best rank 429/current 420 at step 7,190. Their parity monitors have not found a nonsingular weighted matrix so far. No loader plan or official score improvement exists.

Pairability-objective early progress (2026-11-07 00:37 UTC): `guided_pairability.py` raised the fixed-seed weighted parity-matrix rank from 218 to 224/430 by step 50 while preserving feature rank 430. It continues from the best saved relation state; no full pairing or loader plan has been found yet.

### Baseline-relation-preserving padding screen (2026-11-07 00:42 UTC)
Screened 64 affine padding completions while retaining all 93 valid baseline relation generators and adding two kernel relations to reach 95 total. The best initialized feature rank was 366/430 (seed 28137, allocation `[18,18,19,21,19]`, 280 planes), below the redistributed-allocation starts already tested; this bounded screen is not being promoted to an exact run. Its fixed-weight parity rank equaled 366, showing no pairing bottleneck for that smaller span.

The new parity-rank-guided search has improved its best score to 228/430 while maintaining target feature rank 430 (step 1,050); it continues. The seed-24312 guided search is at 1,728/1,750 s with best rank 429, no plan. The seed-26210 exact branch is rank 430 through step 80; the seed-24312 guided-best exact branch has rank 430 through step 65, with no plan from either.

### Second pairability-guided branch (2026-11-07 00:43 UTC)
The seed-25004 guided plane run used its full 1,750 s budget with best feature rank 429/430 and no target plan (bounded negative for that seed/checkpoint). Its guided-best exact continuation has reached rank 430 at steps 30–65; the saved step-65 state scores 228/430 under the same GF(2^16) weighting used by the first pairability-guided run. Started a second parity-rank-guided search from that distinct padding table/state (seed 29002, initial feature rank 430, parity rank 228). This gives two independent relation geometries to optimize under the same parity objective.

Pairability-objective progress (2026-11-07 00:47 UTC): the second guided run from the seed-24312 padding table raised the common-weight parity rank from 228 to 230/430 by step 650, with feature rank 430. The first guided run remains best 228/430. The 37-state common-weight rescreen is still running; no full pairing or 215-term plan has been emitted.

Pairability-guided milestone (2026-11-07 00:48 UTC): seed 29002 reached best weighted parity rank 236/430 at step 760; seed 29001 reached 230/430 at step 2,590. The seed-29002 run has since explored a temporary rank-418 state; its best checkpoint remains saved at rank 430 / parity rank 236. The 37-state archived-checkpoint scan completed with a best of 218/430, so these guided mutations have produced stronger parity-rank states. No full pairing or candidate plan has been emitted.

### Cross-batch Givens commutation and exact-table search (2026-11-07 01:02 UTC)
Applied the lead's new free lever: for each of the 14 boundaries at edge positions 4/5 through 69/70, swapped the adjacent disjoint `tree_edges` records and the same two `angle_words` columns. On all 1220 vectors, each one-swap schedule reconstructs bit-for-bit identical vectors; the official `evaluate_words` metrics are identical to baseline (`commute_boundary_screen.json`, `commute_boundary_screen.py`). This establishes the exact commutation for these schedules; no candidate circuit has been emitted yet.

The first short single-swap search exposed that four archived `base{k}` tensors (k=0,10,12,13) came from a different word-table snapshot. That partial screen was stopped. The corrected generator now reconstructs every affected loader's byte delta directly from `bundle/public_best/dfthcsos/submission.npz`, preserves cached padding only when its 1220 valid rows match, otherwise uses zero padding, and asserts the exact 1220-by-40 bit table (`commute_boundary_screen.py`). The corrected 28 one-swap loader searches are in progress with 8-second relation-search budgets each and targets one product below that loader's public count. The initial valid corrected screens remain far below target rank; these are brief screens, not infeasibility results. All 56 local patterns (no swap, left only, right only, both) are prepared in `commute_local_patterns.json` for the joint search.

Pairability searches remain active: seed 29001 is at feature rank 430/current weighted parity rank 210, best 230/430, about 1623/1750 search seconds; seed 29002 is at current feature rank 419, best 430 and parity best 236/430, about 1195/1750 seconds. No loader plan, full exact candidate check, or official improvement exists.

### Pairability-rank plateau and commutation search update (2026-11-07 01:21 UTC)
Both GF(2^16) pairability-guided branches used their full 1750-second budgets without finding a full pairing: seed 29001 peaked at 230/430 and seed 29002 at 236/430. A separate 16-weighting scan on the saved seed-29002 best state returned exactly 236/430 for all 16 coefficient seeds (`pairability_weight_seed_scan_s29002.json`). This is a bounded negative for coefficient-seed changes on that geometry; continue by changing the relation geometry or schedule.

All 28 one-swap relation screens are now complete: 26 first-pass runs and two successful k=4 retries after fixing a relation-capacity loop in coded-loader initialization. Relation restoration is capped by each exact kernel dimension; invalid cached mandatory relations are discarded, and target filling now raises if no independent relation remains. Boundary 24 is the strongest pair so far: loader 4's short exact screen reached rank 362/388; loader 5's saved exact checkpoint carries rank 376/388 (the last sampled log rank was 360/388; the saved checkpoint passed direct exact local-kernel checks). Longer target-194 searches for both loaders are running from those saved spaces. This is still a search-stage opportunity; no plan or cost improvement is established.

### Boundary-24 exact-search continuation (2026-11-07 01:22 UTC)
The longer exact relation searches have improved the same commuted schedule. Loader 5 reached rank 388/388 at step 235 and remains at target; loader 4 is at rank 380/388 by step 45. Both target 194 products and use exact tensor/kernel checks at each saved relation state. A GF(2^16) extraction screen on loader 5's saved target checkpoint tested 16 independent weightings; all matrices were singular (`pairing_gf16_s45255.json`). This is a bounded negative for that saved plane set, not for later relation geometries. All 28 one-swap cases have had a short exact relation screen, including the two retried k=4 cases. No `FOUND` line or candidate plan has appeared yet, so the projected one- or two-product savings remain unclaimed.

Continuation at 01:27 UTC: the loader-4 boundary-24 branch improved to best rank 383/388 at step 120 (about 290 search seconds); loader 5 remains at 388/388 through step 420 (about 290 seconds). Both long searches remain active. The previously screened loader-5 checkpoint is not evidence about the current mutated state; no product plan has been emitted.

The loader-5 search has since reached step 500. A second independent GF(2^16) screen on its step-490 target checkpoint tested another 16 weightings; all were singular (`pairing_gf16_s45256.json`). This is another bounded geometry-specific pairing negative; the exact relation search continues to alter the pairing space.


### Boundary-24 pairing screens and live continuation (2026-11-07 01:32 UTC)
The loader-5 relation search remains at feature rank 388/388 (latest saved target checkpoint step 720); loader 4 has improved to 387/388 (step 1,240). Each is still within its 1,750-second budget, and neither has emitted a product plan. A third and fourth independent 16-weighting GF(2^16) screen on loader-5 target checkpoints (steps 610 and 710; seeds 45257 and 45258) were both fully singular, with 5,921 and 5,899 planes respectively. Along with the earlier step-235 and step-490 checks, this is a bounded negative for four saved loader-5 plane sets. The ongoing exact relation search mutates its plane geometry; no general pairing impossibility follows.

The latest saved rank-388 checkpoint and every GF(2^16) screen use the exact boundary-24 tensor with valid rows reconstructed from the public NPZ; the exact-check assertions and 1220-address table checks remain in force. Both long searches continue. No candidate plan, exhaustive circuit check, or official score gain exists.


Loader 4 reached its 388/388 target at step 1,535; the saved step-1,555 target checkpoint was tested under 16 fresh GF(2^16) weightings (seed 45259). All were singular (`pairing_gf16_s45259.json`, 5.17 s). Its in-loop pairing attempts continue, as does loader 5's. This is one checkpoint-specific negative, not a bound on the later mutated states.


### Boundary-24 live search update (2026-11-07 01:40 UTC)
Loader 4 has maintained best feature rank 388/388 and current rank 388 at step 2,210 (1,102 search seconds). Loader 5 is back at 388/388 at step 1,330 (1,100 search seconds), with best rank 388. Two fresh GF(2^16) screens on saved target checkpoints, loader 4 step 2,195 / seed 45262 and loader 5 step 1,315 / seed 45263, each tested 16 weightings and found zero nonsingular matrices. No plan has been emitted; the exact searches remain active with their full configured budgets.


The step-2,195 loader-4 and step-1,315 loader-5 screens each used a saved rank-388 checkpoint and another 16 independent GF(2^16) weightings; both were fully singular (`pairing_gf16_s45262.json`, `pairing_gf16_s45263.json`). Current exact relation searches continue at target rank, with no found plan.


### Boundary-24 searches nearing their budgets (2026-11-07 01:44 UTC)
Loader 4 is at current and best rank 388/388 at step 2,435 (1,361 search seconds). Loader 5 is at current rank 387 and best 388/388 at step 1,620 (1,361 seconds). No `FOUND` output or loader plan has appeared. Both continue to their full 1,750-second limits; the next experiment is the remaining local-pattern screen, followed by schedule ranking and pairability-guided continuation for the strongest distinct geometry.


### Boundary-24 full-budget outcome and local-pattern sweep (2026-11-07 01:52 UTC)
Both boundary-24 exact relation searches completed their full 1,750-second budgets without `FOUND`. Loader 4 finished with best feature rank 388/388; loader 5 also repeatedly reached 388/388. Six independent 16-weighting GF(2^16) screens across loader-5 saved target states and three across loader 4 were singular. This closes these two particular exact-search seeds; it does not rule out other relation geometries or schedules.

Started `search_commute_extra_patterns.py` to fill the 28 missing local screens (`none` and `L1R1` patterns), each with an 8-second exact relation search. Its partial JSON screen file is checkpointed after each pattern. After all 56 local scores are available, `rank_commute_schedules.py` will score the full 16,384 schedule combinations as a heuristic, then the best distinct schedule will receive a long exact/pairability-guided search.


### Local-pattern completion and schedule ranking (2026-11-07 01:56 UTC)
All 28 zero-swap/both-neighbor screens completed; none emitted a loader plan (`commute_extra_search_screen.json`). Combined with the 28 one-boundary screens and k=4 retries, the exact local screen set covers all 56 loader/pattern combinations. The heuristic `rank_commute_schedules.py` evaluated all 16,384 boundary schedules from summed local best-rank/target-rank ratios. The top schedule is boundaries [14, 19, 24, 69], followed by [14, 19, 24], [24, 69], then [24]. These ranks are only 8-second screens, not feasibility proofs; the strongest new local entry is loader 3 with both adjacent swaps (boundaries 14 and 19), rank 416/430.

Started pairability-guided exact relation searches from the saved target-rank states for boundary 24 loaders 4 and 5 (`commute_pairguided_b24_k4.log`, seed 45264; `commute_pairguided_b24_k5.log`, seed 45265). Both initialize at feature rank 388/388; the fixed-seed GF(256) parity-rank scores start at 194/388 and 206/388, respectively. These optimize relation geometry toward pairing rather than only feature rank. No plan or candidate exists.


Pairability-guided progress (2026-11-07 01:58 UTC): loader 4 reached best fixed-weight parity rank 198/388 and loader 5 reached 210/388. Their current relation states are at feature ranks 386/388 and 384/388, respectively; moves that temporarily reduce feature rank are being explored and do not replace the saved best. Both 1,750-second runs continue.


Pairability-guided continuation (2026-11-07 02:01 UTC): after about 285 search seconds, the best fixed-seed pairability ranks remain 198/388 for loader 4 and 210/388 for loader 5. Their current feature ranks have temporarily dropped to 381 and 378; each retains a saved best rank-388 state. Neither has emitted a plan. These relation-geometry searches continue through their full budget.


A coefficient-weight scan on the current pairability-guided best snapshots tested 17 GF(2^16) stable-weight seeds per saved plane set. Loader 4 stayed at rank 198/388 for all 17; loader 5 stayed at 210/388 for all 17 (`pairability_weight_scan_commute_b24.log`). This is a bounded negative for changing field-weight seeds on these specific plane sets. The relation-geometry searches remain active.


Pairability-guided status at 02:07 UTC: both searches remain active at about 673 search seconds. Their best fixed-seed ranks remain loader 4 198/388 and loader 5 210/388; current feature ranks are 383/388 and 387/388. No complete pairing has appeared.


Pairability-guided status at 02:10 UTC: after roughly 856 search seconds each, loader 4 remains best 198/388 (current feature rank 381) and loader 5 remains best 210/388 (current feature rank 378). Neither has improved its best weighted parity score since the initial mutations; both retain their saved rank-388 best states and continue.


Pairability-guided status at 02:11 UTC: the two branches have used about 921 search seconds. Loader 4 is currently rank 377/388, best parity rank 198/388; loader 5 is rank 387/388, best parity rank 210/388. Their best parity ranks remain unchanged.


Pairability-guided status at 02:14 UTC: after about 1,073 search seconds, neither branch has exceeded its best parity rank (loader 4 198/388, loader 5 210/388). Loader 5 has returned to feature rank 388 but is currently at parity rank 188; loader 4 is at feature rank 385. The best target-rank states remain checkpointed.


Plane-selection screen (2026-11-07 02:18 UTC): for each saved best boundary-24 relation geometry, generated 32 independently seeded `planes_for` samples and measured the exact weighted GF(2^16) matrix rank using its guided pair seed. The loader-4 rank was 198/388 on all 32 samples; loader 5 was 210/388 on all 32 (`pairability_plane_seed_scan_k4_s62004.json`, `pairability_plane_seed_scan_k5_s62005.json`). No pairing or plan was found. Together with the 17-weighting scans, this indicates neither coefficient choice nor plane resampling helps those fixed relation bases; the live runs continue to change the relation geometry.


Pairability-guided status at 02:20 UTC: both runs have used about 1,456 search seconds. Loader 4 current feature rank is 382/388 and best parity rank is 198/388; loader 5 current rank is 386/388 and best parity rank is 210/388. No improvement or plan has been emitted.


### Pairability-guided boundary-24 outcome and loader-3 plan (2026-11-07 02:28 UTC)
Both 1,750-second pairability-guided runs completed without a full pairing or plan. Loader 4 peaked at weighted parity rank 198/388; loader 5 peaked at 210/388. On each saved geometry, 17 coefficient-weight seeds and 32 plane-generation seeds preserved that same rank, ruling out those seed-only changes for these fixed bases.

The schedule-ranking signal produced an immediate loader-3 plan for the two-neighbor pattern at boundaries 14 and 19: `commute_long_b14b19_k3found_k3_t215_s45303.npz`. The emitted 127-qubit circuit has 215 products and 291 CCX; the public loader has 216 products and 291 CCX, so the extra infrastructure CCX cancels the product saving. Exact verification passed for all 1,220 addresses in both directions with all 76 HMRs, clean workspace, and phase safety (`commute_b14b19_k3_emitted/exact_check.json`). It is a valid equal-cost loader decomposition, not an improvement.

Started a 214-product search from that exact relation checkpoint (seed 45305, target rank 428) and a long 194-product search for loader 4's two-neighbor pattern (boundaries 19/24, seed 45304). The loader-3 continuation is at rank 414/428 after its first 55 steps; loader 4 is at best rank 374/388 after 60 steps. Neither has emitted another plan yet.


Loader-3 target-214 continuation (2026-11-07 02:30 UTC): reached feature rank 428/428 at step 325 and has stayed there through step 380 (about 103 search seconds), but no product plan has emerged. Two GF(2^16) pairing screens on saved rank-428 states tested 8 and 16 weightings; all 24 were singular (`pairing_gf16_s45306.json`, `pairing_gf16_s45307.json`, 329 planes each). This is bounded to those saved plane sets; the exact search continues to mutate relation geometry. Loader 4's boundary-19/24 target-194 branch is at best rank 374/388 after 75 steps.


Continuation update at 02:32 UTC: loader 3 remains at target feature rank 428/428 through step 490 (208 search seconds), without a 214-product plan. A third GF(2^16) screen on a later saved target state tested 16 more weightings; all were singular (323 planes, seed 45308). Loader 4 remains at best rank 374/388.


### Loader-3 214-product component exact-check (2026-11-07 02:33 UTC)
The boundary-14/19 loader-3 search emitted `commute_long_b14b19_k3_t214found_k3_t214_s45305.npz` at step 550 (about 234 search seconds). Emission gives 214 products, 290 CCX, and 127 qubits. `commute_b14b19_k3_t214_emitted/exact_check.json` passes the local exact proof on all 1,220 addresses in both directions, with all 76 HMRs phase-safe and workspace clean. This saves one CCX versus public loader 3, but does not establish a whole-candidate cost or official verifier pass.

A 16-plane-seed scan on the immediately preceding target-rank relation checkpoint had best GF(2^16) rank 420/428 (no pairing); the built-in exact search later found the 214-term plan after further mutations. Started a baseline-count search for loader 2 under the boundary-14 right-swap table (`commute_schedule_b14_k2_baseline216`, seed 45402) and continue loader 4's boundary-19/24 194-product search as a separate schedule branch. The current viable partial schedule is boundaries 14/19; loaders 2 and 4 still need exact compatible circuits before whole-candidate verification.


Combined schedule exactness (2026-11-07 02:34 UTC): direct verification of the two simultaneous swaps at boundaries 14 and 19 confirms bitwise-identical decoded vectors (`max_abs_vector_delta=0.0`) and exact equality of official `evaluate_words` metrics, including lambda_eff 46.8935195217 (`commute_b14b19_schedule/verify.json`). This validates the selected schedule transformation; loaders 2 and 4 still need circuits for their changed delta tables.


Loader-search update at 02:36 UTC: loader 2's boundary-14 right-swap baseline-count search is at best rank 425/432 after step 1,070 (136 search seconds). Loader 4's boundary-19/24 target-194 search remains at best rank 374/388 after step 160 (574 seconds). Both stay active.


Loader-2 pairing status (2026-11-07 02:39 UTC): its boundary-14 right-swap search remains at feature rank 432/432 through step 1,890 (300 search seconds), targeting its public 216-product count. A 16-weighting GF(2^16) screen on a saved target state was singular in all trials; a separate 16-plane-seed scan gave the same weighted rank 410/432 on all plane samples. These are bounded negatives for the saved geometry. The long search continues; loader 4 remains at best rank 374/388 on its distinct boundary-19/24 table.


Loader-2 pairing follow-up (2026-11-07 02:41 UTC): the search remains at rank 432/432 through step 1,985 (about 395 search seconds). A second GF(2^16) screen on the newer saved state, step 1,975, found no nonsingular matrix in 16 weightings (312 planes, seed 45404). The loader-2 exact search and loader-4 target search remain active.


Loader-2 continuation at 02:43 UTC: the public-count boundary-14 search remains at feature rank 432/432 through step 2,145 (535 search seconds). A third 16-weighting GF(2^16) screen on a newer target checkpoint was also fully singular (seed 45405). Loader 4's boundary-19/24 target-194 search is at best rank 374/388 after step 245 (987 search seconds). No new plan has been emitted.


Loader-2 rank-screen update at 02:45 UTC: its exact search stays at 432/432 through step 2,310 (704 search seconds). A third GF(2^16) weighting screen (seed 45406) again found no nonsingular matrix; a 16-plane resampling scan under that weighting had rank 410/432 on every plane set. These tests cover the saved relation geometry only, which the live exact search continues to change. Loader 4 is at best rank 374/388 through step 280 (1,137 seconds).


Latest screen at 02:48 UTC: loader 2 remains at feature rank 432/432 through step 2,455; a fourth 16-weighting GF(2^16) screen on that later target checkpoint (seed 45407) found no nonsingular matrix. Loader 4 remains at best rank 374/388 through step 310. Both configured exact searches continue.


### Boundary-19/24 closeout; boundary-14/19 continuation (2026-11-07 02:56 UTC)
The loader-4 two-neighbor exact search (`commute_long_b19b24_k4`, seed 45304) consumed its 1,750-second budget without `FOUND`; its best feature rank was 374/388. This closes that seed and alternate schedule branch as a bounded negative. The 14/19 schedule still has the exact-checked loader-3 214-product, 290-CCX component, with loader 2 and loader 4 remaining.

Loader 2 under the boundary-14 right-only table (seed 45402, target 216 products) remains at rank 432/432 through step 2,970 (1,349 search seconds). A fifth independent GF(2^16) screen on its later rank-432 saved state (seed 45408, 16 weightings, 344 planes) found no nonsingular matrix (`pairing_gf16_b14_k2_s45408.log`). This is limited to that saved plane set; the exact relation search continues.

Started the schedule-compatible loader-4 boundary-19 left-only search (seed 45409, target 195 products) from `commute_single_b19_base4.npz` and the public loader-4 checkpoint. It reached rank 310/390 by step 105 (12.75 search seconds) and continues (`commute_schedule_b14b19_k4_baseline195.log`). No circuit has been emitted from this branch.


### Loader-2 exact-search closeout; pairability-guided continuation (2026-11-07 03:03 UTC)
The boundary-14 loader-2 baseline-216 exact search (seed 45402) used its full 1,750-second budget without `FOUND`. It repeatedly reached the target feature rank 432/432, including through step 3,460, but the in-loop pairing/finish path never emitted a plan. This closes that seed as a bounded negative. Started `guided_pairability.py` from its best saved rank-432 geometry (seed and pair seed 45410, target 216); it initializes at feature rank 432 and weighted parity rank 410/432 across 349 planes.

The schedule-compatible loader-4 boundary-19 left-only search (seed 45409) has advanced to best rank 386/390 at step 635 (about 444 search seconds), with no plan so far. Both pairability-guided loader 2 and exact loader 4 searches continue.


### Resumed pairability and loader-4 searches (2026-11-07 04:30 UTC)
The first loader-2 pairability-guided process (seed 45410) stopped after roughly 140 search seconds without a plan; its latest target checkpoint preserves feature rank 432 and parity rank 410/432. Restarted from that checkpoint as detached seed 45413, same fixed pair seed, with the full 1,750-second budget. It is at about 31 search seconds, rank 432/432, best parity rank 410/432.

The first loader-4 boundary-19-left process (seed 45409) stopped after about 581 search seconds without a plan; its best rank-386 checkpoint is intact. Restarted from that exact best checkpoint as detached seed 45414 with the full 1,750-second budget. It initializes at 386/390 and continues. These are resumptions, not full-budget negative results.


### Loader-4 alternate allocation screen (2026-11-07 04:31 UTC)
A brief 8-second screen of a balanced `27,27,27,27,27` relation allocation for the boundary-19 left-only loader-4 table reached rank 357/390 by step 30 (6.78 search seconds), below the resumed best-branch rank 386/390. Preserved as `commute_b19_alloc27_k4_screensearch_k4_s45415_best.npz` and `commute_b19_alloc27_k4_screen.log`; it is a low-priority start unless the current branch stalls.

At 04:31 UTC, the detached loader-2 pairability-guided retry (seed 45413) is at rank 432/432 and weighted parity rank 410/432 after about 95 search seconds. The detached loader-4 retry (seed 45414) has best rank 386/390 after about 83 search seconds. Both remain active.


### Loader-2 coefficient-seed screen (2026-11-07 04:32 UTC)
On the saved boundary-14 loader-2 target geometry, tested 16 independent stable GF(2^16) coefficient seeds (seeds 45417–45432) for one generated plane set of 330 planes. Every weighted parity matrix had rank 410/432 (`pairability_weight_scan_k2_b14.json`). This shows coefficient-seed changes do not help this saved geometry; the live relation search continues to mutate it. At the latest check, seed 45413 had current feature rank 428 and best pair rank 410 after about 168 search seconds; loader-4 seed 45414 remained best rank 386/390 after about 158 seconds.


### Loader-2 alternate allocation screen (2026-11-07 04:33 UTC)
An 8-second screen of target-216 allocation `[18,18,19,19,19]` under the boundary-14 table reached best rank 379/432 by 7.64 search seconds (`commute_b14_alloc1818191919_k2_screen.log`). This is substantially below the active geometry's 432/432 and is not promoted. The active loader-2 pairability-guided retry is currently at feature rank 426, best 432, parity rank 410 at its saved full-rank best; loader 4 remains best 386/390.


### Second loader-2 allocation screen (2026-11-07 04:35 UTC)
A second 8-second schedule-compatible loader-2 screen used initial allocation `[19,18,18,19,19]` (seed 45435). It started at rank 308/432 and peaked at 370/432 by 7.86 search seconds, also below the active rank-432 geometry. Retained as a bounded negative (`commute_b14_alloc1918181919_k2_screen.log`). The active pairability-guided retry is at current rank 426, best rank 432 and parity rank 410 after about 351 seconds; loader 4 is at rank 386/390 after about 337 seconds.


### Loader-2 GF(256) parity screen (2026-11-07 04:36 UTC)
Tested 16 independent random GF(256) alternating-matrix weightings on the saved 330-plane loader-2 boundary-14 target geometry. Fifteen had exact rank 410/432 and one had 408/432, so changing random GF(256) coefficients does not close its 22-dimensional deficit (`pairability_gf256_rank_k2_b14.json`). This is specific to the saved relation geometry. The live pairability-guided retry is at rank 429 with best feature rank 432 and best GF(2^16) parity rank 410 after about 427 seconds; loader-4 is at best rank 386/390 after about 414 seconds.


### Boundary-19-only schedule screen (2026-11-07 04:37 UTC)
As an alternate that leaves loader 2 untouched, screened loader 3 under boundary 19 only at its baseline 216-product target. The 8-second run (seed 45437) reached best rank 363/432 by step 60, far below target. This is a bounded short screen and currently less promising than the two-swap loader-3 component (rank 428/430 for 215 products, then exact 214-product plan). No long run started for this alternate.


### Pairability and boundary-19 search checkpoint (2026-11-07 04:40 UTC)
Loader 2 pairability-guided seed 45413 is at current feature rank 428 (best 432), best weighted parity rank 410/432, about 640/1,750 search seconds. Loader 4 left-only retry seed 45414 is currently rank 384, best 386/390, about 583/1,750 seconds. Neither has emitted a plan. Loader-4 RSS is about 257 MB and stable at this check.


### Half-budget checkpoint (2026-11-07 04:45 UTC)
Loader-2 pairability-guided seed 45413 has used about 919/1,750 search seconds: current feature rank 430, best feature rank 432, best weighted parity rank 410/432. Loader-4 boundary-19-left retry seed 45414 has used about 903/1,750 seconds: current rank 384 and best 386/390. Neither has emitted a plan; both detached processes remain active.


### Further allocation screen and active searches (2026-11-07 04:49 UTC)
A loader-4 retry-allocation screen from the saved rank-386 checkpoint, allocation `[28,27,27,27,26]`, peaked at rank 358/390 in 6.87 seconds; it is lower priority than the current resumed geometry (`commute_b19_k4_restartalloc2827272726_screen.log`). At about 1,170/1,750 search seconds, loader 2 seed 45413 remains best parity rank 410/432 (current feature rank 430); loader 4 seed 45414 remains best feature rank 386/390 (current rank 384). No plan has emerged.


### Late-budget checkpoint (2026-11-07 04:53 UTC)
After about 1,390 search seconds each, loader 2 seed 45413 has current feature rank 428, best rank 432, and best weighted parity rank 410/432; loader 4 seed 45414 has current rank 384 and best 386/390. Both remain active for the configured 1,750-second budgets and have emitted no plans.


### Searches nearing full budget (2026-11-07 04:55 UTC)
Loader 2 seed 45413 is at 1,540/1,750 search seconds, current feature rank 429, best 432, best parity rank 410/432. Loader 4 seed 45414 is at 1,509/1,750 seconds, current rank 384 and best 386/390. Neither has improved its best or emitted a plan; both continue through the remaining budget.


### Pairability run closeout; exact retries started (2026-11-07 04:59 UTC)
The detached loader-2 pairability-guided run (seed 45413) completed all 1,750 seconds without a plan. Its best feature rank was 432/432 and best weighted parity rank stayed 410/432; it spent most of the run below target feature rank. The full-budget loader-4 left-only retry (seed 45414) also ended without a plan, best rank 386/390.

Started a second loader-2 exact extraction search (seed 45440, target 216) from the saved rank-432 loader-2 pair-guided checkpoint; it initializes at 432/432. Started a second loader-4 exact search (seed 45441, target 195) from its best rank-386 checkpoint; it also initializes at rank 386/390. Both are detached with full 1,750-second budgets.


### Exact retry progress (2026-11-07 05:02 UTC)
Loader 2 exact seed 45440 has used about 200/1,750 search seconds, holding rank 432/432; no plan yet. Loader 4 exact seed 45441 has used about 178/1,750 seconds and is at rank 386/390; no plan yet. Both processes remain active and checkpointed.


### Loader-2 GF(256) screen on the second exact seed (2026-11-07 05:04 UTC)
Applied the reusable GF(256) rank screener to loader 2's seed-45440 target-rank checkpoint (432 feature rank, 311 planes). All 16 random coefficient matrices had rank 410/432 (`pairability_gf256_k2_s45442.json`), again ruling out coefficient-only changes for this checkpoint. The live exact search continues to mutate relation geometry. At this check seed 45440 is at 432/432 after 321 seconds; loader-4 seed 45441 is at rank 386/390 after 302 seconds.


### Second exact-search progress (2026-11-07 05:07 UTC)
Loader 2 seed 45440 remains at the full feature rank 432/432 through step 695 (about 475 search seconds), with no emitted plan. Loader 4 seed 45441 remains best at rank 386/390 through step 520 (about 437 seconds), also without a plan. Both full-budget retries continue.


### Loader-2 GF(256) screen on retry-2 checkpoint (2026-11-07 05:10 UTC)
A second independent loader-2 checkpoint from exact retry seed 45440 (step-850 rank 432/432, 316 planes) was screened under 16 GF(256) random weightings. Its best matrix rank was 404/432, lower than the prior saved geometry's 410/432 (`pairability_gf256_k2_s45443.json`). This is another geometry-specific pairing negative; exact search continues to mutate relation bases. At the latest check, retry-2 loader 2 was at rank 432 after 623 seconds; loader 4 was current rank 383, best 386/390 after 603 seconds.


### Retry-2 continuation (2026-11-07 05:14 UTC)
Loader 2 exact retry seed 45440 remains at rank 432/432 through step 1,160 (about 918 search seconds), without a plan. A fresh 16-weighting GF(256) screen on its saved target state again returned rank 404/432 for every trial (`pairability_gf256_k2_s45444.json`), matching its prior step-850 screen. Loader 4 seed 45441 is at current rank 385, best 386/390 after about 903 seconds. Both retries continue.


### Loader-4 target-194 screen (2026-11-07 05:16 UTC)
Screened a one-fewer-product target (194, rank 388) from the best boundary-19-left loader-4 checkpoint. It started at rank 265/388 and reached only 277/388 after 7.67 seconds, so this target is markedly less promising than the 195-product search, which starts at rank 386/390. No long target-194 run was started. The active target-195 retry is at rank 385, best 386/390 after about 963 seconds; loader-2 exact seed 45440 is at 432/432 after about 982 seconds.


### Retry-2 late-budget status (2026-11-07 05:19 UTC)
Loader 2 exact seed 45440 is at rank 432/432 through step 1,450 (about 1,194/1,750 seconds) without a plan. Loader 4 exact seed 45441 is at current rank 385 and best 386/390 through step 980 (about 1,179 seconds). Both remain active.


### Loader-2 best-state allocation variation (2026-11-07 05:22 UTC)
A brief allocation restart from loader 2's saved rank-432 target geometry tested `[19,18,18,19,19]` (seed 45446). Unlike the same allocation screened from the public checkpoint (rank 370/432), this best-state restart initialized at 417 and reached rank 421/432 in 7.82 seconds. This is the strongest alternate allocation screen so far and is queued for a full run when a CPU slot opens (`commute_b14_k2_restartalloc1918181919_screen.log`). The current seed-45440 exact search is at rank 432 after about 1,374 seconds; loader 4 seed 45441 is current rank 385, best 386/390 after about 1,357 seconds.


### Loader-2 baseline-product exact plan; loader-4 retry closeout (2026-11-07 05:29 UTC)
Loader 2 exact seed 45440 found a 216-product plan at step 2,210. Emission is 127 qubits and 292 CCX. The local exact proof passes all 1,220 addresses in both directions, all 76 HMRs, clean workspace, and phase safety (`commute_b14b19_k2_retry2_emitted/exact_check.json`). The public loader 2 is 291 CCX, so this component adds one CCX and does not offset the exact-checked loader-3 214-product saving of one CCX. No whole candidate is ready.

Loader 4 seed 45441 used its full 1,750-second budget without a plan; its best rank was 386/390. Started a loader-2 target-215 search (seed 45448) from the saved rank-432 geometry; it reached rank 360/430 at step 200 after about 22 seconds. Started another loader-4 target-195 search (seed 45449) from its best rank-386 checkpoint; it initializes at rank 384/390. Both use detached, full-budget processes.


### Target-215 / loader-4 retry-3 progress (2026-11-07 05:35 UTC)
Loader 2 target-215 seed 45448 is at current rank 380, best 381/430, about 330/1,750 search seconds. Loader 4 target-195 seed 45449 is current rank 384, best 385/390, about 316/1,750 seconds. Neither has emitted a plan; both continue.


### Loader-2 alternate allocation for target 215 (2026-11-07 05:38 UTC)
Tried growing the best target-216 alternate allocation to the 215-product target with `[19,19,18,20,19]` (seed 45450). Starting from the screen-best rank-421 checkpoint, this allocation initialized at 268/430 and reached only 288/430 after 7.78 seconds, so it is not promoted. The active target-215 run remains the stronger of these starts at best 384/430 after about 503 seconds; loader 4 target-195 retry 3 remains best rank 385/390 after about 485 seconds.


### Common-helper word-edit screen (2026-11-07 05:46 UTC)
Because the exact loader-2 plan needs one extra low helper relative to public (missing common mask 10), screened a direct word edit that restores the shared high-bit relation. Toggling parity in the commuted loader-2 output column at addresses 3, 7, 10, and 14 changes its low ANF support from mask 3 to mask 10 and restores five common masks. The nearest opposite-parity values still move those non-dead words substantially. The unmodified official `evaluate_words` reports `error_1=0.2062974` versus baseline `0.019999998`; `error_2` is unchanged at `0.02`. This minimum-change direct fix is rejected at word-metric stage (`wordedit_restore_common10_eval.json`); no refit was attempted on the far-out-of-tolerance table.

At the same check, target-215 loader-2 seed 45448 is best rank 385/430 after about 1,006 search seconds, and loader-4 seed 45449 is best rank 386/390 after about 993 seconds. Both remain active.


### Current search status (2026-11-07 05:48 UTC)
After about 1,116/1,750 search seconds, loader 2 target-215 seed 45448 is at current rank 383 and best 385/430. Loader 4 target-195 seed 45449 is at rank 386/390, its best so far, after about 1,101 seconds. Both continue without emitted plans.


### Full-budget retries and next relation allocation (2026-11-07 05:59 UTC)
The loader-2 target-215 search seed 45448 completed its full 1,750-second budget without a plan; best feature rank was 385/430. The loader-4 boundary-19-left target-195 retry seed 45449 also completed all 1,750 seconds without a plan, at best rank 386/390. A fresh short loader-2 screen with uniform allocation `[19,19,19,19,19]` reached only rank 335/430 in 8 search seconds, so that allocation is rejected for now. A fresh loader-4 pairing-seed screen preserved rank 386/390 after 8 seconds.

Restarted loader 2 as target-215 seed 45453 from its prior full-budget best checkpoint (initial rank 385/430), and loader 4 as target-195 seed 45454 from the saved rank-386 checkpoint. Both have full 1,750-second budgets and are detached, one CPU each. No candidate is ready; continue these searches and choose the next relation geometry from their results.


### Fresh retry rank improvement (2026-11-07 06:04 UTC)
Loader-2 boundary-14 target-215 seed 45453 improved from its starting saved rank 385 to rank 391/430 at step 3,025 (about 332/1,750 search seconds). This is its strongest target-215 state so far. Loader-4 seed 45454 remains at rank 386/390 after about 327 seconds. Both exact searches continue at one CPU each.


### Loader-2 incremental rank gain (2026-11-07 06:11 UTC)
Loader-2 target-215 seed 45453 completed 1,750 search seconds without a plan; its best rank was 392/430. The loader-4 boundary-19-only target-195 retry seed 45454 completed 1,750 seconds without a plan; best rank was 386/390. The latter is not compatible with the full [14,19] schedule. Full schedule screens for loaders 4/5 and the combined near-free table are next.


### Loader-table dependency audit (2026-11-07 06:12 UTC)
A direct recomputation against the authoritative `delta_k = batch_k XOR batch_(k-1)` definition exposed a missing dependency in the local commutation screens. Boundary 14 changes loaders 2, 3, and 4; boundary 19 changes loaders 3, 4, and 5. The complete [14,19] schedule therefore changes loaders 2–5. Loader-2 boundary-14 and loader-3 [14,19] plans use their correct tables. Loader-4 target-195 retries so far use boundary 19 only and are not compatible with the combined schedule; loader 5 has not been searched for it. No whole candidate was assembled or claimed.

Updated `make_commute_nearfree.py` to build all affected schedule-specific tensor inputs directly from the selected word table, with zero padding only in the 12 invalid addresses. Baseline [14,19] metrics match exactly and vectors have zero delta. The deep near-free table `deep_sparse_k3_t644` changes 20 cells with parent-amplitude-squared at most 1.67e-32; combined with [14,19], official metrics still match baseline and max vector delta is 1.22e-16. Full tensors 2–5 are ready in `commute_nf_deep644_b14b19/`. After the current jobs finish, screen this table, especially for loaders 4 and 5, and pursue full-budget searches from the strongest compatible checkpoints.


### Corrected full-schedule tensor generation (2026-11-07 06:17 UTC)
`make_commute_nearfree.py --variant baseline --boundaries 14,19 --out out/research/commute_b14b19_complete_baseline` generated the full [14,19] schedule tables for loaders 2–5. It uses zero values for only the 12 invalid padding addresses and recomputes each `C` tensor. The unmodified official `evaluate_words` metrics match baseline exactly, and reconstructed vectors are bitwise identical (`max_abs_vector_delta=0.0`). These are search inputs, not verified circuits.


### Deep near-free table composed with full schedule (2026-11-07 06:19 UTC)
Applied the already metric-preserving `deep_sparse_k3_t644` word table, then the [14,19] disjoint Givens swaps. Official `evaluate_words` retains the exact baseline lambda and errors; the reconstructed-vector delta is 1.22e-16. The 20 changed cells have maximum parent-amplitude-squared 1.67e-32. Correct full tensor inputs for loaders 2–5 are saved under `out/research/commute_nf_deep644_b14b19/`; exact relation screens are queued for the first freed CPU slot.


### Schedule-ranking scope correction (2026-11-07 06:24 UTC)
The historical 56-screen global ordering combined local variants that covered only the loader batch and its immediate predecessor/successor edge, while the authoritative delta definition shows an additional following-loader dependency. Its top schedules are not treated as reliable rankings. Patched the single-boundary screen generator and its runner to include all three affected loaders; the complete [14,19] schedule was independently rebuilt and checked above.


### Corrected-screen phase started (2026-11-07 06:28 UTC)
Loader-2 seed 45453 completed 1,750 seconds without a 215-product plan (best rank 392/430). Loader-4 seed 45454 completed 1,750 seconds on the boundary-19-only table without a plan (best rank 386/390), so its result is not used for the complete [14,19] schedule. The complete full-schedule and deep-near-free tensors for loaders 2–5 are ready. Starting bounded relation screens on the schedule-compatible loader-4 and loader-5 tables.


### Corrected loader-4/5 screens and active searches (2026-11-07 06:31 UTC)
On complete baseline [14,19] tables, 8-second screens reached 183/390 for loader 4 and 270/390 for loader 5. Combining the deep near-free table reached 186/390 and 290/390 respectively. The separate `combined_nearfree_k3_00` table preserves official metrics and has maximum edited parent-amplitude-squared 2.79e-32; its loader-4 screen reached 200/390 (then 207/390 at step 10 on a follow-up screen), better than the deep table. Started a full 1,750-second loader-5 target-195 search on the deep near-free table (seed 45459), now at best 365/390 after about 56 seconds, and a full loader-4 target-195 search on the combined near-free table (seed 45463), which exited before its budget at 1,006 seconds with best rank 336/390; its checkpoint is preserved for a restart. Loader-2/3 screens on the deep near-free table were low (328/430 and 312/426); those are bounded short screens.


### Full-schedule relation-rank progress (2026-11-07 06:33 UTC)
Loader-5 target-195 search seed 45459 on `deep_sparse_k3_t644` plus [14,19] reached best rank 371/390 after about 177 search seconds. Loader-4 target-195 seed 45463 on `combined_nearfree_k3_00` plus [14,19] reached rank 286/390 after about 44 seconds. Both remain active; these are the strongest corrected full-schedule starts so far.


### Search-step stall resolved (2026-11-07 06:39 UTC)
The two corrected full searches had a long interval without log lines while a high-rank plane computation ran. Both processes remained CPU-active, then resumed logging. Loader 5 is now at search time 443 seconds, best rank 371/390; loader 4 is at 227 seconds, best 336/390. Available memory recovered to about 1 GiB. Both continue.


### Full-budget search progress (2026-11-07 06:45 UTC)
Loader-5 deep-near-free search seed 45459 advanced to 852 search seconds at best rank 371/390. Loader-4 combined-near-free search seed 45463 remains at 684 search seconds and best rank 336/390 inside a long compute step. Both processes are CPU-active; memory is stable.


### Search clocks advance (2026-11-07 06:49 UTC)
Loader-4 combined-near-free search seed 45463 has advanced to 1,006 search seconds, best rank 336/390. Loader-5 deep-near-free seed 45459 remains at 852 seconds, best rank 371/390. Both processes remain active; available memory is about 344 MiB.


### Late-budget checkpoint (2026-11-07 06:50 UTC)
Loader-5 target-195 seed 45459 advanced to 1,187 search seconds, best rank 371/390. Loader-4 target-195 seed 45463 remains at 1,006 seconds, best rank 336/390. Both continue; memory has recovered to about 1 GiB available.


### Loader-4 process interruption (2026-11-07 06:52 UTC)
The loader-4 combined-near-free process seed 45463 exited before its configured 1,750 seconds; the log ends at step 75 and 1,006 search seconds without an error message or plan. Its saved rank-336/390 checkpoint is intact. The cause was not captured; process exit coincided with high memory usage while both searches ran. Loader 5 seed 45459 continues at 1,187 seconds, best rank 371/390. Restart loader 4 from the saved checkpoint after loader 5 completes.


### Loader-5 late-budget gain (2026-11-07 06:56 UTC)
Loader-5 target-195 seed 45459 advanced to best rank 375/390 at step 175 (about 1,513/1,750 search seconds). The loader-4 combined-near-free seed 45463 remains interrupted before budget at rank 336/390, with its best checkpoint preserved.


### Loader-5 near-target rank (2026-11-07 06:59 UTC)
The corrected loader-5 deep-near-free search reached rank 379/390 at step 180 (about 1,654/1,750 search seconds), with no plan emitted yet. Its saved best checkpoint is available if the final budget expires without an exact decomposition.


### Loader-5 checkpoint restart (2026-11-07 07:04 UTC)
Loader-5 seed 45459 exited before its configured 1,750-second budget without an exception in the log; the last printed state was rank 379/390 at 1,653.85 search seconds. The rank-379 best checkpoint is preserved. Restarted the same full-schedule deep-near-free branch as seed 45464 from that checkpoint with 1,200 search seconds, 32 sampled directions per step, and four pairing trials to reduce the long-step/runtime risk.


### Short-budget checkpoint restarts (2026-11-07 07:05 UTC)
Restarted loader 5 from its saved rank-379 checkpoint as seed 45464 and loader 4 from rank 336 as seed 45465. Each uses a 1,200-second budget, `sample=32`, and four pairing trials. Loader 5 initializes at 379/390; loader 4 is initializing from the compatible `combined_nearfree_k3_00` full-schedule base. Both are detached and active.


### Loader-4 restart deferred for memory (2026-11-07 07:07 UTC)
The simultaneous loader-4 seed-45465 restart exited during initialization without writing a first log record; no new checkpoint was produced. Its source checkpoint at rank 336/390 remains intact. Loader 5 seed 45464 is active from rank 379/390. The loader-4 restart will run alone after loader 5 completes to avoid memory contention.


### Loader-5 checkpoint continuation (2026-11-07 07:09 UTC)
Loader-5 seed 45464 is at step 25 and 271.59 search seconds, best rank 379/390. The process remains active with about 1.4 GiB available; loader 4 remains deferred until it exits.


### Loader-5 retry-2 progress (2026-11-07 07:13 UTC)
Loader-5 seed 45464 reached step 45 and 450.85/1,200 search seconds. The best remains rank 379/390, with allocation `[29,29,29,28,20]`. It continues as the only active search.


### Loader-5 retry-2 midpoint (2026-11-07 07:15 UTC)
Loader-5 seed 45464 is at step 55 and 607.77 search seconds, still best rank 379/390. Its allocation remains `[29,29,29,28,20]`; resident memory is about 580 MiB with roughly 1.1 GiB available.


### Loader-5 retry-2 late progress (2026-11-07 07:19 UTC)
Loader-5 seed 45464 advanced to step 70 and 826.31/1,200 search seconds, best rank 379/390. It remains the only active search; memory has recovered to roughly 1.4 GiB available.


### Loader-5 retry-2 approaches its budget (2026-11-07 07:21 UTC)
Loader-5 seed 45464 reached step 80 and 963.73/1,200 search seconds, best rank 379/390. It continues with stable memory; loader 4 remains queued for a solo restart after this run.


### Loader-5 retry-2 near-budget checkpoint (2026-11-07 07:23 UTC)
Loader-5 seed 45464 is at step 85 and 1,079.15/1,200 search seconds, with best rank still 379/390. It remains active with about 121 search seconds left.


### Loader-5 retry-2 closeout (2026-11-07 07:25 UTC)
The detached loader-5 retry-2 process is no longer present. Its log has no error or `FOUND` line; the last printed state is rank 379/390 at step 90 and 1,122.92 search seconds. The detached exit status was not captured. The best rank-379 checkpoint remains available. A solo loader-4 restart as seed 45466 is active; revisit loader 5 with another allocation or pairing seed after it.


### Loader-4 solo restart (2026-11-07 07:26 UTC)
Started loader-4 full-schedule target-195 seed 45466 from the preserved rank-336 combined-near-free checkpoint. It uses a 1,200-second budget, `sample=32`, and four pairing trials; this run is isolated to avoid memory contention.


### Session continuation and solo loader-4 search (2026-11-07 07:31 UTC)
Re-read `prompt.md`, the full briefing and lead notes, and this report. The lead notes remain timestamped 00:43 UTC and have no newer instructions. Checked the previously active loader-4 process: PID 23566 is alive and CPU-bound. It was initialized from the full [14,19] combined-near-free loader-4 rank-336 checkpoint, and at step 5 reached rank 341/390 after 247.31 search seconds. Its 1,200-search-second budget remains in progress. RSS has settled near 432 MiB, with about 1.2 GiB available. Continue monitoring; no loader plan has been emitted.


### Loader-4 solo search clears long step (2026-11-07 07:36 UTC)
The full-schedule combined-near-free loader-4 seed 45466 resumed logging at step 15 after a long compute step. Best rank remains 341/390; logged search time is 607.72/1,200 seconds. The process is CPU-active, RSS has fallen to about 1.08 GiB, and cgroup OOM counters did not increase. It remains isolated and continues within its full configured budget.


### Loader-4 search improves after memory-heavy step (2026-11-07 07:39 UTC)
Seed 45466 resumed after a long relation-plane computation and reached step 20, best rank 343/390 at 813.30/1,200 search seconds. RSS fell to 468 MiB and cgroup memory use to 766 MiB; no OOM events were added. The search remains active, with no plan emitted.


### Loader-4 near-budget checkpoint (2026-11-07 07:45 UTC)
Full-schedule combined-near-free loader-4 seed 45466 reached step 30 at 1,140.74/1,200 search seconds. Its current rank is 342 and best remains 343/390. No plan has been emitted. Process is alive; wait for the configured budget to finish and record the exit/final log.


### Loader-4 closeout and loader-5 lower-product branch (2026-11-07 07:51 UTC)
Loader-4 combined-near-free seed 45466 disappeared after its 1,200-second target-195 run without a `FOUND` line. Its last printed record is step 30, current rank 342, best 343/390, at 1,140.74 search seconds; no detached exit status or exception was captured. The rank-343 checkpoint is retained.

A 30-second loader-5 target-194 screen on the full-schedule deep-near-free base (seed 45467) reached best rank 353/388 with allocation `[29,29,29,29,21]`, and saved its checkpoint. An initial detached full-run launch produced no process or log record, so it was not counted as an experiment. Started a supervised solo 1,200-search-second continuation from the screen checkpoint as seed 45468. It reached rank 363/388 by step 30 and still holds that best through step 35 (187.86 search seconds), targeting 194 products against the public 195.


### Loader-5 target-194 early rank gain (2026-11-07 07:53 UTC)
Seed 45468 improved from its rank-352 initialization to 363/388 by step 30 (60.51 search seconds). Allocation is `[29,29,29,29,21]`; no plan has been emitted. RSS is about 946 MiB and available memory is roughly 774 MiB at this check. The solo 1,200-search-second run continues.


### Loader-5 target-194 long-step update (2026-11-07 07:54 UTC)
Seed 45468 reached step 35 at 187.86/1,200 search seconds, with current and best rank 363/388. This step took longer than the prior batch; the process remains CPU-active and RSS is about 287 MiB. No plan has been emitted.


### Loader-5 target-194 step-45 status (2026-11-07 07:55 UTC)
Seed 45468 has used 283.86 search seconds at step 45. Its current rank is 361 and best remains 363/388; allocation has shifted to `[29,29,29,28,22]`. The process remains active with about 1.4 GiB available; no exact plan has appeared.


### Loader-5 target-194 step-50 status (2026-11-07 07:57 UTC)
Seed 45468 reached step 50 at 383.10 search seconds, current rank 361 and best rank 363/388. The relation allocation remains `[29,29,29,28,22]`; RSS is about 265 MiB. No plan has been emitted.


### Loader-5 target-194 step-55 checkpoint (2026-11-07 07:59 UTC)
Seed 45468 reached step 55 at 451.31 search seconds. Best rank remains 363/388; no loader plan has been emitted. RSS is about 500 MiB, available memory about 1.2 GiB, with no new OOM events.


### Loader-5 target-194 step-60 status (2026-11-07 08:00 UTC)
Seed 45468 reached step 60 at 558.71 search seconds; current rank is 361, best 363/388. The process remains CPU-active with RSS about 190 MiB and has emitted no plan.


### Loader-5 target-194 step-70 checkpoint (2026-11-07 08:01 UTC)
Seed 45468 is at step 70 and 622.50 search seconds. Current rank is 361 and best remains 363/388, with allocation `[29,29,29,28,22]`. No plan has been emitted; the run remains stable.


### Loader-5 target-194 step-75 checkpoint (2026-11-07 08:03 UTC)
Seed 45468 reached step 75 at 758.86 search seconds. Current rank is 359, best 363/388; allocation returned to `[29,29,29,29,21]`. RSS is around 912 MiB and available memory about 817 MiB. No plan has been emitted.


### Loader-5 target-194 step-80 checkpoint (2026-11-07 08:05 UTC)
Seed 45468 reached step 80 at 887.68 search seconds. Its current rank is 361, best 363/388, allocation `[29,29,29,28,22]`. RSS has fallen to about 253 MiB; no plan has been emitted.


### Loader-5 target-194 step-85 status (2026-11-07 08:06 UTC)
Seed 45468 reached step 85 at 926.85 search seconds. Current rank is 359, best 363/388, allocation `[28,29,29,29,22]`. No plan has been emitted; RSS is about 278 MiB.


### Loader-5 target-194 step-90 status (2026-11-07 08:07 UTC)
Seed 45468 reached step 90 at 996.61 search seconds. Current rank is 358 and best remains 363/388. RSS is about 578 MiB with roughly 1.1 GiB available; no `FOUND` line or OOM event.


### Loader-5 target-194 near-budget checkpoint (2026-11-07 08:10 UTC)
Seed 45468 reached step 95 at 1,121.81/1,200 search seconds. Current rank is 358, best remains 363/388; no loader plan has been emitted. Process is active with about 1.1 GiB available.


### Loader-5 target-194 run closeout and alternate table screen (2026-11-07 08:12 UTC)
Loader-5 deep-near-free seed 45468 exited normally with status 0 after its 1,200-second search budget and no plan. Last printed record was step 95 at 1,121.81 search seconds, current rank 358, best 363/388; its best checkpoint remains saved.

The combined-near-free full-schedule loader-5 screen (seed 45469, target 194) used its 8-second budget, exit status 0, and reached only 178/388 from the public `checkpoint5.npz` allocation. This is a bounded negative for that table/allocation, so the deep-near-free table remains preferred for loader 5. Next: screen alternate 137-relation allocations from the deep-table rank-363 checkpoint.


### Allocation screens and t318 table branch (2026-11-07 08:18 UTC)
The t644 loader-5 target-194 run (seed 45468) completed with exit code 0, no plan, and best rank 363/388. The alternate combined-near-free loader-5 screen (seed 45469) peaked at 178/388. Tested alternate target-194 relation allocations from the t644 rank-363 checkpoint: `[28,28,28,28,25]` peaked at 212/388; `[29,29,28,28,23]` stayed at 275/388. A 64-trial random allocation screen (`screen_commuted_allocations.py`) peaked at rank 251/388 with `[29,27,29,29,23]` over 21,682 planes. These do not improve the starting geometry.

Generated the full [14,19] schedule bases for the distinct `deep_sparse_k3_t318` word table. It edits 20 batch-3 words, preserves official evaluate_words lambda/errors exactly, and reconstructed vectors differ from the commuted public schedule by at most 1.82e-16. Its loader-5 target-194 8-second screen (seed 45480) starts at rank 362/388, close to the t644 best 363. Started a full 1,200-search-second exact relation run from this screen state (seed 45481); initial record is step 0, rank 362, 69.81 search seconds. It remains active without a plan.


### Loader-5 t318 search step-5 checkpoint (2026-11-07 08:19 UTC)
Seed 45481 reached step 5 at 156.96 search seconds, current and best rank 362/388. The process remains CPU-active; RSS is about 590 MiB and roughly 1.1 GiB remains available. No plan has been emitted.


### Loader-5 t318 search step-15 update (2026-11-07 08:23 UTC)
Seed 45481 reached step 15 at 361.82 search seconds; best rank remains 362/388. A memory-heavy step completed and RSS fell to about 260 MiB. The run is active with no exact plan.


### Loader-5 t318 search step-20 status (2026-11-07 08:24 UTC)
Seed 45481 reached step 20 at 416.68 search seconds. Current and best rank remain 362/388; RSS is about 192 MiB. The run continues without an emitted plan.


### Loader-5 t318 search step-25 checkpoint (2026-11-07 08:25 UTC)
Seed 45481 reached step 25 at 454.24 search seconds; best remains 362/388. RSS is about 995 MiB and available memory about 711 MiB, with no OOM event. No plan has been emitted.


### Loader-5 t318 search step-30 status (2026-11-07 08:26 UTC)
Seed 45481 reached step 30 at 556.77 search seconds. Current and best rank remain 362/388; RSS is about 260 MiB after the large computation cleared. No plan has been emitted.


### Loader-5 t318 search step-35 checkpoint (2026-11-07 08:28 UTC)
Seed 45481 reached step 35 at 608.64 search seconds, still best 362/388. RSS is about 997 MiB and available memory about 725 MiB; no plan or OOM event.


### Loader-5 t318 search step-40 status (2026-11-07 08:29 UTC)
Seed 45481 reached step 40 at 710.22 search seconds, current and best rank 362/388. RSS is about 360 MiB. The relation-plane state has changed but rank has not improved; no plan has been emitted.


### Loader-5 t318 search step-45 checkpoint (2026-11-07 08:30 UTC)
Seed 45481 reached step 45 at 778.45 search seconds, with best rank unchanged at 362/388. RSS is about 249 MiB; no plan has been emitted.


### Loader-5 t318 search step-55 status (2026-11-07 08:31 UTC)
Seed 45481 reached step 55 at 854.63 search seconds, current and best rank 362/388. RSS is about 286 MiB. No plan has been emitted; the full-budget search continues.


### Loader-5 t318 search step-60 checkpoint (2026-11-07 08:32 UTC)
Seed 45481 reached step 60 at 906.75 search seconds; current and best rank remain 362/388. RSS is about 254 MiB, with no OOM event or plan.


### Loader-5 t318 search step-70 checkpoint (2026-11-07 08:34 UTC)
Seed 45481 reached step 70 at 1,009.50 search seconds; best remains 362/388. RSS is about 275 MiB, and no plan has been emitted.


### Loader-5 t318 search near-budget status (2026-11-07 08:35 UTC)
Seed 45481 reached step 85 at 1,095.00 search seconds, current and best rank 362/388. RSS is about 286 MiB; no exact plan has been emitted.


### Loader-5 t318 run closeout (2026-11-07 08:37 UTC)
The full-schedule t318 target-194 run (seed 45481) completed normally with exit code 0. It emitted no plan; best rank was 362/388 (last logged step 90, current rank 361, at 1,231.35 search seconds). Its best checkpoint remains available. Next, screen the combined near-free variant family for higher preserved-relation counts before another long search.


### 58-table near-free geometry screen started (2026-11-07 08:42 UTC)
Started `screen_nearfree_table_variants.py` on loader 5, target 194 products, using the t644 rank-363 checkpoint and the 58 aligned/near/linear/sparse/deep/combined-nearfree batch-3 tables. This rebuilds each full [14,19] loader-5 delta, intersects the checkpoint relations with that table's exact kernels, reapplies mandatory coded-loader relations, and scores exact plane-feature rank. Variants 1–2 both initialize at 362/388 with 344,867 planes; the screen is still running. This is initialization evidence only.


### Near-free table screen reaches rank 364 (2026-11-07 08:43 UTC)
At 27/58 variants, the exact loader-5 screen has found rank 364/388 on `aligned_k3_g2_n1_s1` and `combined_nearfree_k3_10`/`_13`, one above the t644 run's previous best. One variant produced 1.38 million planes, but memory returned to normal (about 171 MiB RSS) and no OOM event occurred. The screen continues; no plan or word-metric check for the best variant has yet been claimed.


### Near-free screen closeout and aligned-table run (2026-11-07 08:46 UTC)
The 58-variant full-schedule loader-5 relation/plane-rank screen completed normally in 202.33 seconds. Best rank was 364/388, tied across 14 variants; the saved top entry is `aligned_k3_g2_n1_s1` with allocation `[29,29,29,29,21]` and 344,839 planes.

Generated full [14,19] bases for this selected table. It changes eight batch-3 words, maximum changed parent-amplitude-squared 3.2524e-32, and official `evaluate_words` returns baseline lambda/error metrics exactly; reconstructed-vector delta is 2.55e-16. Started the solo loader-5 target-194 exact search as seed 45483, budget 1,200 search seconds. It is active (PID 25252/session 27021) and initializing; no plan has been emitted.


### Aligned-table loader-5 search initializes at 364 (2026-11-07 08:48 UTC)
Seed 45483 printed its first record at step 0, rank 364/388, after 68.82 search seconds. This matches the exact variant screen. RSS has fallen to about 283 MiB; the 1,200-second search continues without a plan.


### Aligned-table loader-5 search step-5 checkpoint (2026-11-07 08:49 UTC)
Seed 45483 reached step 5 at 150.91 search seconds, current and best rank 364/388. RSS is about 189 MiB and no plan has been emitted.


### Aligned-table loader-5 search step-10 checkpoint (2026-11-07 08:50 UTC)
Seed 45483 reached step 10 at 188.83 search seconds, best rank 364/388. RSS is about 995 MiB with about 731 MiB available; no OOM event or plan.


### Aligned-table loader-5 search step-15 status (2026-11-07 08:52 UTC)
Seed 45483 reached step 15 at 304.12 search seconds. Current and best rank remain 364/388; RSS is about 275 MiB after the memory-heavy iteration. No plan has been emitted.


### Aligned-table loader-5 search step-20 checkpoint (2026-11-07 08:53 UTC)
Seed 45483 reached step 20 at 341.51 search seconds, with current and best rank 364/388. RSS is about 998 MiB and available memory about 714 MiB; no OOM event or plan.


### Aligned-table loader-5 search step-25 checkpoint (2026-11-07 08:54 UTC)
Seed 45483 reached step 25 at 455.99 search seconds, current and best rank 364/388. RSS is about 275 MiB after another memory-heavy step; no plan has been emitted.


### Aligned-table loader-5 search step-30 status (2026-11-07 08:55 UTC)
Seed 45483 reached step 30 at 522.52 search seconds; current and best rank remain 364/388. RSS is about 286 MiB. No plan has been emitted.


### Aligned-table loader-5 search step-40 checkpoint (2026-11-07 08:58 UTC)
Seed 45483 reached step 40 at 675.22 search seconds. Current and best rank remain 364/388; RSS fell to about 275 MiB after a long computation. No plan has been emitted.


### Aligned-table loader-5 search step-50 status (2026-11-07 08:59 UTC)
Seed 45483 reached step 50 at 752.91 search seconds, current and best rank 364/388. RSS is about 286 MiB; no plan has been emitted.


### Aligned-table loader-5 search step-55 checkpoint (2026-11-07 09:00 UTC)
Seed 45483 reached step 55 at 790.82 search seconds, best rank 364/388. RSS is about 995 MiB and roughly 730 MiB available; the process remains active without a plan.


### Aligned-table loader-5 search step-65 status (2026-11-07 09:01 UTC)
Seed 45483 reached step 65 at 901.29 search seconds; current and best rank remain 364/388. RSS is about 285 MiB, and no plan has been emitted.


### Aligned-table loader-5 search step-70 checkpoint (2026-11-07 09:02 UTC)
Seed 45483 reached step 70 at 967.29 search seconds, with best rank still 364/388. RSS is about 258 MiB; no plan has been emitted.


### Aligned-table loader-5 search step-80 checkpoint (2026-11-07 09:04 UTC)
Seed 45483 reached step 80 at 1,029.20 search seconds, current and best rank 364/388. RSS is about 360 MiB and available memory about 1.3 GiB; no plan has been emitted.


### Aligned-table loader-5 search near-budget checkpoint (2026-11-07 09:05 UTC)
Seed 45483 reached step 90 at 1,104.18 search seconds, with best rank 364/388. RSS is about 213 MiB; no plan has been emitted.


### Aligned-table search retry with larger plane sample (2026-11-07 09:07 UTC)
The aligned-table seed 45483 completed with exit code 0 and no plan; best rank was 364/388 (last record step 95, current rank 364, at 1,190.39 search seconds). Its rank-364 checkpoint is preserved. Started a second full-budget target-194 search as seed 45484 from that state, increasing `sample` from 32 to 128 and `pair_trials` from 4 to 8. The process is active (PID 25639/session 59072) and initializing; no first log record or plan yet.


### Aligned-table retry-2 initialization (2026-11-07 09:09 UTC)
Seed 45484 printed its first record at step 0, rank 364/388, after 55.63 search seconds. RSS is about 257 MiB; the larger sample/pairing run is active without a plan.


### Aligned-table retry-2 step-5 checkpoint (2026-11-07 09:10 UTC)
Seed 45484 reached step 5 at 128.80 search seconds; current and best rank remain 364/388. RSS is about 261 MiB. No plan has been emitted.


### Aligned-table retry-2 long step clears (2026-11-07 09:14 UTC)
Seed 45484 reached step 10 at 412.02 search seconds, current and best rank 364/388. The large sample computation cleared and RSS fell to about 260 MiB. The run continues without a plan.


### Aligned-table retry-2 step-15 status (2026-11-07 09:15 UTC)
Seed 45484 reached step 15 at 435.96 search seconds; current and best rank remain 364/388. RSS is about 349 MiB. No plan has been emitted.


### Aligned-table retry-2 step-20 checkpoint (2026-11-07 09:17 UTC)
Seed 45484 reached step 20 at 559.65 search seconds; current and best rank remain 364/388. RSS is about 266 MiB, and no plan has been emitted.


### Aligned-table retry-2 step-25 status (2026-11-07 09:19 UTC)
Seed 45484 reached step 25 at 684.63 search seconds; best remains 364/388. RSS is about 276 MiB. No plan has been emitted.


### Aligned-table retry-2 long step clears (2026-11-07 09:23 UTC)
Seed 45484 reached step 30 at 908.06 search seconds, current and best rank 364/388. RSS is about 275 MiB after a long computation; no plan has been emitted.


### Aligned-table retry-2 step-40 checkpoint (2026-11-07 09:26 UTC)
Seed 45484 reached step 40 at 1,056.86 search seconds, with current and best exact plane-feature rank 364/388 and allocation `[29,29,29,29,21]`. No 194-product loader plan has been emitted. The supervised process remains active; its configured search budget is 1,200 seconds.


### Prepared deep-sparse table branch (2026-11-07 09:28 UTC)
Built the full [14,19] schedule for `deep_sparse_k3_t70` and generated loader bases 2–5. It changes 21 batch-3 cells, all with parent-amplitude-squared at most 2.7865e-32. `evaluate_words` gives identical lambda_eff, error2, Lambda, E_SOS, and E_gap to the commuted public schedule; error1 differs by 4.2e-17 from floating evaluation. Reconstructed-vector maximum absolute delta is 1.75e-16. This is metric/vector evidence only, not an official all-address verifier result.


### Aligned-table retry-2 closeout; deep-sparse search started (2026-11-07 09:31 UTC)
The 1,200-second-configured aligned-table retry (seed 45484, sample 128, pair_trials 8) exited normally with supervised exit code 0 and no `FOUND` line. Its last emitted record was step 40 at 1,056.86 search seconds, rank 364/388; the best checkpoint is preserved. This confirms a bounded negative for that starting relation state, table, and search settings.

Started loader-5 target-194 seed 45485 on the distinct `deep_sparse_k3_t70` table, using the rank-364 aligned-table retry checkpoint as its relation source, sample 32, pair_trials 4, and a 1,200-search-second cap. Its initialization reprojects to rank 363/388 (allocation `[29,29,29,29,21]`); the 58-variant rank-364 screen used a different initial checkpoint. The deep-sparse full-schedule bases and metric/vector checks are recorded above. The run is active and has not emitted a plan yet.


### Deep-sparse target-194 initialization (2026-11-07 09:30 UTC)
Seed 45485 initialized on `deep_sparse_k3_t70` at rank 363/388, allocation `[29,29,29,29,21]`, after 4.74 search seconds. This is one rank below the table-variant screen because the full search reprojects a different saved relation state. It is active without a plan.


### Deep-sparse target-194 step-15 checkpoint (2026-11-07 09:31 UTC)
Seed 45485 reached step 15 at 96.63 search seconds. Current rank fell to 361/388; best remains the initial 363/388. Allocation is `[29,29,29,29,21]`, RSS about 272 MiB, no OOM events and no loader plan. Continue through the configured search budget.


### Deep-sparse target-194 step-30 checkpoint (2026-11-07 09:33 UTC)
Seed 45485 reached step 30 at 179.03 search seconds; current rank is 361/388 and best remains 363/388. No plan has been emitted. This run remains active. A full-schedule loader-4 target-194 experiment is also untried: previous full-schedule loader-4 runs were target 195, so after the active loader-5 search I will evaluate whether a 194-product loader-4 branch offers a stronger rank start.


### Deep-sparse target-194 step-45 checkpoint (2026-11-07 09:34 UTC)
Seed 45485 reached step 45 at 261.73 search seconds. Current rank recovered to 362/388; best is still 363/388. Allocation remains `[29,29,29,29,21]`, RSS about 352 MiB. No exact plan has appeared. I prepared `screen_nearfree_loader4_variants.py` to adapt the exact variant screen to the full-schedule loader-4 delta and 194-product target; it is not running yet.


### Deep-sparse target-194 rank improvement (2026-11-07 09:37 UTC)
At step 50, seed 45485 improved its best plane-feature rank to 364/388 (current rank 364) at 370.03 search seconds. This matches the top rank from the prior variant screen. The process remains active, no `FOUND`/plan output has appeared, and RSS fell to about 228 MiB after the memory-heavy iteration.


### Deep-sparse target-194 step-60 checkpoint (2026-11-07 09:38 UTC)
Seed 45485 reached step 60 at 434.11 search seconds; current and best rank remain 364/388. No plan has been emitted. Process memory is stable at about 270 MiB and it continues.


### Deep-sparse target-194 step-65 checkpoint (2026-11-07 09:39 UTC)
The long step cleared and seed 45485 reached step 65 at 556.64 search seconds. Current and best rank remain 364/388; no plan has been emitted. Peak RSS during the step was about 984 MiB and fell to about 234 MiB after completion.


### Deep-sparse target-194 step-70 checkpoint (2026-11-07 09:40 UTC)
Seed 45485 reached step 70 at 580.78 search seconds, current and best 364/388, without a plan. Prepared the 58-table variant list `commute_nf_variants58.json` for the next full-schedule loader-4 exact rank screen; the screen will use the saved combined-near-free loader-4 target-195 state, then select a best table to test at target 194.


### Deep-sparse target-194 step-80 checkpoint (2026-11-07 09:41 UTC)
Seed 45485 reached step 80 at 679.62 search seconds, current/best rank 364/388. No plan has been emitted. The long step cleared; RSS is about 213 MiB.


### Deep-sparse target-194 step-85 checkpoint (2026-11-07 09:42 UTC)
Seed 45485 reached step 85 at 703.92 search seconds; current and best rank remain 364/388. No loader plan has appeared. The worker remains CPU-active with low RSS.


### Deep-sparse target-194 step-95 checkpoint (2026-11-07 09:43 UTC)
Seed 45485 reached step 95 at 801.36 search seconds. Current and best rank remain 364/388, with no plan. The long iteration cleared and RSS is about 284 MiB.


### Deep-sparse target-194 step-100 checkpoint (2026-11-07 09:44 UTC)
Seed 45485 reached step 100 at 856.91 search seconds, current/best rank 364/388. No plan has been emitted; RSS is about 316 MiB.


### Deep-sparse target-194 step-105 checkpoint (2026-11-07 09:45 UTC)
Seed 45485 reached step 105 at 913.10 search seconds. Current and best rank remain 364/388; no plan has appeared. RSS is about 274 MiB after the long plane computation cleared.


### Deep-sparse target-194 step-110 checkpoint (2026-11-07 09:46 UTC)
Seed 45485 reached step 110 at 952.08 search seconds, current/best rank 364/388. No plan has been emitted; the worker remains active at about 260 MiB RSS.


### Deep-sparse target-194 step-115 checkpoint (2026-11-07 09:47 UTC)
Seed 45485 reached step 115 at 992.34 search seconds. Current and best remain 364/388. No plan has appeared; the process is active and RSS is about 268 MiB.


### Deep-sparse target-194 rank improvement (2026-11-07 09:48 UTC)
Seed 45485 improved best rank from 364 to 370/388 at step 120 (1,081.16 search seconds); current rank is also 370. The target is now 18 rank points away. No `FOUND` line or plan has yet appeared; RSS is about 259 MiB.


### Deep-sparse loader-5 full-budget closeout (2026-11-07 09:49 UTC)
Seed 45485 completed normally with supervised exit code 0 after its configured 1,200-second search budget. It emitted no loader plan. Its last record was step 125 at 1,206.02 search seconds, best rank 370/388 (current 370); this is a bounded negative for this table/checkpoint/seed and a useful rank improvement over 364. No exact circuit was emitted or checked.

The next loader lever is the full-schedule loader-4 target-194 path. Previous loader-4 full-schedule searches targeted 195 products only; their best rank-343 checkpoint on `combined_nearfree_k3_00` is the source for a 58-table exact geometry screen, followed by a full target-194 search from its strongest variant.


### Loader-4 target-194 table and initialization screens (2026-11-07 09:51 UTC)
The 58-table exact loader-4 screen completed in 19.57 s. Best rank was 209/388, variant `linear_k3_g3_n2_s1`, allocation `[29,29,29,29,21]`. Built its full [14,19] loader bases: 15 changed words, max changed parent-amplitude-squared 2.9307e-32, lambda_eff/error2 unchanged, error1 differs by 1.5e-17, reconstructed-vector delta 1.66e-16. A production `search_public.py` 8-second screen using the full target-195 combined-near-free loader-4 checkpoint reprojected this table to rank 206/388 after 10.09 search seconds and exited 0 without a plan. The fixed allocation is far below target rank 388, so screening alternative feasible allocations before a long search.


### Loader-4 allocation-screen closeout and boundary-19/24 t70 screen (2026-11-07 09:57 UTC)
The 64-alternative allocation screen for the best [14,19] loader-4 target-194 table completed normally in 3.72 s. Its best rank was only 150/388 at allocation `[29,29,29,28,22]`, below the fixed allocation's production-start rank 206. The 8-second target-194 search on `deep_sparse_k3_t70` with boundaries 19/24 reprojected from the saved exact boundary-19/24 checkpoint, initialized at rank 272/388, and reached 327/388 by step 15 / 8.24 search seconds; no plan was emitted. This is better than the [14,19] start but still 61 rank points below the target. Prepared a 58-variant exact screen using the stronger boundary-19/24 loader-4 checkpoint to choose a table with better initial geometry.


### Boundary-19/24 variant comparison and loader-4 full search start (2026-11-07 10:00 UTC)
The 58-table exact screen on the boundary-19/24 loader-4 target-194 schedule completed in 5.38 s; best initialized rank was 302/388 for `combined_nearfree_k3_06` at allocation `[29,28,27,28,25]`. Its [19,24] full-schedule table changes 22 words, max parent-amplitude-squared 3.2524e-32; `evaluate_words` preserves lambda_eff, error2, Lambda, E_SOS, E_gap, error1 differs by 1.1e-16, and vector delta is 1.84e-16. A production 8-second search reached best rank 307/388. The `deep_sparse_k3_t70` table had a stronger production screen at rank 327/388 (step 15 / 8.24 search seconds), starting rank 272; its full schedule metrics were checked above. Starting a full 1,200-search-second target-194 loader-4 run on this t70 table, seed 45492, sample 32, pair_trials 4, from the saved rank-327 checkpoint.


### Boundary-19/24 loader-4 full search initialization (2026-11-07 10:01 UTC)
Seed 45492 initialized from the preserved rank-327 t70 checkpoint at rank 327/388 after 0.39 search seconds, allocation `[29,28,27,29,24]`. The 1,200-search-second relation search is active; no plan has been emitted.


### Boundary-19/24 loader-4 rank progress (2026-11-07 10:02 UTC)
Seed 45492 reached step 20 at 30.54 search seconds, improving best rank from 327 to 347/388. Current rank is 347; allocation is `[29,27,28,29,24]`. No plan has been emitted; RSS is about 517 MiB.


### Boundary-19/24 loader-4 rank improvement (2026-11-07 10:04 UTC)
Seed 45492 reached step 25 at 110.94 search seconds and improved best rank from 347 to 368/388 (current rank 368). Allocation shifted to `[29,29,28,29,22]`. The long plane computation cleared with RSS about 258 MiB; no plan has been emitted.


### Boundary-19/24 loader-4 step-30 checkpoint (2026-11-07 10:05 UTC)
Seed 45492 reached step 30 at 148.62 search seconds, current and best rank 370/388. This is two points above the step-25 best; no loader plan has appeared. RSS is about 250 MiB.


### Boundary-19/24 loader-4 step-40 checkpoint (2026-11-07 10:06 UTC)
Seed 45492 reached step 40 at 215.58 search seconds, current rank 370/388 and best still 370. No plan has appeared. The memory-heavy computation completed and RSS is about 107 MiB.


### Boundary-19/24 loader-4 step-65 checkpoint (2026-11-07 10:08 UTC)
Seed 45492 reached step 65 at 303.72 search seconds, current and best rank 370/388. Best rank has not improved since step 30. RSS is about 114 MiB; no plan has appeared and the full search continues.


### Boundary-19/24 loader-4 step-75 checkpoint (2026-11-07 10:09 UTC)
Seed 45492 reached step 75 at 358.52 search seconds, current/best rank 370/388. No new rank or plan; RSS is about 250 MiB and search remains active.


### Boundary-19/24 loader-4 step-80 checkpoint (2026-11-07 10:10 UTC)
Seed 45492 reached step 80 at 409.15 search seconds. Current/best rank remains 370/388; no plan has been emitted. RSS is about 555 MiB; no OOM event.


### Boundary-19/24 loader-4 step-85 checkpoint (2026-11-07 10:12 UTC)
The long plane computation cleared. Seed 45492 reached step 85 at 570.90 search seconds, current/best rank 370/388; the best remains unchanged. No plan has been emitted. RSS is about 513 MiB and the search continues.


### Boundary-19/24 loader-4 step-90 checkpoint (2026-11-07 10:13 UTC)
Seed 45492 reached step 90 at 657.05 search seconds. Current and best rank remain 370/388; no plan has been emitted. RSS fell to about 178 MiB after the long plane computation.


### Boundary-19/24 loader-4 step-100 checkpoint (2026-11-07 10:15 UTC)
Seed 45492 reached step 100 at 722.98 search seconds. Current rank returned to 370/388 and best remains 370; no plan has appeared. RSS is about 212 MiB.


### Boundary-19/24 loader-4 step-110 checkpoint (2026-11-07 10:17 UTC)
Seed 45492 reached step 110 at 784.81 search seconds, current/best rank 370/388. No plan has appeared. The next plane computation is memory-heavy (about 858 MiB RSS) but still within limits and CPU-active.


### Boundary-19/24 loader-4 step-120 checkpoint (2026-11-07 10:18 UTC)
Seed 45492 reached step 120 at 922.98 search seconds. Current and best rank remain 370/388, no plan. RSS is about 278 MiB after the long computation cleared; approximately 277 search seconds remain in the configured budget.


### Boundary-19/24 loader-4 step-125 checkpoint (2026-11-07 10:19 UTC)
Seed 45492 reached step 125 at 981.51 search seconds, current/best rank 370/388. No plan has appeared. About 219 search seconds remain; RSS is about 218 MiB.


### Boundary-19/24 loader-4 full-run closeout and larger-sample retry (2026-11-07 10:22 UTC)
The 1,200-second target-194 search seed 45492 on `deep_sparse_k3_t70` completed normally with exit code 0 and no plan. Best rank was 370/388; the last emitted record was step 135 at 1,180.53 search seconds, current/best 370. The saved rank-370 exact-kernel checkpoint remains available.

Started retry seed 45493 from that checkpoint with `sample=128`, `pair_trials=8`, target 194, and a 1,200-search-second budget to explore more plane choices from the plateau. This run is active without a plan.


### Boundary-19/24 loader-4 sample-128 retry initialization (2026-11-07 10:23 UTC)
Seed 45493 initialized from the saved rank-370 state at rank 370/388 after 4.84 search seconds, allocation `[29,29,29,29,21]`. The larger sample computation is active with RSS about 954 MiB; no plan has appeared.


### Boundary-19/24 sample-128 retry step-5 checkpoint (2026-11-07 10:30 UTC)
Seed 45493 reached step 5 at 334.36 search seconds. Current and best rank remain 370/388; larger plane sampling has not improved the best yet. RSS is about 593 MiB and the process remains active.


### Boundary-19/24 sample-128 retry step-10 checkpoint (2026-11-07 10:43 UTC)
Seed 45493 reached step 10 at 619.66 search seconds. Current and best rank remain 370/388; no plan. RSS is about 973 MiB during the sample computation, below the cgroup cap, with no OOM events.


### Boundary-19/24 sample-128 retry closeout; combined-table search start (2026-11-07 10:56 UTC)
The larger-sample retry seed 45493 exited normally with supervised code 0 and no `FOUND` line. Its best remained rank 370/388; last emitted record was step 10 at 619.66 search seconds. The later large-sample iteration was unusually expensive, and the final state did not improve the saved checkpoint.

The next distinct full-schedule table is `combined_nearfree_k3_06` on boundaries 19/24. Its 22 changes have max parent-amplitude-squared 3.2524e-32; official `evaluate_words` preserves lambda_eff and error2, with error1 differing by 1.1e-16 and reconstructed-vector delta 1.84e-16. Production screen reached 307/388. Starting a 1,200-search-second loader-4 target-194 run from its best checkpoint, seed 45494, sample 32, pair_trials 4.


### Combined-nearfree loader-4 run initialization (2026-11-07 10:57 UTC)
Seed 45494 initialized at rank 312/388, then reached best rank 358/388 by step 10 at 3.61 search seconds. Current and best are 358; allocation `[29,28,28,28,24]`. The full search is active without a plan.


### Combined-nearfree loader-4 rank progress (2026-11-07 10:58 UTC)
Seed 45494 reached step 45 at 41.32 search seconds and improved best rank from 358 to 366/388 (current 366). Allocation is `[29,28,28,29,23]`, RSS about 81 MiB. No plan has appeared; the full run continues.


### Combined-nearfree loader-4 step-60 checkpoint (2026-11-07 11:00 UTC)
Seed 45494 reached step 60 at 105.71 search seconds. Current and best rank are 367/388; no plan has appeared. RSS is about 89 MiB and the full search continues.


### Combined-nearfree loader-4 rank improvement (2026-11-07 11:01 UTC)
Seed 45494 reached step 70 at 133.97 search seconds with current rank 368 and best rank 369/388 (the improvement occurred between the logged 60/65 states). No plan has appeared. RSS is about 165 MiB.


### Combined-nearfree loader-4 step-90 checkpoint (2026-11-07 11:02 UTC)
Seed 45494 reached step 90 at 196.65 search seconds, current rank 368/388 and best rank 369. No plan has appeared. RSS is about 96 MiB; the search continues.


### Combined-nearfree loader-4 step-115 checkpoint (2026-11-07 11:04 UTC)
Seed 45494 reached step 115 at 275.43 search seconds, current/best rank 369/388. No plan has appeared; RSS is about 103 MiB and the configured search continues.


### Combined-nearfree loader-4 step-130 checkpoint (2026-11-07 11:05 UTC)
Seed 45494 reached step 130 at 306.47 search seconds, current/best rank 369/388. No plan has appeared. RSS is about 106 MiB; the full search continues.


### Combined-nearfree loader-4 step-160 checkpoint (2026-11-07 11:07 UTC)
Seed 45494 reached step 160 at 386.01 search seconds, current and best rank 369/388. No plan has appeared. RSS is about 260 MiB and the full-budget search remains active.


### Combined-nearfree loader-4 rank improvement (2026-11-07 11:08 UTC)
Seed 45494 improved best rank from 369 to 370/388 at step 165 (410.60 search seconds); current rank remains 370 through step 175 (423.78 s). No plan has appeared. RSS is about 118 MiB.


### Combined-nearfree loader-4 step-200 checkpoint (2026-11-07 11:09 UTC)
Seed 45494 reached step 200 at 496.70 search seconds, current and best rank 370/388. No plan has appeared. RSS is about 125 MiB; the run remains active.


### Combined-nearfree loader-4 step-230 checkpoint (2026-11-07 11:10 UTC)
Seed 45494 reached step 230 at 578.75 search seconds, current and best rank 370/388. No plan has appeared. RSS is about 171 MiB; the process remains active.


### Combined-nearfree loader-4 step-245 checkpoint (2026-11-07 11:11 UTC)
Seed 45494 reached step 245 at 634.41 search seconds, current/best rank 370/388. No plan has appeared; RSS is about 171 MiB and the process remains active.


### Combined-nearfree loader-4 step-275 checkpoint (2026-11-07 11:12 UTC)
Seed 45494 reached step 275 at 723.15 search seconds, current and best rank 370/388. No plan has appeared. RSS is about 138 MiB; roughly 477 search seconds remain.


### Combined-nearfree loader-4 step-300 checkpoint (2026-11-07 11:13 UTC)
Seed 45494 reached step 300 at 771.23 search seconds, current and best rank 370/388. No plan has appeared. RSS is about 172 MiB; approximately 429 search seconds remain.


### Combined-nearfree loader-4 step-330 checkpoint (2026-11-07 11:14 UTC)
Seed 45494 reached step 330 at 835.97 search seconds, current/best rank 370/388. No plan has appeared. RSS is about 171 MiB; around 364 search seconds remain.


### Combined-nearfree loader-4 step-360 checkpoint (2026-11-07 11:15 UTC)
Seed 45494 reached step 360 at 918.67 search seconds, current and best rank 370/388. No plan has appeared. RSS is about 145 MiB; around 281 search seconds remain in the configured run.


### Combined-nearfree loader-4 step-390 checkpoint (2026-11-07 11:16 UTC)
Seed 45494 reached step 390 at 992.62 search seconds, current/best rank 370/388. No plan has appeared. RSS is about 148 MiB; about 207 search seconds remain.


### Combined-nearfree loader-4 step-415 checkpoint (2026-11-07 11:17 UTC)
Seed 45494 reached step 415 at 1,077.48 search seconds, current/best rank 370/388. No plan has appeared; RSS is about 154 MiB and around 123 search seconds remain.


### Combined-nearfree loader-4 step-440 near-budget checkpoint (2026-11-07 11:18 UTC)
Seed 45494 reached step 440 at 1,151.98 search seconds, current/best rank 370/388. No plan has appeared. RSS is about 260 MiB and approximately 48 search seconds remain.


### Combined-nearfree full-run closeout and new-seed restart (2026-11-07 11:19 UTC)
The 1,200-second target-194 search seed 45494 completed normally with exit code 0 and no `FOUND` line. It plateaued at best rank 370/388; its last record was step 450 at 1,198.92 search seconds. The rank-370 checkpoint is preserved. Starting seed 45495 from that checkpoint with sample 32 and pair_trials 4 for a fresh 1,200-search-second relation trajectory.


### Combined-nearfree new-seed retry initialization (2026-11-07 11:20 UTC)
Seed 45495 initialized from the saved rank-370 state at rank 370/388 after 1.27 search seconds, allocation `[29,28,28,29,23]`. It is active with no plan.


### Combined-nearfree retry rank gain (2026-11-07 11:21 UTC)
Seed 45495 improved best from 370 to 371/388 by step 5 (22.78 search seconds), then held 371 through step 10 at 35.45 seconds. RSS is about 84 MiB; no plan has appeared.


### Combined-nearfree retry step-35 checkpoint (2026-11-07 11:22 UTC)
Seed 45495 reached step 35 at 90.54 search seconds; current and best rank remain 371/388. No plan has appeared. RSS is about 89 MiB.


### Combined-nearfree retry step-80 checkpoint (2026-11-07 11:24 UTC)
Seed 45495 reached step 80 at 161.74 search seconds, current and best rank 371/388. No plan has appeared; RSS is about 106 MiB.


### Combined-nearfree retry step-95 checkpoint (2026-11-07 11:25 UTC)
Seed 45495 reached step 95 at 247.38 search seconds; current rank is 370 and best remains 371/388. No plan has appeared. RSS is about 260 MiB.


### Combined-nearfree retry step-110 checkpoint (2026-11-07 11:26 UTC)
Seed 45495 reached step 110 at 313.14 search seconds, current rank 370 and best 371/388. No plan has appeared; RSS is about 260 MiB.


### Combined-nearfree retry step-125 checkpoint (2026-11-07 11:27 UTC)
Seed 45495 reached step 125 at 371.73 search seconds, current rank 370 and best 371/388. No plan has appeared; RSS is about 261 MiB.


### Combined-nearfree retry step-150 checkpoint (2026-11-07 11:28 UTC)
Seed 45495 reached step 150 at 447.80 search seconds, current and best rank 371/388. No plan has appeared; RSS is about 260 MiB.

### Combined-nearfree retry step-200 checkpoint (2026-11-07 11:13 UTC)
Seed 45495 reached step 200 at 584.44 search seconds; current/best rank remains 371/388, with no plan. RSS is about 254 MiB and the process remains CPU-active within its 1,200-second budget. This is one rank above the earlier full runs but still 17 short of the required relation rank.

### Combined-nearfree retry step-245 checkpoint (2026-11-07 11:15 UTC)
Seed 45495 reached step 245 at 718.94 search seconds; current/best rank remains 371/388 and no plan has appeared. The next screen is being generalized to test the other loader-4-relevant commute subsets (boundaries 14, 19, 24) jointly with the existing soft-word tables, since prior full searches all reused one two-boundary geometry and stalled below target.

### Combined-nearfree retry step-290 checkpoint (2026-11-07 11:16 UTC)
Seed 45495 reached step 290 at 806.72 search seconds; current/best rank remains 371/388, no plan, and RSS is about 146 MiB. Approximately 393 search seconds remain. The persistent plateau makes a different commute subset or a changed relation allocation preferable to another identical-seed retry.

### Combined-nearfree retry step-315 checkpoint (2026-11-07 11:18 UTC)
Seed 45495 reached step 315 at 863.27 search seconds; current/best rank remains 371/388. No plan has appeared and RSS is about 195 MiB. Roughly 337 search seconds remain. The generalized schedule screen script is ready and syntax-checked; it will compare the seven nonempty subsets of boundaries 14/19/24 against all 58 soft-table variants, saving a production-ready base with the best exact-rank screen.

### Combined-nearfree retry step-340 checkpoint (2026-11-07 11:19 UTC)
Seed 45495 reached step 340 at 956.01 search seconds, still current/best rank 371/388 without a plan. RSS is about 167 MiB. Approximately 244 search seconds remain; rank has plateaued since step 5.

### Combined-nearfree retry step-350 checkpoint (2026-11-07 11:20 UTC)
Seed 45495 reached step 350 at 980.68 search seconds. It remains at best rank 371/388 with no plan, about 219 configured search seconds left. No memory pressure is present (roughly 254 MiB RSS).

### Combined-nearfree retry step-370 checkpoint (2026-11-07 11:21 UTC)
Seed 45495 reached step 370 at 1,046.81 search seconds; current/best rank remains 371/388, no plan. RSS is about 166 MiB with around 153 configured search seconds remaining. The next action is to close out this run and screen all subsets of the loader-4-relevant commute boundaries against the soft-table set.

### Combined-nearfree retry step-405 checkpoint (2026-11-07 11:22 UTC)
Seed 45495 reached step 405 at 1,123.51 search seconds; best rank remains 371/388, no plan. About 76 seconds remain in its budget. This will close the second independent search trajectory on the same combined-nearfree table; next is the broader schedule screen, rather than a third identical trajectory.

### Combined-nearfree retry late rank gain (2026-11-07 11:23 UTC)
Seed 45495 improved to rank 372/388 at step 415 (1,157.79 search seconds) and held it through step 420 / 1,170.63 seconds. No plan yet; approximately 29 search seconds remain. This is the strongest run on the table so far but remains 16 rank short of target.

### Combined-nearfree loader-4 retry closeout (2026-11-07 11:24 UTC)
Seed 45495 completed normally with exit code 0. It peaked at rank 372/388 at step 415 / 1,157.79 search seconds, ended at rank 370, and emitted no plan. This is a one-point improvement over the previous seed’s rank 371, but still leaves 16 rank points to the target; the saved best state is preserved.

### Joint commute-subset / soft-table screen closeout (2026-11-07 11:26 UTC)
The exact loader-4 screen completed all seven nonempty boundary subsets from {14,19,24} against 58 word-table variants (406 table/schedule combinations total) with exit code 0. The best remains boundaries [19,24], `combined_nearfree_k3_06`, rank 372/388 and allocation [29,28,28,29,23]. Boundary 24 alone reached 371; boundary 19 alone 370; patterns using boundary 14 were poor in this inherited relation state (rank 136–143). These are screening ranks, not product plans. Full records: `out/research/commute_nfcomb06_schedule_screen_summary.json`.

### Exhaustive relation-allocation screen (2026-11-07 11:27 UTC)
For loader 4 on the [19,24] + `combined_nearfree_k3_06` base, all 495 feasible allocations of the eight omitted group generators across five groups were screened. Best rank remained 372/388 at the original allocation `[29,28,28,29,23]` (seed 45654); no allocation exceeded it. Exact records are `out/research/commute_nfcomb06_b19b24_alloc194.json`.

### Boundary-24 table metric check (2026-11-07 11:28 UTC)
Official `evaluate_words` on `linear_k3_g1_n1_s1` with boundary 24 commuted gives lambda_eff 46.8935195217, error2 0.019999999780221316, Lambda 282.80790565626677, E_SOS -22144.188248700997, E_gap 3.9148987009975826. Error1 differs by 1.25e-16; reconstructed vector delta from public is 1.76e-16. This verifies metric preservation for the schedule/table pairing, but it is not a full verifier result.

### Boundary-24 production-screen closeout (2026-11-07 11:30 UTC)
The boundary-24-only `linear_k3_g1_n1_s1` loader-4 target-194 production screen (seed 45620, 12-second budget) exited 0 without a plan. It initialized at and held rank 371/388 through its only completed mutation record. Its table metrics were separately checked above. Starting a full 1,200-second search from that exact state with a new seed.

### Boundary-24 full-search initialization (2026-11-07 11:33 UTC)
Seed 45621 initialized from the exact-screen checkpoint at rank 371/388 and reached step 5 at 99.47 search seconds with the best still 371. The run is active under PID 29413 (session 66495), sample 32, pair_trials 4, target 194, 1,200-second budget. No plan has appeared.

### Boundary-24 full-search step-10 checkpoint (2026-11-07 11:35 UTC)
Seed 45621 reached step 10 at 200.25 search seconds; current/best rank remains 371/388, no plan. The one-boundary schedule is progressing slowly (roughly 100 search seconds per five mutations) but remains within its 1,200-second budget.

### Boundary-24 full-search rank gain (2026-11-07 11:38 UTC)
Seed 45621 improved to best rank 372/388 at step 15 / 300.93 search seconds and held through step 20 / 346.35 seconds. Current/best rank is 372, no plan. The state matches the best rank of the [19,24] combined-nearfree run but follows a distinct one-boundary schedule and word table.

### Boundary-24 full-search step-25 checkpoint (2026-11-07 11:40 UTC)
Seed 45621 reached step 25 at 496.72 search seconds, current/best rank 372/388. No plan has appeared. It remains active; the previous memory-heavy computation cleared without OOM.

### Boundary-24 full-search step-30 checkpoint (2026-11-07 11:44 UTC)
Seed 45621 reached step 30 at 722.47 search seconds, best rank still 372/388 and no plan. The expensive plane sampling took about 226 search seconds since the prior record; RSS stayed below 900 MiB and the process remains active. About 478 configured search seconds remain.

### Boundary-24 full-search step-35 checkpoint (2026-11-07 11:46 UTC)
Seed 45621 reached step 35 at 821.79 search seconds; current/best rank remains 372/388, no plan. Around 378 search seconds remain in the configured budget.

### Boundary-24 full-search step-40 checkpoint (2026-11-07 11:48 UTC)
Seed 45621 reached step 40 at 908.86 search seconds, current/best rank 372/388 with no plan. About 291 configured search seconds remain; the process is still active and memory use is stable.

### Boundary-24 full-search step-45 checkpoint (2026-11-07 11:49 UTC)
Seed 45621 reached step 45 at 947.19 search seconds, current/best rank 372/388, no plan. The full-budget run continues.

### Boundary-24 full-search step-50 checkpoint (2026-11-07 11:50 UTC)
Seed 45621 reached step 50 at 1,034.02 search seconds, current/best rank 372/388 with no plan. About 166 seconds remain in the configured budget; RSS is roughly 894 MiB.

### Boundary-24 full-search step-55 checkpoint (2026-11-07 11:50 UTC)
Seed 45621 reached step 55 at 1,086.23 search seconds; best remains 372/388 with no plan. Roughly 114 configured search seconds remain.

### Boundary-24 full-search step-60 checkpoint (2026-11-07 11:51 UTC)
Seed 45621 reached step 60 at 1,110.06 search seconds; current/best rank remains 372/388 and no plan has appeared. The configured budget has about 90 seconds left.

### Boundary-24 full-search closeout (2026-11-07 11:53 UTC)
Seed 45621 completed its 1,200-second budget normally (exit 0), reached best rank 372/388, and emitted no plan. It remains a bounded negative for this table, boundary subset, initialization, and seed. The state is preserved at `out/research/commute_nfcomb06_b24_k4_t194_fullsearch_k4_s45621_best.npz`.

### Row-swap + near-free metric checks (2026-11-07 11:53 UTC)
Combined the existing `combined_nearfree_k3_06` word edits with two retained exact factor-row permutations: group 0 rows/addresses 76 and 140, and group 7 addresses 1161 and 1209. For each, evaluated boundary 24 alone and boundaries [19,24] together, applying the same row permutation to the matching U/W and angle-word rows. Official `evaluate_words` confirms lambda_eff, error2, Lambda, E_SOS, and E_gap equal public values; error1 drift is at most 1.14e-15. This is a metric check, not a full verifier. Candidate submissions, loader-4 bases, and metrics are in `out/research/rowswap_nearfree_metrics.json`.

### Row-swap + near-free loader-4 rank screen (2026-11-07 11:54 UTC)
The four metric-preserving combinations were exact-screened from the saved loader-4 relation states. Best initial plane-feature rank was 309/388 (group-7 row swap at addresses 1161/1209 with boundary 24); group-0 swap reached 308. Under [19,24], the two swaps reached only 295 and 294. No product plan was emitted. These permutation/table combinations preserve official word metrics, but their current loader-4 relation geometry is substantially weaker than the non-permuted rank-372 state. Full records are `out/research/rowswap_nearfree_loader4_screen_summary.json`.

### Full group-reversal + near-free metric check (2026-11-07 11:55 UTC)
Applied the exact reverse-eight-group permutation to all 1,220 word rows and the corresponding U/W/H2 group data, then tested boundary 24 and [19,24] schedules on `combined_nearfree_k3_06`. Both official `evaluate_words` checks reproduce public metrics to floating precision (lambda_eff 46.89351952170001, error2 0.019999999780221326; error1 0.01999999799799505). Submissions and loader-4 bases are saved under `out/research/combined_nearfree_k3_06_group_reverse_*`. This validates metric invariance only.

### Group-reversal loader-4 exact screen (2026-11-07 11:56 UTC)
The two reverse-eight-group + `combined_nearfree_k3_06` states were exact-screened: both boundary 24 and [19,24] produced zero pairable planes (rank 0) from the inherited relation checkpoint. This rules out those particular inherited states, not all relation-space choices; a small multi-seed initialization screen follows before closing this branch.

### Group-reversal initialization sweep (2026-11-07 11:57 UTC)
Screened 12 independent relation initializations each for boundary 24 and [19,24] on the reverse-eight-group + `combined_nearfree_k3_06` table. Best exact plane-feature rank was only 2/388 in each case; most seeds produced zero planes. Closed this permutation branch as a bounded negative for the tested relation-space construction. Full records: `out/research/group_reverse_initialization_screen.json`.

### 196 within-group transposition loader-4 screen (2026-11-07 11:59 UTC)
Screened 100 retained local-nullity-ranked transpositions plus 96 seeded transpositions (12 per factor group) against the exact [19,24] + `combined_nearfree_k3_06` loader-4 tensor. Best plane-feature rank was 369/388 at group-5 addresses 866/889; second best was 368 at group-7 addresses 1091/1133. None exceeded the non-permuted rank 372. No plans were emitted. Exact records are `out/research/rowswap_196_loader4_screen.json`. Metric-check and production-screen the best swap as the next probe.

### Group-5 top-transposition metric check (2026-11-07 12:00 UTC)
For the top rank-369 screen candidate (addresses 866/889, factor group 5, local rows 75/98), built a submission with the same row swap applied to U, W, and angle words, combined with boundaries [19,24] and `combined_nearfree_k3_06`. Official `evaluate_words` returns public lambda_eff, error2, Lambda, E_SOS, and E_gap (error1 delta 2.71e-16). The candidate is metric-preserving; now production-screening the exact loader-4 state.

### Group-5 top-transposition production-screen closeout (2026-11-07 12:01 UTC)
The 12-search-second production screen on group-5 addresses 866/889 initialized at rank 369/388 and emitted no plan. It did not improve the geometry, so no full-budget run was started. Next pivot to padding-address don’t-cares, an exact zero-cost loader lever not yet applied to the boundary/near-free loader-4 base.

### Loader-4 padding completion (2026-11-07 12:03 UTC)
Applied the exact row-witness padding construction to `commute_nfcomb06_b19b24/base4.npz`. The 12 padding assignments (addresses 1220–1231) change while all 1,220 valid loader entries remain identical. Local feature ranks drop from `[76,76,76,76,76]` to `[75,75,75,75,75]`, increasing every local kernel dimension 29→30; no angle words or circuit accuracy metrics change. Witnesses and padding are in `out/research/padforced_nfcomb06_b19b24_k4.json`; exact ANF base is `out/research/padforced_nfcomb06_b19b24_k4_base.npz`. This creates a larger relation space for the target-194 search.

### Deterministic padding production screen (2026-11-07 12:08 UTC)
The exact padding-forced base production screen (seed 45780, 12-search-second target-194 budget) initialized at rank 372/388 and emitted no plan. It did not improve the inherited feature rank. A 128-seed affine padding-family screen is active to vary the row witnesses while retaining the same 1,220 valid table entries.

### Padding-family screen checkpoint (2026-11-07 12:08 UTC)
The loader-4 padding-family screen has completed 64/128 witness completions. Every sampled completion has kernel dimensions `[30,30,30,30,30]`; best plane-feature rank remains 372/388 (seed 45800), with no improvement yet. RSS remains about 125 MiB; process/session 57653 continues.

### Padding-family screen closeout (2026-11-07 12:10 UTC)
The 128-sample affine padding-family screen completed in 288.61 s. Best feature rank remained 372/388 at seed 45800, allocation `[29,28,28,29,23]`, with 346,422 pairable planes and kernel dimensions `[30,30,30,30,30]`. It did not improve rank but produced a distinct padding/relation state with a much larger plane set than the earlier baseline completion. Starting a full target-194 search from this saved state.

### Padding-family full-search start (2026-11-07 12:11 UTC)
Seed 45820 initialized at rank 372/388 from the seed-45800 padding-family best. It is active under PID 30389 (session 4896) with a 1,200-search-second target-194 budget, sample 32, pair_trials 4. No plan yet.

### Padding-family search rank breakthrough (2026-11-07 12:12 UTC)
Seed 45820 improved from rank 372 at initialization to 376 at step 5, 378 at step 10, and 381/388 at step 15 (54.90 search seconds), holding rank 381 through step 20 / 78.03 seconds. Current/best is 381, with no plan yet; seven rank points remain. This is a substantial improvement over all prior loader-4 states.

### Padding-family search reaches 386/388 (2026-11-07 12:13 UTC)
Seed 45820 advanced through ranks 382 (step 25), 383 (step 30), and 386/388 at step 35 / 100.37 search seconds. It held rank 386 through step 60 / 125.31 seconds with no plan yet. Only two rank points remain; the full-budget search continues.

### Padding-family search step-115 checkpoint (2026-11-07 12:13 UTC)
Seed 45820 reached step 115 at 168.56 search seconds. Current rank is 385, best remains 386/388; no plan. The search continues with about 1,031 configured search seconds remaining.

### Padding-family search step-175 checkpoint (2026-11-07 12:15 UTC)
Seed 45820 reached step 175 at 226.28 search seconds, current/best rank 386/388. No plan has appeared; the search remains active with about 974 configured search seconds left.

### Padding-family search reaches 387/388 (2026-11-07 12:15 UTC)
Seed 45820 improved to rank 387/388 at step 190 (268.52 search seconds) and held through step 210 / 286.20 seconds. This is the closest state so far; one rank point remains, with no plan emitted yet.

### Padding-family loader-4 target relation rank reached (2026-11-07 12:16 UTC)
Seed 45820 reached the exact target feature rank 388/388 at step 235 / 300.84 search seconds (allocation `[27,28,28,28,26]`) and held rank 388 through step 250 / 324.96 seconds. The search is now attempting `paired_basis` and `finish`; no product plan has been emitted yet. This is exact relation-rank evidence only, not a loader plan or candidate.

### Target-rank pairing progress (2026-11-07 12:17 UTC)
Seed 45820 has held relation rank 388/388 through step 300 / 404.41 search seconds. In-loop pairing and `finish` attempts continue; no plan has been emitted. The allocation remains `[27,28,28,28,26]`.

### Pairing attempts at target relation rank (2026-11-07 12:19 UTC)
Seed 45820 remains at rank 388/388 through step 355 / 500.09 search seconds. The in-loop `paired_basis` / `finish` attempts have not yet emitted a plan; the configured run continues.

### Target-rank search step-390 checkpoint (2026-11-07 12:21 UTC)
Seed 45820 remains at rank 388/388 through step 390 / 595.17 search seconds, with no plan emitted by the in-loop pairing/finish attempts. The exact target checkpoint remains saved; the configured search has about 605 seconds left.

### Target-rank search step-425 checkpoint (2026-11-07 12:22 UTC)
Seed 45820 held rank 388/388 through step 425 / 684.09 search seconds; no product plan yet. Approximately 516 configured search seconds remain.

### Target-rank search step-465 checkpoint (2026-11-07 12:23 UTC)
Seed 45820 remains at rank 388/388 through step 465 / 746.99 search seconds. No plan has been emitted despite the in-loop pairing/finish attempts; around 453 configured search seconds remain. A dedicated higher-trial pairing sweep is prepared for the saved target checkpoint.

### Target-rank search step-495 checkpoint (2026-11-07 12:24 UTC)
Seed 45820 remains at rank 388/388 through step 495 / 793.15 search seconds, no plan. The saved exact target checkpoint is ready for the dedicated pairing sweep if the remainder of the main budget also yields no emitted plan.

### Target-rank search step-615 checkpoint (2026-11-07 12:25 UTC)
Seed 45820 remains at 388/388 through step 615 / 867.38 search seconds; it has not emitted a product plan. About 333 configured seconds remain, after which the saved exact target checkpoint will go through a separate higher-trial pairing sweep.
