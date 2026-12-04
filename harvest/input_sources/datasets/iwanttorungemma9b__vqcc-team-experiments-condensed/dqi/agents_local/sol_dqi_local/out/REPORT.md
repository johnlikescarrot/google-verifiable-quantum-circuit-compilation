NO CANDIDATE YET: Best emitted whole-circuit redesign is width_ceiling880 at Q891 and mean T411,574.45 (2,048-shot official smoke), with matched-R cost estimate389,233,397,064 (+4.18%).

## 2026-11-09 14:44:20 UTC — paired-fold local result

[harness/measured] `cached_narrow`: T696.0, extra work54; 2048 shots, value/scratch/phase 0/0/0. 0.272s. Data `out/work/paired_fold/results.json`. No native splice or whole cost claim.

## 2026-11-09 14:44:19 UTC — paired-fold local result

[harness/measured] `cached_wide`: T684.0, extra work69; 2048 shots, value/scratch/phase 0/0/0. 0.28s. Data `out/work/paired_fold/results.json`. No native splice or whole cost claim.

## 2026-11-09 14:44:17 UTC — paired-fold local result

[harness/measured] `ratio_low`: T212.912109375, extra work37; 2048 shots, value/scratch/phase 0/0/0. 0.11s. Data `out/work/paired_fold/results.json`. No native splice or whole cost claim.

## 2026-11-09 14:44:17 UTC — paired-fold local result

[harness/measured] `ratio_wide`: T190.0, extra work45; 2048 shots, value/scratch/phase 0/0/0. 0.093s. Data `out/work/paired_fold/results.json`. No native splice or whole cost claim.

## 2026-11-09 14:40:57 UTC — paired folds and new lead directive

[exact-proof] The paired-node factor identity holds by the continuant recurrence, but the odd head is not yet decoded at the first division. Investigating reciprocal odd-head output (X,Y,V)->(X/Y,V/Y,V), which could share the even divisor and remove the later odd unextract inverse. Pre-emission ledger out/designs/PAIRED_FOLD_PRE_EMISSION.md includes incoming phase masks, zero-chart obligations and true cache storage. [estimate] Literal unit-domain schedule684T,69 work bits before decoder flags; no saving or native splice yet. The new14:20 lead instruction is read and the prompt re-read: keep working; the old negative-result stop is withdrawn. Provenance discrepancy resolved:7bd10fca is the correct source baseline; native splices compare against b4dc/cd71.

## 2026-11-09 14:30:54 UTC — local scan/residue result

[harness/measured] `fused_residue_streamed`: static T 97, mean T 92.032958984375, extra peak 34 qubits; 8192 shots, 0/0/0 value/scratch/phase failures; 0.022s. [estimate from measured fragment] With Q892 and all untouched native sections, whole mean T 597418.50, score ratio 1.515548. Data and scope: `out/work/scan_residue/results.json`.

## 2026-11-09 14:30:54 UTC — local scan/residue result

[harness/measured] `fused_residue_held`: static T 87, mean T 87.0, extra peak 44 qubits; 8192 shots, 0/0/0 value/scratch/phase failures; 0.022s. [estimate from measured fragment] With Q892 and all untouched native sections, whole mean T 577160.84, score ratio 1.464158. Data and scope: `out/work/scan_residue/results.json`.

## 2026-11-09 14:30:54 UTC — local scan/residue result

[harness/measured] `initialized_residue`: static T 121, mean T 121.0, extra peak 35 qubits; 8192 shots, 0/0/0 value/scratch/phase failures; 0.024s. [estimate from measured fragment] With Q892 and all untouched native sections, whole mean T 714010.84, score ratio 1.811323. Data and scope: `out/work/scan_residue/results.json`.

## 2026-11-09 14:30:52 UTC — local scan/residue result

[harness/measured] `norm_zero`: static T 20, mean T 20.0, extra peak 11 qubits; 8192 shots, 0/0/0 value/scratch/phase failures; 0.02s. [estimate from measured fragment] With Q892 and all untouched native sections, whole mean T 430650.49, score ratio 1.092486. Data and scope: `out/work/scan_residue/results.json`.

## 2026-11-09 14:30:52 UTC — local scan/residue result

[harness/measured] `native_zero`: static T 11, mean T 11.0, extra peak 11 qubits; 8192 shots, 0/0/0 value/scratch/phase failures; 0.019s. Data and scope: `out/work/scan_residue/results.json`.

## 2026-11-09 14:30 UTC — requested continuation; new structural scan screens

[estimate] Test removing convert/unconvert with direct local Forney inverse-character phases, and replacing the scan zero test by a subfield norm. Pre-emission identities/storage and conditional decoding interface are in `out/designs/SCAN_AND_RESIDUE_PRE_EMISSION.md`. The public source pin discrepancy remains unresolved, so native section measurements define comparison prices. No new measurement or candidate yet.

## 2026-11-09 14:12 UTC — bounded negative result; stopping criterion met

Built and measured three structurally different alternatives: polynomial-prefix caches, changed point multiplicity (including a complete35-simple-point extraction stage), and an intact-syndrome Berlekamp–Massey schedule. None of these explicit designs can improve the score by1% under its stated storage/cost model. A fourth, full-source width restriction also loses. These are exclusions of emitted schedules, **not** a lower bound on DQI, all prefix encodings, all higher-jet coordinates, or all key-equation algorithms. The8% team goal and3% candidate gate are not achieved.

| Design | Evidence | Result | Why this schedule loses |
|---|---|---|---|
| Polynomial prefix cache,4 heads | [harness/measured] constructor 798 T,193 extra peak qubits;128/128 clean roundtrips | [estimate] optimistic score ratio1.0139 even with the entire native unextract free | Its explicit extra cache exceeds the storage benefit of deleting unextract. Larger blocks are worse. |
| Small prefix caches,2/3 heads | [harness/measured]126T/37 bits and420T/121 bits; generic application396T,512/512 clean tests | [exact-proof, bounded interface] general block application uses more products than the scalar steps | Initial `(r,1)` boundary specializations are cheaper; their bounded reuse does not repay121 bits. Even deleting all 23,562T scalar-return excess at Q961 gives [estimate] ratio1.0913. |
|35 simple GF24 points | [harness/measured] extraction forward69,682.72T; reverse185,994.22T; Q928 | Complete roundtrip255,676.94T versus native154,921.84T | More groups and scalar gauge returns overwhelm removing the derivative payload. [estimate] Keeping native other sections gives whole score ratio1.35899. |
| General triple/quadruple jets | [harness/measured]465/648T per head,72/96 denominator bits | [estimate] native-other-section prices+6.46%/+12.90%, with normalization and gauge cleanup free | Explicit higher denominator jets cost more than the reduced number of point groups saves. |
| Intact-syndrome BM | [harness/measured]70 discrepancy kernels,76,440T; Q1692, minimum persistent Q1680 | [estimate] ratio1.08619 counting only one discrepancy pass and native scan | Every update, inverse, branch, history, reverse, synthesis and conversion is free in this deliberately favorable price. |
| Full-source ceiling880 | [official-verify]2,048 shots,0 value/0 phase; Q891,mean411,574.45T | [estimate] matched-R cost389.23e9,+4.18% | The requested ceiling is not a hard limit: unchanged projective operands still occupy48 work bits. Allocation trace actually peaks at891. |

[harness/measured] The complete simple-point stage now has17,408 error-free roundtrips:256 generic,256 forced-pole,256 zero,256 one,8192 subfield-only and8192 upper-half-only inputs. This is **stage** coverage; it is not a full-decoder uniform-error-weight stress run. No candidate is saved and no two-salt candidate gate was attempted. All saved `.kmb` fragments were reopened as binary and checked against their text versions; the emitter tools now specify the binary format explicitly.

[exact-proof] Identities and their precise limits are in `out/designs/EXACT_IDENTITIES_AND_LIMITS.md`; identities and storage ledgers written before emission are in `out/designs/PRE_EMISSION_LEDGERS.md`. In particular, a single monomial denominator weight for the second Hasse coefficient leaves a `D^-1` term under Mobius inversion: the first-derivative Wronskian compression does not extend by that simple substitution. This does not exclude rational coordinate changes or another representation.

[harness/measured] The native section replay also checks the entire restored syndrome, every work qubit and the sampler's expected MBUC phase:0/0/0 failures in256 shots, total394,415.1758T. `out/baseline/native_section_validation.json` records this final check.

Deliverables and reproduction: all research scripts under `out/research/`, binary fragments and measured JSON under `out/work/`, artifact hashes in `out/ARTIFACTS.json`, notices under `out/provenance/notices/` and `out/CREDITS.md`. `out/STATE.md` records exact commands and the remaining open interfaces. The saved team candidates and `bundle/` are untouched.

## 2026-11-09 13:56 UTC — first structural screens

- [harness/measured] Prefix-matrix constructors for 2..8 heads all pass128 arbitrary-input value/phase/clean-scratch roundtrips and independent polynomial recurrence checks. Construction `(T, extra peak qubits)`:2 `(126,37)`,3 `(420,121)`,4 `(798,193)`,5 `(1260,241)`,6 `(1806,289)`,7 `(2436,337)`,8 `(3150,385)`. At b>=4, even deleting the **entire** native unextract and every cache-construction gate leaves this explicit extra-cache representation above the held score; b4 optimistic ratio1.0139. At b<=3, cached general application needs4 products versus<=3 in the scalar chain, so no T saving. This bounds the explicit extra-cache schedule, not a compact prefix representation. Data: `out/work/prefix_matrix/results.json`; identity/storage: `out/designs/PRE_EMISSION_LEDGERS.md`.
- [harness/measured] General Hermite-jet representations with r=1/2/3/4 cost99/282/465/648 T per past head and retain24/48/72/96 denominator qubits. All four8-head circuits pass256 arbitrary-jet oracle comparisons and value/phase/scratch roundtrips, including32 zero constant numerators. [estimate] With native other sections retained and all normalization/gauge closure free, r3/r4 price at+6.46%/+12.90% score. This rejects the emitted raw-jet representation; the source's compressed r2 Wronskian is explicitly a better representation. A complete35-simple-point extraction/return stage is now being built to replace the r1 estimate with a real stage measurement.
- [harness/measured; exact-proof schedule bound] Intact-syndrome BM with two420-bit locator polynomials needs at least Q1680. Emitted all 70 discrepancy kernels:1820 GF4096 products,76,440 T, Q1692 including discrepancy word;256 arbitrary-input arithmetic checks and phase-closed erasures pass. Even if **all** updates, inverses, branches, history, reverse, synthesis and conversion cost zero, adding only the native scan gives120,704.69 T and score ratio1.08619. This rejects this syndrome-preserving/two-polynomial BM schedule, not packed BM or a faster discrepancy tensor. Data: `out/work/bm_storage/results.json`.
- [measured] Source-only rebuild succeeded byte-for-byte, SHA7bd10fca..., Q892,323.06s. [official-verify] Its2048-shot smoke passes0 value/0 phase, mean T403,504.08. This source pin is about2.3% above cd71, not the mission's4432ec5f comparison. Kept separate from native costs; no candidate claim. The optional source dry-profile path was missing a helper; the new width probe observes an actual builder instead and is running at ceiling880.

## 2026-11-09 initial reproduction (first research entries)

- [measured] Native stream counts / 256-shot executed means: extract 58,742 / 58,742; synthesis 31,635 / 31,635; convert 60,687 / 60,687; scan 44,275 / 44,264.69; unconvert 62,558 / 62,477.65; unsynthesis 40,429 / 40,429; unextract 96,372 / 96,179.84. Total executed mean 394,415.18, Q892. These are incremental simulations with valid syndromes and random masks, not an official verification. Exact supplied section counts differ from the mission's per-section table; the total agrees closely. Reproducer: `out/research/reproduce_sections.py`; data: `out/baseline/native_sections.json`.
- [harness] Unmodified public extraction: forward 65,881 T, reverse 117,422.58 T, excess 51,541.58 T; Q897. Public extraction+synthesis: forward 98,973 T, reverse 159,352.34 T; Q897. Both restore values, all scratch, and phase on 256/256 shots, seed 1. Public synthesis contribution is 33,092 T forward / 41,929.76 T reverse. Logs in `out/baseline/`. The source's default homogeneous-node policy differs from the source-only optimized lineage; these numbers must not be compared as if they were native cd71.
- Read the official verifier docstring, `LEAD_TO_AGENT.md`, the native reverse audit, the public decoder, and prior width/structural reports. Native cd71 differs from the plain public reverse schedule; native comparisons are required.

## Resource log

- No Modal jobs, no GPU jobs, no account operations or submissions. All generated output under W; total about 1.7 GB. No other processes stopped or signalled.
- Local source rebuild323.06s; full-width probe289.81s. Both used one Python construction process with BLAS/OMP threads1. Official smokes:2*2048 shots, max-workers2 each, run sequentially; verification wall times were not separately captured.
- Prefix constructor/check sweep2.00s; generic application check0.02s; jet sweep2.60s; BM discrepancy screen7.60s; complete simple-point construction/oracle/roundtrip37.79s; additional edge stress10.09s. Timings exclude earlier imports where the scripts start their timers after loading the public kit.
- Maximum RAM was not sampled. Parallelism was at most two official workers plus a few single-process fragment jobs; RAM budgeting used the supplied estimate of about6GB per official worker.
