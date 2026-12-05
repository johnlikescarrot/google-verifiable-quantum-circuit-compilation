# inv-rot research report

**NO CANDIDATE READY.** These screens use the locally available `syed_hoist` base, which passed the unmodified full-domain verifier at two salts. The latest lead note reports a newer team best, `syed_hmr_carry_cache_v1` (96,585.74 / 96,585.63 at two salts), but that artifact is not present in this workspace, so I cannot compare its phase features directly. On the locally verifiable base, all single-angle fixes, pair merges, low-stream deletions, global bias offsets, feature-15 deletion plus bias offsets, and odd-eighth carry screens failed to produce a cost improvement.

## Executive summary

The local model base is Syed's public invsqrt circuit with Sol-B's terminal-measurement hoist. Its 41 arbitrary rotation angles match the recovered model exactly. I encoded all 41 feature bits into one probe phase and matched the feature vector and base phase for all 3,133,452 inputs under three simulator seeds, validating the recovered model against `syed_hoist`. The newer carry-cache candidate is not available here, so transfer of these rotation screens to it remains unverified.

Completed searches on that model include every single-angle Clifford+T value modulo 2, equal-angle and all nonzero Clifford+T gap merges for every disjoint feature pair, the odd-eighth feasibility condition for all features, accumulator-bias offsets through ±256, and single-angle deletion refits for all 26 low-stream features. All 384 wider bias offsets had nonpositive exact margin; all 686 nonzero Clifford+T gap LP upper bounds, all 26 deletion LP upper bounds, and all 513 feature-15-plus-offset LP upper bounds were negative. The current rotation-only and global-bias avenues have no candidate on the locally available model.

## Claims table

| Claim | Evidence level | Evidence |
|---|---|---|
| `syed_hoist.kmb` passes the unmodified verifier at two local salts, 1 shot per x | official-verify | `rot_search/verify_syed_hoist_a.json`, `verify_syed_hoist_b.json`; both cover 3,133,452 inputs |
| The 41 arbitrary angles in `syed_hoist` match the recovered model exactly | exact file comparison | `rot_search/syed_angle_order_check.json` |
| All 41 phase features and the base phase match the recovered model on the complete domain under three seeds | full-domain simulator probe | `rot_search/syed_feature_probe_result_seed1.json` through `_seed3.json`; 0 mismatches in every run |
| Every individual angle fixed to any quarter-turn value modulo 2 fails to retain positive margin | full-domain LP upper-bound screen | `rot_search/all_quarter_grid_single_angle_syed_wide.json`; 328 cases, 324 negative upper bounds and 4 infeasible LPs; best upper bound −1.6527 × 10^-12 turns |
| Equal-angle merge fails for all disjoint feature pairs | full-domain LP upper-bound screen, corrected units | `rot_search/disjoint_tie_lp_syed_corrected.json`; 98/98 cases negative; best upper bound −1.4618 × 10^6 × 10^-12 turns |
| Exact ±1/4 gap merge fails for all disjoint feature pairs | full-domain LP upper-bound screen, corrected units | `rot_search/disjoint_tdiff_all_pairs_syed.json`; 196/196 cases negative; best upper bound −2.1014 × 10^10 × 10^-12 turns |
| Tested odd-eighth and carry merges on sparse features fail | full-domain LP upper-bound screen | `rot_search/mergecarry_14_40_eighth.json`, `odd_eighth_pair_14_40*.json`, `odd_eighth_sparse_pairs_syed.json`, `equal_eighth_carry_pairs_syed.json`, `odd_eighth_negative_gap_syed.json`, `all_odd_eighth_gaps_14_40.json`; all 45 recorded cases negative |
| Bias offsets ±17..64 do not retain positive margin after angle refitting | full-domain numeric refit | `rot_search/accumulator_bias_wide_results.json`; 96 offsets, 0 positive margins; best was offset +18 at −4.2521 × 10^-8 turns |
| Bias offsets ±65..256 do not retain positive margin after angle refitting | full-domain numeric refit and exact angle reevaluation | `rot_search/accumulator_bias_256_results.json`; 384 offsets, 0 positive margins; best was offset +66 at −2.4133 × 10^-7 turns |
| All nonzero Clifford+T angle gaps for every disjoint feature pair fail | full-domain LP upper-bound screen, corrected units | `rot_search/disjoint_tdiff_all_pairs_syed.json` and `rot_search/disjoint_gap_grid_2_to_6_syed.json`; 686 cases across all seven nonzero quarter-turn gaps, all negative |
| Feature-15 deletion combined with accumulator offsets −64..64 fails positive-margin screen | full-domain refit and exact phase reevaluation | `rot_search/delete15_bias_sweep_syed.json`; 129 offsets; best exact margin −2.6939 × 10^-11 turns at +3; best LP upper bound −2.9664 × 10^-12 at 0 |
| Feature-15 deletion combined with all accumulator offsets −256..256 fails | full-domain refit and exact phase reevaluation | `rot_search/delete15_bias_sweep_syed.json`, `rot_search/delete15_bias_sweep_syed_wide.json`; 513 offsets, no positive margins; best exact margin −2.6939 × 10^-11 turns at +3 |
| Full-support odd-eighth pair-merge prerequisite fails | full-domain LP screens and positive-margin feasibility retries | `rot_search/odd_eighth_single_angle_syed.json`, `rot_search/odd_eighth_positive_feasibility.json`; only feature 14 fixed to 1/8 is feasible, and all four solver-inconclusive cases are infeasible at nonnegative margin |
| Single deletion of every low-stream angle fails positive-margin screen | full-domain LP upper-bound screen | `rot_search/delete_all_low_stream_syed.json`; 26/26 negative; best upper bound −2.3634 × 10^-12 turns for feature 15 |

## Methods

The exact integer model in `bundle/sol_decomp/builder/numeric_model.py` supplies the 41 phase features for all 3,133,452 inputs. I checked those features against `syed_hoist` by adding 41 distinct dyadic angle probes and decoding the resulting phase delta, then comparing both the feature code and baseline phase over the full domain under three seeds.

Angle screens use cutting-plane LPs with an ideal free phase bias and complete-domain separation in chunks. The corrected pair-equality constraint converts half-turn angle differences to phase-turn variables by dividing by two. For full-support two-bit pairs, a one-arbitrary-rotation XOR/AND decomposition with exact Clifford+T corrections requires either one coefficient itself be exact Clifford+T (covered by the single-angle grid) or a nontrivial coefficient be an odd-eighth angle; the full-feature feasibility sweep found only feature 14 at 1/8 feasible, with no feasible partner. Bias screens refit all 41 angles and reevaluate the exact 128-bit phase model. The verifier sets one uniform synthesis epsilon from the minimum phase margin and rotation count, so allocating different epsilon values to individual rotations cannot lower its reported cost. The official verifier was not modified.

## Results

### Locally available `syed_hoist` verification

`/home/user/work/bundle/inv_syed/syed_hoist.kmb` has SHA-256 `9eecd2fb17b3fc0b198340ee9eb321cc8b8991ea26f98ea2e7d48b9d2c478483`, Q=62, and 47,866 operations. Both local full-domain verifier runs passed:

- Salt `invrot-check-a`: score 96,710.0615, mean Toffoli-like 1,264.7489, worst ratio 0.99932377 at x=161.
- Salt `invrot-check-b`: score 96,709.4506, mean Toffoli-like 1,264.7390, worst ratio 0.99932377 at x=161.

The verifier's rotation epsilon implies a residual synthesis margin of 3.1765958 × 10^-12 turns. Lead-provided verification JSONs also show full-domain passes at two salts (`bundle/inv_syed/verify_lead-syedhoist-{a,b}_1shot.json`).

### Rotation fixes and merges

For each of the 41 arbitrary angles, I fixed the angle in turn to each of `0, 1/4, …, 7/4` half-turns, refit the other angles and free phase bias, and scanned the full domain. All 328 cases had a negative LP upper bound or were infeasible. The strongest bound was −1.6527 × 10^-12 turns. This also rules out multi-angle Clifford+T fixing: any multi-fix solution would be feasible in each corresponding single-fix relaxation. The angle-15-to-zero case was refined until its upper bound became negative.

The feature support scan found 98 disjoint pairs and one one-way implication pair. Corrected equal-angle fits for all disjoint pairs and all seven nonzero Clifford+T gaps for every disjoint pair were negative (686 gap fits total). The best ±1/4 LP upper bound was −2.1014 × 10^10 × 10^-12 turns; for the remaining classes the strongest bound was −6.2379 × 10^10 × 10^-12 turns. For the one implication pair, two phase terms collapse to one Boolean phase only if one coefficient is zero; the complete single-angle grid covers that case.

I also screened carry identities that could trade two arbitrary rotations for one odd-eighth rotation plus exact T phases. The best supported candidate was features 14 and 40; fixing both to 1/8 half-turns, or fixing them to 1/8 and 3/8 (including the wrapped alternative), gave negative upper bounds. Twelve additional sparse-pair odd-eighth cases and seven equal-eighth cases were also negative. Six negative-quarter orientations, the swapped orientation for features 14 and 40, and all 16 odd-eighth gap assignments for features 14 and 40 were negative as well. The full single-feature odd-eighth feasibility screen left only feature 14 fixed at 1/8 feasible; four initial HiGHS errors failed a separate nonnegative-margin test. That rules out an odd-eighth pair with any other feature on this model.

### Bias offsets

The previous ±16 scan found only offset 0 and +2 with positive margin; +2 had margin 2.49 × 10^-12 turns and estimated score 96,834.52 on the local `syed_hoist` base, worse than its 96,709.5 baseline. I expanded the search to offsets −64…−17 and 17…64. None retained positive margin after angle refitting; the best was offset +18 at −4.2521 × 10^-8 turns.

The expanded sweep covers −256…−65 and 65…256. All 384 offsets had nonpositive exact margin; the best was +66 at −2.4133 × 10^-7 turns. Including the prior −64…−17 and 17…64 sweep, 480 offsets with 17 ≤ |offset| ≤ 256 have now been refit.

## Negative results

The prior full-domain screens apply to `syed_hoist` because its feature vector and phase match the recovered model: max-min angle refitting, top-angle Clifford fixes, low-angle rotation deletion, exact-T-to-Clifford changes, free phase bias, and accumulator offsets −16..16. Transfer to the newer carry-cache candidate is not confirmed because its circuit file is absent from this workspace. Existing artifacts and detailed results are listed in `rot_search/` and the earlier report history.

## Resource log

- Two local official full-domain verifications of `syed_hoist.kmb`, 1 shot per x, salts `invrot-check-a` and `invrot-check-b`; both PASS.
- Three full-domain feature probes (base and perturbed circuits under three seeds): 31 s total, zero feature or phase mismatches.
- Nearest-grid single-angle LP screen: 82 cases, 109 s.
- Full quarter-grid single-angle sweep: 328 cases, 503 s; 4 sampled LP systems infeasible, all other bounds negative.
- Corrected disjoint-pair equal-angle screen: 98 cases, 159 s.
- Corrected quarter-gap screen: 12 cases, 12 s.
- Odd-eighth and carry tests: 45 recorded parameter cases, under 40 s.
- Bias offsets ±17..64: 96 full-domain angle refits, approximately 3 minutes.
- Bias offsets ±65..256: 384 full-domain angle refits and exact reevaluations, approximately 13 minutes; 0 positive margins.
- Quarter-gap angle merge screen: 196 full-domain LP fits, approximately 4.8 minutes; all upper bounds negative.
- Remaining quarter-turn gap classes: 490 full-domain LP fits; all LP upper bounds negative.
- Single low-stream deletion refits: 26 full-domain LP fits; all upper bounds negative.
- Feature-15 deletion plus accumulator offsets −64..64: 129 full-domain fits and exact reevaluations; all LP upper bounds negative.
- Feature-15 deletion plus accumulator offsets −256..256: 513 full-domain fits and exact reevaluations; all exact margins and LP upper bounds negative.
- Odd-eighth fixed-angle feasibility screen: 328/328 completed; four HiGHS unknown statuses were separately checked as infeasible for nonnegative margin; only feature 14 at 1/8 was feasible.

## Next steps

1. Preserve the negative results and current baseline verification.
2. Any next rotation search should first obtain `syed_hmr_carry_cache_v1` and verify that its 41 feature bits and phase match this model; the circuit file is not available in this workspace. A gain still requires an exact patch and official verification.
