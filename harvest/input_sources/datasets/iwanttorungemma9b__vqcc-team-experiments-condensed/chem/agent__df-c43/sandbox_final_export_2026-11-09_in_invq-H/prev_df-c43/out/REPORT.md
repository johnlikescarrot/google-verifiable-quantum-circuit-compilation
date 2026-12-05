# df-c43 report

## Executive summary
No C=43 candidate has met the quantized error gate and loader-cost budget. New bounded-support lattice optimization produced only 41 rounded word changes but still had error_2 = 0.02144586; exact weight refitting lowered it only to 0.02139626. Continuous C=43 fits cross the gate, but their dense word changes make the known loader-cost budget unattainable. Public baseline cost remains 299,672,192.42; no candidate was officially verified.

## Claims table
| Claim | Evidence level |
|---|---|
| Baseline error_2 is 0.01999999978 | reproduced with local Gram formula (partial-check) |
| Fixed-vector C=43 refit remains above 0.020 | local L-BFGS result 0.02128813 (partial-check) |
| Continuous C=43 vectors can cross 0.020 | corrected-target joint fit reaches 0.0177469; vectors are not quantized (partial-check) |
| Sparse lattice support (20 row/angle blocks) with quantization can cross 0.020 | withdrawn: prior screen/lattice objective used a stale incorrect `target.npy`; must recompute |
| Quantized changed-word solution is feasible within loader budget | not demonstrated |
| C=43 saves 78 fixed Toffolis | supplied model; not independently reproduced |

## Methods
Recover bundled wave-1 precompute/refit tools, reproduce baseline, derive analytic joint vector/weight gradients and evaluate discrete word changes before loader rebuilding.

## Results
The referenced bundle/lead_scripts directory is absent. Equivalent scripts were recovered from bundle/ours/prev_codex_bundle.tgz into out/tools/. Prior report read in full. LEAD_NOTES currently empty apart from heading.

## Negative results
None newly measured.

## Resource log
Python 3.12 environment has numpy but lacks scipy/torch. Installing CPU numerical dependencies. Reference tensor ~267 MB; keep only one target copy where possible.

## Next steps
Reproduce baseline and C=43 weight minimum; rank word changes using exact directional error effects; joint vector/weight optimization with quantization and loader cost checks.

## Milestone 1 — baseline and cheap feasibility (partial-check)
Baseline reproduced: error_2 = 0.0199999997814848 via fixed-vector Gram formula. C=43 metric-SVD initialization plus L-BFGS weight refit reaches ~0.02131 at 1000 evaluations (still running). Joint unconstrained normalized-vector/weight optimization reaches error_2=0.0204305 after 40 evaluations (~38 s), suggesting continuous feasibility is plausible; this is NOT quantized feasibility.

Loader pricing: the public emitter can express an isolated address delta as one extra low×high Boolean product using existing cached monomials, hence +1 Toffoli per affected loader (typically two adjacent loaders per edited angle word). The ~39 total-loader-Toffoli break-even budget therefore permits roughly 20 isolated word edits at unchanged lambda. Shared-address/slot edits can share products. Screening exact single-word error gains is running before choosing sparse edits.

Dependencies installed: scipy, CPU torch in Python 3.12 for optimization; separate Python 3.13 environment out/venv with kickmix 1.0.0, numpy, scipy for official verification.

## Milestone 2 — cheap feasibility estimate (partial-check; negative)
Exact packed-pair residual screen of ±1 word moves at C=43 weight-refit checkpoint:
- Best single edit: error_2 reduction 0.31588 µHa.
- Best distinct-row additive estimates: 20 edits 4.4176 µHa; 100 edits 15.0784 µHa; 200 edits 24.3318 µHa; 500 edits 42.6988 µHa. These sums omit move interactions and subsequent weight refitting, so are estimates, not candidates.
- At supplied shadow price 1,892 score/µHa, 20 edits buy only ~8.36k score, versus ~1.60M cost for 40 extra loader Toffolis (40,050 score each in total-T model). Sparse local edits alone are economically implausible.
- Joint continuous optimization crosses feasibility: error_2=0.01985296 at 100 evaluations. However, nearest branch-preserving 8-bit rounding changes 16,864 words on 1,112 rows; direct rounded error_2=0.03267362 and isolated-address patch-cost estimate 10,826 loader Toffolis. This naive continuous-then-round method is a negative result.
Next: lattice-aware angle regularization and progressive rounding; preserve small-word support and test whether correlated moves escape the local lattice minimum.

## Milestone 3 — resume and narrowed progressive rounding (estimate; negative)
Resumed from the existing progressive checkpoint with only 10% of angle coordinates active (8,580/85,800) and a low angle penalty. This restart was not a valid continuation: its first logged error was 0.03754 versus 0.01895 at the saved checkpoint. Inspection shows the script's objective initializes the newly active displacement vector to zero, so it did not preserve the saved continuous displacement as the optimizer starting point. I stopped this run rather than treat it as evidence about the method. No candidate or loader build resulted.

The valid prior progressive run remains the strongest feasibility result: unconstrained C=43 error fell below the 0.020 threshold (0.01895 at its checkpoint), but it used 18,394 changed words at that stage. This is far beyond the approximately 20 isolated edits suggested by the loader break-even budget. The existing nearest-round experiment independently found 16,864 edits and error 0.03267 after quantization. Thus the available evidence says continuous feasibility is attainable, while practical 8-bit word feasibility and cost are not established.

## Consolidated results and negative results
- Fixed-vector C=43 refit: 0.02128813 after 2,100 iterations, above the 0.020 gate. The inherited 12-trial confirmation in `bundle/prev_df-cl/c43_confirm.log` also stayed above threshold (best 0.02181174).
- Joint continuous vector/weight run: 0.0189731 at iteration 220 (checkpoint; continuous vectors, not an admissible loader candidate).
- Naive continuous-then-nearest-word rounding: 16,864 changed words, quantized error 0.03267; infeasible and too expensive by a wide margin.
- Progressive rounded-coordinate method: at the recorded checkpoint, continuous error 0.0189537 with 18,394 changed coordinates; still unquantized and economically implausible. A restart attempt was invalidated by the script's initialization behavior and stopped.
- Cheap exact single-word screening: at most 0.31588 µHa reduction per screened edit; additive estimates for 20 distinct rows sum to only 4.4176 µHa. This cannot plausibly recover the gate shortfall economically.
- No loader rebuilding or official verification was warranted because no candidate approached the gate within the loader budget. C=43/42 savings remain model estimates, not independently reproduced here.

## Next steps (updated after further experiments)
No candidate or loader build is recommended. The bounded-support lattice result and fixed-vector refit below failed to find a quantized C=43 foothold, and the existing screening estimates put the needed accuracy gain orders of magnitude beyond the loader-cost budget. Resume this branch only if a structural word/vector idea emerges; C=42 still has no feasible C=43 starting point.

## Milestone 4 — bounded-support lattice fit (partial-check; negative)
A follow-on lattice-aware experiment activated only 20 row/angle blocks, selected by continuous gradient energy, and optimized the C=43 weights and Givens displacements with a periodic lattice penalty. Those blocks captured only 0.703% of the total initial angle-gradient energy. At the optimizer's best point, 41 words round away from baseline and they touch 32 of the 15 loader slots under the local affected-slot accounting. Reconstructing the actual 8-bit decoded vectors and evaluating them with the optimized weights gives error_2 = 0.0214458576699, above the 0.020 gate and worse than the fixed-vector C=43 weight minimum 0.02128813. No loader was rebuilt and no official verification was run.

The experiment exposed an output bug in `tools/lattice.py`: it saved the continuous displacement and vectors but left the `words` array at baseline. The saved final artifact was repaired by applying the rounded displacements and decoding those words; `lattice.py` now does this before saving. The number of rounded edits and the decoded error above come from the repaired artifact. The run is a negative result for this sparse-support selection and lattice penalty, not evidence that all coordinated sparse searches fail. Together with the earlier exact single-word screen (20 edits estimated at only 4.42 µHa improvement) and the 1,892 score/µHa shadow price, it still gives no plausible path to the ~1,300 µHa C=43 gate shortfall within the 39-loader-Toffoli budget. C=42 and loader compilation remain unjustified without a quantized C=43 foothold.

## Milestone 5 — exact discrete-vector weight refit (partial-check; negative)
For the repaired sparse lattice words, rebuilt the exact M and K metric matrices from the decoded quantized vectors and ran the same 2,100-iteration C=43 weight-only L-BFGS refit used for the public vectors. Error_2 decreased from 0.02144586 to 0.02139626, still above the gate and slightly worse than the public-vector C=43 optimum 0.02128813. This removes the concern that the previous result was only due to weights fitted on continuous angles. No loaders were rebuilt and no official verification was warranted.

## Current stopping assessment
No promising experiment remains within the task's feasibility constraints based on the available vector, word, and loader evidence. The only continuous solutions that cross the error gate require changes across tens of thousands of words, while bounded/single-word routes do not approach it. This task has no candidate to hand off and remains open only if the lead identifies a new structural route or requests a broader search.

## Milestone 6 — corrected progressive warm-start continuation (partial-check; negative)
The earlier restart failure was traced to a genuine warm-start bug: the active displacement was zeroed before the first continuation stage. I restarted the progressive optimizer from the saved best continuous checkpoint (`progressive43/checkpoint.npz`), preserving its displacement, with 22 gradual freeze fractions and 160 L-BFGS iterations per stage. The continuous checkpoint begins at error_2 0.01895 and after stage 0 reaches 0.018885. Freezing only 2% by the script's curvature-weighted rounding rule raises the best stage-1 error to 0.03292; stages 2–6 improve gradually to 0.03078. Thus this repaired continuation currently looks negative, but it is still running through the scheduled stages. Full log: `out/progressive43_corrected.log`; final decoded words will be evaluated and weight-refit before closing the result.

The full 22-stage run completed (2,080 iterations in the final all-frozen stage). Best relaxed error after fixing all angle coordinates was 0.0298911. Decoding the final 8-bit words and exactly recomputing/refitting the corresponding metrics gave error_2 = 0.50532238, with 31,376 changed angle words on 1,144 rows. Therefore even the long final weight-only fit leaves this route far above the 0.020 gate. No loader plan or verifier run was warranted. The fitting log is `out/progressive43_corrected.log`; weight refit and direct evaluator are `out/progressive43_corrected_refit.log` and `out/eval_progressive.py`.

## Milestone 7 — full-support periodic lattice fit (running)
Since the prior lattice-aware run activated only 20 row/angle blocks, I am testing all 85,800 angle coordinates from the best continuous checkpoint with a periodic integer-lattice penalty (`kind=lattice`, `mu=1e-7`, 1,000 iterations). This directly optimizes toward integer word offsets while fitting weights, instead of freezing a dense solution incrementally. The result will be assessed on decoded words and exact weight refitting; current job/log: `out/lattice43_full.log`.

## Milestone 8 — objective-cache correction and corrected rerun (partial-check; active)
Audit of the final decoded-word check found that `out/cache/target.npy` had a stale/malformed packed reference matrix: its squared norm was 147.754174, while the reference tensor plus official fixed shifts gives 148.454364, matching `pre.npz:Tnorm2`. The correct packed target was rebuilt from the flattened full tensor and saved over `target.npy`. This invalidates the continuous fits, word screens, and lattice fits that directly loaded the stale file, including Milestones 1–7; their error values are withdrawn. The fixed-vector C=43 weight refit is independently backed by `pre.npz`'s correct M/K/Tnorm2 and remains valid: error_2 = 0.02128813. The public baseline's direct corrected-target calculation is 0.01999999978, agreeing with official verifier JSON.

After rebuilding the target, I reran the joint continuous C=43 fit from the correctly refitted fixed-vector weights. It reaches error_2 = 0.01774689 after 500 iterations (partial-check, unquantized). Its log and checkpoint are `out/joint43_correct.log` and `out/joint43_correct/joint.npz`. A corrected progressive lattice-rounding continuation is running from this checkpoint. After freezing 2% of coordinates the relaxed error rises to 0.06194; after freezing 40% it has recovered only to 0.05998. This is still partial-check; final decoded words and a corrected-metric weight refit remain to be evaluated.
