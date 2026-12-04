CANDIDATE READY: /workspaces/vqcc/df_pipe/out/candidates/dfthcsos_relaxed_affine_h2i_gap_refit_v1 cost 303436312.3912761

# dfthcsos — FeMoCo DF-THC

## Executive summary

- The best fully verified candidate in this workspace is `out/candidates/dfthcsos_relaxed_affine_h2i_gap_refit_v1`, score **303,436,312.3913**. It passes all three official salts and the arbitrary-payload XOR contract (8 trials at seeds 12345 and 98765).
- It keeps the verified angle words and relaxed affine loaders, with 4,246 ANGLE Toffolis/pass, `lambda_eff=46.8934725099`, errors 19.9990/20.0000 mHa, and 9.9953e-10 Ha E-gap slack. Resources are 15,154 T and 427 qubits.
- The latest lead notes report **303,436,323.83** after stacking the Jacobi-148 W/H2_I refit. This workspace candidate scores 11.4387 lower and has passed the required XOR checks and all three official salts. It improves the preceding fixed-word refit by 0.3245 score points. The exact size-23 basis search is still active; its latest checkpoint has no product-count gain.
- Exact two-, three-, and four-relation searches found no product-count reduction. Five-relation blocks through union size 22 also found no reduction: the exact basis search solved 231 supports on loader 13 and 146 on loader 14 without a lower-cost basis.
- The reference-QROM `(8,143,45)` candidate remains verified but costs 495,646,120.05.
- Earlier reference-QROM precision/batch sweeps and pruning results remain historical comparisons.

## Claims table

| Claim | Evidence | Level |
| --- | --- | --- |
| Best workspace score is 303,436,312.3913 | `out/candidates/dfthcsos_relaxed_affine_h2i_gap_refit_v1/verification_summary.json`; PASS at default, robust-a, and robust-b | Official verify |
| Fixed-word H2_I refit passes arbitrary-payload XOR checks | `out/candidates/dfthcsos_relaxed_affine_h2i_refit_v1/xor_summary.json`; 8 trials × seeds 12345/98765, all 15 loaders | Contract check |
| Current margin refit passes arbitrary-payload XOR checks | `out/candidates/dfthcsos_relaxed_affine_h2i_margin_refit_v1/xor_summary.json`; 8 trials × seeds 12345/98765, all 15 loaders | Contract check |
| One-body margin variant is verifier-valid and lowers the measured score by 0.0000072 | `out/candidates/dfthcsos_relaxed_affine_h2i_margin_refit_v1/verification_summary.json`; all salts pass | Official verify |
| 1e-9 Ha gap-margin variant is verifier-valid and lowers the score by 0.3245 more | `out/candidates/dfthcsos_relaxed_affine_h2i_gap_refit_v1/verification_summary.json`; all salts pass | Official verify |
| Candidate retains the prior verified ANGLE circuits and 4,246 CCX/pass | Candidate NPZ/provenance, copied `angle_k_*.kmb`, `verified_metrics.json` | Artifact comparison / official metrics |
| Lead reports score 303,436,323.83 for relaxed z-cache loaders plus Jacobi-148 gauge refit | Newest section of `LEAD_NOTES.md`; lead-reported XOR seed 9393 and official salt lead-dfj-1 | Lead-reported verify |
| Best workspace score is 303,436,543.8937 | `out/candidates/dfthcsos_cap8s_relaxed_affine_all_v1/verification_summary.json`; PASS at default, robust-a, and robust-b | Official verify |
| Relaxed planner lowers loader 0 from 12 to 11 z-cache computes | `dfthcsos_cap8s_relaxed_affine_all_v1/plan_k0.json`; 4-phase MILP optimal, local emitter checks and full-family verification pass | Exact planner / official verify |
| The relaxed affine family uses 4,246 CCX/pass | `dfthcsos_cap8s_relaxed_affine_all_v1/build_stats.json`; all 15 circuits remain at 128 qubits | Emitter check |
| Five-relation blocks through union size 22 produce no product reduction on loaders 13 and 14 | `out/candidates/dontcare_output_basis/five_relation_block_basis_u22_exact_all.json`; exact basis search | Exact-search negative |
| Three affine coordinate maps reduce loader cache cost by three CCX/pass | `out/candidates/dfthcsos_cap8s_affine_k2k8k10_v1/build_stats.json`, exact map plan, and emitter checks | Exact planner / emitter check |
| Loader 10's affine map gives an optimal 13-cache four-phase plan | `out/candidates/dontcare_output_basis/k10_z_affine_plans.json`; MILP status optimal and coordinate substitution checked over the complete address domain | Exact planner / algebraic check |
| Re-emitted family passes arbitrary-payload XOR checks | `out/candidates/dfthcsos_cap8s_affine_k2k8k10_v1/xor_summary.json`; 8 trials × seeds 12345/98765 across all 15 loaders | Contract check |
| Best workspace score is 303,516,638.0058 | `out/candidates/dfthcsos_cap8s_affine_k2k8_v1/verification_summary.json`; PASS at default, robust-a, and robust-b | Official verify |
| Re-emitted family passes arbitrary-payload XOR checks | `out/candidates/dfthcsos_cap8s_affine_k2k8_v1/xor_summary.json`; 8 trials × seeds 12345/98765 across all 15 loaders | Contract check |
| Aggregate loader cost is 4,248 CCX per pass | `out/candidates/dfthcsos_cap8s_affine_k2k8_v1/build_stats.json`; local emitter self-checks all valid addresses, measurement branches, and workspace cleanup | Exact emitter check |
| Affine maps on loaders 2 and 8 reduce aggregate cache cost by two CCX per pass vs. cap8s_v3 | candidate `build_stats.json` and saved phase plans; 13 caches each instead of 14 | Exact planner / emitter check |
| Best workspace score is 307,841,720.0621 | `out/candidates/dfthcsos_z_affine_k2k8_v1/verification_summary.json`; PASS at all three required salts | Official verify |
| Affine-coordinate loaders pass the arbitrary-payload contract | `out/candidates/dfthcsos_z_affine_k2k8_v1/xor_summary.json`; 8 trials × seeds 12345/98765 across all 15 loaders | Contract check |
| Full GL(4,2) scan found exact 13-cache plans for loaders 2 and 8 | `out/candidates/dontcare_output_basis/k2_z_affine_plans.json`, `k8_z_affine_plans.json`; four-phase MILPs optimal | Exact planner |
| Best workspace score is 308,562,567.0715 | `out/candidates/dfthcsos_publiclate_offset_lambda_v1/verification_summary.json`; PASS at all three required salts | Official verify |
| Offset-lambda candidate passes arbitrary-payload checks | `out/candidates/dfthcsos_publiclate_offset_lambda_v1/xor_summary.json`; 8 trials × seeds 12345/98765 across all 15 loaders | Contract check |
| Team leader is 303,596,804.8559 | `LEAD_NOTES.md`, df-mc `DF_MC_REPORT.md`; two official salts and two XOR seeds reported by lead | Lead-reported official verify |
| Public-word offset-lambda fit completed successfully | `out/candidates/dfthcsos_publiclate_offset_lambda_v1/status.json`; error/gap margins recorded there | Optimizer status |
| Public clean-cover-late baseline scores 308,562,640.9992 | `out/candidates/dfthcsos_publiclate_compliant/verification_summary.json` | Official verify |
| Public compliant candidate passes arbitrary-payload checks | `out/candidates/dfthcsos_publiclate_compliant/xor_summary.json`; 8 trials × seeds 12345/98765 across all 15 loaders | Contract check |
| Re-emitted public loaders match the published clean-cover-late costs | `build_stats.json`: 8,748 ANGLE Toffolis across both passes; each emitted circuit self-checks all valid addresses | Exact emitter checks |
| Refitted score is 495,646,120.0521509 | `out/candidates/dfthcsos_8x143x45_b8_J13_refit_target1999/verify_empty.json`, `verify_robust-a.json`, `verify_robust-b.json` | Official verify |
| Refitted candidate passes arbitrary-payload checks | `out/candidates/dfthcsos_8x143x45_b8_J13_refit_target1999/xor_summary.json`; seeds 12345 and 67890, 8 trials each; six circuits, 9,760 address shots per circuit/seed, zero failures | Contract check |
| Additional W/H2_I refit lowers score by 6,700.68 | Same words and shape; `refit_job.log`, `build_empty.json`; all contract and official checks passed | Official verify |
| `(brot,J)=(8,13)` is the best of tested reference-QROM choices | Exact reference emitter operation counts and exact `SpinFreeData_V1` costs in the sweep recorded below | Exact cost model; accuracy from official word evaluator |
| `(8,142,45)` pruning is harmful before refit | `pruned_start.npz`: error₁ 177.304 mHa, error₂ 36.576 mHa | Exact word evaluation |

## Methods

1. Re-read root `prompt.md` (there is no `W/` subdirectory), `LEAD_NOTES.md`, this report and candidate artifacts. Checked local processes: no background job remained at session start.
2. Rebuilt and verified the staged `df_compiler/candidate_late` public-word family using its exact product decompositions and `emit_compliant.py`; copied all artifacts into `out/candidates/dfthcsos_publiclate_compliant`.
3. Ran the corrected local XOR-contract checker for 8 trials at each of seeds 12345 and 98765, then ran the unmodified official verifier at salts empty, `robust-a`, and `robust-b`.
4. Tried fixed-public-word W/H2_I refits at target/margin pairs (19.99, .002), (19.999, 0), (20.0, 0.000001), (19.99, 0.000001), and (19.98, 0.000001); none yielded a better admissible candidate.
5. Tried offset-only public-word refinement. The first helper run used the wrong default tree and is invalid; the corrected run used the stored tree and returned a valid but costlier `lambda_eff=46.90804`.
6. Constrained a refit to retain the original public one-body words while adjusting offsets to satisfy the error gate and strictly lower `lambda_eff`. The analytic error₁ gradient matched a finite-difference check to `7.1e-11`; SLSQP hit its iteration limit but returned a feasible point. The original compliant circuits were reused because loader words did not change.
7. Ran 8 XOR-contract trials at each of seeds 12345 and 98765 and the unmodified official verifier at empty, `robust-a`, and `robust-b` salts. All passed. The score is 0.0658 below the compliant baseline, with only `9.995e-10` Ha E-gap slack.
8. Finished the direct lambda optimization, ran the missing `robust-b` verification, assembled all three official results, and added candidate provenance with the submission hash. Its score is 73.86 below the former workspace best, but remains far above the newer team leader.
9. Read the df-mc emitter/report and implemented output-basis and fanout-kernel searches. They did not reduce product count; bounded results are recorded under Negative results.
10. Exhausted all 322,560 affine maps of the low four address bits for each loader. Exact planner follow-up found a 13-cache four-phase plan for loaders 2 and 8, one below their identity-coordinate plans.
11. Emitted affine-coordinate loaders 2 and 8 with a reversible X/CX wrapper; emitter simulation checked all valid addresses and workspace/measurement cleanup. The combined candidate passed XOR checks at two seeds and official verification at three salts.
12. Screened pad-aware single, double and triple fanout shears using necessary rank conditions on the fixed first 75 y-rows; none yielded a feasible product reduction.
13. Exhaustively screened every pair of existing product matrices as two-shear anchors, for every loader and on both the complete mixed matrices and the fixed first 75 rows. The relaxed screen found no shift that reduces any matrix below rank two; its maximum rank-two-compatible neighborhood was six products (loader 10).
14. Tested two independent rank-one component shears for every product across all loaders. For each rank-one split, built the exact set of products that could absorb each component while staying rank two, then enumerated every fanout-kernel vector in those restricted supports; all restricted nullspaces were trivial.
15. Built a cellwise row-space planner. It expresses each y-row as a 600-bit tensor and tests exact span membership after removing each product group or individual rank-one atom, including all 480 directions induced by the 12 free y=76 cells. No atom or product was removable for any loader.
16. Re-ran output-basis descent for all loaders with the minimum possible rank after optimizing each basis function's padding completion. Thirty starts per loader gave 280 products for loaders 0–3 and 250 for loaders 4–14, no better than the inherited-completion basis plans.
17. Re-expressed every product as two rank-one tensor atoms and tested y-factor kernel shears across 10 random GL(2,2) gauges per loader. Restricted kernel spaces were trivial throughout.
18. Ran a fixed-fanout alternating rank-one fit on loader 14, deleting each of its 195 products in turn, then repeated with randomized factor gauges. The best residual was 550 mixed-tensor bits (all in the first 75 y rows); 30 further target-175 restarts did not improve it, so no exact 194-product plan resulted.
19. Completed 30 joint fanout-and-factor restarts for loader 14 target 11. The best residual was 556 bits, including 540 fixed-row mismatches; no exact deletion resulted.
20. Tried joint fanout-and-factor deletion on loader 0 target 1 (30 starts): best residual 1,630 bits, including 1,613 fixed-row mismatches. Tried loader 3 target 153 (30 starts): best residual 2,264 bits, including 2,252 fixed-row mismatches. Both fail well before padding completion.
21. Rebuilt all 15 loaders using the proven cap8s target-free emitter and sequence-aware plans, retaining the affine z maps and 13-cache plans on loaders 2 and 8. The emitter checked all valid addresses, both measurement branches, and clean workspace for every circuit. Aggregate cost is 4,248 CCX/pass.
22. Ran the mandatory arbitrary-payload XOR contract (8 trials at each seed 12345 and 98765) and the unmodified official verifier at default, `robust-a`, and `robust-b`; all passed. The new official score is 303,516,638.0058.
23. Searched alternate mask bases inside loader 14's weight-five/six fanout blocks using randomized invertible shears. Extended the same method to all 1,103 weight-seven blocks and a 1,000-block sample of the 22,708 weight-eight blocks; no rank-two re-factorization resulted.
24. Exhaustively enumerated all independent output-mask bases for each independent weight-five/six relation on every loader. The 459 blocks required 76,303,689 basis-subset checks; no exact smaller product plan passed the valid-address check.
25. Prior reference-QROM work and its methods are recorded below as historical comparisons.
26. Resumed the interrupted three-relation block-basis sweep at loader 13. All 3,752 unique supports within the 16-product cap were solved exactly (dimensions 10–13); none admitted a lower-cost basis. The completed result is saved with the other per-loader JSONs.
27. Ran exact four-relation basis searches over loaders 4–14. The initial union-size-17/dimension-13 pass found 36 supports and no gains. The wider union-size-19/dimension-15 pass solved 4,786 unique supports, also with no lower-cost basis. Both sets of status and result JSONs are in `/tmp/dfpipe_four_relation_block_basis*` and `/tmp/dfpipe_four_relation_block_basis_wide*`.
28. Used the full affine-map scan to screen loader 10's 54-pair-coverage coordinate class. The map with rows `[2,3,4,8]`, offset `2`, has an exact optimal 13-cache four-phase plan versus 14 in identity coordinates. Built `dfthcsos_cap8s_affine_k2k8k10_v1` with this map stacked on loaders 2 and 8; all 15 emitter checks passed, then both arbitrary-payload XOR seeds (8 trials each) and all three official salts passed. The score is 303,476,590.9497.
29. Enumerated all five-way combinations of weight-five/six fanout relations on loaders 13 and 14, retaining unions of at most 20 products. Loader 13's 4,187,106 combinations produced no support in the cap; loader 14's 501,942 combinations produced one unique support with nullity at least five. Its exact basis optimization retained all 20 products.
30. Widened the five-relation search to union size 22. Loader 13 yielded 231 eligible supports and loader 14 yielded 146; exact minimum-cost basis optimization solved all 377 supports (dimensions 15–17) and found zero product savings. Per-loader checkpoints and the aggregate are in `out/candidates/dontcare_output_basis/*five_relation_block_basis_u22_exact*`.
31. Re-ran the strict affine z-cache planner for two phases across all loaders and the selected affine maps. It returned no feasible plans; this bounds the strict model only.
32. Implemented `out/tools/relaxed_zplan.py`: its MILP permits retained masks to outlive their compute-time factors, while enforcing factorizations for new computes, phase-boundary erasures, and final cleanup. The emitter erases dropped masks child-first.
33. Applied the relaxed planner to all loaders while retaining the verified affine maps on loaders 2, 8, and 10. Loader 0 has an exact P=4 optimum of 11 cache computes versus the prior 12. All 15 circuits passed local full-address, measurement-branch, workspace, and 128-qubit checks. Aggregate cost is 4,246 CCX/pass, one below the prior candidate; both XOR seeds and all three official salts passed.
34. Started the relaxed affine representative sweep across all 15 loaders: it compares identity against the minimum-incidence map for each available pair-coverage class, with exact valid-address coordinate checks and relaxed 2–5 phase plans. Results are being checkpointed per loader.
35. Completed the relaxed affine representative sweep for all 15 loaders. No map improves the current loader choices. Loader 0 identity remains at 11 computes; loaders 2, 8, and 10 retain their known 13-compute maps; loader 3's identity and coverage-54 representative tie at 13. The coverage-55 representative for loader 3 returned no plan within limits and is inconclusive. Full per-loader results are in `out/candidates/dontcare_output_basis/k*_z_affine_relaxed_all15.json`.
36. Found a nearby metric point with `lambda_eff=46.8934744119`, but its published circuit family costs 5,458 CCX/pass and its `angle_words` differ. Its NPZ has exactly matching U, W, tree edges, and brot versus the current candidate, so its H2_I is a useful fixed-word refit seed. Added `out/tools/run_h2i_fixedword_refit.py`: preserve the verified angle words/loaders, transplant only H2_I, then optimize under `error_1 <= 19.999 mHa` and `1e-8 Ha` E-gap slack. The optimizer converged in 165 iterations to `error_1=19.9990000 mHa`, `error_2=19.9999998 mHa`, and 1e-8 Ha gap slack. Both XOR seeds and all three official salts passed; score is 303,436,312.7158. Evidence and provenance are in `out/candidates/dfthcsos_relaxed_affine_h2i_refit_v1/`.
37. Re-ran the fixed-word optimization from the verified candidate with an `error_1` cap of 19.9995 mHa and the same 1e-8 Ha gap margin. SLSQP returned to the same active point in one iteration; the measured `lambda_eff` improved by 1.1e-12 and the official score improved by 0.0000072. Both XOR seeds and all three salts pass. The near-identical candidate is retained as the ready version because the official score is strictly lower. Job log and evidence are in `out/jobs/h2i_margin_refit_v1.log` and `out/candidates/dfthcsos_relaxed_affine_h2i_margin_refit_v1/`.
38. Refit with an E-gap margin of 1e-9 Ha while holding the one-body cap at 19.9990 mHa. SLSQP converged in 67 iterations at `lambda_eff=46.893472509913`, `error_1=19.9990000 mHa`, and 9.9953e-10 Ha gap slack. Both XOR seeds and all three official salts passed; score is 303,436,312.3913. This improved the previous fixed-word refit by 0.3245. Evidence is in `out/candidates/dfthcsos_relaxed_affine_h2i_gap_refit_v1/`.
39. Tried a 1e-10 Ha E-gap margin from the verified 1e-9 point, holding the 19.9990 mHa one-body cap. SLSQP returned the prior 1e-9 point in two iterations with no objective improvement; status is `cost_rejected_or_infeasible`, so no verifier run was needed. Details are in `out/candidates/dfthcsos_relaxed_affine_h2i_floor_refit_v1/` and `out/jobs/h2i_floor_refit_v1.log`.
40. Scanned staged public-late NPZs for alternate H2_I starts that exactly share U, W, tree edges, brot, and the current angle words. Two distinct donors were tested with the 19.999 mHa / 1e-9 Ha limits. The offset-lambda start reached `lambda_eff=46.893472519169`, slightly worse than the ready point; the gatefix start stayed at `46.893519511701`. Both feasible outputs were left unverified because neither can improve the official score. Logs and per-start provenance are in `out/jobs/h2i_multistart_v1.log` and `out/candidates/dfthcsos_relaxed_affine_h2i_multistart_*/`.
41. Enumerated five-relation unions of size 24: loader 13 has 19,284 distinct eligible supports; loader 14 has 3,695. All but two supports per loader have fanout rank 19, so their exact basis optimizations may reduce 24 products to at most 19 if a cheaper basis exists. The count pass took 2.15 seconds total.
42. Started exact basis optimization for the smaller size-24 loader-14 band (3,695 supports) while the existing loader-13 size-23 search completes. It has solved 125 supports so far, with zero product-count gains. Checkpoints and logs use the `u24_exact` tag.

## Results

### Best fully verified workspace candidate

| Quantity | Value |
| --- | ---: |
| Shape `(R,B,C)` | `(8,143,44)` |
| Angle precision / batch width | `brot=8`, `J=5` |
| Loaders / ANGLE qubits | `15` / `128` |
| `lambda_eff` | `46.8934725099` |
| Error₁ / error₂ | `19.9990000` / `19.9999998` mHa |
| E-gap slack above strict floor | `9.9953e-10 Ha` |
| ANGLE Toffolis, both passes | `8,492` |
| Outer / inner / Givens Toffolis | `317 / 4,095 / 2,250` |
| Total `T_total` / `Q_total` | `15,154` / `427` |
| Official score | **303,436,312.3913** |

The candidate passes all three official salts (78,080 shots per salt) and both 8-trial XOR-contract seeds (15 loaders, 9,760 address shots per loader/seed). `PROVENANCE.md`, official JSON/logs, XOR JSON/logs, and both submission hashes are in `out/candidates/dfthcsos_relaxed_affine_h2i_gap_refit_v1/`. It preserves the verified loader circuits and saves 231.502 points versus the prior relaxed-affine candidate by refitting H2_I only. It is 11.4387 below the latest lead-reported score.

| Candidate | `lambda_eff` | `T_total` | `Q_total` | Official score | Gap to lead-reported 303,436,323.83 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Prior relaxed-affine candidate | 46.8935082866 | 15,154 | 427 | 303,436,543.8937 | +220.0637 |
| Fixed-word H2_I refit, E1 cap 19.999 mHa | 46.893472560057 | 15,154 | 427 | 303,436,312.7157704 | -11.1142296 |
| Fixed-word H2_I refit, E1 cap 19.9995 mHa | 46.893472560056 | 15,154 | 427 | 303,436,312.7157632 | -11.1142368 |
| Fixed-word H2_I refit, E-gap margin 1e-9 Ha | 46.893472509909 | 15,154 | 427 | 303,436,312.3912761 | -11.4387239 |

The affine maps remain `z' = Mz+b`: loader 2 uses rows `[1,2,4,9]`, `b=8`; loader 8 uses rows `[1,2,4,8]`, `b=1`; loader 10 uses rows `[2,3,4,8]`, `b=2`. Loaders 2, 8, and 10 each use 13 cache ANDs instead of 14.

The latest lead notes report 303,436,323.83 for relaxed loaders stacked with the Jacobi-148 gauge refit. This candidate is 11.4387 lower. The Jacobi-148 NPZ is not staged here. Candidate artifacts and evidence are retained in `out/candidates/dfthcsos_relaxed_affine_h2i_gap_refit_v1/`.

The previous workspace candidate `out/candidates/dfthcsos_z_affine_k2k8_v1` remains fully verified at 307,841,720.0621. The offset-lambda candidate remains at 308,562,567.0715; the public compliant baseline remains at 308,562,640.9992.

The prior fully verified offset-lambda candidate remains at `out/candidates/dfthcsos_publiclate_offset_lambda_v1`, score **308,562,567.0715**. The public compliant baseline remains at `out/candidates/dfthcsos_publiclate_compliant`, score **308,562,640.9992**.

The lead's public decomposition product counts are 217/216/216/216 for loaders 0–3 and 195 for loaders 4–14. The two cache wins have been combined with its target-free sequence-aware emitter. Lowering product counts remains the only identified route to larger gains.

### Earlier reference-QROM candidate

### Verified candidate resources and quality

| Quantity | Value |
| --- | ---: |
| Shape `(R,B,C)` | `(8,143,45)` |
| Angle precision / batch width | `brot=8`, `J=13` |
| Circuits / ANGLE qubits | `6` / `125` |
| `lambda_eff` | `47.2661219412` |
| Error₁ / error₂ | `10.8503` / `19.9801` mHa |
| Raw `Lambda` / `E_gap` | `287.0578099` / `3.91809184` Ha |
| ANGLES Toffolis, both passes | `14,616` |
| Outer / inner / Givens Toffolis | `320 / 4,171 / 2,250` |
| Total `T_total` / `Q_total` | `21,357` / `491` |
| Official score | **495,646,120.0521509** |

### Priced precision and batch-width sweep

Scores below use the exact verifier cost functions and exact reference-QROM circuits. Nonselected rows price the initial rounded checkpoint; the selected 8-bit row is the official post-refit score. The 9-bit row is rejected by its one-body error.

| brot | J | K | ANGLES T, both passes | T total | Q total | lambda_eff | Score / outcome |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 8 | 5 | 15 | 36,540 | 43,281 | 427 | 47.2668 | 873,536,394 |
| 8 | 8 | 10 | 24,360 | 31,101 | 451 | 47.2668 | 662,989,633 |
| 8 | 10 | 8 | 19,488 | 26,229 | 467 | 47.2668 | 578,967,860 |
| 8 | 11 | 7 | 17,052 | 23,793 | 475 | 47.2668 | 534,193,570 |
| **8** | **13** | **6** | **14,616** | **21,357** | **491** | **47.2661** | **495,646,120 — refit, official PASS** |
| 9 | 11 | 7 | 17,052 | 22,957 | 789 | 47.2668 | 856,146,291 — error₁ 24.536 mHa, reject |
| 10 | 10 | 8 | 19,488 | 25,693 | 790 | 47.2668 | 959,395,662 — cost estimate |
| 12 | 8 | 10 | 24,360 | 31,165 | 786 | 47.2668 | 1,157,831,923 — cost estimate |

The inner temporary-qubit cost jumps above 600 at 9 bits in this shape. This makes the higher-precision options expensive even though their word error can improve.

### Nearby shape alternatives

These use existing rounded `(9,143,C)` checkpoints with the same exact reference loader at `brot=8, J=13`. The emitted circuit counts and verifier cost model are exact; the scores are estimates because these two factorization directories were not run through the circuit verifier.

| `(R,B,C)` | Rows `76+R·B` | Error₁ / error₂ (mHa) | `lambda_eff` | ANGLES pass Toffolis | T total | Q total | Estimated score |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `(8,143,45)` refit | 1,220 | 10.850 / 19.980 | 47.2661 | 7,308 | 21,357 | 491 | **495,646,120 — official PASS** |
| `(9,143,40)` | 1,363 | 10.600 / 19.978 | 47.2396 | 8,166 | 23,073 | 492 | 536,260,466 — estimate |
| `(9,143,43)` | 1,363 | 13.292 / 19.979 | 47.1183 | 8,166 | 23,338 | 492 | 541,026,810 — estimate |

The 9-group variants have slightly lower `lambda_eff` but 143 additional vector rows; their exact reference-QROM score estimates are 8–9% higher.

## Negative results

- The fixed-word refit with a 1e-10 Ha E-gap margin converged back to the 1e-9 Ha point and did not lower `lambda_eff`; it was rejected by the optimizer's strict-improvement check and was not submitted for verification.
- Two alternate fixed-word H2_I starts from the public-late offset-lambda and gatefix-v2 artifacts did not beat the verified 1e-9 Ha point. Their optimizer outputs were not officially checked or promoted.

- Public fixed-word refit at `target=19.99, margin=0.002` stopped at 19.9929 mHa / `lambda_eff=46.9068`; because the target was missed, it passed the original weights through.
- Public fixed-word refit at `target=19.999, margin=0` produced near-floor trial points down to `lambda_eff=46.89330`, but their `E_gap` was below the strict 3.914898 Ha floor; the script correctly passed through the input.
- Public fixed-word refit at `target=20.0, margin=1e-6` overshot to error₂ 20.0022 mHa. The remaining rounds preserve error₂ and were stopped.
- Public fixed-word refit at `target=19.99, margin=1e-6` reached error₂ 19.9927 mHa but stayed at `lambda_eff=46.89515`, above the baseline; its near-floor rounds did not satisfy the strict gap check.
- Public fixed-word refit at `target=19.98, margin=1e-6` reached error₂ 19.9838 mHa and `lambda_eff=46.89769`, then passed through the source because no admissible round improved the baseline.
- Offset-only public refit using the candidate's stored custom tree passed the error gates but reached `lambda_eff=46.90804`. A first invocation that accidentally used the pipeline's default tree produced invalid metrics and was excluded.
- Direct lambda optimization completed with a feasible 1e-6 Ha E-gap margin. Its official score (308,562,567.0715) is 73.86 below offset-gatefix v2, but public-word refits are now stopped under the lead's new direction.
- Exact single-product deletion checks on every public loader decomposition found no removable product on the valid 1,220-address domain.
- The output-basis rank-2 planner prototype used the exact completion inherited from loader 14's public decomposition, so it did not explore new padding completions. Thirty starts plus local basis shears bottomed at 250 products versus 195 currently; this factorization is rejected.
- Loader 14's 195 mixed product matrices are linearly independent. Its fanout vectors have rank 35. The one-kernel-shear search found 37 six-term fanout relations and 25 pairs whose matrix sum has rank at most 2, but no shift lowers product count. A two-shear search checked 47,660 assignments; a three-dimensional search over 7,770 subspaces found no candidate. These are bounded local-search negatives, not a global lower bound.
- Output-basis and kernel-shear experiments currently preserve the inherited padding completion. They do not establish that the 828 invalid addresses are fully exploited.
- Exhaustively scanned all 322,560 affine maps of the four z bits for each loader. Within each loader's baseline pair-coverage class, identity coordinates minimize total product-monomial incidence. Loaders 2 and 8 admit maps with one missing pair; exact four-phase MILPs prove 13 caches versus 14 for identity, but the combined score gain is modest.
- Pad-aware kernel-shear screens tested fanout relations of weight 2–6. No single-drop target met the necessary rank-two condition on the first 75 y rows. The two-shear screen checked all assignments (up to 112,922 on loader 13) and found none; the three-shear screen covered all loaders and found no feasible first-75-row rank-two assignment. These anchored shear families are bounded negatives; they do not solve arbitrary tensor completion.
- Exhaustive two-anchor screen over all `n choose 2` anchor pairs and all products, on both full matrices and first75 rows: across all loaders, no sum `M_i+M_j`, `M_i+M_k`, or `M_i+M_j+M_k` has rank 0 or 1 for `i` distinct from the anchors. The largest count of products remaining rank ≤2 under any one anchor pair was 6 (loader 10); loaders 0–14 maxima were 4,2,2,2,4,5,4,5,3,5,6,4,4,4,4. This excludes product savings from any two-anchor shear, even before imposing the fanout-kernel constraints, but does not cover higher-dimensional tensor re-planning.
- Two-rank-one-shear deletion search: split every rank-two product into all three GF(2) rank-one pairings. For each component, exhaustively enumerated all fanout-kernel vectors supported on products whose first75-row matrix stayed rank ≤2 after that component shift. Across all 15 loaders every such restricted kernel had nullity zero (no skipped spaces), so this entire two-component deletion family is infeasible.
- Fixed-rowspace cellwise planner: retained each product's two-dimensional z-rowspace, solved each y-row over the exact fanout affine space, and allowed the y=76 row to move over all 12 padding cells. No full product group could be dropped; no individual rank-one atom could be removed, across all 15 loaders. The reconstructed unchanged-count tables pass the exact valid-address checks. This rules out pruning within the current product z-rowspaces, not a planner that changes those spaces jointly.
- Output-basis completion scan: for each scalar output combination, used GF(2) span intersection to find the exact minimum rank over all 2^12 y=76 completions. Thirty randomized basis shears per loader found no improvement over the starting coordinate basis: 280 products for k=0..3 and 250 for k=4..14, versus 217/216/195 in the public plans. This basis-factorization family is not competitive.
- Y-factor rank-one shears: tested 10 independent random per-product GL(2,2) gauges for all 15 loaders and exhaustively enumerated kernel vectors in each rank-one-compatible support. Every restricted kernel had nullity zero; no atom or product cancellation was possible in this shear family.
- Fixed-fanout ALS deletion on loader 14: tested all 195 target products once in each of two factor gauges, then tested the best target across 30 additional random gauges. The best exact mixed-tensor residual was 550 bits, entirely in the fixed first75 rows, so the 12 padding cells cannot absorb it. No 194-product candidate was produced.
- Joint fanout-and-factor ALS deletion: loader 14 target 11, 30 starts, best 556 mismatches (540 fixed-row); loader 0 target 1, 30 starts, best 1,630 (1,613 fixed-row); loader 3 target 153, 30 starts, best 2,264 (2,252 fixed-row). None produced an exact deletion; loader 0 and 3 are not near misses.
- Exhaustive sparse fanout-kernel shear screen through relation weight 7: enumerated 12,126 unique relations across the 15 loaders; no target product had all shifted matrices rank ≤2 on the first 75 rows.
- Exhaustive sparse fanout-kernel shear screen at weight 8: enumerated 257,234 unique relations across the 15 loaders (996,965,760 four-subset checks); again there was no first-75-row-compatible single-shear deletion. Padding therefore cannot rescue a candidate in these two relation-weight classes.
- Alternate output-basis search inside loader-14 relation blocks: 100 randomized starts per five/six-term block found no saving (best block cost 8 for a four-dimensional mask span). For 20 starts on every weight-seven relation, the best cost was 10 for a six-dimensional span; 1,000 sampled weight-eight relations bottomed at 13 for a seven-dimensional span.
- Exhaustively enumerated all independent output bases for every independent weight-five/six fanout dependency across all loaders: 459 blocks and 76,303,689 basis subsets checked, with no exact reduction. This exhausts basis changes inside those small relation blocks, not general multi-block tensor re-planning.
- Exact three-relation block-basis search: completed all loaders 0–14, including the resumed loader 13 (3,752 supports, dimensions 10–13); no lower-cost basis was found in any loader.
- Exact four-relation block-basis search: completed loaders 4–14. The narrow pass solved 36 supports; the wider pass solved 4,786 supports (union size ≤19, dimension ≤15). Neither pass found any lower-cost basis.
- Five-relation basis screen, union size ≤20: loader 13 enumerated 4,187,106 relation combinations and found no qualifying support; loader 14 enumerated 501,942 combinations and found one unique support with nullity at least five. Its exact minimum-cost basis still uses 20 products.
- Five-relation exact basis search, union size ≤22: 231 supports on loader 13 and 146 on loader 14, fanout dimensions 15–17; all 377 were solved, none lowered product count. Runtime was 245 s for loader 13 and 145 s for loader 14 on one CPU worker.
- Re-encoding the same continuous factors at 9 bits without a further one-body word refinement gives error₁ 24.536 mHa and fails acceptance. Precision increases do not guarantee monotone error for these independently rounded words.
- The cost-minimizing simple prune to `(8,142,45)` removes eight vectors and eight address rows, but the unrefitted exact word metrics worsen to error₁ 177.304 mHa and error₂ 36.576 mHa. After 3,000 weight-refit iterations error₂ only reached 29.150 mHa; assembly then stopped because `onebody_quant.py` requires JAX, unavailable in the supplied venv. The verifier cost model saved only 48 ANGLES Toffolis per pass at `J=13`, so this path is not promising.
- The public 299.67M result is not used as a compliant claim; the staged XOR-contract notes say its loaders fail.

## Resource log

- CPU work stayed within the two-worker cap, with one BLAS/OpenMP thread per process; this workspace's hard limit is 6 GB RAM. No network or credential paths were used.
- Re-emitting all 15 compliant public loaders took about 13 seconds; the emitter checked all valid addresses and matched 4,374 Toffolis per pass.
- Rebuilt candidate verification took about 52 seconds across the three salts; the two-seed XOR contract took about 9 seconds.
- Public fixed-word refits plus offset rounds each took roughly 2–4 minutes. All statuses, logs, and rejected artifacts are retained under their unique `out/candidates/dfthcsos_publiclate_*` directories.
- Exact word/cost sweeps: under one minute total wall time.
- Candidate build and first 64-shot score: about 14 seconds.
- XOR contract: two seeds × 8 trials, about 10 seconds total.
- Official verification: three salts, about 41 seconds total.
- Offset-gatefix v2 verification: 8 XOR trials × 2 seeds and three official salts; official verifier time was about 55 seconds.
- Direct lambda-with-margins offset optimization is complete; `out/candidates/dfthcsos_publiclate_offset_lambda_v1/status.json`, official logs and contract logs preserve the result.
- The missing official `robust-b` check was completed at 15:08 UTC; the candidate's verification summary now includes all three salts.
- The affine z-map candidate `dfthcsos_z_affine_k2k8_v1` emitted loaders 2 and 8 in about 2 seconds total; all 1,220 valid addresses and both measurement branches were checked locally. Its two XOR seeds took about 11 seconds; official verification at three salts took about 48 seconds.
- Re-emitted all 15 loaders with `out/tools/build_cap8s_affine_candidate.py`; the cap8s target-free emitter used the lead's saved exact plans and optimized remaining schedules. The build took about 3 minutes and checked valid addresses, both measurement branches, and workspace cleanup for every loader. Combined loader cost is 4,248 CCX/pass.
- The combined candidate's two 8-trial XOR seeds and three official salts all passed. Results, logs, per-loader stats, and both NPZ/verifier hashes are in `out/candidates/dfthcsos_cap8s_affine_k2k8_v1/`.
- The added loader-10 affine map re-emission used one local worker; all 15 emitter checks, two XOR-contract seeds and three official salts passed. Candidate files are in `out/candidates/dfthcsos_cap8s_affine_k2k8k10_v1/`.
- Five-relation enumeration to union size 22 and exact basis optimization ran sequentially on one CPU worker: 245 s for loader 13 and 145 s for loader 14. Status and result checkpoints are under `out/candidates/dontcare_output_basis/`; the run log is `out/jobs/five_relation_block_basis_u22_exact.log`.
- Weight-7 kernel scan checked 996,965,760 four-subset combinations across 15 loaders in one worker; weight-8 scan checked the same number with a single worker using under the 5 GB per-agent allowance. Every restricted relation shear had zero first-75-row candidates.
- Loader-0 and loader-3 joint ALS restarts used one worker each and completed in seconds.
- Output-block basis search used one worker: loader-14 weight-five/six random starts took 3 seconds, its weight-seven search 23 seconds, and the 1,000 weight-eight sample 27 seconds. Exact five/six basis enumeration across all loaders took about 112 seconds and checked 76.3 million basis subsets; no candidate was emitted.
- Full affine scan: 4,838,400 map-loader pairs across 15 loaders, about 55 seconds including JIT start-up. Exact cache-planner follow-up for loaders 2 and 8 completed in about 70 seconds with 10-second MILP limits; the selected four-phase schedules were optimal.
- Strict two-phase affine planner sweep completed across all 15 loaders and selected maps; it returned no feasible plan.
- Two exact basis searches are active, within the two-worker cap. Size-23 loader 13 has solved 2,375/2,483 supports with no gain; size-24 loader 14 has solved 125/3,695 supports with no gain. Peak observed memory use is about 2.7 GiB. The union-size-24 count screen and H2_I multistart sweep are complete. The affine sweep and prior H2_I verifications have completed. The best verified candidate uses 4,246 CCX/pass. Logs and checkpoints are under `out/jobs/` and `out/candidates/`.
- Product-planner prototypes and logs are in `out/tools/search_output_basis.py`, `out/tools/search_kernel_shears.py`, `out/tools/search_two_kernel_shears.py`, `out/tools/search_three_kernel_shears.py`, and `out/candidates/dontcare_output_basis/`.
- Padding-aware screens are in `out/tools/search_padding_single_drop.py`, `search_two_pad_shears.py`, and `search_three_pad_shears.py`; results are preserved in `out/candidates/dontcare_output_basis/`.
- `out/tools/search_two_shear_neighborhoods.py` checked 301,161 anchor pairs per domain across 15 loaders (602,322 including full and first75 domains) in about 8 seconds after JIT warmup; per-loader JSONs and the aggregate are in `out/candidates/dontcare_output_basis/*_two_shear_neighborhoods*.json`.
- Rank-one component shear enumeration checked all eligible restricted fanout kernels for 15 loaders; zero were found, in about 30 seconds. See `out/tools/search_rank1_component_shears.py` and `rank1_component_shears_all.json`.
- Cellwise grouped-atom pruning and individual-atom pruning covered all loaders, each with an exact valid-address reconstruction check; neither removed a product or atom. Results are under `out/candidates/dontcare_output_basis/k*_cellwise_*_prune.json`.
- Padding-optimized output-basis descent covered all 15 loaders with 30 starts each, under one CPU worker. Results and rank/padding witnesses are in `out/tools/search_output_basis_padding.py` and `output_basis_padding_all.json`.
- The fixed-fanout ALS product-deletion search used one CPU worker for two full 195-target passes and 30 additional target-specific restarts; results are in `out/tools/search_als_product_delete.py`, `k14_als_product_delete.json`, `k14_als_product_delete_seed2.json`, and `k14_als_target175_pad_restarts.json`.
- The resumed loader-13 search completed in 205 seconds using one CPU worker. The two four-relation passes completed sequentially with one CPU worker and outputs checkpointed in `/tmp`; no background worker remains from those searches.
- Completed prune-refit attempt: `out/candidates/dfthcsos_8x142x45_b8_J13_prune_trial/refit_job.log`; status is recorded in `status_refit.json`.
- Same-shape refit: `out/candidates/dfthcsos_8x143x45_b8_J13_refit_target1999/refit_job.log`; status is `complete`, and all contract and official checks passed.
- Shape alternatives were costed from `final_refit_40.npz` and `final_refit_43.npz`; they remain estimates, not official submissions.
- No external/GPU compute or spend. Jacobi-148 gauge NPZ is not present in the staged bundle or workspace, so the independent W/H2_I refit cannot yet be stacked locally.

## Next steps

1. Relaxed affine representative screening is complete for the tested minimum-incidence representatives; no new loader win was found. The loader-3 coverage-55 plan remains inconclusive under the time limit.
2. The staged bundle has no Jacobi-148 gauge NPZ. Stack that orthogonal W/H2_I refit when its words artifact is available in this workspace.
3. Finish the size-23 loader-13 and size-24 loader-14 exact searches. Their latest checkpoints show zero gains; inspect the size-24 basis results before deciding whether its 19,284 loader-13 supports are worth exact optimization.
4. After these bounded relation searches, resume joint multi-product tensor refactorization if no lower-cost basis appears.
5. The searched single-shear families include fanout relations through weight 8, all output bases inside independent weight-five/six blocks are exhausted, and exact two-, three-, and four-relation block searches found no savings. Fixed-rowspace pruning, rank-one component shears, and coordinate ALS deletion also failed. After the affine sweep and fixed-word refit, resume joint multi-product tensor re-factorization if compute remains available.
6. Current verified workspace candidate is `dfthcsos_relaxed_affine_h2i_gap_refit_v1` at 303,436,312.3913 with 4,246 CCX/pass; product counts are 217/216/216/216 for loaders 0–3 and 195 for loaders 4–14. It is 11.4387 below the latest lead-reported score 303,436,323.83.
