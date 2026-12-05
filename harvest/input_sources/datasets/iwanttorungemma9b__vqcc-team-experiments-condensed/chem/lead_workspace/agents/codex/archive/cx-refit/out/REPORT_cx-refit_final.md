CANDIDATE READY: /home/user/work/out/candidates/refit_final score 305857340.7713960409 (official PASS: empty, robust-a, robust-b)

# cx-refit report

## Executive summary
Continuous-weight-only refit improves lambda_eff from 47.184697373048 to 47.183554318313 and score from 305864750.3802 to 305857340.771396: gain 7409.608804 (0.0024225%). Candidate is a copy of bundle/current_best, with only W and H2_I changed in submission.npz. U, angle_words, all other NPZ arrays and all 15 loaders are unchanged. T_total=15181 and Q=427 are unchanged. Local optimization only; no global-optimality claim.

## Claims table with evidence level
| Claim | Evidence level | Evidence |
|---|---|---|
| Final score and all accuracy gates pass | official-verify | candidates/refit_final/verify_empty.json, verify_robust-a.json, verify_robust-b.json |
| All loaders byte-identical to current_best | exact byte/hash check | package_verify.py assertions and candidate SHA256SUMS |
| Only NPZ W and H2_I changed; U/words fixed | exact array check | package_verify.py and finalize_report.py assertions |
| Gram evaluator agrees with full residual evaluator | numerical test | fast_engine_test.log; ten perturbations, c2 difference <5.65e-13, gradient difference <2e-14 |
| Prefix gauge kernel matches public pair objectives | numerical test | fast_gauge_extended.log; 1000 dense/sparse/tied comparisons, max difference 7.28e-12 |
| Further slack-spending gain predicted by multipliers | estimate only | continuation_results.json; not a bound or guaranteed gain |

## Methods
Started with James Barlow (manwithacat)'s Apache-2.0 dfthc_refit v1.1.1, out/refit_public.py, unchanged. It reconstructs the angle words through unmodified official evaluate_circuits; baseline NPZ words matched exactly. It projects L-BFGS onto the error_2/gap constraint manifold, optionally holds error_1, handles zero-weight coordinates and small h1 eigenvalue kinks, and performs per-rank orthogonal column gauge sweeps. The public code credits anazemcev's projected L-BFGS work. Related algebra follows supplied earlier refit.py; Lera's public refit pipeline is also credited.

First ran four 300-evaluation free-e1 rounds with gauge. Increased Gauss-Newton retraction limit from 8 to 32 for continuation (out/refit_engine.py; official verifier untouched). Added an equivalent precomputed-Gram error_2 evaluator (out/refit_fast_engine.py): ||X.T X-T||_F^2 = ||X X.T||_F^2 - 2 tr(X T X.T) + ||T||_F^2, with fixed PB contractions. A start-value correction calibrates cancellation against the full evaluator. Gradient evaluations measured ~0.0225 s vs ~0.52 s. A prefix-sum sign-event implementation accelerates gauge pair minimization (~16x microbenchmark). Each selected angle is evaluated directly; every promoted weight point is evaluated by official math.

Long free-e1 refits and stepped e1 equalities then explored e1 from 13 to 19.5 mHa, followed by releasing e1. Smaller 0.25 mHa steps bypassed retraction failures of larger jumps. Higher-e1 equality points sometimes worsened the objective, but the subsequent free refit improved the incumbent. Targets used error_2=19.99999 mHa and gap=floor+1e-6. Candidates are explicitly copied from current_best and packaged by out/package_verify.py; official verification is sequential to limit RAM. Code and all intermediate checkpoints are retained.

## Results
| Candidate | lambda_eff | Score | Evidence |
|---|---:|---:|---|
| refit_free4 | 47.184314563475 | 305862268.898726 | official-verify PASS x3 |
| refit_fast0 | 47.184043499997 | 305860511.787464 | official-verify PASS x3 |
| refit_e13 | 47.183983900770 | 305860125.448171 | official-verify PASS x3 |
| refit_e15p5 | 47.183661707049 | 305858036.896004 | official-verify PASS x3 |
| refit_continued | 47.183583055348 | 305857527.053100 | official-verify PASS x3 |
| refit_final | 47.183554318313 | 305857340.771396 | official-verify PASS x3 |

Final official metrics:
- error_1 = 0.0184510359594422 (cap 0.02; margin 0.00154896404).
- error_2 = 0.0199999899954767 (cap 0.02; margin 1.00045233e-08).
- E_gap = 3.91489900452507 (strict floor 3.914898; margin 1.00452507e-06).
- Lambda = 286.292728079813.
- submission.npz SHA256 = 730bacc7c9bfa9ad797446b4596726d2edc8bb3f9157fdba4babf67023d77882.

Full chronological milestone notes are in MILESTONES.md. All exact-math continuation stages, including worse points, are in continuation_results.json. Verification JSONs stay beside their respective candidates. The existing lead-provided exhaustive loader proof transfers because loaders are byte-identical; this run additionally performs the requested three salted official checks for each promoted candidate.

## Negative results
Initial baseline gauge was already nearly locally optimal (<5e-10 Lambda_2 per rank after twenty Jacobi sweeps). Gauge alone produced much less gain than refitting and continuation. The default eight-step retraction failed even modest explicit e1 targets; thirty-two steps plus smaller increments succeeded. Coarse e1 jumps above 13 and 15.5 mHa failed retraction; these are optimizer failures, not infeasibility proofs. Forcing all available error_1 slack did not monotonically lower lambda_eff. Free refits often stopped at L1/eigenvalue kinks with backtracking exhausted; KKT diagnostics do not certify a global optimum. First prefix-kernel draft failed tied entries and was excluded until corrected and tested. Two concurrent reference-model/verification combinations exited 137 from memory pressure; saved candidates were unaffected, and subsequent jobs ran sequentially.

## Resource log
Started 2026-11-04 20:40 UTC; report finalized 2026-11-04 21:38 UTC. Reused venv_ready (Python 3.13.18, kickmix, NumPy 2.5.4, SciPy 1.18.1), installed CPU torch 2.15.0. One BLAS/torch thread per optimizer. Observed steady optimizer RSS ~0.75–0.82 GB; concurrent setup/official checks caused two exit-137 events, so final experiments and verifications are sequential. No paid external compute, Kaggle publishing, verifier edits, or reference-data edits. LEAD_NOTES re-read after every observed mtime change (21:10, 21:18, 21:30 updates).

## Next steps
Lead can independently re-verify refit_final and merge its submission.npz with compatible loader improvements. All weights are independent of circuit salt, and no circuits or angle words changed. If more runtime is allocated, use the fast evaluator to test other continuation paths or better handling of kink transitions; do not infer that the remaining multiplier estimate is attainable. RUNS.md documents commands and checkpoint ancestry.
