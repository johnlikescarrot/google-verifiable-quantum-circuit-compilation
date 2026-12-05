# Fact-check: overview.py and invsqrt.py drafts (read-only review, 2026-11-09)

Drafts: `/mnt/storage/vqcc_export/notebooks/overview.py` (O) and `/mnt/storage/vqcc_export/notebooks/invsqrt.py` (I).
Abbreviations: LOG = `/root/workspaces/dfthc_work/EXPERIMENT_LOG.md`, NOTES = `/root/workspaces/dfthc_work/agents2/LEAD_NOTES.md`,
CAND = `/root/workspaces/dfthc_work/candidates`, REPO = `/root/agentsreports_repo/agents`, EXT = `/mnt/storage/vqcc_export/raw/extracted`.
I checked claims only, not code mechanics.

## Counts (108 claims checked: 47 overview, 61 invsqrt)

| Class | Overview | invsqrt | Total |
|---|---:|---:|---:|
| CONFIRMED | 32 | 42 | 74 |
| WRONG | 6 | 12 | 18 |
| OVERSTATED | 2 | 6 | 8 |
| UNVERIFIABLE | 7 | 1 | 8 |

## WRONG / OVERSTATED / UNVERIFIABLE items

| # | Draft file:line | Claim | Class | Finding | Source path:line |
|---|---|---|---|---|---|
| 1 | O:66-67 | DQI cd71c482/b4dc000c built "on top of the public SomeJoint / Ozertuu / Kirill / Isabe lineage" | WRONG | The lineage is SomeJoint/Agniv Banerjee, **Syed Asad Ali** (2c94a1d5, through the team merge 36da4d7c), Ozertuu, Kirill Tym and yoyobar. Isabe's DQI files (4432ec5f, b71b21ca) were always "worse" and never used. | CAND/dqi_solc_jointall_v2_cd71c482/agent/PROVENANCE.md:3-7; CAND/dqi_pmdqi_ozer_kirill_merge_e8b71738/LEAD_PROVENANCE.md:1-6; LOG:544, 706, 905 |
| 2 | O:95 | "52 agent sandboxes" (Novita) | WRONG | 52 is the number of distinct agent **names** in the three registries. Some are aliases (`*_old`), and they map to only **27 distinct sandbox IDs**. The lead's 11-08 census counted "15 physical boxes (40+ registry names are aliases or dead)". The wave-1 cx-* Codex sandboxes (11-04/05) are not part of the 52. | /root/workspaces/dfthc_work/agents2/registry.json, registry_acct2.json, registry_acct3.json; LOG:859; LOG:163-166 |
| 3 | O:122-123 | v2c and D "had used non-compliant **public** loaders" | WRONG | True for D (Heliosli 54ec4c82). v2c used **our own** lead_merge_v2c loaders (cx-plainsoft + cx-softdead merge), which failed xor_contract on all 15. | LOG:274-279, 495-499 |
| 4 | O:161-162 | Each agent's first REPORT line is, "by the reporting rule every agent followed", `CANDIDATE READY` or `NO CANDIDATE YET` (only older agents were free-form) | WRONG | Current final reports start with "LEAD REQUEST:" (invq-I, dqi-rev), "# invq-coef — ..." (invq-coef), "AUDIT PASS ..." (solc-audit, solc-audit2), "G15 LOW-CLEAN ..." (solc-norm), "WORK IN PROGRESS" (sol-a-dqi), "# DQI exact rare-failure repair" (dqi-fix) and "# Mission luna-dqiwidth" (luna-adapt). | EXT/*/out/REPORT.md:1; REPO/*/REPORT.md:1 |
| 5 | O:200 | invsqrt main lineage: Syed, Hosen42, Ertuğrul Özer, Kirill Tymchishin, Atakan Aldemir, maoxin123, samanyu1808, yoyobar | WRONG (incomplete) | The list omits **mrmeows/team selenium** and **busyaprime (Akmal Xodarev)**. Syed's Apache-2.0 release explicitly asks to "keep the credit chain" that includes them. It also omits **heliosli**, the second public source of 034c7c2a. (The name Ertuğrul Özer = ozertuu is correct: it matches maoxin123's public notebook.) | CAND/inv_syed_af846e54_hoist/PROVENANCE.md:2-4; CAND/inv_pub_maoxin_034c7c2a/LEAD_PROVENANCE.md:1-6, HELIOSLI_CREDITS.md |
| 6 | O:201-202 | DQI and chemistry credit lists | WRONG (incomplete/inaccurate) | DQI: Isabe11aM00re is not in the submitted DQI lineage. The list omits Atakan Aldemir (17-route product reuse), MAIDANG/daifanhao (four chains) and Ali Haydar Özdağ. Chemistry: the list omits Atakan Aldemir (π-gauge) and Ahmed Berat Özer (progressive rounding). | /root/workspaces/dfthc_work/submission_build/stage_D_1107/STAGE.md (dqi row); CAND/inv_pub_maoxin_1c5b1ee2/OZER_V23_CREDITS.md, MAOXIN_V3_CREDITS.md |
| 7 | I:21 and I:87 | The certifier was "built and used for every adopted file"; "every circuit we adopted from 95621d7e on passed it: 869, 858 and 874" | WRONG | Certified: 95621d7e (869), 13b5bf7a (858), 7c10edba (858), 1c5b1ee2 (874), 034c7c2a (874). **bbfa9675** (best, stage H) and **3d28bec6** (best, stage I) were never run through it. Their exactness was "inherited" or rested on Sol-B parent audits plus a sound domain removal, and Sol-B was asked to re-audit them. | CAND/inv_pub_v11_hosen_domainaware_bbfa9675/LEAD_PROVENANCE.md (Exactness line); CAND/inv_solb_v11cc6_domainaware_3d28bec6/LEAD_PROVENANCE.md (Exactness line); LOG:643, 674, 685, 716, 771, 965 |
| 8 | I:25 and I:151-152 | Sol-A `lean_factored_even_q55_v1`: "C ≈ 2,770.5 + 354×28.77/4 ≈ 5,316, score about 292k" | WRONG | Official score is **297,133.10 / 297,132.77**, so C ≈ 5,402. With 354 rotations the verifier's ε falls to 7.29e-14, about 29.7 T per rotation, not 28.77. | REPO/sol-a/REPORT.md:382; REPO/sol-a/candidates/lean_factored_even_q55_v1/verify_lean-even-{a,b}.json |
| 9 | I:53 | 3d28bec6: "team composition", 95,849.4, our role "verify" | WRONG | The 200M score is **95,849.475** (95,849.47). The team built this file (Sol-B's 6-cache parent 971b3973 plus the lead's domain-compiler pass); it was not just verified. | CAND/inv_solb_v11cc6_domainaware_3d28bec6/verify_dom_lead-sd-200m.json, LEAD_PROVENANCE.md; LOG:684 |
| 10 | I:56 | 1c5b1ee2 score 95,368.93 | WRONG (rounding) | 95,368.9247 rounds to **95,368.92**. The overview's 95,368.925 is correct. | CAND/inv_pub_maoxin_1c5b1ee2/verify_lead-1c-200m.json |
| 11 | I:88 | "The certificate JSONs are kept next to each candidate and in lead_tools/lead2/certs/" | WRONG (minor) | The 13b5bf7a and 7c10edba folders hold no certificate; their copies exist only in lead2/certs. The 95621d7e copy is named `exact_cert_full_invqI.json`. lead2/certs holds only 13b5, 7c10 and 1c5b. | CAND/inv_pub_hosen_carry_erasure_domainaware_13b5bf7a/, CAND/inv_pub_hosen_v6_q25_7c10edba/ (listings); /root/workspaces/dfthc_work/lead2/certs/ |
| 12 | I:102-103 | HMR tail hoist: "later Toffolis become CCZ-with-known-zero or vanish. -4 CCX **on V11** (97,498.85)" | WRONG | hoist_v1 was built on public **c17971af** (97,746.9), not on V11. Its 4 CCX became classically conditioned CZ (Clifford phase corrections). | CAND/inv_hmr_tail_hoist_v1/LEAD_PROVENANCE.md:1-2, PROVENANCE.md; LOG:462-466 |
| 13 | I:121 | 61-wire lookup costs +26 CCX | WRONG (stale) | +26 was Sol-B's first module. Its interval-DP schedule reaches **+17** (186 vs 169), with an exact module proof. The composition is then about +59.6, so the conclusion (a loss) holds. The lead's +26 comes from the earlier figure (LOG:614). | REPO/sol-b/REPORT.md:114 |
| 14 | I:138-139 | "every narrowing added at least 25 Toffolis per wire" | WRONG | Sol-B's 61-wire suffix cost +15.6 C and its lookup61 +17. On 13b5bf7a, Sol-B released single peaks for +2 (q20), +1 (q29) and +7 (q58), and the three together cost +10 with official PASS at Q62. What failed was assembling a **complete** Q61: the prefix peak [2487,14767] was never resolved. | REPO/sol-b/REPORT.md:15, 23-30, 114, 267; LOG:754 |
| 15 | I:154 | Q58 control: "about 2.5× the Toffolis (C ≈ 3,153)" | WRONG | 2,828.5 Toffolis is about **2.26×** the contemporaneous 1,250.9 (2.28× the final 1,242.7). C ≈ 3,153 is correct. | REPO/sol-a/REPORT.md:559; CAND/inv_solb_v11cc6_domainaware_3d28bec6/verify_dom_lead-sd-200m.json |
| 16 | I:155 | "Q48-Q53 variants (354 rotations): 235k-343k" | WRONG (minor) | The Q48-Q53 receipts span **235,485 (Q51) to 293,586 (Q53)**. The 343,068 file is the **Q62** staged-lookup control. LOG:700 has the same slip. | REPO/sol-a/candidates/lean_*/verify_*.json; REPO/sol-a/REPORT.md:513 |
| 17 | I:171-172 | LP transplant "against 95,849.4 for the original" | WRONG (rounding) | The original is **95,849.475**. | LOG:687 |
| 18 | I:173-174 | invq-c: "Only rotations 15 and 16 pass the least-squares necessary condition, and neither survives minimax" | WRONG (attribution) / OVERSTATED | The LS 15/16 screen is the **outside agent's** result; invq-c's screen gave the LP result in the previous sentence. Only j=15 got a smooth minimax, and the lead noted it was a surrogate ("'provably' overstates this one"). j=16 was rejected by the LS screen itself. | LOG:688, 842; /mnt/storage/vqcc_scratch/external_invsqrt_review/repo/out/REPORT.md:20-24, 54 |
| 19 | O:58-59 | "The best set of individually verified circuits gives a local **25.07000**" | OVERSTATED | The DQI part (b4dc000c 373,632.7 G) is 0/0 only at salt d. Salts a and b each had 1 value error (375.35 G), which gives a GM of about 25.03. The lead did not stage it because +0.057 % is smaller than the expected R penalty at Kaggle's salt. The draft notes "at salt d" but not the 2-of-3 failures. | CAND/dqi_solc_condphase_v3_b4dc000c/LEAD_PROVENANCE.md:3-6; LOG:919, 982 |
| 20 | O:97 | Sol-A, Sol-B and Sol-C "ran here on gpt-6.1-sol" | OVERSTATED | Sol-B lost gpt-6.1-sol at 20:43 on 11-07 and ran the default model (luna) from 21:01. Its 6 V11 caches (3d28bec6 parent) and its 13b5 work were done on luna. Sol-A's dqi-scan work was handed to a luna loop. | LOG:662, 696, 751 |
| 21 | I:14-15 (and the `exact-proof` label applied in §2; O:65 "exact certificate") | "an exact certificate over all inputs and all HMR outcomes" | OVERSTATED | Every certificate JSON is labelled `"evidence": "partial-check"`. The certifier omits Clifford phase ("Clifford/other phase is omitted"), so Clifford phases are covered only by verifier sampling. The draft's §2 description of what is checked is accurate; the evidence grade is overstated. | CAND/inv_pub_maoxin_034c7c2a/exact_cert_full.json:2; EXT/invq-I/out/tools/certify_inv_v11_exact.py:1-5; CAND/inv_pub_maoxin_1c5b1ee2/LEAD_PROVENANCE.md:13 |
| 22 | I:24 | Lower bound "about Q55 live wires, **so no route to the goal**" | OVERSTATED | Q55 at unchanged C (84,601) would reach the goal. The source only says "no route to 87,429 is **established**" once the measured +25 CCX/qubit is applied. | LOG:522, 842 |
| 23 | I:26 | Rotation family "closed: the circuit is precision-saturated" | OVERSTATED | Only the angle-only refit is saturated. invq-coef's numeric coefficient refit raised the margin to 3.927e-12 (+23.6 %), a paper prediction of 95,259.99 on 1c5b (about -109). It is unbuilt because the inverse map to the 47 lookup outputs was never solved (no linear inverse in the rank-35 span), not because precision is exhausted. | EXT/invq-coef/out/REPORT.md:3, 7, 24, 52 |
| 24 | I:27 and I:187-196 | Function-decomposition families "closed" | OVERSTATED | This is estimate-level only: the GLM agent's prices (quad-256 ~97.5k, Q≥70 ⇒ ≥100k) come from a paper model ("New fact from agent 1 (estimate)"), and no circuits were built. §8 carries no evidence label, though the draft's own convention would mark this `estimate`. | LOG:860, 869 |
| 25 | I:107-109 | Conditional uncompute broadcast; "nobody found further sites" | OVERSTATED | The broadcast to 6 invsqrt agents is confirmed, and none of them found more. But maoxin123's public **034c7c2a** later added further conditional-uncompute edits (-0.38 mean Toffoli, -23.4), so more sites existed. | LOG:797, 963-966; CAND/inv_pub_maoxin_034c7c2a/LEAD_PROVENANCE.md:3, 11 |
| 26 | I:133 | §5 lower bound labelled `exact-proof` | OVERSTATED | The JSON calls it `estimated_minimum_live_wires: 55`, a "stream-level paper minimum"; the column stream is a "numerical paper design ... no quantum circuit emitted". Only the rank-56 independence of the 55 entry functions is an exact check. | EXT/invq-coef/prev_s2/out/lower_bound_proof.json:2, 53, 61 |
| 27 | O:6-7 | "Nothing has been filtered ... Every agent workspace we could still reach is included" | UNVERIFIABLE | The export is not finished (staging run 3, secret scan and READMEs still open). inv-window/inv-q61 outputs were not found anywhere, and the invsqrt stage lacks inv-cx, inv-norm, invq-c, invq-f, pm-inv and gw-invsqrt groups. | /mnt/storage/vqcc_export/STATUS.md; /mnt/storage/vqcc_export/stage/invsqrt/ (listing) |
| 28 | O:9-16 | The four public datasets | UNVERIFIABLE | Not created yet ("[ ] datasets create"). | /mnt/storage/vqcc_export/STATUS.md |
| 29 | O:81 | Stage builds under `lead_workspace/submission_build/` | UNVERIFIABLE | Export pending (the source folder exists at /root/workspaces/dfthc_work/submission_build). | STATUS.md |
| 30 | O:93-94 | Submissions "each one approved by the human team member" | UNVERIFIABLE | v2c, K, M and N have explicit USER approvals. **Stage D** (11:47) has no recorded approval in LOG, NOTES or STAGE.md. | LOG:277, 491, 709, 778, 809; submission_build/stage_D_1107/STAGE.md |
| 31 | O:98 | "a full repository snapshot of Sol-C is included" | UNVERIFIABLE | It is planned (`solc_repo_snapshot_1109_0505Z.tgz` in stage.py), but staging is incomplete and stage/dqi/agent__sol-c currently holds only reports_repo. | /mnt/storage/vqcc_export/tools/stage.py:87 |
| 32 | O:105-110 | The rules are "in AGENTS.md and the log", including "no data-dependent Z measurements to skip work; no seed or salt shopping; credit public sources" | UNVERIFIABLE | AGENTS.md has only "never exploit verifier weaknesses"; neither example nor "credit public sources" is there. The closest source is the agent prompt rule "never salt-dependent, never exploiting a verifier gap". Item 19 is in tension with "no salt shopping". | /root/workspaces/AGENTS.md:23; /root/workspaces/dfthc_work/agents2/prompts/_invqcore.md:48 |
| 33 | O:129-146 | Dataset layout (INDEX.tsv columns, xz/duplicate/packed storage, EXCLUDED.tsv, SECRET_SCAN.md) | UNVERIFIABLE | Pending: the secret scan and SECRET_SCAN.md are not done yet. | STATUS.md |
| 34 | I:22 | Retiming/caches: "small gains, later **absorbed** into public files" | UNVERIFIABLE | No source shows public files incorporating Sol-B's retiming or caches. The sources show them **superseded** by independent public rewrites (Hosen42 measure-first / carry-erasure), and invq-I found no caches left after 13b5bf7a's retiming. | LOG:691, 716, 721 |

## Confirmed claims (summary)

**Overview.**
- Project scope and dates.
- Benchmark contracts, cost formulas and references (verifier docstrings).
- GM definition.
- Stage-N and held-best component values. The GM recomputes to 25.06316 and 25.06999.
- Kaggle 25.06315 with 0 DQI errors.
- Goal 25.8 not reached.
- 34 teams ≥ 26.0 and leader 29.301 (LOG:974).
- Compliant chemistry costs about 1 % (actually 1.26 %; T 15,154 vs 14,966).
- All five submission-history rows: refs, UTC times, contents, local GMs, Kaggle scores, and the 1- and 2-failure explanations (LOG:277-291, 489-494, 708-715, 778-782, 809-814).
- WS 16 cores / 62 GB / RTX 3070.
- Codex majority on Novita (47 of 52 names; 31 luna, 15 sol).
- Local agents (luna-adapt/dflam/dqiwidth, sol-dqi, GLM 1/2, wave-1 gw-*).
- Outside agents (freebuff on Colab, public GitHub invsqrt agent, public-only package).
- Modal volumes pulled from two profiles.
- The XOR-contract description, its 12:40 UTC discovery and "all examined public DF failed".
- Every submission from K on is compliant.
- Log size: 1,019 lines; 467 bullets, 487 with headings.
- PUBLIC_NOTEBOOKS_USED.txt exists.
- Verifiers are Apache-2.0.

**invsqrt.**
- Task and cost model, including "ε = largest value the leftover budget allows" (verify_submission_invsqrt.py:36-38, 320).
- 034c7c2a: Q62, 1,242.74 Toffolis, 41 rotations, C 1,537.83, 95,345.569 at 200,540,928 shots.
- 10-file lineage and the scores of rows 1-5, 7, 8 and 10. The sha prefixes 9eecd2fb, 94c989d8, 95621d7e, bbfa9675, 3d28bec6, 13b5bf7a, 7c10edba, 1c5b1ee2 and 034c7c2a match the SHA256 files and receipts.
- invq-I wrote the BDD certifier, and the three checks it performs.
- Caches: 6-7 sites, -1.75 to -2.0 mean Toffoli; no caches left after 13b5bf7a.
- Chemistry hoist port converted 0 CCX.
- Q61 composition +68.6 → C ≈ 1,626, 99.2k vs 96.6k, break-even +25.
- 55 = 22+17+12+4; invq-H's inner core needs 54.
- 84,601 and ~94,200; no route to 87.4k established.
- Sol-A window 12:50-23:43 UTC on gpt-6.1-sol; every build two-salt negative.
- Q58 182,880.04 / 182,880.34 with 45 rotations, C ≈ 3,153; Sol-A retasked.
- Worst err/tol 0.99932 for all lineage files; ε 2.434e-13.
- invq-S LP gained +3 units, with the 95,849.003 / .238 / .445 transplant scores.
- invq-c drop screen on rotation 15.
- invq-coef: 0.000026; 47 truth tables, 11 match, +26 CCX lookup; inverse unsolved.
- Outside agent: LP 3.1765150e-12 vs 3.1765419e-12, 95,498.413, repro 95,368.695.
- Forum topic 757030 (LOG:925).
- GLM prices as estimates.
- luna-adapt closed negative.
- inv-window and inv-q61 negative (weak source: lead summary only, NOTES:598).
- invq-L 3,133,452 × 47 replay.
- invq-H and invq-J ended on the DQI kernel; invqh_* folders exist.

## Up to 10 important invsqrt facts or negatives that the drafts omit

1. **The certificates do not cover Clifford phases.** All exact_cert JSONs are graded `partial-check`, and the Clifford phases are sampled only by the verifier. (exact_cert_full.json:2; certify_inv_v11_exact.py:1-5; CAND/inv_pub_maoxin_1c5b1ee2/LEAD_PROVENANCE.md:13)
2. **The decompiler underlies the later tools.** Sol-A's Phase-A decompiler regenerates public c17971af byte-for-byte (2-salt official 97,746.825 / 97,747.003). Its exact integer phase model reproduces all 41 features over all x, and this `sol_decomp` model underlies invq-coef, the outside agent and the BDD certifier. (LOG:432-435)
3. **The public angles were optimal before invq-S's LP.** The lead's own max-min-margin LP on 11-06 15:35 found them already optimal (margin 3.1766e-12). invq-S's "CANDIDATE READY" LP refit of 95621d7e (96,019.48) was shot noise. (LOG:302-303, 687; REPO/invq-S/REPORT.md:1)
4. **invq-coef's numeric table refit is a blocked paper gain.** It reached margin 3.927e-12 (paper 95,259.99 on 1c5b) but is blocked:
   - all 1-, 2- and 3-bit lookup-output toggles failed (390 / 7,410 / 91,390);
   - the required deltas lie outside the rank-35 GF(2) span;
   - no reusable row selectors exist;
   - all 41 single-rotation deletions are infeasible for the refit.

   (EXT/invq-coef/out/REPORT.md:9, 24, 52 and claims table)
5. **Sol-B's 13b5bf7a width components were cheap, but no complete Q61 was built.** q20 retime +2, q29 eviction +1, q58 eviction +7; together +10, which cuts the 62-live intervals from 101 to 85 (official 96,113.16 / 96,113.08 at Q62). The long prefix peak [2487,14767] remained, so there was no complete Q61, and Sol-B's account ran out on 11-08. (REPO/sol-b/REPORT.md:15, 23-30; LOG:754)
6. **Other Q61/Q60 routes were closed or near break-even:**
   - invq-I: the Q61 bridge was closed (pinch at retimed line 17,364);
   - invq-L: the W54 producer route costs +215 CCX against a break-even of 228;
   - invq-d: the "rotations-for-qubits" basis fails the all-domain model;
   - invq-S's delivered outer61 netlist (span peak 61, ΔC +17.62) verified at 97,678.56 / 97,678.45.

   (LOG:716, 802; lower_bound_proof.json:3-25)
7. **Redundant-gate and affine screens were negative.** The lead's correlation-aware redundant-gate screen on bbfa9675 left 15 survivors worth 0.001 mean Toffoli in total (about -0.06 score). Sol-B's exact affine CCX/CCZ/CSWAP certification on hoist_v1 rejected every nomination. (LOG:678, 483)
8. **Cost split and goal arithmetic.** Rotations are 294.9 of the 1,538 Tof-eq (about 19 %), and full use of the margin would save only about 19 Tof-eq. The goal requires invsqrt ≤ 87,486 (-8.3 %) on its own. (LOG:926, 959)
9. **pm-inv's 128-leaf quadratic refit stayed numerical.** It passed the exact full-domain model at err/tol 0.6988 (est. rotation T/4 283.6 vs 295.1; 126 ANDs vs 169), but its naive live set is about 120 qubits and it was never built. (LOG:410-412)
10. **The outside agent's width price table.** To reach 87,429: Q58 with 35 rotations needs ≤ 1,257 Toffolis (+14 allowed), Q58 with 41 rotations needs -31, Q55 with 41 rotations allows +52. This frames the "+25 per qubit" wall quantitatively. (/mnt/storage/vqcc_scratch/external_invsqrt_review/repo/out/REPORT.md:28-37)

## Side notes (not counted)

- invsqrt.py:40 prints `inv_score(62, 1242.74, 41, 28.77)`, which gives about 95,333, not the receipt's 95,345.57. It drops the 1 T (+0.25) and uses a rounded per-rotation T (receipt: 28.765). The printed value will not match the quoted score.
- LOG:600-602 (and the copy in /mnt/storage/vqcc_export/stage/common/lead_workspace/EXPERIMENT_LOG.md) contain Novita account/snapshot identifiers ("acctN keyN <id>:default"). They are not of the listed token forms (ghp_, sk-, ...) and look like snapshot IDs, but the pending secret scan should decide whether to redact them. I did not copy them here.
