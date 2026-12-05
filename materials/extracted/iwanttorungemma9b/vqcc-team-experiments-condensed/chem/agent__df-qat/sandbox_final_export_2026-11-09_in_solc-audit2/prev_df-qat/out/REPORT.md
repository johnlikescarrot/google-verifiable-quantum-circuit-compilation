CANDIDATE READY: /home/user/work/out/candidates/relaxed_cache_isabe_quad7_1000 cost 303426713.7698731 (xor_contract PASS)

The current packaged compliant candidate is `relaxed_cache_isabe_quad7_1000` at 303,426,713.7698731 (lambda_eff 46.89198912552024; T=15,154; Q=427; 4,246 loader Toffolis/pass). It uses the same angle words and loaders as the verified gauge26 parent, passes XOR at 2 seeds × 8 trials across all 15 loaders, and passes official verification at three salts. It is 0.01012689 below the latest lead gate of 303,426,713.78. The previous `relaxed_cache_isabe_jacobi20` package remains verified at 303,426,713.77245396; gauge26 remains a fallback at 303,436,298.30019623. The 01:24 lead correction pins lambda_eff >=46.786 for any factorization and shifts the DF objective to accuracy enabling smaller shapes. Rank-7 four-column O(4) search was stopped at 42,500/135,751 combinations (1,795 accepted; Lambda2=269.2481226963), an improvement of only 5.31e-7 over gauge26 and not worth further gauge-only work. P23/P24 affine loader screen completed with 35 plans, 3 no-incumbents, and no per-loader cost improvements.

# df-qat report

## Latest work (2026-11-08 05:58 UTC)

- Completed the 1,800-step local CPU Aref=.02/cap4 error₂ continuation (5,266.9 elapsed seconds, CPU-only). Best exact point is step 1,800: error₁=29.743470 mHa, error₂=20.420936 mHa, E_gap=4.192457, Lambda=284.452842, lambda_eff=48.657331. No checkpoint passed both 20 mHa errors. The mask forces 3.9538% of two-body bits and 3.7646% of all angle bits.
- The run reduced error₂ from its saved step-975 input, 20.648392 mHa, by 0.227456 mHa. It is not a compliant candidate and does not replace the verified package above. Modal rejected the GPU launch before start because the shared billing limit was exhausted; this local run used no GPU-hours.
- A mask-preserving exact coordinate-polish script is ready at `out/qat/masked_coordinate_polish.py`, with the best checkpoint and mask under `out/qat/modal_aref002_lowrate_error2/code/out/best_seen.npz` and `mask_Aref020_cap4.npz`. I did not start it: the 05:27 lead update closes DF and pauses DF agents, and `/home/user/work/STOP` is present.

## Latest work (2026-11-08 05:56 UTC)

- Local Aref=.02/cap4 QAT reached step 1,760 / 5,125.2 elapsed seconds. Best exact error₂=20.421392 mHa; error₁=29.726216 mHa. Still infeasible, with 40 steps remaining.

## Latest work (2026-11-08 04:56 UTC)

- At step 440 / 1,581.7 elapsed seconds, the latest exact error₂ is 20.451408 mHa. Best remains step 420 at 20.450718 mHa; error₁ at step 440 is 28.108486 mHa. Still infeasible.

## Latest work (2026-11-08 05:54 UTC)

- Local Aref=.02/cap4 QAT reached step 1,740 / 5,053.7 elapsed seconds. Best exact error₂=20.421624 mHa; error₁=29.717296 mHa. Still infeasible, with 60 steps remaining.

## Latest work (2026-11-08 05:53 UTC)

- Local Aref=.02/cap4 QAT reached step 1,720 / 4,982.2 elapsed seconds. Best exact error₂=20.421857 mHa; error₁=29.708327 mHa. Still infeasible, with 80 steps remaining.

## Latest work (2026-11-08 05:52 UTC)

- Local Aref=.02/cap4 QAT reached step 1,700 / 4,910.7 elapsed seconds. Best exact error₂=20.422088 mHa; error₁=29.699311 mHa. Still infeasible, with 100 steps left.

## Latest work (2026-11-08 05:50 UTC)

- Local Aref=.02/cap4 QAT reached step 1,680 / 4,839.0 elapsed seconds. Best exact error₂=20.422319 mHa; error₁=29.690249 mHa. It remains infeasible with 120 steps left.

## Latest work (2026-11-08 05:49 UTC)

- Local Aref=.02/cap4 QAT reached step 1,660 / 4,766.8 elapsed seconds. Best exact error₂=20.422550 mHa; error₁=29.681141 mHa. Still infeasible, with 140 steps remaining.

## Latest work (2026-11-08 05:48 UTC)

- Local Aref=.02/cap4 QAT reached step 1,620 / 4,624.0 elapsed seconds. Best exact error₂=20.423009 mHa; error₁=29.662792 mHa. Still infeasible, with 180 steps remaining.

## Latest work (2026-11-08 05:46 UTC)

- Local Aref=.02/cap4 QAT reached step 1,600 / 4,552.7 elapsed seconds. Best exact error₂=20.423238 mHa; error₁=29.653553 mHa. Still infeasible, with 200 steps remaining.

## Latest work (2026-11-08 05:45 UTC)

- Local Aref=.02/cap4 QAT reached step 1,580 / 4,481.3 elapsed seconds. Best exact error₂=20.423466 mHa; error₁=29.644272 mHa. Still infeasible, with 220 steps remaining.

## Latest work (2026-11-08 05:43 UTC)

- Local Aref=.02/cap4 QAT reached step 1,560 / 4,410.1 elapsed seconds. Best exact error₂=20.423693 mHa; error₁=29.634950 mHa. Still infeasible, with 240 steps left.

## Latest work (2026-11-08 05:42 UTC)

- Local Aref=.02/cap4 QAT reached step 1,540 / 4,339.1 elapsed seconds. Best exact error₂=20.423920 mHa; error₁=29.625589 mHa. Still infeasible, with 260 steps left.

## Latest work (2026-11-08 05:41 UTC)

- Local Aref=.02/cap4 QAT reached step 1,520 / 4,265.8 elapsed seconds. Best exact error₂=20.424146 mHa; error₁=29.616190 mHa. Still infeasible, with 280 steps remaining.

## Latest work (2026-11-08 05:39 UTC)

- Local Aref=.02/cap4 QAT reached step 1,480 / 4,123.7 elapsed seconds. Best exact error₂=20.424595 mHa; error₁=29.597280 mHa. Still infeasible; 320 steps remain before coordinate polishing.

## Latest work (2026-11-08 05:38 UTC)

- Local Aref=.02/cap4 QAT reached step 1,460 / 4,052.6 elapsed seconds. Best exact error₂=20.424819 mHa; error₁=29.587773 mHa. Still infeasible, with 340 steps remaining.

## Latest work (2026-11-08 05:36 UTC)

- Local Aref=.02/cap4 QAT reached step 1,440 / 3,981.6 elapsed seconds. Best exact error₂=20.425041 mHa; error₁=29.578233 mHa. Still infeasible, with 360 steps remaining.

## Latest work (2026-11-08 05:35 UTC)

- Local Aref=.02/cap4 QAT reached step 1,420 / 3,910.6 elapsed seconds. Best exact error₂=20.425263 mHa; error₁=29.568661 mHa. Still infeasible, with 380 steps remaining.

## Latest work (2026-11-08 05:34 UTC)

- Local Aref=.02/cap4 QAT reached step 1,400 / 3,839.4 elapsed seconds. Best exact error₂=20.425484 mHa; error₁=29.559059 mHa. It remains infeasible with 400 steps left.

## Latest work (2026-11-08 05:32 UTC)

- Local Aref=.02/cap4 QAT reached step 1,380 / 3,768.4 elapsed seconds. Best exact error₂=20.425704 mHa; error₁=29.549428 mHa. It remains infeasible with 420 steps remaining.

## Latest work (2026-11-08 05:31 UTC)

- Local Aref=.02/cap4 QAT reached step 1,360 / 3,697.3 elapsed seconds. Best exact error₂=20.425923 mHa; error₁=29.539770 mHa. It remains infeasible with 440 steps left.

## Latest work (2026-11-08 05:30 UTC)

- Local Aref=.02/cap4 QAT reached step 1,320 / 3,554.6 elapsed seconds. Best exact error₂=20.426359 mHa; error₁=29.520379 mHa. Still infeasible.

## Latest work (2026-11-08 05:28 UTC)

- Local Aref=.02/cap4 QAT reached step 1,300 / 3,483.4 elapsed seconds. Best exact error₂=20.426575 mHa; error₁=29.510650 mHa. Still infeasible, with 500 target steps remaining.

## Latest work (2026-11-08 05:27 UTC)

- Local Aref=.02/cap4 QAT reached step 1,280 / 3,412.4 elapsed seconds and set a new exact best error₂=20.426790 mHa; error₁=29.500900 mHa. Still infeasible.

## Latest work (2026-11-08 05:25 UTC)

- Local Aref=.02/cap4 QAT reached step 1,260 / 3,341.3 elapsed seconds. Best exact error₂=20.427004 mHa; error₁=29.491132 mHa. Still infeasible; masked coordinate descent remains the next planned method after this run.

## Latest work (2026-11-08 05:24 UTC)

- At step 1,240 / 3,269.5 elapsed seconds, local Aref=.02/cap4 QAT has a new best exact error₂=20.427217 mHa; error₁=29.481348 mHa. Still infeasible.

## Latest work (2026-11-08 05:23 UTC)

- Local Aref=.02/cap4 QAT reached step 1,220 / 3,195.3 elapsed seconds. Best exact error₂=20.427429 mHa; error₁=29.471546 mHa. It remains infeasible with 580 steps left.

## Latest work (2026-11-08 05:21 UTC)

- Local Aref=.02/cap4 QAT reached step 1,180 / 3,117.2 elapsed seconds. Best exact error₂=20.428062 mHa; error₁=29.441736 mHa. It remains infeasible.

## Latest work (2026-11-08 05:20 UTC)

- Local Aref=.02/cap4 QAT reached step 1,140 / 3,037.9 elapsed seconds. Best exact error₂=20.428909 mHa; error₁=29.400794 mHa. Still infeasible with 660 steps remaining.

## Latest work (2026-11-08 05:19 UTC)

- Local Aref=.02/cap4 QAT reached step 1,100 / 2,958.2 elapsed seconds. Best exact error₂=20.429761 mHa; error₁=29.358475 mHa. It remains infeasible.

## Latest work (2026-11-08 05:17 UTC)

- Local Aref=.02/cap4 QAT reached step 1,040 / 2,839.4 elapsed seconds. Best exact error₂=20.431048 mHa; error₁=29.292364 mHa. Still infeasible.

## Latest work (2026-11-08 05:16 UTC)

- Local Aref=.02/cap4 QAT reached step 1,000 / 2,761.2 elapsed seconds. Best exact error₂=20.431911 mHa; error₁=29.246508 mHa. Still infeasible.

## Latest work (2026-11-08 05:15 UTC)

- Local Aref=.02/cap4 QAT reached step 960 / 2,682.9 elapsed seconds and set a new exact best error₂=20.432778 mHa; error₁=29.199215 mHa. It remains infeasible.

## Latest work (2026-11-08 05:13 UTC)

- Local Aref=.02/cap4 QAT reached step 920 / 2,604.8 elapsed seconds. Best exact error₂=20.433648 mHa; error₁=29.150481 mHa. Still infeasible, but exact error₂ continues to decline.

## Latest work (2026-11-08 05:12 UTC)

- Local Aref=.02/cap4 QAT reached step 880 / 2,527.0 elapsed seconds with exact error₂=20.434520 mHa (best so far); error₁=29.100315 mHa. Still infeasible.

## Latest work (2026-11-08 05:10 UTC)

- The local Aref=.02/cap4 run reached step 840 / 2,448.6 elapsed seconds and set a new exact best error₂=20.435394 mHa; error₁=29.048735 mHa. It is halfway through 1,800 steps and remains infeasible.

## Latest work (2026-11-08 05:09 UTC)

- Local Aref=.02/cap4 error₂ QAT reached step 800 / 2,370.2 elapsed seconds. Best exact error₂=20.436270 mHa; error₁=28.995776 mHa. Still infeasible but steadily improving.

## Latest work (2026-11-08 05:07 UTC)

- Local Aref=.02/cap4 error₂ QAT reached step 740 / 2,253.3 elapsed seconds. Best exact error₂=20.437585 mHa; error₁=28.913841 mHa. It remains infeasible.

## Latest work (2026-11-08 05:06 UTC)

- At step 700 / 2,171.9 elapsed seconds, exact error₂=20.438460 mHa (best so far). The run remains infeasible; error₁=28.857628 mHa.

## Latest work (2026-11-08 05:05 UTC)

- Local Aref=.02/cap4 QAT reached step 660 / 2,093.8 elapsed seconds. Best exact error₂=20.439338 mHa; error₁=28.799779 mHa. Still 0.4393 mHa above the gate.

## Latest work (2026-11-08 05:03 UTC)

- At step 620 / 2,016.1 elapsed seconds, the staged Aref=.02/cap4 run found a new best exact error₂=20.440209 mHa; error₁=28.738073 mHa. It is still 0.4402 mHa above the error₂ gate.

## Latest work (2026-11-08 05:02 UTC)

- At step 580 / 1,937.6 elapsed seconds, exact error₂ regressed to 20.474173 mHa; best remains step 540 at 20.443546 mHa. The current trajectory is noisy, so only the best exact checkpoint will be used for follow-up.

## Latest work (2026-11-08 05:01 UTC)

- Local Aref=.02/cap4 error₂ QAT reached step 540 / 1,859.8 elapsed seconds. Exact error₂=20.443546 mHa (best so far); error₁=28.500110 mHa. Still infeasible but the two-body objective continues to improve.

## Latest work (2026-11-08 04:59 UTC)

- Local Aref=.02/cap4 QAT reached step 500 / 1,781.6 elapsed seconds. Best exact error₂=20.446060 mHa; error₁ at step 500 is 28.349255 mHa. Still infeasible. A mask-aware coordinate-polish script is prepared for the post-QAT best checkpoint.

## Latest work (2026-11-08 04:54 UTC)

- Local Aref=.02/cap4 continuation reached step 400 / 1,439.8 elapsed seconds. Exact error₂=20.452245 mHa (best so far), error₁=27.826822 mHa. It remains infeasible; continue to the planned endpoint.

## Latest work (2026-11-08 04:52 UTC)

- Step 380 / 1,368.9 elapsed seconds lowered exact error₂ to a new best of 20.454140 mHa. Error₁=27.647940 mHa; still infeasible.

## Latest work (2026-11-08 04:51 UTC)

- Local Aref=.02/cap4 error₂ QAT reached step 360 / 1,298.0 elapsed seconds and set a new exact best: error₂=20.455689 mHa. Error₁=27.562772 mHa; still infeasible.

## Latest work (2026-11-08 04:50 UTC)

- At step 340 / 1,226.8 elapsed seconds, exact error₂ regressed to 20.473197 mHa. Best remains step 320 at 20.458791 mHa; error₁ at step 340 is 27.625859 mHa. The continuation is exploring a shallow plateau.

## Latest work (2026-11-08 04:48 UTC)

- Local Aref=.02/cap4 error₂ QAT reached step 300 / 1,081.8 elapsed seconds. Exact error₂=20.460791 mHa (best so far), error₁=27.052306 mHa. It remains infeasible; improvements are small but positive.

## Latest work (2026-11-08 04:46 UTC)

- Local Aref=.02/cap4 error₂ QAT reached step 280 / 1,010.8 elapsed seconds. Exact error₂=20.462982 mHa (best so far), error₁=26.851838 mHa; the next task is still error₁ recovery after the error₂ stage.

## Latest work (2026-11-08 04:44 UTC)

- Local Aref=.02/cap4 error₂ continuation reached step 240 / 869.0 elapsed seconds. Exact error₂=20.470658 mHa (best so far), error₁=26.492565 mHa. It remains infeasible; the 1,800-step pass continues.

## Latest work (2026-11-08 04:42 UTC)

- At step 200 / 727.4 elapsed seconds, local Aref=.02/cap4 error₂ QAT has exact error₂=20.474023 mHa (best so far), error₁=25.933735 mHa. The last 20-step gain was 0.0038 mHa; still infeasible.

## Latest work (2026-11-08 04:40 UTC)

- Local Aref=.02/cap4 error₂ continuation reached step 180 / 656.3 elapsed seconds. Exact error₂=20.477812 mHa (best so far); error₁=25.648586 mHa. It remains infeasible but continues to trend downward.

## Latest work (2026-11-08 04:39 UTC)

- At step 160 / 584.4 elapsed seconds, local Aref=.02/cap4 error₂ QAT has exact error₂=20.482181 mHa (best so far), error₁=25.341762 mHa. Error₂ is 0.4822 mHa above the gate.

## Latest work (2026-11-08 04:37 UTC)

- Local Aref=.02/cap4 error₂ continuation reached step 120 / 442.7 elapsed seconds. Exact error₂=20.493489 mHa (best so far), error₁=24.651585 mHa. It remains infeasible but continues to improve.

## Latest work (2026-11-08 04:36 UTC)

- At step 100 / 371.7 elapsed seconds, the local Aref=.02/cap4 error₂ continuation has exact error₂=20.501124 mHa (best so far), with error₁=24.259270 mHa. Still infeasible; stage continues.

## Latest work (2026-11-08 04:35 UTC)

- Local Aref=.02/cap4 error₂ QAT reached step 80 / 300.8 elapsed seconds: exact error₂=20.510986 mHa, best 20.510986 mHa; error₁=23.812323 mHa. It is still above the error₂ gate.

## Latest work (2026-11-08 04:33 UTC)

- Aref=.02/cap4 staged error₂ QAT is at step 60 / 229.9 elapsed seconds. Exact error₂=20.525300 mHa, best observed 20.525300 mHa (from 20.648392); error₁=23.310576 mHa. Continue the error₂-only pass.

## Latest work (2026-11-08 04:32 UTC)

- The 1,800-step Aref=.02/cap4 error₂ continuation is active on local CPU after the Modal billing cap blocked GPU submission. At step 40 / 156.1 s, exact error₂ is 20.556040 mHa (from 20.648392); error₁ is 22.900123 mHa. It remains infeasible, and the best observed exact error₂ is 20.556040 mHa. Continue the staged error₂ pass; only after error₂ crosses the gate, run a one-body error₁ fit.

## Latest work (2026-11-08 04:22 UTC)

- Modal rejected the Aref=.02/cap4 continuation submission before a job started: shared workspace billing spend limit reached. No GPU time was charged for this failed launch. Local compute has 3.8 GiB RAM and CPU-only PyTorch, so the staged 1,800-step error₂ continuation is being run locally from the validated step-975 checkpoint.
- Input and mask checks passed before launch: checkpoint shape is 1,220×75 and all forced low bits are zero. The saved exact starting metrics are error₁=20.862751 mHa and error₂=20.648392 mHa.

## Latest work (2026-11-08 04:21 UTC)

- Fixed-angle lambda QAT at weight LR 1e-7 completed on NVIDIA A10: 1,200 steps in 781.0 s (0.217 GPU-h). Its best exact feasible checkpoint was step 320: error₁=19.908805 mHa, error₂=19.999963 mHa, E_gap=3.915216, lambda_eff=46.893851. It is above the current packaged candidate's 46.891989.
- The lower-rate fixed-angle run (weight LR 1e-8) ended with `KeyboardInterrupt` at step 200 / 133.8 logged seconds. Best exact feasible seen was step 40: error₁=19.995511 mHa, error₂=19.999969 mHa, E_gap=3.914930, lambda_eff=46.892182. It did not beat the packaged candidate; no final report or completion marker was written.
- The existing emitter and loader schema fix the address split at 7 y bits and 4 z bits (77×16 cells); changing the planner's `lowbits` parameter would require a different loader architecture, so no split sweep was run.
- The live priority remains forced-bit recovery at Aref=0.02/cap4. The prior annealed joint run's best exact point is step 975 with error₁=20.862751 mHa and error₂=20.648392 mHa, both just outside the gate. A staged low-rate error₂-only continuation from that checkpoint is being prepared.

## Latest work (2026-11-08 04:18 UTC)

- Relaunched fixed-angle lambda QAT at one-tenth the weight learning rate (`fc-01M6WP1T3YAV0NM8VK4NDBE2B7`, size `g`, 1,200 steps, angle LR=0, weight LR=1e-8, exact 20 mHa targets). It starts from the same isabe Jacobi factorization.
- The 1e-7 run is at step 720; its best feasible checkpoint so far is step 320, lambda_eff=46.8938511, which does not beat the current packaged 46.8919891. Steps with lower lambda cross at least one exact feasibility gate.

## Latest work (2026-11-08 04:14 UTC)

- **Updated compliant candidate:** `/home/user/work/out/candidates/relaxed_cache_isabe_quad7_1000/` uses a 1,000-sample rank-7 O(4) W/H2_I gauge screen (29 accepted rotations) followed by 20 pairwise Jacobi sweeps. Exact score is 303,426,713.7698731 (lambda_eff=46.89198912552024; T=15,154; Q=427), 0.01012689 below the latest lead gate. Angle words and KMB loaders are identical to the prior package. XOR passes seeds 12345/98765 × 8 trials across all loaders with zero bad shots; official verification passes salts dfqat-isabe-quad-a/b/c.
- Mask loader-2 planner screens: the Aref=0.001 exact plan has 245 products / 325 CCX; four output permutations found 244 / 324 CCX; group-size 7 found 240 / 320 CCX at 127 qubits; group-size 8 found 246 / 326 CCX at 128 qubits. Aref=0.0025 with group-size 4 also emitted 325 CCX. All exact product checks pass, but all these plans exceed compliant baseline loader 2 at 298 CCX; no mask loader family is claimed.
- Fixed-angle lambda-objective QAT remains active on Modal call `fc-01M6WNAW2GQCS2ZG04FSTKY08C`. At step 720, the best feasible checkpoint is step 320 with lambda_eff=46.8938511, worse than the packaged candidate. Lower-lambda steps crossed exact error/gap gates; training continues.

## Latest work (2026-11-08 04:08 UTC)

- Corrected the fixed-angle lambda QAT launch after the first command exited before training due to unsupported CLI flags. The active A10 job is `fc-01M6WNAW2GQCS2ZG04FSTKY08C`; it uses `qat_train_masked.py` without a mask and exact error targets 20 mHa.

## Latest work (2026-11-08 04:04 UTC)

- A 1,000-sample rank-7 O(4) gauge screen on the Jacobi-refit isabe factorization accepted 29 rotations. The exact evaluator remains feasible; lambda_eff moved from 46.89198912591909 to 46.89198912552024, a projected score decrease of about 0.0026. This is a screening estimate and has not been packaged or officially checked; angle words are unchanged.
- The first fixed-angle lambda-refit launch exited before training because `qat_train.py` does not accept the exact error-target CLI flags (2.6 s, no model steps); relaunched with `qat_train_masked.py` and no mask at call `fc-01M6WNAW2GQCS2ZG04FSTKY08C` (size `g`, 1,200 steps, angle LR=0, weight LR=1e-7, targets 20 mHa). Result pending.

## Latest work (2026-11-08 03:59 UTC)

- **New compliant candidate:** a 20-sweep pairwise Jacobi refit on `bundle/df_isabe_npz/submission.npz` changed only W/H2_I; angle words exactly match the existing loader package. Exact lambda_eff is 46.89198912591909 and official score is 303,426,713.77245396 (T=15,154, Q=427), 0.00754604 below the latest lead gate. Candidate `/home/user/work/out/candidates/relaxed_cache_isabe_jacobi20/` passes XOR at seeds 12345/98765 × 8 trials (all 15 loaders, zero bad shots) and official verifier salts dfqat-isabe-jacobi-a/b/c.
- The Aref=0.001/cap4 fixed-word weights-only refit finished on NVIDIA A10 in 273.7 s (0.076 GPU-h). Its best exact feasible checkpoint is step 30: error₁=19.946443 mHa, error₂=19.999993 mHa, E_gap=3.9149978, lambda_eff=46.89407435. The local exact evaluator reproduces the remote metrics and angle words match the floor mask. At baseline loader cost this point is worse than both the Jacobi candidate and gauge26; no loader circuits were rebuilt.
- The Aref=0.001/cap4 interpolation scan still has no feasible point: best error₂=20.000010374 mHa, 19.1 nHa above the gate.
- Loader 2 replan for Aref=0.0025, with smaller output groups and four random trials, found 245 products and passed exact `check_products`; emitted cost is 325 CCX at 128 qubits, 27 above baseline loader 2. The grouped plans remain negative for cost and were not installed in a candidate.

## Latest work (2026-11-08 03:48 UTC)

- The Aref=0.001/cap4 fixed-angle weight interpolation scan completed at 101 points. No point passes both exact error gates; the best error₂ is 20.000010374 mHa (19.1 nHa over the limit) at alpha=0.01, with error₁=19.9983946 mHa and lambda_eff=46.8935798. This is a negative result for that linear-refit direction.
- Completed a fixed-word weights-only Modal refit from the Aref=0.001 floor mask (call `fc-01M6WMAAWDRZT1C7R0ZXMZ06SR`, size `g`, 400 steps, 273.7 s / 0.076 GPU-h). Best exact feasible step 30: errors 19.946443/19.999993 mHa and lambda_eff=46.89407435; exact local evaluation matches. It is an accuracy-only result and is dominated at baseline loader cost.
- Completed exact grouped product decompositions for Aref=0.0025 loader 2. The 247-product plan emits 327 CCX; a four-trial smaller-output-group plan uses 245 products and emits 325 CCX. Both pass `check_products`, and both are above the existing compliant loader-2 cost of 298. This validates exact emission but is a negative cost result; the new loader family was not XOR-tested or officially verified. Artifacts are under `out/qat/replan_aref0025_k2_grouped/`.

## Latest work (2026-11-08 03:40 UTC)

- Rebuilt the Aref=0.0025/cap4 floor-mask interpolation with the exact official evaluator. The experimental package is at `/home/user/work/out/qat/masked_candidates/aref0025_alpha001/`. At alpha=0.01 it has error₁=19.980978 mHa, error₂=19.998517 mHa, E_gap=3.9168024, lambda_eff=46.9048896; all angle words are exactly the floor-masked words (1,612 words differ from gauge26). This is an accuracy-only package: it has no new loader family, so XOR and official circuit checks are explicitly NOT RUN.
- Reusing the existing public product decompositions against these masked deltas fails for all 15 loaders. With the known compliant gauge26 loader cost (4,246 Toffolis/pass), the experimental point projects to 303,510,189.56; it needs at least two fewer loader Toffolis/pass to beat gauge26, and at least three fewer to beat the 303,426,713.78 lead gate. Loader cost is therefore still uncalibrated and no masked result is claimed as a candidate.
- Aref=0.005/cap4 floor-init joint QAT completed on NVIDIA A10 in 594.6 s (0.165 GPU-h), 1,000 steps. Its best feasible exact checkpoint is step 25: error₁=18.8630 mHa, error₂=19.9141 mHa, lambda_eff=47.97755. It changes 2,340 angle words and is inferior in lambda to gauge26; the floor words match the mask exactly.
- Aref=0.0025/cap4 angle-only error₂ QAT with learning rate 0.001 completed in 477.6 s (0.133 GPU-h). It never beat the floor-mask input error₂=20.000558 mHa; after step 625 its errors drifted above the gates. This low-rate angle-only recipe is a negative result.
- The b24 continuous-angle proxy has only reached error₂=19.7950 mHa (paired error₁=21.9910 mHa, lambda_eff=48.27284 at step 500) and is far from the lead's 15.7-mHa slack point. It was stopped as a negative diagnostic instead of spending more CPU time.
- The 101-point Aref=0.0075/cap4 interpolation scan completed. Its best feasible point is alpha=0.25, error₁=19.87012 mHa, error₂=19.99913 mHa, lambda_eff=47.17508. The 1.4885% forced two-body bits do not compensate for the higher lambda relative to the Aref=0.0025 blend; this mask strength is a negative cost direction.
- The 101-point Aref=0.005/cap4 scan completed. Its best feasible alpha=0.06 has error₁=19.98793 mHa, error₂=19.99917 mHa, lambda_eff=46.96076. It projects to 303,871,728 at the gauge26 loader cost and needs at least 11 fewer Toffolis/pass to beat gauge26, so it is less attractive than Aref=0.0025 for loader pricing.
- First weights-only run from the Aref=0.0025 alpha=0.01 artifact used the trainer's 19.5-mHa soft targets and quickly moved lambda_eff upward (47.7156 after its first update, 48.0309 by step 150). It was cancelled and the function call cancelled to avoid a rescheduled duplicate; about 0.035 GPU-h was consumed. This is a negative result for the over-tight target recipe.
- Corrected fixed-word weights-only Aref=0.0025 refit completed on NVIDIA A10 in 472.3 s (0.131 GPU-h). Its best exact-feasible checkpoint is step 75: error₁=19.928507 mHa, error₂=19.999737 mHa, E_gap=3.9158084, lambda_eff=46.8989460. The exact local verifier evaluator reproduced all values, and all 1,612 changed words still equal the original floor mask. The accuracy-only package is `/home/user/work/out/qat/masked_candidates/aref0025_lambdarefit_step75/`. At gauge26 loader cost it projects to 303,471,730.28; saving one angle-loader Toffoli per pass beats gauge26, while two per pass are needed to beat the 303,426,713.78 gate. It is not loader-verified.
- Starting a new exact 40-bit planner for each new mask delta. The first full-width grouping trial for loader 2 hit 53 products on group 0+8; I stopped that trial after recognizing that loader 2 has the redundant signed top bit. The compact signed-top rerun is active on loader 2 using output groups of seven bits; exact `check_products` is required before emission. Planner code and results are under `out/qat/plan_masked_loader.py` and `out/qat/replan_aref0025_k2_compact/`.

## Executive summary

Work started 2026-11-07. Current packaged compliant candidate `relaxed_cache_isabe_quad7_1000` scores 303,426,713.7698731 (lambda_eff=46.89198912552024, T=15,154, Q=427, loaders=4,246 Toffolis/pass), narrowly below the 303,426,713.78 lead gate. It passes XOR contract at 2 seeds × 8 trials for all 15 loaders and the official verifier at 3 salts. Its angle words and loaders are unchanged from the prior gauge26 package; the gain comes from pairwise Jacobi and a rank-7 O(4) W/H2_I gauge refit. Exact quantization-aware fit results accumulated so far show the best b8/C43 error₂ at 21.172 mHa and b8/C42 at 23.252 mHa; prior b7/C44 fits remain far infeasible. The 02:32 lead update closes brot7 and small-B shape work. Those shape experiments are stopped; current QAT work follows the mask-specific accuracy role. The P23/P24 affine screen completed with 35 plans, 3 no-incumbents, and no per-loader cost improvements. The 01:24 lead correction directs work toward accuracy that enables smaller shapes because lambda_eff is pinned near its universal lower bound.

**Current lead gate:** 303,426,713.78 (latest DF candidate in LEAD_NOTES). The earlier gauge26 package remains compliant and below the original task bar. Any new candidate must pass `bundle/xor_contract/xor_contract.py` with at least 2 seeds × 8 trials and the official verifier at 3 salts.

## Latest work (2026-11-08 03:08 UTC)

- Completed relaxed affine loader screen P23/P24: 38 cases, 35 planned, 3 no-incumbents, zero lower-cost loaders. Per-loader minima were `[300,301,300,303,278,281,278,278,278,279,280,280,278,279,280]`, all at or above current minima `[297,299,298,298,278,278,278,278,277,278,277,278,277,277,278]`.
- Negative tree/ordering screen: tested star, chain, and topologically reordered current-tree encodings from the same C44 vectors with fixed weights; none came close to current score (b7 error₂ 0.425–0.729 Ha; b8 0.308–0.425 Ha before weight refit). This rejects naive retree/re-encode as a QAT initialization, not all possible tree-aware refits.
- The 02:32 lead update closes brot7 and small-B work, so both 3,600-step annealed b7 jobs were cancelled at about step 800 (475 s / 0.132 GPU-h each). Exact best-seen checkpoints before cancellation were joint step 475: error₁=0.86244 Ha, error₂=0.26154 Ha, lambda_eff=50.5673; error₂-only step 450: error₁=1.14603 Ha, error₂=0.23606 Ha, lambda_eff=69.7971. They remain far infeasible. Total Modal use including these partial jobs is ~5.067 GPU-hours.
- Negative initialization screen: 12 stochastic roundings of each 8-bit angle to 7 bits, at fixed C44 weights, gave minimum exact error₂ 0.3821 Ha (lambda_eff 69.87), worse than deterministic nearest-round starts; `out/qat/b7_stochastic_init_screen.json`.
- Forced-bit mask reproduced from parent amplitudes at the current b8/C44 words: for Aref=0.02 with k capped at 4, 3.954% of two-body bits are forced low-zero; fixed-weight exact error₁=34.977 mHa and error₂=21.285 mHa. For Aref=0.05 with k capped at 5, 9.788% bits are forced; error₁=118.704 mHa and error₂=35.370 mHa. Aref=0.01, cap4 forces 1.928% bits and gives errors 22.088/20.131 mHa. These reproduce the lead's ~4% / ~9.5% bit-mask sizes before refitting; masks and exact metrics are in `out/qat/qatmask_capped_screen.json` and `qatmask_Aref*_cap*.npz`.
- Exact inverse-Givens re-encoding of the current C44 vectors on the original tree, followed by b7 nearest rounding, gave error₂ 0.42777 Ha at fixed weights. Other star/chain/tree-order screens were also poor before weight refit; these are only negative initialization screens.
- Masked C44 QAT launched on size `g`: `c44_mask_Aref002_cap4` (`fc-01M6WFER34GSV93JA058N6V393`) and `c44_mask_Aref001_cap4` (`fc-01M6WFEQXNDZTXKXMXWTSJ0AJV`), each 2,400 joint steps with hard 8-bit words, fixed low-zero masks, and annealed surrogate tau 0.5→0.05. Angle LR=0.0003, weight LR=0.00002.
- Masked C44 follow-up: Aref=.01/cap4 joint run was stopped at step 1,625 (957 s / 0.266 GPU-h) after its best feasible exact point at step 1,475: error₁=17.036 mHa, error₂=19.938 mHa, E_gap=4.12120, lambda_eff=48.17399. The lambda is still 2.73% above gauge26. Exact 20-sweep Jacobi gauges preserved both errors and reduced lambda_eff to 48.18211 on the earlier checkpoint and 48.16160 on the step-1,475 checkpoint (best of three shuffled pair orders). A Cayley gauge restart did not improve the Jacobi value.
- Aref=.02/cap4 joint run stopped at step 1,500 (875 s / 0.243 GPU-h): it never approached feasibility, with best exact error₂ 20.644 mHa and later noisy checkpoints rising to 22.401 mHa (error₁ 36.210 mHa). This rejects the current large-step joint recipe at that mask, not all staged fits.
- Aref=.0125/cap4 mask has 2.409% forced two-body bits; fixed-weight floor-rounding gives error₁=24.135 mHa and error₂=20.276 mHa. Aref=.0125/cap4 error₂-only run completed 1,200 steps (714 s / 0.199 GPU-h): best exact error₂=19.987 mHa, but paired error₁=24.199 mHa and lambda_eff=48.3197; infeasible. Aref=.01/cap4 error₂-only run completed 1,000 steps (601 s / 0.167 GPU-h): best exact error₂=19.917 mHa, error₁=23.069 mHa, lambda_eff=48.3153; infeasible. These staged error₂-only fits reduce error₂ but increase Lambda and leave one-body error high.
- Initialization correction: the first masked trainer initialized by rounding to the nearest masked lattice point, which perturbed the exact floor-masked words unnecessarily. Patched `qat_train_masked.py` to use the mask NPZ `masked_words` when it matches the source candidate, and retain nearest-grid initialization only for resumed/rescaled inputs. The new Aref=.0075 and Aref=.01 floor-init runs use this correction.
- Aref=.0075/cap4 joint floor-init was stopped at step 1,050 / 624 s (0.173 GPU-h) after lambda drifted upward from its best checkpoint. Best feasible exact step 50: error₁=18.261 mHa, error₂=19.936 mHa, lambda_eff=48.00475; an exact 20-sweep gauge preserved the errors and lowered lambda_eff to 48.00266. Aref=.01/cap4 floor-init joint was stopped at step 750 / 449 s (0.125 GPU-h); its best feasible exact step 175 is error₁=19.015 mHa, error₂=19.996 mHa, lambda_eff=48.07747. The floor initialization gets both masks feasible quickly, but Lambda drifts upward with longer joint optimization.
- Aref=.0025/cap4 floor mask forces 0.8721% of two-body bits; its fixed-weight exact errors are error₁=20.0116 mHa/error₂=20.00056 mHa at lambda_eff=46.89406. Joint floor-init QAT reached a feasible point by step 25: error₁=18.700 mHa, error₂=19.904 mHa, lambda_eff=47.96946. A 20-sweep gauge polish preserves both errors and reaches lambda_eff=47.96768. The joint run was stopped at step 500 after later lambda drift; this remains the smallest mask screened that has reached full feasibility. An angle-only error₂ run with angle LR=0.1 was unstable (step 25 exact error₂=51.68 mHa/error₁=193.90 mHa); it was stopped and relaunched at LR=0.001 with W frozen. At step 150 the low-rate run has not changed any hard words yet, so exact errors remain at the floor-mask start. An Aref=.005/cap4 floor-init joint fit (1.133% bits forced) is now running from fixed W/H2_I.
- Aref=.0025, .005, .0075, .009, .01, .011, .0125, .015, .0175 and .02 fixed-weight exact mask metrics are saved in `out/qat/qatmask_strength_screen.json`. The corrected floor-init QAT checkpoints have not yet been compiled into loaders or passed xor_contract/official salts; cost remains uncalibrated.
- High-precision slack diagnostic (brot=24 proxy for continuous angles) is running locally on CPU, error₂-only from the current C44 factorization. At step 75 exact 24-bit words give error₂=19.868 mHa, error₁=21.629 mHa, lambda_eff=47.904; best training error₂=19.856 mHa. This does not reproduce the lead’s reported 15.7 mHa continuous point yet; the b24 run uses a high initial angle LR and is still active.
- Exact observed frontier (all rows recomputed by the official `evaluate_dfthc_angle_words`; minima over saved candidates, not a proof of global optimality) is in `out/qat/qat_shape_observed_frontier.json`:

| brot | C | best error₂ (mHa) | paired error₁ (mHa) | lambda_eff |
|---:|---:|---:|---:|---:|
| 7 | 43 | 290.8752 | 1,374.8243 | 69.4478 |
| 7 | 44 | 157.2368 | 1,467.5012 | 85.7331 |
| 8 | 40 | 28.4174 | 28.3816 | 62.7189 |
| 8 | 41 | 26.7223 | 24.1620 | 48.6924 |
| 8 | 42 | 23.2252 | 16.8293 | 49.1886 |
| 8 | 43 | 21.1720 | 11.5732 | 49.1648 |
| 8 | 44 | 19.9599 | 15.0613 | 47.1765 |

No reduced-C or brot7 entry in this set meets both 20 mHa error gates. The b8/C44 error₂ minimum is a feasible exact checkpoint, but its lambda_eff 47.1765 is worse than the packaged gauge26 candidate at 46.8935.

## 02:32 UTC lead correction: shape work closed; focus mask accuracy

The lead concludes brot7/small-B reductions are infeasible and halts shape work. Remaining DF gains should target compliant loader don’t-cares. df-qat must recover error₁ and error₂ under a forced-bit mask using w/W plus unmasked angle bits, with small angle learning rates or greedy flips. The Aref=.02/cap4 mask is the current priority because it frees about 3.95% of two-body bits, within the compiler go/no-go budget of ≤5%; Aref=.05 is too inaccurate before refit.

The latest lead note proves a universal `lambda_eff >= 46.786` bound and withdraws the Lambda-minimization pivot. The current 46.89347 is already within about 0.23% of that floor, so further gauge-only work has negligible upside. Priority is now quantization-aware accuracy at reduced `(R,B,C,brot)` shapes, with error₂ <=20 mHa and a calibrated compliant loader cost. The latest lead update closes brot7 and small-B shape experiments. QAT now targets accuracy recovery under forced-bit masks at the current b8/C44 shape, using small angle steps and unmasked bits.

## 21:32 UTC lead update and active follow-ups

The lead reports a new verified score of 303,436,323.83 from the relaxed z-cache planner combined with the df-shape 148-sweep Jacobi gauge (`jacobi148`; only W/H2_I differ from the loader base). This supersedes the 21:07 bar of 303,436,616.59. The earlier `gauge_affine_screen_best` remains verified, but is now 40,049.28 above the bar.

Implemented `solve_seq_relaxed` in `bundle/df_mc_tools/tools/seq_zplan.py`. It permits a cache mask to persist after its compute-time factors leave the live set, while requiring a valid factorization in the state at compute and erase, and for final cleanup. The existing emitter already supports dynamic MBU erase recipes, so no circuit logic change was needed. The 95-map P3/P4 shortlist screen reduced loader 0 from 12 to 11 cache computes (297 Toffolis, 128 qubits); no other solvable map beat its prior per-loader cost. Eleven k8/k10 affine maps returned no incumbent under 15 s per phase. Full results are in `out/qat/relaxed_affine_screen/summary.json`. The 38-case P5/P6 follow-up completed with no new cache reduction; several no-plan k8/k10 maps returned no incumbent under the 30-second phase limit. P7/P8 completed all 38 cases with no lower cache count; three cases had no planner incumbent. P9/P10 and P11/P12 each completed all 38 maps with no new savings; each screen had three map attempts with no planner incumbent. P13/P14, P15/P16, and P17/P18 each found no savings and each left 3 maps without planner incumbents.

The first Modal L4 run `qat_b8_c43_continuous_fullu` (call `fc-01M6VZGZKVJWEXSGN9TDWSWSMS`) finished its 1,200 steps. Starting from the public full-precision U with C43 rank-reduced weights, its best exact checkpoint is error₁=26.075 mHa, error₂=21.379 mHa, lambda_eff=63.004; it is infeasible and dominated by the discrete C43 coordinate result below. Runtime was 711 s (0.198 GPU-hours). The second Modal L4 run `qat_b8_c43_continuous_beststate` (call `fc-01M6W0DK12YEVCR7PKTKXDF57Q`) also completed 1,200 steps. Starting from the best discrete C43 factorization with full-precision public U only for the sub-word STE residual, it did not improve its input: the best exact point is still error₁=10.269 mHa, error₂=21.195 mHa, lambda_eff=49.141. Runtime was 705.2 s (0.196 GPU-hours).

The third L4 QAT, `qat_b7_from_c43_refit` (call `fc-01M6W2P82QD6DTP0YKW4P67X9F`), completed 1,200 error₂-only steps from the best exact rank-reduced C43 package, using decoded C43 vectors as sub-word STE residuals. Its best exact point is error₁=1.4712 Ha, error₂=0.30308 Ha, lambda_eff=70.4377 (step 1160), far infeasible; runtime was 717.6 s (0.1993 GPU-hours).

The best exact C43 point after repeated ±1…32 sweeps, W refits, and a ±64/128/256 sweep is error₁=11.5732 mHa, error₂=21.1720 mHa, lambda_eff=49.1648. The wider sweep moved 11 rows and lowered error₂ by only 0.000028 mHa; the result remains 1.1720 mHa above the gate. Both Modal continuous-residual QATs and the brot7/C43 continuation completed without a feasible point. The earlier order-3 random kick pass accepted zero rows and changed its W-refit error₂ only from 21.214395 to 21.214366 mHa.

A random Cayley restart was negative: its best Lambda₂ was 272.3724455 (lambda_eff 47.15358). A Jacobi descent from a separate perturbed Cayley initialization ended at Lambda₂=269.8760215, lambda_eff=46.9458611, also worse. The first three-column gauge search followed by 10 Jacobi sweeps gave Lambda₂=269.2481488709 and score 303,436,312.15. A further 8,000-triple search found 655 beneficial rotations in rank group 7; 10 Jacobi sweeps from that point gave Lambda₂=269.2481454561 and lambda_eff=46.8934721880. A further 1,000-triple-per-rank pass accepted 381 rotations, and ten Jacobi sweeps gave gauge5 at score 303,436,303.96. Gauge6 accepted 403 rotations in rank group 7 and ten Jacobi sweeps reduced Lambda₂ to 269.2481328168 (score 303,436,303.48). Gauge7 accepted 293 further rotations and ten Jacobi sweeps reached score 303,436,303.25. Gauge8 accepted 262 further rotations and ten Jacobi sweeps reached Lambda₂=269.2481319671, lambda_eff=46.8934710619, score 303,436,303.02. Gauge9 accepted a further 341 triple rotations in rank group 7 (seed 90832), and 10 Jacobi sweeps (seed 90833) lowered Lambda₂ to 269.2481314841, lambda_eff=46.8934710215, score 303,436,302.76. An exhaustive pass over all 13,244 unique rank-7 triples (two starts per triple) accepted 3,491 rotations and lowered Lambda₂ to 269.2481257454. Ten Jacobi sweeps (seed 90835) reached Lambda₂=269.2481256862, lambda_eff=46.8934705375, score 303,436,299.63. Gauge10 passes XOR and 3-salt official checks at score 303,436,299.63. A second exhaustive rank-7 pass accepted 874 rotations; 10 Jacobi sweeps reached Lambda₂=269.2481253023, lambda_eff=46.8934705055, score 303,436,299.42. Gauge11 passes XOR and 3-salt official checks at score 303,436,299.42. A third exhaustive rank-7 pass accepted 326 rotations; 10 Jacobi sweeps made no further change, yielding Lambda₂=269.2481251313, lambda_eff=46.8934704912, score 303,436,299.33. Gauge12 passes XOR and 3-salt official checks at score 303,436,299.33. A fourth exhaustive rank-7 pass accepted 322 rotations; Jacobi refinement reached Lambda₂=269.2481250289, lambda_eff=46.8934704826, score 303,436,299.27. Gauge13 passes XOR and 3-salt official checks at score 303,436,299.27. A fifth exhaustive rank-7 pass accepted 488 rotations; Jacobi refinement reached Lambda₂=269.2481247615, lambda_eff=46.8934704603, score 303,436,299.13. Gauge14 passes XOR and 3-salt official checks at score 303,436,299.13. A sixth exhaustive rank-7 pass accepted 843 rotations; Jacobi refinement reached Lambda₂=269.2481241041, lambda_eff=46.8934704054, score 303,436,298.77. Gauge15 passes XOR and 3-salt official checks at score 303,436,298.77. A seventh exhaustive rank-7 pass accepted 631 rotations; Jacobi refinement reached Lambda₂=269.2481237611, lambda_eff=46.8934703768, score 303,436,298.59. Gauge16 passes XOR and 3-salt official checks at score 303,436,298.59. An eighth exhaustive rank-7 pass accepted 292 rotations; Jacobi refinement reached Lambda₂=269.2481236665, lambda_eff=46.8934703689, score 303,436,298.54. Gauge17 passes XOR and 3-salt official checks at score 303,436,298.54. A ninth exhaustive rank-7 pass accepted 247 rotations; Jacobi added none, yielding Lambda₂=269.2481235864, lambda_eff=46.8934703622, score 303,436,298.49. Gauge18 passes XOR and 3-salt official checks at score 303,436,298.49. A tenth exhaustive rank-7 pass accepted 287 rotations; Jacobi added none, yielding Lambda₂=269.2481234913, lambda_eff=46.8934703543, score 303,436,298.44. Gauge19 passes XOR and 3-salt official checks at score 303,436,298.44. An eleventh exhaustive rank-7 pass accepted 189 rotations; Jacobi added one, yielding Lambda₂=269.2481234490, lambda_eff=46.8934703507, score 303,436,298.42. Gauge20 passes XOR and 3-salt official checks at score 303,436,298.42. A twelfth exhaustive rank-7 pass accepted 248 rotations; Jacobi refinement reached Lambda₂=269.2481233708, lambda_eff=46.8934703442, score 303,436,298.38. Gauge21 passes XOR and 3-salt official checks at score 303,436,298.38. A thirteenth exhaustive rank-7 pass accepted 207 rotations; Jacobi refinement reached Lambda₂=269.2481233226, lambda_eff=46.8934703402, score 303,436,298.35. Gauge22 passes XOR and 3-salt official checks, with 4,246 Toffolis per loader pass. It is the current best verified package at `/home/user/work/out/candidates/relaxed_cache_exhaustive_gauge22/`; gauge21 through gauge2 remain verified fallbacks.

## Claims table

| Claim | Result | Evidence level |
|---|---|---|
| `gauge_affine_screen_best` score is 303,476,373.1071605 and passes official verification | Yes | Official verifier PASS at 3 salts; it beat the 18:58 bar by 290.55 but is above the 21:32 bar |
| Candidate implements arbitrary-payload XOR loaders | Yes | XOR contract PASS, 2 seeds × 8 trials, all 15 loaders, zero bad shots |
| `relaxed_cache_isabe_quad7_1000` beats the latest lead gate | Yes | Exact score 303,426,713.7698731; official PASS at 3 salts; XOR PASS at 2 seeds × 8 trials |
| Brot7/C44 or reduced-C quantized refit beats the bar | No | Exact checked points for brot7/C44 and brot8/C40–43 remain infeasible |
| Low-address affine conjugates for loaders 2, 8, and 10 each save one Toffoli/pass | Yes | All-map enumeration, exact emitted-circuit self-check, XOR contract, and 3 official salts PASS |

## Methods

- Inspect prior refit scripts, the exact angle-word evaluator and score model, compliant emitter/planner, and available GPU runner.
- Refit factorization jointly with finite-bit angle quantization; score every candidate with the exact verifier evaluator and real compliant loader costs. Search exact orthogonal W/H2_I gauge rotations, which preserve errors while allowing Lambda optimization.
- Screen all 15 loaders under every invertible 4-bit affine low-address map and offset. Transform exact product tables, use the sequence-aware cache planner, and wrap each emitted loader in reversible selection-bit CNOT/X maps with an exact original-address self-check.
- Prioritize brot=7 at C=44, then C=40–43 at brot=8, then joint changes if feasible.
- For a winning word set, generate product decompositions and emit with `bundle/df_mc_tools/emit_cap8s.py`; verify arbitrary-payload XOR behavior and official verifier salts.

## Results

Exact verifier evaluation of the supplied public factorization reproduced its recorded metrics at R8/B143/C44/brot8: error_1 0.019999997998, error_2 0.019999999780, Lambda 282.8079056563, E_gap 3.9148987010, lambda_eff 46.8935195217. The earlier Jacobi-only candidate used compliant cap8s loaders at 4,250 Toffolis per pass; the current affine-screen candidate uses 4,247 per pass. Both use compliant arbitrary-payload XOR loaders.

Lead notes at 18:58 UTC raised the compliant bar to 303,476,663.66. The full screen enumerated all 322,560 invertible 4-bit affine maps for each of the 15 loaders, then used the exact sequence-aware cache planner on the identity and top two proxy-ranked maps per loader. Only loaders 2, 8, and 10 admit one-cache/one-Toffoli reductions in that exact-planned set. The emitted choices are k2 columns [2,4,8,9], offset 8 (298 Toffolis); k8 identity matrix, offset 1 (277); and k10 columns [1,3,4,8], offset 1 (277). Each uses 128 qubits and passes an exact all-address self-check after applying and restoring its affine selection map. These loaders are combined with the Jacobi gauge candidate in `/home/user/work/out/candidates/gauge_affine_screen_best`; the verified score is 303,476,373.1072, 290.55 below the new bar. The combined candidate passes the XOR contract at seeds 12345 and 98765 (8 trials, all 15 loaders; zero bad shots) and the official verifier at salts dfqat-a/b/c, 78,080 shots each. All report score 303,476,373.1072, T=15,156, Q=427, lambda_eff=46.8934746254.

The first screen pass exact-planned 12 maps per loader, many of which were permutation-equivalent, and was stopped after k=3. It was replaced by exhaustive affine enumeration with exact planning limited to the identity and the two strongest proxy-ranked maps per loader. The completed top-two screen finds no lower exact cache count for k0, k1, k3-k7, k9, or k11-k14; k2, k8, and k10 each save one. An initial follow-up selector only exact-planned maps that strictly beat the identity proxy and was stopped at k6; the first corrected follow-up exact-planned eight tied maps for k4, but all were simple permutations of the identity basis and retained the 14-cache cost. It was stopped after k5; a diversity-collapsed follow-up now exact-plans up to eight distinct column sets/offsets for k4-k14. The diversity-collapsed follow-up has completed k4-k14: k4-k7, k9, and k11 retain their baseline cache counts; k8 confirms two 13-cache maps, including identity columns/offset 1 already used in the candidate; k10 confirms a 13-cache map; k12 has no saving: its emitted baseline is 13 caches, and a 120-second identity replan proves the 4-phase optimum is 13 (the 3-phase optimum is 14). The 20-second diversity replay returned 14 for identity, but its slower 4-phase solve resolves the discrepancy. k13 remains at its 13-cache baseline and k14 at 14.

Initial shape-only probes, holding the existing weights fixed, are infeasible: nearest/floor rounding to brot7 yields error_2 0.4251/0.4450; simply truncating W columns to C43/42/41/40 gives error_2 0.4422/0.8893/1.0575/1.4117. These are initialization checks, not lower bounds; the previous exact fixed-vector refit result for C43 is 0.0212837 (LEAD_NOTES, 17:20 UTC), which motivates re-optimizing the full factorization.

The training model's brot7/C44 starting point matches the official evaluator exactly (error_1 2.13187650, error_2 0.42509612, lambda_eff 73.24017073). The first 31 updates of a joint brot7/C44 run with angle LR 0.04 were unstable: best error_2 0.40132 and observed errors oscillated between 0.41–0.51 Ha; stopped and recorded as a negative optimizer configuration. The corrected M-metric C43 initializer applies the matching basis change to H2_I; its exact brot8/C43 starting metrics are error_1 0.02040675, error_2 0.02195792, lambda_eff 61.06934. A smaller-step joint run was stopped at 60 updates: best exact error_2 0.02179755, lambda_eff 63.34, and no angle words changed. For b7/C44, 100 error_2-only updates with words frozen improved error_2 from 0.42510 to 0.31362 Ha; no words changed. A subsequent 40-update run at angle LR 0.02 had a best exact error_2 of 0.31284 with unchanged words; discrete flips worsened error_2 above 0.4. A lower-LR run at angle LR 0.003 reached an exact step-180 checkpoint with 4,193 changed codes and error_2 0.29469 Ha (error_1 1.29682, Lambda 303.96, lambda_eff 69.695). This remains infeasible.

The first L4 continuation completed after 402.4 s (0.112 GPU-hours). Its best exact local-verifier checkpoint was step 76: error_2 0.2646279703, error_1 1.3411140201, Lambda 304.3650735962, E_gap 8.2852393397, lambda_eff 70.5324731727; it changed 19,815 codes from its step-180 input. The run ended at error_2 0.32687 Ha and did not reach feasibility. The 1,200-step joint error₁/error₂ continuation completed at step 1097 best: error_1 0.5026974, error_2 0.2208108, lambda_eff 58.28005 (infeasible). It changed 8,056 codes from its prior checkpoint. The 1,200-step error₂-only run completed at step 403 best: error_1 1.44409, error_2 0.19401, lambda_eff 80.38179 (infeasible). The restarted 2,400-step lower-rate b7 error₂ continuation completed after 1,416.5 s; its best exact point is step 940 at error₂ 0.161787, error₁ 1.44579, lambda_eff 86.3012, and remains infeasible. A separate 1,200-step b7 run using full-precision sub-word initialization completed after 717.4 s; its best exact point is error₂ 0.304576, error₁ 1.43424, lambda_eff 69.3670, much worse than the prior STE continuation. The restarted C42 joint run completed at step 1,200: its best exact error₂ is 0.0246253 (error₁ 0.0274682), and its best joint-merit checkpoint is error₁ 0.0239413/error₂ 0.0246349. Neither checkpoint is feasible. A C42 error₂-only run with source word parity fixed is at step 340; its best training error₂ is 0.024006 at step 280, and it remains active. The objectives separate cleanly: error₂-only updates the two-body rows; an error₁ pass can then optimize the first N one-body angle rows without changing error₂, E_gap, or Lambda.

An extracted exact coordinate-polish implementation initially produced a spurious 13.046-Ha error because it hard-coded a different edge ordering. I stopped it before accepting any output, patched it to consume the candidate's `tree_edges`, and confirmed its zero-sweep error₂ matches the exact verifier at 0.1940139014563 Ha. The b7 run moved each of the 1,144 two-body vectors in its first sweep and lowered error₂ to 130.6491 mHa after refitting weights; two subsequent sweeps reached 111.8116 mHa. Exact evaluation of that output gives error₁ 12.3866 and lambda_eff 618.064, so it is strongly infeasible. I stopped its fourth sweep because the line remained far from the 20-mHa limit; only the first-sweep checkpoint was saved. The C42 exact coordinate polish moved 1,097 vectors in one sweep and reduced error₂ from 24.4951 to 23.3629 mHa after refitting weights. Three additional ±1 sweeps reached 23.2523 mHa; two ±2 sweeps reached 23.2252 mHa. The exact one-body polish brought error₁ from 25.713 mHa to 16.829 mHa without changing error₂. Its exact metrics are error₁ 0.0168293, error₂ 0.0232252, Lambda 292.5055, E_gap 4.16552, and lambda_eff 49.18864. Error₂ remains above the gate. A higher angle-LR 0.003 C42 QAT completed at 1,200 steps without beating its exact step-0 error₂ of 23.2252 mHa; later rounded checkpoints were worse, reaching 46.3985 mHa at step 1,200. Its separate one-body stage did not improve. A wider ±8-code two-body sweep moved 876 vectors and reached exact error₂ 23.21456 mHa. Its full exact metrics with the unchanged one-body rows are error₁ 33.4189 mHa and lambda_eff 49.19582. A ±32-code continuation moved 850 vectors and lowered error₂ to 23.20586 mHa; error₁ is 34.0059 mHa and lambda_eff 49.19897 before a one-body polish. The ±64/128-code pass moved only 7 vectors and did not improve error₂ (23.20586 mHa), so this coordinate neighborhood is at a local plateau and remains infeasible. A span check found that none of the 15 public product decompositions can represent the changed C42 loader deltas, even with a new linear fan-out assignment and the free y/z basis, so an accuracy-passing word set will need new product terms. The full-precision sub-word b7 initialization was an exact negative (best error₂ 0.304576 Ha). The parity-preserving C42 QAT completed without feasibility: its best logged exact error₂ is 0.0240106 at step 280 (internal training minimum 0.0240063).

## Best exact points by quantization shape

These are the lowest exact error₂ points found in the explored refits so far, not certified global minima. Metrics are from the official evaluator; C43 continuous-residual GPU refits and repeated discrete sweeps are complete; no reduced-C shape is feasible.

| brot | C | error₁ (mHa) | error₂ (mHa) | lambda_eff | Status |
|---:|---:|---:|---:|---:|---|
| 7 | 44 | 12,386.5864 | 111.8116 | 618.0642 | Coordinate-polished; infeasible |
| 8 | 40 | 28.3816 | 28.4174 | 62.7189 | QAT; infeasible |
| 8 | 41 | 24.1620 | 26.7223 | 48.6924 | QAT; infeasible |
| 8 | 42 | 34.0059 | 23.2059 | 49.1990 | Coordinate search; infeasible |
| 8 | 43 | 11.5732 | 21.1720 | 49.1648 | Repeated ±1…32 plus ±64/128/256 search; error₂ still fails |
| 8 | 44 | 19.999998 | 19.9999998 | 46.8935 | Verified candidate; passes |

## Shape probes with the exact compliant loader cost

The b8/C43–C40 probes keep the public angle words, so the shared cap8s family is reusable at 4,250 Toffolis per pass. Table entries below use the exact verifier evaluator and cost model; the displayed score for a failed accuracy point is counterfactual, assuming an accuracy refit could preserve its current lambda_eff.

| brot | C | error_1 | error_2 | lambda_eff | T_total | Q | counterfactual score |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 8 | 44 | 0.0200000 | 0.0200000 | 46.89347 | 15,162 | 427 | 303,596,514 (verified) |
| 8 | 43 | 0.0224085 | 0.0219142 | 48.74039 | 15,084 | 427 | 313,930,426 |
| 8 | 42 | 0.0207364 | 0.0244951 | 47.27542 | 15,005 | 427 | 302,900,001 |
| 8 | 41 | 0.0210078 | 0.0273334 | 47.36553 | 14,927 | 427 | 301,899,769 |
| 8 | 40 | 0.0211557 | 0.0302554 | 47.32030 | 14,848 | 427 | 300,015,246 |

The counterfactual scores in this table use the real compliant loaders because these shape-only probes retain the public angle words. The exact C43 quantization refits change angle words; no compliant decompositions have been emitted for those changed deltas, so they do not yet have actual loader costs or compliant score estimates. Every reduced-C point fails the accuracy limits; C42 is the best near-term reduced-C point on error₂, while C40 has the largest cost headroom if its accuracy can be recovered. The b7 QAT checkpoint at error₁=1.44409, error₂=0.19401, lambda_eff=80.38179 is not the lowest-error₂ b7 point: coordinate polishing reached 111.8116 mHa, but with error₁=12.3866 and lambda_eff=618.064. Both b7 word sets are infeasible and lack new product decompositions, so neither has a compliant score.

## Gauge search

A pairwise orthogonal-coordinate search on the public C44 columns improved the exact candidate. It reduced Lambda2 from 269.2487124295 to 269.2481807008 while preserving angle_words and all factorization errors. The official verifier reports lambda_eff 46.89347513038578, T=15,162, Q=427, score 303,596,517.45879024 after four pairwise sweeps. Four additional sweeps lowered Lambda2 to 269.2481746514, lambda_eff to 46.8934746254, and the official score to 303,596,514.1891507 without changing angle_words or loader circuits. This second candidate passed official verification at `dfqat-a`, `dfqat-b`, and `dfqat-c` (78,080 shots each) and XOR contract at seeds 12345 and 98765, 8 trials each, zero bad shots. The current best package and SHA256 manifest are in `/home/user/work/out/candidates/gauge_public_c44_jacobi8/`; the earlier 4-sweep package remains in `/home/user/work/out/candidates/gauge_public_c44/`.

A simultaneous orthogonal rotation of each group’s W and H2_I columns preserves the factorization, error_1, error_2, and E_gap exactly, but changes the L1-based Lambda term. On the C43 rank-reduced refit this reduced the gauge objective Lambda2 from 465.1988 to 272.8740 after a 1,200-step start plus 10,000-step continuation; exact metrics remained error_1 0.02240848, error_2 0.02191416, E_gap 4.17618, while Lambda fell to 286.5138 and lambda_eff to 48.74039. Its words are unchanged from the public R8/B143/C44 set, so the existing compliant 4,250-Toffoli-per-pass loaders can be reused for cost projection: T_total=15,084 and Q=427, giving 314,736,013 if it passed accuracy. It does not pass either error gate and the projection is above the team bar. C42 after gauge optimization has error_1 0.02073638, error_2 0.02449506, Lambda=287.15585, E_gap=3.91829, and lambda_eff=47.27542. Its unchanged public angle words allow the real compliant 4,250-Toffoli loader set; the counterfactual score is 302,900,001. C40 has error_1 0.02115568, error_2 0.03025540, lambda_eff=47.32030 and counterfactual score 300,015,246. Both remain accuracy-infeasible; a C42 joint refit is prepared as the next shape target. The public C44 factorization showed no gain from smooth Cayley descent: after 2,400 steps the best Lambda2 was 269.24946 versus 269.24871 initially, and lambda_eff was unchanged at 46.89352.

## Negative results

- The first extended affine planner pass excluded maps tied with the identity proxy, so it did not test the intended top-ranked set. It was stopped before drawing loader conclusions; the restarted top-8 pass includes proxy ties.
- The first proxy-tie follow-up selected eight column permutations of the identity for k4; all exact-planned at the baseline 14 caches. The restarted diversity screen collapses these permutations before choosing further maps.
- C42 exact coordinate descent has plateaued: the ±32-code sweep reached 23.20586 mHa, and a ±64/128-code sweep moved 7 vectors without improving it.
- The C43 2,400-step error₂ QAT ended at step 392 best with error₁ 21.2650 mHa and error₂ 21.4863 mHa (lambda_eff 48.91646); no angle words changed, so discrete coordinate polishing followed.
- C41 error₂ QAT completed 1,200 steps after 714.4 s; the best exact point was error₁ 24.1620 mHa/error₂ 26.7223 mHa with lambda_eff 48.69237, so this rank-reduced shape remains infeasible.
- The post-coordinate C43 joint QAT completed 1,200 steps after 720 s; its best exact error₂ was 21.2509 mHa at the saved input checkpoint, and its best joint-merit point was 21.2511 mHa at step 100. It remained infeasible and did not beat the ±32-code coordinate result.
- C43 error₂ QAT with ±0.49-code STE initialization jitter completed 1,200 steps after 717.4 s; the best exact checkpoint was still its input at 21.2145 mHa, and all later logged exact error₂ values were worse.
- A 16-proposal-per-row pairwise angle kick pass accepted 10 row changes but lowered exact error₂ by only 0.000146 mHa (to 21.214395 mHa); a three-angle proposal pass is checking for coordinated moves.
- The bundled onebody.refresh path could not initialize because JAX is absent from the local venv; a direct implementation of its exact polish/random-kick stage succeeded, reducing C43 error₁ to 11.7470 mHa.
- The diversity-collapsed affine follow-up found no additional cache reductions in k4-k14 beyond the already-used k8/k10 choices; k12 identity returned 14 in its 20-second replay, but a 120-second replan proved the four-phase optimum is 13, matching the emitted baseline.
- Eight additional C44 Jacobi sweeps reduced lambda_eff by only 9.6e-8 (to 46.8934745297); this is immaterial and did not justify rebuilding and re-verifying a new candidate.
- Jacobi descent from a separate random Cayley-perturbed C44 point converged after 20 sweeps at Lambda₂=269.8760215 and lambda_eff=46.9458611; it stayed above the verified-gauge basin. The first 256-triple C44 gauge pass found five small rotations (about 0.0007 score gain); the larger 3,200-triple pass found 225 more, and 10 Jacobi sweeps produced the verified gain above. A second 8,000-triple pass found 655 more rotations in factor group 7, lowering the projected score to 303,436,310.52; ten follow-up Jacobi sweeps are active.
- The C43 continuous-residual QAT initialized from the best exact discrete C43 state completed 1,200 steps after 705.2 s; no checkpoint beat the input error₂=21.194927 mHa, and its best exact checkpoint had lambda_eff=49.0944.
- The brot7/C43 L4 QAT from the best C43 refit completed 1,200 steps after 717.6 s; best exact step 1160 had error₁=1.4712151 Ha, error₂=0.3030791 Ha, lambda_eff=70.43766, so this reduced-bit continuation is strongly infeasible.
- Repeating the C43 ±1…32 coordinate sweep for two sweeps improved the exact W-refit point to error₂=21.172049 mHa (error₁=11.575640 mHa, lambda_eff=49.159143); it remains above the 20-mHa gate.
- A C43 ±64/128/256 sweep moved 11 of 1,144 vectors in 415 s, lowering error₂ by only 0.000028 mHa to 21.172021 mHa; error₁=11.573150 mHa and lambda_eff=49.164782, so larger one-coordinate moves are at a plateau and still infeasible.

- The 19:59 lead-note shared-repository read attempt found no local `df-arch` or `df-sparse2` REPORT files; the private read-only clone could not authenticate, and no remote write was attempted. The updated 21:32 lead note is now the coordination source for the relaxed loader and Jacobi work.

- Joint brot7/C44 with angle LR 0.04: unstable across 31 updates, best error_2 0.40132 Ha; stopped.
- Joint brot8/C43 from M-metric rank reduction: 61 updates, no angle words changed, best error_2 0.02179755 and lambda_eff 63.34; infeasible and poor score factor.
- A pending 1,200-step C43 run was on the retired Modal volume when the account switched. Its last visible exact error₂ remained above the gate, and its output could not be downloaded; the fresh-profile GPU slot was reassigned to C42, whose gauge-optimized score projection is more promising.
- Error_2-only brot7/C44 with angle rows frozen: 100 updates, error_2 0.31362 Ha; confirms weight-only refit cannot rescue brot7.
- Brot7/C44 angle LR 0.02 continuation: no exact improvement over the frozen-word checkpoint before code flips raised error_2 above 0.4 Ha; stopped after 40 updates.
- Smooth Cayley/Adam gauge search on public C44 did not improve Lambda2: after 2,400 steps the best was 269.2494558515 versus 269.2487124295 initially. The separate pairwise Jacobi search found the small verified improvement.
- Random Cayley starts on the C43 reduced-rank factorization were worse than the identity-start basin: best Lambda2 values were 281.43, 300.75, and 318.32 versus 274.34 from the identity start.

## Resource log

- Confirmed completed Modal use before the shared spend cap: the fixed-angle lambda QAT `isabe_lambda_refit_v2` ran 1,200 steps on A10 in 781.0 s (0.217 GPU-hours); best exact feasible lambda_eff=46.893851, worse than the verified candidate. A lower-rate Modal run ended with KeyboardInterrupt at step 200 / 133.8 logged seconds and no completion marker.
- The Aref=.02/cap4 1,800-step continuation ran locally on CPU for 5,266.9 elapsed seconds (~1.46 hours), no GPU use; no feasible point. The later Modal launch was rejected before execution due to the shared billing limit (0 GPU-hours).
- GPU hours: prior completed L4 jobs total about 3.67 GPU-hours. `qat_b8_c43_continuous_fullu` completed at 711.0 s (0.198 GPU-hours); best exact step 400 had error₁ 26.0753 mHa, error₂ 21.3788 mHa, Lambda 478.6400, E_gap 4.16473 and lambda_eff 63.0037. `qat_b8_c43_continuous_beststate` completed at 705.2 s (0.196 GPU-hours); its best exact checkpoint did not beat its input error₂=21.1949 mHa. Both are infeasible, and logged completed GPU total is 4.06 hours. `qat_b7_from_c43_refit` completed at 717.6 s (0.1993 GPU-hours) with best exact error₁=1.4712 Ha, error₂=0.30308 Ha, lambda_eff=70.4377; total completed Modal use is about 4.26 GPU-hours. Earlier details for the C40–C43 L4 runs and retired-profile partial jobs remain in the preceding historical resource note.
- Local gauge search: public C44 Jacobi sweep 22 s; C43 gauge runs, random restarts, and invariant checks completed under 2 minutes total. The candidate compiler rebuilt all 15 loaders in 4.6 s; two XOR checks took 6.8 s total; three official checks took 27 s total. The first job submission was rejected on the retired profile before execution.
- Local CPU/RAM: Python 3.13 environment with NumPy/SciPy/kickmix/PyTorch CPU installed under `out/venv`; evaluator probes and model smoke checks completed. Completed runs used about 2 CPU minutes (unstable b7), 4 CPU minutes (b8/C43), and 8 CPU minutes (b7 weight/angle attempts); the C42 ±32-code polish used 662 elapsed seconds and the ±64/128-code pass used 107 seconds with no error₂ improvement.
- Modal CLI installed under `/home/user/work/out/venv`; volume listing succeeded. No credentials or secret files were read or printed.
- Modal submission `qat_smoke` was rejected before execution due to the old profile's shared spend limit. The lead switched to a fresh profile; L4 submissions succeeded. The later account switch removed the old volume paths, so active work was explicitly restarted on the fresh profile.

## Next steps

- DF-qat work is closed by the lead’s 05:27 UTC update and `/home/user/work/STOP`; wait for an explicit helper task before resuming.
- The current best compliant package remains `/home/user/work/out/candidates/relaxed_cache_isabe_quad7_1000/`, cost 303,426,713.7698731, with three official salts and XOR contract PASS.
- Aref=.02/cap4 recovery is negative at 1,800 steps: best exact error₂=20.420936 mHa and error₁=29.743470 mHa. Keep the checkpoint, mask, and prepared coordinate script for possible reuse; it was not run after the closure.


- **Gauge23 verification:** score 303,436,298.3315573; exact metrics error₁=19.9999979980 mHa, error₂=19.9999997802 mHa, E_gap=3.9148987010, lambda_eff=46.8934703371; T=15,154, Q=427. XOR seeds 12345/98765 × 8 trials and official salts dfqat-a/b/c all pass. Package checksums refreshed.

- P15/P16 screen result: 35/38 planned maps, 3 no-incumbent, no lower-cost loader plan; summary at `out/qat/relaxed_affine_screen_p1516/summary.json`. P17/P18 is next.

- Modal L4 job `qat_b8c44_gauge23` (call `fc-01M6WAJQV8400S4S2FM9GPQAN8`) is running 1,200-step joint QAT from gauge23 with continuous-angle initialization, angle LR 0.005 and weight LR 0.0002. GPU runtime and exact result will be logged when it completes.

- **Gauge24 verification:** score 303,436,298.3133792; error₁=19.9999979980 mHa, error₂=19.9999997802 mHa, E_gap=3.9148987010, lambda_eff=46.8934703343; T=15,154, Q=427. XOR seeds 12345/98765 × 8 trials and official salts dfqat-a/b/c all pass. Checksums refreshed.

- **Gauge26 verification:** score 303,436,298.3001962; error₁=19.9999979980 mHa, error₂=19.9999997802 mHa, E_gap=3.9148987010, lambda_eff=46.8934703323; T=15,154, Q=427. XOR seeds 12345/98765 × 8 trials and official salts dfqat-a/b/c all pass. Checksums refreshed.
- Rank-group O(4) screens on groups 0–6 sampled 500 four-column sets each (1,000 starts per group) and found no improving rotations; rank 7 remains the productive subspace.

- P17/P18 screen result: 35/38 planned maps, 3 no-incumbent, zero lower-cost loader plans; summary at `out/qat/relaxed_affine_screen_p1718/summary.json`. P19/P20 completed with no savings; P21/P22 is underway.

- P17/P18 completed 38/38: 35 planned, 3 no-incumbent, zero loader-cost savings. P19/P20 completed 38/38 maps with 35 plans, 3 no-incumbent results, and zero loader-cost savings. P21/P22 completed 38/38 maps with 35 plans, 3 no-incumbents, and no loader-cost savings. P23/P24 has started.
- Full rank-7 O(4) pass covers all 135,751 unique column quadruples. At its first 2,500-set checkpoint it accepted 182 rotations; seed 90873, input gauge26 Jacobi. Checkpoint and running summary are under `out/qat/gauge_c44_quad27_full_partial.*`.
- The 1,200-step C44 joint QAT completed on NVIDIA A10 in 782.4 s (0.2173 GPU-hours). The saved best exact training checkpoint is the unchanged feasible input; angle words did not change. Every optimizer-updated exact checkpoint is infeasible; best seen after update is step 990 at error₁=24.844 mHa, error₂=20.623 mHa, lambda_eff=48.1078. No improvement.

- Negative QAT result: C44/brot8 joint QAT from gauge23 (Modal call `fc-01M6WAJQV8400S4S2FM9GPQAN8`) completed 1,200 steps on NVIDIA A10 in 782.4 s / 0.2173 GPU-hours. Pre-update best-train exact is the unchanged gauge23 input; post-update best exact step 990 remains infeasible at error₁=24.844 mHa/error₂=20.623 mHa, and angle words remain unchanged.

- Modal joint QAT `qat_b8c44_guarded_lowrate` (call `fc-01M6WBKB68Z7HQM3HTN2EJ8SSY`) is running 1,800 steps from gauge26. It uses angle LR 0.0002, weight LR 0.00001, training error targets 19.9 mHa, and gap target 3.9148985 to test stable updates near the exact gate.

- Lower-rate C44 QAT checkpoint: through step 340 / 232.7 s. Several exact checkpoints pass error/gap gates (e.g. step 330, error₁=12.178 mHa, error₂=19.956 mHa), but the best visible feasible lambda_eff is 47.8841, above gauge26’s 46.8935. Continue to completion; gauge optimization may recover some Lambda if the words are useful.

- P19/P20 screen result: 35/38 planned, 3 no-incumbent, no cheaper loader maps; P21/P22 has started.
- The exhaustive O(4) search has reached 20000 of 135,751 rank-7 quadruples and accepted 1021 rotations.
- Lower-rate C44 QAT is at 720/1,800 steps / 474.1 s. Exact feasible checkpoints have reached lambda_eff=47.2806 (error₁=13.521 mHa, error₂=19.964 mHa), still above the 46.8935 baseline; continue.
- Full rank-7 O(4) sweep progress at 20,000/135,751 quadruples: 1,021 accepted; exact Lambda2 on the latest checkpoint is 269.2481229002, down from 269.2481232278 at gauge26.

- Updated full O(4) checkpoint: 22,500/135,751 quadruples, 1,105 accepted, Lambda2=269.2481228746. P21/P22 is at 6/38 plans.

- Latest low-rate QAT log read directly from the running Modal container: step 1430/1800, runtime 924.5 s, feasible error₁=14.328 mHa/error₂=19.960 mHa, lambda_eff=47.1994; still above gauge26.

- Full rank-7 O(4) sweep checkpoint: 27500/135,751, 1262 accepted, Lambda2=269.2481228241.

- Full rank-7 O(4) checkpoint: 30,000/135,751 quadruples, 1,353 accepted, Lambda2=269.2481228037.
- Lower-rate C44 QAT is at step 1,700/1,800, runtime 1,096 s. Exact feasible lambda_eff=47.1867 (error₁=14.830 mHa, error₂=19.960 mHa), still above gauge26.

- Completed guarded C44 QAT: Modal call `fc-01M6WBKB68Z7HQM3HTN2EJ8SSY`, actual NVIDIA A10, 1,800 steps / 1,163.7 s (0.3233 GPU-hours). Best feasible exact checkpoint at step 1800: error₁=15.061 mHa, error₂=19.960 mHa, E_gap=3.96144, lambda_eff=47.18201. Angle words are unchanged; the QAT W/H2_I are not competitive with gauge26.
- Exact 101-point interpolation scan between gauge26 weights and the QAT feasible weights is running; both use the same angle words and loaders.

- P21/P22 screen result: 35/38 plans, 3 no-incumbent, zero lower-cost loaders. P23/P24 is underway.
- Exact 101-point line scan between gauge26 W/H2_I and the final low-rate-QAT W/H2_I found its best feasible point at alpha=0 (gauge26). For alpha 0.01–1.0, lambda_eff increased monotonically from the baseline; all points used the same exact angle words. Result: `out/qat/c44_lowrate_linear_blend_scan.json`.

- Full rank-7 O(4) sweep checkpoint: 37500/135,751 quadruples, 1647 accepted, Lambda2=269.2481227099.
- QAT-gauge negative result so far: 20 all-rank Jacobi sweeps from the C44 low-rate QAT checkpoint reached Lambda2=269.2692016593 and exact lambda_eff=47.1765492 (score projection 305,268,033), worse than the verified gauge26 candidate. A sampled rank-7 O(4) follow-up is active.

- QAT-basis gauge follow-up negative: 20 Jacobi sweeps gave Lambda2=269.2692016593, lambda_eff=47.1765492; 1,500 sampled rank-7 O(4) sets accepted 1,497 and reached Lambda2=269.2688207707, lambda_eff=47.1765172 (score projection 305,267,826). The same angle words/loaders were retained, but this QAT path remains much worse than gauge26.

- Full rank-7 O(4) sweep checkpoint: 40000/135,751 quadruples, 1714 accepted, Lambda2=269.2481226963.
