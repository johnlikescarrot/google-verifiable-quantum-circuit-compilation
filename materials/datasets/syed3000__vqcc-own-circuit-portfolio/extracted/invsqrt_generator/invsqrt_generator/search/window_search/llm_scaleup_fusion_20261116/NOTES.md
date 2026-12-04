# NOTES: Qwen3.8-27B-FP8 scale-up on the qualified Q43 fusion circuit (Colab G4), 2026-11-16 PKT

Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.

Labels: [M] measured, [I] inferred.
Colab identity: ULTRA only (/Users/asad.ali/Quantum-Kaggle/tools/colab_ultra.sh). Never bare `colab`. Never touch sessions we did not create (ntl*, d1fin, ...).
Base: research/llm_compare_g4_20261116 (vLLM 0.33.0 recipe, run_bench.py, checker.py), research/rewrite_scanner_20261116 (kmscan.py, xmsim.py, scanner families a-g).

## 21:55 PKT start
- Target: research/fresh_round_20261113/row25_q43_1465p25/x/invsqrt.kmb, sha256 38a1ccdc78e00971f7bf933e47af95a08812c6daac741e9cdafc877c122f782e [M];
  kmx export round-trips to the same sha [M]. 36,934 ops: 1,434 CCX, 147 CSWAP, 45 CCZ (1,626 static Toffoli-like), 1,320 HMR,
  2,934 PUSH/POP pairs (max depth 4), 39 Z_POW, Q43, 22-qubit input register x, 9,107 bits [M].
- Recorded kme default salt (row25 logs): PASS, toffoli_count 1465.2493, max 1626, score 73763.1606, worst_error_over_tolerance 0.9912046 [M].
- Qualified proof (evidence/QUALIFIED_PROOF.json in the proof zip): exact expectation 5861/4 = 1465.25 Toffoli-like, 41.7 s [M].
- Own exact simulator (xmsim.py, all 3,133,452 x and all HMR outcomes, phase tracked) on the Mac: 19.5 s for the whole circuit, 1,320
  measurement variables, max 364 monomials per value, scratch exactly 0 at the end [M].
- Disk free at start: 10 GiB [M].

## 22:00-22:35 PKT Phase 1 on the Mac (light, <= 2 workers, nice 10) [M unless marked]
- Scanner families on row25 (reach2, famf, linprod, relmerge2, groupmerge; own scanner copies in src/): 0 hits each
  (reach2 2.9 s exact; relmerge2 95 same-target pairs, 0 pass the screen; groupmerge 14 groups, 0). So no harvested
  window is already rewritten by the scanner; any stage-(a)-valid rewrite on row25 is new relative to it.
- Harvest v1 (src/harvest.py, <= 12 qubits, 2-6 Toffoli-like, linked): 1,830 windows. Harvest v2 (<= 14 qubits, 2-8
  Toffoli-like, linked or not, <= 8 HMR, no Z_POW/R, balanced PUSH/POP span starting and ending on a Toffoli-like op):
  3,883 windows (windows/windows_cand2.json).
- Exact entry facts for ALL 3,883 windows (src/facts_run.py, 2 workers, 241 s): reachable entry table T of (window qubits
  + up to 2 idle exactly-zero ancillas, window bits) over all 3,133,452 x and all earlier HMR outcomes (signature grouping
  of the XMSim coefficient arrays, then enumeration of the measurement variables), restricted to the outer condition = 1,
  with integer weights. Facts = constants, affine GF(2) relations, 2-literal implications, up to 10 extra quadratic
  relations, exactness flag; window-local ANF net effect and phase obligation; dead bits (next access an unconditional
  overwrite). 0 errors. Measurement variables at window entry: 0 for 1,204 of 1,830 v1 windows, max 16.
- Dead qubits: exact flip test (flip q right after the window, continue the exact simulation to the end; every
  (x, outcome) trajectory is classical, so q is dead iff no final qubit, sign or Z_POW control changes). Mac test on 2
  windows: 16 qubits, all proved live on a 4,068-x sample (8-14 s per window). Full run for the selected windows on the VM.
- Stage (a) checker src/wcheck.py: exact truth-table simulation over T x all window-HMR outcomes x fresh-bit values;
  valid = identical final qubits (dead excepted), bits (fresh/dead excepted), sign, same HMR count, strictly lower
  expected Toffoli-like count under the exact entry distribution. Tests: 6 real windows self = not_cheaper, dropped CX or
  Toffoli = not_equivalent; P01 reference valid WITH q21=>q15 and not_equivalent without it; differential test vs the
  scanner's ANF prover on 386 random window pairs: 0 disagreements (179 equivalent).
- NEW exact lower bound (wcheck.Task.lower_bound): fix entry bits and window outcomes (a slice); conditions are then
  constants and every final qubit is affine in (entry qubits, the k executed AND outputs), so k >= rank[1|X|Y] - rank[1|X]
  on the slice's reachable rows. E_slice[bound] >= cost means NO cheaper window exists (any ancillas). Sound on all 18
  benchmark tasks (positives: bound <= reference cost; N1, N2, N4, N5 bound = cost). Refinement: a slice with bound 1 is
  tested exactly for a 1-AND realisation (u*v with u, v affine must supply the single non-affine output direction); N3
  (rank-2 sum) then becomes 2 = cost, all positives unchanged.
- v1 set (<= 48 ops, <= 5 HMR): 1,696 eligible, 1,585 provably irreducible by the span bound. v2 set (<= 80 ops, <= 8 HMR):
  3,765 eligible, 3,470 provably irreducible, 295 with headroom (214 structural classes) [span bound only].
- Colab session fusq38 (ULTRA, G4) created 22:34:53-22:34:57 PKT; ULTRA balance 872.85 CU just before, rate 10.05/h
  (= ntlkimi, not ours; d1fin gone). VM: RTX PRO 6000 Blackwell 97,887 MiB, 48 vCPU, 176 GB RAM, 236 GB disk, Python 3.13.16.
  setup.sh (vLLM 0.33.0 + Qwen/Qwen3.8-27B-FP8 download) launched 22:35:10 PKT.

## 22:40 PKT coordinator order: no compute on the Mac
- Owner/coordinator: the Mac's fans were at full; select_build (PID 84236) was killed by the coordinator. From then on ALL
  computation runs on the Colab session (Mac = upload/download/logs only, no Python compute over ~30 s). Pipeline
  rewritten so Phase 1 (facts for all windows, bounds, selection, flip tests, tasks) runs on the VM.

## 22:35-22:47 PKT VM setup and Phase 1 on the VM (session fusq38) [M]
- vLLM 0.33.0 + torch 2.14.0+cu132 + transformers 5.20.2 installed; Qwen/Qwen3.8-27B-FP8 downloaded: 30,890,073,709 bytes in 101 s.
- prove64 workspace (colab/p64_setup.sh: reproduce.py on the proof-and-sources zip + vqcc_pro_package_20261113): 
  COMPLETE_SOURCE_BUILD_AND_UNCHANGED_FULL_PROOF_PASS, circuit 38a1ccdc... byte-identical, complete proof qualified, 214 s
  (parent build 183 s, proof 16.5 s). /content/p64/READY.
- Pipeline launched 22:42:13 PKT with HARD_END = 2026-11-17 06:15 PKT (epoch 1794878100), K=4, GATE_N=48.
- Step 1 exact facts for all 3,883 windows, 44 workers: 114 s. Step 2 bounds + ranking + selection, 44 workers: 23 s:
  eligible 3,765 (<= 80 ops, <= 8 HMR); 3,470 irreducible by the span bound + 11 more by the exact one-AND test =
  3,481 PROVABLY IRREDUCIBLE (no cheaper equivalent window exists with any ancillas); 8 too large for the checker
  (> 8.4M rows); 284 windows with headroom (203 structural classes); 131 picked (Toffoli-set Jaccard < 0.6), provable
  headroom sum 111.0 expected Toffolis (an upper bound on what rewrites of these windows could save, not a forecast),
  expected cost 310.125.
- Step 3 exact dead-qubit flip tests for the 131 windows, 44 workers: every window qubit proved LIVE on the sample
  stage (0 needed the full-domain stage): 0 dead qubits. Step 4 tasks.json: 133 tasks (131 windows + P01 control + S01
  smoke). Phase 1 total 258 s.
- Windows harvested: 3,883; with exact facts: 3,883 (all); entering the LLM run: 131.
- Stage-b kit on the VM: splice.py, stageb.sh, kickmix-engine 0.5.0 manylinux wheel, official invsqrt verifier files;
  stageb_watch.py daemon runs stage b automatically for each NEW_VALID line; stage-b self-test launched 22:47.
- Mac driver (colab/mac_driver.sh, keepalive exec, stops the session at ALL_DONE) started 22:47:42 PKT.

## 22:48-22:55 PKT server, smoke, stage-b self-test, gate run start [M]
- vLLM ready (engine init 185.8 s incl. torch.compile 42.5 s; weights + non-torch 27.75 GiB), max-model-len 53,248,
  max-num-seqs 64, gpu-memory-utilization 0.92, prefix caching, qwen3 reasoning parser, --language-model-only.
- Smoke PASS: thinking on in the template; S01 4/4 checker-valid (694-2,607 tokens, 21-65 s); a 64-token cut gives no
  answer; wcheck accepts the P01 reference and calls the top window's own text not_cheaper.
- Stage-b self-test on the VM (re-parsed copy of a real HMR window, splice --selftest): coupled exact whole-circuit proof
  qubits/sign/Z_POW equal; spliced kmb sha 38a1ccdc... (identical); kickmix-engine invsqrt default salt PASS, score
  73763.16059633694, toffoli_count 1465.2493, worst_error_over_tolerance 0.9912046 (= the recorded row25 kme).
- Gate run started ~22:51:42 PKT (17:51:42 UTC): 64 parallel, max 49,152 tokens per answer, Qwen card sampling
  (T 1.0, top_p 0.95, top_k 20, min_p 0, presence 0, repetition 1.0), seed 7000+i. Order: P01 control x4 + top 48
  windows x4 (round-robin by sample), then the other 83 windows x4, then extra samples by rank. Gate at 3,600 s.

## 23:10-23:28 PKT GATE HIT, stage (b), CCZ scanner [M]
- 23:10 PKT (1,144.5 s into generation): first stage-(a)-valid rewrite on a real window, W02975 (rank 36, kmx lines
  20918-20922, inside a PUSH frame that fires with probability 1/4): `CCZ q30 q18 q32; CX q19 q32; CX q19 q18;
  CX q18 q32; CCZ q8 q30 q32` (2 CCZ, expected 0.5) -> Qwen3.8 sample 0 (18,561 tokens): `CX q32 q8; CX q32 q18;
  CCZ q30 q8 q18; CZ q30 q32; CX q32 q18; CX q32 q8; CX q19 q32; CX q19 q18; CX q18 q32` (1 CCZ, expected 0.25).
  Identity: q30*(q8q18+q8q32+q18q32) = q30*(q8+q32)(q18+q32) + q30*q32 (majority-phase merge). Not found by the scanner
  (families a-f: 0 hits on row25). SendMessage to the coordinator at once.
- Stage (b), automatic on the VM (stageb.sh), patched kmb sha 18d93ec511eacab18a8c09015ba125760c72823a446ab0c9cdf9b67a762e532b:
  coupled exact XMSim proof vs 38a1ccdc: qubits, all bits, sign polynomial, Z_POW list equal, scratch 0 (62 s);
  prove64 (unchanged, reproduced workspace): QUALIFIED_EXACT_ALL_DOMAIN_ALL_HMR64_ROW_PHASE, 3,133,452 inputs, exact
  expectation 1465 Toffoli-like (was 5861/4), failures 0, min margin 22,067,537 (unchanged), worst 0.9912046 (unchanged),
  modelled cost 73,752.4386 (was 73,763.1886; -10.75); kme invsqrt 4 salts PASS: default 73752.44019, salt1 73752.44426,
  salt2 73752.47386, salt3 73752.44574 (was default 73763.16060), toffoli_count 1465.0000-1465.0008, max 1625, Q43.
- Keepalive paused 23:15:44-23:17:04 (upload /content/STOP) to start a VM job runner (colab/jobrunner.py: runs
  uploaded /content/jobs/*.sh), because a second exec would queue behind the keepalive. Driver restarted.
- Coordinator order: exact scanner for the pattern. src/ccz_merge.py (CCZ groups sharing a control in one condition
  frame, other operands as affine forms, Dickson rank, CX-conjugated rebuild) over the whole row25: 1 group in the whole
  circuit = the same W02975 merge (rediscovered; 3.1 s scan); coupled XMSim proof PASS; stacked candidate kmb
  5ab4d8f70a449d56f008079e01381080108312c3a4e77b6aed58dcecb4d480c8: prove64 QUALIFIED, 1465, margin 22,067,537,
  kme 4 salts PASS (73752.41784 / 73752.46293 / 73752.45251 / 73752.47570).
- src/ccz_facts.py (same + exact reachable facts at the anchor with q = 1 and frame on: minimise the Dickson rank over
  Q + {degree<=2 polynomials vanishing on the reachable states}; singletons allowed): 33 anchors (CCZ without `if`),
  100 groups tested, again only the W02975 group (facts not needed). So no other CCZ phase merge exists on row25 within
  these rules (CCZs with an `if` bit, 12 of 45, not scanned).
- Coordinator FYI: rotation-refit agent's gauge stage (ae52892c..., margin 25.41M). Gauge job for our candidate launched
  23:28 on the VM (colab/job_gauge.sh: control native text, refit, gauge_stage, unchanged compiler + prove64, XMSim vs
  ae52892c, kme 4 salts).

## 23:28-23:31 PKT gauge version of our candidate (VM, colab/job_gauge.sh) [M]
- Control: release header line + row25.kmx = qualified physical text 5246fc93... byte for byte.
- Refit on the VM (rotation-refit agent's features.py + make_gauge_fit.py, flip all sites but 1, T flipped): features
  reproduce the frozen fit (22,067,537, digest True); gauge fit margin 25,408,911, constant 5,776, phase digest
  9686623e...; angles and digest IDENTICAL to the agent's gauge_fit.json (the fit depends only on the arithmetic model;
  our rewrite leaves the phase function exactly unchanged).
- gauge_stage.py on our native text (header + q43_W02975_0.kmx, sha 4335c90e...): 33 sites + T flipped, +68 X, +1
  Clifford Z_POW; unchanged kmx_to_kmb.py -> gauged.kmb 37abc49d70d8b1609128d6a87953d9863c62500f13d14c31745a1d27cbc7bc82 (37,007 ops).
- Unchanged prove64.py with the gauge fit: QUALIFIED_EXACT_ALL_DOMAIN_ALL_HMR64_ROW_PHASE, 3,133,452 inputs, exact 1465
  Toffoli-like, T 1, 34 rotations, margin 25,408,911, worst 0.9898885, eps 1.2727e-13, modelled cost 73,710.8049.
- Coupled exact XMSim vs the agent's gauged ae52892c...: qubits, bits, sign polynomial, Z_POW list equal.
- kme 4 salts PASS: default 73710.87413, salt1 73710.77918, salt2 73710.83473, salt3 73710.79651 (toffoli_count
  1464.9994-1465.0016, max 1625, eps 1.27273e-13). Worst salt 73710.874 vs agent gauge-only 73721.592 (-10.72) and vs
  incumbent 73763.195 (-52.3).

## 23:35 PKT throughput note [M]
- vLLM metrics at 2,550 s: 20 requests running, KV cache 98.8 %, 55 preemptions, 1,691,157 generation tokens so far;
  rate fell from ~1,030 tok/s (first 13 min, 49-64 running) to ~317 tok/s (20 long sequences of ~38k tokens fill the
  763,904-token BF16 KV cache; the other ~44 of the 64 requests wait). Only 2 requests finished in 42 min. 64 parallel
  x 48k tokens does not fit this card's KV cache in BF16 [M]; fp8 KV would roughly double capacity [I] but a server
  restart would discard ~1.7M in-flight tokens, so the run continues unchanged.

## 23:52 PKT GATE PASS (at 3,600 s of generation) [M]
- GATE_PASS written by run_scale at ~3,600 s: valid real windows = [W02975]. 22 answers finished by 3,647 s
  (1,009,036 tokens in finished answers); of the first 21: 17 hit the 49,152-token cap while still thinking (incl. the
  P01 control), 1 NO_CHEAPER, 1 valid (W02975), 1 bad_syntax (used a bit as a qubit), 1 not_equivalent.
- Generation continues (MAX_S 7 h, HARD_END 06:15 PKT; early stop after 2 consecutive hours without a new improvement).

## 00:00-01:43 PKT pass 1 continues; owner order for a second pass [M]
- Status 01:38:53 PKT (10,011 s): 82 answers finished, 3,901,828 tokens in finished answers; valid: W02975 (0.25) and
  the P01 control (1.0, the known row21 reference: solved with the new prompt + 48k budget; not a gate item). No new
  real-window improvement after 1,145 s, so the 2-empty-hours rule stops pass 1 at 10,800 s (~01:51:42 PKT).
- Coordinator/owner order 01:40: do NOT stop fusq38; restart vLLM with --kv-cache-dtype fp8 (FP8 weights unchanged),
  smoke-check it, then a second pass: windows without a finished answer first, then windows whose answers all hit the
  token cap; skip W02975 and P01; same sampling/checker/stage b/gauge restack; stop at 2 empty hours, 08:00 PKT or 90
  units total (whichever first); then download and stop.
- 01:41 mac_driver.sh killed (pid 99352) so ALL_DONE no longer stops the session; its keepalive exec stays attached.
- 01:42 pass-2 files uploaded and pipeline2.py launched via the VM job runner (waits for /content/ALL_DONE):
  make_pass2.py -> tasks2.json; vLLM + --kv-cache-dtype fp8; smoke (same checks); stageb_watch2 (run2, suffix _p2);
  run_scale2 (NO_GATE, K=1 then extra passes, SEED_BASE 9000 so no seed repeats pass 1, CTL /content/ctl2,
  HARD_END 07:15 PKT = 1794881700 for the 90-unit cap: session start 22:34:53 + 8.75 h x 10.05 = ~88 units [I]).
- 01:43 mac_driver2.sh started: its keepalive2 exec queues behind the pass-1 keepalive (no client gap); stops the
  session at /content/ALL_DONE2 after downloading pass-1 and pass-2 tarballs.

## 01:49-01:54 PKT W02950, end of pass 1, FP8-KV restart, pass 2 [M]
- Pass-1 find 2: W02950 (rank 43, lines 19898-19911, frame probability 1/8), Qwen3.8 sample 1, 42,584 tokens, at
  10,577 s: 2 CCX + 2 CCZ (0.5) -> 2 CCX + 1 CCZ (0.375): the final CCZ q21 q15 q7 becomes CZ q36 q15 while q36 holds
  q21*q7 (CX q29/q34 -> q15 moved earlier). Saving 0.125. Stage b PASS: kmb acde1a2d22497a5440b4eefc57d7bb2fa04f087b9457b0f396b312105e6d754b,
  coupled XMSim equal, prove64 QUALIFIED 11721/8 = 1465.125, margin 22,067,537, modelled 73,757.8136; kme 4 salts PASS
  73757.79960 / 73757.83825 / 73757.78887 / 73757.85752.
- Pass 1 stopped by STOP_GEN at 01:49:31 (to start the FP8 pass as ordered; this find in hour 2 would otherwise have
  kept pass 1 going). ALL_DONE 01:50:08. Pass 1 total: 156 records (incl. cut), 2 real finds + P01 control solved.
- FP8 KV (same flags + --kv-cache-dtype fp8): ready in 126 s; "GPU KV cache size: 1,431,504 tokens, Maximum
  concurrency for 53,248 tokens per request: 26.88x" (BF16 pass 1: 763,904 tokens, ~14.35x); KV memory 56.46 GiB;
  vLLM warns of uncalibrated k/v/q scales (1.0). Smoke PASS with identical results (S01 4/4 valid, split, cut -> no answer,
  checker P01 ref valid, top self not_cheaper).
- Pass 2 tasks: group A 83 windows with no finished answer, group B 39 windows whose answers all hit the cap; 8 excluded
  (have answers: W03876 W03402 W03863 W02894 W02901 W03759 W03882 W02950) + W02975 + P01. Seeds 9000+i.
- Stack W02975 + W02950 (src/stack.py, VM): coupled exact XMSim proof PASS, expected 1464.875 (-0.375), kmb
  5c42832b7acf580c27427201b8d00ad93ffbbca12ea3a269db9c8b37ac064f99; prove64/kme/gauge running.
- Product-reuse scanner (src/prod_reuse.py, coordinator order) running on the VM.

## 01:54-01:59 PKT product-reuse scanner, stack2 results [M]
- src/prod_reuse.py v1 (holder wire t must EQUAL the product): 6,103 (position, CCZ, holder) triples, 0 hits: wrong
  model, t is not 0 before the CCX (checked on the W02950 site: K*t_p != K*q21*q7). v2: a CCX x y t adds x*y to t, so
  `CZ t v` just before AND just after the CCX adds K*v*x*y; the CCZ a b c can go if K*x_g*y_g == K*a_i*b_i and c_i == an
  affine v of the wires at g (t excluded) on K*x*y = 1 (exact GF(2) solve over flattened XMSim coefficient arrays);
  if-bit CCZs included (bit unchanged between g and i). 45 CCZ, 25 (CCX, CCZ) same-frame pairs, 23 tested, 2 hits, both
  proved alone + stacked (coupled whole-circuit XMSim):
  - P000 NEW: CCZ q30 q15 q8 (L16882) -> 2 x CZ q16 v around CCX L16840, v = q0+q8+q15+q17+q18+q34+q36, frame probability
    0.25, saving 0.25.
  - P001 = W02950 (L19911 CCZ q21 q15 q7 around CCX L19898 on q36, v = q15+q18+q29+q34), saving 0.125.
- Stack2 = W02975 + W02950: no gauge kmb 5c42832b..., prove64 QUALIFIED 11719/8 = 1464.875, margin 22,067,537, modelled
  73,747.0636, kme 73747.05997 / 73747.02379 / 73747.00529 / 73747.07974; gauge kmb 81199352da1192eaaed834b69fd3eea3fec65451756afdb78e4c721ffa65be9a,
  fit identical to the agent's, prove64 QUALIFIED 1464.875 margin 25,408,911 worst 0.9898885, XMSim == ae52892c, kme
  73705.41834 / 73705.46333 / 73705.43466 / 73705.48157.
- Stack3 = stack2 + P000 (expected 1464.625) submitted 01:59 (job_stack3.sh + job_gauge_stack3w.sh).

## 02:04 PKT stack3 = W02975 + W02950 + P000 (best candidate) [M]
- No gauge: kmb 11dc2e546fe9c09c5c4e82b745cf6a8aba0bbae177aa372be7eaa477cead3717 (36,961 ops, 1,623 static Toffoli-like);
  exact XMSim vs row25: qubits, bits, sign, Z_POW equal; prove64 QUALIFIED 11717/8 = 1464.625, margin 22,067,537, worst
  0.9912046, modelled 73,736.3136 (-26.875); kme PASS 73736.29842 / 73736.28969 / 73736.36336 / 73736.32523.
- Gauge: kmb d5053bca2d958bf2fcf21a97e1c726d1bef5fdd47876e057bd13e977cac12bf3 (37,030 ops); fit identical to the agent's;
  XMSim == ae52892c; prove64 QUALIFIED 1464.625, margin 25,408,911, worst 0.9898885, eps 1.2727e-13; kme PASS
  73694.65496 / 73694.65895 / 73694.70307 / 73694.68998 (worst 73694.703 vs agent gauge-only 73721.592: -26.89; vs
  incumbent 73763.195: -68.49).

## 02:31 PKT pass 2 throughput (FP8 KV) [M]
- At 2,251 s of pass 2: 2,171,922 generation tokens (947 tok/s mean), 41 requests running at KV 99.3 %, 33 preemptions;
  pass 1 (BF16 KV) at a similar point (2,550 s): 1,691,157 tokens (663 tok/s mean), 20 running. 2 answers finished, 0 valid.

## 03:54 PKT END: pass 2 early stop, session fusq38 STOPPED [M unless marked]
- Pass 2 (FP8 KV, 01:53:30-03:53:34 PKT, 7,204 s): stopped by the 2-consecutive-empty-hours rule. 165 records: 101
  finished (95 hit the 49,152-token cap while still thinking, 3 NO_CHEAPER, 2 bad_syntax, 1 not_equivalent, 0 valid),
  64 cut at the stop; 101 windows got a finished answer. 5,907,046 generation tokens, mean 823 tok/s, 122 preemptions.
- Pass 1 (BF16 KV, 22:51:42-01:49:31 PKT, 10,686 s, ended by STOP_GEN for the FP8 restart): 156 records: 92 finished
  (81 capped, 3 NO_CHEAPER, 4 valid = W02975 x2 (samples 0, 1), W02950, P01 control; 2 bad_syntax, 2 not_equivalent),
  64 cut; 48 windows answered. 5,170,642 generation tokens, mean 485 tok/s, 491 preemptions.
- Session fusq38 (ULTRA, G4): created 22:34:53, stopped 03:54:42 PKT ("Session terminated") = 5 h 19 min 49 s
  = ~53.6 units at 10.05/h [I] (cap 90). ULTRA balance 872.85 (22:34) -> 820.20 (03:54) [M], account-wide delta 52.65.
  After the stop: 0 active assignments, no sessions on the server.
- Results downloaded: results/run_final.tgz (pass 1 + phase 1, raw answers included), results/run2_final.tgz (pass 2,
  raw included), unpacked to results/vm/ (facts_all2.jsonl removed, 790 MB, reproducible). The separate raw tarballs
  were not built (tar option-order error), the final tarballs already contain the raw answers.

## FINAL STATE
- Best candidate: stack3 = W02975 (LLM) + W02950 (LLM) + P000 (exact scanner), expected Toffoli-like 11717/8 =
  1464.625 (was 1465.25), Q43, T 1, 34 rotations. No gauge: kmb 11dc2e54... kme worst 73736.363; with gauge: kmb
  d5053bca... prove64 margin 25,408,911, kme worst 73694.703. Not submitted.

## 07:29-07:45 PKT 17 Nov: stack4 = stack3 + Antigravity W03438 + W03456 (Colab ULTRA fus4cpu, CPU High-RAM) [M unless marked]
- Runtime: CPU High-RAM (8 vCPU AMD EPYC 7B12, 50 GB, Python 3.13.18), 0.26 units/h, chosen because the stack3 jobs
  (XMSim ~60 s, prove64 ~20 s, kme ~30 s/salt on G4) need no GPU. Session fus4cpu 07:29:09-07:44:57 PKT, stopped by
  hand. ULTRA balance 820.20 before -> 820.13 after (0.07 units); after the stop: 0.00/h, 0 assignments, no sessions.
- Tools: src/stack4.py (new), colab/s4/ (s4_pipeline.sh, job_stack4.sh, job_gauge_stack4.sh, job_gauge_par.sh, s4_check.py,
  keepalive4.py, s4_driver.sh, p64fix.sh, job_p64control.sh, kill_dup.sh). kickmix 2.5.4 is not on PyPI any more; 1.0.0
  installed; controls: kickmix recompiles stack3 kmx -> 11dc2e54 and row25 kmx -> 38a1ccdc (byte-identical).
- prove64 workspace: first p64_setup failed (/content/p64 missing; the old setup.sh created it; it also logged exit 0
  and wrote neither READY nor FAILED). Rerun (p64fix.sh): reproduce PASS 382 s, COMPLETE_SOURCE_BUILD_AND_UNCHANGED_FULL_
  PROOF_PASS, 38a1ccdc byte-identical, READY 07:37:40. Control: unchanged prove64 on stack3 11dc2e54 -> QUALIFIED,
  11717/8, margin 22,067,537, worst 0.9912046 (= recorded). All prove64 results below came after this control.
- Stage (a) rerun on the VM (AG checker copy): W03438 valid 3.5 -> 3.25, W03456 valid 3.5 -> 3.25 (static 4 -> 5 each).
- Line map: stack3 = row25 shifted by +27 lines from L28548 to the end (proved: suffix identical line for line); window
  texts match exactly once in stack3 at L28575-28636 and L28728-28782.
- Fresh bit: both rewrites use only b9107 (unused by row25/stack3; W02975/W02950/P000 use no fresh bit). Reuse is safe:
  in each window b9107 is first touched by an unconditional BIT_STORE1 at window depth 0, stage (a) enumerates both entry
  values of b9107, and the whole-circuit XMSim below holds.
- stack4a (both windows), no gauge: kmb 76e1fb6e94bea411ee0a090a1bdd72e993939a97e466bf610255505c4472ac51 (37,026 ops, static
  Toffoli-like 1,625 = stack3 + 2). XMSim vs row25 (all 3,133,452 x, 1,320 HMR coupled by order, 131 s): qubits, sign,
  Z_POW (39) equal, scratch 0; bits: equal except b1095, b1097 (dead HMR result bits, now written only when b163 = 1, never
  read after their windows) and fresh b9107. prove64 QUALIFIED_EXACT_ALL_DOMAIN_ALL_HMR64_ROW_PHASE, 11713/8 = 1464.125,
  0 failures, margin 22,067,537, worst 0.9912046, modelled 73,714.8136. kme 4 salts PASS 73714.81430 / 73714.80673 /
  73714.79749 / 73714.79413 (worst 73,714.814), toffoli_count 1464.1246-1464.1250, max 1625, Q43. Both windows pass
  together, so the single-window builds were not needed.
- Gauge (job_gauge_par.sh = job_gauge_stack3w.sh steps, run in parallel to save time; the pipeline's own duplicate gauge
  run was killed at 07:42): control native == 5246fc93; fit angles + digest == agent's, margin 25,408,911; control:
  stage + compiler on stack3 -> d5053bca (reproduced). Gauged kmb fd12a9f4c19598911bbc45201720dfa050331324600cab012a6ff5faf3e3ea14
  (37,095 ops). prove64 QUALIFIED, 11713/8, 0 failures, margin 25,408,911, worst 0.9898885, modelled 73,673.1799. XMSim vs
  ae52892c (154 s): qubits, sign, Z_POW (40) equal; bits as above (b1095, b1097, b9107). kme 4 salts PASS 73673.19251 /
  73673.13565 / 73673.21883 / 73673.19518 (worst 73,673.219 vs stack3 gauge 73,694.703: -21.48), eps 1.2727e-13.
- Stack-86 BUILT, HELD, not submitted: artifacts/claude-stack86-q43stack4gauge-pkg37-4c4b3ffbdqi/submission.zip
  f5257bbd004701c655882a3d8cc5a0b7c951c066c74fce899a2a309199bc5df6 (= Stack-85 with only invsqrt.kmb -> fd12a9f4; other 17
  members byte-identical). Projected [I] 28.32492 = 28.32010 x (73,710.874 / 73,673.219)^(1/3) (Stack-85 method).
- Files: results/stack4/ (stack4a/: kmx, kmb, exact_proof.json, build.log, prove64, kme_*, summary.json; control_p64_stack3.*;
  pipeline.log), results/gauge_stack4/ (gauged kmx/kmb, gauge_fit.json, prove64, xm_vs_agent_gauged.json, kme_*,
  summary.json, control_s3_gauged.kmb, job.log); logs/s4/.

## RESUME 07:46 PKT 17 Nov (durable pause before the Mac goes offline at 08:00)
- Passed [M]: stack4a exact XMSim, prove64 QUALIFIED 11713/8, kme 4 salts; gauged stack4 fd12a9f4 XMSim vs ae52892c,
  prove64 QUALIFIED margin 25,408,911, kme 4 salts worst 73,673.219; Stack-86 zip f5257bbd built and held.
- Unfinished: nothing in this task. Not done by design: no Kaggle submission (Asad's call). Session fus4cpu is stopped;
  nothing runs on Colab or the Mac.
- Next command only if Asad says submit (owner's decision, not run): submit
  /Users/asad.ali/Quantum-Kaggle/artifacts/claude-stack86-q43stack4gauge-pkg37-4c4b3ffbdqi/submission.zip by the usual private-zip route.
