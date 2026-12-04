# Fact-check: dqi.py and chem.py drafts (VQCC write-up)

Reviewer: independent read-only fact-check, 2026-11-09. Drafts checked:
`/mnt/storage/vqcc_export/notebooks/dqi.py` (300 lines) and `/mnt/storage/vqcc_export/notebooks/chem.py` (202 lines).
Markdown claims and hard-coded table rows only. Code mechanics and Kaggle dataset paths were not checked.

Abbreviations for sources:
- `LOG` = /root/workspaces/dfthc_work/EXPERIMENT_LOG.md
- `NOTES` = /root/workspaces/dfthc_work/agents2/LEAD_NOTES.md
- `CAND` = /root/workspaces/dfthc_work/candidates/
- `EXT` = /mnt/storage/vqcc_export/raw/extracted/
- `SOLDQI` = /mnt/storage/vqcc_scratch/sol_dqi_local/out/REPORT.md
- `LUNA` = /root/workspaces/dfthc_work/local_agent/out/REPORT.md
- `VERIF` = /root/workspaces/Quantum1/data/verifiers/dfthcsos/scoreinfra/circuits.py

No credentials or token strings were read or printed. The log names secret-file paths (for example `agents/.secrets/...`), but it contains no token values.

## Counts

| Draft | Claims checked | CONFIRMED | WRONG | OVERSTATED | UNVERIFIABLE |
|---|---:|---:|---:|---:|---:|
| dqi.py | 114 | 91 | 10 | 10 | 3 |
| chem.py | 73 | 57 | 11 | 4 | 1 |
| **Total** | **187** | **148** | **21** | **14** | **4** |

Each hard-coded table row counts as one claim. The DQI profile table counts as 7 rows plus its notes.

---

## dqi.py: WRONG / OVERSTATED / UNVERIFIABLE

| # | Draft line | Claim | Class | Finding | Source |
|---|---|---|---|---|---|
| 1 | dqi.py:12 | R rises "+0.46 % per failure" | OVERSTATED | +0.46 % applies only to the first failure. The exact steps are +0.459 / +0.850 / +1.202 / +1.528 % for 1/2/3/4 errors, which is not linear. | LOG:725 |
| 2 | dqi.py:15 | "1 qubit ≈ 887 T" at our operating point | WRONG (minor) | 887 comes from the older ~395.6k-T base. At cd71's mean T 394,416 the formula gives about 884 T, and the draft's own code cell (T0 394,698) prints 884. | LOG:525; CAND/dqi_solc_jointall_v2_cd71c482/verify_lead-ja-b.json |
| 3 | dqi.py:18 | "Kaggle (stage N): cd71c482, 373,844,569,412 (0/102,400 failures)" | OVERSTATED | Kaggle reports only the GM (25.06315 = local 25.06316). The 0 failures are inferred from that match. 373,844,569,412 is the local lead-ja-b receipt. The other lead salt (lead-ja-a) had 1 value error (375,561,447,956). | LOG:814, LOG:731; CAND/dqi_solc_jointall_v2_cd71c482/verify_lead-ja-a.json |
| 4 | dqi.py:21-22 | Lineage "... Kirill, Isabe, yoyobar" | UNVERIFIABLE (Isabe) | The cd71/e8 provenance credits SomeJoint/Agniv Banerjee, Syed Asad Ali, Ozertuu, Kirill Tym and yoyobar, plus jday96314 for the design. Isabe's DQI (4432ec5f) was harvested, judged worse, and did not transfer. | CAND/dqi_solc_jointall_v2_cd71c482/agent/PROVENANCE.md:5-6; CAND/dqi_pmdqi_ozer_kirill_merge_e8b71738/LEAD_PROVENANCE.md:5-6; EXT/dqi-guard/prev_pm-dqi/out/REPORT.md ("Isabella 4432ec5f ... does not transfer") |
| 5 | dqi.py:30 (table §5) | Reverse excess "structural within Thiele-chain extraction" | OVERSTATED | The lead's 10:15 conclusion covers only the n_only_99 part (23.6k T). The unextract "other" residual (12,724 T on cd71) was still unclassified, and the 129-T unsynthesis ratio form was never tested. | LOG:942-957, LOG:754, LOG:976; EXT/dqi-rev/out/REPORT.md:102 |
| 6 | dqi.py:33 (table §8) | "optimal (42 = 3·μ4(6), Lean-proven)" | OVERSTATED | The proof says μ4(6)=14, so 42 is optimal only among GF(4)-bilinear schemes. For general GF(2) bilinear rank, μ2(12) ≤ 42 is only the best known bound. The body text (l.224) states the restriction correctly; the table drops it. | LOG:925, LOG:543 ("mu_2(12) <= 42 is the best known bound"), LOG:906 |
| 7 | dqi.py:54 | Heading "Section profile (cd71c482)" | WRONG | The table is the pre-cd71 profile of public b4bbf86d (11-06 15:35), and its own column header says so. The cd71 counts differ: executed extract 58,742 / unextract 96,372; CCX extract 58,550 / unextract 93,787. On cd71 the reverse excess is 48,295, not 48,418. | LOG:302; LOG:746; SOLDQI:77; EXT/dqi-rev/out/REPORT.md:7 |
| 8 | dqi.py:80 | "-854 against the previous team best e8b71738" | WRONG (minor) | -854 is measured against e8b71738, which was Sol-C's input base. The team best just before cd71 was Sol-C's own 0c2676f0, and cd71 is 126 T below it. | CAND/dqi_solc_jointall_v2_cd71c482/agent/PROVENANCE.md:9-11; LOG:718 |
| 9 | dqi.py:83-84 | solc-audit result cited as support for the §2 cd71 rewrites | OVERSTATED (context) | solc-audit checked the bit-sliced Kraus proof engine on the G15 reverse-normalizer core, which is part of the normalizer/census line. It did not audit cd71's zero-chart proofs. The quoted gaps are correct. | LOG:759, LOG:762; /root/workspaces/dfthc_work/agents2/archive/solc-audit/out/REPORT.md:1-9 |
| 10 | dqi.py:84 | "solc-audit2 closed U=0 with a canonical phase form" | WRONG (attribution) | Sol-C produced the U=0 canonical phase form (09:35). solc-audit2 independently checked U=0 (AUDIT 1444/1544) on the 947-T v3 reference core, which was never spliced and gave no saving. | LOG:786, LOG:781, LOG:846, LOG:855; /root/workspaces/dfthc_work/agents2/archive/solc-audit2/out/REPORT.md:3-5,82 |
| 11 | dqi.py:122 | "The lead built a complete failure model" | OVERSTATED | The log calls it complete at 00:58. At 01:27 a third class turned up (future/cross-node poles, shot 66,869, w25). dqi-guard later found more zero-digit/regular-CF failure fixtures. | LOG:722, LOG:736; EXT/dqi-guard/out/REPORT.md:58,67 |
| 12 | dqi.py:133-134 | predict.py "matched every observed failure exactly" | WRONG | Sol-C reported a counterexample: joint_all_v2 salt b had 2 errors, and shot 66,869 (w25, no pole) was not predicted. It also flags a node-31 pole at the default salt that does not fail. | LOG:736, LOG:720 |
| 13 | dqi.py:141 | "exact repair priced at a break-even of about 2,500 mean T (expected penalty 0.6-0.7 %)" | WRONG | The figure was withdrawn 28 min later ("The 00:30 note's 2,500 T budget is withdrawn"). The revised value of a full exact repair is about 420 mean T (poles ~280, low weight ~140), with a marginal price of ~1,750 T per unit λ. | LOG:715 vs LOG:722-723, LOG:725 |
| 14 | dqi.py:154-155 | "the 294 extra 99-T products feed CCX controls" | WRONG (minor) | 294 is the total count of reverse 99-T products (29,106 T). The extra count is 238 (the 23,562 T stated one line earlier); there are 56 forward. The log repeats the word "extra". | EXT/dqi-rev/out/REPORT.md:7,29,93; LOG:577 |
| 15 | dqi.py:164 | "the 42-term GF(2^12) product is optimal (§8)" | OVERSTATED | Same as #6: optimal only for GF(4)-bilinear schemes. | LOG:925, LOG:543 |
| 16 | dqi.py:166-167 | "Lead conclusion (2026-11-09 10:15): within the Thiele chain the reverse excess is structural" | OVERSTATED | The source says "the **n_only_99** excess is structural" (23.6k of the 48.4k T). The rest of the excess is not covered. | LOG:942-957 |
| 17 | dqi.py:184 (table §6) | invq-L: "guard-affine screens rejected by exact replay" | WRONG | The lead's 06:26 line (exact replay "over all 3,133,452 inputs") describes invq-L's earlier **invsqrt** work, since 3,133,452 is the invsqrt domain. invq-L's DQI-kernel report says: split-root/alternate-scan closed without a competitive kernel; exact Toeplitz decomposition prices K at 225 products / 9,450 T out of place; the in-place schedule is unsolved. | LOG:922; EXT/invq-L/out/REPORT.md:1,7,352 |
| 18 | dqi.py:224-226 | "gf12/gfinv found nothing better than the tower forms" | UNVERIFIABLE (gf12) | No gf12 report was located: its sandbox archive holds only the later df-arch work. The gfinv part is CONFIRMED: no replacement kernel, and inverse12-norm needs ≥15 products for linear forms. The 42-term no-flip result is the lead's own search. | /mnt/storage/vqcc_scratch/sandbox_archive/gf12/reports.tgz (out/REPORT.md = df-arch); EXT/dqi-rev/prev_gfinv/out/REPORT.md:1-7; LOG:906 |
| 19 | dqi.py:234-235 | dqi-a: "0 rewrites on the full public best b4bbf86d (v5 OCF, v8 local, v9 Modal ...)" | WRONG | No full-size v5 result was ever recorded: it was "still running" at the last mention. The 0-rewrite full runs are v1 (lead, OCF, 804 s), v8, v9 and v10. | LOG:325, LOG:387, LOG:408, LOG:419; NOTES:586-587; /root/workspaces/dfthc_work/agents2/out/dqi-a/out/REPORT.md:20,50; /root/workspaces/dfthc_work/dqi_work/mbu_runs/*/report.json |
| 20 | dqi.py:240 | "dqi-norm / dqi-norm-b: cache2_v2_all14 ..." | WRONG (minor attribution) | cache2_v2_all14 (and cache2_g15) came from dqi-norm. dqi-norm-b was a separate redesign agent that produced no candidate. The value 374,728,208,458 is correct. | CAND/dqi_cache2_v2_all14/LEAD_PROVENANCE.md:1; LOG:360-364 |
| 21 | dqi.py:248 | "The public decoder's source generator (jday96314, `build_raw_cf_destructive.py`) rebuilds lean_v3 as 7bd10fca" | UNVERIFIABLE (attribution) | The log names the lean-v3 builder `rebuild_native.py`, which was reproduced byte-exact as 7bd10fca. jday96314's repo containing build_raw_cf_destructive.py is private (404), and the lean_v3 notice says only jday96314's compiled circuit is included. 7bd10fca / 403,504 / +2.3 % are CONFIRMED. | LOG:322, LOG:925; SOLDQI:73; /mnt/storage/vqcc_scratch/sol_dqi_local/out/provenance/notices/public_source/lean_v3_source/parent/parent/parent/parent/provenance/upstream_scope_notice.md:5-7 |
| 22 | dqi.py:265-266 | "The closest attempt is the mirror-symmetric extraction ... saves 11,781 T against a break-even of 20,412 T (Sol-C ledger)" | OVERSTATED | This is a paper ledger, never built. The numbers come from the analysis of the lead's withdrawn "one-way erasure" hypothesis (+24 wires = Q916, 2.306 % worse), which 08:52 equates with keep-D-alive. | LOG:878, LOG:928 |
| 23 | dqi.py:269 | "Adding every known reverse/width lever gives at most about +1 to 1.5 % in GM" | OVERSTATED | The source labels this "REVERSE-LEVER CEILING (lead estimate ...)". It is not a measured bound. | LOG:976 |

## chem.py: WRONG / OVERSTATED / UNVERIFIABLE

| # | Draft line | Claim | Class | Finding | Source |
|---|---|---|---|---|---|
| 1 | chem.py:25 (table §2) | "brot 7 infeasible even with QAT" | OVERSTATED | The STE-QAT closure was later called "a method failure, not a proof", because STE-QAT also fails at 8 bits. Final closure rests on a numerical Babai + exact-Hessian polish plateau (e2 0.04575 against 0.020). The Gaussian-heuristic 7-bit lattice floor (0.0086) is below the gate, so infeasibility is not proven. | LOG:856, LOG:858, LOG:864, LOG:868 |
| 2 | chem.py:27 (table §4) | "15,154 T: a fixed-word optimum" | OVERSTATED | This is the lead's verdict after failed don't-care/toggle/anneal searches ("search negatives"). df-mc's counting bound leaves about -8 % for the architecture. | LOG:755, LOG:565 |
| 3 | chem.py:28 (table §5) | Weight refits "sub-ppm to 0.1 %" | UNVERIFIABLE (upper end) | The largest measured compliant weight/npz refit gain is about 0.003 % (isabe npz, -9,610 on 303.4 M). Others: -290, -292.8, -2,173. The cx_refit lever totalled -0.0024 %. No 0.1 % refit was found. | LOG:706, LOG:670, LOG:631, LOG:216 (cx_refit_final "−0.0024 %"); CAND/df_compliant_dfxora_relaxed_npz5b967eaa/LEAD_PROVENANCE.md:6 |
| 4 | chem.py:47-48 | "Every Λ-reduction mission (§7) was bounded by this before it started." | WRONG | luna-dflam was launched at 01:14 with a gate of λ_eff ≤ 45.4, which is below the 46.786 floor. The 01:15 DF-Λ pivot went to five agents. The lead's own log says "The 01:15 Lambda pivot was WRONG in target; corrected within ~35 min". The floor existed since day 1 (LOG:20-22) but was not applied. | LOG:729-730, LOG:734 |
| 5 | chem.py:57 | "with the current vectors, min error_2 is 0.02106 at C=44, 0.02269 at C=43 and 0.110 at C=26. All are infeasible." | WRONG | These are day-1 numbers for the old C=45 Quantum1 vectors. The current submission is itself C=44 (feasible). At the current/public vectors: C44 0.0197424, C43 0.0212837, C42 0.0233672. The C=46 line (313.0 M > 311.5 M) is also a day-1 comparison against the old 311.47 M baseline. | LOG:28, LOG:69 vs LOG:334, LOG:302; CAND/df_compliant_dfxora_relaxed_npz5b967eaa/verify_lead-dfhel-1.json |
| 6 | chem.py:64 | "Sensitivity is e2 ≈ 11.6 × RMS angle error ... 8-bit QAT gives about 2 [bits]" | WRONG (superseded) | Corrected on 11-08 16:12: "the earlier figure 'QAT worth ~2 bits' (11.6 e2 per RMS rad) was too low; the measured value is 24.6." The STE route was a method failure. The 20k-step STE run plateaued at 0.2898, not 0.36-0.39. | LOG:740, LOG:742, LOG:856 |
| 7 | chem.py:64-65 | "**Infeasible: the shape lever is closed.**" | OVERSTATED | Same as #1: closed on a numerical search plateau (Babai 0.04575), not a proof. | LOG:858, LOG:868 |
| 8 | chem.py:75-76 | "The verifier recovers the angle words by simulating each ANGLE_k from a **clean** target register" | WRONG | Only ANGLE_0 starts from zero. Forward, each ANGLE_k (k ≥ 1) is applied to the expected batch k-1; reverse, it is applied to batch k. That limited coverage is exactly why payload-dependent loaders pass. | VERIF:445-460, 522-553; LOG:109 |
| 9 | chem.py:76-77 | "`xor_contract.py` (df-xor-a; the lead's copy is `lead2/xor_contract_lead.py` ...)" | WRONG (attribution) | The lead wrote xor_contract.py (11-07 12:40, in xor_contract/), and df-xor-a got a copy in its package. lead2/xor_contract_lead.py is byte-identical to the lead's xor_contract/xor_contract.py; df-xor-a's copy differs only in sys.path. The draft itself says "lead xor_contract.py" at l.86. | LOG:495, LOG:670-671; /root/workspaces/dfthc_work/xor_contract/xor_contract.py (diff vs lead2/xor_contract_lead.py: identical); /root/workspaces/dfthc_work/agents2/archive/df-xor-a/out/tools/xor_contract.py:5 |
| 10 | chem.py:78-79 | "8 random target states per address, plus algebraic checks of p^f and q^f" | WRONG | The script runs T=8 trials per address: trial 0 = zero payload, trial 1 = the verifier's own payload, trials 2-7 random. It contains no algebraic check. The p^f / q^f argument was a one-time lead review of cap8s_v3. | /root/workspaces/dfthc_work/xor_contract/xor_contract.py:21-23; LOG:565 |
| 11 | chem.py:87-88 | heliosli 54ec4c82: "ANGLE_1 is correct on only 761 of 1,220 addresses unless the payload starts at zero" | WRONG (inverted) | ANGLE_1 **fails** on 761 of 1,220 addresses **when started from a zero payload**. It is correct only for the verifier's own payload: zero_payload_bad 761, verifier_payload_bad 0. | LOG:496; /root/workspaces/dfthc_work/lead2/xor_kirill.log (loader 1: zero_payload_bad 761, verifier_payload_bad 0) |
| 12 | chem.py:106 | Row "same loaders + npz 5b967eaa ... official + xor" (while the fd4d4d00 row says only "official") | OVERSTATED (minor) | No new XOR run was done. The 5b967eaa folder carries a copy of the seed-7373 log from the isabe merge (byte-identical loaders), which is the same evidence fd4d4d00 has. | CAND/df_compliant_dfxora_relaxed_npz5b967eaa/LEAD_PROVENANCE.md:1-2 and xor_seed7373_loaders_unchanged.log ("dir": "/tmp/lead_df_isa/...") |
| 13 | chem.py:116-117 | "Each loader is 80 infrastructure ANDs (69 y-basis + 11 z-monomials) plus 205-227 output products ..." (said of "the tuned loaders") | WRONG | This is the day-1 analysis of the original Quantum1 loaders (8,718 T), which were themselves non-compliant on loaders 7 and 13. The current compliant loaders differ, e.g. df-arch: "k=4 loader remains 195 shared products + 69 y-basis ANDs + 14 z-cache ANDs", 4,246 per pass. | LOG:40-41, LOG:497; /mnt/storage/vqcc_scratch/sandbox_archive/gf12/reports.tgz → out/REPORT.md (df-arch executive summary) |
| 14 | chem.py:166 | "luna-dflam (GPU on the RTX 3070): masked QAT reached 2.8 % ..." | WRONG (minor) | The masked-QAT runs that produced the 2.78 % result ran on a Colab L4 ("10,000 steps on L4", "L4 balance ... CU"). | LUNA:1131, LUNA:1136 |
| 15 | chem.py:166-167 | "λ_eff 48.58 (E_gap 4.16 above the floor)" | WRONG (wording) | E_gap is 4.16 Ha, about 0.25 Ha above the 3.9149 floor; it is not 4.16 above the floor. | LOG:751; LUNA:1133 |
| 16 | chem.py:168 | "Sol-A df-lambda: bounds and relaxations. It stopped on quota with no candidate." | WRONG | No df-lambda output exists in any source. The mission was assigned at 01:21 while Sol-A was quota-limited (retry ~02:18). The lead closed it (STOP) at 02:12 after the DF shape verdict, which was not a quota stop. "Bounds and relaxations" describes the assigned mission, not a result. | LOG:732, LOG:741; /root/agentsreports_repo/agents/sol-a/REPORT.md (invsqrt only) |

---

## CONFIRMED claims (compact, with sources)

### dqi.py (91)
- l.9-11: RS over GF(2^12), m 4095, n 70, 840 syndrome qubits; phase oracle; score R·Q²·T. Sources: verify_lead-ja-b.json, LOG:744, LOG:638.
- l.12-14: R 1.19126 at 0/102,400 (LOG:631, LOG:803; receipt repetition_factor 1.19126); Q 840+52; T is the mean.
- l.15: 1 % ≈ 3,944 T (0.01 × 394,416).
- l.19-20: b4dc000c 373,632,715,591.68 at salt d (0/0); 1 value error at salts a and b, not submitted (CAND/dqi_solc_condphase_v3_b4dc000c/verify_*.json; LOG:919).
- Table rows §1, 2, 3, 4, 6, 7, 9, 10, 11 (LOG:302, 731, 919, 715, 722, 930, 922, 934, 995, 326, 897).
- Profile values 59.2k / 31.6k / 60.7k / 44.3k / 62.6k / 40.4k / 96.9k and the +8.8k / +37.7k deltas, as the pre-cd71 profile (LOG:302).
- Scan gadget: 11-Toffoli AND chain is optimal (lead claim, LOG:354).
- Reverse excess 48,418 = 37,734 + 8,813 + 1,871; n_only_99 23,562, other 12,828, scalar42 1,344. Pre-cd71 (EXT/dqi-rev/out/REPORT.md:87-95).
- Width peak 52 in all six non-scan sections (LOG:885; LUNA:82).
- Sol-C on gpt-6.1-sol, codespace (LOG:695). 0c2676f0 178 vs 182 T at 182 sites (LOG:718). cd71: 42 sites 189→186 via Artin-Schreier GF16 generators, static 394,698 (LOG:731). PASS 373,844,569,412 (0/102,400) at lead-ja-b. Our Kaggle DQI in stages M and N (LOG:745, 771, 798).
- condphase_v3: 56 occurrences / 14 groups / 63 branches; static +10,191; mean -223.6; the three salt rows; shots 62,164 and 66,196 (w17); node-23 pole phase-only; errors inherited; -0.057 % against ~0.11 % expected penalty (LOG:919; receipts).
- Failure model details: about 1 in 400k; pole definition with 17 nodes and 2^-24 per node; poles at nodes 17/17/29 and 0/2,041 passing words; Euclid/BM no degeneracy; P(w≤17) 7.7e-7, 0.08/run; 120 words with 101 failing (90 value + 11 phase); 0.24/run against 0.27 in local scans (LOG:720, 722).
- Stage D 24.99304 vs 25.0312 (LOG:494); stage K 24.96355 vs 25.03408, ~2 % tail (LOG:715, 722); stages M and N match locally (25.05756/25.05757, 25.06315/25.06316) (LOG:782, 814).
- Nodes 4-8 pole drop: ~585 T, 3e-8/shot, not built (LOG:342).
- Thiele gauge D_f = det/Q_2g, s_g = Q_2g/det; 238 n_only_99 × 99 T; paper variants (LOG:942-957); reverse normalization 1,522-1,604 vs 484-531 T, +24 qubits ≈ 21k T, measured on public syed v7 (LOG:342); unsynthesis 33 × 312 T; 129-T ratio form unverified (LOG:347, 976); dqi-rev K14 cancelled and K15 never launched (EXT/dqi-rev/out/REPORT.md:318-319); open-problems post agrees (LOG:925, 957).
- Kernel: 167.6k T ≈ 42 % (LOG:741); bundle 117,474 T, 16/16 PASS, five agents (LOG:863); invq-H 127,068 vs 123,245 (LOG:930); invq-J no candidate (LOG:934); invq-d 128/128 at 50,787 T, 43 work qubits, 81,483 > 62,558 (LOG:922); dqi-alg no candidate (EXT/dqi-alg/out/REPORT.md:1); Sol-A dqi-scan profile and handover (LOG:748, 751); dqi-conv negative (EXT/invq-H/prev_dqi-conv/out/REPORT.md).
- Width table, all 8 rows: LOG:326, 525, 995, 712, 976; SOLDQI:53-58; LUNA:24, 27.
- μ4(6)=14 Lean-proven, so 42 is optimal for GF(4)-bilinear schemes; no GF(2^24) rank < 99; gf24 retired (LOG:925, 564).
- pm-dqi cross-HMR scan negative; hoist used in stage D (LOG:409, 489). dqi-guard: 0 of 167 non-scan guards positive, best -447.93 T (EXT/dqi-guard/out/REPORT.md:11). dqi-frontier -18 T, not merged (LOG:618). Value 374,728,208,458 (CAND/dqi_cache2_v2_all14/verify_default.json).
- 7bd10fca at 403,504 mean T, +2.3 % (SOLDQI:73). Source-level rebuilds 0.75-4.2 % worse.
- Literature rows: Gu et al. is a rescaled-BM architecture (LOG:409); intact BM Q ≥ 1,680 at +8.6 % (estimate); 35 points 255,677 T at Q928 vs 154,922; r3/r4 +6.5/+12.9 % (estimate) (LOG:995; SOLDQI:53-58).
- §12: -12.24 % and GM ~26.18 (LOG:927; LOG:803 gives ~26.09 from another base); Q866 -5.7 % never built (LOG:927); 20+ DQI agents, none built a different extraction.

### chem.py (57)
- l.8: day-2 write-up published 11-05 01:15 (LOG:280).
- l.10-15: task and score structure (LOG:20-24, 907; df-cl report).
- l.18-19: 303,418,960.075, npz 5b967eaa, λ_eff 46.89079, T 15,154 = 8,492 + 6,662, Q 427 (CAND/df_compliant_dfxora_relaxed_npz5b967eaa/verify_lead-dfhel-1.json; LOG:979).
- l.20: public ≈ 299.7 M; gap ≈ 1.2 % (LOG:291, 897).
- Table rows §1, 3, 6, 7.
- §1: dates 11-04 and 11-08; derivation; 46.786 floor; ≤ 0.23 % headroom (LOG:20, 734).
- §2: C=46 numbers (day-1, LOG:69); Eckart-Young floors (LOG:735); shape cuts worth at most a few %; cheap region at ×0.64 needs brot 7 (LOG:740); naive 0.28-0.29 (LOG:34, 333); STE 0.36-0.39 (LOG:740); B<16 error ≈ 5.8 (LOG:35); J=4 a net loss (model, LOG:333).
- §3: public loaders fail 14/15, all named portfolios (LOG:619, 639, 689, 706); exploit judgement and the 12:40 date (LOG:495); 58004462 and 58090621 non-compliant (LOG:497); v2c fails all 15 (xor_contract/res_lead_merge_v2c.log); compliant from stage K on (LOG:708-709, 778, 809); +188 T ≈ 1.2 % (LOG:619).
- §4 table rows 1-6: scores, T counts and seeds match receipts in CAND/df_compliant_* and LOG:543, 564, 565, 670, 706, 796.
- §4 closed directions: don't-care masks 7,131-7,582 vs 4,246 and 4,894-4,900; df-arch 0 bits; df-sparse2 +150 T (LOG:755). df-mc -8 % / mockturtle 0 / floors (LOG:565): the date is 11-07 14:41, not 11-08 05:26.
- §5: SLSQP -0.0009 % (LOG:26); df-qat -290 (LOG:631); jacobi148 -292.8 (LOG:670); npz adoptions; saturation near 303.4 M.
- §6: HMR hoist 73-76 movable, 0 CCX, run on the public daifan loaders (LOG:483); df-perm commuting edges metric-identical, no cheaper table (EXT/invq-L/prev_df-perm/out/REPORT.md:5,17,84); J=3 Q 411 at ≤ +291 (LOG:409).
- §7: plain DF rank 290, λ_h2 564 → 269; Adam 282.79 → 282.29 (LOG:728); 2.8 % masks pass and need a W re-gauge (LOG:751); from-scratch fits 0.034 vs 0.0157 (LOG:740); Kaggle 25.06315 and ×1.0908 (LOG:814); ×0.917 and ~15 % arithmetic; not reachable (LOG:959).

---

## Omitted facts: DQI (up to 10)

1. **cd71c482 also failed once at one of its two lead salts.** lead-ja-a: 1 value error, 375,561,447,956, matching the predictor's low-weight shot 86,561. It was still submitted, while b4dc000c was held back for the same pattern. Source: LOG:731; CAND/dqi_solc_jointall_v2_cd71c482/verify_lead-ja-a.json.
2. **The scoring seed is derived from the circuit hash.** Any new hash re-rolls the inherited failure. Sol-C's prefix_fused_v2 (0386132d, 14 fused normalizers, -141 static T) passed 373,801,062,378 (0/0) and 375,517,733,438 (1 error), a -0.0117 % gain, and was not submitted for this reason. The draft never mentions this verified candidate. Source: LOG:871; CAND/dqi_solc_prefix_fused_v2_0386132d/.
3. **The repair price was revised down.** A full repair of poles plus low weight is worth about 420 mean T (poles ~280, low weight ~140); the marginal price is ~1,750 mean T per unit λ; the 2,500-T figure was withdrawn. Source: LOG:722-723, LOG:725.
4. **A third failure class exists.** Future/cross-node poles (D_1(γ_4)=D_1(γ_5)=0), with about 280 such pairs per word and ~1.7e-5/shot, mostly handled. dqi-guard found further zero-digit and regular-CF failure fixtures. Source: LOG:736; EXT/dqi-guard/out/REPORT.md:58,67.
5. **The pole set was extended.** 144 words: 120 fail (83 %). Sol-C 0c2676f0 gives identical per-shot flags on all 144, which is equivalence evidence on hard inputs. Source: LOG:724.
6. **Sol-C's normalizer line produced no saving.** G15 references came out at 996 / 947 / 970 T against native 940 T. solc-norm's 620-T paper screen "DOES NOT FIT" (26 slots needed, 14 clean), so the estimated ~4.4k T saving was withdrawn. The all-14 fused normalizer saved only ~46 mean T. Source: LOG:822, LOG:826, LOG:833, LOG:845, LOG:869.
7. **On cd71 the reverse excess is 48,295 T** (unextract 37,630 + unsynthesis 8,794 + unconvert 1,871), and the unextract "other" residual of 12,724 T stayed unclassified. Source: EXT/dqi-rev/out/REPORT.md:7,102; LOG:752, LOG:754.
8. **The conversion CSWAP ceiling is small.** Production conversion holds 10,284 T of CSWAP (8.3 %); gap handling alone cannot meet a 3,526-T budget; the ceiling is about 2.6 % of DQI even if every CSWAP vanished. Source: LOG:890.
9. **Small exact gains were found and parked.** 48 measured-CSWAP rewrite sites in cd71 (24 convert + 24 unconvert, prvsiyan's identity) are worth 48 T (0.012 %). dqi-guard candidate75 (q849=q840, -1 T, UNSAT-proved, salt A -0.00018 %) is noise-level and was not staged. Source: LOG:910, LOG:913, LOG:934.
10. **Primitive-level searches closed.** The flip-graph search from the 42-term seed never left 42, and Colab quadratic searches found no lower rank. Shared-operand products never went below k × rank (n=3..12). The foundation audit priced Gu et al.'s BM DQI at Q²T ≈ 4.7× ours. Source: LOG:897, LOG:906.

## Omitted facts: chemistry (up to 10)

1. **The brot-7 closure was revised.** STE-QAT was called a method failure; the sensitivity was corrected from 11.6 to 24.6. Long SLQ gives a Gaussian-heuristic floor of 0.0043 (8-bit) and 0.0086 (7-bit), which is below the gate. The constructive Babai + exact-Hessian polish plateaued at e2 0.04575 (needs ~25× over naive, achieved 7.6×). Source: LOG:856, LOG:858, LOG:864, LOG:868.
2. **The verifier exercises each loader at only two payloads**: batch k-1 forward and batch k reverse. This is the coverage gap that non-compliant loaders exploit. Source: VERIF:445-460, 522-553; LOG:109.
3. **All day-1 and day-2 team bests were non-compliant**, including the published day-2 write-up linked at chem.py:8. The Quantum1 incumbent fails loaders 7 and 13; public_hw16 fails 0-3, 7 and 13; v2c fails all 15. Source: LOG:497; /root/workspaces/dfthc_work/xor_contract/res_dfthcsos.log, res_public_hw16.log, res_lead_merge_v2c.log; LOG:280.
4. **The contract check was prompted by a user tip** about yoyobar v30 ANGLE_1 failing 761/1,220 addresses from a zero payload. Source: LOG:494.
5. **Credit for 5b967eaa is missing.** It is fd4d4d00 with W/H2_I taken from heliosli's public dataset (npz ad1a4d28), worth -2,173 (-0.0007 %). Source: CAND/df_compliant_dfxora_relaxed_npz5b967eaa/LEAD_PROVENANCE.md:1-6; LOG:961-979.
6. **Verified steps missing from the §4 table:** df-pipe affine_k2k8 303,516,638 (8,496); df-shape zcoord_k2k8k10 303,476,664 (8,494); relaxed_affine alone 303,436,617 (8,492, seed 8282); ozertuu npz 58bb4580 303,422,096. The npz c421b323 tested worse (303,430,961). Source: LOG:611, 640, 664, 790, 799.
7. **The first honest compliant baseline cost +7.25 % loader Toffolis** (4,453 vs 4,152 forward; 311,726,359 against the public 299.67 M). Source: LOG:512.
8. **The Λ-pivot error in detail.** luna-dflam's first gate (λ_eff ≤ 45.4) sat below the floor, and the 01:15 broadcast sent five DF agents after Λ. It was corrected at 01:25. Source: LOG:729-730, LOG:734.
9. **C=43 is infeasible at the current public vectors.** Min e2 is 0.0212837 at C43 and 0.0233672 at C42. All 167,506 single ±1 moves gave at best 0.56 µHa; the 905-word descent gave -69 µHa against ~1,384 µHa needed. All 44 single-column drops fail (e2 ≥ 0.300). Source: LOG:334; LUNA:1073.
10. **Further levers checked and dropped.** DF free-ancilla: ANGLE circuits are already at the 128-qubit cap and J=3/4 was priced negative. Replacing the XOR update with a linear map is off-limits under the register contract. df-sparse2's inactive-Givens edit cut the ANF screen 1.56 % but replanning failed (265 vs 216 products). Source: LOG:886, LOG:92, LOG:631.
