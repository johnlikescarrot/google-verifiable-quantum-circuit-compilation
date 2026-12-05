CANDIDATE READY: /home/user/work/out/candidates/relaxed_affine_jacobi148_k0_k2_k8_k10 cost 303436323.83338577 (xor_contract PASS)

# df-sparse2: DFTHCSOS compliant loader co-design

## Executive summary
The best candidate at `/home/user/work/out/candidates/relaxed_affine_jacobi148_k0_k2_k8_k10` passes the arbitrary-payload XOR contract at two seeds and the official verifier at three salts, with cost **303,436,323.8334** (`T=15,154`, `Q=427`, `lambda_eff=46.8934742782`). It combines the relaxed sequence planner on all 15 loaders, reversible affine address conjugates on loaders 2, 8, and 10, and the 148-sweep Jacobi gauge refit on `W`/`H2_I`. The Jacobi transform leaves angle words unchanged and improves the verified score by 292.76 over the previous compliant candidate. Earlier angle-sparsity, basis reduction, tree re-encoding, and address-TV refits remain cost-negative or infeasible. Slow QAT found quantized feasible tables that pass the verifier and XOR contract but score 350.408M–356.788M. The best-priced one (TV=.001, step 400) uses 5,338 Toffolis/pass, versus 4,246 for the current best family. An affine-conjugated emission of the step-1,100 QAT table did not complete: the exact sequence planner returned no plan for loader 8 within 60 seconds, and the first eight completed loaders cost 2,795 Toffolis versus 2,250 for those loaders in the best family. Across all 36 error-feasible QAT checkpoints there are 19 unique word tables; all have higher flat ANF than baseline. A global two-code angle lattice was also tested: even-byte snapping plus a 5,000-step A100 QAT stayed at `error_2=360.412 mHa`, raised the exact ANF count to 614,726, and the direct compliant emitter cost 18,300 Toffolis/pass. Selective even-grid QAT recovered a single-edge table to error_1=18.141 mHa and error_2=20.721 mHa at step 700; Adam weight-only compensation still misses at 21.310/20.867 mHa; fixed-angle L-BFGS improves the two-body residual to 20.628 mHa but remains above the gate. B=129 refits from two pruning starts plateaued at .169/.190 Ha error_2. B=142 joint and separated-variable refits remain above the gate, with the best at 42.8 mHa from weight-only updates; a lower-rate joint continuation reached 41.0 mHa briefly. The 50,000-step fixed-angle B=142 continuation reduced error_2 from 41.0 to 34.4 mHa but remained infeasible. Exact leave-one-out deletion screening found a somewhat better B=142 start at 51.7 mHa versus 54.9 mHa; it is still far outside the gate. Direct inactive-gauge mixed-ANF emission costs 18,300 Toffolis/pass. The follow-up 40-output planner did not complete a loader after 11 minutes. Alternate address splits q=5/6 have higher per-output rank than q=4; q=3 has a small unphased estimate and requires more than the 77-qubit workspace; all-loader unphased planning sums to 4,177 but is not implementable in the angle cap. q=7 lowers the per-output rank but its grouped feature search has not produced a workspace-feasible decomposition, and its independent low factors are dense. Odd-byte single-edge snapping also fails the accuracy gate. The low-pair affine-map search did not find a 12-compute schedule on loaders 3, 12, or 13 (some MILPs timed out, so this is not a proof of infeasibility).

The continued exact loader search found no improvement from five-phase warm starts on the remaining 13/14-compute loaders; some MILPs timed out and are not proofs of optimality. The paired AREF .01 loader-9/10 completion has now been emitted and priced compliantly: it adds 150 Toffolis/pass and misses both word-error gates before refit. A lower-memory NumPy fixed-angle refit plus one-body refresh clears both word-error gates (`6.20/19.998 mHa`) but raises `lambda_eff` to 46.9076; its refreshed all-loader table was not re-priced, so it is not a candidate.

The final AREF .005 table screen also found no useful direct completion: loaders 3–14 with larger masks still miss at least one word-error limit; loaders 0–2 pass only with 0.035–0.070% free two-body bits and at most 0.21% fewer full 11-bit zero-padded ANF terms.

The retained weight-refitted table raises the exact zero-padded ANF screen by 36,518 terms (+6.31%) across all loaders; loaders 4–14 rise by roughly 8.0–9.9%. This makes full re-emission of its refreshed word table an unfavorable next step.

The final amplitude-mask, tree, and output-basis follow-ups are also negative. The 331-tree screen found no alternative within the two-body error gate; the loader-9 linear output-basis map lowers ANF by 7.37% but its exact 40-bit plan requires 265 products versus 195 in the accepted loader. The lead's latest note closes DF after the don't-care compilers missed the 8% reduction gate. The verified relaxed-affine/Jacobi candidate remains best.

## Claims table
| Claim | Evidence level | Evidence |
|---|---|---|
| Full-byte exact-inactive anneal lowers raw ANF by 2.28% with exact vector preservation | Exact screen | 565,790 vs 579,008; decoded vectors exactly equal |
| Earlier exact-inactive candidate's replan lowers loader-4 product count | False | 234 products vs 195 in the public plan; 40-bit exact checker passes |
| Affine-coordinate candidate passes XOR contract and official verification | Official verify | 303,476,663.6589; retained as prior verified candidate |
| Relaxed-planner + affine candidate passes XOR contract and official verification | Official verify | 303,436,616.5932; two contract seeds; three official salts |
| Relaxed affine loaders plus Jacobi148 gauge passes all acceptance gates | Official verify + XOR contract | 303,436,323.8334; three salts; two seeds × 8 trials |
| Global even-byte angle codebook yields an accuracy-feasible cheaper loader family | False | After 5,000 A100 steps, refreshed errors are 32.076/360.412 mHa; direct compliant emission costs 18,300 Toffolis/pass |
| Paired AREF .01 completion lowers compliant loader cost | Exact compliant emission + XOR contract | False: loaders 9/10 add 150 Toffolis/pass (349+356 vs 278+277); pre-refit word errors are 20.0476/20.0034 mHa |
| Fixed-angle refit of paired completion can clear word-error gates | Official `evaluate_words` routine; no circuit verification | True for this table: error_1=6.2018 mHa, error_2=19.9980 mHa; lambda_eff rises to 46.9076 and all-loader price is unknown |
| Five-/six-phase warm starts lower any tested loader's z-cache compute count | Bounded exact MILP | No improvement found; P5 proved 13 optimal for loaders 2/8/10, other cases timed out at incumbent counts |
| Sampled nonlinear four-bit address maps reduce product support | Exact truth-table support screen | False in tested set: all 12 single-Toffoli maps and 1,024 sampled affine+Toffoli maps increased support |
| Accepted candidate files still match their hash manifest | SHA256 verification | True: every entry in candidate `SHA256SUMS` returned OK |
| AREF .005 yields an accurate, meaningful-size amplitude mask | Exact table metric/full 11-bit ANF screen | False: loaders 3–14 with meaningful masks miss a word-error limit; loaders 0–2 have <0.1% free bits and <0.21% ANF gains |
| Weight-refitted paired table is a promising all-loader ANF screen | Full 11-bit zero-padded ANF transform | False: +36,518 terms (+6.31%); loaders 4–14 each increase 8.0–9.9% |
| Loader-9 output-basis ANF decrease yields a cheaper exact loader | Completed 40-bit product plan + exact truth-table checker | False for this planner: ANF 37,600→34,830, but its 265 products exceed the accepted loader's 195 |
| Amplitude don’t-care completion creates mixed-tensor rank savings on loader 9/10 | Bounded GF(2) rank-deficiency solve | False in tested groups: no solved group; each loader rank sum remains 380 |
| Alternate rooted tree improves the feasible quantized table | 331-tree screen with official `evaluate_words` | False: baseline remains best at 19.99999978 mHa; all screened alternatives miss the gate |
| Current accepted candidate artifacts still match their verification evidence | SHA256 manifest + saved verifier/XOR JSONs | True: all manifest entries OK; 3 official PASS records and 2 XOR seeds × 8 trials PASS |

## Methods
- First review the earlier DF co-design negatives, exact loader planner/checker, compliant emitter, XOR contract checker, and official verifier.
- Calibrate exact 11-address-bit GF(2) ANF monomial counts against the public words, treating padding addresses as don't-cares.
- Enumerate every invertible affine remapping on the four low address bits; run exact compliant phase planning and emit promising maps.
- Allow retained z-cache values to outlive their compute-time factors, requiring an exact factorization only at compute, erase, and final cleanup.
- Warm-start exact 5- and 6-phase z-cache MILPs from saved schedules, and screen direct nonlinear four-bit address maps before emission.
- For amplitude-mask completions, run the exact compliant emitter and XOR contract, then try a fixed-angle NumPy `(w, W)` refit with refreshed one-body rows.
- Screened a tighter AREF .005 threshold; no mask with a meaningful free-bit fraction passed unchanged word metrics.
- Screened linear output bases and mixed-tensor rank reductions on amplitude-mask completions; only the basis ANF proxy improved, while the exact product plan was larger.
- Screened 331 alternate rooted trees at 8-bit quantization; none passed the two-body accuracy gate.
- Continue factorization and quantization-aware searches; every candidate must pass the XOR contract (two seeds x eight trials minimum) and official verifier at three salts.

## Results
The compliant affine loaders lower cost to 4,246 Toffolis/pass: 4,247 for the earlier affine candidate, then one further Toffoli saved on loader 0 by the relaxed compute/erase planner. Stacking the Jacobi148 gauge refit reduces `lambda_eff` to 46.8934742782 without changing the word table or any KMB, bringing the verified score to 303,436,323.8334. The combined candidate passes the XOR contract on seeds 7171 and 8989 (eight trials each) and official verification at `lead-dfj-1`, `relaxed-jacobi-2`, and `relaxed-jacobi-3`. The exact-inactive word candidate still has no loader-cost reduction: saved controls pass only loader 0 and loader 11 replans at 265 products vs 196 public.

The new paired AREF .01 diagnostic emits loaders 9 and 10 at 349 and 356 Toffolis, respectively, versus the verified base's 278 and 277, for a +150/pass change. Its 15 pre-refit loaders pass arbitrary-payload XOR tests (8 trials at each of seeds 7171 and 8989); the paired table itself misses `error_1` and `error_2` narrowly. The NumPy refit output passes the official word-metric routine at 6.202/19.998 mHa and `E_gap=3.916907`, but has `lambda_eff=46.907603` and changes the one-body rows, invalidating the pre-refit KMBs for that output. We therefore do not report an official circuit pass or total loader price for the refitted table.

At AREF .005, the all-loader zero-completion screen passes unchanged word gates only on loaders 0–2, with free fractions 0.035%, 0.070%, and 0.052%; their full 11-bit ANF changes are −0.20%, +0.01%, and −0.18%. Every loader from 3 through 14 misses at least one 20 mHa gate. The useful mask sizes remain too small to meet the lead's loader-reduction gate.

For the retained pair-table weight refit, the exact zero-padded 11-bit ANF total increases from 579,012 to 615,530. Loaders 0 and 3 fall by 120 and 276 terms; loaders 4 through 14 each increase by 3,028–3,732 terms. This is a screen only, but it removes a useful reason to spend the time on 15 new exact product plans and emissions.

The final loader-9 output-basis follow-up demonstrates that the 7.37% ANF drop is a poor cost proxy for this table: the complete exact plan has 265 products, passes the 40-bit checker, and exceeds the accepted decomposition's 195 products by 70. The amplitude-mask rank-deficiency solve did not lower the mixed-tensor rank. A 331-tree re-encoding screen did not find a quantized word table meeting the baseline two-body error. No new circuit was emitted from these screens because each exact or metric gate was already negative.

## Negative results
See milestone sections below: tree sweeps, optimizer/refit screens, pruning, address permutation, candidate replanning failures, extended z-cache phase searches, and the priced amplitude-mask diagnostic are recorded there.

## Resource log
| Activity | Compute | Elapsed | Notes |
|---|---|---|---|
| Repository and briefing review | None | <1 minute | Initial setup |
| Continued phase-count MILPs | CPU | ~17 minutes | P5 warm starts on six 14-compute and six 13-compute loaders; P6 retries on loaders 3, 12, 13; no lower incumbent |
| Nonlinear four-bit address screens | CPU | <2 minutes | All 12 single-Toffoli maps and 1,024 affine+Toffoli samples; no support improvement |
| Paired AREF .01 exact emission and XOR contract | CPU | ~1 minute | Loader 9/10 emit and self-check; two contract seeds × 8 trials across all 15 pre-refit loaders |
| Fixed-angle NumPy refit and one-body refresh | CPU | ~3 minutes per retained run | Feasible word metrics; not a circuit candidate; JAX decoder shim avoids unused trainer import |
| Accepted candidate SHA256 check | CPU | <1 second | All listed files verified |
| AREF .005 all-loader table-only screen | CPU | 9.8 s | Exact word metrics and zero-padded ANF; no meaningful direct completion |
| Refitted all-loader exact ANF screen | CPU | <1 s | Full 11-bit transform across 15 deltas; total +36,518 terms, about +6.31% |
| 331 rooted-tree quantization screen | CPU | 266.8 s | Baseline is best at 19.99999978 mHa; tree candidates increase error substantially |
| Output-basis exact 40-bit replan, loader 9 | CPU | 938.4 s | 265 exact products vs accepted 195; full-table checker passes |
| Amplitude-mask mixed-tensor rank screen | CPU | <1 min | No group solved in bounded trials; rank sums stayed 380 for loaders 9 and 10 |
| Candidate manifest and stored verification evidence recheck | CPU | <1 s | All SHA256 entries OK; 3 saved official PASS JSONs, 2 saved XOR-contract PASS JSONs |

## Next steps
1. Keep `/home/user/work/out/candidates/relaxed_affine_jacobi148_k0_k2_k8_k10` as the current fully verified candidate and retain the earlier relaxed-affine archive as a fallback.
2. Do not promote the AREF .01 result: its pre-refit pair costs +150 Toffolis/pass, while its word-refitted output lacks fresh compliant KMBs and a total loader price.
3. DF is closed per the latest lead note. If reopened, require a genuinely new exact product synthesis or compiler method; the tested phase caches, nonlinear address maps, amplitude masks, tree re-encodings, and output-basis plan have not beaten the accepted loader price.

### Milestone 1 — baseline ANF screen and gauge/tree probes (2026-11-07 UTC)

- Baseline public angle tables have 579,012 total 11-bit ANF monomials across 15 delta loaders using a reproducible zero extension for addresses 1220..2047. The four ordinary loaders are about 40.8k terms each; loaders 4..14 are about 37.2–38.0k. Each individual bit is dense (roughly 1,000 terms), so the flat-address count is a coarse signal. Padding values are free to choose; these counts describe one exact extension, not a proven minimum over all extensions.
- Applying the existing per-row signed-angle gauge changes 19,164 of 91,500 words, reduces distinct values from 256 to 128 and raises exact zero entries from 2,568 to 3,152, while preserving all official metrics to floating precision (`error_1=19.999997998 mHa`, `error_2=19.999999780 mHa`, `lambda_eff=46.8935195217`). Its zero-filled ANF total is 579,008, effectively unchanged. A first legacy product-planner probe is still running; its first 7-output block needed 81 products after the 1,000-step search, already above the ~44-product scale of the current compliant decomposition. Treat this as an unfavorable partial result until a complete plan is obtained.
- Re-encoding the current two-body vectors on natural star/path trees (then refreshing one-body rows by local word polish) failed badly at 8 bits: `error_2` was about 351–352 mHa. A natural-order log-depth re-encoding passed at `error_1=14.90 mHa`, `error_2=20.00 mHa`, but its ANF total rose to 612,814 (+5.8%) and `lambda_eff` did not improve. This rejects the obvious tree variants; the structured-tree scan continues.

## Claims table (updated)
| Claim | Evidence level | Evidence |
|---|---|---|
| Public words reproduce `error_1=19.999997998 mHa`, `error_2=19.999999780 mHa`, `lambda_eff=46.8935195217` | Partial-check | Unmodified `evaluate_words` on public submission arrays |
| Zero-filled 11-bit ANF screen totals 579,012 terms for public delta tables | Exact screen | Moebius transform of all 40 output bits per loader; addresses 1220..2047 fixed to zero |
| Signed-angle gauge preserves the official factorization metrics exactly | Partial-check | Per-row gauge transform + `evaluate_words`; not yet circuit-priced |
| Natural star/path tree re-encodings are infeasible at the existing 8-bit weights | Partial-check | `evaluate_words` gives error_2 ≈ 0.351–0.352 Ha |

## Negative results (updated)
- First tree changes tested so far either violate error_2 by ~17× or increase the flat ANF count by 5.8%; no cost improvement is claimed.
- Canonical signed gauge does not reduce the zero-filled flat ANF count (579,012 → 579,008); the initial product-planner probe is expensive and incomplete.

### Milestone 2 — tree sweep complete; GPU refit prepared

- Screened 19 tree constructions total: the supplied tree plus natural star/path/log trees, activity-ordered versions, six random relabelings, and three random-parent trees. Only the original and natural-order log-depth tree passed the current 20 mHa gates. The log-depth re-encoding gave `error_1=14.90 mHa`, `error_2=20.00 mHa`, unchanged `lambda_eff`, and 612,814 ANF terms versus 579,012 for the supplied words. The other 17 trees had `error_2` from 166 to 415 mHa. Angle zero counts alone were a poor screen: star trees created many zeros but failed accuracy.
- Pair-space target formula used for the planned refit was checked against the official NumPy scorer on the signed-gauge baseline: both return `error_2=0.0199999997802213` Ha (difference < 7e-18).
- Prepared a JAX joint refit at [sparse_refit.py](/home/user/work/out/gpu_refit_code/sparse_refit.py), including angle L1 regularization, `error_2` and `E_gap` penalties, and 200-step checkpoints. Modal accepted the upload but rejected the run before execution with `workspace billing cycle spend limit reached`; GPU runtime is 0 hours. No candidate output was produced. The code remains ready if the lead's runner budget becomes available.

## Claims table (updated)
| Claim | Evidence level | Evidence |
|---|---|---|
| Supplied tree and log-depth re-encoding are the only feasible options among 17 tested tree orders | Partial-check | Official `evaluate_words` metrics; no circuits emitted for these screens |
| Pair-space `error_2` objective exactly matches the official scorer on the baseline | Partial-check | NumPy pair contraction vs `evaluate_words`, absolute difference < 7e-18 Ha |
| GPU sparse refit ran | False | Modal spawn rejected at the shared spend limit; 0 GPU-hours |

## Negative results (updated)
- Of 18 alternate tree constructions screened, 17 violated an accuracy limit; the sole feasible one had 5.8% more ANF terms and no lambda gain.
- The canonical signed-gauge product-planner run was stopped after its first 7-output block cost 81 products in the heuristic plan (the public compliant family is around 44 products per such block). It did not emit a full decomposition, so this is an unfavorable heuristic result rather than a verified cost.

## Resource log (updated)
| Activity | GPU | Elapsed | Notes |
|---|---|---|---|
| Repository and briefing review | None | <1 minute | Initial setup |
| Exact ANF, tree, and pair-space screens | None | ~15 minutes | Local 2-vCPU host |
| Sparse refit submission | 0 hours | <1 minute | Spawn rejected before execution by Modal shared spend limit |

### Milestone 3 — ANF calibration and CPU optimizer fallback

- Against cap8s_v3's 4,250 compliant ANGLE Toffolis/pass, the zero-filled ANF screen has Pearson correlation 0.990 across 15 loaders, but this is dominated by the 4 plain loaders versus 11 coded loaders. Within loaders 0–3 the correlation is −0.92; within 4–14 it is +0.72. Across five simple padding extensions the total varies from 578,488 to 586,466 terms (zero fill: 579,012); the useful stable signal is mostly the loader family split, not fine ranking.
- The 1-step JAX Adam smoke reproduced baseline `error_2` within 1e-16, confirming the pair-space objective, but its first unconstrained Adam step moved to `error_2=63.38 mHa`, `E_gap=7.93 Ha`, and `lambda_eff=66.83`; it is not a usable update rule at the submitted rates.
- An Optax L-BFGS CPU attempt did not complete its JIT compilation within 15 minutes and reached about 1.8 GiB RSS, so it was terminated to protect the small host. GPU access remains unavailable at the shared billing limit. I am replacing the unconstrained step with a backtracked projected gradient update.

## Claims table (updated)
| Claim | Evidence level | Evidence |
|---|---|---|
| Flat-address ANF counts correlate strongly with compliant per-loader cost only across the plain/coded split | Calibrated screen | Pearson 0.990 all 15; −0.916 on k=0..3; +0.718 on k=4..14 |
| Pair-space objective reproduces public `error_2` | Partial-check | Difference < 7e-18 Ha |
| Current Adam and L-BFGS CPU attempts produced a refit | False | Adam's first step broke accuracy; L-BFGS compilation was terminated before an update |

## Negative results (updated)
- An unconstrained Adam step at `lr_angle=3e-4`, `lr_weight=2e-5` increased error_2 from 20.00 to 63.38 mHa; this learning-rate setup is discarded.
- JIT compilation of the Optax L-BFGS step exceeded the local memory/time envelope (15 min, ~1.8 GiB RSS); no L-BFGS update was produced.

## Resource log (updated)
| Activity | GPU | Elapsed | Notes |
|---|---|---|---|
| Modal sparse-refit submission | 0 hours | <1 minute | Rejected before execution at shared spend limit |
| CPU JAX/Optax setup and smoke | None | ~20 minutes | Pair-space objective matched verifier; Adam invalid step, L-BFGS compile terminated |

### Milestone 4 — constrained CPU screens and padding completion (2026-11-07 UTC)

- A SciPy L-BFGS wrapper around the JAX objective compiled and ran, but the 4-iteration smoke aborted after one accepted iteration and 32 function evaluations (`ABNORMAL` line-search status). The checkpoint reached `error_2=19.9825 mHa`, `E_gap=3.93192 Ha`, and `lambda_eff=46.9953`, so it is inside the current metric limits but has a worse lambda factor and no quantized submission, loader plan, or verifier result. This is not a candidate.
- The backtracked projected-gradient screen also stalled: after about ten trials on the 250-step run, it needed the maximum 16 backtracks, changed `error_2` only by about 0.0009 mHa, and changed the angle L1 norm negligibly. I stopped it rather than spend more CPU on the same step geometry.
- New exact padding completion search: for each of the 600 loader output bits, split the 11-bit truth table at the top address bit, hold the 1,024 fully valid low-half values and 196 valid upper-half values fixed, then steepest-descent the 828 padding values. The exact zero-padded screen is 579,012 terms; the best of five deterministic starts is 524,573 terms (−9.4%). The selected extension leaves all 1,220 valid delta rows and all 15 angle-word tables unchanged. This is a screen-only padding result: it cannot establish lower compliant cost without a planner that consumes the same completion, and it does not meet the task's changed-word requirement.
- Address permutation screens produced no gain. In 4,000 annealed allowed swaps (one-body row swaps, within-group basis swaps, and complete-group exchanges), the best count remained 579,012. Twenty random independent row shuffles scored 613,218–615,598 terms. The baseline row ordering is already a strong local minimum for this flat ANF objective; broader search remains possible, but simple random relabeling is unfavorable.

## Claims table (updated)
| Claim | Evidence level | Evidence |
|---|---|---|
| A padding-only completion can reduce the flat 11-bit ANF count by 9.4% without changing valid words | Exact screen | 524,573 versus 579,012 terms; all 1,220 valid rows asserted identical |
| The tested 4,000-step allowed-swap run improves flat ANF cost | Negative result | Best remained at 579,012; random full shuffles were 5.9–6.3% worse |
| The CPU refit produced a candidate | False | SciPy aborted after one step; no quantization, compliant decomposition, XOR contract, or official-salt checks |

## Negative results (updated)
- The current JAX objective has not yielded useful angle sparsity on the CPU host: Adam's initial step is unstable, projected gradient stalls, and SciPy L-BFGS-B aborted its line search after one step with worse `lambda_eff`.
- Padding optimization alone changes only don't-care truth-table completion; it leaves the scored valid word table untouched. Do not treat its ANF reduction as an end-to-end cost reduction.
- The first 4,000-step constrained address-permutation anneal and 20 random within-role permutations did not beat the public flat-ANF score.

## Resource log (updated)
| Activity | GPU | Elapsed | Notes |
|---|---|---|---|
| SciPy L-BFGS CPU smoke | None | ~13 seconds after JAX compile | One checkpoint, then abnormal line-search termination |
| Backtracked projected-gradient screen | None | several minutes | Minimal movement; stopped at max backtracking |
| Padding completion / address permutation screens | None | <1 minute compute | Five starts; 4,000 anneal steps; no GPU hours |

## Next steps
1. Try a smaller-step Adam refit on CPU with periodic checkpoints, then quantize and rescore before retaining it.
2. Screen basis pruning/deletion and one-body refresh, since row reordering alone is locally unfavorable.
3. Run any candidate through the exact product planner, df-xor-a compliant emitter, XOR contract (two seeds, eight trials each), and official verifier at three salts before claiming cost.

### Milestone 5 — exact inactive-angle freedom and product replanning

- The signed-gauge table has 658 two-body angle entries whose two inputs are both exactly zero at that Givens step. Setting all 658 to zero preserves every decoded vector exactly (`max |delta U|=0`) and leaves all official word metrics unchanged, but raises the flat ANF count from 579,008 to 592,944 (+2.4%). This rejects the all-zero edit set as a raw-ANF optimization.
- Starting from the original public words, the inactive-angle detector found 499 such entries. A 6,000-step zero-only anneal changed 130 words and lowered the exact zero-padded 11-bit count from 579,012 to 576,778 (−0.386%). Official `evaluate_words` confirmed exact vector equality (`max |delta U|=0`) and unchanged metrics.
- A larger codebook anneal allowed each inactive word to map to 0 or 192 when its bit-6/bit-7 parity is 0, and to 64 or 128 when parity is 1. It saved a 186-word edit at step 9,933 with flat ANF 576,420 (−0.447%), zero entries 2,568→2,644, and `max |delta U|=0`; official metrics remain exactly the public values. The 10,000-step run stopped at a post-search assertion that incorrectly required all loader deltas to have duplicate top bits; the raw public representation has genuine 40-bit deltas, so that assertion was removed.
- The exact public product decompositions cover only loader 0 of this 186-word candidate; loaders 1–14 fail `check_products`. No one of the 499 single zero-only edits could be absorbed by the saved plans for both adjacent loaders. A new exact 40-output product planner is now running on loader 1; a first attempt with the legacy 35-output signed-gauge planner returned `check_products=False` and is discarded as inapplicable to the raw 40-bit candidate.
- Smaller-step Adam (`lr_angle=1e-5`, `lr_weight=1e-7`, 100 steps) rose to `error_2=20.20 mHa`, `E_gap=4.1453 Ha`, `lambda_eff=48.2606`, with no new rounded-zero angles. Stronger angle L1 (`alpha=10`, 50 steps) reached `error_2=30.94 mHa`, `lambda_eff=48.7160`, again without any new rounded-zero angles. Both are negative continuous screens.
- Basis-pruning screen deleted each of the eight lowest-weight basis indices across all groups while preserving the offset `W` term. Their unrefitted official `error_2` values were 56.95–86.79 mHa and `error_1` values were 345–599 mHa. These deletions require a substantial joint refit and are not directly usable.

## Claims table (updated)
| Claim | Evidence level | Evidence |
|---|---|---|
| Public raw words have at least 499 nonzero Givens words acting on two zero components | Exact screen | Forward decode sweep over all 1,220 rows and 75 edges |
| Selected inactive-angle codebook edits preserve decoded vectors exactly | Exact check | 186 changed words; maximum decoded-vector delta 0; official metrics unchanged |
| Selected inactive-angle codebook edits lower raw ANF by 0.447% | Exact screen | 576,420 vs 579,012 terms, zero padding over 11 address bits |
| Selected inactive-angle candidate has lower compliant loader cost | Pending | Saved product plans fail on loaders 1–14; full 40-output replanning in progress |
| CPU angle-L1 Adam yielded feasible snapped words | False | Both 100-step small-rate and 50-step strong-L1 runs had no added rounded-zero angles and exceeded `error_2` |
| One basis index can be removed without refitting and still pass the 20 mHa limits | False | Eight smallest-weight-index deletion screens all exceeded both residual bounds by large margins |

## Resource log (updated)
| Activity | GPU | Elapsed | Notes |
|---|---|---|---|
| CPU small-step Adam | None | ~55 seconds after compile | 100 steps; outside `error_2` bound |
| CPU strong-L1 Adam | None | ~17 seconds after compile | 50 steps; outside `error_2` bound |
| Basis deletion screen | None | ~64 seconds for 8 candidates | Official metric evaluation, no refit |
| Inactive-angle exact screen and subset anneal | None | <1 minute | 6,000 moves; 0 GPU hours |
| Legacy signed-gauge loader-1 replan | None | ~2 minutes | Returned 230 terms but failed exact 40-output `check_products`; discarded as incompatible with the raw table |
| Full 40-output loader-1 product replan | 0 GPU-hours | Running | 300-step relation search; logs in `out/product_replan40` |

### Milestone 6 — full-bit inactive-angle coordinate descent and exact replan (2026-11-07 UTC)

- A new coordinate-descent search flips individual bits in every physically inactive Givens word, using the exact 11-bit Mobius transform to score each legal edit. It converged to 570,332 monomials from 579,012 (−1.50%), changing 427 angle words with 933 bit flips. This improves on the earlier 186-word three-value codebook point (576,420, −0.45%).
- The selected candidate is `out/inactive_anf_coordinate/best.npz`. A separate forward decode is bit-for-bit equal to the source basis vectors (`np.array_equal=True`, max difference 0); official metric evaluation is unchanged: error_1=19.999997998 mHa, error_2=19.999999780 mHa, Lambda=282.8079056563, E_gap=3.9148987010, lambda_eff=46.8935195217. Therefore this word edit preserves the factorization exactly, not merely within tolerance.
- Its exact compliant product plans have not been found yet. The generic full-40-output planner on loader 1 is progressing through five 8-output blocks, but its first block has not found a valid decomposition in the searched relation codimensions; the existing saved public plans fail exact checking for 14 of 15 loaders after this word change. Do not infer hardware savings from the ANF reduction.
- A parallel full-40-output run on the earlier 186-word codebook candidate completed loader 1 with 265 products and passed the exact 40-output checker. This is 49 more products than the saved public loader-1 decomposition (216), so the exact generic relation planner is unfavorable on this candidate. It has no emitter, XOR-contract, or official-salt result.

## Claims table (updated)
| Claim | Evidence level | Evidence |
|---|---|---|
| Full-bit inactive-angle coordinate descent reduces the raw ANF screen by 1.50% | Exact screen | 570,332 vs 579,012 terms, all 40 bits × 15 loaders, fixed zero padding |
| Coordinate candidate preserves decoded vectors and all official metric values | Exact check | `np.array_equal` true; max basis-vector difference 0; official `evaluate_words` values unchanged |
| Coordinate candidate lowers compliant loader cost | Pending | Full 40-output relation search is incomplete; no candidate has been emitted or contract-checked |

## Negative results (updated)
- The earlier 186-word inactive-angle codebook candidate improved the ANF screen by only 0.45%; its initial exact 8-output product-planner block needed 86 products after a 300-step search, an unfavorable partial result.
- Reusing the unmodified public product decompositions on the changed candidate fails exact checks for loaders 1–14. The single-edit compatibility screen found no inactive-angle word substitution that both adjacent saved loader plans absorb unchanged.

## Resource log (updated)
| Activity | GPU | Elapsed | Notes |
|---|---|---|---|
| Full-bit inactive-angle coordinate descent | 0 GPU-hours | ~1 minute compute | Four starts; exact per-bit ANF updates; best score 570,332 |
| Full 40-output product replan, codebook candidate loader 1 | 0 GPU-hours | ~10 minutes elapsed | 300-step relation search; first 8-output block at 86 products, incomplete |
| Full 40-output product replan, coordinate candidate loader 1 | 0 GPU-hours | ~2 minutes elapsed at report update | 300-step relation search; first block has no decomposition yet |

### Milestone 7 — candidate-specific padding and active one-LSB angle screen

- Running the don't-care padding completion on the stronger coordinate candidate lowers its exact 11-bit ANF count from the zero-padded 570,332 to 520,927. The prior public-word completion was 524,573, so this candidate remains 3,646 terms lower under independently optimized padding. Valid rows are asserted unchanged. This is still a screen only; padding cannot be credited as loader savings until the product planner consumes that completion and the emitted circuit passes.
- Re-solving every output fanout against each fixed public product-control set did not rescue the coordinate candidate: only loader 0 could reuse its old product controls. A point-change analysis found no signed one-LSB angle-to-zero substitution whose correction at the address lies in the old product span for both adjacent loaders, so exact reuse of the public decompositions cannot yield a free changed-word candidate.
- A new exact incremental screen examined 3,243 currently ±1 two-body words. It found 152 individual zeroings that lower the flat ANF count; the best individual edit (row 336, edge 4, signed angle −1) saves 200 terms, but unrefitted evaluation gives `error_1=22.80 mHa`, `error_2=20.17 mHa`, so that edit is not directly feasible. The first eight low-effect ANF-improving edits all exceed at least one error limit, and the strongest 50-edit combination gives `error_2=45.18 mHa`. This makes word sparsity attractive to the raw screen but confirms that active-angle edits require a joint refit.
- An early fixed-zero probe on the raw-word coordinate candidate used row 286, edge 6 (signed −1), reducing ANF by 28 terms to 570,304. Its direct metrics are `error_1=20.112 mHa`, `error_2=20.006 mHa`, `E_gap=3.914973 Ha`. Its first A100 job stopped on a signed-gauge assumption; the full-cycle retry reproduced these metrics but then hit a baseline-only pair-space assertion. Both setup failures are recorded below; neither ran the optimizer.
- Repeating the inactive-angle codebook search on the signed-gauge refit input (`gpu_refit_code/start.npz`) found 658 exact inactive cells and a 12,000-step best of 576,692 ANF terms, down 2,316 (0.40%) from the signed-gauge baseline 579,008. The result remains in the signed gauge and preserves all vectors exactly. The public product controls re-solve on this candidate passes only loader 0, so it still needs new plans.
- The lowest-impact ANF-improving active edit in that signed candidate is row 1007, edge 26, signed word −1. Setting it to zero changes the screen by −10 terms; direct evaluation gives `error_1=19.999888983 mHa`, `error_2=20.000004955 mHa`, `E_gap=3.914905105 Ha`. It is within 0.000005 mHa of the `error_2` limit, making it a useful fixed-zero refit probe. GPU job `fc-01M6VJ5WZEPJMNSNQ5KY508MV9` (tag `fixedzero_signed`, size `ga`) is now running with the signed-gauge mapping and direct initial metric cross-check.
- The signed candidate's padding-optimized 11-bit screen is 522,083 terms versus 522,319 for the signed baseline, a modest 236-term improvement. Yet the exact 40-output product planner prices loader 1 at 308 products using that optimized padding, versus 265 with zero padding and 216 in the public decomposition. Thus a padding choice that reduces flat ANF by 43,000+ terms can increase this exact plan by 43 products; flat ANF is not a dependable within-family cost target.
- The A100 refit reached 62 L-BFGS iterations in 31.7 seconds and stopped `ABNORMAL`. It saved a smooth feasible checkpoint, but after byte quantization and one-body polish the candidate measures `error_1=13.054 mHa`, `error_2=20.020893 mHa`, `E_gap=3.924330 Ha`, `lambda_eff=46.950121`; it misses `error_2` by 0.020893 mHa and worsens lambda_eff. This is not a candidate. A fixed-angle weight-only recovery is next because the overshoot is small.
- GPU access had previously been denied under the retired Modal profile. The lead's 17:15 UTC note records the switch to the new active profile and confirms GPU runs are now allowed. The first fixed-zero submission failed before optimization because the code assumed a signed-angle gauge; the next submission uses an exact full-cycle byte-to-angle mapping.

## Claims table (updated)
| Claim | Evidence level | Evidence |
|---|---|---|
| Candidate-specific padding lowers the screen to 520,927 terms without changing valid words | Exact screen | Full 2,048-row extension verified against the valid 1,220 words |
| Some active one-LSB angle zeroings reduce raw ANF | Exact screen | 152 of 3,243 individual candidates lower ANF; best is −200 terms |
| Active one-LSB angle zeroing alone preserves error limits | False | Best raw-ANF single edit reaches 22.80/20.17 mHa; an 8-edit low-effect screen also fails |
| Fixed-zero A100 refit yields an 8-bit feasible candidate | False so far | The signed-gauge job produced a smooth feasible checkpoint, but official post-quantization `error_2` is 20.020893 mHa |
| Padding-minimized ANF predicts lower exact loader product count | False | Signed candidate: optimized padding gives 522,083 ANF / 308 products; zero padding gives 576,692 / 265 products; public plan is 216 |

## Resource log (updated)
| Activity | GPU | Elapsed | Notes |
|---|---|---|---|
| Candidate-specific padding completion | None | <1 second | Five starts; exact valid-row equality; ANF 520,927 |
| Fixed-product span / fanout re-solve | None | ~5 seconds | Re-solved free components and output fanouts; coordinate candidate only k0 reusable |
| Active one-LSB exact ANF ranking | None | ~3 seconds | 3,243 signed ±1 cells; 152 improve raw ANF |
| Active zeroing metric screens | None | ~1 minute total | Eight low-effect single edits and top 1/5/20/50 raw-ANF ranking subsets |
| Signed-gauge inactive codebook search | None | ~38 seconds | 12,000 proposals, 4,346 accepted, best 576,692 terms |
| Full 40-output loader-1 replans | None | ~41 minutes wall time total | Codebook and coordinate candidates: each exact-valid at 265 products; both unfavorable vs public 216 |
| Fixed-zero joint refit, signed-gauge attempt | A100 `ga` | 17 seconds | Failed at input validation before optimization; no optimizer steps |
| Fixed-zero joint refit, full-cycle mapping attempt | A100 `ga` | 20 seconds | Pair-space result matched the fixed-zero edit; an overly strict baseline-only assertion stopped it before optimization |
| Fixed-zero joint refit, signed-gauge candidate | A100 `ga` | 60 seconds (0.017 GPU-hours) | 62 L-BFGS iterations; saved smooth checkpoint; post-quantization `error_2` exceeds limit by 0.020893 mHa |
| Quantize checkpoint and refresh one-body words | None | ~20 seconds | Official evaluator: error_1 13.054 mHa; error_2 20.020893 mHa; not feasible |
| Signed-candidate padding-aware product replan, loader 1 | None | 1.5 seconds | Exact checker PASS at 308 products; padding-minimized ANF plan worse than zero-padding 265 |

### Milestone 8 — paired inactive-angle edits and signed-gauge descent

- The matched-inactive-pair idea was corrected to account for both neighboring delta tables: toggling groups `k` and `k+1` leaves loader `k+1` unchanged, changes loader `k`, and also changes loader `k+2` when it exists. Only 40 address/word pairs met the exact-zero condition across all adjacent groups. Searching the 12 nonempty `(k, word-position)` slices lowered the best affected-pair ANF sum by 252 terms (76,054 to 75,802; −0.33%) while preserving all decoded vectors and the signed gauge.
- Fixed public products fail on both changed loaders for the best pair edit, at k=4 and k=6; the other 13 loader plans remain exact. This is not a cost improvement and no circuit was emitted.
- A broader signed-gauge coordinate descent over all 664 exact-inactive two-body words used legal masks `1,2,4,8,16,32,192` (the final mask toggles both sign-extension bits). Five starts found 569,984 zero-padded ANF terms versus the signed baseline's 579,008 (−1.56%), changing 487 cells. A direct vector decode is bit-for-bit identical (`max abs delta=0`) and `evaluate_words` returns the baseline metrics: error_1=19.999997998 mHa, error_2=19.999999780 mHa, Lambda=282.8079056563, E_gap=3.9148987010, lambda_eff=46.8935195217.
- Re-solving fanouts against all saved public product controls passes only loader 0; loaders 1–14 fail exact checks. Thus this larger screen result still requires new product plans and is not yet hardware-priced.
- A four-chain Metropolis search over all legal signed-gauge values at the 664 exact-inactive cells found 569,154 terms; one chain's intermediate 569,246 point polished to the global best 568,078 (−1.89% vs signed baseline), changing 648 cells. Exact decode gives `np.array_equal=True`, max vector difference 0, and unchanged official metrics. Polishing the best final anneal state reached 568,332, so the intermediate-chain candidate remains best.
- A genuine signed 35-output replan for this candidate's loader 4 expands bit 6 into the duplicate bit 7 and passes the exact 40-bit checker, but uses 233 products vs 195 in the saved public decomposition. This is a concrete negative result: a 1.89% ANF screen reduction worsened loader 4 by 38 products. The 35-bit planner is now running on the annealed coordinate candidate; no circuit emitted from the 233-product plan.

## Claims table (updated)
| Claim | Evidence level | Evidence |
|---|---|---|
| Signed-gauge inactive anneal plus coordinate descent reduces raw ANF by 1.89% | Exact screen | 568,078 vs 579,008 terms across 15 zero-padded loaders |
| The best signed inactive-word candidate preserves every decoded two-body vector | Exact check | `np.array_equal=True`, max absolute vector delta 0; unchanged official word metrics |
| Saved public decompositions cover the new candidate | False | Only loader 0 passes exact product re-solving; loaders 1–14 fail |
| Lower raw ANF yields lower exact product count in loader 4 | False | Exact 35-output plan is 233 products vs public 195; exact 40-bit check passes |
| Paired inactive edits yield a substantial loader reduction | False so far | Best screen reduction is 0.33% over two affected loaders; both changed public plans fail |

## Resource log (updated)
| Activity | GPU | Elapsed | Notes |
|---|---|---|---|
| Paired inactive search over 12 nonempty slices | None | <1 second | Exact ANF update, 40 eligible address/word pairs total |
| Re-solve saved product controls for paired edits | None | <1 minute | Every changed loader failed; unchanged public plans pass |
| Signed-gauge inactive coordinate descent | None | 3.4 seconds | Five starts, 664 exact-inactive cells, 487 changed cells, best 569,984 |
| Signed candidate vector/metric and public-plan checks | None | ~9 seconds | Exact vector equality and official metric pass; public products only k0 pass |
| Signed inactive-word anneal | None | 364.7 seconds | Four 100k chains; best chain 569,154 |
| Anneal-best coordinate polish | None | 5.6 seconds | Four starts; best score 568,078, exact vector preservation |
| Final anneal-best coordinate polish | None | 3.8 seconds | Four starts; 568,332; did not beat intermediate-chain candidate |
| Signed 35-bit exact product replan, loader 4 | None | 8.7 minutes | 233 products, exact 40-bit checker PASS; 38 worse than public 195 |

### Milestone 9 — basis-count reduction screen (in progress)

- Constructed a B=129 initial factorization by retaining the 129 highest-weight-norm basis rows in each of the eight groups and carrying the original one-body offset forward. Its table has 1,108 rows instead of 1,220. Before refitting, `evaluate_words` gives error_1=2.8875 Ha, error_2=0.5481 Ha, and lambda_eff=146.39, so pruning alone is not usable. The joint A100 refit and quantization are the next screen; GPU time will be logged separately.
- A first Modal launch failed before optimization because the refit wrapper inferred 44 (the weight-channel dimension) instead of 76 (the orbital dimension). The wrapper now infers `R,B,C` from `W` and fixes `N=76`; the corrected runs completed.
- B=129 top-norm L-BFGS ran 500 iterations (21.3 seconds optimizer time) and reached continuous error_2=131.6 mHa, Lambda=336.11, E_gap=5.1536, lambda_eff=58.63. It remains outside the error gate.
- B=140 top-norm L-BFGS ran 800 iterations (25.3 seconds optimizer time) and reached error_2=64.16 mHa, Lambda=320.02, E_gap=3.92116, lambda_eff=49.94. It is closer but still outside the error gate; a continuation from checkpoint 800 is queued.
- A Gram-space backward-elimination selector now chooses basis rows by how well their weighted rank-1 pair contributions reconstruct each group's full pair tensor, then rescales the retained weight rows by the optimal scalar coefficients. This is a stronger initialization than weight norm alone: B=140 starts at error_2=332.9 mHa and lambda_eff=82.42; B=129 starts at error_2=499.9 mHa and lambda_eff=132.63. The B=140 backward start is also being refit.
- The B=140 backward-selected refit reached error_2=62.46 mHa, Lambda=320.13, E_gap=3.91651, lambda_eff=49.92 after 800 steps. The lower-residual selection helps only modestly versus top-norm selection so far. Both B=140 checkpoints are being continued from step 800; the backward continuation targets 15 mHa for quantization margin.
- The top-norm B=140 continuation became non-finite after 250 additional steps and is discarded. The backward-selected continuation stayed finite but only reached error_2=55.35 mHa after 1,200 more steps (2,000 total), so B=140 is still far outside the threshold.
- The top-norm B=129 continuation reached error_2=68.11 mHa after 1,800 more steps (2,300 total), with Lambda=365.36, E_gap=3.92029, lambda_eff=53.38. It is not feasible and has a larger lambda_eff than the baseline. A separate backward-selected B=129 start is now running as a multi-start.
- The backward-selected B=129 start reached error_2=81.20 mHa after 1,000 steps; its 1,500-step continuation reached 67.92 mHa, Lambda=358.51, E_gap=3.91602, lambda_eff=52.84. It remains infeasible.
- The completed R=7 screen dropped each of the eight groups in turn and refreshed one-body words. Initial error_2 ranged from 2,912 to 4,528 mHa and lambda_eff from 213.8 to 317.8. Direct group pruning is unusable without a major multi-group refit.

## Claims table (updated)
| Claim | Evidence level | Evidence |
|---|---|---|
| Gram-space selection improves the B=140 pruning initialization | Partial-check | Initial error_2 332.9 mHa vs 335.5 mHa; initial lambda_eff 82.42 vs 86.22 |
| B=129 or B=140 is feasible after the first refit round | False so far | Best B=140 continuous error_2=64.16 mHa after 800 steps; B=129 is 131.6 mHa after 500 |

## Resource log (updated)
| Activity | GPU | Elapsed | Notes |
|---|---|---|---|
| B=129 top-norm L-BFGS | A100 `ga` | 50.7 seconds wall; 21.3 seconds optimizer | 500 steps; error_2 548.1→131.6 mHa; not feasible |
| B=140 top-norm L-BFGS | A100 `ga` | 48.9 seconds wall; 25.3 seconds optimizer | 800 steps; error_2 335.5→64.2 mHa; continuation queued |
| B=140 Gram-space selector | None | <1 second | 3 rows/group removed; analytic rank-1 contribution Gram and scalar refit |
| B=140 backward-select L-BFGS | A100 `ga` | 44.8 seconds wall; 22.2 seconds optimizer | 800 steps; error_2 332.9→62.5 mHa; not feasible |
| B=140 top-norm checkpoint continuation | A100 `ga` | 207.2 seconds wall; 183.6 seconds optimizer | Became non-finite at step 300; discarded |
| B=140 backward-selected continuation | A100 `ga` | 58.5 seconds wall; 36.5 seconds optimizer | 1,200 steps from checkpoint 800; error_2 62.5→55.3 mHa; not feasible |
| B=129 top-norm checkpoint continuation | A100 `ga` | 64.4 seconds wall; 43.5 seconds optimizer | 1,800 steps from checkpoint 500; error_2 131.6→68.1 mHa; not feasible |
| B=129 backward-selected L-BFGS | A100 `ga` | 59.0 seconds wall; 28.9 seconds optimizer | 1,000 steps; error_2 499.9→81.2 mHa; not feasible |
| B=129 backward-selected continuation | A100 `ga` | 74.5 seconds wall; 48.6 seconds optimizer | 1,500 additional steps; error_2 81.2→67.9 mHa; not feasible |
| R=7 initial group-deletion screen | None | ~2 minutes | All eight groups dropped separately; every start has error_2 >2.9 Ha |

### Milestone 10 — bit anneal, sign gauges, address permutations, and B=142/L1 refits

- A 200,000-step bitwise Metropolis search over exact-inactive signed Givens words, followed by exact decoder checks, reduced the zero-padded 11-bit ANF screen from 568,078 to 566,144 terms (2.22% below the 579,008 signed baseline). The best table changes 654 cells from the signed baseline. Decoding all 1,220 rows gives `np.array_equal=True` against its source and maximum vector difference 0; `evaluate_words` is unchanged at error_1=19.999997998 mHa, error_2=19.999999780 mHa, Lambda=282.8079056563, E_gap=3.9148987010, lambda_eff=46.8935195217.
- An 80-start exact zero-component sign-gauge restart from this word table found no further ANF improvement. A 12,000-swap basis-only address-permutation anneal also remained at 566,144. These are negative results for those move sets, not evidence that the flat screen predicts circuit cost.
- A 35-output exact replan of the 568,078-term candidate's loader 4 finished at 234 products. The 566,144-term candidate's loader-4 plan finished at 233 products and also passes the expanded 40-bit checker; the same decomposition passes on its two-edit 566,136-term polish. These are 38 products above the saved public plan (195), so they do not reduce cost.
- Full-rank A100 L1 refit (`alpha=0.001`, target error_2=15 mHa) stopped after one SciPy L-BFGS iteration with `ABNORMAL` line search. Its continuous error_2 changed only from 19.9999998 to 19.9832796 mHa, lambda_eff worsened from 46.89352 to 46.99043, L1 angle norm did not change, and rounded-zero fraction stayed 3.59%. It produced no useful sparse candidate.
- The B=142 Gram-selected pruning start has initial error_1=1.8650 Ha, error_2=0.3220 Ha, lambda_eff=75.63. Its A100 refit stopped after 545 L-BFGS iterations (`ABNORMAL` line search) at continuous error_2=60.69 mHa, Lambda=317.31, E_gap=3.91897, lambda_eff=49.716; it is infeasible. B=141 starts worse at error_2=0.3266 Ha and lambda_eff=78.69, so no separate refit is queued.

## Claims table (updated)
| Claim | Evidence level | Evidence |
|---|---|---|
| Exact-inactive bit anneal reduces the zero-padded ANF screen by 2.22% while preserving every decoded vector | Exact check | 566,144 vs 579,008; max vector difference 0; official metrics unchanged |
| Zero-coordinate sign gauge or 12k basis-only permutations improve that screen | False | Best remains 566,144 after 80 gauge starts and 12,000 swaps |
| The 566,144-term candidate has a lower loader-4 product count | False | Exact 35-output plan is 233 products vs public 195; the same plan checks on its 566,136-term polish |
| Full-rank L1 refit yields sparse, feasible words | False for this run | One L-BFGS iteration; no angle movement or increased rounded-zero fraction; lambda_eff worsened |
| B=142 refit reaches the 20 mHa error gate | False | Stopped at error_2=60.69 mHa after 545 iterations; no feasible quantized checkpoint |

## Resource log (updated)
| Activity | GPU | Elapsed | Notes |
|---|---|---|---|
| Bitwise inactive-word anneal | None | 192.6 seconds | Two 200k chains; 566,144 best terms |
| Zero-component gauge restarts on bit-anneal candidate | None | 62.3 seconds | 80 starts; no improvement |
| Basis-only address permutation anneal | None | 35.3 seconds | 12,000 swaps; no improvement |
| 568,078-term candidate loader-4 replan | None | 8.7 minutes | 234 products; exact 40-bit check PASS |
| 566,144-term candidate loader-4 replan | None | 8.7 minutes | 233 products; exact 40-bit check PASS; 38 above public plan |
| Full-rank L1 refit | A100 `ga` | 36.2 seconds wall (0.0101 GPU-hours) | One L-BFGS iteration; no sparse change; lambda_eff 46.99043 |
| B=142 backward-selected refit | A100 `ga` | 211 seconds wall (0.0586 GPU-hours) | 545 iterations; error_2 322.0→60.69 mHa; infeasible |

### Milestone 11 — full-byte inactive anneal and exact plan-span constraint screen

- The full-byte version of the inactive-angle anneal allows all eight angle-word bits to vary at cells whose two input coordinates are exactly zero. Two 300,000-step chains reached 565,790 terms (2.28% below the signed baseline); a subsequent full-byte coordinate polish made no further change. The candidate changes 661 angle words relative to the signed baseline, has nonduplicate high bits in loaders 3–14, and decodes every row exactly to the source vectors (`np.array_equal=True`, max difference 0). Official metrics remain error_1=19.999997998 mHa, error_2=19.999999780 mHa, Lambda=282.8079056563, E_gap=3.9148987010, lambda_eff=46.8935195217.
- Re-solving the saved public compliant product controls on this full-byte table passes only loader 0; the other 14 need new plans. A full 40-output exact replan for loader 11 (the largest per-loader ANF reduction) is in progress.
- To test whether any inactive angle-bit edit can preserve the saved product controls across all loaders, I formed the exact GF(2) nullspace of the compliant product spans plus free y/z terms. For each of the five angle positions, every one-bit inactive edit variable is independent under the all-loader constraints: nullities are 0 for 130, 122, 175, 143, and 98 variables. Therefore no nonzero combination of those inactive edits can be absorbed by the saved product spans with the same controls. This is an exact negative screen for plan-preserving inactive edits.
- The 40-output loader-11 planner completed at 265 products with its exact 40-bit checker passing, versus 196 in the saved public plan (+69). The 565,790-term word candidate therefore does not lower this loader's product count.

## Claims table (updated)
| Claim | Evidence level | Evidence |
|---|---|---|
| Full-byte exact-inactive anneal reduces zero-padded ANF by 2.28% and preserves all decoded vectors | Exact check | 565,790 vs 579,008; max vector difference 0; official metrics unchanged |
| Saved compliant product controls all remain valid after full-byte edits | False | Only loader 0 passes; all-loader inactive-edit nullspace has dimension 0 for all five angle positions |
| Full-byte candidate lowers loader-11's product count | False | Exact full 40-bit replan is 265 products versus saved public 196; exact checker PASS |

## Resource log (updated)
| Activity | GPU | Elapsed | Notes |
|---|---|---|---|
| Full-byte inactive angle anneal | None | 138.2 seconds | Two 300k chains; 565,790 best terms |
| Full-byte inactive coordinate polish | None | 0.9 seconds | Two starts; no change |
| Saved-plan-span nullspace screen | None | 3.0 seconds | Exact GF(2) elimination; nullity 0 in all five angle positions |
| Full 40-output loader-11 replan | None | 16.7 minutes | 265 products; exact 40-bit checker PASS, 69 above public plan |

### Milestone 12 — quantized L1 results

- The 2,500-step A100 Adam/L1 refit reduced its continuous angle L1 norm from 20,167.84 to 19,730.10 and increased angles rounding to zero from 3.59% to 5.35%. Its continuous error_2 was 19.16 mHa, Lambda=282.78, E_gap=3.95454, and lambda_eff=47.1268.
- After exact 8-bit angle rounding and one-body refresh, official `evaluate_words` returned error_1=24.836 mHa and error_2=24.139 mHa, failing both 20 mHa limits. The zero-padded ANF screen also rose to 615,032 terms (+6.22% vs signed baseline 579,008). This refit is a negative result; the continuous sparsity did not survive quantization as a feasible or cheaper table.
- A dedicated A100 Adam retry evaluated its loss on the exact 8-bit-rounded angle lattice using a straight-through gradient. After 5,000 steps, its rounded-angle error_2 was 59.843 mHa, lambda_eff=48.1961, and rounded-zero fraction 4.40%. Official quantization plus one-body refresh gave error_1=23.794 mHa and error_2=59.843 mHa. This retry is infeasible as well.

## Claims table (updated)
| Claim | Evidence level | Evidence |
|---|---|---|
| Full-rank continuous L1 refit increases rounded-zero fraction | Partial-check | 3.59%→5.35%; continuous error_2=19.16 mHa |
| Quantized L1 refit is feasible or reduces word screen | False | Official metrics fail at 24.836/24.139 mHa; ANF 615,032 vs 579,008 |
| Quantization-aware L1 retry produces a feasible checkpoint | False | A100 5,000-step run and official post-quantization evaluation: error_1=23.794 mHa, error_2=59.843 mHa |

## Negative results (updated)
- Straight rounding after the non-quantization-aware L1 refit pushes both error metrics beyond threshold and increases the zero-padded ANF count by 6.22%; do not use that checkpoint as a candidate.
- The straight-through quantization-aware Adam retry diverged in error_2 to 59.843 mHa and reduced the rounded-zero fraction relative to the preceding L1 run; this optimizer setup is discarded.

## Resource log (updated)
| Activity | GPU | Elapsed | Notes |
|---|---|---|---|
| Full-rank L1/Adam continuous refit | A100 `ga` | 47.7 seconds wall (0.0133 GPU-hours) | 2,500 steps; continuous zeros 3.59%→5.35% |
| Quantize/refill official evaluation and ANF screen | None | <1 minute | Both error gates fail; 615,032 terms |
| Quantization-aware full-rank Adam refit | A100 `ga` | 71.6 seconds wall (0.0199 GPU-hours) | 5,000 steps; rounded-angle error_2 ended at 59.843 mHa |

### Milestone 13 — exhaustive affine low-address maps and verified candidate

- Screened all 322,560 affine maps (`z_old = M z_new XOR offset`) for each of the 15 public loaders. The exact four-variable Möbius support calculation was checked against `emit_cap8s.needed_monos` for every product in every loader.
- In the product need sets, loaders 2, 8, and 10 each had all 55 possible nonlinear-monomial pairs at identity. The exhaustive map scan found maps reducing this to 54 pairs; exact phase planning confirmed one fewer z-cache Toffoli for each. No other loader crossed its existing pair-count cache floor in this screen.
- The selected maps are loader 2: rows `[1,2,4,9]`, offset 8; loader 8: identity matrix, offset 1; loader 10: rows `[3,1,4,8]`, offset 1. Each is wrapped by a reversible X/CNOT transform on the low four selection bits, which is undone after the lookup.
- The full 15-loader candidate emits 4,247 loader Toffolis per pass (down from 4,250), total Toffolis 15,156, Q=427. Every emitted loader passed exact all-address circuit simulation. The untouched `submission.npz` retains `error_1=19.999997998 mHa`, `error_2=19.999999780 mHa`, `Lambda=282.8079056563`, `E_gap=3.9148987010`, and `lambda_eff=46.8935195217`.
- XOR contract passed at seeds 7171 and 8989, eight trials each, 0 bad shots. Official verification passed at salts `lead-dfs-1`, `affine-dfs-2`, and `affine-dfs-3`, each with score 303,476,663.65886796.
- Candidate files, per-file hashes, maps, build details, and evidence JSON hashes are in [PROVENANCE.md](/home/user/work/out/candidates/affine_zcoord_k2_k8_k10/PROVENANCE.md).

## Claims table (updated)
| Claim | Evidence level | Evidence |
|---|---|---|
| Exhaustive four-bit affine screen covers every invertible matrix and offset for all 15 loaders | Exact screen | 20,160 matrices × 16 offsets per loader; Möbius support calibrated against the emitter |
| Three affine maps save one z-cache Toffoli each | Exact emit | Loaders 2, 8, 10 each move from 14 to 13 z-cache computes; 4,247 total loader Toffolis/pass |
| Candidate cost is 303,476,663.6589 | Official verify | PASS at three salts; 427 qubits, total T 15,156 |
| Candidate obeys the arbitrary-payload XOR oracle contract | Contract check | Seeds 7171 and 8989 × 8 trials, all 15 loaders, 0 bad shots |

## Resource log (updated)
| Activity | GPU | Elapsed | Notes |
|---|---|---|---|
| Exhaustive affine z support and pair screen | None | ~20 seconds | 4,838,400 map-loader cases; all products calibrated to emitter support |
| Exact affine emit for loaders 2, 8, 10 | None | ~10 seconds | Exact phase plans; each reduces cache computes 14→13 |
| Full candidate emission and exact address simulation | None | ~4 minutes | 15 KMB loaders; total 4,247 Toffolis/pass |
| XOR contract | None | ~8 seconds | Seeds 7171/8989 × 8; all pass |
| Official verification | None | ~42 seconds | Three salts, 78,080 shots each; all pass |

### Milestone 14 — exact residual affine cache search

- The exhaustive pair screen found 26 distinct minimum-pair patterns among loader 0's top 50 maps. Because the pair-count lower bound alone does not certify the exact 12-cache optimum for every transformed need list, I’m exact-planning these representatives before closing the four-bit affine sweep.
- All 24 exact need signatures among the 48 pair-49 maps have feasible 12-compute schedules. The 3-phase MILPs prove 12 optimal for all signatures; the 4-phase MILPs also prove 12 after a 180-second retry on the one initial timeout.
- Pair-50 contains 240 maps and 228 distinct need signatures; pair-51 contains 336 maps and 240 signatures. The exact `compute_count <= 11` feasibility constraint is infeasible for every signature in both tiers at both 3 and 4 phases. Neither tier contains a schedule that improves on loader 0's 12-cache plan.
- Pair-52 has 960 maps and 888 signatures. The initial pass proved 871 signatures infeasible at both phase counts; the remaining 17 were retried with a 60-second 4-phase limit. Every retry also proved infeasible. Across pair counts 50–52, all 1,356 distinct need signatures fail the 11-compute budget at both P=3 and P=4.
- This phase-budget formulation was cross-checked on representative map 576 and reports HiGHS infeasibility for both phase counts. The candidate itself remains the already-verified 303,476,663.6589 result above; no unverified map has been emitted as a candidate.

## Claims table (updated)
| Claim | Evidence level | Evidence |
|---|---|---|
| All loader-0 pair-49 affine maps retain a 12-compute optimum | Exact MILP | 24 distinct needs, P=3 and P=4; timed-out P=4 case re-solved at 180 s |
| Loader-0 pair-50 maps admit an 11-compute cache schedule | False | Budget-11 MILP infeasible for all 228 exact needs at P=3 and P=4 |
| Loader-0 pair-51 maps admit an 11-compute cache schedule | False | Budget-11 MILP infeasible for all 240 exact needs at P=3 and P=4 |
| Loader-0 pair-52 maps admit an 11-compute cache schedule | False | Budget-11 infeasible for all 888 signatures; 17 timed cases retried at 60 s |

## Resource log (updated)
| Activity | GPU | Elapsed | Notes |
|---|---|---|---|
| Loader-0 pair-50/51 exact phase feasibility | None | complete | 468 signatures, all infeasible at 11 computes for both P=3 and P=4 |
| Loader-0 pair-52 exact phase feasibility | None | complete | 888 signatures screened; 871 first-pass infeasible and 17/17 extended retries infeasible |

### Milestone 15 — intermediate quantized L1 checkpoints

- The earlier Adam/L1 run saved 100-step checkpoints, but only its final checkpoint had been quantized and officially scored. I am checking saved intermediate states after 8-bit rounding and one-body refresh to see whether a feasible quantized point occurs earlier.
- Step 1,000 gives error_1=17.658 mHa, error_2=21.008 mHa, and lambda_eff=47.899; step 1,100 gives 17.820/21.209 mHa and lambda_eff=48.411; step 1,500 gives 20.516/21.971 mHa and lambda_eff=47.560. All three fail error_2, though step 1,000 is close.
- The complete 1,000–2,500 sweep (16 checkpoints, every 100 steps) has no feasible quantized state. Step 1,000 is best at error_1=17.658 mHa, error_2=21.008 mHa, lambda_eff=47.899; later points trend worse. The five earlier sampled states also all fail; step 100 is closest at error_2=20.038 mHa. No candidate claim is made from smooth checkpoints; only exact post-quantization metrics count.

## Claims table (updated)
| Claim | Evidence level | Evidence |
|---|---|---|
| An alpha=0.01 full-rank L1 state from steps 1,000–2,500 passes 8-bit error limits | False | All 16 exact quantized checkpoints fail; step 1,000 is best at error_2 21.008 mHa |

## Resource log (updated)
| Activity | GPU | Elapsed | Notes |
|---|---|---|---|
| Quantized L1 checkpoint sweep, steps 1,000–2,500 | None | complete | 16/16 states scored; none passes both error limits |
| Quantized L1 checkpoint sweep, steps 100–900 | None | complete | Five sampled states; none feasible; best error_2 20.038 mHa at step 100 |
| Edge-group L1 refit | A100 `ga` | complete | Tag `group_edge_l1_e010_a02_s0`; 72 s GPU time; final quantized state fails at 23.803/33.749 mHa |
| Wider y-to-z affine shears | None | complete | Exact rank-2 expansion on 508 maps; 710–747 products vs 217 for loader 0 |

### Milestone 16 — group sparsity and wider address shear screens

- Added an edge-group L1 term to the JAX refit: each group spans all R×B vectors at one Givens position. The A100 run used group weight 0.2, entrywise L1 weight 0.0005, target error_2=10 mHa, and 5,000 Adam steps. The smooth checkpoint ends at error_2=18.338 mHa, lambda_eff=47.266, and rounded-zero fraction 4.09% (baseline 3.59%). Its final 8-bit words fail at error_1=23.803 mHa and error_2=33.749 mHa. All 10 sampled quantized checkpoints fail; step 500 is best at error_1=14.571 mHa, error_2=20.386 mHa, and lambda_eff=47.778.
- Implemented an exact rank-2 expansion for reversible shears `z_old = z_new XOR parity(y & mask)*2^zbit`, including the transformed free z residual. All 508 nonzero y-parities × four z bits pass the decomposition/residual checks. The best has 710 products, compared with 217 in the public loader-0 decomposition; all maps are therefore dominated before cache planning.
- The simpler 28 single-y-bit screen has the same result (710–743 products). No shear map was emitted as a candidate.

## Claims table (updated)
| Claim | Evidence level | Evidence |
|---|---|---|
| Edge-group refit yields a sparse, low-error quantized factorization | False for final state | 5,000-step final: error_1 23.803 mHa, error_2 33.749 mHa |
| An intermediate edge-group checkpoint is feasible after quantization | False | 10/10 checkpoints fail; best error_2 is 20.386 mHa at step 500 |
| A single high-y-bit to low-z CNOT shear preserves low product count | False | Exact rank-2 screen of 508 maps; minimum 710 products vs 217 baseline |

## Resource log (updated)
| Activity | GPU | Elapsed | Notes |
|---|---|---|---|
| Edge-group L1 refit, 5,000 steps | A100 `ga` | 72 s (0.020 GPU-hours) | Smooth error_2 18.338 mHa; final quantized error_2 33.749 mHa |
| Wide address-shear exact expansion screen | None | ~35 seconds | 508 maps; all exact; minimum 710 products |
| Group-L1 quantized intermediate sweep | None | complete | 10/10 checkpoints fail; best error_2=20.386 mHa at step 500 |

### Milestone 17 — vector-group sparsity and fixed-word weight compensation

- A second group-lasso A100 refit grouped all 75 Givens angles within each THC vector (`group-mode=vector`, group weight 0.03, entrywise L1 0.0005, 5,000 Adam steps). Smooth error_2 ended at 18.260 mHa with lambda_eff=47.224 and rounded-zero fraction 4.10%. The full 10-point quantized sweep (500-step spacing) has no feasible factorization; rounded error_2 grows from 20.343 mHa at step 500 to 32.821 mHa at step 5,000.
- Tested fixed-angle post-quantization weight/offset compensation on the best edge-group checkpoint (step 500). A local CPU JAX attempt was killed by the 1 GB container memory limit (exit 137). The same L-BFGS run on A100 stopped after one abnormal line-search iteration and moved error_2 from 20.386 to 20.436 mHa; lambda_eff improved to 46.915, but it remains infeasible.
- The closest entrywise-L1 checkpoint is step 100 (error_1=12.131 mHa, error_2=20.038 mHa, lambda_eff=48.245). Fixed-word Adam reduced the two-body error; after normal quantization and one-body refresh the state is feasible at error_1=13.521 mHa and error_2=19.832 mHa, but lambda_eff rose to 48.327 (+3.06% vs the public factorization). The same L1 word set had 615,032 ANF terms (+6.22%), so this rescue is not a cost candidate. A constrained continuation targeting lambda_eff while maintaining 19.5 mHa error_2 ended at error_2=20.040 mHa and lambda_eff=47.003; no saved checkpoint met both goals.

## Claims table (updated)
| Claim | Evidence level | Evidence |
|---|---|---|
| Vector-group L1 produces a feasible quantized factorization | False | All 10 sampled states fail; best error_2=20.343 mHa at step 500 |
| L-BFGS weight-only refit rescues the edge-group step-500 words | False for this run | One A100 iteration; error_2 20.386→20.436 mHa; abnormal line search |
| Fixed-word Adam brings entrywise-L1 step-100 words inside both error gates | Partial-check | Post-quantization metrics 13.521/19.832 mHa; lambda_eff=48.327 and ANF=615,032 make it a cost negative |
| Lambda-constrained continuation lowers lambda_eff while preserving error | False for this run | Final error_2=20.040 mHa; the best lambda checkpoint also exceeds 20 mHa |

## Resource log (updated)
| Activity | GPU | Elapsed | Notes |
|---|---|---|---|
| Vector-group L1 refit, 5,000 steps | A100 `ga` | 85.8 s (0.0238 GPU-hours) | Smooth error_2 18.260 mHa; 0/10 quantized checkpoints feasible |
| Vector-group quantized checkpoint sweep | None | ~2 minutes | Steps 500–5,000 every 500; best error_2=20.343 mHa |
| Fixed-word L-BFGS weight/offset refit, edge-group step 500 | A100 `ga` | 42.6 s wall (9.85 s optimizer) | Abnormal after one iteration; quantized error_2 remains 20.436 mHa |
| Fixed-word weight-refit local CPU attempt | CPU | 60 s | Killed at exit 137 by local memory limit; rerun on A100 |
| Fixed-word Adam weight/offset refit, entrywise-L1 step 100 | A100 `ga` | 53.3 s wall | 2,000 steps; quantized error gates pass but lambda_eff 48.327 is worse |
| Fixed-word Adam logger retry | A100 `ga` | 48.2 s wall | Stopped at first logging point from dict/flat-vector shape bug; no state emitted |
| Lambda-constrained fixed-word continuation | A100 `ga` | 57.7 s wall | Final error_2 20.040 mHa; lambda_eff 47.003; did not meet both gates |

### Milestone 18 — relaxed cache lifetime stacked with affine maps

- Replaced the strict per-phase closure model with an exact MILP that requires a monomial factorization when each cache value is computed, erased, and finally cleaned. A cache retained across phases may outlive the factors used to compute it. The emitter erases dropped caches child-first with a currently live factorization and continues to enforce the 128-qubit cap.
- Applied this planner to all 15 loaders and retained the previously exhaustive affine choices on k2, k8, and k10. Loader 0 falls from 12 to 11 cache computes (298→297 Toffolis); the combined pass falls from 4,247 to 4,246 loader Toffolis. Other loaders match their prior costs. Exact emitter simulation passes all 1,220 valid addresses for every loader.
- The candidate passes XOR contract checks at seeds 7171 and 8989, eight trials per seed, with zero bad words, phase flips, selection changes, or dirty workspace. Official verification passes at salts `lead-dfx-1`, `relaxed-dfs-2`, and `relaxed-dfs-3`; all return 303,436,616.59319645, T=15,154, Q=427. Metrics remain error_1=19.999997998 mHa, error_2=19.999999780 mHa, Lambda=282.8079056563, E_gap=3.9148987010, lambda_eff=46.8935195217.
- Candidate files, full per-file payload/evidence hashes, and reconstruction description are in [PROVENANCE.md](/home/user/work/out/candidates/relaxed_affine_k0_k2_k8_k10/PROVENANCE.md). This is the current top candidate; all older verified candidates remain untouched.

## Claims table (updated)
| Claim | Evidence level | Evidence |
|---|---|---|
| Relaxed planner reduces loader 0 cache compute count from 12 to 11 | Exact emit | All-address self-check passes; qubits remain 128 |
| Relaxed planner + affine maps emit 4,246 loader Toffolis/pass | Exact emit | All 15 emitted KMBs pass 1,220-address simulation |
| Combined candidate score is 303,436,616.5932 | Official verify | PASS at three salts; 15,154 total Toffolis; Q=427 |
| Combined candidate implements arbitrary-payload XOR | Contract check | 8 trials × seeds 7171 and 8989; all 15 loaders; zero bad shots |
| Lambda-constrained weight refit rescues the L1 words without cost penalty | False | Final smooth error_2 20.040 mHa; lambda_eff 47.003; source L1 words have +6.22% ANF |

## Resource log (updated)
| Activity | GPU | Elapsed | Notes |
|---|---|---|---|
| Relaxed planner and all-15-loader affine emission | None | ~12 minutes | 15 all-address checks; 4,246 Toffolis/pass |
| XOR contract, two seeds | None | ~9 seconds | 8 trials × 15 loaders; zero bad shots |
| Official verifier, three salts | None | ~36 seconds | 78,080 shots per salt; identical PASS score |
| GPU wall total to date | A100 `ga` | ~1,451 s (0.403 GPU-hours) | Approximate cumulative total across prior refit experiments |

### Milestone 19 — relaxed affine screen across all loaders

- Recomputed the exact four-bit ANF proxy for all 322,560 invertible affine maps on each of the 15 loaders. Best co-occurring-pair counts are 49 on k0, 55 on k1, 54 on k2, 53 on k3, 55 on k4–k7, 54 on k8, 55 on k9, 54 on k10, 55 on k11, 54 on k12–k13, and 55 on k14. The existing maps on k2, k8, and k10 remain at their loader minima.
- Exact-tested every k0 map tied at pair count 49. The 48 maps produce 48 distinct exact need signatures; each has 13 inclusion-maximal needs. The relaxed sequence MILP reports budget 10 infeasible for every signature at 3, 4, and 5 phases (30s limit per solve). This closes the remaining one-Toffoli loader-0 affine hypothesis under the current decomposition and planner model; the verified k0 schedule uses 11 computes.
- Full screen data: `/home/user/work/out/affine_z_screen/scores_k*.npz`; exact negative screen: `/home/user/work/out/affine_z_screen/relaxed_budget10_k0_pair49.json` and `.log`.


### Milestone 20 — stacked Jacobi148 gauge with relaxed affine loaders

- Replayed the seven recorded pairwise Jacobi passes from the public submission: seeds/sweeps `(1,4),(2,4),(3,4),(4,4),(5,12),(6,20),(7,100)` on a 41-point angular grid. The final run reached the pairwise stationary point at sweep 41; sweeps 42–100 accepted zero rotations. The resulting archive SHA256 exactly matches the shared Jacobi148 manifest (`4a65558f2086a75938086d4381bc9314d45789e5b5c4d8263d2c7715f222fafe`).
- Confirmed that only `W` and `H2_I` differ from the relaxed-affine candidate; `angle_words`, all other submission arrays, and all 15 compliant KMBs are unchanged. The new factorization metrics are error_1=`19.999997998` mHa, error_2=`19.999999780` mHa, Lambda=`282.8073637198`, E_gap=`3.9148987010`, and lambda_eff=`46.8934742782`.
- Fresh official verification passes at salts `lead-dfj-1`, `relaxed-jacobi-2`, and `relaxed-jacobi-3`, each with 78,080 shots, score 303,436,323.83338577, T=15,154, and Q=427. Fresh arbitrary-payload XOR-contract runs pass all 15 loaders at 8 trials for seeds 7171 and 8989, with zero bad shots. The refreshed 89-file SHA256 manifest verifies completely.
- Candidate package and evidence: [relaxed_affine_jacobi148_k0_k2_k8_k10](/home/user/work/out/candidates/relaxed_affine_jacobi148_k0_k2_k8_k10/). This stacks the gauge-only Lambda improvement with the existing compliant loader savings; it does not claim a new angle-word reduction.

## Claims table (updated)
| Claim | Evidence level | Evidence |
|---|---|---|
| Jacobi148 gauge can be stacked with relaxed compliant loaders without changing words or KMBs | Exact reconstruction | Submission SHA256 matches the shared manifest; only W/H2_I differ; all other arrays and KMB hashes are preserved |
| Stacked candidate passes the official verifier at three salts | Official verify | 303,436,323.8334; T=15,154; Q=427; 78,080 shots/salt |
| Stacked candidate implements arbitrary-payload XOR at two seeds | Contract check | Seeds 7171/8989 × 8 trials; all 15 loaders; zero bad shots |

## Resource log (updated)
| Activity | GPU | Elapsed | Notes |
|---|---|---|---|
| Jacobi148 replay, seven passes/148 sweeps | None | CPU run completed | Archive hash matches shared Jacobi148 manifest exactly |
| Official verifier, stacked candidate | None | 45.8 seconds | Three salts, 78,080 shots each |
| XOR contract, stacked candidate | None | included above | Seeds 7171/8989, eight trials each |
| GPU wall total to date | A100 `ga` | ~1,451 s (0.403 GPU-hours) | Gauge replay and verifier use no GPU |


### Milestone 21 — extended pair-minimum affine map screen

- Exact-priced every unique product-need signature among the minimum-pair affine maps on loaders 3, 12, and 13 (24, 6, and 6 signatures). The target was one fewer relaxed cache compute than each loader's existing 13-compute plan. No target-12 schedule was found in 3-, 4-, or 5-phase MILPs at the 30-second per-solve limit. Most phase-5 cases reached the solver time limit; this is a bounded negative, not a proof of infeasibility. The map-level exact metrics and statuses are in `/home/user/work/out/affine_z_screen/relaxed_min_affine_maps.json`.
- Minimum pair counts equal the identity map on loaders 3, 12, and 13 (53, 54, and 54), so these affine maps do not reduce the raw pair-count proxy. Existing k2/k8/k10 maps remain their own pair-count minima.

## Claims table (updated)
| Claim | Evidence level | Evidence |
|---|---|---|
| Minimum-pair affine maps produce a 12-compute schedule on loader 3, 12, or 13 | Not found under bounded exact search | 36 unique need signatures; target-12 MILPs at 3/4/5 phases and 30 s each; several time out |

### Milestone 22 — address-local total-variation refits

- Six A100 Adam refits (5,000 steps each) used `tv-alpha` 0.0005, 0.001, 0.005, 0.01, 0.05, and 0.1. The first four smooth runs ended under their continuous error target, but the high penalties ended at error2=24.63 and 30.09 mHa. TV fell by 0.5–9.7% across the range; rounded-zero fraction rose only from 2.92% to at most 3.39%, and the average number of distinct values per Givens edge stayed about 215 (baseline 214.9).
- The inherited checkpoint quantizer clipped angles to a compact signed range even when a refit selected the full 8-bit gauge. The isolated corrected path now rounds `theta*128` and takes modulo 256. For each of `tv-alpha` 0.0005, 0.001, 0.005, and 0.01, ten one-body-refreshed checkpoints (steps 500–5,000) were scored with the official word evaluator; all 40 fail at least one 20 mHa gate. The closest is alpha=0.001, step 500: error1=15.236 mHa, error2=20.327 mHa, lambda_eff=47.366. Its final checkpoint is 23.132/34.138 mHa.
- Final two-body words from these runs screen at 612,502–613,560 zero-padded ANF terms versus 579,012 baseline terms. One-body rows were fixed at baseline for this partial comparison. No TV checkpoint is a candidate.

### Milestone 23 — quantization-aware forward pass and exact TV loader price

- Added straight-through 8-bit rounding to the JAX forward metric, so training evaluated the word grid rather than continuous angles. Two Adam runs with `tv-alpha` 0.05/0.1 had one checkpoint each within the two-body gate (step 100: error2=19.959 mHa, lambda_eff=47.149); that checkpoint changed zero of 85,800 two-body angle bytes. By step 200, both runs exceeded the 20 mHa gate, with error2 continuing to worsen through step 5,000.
- Two GD line-search runs (TV 0.01/0.05, 200 steps) rejected every parameter update that changed the objective, ending at error2=19.981 mHa and lambda_eff=47.002. They changed zero two-body angle bytes and slightly worsened lambda_eff versus the baseline.
- For an exact compliant price, the `tv-alpha=0.001`, step-5,000 refit was rounded modulo 256 and its one-body rows refreshed. Official evaluator metrics are error1=23.132 mHa, error2=34.138 mHa, Lambda=282.9495, E_gap=4.15879, lambda_eff=48.33383; the factorization fails both accuracy gates. A direct mixed y-z ANF decomposition used 1,905 monomial products before cleanup; the trusted `emit_compliant.py` cleaned and emitted every loader at 128 qubits with 1,140 retained products + 80 infrastructure Toffolis each. Exact total is 1,220 per loader and 18,300 per pass, against 4,246 per pass for the current verified family. All 15 emitted KMBs pass the emitter's 1,220-address checks.
- XOR contract passes all 15 loaders at 8 trials for seeds 7171 and 8989, with zero bad shots (36,600 forward/reverse Toffolis reported per trial set). If its metrics were admissible, the table would score 892,864,762.635 at T=43,262 and Q=427; its accuracy failure makes this diagnostic only. Package, metric record, exact product decompositions, KMBs, contract JSONs, provenance, and checksums are in `/home/user/work/out/tv001_step5000_full/`.
- Two further slower QAT Adam runs (`lr-angle=2e-6`, TV 0.001/0.005) completed and are reviewed in Milestone 24.

## Claims table (updated)
| Claim | Evidence level | Evidence |
|---|---|---|
| Address-TV lowers compliant loader cost | False for tested checkpoints | Corrected exact emitter price is 18,300 Toffolis/pass; ANF and distinct-word signals are worse/no better |
| TV refit yields a quantized accuracy-feasible checkpoint | False for four screened alpha values | 40/40 one-body-refreshed checkpoints fail at least one 20 mHa gate |
| Straight-through QAT finds a lower-cost word table | False so far | The only two-body-feasible Adam checkpoint and both line-search runs change zero angle bytes |
| TV diagnostic loader set implements arbitrary-payload XOR | Pass | 15 emitted loaders; 8 trials × seeds 7171/8989; zero bad shots |

## Resource log (updated)
| Activity | GPU | Elapsed | Notes |
|---|---|---|---|
| Address-TV smooth refits, six 5,000-step runs | A100 `ga` | 312 s (0.087 GPU-hours) | Alpha 0.0005/0.001/0.005/0.01/0.05/0.1 |
| Straight-through quantization-aware runs, four completed | A100 `ga` | 191 s (0.053 GPU-hours) | Two Adam + two GD line-search; two slower Adam runs remain active |
| Corrected full-gauge TV checkpoint screens | CPU | Complete | 40 checkpoints; one-body refresh at each; no feasible table |
| Exact monomial decomposition + compliant emission | CPU | Complete | 15 loaders; exact 1,220-address self-check; 18,300 Toffolis/pass |
| XOR contract on TV diagnostic | CPU | Complete | Seeds 7171/8989 × 8 trials; all 15 loaders pass |
| GPU wall total to date | A100 `ga` | ~2,061 s (0.573 GPU-hours) | Approximate cumulative total including completed TV/QAT runs |

### Milestone 24 — slow quantization-aware refit and exact loader price

- Two slower straight-through QAT Adam runs (`lr-angle=2e-6`, TV 0.001/0.005) completed. Across 50 checkpoints per run, only 18 checkpoints per run remained within the two-body error gate, and none changed any of the 85,800 two-body angle bytes. The best feasible checkpoint was TV=0.001, step 1,100; after modulo-256 rounding and one-body refresh, the official word evaluator gives error_1=13.676378985 mHa, error_2=19.993433156 mHa, Lambda=282.821302674, E_gap=3.927333500, and lambda_eff=46.968534197. The refreshed submission differs from the current candidate at 2,102 word bytes, all in one-body rows.
- Exact split-rank decomposition plus the trusted compliant emitter produces 5,564 Toffolis/pass (128 qubits), versus 4,246 for the current best loader family. The emitted table passes the arbitrary-payload XOR contract at seeds 7171 and 8989, eight trials each, with zero bad shots. Official verification passes at salts `lead-dfj-1`, `slowqat-2`, and `slowqat-3`, all scoring 356,788,485.3804 (`T=17,790`, `Q=427`). This is fully verified but cost-negative.
- Applying the current candidate's affine address maps on loaders 2, 8, and 10 to this QAT table was attempted with the relaxed sequence planner. The first eight loaders cost 2,795 Toffolis versus 2,250 for those same loaders in the best family; loader 8 had no exact sequence plan within the 60-second limit. This bounded attempt is cost-negative and incomplete.

## Claims table (updated)
| Claim | Evidence level | Evidence |
|---|---|---|
| Slow QAT produces a quantized accuracy-feasible factorization | Official verify | Step 1,100; error1=13.6764, error2=19.9934 mHa; official PASS at three salts |
| Slow-QAT factorization is a cheaper angle-word table under the exact compliant emission | False for identity-map split-rank emission | 5,564 Toffolis/pass vs 4,246; 128Q; XOR contract passes at two seeds |
| Affine address maps improve the slow-QAT table's exact loader cost | False for tested exact plan | Loaders 0–7 total 2,795 Toffolis vs 2,250 in the current best family; loader 8 had no plan within 60 s |
| A different slow-QAT checkpoint improves one-body correction rank | False within 36 feasible checkpoints | 19 unique tables; correction rank total 762–790 versus 774 for the fully priced step-1,100 table; all flat ANF counts are 5.6–6.2% above baseline |

## Resource log (updated)
| Activity | GPU | Elapsed | Notes |
|---|---|---|---|
| Two slow straight-through QAT runs | A100 `ga` | ~107 s (0.030 GPU-hours) | TV .001/.005, lr-angle 2e-6; 100 checkpoints scored |
| Slow-QAT exact split-rank emission | CPU | ~4 minutes | 15 loaders, 128 qubits, 5,564 Toffolis/pass |
| Slow-QAT contract and official verification | CPU | ~1 minute | 2 contract seeds × 8 trials and 3 verifier salts |
| Slow-QAT affine-conjugated emission | CPU | ~2 minutes | Stopped at loader 8 after its 60 s sequence MILP returned no plan; first 8 exact loaders cost 2,795 Toffolis |
| Slow-QAT feasible-checkpoint scoring | CPU | ~10 minutes | Requantizes, one-body refreshes, and scores 36 checkpoints; all are error-feasible, 19 unique tables |
| One-body correction-rank screen | CPU | ~2 seconds | Exact GF(2) ranks across 77 y slices × 15 loaders for each distinct table |
| GPU wall total to date | A100 `ga` | ~2,208.5 s (0.614 GPU-hours) plus 2 active B=142 runs | Approximate cumulative total across TV/QAT and B=129 trials |

### Milestone 25 — full slow-QAT checkpoint and correction-rank sweep

- Requantized and refreshed all 36 checkpoints that had met the training two-body gate (18 from each of TV=0.001 and TV=0.005). All 36 pass the refreshed official word evaluator's two 20 mHa gates. The two runs produce 19 unique angle-word tables; at 17 checkpoint pairs the refreshed words are identical despite small floating-point parameter differences.
- Across the 36 scored outputs, changed angle bytes range from 2,066 to 2,105, and the exact 11-bit zero-filled ANF screen ranges from 611,696 to 614,944 terms, all above the current table's 579,012. Best by ANF is TV=0.001 step 1,900 (611,696 terms; lambda_eff=47.4677); best by lambda_eff is step 1,100 (46.9685; 612,628 terms). Neither improves both factorization and word-complexity screens.
- For the 19 unique tables, exact low-rank correction products on the first 76 one-body addresses total 762–790. The current fully priced step-1,100 table uses 774 such correction products before phase splitting. The minimum is step 400 at 762 products, but its lambda_eff is 47.3312, already worse than the current candidate. Two step-1,900 outputs also change 10 delta bytes outside the first 76 addresses; these are flagged separately and not ranked as pure one-body corrections.
- Fully emitted TV=0.001 step 400 through the trusted 128-qubit pipeline. After phase splitting and exact cleanup, all 15 loaders self-check and cost 5,338 Toffolis/pass, 226 fewer than step 1,100 but 1,092 more than the current best family. The official verifier passes at salts `lead-dfj-1`, `relaxed-jacobi-2`, and `relaxed-jacobi-3`, each with score 350,408,035.6382 (`T=17,470`, `Q=427`); the arbitrary-payload XOR contract passes at seeds 7171 and 8989, eight trials each. It is a diagnostic, not a candidate.
- Checkpoint-level metrics, angle-word byte deltas, ANF counts, and exact rank counts are saved in `/home/user/work/out/qat_slow_checkpoint_screen/summary.json` and `rank_summary.json`. Candidate word tables remain in the same directory for reproducibility.

## Claims table (updated)
| Claim | Evidence level | Evidence |
|---|---|---|
| Some slow-QAT checkpoint has lower flat ANF than the current angle table | False within screened feasible set | 36/36 outputs range 611,696–614,944 vs 579,012 baseline |
| Some slow-QAT checkpoint has a lower pure one-body rank-correction product count than step 1,100 | Exact rank screen + full pipeline | Step 400 has 762 vs 774 correction products; exact compliant emission is 5,338 Toffolis/pass, official score 350,408,035.6382, three-salt PASS, two-seed XOR PASS |

## Resource log (updated)
| Activity | GPU | Elapsed | Notes |
|---|---|---|---|
| Requantize and one-body refresh slow-QAT checkpoint sweep | CPU | ~10 minutes | 36 candidates; all pass word-error gates; 19 unique angle tables |
| Exact one-body correction-rank screen | CPU | ~2 seconds | 19 distinct tables; minimum rank correction count 762 products |
| Step-400 slow-QAT exact split-rank emission | CPU | ~4 minutes | 15 loaders, 128 qubits, exact all-address self-check; 5,338 Toffolis/pass |
| Step-400 slow-QAT contract and official verification | CPU | 47.7 seconds | 3 verifier salts and 2 contract seeds × 8 trials; all PASS |

### Milestone 26 — reduced-basis refit screen

- Built 10 B=129 starts by pruning 14 coefficient-vector columns per rank group. The best unrefitted subset is the per-group lowest-weight pruning at error_2=449.18 mHa, Lambda=298.09, E_gap=36.00, and lambda_eff=142.00; the other nine range from 459.17 to 830.15 mHa. This confirms the aggressive rank drop is not directly usable.
- Ran two independent 5,000-step A100 QAT Adam refits from the best and a randomized B=129 subset (`lr_angle=2e-5`, `lr_weight=2e-6`, TV=.001). Their continuous pair-space errors fell from .3793/.6234 Ha to .1686/.1900 Ha (best checkpoints .1686/.1716 Ha), still 8.4–9.5× over the 20 mHa limit. Corresponding lambda_eff values remain 60.94–63.82, far above the current 46.893. Neither run produced a feasible quantized checkpoint.
- Screened 10 B=142 subsets and 10 B=141 subsets. Lowest-weight per-group pruning is best in both sets: B=142 starts at error_2=54.886 mHa, lambda_eff=53.717; B=141 starts at 82.256 mHa, lambda_eff=60.961. Random subset choices are worse. The B=142 unrefitted error remains outside the gate, but it is the more promising continuation than B=129.
- Two A100 QAT refits ran from B=142 per-group-low-norm and shared-low-norm starts. After 5,000 steps, their best training error_2 values were .04775 and .04938 Ha (at step 100), and both drifted upward to .07914/.08932 Ha by step 5,000. These checkpoints remain over 2.3× above the 20 mHa gate.
- Two separated-update A100 runs tested the per-group-low-norm start. Optimizing only weights/offsets with angles fixed lowered error_2 from 54.9 to 42.8 mHa by step 5,000 (lambda_eff=48.19); optimizing only angles while freezing weights had best error_2=54.9 mHa at step 100 and ended at 88.1 mHa. Neither meets the accuracy gate.
- A lower-rate joint QAT continuation from the 42.8 mHa fixed-angle checkpoint briefly reached 41.0 mHa at step 2,100 and ended at 49.7 mHa after 10,000 steps; it did not meet the gate. A 50,000-step weight-only continuation from that best step-2,100 checkpoint completed with angles fixed. Error_2 decreased from 40.805 mHa at its first checkpoint to 34.416 mHa at step 50,000, while lambda_eff rose to 49.012; it never crossed 20 mHa.

## Claims table (updated)
| Claim | Evidence level | Evidence |
|---|---|---|
| B=129 can be pruned and recovered by 5,000-step QAT from tested starts | False for two tested starts | Best continuous error_2 is .1686 Ha; no checkpoint is accuracy-feasible |
| B=142 is a more promising start than B=129 or B=141 | Partial check | Best unrefitted error_2=54.886 mHa, versus .449 Ha at B=129 and 82.256 mHa at B=141 |
| Joint B=142 QAT meets accuracy limits | False for two tested starts | Best training error_2 values .04775/.04938 Ha; both rise during optimization |
| Frozen-variable B=142 QAT meets accuracy limits | False for two tested starts | Weight-only best .04280 Ha; angle-only best .05489 Ha |
| Lower-rate joint B=142 continuation meets accuracy limits | False | Best error_2=.04101 Ha at step 2,100; final=.04967 Ha |
| Long fixed-angle B=142 weight continuation meets accuracy limits | False | 50,000 steps; best/final error_2=34.416 mHa; final lambda_eff=49.012 |
| Exact coordinated deletion screen finds an accuracy-feasible B=142 start | False | Best unrefitted error_2=51.739 mHa; refreshed error_1=34.188 mHa |

## Resource log (updated)
| Activity | GPU | Elapsed | Notes |
|---|---|---|---|
| B=129 QAT multi-start | A100 `ga` | 147.5 s (0.041 GPU-hours) | Two independent 5,000-step jobs, both error-infeasible |
| B=142 joint QAT multi-start | A100 `ga` | 138.5 s (0.038 GPU-hours) | Two 5,000-step jobs; best continuous error_2 .04775 Ha |
| B=142 separated-variable QAT | A100 `ga` | 129.6 s (0.036 GPU-hours) | Two 5,000-step jobs; weight-only best .04280 Ha, angle-only best .05489 Ha |
| B=142 lower-rate joint continuation | A100 `ga` | 113.9 s (0.032 GPU-hours) | 10,000 steps; best error_2 .04101 Ha, final .04967 Ha |
| B=142 long fixed-angle weight continuation | A100 `ga` | 227.5 s (0.063 GPU-hours) | 50,000 steps from the best step-2,100 joint checkpoint; best error_2 .034416 Ha |
| GPU wall total to date | A100 `ga` | ~2,818 s (0.783 GPU-hours) | Cumulative completed runtime across TV/QAT and B-size trials |

### Milestone 27 — exact B=142 deletion scoring and long continuation

- The 50,000-step weight-only B=142 continuation ran on A100 `ga` in 227.5 seconds. From its first checkpoint at error_2=40.805 mHa, the best and final checkpoint reached 34.416 mHa; final lambda_eff was 49.012. The best value remains 14.4 mHa outside the acceptance gate.
- An exact leave-one-out pair-space formula evaluated all 8×143 possible single-vector deletions without full-verifier runs per deletion. It reproduces the official baseline and existing per-group-low-norm B=142 screens to floating precision. Coordinating one deletion per group with exact pairwise interactions selected rows `[127,111,95,127,127,127,79,111]`, reducing unrefitted error_2 to 51.739221971 mHa. 48 randomized starts from the 24 best unary deletions converged to the same pattern. After one-body refresh, the official word evaluator gives error_1=34.187655 mHa, error_2=51.739222 mHa, Lambda=283.31561, E_gap=5.08431, and lambda_eff=53.43295. The start is saved in `/home/user/work/out/b142_screen/exact_pair_subset.npz`; the screen code is `/home/user/work/out/tools/screen_b142_exact_deletions.py`.
- The independent Gram-space selector's B=142 start is worse at error_2=322.036 mHa and lambda_eff=75.625.

## Claims table (updated)
| Claim | Evidence level | Evidence |
|---|---|---|
| Fixed-angle B=142 weight-only continuation reaches the 20 mHa error_2 gate | False | 50,000 steps; final error_2=34.416 mHa |
| Exact deletion coordination makes the B=142 start accuracy-feasible | False | 51.739 mHa error_2; 34.188 mHa error_1 after refresh |

## Resource log (updated)
| Activity | GPU | Elapsed | Notes |
|---|---|---|---|
| B=142 fixed-angle weight continuation | A100 `ga` | 227.5 s (0.063 GPU-hours) | 50,000 steps; no feasible checkpoint |
| Exact B=142 deletion and pairwise-interaction screen | CPU | ~11 s | 1,144 single deletions; 48 coordinate-descent starts |
| Materialize B=142 subset and refresh one-body words | CPU | 21.3 s | Official word evaluator; error_1 34.188 mHa / error_2 51.739 mHa |
| Gram-space B=142 selector | CPU | <1 s | Error_2 322.036 mHa; negative |

### Milestone 28 — exact inactive-angle table emission

- Applied the best full-byte inactive-angle gauge table from the earlier 565,790-term ANF search to the current Jacobi148 `W`/`H2_I` factorization. The table changes 19,671 bytes versus the verified submission but preserves official word metrics: error_1=19.999997998 mHa, error_2=19.999999780 mHa, Lambda=282.807363720, E_gap=3.914898701, lambda_eff=46.893474278.
- The direct mixed y-z ANF decomposition planner plus trusted `emit_compliant.py` produced 15 exact 128-qubit loaders. Each has 1,140 retained products + 80 infrastructure Toffolis, totaling 18,300 Toffolis/pass versus 4,246 for the current family. The emitter's 1,220-address functional checks passed for every loader. This is a cost-negative pipeline result; its artifacts are under `/home/user/work/out/inactive_anf_signed_anneal/compliant_price/`.
- The 40-output low-rank planner's bounded run on loader 0 was stopped after 11m27s without a completed product plan. It had not found a plan through codimension 17 on its first 8-output block; no full-table price is claimed.

### Milestone 29 — alternate address split screen

- Replaced only the angle-word table in the Jacobi148 submission with its signed-gauge representation from `/home/user/work/out/gpu_refit_code/start.npz`. All official word metrics remain unchanged: error_1=19.999997998 mHa, error_2=19.999999780 mHa, lambda_eff=46.893474278. The signed table has bit7=bit6, enabling a 35-output clean-XOR decomposition while keeping arbitrary 40-bit payload semantics.
- For the q=5 split (5 low address bits, 39 high rows), a full scratch-free `tensorqrom` XOR build would use 58 infrastructure ANDs, well within the 77-qubit angle workspace. However, the 35-bit mixed-rank screen gives per-output rank 31 (versus 15 at q=4 and 19 at q=6). The exact planner spent about two minutes on loader 0 and found no plan through codimension 169 in its first 7-output block. This is an unfavorable bounded result; no q=5 circuit or cost is claimed.
- For q=3, the exact signed-word planner quickly finds 140 products on loader 0. The nominal infrastructure is 148 ANDs, for 288 Toffolis before any phase recomputation (the current loader 0 uses 297). But the split has 144 nonlinear high monomials, more than the entire 77-qubit workspace, so the monolithic circuit cannot fit. The other 11 current loaders already cost 275 Toffolis each, making the q=3 estimate worse than those unless a phase schedule both fits and substantially reduces products. No q=3 circuit has been emitted.
- Per-output mixed ranks across the 15 loaders are full and uniform for these screens: q=4 rank 15 (sum of per-output pair lower bounds 3,919), q=5 rank 31 (7,789), q=6 rank 19 (5,216). These ranks indicate the lower infrastructure of q=5/6 is unlikely to compensate for increased product counts. q=3 rank is 7, but its high-cache footprint is the workspace obstacle.
- The prior 40-output full-byte inactive-gauge low-rank planner was stopped after 11m27s on loader 0 without a complete loader result; three 8-output blocks had progress records. This is a bounded timeout, not an infeasibility proof. Its direct ANF price remains 18,300 Toffolis/pass.

## Claims table (updated)
| Claim | Evidence level | Evidence |
|---|---|---|
| q=5 alternate split yields a scratch-free loader below the q=4 cost | False so far | No plan through codimension 169; per-output rank rises 15→31 |
| q=3 split yields a lower compliant loader inside 128 qubits | Not established | 140 products + 148 nominal infra = 288 for k0, but 144 high-cache ANDs exceed workspace before phase scheduling |
| Full 40-output inactive-table planner produces a cheaper exact loader | Not found under bounded run | 11m27s on loader 0; no complete result |

## Resource log (updated)
| Activity | GPU | Elapsed | Notes |
|---|---|---|---|
| q=5 signed-gauge planner | CPU | ~2 minutes | Loader 0; 300 trials/codimension; no plan through codimension 169 |
| q=3 signed-gauge planner screen | CPU | 0.19 s | Loader 0, 140 products; no circuit because cache schedule exceeds workspace |
| Full 40-output inactive-table replan | CPU | 11m27s | Loader 0 incomplete; stopped after three block progress records and no completed price |

## Claims table (updated)
| Claim | Evidence level | Evidence |
|---|---|---|
| Full-byte inactive-gauge ANF savings lower exact compliant loader cost under direct monomial planning | False | 18,300 Toffolis/pass vs 4,246; all 15 exact emitted loaders self-check |
| Full-output low-rank replan prices the inactive-gauge table below 4,246 Toffolis/pass | Pending | Loader 0 search not yet complete |

## Resource log (updated)
| Activity | GPU | Elapsed | Notes |
|---|---|---|---|
| Direct mixed-ANF compliant emission | CPU | 22.8 s | 15 loaders, 128Q, 18,300 Toffolis/pass; all 1,220-address checks pass |
| Full 40-output low-rank replan | CPU | 11m27s | Loader 0 incomplete; stopped after three block progress records with no completed price |

### Milestone 30 — even-byte angle codebook screen

- Snapped every two-body angle to the nearest even signed-byte value and ran a joint straight-through A100 refit for 5,000 steps. The exact post-quantization and one-body-refreshed table remains infeasible: `error_1=32.076324 mHa`, `error_2=360.411577 mHa`, `lambda_eff=76.059868`. The training forward error_2 fell only from 417.541 to 355.665 mHa. This global codebook is rejected.
- The exact zero-padded 11-bit ANF total is 614,726, 6.17% above the current table's 579,012. The direct mixed y-z ANF planner plus trusted emitter produced 15 128-qubit exact XOR loaders at 1,140 retained products + 80 infrastructure Toffolis each: 18,300 Toffolis/pass versus 4,246. Every loader passed the emitter's 1,220-address exact check. The circuit family also passes the independent arbitrary-payload XOR checker at seeds 7171 and 8989 (8 trials, no bad shots). The official verifier fails at all three salts on the factorization metrics; this is not a candidate.
- An exact metric screen over all 75 individual edge columns found no column whose even-byte snap preserves error_2. The least disruptive was edge 51: 516 bytes changed and error_2 rises to 20.343620 mHa. A paired screen over each `(loader, word-position)` snapped the two columns needed to make that output LSB constant. No pair passes; the best is loader 14, word position 1 (edges 66 and 71), with 1,064 bytes changed and error_2=21.525191 mHa. A 5,000-step targeted refit of this pair reached 22.809 mHa at its best checkpoint; one-body refresh gives error_1=25.064 mHa and `lambda_eff=48.348`. A 10,000-step lower-rate continuation had best training error_2=21.978 mHa at its step 900; exact refresh remains outside the gate at error_1=24.107 mHa and error_2=21.978 mHa.
- A separate 5,000-step refit constrained only edge 51 to even codes. Its best checkpoint (step 700) after exact quantization and one-body refresh reaches error_1=18.141 mHa, error_2=20.721 mHa, and `lambda_eff=48.891`; it misses only the two-body error threshold by 0.721 mHa. The final checkpoint drifts to error_2=47.027 mHa.
- A 10,000-step Adam weight-only refit from the step-700 edge-51 table reached best training error_2=20.867 mHa at step 9,900. Exact one-body refresh gives error_1=21.310 mHa, error_2=20.867 mHa, and `lambda_eff=48.358`; still infeasible. A 150-iteration fixed-angle L-BFGS reduced error_2 to 20.651 mHa and `lambda_eff=46.905`; a 500-iteration continuation reached 20.628 mHa and `lambda_eff=46.909`. Both hit their iteration caps without crossing the error gate. Exact one-body refresh of the continued point gives error_1=16.116 mHa, error_2=20.628 mHa, and `lambda_eff=46.909`.
- Addresswise parity repair screens enforce a loader delta LSB of zero by changing only one member of each mismatching two-body angle pair by ±1 code. Across 140 all-even target variants, the best exact error_2 is 21.221 mHa (loader 14, word position 1, edges 71/66, 564 bytes changed). Across 140 all-odd target variants, the best is 25.517 mHa. No uniform-direction repair passes. The gradient-guided hybrid repair failed at error_2=26.061 mHa; derivative-sign and uniform ±1 edge-51 choices are also worse than nearest-even (20.650, 20.694, and 20.685 mHa). The least-bad single-edge screen remains 20.344 mHa, outside the gate.
- The global codebook package and exact diagnostics are at `/home/user/work/out/codebook_qat_code/`; exact column and pair screens are `even_edge_screen.json` and `even_pair_screen.json`.

## Claims table (updated)
| Claim | Evidence level | Evidence |
|---|---|---|
| Global even-byte angle grid can be refit inside the error gates | False | 5,000-step QAT; refreshed error_2=360.412 mHa |
| Global even-byte grid reduces exact compliant loader cost | False | Direct 128Q emission costs 18,300 Toffolis/pass vs 4,246 |
| An isolated full edge column or a loader output-bit pair can be even-snapped without refit | False | 0/75 single edges and 0/75 adjacent edge pairs pass error_2; best pair is 21.525 mHa |

## Resource log (updated)
| Activity | GPU | Elapsed | Notes |
|---|---|---|---|
| Global grid-2 angle QAT | A100 `ga` | 74 s (0.021 GPU-hours) | 5,000 steps; refreshed error_1 32.076 / error_2 360.412 mHa |
| Global grid-2 mixed-ANF emission | CPU | 22.8 s | 15 exact 128Q loaders; 18,300 Toffolis/pass |
| Grid-2 XOR contract | CPU | ~10 s | Seeds 7171/8989 × 8; all 15 loaders pass |
| Grid-2 official verifier | CPU | ~35 s | Three salts; each fails on error_1/error_2 limits |
| Exact single-column and paired-column metric screens | CPU | 109 s | 75 single edges + 75 loader/position pairs; none passes error_2 |
| GPU wall total to date | A100 `ga` | ~2,892 s (0.803 GPU-hours) plus selective pair refit | Completed cumulative estimate; selective job is tracked separately below |
| Selective even-grid QAT (edges 66,71) | A100 `ga` | 85.4 s (0.024 GPU-hours) | 5,000 steps; best refreshed checkpoint fails at 25.064/22.809 mHa |
| Selective-pair lower-rate continuation | A100 `ga` | 120.5 s (0.033 GPU-hours) | 10,000 steps from checkpoint 4,600; best refreshed error_2=21.978 mHa |
| Selective even-grid QAT (edge 51) | A100 `ga` | 76.1 s (0.021 GPU-hours) | 5,000 steps; best refreshed checkpoint error_1=18.141 / error_2=20.721 mHa |
| Selective even-grid Adam weight-only rescue (edge 51) | A100 `ga` | 128.4 s (0.036 GPU-hours) | 10,000 steps; exact refresh best errors 21.310/20.867 mHa |
| Selective even-grid fixed-angle L-BFGS rescue (edge 51) | A100 `ga` | 51.3 s (0.014 GPU-hours) | 150 iterations; training error_2=20.651 mHa |
| Fixed-angle L-BFGS continuation (edge 51) | A100 `ga` | 54.2 s (0.015 GPU-hours) | 500 iterations; training error_2=20.628 mHa |
| GPU wall total to date | A100 `ga` | ~3,408 s (0.947 GPU-hours) | Completed cumulative estimate; no active GPU jobs |
| Exact one-body refresh of L-BFGS continuation | CPU | ~30 s | Refreshed errors 16.116/20.628 mHa; still infeasible |
| Initial pair-error gradient for parity repair | A100 `ga` | 33.3 s (0.009 GPU-hours) | Completed; addresswise hybrid error_2=26.061 mHa, no useful repair |
| GPU wall total to date | A100 `ga` | ~3,441 s (0.956 GPU-hours) | Completed cumulative estimate across all logged runs |


### Milestone 31 — parity-repair closure and edge-51 exact compliant price

- Addresswise gradient-guided parity repair of loader 14 / word position 1 changed 564 angle bytes but increased exact `error_2` to 26.060728 mHa, despite its first-order gradient prediction. Edge-51 derivative-sign rounding gives 20.650077 mHa; uniform round-up and round-down give 20.694098 and 20.684899 mHa. These are all worse than the nearest-even edge-51 screen at 20.343620 mHa. The parity-guided branch is closed as negative.
- Fully priced the best fixed-angle L-BFGS continuation table (edge 51 even-snapped): after exact one-body refresh, `error_1=16.115966 mHa`, `error_2=20.627979 mHa`, `lambda_eff=46.9088795618`. The direct exact mixed y-z ANF planner and trusted compliant emitter produced 15 loaders, each at 1,140 retained products plus 80 infrastructure Toffolis, for 18,300 Toffolis/pass; all 1,220-address self-checks passed.
- Both arbitrary-payload XOR-contract runs pass all 15 loaders at 8 trials each (seeds 7171 and 8989, zero bad shots). The official verifier fails at all three salts (`lead-dfj-1`, `relaxed-jacobi-2`, `relaxed-jacobi-3`) specifically because `error_2=20.6280 mHa > 20 mHa`. This table is diagnostic only: it misses the accuracy gate and its compliant loader price is 4.31x the current 4,246-Toffoli/pass family. Exact package and evidence are at `/home/user/work/out/edge51_lattice_diagnostic/`; its 73-file manifest checks successfully.
- The best ready candidate remains the relaxed-affine/Jacobi148 family at cost 303,436,323.8334.

## Claims table (updated)
| Claim | Evidence level | Evidence |
|---|---|---|
| Gradient-guided addresswise parity repair reaches the error gate | False | Loader 14 / position 1 hybrid has error_2=26.061 mHa |
| Fixed-angle L-BFGS edge-51 table passes the two-body error threshold | False | Exact refreshed error_2=20.627979 mHa; all three official salts reject it |
| Edge-51 L-BFGS table has a cheaper compliant loader family | False | Exact direct emitter price 18,300 Toffolis/pass vs 4,246; all 15 loaders pass XOR contract at both seeds |

## Resource log (updated)
| Activity | GPU | Elapsed | Notes |
|---|---|---|---|
| Parity gradient and parity-repair CPU screens | A100 `ga` + CPU | 33.3 s GPU; CPU screens completed | Gradient-guided, derivative-sign, and uniform repairs all negative |
| Edge-51 exact mixed-ANF planning and compliant emission | CPU | 22.8 s | 15 exact 128Q loaders; 18,300 Toffolis/pass |
| Edge-51 XOR contract and three official salts | CPU | ~45 s | XOR PASS at 7171/8989; verifier FAIL at all salts on error_2 |
| Cumulative GPU wall time | A100 `ga` | ~3,441 s (0.956 GPU-hours) | Completed estimate across logged jobs |


### Milestone 32 — odd-byte lattice and q=3/q=7 split follow-up

- Exact-screened 225 one-edge odd-byte variants (uniform ±1 and toward-zero tie choice on each of 75 Givens edges). None passes `error_2≤20 mHa`. The best has `error_1=134.635 mHa`, `error_2=27.658 mHa`, and changes 543 angle bytes; odd-byte single-edge snapping is rejected. Full metrics and the five best diagnostic tables are in `/home/user/work/out/odd_edge_screen/`.
- Extended q=3 split planning from loader 0 to all 15 signed-gauge loaders. Product counts are 140, 140, 140, 140, 128, 121, 127, 132, 131, 122, 126, 122, 128, 130, and 130; with 148 nominal cache Toffolis per loader, the unphased estimate totals 4,177. This slightly undercuts 4,246 only on paper. The 144 high nonlinear monomials exceed the available cache; for loader 0, a greedy alternative dependency-tree screen still finds more than 73 high monomials needed by 128/140 individual product controls. No 128-qubit q=3 circuit or full exact loader price is claimed.
- Checked q=7 as a complementary split. Its unshared output ranks give 175 pair-products per loader and infra is 125, while the exact low-side control supports have median 85 nonlinear monomials per product, above the 72 slots remaining after the five high-side cache ANDs. Four low-cache groups `(32,32,32,24)` fit the hardware, but grouped search did not find a factor basis: first-block feature-space probes through target rank 700 returned no exact basis for their sampled relation spaces. A native grouped search ran over six minutes without completing the first block. The unrestricted 300-step shared planner found no basis at target rank 9 (108 s) or 10 (184 s); bounded one-step target probes likewise found none through rank 300. These are bounded failures, not impossibility proofs.
- q=8 has 248 infrastructure Toffolis per loader and a per-output rank-pair estimate of 70 products, giving a 4,770 total unshared estimate; it was not emitted because this estimate is already above the current 4,246 family and sharing would need to be unusually strong.
- The current validated candidate remains unchanged at cost 303,436,323.8334.

## Claims table (updated)
| Claim | Evidence level | Evidence |
|---|---|---|
| Odd-byte single-edge snapping gives a feasible factorization | False | 0/225 variants pass `error_2`; best error_2=27.658 mHa and error_1=134.635 mHa |
| q=3 all-loader unphased split beats the verified loaders inside 128Q | False as emitted; unphased screen only | 4,177 nominal Toffolis, but 148 nominal cache ANDs per loader exceed 77 workspace qubits |
| q=7 grouped split yields a compact exact feature basis in tested relation samples | Not found under bounded search | No first-block basis through target rank700 in one-restart probes; full relation planner found none at target rank9/10 |
| q=8 split beats 4,246 Toffolis/pass under unshared rank estimate | False under this screen | 4,770 nominal total including 248 infra and 70 per-output pair bound per loader |

## Resource log (updated)
| Activity | GPU | Elapsed | Notes |
|---|---|---|---|
| Odd-byte edge lattice exact metric screen | CPU | 178.7 s | 225 variants; 0 accuracy-feasible |
| q=3 all-loader product screens and high-support audit | CPU | ~31 s | 15 tables; 4,177 nominal unphased Toffolis; no 128Q circuit |
| q=7 feature-basis and grouped cache screens | CPU | ~17 minutes total | Multiple bounded methods; no exact full-loader decomposition |
| q=6/q=7/q=8 flattened rank screens | CPU | ~3 s | Per-output pair bounds and exact flattening ranks |
| Cumulative GPU wall time | A100 `ga` | ~3,441 s (0.956 GPU-hours) | No new GPU jobs in this milestone |

## Status
The accepted `CANDIDATE READY` package remains the relaxed-affine/Jacobi148 candidate. No additional candidate from the angle-lattice or alternate-split screens passed both the accuracy and compliant-loader-cost requirements. More q=3/q=7 exploration would require a new exact tensor-factorization approach; the current bounded planner variants have not produced an emit-ready basis.

### Milestone 33 — amplitude-masked loader don't-care screen (active)

- Re-read the updated lead assignment: price amplitude-based bit don't-cares at AREF 0.01/0.02/0.05, targeting at least 8% loader reduction with at most 5% free two-body bits. The exact formula is `nfree(row,t)=clip(floor(log2(AREF/|parent|)),0,8)` and the least-significant `nfree` bits are free.
- Added `/home/user/work/out/tools/screen_amplitude_dontcares.py`. It reconstructs `|parent|` at every quantized Givens step, maps each selected batch's bit-level mask to the loader delta table, checks the saved product decomposition exactly, and finds any linear combination of saved products whose changes are confined to free cells.
- Loader 0 has too few marked two-body bits to save a product at these thresholds: at AREF .01/.02/.05 the free fractions are 0.035%/.076%/.400%. Loader 9 is a useful second case: AREF .01 marks 3.78% (1,730/45,760) of its two-body output bits. AREF .02/.05 mark 7.08%/15.21%, above the requested 5% budget.
- The restricted-span nullspace has dimension zero for loaders 0 and 9 at all three AREF values; the existing saved products cannot be dropped unchanged, even though the truth table may change on the free cells.
- Choosing zero for each free delta bit at loader 9 / AREF .01 changes 868 delta bits and 467 angle bytes. Without a W/H2_I refit the exact word evaluator gives error_1=20.154264 mHa, error_2=20.010816 mHa, lambda_eff=46.893849, narrowly outside both error gates. Loader 0's same completion changes only six bytes and leaves its factorization metrics unchanged.
- Extended the mask screen to loader 12 / AREF .01, the next loader under the 5% two-body free-bit cap: 1,997/45,760 = 4.36% free. Zero completion changes 1,003 delta bits and 536 angle bytes, with error_1=20.166060 mHa and error_2=20.012049 mHa. Its 287 saved y/z and product features again have full rank on fixed cells for all 40 output bits; no existing-factor relation is available.
- Added `/home/user/work/out/tools/optimize_amplitude_dontcare_anf.py`, a deterministic 11-bit ANF anneal over only allowed loader-9 don't-cares (jointly toggling the duplicated sign bits when both are free). Across five fixed-seed starts (30k–200k proposals) at the same 3.78% free-bit fraction, the best exact zero-padded ANF count is 36,794 (from 40,114 under zero completion; −8.28%, and 2.14% below the original table's 37,600). That table changes 461 angle bytes but still misses error_1/error_2 at 20.149/20.011 mHa; it remains a screen, not a candidate.
- Loader 12's 200k-step ANF search reaches 37,274 terms from a 40,690-term zero completion; the untouched table has 37,558 terms (0.76% fewer than the annealed completion). Its changed table has 522 angle bytes and still misses at error_1=20.211240 mHa / error_2=20.013215 mHa.
- The exact 35-output relation planner gives loader 9 counts of 230 (zero completion), 229 (untouched baseline), and 230 (best 36,794-term annealed completion), each with an exact 40-bit check. All are above the saved exact 195-product basis; the 2.14% ANF reduction does not improve this planner's exact product count. Editing the loader-9 batch also changes loader 10's delta. Loader 10's saved table uses the affine-conjugate address path, so the plain `loader_spec.check_products` screen rejects its stored decomposition; its adjacent-loader cost is not priced by these runs.
- A stronger exact restricted-span check shows the 287 columns formed by the 92 free y/z functions and 195 saved products have full rank for every output bit on the specified cells (nullity 0 in all 40 bits). Thus their coefficients cannot be re-fanned to reduce products while respecting this mask; a gain needs new product factors.
- Tried the repository fixed-angle L-BFGS W/H2_I refit on the best loader-9 completion. It printed the initial error_2=20.010625 mHa, then was killed with exit 137 during JAX initialization on this 1.9 GiB CPU workspace; this is an environment resource limit, not evidence that the refit is infeasible. No refit candidate was produced.
- Added `/home/user/work/out/tools/optimize_amplitude_dontcare_pair_anf.py`, which anneals one angle batch against the combined ANF of its current and next delta loader. At loader 9 / AREF .01, 200k moves reduce combined loader-9/10 ANF from 75,636 to 72,842 (−3.69%), with each table lower (37,600→36,170; 38,036→36,672). The completion changes 218 angle bytes and has error_1=20.047571 mHa / error_2=20.003426 mHa.
- The first paired-ANF runs kept bit 6 and 7 flips joint when both cells were free, to preserve the signed-gauge subset. The paired-search tool now allows each amplitude-marked bit to flip independently; its full-mask result is recorded below.
- At loader 12 / AREF .01, the same joint objective reduces combined loader-12/13 ANF from 74,748 to 72,084 (−3.56%), with each table lower (37,558→36,310; 37,190→35,774). It changes 240 angle bytes and has error_1=20.037259 mHa / error_2=20.004663 mHa. These joint screens address the adjacent-loader ANF regressions from single-loader optimization, but both still miss the word-metric gates and neither has an exact product plan yet.
- Exact 35-output planning of the restricted paired loader-9 completion returns 232 products, exact 40-bit check PASS. That is 3 above the untouched table's same-seed generic plan (229) and 37 above the saved exact 195-product basis. The paired ANF gain does not transfer to the tested loader-9 product plan. Loader 10 uses an affine-conjugate address path; its new internal-coordinate planning input is prepared, but the loader-9 count already exceeds baseline and any net improvement would require an unusually large loader-10 saving.
- The 40-output exact relation planner completed for the single-target loader-12 anneal at 268 products, exact check PASS, versus the saved exact 195-product loader. The single-target table also raised the adjacent loader-13 ANF count. This closes that completion as a negative under the tested direct planner.
- The paired loader-12 completion with optimized padding plans at 260 products, exact check PASS, still 65 above its saved exact 195-product basis. The paired loader-12/13 completion is closed without a loader-13 plan: its loader-12 table alone is already far over baseline, and the remaining ANF improvement is not enough to justify the expensive adjacent run.
- The paired-ANF runs quoted above predate the now-broader independent-bit move set. A full-mask loader-9 run with independent free bit flips reached pair ANF 73,020 (−3.46%, worse than 72,842 from the restricted high-bit move set); its metrics are error_1=20.033168 / error_2=20.002579 mHa. It is still a valid completion, but it does not improve the ANF screen or pass the word-error gates.
- Applied the existing padding optimizer to both restricted paired completions. It lowers total 15-loader ANF from the zero-padding 579,012 to 523,212 (loader-9/10 completion) and 523,635 (loader-12/13 completion), while preserving all 1,220 valid rows. The untouched verified candidate's optimized padding score is 524,573, so the net ANF differences are only −0.26% and −0.18% respectively.
- Feeding the loader-9/10 paired completion's optimized padding into the 40-output exact planner gives 266 products, exact checker PASS, versus 270 for the untouched table under the same seed and planner. This is a 4-product (1.48%) improvement over that generic plan, but remains 71 products above the saved exact loader-9 basis (195), so it does not establish a lower compliant loader cost.

## Claims table (updated)
| Claim | Evidence | Result |
|---|---|---|
| AREF .01 masks at most 5% of loader-9 two-body bits | Exact mask count | 1,730/45,760 = 3.78% |
| Existing product rows can absorb the AREF .01 edits without new factors | Exact GF(2) restricted-span nullspace | False; nullity 0 for loaders 0 and 9 |
| Re-solving coefficients on saved loader-9 products can drop one under AREF .01 | Exact GF(2) rank on fixed cells | False; rank 287/287 for all 40 outputs |
| Zero completion is directly accuracy-feasible at loader 9 | Official word evaluator | False before weight refit; 20.154/20.011 mHa |
| ANF-optimized completions reduce the exact ANF count | Exact Mobius transform + bounded anneal | Loader 9: 37,600→36,794 (−2.14%); loader 12: 37,558→37,274 (−0.76%) |
| Zero-fill completion yields fewer loader-9 products | Exact 35-output plan + exact checker | False for the current decomposition comparison: 230 vs 195; exact plan valid but not emitted |
| Zero-fill completion lowers loader-9 products under the fixed relation planner | False | Zero-fill 230 vs untouched same-seed baseline 229; both exceed the saved exact 195-product decomposition |
| Loader-9 zero-fill or ANF completion lowers products under the fixed relation planner | False | 230/230 vs 229 untouched; saved exact plan is 195 products |
| Loader-12 zero completion is already accuracy-feasible | Official word evaluator | False; 20.166/20.012 mHa before refit |
| Loader-12 single-target completion has a lower exact product count | Exact 40-output plan + checker | False against saved decomposition: 268 vs 195 |
| Loader-12 paired completion with optimized padding lowers exact products | Exact 40-output plan + checker | False against saved decomposition: 260 vs 195 |
| Fixed-angle weight refit result for loader-9 ANF completion | Not produced | JAX process exited 137 after initial metric under the local 1.9 GiB memory cap |
| Joint ANF completion lowers the ANF screen for both adjacent loaders | Exact Mobius transform + 200k-step anneal | Restricted high-bit move set: loader 9/10 −3.69%, loader 12/13 −3.56%; paired loader 9 exact plan is 232 products vs saved 195 |
| Paired loader-9 completion lowers its exact product count | Exact 35-output plan + 40-bit checker | False against the saved decomposition: 232 vs 195; same-seed generic baseline is 229 |
| Optimized padding plus loader-9/10 paired completion lowers the generic 40-output plan | Exact plan + checker | True by 4 products vs same-seed untouched generic plan (266 vs 270); still 71 above saved exact 195 |

## Resource log (updated)
| Activity | Compute | Elapsed | Notes |
|---|---|---|---|
| AREF mask and saved-product nullspace screens | CPU | ~2 s | Loader 0 and 9; three AREF values each |
| Zero-completion exact word evaluation | CPU | ~10 s | Loader 9 misses limits slightly; no refit attempted yet |
| Loader-9 don't-care ANF anneal | CPU | 8.1 s | 30k proposals; 6.18% ANF reduction under 3.78% free mask |
| 35-output loader-9 exact relation replan | CPU | 478.7 s | Zero completion: 230 products; exact 40-bit check passes |
| 35-output loader-9 same-seed baseline calibration | CPU | 516.5 s | Untouched table: 229 products; saved exact decomposition has 195 |
| 35-output loader-9 ANF-completion replan | CPU | 465.6 s | Best 36,794-term ANF completion: 230 products; exact 40-bit check passes |
| Loader-12 AREF .01 ANF anneal | CPU | 18.0 s | 200k proposals; 37,274 ANF terms and 20.211/20.013 mHa word metrics |
| Loader-9 fixed-angle weight refit attempt | CPU | 26.5 s | JAX process exited 137 after initial metrics; no output checkpoint |
| Paired loader-9/10 ANF anneal | CPU | 17.6 s | 200k proposals; pair 75,636→72,842; word metrics fail by 0.048/0.003 mHa |
| Paired loader-12/13 ANF anneal | CPU | 17.2 s | 200k proposals; pair 74,748→72,084; word metrics fail by 0.037/0.005 mHa |
| Exact 35-output loader-9 plan of paired anneal | CPU | 433.4 s | 232 products; exact 40-bit check passes |
| Prepare affine-remapped loader-10 paired table | CPU | <1 s | Affine map from accepted emitter; all 1,220 internal addresses map to defined source rows |
| Exact 40-output loader-12 plan of single-target anneal | CPU | 961.1 s | 268 products; exact check passes; saved exact basis is 195 |
| Paired loader-9/10 full-mask ANF anneal | CPU | 10.3 s | 200k proposals, independent free-bit flips; pair 75,636→73,020 |
| Padding optimization on paired loader-9/10 and 12/13 tables | CPU | 0.3 s each | Total 15-loader ANF 579,012→523,212 and 523,635; valid words exact |
| Exact 40-output loader-9 paired plan with optimized padding | CPU | 57.1 s | 266 products; exact check passes |
| Exact 40-output loader-10 plan of paired anneal | CPU | 991.98 s | 283 products on affine-conjugated table, zero padding; exact check passes; saved exact basis is 195 |
| Exact 40-output loader-10 plan with optimized padding | CPU | 30.44 s | 276 products; exact check passes; saved exact basis is 195 |
| Exact 40-output untouched loader-9 plan with optimized padding | CPU | 102.1 s | 270 products; same 300-step seed; exact check passes |
| Exact 40-output loader-12 paired plan with optimized padding | CPU | 44.0 s | 260 products; exact check passes; saved exact basis is 195 |
| Loader-12/13 independent-bit pair anneal and exact plan | CPU | 26.8 s | 200k moves; pair ANF 74,748→71,918, but 287 exact products after padding; exact check passes; still above saved 195 |

## Next steps
1. Loader-9/10 paired completion is closed: its optimized-padding exact plans are 266+276=542 products, versus 195+195=390 in the saved exact decompositions.
2. Loader-12/13 independent-bit pair anneal also closes: a lower pair ANF did not yield a better exact plan (287 products vs 260 for the earlier restricted-move completion; both exceed saved 195).
3. Complete the all-loader AREF .02 table-only sweep, then investigate whether any remaining structure-aware compiler idea can beat the saved product bases without relying on signed-gauge scratch. Do not promote any table without a feasible refit, exact compliant emission, XOR contract, and three-salt official verification.

### Milestone 34 — full loader mask screen and affine adjacent prices (completed)

- Added `/home/user/work/out/tools/screen_amplitude_all_masks.py` to screen all 15 loaders without assuming their saved decompositions use the raw address basis. The earlier nullspace script correctly rejected loader 2's affine-conjugated decomposition; the table-only sweep records exact amplitude masks, zero completions, exact word-evaluator metrics, and zero-padded ANF counts for each batch.
- At AREF .01, meaningful masks (at least 1% of two-body bits: loaders 3–10 and 12) all fail the unchanged-weight error gate after zero completion. The four batches with the largest masks under the 5% cap—loaders 8, 9, 10, and 12 at 3.57%, 3.78%, 4.11%, and 4.36% free—raise the full 11-bit zero-padded ANF counts by 7.98%, 6.69%, 6.90%, and 8.34%, respectively. Loader 0 and 2 pass with negligible masks (0.035% and 0.052%); loader 1 misses narrowly.
- Loader-10's affine-conjugated exact plan for the loader-9 paired completion finishes at 283 products with zero padding and 276 with optimized padding; both plans pass the exact 40-bit truth-table checker. Its saved exact basis is 195 products. The adjacent loader-9 plan is 266 products under optimized padding, so the paired total is 542 versus 390 saved, closing this branch.
- The broadened loader-12/13 paired ANF search (independent flips of all marked bits) improves its pair total to 71,918 from 74,748 (−3.78%), but its exact optimized-padding loader-12 plan is 287 products, worse than 260 for the earlier restricted-move completion and 92 above the saved 195-product basis. The new table still fails error_1/error_2 at 20.0557/20.0045 mHa.
- AREF .05 zero completion is strongly negative: loaders 0 and 1 have only 0.40% and 0.45% free bits but errors of 20.886/20.061 and 20.830/20.076 mHa; higher-mask loaders exceed the 5% budget and miss errors by much larger margins. The full .02 sweep completed after a serial rerun; all loaders 0–7 under the cap miss at least one word-error limit.

## Claims table (updated)
| Claim | Evidence | Result |
|---|---|---|
| AREF .01 zero completion can pass accuracy at a useful ≤5% mask | Exact word evaluator + all-loader mask screen | False in tested tables: loaders 3–10 and 12 all miss when at least 1% of two-body bits are free; loader 0/2 pass only below 0.1% free |
| AREF .05 yields a ≤5% useful mask with unchanged weights | Exact word evaluator + all-loader mask screen | False: only loaders 0–2 stay under the cap, with 0.40–0.80% free; all fail metrics |
| Loader-9/10 paired completion lowers exact products jointly | Two exact plans + exact table checks | False: optimized-padding total 542 vs 390 saved products |
| Independent-bit loader-12/13 paired anneal lowers exact products | Exact 40-output plan + exact checker | False: 287 vs 260 for prior restricted completion and 195 saved |

## Resource log (updated)
| Activity | Compute | Elapsed | Notes |
|---|---|---|---|
| Full AREF .01 table-only mask/metric/planner-basis screen | CPU | 13.6 s | All 15 loaders; affine-conjugated decomposition assumptions avoided |
| Loader-10 affine exact plan, zero padding | CPU | 991.98 s | 283 products; exact check passes |
| Loader-10 affine exact plan, optimized padding | CPU | 30.44 s | 276 products; exact check passes |
| Loader-12/13 independent-bit pair anneal + padding + exact plan | CPU | 26.8 s | 200k proposals; 71,918 pair ANF; 287 products; exact table check passes |
| AREF .05 all-loader table-only screen | CPU | 17.7 s | All 15; all word metrics fail |
| AREF .02 all-loader table-only screen | CPU | 13.6 s | All 15; serial run after exit 137 under concurrent load |

## Next steps
1. AREF .02/.05 sweeps are complete in Milestone 35; none produced a directly feasible completion under the 5% free-bit cap.
2. Keep the accepted candidate unchanged. Any later compiler work must respect the arbitrary-payload XOR contract and beat the saved exact bases; signed-gauge scratch emitters are not valid evidence.

### Milestone 35 — AREF threshold sweep completed; product-basis pricing broadened

- The serial AREF .02 table-only screen completed for all loaders. Every batch fails the unchanged-weight word-metric gate after zero completion. Loaders 0–7 are within the 5% free-bit limit; loader 7 is the largest at 4.338%. Larger masks exceed the cap. Loader 3's zero completion is the only useful-magnitude AREF .02 screen with a smaller full 11-bit zero-padded ANF (40,890 vs 41,088, −0.48%), but it misses at error_1=20.499 mHa / error_2=20.032 mHa.
- Exact saved-product nullspace and fixed-feature-rank checks at AREF .02 on loaders 3–7 all return nullity zero for every output bit. Thus none of those existing product bases can be reduced by re-solving coefficients while keeping specified cells exact.
- The 40-output exact planner with optimized padding prices the loader-3 / AREF .02 zero completion at 296 products, with exact 40-bit check PASS, versus its saved exact 216-product basis. Its small ANF decrease does not transfer to a lower product count.
- Tested alternate output groupings on the loader-9 paired completion. Five-output groups produce 274 exact products and the `[7,7,7,7,6,6]` grouping gives 270, both worse than 266 under default 8-output groups; all completed plans pass exact 40-bit checks. A 10-output grouping did not finish: after 9:31 CPU it was still searching the third group at target rank 129, with completed groups at 57 and 114 products; the process was interrupted as a bounded negative because the partial plan already exceeds the 195-product saved loader and the group search was stalled.

## Claims table (updated)
| Claim | Evidence | Result |
|---|---|---|
| Any AREF .02 zero completion within the 5% budget directly passes word metrics | Exact word evaluator + all-loader screen | False; loaders 0–7 all miss at least one 20 mHa gate |
| Saved product factors can be deleted for AREF .02 masks on loaders 3–7 | Exact GF(2) nullspace and fixed-cell ranks | False; nullity 0 in all 40 output bits |
| Loader-3 / AREF .02 zero completion has fewer exact products | Exact 40-output plan + table checker | False; 296 vs 216 saved |
| Smaller output partitions improve the loader-9 paired exact plan | Exact plans + table checker | False; 5-output: 274 and 7/6-output: 270 vs 266 under 8-output groups |
| A 10-output partition beats the saved loader-9 exact basis | Bounded partial planner only | No: its first two groups used 57+114 products; full plan stalled in group 3 and was interrupted before exact table check |

## Resource log (updated)
| Activity | Compute | Elapsed | Notes |
|---|---|---|---|
| AREF .02 table-only mask/metric/planner-basis screen | CPU | 13.6 s | All 15 loaders; serial run |
| AREF .02 fixed-product nullspace/rank screens | CPU | ~7 s | Loaders 3–7; all ranks full |
| Loader-3 AREF .02 padded exact plan | CPU | 67.8 s | 296 products; exact check passes |
| Loader-9 paired completion, 5-output groups | CPU | 5.1 s | 274 products; exact check passes |
| Loader-9 paired completion, 7/6-output groups | CPU | 17.3 s | 270 products; exact check passes |
| Loader-9 paired completion, 10-output groups | CPU | 9:31 CPU, then interrupted | Third group target-rank search stalled; first two groups cost 57+114 products; no full plan or exact check |

## Next steps
1. Direct zero-completion AREF .01/.02/.05 screens and the tested output-grouping probes are closed: no unrefitted table passed word accuracy or beat its saved exact product basis. The paired AREF .01 table later passed after weight refit (Milestone 39), but remains cost-negative and unpriced after its one-body refresh.
2. Keep the verified candidate unchanged. A new loader experiment needs a distinct compliant synthesis idea; do not reuse the legacy signed-gauge scratch path.
3. Generic exact plans are table checks, not emitted circuits or XOR-contract evidence.

### Milestone 36 — five- and six-phase z-cache extension search (completed)

- Extended the relaxed z-cache MILP beyond the accepted 3/4-phase schedules. The earlier unseeded 25-second screen found loader 0 infeasible at P=2, 5, 6, and 8 under a target of one fewer compute (P=7 timed out); the other screened P=5–8 cases mostly timed out or proved the target infeasible.
- Added a highspy warm-start path that extends each saved phase plan by duplicate phases and supplies it as an exact feasible incumbent. At P=5, loaders 1 and 4 each retained 14 computes after 180 seconds. The other six 14-compute loaders (5, 6, 7, 9, 11, 14) also retained 14 after 90 seconds each; their best bounds were about 11.0001.
- At P=5, loaders 2, 8, and 10 retained 13 computes and HiGHS reported optimality, with bounds just above 13. Loaders 3, 12, and 13 retained 13 but timed out with bounds near 11.
- Retried those three unresolved 13-compute cases at P=6 for 60 seconds each. All retained 13; HiGHS bounds were 11.000113, 9.500175, and 11.000112 for loaders 3, 12, and 13 respectively. These are bounded negative results, not infeasibility proofs.
- Artifacts: `/home/user/work/out/warmstart_phase_search_14.json`, `warmstart_phase_search_13.json`, and `warmstart_phase_search_6phase.json`, with logs alongside. No new schedule was emitted or priced.

## Claims table (updated)

| Claim | Evidence | Result |
|---|---|---|
| P5 lowers the 14-compute schedule on loaders 1/4/5/6/7/9/11/14 | Warm-started MILP, bounded | False within 90–180 s per loader; each incumbent remains 14, bounds near 11 |
| P5 lowers the 13-compute schedule on loaders 2/3/8/10/12/13 | Warm-started MILP | False within bound: 2/8/10 proved 13 optimal; 3/12/13 timed out at 13 |
| P6 lowers loaders 3/12/13 | Warm-started MILP, 60 s each | No improvement found; all retained 13, time-limited |

## Resource log (updated)

| Activity | Compute | Elapsed | Notes |
|---|---|---|---|
| P5 warm-started loader 5/6/7/9/11/14 MILPs | CPU | ~9 min | 90 s solver limit per instance plus exact need construction; no lower incumbents |
| P5 warm-started loader 2/3/8/10/12/13 MILPs | CPU | ~4 min | 60 s solver limit per instance; 2/8/10 optimal at 13, rest timed out |
| P6 retries for loader 3/12/13 | CPU | ~3 min | 60 s solver limit per instance; no lower incumbents |

### Milestone 37 — nonlinear low-address coordinate screens (completed)

- Screened all 12 single-Toffoli reversible maps of the four low address bits against loader tables. For loaders 0–14, the union of required z monomials stayed at 11 while product-support sums rose; examples include k0 528→635, k1 544→696, k4 453→576, and k14 447→535.
- Sampled 1,024 affine input maps composed with all 12 Toffoli maps in both orders on loaders 0, 1, 4, 5, 10, and 14. Every best sampled product-support sum exceeded its affine baseline; for example k0 528→675 and k10 526→538. This is a sampled support screen, not an exhaustive search over arbitrary nonlinear permutations or an emitted-cost proof.
- Artifacts: `screen_nonlinear_zmaps.py`, `screen_affine_toffoli_zmaps.py`, `nonlinear_z_screen.json`, and `affine_toffoli_z_screen.json` under `/home/user/work/out`.

### Milestone 38 — paired AREF .01 completion priced through compliant emission (completed)

- Compiled the best paired loader-9/10 AREF .01 completion to compliant KMBs. Loader 9 costs 349 Toffolis (`t=266`, infra 83, 128 qubits); loader 10 costs 356 (`t=276`, infra 80, 127 qubits), using the accepted affine address map and an exact truth-table self-check. The pair adds 150 Toffolis/pass over the accepted candidate's 278+277.
- The paired completion has `error_1=20.047571` and `error_2=20.003426` mHa before refit, so it fails the accuracy gate narrowly. The exact-pre-refit diagnostic package's 15 loaders pass XOR-contract checks for both seeds 7171 and 8989, 8 trials each, with zero failures. This does not convert the inaccurate table into a candidate.
- Full experiment files, source notes, and hashes are in `/home/user/work/out/amplitude_pair9_compliant_diagnostic/`. The exact pre-refit totals are in `price.json`; XOR results are in `xor_contract_seed7171.log` and `xor_contract_seed8989.log`.

## Claims table (updated)

| Claim | Evidence | Result |
|---|---|---|
| Paired AREF .01 completion reduces total compliant loader Toffolis | Exact compliant emission + baseline comparison | False: loaders 9 and 10 add 150/pass (349+356 vs 278+277) |
| Pre-refit diagnostic KMBs satisfy the arbitrary-payload XOR contract | XOR contract | PASS: all 15 loaders, 8 trials at each of two seeds; zero bad words/phases/selections/work |
| Pre-refit paired table passes word-error limits | Official `evaluate_words` | False: 20.047571/20.003426 mHa |

## Resource log (updated)

| Activity | Compute | Elapsed | Notes |
|---|---|---|---|
| Emit exact compliant k9/k10 diagnostic loaders | CPU | <10 s | Exact product check, affine self-check, 128-qubit cap |
| XOR-contract diagnostic package | CPU | <1 min | All 15 loaders × 8 trials × two seeds |

### Milestone 39 — low-memory fixed-angle weight refit (completed)

- The earlier JAX fixed-angle L-BFGS attempt exited 137 under the small CPU memory limit. Reused the repository's exact NumPy `WeightProblem`/L-BFGS implementation instead. The legacy one-body refresh imports an unused training module, so `refit_pair9_numpy.py` injects only the matching ordered-Givens JAX decoder and preserves accuracy-feasible outputs even when their `lambda_eff` increases.
- With loader-9/10 two-body words fixed, the retained refit gives `error_1=6.201843` mHa, `error_2=19.998049` mHa, `E_gap=3.916907`, and `lambda_eff=46.907603`. An independent call to the official `evaluate_words` routine reproduces these values and confirms an in-domain metric pass. Relative to the accepted candidate's `lambda_eff=46.893474`, this is worse by 0.014129.
- The weight refit refreshes one-body angle rows, so all loader delta tables can change. Since those refreshed tables have not been re-emitted, the pre-refit 4,396-Toffoli/pass total cannot be assigned to the retained refit. The unchanged two-body word tables retain the exact k9/k10 counts, already +150/pass; no official verifier or XOR-contract claim applies to the refitted NPZ.
- The retained diagnostic output is `refit_weights_feasible_kept.npz`, metric record `refit_word_metrics.json`, and tool `out/tools/refit_pair9_numpy.py`. The experiment folder has a SHA256 manifest.

## Claims table (updated)

| Claim | Evidence | Result |
|---|---|---|
| Fixed-angle NumPy refit clears both word-error gates for the paired completion | Official `evaluate_words` routine | True: error_1=6.201843 mHa, error_2=19.998049 mHa; not official circuit verification |
| This refit improves `lambda_eff` | Official `evaluate_words` routine | False: 46.907603 vs 46.893474 for the accepted candidate |
| Refitted table retains the pre-refit whole-family KMB package | Not checked; angle rows changed | False as a claim: fresh compliant emission and XOR checks are required |

## Resource log (updated)

| Activity | Compute | Elapsed | Notes |
|---|---|---|---|
| Fixed-angle NumPy weight refit and one-body refresh | CPU | ~3 min for retained run | 7 L-BFGS iterations; refreshed one-body rows; metric output independently reproduced |
| Accepted candidate SHA256 manifest verification | CPU | <1 s | Every manifest entry returned `OK` |

### Milestone 40 — tighter AREF .005 mask screen (completed)

- Ran the exact table-only evaluator and full zero-padded 11-bit ANF screen for all 15 loaders at AREF .005. Loaders 0, 1, and 2 pass with free-bit fractions of 0.035%, 0.070%, and 0.052%; their ANF changes are −0.20%, +0.01%, and −0.18%.
- Every loader 3–14 misses at least one accuracy gate. Loader 3 has the best nontrivial ANF decrease (−0.24%) with a 0.852% free mask, but its `error_2=20.000122` mHa exceeds the limit. Other larger masks raise full zero-padded ANF by 2.4–8.2% and/or miss `error_1`.
- This tighter threshold does not justify exact emission or another refit run under the lead's >=8% loader-reduction target. Table-level results are in `/home/user/work/out/amplitude_aref005_screen/table_only_screen.json`.

## Claims table (updated)

| Claim | Evidence | Result |
|---|---|---|
| AREF .005 creates a direct accurate completion with a meaningful free-bit fraction | Exact table metrics + full 11-bit ANF screen | False for all loaders: 0–2 pass only below 0.1% free; loaders 3–14 fail a word-error gate |
| Loader-3 AREF .005 mask has a useful screen gain | Exact table metrics + full 11-bit ANF screen | No: 0.852% free and −0.24% ANF, but error_2=20.000122 mHa |

### Milestone 41 — refitted-table all-loader ANF screen (completed)

- Applied a full 2,048-address, 40-output Möbius transform to all 15 delta loaders of the retained paired AREF .01 weight refit, with addresses 1220–2047 set to zero.
- Total terms rise from 579,012 for the accepted word table to 615,530 for the refit, a net +36,518 (+6.31%). Loaders 0 and 3 fall by 120 and 276 terms; loaders 4–14 each rise by 3,028–3,732 (+8.0–9.9%).
- Audit correction: `screen_amplitude_all_masks.py` used `replan40.anf_tensor40`, which truncates high-y Möbius coefficient rows above 76. Those earlier AREF .01/.02/.05 table-only counts were a planner-basis screen, not the complete zero-padded 11-bit ANF. This full transform was recomputed for .01, .02, .05, and .005; the word metrics and exact product/emitter results in the prior milestones are unchanged. Corrected records are `full_anf_screen.json` in each amplitude-screen folder.
- This remains an ANF screen rather than a product plan or cost proof, but combined with the exact +150 Toffolis already measured on loaders 9/10 it gives no reason to re-emit the full refreshed table. Full per-loader figures are in `amplitude_pair9_compliant_diagnostic/refit_all_loader_anf.json`.

## Claims table (updated)

| Claim | Evidence | Result |
|---|---|---|
| Refitted table's one-body refresh gives a cheaper ANF loader family | Full 11-bit zero-padded Moebius transform | False as a screen: 615,530 vs 579,012 terms (+6.31%); loaders 4–14 rise by 8.0–9.9% |

## Resource log (updated)

| Activity | Compute | Elapsed | Notes |
|---|---|---|---|
| Exact ANF screen of all 15 refitted loader tables | CPU | <1 s | Full 11-bit zero-filled padding; 36,518 more terms than accepted candidate |

## Resource log (updated)

| Activity | Compute | Elapsed | Notes |
|---|---|---|---|
| All-loader AREF .005 table-only screen | CPU | 9.8 s | Exact word metrics and masks; full ANF recomputed in Milestone 41 |

### Milestone 42 — amplitude-mask mixed-tensor rank follow-up (completed)

- Tried to use the AREF .01 amplitude don't-cares on loader 9 (paired batch also affects loader 10) to force two left-null vectors in each 8-output mixed y/z tensor. The diagnostic solve found no feasible group in its bounded trials; rank sums stayed 380 for each loader and no angle bytes changed.
- The resulting completion still passes the official word-metric routine (`error_1=19.999997998`, `error_2=19.999999780`, `lambda_eff=46.893474278`), but it produces no rank benefit or loader-cost evidence. Combined with the earlier rank-ANF screen, this closes the tensor-rank use of the mask for this branch.
- Artifacts: `out/amplitude_force_rank_k9_diag/rankdef_result.json`, `out/amplitude_force_rank_k9_smoke/`, and `out/tools/force_dc_tensor_rank.py`.

### Milestone 43 — linear output-basis exact planner follow-up (completed)

- The 30,000-move output-basis search for loader 9 reduces the zero-padded ANF count from 37,600 to 34,830 (−7.367%). Because the basis map is invertible, it preserves the set of possible product fanout vectors; the lower ANF is therefore only a proxy change.
- Completed the 40-bit replan with the prior heuristic planner at 300 steps and exactly checked the resulting product table on all defined loader addresses. This plan uses 265 products versus 195 in the accepted loader-9 decomposition (+70, or +35.9%). It is not a lower-bound proof, but the measured plan is already uncompetitive before emission infrastructure, so no KMB or XOR run was warranted.
- Artifacts: `out/output_basis_k9_s1/output_basis_search.json`, `out/output_basis_k9_s1/replan40_complete/result_k9.json`, `decomp_k9.npz`, and `out/tools/search_output_linear_basis.py` / `replan40.py`.

### Milestone 44 — 331-tree quantization screen (completed)

- Evaluated 331 rooted candidate trees (baseline plus 330 alternatives) at the current 8-bit quantization. The baseline remains best at `error_2=19.999999780` mHa; no alternative improves the accuracy-feasible table.
- A high zero-word count alone was misleading: the maximum is 40,353, while the best-ANF alternatives among the top error candidates have much larger error and ANF totals (e.g. `recursive_0119`: 170.954 mHa and 612,916 ANF terms versus baseline 579,012).
- Artifact: `out/tree_quantization_300/tree_search_result.json`; elapsed 266.773 s.

### Milestone 45 — accepted-candidate verification audit (completed)

- Rechecked every entry in the accepted candidate's `SHA256SUMS`; all 89 listed artifacts match. The three stored official-verifier records (`lead-dfj-1`, `relaxed-jacobi-2`, `relaxed-jacobi-3`) each report PASS, identical cost `303436323.83338577`, and the same submission hash.
- Both stored XOR-contract records report `all_ok=true` for all 15 loaders at 8 trials each (seeds 7171 and 8989). This is a checksum/evidence audit of the recorded runs, not a new verifier execution.
- Candidate remains `/home/user/work/out/candidates/relaxed_affine_jacobi148_k0_k2_k8_k10`; no newly tested table meets a promotion gate.
