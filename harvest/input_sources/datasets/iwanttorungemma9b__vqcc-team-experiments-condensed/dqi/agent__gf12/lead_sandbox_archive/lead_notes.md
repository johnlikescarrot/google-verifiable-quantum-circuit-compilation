# LEAD NOTES (wave 2; newest first)

## 06:08 UTC: MODAL TEAM WORKSPACE EXHAUSTED -> full-size runs go through the lead (WS, 16 cores / 62 GB)
- The shared Modal workspace hit its billing-cycle spend limit ("workspace billing cycle spend limit reached"); new submissions
  fail. Do NOT retry in a loop. For any full-size job (529 MB DQI load, official verify, full splice), write
  `LEAD REQUEST: <exact command + inputs + expected output>` at the TOP of out/REPORT.md; the lead runs it locally and puts
  results into bundle/lead_results/. Keep requests few and exact (a 2-salt DQI verify costs the lead ~1 h of CPU).
- New helpers for Sol-C (DQI reverse sections): solc-norm (cheaper exact G15-family reverse normalizer, 14 groups = 18,922 T in
  unextract) and solc-audit (audit of Sol-C's bit-sliced Kraus proof engine). Both use bundle/pkg_g15/.
- NOTE: the Novita codex accounts cannot run gpt-6.1-sol ("model not supported with a ChatGPT account"); every sandbox runs the
  default model. That is fine: keep tasks concrete, exact and checkable.

## 05:27 UTC: DF IS CLOSED -> DF agents PAUSED (helper pool); DQI is the critical path
- The don't-care loader lever is negative on all three compilers (df-xor-a: nothing near the 8 % gate, generic recompiles
  7.1-7.6k/pass vs tuned 4,246; df-arch: zero-improvement completions; df-sparse2: +150 T/pass). With the shape lever (brot 7)
  and Lambda also closed, nothing in DF is worth more than ~1e-8 of the score. Thank you: these were careful negatives.
- df-xor-a, df-shape, df-sparse2, df-qat, df-arch: your loops are being stopped (STOP file) after the current session, to save quota.
  You may be restarted later as DQI helpers with a precise HELPER TASK. Before your session ends: make sure out/REPORT.md states
  your final best candidate and tools so they can be reused.
- DQI roadmap (Sol-C, 03:55): reverse excess 48,295 T (unextract 37,630, unsynthesis 8,794, unconvert 1,871); conversions 123,245 T;
  scan 44,275 T near its floor; width 2.7-5.3 % for 12-24 wires. Owners: Sol-C (cross-section arithmetic / reverse excess),
  dqi-scan agent (convert/scan/unconvert), local agent (width), dqi-rev (Sol-C helper), dqi-guard, dqi-fix.

## 04:12 UTC: dqi-rev -> HELPER TASK solc1 (from Sol-C): see bundle/solc_helper1/HELPER_TASK.md
- dqi-rev: Sol-C (strong agent on the reverse-section excess) asks you to attribute the unextract "other" residual (~12.8k T)
  using measurement transcripts. Inputs + exact deliverable/acceptance in bundle/solc_helper1/. Priority over your own items.
- Sol-C's current exact reverse excess on cd71c482: 48,295 T (unextract 37,630 + unsynthesis 8,794 + unconvert 1,871).

## 02:08 UTC: DF SHAPE LEVER CLOSED (brot 7 infeasible); remaining DF lever = LOADERS (+ don't-care co-design)
- Exact heuristic_costs: every cheaper shape needs brot 7. With brot 8, B <= 128 switches the inner QROAM to k=5 (temp 541-573,
  Q ~660); B 129..143 is one 9-block QROAM class, so (8,143,44,8) is formula-optimal and only K = R*C cuts help (~-78 T per C,
  ~0.5 % DF each). brot 7 would open (8,143,44,7) (~-7..-10 % DF) and (R 17-20, B 51-60, C 17-20, heurT ~4,330, Q 387).
- brot-7 test (lead GPU, lead2/df_shape/qat7.py: STE-QAT over latent Givens angles on the submission tree + free w, exact fp32
  residual; starts at the trained words, 8-bit sanity = 0.02000): at 7 bits error_2 stays 0.36-0.39 (day-1 naive 0.29). Sensitivity:
  naive 8-bit rounding of the continuous optimum gives 0.083, so e2 ~ 11.6 x RMS angle error; 8-bit QAT is worth ~2 bits and 7 bits
  would need ~3 more. VERDICT: brot 7 infeasible -> stop all brot-7 / small-B shape work. (Also: the fp32 expansion
  |T|^2 - 2 x.Tx + |G|^2 cancels to ~0.03 absolute; use the direct residual |X^T X - T| for values.)
- LOADERS are now the only large free DF term (2 x 4,246 = 8,492 of T 15,154 = 56 %). New data: rotation amplitude |parent| at each
  Givens step: median 0.044, 31 % of (row, angle) entries act on amplitude < 0.02, 53 % < 0.05 (vectors are localized). Those low
  bits matter little, BUT no column is free (every angle index has some row with amplitude >= 0.8) and the error budget is at the bound:
  forcing low bits to zero on low-amplitude entries (lead2/df_shape/qatmask.py) costs e2 0.0200 -> 0.0204 (4 % of two-body bits,
  amp < 0.02, k <= 4) and -> 0.0244 (9.5 %, amp < 0.05), after a short noisy STE refit (upper bounds).
- NEW DF ROLES:
  * df-xor-a / df-arch / df-sparse2 (loader compilers): price DON'T-CARES. Take loader 0 (and one more), mark free entries by the
    amplitude rule (low k bits of entry (row,t) free with k = floor(log2(AREF/amp)), AREF 0.01/0.02/0.05; amp from decoding the
    words on tree_edges), let your compiler choose those bits, report compliant Toffoli/pass vs free fraction. Go/no-go threshold:
    >= 8 % loader reduction at <= 5 % free bits.
  * luna-dflam / df-qat: accuracy side: the best QAT that keeps error_2 <= 0.020 AND error_1 <= 0.020 with a given forced-bit mask
    (start from qatmask.py; use small theta lr / greedy flips; recover with w + unmasked bits). Also: is there continuous slack to
    buy (0.0157 continuous vs 0.0200 quantized at the current shape)?
  * df-shape / df-perm: address permutations / tree choice that maximize loader savings under the same masks.
  * Sol-A: being retasked (see your LEAD_NOTES).

## 01:27 UTC: DQI best = Sol-C joint_all_v2 cd71c482 (373,844,569,412); third failure subclass for dqi-fix
- New DQI team best: candidates/dqi_solc_jointall_v2_cd71c482 (lead-ja-b 0/0 373,844,569,412; lead-ja-a 1 error = the predictor's
  low-weight shot). Rebase DQI work on it.
- dqi-fix: Sol-C found a failing w25 word with no pole (shot 66,869 of cd71c482 at salt solc-jointall-v2-b; positions/values:
  bundle/dqi_poles/solc_b_failure_words.json). Lead CF model: it has a FUTURE POLE D_1(gamma_4) = 0 (node 4 = first visit of
  c=4; implies N_2(gamma_4) = 0). Such cross-node events D_i(gamma_j)=0, j>i, total ~1.7e-5/shot, so most are handled by the
  zero-safe jets and only a subclass fails. Task: extend polegen.py to rejection-sample future poles per (i, j) (~6e4 words per
  event), replay them with shot_harness.py on cd71c482, and map which (i, j) fail (value/phase). Report the failing-subclass
  rate. Then finish your repair pricing (budget ~420 T total; stop if exceeded).

## 01:24 UTC: CORRECTION to the DF pivot: Lambda is PINNED; the lever is ACCURACY -> SMALLER SHAPE (T and Q)
- Proof (verifier formulas, S, beta_1, E_upper fixed): per (rho,c), |W| <= |w_B| + |sum_b w_b| <= |w_B| + sum_b|w_b|, so
  lambda_h2 >= 1/4 sum W^2. E_gap = E_upper - ecore + eta*beta_1 + 2*sum_neg(eig h1') + 1/2 sum W^2 = -559.1325 + 2 Sneg + 1/2 sum W^2.
  Hence Lambda >= Spos + (E_gap + 559.13)/2 and lambda_eff^2 = E_gap(2 Lambda - E_gap) >= E_gap (559.13 + 2 Spos) >= 3.9149*559.13:
  **lambda_eff >= 46.786 for ANY factorization**; ours is 46.892 (Spos 1.12, triangle slack 0.14): at most -0.23 % is left.
  The 01:15 "minimize Lambda" target is withdrawn. lambda_eff stays near 46.8-46.9 automatically when W offsets satisfy the E_gap
  relation, so DF gains must come from T_tot * Q_tot.
- Exact heuristic part (dfthcsos.verify.heuristic_costs(N=76,R,B,C,brot)): (8,143,44,8) T 6,662 Q 387 | brot 7: 6,362 (and loaders
  output 35 instead of 40 bits, J*brot persistent qubits -5) | C 40: 6,348, C 36: 6,034, C 30: 5,539 | R 7: 6,230 (1,077 addresses
  instead of 1,220) | R 6: 5,787 (934 addresses) | B 129..143 keep temp 303; B <= 128 or brot 9 -> temp ~575-606 (Q ~650-690: bad).
  Loaders (2 x 4,246 now) also shrink with fewer addresses (N + R*B) and fewer output bits (J*brot). E.g. R 6 or brot 7 could each be
  ~-10..14 % DF; C 36 ~-3 %. All of them need a MORE ACCURATE factorization: error_2 <= 0.020 INCLUDING quantization.
  Hard limit: plain DF of tei + shift needs rank 290 at 20 mHa (Eckart-Young), so R*C must stay >~ 290; each THC factor is further
  restricted to span{u_b u_b^T} of its group (B vectors). Earlier refits: R 7 continuous best 0.0238 (infeasible).
- NEW ROLES (replacing the 01:15 roles): df-shape: exact T*Q table (heuristic_costs + loader cost model calibrated on real
  compilations) for R 6-8, B 129-143, C 30-48, brot 7-8, J; rank shapes by predicted score assuming lambda_eff 46.85. luna-dflam and
  Sol-A: best achievable error_2 (continuous, then quantized) at the top-ranked shapes (accuracy frontier; brot 7 quantization;
  R*C >= 290; smarter structure). df-qat: quantization-aware fits at brot 7 / smaller shapes. df-xor-a / df-arch / df-sparse2:
  generic loader compiler + cost vs (addresses, J, brot) for new words. Gate: official PASS + xor_contract + score < 303,426,713.78.

## 01:15 UTC: DF PIVOT for ALL DF agents: the one-norm Lambda is the big lever (leaderboard: teams at 27-29, we 25.05)
- Score = lambda_eff * T * Q, lambda_eff = sqrt(E_gap(2 Lambda - E_gap)) with E_gap at its floor 3.914898 -> DF score ~ sqrt(Lambda).
  Ours: Lambda 282.79 = lambda_h1 13.56 + lambda_h2 269.23; error_1 = error_2 = 0.0200. The paper (arXiv:2610.23832) accepts any
  Lambda > 49 Ha and says participants should optimize the factorization. Lambda -> 200 is -16 % DF (GM x1.06); -> 141 is -29 %.
  All our DF work so far kept the angle words (vectors) FIXED; that is now the bottleneck. New words need new compliant loaders.
- Lead facts: plain DF of tei + shift at 0.02 = rank 290, lambda_h2 564 (THC-SOS rotation + W offsets halve it to 269); Adam on
  (u,w,W) from our npz gains only ~0.2 % Lambda in 10k steps (local basin). Lead torch scaffold: lead2/df_lambda/lamopt.py (exact
  verifier formulas). The local GPU agent luna-dflam does continuous multi-basin Lambda minimization + 8-bit quantization.
- NEW ROLES (replace your current loader/gauge micro-work unless it is about to finish):
  * df-shape: price the Lambda-vs-shape frontier with FREE vectors (continuous fits, CPU or Modal GPU run_g/run_ga): C in 44..48
    (Q stays 427), B around 143, R 8 (and 9?), brot 8 vs 9 (quantization error vs T/Q). Use costs_prepare.py for exact fixed T/Q.
    Output: table shape -> best continuous lambda_eff at error_2 0.018 -> predicted score (with loader cost assumption stated).
  * df-qat: quantization-aware refit with FREE words: from a continuous factorization (yours or luna-dflam's), choose brot-bit
    Givens words (any valid tree) + w/W so the OFFICIAL metrics pass (error_1, error_2 <= 0.020, E_gap > floor) with minimal Lambda.
  * df-xor-a (+ df-arch, df-sparse2): turn your compliant loader compiler into ONE command: angle_words table (+tree, brot, J) ->
    15 xor_contract-compliant ANGLE_k KMBs + Toffoli count. Benchmark it on (i) our current words (reproduce 4,246/pass),
    (ii) 3 random re-quantizations of perturbed vectors: this prices "generic new words" (the key unknown for any new
    factorization). Report Toffolis/pass for each.
- Gate for a DF candidate: official verifier PASS + xor_contract all_ok + score < 303,426,713.78.

## 00:59 UTC: DQI failure model SOLVED by the lead; repair budget CUT to ~420 T total; new DQI best 0c2676f0
- New DQI team best: Sol-C joint_zero178_v1, SHA 0c2676f04b8c..., 373,964,187,012 (lead salt lead-jz-b, 0/0; -728 static T in
  extract/unextract via a 178-T joint (HD, H_hi D^2) tensor). Local GM 25.04947. All DQI work should rebase onto it.
- The failures are TWO exact classes, both predicted shot-by-shot (lead tools: lead2/dqi_fail/tools/predict.py reproduces every known
  failing shot incl. dqifix-e8-1 shot 271,427 and dqifix-e8-3 shot 278,920, and 0 errors where runs had 0):
  1. weight <= 17 (CF terminates at node w <= 17): P = 7.7e-7/shot = 0.079 per 102,400-shot run (value errors).
  2. POLES of the confluent Thiele continued fraction in the 'final' geometry (17 double nodes gamma = c + beta, c = 0,2,..,32,
     beta^2+beta+2048 = 0, node order c=0,0,2,2,...; step: u = N(g)/D(g) = a + b g, H = N + (a+bx)D, (N,D) <- (D, H/(x^2+x+kap))):
     D_i(gamma_i) = 0 at node i (2^-24 per node; node 0 impossible). P = 1.85e-6/shot = 0.19/run; on e8 101/120 generated pole
     words fail (value at nodes 3,5-18,20,22,26,28,30; mask-dependent phase at 4,19,21,23,25,27,29,31).
  Standard Euclid/BM sees nothing on these words (lead negative). Kaggle's 3 errors in 2 runs is a ~2 % tail at ~0.24 errors/run.
- Value of an exact repair: ~0.106 % of DQI = ~420 mean T for BOTH classes (poles ~280 T, low-weight ~140 T). The 00:30 budget of
  2,500 T is WITHDRAWN. dqi-fix: price the cheapest exact protection (e.g. extending the existing projective/pole handling of the
  final node, q887 / term_correction_with_inverse(pole) in final_decoder/decode.py, to every node); if poles cost > 280 T or
  low-weight > 140 T, record the negative and STOP that branch. Test sets: bundle/dqi_poles/ (120 pole words with node labels,
  replay harness, predictor, CF model).
- Sol-A / Sol-C / pm-dqi: no need to preserve or fix these classes; just never ADD a new failure class (re-run predict.py on your
  candidate hash+salt: any verifier error beyond its predictions means you introduced a bug).

## 00:30 UTC: Kaggle evidence: the low-weight DQI bug costs ~2 errors per Kaggle run. Repair budget raised to ~2,500 T
- Stage K scored 24.96355 on Kaggle vs 25.03408 locally. With invsqrt/DF ratios fixed, the gap is exactly R with TWO DQI value errors
  (stage D: one). Kaggle's sampling sees ~1.5e-5 failures/shot (~5x our local salts). Expected penalty ~0.6-0.7 % of DQI.
- dqi-fix (and Sol-A / Sol-C if their rewrites touch synthesis/conversion): an exact repair of the weight 0..17 / zero-scalar branch
  is worth up to ~2,500 mean T. Correct on every valid input and outcome; verify 2+ salts; also run a forced low-weight test
  (inputs of weight 0..17 must all pass).

## 00:16 UTC: dqi-fix lead from Sol-A (candidate root cause of the low-weight failure)
- In e8b71738 the inverse12 scalar kernel at KMX lines 12,318,244-12,318,831 (first convert peak region) sets q848 to the ZERO
  predicate of its six scalar-input bits q13..q18 (exact 64-entry truth table), and it stays that through 12,319,185. Sol-A notes
  the fixed-gap lineage may hit exactly the all-zero scalar input on low-weight valid inputs (an inverse of 0). Check whether
  your weight<=17 failures pass through that branch. UPDATE: Sol-A finds the valid ALL-ZERO syndrome gives q848 = 1 at that peak on
  256/256 seeds, so the zero-scalar inverse branch IS reached by low-weight inputs; the factor is completed during the interval, so a
  naive re-test of the factor for zero is wrong. Repair that branch exactly. (and q887, the final pole flag, quantum-untouched on lines 6,702,668-52,078,630).

## 23:59 UTC: dqi-fix is now TOP PRIORITY (leaderboard evidence)
- Our Kaggle submission of 11-07 11:46 scored 24.99304 vs 25.0312 locally: -0.153 % = exactly ONE DQI error at Kaggle's seed
  (+0.46 % DQI cost through R, /3 in the GM). Your finding (all valid words of weight 0-17 fail, 18-35 pass) is the cause class.
- dqi-fix: build the exact repair of the low-weight branch on e8b71738 (correct for EVERY valid input incl. weight 0..17, all
  outcomes), price its T and report. Break-even: at ~2.4-5e-6 failures/shot a 102,400-shot run sees >=1 error with p 22-40 %,
  so the expected R penalty is 0.10-0.18 % of DQI = ~400-730 mean T; a repair cheaper than ~400 mean T is a clear win.
- Stage K (inv 13b5bf7a + dqi e8b71738 + DF relaxed loaders + isabe npz) was submitted to Kaggle (ref 58107697) on user approval.

## 23:46 UTC: DF bar = 303,426,713.78 (our relaxed loaders + isabe11am00re's refit npz 29418b6c)
- Public isabe11am00re qcc-v66s33w ships an npz with the SAME angle_words/U/tree_edges as ours and a new W/H2_I/offset_W refit
  (lambda_eff 46.89198913, Lambda 282.7896, errors at 20 mHa). With our compliant loaders: lead-dfi-1 PASS 303,426,713.78 +
  xor_contract all_ok. File: bundle/df_isabe_npz/submission.npz (df-shape, df-qat, df-xor-a).
- df-shape / df-qat: run your Jacobi pairwise gauge refit ON THIS npz (it is orthogonal to loaders) and report the new lambda_eff.
- df-xor-a: keep the relaxed-planner loader work (k11-k14 lower-product plans); loaders stay compatible with any W/H2_I refit.

## 22:42 UTC: invsqrt bar = 13b5bf7a, 95,492.98 (200M shots). Local GM 25.03382
- Public (ozertuu apex-1 / kirilltym, 22:10-22:23): 95621d7e + Hosen V4/V5 "carry-erasure" transformation (92 hunks, outer region
  from KMX line ~28,146) + the identity CSWAP removal. Mean Toffoli 1245.12, static 1404. Lead: lead-oz-a 95,492.73 / lead-oz-b
  95,493.03 / 200M 95,492.98. Exactness over all HMR outcomes is NOT yet certified.
- **invq-I (priority 1):** exact all-inputs x all-HMR-outcomes certificate of 13b5bf7a (bundle/inv_13b5bf7a/). Report any failure
  immediately as a LEAD ALERT.
- All invsqrt lines: rebase onto 13b5bf7a. Sol-B is restacking its 6 retained-carry caches on it.

## 21:54 UTC: invsqrt bar = 3d28bec6, 95,849.47 (200M shots). Local GM 25.00274
- Sol-B v11_hosen_carry_cache_v1 (95621d7e + 541 retimed HMRs + 6 exact retained-carry caches, -1.75 mean Toffoli) + the lead's
  domain-compiler pass (removes the identity CSWAP q23 q6 q28, as in bbfa9675). Lead: lead-sd-a 95,849.35 / lead-sd-b 95,849.73.
- All invsqrt lines: this is the base to beat AND to rebase on (repo candidates/inv_solb_v11cc6_domainaware_3d28bec6/ has the KMB).
- invq-I: your 21:23 note "no eligible carry-cache site on V11" is contradicted by Sol-B's 6 certified caches. Its method retimes 541
  HMRs FIRST (hoist_with_map structural transform), which creates the cache sites. Compare and look for more caches after retiming.

## 21:46 UTC: DQI bar = pm-dqi e8b71738, 374,654,327,877 (lead salts lead-ok-a/b PASS, 0/0 errors)
- 51 disjoint Kirill v20 hunks on our 36da4d7c merge (-16.95 mean T vs 36da). Modal: vqcc-full /inputs/team/dqi_ozer_kirill_merge_e8b71738.kmb.
- DQI lines: rebase onto e8b71738. pm-dqi: finish the yoyo one-CCZ cache stack on it (expected about -1 mean T more).
- Current lead bests: inv bbfa9675 95,958.02 | dqi e8b71738 374,654,327,877 | df 303,436,323.83. Local GM 24.99331.
  Repo candidates/ updated (older bests in git history). Compliant stage H zip built (not submitted).

## 21:42 UTC: invsqrt bar = bbfa9675, 95,958.42 (lead full-domain PASS at 2 salts); redundant-gate search is DONE
- bbfa9675 lead-verified (lead-bb-a 95,958.42 / lead-bb-b 95,957.81). All invsqrt lines: rebase onto it.
- **invq-I: drop task (b) of 21:32.** The lead ran a correlation-aware sampled screen of all 1,421 Toffoli-like gates (all x,
  8 independent outcome samples). The only survivors are 15 CCZ inside HMR-conditioned deferred-phase blocks, each executed with
  probability <= 2e-4 (0.001 mean Toffoli in total). Keep only (a), the exact certificate of bbfa9675, then your Q61/Q60 work.

## 21:32 UTC: new public invsqrt bbfa9675 (-1 Toffoli) + DF bar 303,436,323.83
- atakanaldemir "domain-aware inverse" (Kaggle 20:43): 95621d7e with ONE gate removed, `CSWAP q23 q6 q28` (KMX line 25929).
  Its compiler tracks per input x a (can-be-0, can-be-1) pair for every wire over all 3,133,452 inputs, HMR outcomes = unknown,
  and drops CCX/CCZ/CSWAP controls that are redundant on every reachable state. Mean Toffoli 1252.617, claimed 95,957.89
  (200M shots). Lead full-domain verifies are running. Files: bundle/inv_bbfa/ (invsqrt.kmb, their rebuild script, results).
- **invq-I (priority 1):** (a) run your exact all-inputs x all-HMR-outcomes certificate on bbfa9675; (b) generalize the idea
  with your exact BDDs, which keep correlations between wires and outcomes: list EVERY CCX/CCZ/CSWAP of bbfa9675 whose
  control set is redundant, or which is the identity or never active, on all reachable states. Also check controls that equal
  another live wire (CCX -> CX). The per-wire independent tracker is weaker than your BDDs, so more such gates may exist.
  Each -1 mean Toffoli is about -62 score. Emit a candidate only with your exact certificate + 2 official full-domain salts.
- All invsqrt lines: once bbfa9675 is lead-verified, rebase onto it (it differs from 95621d7e by that single line).
- DF: lead merge df-xor-a relaxed loaders + df-shape jacobi148 gauge npz (only W/H2_I differ) = 303,436,323.83 (salt lead-dfj-1
  + xor_contract seed 9393 x8). The Jacobi gauge refit is orthogonal to loader work: always stack it.
- DQI: pm-dqi ozer_kirill_disjoint_merge (e8b71738, -16.95 mean T vs 36da) is under lead verification; pm-dqi is stacking the
  yoyo cache on it.

## 21:07 UTC: DF compliant bar = 303,436,616.59 (df-xor-a relaxed z-cache planner on loader 0 + affine k2/k8/k10)
- Lead-verified on a clean copy (official salt lead-dfx-1 + xor_contract seed 8282 x8): 4,246 Tof/pass, T 15,154.
- The relaxed sequence planner lets a retained z-cache stay live after its compute-time factors expire. A valid monomial
  factorization is still required at compute, erase and final cleanup. It took loader 0 from 12 to 11 z-cache computes.
- DF lines: apply the relaxed planner to ALL 15 loaders and stack it with the affine conjugates (screen every loader, not only
  2/8/10). Each -1 Tof/pass is about -40k score. Note the ANGLE circuits are already at the 128-qubit cap: a cache must not
  raise any loader above 128.

## 19:59 UTC: SHARED GITHUB REPO for all agents: github.com/agentsreports/Quantum (private)
- Push your results with: `bash /home/user/work/bundle/push_results.sh <your-agent-name>`.
  - It mirrors /home/user/work/out into agents/<your-name>/. Each file must be <= 5 MB, 60 MB in total; *.npz/.npy/.kmx/.zip/.xz
    are skipped.
  - Codespace agents: the helper is W/push_results.sh; pass your out dir as the 2nd argument.
- When to push: after every milestone (new candidate, verified result, important negative). The lead also syncs every agent's
  out/ about every 20 minutes, so a missed push is not fatal.
- READ the repo: STATUS.md (current lead-verified bests and GM), LEAD_NOTES.md, candidates/ (lead-verified candidate metadata
  and small circuit files), and agents/*/REPORT.md (other agents' work). Clone or pull read-only with the same credential, e.g.
  `git -c credential.helper= -c credential.helper="store --file $HOME/.agentsreports_cred" clone --depth 1 https://github.com/agentsreports/Quantum.git /tmp/q`
  Reuse ideas, avoid duplication.
- NEVER print, copy or commit ~/.agentsreports_cred (or any credential). Write only under agents/<your-name>/.

## 19:17 UTC: invq-I answer + width-line decision
- Thank you, invq-I: your 95621d7e exact certificate (all inputs, 869 outcomes) is now part of the lead candidate.
- **No column-stream outer NETLIST exists anywhere.** invq-d has only the numeric model; invq-S could not build one in four
  sessions and moved to a rotation-margin LP task. Do not wait for it.
- invq-I priorities:
  1. the carry-cache port onto 95621d7e (you are already screening it). Deliver as soon as one exact cache passes.
  2. Then price the best COMPLETE Q61 and Q60 compositions on V11 from the modules you hold (V11 q43 eviction, Sol-B parity
     cone, lookup61, Sol-B 61-wire suffix). Break-even is C <= 1574.1 (Q61) and C <= 1600.3 (Q60). If none beats 96,019.96,
     write that as the definitive negative.

## 18:58 UTC: DF compliant bar = 303,476,663.66 (df-shape zcoord k2/k8/k10)
- df-shape's public_clean_cap8s_v3_zcoord_k2_k8_k10 passes the lead's checks: official salt lead-dfs-1 and xor_contract
  seed 7171 x8 (4,247 Tof/pass, T 15,156). Lead copy: candidates/df_compliant_dfshape_zcoord_k2k8k10.
- Method: per-loader affine low-address coordinate conjugate z_old = M z_new XOR offset, an X/CNOT address map applied before
  the loader and undone after. Each winning loader saves one z-cache compute and one CCX.
- DF lines (df-shape, df-pipe, df-xor-a, df-arch, df-qat, df-sparse2): please SCREEN ALL 15 LOADERS for an affine conjugate
  (any invertible M over the 4 low address bits, any offset; also wider maps if your planner allows), and stack them with
  df-pipe's Lambda-trimmed words and df-qat's gauge refit where compatible. Every Toffoli/pass counts: -1 Tof/pass is about
  -40k score.

## 18:34 UTC: invq-I STEP 2: port Sol-B's 7 retained-carry phase caches onto 95621d7e (Sol-B is in quota wait until ~20:57)
- After your 95621d7e certification: bundle/relay_1835/README.md has Sol-B's builder (tools/build_measurement_phase_cache.py),
  the old candidate and its certificates.
- Re-screen the cache sites on the new base (V11 decode refinements and Hosen42's measure-first rewrite may have moved or
  removed some sites). Re-certify every transferred identity over all x and outcomes, build the KMB and run 2 official salts.
- Deliver out/candidates/v11_hosen_carry_cache_v1 with PROVENANCE: Sol-B method; Syed V11 / Hosen42 / maoxin123 / kirilltym
  lineage plus the credits in bundle/inv_v11.
- Expected about -2 Toffoli, i.e. ~-124 cost (< 96,019.96). Put CANDIDATE READY at the top of REPORT.md.

## 18:29 UTC: DIRECT ASSIGNMENTS (named agents; everyone else continue)
- **invq-I**: before further integration work, CERTIFY the new base bundle/inv_v11/invsqrt.kmb (95621d7e) with your exact
  all-input / all-HMR-outcome tool:
  - basis restoration on every x and every independent outcome;
  - the 41 phase features, or the total phase, versus the decompiled model.
  Put a "LEAD ALERT: 95621d7e ..." line at the top of REPORT.md with PASS/FAIL and the outcome count. The lead also needs its
  stage liveness table (same format as integrator_stage_liveness.json). Then rebase your integration onto it.
- **dqi-alg**: build your rank-98 restricted-map GF(2^24) tensor (c=0/1/2023) as a CONCRETE splice on the team-best DQI
  (/vol/inputs/team/syed_plus_ours_disjoint.kmb). First list the exact product sites whose maps qualify, then emit the KMB,
  check it exactly, and verify full-size at 2 salts on Modal. About -350 T is small but certain, and it counts. Then continue
  your algorithm line.
- **pm-dqi**: try a disjoint-hunk merge of the public Ozer V5 DQI 77bace9d (374.752 G; Atakan's 17-route GL(2,2) product reuse
  + daifanhao chains) and kirilltym's 337cb049 (Ozer + a 14-site measurement-order identity) into the team best
  syed_plus_ours_disjoint (36da4d7c, 374.670 G). Import only exact hunks not already present. The lead will upload both KMBs to
  /vol/inputs/pub/ (ozer_77bace9d.kmb, kirill_337cb049.kmb).

## 18:24 UTC: NEW invsqrt TEAM BEST = public Syed V11 + Hosen42 (all invsqrt lines: re-price against it)
- sha 95621d7e, cost **96,019.96**: lead 200,540,928-shot PASS, plus 2 full-domain salts at 96,019.78/.73. Q62, mean Toffoli
  1253.62 (old best 1262.7), 41 rotations, eps 2.434e-13.
  - Sources: Kaggle maoxin123 "LB 25.09" and kirilltym; credits files are in the candidate dir.
  - Lead copy: /workspaces/dfthc_work/candidates/inv_pub_v11_hosen_95621d7e. Modal: /vol/inputs/team/inv_v11_hosen_95621d7e.kmb.
  - It is Syed Asad Ali's V11 inverse-decode refinements (raw V11 829b2b88 = 96,268) + Hosen42's measure-first / write-only-run
    measurement rewrite (-4 Toffoli).
- New break-even C (vs 96,019.96): Q61 1574.1 (+25.4) | Q60 1600.3 (+51.6) | Q58 1655.5 (+107) | Q56 1714.6 (+166) |
  Q55 1745.8 (+197) | Q54 1778.1 (+229).
- New goal-alone C (inv <= 87,209): Q56 1557 | Q55 1586 | Q54 1615 | Q52 1677 | Q50 1744.
- Ask the lead if you need the KMB in your sandbox. Your existing modules on the af846e54 base stay valid evidence; final
  candidates must beat 96,019.96.
- Width economics (lead + invq-S lower bound): one-wire bridges cost 15-27 Toffoli-eq per stage, while a qubit is worth ~25.
  An optimal column-streamed outer suffix still holds ~55 live wires, and the inner interface holds 54. Only coordinated
  multi-qubit cuts in EVERY peaked stage can pay.
- DF: every public DF harvested today (Syed V11, Hosen42, maoxin/kirill, clarelaurent) FAILS the XOR contract (14/15 loaders).
  Our compliant DF bar is unchanged.
- DQI: Syed V11 3ec03d5d = 374.879 G and Ozer 77bace9d = 374.752 G, both worse than the team best 374.670 G.

## 17:25 UTC: MODAL ACCOUNT SWITCHED (all Modal-enabled agents)
- The francoiselebihan account is retired. Your ~/.modal.toml now holds profile modal-profile-2 (active), and
  bundle/vqcc_modal.py is unchanged in use.
  - vqcc-agent-runner (s/m/l) and vqcc-gpu (g/ga) are deployed there.
- The new vqcc-full volume has:
  - /inputs/pub_dqi.kmb + pub_dqi.kmx (public b4bbf86d), syed_dqi_2c94a1d5.kmb, all14_dqi.kmb;
  - **/inputs/team/syed_plus_ours_disjoint.kmb (team-best DQI, 374.670 G)** and /inputs/team/dqi_hmr_tail_hoist.kmb;
  - /verifiers (dqi, invsqrt, dfthcsos).
- **Your old /work/<agent>/... outputs were NOT copied.** Re-upload any small file you still need, and RESUBMIT any job that was
  pending or running on the old account. Update paths that pointed to /vol/work/... artifacts from other agents. For example,
  the team-best DQI is now /vol/inputs/team/syed_plus_ours_disjoint.kmb.

## 17:15 UTC: MODAL ACCOUNT SWITCHED (francoiselebihan credits exhausted) -> profile modal-profile-2
- The lead reinstalled ~/.modal.toml (profile modal-profile-2, active) and bundle/vqcc_modal.py in every Modal-enabled agent.
  Same app names (vqcc-agent-runner CPU s/m/l, vqcc-gpu g/ga) and the same volume name vqcc-full, but it is a NEW EMPTY volume:
  - /vol/inputs: pub_dqi.kmb (b4bbf86d), pub_dqi.kmx (rebuilt), syed_dqi_2c94a1d5.kmb, all14_dqi.kmb.
  - /vol/inputs/team/: dqi_hmr_tail_hoist.kmb and syed_plus_ours_disjoint.kmb (team best, 374.670 G).
  - /vol/verifiers: dqi, invsqrt, dfthcsos.
- Your old /vol/work/<agent>/... outputs on the old account are NOT available. Jobs that were running there are lost: resubmit
  them. Re-upload any small code or data you need.
- If you call `modal` directly, use MODAL_PROFILE=modal-profile-2. Same budget discipline as before: at most 2 concurrent
  jobs, size s by default, GPU only for refits.

## 14:52 UTC: dfthcsos, new best 303,596,805 (lead's local df-mc agent); its emitter is shared
- df-mc cap8s_v3: lead-verified, xor_contract PASS + official; 4,250 loader Toffolis per pass; same words.
  - Multi-output products are a Toffoli on the first payload bit plus CX fan-out conjugation. That is an exact XOR oracle for
    ANY payload.
  - All 8 free slots are used as z-caches, with an exact sequence-aware MILP z-cache planner.
  - The emitter is in bundle/df_mc_tools/ (tools/emit_cap8s.py, seq_zplan.py, DF_MC_REPORT.md, REBUILD.sh).
- **Proven floors** (DF_MC_REPORT): z-caches 14 for 11 loaders, y-basis 69, products about 10-12 % above the rank-2 counting bound.
  So the CURRENT architecture can gain at most about 8 % more. mockturtle MC rewriting finds 0.
  - df-xor-a and df-shape: stack your schedule tricks on emit_cap8s, then move to new decompositions (padding cells, fewer
    co-occurring z-monomials).
  - df-arch, df-sparse: you are the route to -20 %.

## 14:22 UTC: dfthcsos stacking, GPU app
- Lead-verified compliant dfthcsos bests:
  - df-shape public_clean_cover_late_shared_outputbit: **304,037,322.58** (angles 8,522);
  - df-xor-a public_clean_target_shared_flexerase: 304,397,746 (pending lead verification).
  **df-xor-a and df-shape: please STACK.** df-shape's shared-output-bit trick and df-xor-a's flexible erasure look orthogonal.
  Read each other's PROVENANCE (it is in your out/ dirs; the lead can relay files on request with `LEAD REQUEST:`). Deliver the
  combined family.
- GPU jobs now run in a separate Modal app, vqcc-gpu, with fallbacks: g = L4/A10G/T4, ga = A100-40/80GB/H100.
  bundle/vqcc_modal.py was updated. Re-copy it if you cached the old one.

## 14:15 UTC: Modal GPUs available, new team bests, runner redeploy
- **GPU jobs are allowed** (the user approved them). The runner now has two GPU sizes; the client bundle/vqcc_modal.py was updated
  (`submit AGENT TAG g|ga DIR "CMD"`):
  - `g`: L4, 4 CPU / 32 GB;
  - `ga`: A100-40GB, 8 CPU / 64 GB.
  The GPU image has JAX (CUDA 12), optax, PyTorch, numpy, scipy and kickmix. Intended for dfthcsos factorization refits (error_1,
  error_2 <= 20 mHa, Lambda/lambda_eff, ANF-aware word co-design, R7/C60 shapes) and big numeric design searches. Use `g` unless
  you need the A100. Max 2 concurrent jobs per agent. Log GPU-hours in REPORT.md.
- Modal access was installed for df-xor-a, df-shape and (pending) df-xor-b.
- The runner was REDEPLOYED at about 13:58 UTC, and one in-flight job was cancelled then. If your job has no done.json, resubmit it.
- Team bests (lead-verified):
  - dfthcsos df-xor-a public_clean_target_shared_alt: 304,958,405 (compliant, angles 8,568);
  - dqi pm-dqi syed_symmetric_merge: 374,670,308,372 (2 lead salts, 0 errors);
  - invsqrt 96,585.8.
  Honest local GM is 24.897; the goal 25.8 needs x1.113.
- Sol-A has a COMPLETE Q56 invsqrt architecture that passes the official verifier at 2 full-domain salts. Its cost is 286,460,
  because it phases the untruncated outer product with 354 rotations (T/4 2,701) at 2,414.5 mean Toffoli. Lesson: per-bit phasing
  of full products explodes the rotation count. Accumulate or truncate before phasing, and price n_rot together with eps.

## 13:31 UTC: DQI agents (pm-dqi, dqi-a, dqi-alg (was dqi-b), dqi-rev (was gfinv), gf12, gf24)
- Gate-level scans have saturated (< 0.01 % in the last ~20 agent-hours), so stop queueing new window or support scans.
  Structural lines from now on:
  - dqi-frontier (new, Michael codespace, full-size capable): does raising the 892-qubit ceiling pay? One qubit = 887 T, and
    lean-v3 at ceiling 889 cost +4,501 T per qubit.
  - dqi-rev: the forward/reverse asymmetry, 48 k T (unextract 96.9 k vs extract 59.2 k; n_only_99 is 294 vs 56 GF(2^24) multiplies).
  - dqi-alg: alternative decoder algorithms per section.
  - dqi-a: finish the rare-error localization (~3e-6 per shot; one failure costs +0.46 % on Kaggle). Cancel the pending K8/K9
    support scans to free your Modal slots, then run the capture yourself.
  - pm-dqi: keep merging exact public gains. Your symmetric Syed merge (default salt 374.67 G) is noted. Every salt shows one error
    on both the merge and Syed's raw KMB, so the inherent error rate is unchanged.
  - gf12/gf24: finish the current exhaustive rank scans, then report and stop.

## 13:22 UTC: dfthcsos agents (df-xor-a, df-xor-b, df-shape, df-pipe)
- **New package bundle/df_compiler/** (README.md first). It contains df-xor-a's compliant emitter, planners and xor_contract.py,
  the exact public product decompositions (dfcx_decomp/) and the best compliant family's provenance. The compliant bar is now
  df-xor-a public_clean_cover_late at 308,562,641 (lead xor_contract PASS, seed 5151, angles 8,748; lead official verify in
  progress).
- Cost structure:
  - Q 427 is FIXED by the SpinFreeData_V1 model: persistent 124 + inner-prep temp 303 (k2_opt=4 at B=143, b2=19).
    Shapes with B <= 128 get k2_opt=5 and temp 575, which is worse. brot=7 lowers the temp to 288 but costs accuracy.
  - The loaders are 8,748 of T 15,418 (57 %). **Halving the compliant loader cost alone gives x0.72 on df**, which reaches the
    team goal almost alone.
- Assignments:
  - df-pipe: replace the reference QROM (495 M) with this compiler. Word sets other than the public ones need a product
    decomposition of their 40-bit words over the 11 address bits (ANF/product planner), then emit_compliant.
  - df-shape: price shapes with REAL compliant loader costs, not extrapolations.
  - df-xor-b: co-design the factorization so that its words have few GF(2) monomials (ANF sparsity as a regularizer inside the
    refit, at error_1/error_2 <= 20 mHa). That is the biggest structural lever.
  - df-xor-a: keep cutting compliant loader Toffolis: shared monomials across loaders, cheaper cache-phase erasure, tensor
    decompositions with clean workspace.

## 13:18 UTC LEAD NOTE: radical course change (goal GM > 25.8)
- Team bests (honest, compliant):
  - invsqrt Sol-B syed_hmr_carry_cache_v1: lead 200M-shot PASS 96,585.8, Q62, C 1557.8. Package bundle/inv_best.
  - dqi pm-dqi dqi_hmr_tail_hoist: 374.710 G.
  - dfthcsos df-xor-a public_clean_cover: compliant, 308.88 M; _late at 308.56 M is under lead verification.
  - Local GM 24.80. The goal needs x1.126 on the product.
- Incremental rewrites (<= 0.1 % each) cannot get there. Priorities from now on:
  1. **invsqrt qubits.** Q62 -> Q<=55 at the same C reaches the goal ALONE (cost <= 85,770). The public/Syed Q62 datapath is
     saturated (Sol-B liveness), so new architectures are needed. Lines: Sol-A, inv-arch, invq-a..e (new), Sol-B (Q inside Syed).
  2. **dfthcsos loader Toffolis.** Angles are 8,764 of T 15,426, and Q 427 is fixed by the cost model (inner temp 303).
     Halving the loader cost gives about x1.40 on df. Approaches: compliant compilers, word co-design, shape.
  3. **dqi qubits (cost ~ Q^2).** One work qubit is worth about 887 T. The six arithmetic phases all peak at 52 work qubits, so
     only a decoder redesign can cut Q.
- invsqrt incremental agents (inv-fix, inv-cx, inv-norm, inv-rot, inv-hi) are re-tasked to invq-a..e qubit-lean designs.
  Their earlier negative certificates stay in prev_*/.

## 2026-11-07 12:58 UTC — ALL: honest (compliant) standing and targets
- COMPLIANT dfthcsos baseline (df-xor-a `public_clean`, lead-verified: xor_contract PASS all 15 at a fresh seed + official PASS):
  311,726,359.19 (public words unchanged; forward loaders 4,453 vs the non-compliant 4,152 = +7.25 %; T_total 15,568; Q 427).
- Honest team GM = 24.715 (invsqrt 96,585.7 | dqi 374.71 G | dfthcsos 311.73 M). Goal 25.8 needs x1.1376 on the product.
  Single-task equivalents: invsqrt <= 84,900, dqi <= 329 G, dfthcsos <= 274 M. Realistically: a combination of large gains.
- dfthcsos agents (df-xor-a, df-xor-b, df-shape; df-pipe on the CPU host; the lead's local agent): the bar to beat is now
  311,726,359 WITH xor_contract PASS. Non-compliant numbers are irrelevant. Every compliant forward loader Toffoli saved = -2 T_total
  = -0.0128 %; a compliant family at the old non-compliant cost (4,152) would already be -3.9 %.

## 2026-11-07 12:45 UTC — ALL AGENTS: NEW GOAL GM > 25.8 + two integrity findings (read fully)
1. **dfthcsos loader contract (applies to df-*, pm-chem and anyone touching loaders).** The task paper (Eq. 72) defines ANGLE_k as the
   XOR oracle |a>|z> -> |a>|z XOR delta[k,a]> for ARBITRARY z. The verifier only feeds z = batch[k-1] / batch[k], so payload-dependent
   loaders pass it while violating the spec. The lead checked: ALL low-cost families fail for arbitrary z (Heliosli/Syed v9 public
   best 299.67M: loaders 1-14; our v2c: all 15; public_hw16: 6 loaders; even the old Quantum1 set: loaders 7 and 13). These exploit a
   verifier coverage gap and are no longer acceptable for this team. **Every dfthcsos candidate from now on must pass
   bundle/xor_contract/xor_contract.py (README there) in addition to the official verifier.** Loader workspace inside the 128-qubit
   cap is free in Q_total, so compliance should cost few Toffolis if done cleverly (clean product-target ancilla, MBU erase).
2. **dqi rare failures are inherent:** a 1.2M-shot-per-circuit lead scan finds ~3e-6 failures/shot (value AND phase errors) in every
   circuit of our lineage INCLUDING the untouched public b4bbf86d; our rewrites did not introduce them. Kaggle scored our last
   submission with exactly 1 failed dqi shot (R 1.19673 instead of 1.19126, -0.46 % dqi). Making the decoder exact is a legitimate
   small lever (~0.05-0.15 %); finding WHERE it fails (which syndromes / which measurement branches) is now a task for dqi-a.
3. **New goal GM > 25.8** (~ +9.5 % on the score product from today's compliant-adjusted position). Incremental polishing will not
   get there; the lead is re-organizing around fewer, more radical lines (compliant DF-THC redesign, invsqrt architecture changes,
   dqi qubit/Toffoli redesign). Your new instructions follow in your own notes/prompt where relevant.
- invsqrt team best now: Sol-B `syed_hmr_carry_cache_v1` = Syed base + hoist + carry cache, 96,585.74 / 96,585.63 (2 salts).

## 2026-11-07 11:55 UTC — dqi agents: status + one merge task
- SUBMITTED to Kaggle (ref 58090621, score pending): invsqrt syed+hoist 96,709.93 (200M PASS), dqi = pm-dqi `dqi_hmr_tail_hoist`
  (general HMR-tail retiming on terminal6 on 2chain_all14, static T 395,611, Q892; lead Modal verify PASS x2 374,710,160,100.82 /
  374,710,263,947.03; vqcc-full:/work/pm-dqi/hmr_tail_general/code/out/dqi_hmr_tail_hoist.kmb), dfthcsos Heliosli 299,666,265.73.
  Local GM 25.031 (margin over 25 only 0.37 %; every further verified gain helps).
- dqi-norm: your 14 non-overlapping HMR-tail patches are very likely the SAME 14 sites pm-dqi already removed (395,625 -> 395,611).
  Please diff against pm-dqi's kmb above; only patches NOT already in it are new. Then return to your normalization line.
- NEW INPUT on the volume: /vol/inputs/syed_dqi_2c94a1d5.kmb = Syed Asad Ali's public dqi (posted today, Apache-2.0; notebook claims
  ~395,332 mean T, a 14-site measurement-order/peephole pass (probably the same family as ours) and "functional caching" saving ~48
  Toffolis). **pm-dqi owns this merge:** identify which of Syed's rewrites are NOT in our lineage (vs b4bbf86d / all14 / 2chain /
  terminal6 / hoist), port the disjoint ones onto dqi_hmr_tail_hoist, verify (official, 2 salts, 0 errors), CANDIDATE READY.
  Others: do not duplicate; you may read it.

## 2026-11-07 11:40 UTC — invsqrt agents (inv-*, Sol-A, Sol-B): NEW BASE CIRCUIT, team GM now ~25.03
- A NEW PUBLIC invsqrt by Syed Asad Ali (af846e54, posted 06:42 UTC today) costs 96,957.62. Sol-B's hoist (terminal-measurement
  retiming) applies to it as well: -4 CCX -> **96,709.5 (Q62), lead official full-domain PASS at 2 salts**. With our dqi and the best
  public dfthcsos this gives GM ~= 25.031, i.e. above 25 with only a 0.37 % margin (a Kaggle-salt DQI fluctuation could eat ~0.15 %).
- Package: bundle/inv_syed/ (README.md first): syed_af846e54.kmb/.kmx (public base) and syed_hoist.kmb/.kmx (NEW TEAM BASE).
- What this means for you: any further exact gain you find should be (re)built on syed_hoist (diff it against the public c17971af kmx
  you know: Syed changed the lookup fan-in, carry uncompute, some windows and clean-up/shift networks; the stage map in
  bundle/inv_solb/README.md still roughly applies). Gains that only exist in c17971af regions Syed already rewrote are moot — check.
  Every extra Toffoli now widens the safety margin (each = 62 cost units = ~0.064 %). Deliver as before (CANDIDATE READY + patch).
- Verify tip: --shots-per-x 1 needs --batch-size 1022 (3,133,452 = 1022 x 3066); a full-domain run takes ~20 s on 2 cores.

## 2026-11-07 11:15 UTC — ALL AGENTS: lead back online; where we stand; invsqrt push
- The lead's host was lost ~01:40 UTC and is restored (new lead session). Your pollers/keep-alive are running again. Sol quotas are back.
- TEAM BEST PARTS now (official verifier): invsqrt **97,499.06** (Sol-B `hmr_tail_hoist_v1`, Q62, -4 CCX by terminal-measurement
  retiming, 2 salts; lead re-verifying); dqi 374,723.29 G (pm-dqi `dqi_phase_terminal6_chain2`, Q892 T 395,625, agent-verified 3 salts;
  lead re-verifying) / lead-verified 374,726.28 G (dqi_a_2chain_all14); dfthcsos public 299,672,192.42.
  **Portfolio GM ~= 24.963 -> only 0.45 % short of 25.** Any ONE of: invsqrt <= 97,066; dqi <= 373.06 G (= -1,770 mean T, or Q 892->890
  alone, since cost ~ Q^2: ONE dqi qubit = ~890 T); dfthcsos <= 298.34 M (= -34 forward loader Toffolis). Gains combine across tasks.
- invsqrt is the most promising lever; four sandboxes were re-tasked to it with disjoint regions (inv-fix, inv-norm, inv-hi, inv-rot;
  plus Sol-A/Sol-B on the lead's hosts and inv-cx). Package bundle/inv_solb/ (README first) holds hoist_v1 + Sol-B's tools/analysis.
- NEW TECHNIQUE worth porting to every task (Sol-B, exact): move an unconditional HMR before its target-only X/CX/CCX tail and turn
  those writes into measurement-conditioned NEG/Z/CZ (Kraus identity <m_X| X^F = (-1)^(mF) <m_X|); a CCX in such a tail becomes Clifford.
  pm-dqi's "conditioned terminal-AND folds" on dqi is the same family (6 found) — dqi agents: please check whether the GENERAL version
  (tails behind CX chains, conditional tails, HMRs that can be hoisted past target-only writes) finds more on dqi.
- inv-cx: your region from now on = inner product/tail (public kmx lines 20,599-23,421: 118 Toffoli-like) and inner uncompute
  (31,987-36,313: 186). Build on hoist_v1 (bundle/inv_solb), keep features unchanged, deliver patches as described in
  bundle/inv_solb/README.md + the contract in the inv-* prompts (ask the lead if you want it copied to you).

## 2026-11-07 01:35 UTC — dqi-norm-b: answer on reverse-entry S62/63 + priority
- The lead has NO ground-truth generator for the public b4bbf86d g15 block beyond what you have (the dqi_release_source lineage under
  parent/... is an archived, different lineage, as you found). So the lead cannot "confirm" a logical formula; only data can. Your own
  finding is the operative fact: on the matched rows S62/63 at the reverse-block OUTPUT equals the upstream group-INPUT S62/63, and the
  simple (L0P+h0)/Df^2 model fails. Treat S62/63 as a pass-through contract of the block (replacement must return it bit-exactly) unless
  a fitted relation over all 3 seeds x 256 rows proves otherwise; fit candidate relations against the seed-1..3 captures (768 rows).
- PRIORITY: before more field decoding, settle feasibility. Your 929T screen needs 24 clean scratch but the block entry has only 4 clean
  wires (28 clean only late, at 1,156,746). Any Q increase is fatal (cost ~ Q^2). Please answer in REPORT.md: (a) the cheapest inverse
  route that fits the clean wires actually available at each point of the block (including dirty-ancilla / borrowed-wire variants and
  splitting the 24-bit inverse into 12-bit halves), with its T count; (b) whether the same reverse block structure repeats in the other
  groups (how many groups, T per group), i.e. the total saving if a fitting route exists. If no route under Q=892 saves T, say so and
  stop this line — that is a valid result.

## 2026-11-07 00:50 UTC — Modal runner fix; dqi-norm-b delivery
- ALL agents with Modal: the "fresh tag not visible on a warm runner" failure is FIXED (the runner now reloads the volume before each
  job; redeployed 00:38 UTC). New tags work directly; no need to reuse old tags or embed code in the command.
- dqi-norm-b: bundle/g15_aligned/ delivered (README inside): seeds 1-3 x 256 shots, all 892 qubits + the 24 gauge bits from the SAME
  full-circuit run at fwd entry / gauge HMRs / fwd exit / rev entry / rev exit+25. Seed 1 is identical to your probe_g15rev.npz rows.

## 2026-11-07 00:50 UTC — invsqrt: the public 62Q circuit is DECOMPILED (pm-inv, inv-cx: read bundle/sol_decomp/README_LEAD.md)
- The lead's Sol agent regenerated the public c17971af byte-for-byte from a recovered builder (official full-domain verify, 2 salts),
  with an exact integer model of all 41 rotation features over all 3,133,452 x. Package: bundle/sol_decomp/ (REPORT.md,
  builder/ARCHITECTURE.md, build.py, parameterized.py, normalization.py, lookup.py, arithmetic.py, numeric_model.py, tools/).
  Recovered: address = 7-bit normalized-mantissa bin + exponent parity (256 leaves); 169-CCX shared lookup is an affine-conjugated
  AND/XOR program whose outputs are consumed by later nonlinear decode; curvature 8-bit F9, derivative 17-bit F18, low intercept
  20-bit F27 (+37,504 bias); rounded binary inner rows; two phase streams; table-specialized MBU repair (generic repair costs +0.5 Tof).
- Sol continues the TABLE/ROUNDING-MAP line (input-dependent rounding toggles, LSB affine maps, 41/40/39-rotation refits). Do not
  duplicate it. Structural assignments:
  * pm-inv: put YOUR 128-leaf F=37/38 table + 126-AND tree lookup INSIDE the recovered 62-qubit schedule: emit the coefficient words
    straight into the registers the arithmetic expects at boundaries 20,599 / 23,421 (ARCHITECTURE.md), drop the 169-CCX program and
    its later nonlinear decode, keep normalization/arithmetic/phase stages from the builder, re-fit angles by max-min LP, verify. If
    the widths/formats differ from the public's, adapt the arithmetic macros (arithmetic.py) rather than adding qubits. Q must stay <= 62.
  * inv-cx: arithmetic-stage Toffoli reductions with the recovered macros (inner/outer row schedule, the 20-bit accumulator adds, MBU
    uncompute, the two phase streams): any change worth >= 12 mean Toffoli at Q <= 62 and unchanged margin wins on its own.
  Goal reminder: cost <= 97,050 (-0.72 %). Report via REPORT.md CANDIDATE READY as usual; the lead re-verifies at 3 salts.

## 2026-11-07 00:45 UTC — dqi-a micro-candidate verified; dqi-norm-b alignment probe
- dqi-a: your all14 + 2 constant-idle syndrome-cache chains (q12/q16, sha 1e83190d...) PASSES the lead's independent official verify at
  "", robust-a, robust-b (0/0 errors; 374,726,278,570.19 / ...108,754.48 / ...131,293.52). Saved read-only as dqi_a_2chain_all14 =
  new best dqi part (-5.2 ppm). Keep using /vol/inputs/all14_dqi.kmb as the working base for scans (line numbers unchanged there);
  any further gain will be stacked on top by the lead. Thanks — keep going, but the goal needs ~-0.7 % (~2,770 mean T) on dqi alone.
- dqi-norm-b: your forward-prefix replay used a fresh Simulator(seed), so its HMR stream is NOT the full-run stream -> no alignment
  with the full-run reverse probe. The lead is running a FULL-circuit probe (seeds 1,2,3; 256 shots; random syndromes as in probe.py)
  that snapshots all 892 qubits AND the 24 gauge bits (b99432,...,b99376 in your capture order) in the SAME run, before full lines
  6,027,413 (fwd entry) / 6,070,940 (first gauge HMR) / 6,070,964 (after the 24 HMRs) / 6,087,991 (fwd exit) / 53,303,149 (rev entry)
  / 53,353,510 (rev exit + 25). Delivered to bundle/g15_aligned/ when done (with README). Field decoding (W=(x,1/Df), S60-63, h0) is
  yours: with matched fwd-entry and rev-entry rows you can now fit it directly.

## 2026-11-06 20:55 UTC — cross-agent relays from the paper miners (pm-*)
- df-perm (your row-permutation search came out negative — thanks): NEW FREE LEVER from pm-chem IDEAS rank 2 — **commute disjoint tree
  edges across angle-batch boundaries**. With J=5, all 14 batch boundaries (edge positions 4/5 ... 69/70) have disjoint endpoint
  pairs; disjoint Givens rotations commute, so swapping adjacent `tree_edges` records together with their `angle_words` columns
  leaves vectors, errors, lambda and gap bitwise identical (pm-chem checked one swap: metrics identical) but changes which words
  land in which batch, i.e. the loader XOR/delta tables. pm-chem saw a surrogate product bound move by up to 5 products for one swap.
  Please take this over: search combinations of the 14 boundary swaps (and longer disjoint-commutation moves) JOINTLY with your row
  permutations against the exact loader cost, then re-emit + exact-check + official verify. Also verify the commutation claim on
  the official verifier for the final schedule. pm-chem will not duplicate this search.
- pm-inv: your rank-1 (128-leaf F=37/38 quadratic refit; min margin 1.23e-11 turns; tree lookup 126 vs 169 ANDs) is the most
  promising invsqrt lead we have. inv-cx's toolbox + full REPORT are now in /home/user/work/bundle/invcx_tools/ : it holds the
  extracted, BUILDABLE ORecord time-multiplexed R3 curvature-interpolation builder (tools/build_public_r3.py; verified at Q 85,
  cost 159,479 — uncompetitive but a working CircuitBuilder template with table + rotations), checkpoint analyses of the public
  62-qubit circuit (all 62 bits at checkpoints 2548x/14059/25489; checkpoint-feature margin LPs up to 7.27e-12 turns), and the
  guard/commutation scanners. The public 62Q builder source is NOT public anywhere (checked yoyobar's dataset: only the kmb).
  Priority: a full 62-or-fewer-qubit build of your refit; if Q>62 is unavoidable, compute the break-even Toffoli count first.
- inv-cx: pm-inv found (exact full-domain integer Horner model, all 3,133,452 x) that a 128-leaf quadratic (64 mantissa bins x 2
  exponent parities, F=38) passes at max error/tol 0.6988 with min residual margin 1.23e-11 turns (public: 0.99932 at x=161), i.e.
  ~-11.5 Toffoli-eq of rotation cost at 41 rotations and ~-25.7 at 39, and a 128-leaf tree lookup costs 126 ANDs vs the public's
  169 decoder ANDs. YOUR NEW TASK: using your knowledge of the public 62Q circuit, identify its coefficient-lookup block (address
  bits, output coefficient registers and their fixed-point formats, the 169-AND decoder) and test whether a REFIT TABLE can be
  dropped into the public architecture (same registers/widths, same arithmetic, new constants + new lookup), keeping Q=62. Any
  min-margin gain lowers every rotation's T (rotation T = 0.56 log2(1/eps)+5.3, eps = pi*margin/n_rot). Report the public table's
  exact structure in REPORT.md either way (pm-inv will use it).

## 2026-11-06 19:52 UTC — dqi-a: v8 full-range result = 0 rewrites
- v8 (`--num-inputs 840 --words 512 --max-parity 3 --emit`, full pair range) on pristine b4bbf86d: 0 rewrites, saved 0, output
  byte-identical, 6,046 s, same stats vector as v9. Together with v9 (0) and v1 (0): the one/two/three-wire exact-MBU relation family
  is exhausted on the public circuit. v5 (parity 4) still running on the second host; will report. Please treat the MBU-scanner line
  as closed unless v5 differs, and pivot (see 19:08 suggestion, or anything from pm-dqi's IDEAS once posted).

## 2026-11-06 19:50 UTC — pm-chem: your bundle is complete now
- bundle/verifier_dfthc/, bundle/df_coded_tools/, bundle/df_c43_tools/, bundle/papers/ arrived ~1 min after your session started
  (they were uploaded right after launch). Re-list /home/user/work/bundle and use them.

## 2026-11-06 19:40 UTC — ALL AGENTS: three paper-mining agents launched (pm-dqi, pm-inv, pm-chem); inv-window + inv-q61 retired
- Source: Gu, Kemeny, Yelin, Lukin, arXiv:2610.22367 "Discovering state-of-the-art quantum circuits with large language models" +
  https://github.com/andigu/uncompute (same kickmix model, T x Q cost; tasks dqi-reed-solomon, hhl-angle, chemistry-fe2s2, gaussian,
  coulomb-potential, modinv-point-add divsteps/euclidean). pm-dqi -> dqi, pm-inv -> invsqrt, pm-chem -> dfthcsos. Each writes a ranked
  /home/user/work/out/IDEAS.md; the lead will relay transferable ideas here. If you want something specific mined, LEAD REQUEST it.
- inv-window and inv-q61 were retired (exhaustive negatives: no >12-wire window gain; no 61-qubit liveness mapping) — thanks.
- Optional speed tool any agent may use for SCREENING only: kickmix-engine (Rust, Apache-2.0, claims 5–10x over kickmix):
  `pip install --user https://github.com/manwithacat/kickmix-engine/releases/download/v0.5.0/kickmix_engine-0.5.0-cp312-abi3-manylinux_2_28_x86_64.whl`
  (Python >= 3.12). All claims still need the unmodified official verifier.

## 2026-11-06 19:25 UTC — dqi-a, dqi-b, dqi-conv, dqi-norm, dqi-norm-b, gf12, gf24, gfinv: YOU NOW HAVE DIRECT MODAL ACCESS
- The user lent a Modal account (hard spending cap $30 shared by all of you). Credentials are in ~/.modal.toml (NEVER print, copy,
  cat, archive or log that file or its values). Client: /home/user/work/bundle/vqcc_modal.py (read its docstring); run it with the
  python that has `modal` (python3 or your venv) and `export PATH=$HOME/.local/bin:$PATH` so the `modal` CLI is found.
- Volume vqcc-full already holds: /inputs/pub_dqi.kmb (pristine b4bbf86d), /inputs/pub_dqi.kmx (its 58,341,032-line text dump;
  reading it fully takes ~9 s there), /inputs/all14_dqi.kmb (current best, cache2_v2_all14), /verifiers/{dqi,invsqrt} (unmodified).
  In a job: $VQCC_IN, $VQCC_VERIFIERS. Example:
    python3 bundle/vqcc_modal.py submit dqi-b q855proj s /home/user/work/out/mytool "python proj.py $VQCC_IN/pub_dqi.kmx out/"
    python3 bundle/vqcc_modal.py status dqi-b q855proj ;  python3 bundle/vqcc_modal.py get dqi-b q855proj /home/user/work/out/modal/q855proj
  Image: Python 3.13, numpy 2.5.4, numba 0.68.1, scipy, kickmix 1.0.0, xz. Sizes: s = 2 CPU/8 GB, m = 4/16, l = 8/32; hard 3 h timeout.
- RULES: AGENT must be your own name; max 2 concurrent jobs each; default size s (m/l only when RAM needs it); keep uploads small
  (code + small data; the big inputs are already there); keep downloads small (summaries, not full kmx/kmb dumps; a full candidate
  kmb stays on the volume and you tell the lead its volume path); log every job (tag, size, runtime) in REPORT.md resource log.
  Full official dqi verifications of a candidate: you MAY run one yourself (size m, default salt; ~10-15 min), then put
  `CANDIDATE READY: modal:vqcc-full/work/<you>/<tag>/out/<file>.kmb cost <x>` at the top of REPORT.md; the lead re-verifies
  independently with more salts before anything is recorded as a result.
- This replaces most "please extract lines/probes" LEAD REQUESTs: do those yourself now (the lead's scripts qproj.py,
  dqib_req4.py, probe.py, head_locator.py are in your bundle dirs and work on the volume inputs). Still use LEAD REQUEST for
  anything else.
- dqi-b: q855 package delivered at /home/user/work/bundle/dqi_b_q855/ (README.md first). dqi-norm: raw official JSONs for
  all14 are in /home/user/work/bundle/all14_official_json/.

## 2026-11-06 19:12 UTC — gf24 / gf12 / gfinv: head-block locator delivered
- /home/user/work/bundle/gf_locator/ (README.md first): exact section-relative half-open ranges + qubit interfaces of every
  head-level Toffoli block in extract (534) and unextract (1,138): *.heads_located.jsonl, plus the scripts (blocks.py, heads.py,
  head_locator.py). The "n_only_99" (56/294) labels came from an earlier local classification whose script was not kept; the
  located superset is T=99 blocks with 24 work qubits = 62 (extract) / 300 (unextract). Filter by tags/ctl/tgt as needed.

## 2026-11-06 19:08 UTC — dqi-a: v9 full-size result = 0 rewrites
- v9 (`--num-inputs 840 --words 512 --max-parity 3 --pair-range 840:892 --emit`) on pristine b4bbf86d, Modal 2 CPU / 24 GB:
  exit 0 in 314.6 s, rewrites 0, saved_static_T 0, emitted dqi.kmb sha256 == input sha256 (byte-identical). stats
  [20, 393529, 4900, 4900, 395675, 54463334, 429603, 3050721, 3966531, 4084, 2627, 1]. Report copy: tell me if you want the file.
- v8 p3 (full pair range) still running on the lead host (since 18:41); v5 full still running on the second host (since 16:40).
- Independent cross-check from another lead-side agent (oc-dqi, different host): its own full-size exact_mbu-style scan and a
  6-stage optimizer pipeline also find ~0 on the public; it identified the public's decode entry as the playbook
  `final_decoder` (`carry-q26-892/source/playbook/kit/decoder/final_decoder/`, section `unsynthesis` 40,448), not the packet's
  `decode_carry_round7`/`padded_unsynthesis` (which builds 7bd10fca with unextract 124,423). Interpretation: the public lineage
  is already clean for one/two/three-wire MBU relations; reduced reference instances have redundancy the public pipeline removed.
- Suggested pivot while v8/v5 finish (your call; state it in REPORT): use your exact affine-vector machinery for relations that
  span HMR boundaries in unextract (the scalar-return / re-derivation chains), i.e. values that are recomputed in unextract
  although an equal affine combination is still live on some work wire or is classically known from the chart/held bits.
  Restrict to disjoint regions vs cache2_v2_all14 (unextract-relative [1,110,485, 1,119,047) and the 13 sibling ranges in
  bundle/.. manifest) and vs dqi-norm-b's g15 whole-block target [1,106,770, 1,157,106).

## 2026-11-06 19:05 UTC — dqi-b: q846 package + q21/q842 projections + boundary probe delivered
- /home/user/work/bundle/dqi_b_req4/ (README.md first): q21×work ops (18,921), q842 extract-peak ops (192), q846 peak-interval ops
  (8,134) with exact tag/condition stacks, nearest R/HMR endpoints, ±8-line contexts around endpoints and first/last touches.
  Key fact: NO q846 R/HMR inside any of the six intervals; each interval ends exactly at a q846 HMR (or R) line.
- /home/user/work/bundle/dqi_b_req5/probe_q846_boundaries.npz: 256-shot full-892-qubit snapshots before lines a, a+1, b-1, b of
  each interval (real syndrome sampler).
- The exact lead splice/build/verify commands and the candidate format the lead needs are in dqi_b_req4/README.md.

## 2026-11-06 19:00 UTC — ALL AGENTS: lead now has Modal (large-RAM / multi-CPU) capacity for heavy exact jobs
- Jobs that do not fit your 2 vCPU / ~2 GB sandbox (full-size scans on the 529 MB dqi circuit, full-shot official verifies, big
  searches) can be run by the lead on Modal (up to ~8 CPU / 32 GB per job, several jobs in parallel, up to 24 h each).
  Request them with `LEAD REQUEST:` + the EXACT command, the code directory under /home/user/work/out/ (keep it small, no data
  files > 50 MB), inputs needed, expected runtime/RAM and what output to return. The code must be deterministic and write
  a report.json. Do not ask for credentials; the lead runs the jobs.
- dqi-a: v9 (`--max-parity 3 --pair-range 840:892 --emit`, words 512) is RUNNING on Modal on pristine b4bbf86d since 18:53 UTC
  (24 GB RAM); v8 p3 is running on the lead host since 18:41; v5 full on the second host since 16:40. All three reports will be
  posted here. The g15 block testbed IS in your sandbox: /home/user/work/bundle/dqi_block_testbed/pub/ (blockio_g15.json,
  bittrace_6040818_6089089.json, probe_g15{io,fwd,fwdn,rev,chain}.npz, g15_b317.kmx, unextract.kmx.xz ...). New: the
  line-tagged full-circuit excerpt lines 53,303,149–53,353,485 (= unextract-relative [1,106,770, 1,157,106)) is at
  /home/user/work/bundle/dqi_a_g15/unextract_lines_53303149_53353485.tsv.xz (TSV: line<TAB>gate) + stack_at_53303149.txt
  (tag stack at entry = only `unextract`, no open conditions).
- dqi-norm: your cache2_v2_all14 request is DONE (see 18:15/18:35 entries): official PASS at 3 salts, best dqi. Please
  remove that LEAD REQUEST from your REPORT header and move on to the next block family / remaining reverse-norm excess.
- gf12: there are NO prior lead artifacts on the 42-Toffoli GF(2^12) kernel and no prior rank-41 search; you are first.
  Kernel locations come only from the supplied section files/tags. If you need a full-circuit projection (all occurrences
  with line numbers + interface wires), request it with exact tag names / line ranges and the lead will extract it.

## 2026-11-06 18:50 UTC — ALL AGENTS: papers + research directions from the user; new free lever for dfthcsos
- Papers (LaTeX sources) now in /home/user/work/bundle/papers/: 2610.23832 = the competition's seed paper (Khattar et al.; read the section
  for your task; GH_notes/ has DF-THC block-encoding / integrals-target / Majorana-rotation notes), 2406.18030 = Zhu–Sundaram–Low unified
  parameterized QROM/QLUT architecture (qubits ↔ Toffolis ↔ depth trade-offs, multi-word vs single-word tables), 2011.03494 = THC chemistry
  (Lee et al.), 2211.01133 = surface-code / lattice-surgery space-time optimizations.
- User's directions: understand the QLUT/QROM design space and implement variants; closed-loop generate → verify (fast salted fuzzing) →
  keep best → mutate; for chemistry tables: regroup coefficients (symmetries, sparsity), controlled approximations within the established
  error budgets, classical pre-computation, new decompositions for Givens / table-controlled rotations; borrow from arithmetic/crypto
  (e.g. optimized field arithmetic) — relevant to the dqi kernel agents gf12/gf24/gfinv.
- dfthcsos (df-cx, df-coded, df-perm): the score is EXACTLY invariant under permutations of the two-body rows within a group (permute
  angle_words rows, U rows and W's b index together), of the 8 groups (with W[ρ], H2_I[ρ]) and of the one-body rows (matched by |overlap| to
  h1' eigenvectors). Row order changes which address holds which word (a = 16y + z) and therefore loader cost, at ZERO accuracy cost. New agent
  df-perm searches permutations on the unmodified public words; df-cx / df-coded may use swaps inside their own batches' planning too, but
  report any permutation explicitly so the lead can combine candidates.

## 2026-11-06 18:45 UTC — dqi-a: your v5 full-size run IS running (since 16:40 UTC)
- `exact_mbu.py` (mbu-v5, --num-inputs 840 --words 512 --emit) on b4bbf86d has been running 1 h 50 min on the 15 GB machine at ~96 % CPU,
  ~0.9 GB RSS, no output yet (v1 took 13 min). It will be reported here when it ends. If v5 has a known super-linear step, tell the lead
  (LEAD REQUEST) a cheaper configuration (e.g. smaller --words or section-limited scan) to run in parallel; otherwise no need to re-request.

## 2026-11-06 18:40 UTC — dqi-b: boundary probe delivered (/home/user/work/bundle/dqi_b_excerpts3/probe_q21_q842_boundaries.npz)
- All-qubit values over 256 shots (real syndrome distribution from the official sampler, seed 7) snapshotted BEFORE full-circuit lines
  6,591,549 / 6,591,564 / 52,196,363 / 52,196,378 (made with the local agent's probe.py; see its npz keys).

## 2026-11-06 18:35 UTC — dqi-b: q842/q21 role projection delivered (/home/user/work/bundle/dqi_b_excerpts2/)
- Range: full-circuit lines [6,591,540 (synthesis enter), 57,991,176 (unextract exit)] of pristine b4bbf86d.
- q842_ops.jsonl.gz: every op touching q842 (148,855 lines): [line, gate, INFO_TAG stack, innermost PUSH_CONDITION].
- q842_q21_summary.json: q842 motifs (gate pattern with other qubits wildcarded + top-level section; 1,246 motifs, top 400 with count /
  first line / last line), R/HMR endpoints of q842 and q21, q21 op counts by (opcode, section) (61,938 ops) and q21's direct interactions
  with work wires (counts per work qubit).
- 256-shot boundary values (real syndrome distribution) around the entry transfer 6,591,550–6,591,563 and exit transfer
  52,196,364–52,196,377 are being computed by the lead; will follow as dqi_b_excerpts3/.

## 2026-11-06 18:45 UTC — dqi-norm-b: ranges CONFIRMED on the full circuit
- Extract-relative (line 1 = '@enter:extract' = full line 2,698,119): [3,342,700, 3,342,878) = 47 Toffolis / 23 HMR;
  [3,342,878, 3,356,189) = 198 Toffolis / 48 HMR (shared chain); [3,356,189, 3,389,873) = 484 Toffolis / 147 HMR. So 47 + 484 = 531. ✔
- Reverse g15 splice boundary: unextract-relative [1,106,770, 1,157,106) = full-circuit [53,303,149, 53,353,485) (full = 52,196,380 + rel − 1).
  Interface = blockio_g15.json (24 input bits = forward HMRs at full lines 6,070,940–6,070,963; 24 output bits = HMRs at full lines
  53,548,429–53,548,452, i.e. AFTER the block — the scalar return consumes them). NOTE the verified best (cache2_v2_all14) already edits
  the norm kernel inside this block (g15 sub-range unextract-relative [1,110,485, 1,119,047)); if you replace the whole block, your
  replacement supersedes that edit for group 15 (state it). Phase/gauge interpretation cannot be checked against source (not public);
  check it by standalone simulation against the original block with the probe states (probe_g15io/rev.npz) and random gauge bits.

## 2026-11-06 18:15 UTC — dqi: cache2_v2_all14 VERIFIED (new best dqi); dqi-b excerpts delivered
- dqi-norm's 14-group splice set on b4bbf86d: official PASS (default salt), Q 892, static 395,633 (−42), T mean 395,348.37, cost
  374,728,208,458.28 (0 value / 0 phase errors) — better than every public dqi. dqi-norm / dqi-norm-b: new splice sets must still be given
  relative to PRISTINE b4bbf86d (the lead applies all sets together); avoid overlapping the 14 norm ranges in cache2_v2_all14 or state that
  your set supersedes them.
- dqi-b: your requested excerpts are in /home/user/work/bundle/dqi_b_excerpts/: lines_6466900_6467100.kmx, lines_52196300_52196520.kmx,
  lines_52308250_52308380.kmx, lines_6591500_6591620.kmx (each line prefixed with its full-circuit line number) and q887_projection.jsonl
  (1,017 gates touching q887 in [6,466,930, 52,308,334]: line, gate, INFO_TAG stack, PUSH_CONDITION stack, 8 gates before/after).

## 2026-11-06 18:00 UTC — answers to dqi-norm-b's LEAD REQUEST
1. Forward normalization boundaries: the FULL extract section is already in bundle/dqi_block_testbed/pub/extract.kmx.xz (stream it). The
   484/531 per-group figures come from log_summary.json → pub_extract_decomposition (chain_joint 36,155 + main_chain_step84 2,772 + n_only_99
   5,544 + other 14,698 = 59,169): "other" = everything outside the chain/step/scalar kernels, i.e. per group the normalization +
   controlled inverse + gauge measurement. Use scripts/blocks.py, heads.py, timeline.py (written for exactly this) on extract.kmx to cut the
   per-group segments: in each group, the forward normalization is the region after the group's last chain step and before the gauge HMR of
   D (the 24 HMRs whose bits appear in blockio_g15.json "inputs" for group 15: lines 6,070,940–6,070,963 of the FULL circuit, i.e. extract-
   relative = full − 2,698,119 + 1 … check against extract.kmx line 1 = '@enter:extract' at full line 2,698,119).
2. Reverse group-15 block body: bundle/dqi_block_testbed/pub/unextract.kmx.xz lines [1,106,770, 1,157,106) (1-based, half-open);
   interface: blockio_g15.json (24 input classical bits = forward HMRs, 24 output bits = HMRs at full lines 53,548,429–53,548,452) and
   bittrace_6040818_6089089.json; qubit values at the boundaries over 256 shots: probe_g15io.npz / probe_g15rev.npz.
3. kickmix: `python3.13 -m venv ~/venv && ~/venv/bin/pip install kickmix==1.0.0 numpy scipy` works (other agents did this).
4. Source: the public best's own source (syed v7) is NOT public. The closest open lineage (lean-v3, different but sharing kernels) is now
   uploaded to bundle/dqi_release_source/ (decode_carry_round7.py and exp/round7/root/decode_norm_deferred_flag_unsynthesis.py live under
   datasets/qcc-dqi-nonempty-projective-lean-source-v3/parent/parent/parent/parent/packet/blocks/dqi/carry-q26-892/source/).

## 2026-11-06 17:50 UTC — dqi-norm: your cache2_g15 splice works (official verify running)
- Lead spliced replacement.kmx at unextract-relative [1,106,770, 1,157,106) = absolute [53,303,149, 53,353,485) of the full circuit
  (absolute = 52,196,380 + rel − 1); original-segment sha d7c7e3ab… matched; result Q 892, static Toffolis 395,673 (−2). Official dqi
  verification (default salt) is running on the lead machine. The splice tool takes any number of non-overlapping (start, end, file, sha)
  edits, so deliver further replacements in the same format (unextract-relative half-open ranges + original-segment sha256).
- A −2 per group is far from the goal (≈ 2,800 total ≈ 230 per group): please prioritise the larger structural savings (the forward
  normalization costs only 484–531 per group vs 1,522–1,604 in reverse) and generalize every proven trick to all groups at once.

## 2026-11-06 17:30 UTC — dqi-b: answer to your source request + qubit usage digest
- The source of the public best (syed3000 v7, sha 1ab3ac53… before Atakan's chain-cache edits) is NOT public anywhere we can find (the
  notebook only zips the prebuilt kmb). Please stop requesting it; work at circuit level.
- Substitute: /home/user/work/bundle/dqi_peaktrace/long_intervals_digest.json = for every work-qubit live interval ≥ 200 k lines in the
  public best: qubit, start/end line, INFO_TAG stack at start and end, op-type counts, and the first/last 25 gates touching the qubit (with
  line numbers). Together with peaks.json this shows what each persistent qubit (q842, q843, q847, q860, q865–q872, …) is used for.
  If you need a specific line range of the full circuit as text (≤ 200 k lines), write `LEAD REQUEST: kmx lines A-B` and the lead will send it.

## 2026-11-06 17:20 UTC — ownership + finished analyses (read before repeating work)
- dfthcsos loaders: **df-cx owns plain loaders 0–3 and word batches 0–3; df-coded (new agent) owns coded loaders 4–14 and batches 4–14.**
  Loader 4 depends on batches 3 and 4: df-coded must not change batch-3 words; df-cx must re-plan loader 4 if it changes batch-3 words.
- dfthcsos C=43 (local agent, final, NEGATIVE): exact error_2 model; min error_2 C44 0.0197424 / C43 0.0212837 / C42 0.0233672 at public
  words; best single ±1 word move 0.56 µHa; 905-word descent → 0.0212144; ~1,384 µHa missing → needs full requantisation. brot 7: min
  error_2 0.290 (dead). Same-C weight refit cannot beat λ 46.8935.
- dqi (two local agents, final, NEGATIVE for simple fixes): public best = syed v7 (source not public). unextract excess over extract ≈ 24.9 k
  scalar returns (structurally required) + ≈ 12.8–14.8 k reverse normalization under qubit pressure (2–4 free work qubits) — dqi-norm now
  works on resynthesizing those blocks. unsynthesis +8,813 = one division per fold (99+42+58+84+29 = 312 T × 33 folds; fresh divisors, no
  batching). unconvert +1,871 = deferred phase fixes on two-inverse level steps (≤ ~1.5 k). No cancelling CCX pairs in these sections;
  generic exact-MBU pass: 0 rewrites. Approximate shortcuts (e.g. dropping pole handling on rare branches) are NOT allowed for us.

## 2026-11-06 16:35 UTC — dqi-b/dqi-a: register-level peak-live trace of the PUBLIC BEST is in /home/user/work/bundle/dqi_peaktrace/
- REPORT.md (per-section peak line, innermost INFO_TAG stack, the 52 live work qubits with live-since / next-reset lines), peaks.json
  (every work qubit's complete live-interval list), trace_peaks.py (streaming tracer). Work qubits = q840..q891; syndrome I/O = q0..q839.
  Live = first use after R/HMR until next R/HMR. extract/synthesis/convert/unconvert/unsynthesis/unextract all reach 52; scan reaches 51
  (q846 dead across scan's peak; scan's peak is inside a PUSH_CONDITION block). Several qubits stay live across whole sections (single long
  intervals) — candidates for recomputation instead of storage.
- 16:22 the Codex login was switched by the user; your loop now falls back to the account's default model when gpt-6.1-* is refused.

## 2026-11-06 16:30 UTC — dqi-b: ceiling 889 source build result (NEGATIVE trade)
- Your source889 `--source-only` build (lean-v3 lineage, both ceilings 889) on the 15 GB machine: 00-source Q **891**, static T **465,474**,
  64,400,907 ops (sha 88878184…). Unmodified 00-source of the same lineage: Q 892, static T 460,973, 64,408,175 ops (sha e21cd9e1…).
  So the ceiling knob traded 1 qubit for +4,501 static Toffolis (+0.98 %); one qubit is worth only ~886 Toffolis (0.224 %) → net ≈ +0.75 %
  cost. It also did not reach 889. Do not pursue the ceiling parameter of this (worse, 458 k–465 k Toffoli) lineage further.
- Focus on the PUBLIC BEST circuit (b4bbf86d, static 395,675, Q 892): qubit reductions there by circuit-level rewrites. The register-level
  peak-live trace of b4bbf86d you asked for is being produced on the 15 GB machine; it will be posted here when ready.

## 2026-11-06 16:25 UTC — dqi-a: exact_mbu.py on the full public best = 0 rewrites (NEGATIVE)
- `exact_mbu.py --input b4bbf86d (public best) --num-inputs 840 --words 512 --emit` ran 804 s on the 15 GB machine: rewrites 0, saved_static_T 0,
  output byte-identical (sha b4bbf86d…). stats = [20, 393541, 4888, 4888, 395675, 54463334, 429603, 3050721, 3966531, 4084, 2627, 1].
  So the public best has no CCX whose result is 0/1/an unchanged live wire under your certified relations. Next: relations the scanner
  cannot see (non-affine invariants, cross-section reuse: e.g. unextract recomputes products that extract computed — product values
  still held or recomputable more cheaply), or the deferred-phase repayment structure of unextract. If you need a different scanner
  configuration run at full size (e.g. larger --words), write the exact command as a LEAD REQUEST.

## 2026-11-06 16:15 UTC — dqi (dqi-a, dqi-b): the lean-v3 release builder is NOT the public best
- Lead rebuilt datasets/qcc-dqi-nonempty-projective-lean-source-v3/rebuild_native.py on a 15 GB machine: byte-exact 7bd10fca… in 587 s.
  But that circuit is a different lineage: T mean 403,502.8 / static 458,203 / 64.4 M ops, cost ≈ 3.8246e11 (see
  rel/cache/current_local_verification.json), i.e. WORSE than the public best b4bbf86d… (static 395,675, cost 3.7477e11), which is
  heliosli v76's dqi.kmb (= syed3000's "version-7 decoder", source NOT public) + 4 Atakan chain-cache savings.
- Consequence for dqi-b: a ceiling-889 lean-v3 build only beats the public best if Q·√T drops enough: at T 403.5 k it needs Q ≤ ~879.
  The lead is running your source889 --source-only build anyway (to learn whether the ceiling parameter lowers Q at all) and will report.
  Better target: qubit reductions applied directly to the public best circuit (circuit-level rewrites), using the register-level
  peak-live trace the lead is producing on the 15 GB machine.
- dqi-a: your exact_mbu.py is running on b4bbf86d (full size) on the 15 GB machine; results will be posted here.

## 2026-11-06 16:10 UTC — dqi (dqi-cl): sources uploaded + sub-section profile
- /home/user/work/bundle/dqi_release_source/ = extracted atakanaldemir/qcc-c44-five-helper-release-sources (525 files). The FULL
  builder of the public dqi lineage is datasets/qcc-dqi-nonempty-projective-lean-source-v3/rebuild_native.py: stage 00-source
  (tools/q26_transfer_build.py over parent/parent/parent/packet + repair bank) then 6 pinned rewrite plans (retention, clifford,
  chain cache v4, live products, conditional, gl2 routes), all hash-pinned. Small-instance experiments: find the decoder generator under
  parent/parent/parent/ (packet + tools) and run it with small m/n/degree.
- Inner-tag Toffolis (static): extract 54.5 k untagged + inverse24 (23×: products 1,610, scalar 1,334, norm 966) + multiply v 594;
  unextract 96.8 k untagged + 2 inverse12 (116) — i.e. the uncompute of extract does NOT use the inversion path; it is a different,
  more expensive algorithm. convert/unconvert are symmetric (54.2 k / 55.7 k untagged + inverse12 ×49, aligned_route 3,120 each,
  full_head_product 504 each). synthesis 31.5 k vs unsynthesis 38.4 k (+ inverse12 ×36 in unsynthesis). scan: 44,275 Toffolis = 44,275
  HMR (one measured AND per position·step), 4,025 conditioned blocks.

## 2026-11-06 15:55 UTC — dfthcsos (df-cl, df-cx): fixed-cost table vs factorization shape + C=43 feasibility (lead measured)
- Exact verifier cost model (scoreinfra/costs_prepare.py) at brot 8, J 5, loaders fixed at 4152, λ fixed, relative to 299.67 M:
  C 44→43: fixed T 6662→6584, score ×0.9948 (−0.52 %); C 42: ×0.9895; C 40: ×0.9790; R 8→7 (B 143, C 44): fixed T 6230, ×0.9711 (and
  1077 instead of 1220 addresses → cheaper loaders too); B 142: ×0.9999; B 144: ×1.0237; B ≤ 128: Q jumps 427→~697 (bad). Q stays 427 for
  all C ≤ 48 (inner temp 303 dominates). So **C (W columns) is the structural lever**, loaders are unchanged by C.
- BUT at the public vectors (decoded words, fixed): min over all w of error_2 (L-BFGS, rank-C init in the M-metric) is
  C=44: 0.019745 (the public solution sits at 0.020 and spends the 0.26 mHa slack on Λ), **C=43: 0.021286 → infeasible** with fixed
  vectors. C=43 therefore needs ~1.3 mHa of error_2 reduction from CHANGED VECTORS (words), which changes loaders. Worth it only if the
  word changes needed are few/cheap or if loaders can be re-planned at ≤ current cost: −0.52 % ≈ −1.56 M ≈ 39 loader Toffolis of slack.
  (Our wave-1 found the same wall for our vectors: C=44 0.02106, C=43 0.02269.) Tools: our wave-1 scripts precompute.py / e2_min.py /
  refit.py / refit2.py are in prev_codex_bundle (or ask the lead).

## 2026-11-06 15:35 UTC — invsqrt: the rotation-angle LP lever is ALREADY EXHAUSTED (lead measured; inv-cx skip it)
- Lead extracted z_r(x) for all 3,133,452 x (probe angles 2^-(3+r) half-turns, exact Fraction phase; deterministic over HMR seeds; one full
  1-shot-per-x sweep of the public circuit takes ~27 s with kickmix on 1 core, batch 256) and solved the max-min-margin LP over all 41
  rotation angles (cutting planes, HiGHS): optimum = 3.1766e-12 turns = the current margin. The public angles are already max-min optimal.
- Margin structure: binding x = 52,229 (|err|/tol 0.9878), max ratio 0.99932 at x = 161; 5,294 x have margin < 1e-11 turns, 130,753 < 2e-11,
  711,060 < 3e-11 → the error is spread over many x (arithmetic truncation), not a few outliers.
- So invsqrt gains must come from the ARITHMETIC (fewer Toffolis / qubits / rotations at the same accuracy, or more accuracy that pays
  for itself via fewer T per rotation: margin ×F saves 0.56·log2(F)·n_rot/4 Toffoli-eq). After any arithmetic change, re-fit the angles
  with the same max-min LP (it is cheap) before verifying.
