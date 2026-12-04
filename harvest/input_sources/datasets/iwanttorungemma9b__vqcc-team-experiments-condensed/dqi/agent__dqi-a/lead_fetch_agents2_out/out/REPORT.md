LEAD REQUEST: The 18:45 notes say the full v5 `--words 512` run is already CPU-bound (about 0.9 GB RSS, ~1h50, no output). Please launch this lower-cost exact diagnostic in parallel if CPU capacity allows: `PYTHONPATH=/home/user/work/out/mbu-v8 python /home/user/work/out/mbu-v8/exact_mbu.py --input <public_best_dqi.kmb> --out /home/user/work/out/mbu-v8-full-p3 --num-inputs 840 --words 512 --max-parity 3 --emit`. It skips only 4-wire reconstruction and keeps exact one/two/three-wire rewrites. On reduced m11 it ran 2.2× faster than v7's full search and emitted the same 1,583-save output SHA as verified v5. Retain the 512 full search too and report both outputs/runtime; officially verify any candidate at multiple salts.
LEAD REQUEST: The block testbed referenced by the notes is absent locally. Please provide the line-tagged g15 unextract excerpt at full-circuit lines 53,303,149–53,353,485 plus `blockio_g15.json`, bittrace and probe boundary states. The already edited normalization range is unextract-relative [1,110,485, 1,119,047); I will target only a disjoint scalar-return region or explicitly mark a superseding edit.

# DQI Toffoli research (dqi-a)

## Executive summary

Using the correct syndrome width `n × degree`, v5 saves 1,289, 1,084, and 1,583 static Toffolis on reduced m7, m9, and m11 instances at 1,024 words, with two-salt official reduced checks. A v7 scanner copy separates horizon from symbol capacity and completes a 2,048-word scan under the memory cap, but it adds no m7 savings and exactly reproduces the m11 1,024-word best at capacity 576; capacity 512 loses one Toffoli. Its 12 adversarial cases pass, including forced hash collisions. The public-best circuit still has only the lead's v1 result (zero rewrites); no full-task improvement is established.

## Claims table

| Claim | Evidence |
|---|---|
| Public best Q892, static T395675 | Lead measurement; briefing profile |
| m7/n2/degree3 v3: static T11992 → T10715, Q87 | Official verifier, salts mbu-v3-a/b, 4,096 shots each |
| m7/n2/degree3 v4: static T11992 → T10713, Q87 | Official verifier, salts mbu-v4-a/b, 4,096 shots each |
| m7/n2/degree3 v5: static T11992 → T10707, Q87 | Official verifier, salts mbu-v5-a/b, 4,096 shots each, zero value/phase errors |
| m9/n4/degree4 v5: static T21938 → T20978, Q115 | Official verifier, salts m9-v5a/b, 1,024 shots each, zero value/phase errors; log2_delta=-32 |
| v3/v4/v5 rewrite semantics on adversarial circuits | Partial-check: each version tested on 12 circuits; all 32 input combinations ×32 measurement repetitions ×3 seeds; six forced all-hash collisions |
| Full public-best application | Not yet measured for v3/v5. Lead measured v1 at 0 rewrites, 0 Toffolis saved, byte-identical output |
| m7/n2/degree3 v6 five-wire extension | Scanner run completed in 52.70 s; same 1,285 rewrites / 1,285 savings as v5, byte-identical emitted circuit; no incremental benefit |
| m11/n6/degree5 v5 at 384/512 words | 1,357 savings (42,863→41,506; Q160), PASS at two salts each for both horizons; no gain from 512 over 384 |
| m7/n2/degree3 v5, corrected input width 6, 1,024 words | 1,289 savings (11,992→10,703; Q87), official verifier PASS at two salts, 4,096 shots each, zero value/phase errors |
| m9/n4/degree4 v5, corrected input width 16, 1,024 words | 1,084 savings (21,938→20,854; Q115), official verifier PASS at two salts, 1,024 shots each, zero value/phase errors |
| m11/n6/degree5 v5, corrected input width 30, 1,024 words | 1,583 savings (42,863→41,280; Q160), official verifier PASS at two salts, 1,024 shots each, zero value/phase errors |
| m9/n4/degree4 v6 five-wire extension | Scanner completed in 217.04 s; same 960 rewrites / 960 savings as v5, byte-identical emitted circuit; official verifier PASS at salt m9-v6 (1,024 shots, zero errors) |
| m11/n6/degree5 v6 five-wire extension | Scanner completed in 1,349.01 s; same 1,354 rewrites / 1,354 savings as v5, byte-identical emitted circuit (SHA `b6efa6ffc4c59307e9cce2475ac7eb75b263fd29059fba62dad546aaced619d7`); prior v5 output passed multiple salts |
| m11/n6/degree5 v5 at 1,024 words | 1,358 savings (42,863→41,505; Q160), scanner 58.20 s; official verifier PASS at salts `m11-w1024-a/b` (1,024 shots each; zero value/phase errors; max T 41,505) |
| v5 m7 at 2,048 words | Negative: Numba allocation `MemoryError` before emission; no output |
| v7 m7 at 2,048 words / capacity 512 | 1,289 savings (11,992→10,703; Q87), no cap compaction, 13.38 s; byte-identical to corrected v5 1,024-word file, which passed two official salts |
| v7 m11 at 2,048 words / capacity 512 | 1,582 savings (42,863→41,281; Q160), one safe compaction, 55.59 s; official reduced verifier PASS at salts `m11-v7-cap512-a/b`, 1,024 shots each, zero value/phase errors |
| v7 m11 at 2,048 words / capacity 576 | 1,583 savings (42,863→41,280; Q160), no compaction, 56.22 s; output SHA equals the two-salt verified v5 1,024-word output, so no extra verifier run was needed |
| v7 m9 at 2,048 words / capacity 512 | 1,084 savings (21,938→20,854; Q115), no compaction, 20.82 s; output SHA equals the two-salt verified v5 1,024-word output |
| v8 m11 with max source parity 3 | 1,583 savings (42,863→41,280; Q160), 25.34 s vs 56.22 s for parity 4 at same cap/horizon; byte-identical to two-salt verified v5 1,024 output |
| v7 adversarial suite | Partial-check: all 12 circuits passed full output and phase comparisons across 32 input combinations × 32 measurement repetitions × 3 seeds, including six zero-bit hash-collision cases |

## Methods

The scanner tracks exact affine vectors over opaque product atoms. Hashes nominate possible relations only; full vectors certify each rewrite. v7 adds a separate symbol-capacity bound; reaching it invokes the existing conservative epoch compaction, which can discard opportunities but does not weaken the proof. v8 also lets the caller stop higher-width source search early; disabling four-wire search only drops possible rewrites and cannot invalidate emitted ones. v3 permits the uncomputed target to be reconstructed from two wires. v4 adds three-wire parity, and v5 adds four-wire parity using pair-hash lookup followed by exact-vector checking. The emitted MBU operations reconstruct the target conditionally and preserve phase and values. Emission streams KMB sections. The DQI contract and verifier docstring were reviewed; no verifier or reference data was modified.

## Results

- v2 small decoder: saved 774 static Toffolis (6.45%).
- v3 small decoder: saved 1,277 static Toffolis (10.65%).
- v4 small decoder: saved 1,279 static Toffolis (10.66%), two beyond v3.
- v5 small decoder: saved 1,285 static Toffolis (10.72%), eight beyond v4. Q stayed 87; operation count rose from 91,508 (v3) to 91,580. Scanner runtime was 13.13 s on the 1.09 MB small KMB.
- v5 official verifier: PASS at `mbu-v5-a` and `mbu-v5-b`, 4,096 shots each, zero value and phase errors. Mean Toffoli counts were 10,695.72 and 10,695.67; max was 10,707.
- v5 adversarial semantics: all 12 circuits pass the simulator comparison; each checks all 32 quantum/classical input combinations with 32 measurement repetitions under seeds 2, 1703, 9081. Six tests force all hash bits to collide. Results: `/home/user/work/out/mbu-v5-tests/results.json`.
- Input/output evidence: `/home/user/work/out/small_rewrite_v5b/dqi.kmb`, reports `/home/user/work/out/small_rewrite_v5b/verify-a.json` and `verify-b.json`; summary `/home/user/work/out/results.json`.
- v1 full-size scan was run by the lead for 804 s using 512 words and found no rewrites, saved 0 Toffolis, and emitted a byte-identical file. v3 and v5 full-size applicability remains unknown. No full circuit has been loaded or built in this 1 GB sandbox.

## Negative results

- v1 scanner on public best: zero rewrites / zero Toffolis saved (lead measurement).
- A first four-wire prototype used a cubic wire loop and ran for 83 s without completing the small scan. Replacing it with pair-hash lookup reduced the completed v5 small scan to 13.13 s.
- v4 three-wire support added only two savings beyond v3 on the stock small decoder. v5 added eight more. v6 five-wire support added zero; it took 52.70 s versus 13.13 s for v5, so this path has diminishing returns on the reduced stock decoder.
- Extending m11 from 512 to 1,024 words found only one more rewrite / Toffoli (41,506→41,505), with essentially unchanged runtime (57.29→58.20 s); horizon gains are now saturated.
- v5 at 2,048 words failed allocation on both m9 and m7. v7 made this horizon executable with a capped symbol space: m7 did not improve, and m11 capacity 512 lost one Toffoli due to a safe compaction; capacity 576 exactly matched the already verified 1,024-word output, with no additional rewrite.
- Importing the deeply cloned release decoder generator exceeds sandbox memory (~1.7 GB RSS); full-size source builds remain unsuitable here.

## Resource log

- Sandbox: Python 3.13 Kickmix at `/home/user/work/venv`; 1 GB RAM constraint observed.
- v5 small scan: 13.13 s, peak process RSS approximately 454 MB during the initial cubic prototype; the optimized pair-hash run completed successfully.
- Official reduced-instance checks: earlier small v5 runs used two salts ×4,096 shots; the new m11 cap-512 v7 output passed two salts ×1,024 shots at log2_delta=-32.
- v7 m11 scan peak RSS was approximately 725 MB at capacity 512 and 795 MB at capacity 576; 12 adversarial differential tests completed without mismatches.
- No public-best circuit loaded or built in this sandbox.

## Next steps

1. Run the requested v5 public-best scan on the lead host. v5 covers certified reconstructions from up to four live wires; no full scan output is available in this workspace yet. Exact command: `PYTHONPATH=/home/user/work/out/mbu-v5 python /home/user/work/out/mbu-v5/exact_mbu.py --input <public_best_dqi.kmb> --out /home/user/work/out/mbu-v5-full --num-inputs 840 --words 512 --emit`.
2. Use the requested g15 unextract excerpt and pristine splice manifest to isolate a scalar-return region disjoint from the verified cache2_v2_all14 normalization ranges; compare a cheaper exact return and prove it on the provided interface/measurement traces.
3. Keep the unextract-vs-extract cost gap (37.7k Toffolis) as the structural target, but do not claim public-best savings without a lead-host splice and full official verifier run. The public-best source is unavailable and this sandbox must not build/load the full circuit.

## Continuation update (2026-11-06)

- Re-read prompt, briefing, lead notes, and this report. Lead notes still report the v1 full scan only (804 s, zero rewrites); no v3 result is recorded. No full-size dqi.kmb exists under /home/user/work, so running the full scan here would violate the 529 MB / 1 GB restriction. The precise v5 command is now the top-level lead request.
- No local experiment is pending: v2–v5 small-instance scans and two-salt official reduced verifier runs are complete; v3–v5 adversarial simulator comparisons are complete. Further full-scale progress depends on the lead returning the scan result or making the larger host available.


## Continuation update (2026-11-06, v6)

- Implemented a five-wire parity reconstruction extension in `/home/user/work/out/mbu-v6/`, bounded to `nq <= 160` to keep the cubic candidate index small. On the m7/n2/degree3 stock circuit (`small_ref.kmb`), the scan completed in 52.70 s and produced exactly the same 1,285 rewrites and static Toffoli count (10,707) as v5. The emitted KMB SHA is identical to v5 (`e9e839b386125d737566b8f2666f2184614f15d5cdf0bc74a5bad3f3278186b5`); five-wire reconstruction yielded no extra opportunities. This is a negative result, not an officially verified candidate.
- v6's 52.70 s versus v5's 13.13 s on the same small input makes this extension unattractive absent a new source of candidate relations. It is not configured for full size. The v5 full-size applicability scan remains the highest-value next experiment and must run on the lead host because the public-best KMB is not present in this 1 GB sandbox.
- Small verifier contract and task PDF were re-read. The PDF specifies restoring all syndrome and workspace registers and applying phase `(-1)^(c·bin(e(s)))`; the stock verifier enforces value, workspace, and phase correctness over sampled shots.

## Continuation update (2026-11-06, resumed session)

- Re-read the mission, briefing, lead notes, and this report. The newest lead notes still contain no v3/v5 full-public-best result; they only record the v1 full scan (804 s, zero rewrites). The public-best KMB is not present in this sandbox (largest local KMB is 1.09 MB; no 529 MB file), and the 1 GB sandbox restriction explicitly prohibits loading/building it. I did not attempt a full-size read.
- Reconfirmed the available reduced-instance evidence and the lead's peak-trace artifact. The trace confirms the high-value structural question is across passes: unextract is a distinct algorithm and incurs 37.7k more Toffolis than extract. The trace does not include enough symbolic state to safely rewrite the pass in this sandbox.
- No additional full-scale experiment can be run locally without violating the memory constraint. The exact outstanding experiment remains the v5 scan command in the `LEAD REQUEST` at the top. It should report elapsed time and `/home/user/work/out/mbu-v5-full/report.json`; if positive, the emitted KMB needs independent multi-salt official verification.
- The next local research branch, if the full scan is zero, is a small-instance extract/unextract algorithm comparison: construct a reduced decoder with the same public-best lineage, isolate the unextract section, and compare its Toffoli network against the inverse of extract while preserving measurement and phase behavior. The currently available `small_ref.kmb` is a different reduced circuit and cannot establish full-lineage applicability.

## Continuation update (2026-11-06, v5 symbolic horizon experiment)

- Tested whether a larger v5 affine-vector horizon exposes more exact relations on the valid m=9, n=4, degree=4 reduced reference decoder. Increasing `--words` from 128 to 512 found 962 rewrites versus 960, reducing static Toffolis from 21,938 to 20,976 (two additional Toffolis; Q remains 115). Scan time was 21.30 s; peak RSS was approximately 719 MB. Output: `/home/user/work/out/scan_m9n4d4_v5w512/dqi.kmb`; scanner report and full verifier JSONs are alongside it.
- Official verifier passed at salts `m9-w512-a` and `m9-w512-b`, each with 1,024 shots, zero value errors, and zero phase errors (`log2_delta=-32`). Static max T was 20,976; mean T was 20,960.03125 and 20,960.76953125. This is reduced-instance evidence only.
- As a cross-check, the same 512-word horizon on m=7, n=2, degree=3 found only 1,196 rewrites / 11,992→10,796 static Toffolis, below the established v5 result of 1,285 rewrites / 10,707. Larger horizons are therefore not uniformly better; the two extra m9 Toffolis are marginal and do not justify pushing the local horizon further under the 1 GB cap.
- The large public-best v5 scan remains the key experiment; it already requests `--words 512` on the lead's 15 GB host. No full circuit was read or loaded locally. If that result is zero, source-level work on the public-best lineage remains blocked by the missing source and full-size binary; reduced reference decoders cannot establish that unextract rewrite opportunity.

## Continuation update (2026-11-06, m9/n4 cross-instance experiment)

- Attempted an m=9, n=4, degree=3 reference build; it was rejected by the reference builder because degree 3 supports at most 7 MBUC registers. This is a parameter constraint, not a scanner failure.
- Built the valid m=9, n=4, degree=4 reference decoder (115 qubits, 21,938 static Toffolis) and ran the certified v5 scanner with 36 input wires and 128 words. It found 960 rewrites and emitted 20,978 static Toffolis (−960, 4.38%); scan time 21.02 s. Output: `/home/user/work/out/scan_m9n4d4/dqi.kmb`, report `/home/user/work/out/scan_m9n4d4/report.json`.
- Official reduced-instance verification passed at salt `m9-v5a` (1,024 shots, zero value/phase errors, mean T 20,961.15625, max 20,978; confidence setting log2_delta=-32). A second salt `m9-v5b` was run; see its verifier JSON. These are reduced-instance correctness results only and do not establish applicability or gain on public-best.
- This confirms the rewrite method is not peculiar to the m7/n2/degree3 example, but the full public-best v5 scan remains the gating experiment. We still cannot run it safely in this sandbox because the 529 MB input is absent and the mission explicitly forbids loading it here. The exact lead request remains at the top of this report.


## Continuation update (2026-11-06, v6 on m9/n4/d4)

- Ran the bounded v6 five-wire affine reconstruction scan on the 2.08 MB reduced m9/n4/degree4 reference decoder (`Q=115`, input static `T=21,938`, 36 input wires, 128 words). It completed in 217.04 s with peak RSS about 511 MB. It found the same 960 rewrites and static `T=20,978` as v5; emitted KMB is byte-identical to v5 (SHA-256 `b2b897d46f407bed933a57e741d5e4a6a5c61316a802def18aa654e547ea5333`). Thus five-wire reconstruction adds no opportunities on this larger reduced circuit either.
- Official reduced-instance verification of the v6 output passed at salt `m9-v6`, 1,024 shots, zero value and phase errors, `Q=115`, max `T=20,978`, mean `T=20,961.78515625`, `log2_delta=-32`. JSON: `/home/user/work/out/scan_m9n4d4_v6/verify-v6.json`. Since the emitted bytes equal the v5 output, earlier independent v5 salt results remain applicable; the additional salt directly checked the v6 file.
- Scanner report: `/home/user/work/out/scan_m9n4d4_v6/report.json`; reduced circuit: `/home/user/work/out/scan_m9n4d4_v6/dqi.kmb`. This remains a reduced-instance method validation, not an official full-task improvement.
- Updated assessment: v6 is not promising on either tested instance (m7 and m9), due to substantially longer scan time and zero additional savings. No further parity-width extension is justified without evidence of a new candidate-relation source. The highest-value unresolved experiment remains v5 on the public-best KMB on the lead host; its exact command is in the `LEAD REQUEST` at the top. No full-size KMB was loaded or built here.

## Continuation update (2026-11-06, m11/n6 cross-instance and horizon)

- Built a third reduced reference decoder with `dqi_reference_circuit.py --m 11 --n 6 --degree 5`: input `ref_m11n6d5.kmb`, Q=160, static T=42,863. The v5 exact affine scanner (`--num-inputs 55 --words 128 --emit`) completed in 58.00 s and found 1,354 rewrites, reducing static T to 41,509 (−3.16%); Q stayed 160. Output `/home/user/work/out/scan_m11n6d5_run1/dqi.kmb`, report and rewrites in the same directory.
- Official reduced-instance verification passed at salts `m11-v5-a` and `m11-v5-b` (1,024 shots each, log2_delta −32, zero value and phase errors). Mean T was 41,494.49 / 41,494.04 and max T 41,509. JSONs: `verify-a.json`, `verify-b.json`. This is cross-instance method validation only, not evidence for the public-best circuit.
- Tested a longer 256-word horizon on the same input. It found the same 1,354 rewrites and static T=41,509 in 57.10 s (ops 341,727→341,725); there is no extra Toffoli gain. This alternate emission passed the official verifier at salt `m11-w256-check` (1,024 shots, zero value/phase errors); JSON is `/home/user/work/out/scan_m11n6d5_w256/verify.json`. Thus larger horizons have no benefit on this instance at 256; 512 was not attempted because the 1 GB sandbox memory is the limiting resource.
- Public-best full scan is still outstanding and must run on the lead host. Exact requested command remains: `PYTHONPATH=/home/user/work/out/mbu-v5 python /home/user/work/out/mbu-v5/exact_mbu.py --input <public_best_dqi.kmb> --out /home/user/work/out/mbu-v5-full --num-inputs 840 --words 512 --emit`. Record runtime and `report.json`; if rewrites occur, verify emitted file at multiple salts and report Q, static T, mean/max T. Do not load the 529 MB file in this sandbox.
- Public-best rebuild command from the supplied source lineage, if the lead needs it, is `python /home/user/work/bundle/dqi_release_source/datasets/qcc-dqi-nonempty-projective-lean-source-v3/rebuild_native.py --out <output-dir>` on the lead host; however, notes establish that this lineage does not reproduce the public best, so it is not a substitute for the requested scan.

## Current assessment

The exact affine MBU rewrite is repeatedly useful on reduced reference circuits (m7, m9, and now m11) and passed reduced official checks at multiple salts. Five-wire expansion saturated; horizon gains plateaued by 384 words on m11. The public-best v1 scan found zero, while v3/v5 public-best applicability is still unreported. The most promising remaining action is therefore the lead-host v5 scan on the actual public-best file, followed by cross-section product reuse or direct unextract analysis only if there is a positive relation or source artifact to target. No full-task cost improvement is established; no candidate is ready.

## Continuation update (2026-11-06, m11 horizon 384/512)

- Extended the v5 exact affine scanner horizon on the reduced `m=11,n=6,degree=5` reference circuit (`Q=160`, input static `T=42,863`). At 384 words it found 1,357 rewrites and emitted static `T=41,506` (`Q=160`, 341,730 ops; 56.90 s). The 512-word scan found the same 1,357 rewrites and static `T=41,506` (57.29 s). Thus both horizons add 3 Toffolis saved relative to the 128/256-word result (`T=41,509`), while 512 adds no gain beyond 384.
- Official reduced-instance verification of the 512-word output passed at salts `m11-w512-a` and `m11-w512-b`, 1,024 shots each, `log2_delta=-32`, with zero value errors and zero phase errors. Max T was 41,506; mean T was 41,488.84 and 41,490.05; `Q=160`. JSONs: `/home/user/work/out/scan_m11n6d5_w512/verify-a.json` and `verify-b.json`. Output and scanner report are in `/home/user/work/out/scan_m11n6d5_w512/`.
- The 384-word output also passed at salts `m11-w384-a/b`; max T 41,506 and mean T 41,490.64 / 41,489.06. The 512-word artifact is retained as the horizon-best result. These are reduced-instance checks only; no full-task improvement is established.
- Horizon conclusion across m7, m9, and m11: larger horizons can reveal a few additional certified relations on some instances (m9: +2 at 512; m11: +3 at 384), but gains plateau by 384–512; there is no evidence to justify a larger local scan under the memory cap. Five-wire expansion remains negative.

## Current status (resumed)

- No pending local scan or verifier job remains. The full v5 scan on the actual public-best 529 MB KMB remains impossible in this 1 GB sandbox and is still requested from the lead at the top of this report. Exact requested command remains: `PYTHONPATH=/home/user/work/out/mbu-v5 python /home/user/work/out/mbu-v5/exact_mbu.py --input <public_best_dqi.kmb> --out /home/user/work/out/mbu-v5-full --num-inputs 840 --words 512 --emit`.
- Next best local research direction is scanner support for relations surviving measurement boundaries via explicit classical-outcome-conditioned affine facts; the current scanner resets its symbolic state at HMR and this may hide reuse. This requires a separate correctness-preserving design and targeted adversarial checks before use. The full public-best scan remains higher value because it directly resolves applicability of the existing verified small-instance rewrite method.

## Continuation update (2026-11-06, corrected input widths and larger horizons)

- Audited scanner `--num-inputs` against the official DQI verifier contract: arbitrary quantum input is the `n` syndrome registers of `degree` bits each, so the correct widths are `n × degree` (m7=6, m9=16, m11=30). Older reduced-instance scans used `m × degree` for m9/m11 (36/55), conservatively treating extra workspace as arbitrary and missing valid relations. Their verifier passes remain valid, but the savings were not optimal. A preliminary m7 scan with 21 inputs likewise undercounted savings; it is retained at `/home/user/work/out/scan_m7_v5w1024/` as a documented parameter-mismatch result, not a candidate.
- Re-ran m7/n2/degree3 at 1,024 words with 6 inputs: 1,289 rewrites, `T=11,992→10,703`, `Q=87`, 13.56 s. Official verification passed at salts `m7-correct-w1024-a/b`, 4,096 shots each, zero value/phase errors; max T 10,703 and mean T 10,691.42822 / 10,691.61548. JSONs and KMB are under `/home/user/work/out/scan_m7_v5w1024_correctinputs/`.
- Re-ran m9/n4/degree4 at 1,024 words with 16 inputs: 1,084 rewrites, `T=21,938→20,854`, `Q=115`, 21.40 s. Official verification passed at salts `m9-correct-w1024-a/b`, 1,024 shots each, zero value/phase errors; max T 20,854 and mean T 20,837.89453 / 20,837.86719. Artifacts are under `/home/user/work/out/scan_m9_v5w1024_correctinputs/`.
- Re-ran m11/n6/degree5 at 1,024 words with 30 inputs: 1,583 rewrites, `T=42,863→41,280`, `Q=160`, 57.22 s. Official verification passed at salts `m11-correct-w1024-a/b`, 1,024 shots each, zero value/phase errors; max T 41,280 and mean T 41,264.45703 / 41,264.54688. Artifacts are under `/home/user/work/out/scan_m11_v5w1024_correctinputs/`.
- A 2,048-word m9 scan with the corrected 16-input width failed Numba array allocation with `MemoryError` before emission. Do not use that horizon on this sandbox.
- These results are reduced-instance validation and do not establish an overall-task gain. No full-size experiment became available: `/home/user/work/bundle/LEAD_NOTES.md` is still timestamped 17:10 UTC and reports only the v1 public-best scan (0 rewrites). The 529 MB public-best circuit is absent locally, and the mission forbids loading the 886 MB sample submission in this sandbox. The exact v5 full-size command remains the `LEAD REQUEST` at the top of this report.

## Continuation update (2026-11-06, v6 on m11/n6/d5)

- Completed the previously unmeasured five-wire affine reconstruction scan on the largest reduced instance: `/home/user/work/out/ref_m11n6d5.kmb` (`Q=160`, static `T=42,863`, 55 input wires), using v6 and 128 words. Runtime was 1,349.01 s; peak RSS observed during execution was about 550 MB. It found 1,354 rewrites and emitted `Q=160`, static `T=41,509`, saving 1,354 Toffolis. Report: `/home/user/work/out/scan_m11n6d5_v6/report.json`.
- The output SHA-256 (`b6efa6ffc4c59307e9cce2475ac7eb75b263fd29059fba62dad546aaced619d7`) is byte-identical to the already multi-salt verified v5 128-word output at `/home/user/work/out/scan_m11n6d5_run1/dqi.kmb`; no redundant verifier run was needed. This confirms five-wire search adds zero rewrites on m11 too, while taking 22.5 minutes versus 58 seconds for v5.
- Negative conclusion: five-wire parity expansion is exhausted across m7, m9, and m11; its runtime is disproportionate and it should not be applied to the full circuit. The best local opportunity remains the v5 four-wire scanner on the actual public-best file, still requiring the lead host. The 886 MB `sample_submission/dqi.kmb` is also a full-size artifact and was not opened or loaded.

## Continuation update (2026-11-06, HMR-boundary and source-variant follow-up)

- Re-read the DQI mission, briefing, latest lead notes, and report. No v3/v5 public-best scan result has been added to the lead notes; the only full public-best measurement remains v1 = 0 rewrites. The public-best circuit is still absent locally, and the 529 MB full-size file must not be opened on this 1 GB sandbox.
- Inspected the v5 exact scanner's HMR and epoch logic. On HMR, it resets the quantum target and invalidates the corresponding classical known-bit fact; at affine-capacity/branch epoch boundaries it preserves only certified constants and intentionally refreshes nonconstant quantum vectors. A cross-HMR relation would therefore require a symbolic model of measured classical outcomes plus downstream guards and phase debt, not merely retaining old affine vectors. Carrying those vectors across reset would be unsound, so no code change was made. This resolves the report's proposed “measurement-boundary affine facts” idea as requiring a larger semantic redesign; it is not a safe immediate next experiment.
- Inspected the bundled `exp/round7/root/decode_norm_deferred_flag_unsynthesis.py`, an alternate whole-decoder architecture that replaces ordinary unsynthesis with `consume_synthesis` plus `route_words`. It changes the algorithm rather than locally simplifying the public-best unextract network. The bundled rebuild is the already-known inferior lean-v3 lineage (the public best is syed v7 plus chain-cache savings), so a small build from this source cannot establish an improvement against b4bbf86d. No full build or circuit load was attempted.
- Negative result: cross-measurement affine carryover is not a local extension with the present proof model; the discovered decoder-level variant does not target the public-best lineage. The reduced-instance v5/v6 evidence remains valid and unchanged.
- Outstanding lead-host experiment, still the highest-value next step: `PYTHONPATH=/home/user/work/out/mbu-v5 python /home/user/work/out/mbu-v5/exact_mbu.py --input <public_best_dqi.kmb> --out /home/user/work/out/mbu-v5-full --num-inputs 840 --words 512 --emit`. Report runtime and `/home/user/work/out/mbu-v5-full/report.json`; if nonzero, independently run the full official verifier at multiple salts and provide static/mean/max T and Q.

## Continuation update (2026-11-06, m11 horizon 1,024)

- Continued the horizon sweep on the reduced `m=11,n=6,degree=5` reference circuit using v5 with 1,024 affine-vector words. Runtime 58.20 s; rewrites increased 1,357→1,358 and static Toffolis fell 41,506→41,505 (`Q=160`). Output: `/home/user/work/out/scan_m11n6d5_w1024/dqi.kmb`; scanner report is beside it. SHA-256: `f3cc8b1fc355849fc7861122d928f1f47b7197c8959089a48aa6488e456ad00b`.
- Official reduced-instance verification passed at salts `m11-w1024-a` and `m11-w1024-b` (1,024 shots each, `log2_delta=-32`, zero value and phase errors). Both report max T 41,505; means 41,490.27 / 41,488.24. JSONs: `/home/user/work/out/scan_m11n6d5_w1024/verify-a.json` and `verify-b.json`.
- Negative assessment: 1,024 words adds only one Toffoli over 512 words for comparable runtime, confirming diminishing returns. This remains reduced-instance evidence and does not establish a public-best improvement. The next useful action is still the outstanding lead-host v5 scan on the actual public-best circuit; the full-size binary is unavailable here and must not be opened under the sandbox memory constraint.
- Follow-up horizon 2,048 failed before scan execution: Numba could not allocate its arrays (`MemoryError`) under the sandbox limit. No output circuit was produced; this is a resource-limit negative result.

## Continuation update (2026-11-06, corrected-input m7 horizon 2,048)

- Re-read the mission, full briefing, current lead notes (18:15 UTC), and this report. The public-best v5 scan remains the lead-host request at the top. New notes record a verified 14-group normalization splice set (Q=892, static T=395,633, mean T=395,348.37); our next work must avoid those ranges and the block-testbed paths mentioned in notes are not mounted in this sandbox.
- Attempted the corrected-width m7/n2/degree3 v5 scan at 2,048 words (`--num-inputs 6`). It failed before analysis with Numba `MemoryError`; scanner v5 allocates two dense product-vector arrays with dimensions `(words*64, words)`, which are several GiB at this horizon. No output was emitted and no correctness claim follows.
- Next experiment: make a v7 scanner copy that separates requested affine-vector horizon from a conservative capped symbol capacity. Since hitting the cap triggers the existing safe epoch compaction (forgetting nonconstant facts), this can reduce memory without introducing new proof assumptions. Compare savings, peak memory, and verifier results against the corrected m7 1,024-word baseline; run the existing adversarial semantics suite against the new build before trusting any rewrite.

- Implemented `/home/user/work/out/mbu-v7/` as an isolated copy of v5 with `--capacity-words`, which caps the symbolic atom ID space and invokes existing safe epoch compaction at the cap. On m7 at requested horizon 2,048 / capacity 512, runtime was 13.38 s, no cap-triggered epochs occurred, and the emitted KMB SHA exactly matched corrected-input v5 at 1,024 words (`f829e073…`); savings stayed 1,289 (11,992→10,703). Thus v7 avoided the v5 dense-allocation failure but exposed no extra m7 relation.
- Next: run the 2,048/capacity-512 scan on m11/n6/degree5 (`--num-inputs 30`) to test the largest reduced circuit; if it produces a distinct output, verify with multiple salts. Then run the v7 adversarial suite, including forced hash collisions, before concluding.

- The m11 v7 2,048-word / capacity-512 scan completed in 55.59 s with one cap-triggered epoch, 1,582 rewrites, and static T 42,863→41,281 (`Q=160`). Peak RSS was about 725 MB. This is one Toffoli worse than corrected-input v5 at 1,024 words (1,583 savings), so the cap was slightly restrictive. The emitted output passed the official reduced DQI verifier twice (m=11,n=6,degree=5, r=13; 1,024 shots, log2_delta=-32, zero value/phase errors) at salts `m11-v7-cap512-a/b`; means 41,266.49 / 41,262.54 and max T=41,281. The v7 adversarial suite also passed all 12 generated cases, including six forced all-hash-collision cases, across 32 input combinations × 32 measurement samples × 3 seeds per case.
- Follow-up: try capacity 576 on m11. This should remain below the 1 GB sandbox budget while checking whether the single compaction can be removed and whether the requested 2,048 horizon then reveals any new rewrite. Retain it only as a diagnostic unless it beats the 1,024-word baseline.


## Continuation update (2026-11-06, v7 capped-horizon scans)

- Re-read the full mission, briefing, lead notes through 18:15 UTC, and report. The current full-v5 lead request remains at the top; a second request asks for the g15 unextract excerpt and pristine normalization splice manifest because the named block-testbed directory is not present locally.
- v5 m7/n2/degree3 at 2,048 words (`num_inputs=6`) failed Numba allocation before analysis; this is recorded under `/home/user/work/out/scan_m7_v5w2048_correctinputs/scan.log`.
- Implemented an isolated v7 scanner copy at `/home/user/work/out/mbu-v7/` with an optional `--capacity-words` cap. The cap controls state-vector width and symbol limit together; when reached, the same conservative reset used by v5 compacts to constants/fresh per-wire variables. This can lose matches but cannot create an uncertified relation.
- m7 at 2,048/capacity-512 ran in 13.38 s, had no compaction and produced exactly the corrected v5 1,024 output SHA `f829e073…`, saving 1,289 (11,992→10,703). No horizon gain.
- m11 at 2,048/capacity-512 ran in 55.59 s, peaked around 725 MB RSS, hit one compaction, and saved 1,582 (42,863→41,281). Official reduced verification passed at two salts with zero value/phase errors, means 41,266.49/41,262.54, max 41,281.
- m11 at 2,048/capacity-576 ran in 56.22 s, peaked around 795 MB RSS, had no compaction and produced SHA `c4263d59…`, identical to the already verified corrected v5 1,024 output (1,583 savings). No further rewrite appeared at the larger requested horizon.
- The v7 adversarial differential suite passed 12 cases, each across all 32 quantum/classical input assignments, 32 measurement repetitions, and three seeds; six cases forced all 64-bit hash signatures to collide.
- v7 improves scanner memory scaling but establishes no DQI public-best improvement. No candidate is ready. The next Toffoli opportunity requires the requested disjoint unextract scalar-return range from the lead.
- Additional bounded check planned before handoff: m9/n4/degree4 at 2,048/capacity-512 (`num_inputs=16`) to see whether the memory-safe horizon pattern generalizes beyond m7/m11; compare the output hash and Toffoli count against the corrected-input v5 1,024-word result.

- m9 at 2,048/capacity-512 finished in 20.82 s with no compaction and emitted SHA `27dac041…`, exactly matching corrected v5 at 1,024 words (1,084 savings). Its earlier two-salt official verifier results therefore apply by byte identity. The capped 2,048 horizon yielded no additional Toffolis on any of the three tested reduced instances.

## Lead-host follow-up (2026-11-06, full scan status)

- Latest notes report the original v5 full-public-best run is active since 16:40 with about 0.9 GB RSS and 96% CPU, but no output after about 1h50. Inspection of v5 confirms a high-cost miss path: for CCX targets not matched with one or two source wires, it enumerates three-wire then four-wire parity candidates. The four-wire path builds an O(Q²) pair table and scans O(Q²) pairs, where Q=892 on the full circuit. Actual cost depends on how many targets reach that path, but this is the likely super-linear bottleneck.
- Requested a parallel v8 `--max-parity 3 --words 512` run, retaining the full vector horizon while skipping four-wire reconstruction; on reduced m11 this was 2.2× faster and byte-identical to verified parity 4. The original 512-word v5 run remains intact.
- Latest notes also confirm the exact g15 edited normalization interval `[1,110,485,1,119,047)` relative to unextract, within the group-15 interval `[1,106,770,1,157,106)`. The pending excerpt request now excludes this interval from any proposed splice.


## Continuation update (2026-11-06, v8 lower-cost search mode)

- Latest lead notes report the full v5 512-word scan is still CPU-bound on the 15 GB host (about 0.9 GB RSS, no output after ~1h50). The expensive path in the current v5 scanner is the 3/4-wire reconstruction search after simple matches fail; its four-wire stage rebuilds and searches pair hashes over up to 892 qubits.
- Added `--max-parity {2,3,4}` in isolated `/home/user/work/out/mbu-v8/`; mode 3 skips only four-wire search while retaining exact one-, two-, and three-wire rewrites. The modified scanner passed the 12-case differential suite with six forced all-hash collisions.
- Reduced m11 at horizon 1,024/capacity 576: parity 3 ran in 25.34 s vs parity 4 in 56.22 s, both saved 1,583 and emitted the identical SHA `c4263d59…`, already verified by the official reduced verifier at two salts. No new task gain, but v8 is a promising cheaper full scan diagnostic.
- Updated the lead request at the top to run v8 parity 3 (`--words 512`) alongside the existing v5 full scan if CPU capacity allows. This keeps the full requested horizon and removes only the most expensive search width.
- Next local search experiment: further bound the expensive three-wire pair enumeration to a caller-selected pair range, while retaining one/two-wire matching over all wires and allowing the third source wire from the full set. On the full circuit, using the 52 work qubits for the pair anchors (`840:892`) reduces the quadratic pair loop by about 294×; the scan remains exact for emitted rewrites but may miss cases whose every valid triple uses fewer than two work wires. I will compare this restriction on m11 before recommending it.
