# audit-prior — red-team audit of dfthcsos prior conclusions (FINAL)

## 1. Executive summary

- **Cost model: all numbers VERIFIED.** Independent reimplementation reproduces outer 320, inner 4171,
  Givens 2250, persistent 84, words 40, inner-temp 303, angles fwd 4359 (= 4x307 + 9x285 + 282 + 284),
  score 311,465,857.0666 exactly. Sensitivity figures (-0.01294 %/Toffoli, -0.19 %/product x15) verified.
- **lambda_eff floor 46.786 VERIFIED** (recomputed C0 = 559.13247, floor = 46.78618; proof corner argument
  repaired: lambda_eff^2 >= g.C0 jointly, so <= 0.85 % remains from lambda_eff). Deprioritize lambda work.
- **Lead's gauge story REFUTED as stated, with one genuine find:** {t,-t,pi-t,pi+t} is exact ONLY for t = 0
  (bit7 flip = global row sign, free in the metric). For t >= 1 all three re-encodings change the vector
  (measured dists 0.001-1.38). Consequence: word-(row,0)-bit7 is a TRUE free bit for all 1220 rows, i.e.
  circuits 0 and 1 each have one fully free delta column the community did NOT exploit (bound 217.8 vs 224.2).
- **Loader counting VERIFIED with a correction:** fixed-c dof = 178 exactly (tangent rank 3/3 trials);
  adaptive-c dof measured **217, not ~213** (bounds 183.9/167.5 vs 187/171 - marginally more headroom, same
  conclusion). dim arithmetic 39900/36350 reconstructed (rank-5 LSB slices save 710 each: 1140 -> 430).
  Don't-care stats reproduced EXACTLY (0.9705 % exact-zero, 1.88 % <1e-12, 0.79 % zero-words).
  Products independent, y-rank 76 / z-rank 15 (infra 80 provably minimal for this architecture class).
- **Biggest overlooked lever: cost model favors SMALLER R,C,B - feasibility is the only gate.**
  (R,B,C) = (7,143,44) saves 511 T (-3.3 %) at IDENTICAL Q = 427; (7,129,44) saves 539 (-3.5 %).
  Lead never scanned R < 8 (R = 8 was justified by loader capacity, an upper bound, not cost minimality).
  X-term spectrum is flat (all 360 terms have norm > 0.10, smallest 0.104) so retraining to RC = 308 is hard
  but not ruled out: the "~290 spectral floor" could NOT be reproduced (naive pair-SVD gives resid_300 = 6.67,
  wrong approximant class since X⊗X terms are high-rank) - verdict UNCERTAIN, needs lead's derivation.
- **Cliff map (all verified in the verifier's own model):** B = 128/129 (Q 698 vs 427), B = 143/144 (+362 T),
  k2 = 5 "equality miss" (600 < 600 false forces k2 = 4), brot = 9 (temp 606, Q 735), sel 11 -> 12 at L > 2048,
  R = 9 needs J <= 3 (L = 1363 exceeds 77-block capacity at J = 5). B = 129 is cheapest in-band (-28 T).
  C = 26 parenthetical corrected: Q = 426 CONFIRMED (inner temp drops to 302), -10.1 % stands.
- **Validity traps inventoried** (17 hard rules with code lines); the kill-list for tempting ideas:
  variable-J, selection-bit hiding, extra word registers, Z_POW, linear-L word update, seed grinding,
  shift editing (H1_I/Hsym_lower ignored), unsampled-branch tricks. No new loophole found in the rules.

## 2. Claims table

| # | Claim | Verdict | Evidence |
|---|-------|---------|----------|
| 1 | T_total = 2.4359 fwd + 320 + 4171 + 2250 = 15459; Q = 84 + 40 + 303 = 427 | VERIFIED | `cost_rederive.py` (own impl) + `sweep_costs.py` (verifier import) matches `scoreinfra/costs_prepare.py`, `verify.py::resource_costs` (L491-493); `sweep_out.txt` |
| 2 | Per-circuit fwd 307/285/282/284; score 311465857.0666; sensitivities | VERIFIED | arithmetic + `311465857.0666053` recomputed; 2/15459 = 0.01294 %, 30/15459 = 0.194 % |
| 3 | lambda_eff >= 46.786 for every accepted submission; <= 0.85 % left | VERIFIED | `metrics_audit.py`: C0 = 559.13247, floor 46.78618; proof uses lam_h2 >= 1/4 sum W^2 + Lambda >= (C0+g)/2, lambda_eff^2 >= g.C0 |
| 4 | C pinned at 45 (C44 err2 0.02106 infeasible; C46 needs lam < 46.948) | VERIFIED (cost side) / UNCERTAIN (feasibility) | sweep: C44 -79 T, C46 +78 T, C26 -10.1 % (Q426 confirmed); feasibility is vectors-specific, not universal (RC = 352 > 290) |
| 5 | brot = 7 infeasible | VERIFIED (naive) / UNCERTAIN (retrain) | naive round err2 = 0.426, trunc 0.444 (21x over budget; lead 0.280 w/ partial opt - same conclusion) |
| 6 | B < 16 infeasible; shape pinned (B in [129,256] k2 = 4; L <= 1232; it = 303 min) | VERIFIED (direction) / qualifications | B <= 128 -> Q ~696-698 cliff CONFIRMED; B129 cheapest in band (-28); R < 8 never cost-scanned (see L1) |
| 7 | Gauge freedom fully spent (all angles in [-pi/2,pi/2)); no residual re-encoding | REFUTED (framing) / VERIFIED (no residual) | `gauge_probe.py`: t = 0 bit7 flip dist ~1e-16; t >= 1 transforms change vectors (0.001-1.38); only 1220 true gauge bits (word-0-bit7) |
| 8 | c-rank 35; b6 == b7 all words | VERIFIED | 91500/91500 b6 == b7; delta col rank 35 for k = 0,7,14 |
| 9 | Fixed-C counting 178 dof; bounds 224.2/204.2; community at 227/205 | VERIFIED | tangent rank 178 (3/3); 39900/178 = 224.16, 36350/178 = 204.21; decomps valid (14/15) |
| 10 | Adaptive-c ~213 dof; bounds ~187/171 | CORRECTED (217; 183.9/167.5) | tangent rank 217 (2/2); same conclusion (no constructive algorithm) |
| 11 | LSB slices rank 5 (k >= 4), 15 (k <= 3) | VERIFIED (sharpened) | `lsb_probe.py`: bits 0,8,16,24,32 rank 5 (k13-bit0 rank 4; k14 two 4s); 710 = 1140 - 430 per slice |
| 12 | Don't-cares 0.97 % exact-zero + 0.9 % <1e-12; community chose values (0.8 % zero) | VERIFIED EXACTLY | 888/91500 = 0.9705 %; 1722/91500 = 1.882 %; 0.788 % zero-words |
| 13 | Products independent; distinct fan-outs (226/227); y-rank 76 | VERIFIED (clarified) | rank = t for k = 0,4,7,14; distinct-c 227/227 (k0,1), 226/227 (k2,3 - the lead's case), 202/207 (k7); y-rank 76, z-rank 15 |
| 14 | Infra 80 minimal; community rigid | VERIFIED (infra) / NOT TESTED (rigidity) | y-rank 76 + z-rank 15 force full 69 + 11 basis; no local-edit test rerun (accept lead's negative) |
| 15 | k13 nonstandard controls | CONFIRMED (gap) | extractor fails on k13 (and only k13); its 284 counted by official verify only |
| 16 | Spectral floor R*C >= ~290 | UNCERTAIN | naive pair-SVD resid_300 = 6.67 (wrong class); X-term norms all > 0.10 (flat, hard but open) |
| 17 | Angle qubits count toward Q; CCZ/CSWAP/conditioned counted equally; 128 cap angles-only | VERIFIED | `verify.py` L491-493 (max incl. angles_temp); `circuits.py` L556 (mean CCX+CCZ+CSWAP, conditioned-when-set); L539 `rejection_reason` angles-only cap |

## 3. Methods

All code under this directory, runnable with `/workspaces/Quantum1/.venv/bin/python` (OMP_NUM_THREADS = 1).
Read-only use of the verifier (imports for exactness + independent reimplementation for cross-check):
- `cost_rederive.py`: from-scratch QR/QI/outer/inner/Givens/qubit reimplementation. Reproduces 320/4171/2250/40/44/303.
- `sweep_costs.py`: imports the real `SpinFreeData_V1`; sweeps R, B, C, brot, J. Output `sweep_out.txt`.
- `loader_audit.py`: own GF(2) solve/rank/Moebius; validates 14/15 community decomps, c-rank, b6 == b7.
- `lsb_probe.py`, `dof_probe.py`: per-bit slice ranks; tangent-space dof (bit-flip Jacobian rank) fixed/adaptive.
- `gauge_probe.py`: decode words on submitted tree; single-word {+128, negate, 128-.} transforms vs original
  (min-over-row-sign distance); don't-care census by tracking zero parent/child amplitudes; row-swap invariance.
- `metrics_audit.py`: real `dfthc_math` + reference: floor C0, incumbent metrics, brot-7 round/trunc error_2.
- `spectral_probe.py`, `xterm_probe.py`: pair-space SVD (time-boxed); X^{rc} norm spectrum (no fcidump needed).
No Modal/Novita used ($0). No verifier file modified; best candidate only read.

## 4. Results

### 4a. Cost-model cliff map (heuristic T/Q; angles fwd held at 4359 - shape changes need re-synthesis)

| Shape (R,B,C) | T_total | dT | Q | Note |
|---|---|---|---|---|
| 8,143,45 (base) | 15459 | - | 427 | it = 303 binds |
| 8,143,44 | 15380 | -79 (-0.51 %) | 427 | cheapest C cut; needs retrain |
| 8,129,45 | 15431 | -28 (-0.18 %) | 427 | cheapest in k2 = 4 band |
| 8,143,26 | 13927 | -1532 (-9.9 %) | 426 | infeasible w/ current vectors; feasibility = retrain |
| 7,143,45 | 15018 | -441 (-2.85 %) | 427 | RC = 315; L = 1077 |
| 7,143,44 | 14948 | -511 (-3.3 %) | 427 | RC = 308; top lever candidate |
| 7,129,45 | 14990 | -469 (-3.0 %) | 427 | sel drops to 10 (L = 979) |
| 7,129,44 | 14920 | -539 (-3.5 %) | 427 | max cost-side lever; RC = 308 |
| 6,143,45 | 14567 | -892 (-5.8 %) | 427 | RC = 270 < 290 floor - likely infeasible |
| 8,143,46/47 | 15537/15616 | +78/+157 | 427 | matches lead |
| 8,144,45 | 15821 | +362 | 427 | ceil(145/16) = 10 blocks cliff |
| 8,128,45 | 14260 | -1199 | 698 | k2 = 5 cliff (temp 575) - NET LOSS |
| 8,143,45 brot9 | ~14623 | -836 | 735 | temp 606 cliff - NET LOSS |

Structural rules confirmed: k2 = 5 misses by exact equality (`600 < 600` false at B = 143) forcing k2 = 4;
B <= 128 -> k2 = 5, temp ~574-575; brot = 9 -> k2 = 5, temp 606; sel 11 -> 12 only at L > 2048;
R = 9 gives L = 1363 (86 y-blocks > 77 workspace at J = 5) forcing J <= 3; J = 15 impossible at brot = 8.

### 4b. Loader findings

- Validity: 14/15 community decomps pass the exact checker; counts 227 (k0-3), 205 (k4-6,8-12,14), 207 (k7).
- Tangent dof: fixed-c 178 (3/3); adaptive-c 217 (2/2) -> bounds 183.9/167.5.
- LSB: word-LSB slices rank 5 for k >= 4 (k13 bit0 = 4; k14 has two 4s), 15 for k <= 3.
- Don't-cares: exact-zero 0.9705 %, <1e-12 1.882 %, incumbent zero-words there 0.79 %.
- True gauge: only (row, word-0)-bit7 (1220 bits; t = 0 theta->theta+pi = global sign). Circuits 0/1 each carry
  one fully free delta column (col 7): re-synthesis bound 217.8 vs 224.2 if exploited (needs synthesis work).
- Coupling noted: word-0-bit7 flips change delta_0 AND delta_1 col 7 (both free columns - consistent choice needed).

### 4c. Metrics findings

- Floor: C0 = 559.13247 (ecore -21021.2140122, eta = 113, beta_1 = 4.955104996915907, E_upper -22140.27335),
  floor = sqrt(3.914898 x 559.13247) = 46.78618. Incumbent Lambda - (C0 + E_gap)/2 = +4.78 (not Lambda-bound).
- Incumbent metrics reproduced to 7+ digits via the real `evaluate_dfthc_angle_words`.
- brot-7 naive: round 0.426, truncate 0.444 (lead 0.280 with partial optimization; same verdict, number is
  procedure-dependent).
- X-term norms: 0.104...0.710, ALL 360 > 0.02; dropping to 308 removes 13.06 of 133.47 norm-sum.

## 5. Negative results & failure analysis

- `spectral_probe.py`: naive pair-space SVD does NOT reproduce the ~290 floor (resid_300 = 6.67) because
  X⊗X approximants are high-rank (rank up to B^2 each). The lead's 290 derivation is not reconstructable from
  the log/paper - do not cite it as established; treat R*C >= 290 as conjecture pending derivation.
- `metrics_audit.py` brot-7 gap (0.43 vs lead 0.28): rounding-procedure difference, both >> budget; no conflict.
- dof adaptive 217 vs lead ~213: measurement beats estimate; bounds move slightly in favor of headroom.
- C = 26 Q recompute first looked like 427 (my hand error) but script gives inner temp 302 -> Q = 426: lead correct.
- k13 has no standard-format decomposition (extractor's single-term form insufficient); auditing its 284 products
  needs an extended extractor - left for synthesis agents.

## 6. Resource log

- Local CPU only (4-core shared box, OMP_NUM_THREADS = 1, one process at a time). Wall time ~2 h total,
  dominated by fcidump load + 5776 SVD (~minutes) and GF(2) rank loops. Modal apps: none. Modal spend: $0.00.

## 7. Recommended next steps (ranked, expected gain = score % if successful)

1. **Retrain at (R,C,B) = (7,143,44) or (7,129,44)** (-3.3 to -3.5 % T, Q unchanged): only gated by error_2
   feasibility at RC = 308/315. Needs full quantization-aware retraining + loader re-synthesis (big work,
   owned by training/synthesis agents). Publish the 290-floor derivation first - if it is real, RC = 308 may
   still pass (margin 18) while RC = 270 (R = 6) almost surely fails.
2. **Re-synthesize circuits 0/1 with the free t = 0-bit7 column** (0 to -0.8 %): 1220 don't-care bits per circuit,
   zero metric risk. Also fold exact-zero don't-cares (888 entries) into synthesis objectives.
3. **J = 6 pilot** (infra -320 fwd vs +8 Q + larger targets): one-circuit synthesis experiment decides sign.
4. **Adaptive-c / sub-200-product synthesis research** (up to ~-5 %): no known algorithm; research-grade.
5. **Permutation/co-design moves** (b/rho reorder, commuting-edge tree reorder): exact metric invariance proven
   in structure (X sums, assignment matching); generate perturbed targets free, synthesize to test.
6. **brot-7 retraining**: deprioritize (naive 21x over budget; max prize only -2.2 %).
7. **lambda_eff**: deprioritize (floor verified, <= 0.85 % remains; incumbent 0.85 % above it).

All claims above are at "exact-check" level (own code + real verifier modules) unless marked official-verify;
no new candidate is claimed and no official `verify.py` run was needed for this audit.
