CANDIDATE READY: /home/user/work/out/candidates/isabe_relaxed_affine_v1 cost 303426713.7768 (xor_contract PASS)

# Executive summary

The current best verified contract-compliant family is `out/candidates/isabe_relaxed_affine_v1/`. It keeps the 4,246-Toffoli relaxed-affine loader family and uses the isabe W/H2 refit, for official cost 303,426,713.7768 (Q=427, T=15,154; lambda_eff=46.8919891266). It passes all 15 loaders with 8 XOR-contract trials at each of two seeds (292,800 samples total, zero failures), and the official verifier passes at default, `robust-a`, and `robust-b` (78,080 shots each). `angle_words`, `U`, and `tree_edges` are bitwise identical to the verified source used for the loader circuits.

For multi-output products, the Toffoli targets the first destination payload bit; CX fanout conjugation adds the same product to every listed bit for arbitrary incoming payload. This frees the eighth clean z-cache slot. Single-output products also target their payload bit directly. No word bit is reused as cache or scratch. The relaxed sequence-aware cache schedule uses 201 z-cache computes over all 15 loaders. Loader 0 now uses 11 cache computes, one fewer than its prior plan; affine low-address conjugations also save one cache compute each on loaders 2, 8, and 10. The 4,246-Toffoli family saves 20 Toffolis/pass versus our prior 4,266-Toffoli family and one versus the previous 4,247 family. Stacking the isabe refit lowers the verified score by 9,610.0565 versus our earlier Jacobi148 package, with the loader circuits unchanged.

Earlier verified families remain in `out/candidates/`, including our 4,266-Toffoli MIP family (304,237,557.9066), `public_clean_target_shared_flexerase` (4,270; 304,397,746.1693), `public_clean_target_shared_alt` (4,284; 304,958,405.0887), `public_clean_target_shared` (4,289; 305,158,640.4171), and earlier clean-target candidates. The current candidate is 2.66% cheaper than the first compliant candidate at 311,726,359.19. It remains 1.25% above the invalid non-compliant public score 299,672,192.42.

# Claims table

| Claim | Evidence | Status |
|---|---|---|
| All 15 loaders implement arbitrary-payload XOR with selection preserved, clean workspace, and no phase error | Contract checker: 8 trials × 2 seeds; zero failures across 292,800 loader samples | Verified contract pass |
| Candidate is accepted by official verifier | Default, `robust-a`, `robust-b`; 78,080 shots each | Official-verify PASS |
| Isabe refit preserves `angle_words`, `U`, and `tree_edges` from the loader source | Exact array comparisons; source NPZ SHA-256 recorded in candidate provenance | Verified |
| Candidate cost is 303,426,713.7768, Q=427, angles=4,246/pass | Official verifier JSONs at default, `robust-a`, and `robust-b` | Official-verify |
| Workspace stays within the 128-qubit ANGLE cap | 11 selection + 40 word + 77 workspace qubits per angle | Verified |
| Target-free product fanout and relaxed sequence-aware cache plan implement arbitrary-payload XOR | 4,246 Toffolis/pass; 201 cache computes | Verified by contract and official verifier |
| Generic compiler rebuild reproduces the current verified loader family | 15 KMB hashes and all submission arrays match; fresh bundled XOR run at seed 12,345 has zero failures | Exact rebuild + contract check |
| Candidate beats the non-compliant public 299,672,192.42 score | It remains 1.25% higher | No improvement claimed over invalid baseline |

# Methods

- Reused exact public-word product decompositions for loaders 0–10 and exact lower-product plans for loaders 11–14.
- Each angle uses 69 clean y-basis AND ancillas and up to eight clean z-monomial caches. The target-free product fanout means no cache slot is reserved for a clean product target. The exact phase plans are included in the candidate package; cap8s loaders use a sequence-aware MIP, while cap8 loaders use exact cache-cover scheduling.
- Cache phases are closed under valid monomial factorizations; consecutive phases retain common masks. Measurement-based uncomputation may erase a cache through any live disjoint factor pair that computes the same monomial, with its matching CZ correction. The emitter checks all 1,220 valid addresses, all 40 output bits, clean workspace, and phase correction.
- Multi-output products target the first payload output and use CX conjugation to fan the product into each listed bit. This is an exact XOR update for arbitrary incoming payload and frees one z-cache slot. Single-output products target their actual payload bit directly.
- Loaders 2, 8, and 10 use affine low-address conjugations `z_old = M z_new XOR b`. Prefix and inverse suffix X/CNOT networks change the core z-monomial representation while preserving the physical selection and payload. Their emitted cores reduce z-cache computations from 14 to 13 each.
- When a cached monomial expires, the emitter may use any live disjoint factor pair whose AND equals that monomial, then erases caches child-first. It checks all 1,220 valid addresses, all 40 output bits, clean workspace, and that each HMR phase correction matches its CZ-control product over the full address grid.
- The independent contract checker checks random payloads, selection preservation, workspace reset, and phase.

## New lead assignment (18:58 UTC): affine low-address coordinate screen

The exhaustive screen covers all 322,560 affine maps per loader (20,160 invertible matrices × 16 offsets). It finds missing product co-occurrence pairs only for loaders 0, 2, 3, 8, 10, 12, and 13; all 322,560 maps were screened for each of 15 loaders. For the lead-named loaders, exact affine-conjugated emitters now self-check at 128 qubits and save one Toffoli each: k2 uses rows `[1,2,4,9]`, offset 8 (298 vs 299); k8 uses identity rows, offset 1 (277 vs 278); k10 uses rows `[3,1,4,8]`, offset 1 (277 vs 278). The three transformed cores use 13 cache computations each. Their prefix/suffix affine X/CNOT conjugations restore selection exactly, and the emitter verifies each physical table, phase, and clean workspace. The combined candidate passes both required XOR-contract seeds and official salts default, robust-a, and robust-b. Screen artifacts: `out/tools/screen_affine_low_z.py`, `out/affine_low_z_screen.json`, and `out/logs/affine_low_z_screen.log`. The emitted circuits and phase plans are under `out/affine_trials/`.

The lead reported a 4,247-Toffoli/pass affine family with one-cache savings on loaders 2, 8, and 10. I independently screened every invertible 4-bit map and offset on all 15 loaders, reproduced those three exact wins, then combined them with a relaxed 11-cache loader-0 schedule for a 4,246-Toffoli/pass candidate.

## Relaxed loader-0 schedule: verified

An exact relaxed phase planner found an 11-cache schedule for loader 0, down from 12. The identity-coordinate circuit emits at 297 Toffolis and passes full 1,220-address table, phase-correction, selection, and clean-workspace checks. Stacked with the affine maps on loaders 2, 8, and 10, the 4,246-Toffoli/pass family passes the XOR contract (8 trials × 2 seeds for each of 15 loaders; 292,800 samples total) and the official verifier at default, `robust-a`, and `robust-b`. The planner checks factor parents when computing or erasing a cache, while allowing a retained cache to outlive its compute-time factors. See candidate `plans/relaxed_plan_k0.json`, `research/k0_relaxed_cache_screen.json`, and `code/relaxed_seq_zplan.py`.

# Results

| Measure | Public non-compliant | First compliant | Exact-XOR output-hub | Flexible erase | Joint phase MIP | cap8s_v3 | affine k2/k8/k10 | relaxed k0 + affine + Jacobi148 | relaxed k0 + affine + isabe refit |
|---|---:|---:|---:|---:|---:|---:|
| Angle Toffolis per forward pass | 4,152 | 4,453 | 4,374 | 4,270 | 4,266 | 4,250 | 4,247 | 4,246 | **4,246** |
| Delta vs public ANGLE count | — | +301 (+7.25%) | +222 (+5.34%) | +118 (+2.84%) | +114 (+2.74%) | +98 (+2.36%) | +95 (+2.29%) | **+94 (+2.26%)** |
| Official score | 299,672,192.42 | 311,726,359.19 | 308,562,641.00 | 304,397,746.17 | 304,237,557.91 | 303,596,804.86 | 303,476,663.66 | 303,436,323.83 | **303,426,713.78** |
| Delta vs public official score | — | +4.02% | +2.97% | +1.58% | +1.52% | +1.31% | +1.27% | +1.26% | **+1.25%** |
| Angle width | 128 | 128 | 128 | 128 | 128 | 128 | 128 |

The best family uses 3,010 product Toffolis, 1,035 y-basis Toffolis, and 201 z-cache computes across all 15 angles. Each contract run simulated 9,760 samples per loader; both seeds reported zero bad words, phase errors, selection changes, or dirty workspace. Each official run passed all 78,080 shots.

| Loader | Public non-compliant | best relaxed-affine family | Delta |
|---:|---:|---:|---:|
| 0 | 297 | 297 | 0 |
| 1 | 291 | 299 | +8 |
| 2 | 291 | 298 | +7 |
| 3 | 291 | 298 | +7 |
| 4 | 270 | 278 | +8 |
| 5 | 270 | 278 | +8 |
| 6 | 270 | 278 | +8 |
| 7 | 270 | 278 | +8 |
| 8 | 270 | 277 | +7 |
| 9 | 270 | 278 | +8 |
| 10 | 271 | 277 | +6 |
| 11 | 271 | 278 | +7 |
| 12 | 272 | 277 | +5 |
| 13 | 274 | 277 | +3 |
| 14 | 274 | 278 | +4 |

# Negative results

- Fixed-parent cache scheduling first overflowed eight clean z slots on loader 7 product 194 because mask 15 was built through mask 7. A disjoint-partition DAG builds mask 15 from masks 3 and 12 and fits the cache.
- A deterministic greedy cache scheduler used 4,453 Toffolis/pass. Exact cache set-cover and phase scheduling reduced that to 4,382; adjacent-phase reuse lowered it further. Alternative covers for loaders 3, 7, and 8 saved five additional cache computes before flexible erasure was added.
- A wider randomized alternative-cover sweep tested 32 ±0.30 objective perturbations per loader from the 4,284-Toffoli schedule. It found no lower fixed-recipe cache count. A second 64-trial sweep scored flexible-erasure cache counts directly; it found a 14-cache plan for loader 0 but no other reduction. Logs and checkpoint JSONs are in `out/logs/search_shared_phase_covers_more.log`, `out/shared_phase_cover_search_more.json`, and `out/logs/search_flexible_phase_covers.log`.
- The five-phase joint MIP found feasible improvements for loaders 0, 3, and 12, reducing them to 13, 14, and 14 cache computations. It timed out before proving optimality (reported gaps 0.57–0.64); the candidate was still checked by the full emitter, both contract seeds, and all official salts. The direct phase-membership compact MIP did not beat loader 0's 13-cache schedule (it found 14). Extending loader 0's five-phase MIP to 300 seconds also returned 13 caches. A four-phase MIP proved its cache counts optimal within that phase-count model: 13, 14, and 14 for loaders 0, 3, and 12, matching the candidate. The six-, seven-, and eight-phase models found no lower schedules; the seven-phase feasible counts were 14, 14, and 15, and the eight-phase counts were 13, 15, and 15. The three-phase model was infeasible for all three loaders. Search artifacts and code are in `out/joint_phase_cover_mip_search.json`, `out/joint_phase_cover_p3_search.json`, `out/joint_phase_cover_p4_search.json`, `out/joint_phase_cover_p6_search.json`, `out/joint_phase_cover_p7_search.json`, `out/joint_phase_cover_p8_search.json`, and `out/tools/joint_phase_cover_mip*.py`.
- Extending the five-phase joint MIP for loader 1 to a 300-second limit also returned 15 cache computations, no better than the existing plan; it timed out with a 0.419 optimality gap. Result: `out/joint_phase_cover_mip_k1_p5_long300.json`; log: `out/logs/joint_phase_cover_mip_k1_p5_300s.log`.
- Completed the four-phase cache-set MIP for every loader: it proves counts 13, 14, and 14 for loaders 0, 3, and 12, respectively, and 15 for each remaining loader. Thus no other four-phase plan improves the current cache schedule. Results for the remaining loaders are in `out/joint_phase_cover_p4_remaining_search.json`, with individual plans `out/joint_phase_cover_mip_k{k}_p4_extra.json` and log `out/logs/joint_phase_cover_p4_remaining.log`.
- Three-phase cache-set MIPs are infeasible for all 15 loaders. The original checks cover 0, 3, and 12; the remaining 12 results are in `out/joint_phase_cover_p3_remaining_search.json` and `out/logs/joint_phase_cover_p3_remaining.log`.
- A y-basis liveness scan found every one of the 69 y-basis terms directly used across products or free output functions in every loader. Removing unused terms from the existing basis cannot reduce its 69 Toffolis; counts are in `out/y_basis_liveness.json`.
- The wider y-coordinate subset-preserving screen found exactly eight bit-permutation symmetries of the valid 77-row set `{0,…,76}` (swapping either or both of y-bit pairs 0/1 and 2/3). After permuting every decomposition's y-functions, all 69 y-basis AND terms remain in the dependency closure for every loader; this route cannot save a y-basis Toffoli. Reproducible screen: `out/tools/screen_y_permutation_basis.py`, results `out/y_permutation_basis_screen.json`.
- A nonlinear low-z screen tested 4,608 distinct address permutations per loader, each formed from one CCX shear and free bit permutations/offsets (the conjugating wrapper costs two Toffolis per loader). No loader gained a missing co-occurrence pair beyond the exhaustive affine screen: maxima were 6 for k0, 1 for k2/k8/k12/k13, 2 for k3, and 0 for the rest. Since the wrapper costs 2 Toffolis, a net win would need at least 3 fewer cache computes; this small nonlinear class did not expose such a route. Results and code: `out/nonlinear_low_z_screen.json`, `out/tools/screen_nonlinear_low_z.py`.
- Exact Helly-bound audit for all k0 affine maps: the 66 canonical classes with ≥3 missing pairs have co-occurrence clique sizes 8 (2 classes), 9 (42), and 10 (22); maps with ≤2 missing pairs necessarily retain a 9-clique. A 9-clique forces at least one cache recomputation under the eight-slot cap, so these 64 classes and all low-missing classes need at least 12 cache Toffolis. The two 8-clique classes are rows `[1,2,4,8]`, offset 0 and rows `[7,1,2,8]`, offset 1; only those remain candidates for an 11-cache plan. Machine-checkable class bounds: `out/affine_k0_helly_bounds.json`.
- Scanning 49 saved array-form decompositions found no lower-product plans for loaders 0–10 and four exact lower-product plans for loaders 11–14 (reductions of 1, 1, 2, and 4). A separate old relation-search checkpoint provides an exact 216-product loader-0 decomposition; its relaxed-plan screens are recorded below.
- TensorQROM with `scratch=False` and four-bit grouped caches was a negative: loader 1 used 245 product terms and 325 total Toffolis, above this compiler; loader 0 was rejected by its signed-gauge assertion. Smaller group sizes 2 and 3 are not admissible because their low-cache dependency trees require a four-monomial group.
- The follow-up tensor-QROM address-split probe completed lowbits=5 for loader 1 with 525 shared terms and 583 Toffolis at 91 qubits, well above the current 300-Toffoli plan. The lowbits=6 shared decomposition did not finish within 32 minutes and was interrupted during nullspace search; lowbits 7–8 were not attempted after the cost and runtime escalation. No candidate changes came from this route.
- A padding-only relation completion for public loader 4 changed the five local ranks from `[76,76,75,75,75]` to `[75,75,75,75,75]` without changing any valid address. The per-output product proxy stayed at 250, and a grouped tensor-QROM search emitted 245 products / 325 Toffolis versus the candidate's 195 products / 278 Toffolis. The relation itself is exact, but this compiler does not exploit it; details are in `out/padding_tqrom_k4/result.json` and `out/tools/probe_padding_tqrom_k4.py`.
- The first padding-aware 194-product relation trajectory for public loader 4 reached rank 346/388 and was stopped without a plan. A balanced allocation reached rank 388/388 but emitted no paired basis within 1,201 seconds. A separate GF(2^16) screen of that plane set across 16 weight seeds stayed at weighted rank 194/388; this is a bounded pairing negative for that plane geometry, not a proof against other padding witnesses. Artifacts: `out/padding_relation_k4/seed16240.json`, `out/padding_relation_k4/seed16241.json`, `out/padding_relation_k4/weight_scan.json`, and `out/logs/padding_relation_k4_t194*.log`.
- The 128-completion witness winner (seed 16366) was searched for another 1,200 seconds from rank 331/388; the trajectory peaked at rank 352/388 and produced no paired decomposition. The guided run from the balanced rank-388 witness completed 1,200 seconds without a plan; it peaked at pairability 214/388 and finished at feature rank 380/388. Current artifacts are `prev_df-cx/out/research/padding_family_k4_t194_try16367search_k4_s16367_best.npz` and `out/padding_relation_k4/guided_k4_s16400_best.npz` plus `guided_k4_s16400.json`.
- An official metric-evaluator audit confirms exact score symmetry for random row permutations of the 76 one-body vectors, independent row permutations within each of the eight 143-vector two-body groups when their weights move with them, and permutation of whole rho groups. All metric differences were below 9e-16. A simple lexicographic sort within those groups worsened the per-output tensor-QROM product proxy from 3,919 to 4,198 products (with fixed 1,200 infrastructure); no loader was emitted from it. Results are in `out/tools/audit_row_permutation_invariance.py`, `out/tools/screen_row_permutation_cost.py`, and `out/logs/screen_row_permutation_cost.log`.
- A disjoint-edge topological-swap search reduced the raw adjacent-batch Hamming proxy by 1.39% while preserving all official metrics exactly; that Hamming-selected order left the aggregate per-output product proxy unchanged at 3,919. A second, 4,000-step anneal scored the product proxy directly and reached 3,902 (17 fewer, 0.43%). Per-loader proxy changes are [0,0,0,-10,+9,-1,-2,-1,0,-1,-3,-2,-3,-2,-1], so most of the proxy gain is concentrated in loader 3 and loader 4 partly offsets it. The measured proxy gain did not translate to a loader-3 Toffoli saving after exact emission; other loaders remain unplanned. Results are in `out/disjoint_edge_schedule_search.json`, `out/disjoint_edge_product_proxy_search.json`, and `out/tools/anneal_disjoint_edge_product_proxy.py`; the breakdown script is `out/tools/screen_edge_order_loader_proxy.py`.
- The product-proxy edge order produced an exact 215-product loader-3 relation plan; conversion and the 40-bit check pass against `out/edge_order/submission.npz`. Both cap8s and cap8 emitters used 14 z-cache Toffolis, so this loader ties the current candidate at 298 total Toffolis despite one fewer product. Its edge permutation changes batches across the full schedule, so this loader alone cannot be spliced into the original submission. Artifacts: `out/edge_order/decomp3_t215.npz`, `out/edge_order/angle_k_3.kmb`, and `out/edge_order/angle_k_3_cap8.kmb`.
- Edge-order loader 0 also reached 216 products and passed the exact 40-bit conversion check, but both cap8s and cap8 emitted 299 Toffolis versus 298 for the incumbent. Together, loaders 0 and 3 do not support a score gain from this reordered schedule so far. `out/edge_order/decomp0_t216.npz`, `out/edge_order/angle_k_0.kmb`, and `out/edge_order/angle_k_0_cap8.kmb` record that result.
- The first edge-order loader-10 target-194 run (seed 16540) reached best rank 371/388 but no plan. Its next mutation's rank calculation remained CPU-bound in `tq._reduce` after the 1,200-second budget, with roughly 855 MiB RSS; it was interrupted after preserving the best checkpoint. This is a bounded negative for that trajectory, not a proof against another allocation/seed. Checkpoint: `prev_df-cx/out/research/edge_k10_t194_asearch_k10_s16540_best.npz`.
- The lower-sample loader-10 restart (seed 16541) improved its best rank to 373/388 at step 55, then remained inside the next `tq._reduce` rank calculation at step 60 for over a minute. RSS rose to 913 MiB after 15:35 wall time; it was interrupted to protect the 1 GiB workspace, preserving the rank-373 best checkpoint but producing no plan. This is a second bounded negative for loader 10 on the 3,902-proxy edge order; the stalled reduction and checkpoint are in `out/logs/edge_k10_t194_seed16541.log` and `prev_df-cx/out/research/edge_k10_t194_bsearch_k10_s16541_best.npz`.
- An 8,000-step row-order anneal allowed swaps within one-body/two-body symmetry groups and adjacent rho-group swaps. It found no improvement in the 3,919-product proxy; the current row order remains best. Log and order checkpoint: `out/logs/anneal_row_permutation.log`, `out/row_permutation_anneal_result.json`.
- Cross-loader cache retention cannot be used under the ANGLE contract: the official verifier calls each angle as an independent circuit, resets between circuits, and requires workspace clean after each; the XOR checker applies the same per-loader rule.
- The current best remains 94 angle Toffolis above the public non-compliant count per pass. Further savings likely require fewer product ANDs through a padding-aware relation planner or a new factorization.
- A saved 216-product loader-0 decomposition from the edge-order variant was checked against the exact current public loader-0 table and rejected (it is only exact for the permuted edge-order table). Its edge-order circuit costs 299 Toffolis; it cannot be spliced into the original words. The current-table 217-product decomposition with the new 11-cache relaxed schedule costs 297. The saved 214-product loader-3 relation result from a prior run also failed the current public-word full-output check (converter found unmatched output bits), so its apparent two-product reduction is not applicable to this submission.
- A fresh original-word loader-3 target-215 relation search (seed 16523, 1,200 seconds) started at rank 340/430, peaked at 399/430, and emitted no plan. Its best checkpoint was retained for a second seed; this is a negative for that mutation trajectory, not a proof that 215 products is impossible.
- The resumed loader-3 seed 16525 completed its 1,200-second budget from rank 399/430, peaked at 408/430, and emitted no 215-product plan. The fixed-C 215-product target remains unproven impossible for other relation spaces, but these two initialization trajectories are bounded negatives.
- The earlier fixed-C analysis records that 215 products require feature rank 430 and that one saved 94-relation space has a proof of at least 216 products. This lower bound applies to that saved space; it does not rule out another factorization. It is consistent with the current original-word search reaching only rank 401/430 after its first run and the resumed run still far from target.
# Resource log

- Work remains under `/home/user/work`; sandbox has 2 vCPU and approximately 1 GB RAM.
- Best candidate: 4,246 forward ANGLE Toffolis across 15 loaders, 128 qubits maximum, 201 total z-cache computes.
- Contract evidence: 2 seeds × 15 loaders × 9,760 samples; official evidence: 3 salts × 78,080 shots.
- Final loader-14 27-phase relaxed MIP used its 1,200-second planner budget (feasible 14-cache result, dual bound 10); exact emission verified 278 Toffolis at 128 qubits. Peak RSS was approximately 510 MiB.
- Best candidate evidence: `out/candidates/isabe_relaxed_affine_v1/`; the preceding 4,246-Toffoli Jacobi148 package is `out/candidates/public_clean_target_relaxed_affine_jacobi148_v1/`, with earlier packages retained alongside it.
- Padding-aware loader-4 target-194 search seed 16240 stopped after 379 seconds at rank 346/388. Balanced seed 16241 reached rank 388/388 but emitted no paired plan after 1,201.56 seconds. The 128-completion seed-16366 witness search finished without a plan at rank 352/388. Guided seed 16400 finished after 1,200 seconds without a paired plan; feature rank peaked at 388/388, but pairability reached only 214/388 and the terminal state was rank 380/388. All completions preserve the 1,220 valid rows. Checkpoints and progress records are in `out/logs/padding_relation_k4_t194*.log`, `out/logs/guided_pairability_padding_k4_s16400.log`, `out/padding_relation_k4/seed162*.json`, and `out/research/padding_family_k4_t194_128_s16300*`.
- A second search built 120 alternative exact 216-product loader-0 relations by re-pairing the archived 432-feature plane basis. All 120 pass exact conversion to the current 40-bit table. Across both exceptional affine z maps (240 map/decomposition checks), the cooccurrence clique is 10 or 11 every time; each forces at least 12 cache computes, so these variants cannot beat the current 217-product/11-cache loader at 297 Toffolis. Screen code/data: `out/tools/search_k0_t216_all_pairings.py`, `out/tools/screen_k0_t216_variant_maps.py`, and `out/k0_t216_all_pairings/`. A 130-partition random triple-group search for new 216-product spaces found no rank-432 plane basis (maximum rank 290). A local screen around the known successful grouping tested all 90 single-coordinate swaps and 10 allocations of the two 18-dimensional local relation samples; none reached rank 432 (maximum rank 279). These are bounded screens only. Results/code: `out/k0_t216_random_groups/`, `out/tools/search_k0_random_group_t216.py`, `out/k0_t216_local_groups/`, and `out/tools/screen_k0_local_group_swaps.py`.
- The edge-order loader-0 216-product factorization is not exact for the current table. A distinct archived relation checkpoint, `prev_df-cx/out/research/found_k0_t216_s8100.npz`, does cover the exact current 40-bit table and converts to 216 products. For the identity map, relaxed schedules at phase limits 3 and 4 prove 14 cache computes optimal; limits 5–13 all emit at 14, with 9 phases run for 240 seconds and the other limits for 60–120 seconds. Their dual bounds vary from 9 to 11. The alternate exceptional affine map `[7,1,2,8]`, offset 1, also emits at 14 for phase limits 4, 9, and 11; its 4-phase plan is optimal within that model. Every emitted circuit uses 128 qubits and costs 299 Toffolis, so none improves the current-table 217-product factorization with 11-cache relaxed schedule (297). Exact conversion and all 1,220-address physical checks pass. Probe code/results are in `out/tools/probe_relaxed_k0_t216.py` and `out/probe_saved_k0/`. The saved loader-3 214-product factorization does not cover the current public table. Original-word loader-3 target-215 seeds 16523 and 16525 both completed 1,200 seconds without a plan; best ranks were 399/430 and 408/430, respectively. Edge-order loader-10 seeds 16540 and 16541 both produced no plan; best ranks were 371/388 and 373/388. The second run was interrupted after step 60 stalled in `tq._reduce` and RSS reached 913 MiB; both checkpoints are retained. Edge-order loader-0 target-216 completed, but both emitters gave 299 Toffolis, two above the current candidate.
- The saved 4,000-step disjoint-edge order has been materialized as `/home/user/work/out/edge_order/submission.npz` with its edges and angle-word columns permuted together; all 15 new valid delta tensors are under `out/edge_order/base{k}.npz`. This preserves 1,220-address tables and uses the measured 3,902-product proxy order. Loaders 0 and 3 have exact product decompositions for this schedule (total Toffolis 299 and 298, respectively); loader 10 target-194 is in progress. The full schedule cannot be costed until its other loaders are replanned.
- A 50,000-step incremental legal-edge anneal from the 3,902-proxy order (seed 88631) finished at best proxy 3,891, eleven lower. It tracks only the two neighboring loader proxies changed by each adjacent swap; the best per-loader vector is `[280,280,280,270,265,253,252,252,253,251,254,251,251,253,252]`. Exact delta tensors and the permuted submission were materialized under `out/edge_order_incremental/`. This is still a product-proxy heuristic; all changed loaders require exact decompositions before cost comparison.
- The first single-swap screen had a boundary-accounting bug: swaps across a five-column batch boundary change three angle deltas, not two, because the next loader also consumes the changed batch as its previous input. Position 14 therefore changes loaders 2, 3, and 4; its earlier -5 proxy and two-loader claim are invalid. The corrected exhaustive screen found 11 strict improvements among 71 legal swaps. Best moves at positions 33 and 57 each reduce the aggregate proxy by 3 and change only two loaders. Corrected code/results/order: `out/tools/scan_single_legal_edge_swaps.py`, `out/single_legal_edge_swap_screen.json`, `out/single_legal_edge_swap_best_order.npy`; the old calculation is logged in `out/logs/single_legal_edge_swap_screen.log` and corrected in `out/logs/single_legal_edge_swap_screen_corrected.log`.
- Corrected best position-33 edge-order variant is materialized at `out/single_swap_pos33/`. It preserves all official metrics and changes only loaders 6 and 7; the other 13 tables match the verified candidate exactly. Existing loader-6 and loader-7 decompositions each fail exact coverage of their changed table (195 products each), so they cannot be reused. Loader-6 target-195 exact relation search (seed 16661, 32-plane sample, 1,200-second budget) finished without a plan; its best rank was 385/390. Best checkpoint: `prev_df-cx/out/research/single_swap_pos33_k6_t195_s16661search_k6_s16661_best.npz`. The position-33 two-loader schedule did not yield an exact candidate. The position-57 loader-11 target-195 run (seed 16671) was stopped at rank 378/390 when RSS reached 910 MiB; best checkpoint: `prev_df-cx/out/research/single_swap_pos57_k11_t195_s16671search_k11_s16671_best.npz`; log: `out/logs/single_swap_pos57_k11_t195_s16671.log`. Position-57 loader-12 target-195 search (seed 16672) ended at rank 349/390 after the 1,200-second budget without a plan; log `out/logs/single_swap_pos57_k12_t195_s16672.log` and best checkpoint `prev_df-cx/out/research/single_swap_pos57_k12_t195_s16672search_k12_s16672_best.npz`.
- Corrected second-best position-57 schedule is also materialized at `out/single_swap_pos57/`. It passes the legal-disjoint permutation check and changes only loaders 11 and 12; the other 13 deltas match the incumbent. Existing loader-11 and loader-12 decompositions each fail exact coverage of the moved table (196 products each), so this route likewise needs fresh exact decompositions. Its proxy ties position 33 at a three-product reduction. The candidate builder and exact-table comparison are in `out/tools/build_edge_order_variant.py` and `out/single_swap_pos57/`.
- The diagnostic position-14 variant remains under `out/single_swap_pos14/` and passes the builder's legal-disjoint-permutation check. Loader 2's existing 216-product terms cover its changed table at 299 Toffolis (tie) with cap8s. Swapped loader 3 also has an exact 216-product decomposition that emits at 297 Toffolis with 12 cache computes (one below incumbent); cap8s/cap8 sequence comparisons were performed. However, loader 4 changes too, and its circuit was not replanned, so this is not a candidate or a verified family improvement. Two saved loader-3 215-product and four saved 216-product term sets fail the swapped table's exact 40-bit check; direct 215-product searches also failed to pair.
- Direct single-swap loader-3 target-215 search (seed 16603, 32-plane sample) completed its 1,200-second budget at full rank 430/430, without a paired plan. This is a bounded negative for that pairing trajectory. Log/checkpoint: `out/logs/single_swap_k3_t215_s16603.log`, `prev_df-cx/out/research/single_swap_k3_t215_s16603target_checkpoint_k3_s16603.npz`.
- A pairing-focused loader-3 retry (seed 16604, 32-plane sample, 32 pairing trials per rank-430 state) completed its 1,200-second budget at rank 430/430 without a paired 215-product plan. This is a second bounded negative for the target-215 pairings on the swapped table. Log/checkpoint: `out/logs/single_swap_k3_t215_s16604pair32.log`, `prev_df-cx/out/research/single_swap_k3_t215_s16604pair32target_checkpoint_k3_s16604pair32.npz`.
- A target-216 search for swapped loader 3 (seed 16605) found exact terms immediately; the 40-bit converter passed. cap8s emits 298 Toffolis (13 cache computes), cap8 emits 300 (15 caches), and fresh sequence planners for both three and four phases also emit 298/13. This ties the incumbent loader-3 count; no score gain yet. Terms and circuits are in `out/single_swap_pos14/`.
- An alternate swapped-loader-3 target-216 basis search (seed 16606, 64-plane sample) found a second exact relation; after sequence planning it emitted 297 Toffolis, 12 z-cache computes, 3 phases, and 128 qubits. This confirms the local loader-3 saving on the diagnostic position-14 schedule, but does not resolve changed loader 4.
- Incremental-order loader 11 target-194 search (seed 16561, 32-plane sample) completed its 1,200-second budget from feature rank 190/388 and peaked at rank 382/388, without an exact paired plan. It stayed below about 100 MiB RSS. This is a bounded negative for the sampled trajectory, not a product lower bound. Progress log: `out/logs/edge_inc_k11_t194_s16561.log`; best rank checkpoint: `prev_df-cx/out/research/edge_inc_k11_t194_s16561search_k11_s16561_best.npz`.
- Incremental-order loader 12 target-194 search (seed 16562, 32-plane sample) completed its 1,200-second budget from rank 176/388 and peaked at rank 383/388, without a paired plan. This is a bounded negative for that sampled trajectory. Progress log: `out/logs/edge_inc_k12_t194_s16562.log`; best rank checkpoint: `prev_df-cx/out/research/edge_inc_k12_t194_s16562search_k12_s16562_best.npz`.
- A second loader-12 target-194 search (seed 16563, 64-plane sample) completed its 1,200-second budget from rank 383/388, peaking at 385/388 without a plan. This is a second bounded negative on the incremental-order loader-12 table. Progress log: `out/logs/edge_inc_k12_t194_s16563.log`; best checkpoint: `prev_df-cx/out/research/edge_inc_k12_t194_s16563search_k12_s16563_best.npz`.
- Re-read `bundle/LEAD_NOTES.md` at 17:47 UTC. It confirms this task's lead-verified best remains 4,250 Toffolis/pass and notes architecture floors of 14 z-cache computes for 11 loaders plus 69 y-basis Toffolis. It also asks df-xor-a to stack flexible erase with df-shape's shared-output-bit fanout.
- The df-shape candidate artifacts are not present locally, but `public_clean_target_cap8s_v3` already combines the same output-bit hub mechanism with flexible cache erasure: each multi-output product uses its first payload bit as the temporary Toffoli target, CX fanout conjugation XORs it into the other output bits, and flexible HMR erasure clears the workspace caches. It is 4,250 Toffolis/pass and official score 303,596,804.86, versus df-shape's reported 304,037,322.58. Further work on that stack should inspect phase/decomposition differences rather than repeat the known combination.

# Next steps

1. The final loader-14 27-phase MIP tied at 14 cache computes / 278 Toffolis after its 1,200-second limit; exact physical emission passed at 128 qubits. No DF experiment remains active.
2. Per the updated lead notes (2026-11-08 05:27 UTC), DF work is closed and this agent is paused after this session. Hand off the verified incumbent and reusable compiler/cache-DP tools; do not start another DF search without a new helper task.
3. The current best package remains `out/candidates/isabe_relaxed_affine_v1/`. Its manifest passes, both XOR-contract seeds pass, and all three stored official verifier salts pass.

# Continuation (2026-11-07 21:24 UTC)

- Resumed from the 4,246-Toffoli verified candidate above. The newest lead note (21:07 UTC) requests running the relaxed sequence-aware z-cache planner across all 15 loaders, then stacking any new cache savings with the existing exhaustive affine low-z screen. I have started exact relaxed-plan plus emitter checks for all identity-coordinate loaders 1–14; loader 0 and its two best affine maps were already checked (11 cache computes, 297 Toffolis, no further reduction). The active run logs each loader under `out/logs/relaxed_identity_k*.log` and writes its plan/circuit under `out/relaxed_k*/`.
- First completed checks: identity k1 returned 14 caches / 299 Toffolis (tie); k2 returned 14 / 299 (one above its affine incumbent); k3 returned 13 / 298 (tie); k4–k7, k9, and k11 each returned 14 / 278 (ties); k8 and k10 each returned 14 / 278 (one above their affine incumbents); and k12/k13 returned 13 / 277 (ties). The incumbent affine maps k2 (`rows=[1,2,4,9]`, offset 8), k8 (identity rows, offset 1), and k10 (`rows=[3,1,4,8]`, offset 1) returned 13 caches / 298, 277, and 277 Toffolis, respectively, tying the existing affine circuits. Additional top-ranked affine classes for k1–k8 have so far tied their corresponding best counts. Each emitted plan passed the full physical-table check at 128 qubits. The identity MILPs for k1/k2/k4/k5/k6 and the known affine k2/k8/k10 MILPs hit their 120-second caps (feasible plans; not optimality proofs).
- Identity loader k14 has completed at 14 caches / 278 Toffolis, tying the incumbent. The identity sweep therefore covers k1–k14 with no new family reduction. The first affine shortlist completed 28/28 exact emitter checks across two additional coordinate classes per loader. All emitted at the existing per-loader best except one loader-10 map, which was one Toffoli worse; no improvement. Every plan used 128 qubits and passed its physical-table check. Aggregate results are in `out/relaxed_affine_screen_summary.json`.
- A second shortlist, selected from the exhaustive affine screen after quotienting input-bit permutations, is now testing two additional non-equivalent maps per loader (excluding k0, whose 11 unique nonlinear monomials are already each computed once). It is bounded to 60 seconds per MILP; all emitted plans still undergo exact physical-table checking.
- The relaxed affine shortlist maps are only search probes; no per-loader reduction is claimed from them without integrating a full family and rerunning both contract seeds plus official salts.

## Local Jacobi148 stack (2026-11-07 22:07 UTC)

- Replayed seeds 1–7 with sweeps 4, 4, 4, 4, 12, 20, and 100 at grid 41 from the public factor archive. `angle_words` were exactly equal at each step; final archive SHA-256 `4a65558f2086a75938086d4381bc9314d45789e5b5c4d8263d2c7715f222fafe` matches the synchronized manifest.
- Packaged the unchanged 4,246-Toffoli relaxed-affine loader family with that archive as `out/candidates/public_clean_target_relaxed_affine_jacobi148_v1/`. XOR contract passed 8 trials for every loader at seeds 12345 and 98765 (292,800 samples per seed); official verifier passed default, `robust-a`, and `robust-b` at 78,080 shots each. Score: 303,436,323.83338577, T=15,154, Q=427.
- The initial XOR invocation had a checker import-path error before simulation; after correcting `PYTHONPATH` to `verifiers/dfthcsos`, both full contract runs passed. Verification harness: `candidate/VERIFY.sh`; replay harness: `candidate/REBUILD.sh`.

## Loader-0 relation continuation (2026-11-07 22:14 UTC)

- The first 30-trial augmentation of the saved exact loader-0 relation space (one or two added local relations) reached feature rank at most 374 versus a minimum target of 430; it produced no factorization. A follow-up 500-trial sweep over one through four added local relations reached rank at most 391 and no trial met its target (rank shortfall at least 37). Progress is saved under `out/k0_augmented_r1_to_r4_500trial/progress.json`; the earlier screen is under `out/k0_augmented_t215/progress.json`.
- A changed relation-space geometry was tested: random triples of the 15 low-address coordinates, with 19 local relations per triple, targeting rank 430 for 215 products.
- That random-triple screen completed 300 partitions without a basis: maximum plane rank was 168/430. The data and per-partition ranks are in `out/k0_random_groups_t215/screen_74101_300_mixed19.json` and `out/logs/k0_random_groups_t215_74101.log`; this fixed 19-relation construction is a bounded negative.

## Lead stack update (2026-11-07 21:33 UTC)

- The lead reported a 303,436,323.83 score by combining this relaxed-loader family with df-shape's `gauge_affine_screen_best_jacobi148` archive. The local seven-step Jacobi replay reproduced the synchronized archive SHA-256 `4a65558f2086a75938086d4381bc9314d45789e5b5c4d8263d2c7715f222fafe`, while preserving `angle_words` exactly at every step. The combined package now passes the two XOR-contract seeds and all three local official salts at the same 303,436,323.8334 score; it is stored at `out/candidates/public_clean_target_relaxed_affine_jacobi148_v1/`.

## Continuation (2026-11-07 21:55 UTC)

- The exact Jacobi148 replay completed locally from `bundle/public_best/dfthcsos/submission.npz` through seeds 1–7 (sweeps 4,4,4,4,12,20,100; grid 41), preserving `angle_words` at every step and matching the final manifest SHA-256. Log/progress: `out/logs/rebuild_jacobi148_archive.log`, `out/jacobi148_rebuild/progress.json`, and `result.json`.
- The first affine shortlist completed 28/28 maps with no per-loader Toffoli reduction; the only worse result was loader 10 rows `[3,1,4,8]`, offset 9, at 279 versus 277. The second 42-map shortlist is running from `out/relaxed_affine_shortlist_2.json`; 9/42 exact emitter checks are complete as of 22:14 UTC. The shortlist runner accepts a path argument so both screens use their own logs.
- The saved loader-0 relation-space augmentation sweep found no rank-428–431 plane basis across 530 trials with one to four added local GF(2) relations. The random triple-partition search changes the relation-space geometry; all candidate decompositions still require conversion, relaxed planning, physical emission, both XOR-contract seeds, and three official salts.

## Continuation (2026-11-07 22:20 UTC)

- Loader-0 random triple-partition screens with 21 and 22 local GF(2) relations per group completed 300 trials each. Maximum plane ranks were 22/420 at n=21 and 8/415 at n=22; neither search emitted a product factorization. Logs/data: `out/logs/k0_random_groups_n21_74301.log`, `out/k0_random_groups_t210_216/screen_74301_300_n21.json`, and `out/logs/k0_random_groups_n22_74401.log` / `screen_74401_300_n22.json`.
- The second relaxed-affine shortlist has completed 40 of 42 exact 128-qubit physical-emitter checks, all tying or exceeding the incumbent per-loader Toffoli counts. It is continuing serially. Progress is in `out/logs/relaxed_affine_shortlist_2.log`; its input maps are in `out/relaxed_affine_shortlist_2.json`.
- Deeper 12-, 13-, 14-, and 15-phase relaxed-cache screens tested incumbent 13-cache maps for loaders 2, 8, 12, and 13. All sixteen schedules emitted physically exact circuits, with counts 13/13/14/13 at 12 phases and 13/13/13/13 at 13, 14, and 15 phases; no loader improved its incumbent count. Each planner hit its 45-second cap, so dual bounds are not optimality proofs. Results: `out/relaxed_deep_phase_screen.json`, `out/relaxed_deep_phase_screen_p13.json`, `out/relaxed_deep_phase_screen_p14.json`, and `out/relaxed_deep_phase_screen_p15.json`; runner: `out/tools/run_relaxed_deep_phase_screen.py`.
- An exact factor-shear probe applies Boolean identities `a(a XOR b)=ab XOR a` and `(a XOR b)b=ab XOR b` to alter z-cache needs while shifting only affine terms into free residuals. Single-flip greedy descent and 100 sparse randomized assignments on loaders 2, 8, 12, and 13 found no lower support proxy (baseline scores 684, 559, 446, and 454 respectively); all four checkpoints pass the exact product-table check. This is a bounded screen, not a lower bound. Code/checkpoints: `out/tools/search_factor_shear.py`, `out/factor_shear_screen_summary.json`, and `out/factor_shear_k*_r*_b*/`.
- A six-loader, 11-state orphan-cache MIP screen found no orphan corrections and no lower plan: loaders 0/2/8/10/12/13 returned 12/13/13/13/14/13 cache computes versus incumbents 11/13/13/13/13/13. The expected-cost correction route did not activate on any incumbent decomposition. Result/code: `out/orphan_cache_screen.json` and `out/tools/screen_orphan_cache_plans.py`.


## Continuation (2026-11-07 22:32 UTC)

- The 42-map relaxed-affine shortlist has now completed all exact 128-qubit emitter checks. Every map ties or is worse than the corresponding incumbent count; no family change is indicated.
- A distinct original-table target-194 relation search on loader 12 (seed 17112, 32 sampled planes, 120 seconds) peaked at rank 387/388; loader 13 (seed 17113) peaked at 383/388. Neither reached a full plane basis or produced paired terms. Checkpoints/logs: `prev_df-cx/out/research/original_t194_k12_search_k12_s17112_best.npz`, `prev_df-cx/out/research/original_t194_k13_search_k13_s17113_best.npz`, and `out/logs/original_t194_k{12,13}_screen.log`.
- Because both searches came close to the required feature rank, 600-second continuations from those checkpoints are running with eight pairing trials per target-rank state (seeds 17212/17213); logs are `out/logs/original_t194_k12_r2.log` and `out/logs/original_t194_k13_r2.log`. By 22:53 UTC each continuation had reached rank 388/388, but neither had produced paired terms in its first ~250 seconds. A 194-product result is only a candidate after pair completion, exact 40-bit conversion, relaxed scheduling, physical emission, and full family contract and official-verifier checks.
- The verified candidate package remains unchanged and its complete `SHA256SUMS` manifest still passes. No score improvement is claimed.


## Continuation (2026-11-07 22:57 UTC)

- The second affine shortlist completed 42/42 exact physical-emitter checks; no tested map reduced an incumbent loader's Toffoli count.
- Original-table target-194 continuations on loaders 12 and 13 both repeatedly reached rank 388/388 over 600 seconds, but emitted no paired decomposition. Pair replay then exhausted 384 randomized algebraic pairing trials for loader 12 and 192 for loader 13 across the exhaustively enumerated deterministic plane sets (5,885 and 5,858 planes respectively), without a basis.
- A further greedy-pair screen ran 256 randomized plane-order scans on loader 12 and 256 on loader 13. Neither selected 194 independent pairs spanning rank 388. This route is a bounded negative for these saved rank-388 relation spaces, not a lower bound on product count. The replay helper is `out/tools/replay_relation_pairing.py`; outputs/logs are `prev_df-cx/out/research/original_t194_k{12,13}_*` and `out/logs/original_t194_k{12,13}_{pairreplay,greedyreplay}.log`.
- The candidate remains unchanged at 4,246 Toffolis/pass. Its manifest verifies fully. No loader replacement or score improvement is claimed.


## Continuation (2026-11-07 23:05 UTC)

- A separate original-table target-194 screen for loader 14 (seed 17314, 120 seconds) reached rank 387/388 without a paired plan. Since it approached the target, a 600-second continuation is running from its best saved relation checkpoint with eight pairing trials per target-rank state (seed 17414). Logs/checkpoints: `out/logs/original_t194_k14_screen.log`, `out/logs/original_t194_k14_r2.log`, and `prev_df-cx/out/research/original_t194_k14_*`.
- The candidate and its verified files remain unchanged.


## Continuation (2026-11-07 23:22 UTC)

- Loader-14 target-194 search (seed 17314, 120 seconds) peaked at rank 387/388. The 600-second continuation (seed 17414) reached rank 388/388 repeatedly but produced no terms. A replay of 384 algebraic pair attempts and 256 randomized greedy scans on the exact 5,928-plane set also produced no 194-pair basis; the best greedy pairing held only 64 pairs. Artifacts: `out/logs/original_t194_k14_screen.log`, `out/logs/original_t194_k14_r2.log`, `out/logs/original_t194_k14_pairreplay.log`, and `prev_df-cx/out/research/original_t194_k14_*`.
- In a distinct target-195 search, loader 14 yielded an alternative 195-product decomposition (seed 17514). The converter passed the stored mixed tensor and all 40 output bits against the exact loader table. Relaxed scheduling and physical emission at 11, 12, 13, 14, and 15 requested phases all returned 14 cache computes, 278 Toffolis, 128 qubits, and exact physical deltas. Each MIP timed out with a feasible plan; none proves a lower cache bound.
- Exhaustive affine screening of all 322,560 low-address maps for this alternate decomposition found zero maps with a missing factor-co-occurrence pair (and the best 512 maps tied at 447 product-need incidences). Thus the alternate factorization did not expose the affine cache-savings mechanism. Artifacts are under `out/original_t195_k14/` and `out/relaxed_k14_rows1_2_4_8_b0_original_t195_s17514_p*/`; screening code supports `--decomp` in `out/tools/screen_affine_low_z.py`.
- No loader count or candidate score changed. The verified candidate package remains the unchanged 4,246-Toffoli family.


## Continuation (2026-11-07 23:25 UTC)

- A fresh grouping screen tested 300 random triple partitions for loader 14 at the 194-product relation budget. No plane space reached rank 388; the maximum was 343/388. All local tables and partitions are in `out/random_group_relations_k14_t194_s20115/result.json`; runner: `out/tools/screen_random_group_relations.py`. A separate 20-partition pilot peaked at 335/388. This random-group construction did not improve the fixed-group route.
- To test whether the result is loader-specific, original-table target-194 screens for loaders 4 and 8 (seeds 18104 and 18108, 120 seconds each) are now running. Logs/checkpoints are `out/logs/original_t194_k{4,8}_screen.log` and `prev_df-cx/out/research/original_t194_k{4,8}_screen_*`.


## Continuation (2026-11-07 23:28 UTC)

- Another original-table target-194 loader sweep found loader 4 near the rank threshold: seed 18104 peaked at 387/388 after 120 seconds. Its 600-second continuation is running from the best checkpoint (seed 18204). Loader 8 seed 18108 peaked at 344/388 over the same screen and is a bounded negative for this trajectory.
- Loader 9 target-194 (seed 18109, 120 seconds) is being screened concurrently as the next independent loader. Logs/checkpoints: `out/logs/original_t194_k{4,8,9}_screen.log`, `out/logs/original_t194_k4_r2.log`, and `prev_df-cx/out/research/original_t194_k{4,8,9}_*`.


## Continuation (2026-11-07 23:30 UTC)

- Loader-9 target-194 seed 18109 completed its 120-second screen at rank 342/388, with no basis or plan. The loader-5 target-194 screen (seed 18105) is now running; its first progress had rank 326/388. Loader-4's 600-second continuation has so far remained below its prior best rank 387/388.
- Logs/checkpoints: `out/logs/original_t194_k9_screen.log`, `out/logs/original_t194_k5_screen.log`, `out/logs/original_t194_k4_r2.log`, and `prev_df-cx/out/research/original_t194_k{4,5,9}_*`.


## Continuation (2026-11-07 23:35 UTC)

- Loader-5 target-194 seed 18105 completed at rank 345/388; loader-6 seed 18106 completed at rank 339/388. Neither reached full rank.
- Loader-7 target-194 seed 18107 is in its 120-second screen and has reached rank 387/388 so far. Loader-4's checkpoint continuation (seed 18204) reached rank 388/388 and remains in its 600-second budget.
- Logs/checkpoints: `out/logs/original_t194_k{5,6,7}_screen.log`, `out/logs/original_t194_k4_r2.log`, and `prev_df-cx/out/research/original_t194_k{4,5,6,7}_*`.


## Continuation (2026-11-07 23:42 UTC)

- Loader-4 target-194 continuation (seed 18204) repeatedly reached rank 388/388. A standalone replay on its 22,718-plane set exhausted 384 algebraic pairing trials and 256 greedy scans without 194 pairs; maximum greedy pairing was 68. This fixed relation space did not produce a 194-product decomposition. Log: `out/logs/original_t194_k4_pairreplay.log`; checkpoint: `prev_df-cx/out/research/original_t194_k4_r2_target_checkpoint_k4_s18204.npz`.
- Loader-7's 600-second continuation (seed 18207) has reached rank 388/388 repeatedly and remains active. No term set has been emitted so far.


## Continuation (2026-11-07 23:49 UTC)

- Loader-7 target-194 continuation (seed 18207) repeatedly reached rank 388/388 over 600 seconds without emitting terms. A replay is now testing 384 randomized pairing trials and 256 greedy scans on its saved 5,864-plane set; log/checkpoint: `out/logs/original_t194_k7_pairreplay.log`, `prev_df-cx/out/research/original_t194_k7_r2_target_checkpoint_k7_s18207.npz`.
- Loader-4's distinct target-195 decomposition (seed 18504) passes exact mixed-tensor and 40-bit loader-table checks. Its 11-, 12-, and 13-phase relaxed plans all emit 278 Toffolis with 14 cache computes at 128 qubits. Phase-14 scheduling is running; results are stored at `out/original_t195_k4/` and `out/relaxed_k4_rows1_2_4_8_b0_original_t195_s18504_p*/`.
- Loader-4 exhaustive affine screening of the alternate decomposition found zero missing co-occurrence pairs across all 322,560 maps; minimum product-need incidence is 452. The new relation factorization ties the incumbent and shows no affine cache route.


## Continuation (2026-11-07 23:51 UTC)

- Loader-7 target-194's 5,864-plane rank-388 space yielded no basis after 384 algebraic trials and 256 greedy scans; the greedy maximum was 63 pairs. Its fixed grouping route is negative. Log: `out/logs/original_t194_k7_pairreplay.log`.
- Loader-4's alternate target-195 factorization still emits 278 Toffolis with 14 cache computes at 15 phases (the same count as phases 11–14), at 128 qubits with an exact physical table. It remains a tie.
- Loader-10 target-194 is the next original-table screen, since its incumbent uses 195 products and a one-product reduction could still save a Toffoli if cache count does not rise.


## Continuation (2026-11-07 23:53 UTC)

- Loader-10 target-194 seed 18110 finished its 120-second screen at rank 344/388, without full rank or a plan. This fixed-group trajectory is a bounded negative. Log/checkpoint: `out/logs/original_t194_k10_screen.log`, `prev_df-cx/out/research/original_t194_k10_screen_search_k10_s18110_best.npz`.
- Loader-11 target-194 is the next original-table screen (seed 18111, 120 seconds); it starts from the saved 195-product relation space.


## Continuation (2026-11-07 23:56 UTC)

- Loader-11 target-194 seed 18111 completed its 120-second screen at rank 381/388. Since it approached the required rank, a 600-second continuation (seed 18211) is running from the best saved relation checkpoint with eight pair trials per target-rank state. Logs/checkpoints: `out/logs/original_t194_k11_screen.log`, `out/logs/original_t194_k11_r2.log`, and `prev_df-cx/out/research/original_t194_k11_*`.


## Continuation (2026-11-08 00:09 UTC)

- Loader-1 target-194 screening peaked at rank 2/388 on its saved grouping; 100 random triple partitions yielded zero candidate planes and no full-rank space. The target-194 route for that grouping model is not viable. Logs/data: `out/logs/original_t194_k1_screen.log`, `out/logs/random_group_relations_k1_t194_s20101.log`, and `out/random_group_relations_k1_t194_s20101/result.json`.
- Loader-12's alternate target-195 decomposition passed exact conversion, emitted at 277 Toffolis/13 caches/128 qubits, and had no lower cache count at 12 or 13 requested phases. An exhaustive affine screen found one missing pair for 4,608 of 322,560 maps; the best tested nontrivial map also emitted at 277/13. Results under `out/original_t195_k12/`, `out/relaxed_k12_rows1_6_2_8_b2_original_t195_s18512_map_*/`, and `out/original_t195_k12/affine_screen*.json`.
- Loader-13 produced a distinct exact target-195 decomposition (seed 18513); its conversion passes the stored mixed tensor and all 40 physical output bits. Its first relaxed-plan/emitter check is running.
- Loader-11 target-194's rank-388 space is in an expanded pairing replay (384 randomized algebraic trials and 256 greedy scans); plane set size is 5,920. Log/checkpoint: `out/logs/original_t194_k11_pairreplay.log`, `prev_df-cx/out/research/original_t194_k11_r2_target_checkpoint_k11_s18211.npz`.


## Continuation (2026-11-08 00:11 UTC)

- Loader-11's rank-388 target-194 space yielded no 194-pair basis after 384 randomized algebraic trials and 256 greedy scans over 5,920 planes. Maximum greedy pairing was 60. This is a bounded negative for that saved relation space; see `out/logs/original_t194_k11_pairreplay.log`.
- Loader-13's alternate target-195 factorization converts exactly but emits at 278 Toffolis with 14 caches under its 11-phase identity schedule. Its exhaustive affine screen found zero missing factor pairs in all 322,560 maps (best need incidence 446). 12- and 13-phase checks are running to see if a deeper schedule reaches 13 caches.
- Artifacts: `out/original_t195_k13/`, `out/relaxed_k13_rows1_2_4_8_b0_original_t195_s18513*`, and `out/logs/original_t195_k13_affine_screen.log`.

## Continuation (2026-11-08 00:17 UTC)

- Completed the alternate loader-13 target-195 decomposition screen across 11–15 requested phases. Every exact physical emission used 14 z-cache computes, 278 Toffolis, and 128 qubits; all phase-correction/table checks passed. The 12–15 phase MIPs timed out with feasible plans and bounds of 9–10 caches, so they do not prove an optimum. This alternate factorization ties the incumbent and does not improve the loader family. Results are under `out/relaxed_k13_rows1_2_4_8_b0_original_t195_s18513_p{11,12,13,14,15}/`; exact factor conversion and the exhaustive 322,560-map affine screen are under `out/original_t195_k13/`.
- Started the requested seven-step Jacobi148 replay on `bundle/df_isabe_npz/submission.npz`, isolated at `out/jacobi148_isabe_rebuild/`. At this checkpoint steps 1–4 preserve `angle_words`, `U`, `tree_edges`, and `brot` exactly and return lambda_eff=46.89198912604098. Tiny W/H2_I rotations had started; steps 5–7 were still running. The source NPZ SHA-256 is `29418b6ca403c418a5535a31f2f6483e6f79e2b3fd8ba65465c071b44f31b375`; its angle-word table exactly matches the verified candidate.

## Continuation (2026-11-08 00:24 UTC)

- Built `out/candidates/isabe_relaxed_affine_v1/` by keeping the verified 4,246-Toffoli relaxed-affine loaders and replacing only the submission NPZ with `bundle/df_isabe_npz/submission.npz`. The source angle words, U vectors, and tree edges match the verified loader source exactly. The XOR contract passed 8 trials for all 15 loaders at seeds 12345 and 98765 (292,800 samples/seed, zero failures); the official verifier passed default, `robust-a`, and `robust-b` (78,080 shots/salt). Score: 303,426,713.7768467, Q=427, T=15,154, lambda_eff=46.89198912659795. The complete candidate manifest passes `sha256sum -c SHA256SUMS`. This is 9,610.0565 lower than the previous local candidate score.
- The exact requested Jacobi148 stack on the isabe archive completed at seed 7/sweep 100. All seven steps preserved `U`, `tree_edges`, `angle_words`, and `brot` exactly. The first step accepted 23 tiny rotations; across the full stack, W and H2_I changed by at most 1.89e-8 and 5.17e-8. The seven output archives are byte-identical to each other (SHA-256 `49bd6397ba836ac1a45ccc5733ce5c2ad24a361ad1eec502ce16d5623b8c1b7e`) and report lambda_eff=46.89198912604098, only 5.57e-10 below the input evaluator result. Seed 7 had zero accepted rotations after sweep 1. This pairwise stack does not materially improve the refit; random orthogonal restarts are next.

## Continuation (2026-11-08 00:40 UTC)

- The seven-step Jacobi148 replay on the isabe NPZ completed. Every step preserves `U`, `tree_edges`, `angle_words`, and `brot`; the final λeff is 46.89198912604098 (official score estimate 303,426,713.7732 at the current T/Q, only 0.0036 below the already verified isabe package). Intermediate W/H2_I changes are at most 1.89e-8 / 5.17e-8. The replay artifacts and hashes are in `out/jacobi148_isabe_rebuild/`.
- Four independent Haar starts, each descended for 20 sweeps, are all worse (best λeff 51.8709516380). Eight near-identity starts (12 random Givens per factor block, angle σ=0.2), descended for four sweeps, are also worse (best λeff 46.9173088195). Continuing that best start for 20 more sweeps reaches λeff 46.9095444004 while its Jacobi objective remains above the isabe baseline; no gauge candidate is promoted from these screens. The exact starting Gram matrices change by at most 8.9e-15 and all word/structure invariants remain fixed. Artifacts are under `out/jacobi148_isabe_random_restarts/` and `out/jacobi148_isabe_local_perturbations/`.
- Prepared a new loader-12 target-194 search in the previously promising nontrivial low-address affine coordinates (`rows=[1,6,2,8]`, offset 2), using the saved rank-388 target checkpoint as a seed. This changes the relation-search geometry while retaining the exact table up to the reversible address conjugation; base tensor round-trip is exact. The bounded search is starting next.

## Continuation (2026-11-08 01:04 UTC)

- The k12 target-194 search in affine coordinates `rows=[1,6,2,8]`, offset 2 completed three trajectories (180, 300, and 600 seconds). Their best feature ranks were 383, 387, and 388/388. The full-rank trajectory remained at rank 388 repeatedly but emitted no terms. A separate pairing replay over four independent 5,877-plane sets tried 384 algebraic pairings and 256 greedy scans per set; it found no 194-pair basis (maximum greedy pairing 67). This is a bounded negative for this saved coordinate and relation-space geometry; the transformed exact table and checkpoints remain under `prev_df-cx/out/research/affine_k12_rows1_6_2_8_b2_t194*`, with replay log `out/logs/affine_k12_t194_pair_replay.log`.
- A second transformed-coordinate target-194 screen is starting for loader 14 using rows `[3,6,9,8]`, offset 5 and its saved rank-388 checkpoint. The full-grid affine table transformation round-trips exactly.

## Continuation (2026-11-08 01:17 UTC)

- Loader-14 target-194 in affine coordinates `rows=[3,6,9,8]`, offset 5 reached rank 388/388 in its 180-second screen. The expanded replay on four 5,898-plane sets (384 algebraic pairing trials and 256 greedy scans per set) found no 194-pair basis; maximum greedy pairing was 67. Artifacts are `prev_df-cx/out/research/affine_k14_rows3_6_9_8_b5_t194*` and `out/logs/affine_k14_t194_{screen,pair_replay}.log`.
- A second loader-14 affine-coordinate map (`rows=[1,2,4,9]`, offset 8) is being screened from the original saved rank-388 checkpoint. `out/tools/transform_relation_base_affine.py` now builds and round-trip-checks these transformed bases reproducibly.

## Continuation (2026-11-08 01:27 UTC)

- Loader-14 affine map 2 (`rows=[1,2,4,9]`, offset 8) reached rank 388/388 in a 180-second screen. The expanded replay over four 5,916-plane seeds (384 algebraic pair trials and 256 greedy scans per seed) found no basis; maximum greedy pairing was 66. Artifacts are `prev_df-cx/out/research/affine_k14_rows1_2_4_9_b8_t194*` and `out/logs/affine_k14_t194_{screen_map2,pair_replay_map2}.log`.
- Both loader-14 affine maps reach full feature rank, but their replayed spaces remain poorly pairable. A guided pairability run on map 2 (seed 59224, 600-second budget) started from feature/pair ranks 388/198, peaked at pair rank 204/388, and produced no paired 194-product plan; its final mutation had feature rank 384. This is a bounded negative for that guided trajectory. Log/checkpoints: `out/logs/affine_k14_pairguided.log` and `prev_df-cx/out/research/pairguided_k14_s59224_{best,target}.npz`.

## Continuation (2026-11-08 02:47 UTC): rank-compressed generic compiler and amplitude-mask screen

- `out/tools/compile_xor_loaders.py` now has a one-command exact generic compiler path. For each low-address z monomial, it factors the address-by-output coefficient matrix over GF(2) and emits one product per matrix rank, then combines identical address/output factors across z monomials when their dependency closure fits the eight clean cache slots. The emitted product uses an arbitrary y truth function (represented in the emitter's full-rank y basis), an XOR of z monomials, and arbitrary-payload output fanout. Four hundred random GF(2) matrices reconstructed exactly; every compiled KMB also passes the emitter's exact physical-table, phase, selection, and workspace checks. The verified current word hash still takes the exact-family shortcut: 4,246 Toffolis/pass, Q=128, all 15 KMB SHA-256 values byte-match the verified candidate, and its archive arrays are identical. A fresh bundled contract run on this rebuild passes all 15 loaders at seed 12,345 (8 trials, zero failures).
- On three independent brot-8 angle-coordinate perturbations at σ=0.2 LSB (1.18–1.24% of words changed), the rank-compressed/cross-mask-merged compiler emits 7,131, 6,919, and 7,260 Toffolis/pass at 128 qubits. The earlier one-hot compiler cost 14,663, 13,416, and 15,255/pass on those same tables. The bundled XOR checker passes all 15 loaders at both seeds 12,345 and 98,765, 8 trials each (14,262 / 13,838 / 14,520 Toffolis reported because it counts forward and reverse recovery). The extended checker also recovers the exact input angle table and reports zero word, phase, selection, or workspace failures. These NPZs update `angle_words` and decoded `U`, but W/H2 are not refit, so they are compiler benchmarks rather than score candidates.
- The amplitude mask replays each original Givens rotation and frees at most four low bits on two-body rows when `floor(log2(AREF/|parent|))` permits it. At AREF=0.02, masking all 75 angle columns frees 27,139/686,400 bits (3.954%); zero and path-DP assignments compile to 7,577 and 7,582 Toffolis/pass. At AREF=0.01 and 0.05 the all-zero assignment costs 7,282 and 8,065/pass. The bundled XOR checker passes the AREF=0.02 zero and path families at seed 12,345 (8 trials, all 15 loaders, zero failures). These results miss the lead's ≥8% loader-reduction target and do not improve the 4,246/pass source family.
- Focusing the AREF=0.02 mask on loaders 0 and 10 frees 2,773 bits (0.404% of the full two-body angle-bit table). Zero assignment costs 4,900/pass; a path-DP choice minimizing inter-batch delta Hamming costs 4,894/pass. Both pass the bundled XOR contract at seed 12,345. They make loaders 10/11 substantially more expensive (baseline 277/278; zero 565/563; path 562/560), so this simple mask assignment is a bounded negative for the selected pair.
- A one-bit greedy search from the original loader-0/10 assignment tested all 2,773 free bits using the compiler's direct-vs-correction product plus cache-plan proxy and accepted no flips. A zero-start sweep accepted 27 flips and lowered the focused proxy from 1,747 to 1,679; exact compilation gives 4,834 Toffolis/pass, 128 qubits. It passes the bundled XOR contract at seeds 12,345 and 98,765 (8 trials × 15 loaders, zero failures), but remains 588 Toffolis/pass above the source family. A random-start sweep accepted 25 flips and ended at proxy 1,695, worse than zero-start; no exact compile was warranted.
- The alternate loader-0/13 AREF=0.02 zero assignment frees 3,905 bits (0.569% of the full table) and costs 4,934 Toffolis/pass, with loader 13 at 579 versus its 277 baseline. It passes the bundled XOR checker at seed 12,345. No selected amplitude-mask assignment has met the ≥8% loader reduction criterion.
- Before the lead closed shape work, the one-hot fallback priced R=7 and R=6 truncated tables at 16,140 and 13,995 Toffolis/pass and 119/110 qubits; the rank-compressed path later reduced those to 9,559 and 9,391, with both dynamic XOR checks passing at two seeds. Brot-7 ranked fallback was 8,993/pass, 123 qubits, also contract-checked. These were benchmark-only tables with stale weights. The latest lead notes close brot-7 and small-B shape work due to accuracy infeasibility; those branches are stopped.
- The earlier table-shape probes (R=7/6; 16,140/13,995 Toffolis/pass with the one-hot mixed-ANF fallback) and brot-7 probes (18,300/pass, 123 qubits) were benchmark-only, not score candidates. Lead notes now close brot-7 and small-B shape work because the required factorization accuracy is infeasible; these lines are retained as compiler pricing data, and no further work is being spent on those shapes.

## Continuation (2026-11-08 03:04 UTC): compiler rebuild and amplitude-mask closeout

- Recompiled the verified isabe submission to `out/generic_compile_current_v4/`. Every NPZ array and all 15 loader KMB SHA-256 hashes match `out/candidates/isabe_relaxed_affine_v1/`; the rebuilt KMB family passes the bundled arbitrary-payload XOR contract for all 15 loaders, 8 trials each, at seed 12,345 with zero failures. The candidate manifest still passes its complete `SHA256SUMS` check. The official cost remains the already verified 303,426,713.7768; the rebuild does not change the candidate.
- Screened zero assignments for every pair `{loader 0, loader k}`, k=1..14, at AREF=0.02 using the compiler proxy. Every affected-loader sum was above the source baseline by 34–616 proxy units. The only small mask, k=1, has 51 free bits; 64 randomized coordinate-descent starts on that pair produced proxy values 912–927 against the source baseline 904. The all-zero assignment plus descent reached 916. This closes the amplitude-mask assignment branch against the lead's ≥8% reduction gate; no mask family was promoted or claimed as a score candidate. Reproducible screen: `out/tools/screen_amplitude_pair_proxies.py` and `out/dontcare_focus/zero_pair_screen_aref0.02.json`.
- The multistart helper is `out/tools/search_amplitude_dontcares_multistart.py`; the complete seed-by-seed screen is `out/dontcare_focus/multistart_0_1_aref0.02.json`, with run log `out/logs/multistart_0_1_aref0.02.log`. Lowering the best candidate score still requires an accuracy-validated word/refit package from the fitting roles and exact loader checks for those words.

## Continuation (2026-11-08 03:10 UTC): generic fallback audit and new mask/cache screens

- Fixed a command guard in `out/tools/compile_xor_loaders.py`: `--generic-only` previously still took the exact-hash source-family shortcut for the unchanged verified word table. With the guard fixed, a fresh full-table mixed-ANF/rank compilation emits 8,501 Toffolis/pass (per-loader `[605,605,605,605,553,553,553,553,552,553,553,552,553,553,553]`), at at most 128 qubits. This is an exact generic compiler benchmark, not a score candidate; it is 4,255 Toffolis/pass above the specialized 4,246 family. Output/log: `out/generic_rank_current_v2/`, `out/logs/generic_rank_current_v2.log`.
- Started a multistart amplitude-mask search on rotation column group 3 (AREF=0.02; 718 free low bits), 32 randomized one-bit-descent starts from the original words. It uses the exact direct-vs-source-correction product choice plus cache-plan proxy; full emission and verifier checks are pending if the proxy improves. Log/result: `out/logs/multistart_loader3_aref0.02.log`, `out/dontcare_focus/multistart_loader3_aref0.02.json`.
- A 45-second 13-phase relaxed-cache MIP for loader 4 emitted an exact 14-cache, 278-Toffoli circuit at 128 qubits, tying the incumbent. The solve remained feasible at the time limit with an 8-cache dual bound, so this is not an optimality proof. A 300-second continuation is running from the same model; artifacts: `out/relaxed_k4_rows1_2_4_8_b0_p13/` and `out/relaxed_k4_rows1_2_4_8_b0_p13long/`; logs: `out/logs/relaxed_k4_deep13.log` and `out/logs/relaxed_k4_deep13long.log`.
- Resource log: two CPU-bound searches are active in the local Python 3.13 environment; peak observed RSS is about 140 MiB per process. No candidate files have changed.

## Continuation (2026-11-08 03:20 UTC): loader-4 deep MIP result

- The 300-second, 13-requested-phase relaxed cache MIP for loader 4 again emitted 14 cache computes / 278 Toffolis at 128 qubits. HiGHS found a feasible plan using 6 active phases and improved its lower bound from 8 to 10, but did not find a 13-cache plan. This is a bounded negative for this phase model/runtime, not a proof that 13 is impossible. Result: `out/relaxed_k4_rows1_2_4_8_b0_p13long/result.json`; log: `out/logs/relaxed_k4_deep13long.log`.
- The loader-3 AREF=0.02 multistart has completed 8/32 starts. The best source-proxy value is 582, equal to its original baseline; the remaining 24 starts continue. Progress: `out/logs/multistart_loader3_aref0.02.log`.
- Resource log: loader-4 MIP used about 200 MiB RSS and 300 seconds on one CPU; the amplitude search remains active at about 90 MiB RSS on one CPU.

## Continuation (2026-11-08 03:28 UTC): loader-5 cache MIP

- Loader 5's 300-second, 13-phase relaxed cache MIP emitted an exact 14-cache / 278-Toffoli circuit at 128 qubits. Its feasible plan uses all 13 requested phases; the dual bound is 11. This did not improve the incumbent. Result/log: `out/relaxed_k5_rows1_2_4_8_b0_p13long/result.json`, `out/logs/relaxed_k5_deep13long.log`.
- A 300-second deep MIP for loader 6 is running under the same model. The loader-3 AREF=0.02 search remains at 8/32 starts with no proxy reduction (best 582, baseline 582).
- Resource log: loader-5 MIP used about 222 MiB RSS and 300 seconds on one CPU.

## Continuation (2026-11-08 03:35 UTC): affine y-coordinate span bound

- Extended the earlier y-bit-permutation screen with an exact GF(2) rank check on every loader's current product decomposition. The used y functions span 76 dimensions on the 77 valid y rows and project onto all 69 nonlinear directions modulo the seven linear address bits and constants. Any invertible affine y-coordinate change preserves the affine-function subspace and acts invertibly on the quotient, so it cannot reduce the 69 independent nonlinear y functions required by these decompositions. This closes the affine y-coordinate route for the current product terms; it does not bound a new product factorization. Script/result: `out/tools/screen_y_affine_span.py`, `out/y_affine_span_bounds.json`, `out/logs/y_affine_span.log`.
- Loader-6's 13-phase cache MIP is still running (300-second limit). Loader-3 mask search remains at 8/32 starts, proxy 582 versus baseline 582.

## Continuation (2026-11-08 03:39 UTC): loader-6 cache MIP

- Loader 6's 300-second, 13-phase relaxed cache MIP emitted 14 cache computes / 278 Toffolis at 128 qubits, with an 11-cache dual bound and all 13 requested phases active. It ties the incumbent; no loader or candidate files changed. Result/log: `out/relaxed_k6_rows1_2_4_8_b0_p13long/result.json`, `out/logs/relaxed_k6_deep13long.log`.
- A corresponding 300-second MIP is running on loader 7. The loader-3 AREF=0.02 multistart remains at 8/32 starts, proxy 582 equal to baseline.
- Resource log: loader-6 MIP used about 185 MiB RSS and 300 seconds on one CPU.
- Rechecked the current candidate package manifest after the new tool/report edits: every file in `isabe_relaxed_affine_v1/SHA256SUMS` verifies; its stored XOR JSONs both say all_ok and all three official JSONs say PASS. Log: `out/logs/isabe_manifest_continuation.log`.

## Continuation (2026-11-08 03:45 UTC): loader-7 cache MIP

- Loader 7's 300-second, 13-phase relaxed cache MIP emitted 14 cache computes / 278 Toffolis at 128 qubits, with an 11-cache dual bound and all 13 phases active. This ties the incumbent and continues the same bounded pattern across loaders 4–7. Result/log: `out/relaxed_k7_rows1_2_4_8_b0_p13long/result.json`, `out/logs/relaxed_k7_deep13long.log`.
- Starting a source-initial one-bit descent on the 718-bit loader-3 AREF=0.02 mask to complement the randomized-start search. The randomized search remains at 16/32 starts, best proxy 582 equal to baseline.

## Continuation (2026-11-08 03:48 UTC): source-start mask descent

- The source-start 718-bit AREF=0.02 one-bit descent for loader group 3 accepted zero flips; exact compiler-proxy totals stayed 302+280=582 across loaders 3 and 4. The randomized-start search has the same best/baseline through 16/32 starts. This is a negative for single-bit changes on the selected mask. Output: `out/dontcare_focus/source_descent_loader3_aref0.02.search.json`; log: `out/logs/source_descent_loader3_aref0.02.log`.
- The 8-trial XOR-contract run on the exact generic mixed-ANF fallback family (8,501 Toffolis/pass) is running at seed 12,345. It is a compiler-validity check, not a candidate; the emitter already passed full physical-table/phase/workspace checks on all 15 KMBs.

## Continuation (2026-11-08 03:53 UTC): generic fallback XOR-contract result

- The corrected `--generic-only` compilation of the current 1,220-address word table passed the arbitrary-payload XOR contract for all 15 loaders at seed 12,345: 8 trials and 9,760 samples per loader, zero word/phase/selection/workspace/address failures. It remains 8,501 forward Toffolis/pass, so it does not compete with the specialized 4,246 family. Contract JSON/log: `out/generic_rank_current_v2/xor_contract_seed12345.json`, `out/logs/xor_generic_rank_current_v2_seed12345.log`.

## Continuation (2026-11-08 03:49 UTC): loader-3 AREF=0.05 source descent; generic fallback second seed

- The source-initial AREF=0.05 loader-3 descent examined all 2,706 mask bits and accepted zero flips; the adjacent-loader proxy remains 302+280=582. This mask frees 2,706 of 45,760 two-body loader bits (5.91%), above the lead’s <=5% gate, so it is only a negative proxy screen. It emitted no circuit and no accuracy/score claim. Artifacts: `out/dontcare_focus/source_descent_loader3_aref0.05.search.json`, `out/logs/source_descent_loader3_aref0.05.log`.
- The exact generic mixed-ANF/rank fallback also passes the arbitrary-payload XOR contract at seed 98,765: 8 trials and 9,760 samples per loader, zero failures across all 15 loaders. Together with seed 12,345 this validates the generic compiler path at both required seeds, though its 8,501 Toffolis/pass remain 4,255 above the specialized candidate. JSON/log: `out/generic_rank_current_v2/xor_contract_seed98765.json`, `out/logs/xor_generic_rank_current_v2_seed98765.log`.

## Continuation (2026-11-08 03:51 UTC): amplitude mask eligibility by loader

- Recounted AREF=.02/.05 masks against each loader’s two-body word bits, for per-entry caps 3 and 4. At AREF=.05, loader 6 is the only broad mask in this screen that reaches the lead’s <=5% per-loader gate at cap 4: 2,270/45,760 bits = 4.96%. Loader 3’s 2,706 bits are 5.91%, and most later groups are above 7%; those masks are outside the stated limit. Full counts: `out/dontcare_focus/amplitude_free_fraction_by_loader.json`.
- Started a source-initial AREF=.05 descent on loader 6 and its dependent adjacent loader 7 (log `out/logs/source_descent_loader6_aref0.05.log`). The loader-3 AREF=.02 randomized screen remains active at 24/32 starts, best proxy 582 equal to baseline.

## Continuation (2026-11-08 03:56 UTC): loader-1 13-phase cache MIP

- A 300-second relaxed MIP with 13 requested phases for loader 1 returned a feasible 14-cache plan (dual bound 11); the exact emitter verified its table, phase, and workspace at 128 qubits. It ties the incumbent at 299 Toffolis, so there is no candidate change. This remains a bounded timeout result, not an optimality proof. Artifacts: `out/relaxed_k1_rows1_2_4_8_b0_dfxorresume/result.json`, `out/logs/relaxed_k1_deep13_resume.log`.

## Continuation (2026-11-08 03:56 UTC): eligible loader-6 AREF=.05 source descent

- The loader-6 AREF=.05 mask is 2,270/45,760 bits (4.96%, inside the lead’s 5% limit). A source-initial one-bit descent tested all mask coordinates and accepted zero flips; the adjacent loader-6/7 proxy remains 279+281=560. This is a bounded local negative; it does not exclude randomized starts. No KMB was emitted. Artifacts: `out/dontcare_focus/source_descent_loader6_aref0.05.search.json`, `out/logs/source_descent_loader6_aref0.05.log`.
- Started the 13-phase/300-second relaxed MIP for loader 9 at 128 qubits; result pending.

## Continuation (2026-11-08 03:58 UTC): loader-3 mask multistart closeout; loader-6 randomized descent

- The loader-3 AREF=.02 search finished all 32 randomized starts over 718 free bits. Each source-proxy descent ended at 788–850 versus the unchanged source assignment’s 582; the best remained the source, with no accepted flips. This closes those 32 starts as a bounded negative. Result: `out/dontcare_focus/multistart_loader3_aref0.02.json`, log `out/logs/multistart_loader3_aref0.02.log`.
- Loader 6 at AREF=.05 is the current eligible amplitude mask: 2,270 free bits (4.96% of the loader’s two-body word bits). Its source-start descent accepted zero flips. An eight-start randomized descent is now running; its proxy touches loaders 6 and 7.

## Continuation (2026-11-08 04:02 UTC): loader-9 13-phase cache MIP

- Loader 9’s 300-second 13-phase relaxed MIP emitted 14 cache computes / 278 Toffolis, at 128 qubits. The dual bound is 11; HiGHS timed out with a feasible schedule. Exact physical table, phase, and workspace checks passed, but the candidate count is unchanged. This is bounded evidence only. Artifacts: `out/relaxed_k9_rows1_2_4_8_b0_dfxorresume/result.json`, `out/logs/relaxed_k9_deep13_resume.log`.

## Continuation (2026-11-08 04:08 UTC): loader-11 13-phase cache MIP

- Loader 11’s 300-second relaxed MIP with 13 requested phases returned 14 cache computes (bound 10), exact-emitting 278 Toffolis at 128 qubits. This ties the candidate and is not an optimality proof. Artifacts: `out/relaxed_k11_rows1_2_4_8_b0_dfxorresume/result.json`, `out/logs/relaxed_k11_deep13_resume.log`.

## Continuation (2026-11-08 04:14 UTC): loader-14 and full 14-cache p13-screen closeout

- Loader 14’s 300-second 13-phase relaxed MIP emits 14 cache computes / 278 Toffolis at 128 qubits (dual bound 11), and exact physical checks pass. This ties the incumbent. Together with the previous 300-second screens for loaders 1, 4–7, 9, and 11, every current 14-cache identity-coordinate loader in this family has now been screened at p13; none found a lower schedule. These time-limited MIPs do not prove optimality. Loader-14 result/log: `out/relaxed_k14_rows1_2_4_8_b0_dfxorresume/result.json`, `out/logs/relaxed_k14_deep13_resume.log`.
- A p15 relaxed cache MIP is starting on loader 1 as a follow-up to test whether the phase-count limit restricted the p13 result. The eligible loader-6 AREF=.05 random mask search remains active.

## Continuation (2026-11-08 04:19 UTC): loader-1 p15 cache MIP

- The 300-second relaxed MIP for loader 1 with 15 requested phases still emits 14 cache computes / 299 Toffolis at 128 qubits (dual bound 10), exactly the same count as p13. Exact physical emission passed. Increasing the allowed phase count did not help this loader; the time-limited solve is not a lower-bound proof. Result/log: `out/relaxed_k1_rows1_2_4_8_b0_dfxorresume_p15/result.json`, `out/logs/relaxed_k1_deep15_resume.log`.
- Starting a corresponding p15 solve on loader 9, whose p13 model also returned 14 caches.

## Continuation (2026-11-08 04:25 UTC): loader-9 p15 cache MIP

- Loader 9’s 300-second p15 relaxed MIP still emits 14 cache computes / 278 Toffolis at 128 qubits, with a bound of 9 and 10 active phases. Exact physical checks pass; there is no loader reduction. Result/log: `out/relaxed_k9_rows1_2_4_8_b0_dfxorresume_p15/result.json`, `out/logs/relaxed_k9_deep15_resume.log`.
- A p15 follow-up is now running on loader 4.

## Continuation (2026-11-08 04:31 UTC): loader-4 p15 cache MIP

- Loader 4’s 300-second p15 relaxed MIP emits 14 cache computes / 278 Toffolis at 128 qubits (dual bound 10), with exact physical checks passed. It matches the incumbent. Result/log: `out/relaxed_k4_rows1_2_4_8_b0_dfxorresume_p15/result.json`, `out/logs/relaxed_k4_deep15_resume.log`.
- Starting a p15 solve for loader 5, whose existing exact plan has three active phases.

## Continuation (2026-11-08 04:36 UTC): loader-5 p15 cache MIP

- Loader 5’s 300-second p15 relaxed MIP still emits 14 cache computes / 278 Toffolis at 128 qubits, with dual bound 11 and nine active phases. Exact physical checks passed; this does not improve the candidate. Result/log: `out/relaxed_k5_rows1_2_4_8_b0_dfxorresume_p15/result.json`, `out/logs/relaxed_k5_deep15_resume.log`.
- Starting the same p15 screen for loader 6.

## Continuation (2026-11-08 04:39 UTC): loader-6 AREF=.05 multistart closeout

- All eight random starts on the eligible 2,270-bit (4.96%) AREF=.05 loader-6 mask completed. Their adjacent-loader proxies range 959–998, compared with the untouched source value 560. The source assignment remains best (no accepted flips); this closes the eight sampled starts as a negative. No candidate circuit was emitted. Result/log: `out/dontcare_focus/multistart_loader6_aref0.05.json`, `out/logs/multistart_loader6_aref0.05.log`.
- Starting an eight-seed random descent on the smaller AREF=.02 loader-6 mask (525 free bits; 1.15%) as a more conservative follow-up.

## Continuation (2026-11-08 04:42 UTC): loader-6 p15 cache MIP

- Loader 6’s p15 relaxed MIP returns 14 cache computes / 278 Toffolis at 128 qubits (dual bound 11; 10 active phases) after 300 seconds. The exact physical checks pass; this ties the incumbent. Result/log: `out/relaxed_k6_rows1_2_4_8_b0_dfxorresume_p15/result.json`, `out/logs/relaxed_k6_deep15_resume.log`.
- Starting the p15 screen on loader 7.

## Continuation (2026-11-08 04:48 UTC): loader-7 p15 cache MIP

- Loader 7’s 300-second p15 relaxed MIP remains at 14 cache computes / 278 Toffolis with 11 active phases and dual bound 11. Exact table, phase, and workspace checks pass at 128 qubits. It ties the incumbent. Result/log: `out/relaxed_k7_rows1_2_4_8_b0_dfxorresume_p15/result.json`, `out/logs/relaxed_k7_deep15_resume.log`.
- Starting p15 for loader 11.

## Continuation (2026-11-08 04:49 UTC): loader-6 AREF=.02 multistart closeout

- All eight loader-6 AREF=.02 randomized descents completed over 556 mask bits (1.22% of the 45,760 bits). Final adjacent-loader proxies range from 740 to 783, above the unchanged source proxy 560; no random assignment is promoted. Result/log: `out/dontcare_focus/multistart_loader6_aref0.02.json`, `out/logs/multistart_loader6_aref0.02.log`. Combined with the AREF=.05 screen, the loader-6 random-mask branch has no proxy reduction.
- Started a source-initial AREF=.02 descent for loader 7; its mask frees 1,665 bits (3.64%).

## Continuation (2026-11-08 04:54 UTC): loader-11 p15 and loader-7 exact compile

- Loader 11’s p15 MIP emits 14 cache computes / 278 Toffolis at 128 qubits, bound 10 and 13 active phases. It ties the incumbent; exact physical checks pass. Result/log: `out/relaxed_k11_rows1_2_4_8_b0_dfxorresume_p15/result.json`, `out/logs/relaxed_k11_deep15_resume.log`.
- The one-bit loader-7 AREF=.02 assignment exact-compiles through `compile_xor_loaders.py` to 4,316 Toffolis/pass, max 128 qubits. This is 70 above the 4,246 candidate, so the compiler proxy’s two-point decrease does not translate to physical cost. The official metric evaluator still reports error_1=0.0199999997653 and error_2=0.0199999997802 (both pass), lambda_eff=46.8919891266, and gap in domain. It is not a candidate because loader cost rises. Exact contract checks at two seeds are running before this branch is closed. Artifacts: `out/dontcare_focus/compiled_loader7_aref0.02_source/`, `out/dontcare_focus/source_descent_loader7_aref0.02.metrics.json`.
- Loader 14’s p15 solve is running.

## Continuation (2026-11-08 04:56 UTC): loader-7 one-bit table contract checks

- The 4,316-Toffoli/pass exact compile of the one-bit loader-7 mask passes the arbitrary-payload XOR contract for all 15 loaders at seeds 12,345 and 98,765 (8 trials × 9,760 addresses/loader each; zero word, phase, selection, or workspace failures). This validates the emitted family but does not alter the cost result: the full generic rebuild is +70/pass, and a partial two-loader replacement is still +8/pass before further scheduling. Contract logs/JSON: `out/logs/xor_contract_loader7_aref0.02_seed{12345,98765}.log`, `out/dontcare_focus/compiled_loader7_aref0.02_source/xor_contract_seed{12345,98765}.json`.
- Added `--words` to `out/tools/test_relaxed_loader.py` so an exact correction decomposition can be scheduled against a changed word archive; next I’m testing the changed loader 7 and its affine-mapped neighbor 8 with their current base decompositions.

## Continuation (2026-11-08 04:59 UTC): loader-14 p15 and full high-phase screen closeout

- Loader 14’s p15 relaxed MIP emits 14 cache computes / 278 Toffolis (bound 11, nine active phases) and passes exact physical checks at 128 qubits. This ties the incumbent. Together with p15 screens on loaders 1, 4–7, 9, and 11, every incumbent 14-cache loader has now been checked at 15 phases; all tie at 14. These are time-limited MIP results, not proofs. Artifacts: `out/relaxed_k14_rows1_2_4_8_b0_dfxorresume_p15/result.json`, `out/logs/relaxed_k14_deep15_resume.log`.
- Testing the corrected mixed-ANF decomposition against the current affine coordinate maps for changed loaders 7/8, because the generic full-table compile omitted those candidate-specific transforms.

## Continuation (2026-11-08 05:11 UTC): changed loader-7/8 family XOR checks

- The targeted AREF=.02 table modifies one angle-word bit in loader group 7. Replacing only loaders 7 and 8 with their exact affine-coordinate correction decompositions emits 279 and 278 Toffolis respectively, producing 4,248/pass (+2 vs the incumbent). The combined 15-loader family passes the arbitrary-payload XOR contract at seeds 12,345 and 98,765 (8 trials × 9,760 samples per loader, zero failures) and exact physical checks, but is not a candidate because it costs more. Results/logs: `out/dontcare_focus/targeted_loader7_pair_aref0.02/`, `out/logs/xor_contract_targeted_loader7_pair_aref0.02_seed{12345,98765}.log`; corrected circuits are under `out/relaxed_k7_rows1_2_4_8_b0_maskcorr/` and `out/relaxed_k8_rows1_2_4_8_b1_maskcorr/`.
- Loader 5's AREF=.02 source-start descent remains in progress; at 500/1,329 mask bits it has accepted zero flips and its adjacent-loader proxy is unchanged at 560. I started a 1,200-second 27-phase relaxed-cache MIP on loader 4 to test whether additional state transitions expose a 13-cache schedule; an improvement will be accepted only after exact physical emission. Log: `out/logs/relaxed_k4_dfxor_p27_1200.log`.

## Continuation (2026-11-08 05:20 UTC): exact cache-state DP and loader-5 mask closeout

- The loader-5 AREF=.02 source-start descent examined all 1,329 eligible low-bit positions and accepted zero changes. Its exact compiler proxy remained 281+279=560 for loaders 5/6. This closes the source-start mask trajectory; no circuit or accuracy claim was made. Artifacts: `out/dontcare_focus/source_descent_loader5_aref0.02.search.json`, `out/logs/source_descent_loader5_aref0.02.log`.
- Added an exhaustive finite-state dynamic program over all 11-bit nonlinear z-cache subsets of size at most eight whose monomials are factorization-closed. It optimizes coverage of the antichain of all exact product/free-output cache needs, with cost equal to cache additions; each closed state supplies legal compute and erase factorizations. For loader 1 the DP minimum is 14 additions across 14 maximal need sets / 687 closed states; a six-phase exact emission agrees at 299 Toffolis, 128 qubits and verifies the physical table. For loader 4 it finds minimum 14 over 10 needs / 538 states; a five-phase exact emission agrees at 278 Toffolis, 128 qubits. Thus neither fixed decomposition has a lower schedule in this model. Code/results: `out/tools/exact_cache_state_dp.py`, `out/cache_dp_k1/exact_dp`, `out/cache_dp_k1/angle_k_1.kmb`, `out/cache_dp_k4/exact_dp`, `out/cache_dp_k4/angle_k_4.kmb`.
- The first DP batch attempted loader 3's 19-need dense array before a memory guard was added; it was killed by the 1 GiB sandbox before producing a result. The tool now estimates memory and skips oversized cases. The p27 loader-4 MIP was stopped after 9:26 when the exact DP established the 14-cache optimum over unrestricted closed-state paths, making the longer MIP redundant. It used up to 407 MiB RSS and produced no final result artifact; the DP exact-emission result supersedes it.

## Continuation (2026-11-08 05:38 UTC): exact cache-state optimization screen

- Generalized the cache scheduler to an exact dynamic program over every factorization-closed subset of the 11 nonlinear z masks (≤8 live) and every reachable union of product/free-output needs. The DP uses a directed-Hamming min transform and packed 4-bit distances; exact physical emission follows for each recovered minimum. It proves the current cache counts are minimal in this model for loaders 1 (14), 2 (13 under affine `[1,2,4,9]`/8), 3 (13), 4 (14), 5 (14), 6 (14), 7 (14), 8 (13 under identity/1), and 10 (13 under `[3,1,4,8]`/1). Their exact emitters reproduce the incumbent per-loader Toffoli counts at 128 qubits. Artifacts are under `out/cache_dp_k{1,2,3,4,5,6,7}/` and `out/cache_dp_affine_k{2,8,10}/`; tool: `out/tools/exact_cache_state_dp.py` and `out/tools/exact_cache_state_sparse_dp.py`.
- Ran the exact DP across all 384 input-bit-permutation-inequivalent affine maps with at least one missing product-pair cooccurrence for loaders 2 (144), 8 (192), and 10 (48). No map beat the selected incumbent coordinate maps or 13-cache counts. Screen: `out/tools/screen_affine_cache_dp.py`, `out/affine_cache_dp_screen/`, log `out/logs/affine_cache_dp_screen.log`.
- The sparse coverage DP ran for loader 3 in 18.5 seconds using a 491,782,144-node state table (nibble-packed); minimum 13 matches its current decomposition. Loader 5 (910,163,968 nodes, 455,081,984 packed bytes, 38.0 seconds) and loader 6 (484,638,720 nodes, 242,319,360 bytes, 19.2 seconds) each have a 14-cache minimum; exact emissions verify 278 Toffolis / 128 qubits. Loader 9 and lower-product loaders 11–14 exceed the configured 500 MB packed-DP budget, so they were skipped before allocating the full table.
- Loader 14's 1,200-second, 27-phase relaxed cache MIP is now running as the next attempt to find a 13-cache schedule outside the prior 15-phase timeout. Log: `out/logs/relaxed_k14_dfxor_p27_1200.log`.

## Continuation (2026-11-08 05:40 UTC): new lead closure instruction

- Re-read the updated `bundle/LEAD_NOTES.md` (mtime 05:27 UTC). The lead closes the DF task and says to stop DF loops after this active session because no don't-care or shape route approaches a meaningful score gain. The verified best remains `out/candidates/isabe_relaxed_affine_v1/` at 4,246 angle Toffolis/pass, score 303,426,713.7768; no candidate artifacts have been changed.
- The loader-14 27-phase MIP has now finished: after 1,200 seconds it returned a feasible 14-cache plan (dual bound 10), and exact physical emission verified 278 Toffolis at 128 qubits. It did not improve the incumbent; the result is a bounded timeout, not an optimality proof. With this final experiment complete and the lead’s DF closure instruction in force, the handoff remains the 4,246-Toffoli candidate. The exact DP and affine screens above supersede older bounded cache-schedule probes where noted.

## Continuation (2026-11-08 05:58 UTC): final loader-14 p27 result and handoff

- The 27-phase relaxed MIP on loader 14 reached its 1,200-second limit with a feasible 14-cache schedule, dual bound 10, and 18 active phases. The exact emitter verified the full physical delta at 278 Toffolis and 128 qubits. This does not improve the current 14-cache/278-Toffoli loader. Result/log: `out/relaxed_k14_rows1_2_4_8_b0_dfxor_p27_1200/result.json`, `out/logs/relaxed_k14_dfxor_p27_1200.log`.
- Final verification of the incumbent package: all files in `isabe_relaxed_affine_v1/SHA256SUMS` pass; both stored XOR-contract reports are `all_ok`; all three official verifier reports are `PASS`. Log: `out/logs/isabe_manifest_final.log`. No candidate files were changed.
- Final DF status per updated lead notes: task closed; best handoff remains `CANDIDATE READY: /home/user/work/out/candidates/isabe_relaxed_affine_v1 cost 303426713.7768 (xor_contract PASS)`. Tooling/handoff includes the specialized exact compiler and exact cache-state DP under `out/tools/`.
