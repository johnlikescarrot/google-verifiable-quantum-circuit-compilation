# Mission luna-dqiwidth: lower the DQI work-wire peak at controlled T cost

No candidate is ready. The Sol-C masked-pair rewrite is an exact local convert/unconvert component (+478 mean T) with smoke coverage, but it leaves the whole-circuit peak at Q=892. The prior `luna-dflam` and `luna-adapt` sections below remain history and have not been edited.

## 2026-11-08 05:26 UTC — mission resumed; prior width artifacts audited

- Read `prompt_dqiwidth.md` in full and the newest 05:26 UTC entry in `LEAD_TO_AGENT.md`. There was no `# Mission luna-dqiwidth` section, so this section is new. The previous width report's next item was to port a public 877Q narrowing identity; its noted `out/lead_results/public_877q_narrow/` package and `out/profiles/` artifacts are absent in this checkout, and a filename search under `/workspaces/dfthc_work/lead2` found no replacement package. I will continue the independent peak-burst work from the available base/section streams while retaining that item as pending.
- Confirmed the read-only base KMB SHA-256 is `cd71c4822aa090ad859a826acd0d289e699f631d4c55f6337036cccce90fa671`; the supplied seven-section offsets match `/workspaces/dfthc_work/lead2/dqi_cd71/dqi_sections_cd71/section_lines.txt`. Converted it with `kickmix.Circuit.from_file(...).to_file(...)` to `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/cd71c482.kmx` (788 MiB). No official source or verifier was changed.
- Reviewed the staged Sol-C result at `bundle/dqi_width/solc_maskwidth/`: 478 masked-pair rewrites, +478 mean T at exits, a local Kraus certificate, and a 2,048-shot smoke PASS. Its whole-rewrite KMX has 58,338,818 lines versus 60,858,577 for the current base serialization, so its KMB and global liveness totals are not treated as current-base artifacts. The prompt records that this local rewrite leaves global Q=892; any current-base profile or output must be regenerated.
- Disk is 96% used on `/` with about 4.0 GiB free and 869 GiB free on `/mnt/storage/vqcc_scratch`; the new 788 MiB KMX was written only to scratch. An initial timing wrapper call failed because `/usr/bin/time` is unavailable; the direct conversion succeeded. Conversion wall time was not captured. No official verifier was run and no candidate was built.

### Gate status and next step

1. Sol-C local exactness/smoke evidence: **reviewed, not independently re-proved**; global Q gate: **not passed**.
2. Full all-section width-1 schedule and controlled T price: **open**.
3. Continue the earlier peak-burst next step by checking which exact masked-pair scaffold (if any) occurs in each non-convert section, then reconstruct a post-rewrite union-liveness profile and prioritize candidate intervals for exact spill/recompute certificates. Keep the unavailable public 877Q identity as a separate carry-forward item; do not infer its contents from the old report.

### Resource log

- 2026-11-08 05:26 UTC: local reads, directory/hash checks, and JSON review only; then one KMB-to-KMX conversion to `/mnt/storage/vqcc_scratch` (788 MiB output; elapsed/RSS not measured). No GPU or Colab usage. The failed `/usr/bin/time` wrapper did not launch conversion or consume compute beyond the shell error.

## 2026-11-08 05:45 UTC — Sol-C exact component ports; scaffold is confined to convert/unconvert

- Ran the staged C++ masked-pair scanner over the current base KMX (60,858,577 lines). It found the same ordered 478 `(F,a,b,u,v)` tuples as Sol-C: 310 in convert and 168 in unconvert; none in extract, synthesis, scan, unsynthesis, or unextract. This is a search for Sol-C's specific seven-gate scaffold, not a proof that other rewrite families are absent.
- Built `out/dqiwidth/audit_current_mask_portability.py` and saved its result at `out/dqiwidth/current_mask_portability.json`. The 40 pair groups have the same sizes and tuple order as Sol-C. Every current-base middle region has the same SHA-256 as its corresponding Sol-C proof input (40/40), all 40 Sol-C group certificates are marked exact-pass, and all 478 current HMR results feed exactly one corresponding conditional CZ before overwrite. Therefore the local exact proof transfers to these regions on the current base, including the measurement branches.
- The staged full rewrite file is not a current-base candidate. The local proof applies because the exact entry patterns, intervening regions, and measurement-phase uses match, but full output must be regenerated from the current KMB. No full rewrite was emitted because it would still leave the other section peaks and would not satisfy the global-width gate.
- Cost screen: the mask component adds 478 mean T. If a complete schedule also reduced the peak from 892 to 880, the score ratio using the prompt's T=394,416 is `(394416+478)/394416 * (880/892)^2 = 0.974455`, a 2.555% DQI reduction. This price is acceptable in isolation but is not a score claim because the 12-wire cross-section schedule has not been constructed.
- Current-base section offsets were independently rechecked in its KMX: extract 2,698,119–7,849,961; synthesis 7,849,962–13,265,357; convert 13,265,358–18,957,084; scan 18,957,085–42,511,024; unconvert 42,511,025–47,756,103; unsynthesis 47,756,104–53,454,939; unextract 53,454,940–60,858,577. These match the lead's `section_lines.txt`; nested `uninitial` and `restore_masks` tags lie in the terminal range.
- The current base has 892 qubits, 101,418 classical bits, 60,804,432 instructions, and 394,698 static Toffoli-like operations. Saved the full operator count at `out/dqiwidth/current_base_counts.json`. This differs materially from the staged Sol-C rewrite (58,284,673 instructions / 396,030 static Toffoli-like operations), confirming that its full KMB/liveness output is from another circuit image even though the 478 local proof regions match exactly.

### Updated gate status and next step

1. Local Sol-C mask proof on current-base sites: **PASS for 478 pairs / 40 exact regions**.
2. Current-base all-section union-liveness intervals and a complete width-k schedule: **OPEN**. Do not reuse the staged liveness totals as current-base data.
3. Recompute exact current-base peak runs and dormant-wire lifetimes; merge runs with gaps up to 128 operations as recorded in the previous width report; then build and price a full cross-section spill/recompute schedule. Keep the local mask rewrite as a re-applicable pass for convert/unconvert.
4. The public 877Q narrowing package remains absent from this checkout; retain that carry-forward for the lead if it is restored. No candidate, official two-salt verifier run, or candidate-ready score exists.

### Additional resource log

- 2026-11-08 05:30–05:45 UTC: one CPU-only C++ stream scan of the 788 MiB current KMX; pair-region byte hashing and HMR/phase-use audit; SHA-256/line-count audit of current base and staged rewrite; and one KMB-to-KMX conversion of the staged rewrite (792,792,076-byte KMX, stored in scratch). Exact wall time and peak RSS were not captured. No GPU, Colab, verifier, or candidate output was used.
- 2026-11-08 05:45–05:50 UTC: loaded the current base to read qubit/bit/operator statistics and ran a single-pass C++ opcode count over its 60,858,577-line KMX. This count includes 54,582,933 CX, 1,591,787 SWAP, 381,258 CCX, 79,031 HMR, and 2,810,194 BIT_INVERT operations. The first `rg | sort` attempt produced no usable summary and was replaced by the single-pass counter. `/usr/bin/time` is absent, so exact elapsed/RSS were not captured. Disk at the last check: `/` 3.8 GiB free (96% used); scratch 868 GiB free. No full liveness pass or official verifier ran.

## 2026-11-08 06:16 UTC — current-base work occupancy and 128-line burst merge

- Added `out/dqiwidth/profile_current.py` and ran it over all 60,858,577 lines of the current KMX. It models q0–q839 as independent interface inputs, q840–q891 as zero work wires, HMR outcomes as independent classical variables, conditional gates including the explicit condition stack, and nonlinear products as opaque atoms. At section boundaries it rebases expressions while preserving constants and exact equality/complement relations. This is a conservative symbolic *state occupancy* profile; it is not the full backward union-liveness profile because it does not count future outputs that are not currently stored in a work qubit.
- The corrected width measure is fixed interface `840` plus nonzero work wires. The earlier pass counted nonzero syndrome wires too and was discarded. Current profile: extract `52` work / Q892, 155,145 peak lines, 99 runs; synthesis `52` / Q892, 1,341 lines, 1 run; convert `52` / Q892, 2,810,225 lines, 159 runs; scan `40` / Q880, 23,553,940 lines, 1 run; unconvert `52` / Q892, 2,436,929 lines, 315 runs; unsynthesis `52` / Q892, 114,977 lines, 103 runs; unextract `52` / Q892, 396,281 lines, 620 runs. Profile: `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/current_symbolic_profile.json` (3.5 MiB).
- The extract, synthesis, convert, and unconvert run counts match the earlier Sol-A report. Unsynthesis and unextract differ (103 vs 100, and 620 vs 386), and scan's state-occupancy maximum is 40 work wires vs the older 51-wire live-demand figure. This discrepancy is a negative for treating occupancy as a replacement for backward liveness; the two measures remain distinct. The current source still confirms 52 work wires at peaks in all six other sections.
- Added `out/dqiwidth/summarize_peak_bursts.py` and `out/dqiwidth/peak_burst_merge_128.json`. Merging work-peak runs separated by at most 128 KMX lines yields extract `99→21` groups, synthesis `1→1`, convert `159→70`, unconvert `315→92`, unsynthesis `103→37`, and unextract `620→151`. All 372 groups outside scan have at least one common dormant work wire across their peak runs with no intervening use. In 368/372 groups, at least 12 such wires are available; the four tight groups are two extract and two unextract groups, each with only 3–4 common dormant candidates. The minimum counts by section are extract 3, synthesis 27, convert 14, unconvert 16, unsynthesis 16, and unextract 3.
- These common-dormant counts identify candidate wires only. No exact start/end recomputation identities or all-group spill schedule have been established, and no added-T price is claimed. The exact Sol-C local component covers convert/unconvert; other-section live values still set Q892, so the mission's global width gate remains open.
- The profile took about 150 seconds of one-core local CPU per pass (two passes, including the discarded total-nonzero metric); exact peak RSS was not captured. Summary/merge work was negligible. No GPU, Colab, candidate, or official verifier was used. `/` had 2.7 GiB free (97% used) at the end; derived KMX/profile data remain on scratch.

### Updated next step

The 128-line peak grouping is complete. The next boundary-state and recomputation screens are recorded below. The conservative occupancy profile remains a guide; backward operand-liveness and phase constraints still need confirmation before accepting a group. The required proof and price gate remains a 12-wire reduction across all six non-scan sections.

## 2026-11-08 06:50 UTC — affine and restricted product spill screens negative; 877Q source restored

- Replayed the current KMX with exact affine/XOR spans over all current q-wire and classical-bit functions plus constant one at 40 edge snapshots covering 20 selected merged peak groups. None of the 20 groups has a candidate work wire reconstructible at both edges from those sources while remaining unchanged through the group. Artifact: `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/affine_qbit_spill_checks.json`.
- Extended the pass to selected opaque q-wire products: it admits only product atoms already present in a candidate target expression whose two nonconstant factors exactly match noncandidate live q-wire values at that edge. None of the same 20 groups had any candidate reconstructible at both edges; no CCX spill price is established. This screen does not enumerate arbitrary new products or use distributivity/ANF identities. It also omits parity controls, classical-controlled products, higher-degree recomputation, and identities hidden by section-edge rebasing. It is not an impossibility result. Artifact: `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/direct_quadratic_spill_checks.json`; replay code is `out/dqiwidth/profile_current.py`.
- The earlier Sol-A report's 15/20 direct quadratic endpoint certificates were for base SHA `e8b717...a1290`, with unavailable proof files; that is not the current `cd71c482` base. Those older identities have not been transferred.
- Re-read the newest 06:05 UTC lead note. It restores `bundle/dqi_width/public_877q_narrow/` and asks for the jet and outer-fold narrowing sources to be checked against current-base peak runs. The package documents conditional local prices: jet reverse `396→418 T` with 12 fewer private wires (`+22 T`); outer division `324→334 T` with 12 fewer private wires (`+10 T`); and reverse 24-bit inverse `209→224 T` with 6 fewer private wires (`+15 T`). At the prompt's 887 mean-T per wire, those are respectively 1.83, 0.83, and 2.50 T per wire for one local invocation. These are package-local prices only; no exact invocation was matched to cd71 yet.
- A current-KMX HMR/SWAP event audit found no HMR inside any of the 99 extract peak runs or the one synthesis peak run. The longest extract peak is lines 2,945,835–3,075,010 (129,176 lines); the sole synthesis peak is 7,946,376–7,947,716 (1,341 lines). The longest unextract peak (60,165,823–60,295,256; 129,434 lines) also contains no HMR and ends immediately before a 48-HMR block. Smaller current runs do contain HMR and swap patterns, including a 24-bit HMR followed by swaps into work wires at lines 60,330,190 onward, but those events do not cover the longest unextract peak. This rules out a direct reuse of the public measurement/reclamation identity at those sampled peak windows; it does not rule out rebuilding the larger kernels around it.
- The 06:16 occupancy profile's distinct peak-run counts remain 99/1/159/315/103/620 for extract/synthesis/convert/unconvert/unsynthesis/unextract. The affine/quadratic checks cover only 20 groups, so the all-group spill schedule and the backward union-liveness reconciliation remain open. No width candidate was emitted and no official verifier was run.

### Updated gate status and next step

1. Current-base exact affine and direct q-wire quadratic spills in the 20 selected groups: **NOT FOUND**; the wider recomputation families remain open.
2. Public 877Q jet and outer-fold component port to cd71c482: **NOT ESTABLISHED**. The source contains useful per-invocation prices, but the widest current extract, synthesis, and unextract windows do not contain the measurement/reclamation points that define the public identity.
3. Next map the public jet and outer-fold gates to exact current-base entry/exit windows and identify any matching invocation counts. If a full-kernel port cannot be justified from the current KMX, keep it as a non-port rather than applying the package's global Q/T result. Reconcile occupancy with backward operand-liveness before selecting a complete 12-wire schedule.

### Resource log

- 2026-11-08 06:46–06:50 UTC: one local Python symbolic replay over 60,858,577 KMX lines, including 40 affine and direct-quadratic edge screens; measured elapsed wall time 240.22 seconds. Peak RSS was not captured. Derived JSONs (about 107 KiB for the new quadratic screen) remain on scratch. No GPU, Colab, candidate, or verifier was used. At 06:50 UTC, `/` had 2.1 GiB free and scratch had 868 GiB free.
- 2026-11-08 06:50 UTC: read the restored public 877Q source and scanned the current KMX HMR/SWAP event stream with `rg`; the query returned 1,670,818 events. No circuit file was modified. No official verifier was run.

## 2026-11-08 07:01 UTC — public HMR/swap motif located, but it does not cover the current section maxima

- Added `out/dqiwidth/audit_public877_peak_matches.py` and its output `out/dqiwidth/public877_peak_audit.json`. It finds 128 structural instances of 24 contiguous HMRs followed within 40 lines by swaps of those measured wires with q840–q891: 57 in extract, 33 in synthesis, 32 in unsynthesis, and 6 in unextract. This is a location audit only; the pattern does not prove the same field values or phase corrections as the public jet.
- None of the 99 extract peak runs or the single synthesis peak run contains an HMR. The extract signature at line 2,907,439 clears the current work occupancy from 24 to 0 by line 2,907,486, but occupancy reaches 52 again at line 2,914,399. This HMR/swap is already present before the long extract maxima, so its local reclamation alone does not lower the section maximum.
- Six unextract signatures begin inside smaller peak runs and each lower occupancy from 52 to 28 after its 24 swaps. Their peak-run indices are 556, 567, 578, 589, 600, and 611. The longest unextract peak (129,434 lines) remains outside those handoffs and ends before the 48-HMR block at 60,295,257. Synthesis has 33 analogous structural signatures, but none is inside its 1,341-line global peak run. This does not locate the public outer-division identity exactly.
- For one package-local invocation, the price screens remain: jet reverse `+22 T` for 12 private wires, outer division `+10 T` for 12 wires, and reverse 24-bit inverse `+15 T` for 6 wires, compared with `887 T/wire`. Current-base multiplicities and exact semantic matches are still unknown; no whole-circuit delta is claimed.
- The current section maxima therefore remain Q892 in all six non-scan sections. No circuit or candidate file was changed and no official verifier was run.

### Updated next step

Use the 128 handoff locations as structural anchors. For each promising extract/unextract signature, map its surrounding exact arithmetic and deferred-phase gates to the public jet stages; for synthesis/unsynthesis, map the 12-bit measurement sequences around the sole maximum to the public outer division. Count only semantically matched current-base invocations for T pricing. A port that affects only the smaller handoff runs cannot pass the all-section width gate; keep the 52-wire long peaks as the target. Continue to reconcile the symbolic occupancy profile with full backward operand-liveness.

### Resource log

- 2026-11-08 06:50–07:01 UTC: read the restored package's jet/division kernels; processed the HMR/SWAP event stream (1,670,818 events) against all current peak runs; added a reusable audit script and JSON. `rg` scan plus postprocessing took about 3.4 seconds; peak RSS was not captured. No GPU, Colab, candidate, or verifier was used.

## 2026-11-08 07:06 UTC — current 24-bit handoffs quantified

- The corrected HMR/SWAP matcher finds 128 blocks with 24 contiguous measurements followed by swaps of all 24 measured data wires into work wires. Distribution: extract 57, synthesis 33, unsynthesis 32, unextract 6; none in convert or unconvert. The structural matcher does not establish that a block implements the public field-jet identity.
- All 57 extract and 33 synthesis handoffs occur outside their section's maximum-occupancy runs. An extract handoff at lines 2,907,439–2,907,486 reduces modeled work occupancy 24→0; the later 52-wire occupancy starts at line 2,914,399. In unextract, six handoffs intersect smaller peak runs; each lowers occupancy 52→28 after the swaps, while the longest run remains 129,434 lines and is unaffected.
- These results identify reuse behavior already present in cd71 but do not demonstrate additional width savings from the public jet. The exact gate-level source mapping and current invocation count remain open; price only matched transformations, not structural lookalikes.
- Reproduction: `out/dqiwidth/audit_public877_peak_matches.py`; JSON: `out/dqiwidth/public877_peak_audit.json`. The revised direct-product screen metadata now states that it uses only opaque products already present in the candidate expression; it does not enumerate arbitrary new products or ANF identities.

### Updated next step

Map a representative extract handoff and an unextract handoff to the public `forward_canonical_new` / `jet_reverse_new` steps, including the conditional phase corrections and subsequent workspace uses. Separately trace the 12-bit HMR groups after the synthesis peak before attributing that interval to outer division. If the matching transformation is already present or does not touch the global maximum, close that local port and return to an all-peak exact liveness and schedule analysis.

## 2026-11-08 07:15 UTC — affine interface rebase preserves XOR relations; sampled result unchanged

- The earlier section-edge rebase retained only exact equality and complements. Changed it to Gaussian-rebase every q-wire and classical-bit interface function, preserving the full affine relation space across section boundaries. Replayed all 60,858,577 lines and the same 40 selected boundary snapshots.
- The six non-scan maxima, peak-run counts, and total peak-line counts are unchanged. All 20 sampled groups still have zero affine q/bit reconstructions and zero restricted direct-product reconstructions at both edges. Interface affine ranks after each section are 2,119, 3,033, 3,908, 3,895, 3,902, 3,605, and 3,521. Thus the sampled affine negatives no longer depend on the equality-only boundary reset; opaque nonlinear identities remain outside this rebase.
- Preserved the prior run and screen artifacts with `_equality_rebase` suffixes in `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/`. The current profile, affine screen, and restricted-product screen use the rank-preserving rebase. Reproduction remains `out/dqiwidth/profile_current.py`.
- Resource: local symbolic replay elapsed 236.84 seconds; peak RSS not captured. `/` had 3.5 GiB free and scratch 866 GiB free at 07:15 UTC. No GPU, Colab, candidate, or verifier was used.

### Updated next step

The affine boundary concern is resolved for the 20 selected groups. Continue mapping exact public jet and outer-division neighborhoods at the current peak sources. For any remaining spill search, extend the Boolean-function model beyond opaque products; do not treat the current restricted-product negative as a universal direct-quadratic lower bound.

## 2026-11-08 08:03 UTC — dormant CCX retimings proved locally; no shared width schedule

- Replayed the current 60,858,577-line `cd71c482` KMX with independent q0–q839 inputs, clean work wires, and fresh symbols for every HMR outcome. The checker preserves the exact affine interface space at section boundaries and carries each candidate's product and control functions as sentinels. Its input hash matches the current profile and prefilters.
- The first structural screen had 62 `CCX a b t; CX t d` windows with later `CX/HMR/CZ` cleanup signatures. Exact replay proved 51 local retimings: replace the birth pair by `CCX a b d`, then recompute `CCX a b t` immediately before its later use. Each costs +1 Toffoli-like gate and makes one work value unnecessary over its dormant interval. Eleven fail because the recomputed product/condition differs at the later use; one of those also has controls that are not restored.
- Widened the static screen to 436 windows allowing any next target use. Its all-outcome replay still proves exactly the same 51; the additional windows fail because the target is touched between the proposed endpoints, is not clean at birth, or the controls/product differ at reinsertion. A separate zero-extra-T screen to move an unused CCX birth found 50 windows; all 50 have intervening target touches and do not recreate the birth product at the later use.
- Against all 1,298 current peak runs, exact product retimings cover only 15/99 extract runs (at most 4 distinct targets in a run), 1/1 synthesis run (14), 11/159 convert runs (1), 1/315 unconvert runs (1), and 13/620 unextract runs (at most 4); they cover 0/1 scan and 0/103 unsynthesis runs. These are local opportunities only. No global register allocation or KMB rewrite was built, and no full-section or global Q reduction is established.
- Artifacts: `out/dqiwidth/audit_dormant_ccx_retimings.py` and `dormant_ccx_retiming_proofs.json` (exact 51); `find_anyuse_dormant_products.py`, `dormant_ccx_anyuse_candidates.json`, `audit_dormant_ccx_anyuse.py`, and `dormant_ccx_anyuse_proofs.json` (436-window generalization); `find_dormant_ccx_move_candidates.py`, `dormant_ccx_move_candidates.json`, `audit_dormant_ccx_moves.py`, and `dormant_ccx_move_proofs.json` (50-window move-only negative).
- Resources: three sequential symbolic replays, each about 2.4–2.7 minutes wall time over the full KMX (roughly 7.5 minutes total CPU wall); peak RSS was not captured. Requested-line C++ screens covered 27,589 lines. At 08:02 UTC `/` had 2.9 GiB free and scratch 866 GiB free. No GPU, Colab, candidate folder, official verifier, verifier/reference files, or submission build were used or changed.

### Updated next step

Return to the public-877Q carry-forward: map one current extract and one unextract HMR/SWAP handoff to the public jet/outer-fold operations, including their condition and phase semantics. The structural handoff audit shows the extract handoffs miss the maximum peak; the six matching unextract handoffs are short intervals. If no exact width identity remains, resume spill search beyond the current dormant CCX family and the already-screened affine/restricted-product family.

## 2026-11-08 08:15 UTC — public jet handoff matches locally, but misses the section maxima

- Mapped the extract HMR/SWAP subroutine at lines 2,716,163–2,716,210: HMR on q24–q47, then swaps each into 24 work registers (q840–q860 and q877–q879). Its outcome bits are later consumed by the matching `Z q_i if b_i` corrections at lines 60,508,435–60,508,458. The sequence is the public jet's measured-word/output-swap pattern with deferred measurement phase; it releases those 24 work values (profile occupancy 24→0). This is a local structural and phase match, not a proof that the full field inputs/outputs are the same public jet call. It occurs before the longest extract peak at 2,945,835–3,075,010; none of the 99 extract maximum runs contains HMR.
- The unextract handoff at lines 60,330,190–60,330,237 has 24 HMRs on q120–q143, then swaps them with 24 work registers. Its outcomes enter a later conditional phase network (for example `CZ q120 q96 if b98657` at 60,335,314); that network is not proven equivalent to the public `phase_product_quantum99` call. Occupancy is 52 at the first HMR and 28 after the final swap; the intersecting peak run ends at the last HMR line, before the swaps. The longest unextract peak at 60,165,823–60,295,256 contains no HMR. This match does not lower that section's peak.
- The public source-level prices remain favorable against the 887 T/wire threshold: reverse jet +22 T for 12 fewer private wires (1.83 T/wire), outer divide +10 for 12 (0.83), and in-place inverse +15 for 6 (2.50). The current synthesis peak at 7,946,376–7,947,716 follows `inverse12 norm/scalar/products` tags at 7,944,106–7,946,152 and then a multiplication-like gate block, consistent with the old divide ordering. There is no line-level outer-call boundary or input/output map in this KMX, so applying the public outer-fold price/saving to this invocation remains unproven.
- Reproduction: `out/dqiwidth/audit_public877_peak_matches.py`, `out/dqiwidth/public877_peak_audit.json`, and the public kernel at `bundle/dqi_width/public_877q_narrow/ahmed_v9_sources/src/dqi_narrow/kernel.py`. No candidate or verifier was run. Resource: source/KMX tag and outcome-use queries took a few seconds; `/` remained at 2.9 GiB free and scratch at 865 GiB. No GPU or Colab use.

### Updated next step

The public jet's local handoff is already present and does not overlap a section maximum. Continue only with a source-level outer-fold match if the exact current input/output map can be recovered from the KMX; otherwise close that port as unproven and search for new spill/recompute identities that cover every peak run in the six 52-wire sections, especially unsynthesis. Scan already peaks at 40 wires. Do not claim a global Q gain from the 51 local retimings.

## 2026-11-08 08:29 UTC — zero-T clean CX moves add local spills, but still miss every width target

- Broadened retiming to clean single-target X/CX/CCX writes. A C++ pass indexed all 13,744,130 work-wire operand occurrences in the current KMX. Of 9,121 structural writes, 4,640 had no target touch through the next use; intersecting with exact symbolic lifetime starts left 1,927 clean, untouched CX writes.
- All-outcome replay checked each original CX delta at birth and again immediately before its first later target use, including the active branch condition, target inactivity, and every recorded peak start/end. 317/1,927 pass as zero-added-T retimings; 1,610 fail because the source/condition does not reproduce the same delta at reinsertion.
- These local passes cover 5/99 extract peak runs (max 1 target), 43/159 convert (max 2), 87/315 unconvert (max 3), 33/103 unsynthesis (max 1), and 122/620 unextract (max 2); they cover 0/1 synthesis and 0/1 scan. Combining them with the 51 exact dormant-product retimings raises the per-run maxima only to 5 extract, 14 synthesis, 2 convert, 3 unconvert, 1 unsynthesis, 5 unextract, and 0 scan. Scan already peaks at 40 wires; the other five nonsynthesis sections remain above 40. No KMB schedule or global Q reduction is established.
- Artifacts: `out/dqiwidth/scan_work_qubit_touches.cpp`, `find_singlewrite_move_candidates.py`, `filter_singlewrite_move_candidates.py`, `filter_clean_singlewrite_moves.py`, `audit_clean_singlewrite_moves.py`, and `dormant_singlewrite_move_proofs.json`; 167 MiB touch index in `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/work_qubit_touches.tsv`.
- Resources: C++ full-source touch indexing took about 4 seconds; the all-outcome replay took about 3 minutes wall time. Peak RSS was not captured. At 08:29 UTC `/` had 2.9 GiB free and scratch 865 GiB free. No GPU/Colab, candidate, official verifier, or protected circuit file was used or changed.

### Updated next step

The public outer-fold map remains unproven, and the exact single-write, short-sequence, early-HMR, and constant-interface screens still do not cover the six 52-wire sections. Scan already peaks at 40 wires. Continue only with a new exact family that reaches the long extract, unsynthesis, and unextract maxima; keep the public outer-fold prices conditional until its current invocation is mapped.

## 2026-11-08 09:19 UTC — short rematerialization and early-HMR moves prove locally, but miss the global width gate

- Tested delaying a whole multi-write birth-to-read group for dormant peak wires. Across 12,140 peak lifetime windows, none had a multi-gate write-only interval: a prior read/phase touch blocks moving the entire birth sequence. The generalized post-use rematerialization screen then considered undoing and replaying up to three X/CX/CCX target writes after the last pre-peak touch. Of 2,659 structural candidates (2,420 one-write, 221 two-write, 18 three-write), 368 pass full symbolic clear/restore checks; 2,291 fail because changed controls or conditions do not recreate the same value. The 368 windows cover 15/99 extract, 1/1 synthesis, 54/159 convert, 88/315 unconvert, 33/103 unsynthesis, and 131/620 unextract peak runs; they cover no scan run, which already peaks at 40 wires. Their per-run maxima are 5, 14, 2, 3, 1, and 5 wires respectively. The passing set adds 102 CCX invocations (+714 T at 7 T/CCX) and frees one work wire per applicable interval.
- Screened measurement-before-use for peak-dormant work wires. There are 182 windows whose first post-peak q touch is an HMR, all in convert. Every original outcome bit is reused before that HMR, so a direct move would change phase or measurement semantics. A full-source classical-bit lifetime scan found 42–53 bits whose original last use is already past each move point. All 182 windows have a dead temporary bit assignment, with no overlapping reservations when a bit is reused. Individual full symbolic replays prove each measurement condition matches at the early and original points, the work wire is zero during the peak, and two conditional classical gates at the original point restore the exact original outcome-bit update. This adds no T gates and two classical gates per moved HMR. The family covers 28/159 convert peak runs, at most 10 work wires in a run; it covers no other section. The full 182-window splice has not been composed into a candidate KMX.
- Counted the per-run union of distinct targets from the individually passing dormant-CCX, clean-CX, post-use rematerialization, and early-HMR families. This is an optimistic upper bound before cross-family composition checks. Its maxima are extract 5, synthesis 14, convert 10, scan 0, unconvert 3, unsynthesis 1, and unextract 5. Scan already meets the 40-wire target. Among the other six sections, only synthesis reaches 12 wires even under that upper bound. No complete width-12 schedule or global DQI reduction is established.
- Screened borrowing a fixed interface qubit by exact symbolic state at all 1,298 peak-run starts. The maximum counts of q0–q839 known exactly as constant 0 or 1 are extract 0, synthesis 0, convert 4, scan 0, unconvert 3, unsynthesis 1, and unextract 0. Since even the constant-wire upper bound is below 12 at every other section's peaks, this cannot complete the shared width target.
- Artifacts: `find_short_sequence_remat_candidates.py` / `short_sequence_remat_candidates.json`; `find_peak_rematerialization_candidates.py`, `audit_peak_rematerialization.py`, and `peak_rematerialization_proofs.json`; `find_early_hmr_candidates.py`, `assign_early_hmr_scratch_bits.py`, `audit_early_hmr_scratch_bits.py`, `early_hmr_scratch_bit_proofs.json`, and the C++ bit lifetime scanners; `scan_peak_interface_constants.py` / `peak_interface_constants.json`. All use KMX SHA-256 `a1cd8aa777442287525072ec3f5681885c6d801f19379ce842a1e4c2bc56f03a`.
- Resources: the rematerialization symbolic replay and each early-HMR/constant-interface replay scanned all 60,858,577 KMX lines, taking roughly 1–2 minutes apiece; work-touch filtering took roughly 20 seconds; C++ bit lifetime scans took a few seconds. Peak RSS was not captured. At 09:18 UTC `/` had 2.7 GiB free and scratch 865 GiB free. No GPU, Colab, candidate, official verifier, or protected circuit file was used or changed; no submission KMB was produced.

### Updated next step

The early-HMR and short-rematerialization families are exact local options, but their union misses unsynthesis and the long extract/unextract peaks, and fixed-interface borrowing cannot provide 12 known wires there. Scan already meets the target at 40. Continue with a different all-peak strategy or report the shared 12-wire target as currently unachieved; do not promote these local rewrites as a global width candidate.

## 2026-11-08 09:24 UTC — current outer-fold invocation still cannot be identified exactly

- Rechecked the synthesis peak against the restored public `divide_zero_narrow` source. The maximum interval 7,946,376–7,947,716 sits in an untagged region after `@exit:inverse12 products` at 7,946,152 and before the next `@enter:inverse12 norm` at 7,953,320. The 223 lines immediately before the peak contain 6 HMRs, 24 Z, 51 CZ, 112 CX, 6 SWAP, 1 X, 12 R, and 11 CCX; the peak itself has 43 CCX, 1,296 CX, and 2 X with no HMR; the 5,603-line tail before the next helper tag has 74 HMR, 177 CCX, 5,257 CX, and 25 CZ. The nearby qwork HMR groups and the interface-target arithmetic are consistent with a larger inverse/multiply/phase pipeline, but do not isolate its outer-call boundary or field input/output map.
- The public source's `divide_zero_narrow` explicitly computes `multiply_forward99` before `inverse_initialized`. Current KMX tags only mark nested inverse12 norm/scalar/products helpers, not the surrounding divide or multiply call. The peak's 43 CCX subwindow is also not a complete 99-term `multiply_forward99` signature. The current base invocation therefore cannot be certified as that public outer-fold call, and the package's +10 T / 12-wire price remains inapplicable. The public outer-fold port is closed as unproven for this KMX pending an invocation boundary and semantic wire map.
- Reproduction: `out/dqiwidth/audit_outerfold_gate_inventory.py` and `outerfold_gate_inventory.json` count the current `cd71c482.kmx` ranges 7,946,153–7,953,319 and record the source order at `bundle/dqi_width/public_877q_narrow/ahmed_v9_sources/src/dqi_narrow/kernel.py:104–115`. This adds no KMX change and no candidate or verifier run; query time was under 20 seconds, with `/` at 2.7 GiB free and scratch at 865 GiB.

### Updated next step

The public outer-fold carry-forward is closed as unproven for the current base, and the screened local families still miss multiple section maxima. Continue only with a new exact schedule that covers the six 52-wire sections; scan already peaks at 40. Otherwise leave the mission without a candidate-ready global width reduction.

## 2026-11-08 09:34 UTC — extending rematerialization to eight writes adds no exact cases

- Extended the post-use rematerialization screen from at most 3 to at most 8 X/CX/CCX target writes. The structural pool rose from 2,659 to 2,826 windows; 2,458 fail exact clear/restore checks. The same 368 windows pass in both screens, with no new identity from the added 167 candidates. Thus this family's max distinct wires freed per peak run remains extract 5, synthesis 14, convert 2, scan 0, unconvert 3, unsynthesis 1, unextract 5; scan itself already peaks at 40. The 102 added CCX invocations still price at +714 T.
- Artifacts: `find_peak_rematerialization_candidates.py` and `audit_peak_rematerialization.py`, invoked with `DQIWIDTH_MAX_WRITES=8`; outputs `peak_rematerialization_candidates_k8.json` and `peak_rematerialization_proofs_k8.json`. Source KMX hash remains `a1cd8aa777442287525072ec3f5681885c6d801f19379ce842a1e4c2bc56f03a`.
- Resources: structural filtering over the 13.7-million-row work-touch index took about 50 seconds; full symbolic replay covered 60,858,577 lines in roughly 2 minutes. Peak RSS was not captured. At 09:33 UTC `/` had 2.7 GiB free and scratch 864 GiB free. No candidate KMB or verifier was used.

## 2026-11-08 10:05 UTC — stable q/bit XOR reconstruction adds local spills, but the optimistic union still misses 12

- Replayed the full 60,858,577-line current-base KMX with independent syndrome inputs, clean work wires, and fresh symbols for every HMR outcome. Across all 1,298 peak runs, screened dormant nonzero work wires that are unchanged and untouched through the peak, then built a source basis from unchanged/untouched interface q values, classical bits, and independent dormant work values. Each dependent target has an exact X/CX recipe to clear it and the same gates restore it after the peak. This costs zero T. Exact q/bit formulas and per-run source lists are in `out/dqiwidth/peak_stable_xor_reconstruction.json`; replay code is `out/dqiwidth/audit_peak_stable_xor.py`.
- The strongest per-run clear counts from this family are extract `4` (5/99 runs), synthesis `0` (0/1), convert `7` (45/159), scan `0` (0/1), unconvert `7` (99/315), unsynthesis `4` (33/103), and unextract `10` (122/620). Adding stable classical-bit sources produced no new target or source change versus q-only XOR reconstruction. Scan remains at 40 work wires and already meets the 40-wire target.
- Checked condition-stack depth at every peak boundary. Fourteen unextract runs start inside a pushed condition and end outside it; none proposes an XOR target. Every positive XOR recipe is at depth zero at both insertion boundaries, so the counted X/CX moves are unconditional. Each target and selected q/bit source is also checked as untouched through the full run.
- Took the optimistic per-run union of distinct targets from the exact dormant-CCX, clean-CX, post-use rematerialization, early-HMR, and stable-XOR families, before checking cross-family composition. Its maxima are extract `9`, synthesis `14`, convert `10`, scan `0`, unconvert `7`, unsynthesis `5`, and unextract `11`. Thus synthesis is the only 52-work-wire section where any run reaches 12; no run in the other five 52-wire sections reaches the target even under this union. No complete width-12 schedule or global Q reduction is established.
- Source KMX SHA-256 remains `a1cd8aa777442287525072ec3f5681885c6d801f19379ce842a1e4c2bc56f03a`. Resources: the symbolic pass took 3m30s wall (`3m28s` user); two condition-depth scans took about 52s and 22s. Peak RSS was not captured. At 10:01 UTC `/` had 2.6 GiB free and scratch 864 GiB free. No candidate KMB, official verifier, GPU, or protected circuit file was used.

## 2026-11-08 10:11 UTC — borrowing untouched zero syndrome wires still leaves every other peak short

- Extended the exact candidate union with temporary swaps into interface qubits proven zero at each peak start. The syndrome wire must stay untouched from just after the run start through the run end, and both swaps must be outside a pushed condition. A swap transfers one dormant work value into a zero interface wire and a second swap restores it; this adds zero T. This was screened as a capacity bound only; no KMX splice was emitted.
- Although up to 4 interface zeros appear at convert peak starts and 3 at unconvert starts, only 8/159 convert runs and 32/315 unconvert runs contain any zero interface wire that is untouched for the full interval; the maximum borrowable count is 2. No such scratch wire is available at the extract, synthesis, scan, unsynthesis, or unextract peaks. Including this optimistic scratch allowance, the per-run union maxima are extract `9`, synthesis `14`, convert `10`, scan `0`, unconvert `9`, unsynthesis `5`, and unextract `11`. Only the synthesis run reaches 12; no peak run in the other five sections currently at 52 work wires reaches the target. Cross-family composition remains unchecked, so this is an optimistic bound, not a candidate schedule.
- Artifacts: `out/dqiwidth/audit_interface_borrow_union.py` and `out/dqiwidth/interface_borrow_union_upper_bound.json`, tied to KMX SHA-256 `a1cd8aa777442287525072ec3f5681885c6d801f19379ce842a1e4c2bc56f03a`.
- Resources: the exact source/condition scan took 46.9 seconds wall and read all 60,858,577 KMX lines. Peak RSS was not captured. At 10:11 UTC `/` had 2.6 GiB free and scratch 864 GiB free. No KMB rewrite, candidate, or official verifier was run.

## 2026-11-08 10:28 UTC — broader early-HMR windows are structurally common, but not yet exact rewrites

- Extended the early-measurement search from wires whose first post-peak use is HMR to dormant work values whose lifetime ends at a later HMR. For each candidate, the intervening window has no non-HMR target write to that q and no new `PUSH_CONDITION` read of it; other control or phase uses may remain. The current KMX yields 10,139 candidate q/lifetime/peak records, with 1,590 structural passes. This is only a prefilter: those intervening controls/phases have not been rewritten or proved, and HMR/phase semantics make simple commutation unsafe to assume.
- Structural passes reach at most extract `28`, synthesis `15`, convert `22`, scan `22`, unconvert `22`, unsynthesis `10`, and unextract `28` candidate work values in a run. Adding these unproved candidates to the earlier exact target sets and the zero-wire borrowing allowance gives an optimistic count of runs reaching 12: extract `9/99`, synthesis `1/1`, convert `59/159`, scan `1/1` (already below target), unconvert `103/315`, unsynthesis `1/103`, and unextract `181/620`. Thus even this structural superset leaves many peak runs uncovered, especially unsynthesis.
- Artifacts: `out/dqiwidth/find_control_only_hmr_retime_candidates.py` and `out/dqiwidth/control_only_hmr_retime_candidates.json`. No KMB was rewritten and these candidates are not counted as exact width reductions.
- Resources: one structural KMX scan took 1m27s wall (`1m26s` user) over 60,858,577 lines; peak RSS was not captured. At 10:28 UTC `/` had 2.5 GiB free and scratch 864 GiB free. No GPU, official verifier, or protected circuit file was used.

### Updated next step

The exact local retiming, stable-XOR, and zero-syndrome borrowing families still miss the 12-wire target outside synthesis. The wider HMR screen is only structural and also leaves most unsynthesis peaks uncovered; first establish an exact measurement-and-phase rewrite before counting any of its candidates. Continue toward a coordinated time-space rewrite of the long section kernels or a broader multi-value recomputation identity, preserving the exact recipes as local components.

## 2026-11-08 11:17 UTC — separate-edge spill recipes expand local capacity, but the all-peak gate stays open

- Re-read `prompt_dqiwidth.md` and the newest 06:05 UTC lead entry. The public 877Q jet/outer-fold carry-forward remains closed for the current base: no exact invocation map reaches the current section maxima.
- Corrected the broad HMR interpretation. Its 1,590 structural passes have only CX-control reads in the moved interval (27,281 such reads across the records), but an HMR output is an independent random outcome, not the old q value. Replacing those controls with the outcome would change the computation. The gate-use classification is retained as `out/dqiwidth/control_hmr_gate_usage.json`; it is not an exact retiming family and contributes zero width savings.
- Added `out/dqiwidth/audit_peak_boundary_reconstruction.py`. It replays all 60,858,577 current-base KMX lines with arbitrary interface syndrome bits and fresh symbols for HMR outcomes. At each peak it captures q/bit functions immediately before the first peak line and after the last, then solves separate exact XOR recipes at both edges. Sources may change during the peak. A target is accepted only if it is nonzero and untouched through the whole interval, both insertion boundaries have condition depth zero, and neither recipe depends on another removed target. The recipe identities are replay-checked. They use X/CX only and therefore add zero T.
- This separate-edge family finds recipes in extract `5/99` runs (max 6 targets), synthesis `0/1`, convert `45/159` (max 8), scan `0/1`, unconvert `99/315` (max 7), unsynthesis `33/103` (max 6), and unextract `191/620` (max 14). The 40-wire scan peak already meets the Q880 target. Artifact: `out/dqiwidth/peak_boundary_reconstruction.json` (3.5 MiB).
- Added `out/dqiwidth/audit_peak_boundary_quadratic_reconstruction.py` to admit CCX recipe terms only when a target’s exact symbolic expression contains the matching product of two retained q wires. The all-peak replay found no usable product terms: target counts are unchanged and added T is zero. This broader nonlinear screen is negative at the exact feature family tested; it does not rule out higher-degree identities. Artifact: `out/dqiwidth/peak_boundary_quadratic_reconstruction.json` (3.6 MiB).
- Recomputed the optimistic union of the new boundary family with the previously certified dormant-CCX, clean-single-write, post-use rematerialization, early-HMR, and untouched-zero-interface families. Maximum distinct targets per run are extract `10`, synthesis `14`, convert `10`, scan `0`, unconvert `9`, unsynthesis `6`, and unextract `14`. The union reaches 12 only at synthesis `1/1` and unextract `6/620`; many peak runs have no exact target at all. This is an upper bound before cross-family composition, so no global width-1 schedule or 12-wire schedule is established.
- The first affine certificate draft accidentally left the target’s own source bit in a dependency mask and stopped at q874. Fixed the source-mask extraction and reran the full replay successfully. An initial uninstrumented quadratic run was interrupted after about four minutes without a result; the instrumented all-peak replay completed and produced the negative above. No candidate KMB, protected circuit file, official verifier, GPU, or Colab job was used.

### Updated next step

The q/bit boundary-reconstruction family is now a proved local component, but it does not cover the long extract, unsynthesis, and unextract maxima often enough to lower global Q. Continue with a coordinated time-space rewrite across merged peak bursts, using separate entry/exit recipes where they apply and searching for a broader multi-value recomputation identity in the uncovered intervals. Do not promote the per-run union to a whole-circuit candidate.

### Resource log

- 2026-11-08 10:35–11:17 UTC (approximate command-window accounting): one full q/bit boundary replay took about 3m40 wall; the exact-family/zero-interface union scan took 25.2 s; the gate-use classification scan took about 1 minute; and the completed quadratic/product replay took about 11m20 wall. The failed first affine attempt stopped after its first boundary on the certificate-mask bug; the interrupted uninstrumented quadratic attempt used about 4 minutes without an output. All work was local CPU-only, one process at a time; peak RSS was not captured.
- Derived JSONs remain in `out/dqiwidth/` (about 10 MiB total). At 11:17 UTC, `/` had 2.5 GiB free and `/mnt/storage/vqcc_scratch` had 864 GiB free. No GPU/Colab, candidate build, official verification, or submission modification occurred.

## 2026-11-08 12:05 UTC — classically conditioned product sources add no boundary spills

- Extended the boundary reconstruction screen to admit target-supported products of retained q/q, q/classical-bit, and classical-bit/classical-bit wire values. The compiled forms are CCX, `CX q_source q_target if b_source`, or `X q_target` under nested bit conditions; each is checked against the exact symbolic edge functions. Product controls exclude every target removed in the same interval.
- Replayed all 60,858,577 lines and all 1,298 peak intervals. No product feature appeared in any accepted recipe: the removable target set for every run is identical to the affine-only screen, and the maximum added Toffoli cost remains zero. Thus exact single-product sources from current q/bit wires do not improve the width profile. Artifact/script: `out/dqiwidth/peak_boundary_conditioned_reconstruction.json` and `out/dqiwidth/audit_peak_boundary_conditioned_reconstruction.py`.
- This screen covers the specific factors already present as exact `Symbolic` product atoms and matching current q/bit sources. It does not rule out products of parity controls, higher-degree recomputation, or identities that require changing the section schedule.

### Updated next step

The separate-entry/exit affine recipes remain the best new local family; direct q/q, q/bit, and bit/bit product recipes added nothing. Continue with a time-space rewrite across merged peak bursts or a broader multi-value recomputation network in the uncovered long extract, unsynthesis, and unextract intervals. The all-peak shared-width gate remains unpassed and there is still no candidate.

### Resource log

- 2026-11-08 about 11:40–12:05 UTC: full symbolic conditioned-product replay took about 25 minutes wall on one local CPU process. The pass wrote a 3.7 MiB JSON. Peak RSS was not captured. No GPU/Colab or official verifier was used.
- At 12:05 UTC, `/` had 2.3 GiB free and `/mnt/storage/vqcc_scratch` had 864 GiB free. No candidate KMB or protected file was modified.

## 2026-11-08 12:12 UTC — 128-line merged groups resist entry/exit affine spilling

- Followed the merged-burst next step and added `out/dqiwidth/audit_merged_group_boundary_reconstruction.py`. The 373 merged groups (formed by joining peak runs across gaps of at most 128 lines) were replayed with arbitrary interface inputs and every HMR outcome. For each group, the exact affine span used every interface q value, every classical-bit value, constant one, and retained work values at both group boundaries. The common dormant targets were confirmed untouched across the complete group.
- All 373 group boundaries are unconditional except 7 unextract groups. Among the 366 unconditional groups, only 7 unextract groups admit any extra entry/exit XOR spill, one target each; extract, synthesis, convert, scan, unconvert, and unsynthesis admit none. The other 144 unconditional unextract groups also admit none. No merged group reaches 12 removable targets.
- This is a negative for a shared-XOR spill across the short gaps: although 368 of the 372 groups outside scan have at least 12 common dormant wires, their values are linearly independent of the available q/bit functions at the group edges in the tested basis. Artifact: `out/dqiwidth/merged_group_boundary_reconstruction.json` (636 KiB). Recipes found for the seven unextract groups use only X/CX and add zero T.

### Updated next step

Further parity-only scans over merged groups are unlikely to help. Continue with a nonlinear or multi-output time-space rewrite of the long section kernels, especially the extract, unsynthesis, and unextract maxima. Keep the seven local unextract recipes as components; the global shared-width gate and candidate remain open.

### Resource log

- 2026-11-08 about 12:09–12:12 UTC: full 60,858,577-line symbolic replay over 373 merged groups took about 2m13s wall on one local CPU process; peak RSS was not captured. No GPU/Colab, KMB build, official verifier, or protected file use occurred.
- At 12:12 UTC, `/` had 2.3 GiB free and scratch had 864 GiB free.

## 2026-11-08 12:20 UTC — exact product features do not unlock merged groups

- Extended the merged-group boundary screen to admit exact product features formed from retained q/q, q/bit, and bit/bit sources. These compile to CCX, classically conditioned CX, or nested-bit-conditioned X operations; each entry/exit recipe is symbolically replay-checked, and no removed target may serve as a control.
- The full replay produced exactly the same targets as the affine group screen: 7 unextract groups with one removable wire each, and none in the other 366 unconditional groups. No group reaches 12. No product feature appears in any accepted recipe, so the added T cost is zero and the added width gain is also zero. This is a negative for the direct products of current q/bit sources at merged boundaries, not for higher-degree or schedule-changing computations.
- Artifacts: `out/dqiwidth/audit_merged_group_conditioned_reconstruction.py` and `out/dqiwidth/merged_group_conditioned_reconstruction.json` (472 KiB).

### Updated next step

The current local families and the affine/product boundary screens do not provide a one-wire spill in every peak group, much less the shared 12-wire goal. Continue only with a genuine time-space rewrite of the long section kernels or a recomputation network that creates intermediate values absent from the current q/bit source basis. Preserve the exact local recipes for later composition; no candidate is ready.

### Resource log

- 2026-11-08 about 12:13–12:20 UTC: full 60,858,577-line symbolic replay over 373 groups took about 3m45s wall on one local CPU process; peak RSS was not captured. No GPU/Colab, KMB build, official verifier, or protected file was used.
- At 12:20 UTC, `/` had 2.3 GiB free and scratch had 864 GiB free.


## 2026-11-08 13:04 UTC — parity-product and long rematerialization screens add no global spill

- Followed the 12:20 UTC next step with `out/dqiwidth/audit_merged_group_bilinear_reconstruction.py`. It replayed the current KMX (SHA-256 `a1cd8aa777442287525072ec3f5681885c6d801f19379ce842a1e4c2bc56f03a`) and checked all 373 merged peak groups. At each unconditional boundary it allowed parity factors of up to 8 current q/bit sources, exact Boolean products expanded into at most 32 X/CX/CCX or classically conditioned gates, with product identities checked in Boolean ANF. Entry and exit recipes were separately derived and symbolically replayed. No group gained a removable target: 0/21 extract, 0/1 synthesis, 0/70 convert, 0/1 scan, 0/92 unconvert, 0/37 unsynthesis, and 0/151 unextract. This remains a bounded factor family, not a proof against arbitrary higher-degree networks. Result: `out/dqiwidth/merged_group_bilinear_reconstruction.json` (472,388 bytes).
- Extended the post-use rematerialization cap from 8 to 16 and 64 target writes. The 16-write structural screen added 171 candidates of lengths 9–15; exact replay of 2,997 candidates passed the same 368 cases as the 8-write screen, with no new pass. The 64-write screen added 1,466 candidates over the 8-write set; every one failed exact clearing and restoration even though the original next-use gate matched. Total remains 368 local passes (102 added CCX invocations, provisionally +714 T). The cap-64 structural screen still excludes 224 windows with more than 64 writes and 7,624 windows with unsupported target changes; neither set was certified. Results: `peak_rematerialization_candidates_k16.json`, `peak_rematerialization_proofs_k16.json`, `peak_rematerialization_candidates_k64.json`, and `peak_rematerialization_proofs_k64.json`.
- These results do not create a complete width-1 schedule, much less the shared width-12 schedule. The no-candidate/no-verifier status is unchanged. The 877Q source carry-forward remains closed as unproven on this base; the 12:20 UTC public mapping audit and its limits remain as recorded above.

### Resource log

- 2026-11-08 12:50–12:58 UTC: bilinear full KMX replay took 509.31 seconds on one local CPU process; peak RSS 6,574,520 KiB. No GPU or Colab use.
- 2026-11-08 12:58–13:04 UTC: cap-16 and cap-64 candidate extraction took about 24 seconds each. Their full symbolic proof replays took 119.87 and 123.91 seconds, with peak RSS 2,255,520 and 2,372,544 KiB. One process at a time; no candidate KMB or official verifier was run. At 13:04 UTC `/` had 2.1 GiB free and `/mnt/storage/vqcc_scratch` had 864 GiB free.

### Updated next step

The tested source-basis products and up-to-64-write rematerialization sequences do not unlock the uncovered peak groups. Reconcile the current-base occupancy profile with a backward operand-liveness/use profile, then focus any next rewrite on computations that need to be re-scheduled or built from new intermediates; do not count the structural HMR superset or the unproved >64-write windows as spills.


## 2026-11-08 13:08 UTC — current-base peak next-use map completed

- Added `out/dqiwidth/audit_peak_work_liveness.py` and generated `current_peak_work_liveness.csv` / `.json` for all 1,298 exact maximum-occupancy runs in the current symbolic profile. The table records each nonzero work wire, its last symbolic write before the peak, whether it is untouched for the complete peak interval, and its first later operand touch/opcode. Source KMX SHA-256 is `a1cd8aa777442287525072ec3f5681885c6d801f19379ce842a1e4c2bc56f03a`.
- The peak table has 67,484 work-wire/run rows; 47,274 are dormant nonzero values, and every peak run has at least one. Per-run dormant minima/maxima are extract `3/50`, synthesis `27/27`, convert `14/51`, scan `28/28`, unconvert `16/51`, unsynthesis `16/48`, and unextract `3/50`. Thus the two long pressure intervals with only three dormant candidates are extract lines 2,945,835–3,075,010 (q888/q890/q891) and unextract lines 60,165,823–60,295,256 (q845/q859/q874).
- Of the 47,274 dormant-value instances, 182 next touches are HMRs, all in convert. The rest first touch CX 23,527 times, CCX 5,346, Z 5,271, CZ 8,968, CSWAP 2,048, SWAP 1,832, X 86, and R 14 times. The long extract/unextract triples next reach CX at 3,077,298 / 3,077,722 / 3,077,054 and 60,297,438 / 60,297,300 / 60,297,631 respectively. Their direct endpoint reconstruction screens remain negative; the map narrows future work to those long-horizon dependencies and the phase-heavy unextract cases.
- This is exact occupancy plus syntactic next-use lineage, not a full semantic backward dependency minimization. It complements the prior affine/product certificates and does not claim any Q reduction.

### Resource log

- 2026-11-08 13:08 UTC: profile-to-CSV derivation and requested-line opcode lookup took 4.41 seconds wall, peak RSS 846,100 KiB. One local CPU process; no GPU/Colab, candidate KMB, or official verifier. At 13:08 UTC `/` had 2.1 GiB free and scratch had 864 GiB free.

### Updated next step

Use the long extract and unextract dormant triples as the next time-space rewrite targets: trace their exact value-producing histories and post-peak CX consumers, then search for a shared recomputation schedule that survives phase gates and measurement branches. Keep the 182 convert HMR cases confined to the already certified local family; do not promote next-touch classification alone to an exact spill.


## 2026-11-08 13:11 UTC — exact three-wire spills cover both longest non-scan intervals

- Queried the all-outcome cap-64 rematerialization proofs for the two long peak intervals identified by the current next-use map. The longest extract interval (2,945,835–3,075,010) can clear q888, q890, and q891 after their last uses at 2,945,310 / 2,945,737 / 2,945,065 and restore before first reuse at 3,077,298 / 3,077,722 / 3,077,054. The longest unextract interval (60,165,823–60,295,256) can similarly clear q845, q859, and q874 after lines 60,165,452 / 60,165,313 / 60,165,646 and restore before lines 60,297,438 / 60,297,300 / 60,297,631.
- Each is one unconditional CCX value write. The existing exact symbolic proofs verify that inverting it clears the value and replaying it restores the value before the first subsequent use, for all tracked interface inputs and HMR outcomes. The three target wires are distinct, and none is another target's control; shared controls in the unextract pair do not interfere. A composed local component therefore lowers these individual interval peaks from 52 to 49 work wires (Q892 to Q889) at +6 CCX = +42 mean T per interval. q891's same removal also covers extract lines 2,945,309–2,945,495.
- Saved the splice schedule and proof links in `out/dqiwidth/long_peak_rematerialization_components.json`, generated by `summarize_long_peak_rematerialization.py`. This is a positive exact local component, but other runs in both sections and all runs in the other four 52-work sections remain; global Q and DQI are unchanged. No KMX/KMB candidate was spliced and no verifier was run.

### Resource log

- 2026-11-08 13:11 UTC: filtered and checked the existing proof JSON, then wrote the local schedule summary in about 1.1 seconds wall; peak RSS was below 1 GiB. No circuit replay, GPU, Colab, or verifier run.

### Updated next step

Keep these +42 T / three-wire interval components as schedule options. Check whether other exact rematerialization options can compose across all maximum runs with nonzero coverage, and focus the missing runs on genuinely new schedules; the current per-run union still has uncovered 52-wire peaks, so do not report a global Q gain.


## 2026-11-08 13:14 UTC — exact rematerialization options cover 322 peak runs

- Summarized the exact cap-64 proof set by unique maximum-occupancy run. Passing rematerialization options cover 15/99 extract runs, 1/1 synthesis, 54/159 convert, 88/315 unconvert, 33/103 unsynthesis, and 131/620 unextract. Scan has no option and already peaks at 40 work wires. Overall, only 322/1,298 runs have at least one exact rematerialization option; 975 of the 1,297 runs still at 52 work wires have none from this family.
- Most covered runs have one candidate target (267 runs); 33 have two, 4 have three, 8 have four, 9 have five, and the sole synthesis run has fourteen. The independent three-target schedules for the two longest intervals are recorded in `long_peak_rematerialization_components.json`. This count is within-family coverage; no global cross-family schedule or conflict-free allocation is claimed.
- The current exact local components are useful at only +14 mean T per freed wire, but this is not enough to reduce global Q while other 52-work-wire runs remain uncovered.

### Resource log

- 2026-11-08 13:14 UTC: summarized the already completed proof JSON by peak interval and checked component metadata; under 1 second local CPU, no circuit replay or verifier. At 13:14 UTC `/` had 2.1 GiB free and scratch had 864 GiB free.

### Updated next step

Stop extending the same post-use sequence cap as its new candidates failed. Combine exact options from distinct families only where their clear/restore gates and live controls are compatible, then direct new search toward the 975 uncovered non-scan runs; previous optimistic unions show that the known families still do not cover all of them.


## 2026-11-08 13:38 UTC — direct phase-prefix retiming is blocked by changing outcomes/support

- Screened the 60 exact-clearable but non-restorable lifetime cases whose first later q use is a diagonal phase gate. First, none has a phase prefix whose q/bit supports stay unchanged from the prior last-use point through those gates. Then relaxed the move point to each covered peak's entry and checked 315 phase-prefix/peak pairs; none has all phase supports and the condition-stack context unchanged from peak entry through the original gates. Artifacts: `phase_prefix_rematerialization_candidates.json` and `phase_prefix_peak_entry_screen.json`. These are operand-stability screens, not a proof against phase rewrites that explicitly adjust for changing controls.
- Representative blocker: q853's candidate Z corrections use b98637/b98636/b98634, which are produced by HMRs on q134/q135/q137 at lines 60,330,204 / 60,330,205 / 60,330,207. These outcome bits are generated inside the peak interval 60,324,052–60,330,213, so moving the corrections before their outcomes would violate the all-outcome rule.
- No new spill or candidate results. Stop this direct disjoint-support phase move family; any phase-frame rewrite must account exactly for the measured outcomes and restore each value before its first later non-phase use.

### Resource log

- 2026-11-08 13:38 UTC: two current-KMX support scans took 24.8 and 25.35 seconds wall on one local CPU process at a time. Peak RSS was not captured. No GPU/Colab, KMB splice, candidate, or verifier run.

### Updated next step

Try exact mutually exclusive flag pairs at current-base peak boundaries, including flags represented as short conjunctions of live q/bit values. Prove disjointness algebraically and require a reversible decode/phase schedule before counting any packed wire; previous alias and XOR screens do not establish this nonlinear packing family.

## 2026-11-08 13:49 UTC — bounded conjunctive flag-pair screen finds no exclusive peak flags

- Replayed the current KMX with exact symbolic state at all 1,298 occupancy-maximum run starts. For each nonzero work wire, the screen recognizes either one affine Boolean flag or one direct product of two affine Boolean factors. It checks two flags for disjointness when their factors contain an exact complementary affine pair. No peak run has a disjoint pair. Flags were recognized in 1/1 synthesis, 159/159 convert, 1/1 scan, 315/315 unconvert, and 27/620 unextract runs (maximum counts 1, 13, 40, 25, and 24 respectively); none in extract or unsynthesis. This is a bounded exact negative, not a proof that no more complex mutually exclusive flags exist.
- Artifact and replay: `out/dqiwidth/screen_peak_conjunctive_flags.py` and `out/dqiwidth/peak_conjunctive_flag_pairs.json`. Even a disjoint pair would still require an exact reversible encoding/decoder and a phase/use schedule before being counted as saved width; no such construction or candidate was made.
- Resources: 2026-11-08 13:42–13:48 UTC, one full 60,858,577-line symbolic replay took 318.83 seconds wall and peaked at 2,124,180 KiB RSS on one local CPU process. `/usr/bin/time` was unavailable; the Python `resource` wrapper supplied timing/RSS. A first launcher using `python` (instead of installed `python3`) failed before starting the replay. No GPU/Colab, KMB splice, candidate, or verifier run.

### Updated next step

Extend the bounded exclusivity test to small XORs of product terms, proving overlap zero in the Boolean ring when affine factors have bounded support. Keep the same gate: any hit needs a reversible encoding/decoder and exact phase and later-use schedule; stop counting it as width until those are proved.

## 2026-11-08 13:59 UTC — initial sparse ANF bound had no extended-pair coverage

- Replayed all peak boundaries using exact Boolean ANF expansion with affine product factors limited to support 4, at most 6 product terms, and at most 12 top-level symbolic atoms. The screen recognized no extended flags at any boundary, so it compared zero pairs. This is a coverage failure from conservative bounds, not evidence that the broader XOR/product family has no mutually exclusive values.
- Artifact: `out/dqiwidth/peak_sparse_anf_overlap.json` and `screen_peak_sparse_anf_overlap.py`. The simple affine/direct-conjunction screen from 13:49 remains the only result with tested pairs; it found none.
- Resources: 2026-11-08 13:50–13:56 UTC, one current-KMX symbolic replay took 348.82 seconds wall and peaked at 2,122,440 KiB RSS on one local CPU process. No GPU/Colab, candidate, KMB splice, or verifier.

### Updated next step

Rerun the exact ANF coverage screen with factors through 12 affine variables, up to 8 product terms, and up to 16 top-level atoms (polynomial cap 2,048 terms). Report separately the number of flags and pairs actually checked; if coverage remains empty, stop this bounded family rather than interpreting it as a pairwise negative.

## 2026-11-08 14:06 UTC — wider sparse ANF bound still selects no extended flags

- Expanded the caps to 12 variables per affine factor, 8 product terms, 16 top-level atoms, and 2,048 ANF terms. The replay covered all 1,298 boundaries; it again selected zero extended flags and checked zero pairs. The accepted bounded values were affine only. Products whose factors include earlier nonlinear atoms remain outside this screen, which explains why increasing affine support did not expand coverage.
- Artifact: `peak_sparse_anf_overlap.json` (bounds are recorded in the JSON). This is still a coverage negative, not a disjointness result for nested products.
- Resources: 2026-11-08 14:00–14:06 UTC, one symbolic replay took 346.13 seconds wall and peaked at 2,124,072 KiB RSS on one local CPU process. No GPU/Colab, candidate, KMB splice, or verifier.

### Updated next step

Try a bounded recursive ANF expansion through nested product factors (depth at most 3, capped expression width and polynomial terms). Rebase/clear the expansion cache at section boundaries. If this still selects no nonlinear flags, close this packing screen as unproductive and return to the uncovered long-horizon work-value histories rather than raising the caps without limit.

## 2026-11-08 14:14 UTC — recursive ANF reaches nested flags but finds no proven exclusive pair

- Expanded current peak values through nested product factors to depth 3, with per-expression, polynomial-size, and multiplication caps. This recognized 97 nonlinear flags across 10 unconvert runs and 273 across 55 unextract runs; no nonlinear flag or zero target was found in the other sections. It checked 3,881 flag pairs: 3,253 had explicit satisfying overlap witnesses, 370 had exact nonzero Boolean-ring products, and 258 exceeded the exact product-work cap (2 in unconvert, 256 in unextract). No disjoint pair was proved among resolved pairs. This is not a negative for the 258 unresolved pairs or expressions outside the expansion cap.
- Artifact/replay: `out/dqiwidth/screen_peak_sparse_anf_overlap.py` and `.json`. The JSON records per-interval coverage and the recursive depth/term limits. This remains a symbolic boundary screen; no reversible encoding or phase schedule was constructed.
- Resources: 2026-11-08 14:08–14:13 UTC, one full symbolic replay took 310.92 seconds wall and peaked at 2,123,052 KiB RSS on one local CPU process. No GPU/Colab, KMB splice, candidate, or verifier.

### Updated next step

Raise the exact pair-product cap to 1,000,000 monomial pairs and record the sizes of any remaining unresolved pairs. If the additional exact checks still find no zero products, close this bounded packing family; return effort to tracing the uncovered long-horizon value histories and schedule compatibility.

## 2026-11-08 14:20 UTC — overlap cap audit found a separate output-term limit

- Raised the monomial-pair work cap to 1,000,000, but all 258 previously unresolved pairs remained because `multiply_anf` still had a separate 2,048-output-term ceiling. Inspecting the saved pair operand sizes showed that every pair has at most 90,258 monomial products, so the work cap was not the blocker. This run is inconclusive for those pairs; it does not add a pairwise negative.
- Artifact `peak_sparse_anf_overlap.json` now records operand sizes for all unresolved pairs. Corrected the overlap path to allow up to 100,000 result terms while leaving intermediate expression expansions capped at 2,048.
- Resources: 2026-11-08 14:15–14:20 UTC, one symbolic replay took 311.15 seconds wall and peaked at 2,124,132 KiB RSS on one local CPU process. No GPU/Colab, candidate, KMB splice, or verifier.

### Updated next step

Rerun the recursive ANF proof with the separate 100,000-term overlap cap. All remaining unresolved operand pairs are below this ceiling; if they reduce to nonzero polynomials, close the bounded packing screen. If any reduce to zero, investigate reversible decode and scheduling before counting width.

## 2026-11-08 14:27 UTC — recursive Boolean-ring check resolves all bounded flag pairs

- With the overlap output-term cap separated from the 2,048-term expansion cap, all 3,881 checked pairs resolved: 3,253 had exact overlap witnesses and 628 had nonzero Boolean-ring products. No disjoint pair or zero-function peak target was found. Recursive expansions cover 370 nonlinear flags across 65 peak runs in unconvert/unextract; the other sections yielded no nonlinear flags in this bounded depth-3 expression class. This closes the bounded recursive packing screen, not arbitrary Boolean encodings or phase-aware schedules.
- Artifact: `out/dqiwidth/peak_sparse_anf_overlap.json` with zero unresolved pairs and the exact caps. A prior run's output ceiling was too small; that intermediate was marked inconclusive in the 14:20 entry.
- Resources: 2026-11-08 14:21–14:27 UTC, one full replay and pair check took 317.82 seconds wall and peaked at 2,123,948 KiB RSS on one local CPU process. No GPU/Colab, candidate, KMB splice, or verifier.

### Updated next step

Return to the uncovered long-horizon work-value histories. First extend the exact post-use rematerialization cap from 64 to 128 writes (the 64-write prefilter excludes 224 windows), prove any new cases with the same all-outcome symbolic check, and use those results to prioritize multi-output recomputation around the uncovered peak intervals.

## 2026-11-08 14:30 UTC — 128-write post-use extension adds no exact rematerializations

- Raised the post-use target-write cap from 64 to 128. The prefilter added 70 candidates (write lengths 65–125) across extract and unextract; all 70 fail both the exact inverse-clear and replay-restore checks. The complete proof set remains 368 passes / 4,362 candidates, with the same 102 extra CCX and +714 mean T. The prefilter still excludes 154 windows over 128 writes and 7,624 unsupported target changes. No Q schedule is improved.
- Artifacts: `peak_rematerialization_candidates_k128.json` and `peak_rematerialization_proofs_k128.json`; source hash matches the current base. These failures close the simple invert-and-replay target-write sequence through 128 writes, not all possible recomputation schedules.
- Resources: 2026-11-08 14:27–14:30 UTC. The structural stream scan took 25.81 seconds wall (main-process peak RSS 3,671,936 KiB; its requested-line scanner ran as a subprocess). The full symbolic proof took 118.30 seconds wall and peaked at 2,386,812 KiB RSS. Local CPU only; no GPU/Colab, candidate, KMB splice, or verifier.

### Updated next step

For the failed sequences, test a corrected rematerialization: after the late inverse, solve whether its exact residual value is an affine function of the current q/bit wires and can be XOR-cleared; similarly solve the replay residual immediately before the next use. Require exact all-outcome edge identities, no dependency on removed targets, and source stability through the peak interval. This checks whether changed controls can be corrected with zero-T parity gates before moving on to more expensive multi-output synthesis.

## 2026-11-08 14:57 UTC — affine residual correction does not rescue the 70 longer sequences

- The scratch device remounted read-only and returns `EIO` for both the saved KMX and profile. Verified the read-only workspace base KMB still has SHA-256 `cd71c4822aa090ad859a826acd0d289e699f631d4c55f6337036cccce90fa671`. Streamed its deterministic KMX serialization through a temporary `/tmp` FIFO; the full-stream SHA matched `a1cd8aa777442287525072ec3f5681885c6d801f19379ce842a1e4c2bc56f03a`, so the exact replay continued without writing a large file to the 99%-full root filesystem.
- For all 70 candidates with 65–125 writes, insertion points and every original write context are depth zero, and source KMX lines match. At neither the late-inverse clear edge nor the pre-next-use replay edge could the exact residual be represented as an XOR of other live q/bit values. Therefore no corrected affine rematerialization passes. The attempted sequences total 1,664 added CCX invocations (+11,648 mean T) if all were used; no schedule was built.
- Artifact: `out/dqiwidth/audit_peak_corrected_rematerialization.py`, runner `run_corrected_remat_stream.py`, result `peak_corrected_rematerialization_k128.json`. Resource: 117.77 seconds wall for KMB load, streaming conversion, and full symbolic replay; parent peak RSS 2,141,060 KiB and converter child peak RSS 2,970,180 KiB. The FIFO was removed. No write to scratch, candidate, KMB, or verifier.

### Updated next step

Test whether the clear and restore residuals lie in the exact span of current q/bit affine values plus direct single products already exposed by the symbolic factors. Count those nonlinear correction gates at both edges and keep only per-wire options below the prompt's roughly 887 mean-T allowance; if none pass, close this correction family and resume the global uncovered-peak search.

## 2026-11-08 15:25 UTC — sparse parity products yield two exact but over-budget options

- Extended residual correction from direct wire products to factors that are affine parities of up to 14 live q/bit wires, expanding each factor product into exact ordinary wire-product gates (no scratch wires). Among the 68 longer candidates whose base invert/replay price is at most 887 mean T, exactly two corrected clear/restore schedules pass. Both use q862 in unextract and each spans three adjacent peak runs (six run instances total). Other edge attempts fail because at least one factor is outside the live affine q/bit span or exceeds the support cap.
- The q862 options need 99 CCX corrections at clear and 102 at restore, in addition to 46 base CCX calls for inverse/replay: 247 total CCX, or +1,729 mean T per freed wire. This is above the ~887 T/wire marginal allowance, so neither is currently viable. The exact algebraic identity is useful as a local component only if its parity products can be implemented more cheaply with clean temporary wires.
- Artifact: `out/dqiwidth/peak_sparse_product_correction_k128_s14.json`. It verifies factor identities against the exact symbolic state, expands the Boolean product in ANF over q/bit wire values, and checks the resulting gate polynomial exactly. The first implementation compared unlike opaque product-atom factorizations and was corrected to use Boolean-ring ANF before counting the two passes.
- Resources: the final KMB-to-KMX FIFO stream and symbolic replay took 126.97 seconds wall; parent peak RSS 2,141,928 KiB, converter child peak RSS 2,970,148 KiB. The streamed KMX SHA matched the current base. No large scratch/root file was written, and no candidate or verifier was used.

### Updated next step

For the two q862 options, count clean q wires at both correction edges that have no q operand touches for the full lifetime. If at least two persist, price an implementation that computes each factor parity into those clean wires, applies one CCX per distinct parity-product atom, and uncomputes the parities. Prove no scratch-wire use crosses the interval and include the shared source schedules in the price; stop if the exact price remains above 887 T per freed wire.

## 2026-11-08 15:54 UTC — exact q862 parity-scratch options pass the local price gate

- Re-read the 14:43 UTC lead entry that says the 14:30–14:41 scratch outage is over. Rechecked the remounted inputs: saved KMX is 825,561,126 bytes with SHA-256 a1cd8aa777442287525072ec3f5681885c6d801f19379ce842a1e4c2bc56f03a; the 3,584,187-byte symbolic profile parses as JSON and names that same KMX hash. The vqcc_scratch submount is writable with 863 GiB free. Both source artifacts used here are intact.
- The prior next-step requirement that borrowed q wires stay untouched through the whole target lifetime was too strict. The corrected schedule computes each factor parity into q840/q841 at a correction edge, applies one CCX to the target, then uncomputes both parities before resuming the original circuit. Both borrowed wires are exactly zero at both edges and absent from all factor sources, so their intervening original uses are preserved.
- Replayed all 68 price-qualified candidates with factor support caps 14, 16, and 20. The number of complete options stayed at two. At cap 20, 10 clear-edge and 2 restore-edge product recipes verify; no affine recipe verifies, and all remaining 124 edge failures are factors outside the affine span of live q/bit wires. The 46 candidates with two clean q wires at both edges include the two passes below.
- Both exact passes target q862 in unextract. The first lifetime is clear after line 60,322,946 and restore before line 60,330,238; it covers peak runs 60,323,899–60,323,907, 60,323,920–60,324,037, and 60,324,052–60,330,213. The second is clear after 60,445,834 and restore before 60,453,126; it covers 60,446,787–60,446,795, 60,446,808–60,446,925, and 60,446,940–60,453,101. Both use q840 and q841, with all endpoint identities and target writes unconditional and source-matched.
- Each schedule uses 46 CCX for inverse/replay plus 17 clear-edge and 25 restore-edge parity products: 88 CCX = 616 mean T per freed wire, below the 887 allowance. Expanding the residuals directly into ordinary wire products would take 247 CCX = 1,729 mean T. At both correction edges, 24 other work wires are zero; even counting both temporary parity wires, correction width is at most 30 work wires (Q870). If spliced, these schedules lower six individual 52-work-wire peak runs to 51; they do not lower the whole-circuit peak because other runs in unextract and the other non-scan sections remain at 52.
- Exactness is checked over Boolean functions of all 840 interface inputs and independent HMR outcomes. The streamed KMX hash matched the remounted file. No KMB/KMX splice, candidate, or official verifier run was made.
- Reproducible data: out/dqiwidth/peak_parity_scratch_rematerialization_k128_s20.json and out/dqiwidth/long_peak_parity_scratch_components.json. Replayers/summarizer: out/dqiwidth/audit_peak_corrected_rematerialization_s20.py and out/dqiwidth/summarize_peak_parity_scratch_components.py.

### Gate status and next step

1. Exact local correction identity and scratch cleanup: PASS for two q862 lifetimes / six peak-run instances.
2. Marginal cost: PASS at 616 mean T per freed work wire; direct expansion is over budget.
3. Complete width-12 schedule across all six non-scan sections: NOT PASSED; global Q remains 892.
4. Next screen: search exact nonlinear source factors for the remaining product residuals outside the live affine q/bit span, requiring an explicit compute/use/uncompute schedule within 887 mean T per wire. Continue tracking the uncovered peak runs separately; stop counting any local option as global width until every required run is covered.

### Resource log

- The cap-14 FIFO replay took 183.80 s; parent peak RSS 2,142,584 KiB and KMX-converter child peak RSS 2,970,320 KiB. Its complete KMX stream hash matched the source serialization.
- The cap-16 replay from the restored KMX took 138.92 s and peaked at 2,134,040 KiB RSS. The cap-20 replay took 137.16 s and peaked at 2,134,148 KiB RSS. Each used one local CPU process; no GPU, Colab, or official verifier.
- The schedule summarizer wrote 128,511 bytes. At 15:54 UTC, / was 99% used with 1.4 GiB free; /mnt/storage/vqcc_scratch had 863 GiB free. No large KMX was written to /.

## 2026-11-08 16:08 UTC — cached q-wire pair factors add no rematerialization options

- For each of the 124 clear/restore edge failures left by the cap-20 affine-factor screen, searched the exact products of current q-wire values already interned in the symbolic product cache. This covered 58 clear edges and 66 restore edges, containing 38,661 unresolved factor instances.
- None matched an existing q-wire pair product; the result remains two exact q862 schedules covering six unextract peak runs, with no additional interval. This is a bounded negative: it does not test newly formed q-wire products, q-bit or bit-bit products, or nonlinear factors represented as XORs of product terms.
- Result and summary: out/dqiwidth/peak_pair_factor_sources_k128.json and out/dqiwidth/peak_pair_factor_source_summary.json. The audit source is out/dqiwidth/audit_peak_pair_factor_sources.py; summarizer is out/dqiwidth/summarize_peak_pair_factor_sources.py.
- Resource: one local CPU full symbolic replay plus edge pair lookups took 303.86 seconds and peaked at 2,134,392 KiB RSS. The full JSON is 1,594,429 bytes. At 16:08 UTC, / had 1.3 GiB free and the scratch submount had 863 GiB free. No candidate or verifier was used.

### Updated next step

Try exact Boolean-ANF matching of residual factors against newly formed current q-wire pair products under a strict expression-term cap. If that bounded search has no sub-887-T option or cannot cover the remaining peaks, close this local factor family and return to the uncovered-run search.

## 2026-11-08 16:28 UTC — bounded new q-pair ANF search adds no spill

- Replayed the current base KMX from `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/cd71c482.kmx`; the completed stream hash matched `a1cd8aa777442287525072ec3f5681885c6d801f19379ce842a1e4c2bc56f03a`. For the 124 clear/restore edge probes from the 68 price-qualified long-write candidates, expanded residual factors and distinct current q-wire values into exact Boolean ANF, then matched against newly formed products of q-wire pairs. Caps were 512 terms per expression/product and 16,384 monomial-pair operations per product. No exact pair match was found.
- Coverage is bounded: only 42/124 edge probes had any expandable target. Summed over those probes, 2,617/37,115 unique-per-edge target-factor expressions and 4,120/36,805 unique-per-edge q-wire values expanded within the caps; 226,767 q-pair products were fully checked. Cap rejections included 5,309 target product-term, 29,189 target product-pair, 17,955 q-value product-term, 14,226 q-value XOR-term, 504 q-value product-pair, 6,376 q-pair product-term, and 77 q-pair product-pair limits. The other 82 probes had no expandable target. These are unresolved cases, not negatives. The zero-hit result adds no exact correction recipe or sub-887-T-per-wire option.
- The prior two q862 parity-scratch schedules remain the only exact passes in this long-write family: six unextract peak-run instances, 616 mean T per freed wire, and no global peak reduction. The bounded new-pair family is closed at these caps and does not cover the remaining peak runs. No KMB/KMX candidate was spliced and no official verifier was run.
- Artifacts: `out/dqiwidth/audit_peak_new_pair_factor_sources_k128.py` and `out/dqiwidth/peak_new_pair_factor_sources_k128.json` (1.65 MB). The first attempt stopped at the initial ANF lookup after about 163 seconds because the lookup compared a mutable `set` with a `frozenset`; it yielded no evidence. After normalizing the lookup key, the full replay completed in 431.17 seconds with 2,152,180 KiB peak RSS. CPU only, one local process; no GPU/Colab. At 16:28 UTC `/` had 1.2 GiB free and scratch had 863 GiB free.

### Updated next step

Return to the uncovered peak-run search. Reconcile the known exact rematerialization options with the per-run work-value histories and prioritize the 975 of 1,297 non-scan 52-work-wire runs still uncovered by the cap-64 rematerialization family. Start with the long extract/unextract windows and phase-heavy unextract cases; require an exact multi-output compute/use/uncompute schedule and price it against the 887 mean-T-per-wire allowance. Keep the global width gate open until every section's maximum is reduced.

## 2026-11-08 16:41 UTC — single-CCX spills at three long convert peaks resist bounded correction

- The peak ledger identifies three uncovered long convert runs at 17,839,854–18,115,613, 18,163,212–18,534,966, and 18,609,902–18,885,585. The same 11 one-CCX lifetimes each intersect all three runs; their producers invert exactly at the clear edge, but the controls have changed by their later first-use edges. The longest run has 25 dormant wires; the other two have 35 each. The saved stable-XOR, separate-boundary, and direct-product recipes find no removable target in these runs.
- Replayed the full current KMX and computed each of the 11 exact restore residuals at its first-use edge, with all interface inputs and HMR outcomes symbolic. No residual is affine in current q/bit wires. Then used the existing exact Boolean-product factorer for q/q, q/bit and bit/bit products of affine q/bit parities; all 11 fail with a linear remainder outside the available live affine span. Thus these single-CCX lifetimes add no exact restore schedule in this bounded family. This does not rule out a larger multi-output rewrite of convert/unconvert.
- Artifacts: `out/dqiwidth/audit_long_convert_affine_restore_residuals.py` and `out/dqiwidth/long_convert_affine_restore_residuals.json`. Two full replays took 106.27 and 101.80 seconds wall, peaking at 2,127,856 and 2,146,416 KiB RSS. Local CPU only; no GPU/Colab. At 16:41 UTC `/` had 3.6 GiB free and scratch had 863 GiB free. No KMB splice, candidate, or official verifier run.

### Updated next step

Move the exact multi-output search to the uncovered unsynthesis and unextract runs, where phase/measurement dependencies are the main constraint. First rank run families by repeated value histories and identical gate contexts; attempt one shared compute/use/uncompute rewrite on a repeated family, and prove each changed region across all HMR outcomes before counting width or T savings.

## 2026-11-08 16:47 UTC — repeated q887 unsynthesis lifetime has no bounded correction

- Ranked the 70 uncovered unsynthesis and 489 uncovered unextract peak runs by repeated rematerialization histories. In unsynthesis, q887's same nine-write CX/X sequence intersects 66 of 70 uncovered runs. In unextract, several one-CCX histories each repeat across 33–34 uncovered runs; these are the next target family. The dormant next touches are mostly CX in unsynthesis, while unextract includes substantial CZ/Z and CSWAP use.
- Replayed the full KMX for the q887 clear edge (after line 7,961,089) and restore edge (before line 53,337,053), symbolically tracking interface inputs and HMR outcomes. The sequence fails to clear q887 exactly. Neither its clear residual nor its restore residual has an affine q/bit recipe, and the exact product factorer finds no correction from products of affine q/bit parities; both return `linear_remainder_outside_live_affine_span`. This closes the bounded q887 correction attempt, not arbitrary multi-output recomputation.
- Artifact: `out/dqiwidth/audit_unsynthesis_q887_restore_residuals.py` and `out/dqiwidth/unsynthesis_q887_restore_residuals.json`. One full replay took 104.75 seconds and peaked at 2,140,428 KiB RSS on one local CPU process. No GPU/Colab, candidate, splice, or official verifier. At 16:47 UTC `/` had 3.6 GiB free and scratch had 863 GiB free.

### Updated next step

Check the four most repeated one-CCX q847/q849/q868/q869 lifetimes in unextract. Compute exact clear and restore residuals at their edges, search affine and bounded parity-product corrections, and test whether any pass can be scheduled together across their repeated peak runs without source conflicts.

## 2026-11-08 17:03 UTC — repeated unextract clears work; restore corrections remain unresolved

- For the four repeated one-CCX histories, exact clear-edge residuals are affine and can be corrected with two CX each: q847 uses q768/q854, q849 q576/q862, q868 q528/q871, and q869 q672/q886. Each lifetime intersects 38 unextract peak runs. The producers themselves are one CCX, so the candidate clear plus later replay costs 14 mean T per value before any restore correction.
- At the restore edges, none of the four residuals has an affine recipe. Raising the exact product factorer's atom cap from 1,024 to 4,096 still produced no correction: q847 has 1,721 unresolved factor instances; q849/q868/q869 have 10/12/6 factors outside the current live affine span. The exact ANF match against newly formed q-wire pair products (512-term and 16,384-operation caps) found zero matches among 824,712 checked q-pair products. Coverage remains limited: only 29/1,714 q847 factor expressions and 1/10, 1/12, 1/6 expressions for q849/q868/q869 expanded under the caps. These restore cases remain unresolved; no combined schedule or width reduction is claimed.
- These four lifetimes overlap the lead's Sol-C reverse-normalization group spans in unextract: q847 overlaps group 1, q869 group 3, q849 group 5, and q868 group 6, as listed in `/workspaces/dfthc_work/lead2/relay/solc_norm_primitives_1153/SOLC_NORM_REPORT.md`. The tested corrections were not spliced into those groups; any later port needs coordination with the group rewrite.
- Artifact: `out/dqiwidth/audit_unextract_repeated_single_ccx_residuals.py` and `out/dqiwidth/unextract_repeated_single_ccx_residuals.json`. The first run stopped after about 85 seconds with a missing cached-pair helper and yielded no evidence. The corrected 4,096-atom replay took 106.16 seconds (peak RSS 2,129,852 KiB); the targeted new-pair ANF replay took 114.80 seconds (2,138,128 KiB). Local CPU only, no GPU/Colab. At 17:03 UTC `/` had 3.4 GiB free and scratch had 863 GiB free. No KMB splice, candidate, or official verifier run.

### Updated next step

Keep the four exact clear formulas as local components, but leave them unpriced as a full spill schedule until the restore residuals can be synthesized. Continue ranking uncovered unextract and unsynthesis histories outside the Sol-C group spans, then test the next repeated family with exact edge residuals and all-outcome checks.

## 2026-11-08 17:08 UTC — unextract phase-flag family clears but has no bounded restore formula

- Checked q853/q854/q871, a shared CX-only producer family repeated across 11 unextract peak runs per wire. Each inverse sequence clears its target exactly at the start edge. The first subsequent use is an outcome-conditioned Z (`b98637`, `b98639`, or `b98638`), so restoring before that gate would preserve the original phase if an exact restore formula were available.
- At the restore edges, no residual is affine in current q/bit values and the exact product factorer finds no recipe from products of affine q/bit parities. Exact ANF matching of unresolved factors against new q-wire pairs found no matches. Under the 512-term cap, 72/89, 70/87, and 50/65 unique-per-edge target factors expanded for q853/q854/q871; only 84/867 q-wire functions expanded per edge, and 3,486 pair products were checked per target. The q-pair search coverage is low, so the remaining factors are unresolved rather than negative. No width reduction is claimed.
- Artifacts: `out/dqiwidth/audit_unextract_phase_flag_residuals.py` and `out/dqiwidth/unextract_phase_flag_residuals.json`. Full replay took 118.28 seconds and peaked at 2,146,652 KiB RSS, one local CPU process. No GPU/Colab, KMB splice, candidate, or verifier. At 17:08 UTC `/` had 3.2 GiB free and scratch had 863 GiB free.

### Updated next step

Apply the same edge-residual screen to the next repeated unextract flag family q868/q875/q878, whose first later uses are outcome-conditioned Z gates and which also lies outside the Sol-C reverse-normalization spans. If restore coverage remains poor, stop this repeated phase-flag family and return to section-level arithmetic scheduling.

## 2026-11-08 17:12 UTC — second unextract phase-flag family also lacks restore coverage

- Replayed q868/q875/q878, another CX-only history family crossing 11 unextract peak runs per wire. All three inverse sequences clear exactly. Their first later uses are `Z q868 if b98418`, `Z q875 if b98417`, and `Z q878 if b98419`; restore corrections would need to land before these phase gates.
- No restore residual has an affine q/bit or bounded product recipe. Exact new-pair ANF matching found zero hits, but covered little: 44/63, 56/69, and 62/70 unique-per-edge target factors expanded for q868/q875/q878; just 36/867 q-wire functions expanded at each edge and 630 pair products were checked per target. The uncovered factors remain unresolved, not negative. No width schedule was emitted.
- Artifact: `out/dqiwidth/audit_unextract_phase_flag_family2_residuals.py` and `out/dqiwidth/unextract_phase_flag_family2_residuals.json`. Full KMX replay took 116.49 seconds and peaked at 2,147,496 KiB RSS on one local CPU process. No GPU/Colab, candidate, splice, or official verifier. At 17:12 UTC `/` had 3.2 GiB free and scratch had 863 GiB free.

### Updated next step

Stop extending the same phase-flag residual family at these caps. Revisit the mission's first deliverable: reconcile the symbolic occupancy profile with exact backward union-liveness at every line and section boundary, then use that verified demand profile to search schedules that reduce every non-scan section peak.

## 2026-11-08 17:36 UTC — current work-value union-liveness reconciled to occupancy

- Re-read `prompt_dqiwidth.md`, the newest-first `LEAD_TO_AGENT.md`, and this mission section. The latest lead note remains 14:43 UTC; the prior `exact128` artifacts cited in Sol-A's report are absent from this checkout and were based on a different KMX. Re-derived the current-base demand profile instead of carrying those old line offsets forward.
- First ran `out/dqiwidth/audit_current_peak_profile_consistency.py` against the current KMX SHA-256 `a1cd8aa777442287525072ec3f5681885c6d801f19379ce842a1e4c2bc56f03a`. All seven section histograms and all 1,298 peak runs agree with the exact next-touch ledger: occupancy, per-run work-wire sets, dormant sets, last writes, and next-touch lines. The ledger check took 0.84 s.
- Added `out/dqiwidth/audit_current_syntactic_union_liveness.py`. It versions each work-qubit value at every target write, includes every q operand read (including phase gates, HMR, targets, and controls), unions conditional use sites across outcomes, and intersects each live version with the existing exact symbolic nonzero spans. This produces exact syntactic value demand at every KMX line, all 1,298 peak runs, and all section boundaries. It does not Boolean-minimize dependencies or certify a register-allocation rewrite.
- The key negative is stronger than “a dormant wire is used later”: **all 52 nonzero work values are operand-live throughout every line of all 1,297 non-scan 52-wire peak runs**. The scan's 40 occupied work values are also live throughout its peak run. Consequently ordinary dead-value deletion or reuse cannot lower any section maximum; any gain must change a value representation, move cleanup/measurement, or use a separately proved borrowed wire. The global peak remains Q892; no candidate or verifier run exists.
- Section profile (the peak-line count equals the number of lines at that section's occupancy maximum):

  | Section | Peak runs | Peak lines | Max live nonzero work values | Mean live nonzero work values across section |
  |---|---:|---:|---:|---:|
  | extract | 99 | 155,145 | 52 | 26.805 |
  | synthesis | 1 | 1,341 | 52 | 35.974 |
  | convert | 159 | 2,810,225 | 52 | 45.565 |
  | scan | 1 | 23,553,940 | 40 | 40.000 |
  | unconvert | 315 | 2,436,929 | 52 | 45.902 |
  | unsynthesis | 103 | 114,977 | 52 | 37.706 |
  | unextract | 620 | 396,281 | 52 | 43.768 |

- Exact nonzero work-value demand counts after section boundaries are extract `0→1`, synthesis `1→13`, convert `13→40`, scan `40→40`, unconvert `40→20`, unsynthesis `20→1`, and unextract `1→0`; the corresponding wire identities and boundary line numbers are in `current_syntactic_union_liveness.json`. This is syntactic future operand demand, not a claim that all those functions are algebraically independent.
- Artifacts: `out/dqiwidth/current_syntactic_union_liveness.json` (section histograms and boundary sets), `out/dqiwidth/current_peak_syntactic_union_liveness.json` (per-run line minima/maxima and per-wire live intervals, 15,317,875 bytes), and `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/current_work_value_live_intervals.tsv.gz` (6,035,896 nonzero demanded work-value intervals, 33,887,833 bytes). Source KMX hash matches the existing symbolic profile.

### Gate status and next step

1. Current-base all-892 conservative symbolic occupancy profile: **PASS / reproduced**. Current-base exact syntactic work-value union-liveness at every line and section boundary: **PASS**. Semantic Boolean-dependency minimization: **NOT ESTABLISHED**.
2. Plain dead-value reclamation at the 52-work-wire peaks: **CLOSED NEGATIVE**; every occupied work value is live for the entire peak run.
3. Complete width-12 schedule and global Q reduction: **NOT PASSED**; current global Q remains 892.
4. Use the exported value intervals to constrain the next exact multi-output compute/use/uncompute search. Prioritize extract, convert, unconvert, and unsynthesis, where the existing optimistic per-run union of proven rewrite families plus zero-borrow candidates reaches at most 10, 10, 9, and 6 targets respectively. Any new schedule must cover every peak run in each section, compose with Sol-C's reverse-normalization groups and dqi-scan's line ranges, and stay within 887 mean T per freed wire.

### Resource log

- Current-profile/ledger consistency check: one local process, 0.84 s wall, streaming source hash; no candidate or verifier.
- Full KMX work-value liveness replay: one local CPU process, 96.244 s wall (92.114 s user, 0.468 s system), peak RSS 619,352 KiB. It streamed the 60,858,577-line, 825,561,126-byte source; 13,744,130 distinct work-q operand incidences were read and 6,224,360 work-target versions closed. The compressed interval ledger was written to scratch; the peak-run detail JSON is 15.3 MB in `out/`.
- At 17:33 UTC, `/` had 3.0 GiB free and `/mnt/storage/vqcc_scratch` had 862 GiB free. No GPU/Colab, KMB splice, or official verifier was used.

## 2026-11-08 17:58 UTC — optimal shared boundary basis adds no spill targets

- Tested whether the separate greedy entry/exit bases in `peak_boundary_reconstruction.json` missed a better multi-wire affine re-encoding. Replayed the current `cd71c482` KMX and considered all 1,298 maximum-occupancy intervals. For each interval, the candidate set is the nonzero work values that are unchanged and have no q-operand use anywhere inside the interval.
- At each endpoint, quotiented candidate values by the current interface q values, nonzero classical-bit values, constant one, and noncandidate work values. Computed a maximum common independent set of the entry and exit binary linear matroids, extended it to endpoint bases, and retained the union. Every target outside that union has exact X/CX entry and exit recipes; each recipe was replay-checked against the symbolic functions. This permits multiple candidate wires to serve as shared sources while keeping all cleared wires unused inside the interval. The symbolic model includes arbitrary interface inputs and independent HMR outcomes; insertion boundaries must be unconditional.
- Result: the optimal shared-basis choice matches, but never improves, the older greedy count on every run. Per-section max clearable counts are extract `6`, synthesis `0`, convert `8`, scan `0`, unconvert `7`, unsynthesis `6`, and unextract `14`. Runs with any exact endpoint spill are `5/99`, `0/1`, `45/159`, `0/1`, `99/315`, `33/103`, and `191/620`; only six unextract runs reach 12. This closes the affine multi-output endpoint re-encoding family at these exact candidate boundaries; nonlinear re-encoding or rewrites that change gates within a peak remain open. The all-section width target and global Q reduction remain unmet.
- Artifact: `out/dqiwidth/audit_peak_joint_boundary_basis.py`; result `out/dqiwidth/peak_joint_boundary_basis.json` (3,314,327 bytes), with 1,298 runs and source KMX SHA-256 `a1cd8aa777442287525072ec3f5681885c6d801f19379ce842a1e4c2bc56f03a`. The exact hash of the streamed KMX matched the profile and prior proof.
- No KMB/KMX splice, candidate, or official verifier run. No candidate is ready.

### Updated next step

Move beyond endpoint XOR re-encoding: seek a shared nonlinear recomputation or measurement/phase schedule that changes how work values are represented during the peak, starting with the uncovered extract, convert, unconvert, and unsynthesis intervals. Require an all-outcome exact proof and a cost within 887 mean T per freed wire; preserve disjointness from Sol-C reverse-normalization edits and dqi-scan ranges.

### Resource log

- 2026-11-08 17:58 UTC: the corrected full replay used one local CPU process for about 140 seconds wall; peak RSS was not captured. A first replay stopped at an interval inside a condition stack after about 99 seconds, before writing output; the corrected pass skipped those unsafe insertion boundaries and completed all 60,858,577 lines. Combined KMX reads were local scratch only; no GPU/Colab, candidate, or verifier. `/` had 3.0 GiB free and `/mnt/storage/vqcc_scratch` had 862 GiB free. The latest lead file was unchanged since the 14:43 UTC outage notice; the prior 15:54 entry confirms the remounted KMX/profile hashes and readability.

## 2026-11-08 18:29 UTC — candidate-aware q-pair recipe adds one local unconvert spill

- Extended endpoint reconstruction so a dormant target can use q-pair CCX features built from other retained work values, then selected a conflict-free target set. Each target is excluded from its own source list; the baseline-cleared affine targets are also excluded as sources. The deterministic greedy selection is valid but not a proof of the maximum possible set. Product search is bounded to q-pair features exposed in a target's symbolic expression; it does not cover bit-controlled or higher-degree products.
- The full symbolic replay found one additional exact spill: unconvert peak run 314, lines `47,445,974–47,537,364`, clears q855 using `CCX q143 q883 q855` at entry and the same CCX at exit. q855 and q883 are both dormant and operand-untouched across the interval; q883 remains retained. The formulas were checked against the exact symbolic q/bit state at both endpoints for arbitrary interface inputs and all HMR outcomes. Added cost is 2 CCX = **14 mean T** for one work wire, below the 887 T/wire local allowance.
- This raises the number of unconvert peak runs with at least one local spill from 99/315 to 100/315, but does not increase the section's maximum spill count (still 7) or lower its Q892 section peak. No all-section Q reduction or candidate is ready. Other sections gain no targets over the affine boundary results. The output's greedy local choices sum to +14 mean T across all peak intervals; cross-agent splice compatibility has not been checked.
- Artifact: `out/dqiwidth/audit_peak_candidate_quadratic_reencoding.py`; result `out/dqiwidth/peak_candidate_quadratic_reencoding.json` (2,115,812 bytes), covering 1,298 peak runs for source KMX SHA-256 `a1cd8aa777442287525072ec3f5681885c6d801f19379ce842a1e4c2bc56f03a`.
- No KMX/KMB splice, candidate, official verifier, GPU, or Colab run.

### Updated next step

Check whether the q143·q883 identity for q855 recurs at neighboring unconvert peak intervals, and rank other candidate-aware pair features by repeated exact support. Keep every new recipe conflict-free and under 887 mean T per cleared wire; require coverage of every section maximum before counting a global width gain. Coordinate the unconvert splice against dqi-scan's line ranges before any combined artifact.

### Resource log

- 2026-11-08 18:29 UTC: completed one full 60,858,577-line symbolic replay in about 497 seconds wall on one local CPU process; peak RSS was not captured. The first exact-conflict-selection attempt was interrupted after about 125 seconds without output; the completed version switched to deterministic valid greedy schedules and made no maximality claim. The completed JSON is 2.1 MB. At 18:29 UTC `/` had 3.0 GiB free and `/mnt/storage/vqcc_scratch` had 862 GiB free. No GPU/Colab, candidate build, KMX splice, or official verification.

## 2026-11-08 18:36 UTC — q855 boundary splice context confirmed in the KMX stream

- The exact producer is already `CCX q883 q143 q855` at line `47,445,206`; its next q855 operand is `CX q855 q888` at `47,445,207`. The saved work-touch index shows no q855 operand touch again until line `47,537,511`, after the 91,391-line peak interval. The proved entry clear is immediately before peak start `47,445,974`; restoration is immediately after peak end `47,537,364`, before later q883 phase gates and the q855 use.
- The neighboring unconvert peak run 310 already has a zero-T affine q855 recipe (five wires clearable there); runs 311–313 touch q855 inside their peak intervals and cannot use this dormant-target spill. The candidate-aware q-pair result therefore adds only run 314 and does not cover a repeated section-wide pattern.
- This gate-context check confirms the intended splice locations, but no KMX was written. The all-section maximum remains Q892; no global gain is claimed.
- Resource: 2026-11-08 18:34–18:36 UTC, read the saved profile/result JSON and streamed the 825 MB scratch KMX through line 47,537,514 to print selected lines (29.1 s wall, one local CPU process). A short lookup in the saved work-touch index confirmed q855's operand gap. No GPU/Colab, KMX splice, candidate, or verifier.

### Updated next step

Treat the q855 pair recipe as an exact local component (+14 mean T for one interval). Continue the broader multi-output search on uncovered extract, convert, unconvert, and unsynthesis histories; prioritize new identities that recur across enough peak intervals to reduce a section maximum. Keep the dqi-scan unconvert range conflict open until its splice boundaries are available.

## 2026-11-08 18:46 UTC — q-pair support is isolated; repeated unconvert peaks remain uncovered

- Reconciled the exact endpoint-recipe result against the current work-value touch ledger and checked its source KMX hash. Among all 1,298 peak runs, the only selected recipe using a CCX q-pair is q855 in unconvert run 314, with q143·q883 used once at entry and once at exit. No repeated q-pair identity was found across other peak intervals; this is a ranking of the bounded target-supported q-pair search, not a proof against arbitrary nonlinear schedules.
- Prioritized the long uncovered unconvert runs 7–9 (lines `43,241,627–43,329,113`, `43,332,377–43,412,817`, and `43,482,642–43,563,082`; lengths 87,487, 80,441, and 80,441). Each has the same 23 dormant work wires and identical per-wire last-write / next-touch records. Their next touches are 21 CX, one CSWAP, and one CCX. The saved endpoint search selected no spill for any of these runs (23 candidates each; zero affine removals and zero quadratic additions). This closes only the current endpoint affine and bounded target-supported q-pair families for these intervals.
- Joined the existing 317 exact single-write retiming proofs against the eight longest uncovered windows in extract, convert, unconvert, and unsynthesis. None applies to extract run 14, convert runs 152/154/156, unconvert runs 7/8/9, or unsynthesis run 99. These windows remain open to multi-write/shared recomputation; this is not a global impossibility result.
- The q855 local recipe remains +14 mean T for one unconvert interval, below the 887 T/wire price, but it leaves the section maximum at seven locally clearable targets and the global circuit at Q892. No complete width schedule or candidate is ready.
- Reproduction: `out/dqiwidth/audit_repeated_unconvert_peak_history.py`; result: `out/dqiwidth/repeated_unconvert_peak_history.json`, which records all 23 per-wire histories and confirms the profile, endpoint result, and streamed KMX have SHA-256 `a1cd8aa777442287525072ec3f5681885c6d801f19379ce842a1e4c2bc56f03a`.
- Resource: 2026-11-08 18:46 UTC, one local CPU process streamed the 825,561,126-byte KMX for SHA-256 and read the saved CSV/JSON ledgers (0.648 s wall, 116,520 KiB peak RSS); it did not replay the circuit. `/` had 2.9 GiB free and scratch had 862 GiB free. No GPU/Colab, KMX splice, candidate, or official verifier was used.

### Updated next step

Move to the next uncovered long convert/extract and unsynthesis histories. Screen exact repeated producer schedules and shared nonlinear recomputation against all-outcome endpoint states; reject local patterns that cannot reduce the respective section maximum or exceed 887 mean T per freed wire. Keep the q855 component separate until dqi-scan's unconvert splice ranges are available.

## 2026-11-08 19:36 UTC — section-span affine and target-product screen closes with no width gain

- Extended the endpoint replay across each entire section peak span, rather than individual peak runs. Candidate work wires had to remain nonzero and operand-untouched throughout the span, with safe zero-condition insertion boundaries at both ends. The replay verified exact q/bit endpoint identities for arbitrary interface inputs and all HMR outcomes and independently checked every candidate touch.
- Synthesis, convert, scan, and unconvert expose 27, 13, 28, and 13 candidate wires, respectively; exact common affine ranks equal those counts. None has a target-supported single q-pair or bit-product recipe that both restores the endpoint and satisfies source-conflict and T-cost constraints. Extract, unsynthesis, and unextract have no nonzero work wire untouched across their complete peak spans. The initial scan candidate q846 was already zero at the first endpoint and is excluded; it is not a width reduction.
- Therefore this bounded whole-span affine plus target-supported product family adds no section-wide spill schedule and does not reduce the overall Q892 peak. It closes only these exact endpoint and product families; it does not establish impossibility for intermediate multi-output recomputation or narrower per-run schedules. The local q855 unconvert option remains separate and still does not lower the section maximum.
- Reproduction: `out/dqiwidth/audit_peak_span_joint_boundary_basis.py`; exact output: `out/dqiwidth/peak_span_joint_boundary_basis.json`, covering all 60,858,577 KMX lines with source SHA-256 `a1cd8aa777442287525072ec3f5681885c6d801f19379ce842a1e4c2bc56f03a`.
- Resource: 2026-11-08 19:36 UTC, one local CPU process, 170.652 s wall, peak RSS 3,442,872 KiB for the exact replay; a preceding corrected affine replay took 164.652 s and 2,160,104 KiB. Two earlier exploratory runs were invalid and discarded (candidate touched within span; then opaque symbol IDs compared across a section rebase). At 19:36 UTC `/` had 2.9 GiB free and scratch had 862 GiB free. No GPU/Colab, candidate build, KMX splice, or official verifier was used.

### Updated next step

Search genuinely intermediate multi-output recomputation and measurement-phase schedules across the long-lived repeated convert/unconvert cohort. For extract, unsynthesis, and unextract, use narrower peak-run or gap intervals because no nonzero work wire stays dormant over each full section peak span. Require all-outcome endpoint replay, per-wire T cost below 887 mean T, and enough compatible coverage to lower the section maximum before claiming a gain. Preserve q855 separately pending dqi-scan's unconvert splice ranges.

## 2026-11-08 20:03 UTC — target-only HMR phase moves add 19 exact convert components

- Extended the HMR search to lifetimes where the measured work wire is updated after the peak, but is never used as a control: every q operand touch between its last pre-peak write and its HMR is an X/CX/CCX target write. For unconditional HMR and clean condition-stack boundaries, used the exact X-basis identity `M_m X^h = (-1)^(m h) M_m`; move HMR to just after the pre-peak write, replace each `CX control→q` by `Z control if b_temp` at the original gate location, and copy `b_temp` to the original outcome bit at the old HMR.
- The current KMX yields 19 such intervals, all in convert, each with one target CX and an unconditional matching HMR. All 19 have no q control/phase/swap uses in the interval, depth-zero move/HMR boundaries, a dead temporary bit, and an exhaustively checked all-control/all-outcome phase identity. Each frees one work wire across its listed peak, replaces one CX by one conditional Z, adds two classical copy gates, and adds zero mean T.
- These runs overlap the existing direct-HMR family: their combined count reaches at most 11 targets in a convert peak run, across 28/159 runs. This raises no section-wide maximum to 12, leaves most convert peaks uncovered, and does not affect other sections. Overall Q remains 892; this is not a complete schedule or candidate.
- Artifact: `out/dqiwidth/audit_target_only_hmr_phase_retime.py`; exact records and gates: `out/dqiwidth/target_only_hmr_phase_retime.json`, tied to KMX SHA-256 `a1cd8aa777442287525072ec3f5681885c6d801f19379ce842a1e4c2bc56f03a`. The broader filter considered 10,139 structural HMR lifetimes; exactly these 19 passed the target-only/unconditional phase-rewrite family. It excludes q-control reads, conditional HMRs/target gates, resets, and swaps.
- Resource: 2026-11-08 20:03 UTC, one local CPU process, 29.589 s wall, peak RSS 267,292 KiB; read the 167 MiB q-touch ledger and streamed all 60,858,577 KMX lines. No KMX/KMB splice, candidate, official verifier, GPU, or Colab was used.

### Updated next step

Keep these 19 phase moves as exact local convert components. Continue screening repeated producer schedules/shared nonlinear recomputation for the uncovered convert and unconvert peaks, then use narrower windows for extract, unsynthesis, and unextract. The 887 mean-T cap is met here at 0 T, but cross-family/agent composition and the all-section width gate remain open; preserve q855 pending dqi-scan's splice ranges.

## 2026-11-08 20:04 UTC — repeated multi-write producer signatures do not yield a shared rematerialization

- Mined the exact target write histories already captured in `peak_rematerialization_proofs_k128.json`, normalizing each target q to a common destination. Across convert and unconvert there are 9 and 6 cross-target repeated multi-write signatures, respectively. Every one is just two identical `CX control→target` writes; none passes the saved exact clear/restore proof. Checked their recorded peak intervals pairwise: no same-signature targets are simultaneously in a peak, so these records do not form shared multi-output schedules.
- This closes only repeated identical two-CX producer histories in that bounded proof ledger. A target's control may change between the two writes, and the result does not rule out a new multi-output network using other intermediates. No all-section maximum changes; Q remains 892.
- Resource: 2026-11-08 20:04 UTC, read the saved proof JSON and grouped its recorded gate histories in under 1 second on one local CPU process; no KMX replay, candidate splice, verifier, GPU, or Colab.

### Updated next step

Continue with a distinct multi-output search on the long unconvert cohort (runs 7–9) and analogous convert windows: test whether multiple endpoint residuals share one exact nonlinear correction feature computed from current controls, including changed-control histories. For extract, unsynthesis, and unextract, retain narrower peak-run/gap boundaries. Require exact all-outcome endpoint identities, no dependency on removed targets, and a complete per-run coverage schedule before claiming width gain; keep q855 separate pending dqi-scan line ranges.


## 2026-11-08 20:58 UTC — compacting the repeated unconvert source/flag pairs needs broad corrections

- Traced the nine dormant work flags `q879,q863,q844,q851,q861,q886,q850,q883,q853` to their interface sources `q133,q134,q136,q137,q138,q139,q140,q141,q142`. Each has the exact entry relation `F_i=q18&x_i`, `S_i=x_i xor F_i`; the flag is copied to a data wire and XORed into its source before the peak. In runs 7–9 the nine sources are CX controls only, the nine flags are untouched, and all nine source-use intervals overlap. Thus a direct one-scratch-at-a-time cache cannot cover the overlapping use spans.
- Tested the compact encoding `(x_i,0)` with the original peak gates unchanged. The 1,024-lane arbitrary-boundary miter, with compact states decoded before comparison, finds 96, 45, and 44 differing endpoint wires in runs 7, 8, and 9. The sampled residual-function rank lower bounds are 24, 45, and 44; run 9 also changes q14 entering its terminal HMR at line 43,563,082 on some lanes. These are counterexamples to the unchanged-peak identity on arbitrary boundary assignments satisfying the nine source/flag relations, not a proof over the smaller reachable-state subset. The ranks describe this sample only; they neither rule out a reachable-subspace correction nor a new intermediate schedule.
- A gate-by-gate exact repair is clear: replace each original `CX S_i→t` by `CX x_i→t` plus `CCX q18,x_i→t`, and use one entry and one exit CCX per pair to encode/decode `(S_i,F_i)↔(x_i,0)`. KMX counts are 151–192 such source CXs per cleared wire in these windows, so the price is 1,071–1,358 mean T per wire including encoding, above the 887 T allowance. Keeping the nine cached `F_i` values instead needs nine concurrent work wires and saves no peak width. No valid-price schedule emerged.
- Artifact/reproduction: `out/dqiwidth/audit_unconvert_source_flag_reencoding_miter.py` and `out/dqiwidth/unconvert_source_flag_reencoding_miter.json`, 1,024 deterministic lanes, source SHA-256 `a1cd8aa777442287525072ec3f5681885c6d801f19379ce842a1e4c2bc56f03a`. The initial full-ANF implementation was stopped twice after roughly three minutes combined without producing a result; its output was not used. The bit-packed miter is a counterexample screen, not a universal certificate.

### Scratch-outage artifact audit

- Checked the artifacts around the lead's 14:30–14:41 UTC scratch disconnect. The K128 candidate prefilter completed at 14:28 UTC and its JSON parses with 4,362 candidates and the current source hash. The exact proof JSON was written at 14:30:31 UTC, overlapping the outage, so I reran the full proof from the remounted KMX with a separate output path. The rerun streamed all 60,858,577 lines and reproduced the historical proof JSON byte-for-byte after ignoring run metadata: 4,362 proofs, 368 passes, 3,994 failures, 102 added CCXs / 714 mean T. This validates the earlier bounded negative.
- The phase-prefix candidate and peak-entry JSONs were created at 13:33 and 13:37 UTC, before the outage; both parse and carry the current KMX hash. No other saved dqiwidth result written during the disconnect was found in the workspace inventory.
- Rerun artifact: `out/dqiwidth/audit_peak_rematerialization_k128_outage_rerun.py` and `out/dqiwidth/peak_rematerialization_proofs_k128_outage_rerun.json`. The KMX SHA-256 was independently rechecked against the lead/profile value before the replay. The old artifact remains unchanged.

### Resource log and updated next step

- 2026-11-08 20:48–21:02 UTC: the post-decode 1,024-lane miter JSON records 2.31 s and 13,820 KiB peak RSS; source-use count and JSON comparison took under 3 s. The two aborted ANF attempts used about 3 minutes combined; peak RSS was not captured.
- 2026-11-08 20:52–20:57 UTC: outage proof rerun took about 112 s on one local CPU; peak RSS was not captured. At 20:51 UTC `/` had 2.8 GiB free and scratch had 862 GiB free. No GPU/Colab, KMX/KMB splice, candidate, or official verifier was used.
- Keep q855 separate pending dqi-scan's splice range. For runs 7–9, do not pursue the unchanged-source compact encoding or per-use correction at the current price. Next screen narrower extract/unsynthesis/unextract intervals for an exact shared multi-output feature with fewer nonlinear target interactions, then recompute global run coverage before any width claim. Current global Q remains 892.

## 2026-11-08 21:51 UTC — narrow shared-history screen adds no new width; q18 remains unresolved

- Replayed the current KMX without section-edge rebasing through line 16,946,290, retaining 150,707 symbolic atoms and 138,450 exact product nodes. The target expression satisfies `q18 = q12 AND q95`; on 64 deterministic bit-packed assignments of independent initial q0–q839 values and independent HMR outcomes, q12 was zero in all lanes, q95 was one in 33 lanes, and q18 was zero in all lanes. This would have produced a concrete witness if any lane had q18=1, but the bounded sample is not a proof that q18 is unreachable. It does not justify removing the nine q18-dependent flags.
- Continued the saved-proof-ledger search on narrower extract, unsynthesis, and unextract peak intervals. Grouped exact-pass dormant target instances by normalized target-write sequence, then compared their saved exact boundary-value expressions. Extract has one two-target shared signature, but the targets' values differ; unsynthesis has none. Unextract has 22 shared-signature/run groups (10 with different boundary values, 12 with equal values, maximum three targets). The 12 exact duplicate-value pairs are already included in the prior affine/q-pair endpoint selections, so this found no additional removable target or new shared nonlinear feature. The current section maxima remain extract 6, unsynthesis 6, and unextract 14 local endpoint spills; these are still far from a complete all-peak schedule.
- Artifacts: `out/dqiwidth/audit_q18_unconvert_reachability.py`, `out/dqiwidth/q18_eval_native.c`, `out/dqiwidth/q18_unconvert_reachability.json`, `out/dqiwidth/audit_shared_producer_signatures_narrow_sections.py`, and `out/dqiwidth/shared_producer_signatures_narrow_sections.json`. Both symbolic outputs carry current KMX SHA-256 `a1cd8aa777442287525072ec3f5681885c6d801f19379ce842a1e4c2bc56f03a`.
- Resource: three no-rebase prefix replays with native product-DAG evaluation took 35.666, 35.753, and 35.162 seconds on one CPU; peak RSS was about 3.69 GiB per run. Two earlier Python DAG-evaluation attempts were interrupted after more than one and two minutes without a result; one full-prefix replay then failed at a progress-print `NameError`. The saved-proof-ledger audit took 0.169 s and 90,260 KiB RSS without replaying KMX. No KMX/KMB splice, candidate, official verifier, GPU, or Colab was used.

### Updated next step

Move beyond shared saved write histories and endpoint relations: target intermediate recomputation or a provable q18 reachability invariant, with the longest extract/unsynthesis peaks as the current bottlenecks. Any proposed family must reduce the maximum on every 52-work-wire section and stay within 887 mean T per freed wire; q855 stays separate pending dqi-scan's splice range. Current global Q remains 892.

## 2026-11-08 22:11 UTC — a concrete q18=1 state reaches unconvert run 7

- Extended the deterministic no-rebase probe to 64 batches of 64 assignments and stopped at the first witness (batch 50, lane 62; 3,264 assignments evaluated). The witness has 416 initial q wires set and 5,621 HMR outcome bits set among 11,416 HMRs through line 16,946,290. The independent scalar KMX replay agrees: after the terminal gate, `q12=q21=q93=q94=q876=q95=q18=1`; at unconvert run 7 entry, `q18=1`, three of the nine flags are nonzero, and all nine relations `F_i=q18&(S_i xor F_i)` hold.
- Applied the compact `(x_i,0)` encoding at this reachable modeled run-7 entry, replayed the original run-7 gates with the same outcomes (unspecified later HMRs set to zero), then decoded. The endpoint differs on 43 q wires and 0 classical bits. This is a concrete counterexample to treating these flags as zero or relying on the unchanged-peak compact encoding under the independent-outcome KMX transition model. It does not reject other intermediate rewrites. The earlier 64-lane zero sample is superseded; no all-input zero proof exists.
- Artifacts: `out/dqiwidth/q18_unconvert_reachability.json`, `out/dqiwidth/q18_unconvert_reachability_witness.txt`, and `out/dqiwidth/replay_q18_reachability_witness.cpp`. The symbolic and scalar replays use current KMX SHA-256 `a1cd8aa777442287525072ec3f5681885c6d801f19379ce842a1e4c2bc56f03a`.
- Resource: the latest 64-bit-batch prefix replay stopped at the first witness after 51 native product-DAG evaluations and took 512.956 s on one CPU, peak RSS 3,867,684 KiB. Including the five earlier no-rebase runs (35.666, 35.753, 35.162, 35.128, and 35.413 s), the six complete runs used 690.078 CPU-seconds total. Two scalar witness compile/replays took about 6 s combined; peak RSS was not captured. No KMX/KMB splice, candidate, official verifier, GPU, or Colab was used. Global Q remains 892.

### Updated next step

Drop the zero-flag shortcut and continue intermediate shared-feature/recomputation searches that can tolerate `q18=1`. Prioritize full coverage of extract and unsynthesis maxima, where current endpoint screens top out at six wires; require exact all-outcome endpoint replay and ≤887 mean T per freed wire. Keep q855 separate until dqi-scan's splice range is available.

## 2026-11-08 22:56 UTC — control-only affine wires give exact local spills, but not section coverage

- Continued the recorded extract/unsynthesis intermediate-rewrite search with `out/dqiwidth/audit_peak_control_affine_encoding.py`. It replays the current KMX with independent q0–q839 interface inputs and independent HMR outcomes. For every peak run, a candidate work wire must be used only as an X/CX/CCX control or Z/CZ/CCZ phase operand, and its entry value must equal an affine XOR of q wires untouched throughout the run. Both insertion edges must have an empty condition stack.
- Exact q-only aliases occur in 5/99 extract runs and 33/103 unsynthesis runs. Each candidate has one or two unchanged q sources and five CX-control uses; distributing that XOR through the CX gates, clearing at entry, and restoring at exit adds 0 mean T. The runs exactly coincide with runs already covered by the stable-XOR dormant-target family, so these are alternative targets rather than new run coverage. In 37/38 cases, a source is already a target in the saved per-run exact-family union. The exception is unsynthesis run 1, where `q891=q23` on lines 47,770,094–47,770,098; it can be added to the four saved targets there, raising that interval's optimistic count from four to five. This remains a local component, not a section-wide width reduction.
- The clearest local schedule for that exception is `CX q23 q891` before line 47,770,094; replace the five `CX q891 -> target` controls with `CX q23 -> target`; then apply `CX q23 q891` after line 47,770,098. q23 is untouched across the run, the symbolic equality is exact for every interface assignment and HMR outcome, and the peak drops from 52 to 51 work wires for those five lines at 0 added mean T. No KMX splice was made.
- Extending the affine source basis to stable classical bits produced no bit-dependent aliases in the same candidate family (`audit_peak_control_qbit_affine_encoding.py`). A direct q-pair feature pass and a larger parity-product pass also found no new candidate. The latter checked 280 extract and 464 unsynthesis control-only CX targets: it skipped the 5 and 33 q-affine cases, rejected 201 and 405 targets above the 128-product-atom cap, and found no exact formula among the remaining 74 and 26 targets. Its bounded class admits products of affine parities with support at most four per factor and at most 128 q-pair features; it does not rule out the high-complexity rejected targets.
- Artifacts: `peak_control_affine_encoding.json`, `peak_control_qbit_affine_encoding.json`, `peak_control_quadratic_encoding.json`, and `peak_control_parity_product_encoding.json`, all under `out/dqiwidth/`; the replay sources are `audit_peak_control_affine_encoding.py`, `audit_peak_control_qbit_affine_encoding.py`, `audit_peak_control_quadratic_encoding.py`, and `audit_peak_control_parity_product_encoding.py`. Every completed artifact names current-base SHA-256 `a1cd8aa777442287525072ec3f5681885c6d801f19379ce842a1e4c2bc56f03a`.
- Global Q remains 892, the six other 52-work-wire section maxima remain, and no candidate is ready. No official verifier, KMB/KMX splice, GPU, or Colab was used.

### Resource log

- 2026-11-08 22:25–22:26 UTC: q-only control-alias replay, one CPU process, 85.876 s wall and 2,127,556 KiB peak RSS.
- 2026-11-08 22:34–22:35 UTC: stable-classical-bit extension, one CPU process, 89.313 s wall and 2,127,688 KiB peak RSS.
- 2026-11-08 22:39–22:41 UTC: direct q-pair pass, one CPU process, 97.323 s wall and 2,127,796 KiB peak RSS.
- 2026-11-08 22:48–22:53 UTC: parity-product screen. The superseded 32-atom-cap pass took 106.463 s / 2,128,184 KiB; the final 128-atom-cap pass took 122.521 s / 2,127,792 KiB. The five measured complete passes used 501.496 CPU-seconds total. Two preliminary parity attempts produced no evidence: one stopped on a label-handling error and one was interrupted after about 65 seconds without progress; their peak RSS was not captured.
- At 22:56 UTC, `/` had 2.6 GiB free and scratch had 861 GiB free. The source KMX and saved candidates were not changed.

### Updated next step

Continue beyond stable endpoint aliases and low-degree control substitution. Target the uncovered long extract peak (2,945,835–3,075,010) and the uncovered unsynthesis runs with a multi-write/shared-intermediate recomputation search; include control values with complex symbolic histories, but require a compact exact gate network, clean unconditional splice boundaries, all-outcome equality, and added cost at or below 887 mean T per freed wire. Keep the q855 unconvert component separate pending dqi-scan's splice range. Global Q remains 892.

## 2026-11-08 23:16 UTC — defer/rebuild at the next use frees q889 across the long extract peak

- Read the current mission prompt and newest lead entry at session start; `LEAD_TO_AGENT.md` has not changed since its 14:43 UTC outage notice. The scratch drive is mounted. The KMX SHA-256 (`a1cd8aa…f03a`) matches the symbolic-profile source hash.
- Added `out/dqiwidth/audit_dynamic_affine_control_encoding.py` and `out/dqiwidth/peak_dynamic_affine_control_encoding.json`. The fixed-recipe affine screen found no control-only spill: its only entry-affine work target is q889 at value zero before its first peak write, and q889 is then written as `CCX q112 q88 q889`.
- A separate exact delayed-producer check found a local width-1 option. Replace lines 2,945,835–2,945,836 (`CCX q112 q88 q889; CX q889 q13`) by `CCX q112 q88 q13`, leaving q889 zero. No q889 operand occurs again through the peak end at line 3,075,010. Immediately before its first later use at line 3,077,822 (`CX q889 q871`; followed by `HMR q889 b101295`), restore it with `CCX q112 q88 q889`.
- Exact symbolic replay gives q889=0 before the original producer; the producer's q112/q88 product equals q889 at the original adjacent control use and again before line 3,077,822, for all independent interface inputs and HMR outcomes. The q889 value does not equal q112&q88 at peak exit, so restoring there would be wrong; waiting to the first later use is necessary. Between the adjacent consumer and restore edge, the KMX has no q889 operand touches. The two-gate replacement preserves q13 and every other wire, and the inserted CCX restores q889 before its next use. This is an exact local all-outcome identity, with +1 CCX = +7 mean T per freed work wire, under the 887-T limit.
- The rewrite removes q889 during the 129,176-line extract maximum, lowering that interval from 52 to 51 work wires. At the restore edge the original occupancy is 25 work wires, so restoration does not create another maximum. This does not change the section or whole-circuit peak: other extract intervals and the other five non-scan sections still reach 52 work wires; global Q remains 892. No KMX/KMB splice, candidate, or official verifier run was made.
- An exploratory full-extract replay first stopped after streaming 7,849,961 lines because its terminal guard still named the previous `END` constant; that run produced no artifact. The corrected follow-up confirmed that the first later q889 operand is line 3,077,822 and that q112&q88 reconstructs q889 there. The final saved check is bounded to that first later use.

### Resource log

- 2026-11-08 23:00–23:17 UTC session: initial affine/control-only screen through the 3,075,010 peak end, 4.460 s wall, 29,732 KiB peak RSS, one CPU. It found no pass in that restricted family.
- 2026-11-08 23:00–23:17 UTC session: corrected full-extract symbolic replay through line 7,849,961, 18.852 s wall, 671,852 KiB peak RSS, one CPU; q112&q88 did not reconstruct q889 at peak or extract exit. This negative is superseded only for the more useful first-later-use restore edge, not for either of those edges.
- 2026-11-08 23:00–23:17 UTC session: focused symbolic replay through the first later q889 use at line 3,077,822, 6.883 s wall, 30,212 KiB peak RSS, one CPU. `/` had about 2.5 GiB free and `/mnt/storage/vqcc_scratch` had 861 GiB free at the latest check. No GPU, Colab, candidate, or verifier was used.

### Updated next step

Screen the other 52-work-wire peak starts for the same exact pattern: a zero-initialized work target produced by a CCX, immediately consumed as a control, then untouched through the remainder of a peak, with its producer controls reconstructing its value before the first later use. Prove each hit against all interface inputs and HMR outcomes, retain only schedules at ≤887 mean T per freed wire, and summarize per-section peak-run coverage before proposing a splice. The q889 option is currently local to one extract interval; global Q remains 892.

## 2026-11-09 00:01 UTC — non-adjacent producer scan frees six more wires in one unsynthesis peak

- Refreshed the mission inputs: `prompt_dqiwidth.md` is unchanged, and `LEAD_TO_AGENT.md` is still headed by the 2026-11-08 14:43 UTC scratch-remount notice. The KMX, symbolic profile, and saved proof hashes match (`a1cd8aa…f03a`).
- The earlier adjacent-start scan found 17 exact all-outcome deferrals among 205 structural matches: five extract and twelve unextract components, at +168 mean T if all are applied. Seven short unextract options restore at the existing 52-wire occupancy and do not reduce the peak by themselves. A compatibility check with existing exact rematerializations composes four wires on the long extract peak (q888–q891, +35 mean T) and four on the long unextract peak (q841, q845, q859, q874, +49 mean T). These are local reductions; other maxima remain.
- Broadened the structural scan to any last CCX write before each extract or unsynthesis maximum run, requiring that the temporary be used only as a CX control throughout the run and have a later use for restoration. Of 202 maximum runs, this produced 23 candidates with a later use: five extract and eighteen unsynthesis. Full symbolic replay over all 840 independent interface q inputs and independent HMR outcomes passed eleven: the five extract cases repeat the previous extract options; six unsynthesis cases all belong to run 99, lines 53,343,018–53,345,694.
- The six run-99 temporaries are q845, q849, q856, q864, q874, and q890. Their original producers are `CCX q859 q851 q845`, `CCX q859 q888 q849`, `CCX q859 q883 q856`, `CCX q859 q844 q864`, `CCX q859 q882 q874`, and `CCX q859 q852 q890`. Each target is zero before its producer; q equals the producer-control product at every peak CX use and before its first later HMR. Defer each producer, replace its 64–100 peak CX-control uses with the corresponding CCX to their original targets, then restore q immediately before its HMR. The six schedules have no cross-temporary operands or colliding rewrite lines, so they compose locally and lower this interval from 52 to 46 work wires. Their costs are 448–700 mean T per wire, 3,528 mean T total (588 per freed wire), within the 887-T/wire limit.
- Twelve other unsynthesis structural cases in runs 101–102 fail exact replay: although their producer targets start at zero and match the producer products, the products do not reconstruct the target at all peak uses and/or the restore edge. Adding run 99 raises the exact-option union from 33/103 to 34/103 unsynthesis maximum runs; 69 remain uncovered. The other section maxima also remain, so global Q is still 892. No KMX/KMB splice, candidate, or official verifier run was made. q855 remains separate pending dqi-scan's splice range.
- Artifacts: `scan_peak_deferred_ccx_general.cpp`, `peak_extract_unsynthesis_max_runs.tsv`, `peak_extract_unsynthesis_deferred_ccx_general.tsv`, `audit_peak_deferred_ccx_general_exact.py`, `peak_extract_unsynthesis_deferred_ccx_general_exact.json`, `audit_peak_unsynthesis_deferred_ccx_composition.py`, and `peak_unsynthesis_deferred_ccx_composition.json` under `out/dqiwidth/`. The previous adjacent-scan schedule and long-peak composition are in `peak_deferred_ccx_schedule.json` and `peak_deferred_ccx_existing_spill_composition.json`.
- Checker correction: the first long-peak composition audit rejected a valid schedule because it treated each component's own temporary as a foreign dependency. The checker now permits a component's own producer/restore operand while rejecting cross-temporary dependencies; the corrected composition audit passes. The failed run emitted no composition artifact.

### Resource log

- 2026-11-08 23:36–23:49 UTC: adjacent CCX/CX structural scan over 60,858,577 KMX lines, 21.806 s wall, 37,852 KiB peak RSS, one CPU; exact Boolean replay of 17 candidates over the same source, 105.822 s, 2,123,104 KiB, one CPU. The derived schedule summary completed locally without a full replay.
- 2026-11-08 23:49–2026-11-09 00:01 UTC: generalized C++ structural scan over 60,858,577 lines, 25.438 s wall, 10,820 KiB peak RSS, one CPU; exact replay of 23 candidates, 93.102 s, 2,122,960 KiB, one CPU. The six-wire composition/coverage audit took 0.082 s with 37,972 KiB sampled peak RSS. At the latest disk check, `/` had 2.4 GiB free and `/mnt/storage/vqcc_scratch` had 860 GiB free. No GPU, Colab, KMB/KMX write, candidate, or verifier was used.

### Updated next step

Extend the non-adjacent last-CCX deferral screen to the other uncovered extract and unsynthesis maxima, especially unsynthesis runs 101–102 where control products changed before use. Search for a compact shared recomputation schedule that removes several peak-live targets at once, then exact-replay and compose each full-run schedule at ≤887 mean T per freed wire. Update all-section coverage before considering any splice; global Q remains 892.

## 2026-11-09 00:46 UTC — all-section deferrals priced; current exact families miss 853 peak intervals

- Refreshed the mission inputs in order. `prompt_dqiwidth.md` is unchanged; `LEAD_TO_AGENT.md` still starts with the 2026-11-08 14:43 UTC scratch-remount notice; this report section continues the 00:01 UTC next step. Source KMX/profile/proof hash remains `a1cd8aa…f03a`.
- Generalized the last-CCX producer scan across all 1,297 non-scan maximum intervals (the scan has one separate 40-work-wire interval). It found 177 structural deferrals; exact replay over all 840 independent interface inputs and independent HMR outcomes passed 159: convert 73, extract 5, unconvert 63, unextract 12, unsynthesis 6, synthesis 0. The exact components touch 50 distinct maximum intervals and add 83,776 mean T if all are applied. Each checks producer-zero/output identity, every peak CX-control use, clean context, and restoration at the first later use. They are local options, not a circuit schedule.
- Six exact unsynthesis options on run 99 (q845, q849, q856, q864, q874, q890) can compose within that run and lower it from 52 to 46 work wires for +3,528 mean T. This remains a local result; the other 102 unsynthesis maxima include 69 intervals not covered by the saved ledger plus these options.
- Audited shared-lifetime reuse and cost against the saved exact cap-128 rematerialization ledger. No new `(temporary, producer line)` pair recurs across peak intervals. The old ledger covers 322 of 1,298 intervals for +714 mean T. Exact zero-T boundary recipes add coverage in 83 further intervals (convert 2, unconvert 12, unextract 69). The new deferrals add 40 more intervals after those two families. Even choosing the cheapest single new component in each of those 40 runs costs +16,198 mean T (convert +7,784; unconvert +7,868; unsynthesis +448; unextract +98), versus the 887 mean-T one-wire allowance, and 853 peak intervals remain uncovered. This per-run union is optimistic: cross-family splice compatibility is not proven. Global Q remains 892.
- Expanded the unsynthesis run-101/102 search after 12 structural cases failed direct replay. Full replay found no complete temporary reconstruction from q-only affine parity, direct q-pair products, or a bounded local basis including triple products with borrowed clean scratch. A corrected 64-lane sparse-product sample also found no candidate. These are bounded search families, not an impossibility proof. An earlier sampler draft compared the wrong destination field; it was discarded and superseded by the corrected sample.
- No width schedule or KMX/KMB splice was built. The local `bundle/dqi_width/solc_maskwidth/` contains masked-pair proof ranges for convert/unconvert, but no Sol-C reverse-normalization group map; overlap with Sol-C's 14 unextract groups is therefore unverified. q855 remains a separate pending dqi-scan item. No candidate or official verifier run.
- Artifacts: `peak_all_non_scan_max_runs.tsv`, `peak_all_non_scan_deferred_ccx_general.tsv`, `audit_peak_deferred_ccx_general_all_exact.py`, `peak_all_non_scan_deferred_ccx_general_exact.json`, `summarize_peak_deferred_ccx_general_all.py`, `peak_all_non_scan_deferred_ccx_general_summary.json`, `analyze_deferred_cost_coverage.py`, and `peak_deferred_cost_coverage.json`. Run-101/102 inspection and bounded searches are in `unsynthesis_general_ccx_inspect_lines.tsv`, `unsynthesis_ccx_dynamic_affine_reconstruction.json`, `unsynthesis_ccx_dynamic_quadratic_reconstruction.json`, and `unsynthesis_ccx_sparse_product_sample.tsv`.

### Updated next step

The new producer-deferral family is not cost-viable as a shared-width plan: its incremental exact options already exceed the one-wire T allowance by over 18× while leaving 853 maxima uncovered, and none shares a producer across intervals. Continue with a multi-run arithmetic/recomputation identity over uncovered peak spans, looking for a single exact producer/use schedule that persists across maxima; prioritize convert/unconvert and the long unextract spans. Recheck all six section maxima and the ≤887 mean-T budget before any splice. Preserve the unsynthesis run-99 options as local components only.

### Resource log

- 2026-11-08 23:00–2026-11-09 00:46 UTC: all-section C++ structural scan over 60,858,577 KMX lines, 24.557 s wall, 10,948 KiB peak RSS, one CPU; exact symbolic replay of 177 candidates over the full source, 94.711 s, 2,129,972 KiB peak RSS, one CPU. The combined cost/coverage summary completed in 0.4 s; its peak RSS was not captured.
- 2026-11-09 00:01–00:46 UTC: focused unsynthesis affine replay, 126.100 s / 2,135,860 KiB; pair-product replay, 124.562 s / 2,136,056 KiB; pair-and-triple product replay with borrowed scratch, 133.159 s / 2,136,620 KiB; and 64-lane sparse-product sample, 5.387 s / 10,820 KiB. Each used one local CPU; exact replays streamed all 60,858,577 lines, while the sample stopped at line 53,360,205. `/` had 2.3 GiB free and `/mnt/storage/vqcc_scratch` 860 GiB free at the latest check. No GPU, Colab, verifier, candidate, or protected circuit was used.

## 2026-11-09 00:51 UTC — deferral lifetimes cross adjacent maxima, but do not improve the remaining coverage

- Refined the cost/coverage audit to count every maximum interval fully between an exact deferral's producer and first later q touch. During that interval the temporary is untouched except for the checked CX-control uses in its candidate run, so deferring its producer and restoring at the verified first later touch also leaves it zero across intervening maxima.
- Six components span multiple peak intervals: extract q889 over runs 11–13, q891 over 12–14, q888 over 13–14; unextract q874 over 549–550, q845 over 550–552, and q841 over 551–552. Each component costs +7 mean T. No component spans more than one interval still uncovered after the saved old ledger and exact zero-T boundary recipes. Their broader lifetimes therefore add no new coverage: the exact union remains 445/1,298 intervals, 853 remain uncovered, and the cheapest per-run additions to the prior union still total +16,198 mean T.
- This corrects the scope of the previous reuse statement: no identical `(temporary, producer line)` is repeated as a separate scanner candidate, while some individual candidate lifetimes do include adjacent maximum runs. The extended intervals are included in `peak_deferred_cost_coverage.json`; no KMX splice or width claim was made.
- Resource: lifetime-coverage recomputation took about 0.3 s on one CPU; peak RSS was not captured. No KMX was reread or changed for this accounting pass, and no verifier or candidate was used.

## 2026-11-09 01:13 UTC — persistent affine work-wire relations reproduce known local coverage

- Continued the multi-run recomputation search with an exact rank profile of all 52 work-wire Boolean functions at each peak-run boundary, using the current base KMX (`a1cd8aa777442287525072ec3f5681885c6d801f19379ce842a1e4c2bc56f03a`). The replay used the same opaque-product symbolic model as `profile_current.py`; any reported XOR dependency is exact in that model, while full rank can miss dependencies hidden by opaque-product identities. The output is `out/dqiwidth/peak_full_work_rank.json`, generated by `out/dqiwidth/audit_peak_full_work_rank.py`.
- Intersected each run's exact start/end dependency spaces, then streamed every gate in those runs and constrained relations to remain invariant: a single-target q update forces that wire's relation coefficient to zero; SWAP/CSWAP updates impose equal coefficients on the two targets. This sufficient condition proves the surviving XOR relations hold at every state across the interval and every modeled HMR outcome. Artifact and replay source: `out/dqiwidth/peak_live_linear_invariants.json` and `out/dqiwidth/audit_peak_live_linear_invariants.py`.
- Persistent relation coverage is extract `5/99`, synthesis `0/1`, convert `45/159`, unconvert `99/315`, unsynthesis `33/103`, and unextract `142/620`. Surviving independent relation dimensions range from 2–6 in extract, 2–8 in convert/unconvert, 4–6 in unsynthesis, and 2–12 in unextract. The scan's full-section 40-work-wire interval has no recorded end rank because it closes at the next section boundary; scan is below the global 52-work-wire maxima.
- This does **not** expand peak-run coverage over the prior affine endpoint family (unextract has 142 invariant runs versus 191 endpoint-spill runs); it also leaves synthesis and most peak intervals untouched. It confirms the local affine identities but supplies no circuit rewrite, T price, complete width-k schedule, or global Q reduction. Global Q remains 892; no candidate is ready.

### Updated next step

Continue the recorded search for nonlinear shared recomputation across uncovered peaks, prioritizing the long extract, unconvert, unsynthesis, and unextract windows. Treat persistent XOR subspaces as a local re-encoding lead only when a concrete exact control/target rewrite improves coverage or width; require the full all-section schedule and ≤887 mean T per freed wire before claiming a gain.

### Resource log

- 2026-11-09 00:59–01:03 UTC: one local CPU symbolic replay of all 60,858,577 KMX lines, 244.451 s wall, 2,555,924 KiB child peak RSS. No circuit, candidate, or verifier file was modified.
- 2026-11-09 01:08–01:08 UTC: one local CPU scan of the source KMX's peak intervals, 9.867 s wall, 845,528 KiB child peak RSS. No GPU/Colab or official verifier was used. At 01:13 UTC, `/` had 2.2 GiB free and `/mnt/storage/vqcc_scratch` had 860 GiB free.

## 2026-11-09 01:22 UTC — phase and factor-canceling CCX deferral adds no structural candidates

- Extended the last-CCX-producer peak scan to accept unconditional `Z`/`CZ` uses (`Z(a&b)→CZ(a,b)`, `CZ(a&b,x)→CCZ(a,b,x)`) and `CCX` uses where the other control equals a producer factor. The latter simplifies `CCX((a&b),a,t)` to `CCX(a,b,t)` at unchanged T cost. New scanner: `out/dqiwidth/scan_peak_deferred_ccx_mixed.cpp`; candidate file: `out/dqiwidth/peak_all_non_scan_deferred_ccx_mixed.tsv`.
- The broadened scan still returns the same 177 candidates as the prior CX-only structural scan; comparing all prior columns gives identical candidate rows. All 12,724 peak uses across those candidates are `CX` controls. No eligible `Z`, `CZ`, or factor-canceling `CCX` use appeared, so no new exact replay or width option resulted. The earlier exact proof covers this unchanged candidate set (159 passes; see the 00:46 UTC entry). The result is bounded to last-CCX producers and the supported peak-use patterns; it does not rule out general multi-output recomputation.
- The preliminary phase-only scanner excluded factor cases and was superseded by the final scan. Neither scan modified a circuit, candidate, or verifier; no official verification ran.

### Updated next step

Continue with a distinct multi-output arithmetic/recomputation search on the uncovered peak spans. The linear-invariant and producer-use screens add no new interval coverage; prioritize reusable exact nonlinear features across repeated convert/unconvert and long extract/unsynthesis/unextract spans, with all-outcome proof and the 887 mean-T-per-wire gate.

### Resource log

- 2026-11-09 01:18–01:22 UTC: two C++ structural scans over all 60,858,577 KMX lines, 25.256 s and 25.452 s wall, each one CPU and 10,948 KiB peak RSS. The final output is the second, broadened scan; it matched the prior candidate set exactly. No GPU/Colab, candidate, or verifier use. At 01:22 UTC, `/` had 2.2 GiB free and `/mnt/storage/vqcc_scratch` had 860 GiB free.

## 2026-11-09 01:59 UTC — q846/q251 spill rejected at the first q251 update

- Continued the recorded multi-run recomputation search with a possible zero-T deferral in unconvert run 0. The proposed relation was that q846, copied from q251 at line 42,560,882, could be omitted while its 160 peak CX-control uses were redirected to q251, then restored before `HMR q846 b101290` at line 42,576,485.
- The full symbolic replay rejected that relation at line 42,560,921: `CX q206 q251` changes q251 while leaving q846 unchanged. The intended equality therefore breaks 39 instructions after the copy, before the first q846 control use. A static count over the complete span finds 152 q251 target writes (153 total references), so redirecting all q846 controls to q251 is unsound. q846 itself has 160 CX-control uses and only the entry-copy and final-HMR target writes. This corrects the earlier incomplete static note that q251 was unchanged in the span.
- Saved the reproducible rejection record at `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/unconvert_q846_peak_spill_proof.json` (SHA-256 `1114da9b3a059cf2cd4f39c66210d774ac8b2209b3bfc24f719282183828d92e`). It records the source hash, symbolic equality before/after the first write, nonzero q206 expression, and the full-span reference counts.
- No circuit rewrite was made, no work wire is freed, and no mean-T price is claimed. The saved invariant family also remains local: enumerating all combinations of its surviving relation bases shows its longest surviving peak interval is 118 instructions; the prior coverage comparison found no additional peak intervals beyond the endpoint-spill family. This screen does not rule out nonlinear recomputation.
- Global Q remains 892. No complete schedule or candidate is ready; the official verifier was not run.

### Updated next step

Continue searching the uncovered peak spans for a shared nonlinear recomputation or multi-output identity that survives the full span and has a compatible restore point. Keep the exact all-outcome replay and the ≤887 mean-T-per-freed-wire gate; do not promote q846/q251 or the current invariant relations into a width schedule without an exact splice.

### Resource log

- 2026-11-09 01:46–01:49 UTC: an exploratory one-core symbolic replay stopped at the same first q251 target write after about 41 s; RSS was not captured. The separate static touch/target scan through line 42,576,485 took 4.2 s, and the saved relation-basis combination screen took under 0.5 s without rereading the KMX.
- 2026-11-09 01:57–01:59 UTC: the reproducible one-core symbolic replay processed 42,560,921 KMX lines in 54.577 s and measured 910,256 KiB peak RSS. Its full-span static count pass took another 4.150 s (58.727 s total); it wrote only the small JSON rejection record to scratch. No GPU/Colab, candidate, or official verifier was used. At 01:59 UTC, `/` had 0 bytes available and `/mnt/storage/vqcc_scratch` had 860 GiB free.

## 2026-11-09 02:11 UTC — copied-CNOT deferrals also fail exact replay

- Continued the uncovered-peak search with a distinct zero-T family: defer a `CX source qwork` that is the last q touch before a maximum run, substitute qwork's CX-control uses with `source`, and restore qwork at its first later q touch. A strict scan requiring the copy itself at the run boundary found no structural candidates. Broadening to earlier copies with no intervening q touches and no source target writes found 84 structural options, all in unextract.
- Replayed all 84 options together over the full 60,858,577-line KMX using exact symbolic quantum/classical functions and independent HMR outcome symbols. **0/84 passed.** Every target q was nonzero before its proposed CNOT producer, so the producer toggles an existing value rather than making a clean copy; qwork therefore does not equal `source` at its peak CX-control uses or restore edge. The scanner's gate-pattern restrictions are bounded; this closes only the clean-copy deferral family.
- No wire was freed and no T or width reduction is claimed. Global Q remains 892; no schedule, candidate, or official verifier run resulted.
- Artifacts: scratch scanner and exact replay at `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/scan_peak_cx_copy_deferred.cpp` and `audit_peak_cx_copy_deferred_exact.py`; structural rows and exact results at `peak_all_non_scan_cx_copy_candidates.tsv` and `peak_all_non_scan_cx_copy_candidates_exact.json`. The exact JSON SHA-256 is `3abc2a20d15c37b8f1950e6c5592e8a36b08a40bd709be59374f03afa71820ec`.

### Updated next step

Continue on uncovered maxima with multi-output arithmetic or nonlinear recomputation that preserves the needed controls while work wires are withheld. The clean-CX-copy and last-CCX deferral families both yield no new exact global width schedule; require exact restore checks and ≤887 mean T per freed wire before counting any local option.

### Resource log

- 2026-11-09 02:00–02:02 UTC: strict C++ boundary-copy scan over all 60,858,577 lines, 30.120 s, 10,824 KiB peak RSS, one CPU; no candidates. The broadened scan over the same stream took 34.014 s and 10,948 KiB peak RSS, producing 84 structural rows. Its first compile draft used an invalid vector lookup and was corrected before the scan.
- 2026-11-09 02:03–02:05 UTC: exact symbolic replay of all 84 candidates over 60,858,577 lines, 95.125 s, 2,123,620 KiB peak RSS, one CPU; 0 passed. The first proof invocation exited before reading the KMX because the scratch script looked for `profile_current.py` beside itself; its root path was corrected before the replay. No GPU/Colab or verifier was used. At 02:11 UTC, `/` had 0 bytes available and `/mnt/storage/vqcc_scratch` had 860 GiB free.

## 2026-11-09 02:22 UTC — dirty CNOT targets have no low-weight q-parity recovery

- Followed the 84 dirty-target CNOT cases with an affine re-encoding screen. None of the 84 target functions appears in a saved work-only relation at peak entry or in any persistent work-wire invariant basis. A full symbolic replay then searched whether each pre-producer target equals a constant or a parity of one or two other q wires; 0/84 had such a representation. This is limited to q-only affine support of weight at most two and does not exclude wider or nonlinear recovery formulas.
- No zero-T parity rewrite or local peak reduction resulted. Global Q remains 892 and no candidate or verifier run is available. Exact result artifact: `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/peak_all_non_scan_cx_copy_affine_exact.json` (SHA-256 `f33b32d5d15458d95a50090930d70c2d36ebc000dbe9301fc4732f9f15107a59`).

### Updated next step

Continue with nonlinear multi-output recomputation across uncovered spans. The copied-CNOT branch now has no exact clean-copy, persistent work-parity, or one/two-q parity route; only investigate larger formulas when a shared source schedule and restore point can be stated before doing a full symbolic replay.

### Resource log

- 2026-11-09 02:20–02:22 UTC: one-core symbolic replay of all 84 candidate producer points over 60,858,577 KMX lines, 120.922 s and 2,123,228 KiB peak RSS. The work-only relation cross-reference took under 0.5 s without rereading the KMX. No GPU/Colab, candidate, or verifier. At 02:22 UTC, `/` had 0 bytes available and `/mnt/storage/vqcc_scratch` had 860 GiB free.


## 2026-11-09 02:59 UTC — clean-copy onset retimings add local options but no new peak coverage

- Continued the recorded multi-run search by extending exact persistent work-wire XOR relations through the first post-peak occupancy drop. The source KMX SHA-256 is `a1cd8aa777442287525072ec3f5681885c6d801f19379ce842a1e4c2bc56f03a`, matching the occupancy, liveness, and proof artifacts.
- A first prototype tried to clear a wire before the peak's first instruction. I discarded it because the saved relation is guaranteed after that instruction. The corrected schedule handles a clean work wire born by a CX at the first peak line: omit that copy, leave its target at zero while the relation reconstructs it and the target is untouched, then restore with one CX after the first following line lowers base occupancy to 51.
- The unbounded exact relation-subspace pass found 282 local options: extract 5/99, convert 43/159, unconvert 85/315, unsynthesis 33/103, and unextract 116/620. Every selected relation has weight 2; each option adds 0 mean T and lowers its covered interval from 52 to 51 work wires. The restore point is one line after the peak interval, after a different work value clears. The options in this family have disjoint time spans.
- Compared with the saved per-run union of exact cap-128 rematerializations, boundary reconstructions, and CCX deferrals, these options add **zero new peak-run coverage**. That union still leaves 852 intervals at 52 work wires uncovered across extract, convert, unconvert, unsynthesis, and unextract; synthesis is already covered and scan remains at 40. Global Q stays 892. No complete width schedule, KMB/KMX splice, candidate, or official verifier run resulted. No cross-agent splice compatibility is claimed.
- Exact local schedules and coverage audit: `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/invariant_onset_reencoding_unbounded.json`; replay source: `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/audit_invariant_onset_unbounded.py`. Example: extract run 0 omits `CX q859 q882` at line 2,912,317 and restores it after line 2,912,322. The exact persistent relation is `q882=q859`, q882 is zero before its birth, q882 is untouched until restoration, and occupancy after restoration is 51 work wires.

### Updated next step

The clean-copy onset family is closed over the exact persistent work-only linear relation space: it adds local alternatives but reaches no previously uncovered interval. Continue with nonlinear multi-output recomputation or measurement/phase scheduling on the remaining extract, convert, unconvert, unsynthesis, and unextract maxima. Require an exact all-outcome region proof, ≤887 mean T per freed wire, and new all-section run coverage before considering a splice.

### Resource log

- Final unbounded relation extension scanned all 60,858,577 KMX lines on one local CPU process: 21.582 s wall, 896,924 KiB peak RSS. Scratch had about 860 GiB free; `/` reported 0 bytes available.
- Corrected finite relation caps 6 and 12 took 26.111 s / 845,672 KiB and 24.782 s / 845,636 KiB. The superseded pre-first-instruction prototype took 20.791 s / 823,036 KiB and its output was not used. All work was CPU-only; no GPU, Colab, candidate, or verifier was used.


## 2026-11-09 03:39 UTC — nonlinear control re-encoding adds one local unconvert option

- Continued from the recorded uncovered-span search. The clean CCX-birth deferral screen found 345 structural cases but **0 exact passes**: 311 changed a CCX control before the proposed restore, 310 touched the withheld target, and 14 had a nonempty insertion context. It adds no option; exact screen: `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/clean_ccx_onset_screen.json`.
- Applied each saved persistent work-XOR relation as an actual coordinate elimination: encode `q_t = XOR(sources)` into `q_t=0`, replace control uses with exact CX/CCX/phase ANF expansions, then decode. Enumerating all relation combinations of weight at most 8 produced 78,406 exact options under 887 mean T across 320 peak runs. Every such run was already covered by the prior exact per-run union, so this adds **zero** new coverage. Script/result: `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/audit_invariant_control_elimination.py` and `invariant_control_elimination.json`.
- A separate exact replay checked control-only work targets against one existing q-pair product plus up to two stable work-q parity terms. It found 117 priced options in 34 runs; 33 runs were already in the prior union. The sole new interval is unconvert run 214 (lines 45,899,100–45,899,827): `q844=q17 AND q22`, with 30 `CZ(q844,c)` uses replaced by `CCZ(q17,q22,c)`. The encode/restore CCXs plus replacements cost +224 mean T, lowering this interval from 52 to 51 work wires. A separate interval audit confirms these are all q844 operands, q844/q17/q22 are never q targets through the interval, both insertion contexts are depth zero, and the exact relation holds in the all-input/all-HMR symbolic model. Proof and replay: `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/unconvert_run214_product_reencoding_proof.json` and `audit_nonlinear_control_reencoding.py`.
- This single new local option leaves 852 peak intervals uncovered in the saved 1,298-run union. It does not lower the maximum in every section, and global Q remains 892. No full schedule, KMX/KMB splice, candidate, or official verifier run resulted. The q855 item remains separate; run 214 is outside its pending splice range.

### Updated next step

Extend the exact control-only formula screen to two existing nonlinear product features with a small parity residual, counting the full encode, rewrite, and restore cost. Prioritize uncovered repeated convert/unconvert runs and require new per-run coverage, clean splice boundaries, and exact persistence of every factor before considering a broader schedule.

### Resource log

- The control-only structural scan covered the 60,858,577-line KMX in 32.976 s / 110,404 KiB peak RSS on one CPU. The weight-8 invariant control-elimination scan took 20.264 s / 243,340 KiB. The clean CCX screen took 36.074 s / 896,572 KiB.
- The full nonlinear symbolic replay covered all 60,858,577 lines, with independent HMR outcome symbols, in 229.049 s / 2,199,244 KiB peak RSS on one CPU. Auditing the selected 728-line interval took 5.543 s / 63,420 KiB. All work was CPU-only; no GPU, Colab, KMX/KMB splice, candidate, or official verifier was used. `/` had 0 bytes available and scratch about 860 GiB free at the 03:08 UTC check.


## 2026-11-09 03:56 UTC — eight-wire product re-encoding composes within one unconvert peak

- Extended the uncovered-run formula search to two existing nonlinear product features. Its only hit remained unconvert run 214; the targeted replay enumerated all eight price-qualified control-only targets in that run:
  `q844=q17&q22`, `q845=q17&q878`, `q848=q17&q19`, `q851=q17&q882`, `q858=q17&q20`, `q861=q17&q16`, `q877=q17&q863`, and `q888=q17&q21`.
- These options compose independently: none uses another removed target as a source or phase control. All eight targets and all nine product sources are untouched as q targets over lines 45,899,100–45,899,827; each target appears only in the 446 rewritten CZ controls. The zero-depth boundaries admit eight entry CCXs and eight matching exit CCXs. Replacing each `CZ(q_t,c)` by `CCZ(q17,q_source,c)` preserves the conditional phase for every value and HMR outcome.
- The composed local schedule frees **8 work wires** over this 728-line interval (52→44) for +3,234 mean T total, or 404.25 per freed wire. Per-wire costs are 224, 490, 546, 616, 308, 350, 266, and 434 T. Exact interval audit and all 446 replacement lines: `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/unconvert_run214_shared_reencoding_proof.json`. The one/two-product search on 717 uncovered control-only intervals found no other run with a priced relation; result: `nonlinear_control_reencoding_two_products.json`.
- The relation-wire stability window is only lines 45,899,097–45,899,827: the relevant values were last written immediately before the peak, and q844 is measured by HMR at line 45,899,828. Thus this option does not extend into adjacent maxima. It adds one run to the prior exact union, leaving 852 of 1,298 peak intervals uncovered. The section maxima elsewhere remain 52; global Q is still 892. No full schedule, candidate splice, or official verifier run resulted.

### Updated next step

Extend the exact product-control search to at most three existing q-pair features (cap the per-target feature list at 16) with the same low-weight parity residual, stable-source proof, clean boundaries, and ≤887 mean-T price. Search only intervals not covered by the current exact union; if it adds no run coverage, close this direct product-control family and return to measurement/phase scheduling across the remaining maxima.

### Resource log

- The uncovered-run one/two-product exact replay scanned the full 60,858,577-line KMX in 219.638 s / 2,198,992 KiB peak RSS on one CPU. Targeted run-214 relation enumeration replayed through line 45,899,100 in 67.263 s / 987,188 KiB. The 728-line composed interval audit took 5.736 s / 63,788 KiB; the nearby stability-window scan took 44.853 s / 46,096 KiB.
- All work was CPU-only; no GPU, Colab, KMX/KMB splice, candidate, or official verifier was used. At 03:56 UTC, `/` had 0 bytes available and scratch about 860 GiB free.

# 2026-11-09 04:21 UTC — three-product screen closes; reset and HMR retiming add local components

- Extended the exact control-only formula screen to up to three q-pair products (16-feature cap) over 717 uncovered intervals. It returns the same eight q-pair options in unconvert run 214 as the two-product pass and adds no further run coverage. Corrected stale “two-product” labels in its script and result; the bounds/results did not change. Result: `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/nonlinear_control_reencoding_three_products.json`.
- Screened moving an unconditional `R q` from immediately after a dormant peak wire’s first later touch to the clean peak entry. Fourteen exact candidates appear in unextract; the source-wide audit confirms each is a live work wire, has no q token mention from insertion through reset (including metadata), and both edges have condition depth zero. Excluding q855, which remains pending dqi-scan’s splice range, thirteen new intervals are covered at 0 T each: q891, q888, q858, q883, q879, q846, q886, q840, q882, q848, q852, q865, and q877. This is local unextract coverage only. Scanner, proof, and audit: `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/audit_peak_early_unconditional_R.py`, `peak_early_unconditional_R.json`, and `peak_early_unconditional_R_proofs.json`.
- Returned to measurement/phase scheduling and merged its saved exact proofs with the current run union. The full-replay early-HMR family has 182 passing components, all in convert; it adds one previously uncovered interval, run 11. Five disjoint moves compose there (`q845,q852,q861,q862,q877`), reducing that local peak from 52 to 47 work wires for 0 mean T and ten classical copy gates. The 19 target-only HMR phase moves add no run beyond that union. The saved phase-prefix screen remains negative (315 cases, zero structurally stable prefixes). Composition/coverage proof: `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/measurement_phase_merge_audit.json`.
- The optimistic exact per-run union now covers extract 15/99, synthesis 1/1, convert 73/159, unconvert 117/315, unsynthesis 34/103, and unextract 220/620. Remaining uncovered runs are 84, 0, 86, 198, 69, and 400 respectively. This is not a simultaneous full-circuit schedule: the other five 52-work-wire section maxima remain, so global Q is still 892. No KMX/KMB splice, candidate, or official verifier run.

### Updated next step

Close these bounded product-control, early-reset, and early-HMR/target-only-phase families. Continue with an exact shared multi-output/recomputation schedule for the remaining extract/convert/unconvert/unsynthesis/unextract maxima. The public 877Q jet/outer-fold comparison is already closed as unproven for this base in the earlier 08:15/09:24 entries; do not reopen it without an exact invocation map. Keep q855 separate pending dqi-scan’s splice ranges; require exact all-outcome coverage, ≤887 mean T per freed wire, and a width reduction in every section.

### Resource log

- Three-product exact replay: 219.817 s / 2,199,112 KiB peak RSS, one CPU, 60,858,577 KMX lines. Early-reset structural scan: 19.701 s / 140,884 KiB; source-wide token and boundary audit: 22.826 s / 122,600 KiB, one CPU each. The HMR/phase/reset coverage merge and five-move compatibility audit took 0.482 s / 100,808 KiB; its source-hash check is included. Scratch had about 860 GiB free; `/` reported 0 bytes available to non-root. No GPU, Colab, candidate, or verifier was used.

## 2026-11-09 05:54 UTC — shared control re-encoding extensions add no peak coverage

- Continued from the shared multi-output/recomputation step. The four- and five-product stable-q screens still return only the eight known product identities in unconvert run 214; neither adds a new run. A mixed q/bit screen with up to five product features and a low affine residual returns zero options. The later mixed screen including one stable-bit affine residual also returns zero across the updated uncovered union. Results: `nonlinear_control_reencoding_four_products.json`, `nonlinear_control_reencoding_five_products.json`, and `nonlinear_control_reencoding_qbit_products.json` in `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/`.
- Replayed the exact symbolic state through all 60,858,577 lines to test formulas that can change at each use. The one-product dynamic screen returns zero options. A broader clean-boundary screen allows an unrestricted affine residual over all stable q sources with up to two product terms; it also returns zero. Both use independent interface q inputs and independent HMR outcome symbols; the target token and use sites are audited. Outputs: `dynamic_control_reencoding.json` and `stable_affine_residual_control_reencoding.json` in scratch.
- Extended the clean-boundary test to up to four product terms, unrestricted affine q residuals, and other read-only control wires as possible sources. It found zero exact single-target recipes under 887 mean T and therefore zero source-disjoint compositions. A final dynamic affine replay added stable classical bits (bits whose last source mention is before the interval), recomputing the affine formula at every CX/CZ/Z use while excluding all other target controls and CX destinations. It found zero options across all 715 currently uncovered clean-boundary intervals. The section union therefore remains extract 15/99, synthesis 1/1, convert 73/159, unconvert 117/315, unsynthesis 34/103, and unextract 220/620; 84, 0, 86, 198, 69, and 400 runs remain. The q855 splice remains excluded pending dqi-scan's range.
- These are bounded exact screens, not a proof against formulas with more than four product terms, more than sixteen retained product features, changing nonlinear source encodings, or a different shared gate network. No complete width schedule, global Q reduction, candidate splice, or official verifier run resulted; global Q remains 892.

### Updated next step

Close this bounded read-only control re-encoding branch. Build a different exact shared rematerialization screen over the residual extract/convert/unconvert/unsynthesis/unextract maxima: map common producer chains and their first later consumers, then test whether one shared recomputation/uncompute bundle can cover multiple dormant peak values while preserving all HMR outcomes and phase uses. Require new per-run coverage and total added mean T at most 887 per freed wire before composing any bundle. Keep the 877Q comparison closed as unproven and q855 separate until its splice range is known.

### Resource log

- Four-product and five-product exact replays: 220.537 s / 2,199,264 KiB and 220.448 s / 2,198,560 KiB, one CPU each. The mixed q/bit replay including the stable-bit residual took 265.824 s / 2,211,404 KiB, one CPU.
- Dynamic one-product replay: 220.487 s / 2,199,424 KiB. Stable-q unrestricted affine residual: 207.237 s / 2,200,996 KiB. Four-product multi-output/affine screen: 228.829 s / 2,200,716 KiB. Dynamic affine q plus stable-bit replay: 141.587 s / 2,211,380 KiB. Each replay covered all 60,858,577 KMX lines on one CPU.
- Total measured CPU wall time for these seven full-source replays was about 1,505 seconds; peak RSS stayed near 2.1 GiB per job. All work was CPU-only. No GPU, Colab, candidate, KMX/KMB splice, or official verifier was used. At the `date -u` report check, scratch had about 856 GiB free.

## 2026-11-09 06:00 UTC — identical CCX producer sharing has no equal-output pairs

- Started the shared producer/rematerialization screen on the 368 passing exact rematerialization proofs. Grouped targets by peak run and identical CCX control pair, then compared their saved symbolic output bitsets. There are 12 shared-control groups (72 target pairs), but zero pairs have identical exact outputs; there are also zero groups with identical full write sequences. This rules out direct reuse of one computed product as the same output for multiple targets in this pass set. It does not test outputs that differ by a common product plus an affine correction.
- Reproducer/result: `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/audit_shared_remat_producer_duplicates.py` and `shared_remat_producer_duplicates.json`. Source KMX hash remains `a1cd8aa777442287525072ec3f5681885c6d801f19379ce842a1e4c2bc56f03a`.

### Updated next step

For the 72 pairs in those shared-CCX groups, test whether the exact output XOR lies in an affine span of stable q/bit sources at the matching peak. A match would let one shared nonlinear product feed related outputs with affine corrections; price the full clear/restore bundle and verify all HMR/phase uses. If that remains empty, close simple common-CCX producer reuse and move to a different shared recomputation family.

### Resource log

- Proof grouping and exact output-bitset comparisons: 0.002 s / 74,740 KiB peak RSS, one CPU. No new KMX replay, GPU, Colab, candidate, or verifier run.

## 2026-11-09 06:07 UTC — shared-producer affine check has no residual groups

- Applied the planned pair-difference test to the currently uncovered union. The 12 shared-CCX groups / 72 target pairs found in the broader historical rematerialization pass set all lie in runs already covered by the current exact union; therefore zero shared-producer groups remained to test in uncovered runs. Exact symbolic replay completed with zero affine-difference options and zero new run coverage. This is a negative about this producer-group family only.
- Reproducer/result: `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/audit_shared_remat_affine_differences.py` and `shared_remat_affine_differences.json`. The earlier broader duplicate-output comparison remains in `shared_remat_producer_duplicates.json` (0 exact equal-output pairs among the 72 historical pairs).

### Updated next step

Close direct reuse of identical CCX producer pairs on the residual peaks. Index common reversible subexpressions across residual peak target write/consumer chains even when the source gate signatures differ, then search a shared compute/restore network with exact HMR and phase checks. Do not count groups from already-covered intervals toward new width coverage.

### Resource log

- Full symbolic replay of 60,858,577 KMX lines: 94.104 s / 2,209,288 KiB peak RSS, one CPU. No GPU, Colab, candidate, splice, or verifier use. Scratch had 856 GiB free at the `date -u` check.


## 2026-11-09 06:23 UTC — dormant-source product extension adds no residual peak spills

- Continued the 06:07 UTC shared-subexpression search by extending the exact entry/exit basis to use any other current q wire, including another dormant peak wire, as a linear source or as either control of a target-supported CCX product. Entry and exit recipes were solved separately. Candidate targets had to stay untouched through the peak, both insertion boundaries had to be unconditional, and simultaneous choices were rejected if one cleared target supplied another target's source/control. Price gate: at most 887 added mean T per freed wire.
- The full exact symbolic replay covered all 60,858,577 current-base KMX lines (SHA-256 `a1cd8aa777442287525072ec3f5681885c6d801f19379ce842a1e4c2bc56f03a`). It tested the 837 runs still uncovered by the saved exact union: extract 84, convert 86, unconvert 198, unsynthesis 69, and unextract 400. It found **zero** priced entry/exit recipes and no new peak-run coverage. This closes the direct target-supported q/q product extension with dormant-wire factors; it does not test q/bit products, parity-created factors, absent-ANF products, or a different shared gate network.
- The prior exact local union still covers 460 of the 1,297 non-scan maximum intervals. Scan's only peak is 40 work wires; all six other section maxima still include 52-work-wire intervals. Global Q remains 892. No KMX/KMB splice, candidate, or official verifier run was made.
- Reproduction: `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/audit_residual_dormant_product_sources.py`; result: `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/residual_dormant_product_sources.json`. The profile and every evidence input hash were checked before replay.

### Resource log

- 2026-11-09 06:16–06:23 UTC: one local CPU process replayed 60,858,577 KMX lines; measured wall time 369.249 s, peak RSS 2,179,852 KiB. The scan ran from scratch; no GPU, Colab, verifier, candidate, or protected submission file was used. At the 06:23 `date -u` check, `/` had 1.6 GiB free and `/mnt/storage/vqcc_scratch` had 856 GiB free.

### Updated next step

The bounded target-function product search adds no coverage. Follow the 06:07 UTC item by indexing exact reversible subexpressions across the residual targets' write/use chains even when their gate signatures differ; prioritize shared producer factors and phase/control consumers in the repeated unconvert/unextract peaks. Require an all-input/all-HMR semantic match, clean insertion edges, source-disjoint composition, and ≤887 mean T per newly freed wire. Do not count structural matches or alter the global Q claim without exact replay.


## 2026-11-09 07:07 UTC — shared parity schedule clears q864/q891 across nine convert peaks

- Continued the 06:23 UTC shared-expression search. Exact semantic indexing over the 837 still-uncovered maximum intervals found 3,121 repeated producer deltas, 158 shared CCX control-factor groups, and no identical first-consumer cofactors. These counts are structural leads only.
- The exact parity expansion isolated q864 and q891 in convert peak runs 150–158. At both the first run's entry (line 17,750,893) and the last run's exit (line 18,954,182), the symbolic replay proves:
  - `q864 = (q38 xor q39 xor q40 xor q43) & (q650 xor q651 xor q652 xor q655)`
  - `q891 = (q38 xor q39 xor q40 xor q43) & (q410 xor q411 xor q412 xor q415)`
  Both identities use only q wires, hold with all 840 interface inputs and independent HMR outcomes, and have clean unconditional boundaries. The exact per-edge certificates are in `shared_ccx_parity_reconstruction.json`.
- Composed the two spills through the shared four-wire parity A. At entry, 16 CCX clear q864; four CX compute A into q864; four CCX clear q891; four CX clear the temporary A. At exit, compute A into q864, restore q891 with four CCX, clear A, then restore q864 with 16 CCX. This is 20 CCX at each edge, +280 mean T total, or 140 mean T per freed wire versus the 887-T/wire limit. Both q values stay untouched from entry through restoration.
- The restore follows `HMR q846 b101267` at line 18,954,183 and `HMR q878 b101268` at line 18,954,184. Neither reset touches an A/B source, and base occupancy after them is 50; restoration therefore creates no new 52-work-wire interval. Runs 150–158 each fall from 52 to 50 work wires. The other convert maxima remain at 52, so section/global Q remains 892 and the DQI gate is not passed.
- Checked compatibility with Sol-C: the schedule interval overlaps none of the 478 current-base masked-pair producer-to-last-use windows. No local dqi-scan splice range is available, so rederive these boundaries and identities after its convert/scan/unconvert splice before integrating them. No KMX/KMB or submission file was changed; no candidate is ready and no official verifier was run.
- Reproduction/artifact: `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/compose_convert_run150_158_spill.py` and `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/convert_run150_158_shared_spill_schedule.json`. The recipe checker verified zero q864/q891 operand touches across the window, zero Sol-C window overlaps, the q846/q878 reset lines, and boundary occupancy.
- Broader pass artifacts: `index_residual_write_use_subexpressions.py` / `residual_write_use_subexpression_index.json`; `audit_shared_ccx_factor_availability.py` / `shared_ccx_factor_availability.json`; `audit_shared_ccx_parity_reconstruction.py` / `shared_ccx_parity_reconstruction.json`. The common-factor q-only availability check passed for all 158 groups (the factor is in the current q affine span at both edges), but only the q864/q891 pair yielded priced, composable spills. A separate q-only affine attempt to keep them cleared through scan/unconvert found no entry/restore affine recipes; the final negative artifact is `q864_q891_long_idle_window.json`.

### Resource log

- 2026-11-09: exact dormant-source product replay: 369.249 s / 2,179,852 KiB RSS; semantic write/use index: 113.949 s / 2,552,108 KiB; shared-factor edge replay: 98.118 s / 2,172,848 KiB; parity reconstruction replay: 112.597 s / 2,125,736 KiB; q-only long-window replay to line 43,224,610: 59.729 s / 910,972 KiB; final schedule assembly checks: 7.535 s / 61,772 KiB. All used one local CPU process. One superseded factor-edge run spent 91.636 s / 2,171,512 KiB but wrote no result because its end-event handler was missing; two superseded long-window drafts wrote no result (one compared raw symbols across a section rebase, one hit Python's large-integer JSON limit). Their outputs were discarded. No GPU, Colab, verifier, or candidate work was used.
- At the 07:07 `date -u` check, `/` had 1.6 GiB free and `/mnt/storage/vqcc_scratch` had 856 GiB free.

### Updated next step

The q864/q891 schedule is a priced local component for convert, not a whole-section or global width reduction. Reapply its boundary search after dqi-scan's splice, then continue the exact shared-recomputation search on residual extract, unconvert, unsynthesis, and unextract maxima. Keep global Q at 892 until every remaining section maximum has an exact, composed schedule.

## 2026-11-09 07:40 UTC — Sol-C rewrite invalidates the saved q864/q891 parity recipe

- Continued the 07:07 UTC integration step with Sol-C's full rewritten KMX at `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/solc_rewrite.kmx`. Its SHA-256 is `21d685cf75e51c9af92743783872739a66d0fc14535a68437fa3e37d425d71fc` (58,338,818 lines). No dqi-scan splice or range appeared in the latest `LEAD_TO_AGENT.md` (mtime unchanged at 2026-11-08 14:43 UTC).
- Replayed the complete rewritten stream with all 840 interface q inputs and independent HMR outcomes, tracking nonzero work-wire occupancy and q-operand touches. All six non-scan sections still reach 52 work wires; scan reaches 40, so global Q remains 892. Section maxima are extract 52 (99 runs / 155,145 lines), synthesis 52 (1 / 1,341), convert 52 (134 / 1,761,530), scan 40 (1 / 23,553,940), unconvert 52 (310 / 2,165,379), unsynthesis 52 (103 / 114,977), and unextract 52 (620 / 396,281).
- In convert, q864 and q891 are both operand-untouched across a nine-run maximal span (runs 125–133, lines 16,491,231–17,694,520), with clean unconditional edges. The saved current-base identities `q864=A&B864` and `q891=A&B891` fail exact symbolic comparison at both rewritten-stream edges. Neither target has an affine q/bit recipe or a direct target-supported q-wire product plus affine recipe at either edge. The base parity source wires also receive operands inside this span. Thus the priced 140-T-per-wire schedule from the original KMX cannot be carried into Sol-C's full rewrite; this closes that specific schedule only, not arbitrary rematerialization.
- Reproduction: `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/profile_solc_rewrite_peaks.py` and `solc_rewrite_symbolic_peaks.json`; exact boundary audit: `audit_solc_rewrite_q864_q891.py` and `solc_rewrite_q864_q891_audit.json`. The expanded boundary screen used all current q/bit affine sources excluding both spill targets and product atoms already present in the target functions whose factors match current q wires. No candidate or official verifier was run; no KMX/KMB or submission file was modified.

### Resource log

- Full Sol-C symbolic profile: 191.256 s / 2,113,456 KiB peak RSS, one local CPU process. A superseded profile draft completed the replay but failed in section-summary bookkeeping; its output was discarded. One duplicate profile run was stopped at 10M lines; its runtime/RSS was not retained.
- q864/q891 boundary replays: parity-only 38.716 s / 897,256 KiB; q/bit-affine extension 39.464 s / 902,432 KiB; final direct-product extension 38.489 s / 903,604 KiB. Each used one local CPU process and replayed through line 17,694,528 after checking the full-source hash. The earlier audit drafts were superseded by the final exact negative.
- At the 07:40 `date -u` check, `/` had 1.6 GiB free and scratch had 856 GiB free. No GPU, Colab, candidate, or verifier work was used.

### Updated next step

Keep global Q at 892. Reapply the boundary search after dqi-scan supplies its splice ranges. Meanwhile extend exact shared rematerialization beyond the already-screened affine/direct-product recipes on residual extract, unconvert, unsynthesis, and unextract peaks; start with repeated producer-delta cohorts (including unsynthesis run 42) and require exact all-input/all-HMR edge proofs, source-disjoint composition, and at most 887 mean T per freed wire. Do not count structural matches as width coverage.

# Mission luna-dflam: lower the DF-THC one-norm

The mission prompt and newest lead note were reread on 2026-11-08. The report had no `luna-dflam` section yet; the prior `luna-adapt` report remains below unchanged. No factorization candidate is ready. The best continuous result in the required error band and an official-metric-valid quantized candidate are both still open.

## 2026-11-08 01:42 UTC — baseline reproduced; first restart screens negative

### Setup and official baseline

- Staged the lead's `lamopt.py` and `df_bound.py` in `out/dflam/`; both copies are byte-identical to the lead files (SHA-256 `2c77d508...2b3dcc01` and `b1f58876...b879eb23`). The verifier and fixed reference files were not changed. A compressed read-only verifier bundle for Colab is `out/dflam/official_verifier.tar.gz` (42 MiB); the source `verify.py`, FCIDUMP and fixed-shift hashes match the official bundle values.
- Reproduced the current candidate through unmodified `dfthcsos.verify.evaluate_words`: error_1 `0.019999999765`, error_2 `0.019999999780`, Lambda `282.789612893313`, E_gap `3.914898162664`, lambda_eff `46.891989126598`.
- Scanned the same-shape candidate pool. Four unique `(U, W, H2_I, angle_words)` combinations exist among the 8x143x44 DF-THC candidates; only `df_compliant_dfpipe_affine_k2k8` has a different U basis. The official word metrics for `public_clean`, `dfpipe_affine_k2k8`, `dfxora_relaxed_jacobi148`, and current `dfxora_relaxed_isabe29418b6c` all reproduce; none improves on the current candidate. Their lambda_eff values are `46.893519522`, `46.893508287`, `46.893474278`, and `46.891989127`, respectively. All have error_2 within the bound and gaps at the floor.
- Local torch 2.6.0+cu124 reports CUDA unavailable, so the optimization probes ran on Colab L4. Colab A100 allocation stalled before a session was created; it consumed no recorded CU.

### Continuous optimizer probes

- Read the lead's `runA.log`: the current-point 10k-step Adam run remains a negative basin result. Its 10k checkpoint has error_2 `0.02001`, Lambda `282.28558`, E_gap `3.93272`, lambda_eff `46.95568`.
- `out/dflam/frontier_jitter.py` perturbed current U with Gaussian sigma `0.01`, and w/W by 2% multiplicative Gaussian noise (seed 74131), then minimized Lambda for 5,000 steps at target error_2 `0.0185`. Initial error_2/Lambda/gap/lambda_eff were `0.850228 / 298.9443 / 19.5983 / 106.4590`; at step 4,999 they were `0.019198 / 285.5327 / 4.74464 / 51.8362`. No checkpoint reached the requested error and gap gates, so no continuous NPZ was saved. Trace: `out/dflam/results/jit_u001_w002_seed74131.json`.
- Review of the lead scaffold found its loss was Lambda plus one-sided penalties, although the scored objective is lambda_eff and a gap above the floor can also worsen lambda_eff. A direct lambda_eff run with small U/w/W perturbations (seed 74133, 2,000 steps observed before stopping) began at error_2 `0.022094`, lambda_eff `46.9491`; at step 2,000 it remained infeasible at error_2 `0.020505`, gap `4.72457`, lambda_eff `51.5477`. This run was stopped early after the first 500-step checkpoint rose to lambda_eff `64.639`.
- A second direct lambda_eff run used the exact current point, learning rate `1e-4`, target error_2 `0.0185`, and a 3.916–3.920 Ha gap corridor for 10,000 steps. It was numerically unstable: error_2 jumped to `0.122934` at step 4,000 and `0.224105` at step 9,000. Final continuous values were error_2 `0.038948`, Lambda `283.2864`, gap `3.915925`, lambda_eff `46.93956`; no checkpoint was feasible. Trace and final continuous state: `out/dflam/results/direct_base_corridor_seed74134.json` and `out/dflam/results/direct_base_corridor_seed74134_continuous.npz`. Peak allocated GPU memory was `721,969,664` bytes.
- A continuation call failed because Colab did not retain the `runpy` namespace across execution cells; it performed no optimization. The later corridor run first failed once because the fresh VM lacked `kickmix`; installing `kickmix==1.0.0` fixed it. These setup negatives are recorded to avoid repeating them.

### Gate status and next step

1. Reproduced the official current metrics and searched existing same-shape starts: **PASS**.
2. Continuous frontier at error_2 `0.017–0.019`: **NOT PASSED**. The only close result so far is an infeasible `0.019198` point with lambda_eff `51.836`; no result beats the current valid lambda_eff.
3. Quantization/QAT and official candidate verification: **NOT RUN**. No directory exists under `out/dflam/candidates/`, and no lead alert is warranted.
4. Continue from the distinct `df_compliant_dfpipe_affine_k2k8` U basis and replace joint Adam with alternating blocks (U/w versus W), conservative per-block steps, and a two-sided gap corridor. First gate: reach error_2 `<=0.019` and E_gap above floor with continuous lambda_eff below `46.89199`; stop that optimizer variant if it reproduces the same jumps.

### Resource log

- Colab L4 sessions `luna-dflam-jit-l4`, `luna-dflam-corridor-a`, and `luna-dflam-block-dfpipe` were all stopped; `colab sessions` showed none active. Usage balance moved from `145.79` to `145.37` CU (rounded, including VM setup, package installation, and file transfers). Final usage rate: `0.00/hr`.
- Measured GPU jobs: 5,000 steps / 105.045 s for the jittered Lambda run; 2,000 steps / about 40 s for the interrupted direct run; 10,000 steps / 208.671 s for the gap-corridor run. Peak reported GPU allocation was 722 MB. All computation used one L4 session at a time.
- Local work used at most four CPU threads for the official metrics and candidate-pool scan. No candidate circuit loaders were modified, synthesized, or verified.

## 2026-11-08 01:51 UTC — second-basin and larger-C screens

- Ran `frontier_block_alt.py` from `df_compliant_dfpipe_affine_k2k8`, alternating 250-step `(U,w)` and `W` blocks at LR `5e-5`, with direct lambda_eff and the 3.916–3.920 Ha gap corridor. After 5,000 steps the continuous point was error_2 `0.020002089`, Lambda `282.855244`, E_gap `3.916323`, lambda_eff `46.905942`. The gap stayed near its target, but error_2 did not move below 0.020 and lambda_eff did not improve. Trace/state: `out/dflam/results/dfpipe_block_alt_seed74135.json` and `out/dflam/results/dfpipe_block_alt_seed74135_continuous.npz`; peak allocated GPU memory `721,960,448` bytes. No feasible point was found.
- Screened all 15 unique existing C=45 candidates with official `evaluate_words`. Best lambda_eff was `47.170595921` (`lead_merge_v2c`), with Lambda `286.136499`, error_1 `0.0194473`, error_2 `0.01999998`, and E_gap `3.91490001`. The official `heuristic_costs` rises from 6,662 to 6,741 Toffolis for C=44→45 (+79) with unchanged heuristic qubits. Assuming the prompt's unchanged Q=427 and the current 8,492 loader Toffolis, the predicted score for this best C=45 result is `306,820,717`, +1.12% versus the current C=44 score `303,426,714`; existing C=45 starts are not competitive.
- Resource balance remained `145.37` CU at displayed precision after the third L4 session; no session remains active.

### Updated next step

The dfpipe block-Adam basin and existing C=45 starts are closed at the recorded prices. The planned C=43 one-column drop screen and its result are recorded below. Next, test fixed-U alternating updates of w and W to avoid the unstable U steps. Keep the continuous acceptance target at error_2 `<=0.019`, E_gap `>3.914898`, with lambda_eff below `46.891989`; do not quantize until a continuous point reaches `0.017–0.019`.

## 2026-11-08 01:53 UTC — C=43 drop screen negative

- Evaluated all 44 ways to remove one C column from the current C=44 factorization using unmodified `dfthcsos.verify.evaluate_words` (one local 4-thread CPU job, 28.579 s). None met the official error gates. The best dropped column was `c=41`, but even it had error_2 `0.300375`, error_1 `1.154911`, Lambda `290.1419`, E_gap `19.9568`, and lambda_eff `105.7465`. A direct C-column deletion cannot use the C=43 cost saving.
- The official heuristic cost model confirms C=43 would save 78 Toffolis versus C=44 (6,584 vs 6,662) with unchanged heuristic qubits, but no valid deletion start exists. No GPU session was used; Colab remains at 145.37 CU with no active assignments.

### Updated next step

Keep C=43 closed unless a new lower-rank fit is found. The fixed-U alternating w/W trial is now complete and negative; move to a safeguarded line-search or structured DF-rotation initialization rather than increasing the joint-Adam step count.

## 2026-11-08 02:06 UTC — fixed-U fit and exact C-rotation screen

- The fixed-U alternating w/W run used the current C=44 point, 10,000 steps, LR `1e-5` for w and `5e-7` for W, and a 3.916–3.920 Ha gap corridor. It had no feasible checkpoint. Error_2 reached a best `0.0201323` by step 7,500, then jumped to `0.038356` at step 7,750; the final values were error_2 `0.0259835`, Lambda `283.212663`, E_gap `3.919737`, lambda_eff `46.956084`. Trace/state: `out/dflam/results/fixed_u_current_seed74136.json` and `out/dflam/results/fixed_u_current_seed74136_continuous.npz`; peak GPU allocation `706,082,304` bytes.
- Implemented `out/dflam/optimize_factor_rotation.py` for the exact orthogonal symmetry across the C columns of each rho. Applying the same O to `w` and `Woff` preserves `sum_c X⊗X`, `sum_c Woff*X`, and `sum_c Woff²`; only the L1-based Lambda_2 changes. A full identity-start pairwise sweep found no improving rotation (current Lambda_2 `269.227063` is pairwise stationary). Four Haar starts followed by three sweeps ended at Lambda_2 `364.4–372.1`; two of those extended to ten sweeps ended at `340.00` and `343.29`. The random rotations improve their own starts substantially but remain far worse than the current factor basis. No rotated candidate improves the current score. Results: `out/dflam/results/rotation_search1/rotation_search.json` and `out/dflam/results/rotation_search2/rotation_search.json` (32.403 s and 46.875 s CPU wall time).
- The official evaluator accepted the unchanged factorization selected as the best rotation result, reproducing the current word metrics. No new candidate folder or lead alert was created.
- The `luna-dflam-fixed-u` Colab L4 session was stopped. Balance remained `145.34` CU at displayed precision, usage rate `0.00/hr`, with no active assignments. Local rotation searches used at most four CPU threads.

### Updated next step

The direct Adam, block-Adam, fixed-U Adam, C=43 deletion, C=45 existing starts, and pairwise C-rotation branches are negative at their recorded gates. L-BFGS results are recorded below. The next trial is a C=45 split-column initialization, followed by a short refit to test whether the extra ensemble direction escapes the C=44 basin.

## 2026-11-08 02:11 UTC — L-BFGS remains in the C=44 basin

- Ran fixed-U L-BFGS with strong-Wolfe line search, direct lambda_eff and squared error/gap penalties for 40 outer steps on both the current and dfpipe starts. The current start converged after its first outer step to error_2 `0.019998884`, Lambda `282.790103`, E_gap `3.915865`, lambda_eff `46.897782`; dfpipe converged to error_2 `0.019998893`, Lambda `282.808256`, E_gap `3.915876`, lambda_eff `46.899363`. The remaining 39 outer steps did not move either point. Neither reached error_2 `<=0.0185`; both have slightly higher lambda_eff than the current official baseline. Traces/states: `out/dflam/results/lbfgs_fixed_u_{current,dfpipe}.json` and matching `_continuous.npz` files.
- Peak GPU allocation was 713 MB (current) and 853 MB (dfpipe); measured optimizer time was 8.168 s and 3.112 s. Session `luna-dflam-lbfgs` was stopped; no active sessions remain. Balance is `145.26` CU at displayed precision.

### Updated next step

Create a C=45 start by splitting one current C column into two copies scaled by `1/sqrt(2)` (including its W offset). This is an exact factorization identity at initialization: it preserves `sum_c X⊗X`, `sum_c Woff*X`, `sum_c Woff²`, Lambda_2 and the current word table. The verifier cost model adds 79 Toffolis while Q stays in the same bracket. Run official `evaluate_words` on the split start, then try the same line-searched fixed-U w/W refit. Keep it only if lambda_eff improves enough to offset the +79 Toffoli cost.

## 2026-11-08 02:35 UTC — lead retask to masked QAT; initial recovery inconclusive

- Re-read `prompt.md`, the newest lead message (02:18 UTC), and this report. The lead closed the lambda/shape branch and assigned masked QAT for loader co-design: quantify free-bit fraction versus official error_1/error_2 for forced-zero and arbitrary/adversarial low-bit policies, with recovery of unmasked angles, weights, offsets and one-body rows.
- The previously active C=45 joint L-BFGS session was idle and had no joint-fit outputs (`colab ls` contained only its input and source files). I stopped it. That experiment therefore has no result to report; balance at the time was 145.18 CU, down 0.08 CU from the preceding report snapshot, and no assignments remained.
- Added `out/dfmask/mask_qat.py`, which keeps an explicit low-bit policy (`zero`, `ones`, or seeded `random`), fits unmasked two-body angle levels and `w` through the exact two-body residual, and checkpoints its best quantized state. Added `finish_mask_candidate.py` to tune W offsets toward a 3.9151 Ha gap, re-encode masked one-body rows, save exact masks, and run the official `evaluate_words`/`passes_accuracy` checks.
- First forced-zero trial: AREF `0.02`, KMAX `4`, 20,000 requested steps, L4, theta/w learning rates `1e-5`. At step 1,000, free-bit fraction was `3.9538%`, best surrogate error_2 `0.020320`; at steps 2,000–4,000 the instantaneous error_2 jumped to `0.0392–0.0356`, while best stayed `0.020311`. I interrupted the local CLI call; the remote cell continued in Colab, so no output file had yet been committed when checked. No official candidate is established from this run.
- A lower-rate 10,000-step retry was queued while the first remote cell was still busy. At the last check the session was still executing the first run, balance was 145.04 CU (145.18 before this L4 session), usage 1.94 CU/hr; no result from the queued retry yet. The first local-call interruption did not stop the remote notebook cell, so retrieve or stop that session before scheduling further work.

### Updated gate status and next step

The required forced-zero/arbitrary policy table, official error_1/error_2 results, saved mask arrays, and any passing masked candidate are still open. The first QAT trajectory did not reach error_2 `<=0.020`; no lead alert or score claim is warranted. Once the active cell ends, download its checkpoint, evaluate with unmodified `evaluate_words`, then run the lower-rate recovery and compare zero/all-ones/random patterns at increasing AREF. Recover one-body rows and W offsets on any two-body point near the threshold, and report the exact masks and resource use.

## 2026-11-08 02:39 UTC — lower-rate forced-zero retry underway

- Restarted the L4 kernel to terminate the first 20,000-step cell after it remained busy without producing a result file. The queued retry then started with checkpointing enabled; this avoided running both jobs concurrently.
- Retry settings: AREF `0.02`, KMAX `4`, 10,000 steps, forced-zero bits, learning rates `2e-6` for angles and weights. At step 500 (16.3 s), best surrogate error_2 was `0.02034214` at `3.9538%` free bits. Its best state is checkpointed to `/content/mask_a002_zero_slow.npz` at each log interval; official metrics are not yet computed.
- Colab balance is `144.88` CU, usage `1.94 CU/hr`, with one L4 assignment active. Continue from its checkpoint, then download and run the local official evaluator before selecting further masks.

## 2026-11-08 02:49 UTC — 2% mask remains infeasible after long recovery

- The 10,000-step lower-rate run completed in 316.24 s. Forced-zero AREF `0.02`, KMAX `4`, free-bit fraction `3.9538%`: best surrogate error_2 `0.020254529`, still above the limit. It began jumping above `0.03` after step 6,500. Full output: `out/dfmask/results/mask_a002_zero_slow_final.npz`; an 8,000-step checkpoint is also retained.
- Official `evaluate_words` on that final point returned error_1 `0.029550302`, error_2 `0.020254524`, Lambda `285.339796`, E_gap `4.155171876`, lambda_eff `48.518103204`; it fails both accuracy limits. The 2,500-step raw checkpoint gave error_1 `0.029170067`, error_2 `0.020272415`, gap `4.156435654`.
- Re-encoding the one-body rows by overlap-only coordinate descent worsened error_1 to `0.056380420`; four sweeps changed only three words and did not help. A direct one-body angle STE objective improved its surrogate only to `0.05209633` by step 500, then drifted upward through step 4,500; the cell was interrupted. Checkpoint: `out/dfmask/results/mask_a002_zero_both_checkpoint3500.npz`. This indicates W offsets must be included in the one-body recovery objective.
- L4 balance after the 316 s body fit and interrupted one-body trial is `144.56` CU; usage `1.94 CU/hr`. The session remains allocated but idle; the first long run and one-body trial were interrupted by kernel restart after preserving checkpoints.

### Updated next step

Sweep a lower AREF (start at `0.015`) under forced-zero bits to find a two-body fit at error_2 `<=0.020`. Then recover the one-body rows jointly with W offsets under an E_gap floor penalty and check both errors with official `evaluate_words`. Only after a forced-zero point passes should we spend time on all-ones/random low-bit policies; keep masks and candidates in separate output folders.

## 2026-11-08 03:07 UTC — forced-zero masked candidate passes at 2.78% combined

- Ran AREF `0.015`, KMAX `4`, forced-zero two-body QAT for 10,000 steps on L4 (307.63 s). The mask frees `2.9143%` of two-body bits (`13.0280%` of entries have at least one free bit); best surrogate error_2 was `0.019967918`. Official raw check: error_2 `0.01996791845`, error_1 `0.0265781201`, E_gap `4.157368266`.
- Refit the W offsets by least squares to restore the original h1′ matrix. The unregularized fit has h1′ residual `0.0124715` and W-offset change Frobenius norm `0.113168`; with one-body low bits forced to zero, the starting error_1 fell to `0.023564201`. Regularized fits were worse: ridge fractions `1e-4`, `1e-2`, and `1` gave error_1 `0.0236878`, `0.0251529`, and `0.0261427`; re-encoding exact eigvectors directly was also worse (`0.05477`).
- Added an exact discrete one-body search using the official matched-eigenvalue reconstruction objective. Two coordinate sweeps changed 2,550 then 1,917 high-bit coordinates, reducing error_1 from `0.023564201` to `0.014308527`. Unmodified official `evaluate_words` then returned error_1 `0.01430852739`, error_2 `0.01996791845`, Lambda `285.575843`, E_gap `4.161596478`, lambda_eff `48.57554895`; `passes_accuracy=True`.
- Candidate and exact masks are saved at `out/dfmask/candidates/a015_zero_qat/` (`submission.npz`, `masks.npz`, `metrics.json`). Free fractions: one-body `0.78728%`, two-body `2.91434%`, combined across both tables `2.78183%`. This is an accuracy pass for the forced-zero policy; no loader synthesis or score gain is claimed.
- A joint one-body/W Adam run from the same factorization improved its surrogate error_1 only to `0.05264` and was stopped at step 4,500; the least-squares W-offset fit followed by discrete coordinate search was much more effective. The `AREF=0.02` forced-zero body fit remains negative at error_2 `0.020254524`.
- L4 balance moved from `145.18` to `143.91` CU across this mask session, uploads, and interrupted attempts; usage rate is `1.94 CU/hr`. The last kernel restart left the session allocated but idle.

### Updated next step

Test AREF `0.016` under forced-zero bits with the checkpointed body QAT; if it passes error_2, repeat the W-offset restoration and exact one-body greedy fit. Then evaluate `ones` and seeded-random patterns at AREF `0.015` under the same official metric. Preserve a separate candidate and mask per policy and report the worst observed errors.

## 2026-11-08 03:24 UTC — all-ones low bits also pass after recovery; 3.11% zero case misses

- Forced-zero AREF `0.016`, KMAX `4`, 10,000-step L4 run took `309.95 s`, with `3.1141%` two-body bits free. Best surrogate error_2 was `0.020019093`; official error_2 `0.0200190895`, error_1 `0.0271451515`, E_gap `4.154611276`. It is a near miss, not a valid candidate. Artifacts: `out/dfmask/results/mask_a016_zero_final.npz` and `a016_zero_final_raw/`.
- Adversarial all-ones low-bit policy at AREF `0.015` used 10,000 steps / `311.02 s`; best surrogate error_2 `0.019973482` at `2.9143%` two-body free bits. Official raw metrics were error_1 `0.0264355100`, error_2 `0.0199734803`, gap `4.155381577`.
- Applying unregularized least-squares W-offset restoration (`||ΔW||_F = 0.106514`) reduced the masked-base error_1 to `0.023518392`; the exact discrete one-body search changed 2,523 then 1,875 high-bit coordinates and achieved official error_1 `0.0143801293`, error_2 `0.0199734803`, E_gap `4.158295620`, lambda_eff `48.56541052`. `passes_accuracy=True`. Candidate plus exact masks: `out/dfmask/candidates/a015_ones_qat/`.
- Balance is `143.42` CU at displayed precision, usage rate `1.94 CU/hr`; the shared L4 session is idle between runs. A seeded-random arbitrary policy is next. All-ones and zero results are separate measured policies; neither alone proves robustness over every possible free-bit assignment.

### Updated next step

Run one seeded-random low-bit policy at AREF `0.015`, recover W and one-body rows through the same least-squares plus greedy method, and evaluate officially. Then decide whether additional random assignments are needed to characterize worst observed error; report the measured policy set as a sample rather than claiming exhaustive worst-case coverage.

## 2026-11-08 04:02 UTC — AREF 0.0155 passes for forced-zero and all-ones

- Forced-zero AREF `0.0155`, KMAX `4`, 10,000-step two-body QAT took `320.12 s`; body free-bit fraction `3.01413%`, best surrogate error_2 `0.019989778`. After W-offset least squares and two exact one-body high-bit sweeps, official metrics were error_1 `0.014304924`, error_2 `0.019989775`, E_gap `4.160568932`; `passes_accuracy=True`. Combined free fraction is `2.87609%`. Candidate/masks: `out/dfmask/candidates/a0155_zero_qat/`.
- All-ones AREF `0.0155`, KMAX `4`, 10,000-step body QAT took `316.44 s`; best surrogate error_2 `0.019995703`. The W-offset fit had `||ΔW||_F = 0.119581`; exact one-body sweeps changed 2,565 then 1,915 high-bit coordinates. Official metrics: error_1 `0.014276798`, error_2 `0.019995696`, E_gap `4.160630554`; `passes_accuracy=True`. Combined free fraction `2.87609%`. Candidate/masks: `out/dfmask/candidates/a0155_ones_qat/`.
- The AREF `0.016` forced-zero, all-ones and seeded-random body fits all missed error_2 narrowly: `0.0200190895`, `0.0200159231`, and `0.0200158068`. Thus the largest currently passing AREF tested is `0.0155` for forced-zero and all-ones; random at `0.0155` remains to be checked.
- Worst official errors among the passing policies so far are error_1 `0.014304924` and error_2 `0.019995696`; the strict floor is met with E_gap `>4.1605`. These are selected patterns (zero or all-ones), not exhaustive coverage of every arbitrary assignment.
- L4 balance is `142.13` CU, usage `1.94 CU/hr`, with the session allocated idle. The two 0.0155 training jobs used `636.56 s` total accelerator wall time; official verification and one-body/offset recovery ran locally.

### Updated next step

Run one seeded-random pattern at AREF `0.0155`. If its body fit passes, apply the same W-offset restoration and exact greedy one-body search. Then consolidate the per-policy free-fraction/error table and hand the three candidate NPZs plus exact masks to the lead; describe worst-case scope as the sampled policies, not all possible codes.

# Mission luna-adapt: invsqrt adaptive row/rank exponent code

No candidate is ready. Gate 1 passed, and a line-293 adaptive encoder/decoder pair is priced at 50 mean Toffoli-like operations, but the adaptive coefficient table did not clear its cost screen. Follow-up V11 angle and q23 screens found no integrated improvement. No candidate KMB or official candidate verification exists.

## 2026-11-07 22:49 UTC — gate 1 passed; gate 2 remains open

### Reproduction

- Read the requested reports and provenance. The protected V11 KMB is unchanged: SHA-256 `95621d7ee3e13d91d27b2ee8627cd96d861a2ce696a0fa3afee2e1e01465316d`.
- Exported a working KMX copy to `out/luna_adapt/repro/v11_invsqrt.kmx`; its SHA-256 is `8c72c9fa63e1df911ecf1266ed40909ec8167cca14dc500385c0af5a132ecf36`.
- Recomputed exact expected Toffoli cost over 869 independent HMR outcomes using the invq-I tool: `328628479/262144 = 1253.6181602478027`. Saved at `out/luna_adapt/repro/v11_expected_costs.json`.
- Copied the official verifier unchanged to `out/luna_adapt/inputs/verify_submission_invsqrt.py`. Source and copy hashes match at `ddef520dec6b68d1cf0a6f328ddd36d79eb84570b9192cf3f7acaf073f06733a`.
- Reproduced the original invq-c map and official fixed-point phase comparison over all 3,133,452 inputs: 0 collisions, 256 rows, maximum occupancy 16,384, 38 arbitrary rotations, worst error/tolerance `0.6103952561594447`, and `T/4=255.24709229376015`. Saved at `out/luna_adapt/repro/adaptive_reproduction.json`.
- Tested a high-aligned rank variant, `rank=(t << c)|tag`, which preserves the 38-rotation phase model. After correcting the e=21 special case to `c=0`, it is injective over the full domain and passes all inverse checks; the same worst error/tolerance and T/4 result were reproduced. Saved at `out/luna_adapt/repro/high_aligned_adaptive_reproduction.json`. The earlier collision was a checker-code bug for e=21 and is superseded by the corrected result.

The inferred Q61 baseline price before encoder/table changes is `1253.618160 + 255.247092 = 1508.865253` cost units, leaving about `65.23` mean-Toffoli units to the stated Q61 break-even. This implies a priced Q61 score of about `92040.78`, below the protected baseline by about 3,979, but remains a paper price, not a measured candidate score.

### Encoder evidence and current gate status

The operational pre-lookup handoff in the flattened V11 KMX is at line 523 (the line-window report labels 24–523 as normalization/packing). A vectorized basis simulation over every x found no guarded computational gates through the boundary. It used HMR outcome zero; because the computational state has no measurement-conditioned gates in that region, the simulated basis functions are outcome independent. The detailed boundary table is `out/luna_adapt/repro/v11_handoff_523_analysis.json`.

At that boundary, the live wires are `q0..q21,q23,q24,q25` (25 wire functions). Their exact function rank including the constant is 26. The adaptive 22-bit target functions have rank 23 including the constant, and the joint source-plus-target rank is 47. Therefore, for a clean reversible map at this interface, adding all target functions needs at least 21 nonlinear reversible gates, and the inverse needs at least 24. The combined function-space lower bound is 45 Toffoli-like gates before any table change, bridge, or cleanup overhead. Supporting data: `out/luna_adapt/repro/handoff_encoder_rank_lower_bound.json` and `out/luna_adapt/repro/adaptive_target_rank.json`.

This is a lower bound, not an encoder price. It excludes measurement-assisted alternatives and does not prove a 45-gate construction exists. No exact reversible encoder/decoder was generated, so the +65 gate is **not passed**. The branch is paused before table synthesis and integration; this is a failure to establish the budget, not a mathematical proof that every adaptive encoder exceeds it.

A 45-CX rank-tag correction schedule was derived from the exact per-exponent mapping deltas, using q23–q41 threshold flags plus q47 for e=0. It assumes the row/coordinate permutation is already aligned and does not solve the reversible q0 transfer, q23 cleanup, inverse threshold decoding, or phase repairs. Artifacts: `out/tools/derive_flag_tag_schedule.py` and `out/luna_adapt/repro/flag_tag_cnot_schedule.json`.

### Table price screen

For the 256 adaptive rows, the three Q41-quantized coefficient words add 102 independent non-address output bit functions. The address plus coefficient functions have exact GF(2) rank 111 including the constant, so materializing all coefficient outputs needs at least 102 nonlinear basis extensions. The coefficient-bit ANF union contains all 247 nonconstant monomials of degrees 2–8. These are exact truth-table structure counts, not a synthesis cost. Reproduce them with `out/tools/price_adaptive_table.py`; results are in `out/luna_adapt/repro/adaptive_table_boolean_stats.json`. The V11 lookup has 165 CCX and 47 outputs; no adaptive lookup circuit or measured delta was built. The `+65` margin therefore cannot be certified from this screen.

The function-rank lower bound leaves at most about 20 net Toffoli units for the table and all remaining encoder overhead if the total is to stay under +65. Table synthesis at or near the current 165-CCX block is an unproven requirement. The recovered lookup builder explicitly has no arbitrary coefficient-table synthesis path yet (`bundle/sol_decomp/builder/lookup.py` notes this gap).

### Gate ledger

1. **Reproduction:** PASS. Baseline mean cost and adaptive full-domain map/phase were reproduced.
2. **Encoder:** NOT PASSED. No exact reversible circuit or exact mean cost/peak was obtained. The 45-gate reversible function-space lower bound is recorded above.
3. **Adaptive lookup:** NOT RUN. No coefficient table compiler was built.
4. **Integration and exact all-outcome certification:** NOT RUN.
5. **Official verifier at two salts:** NOT RUN. No candidate KMB exists.

### Resource log

All heavy full-domain numeric and Boolean-function calculations ran on Colab CPU Standard sessions. All sessions were stopped; none remains idle. The CLI balance went from 145.98 to 145.96 CU across the five sessions after gate 1 (rounded to 0.01 CU, so per-session charges are below the display resolution). Earlier gate-1 and normalization-simulation session balance snapshots were not retained.

| Session / command | Machine | Measured job wall time | CU |
|---|---|---:|---:|
| `luna-adapt`: reproduce adaptive code/phase with `out/tools/reproduce_adaptive.py --inputs /content --output /content/adaptive.json` | CPU Standard | 9.538 s | Not captured per session; included in earlier balance snapshot |
| `luna-highalign`: install `kickmix==1.0.0 numpy scipy numba`; run `check_high_aligned_adaptive.py --inputs /content --output /content/high_aligned_result.json` | CPU Standard | 13.8 s combined install/exec; 6.012 s measured script | <0.01 at displayed precision |
| `luna-boundary`: run `analyze_v11_handoff.py` through KMX line 523 over the full x domain | CPU Standard | 4.8 s | <0.01 at displayed precision |
| `luna-mapcheck`: run `check_encoder_mapping.py` over all x after the proposed odd-class shift | CPU Standard | 12.8 s | <0.01 at displayed precision |
| `luna-linear`: exact affine, quadratic, q23, rank-bound and exponent-feature screens; includes a 2.15M-vector unique-difference calculation | CPU Standard | 2.0–11.2 s per job; 6 jobs | <0.01 at displayed precision |
| `luna-ranks`: full-domain adaptive target function rank | CPU Standard | 6.4 s | <0.01 at displayed precision |

No local job used more than one core; local work was file inspection, small 256-row table counts, and script generation. No full-domain official verifier or exhaustive phase/basis certification was run.

## Historical next work (superseded 2026-11-08)

The original next step was a flag-assisted adaptive encoder/table build. Its table gate was not passed; details below. Current follow-up is tracked in `out/PROPOSALS.md`.

## 2026-11-08 00:18 UTC — adaptive table negative; V11 follow-up screens

### Adaptive branch gate update

- The exact line-293 encoder/decoder pair is recorded at `out/luna_adapt/line293_encoder/`: 50 expected Toffoli-like operations (CCX plus CSWAP), 44 touched wires in its local support, and a full-domain forward/inverse basis check with no code mismatch or dirty reset. Its output clears q23 and maps the 22 data bits to the adaptive row/rank code. This is a local module result; whole-circuit peak Q and phase integration remain unproved.
- The table gate failed the current cost screen. At Q41, adaptive coefficients need 102 independent non-address output functions; their ANF union uses all 247 nonconstant monomials of degrees 2–8. The straightforward shared-ANF screen is 247 ANDs, and the recursive Shannon/ANF search at Q28 still needs 1,087 AND nodes. Neither is a physical lookup synthesis or a universal lower bound, but neither meets the remaining table allowance (about 15.2 mean Toffoli after the 50-gate encoder pair and the Q61 score margin). The table branch is stopped here; no adaptive KMB was built.
- The Q28 truncation screen remains negative: retaining all degree-8 terms gives worst error/tolerance 0.7322 and T/4 258.11; dropping degree 8 or lower performs much worse. Existing direct q23 affine/quadratic fits using q0–q21 and V11 threshold controls also failed at this boundary.

### Angle screens

- Per-rotation additive-error allocation over all 3,133,452 inputs converged with maximum budget ratio `0.9999999999999983`. Its modeled T/4 is 286.0041 versus 295.0908 under equal epsilon, saving 9.0867 T/4; with a 0.9 safety factor the model gives 286.8766, saving 8.2142. This is not directly reflected by the official verifier: the verifier assigns one shared epsilon to all abstract `Z_POW` rotations. The result is only a local allocation estimate unless rotations are compiled into actual gates.
- A probe of deterministic pygridsynth for rotation 0 at epsilon `1.4567e-12` returned 318 primitives including 124 `T` gates and six `W` gates, compared with the verifier model's 27.23 T for that rotation. This single probe does not establish a full-circuit synthesis cost, but it is not an attractive direct implementation of the allocation. Source: [pygridsynth](https://github.com/quantum-programming/pygridsynth).
- A 41-variable cutting-plane LP refit of all V11 rotation angles converged after three full-domain separations. The fitted minimum absolute margin is `3.1765959813987325e-12` turns, essentially unchanged from the baseline `3.1765959813993444e-12`. Modeled T/4 changes from 295.090823889 to 295.090823465, a saving of only `4.24e-7`; estimated Q62 score is 96019.95699. The model fit is limited to angle deltas within ±`1e-5` turns and no KMB was built. Artifacts: `out/tools/refit_v11_all_rotation_angles.py`, `out/luna_adapt/repro/v11_all_rotation_refit.json`.
- The previous single-rotation deletion LP had negative predicted-margin upper bounds for all 41 features; the best is `-3.2711e-12` turns. Within the same fitted coefficient box, every multi-deletion model is a subset of a corresponding 40-feature model, so a 39-feature search cannot pass without changing the other phase features or architecture. No pair search was run.

### q23 lifetime screen (new active proposal)

- Expanding the exact line-293 GF(2) screen to all distinct non-target wire functions found an affine identity over all x: `q23 = q25 xor q27 xor q29 xor q31 xor q33 xor q35 xor q37 xor q39 xor q41 xor q42`. The basis simulation through line 293 found no guarded computational gates, so this identity is outcome-independent at that boundary. It costs 10 CX to clear or recreate q23 while these source wires are intact. Result: `out/luna_adapt/repro/q23_all_wires_line293_fit.json`.
- q23 has 294 static references in the KMX (212 Toffoli-like/computational, including 46 CCZ; 82 phase-only). It is a control for 15 CCX and the selector for 15 CSWAP gates; the expected-cost report gives probability 1 for each of those 30 gates, plus 3.492 expected CCZ gates that touch q23. Replacing each q23 control independently with its 10-bit XOR expansion would add about 301.43 mean Toffoli-like operations, far above the Q61 overhead ceiling of about 25.39. This prices the naive expansion only; no liveness-preserving global rewrite was built, and the line-293 identity is not yet proved at later use sites.
- The next proposal is a global q23 basis-change/lifetime rewrite that exploits common controls across those use sites. Its pass gate is a proved Q61 peak with added expected cost at most 25.39; otherwise stop it. The static use map is `out/luna_adapt/repro/v11_q23_usage.json`; the analyzer is `out/tools/summarize_q23_usage.py`. This proposal is started at the exact identity/use-count screen, not integrated.

### Gate ledger and resources

1. Reproduction: **PASS**.
2. Encoder: local line-293 pair priced at 50; **whole-circuit Q/phase integration not passed**.
3. Adaptive table: **NOT PASSED** at the current cost screen; adaptive branch stopped.
4. Complete KMB, exact all-outcome candidate certification: **NOT RUN**.
5. Official two-salt full-domain candidate verification: **NOT RUN**.

| Session / job | Machine | Measured compute time | CU change |
|---|---|---:|---:|
| `luna-epsalloc`: full-domain margin collection and scaled convex allocation; first unscaled solve hit its SLSQP iteration limit | CPU Standard | 39.47 s + 12.90 s | Below 0.01 at displayed precision |
| `luna-gridsynth`: pygridsynth install/probe, exact line-293 q23 affine/quadratic screen, and 41-angle full-domain LP refit | CPU Standard | 0.10 s probe; 2.08 s q23 screen; 17.80 s angle refit; plus installs/file operations | Balance 145.88 → 145.82 CU (rounded) |

## 2026-11-08 01:05 UTC — current-base exact check; adaptive table search update

### Lead state and Colab cleanup

- Re-read the newest `LEAD_TO_AGENT.md` entry: team best `13b5bf7a` is V11 plus Hosen42 carry erasure and the identity CSWAP removal; its lead score was 95,492.98 at 200M shots. `out/LEAD_REQUESTS.md` and files in `out/lead_results/` were absent.
- At the first `colab sessions` check, one unnamed backend assignment appeared, but `colab status` and `colab log` could not resolve its ID; the previous report also identified the unnamed assignment as not owned by this task. I left it untouched. All five sessions created for this continuation were stopped. Final `colab sessions` showed none; usage showed zero active assignments. Balance moved from 145.81 to 145.79 CU at displayed precision.

### Current team-base evidence (not a new candidate)

- Copied the lead's named read-only KMB to `out/luna_adapt/repro/team_best_13b5bf7a.kmb` without changing the source. KMB SHA-256: `13b5bf7a18bce52a19c17e929869b852c0a1bb58d1d49bd7781570cc9ca762c9`. Reparsed KMX SHA-256: `b43482a503429b58ebca30faa502fe319de3806940f0e31d20bed36da663809d`.
- Exact expected Toffoli-like mean over all 858 independent HMR outcomes: `326400255/262144 = 1245.1181602478027`. With the inherited 41-rotation `T/4=295.090823889`, expected Q62 score is `95492.9570165`.
- Ran the unchanged `certify_inv_v11_exact.py` on Colab over all 3,133,452 x values and 858 independent HMR outcomes. It found zero basis-restoration errors, zero dirty resets, and zero mismatches among all 41 arbitrary-rotation guards. The exact basis-support profile has 101 Q62 intervals. This certificate checks basis restoration and rotation guards; it does not certify the Clifford phase polynomial. Result: `out/luna_adapt/repro/team_best_13b5bf7a_exact.json` (23.64 s, peak RSS 972,928 KB); liveness: `out/luna_adapt/repro/team_best_13b5bf7a_liveness.json`.
- Read the official verifier's `--help`; the local verifier copy and source SHA-256 both equal `ddef520dec6b68d1cf0a6f328ddd36d79eb84570b9192cf3f7acaf073f06733a`. An initial attempt with default batch size 256 stopped before simulation because 3,133,452 shots are not divisible by 256. Reran the unmodified verifier with `--shots-per-x 1 --batch-size 84 --max-workers 2` at two salts. Both full-domain runs PASS on the same KMB SHA:
  - `luna-adapt-a`: score 95,493.1811882; mean Toffoli 1245.1217759; Q62; 41 rotations; worst error/tolerance 0.9993237694 at x=161.
  - `luna-adapt-b`: score 95,493.0782193; mean Toffoli 1245.1201151; Q62; 41 rotations; worst error/tolerance 0.9993237694 at x=161.
  Each run covered 3,133,452 shots. Verifier JSONs and logs are `out/luna_adapt/repro/team_best_13b5bf7a_luna-adapt-{a,b}.{json,log}`. These validate the current team base only; no `CANDIDATE READY` claim is made.

### Repriced q23 branch and adaptive table gate

- Using the lower of the two current-base official scores, the Q61 break-even is C=1565.460299. The current exact expected C is 1540.208984, leaving +25.2513 mean Toffoli-like cost for a Q61 rewrite that keeps the same phase model.
- On the current KMB, q23 appears in 285 instructions (197 computational, 88 phase/other); 15 CCX controls, 14 CSWAP selectors, and 3.492 expected CCZs are the direct control cases. A naive ten-source parity expansion prices about `(15+14+3.492)*9 = 292.43` extra expected Toffoli-like operations, far over +25.25. The exact quadratic-recovery failures after lines 16,818 and 19,382 remain applicable because the new KMX is byte-identical to V11 through line 25,929. No factored global rewrite met the price gate; close this q23 proposal unless a new shared-control construction is found.
- For the adaptive design, the same current base plus the 38-rotation model has C=1500.365253 before encoder/table changes. After the 50-operation encoder pair, at most +15.0950 expected Toffoli-like table delta remains. Against the 165-CCX V11 lookup block, that implies a target around 180.10 CCX or less, subject to exact expected-cost accounting.
- Exact GF(2) screen of the existing 169-AND lookup program: its AND-node functions with address/constant have rank 178; the Q41 adaptive coefficient outputs add 78 more independent directions, so at least 78 new AND basis functions are needed if that exact nonlinear basis is reused. Artifact: `out/luna_adapt/repro/adaptive_table_existing_basis_screen.json`. This is not a universal lower bound for a different circuit.
- Exhaustively checked all 131,328 pairs of affine address forms: no first AND product outside the address span lies in the adaptive target-plus-address span. Then scanned all second-factor pairs after each of the 28 quadratic monomial first ANDs: 14,694,400 pairs, no useful second AND (153.35 s). Expanded to 16 deterministic sampled non-monomial quadratic first ANDs and exhaustively checked second factors in each span: 23,091,200 total pairs, still no useful second AND (245.55 s). Artifacts/tools: `out/luna_adapt/repro/q41_affine_andx_search.json`, `out/luna_adapt/repro/q41_two_and_lookahead.json`, `out/luna_adapt/repro/q41_two_and_lookahead_expanded.json`, and `out/tools/search_q41_affine_andx.py` / `screen_q41_two_and_lookahead.py`. These are restricted abstract basis searches, not a proof that every ≤180-CCX table network is impossible.

### Active next build and resource log

- The q23 shortcut is closed at its present price. Keep the adaptive table compiler as the active branch: search a different, higher-degree AND/XOR basis, then price its reversible width and schedule. Gate remains total table delta ≤+15.095 mean Toffoli-like operations; no table KMX or adaptive candidate exists yet.
- Colab CPU Standard jobs: `luna-adapt-price` (exact expected cost; ~28 s CLI execution window); `luna-adapt-cert` (exact basis/rotation certificate; 23.64 s); `luna-adapt-verify` (two full-domain salts; ~100 s combined from tool polling; plus one zero-shot batch-size setup failure); `luna-adapt-q41lookahead` (14.6944M pair checks; 153.35 s); `luna-adapt-q41sample` (23.0912M pair checks; 245.55 s). Each displayed CU change was below 0.01. Every task-owned session was stopped after fetching outputs.
- Local work used one core or less: KMB-to-KMX conversion, static q23 counts, exact 256-row GF(2) table screens, pricing, and file/report updates. No local full-domain verifier or BDD certificate was run.
- Screening implementation corrections: the first table-basis replay omitted `linear` entries and stopped with a `KeyError`; the q41 first-AND draft also lacked GF dependency masks and produced a false positive. Both were corrected before the saved results above. The exact-cert Colab cell printed an IPython large-integer formatting traceback after writing its JSONs; downloaded result files were intact and their checks passed.

The unnamed CPU assignment remained untouched. Both task-owned Colab sessions were stopped. Local work used one core or less for file review and small parsing; no full-domain official candidate verifier or all-outcome candidate certificate was run.
# Mission luna-dqiwidth

## 2026-11-09 07:43 UTC — mission resumed; report section initialized
- Read `prompt_dqiwidth.md` and the newest-first `LEAD_TO_AGENT.md`. The exact-title mission section did not exist, so this section is new; the earlier long-title DQI-width block and prior `luna-dflam` / `luna-adapt` history are retained.
- Resume step from the latest relevant lead note (2026-11-08 06:05 UTC): inspect the public 877Q narrowing package and check whether its jet / outer-fold peak sources occur in cd71c482's current peak runs; price each applicable identity by T delta versus 887 T per work wire.
- Startup action was to locate the restored package and compare it with current peaks. The older DQI-width history already records that comparison as closed without an exact invocation map; this continuation follows its later 07:40 UTC shared-rematerialization next step. No candidate or circuit modified.

## 2026-11-09 08:49 UTC — affine interface borrowing adds local zero-T choices; global gate remains open

- Re-read the earlier DQI-width history through its 2026-11-09 07:40 UTC entry. Its 877Q public-identity check is already closed as unproven for cd71c482; the latest `LEAD_TO_AGENT.md` mtime remains 2026-11-08 15:43 +0100, so there was no newer handoff during this work.
- Continued the repeated-producer-delta item on unsynthesis run 42. Ten dormant targets (`q842,q843,q847,q860,q865,q867,q868,q870,q871,q872`) share the exact last-write delta `q395` at lines 51,825,488–51,825,497. An all-input/all-HMR symbolic replay found the targets pairwise distinct at peak entry; the producer-time q384–q395 values are absent from q384–q407 at both peak edges, and no target is affine-reconstructible from q384–q407. The existing full q/bit boundary screen also has zero removable targets for this run. This rejects direct reuse of that shared delta, not a general nonlinear schedule. Artifact: `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/shared_delta_run42_state_audit.json`.
- Added an interface-wire borrow screen. At each of the 1,297 non-scan peak intervals, it finds interface q wires untouched throughout the interval, tests exact affine recovery from other q values / classical bits at both unconditional edges, then matches a wire to a dormant work target that is not a recipe source. The recipes use only X/CX and two swaps, so added mean T is zero. It found options in 40 convert runs, 101 unconvert runs, and 1 unsynthesis run; source-disjoint packing permits at most 3, 4, and 1 simultaneous borrows per run, respectively. Compared with the previous exact local union, this adds six convert runs (79, 80, 128, 129, 140, 141) and twelve unconvert runs (19, 20, 45, 46, 103, 104, 148, 149, 167, 168, 241, 292). It adds none in extract, synthesis, or unextract. These are local capacity components; they do not form a global register allocation or meet the 12-wire target. Artifacts: `audit_interface_borrow_all_peaks_v2.py`, `interface_borrow_all_peaks.json`, `summarize_interface_borrow_packing.py`, and `interface_borrow_packing.json` in scratch.
- A bounded direct q-wire-product extension on the longest extract peak (run 14), synthesis peak (run 0), and longest unextract peak (run 553) found zero interface-q reconstructions at either edge, even allowing product features already present in each exact target expression plus affine residuals. This closes that restricted quadratic borrow family on the three selected intervals; general higher-degree/shared networks remain open. Artifact: `audit_interface_borrow_quadratic_selected_peaks.py` and `interface_borrow_quadratic_selected_peaks.json` in scratch.
- An initial all-peaks draft simulated gates only inside peak intervals and failed at an unmatched `POP_CONDITION` (line 54,150,874). Its interim counts were invalid, discarded, and not used. The corrected full replay applies every line, checked the source SHA-256 `a1cd8aa777442287525072ec3f5681885c6d801f19379ce842a1e4c2bc56f03a`, and completed all 60,858,577 lines. No KMX/KMB splice, candidate, official verifier, GPU, or Colab run was made; global Q remains 892.

### Resource log

- 2026-11-09 07:43–08:49 UTC: shared-delta run-42 replay, 82.055 s / 1,156,644 KiB peak RSS; run-42 interface affine check, 75.215 s / 1,156,928 KiB; full interface affine-borrow replay, 128.346 s / 2,140,292 KiB; selected quadratic-borrow replay, 89.138 s / 2,129,412 KiB. Each used one local CPU process. The invalid first all-peaks draft stopped before a saved result; its exact elapsed time was not captured. Packing / coverage joins were subsecond. No GPU or Colab use. At the 08:49 UTC check, `/` had 1.5 GiB free and scratch had 856 GiB free.

### Updated next step

Use the 18 new local borrow components only after checking composition with the exact existing rematerialization set and the current Sol-C / dqi-scan splices. The affine and bounded direct-product borrow families do not cover any extract or unextract peak; continue a shared multi-output/recomputation search there and on remaining residual runs. Do not claim a global width reduction until every section's peak has a composed schedule and the official two-salt verifier passes.


## 2026-11-09 09:00 UTC — affine borrow choices rederived on Sol-C full rewrite

- Re-read the newest-first `LEAD_TO_AGENT.md`; its mtime is unchanged at 2026-11-08 14:43 UTC, and it still provides no dqi-scan splice ranges. Replayed Sol-C's full rewritten KMX with all 840 interface inputs and independent HMR outcomes. The replay processed all 58,338,818 lines and matched the profile SHA-256 `21d685cf75e51c9af92743783872739a66d0fc14535a68437fa3e37d425d71fc`.
- Re-derived the untouched-interface-q affine borrow family at all 134 Sol-C convert peaks and 310 unconvert peaks. Options occur in 40 convert and 99 unconvert peaks; exact affine entry relations occur in 41 and 99, respectively. Each recipe is an exact boundary identity at clean unconditional edges, uses X/CX plus swaps, and adds zero mean T. Source-disjoint local packing permits up to 3 simultaneous interface borrows in a convert peak and 4 in an unconvert peak (convert capacity histogram: 94/31/8/1 peaks at 0/1/2/3; unconvert: 211/57/18/14/10 at 0/1/2/3/4). Those are per-peak capacities, not one composed schedule.
- The previous base-KMX screen and Sol-C screen do not have a reliable run-index mapping: their convert profiles have 159 versus 134 peak runs and unconvert has 315 versus 310, with changed line coordinates. I did not count the Sol-C choices as additions to the base exact-rematerialization union or combine them with it; that requires a fresh mapping or proof on Sol-C. No dqi-scan splice is available, so q855 and any affected boundaries remain separate. Global Q remains 892; no KMX/KMB/candidate or submission file was modified, and no official verifier was run.
- A first Sol-C screen stopped with an internally inconsistent partial checkpoint (44,425,688 lines reported while its listed peak endpoints reached 45,107,681). I preserved it as `interface_borrow_solc_rewrite.interrupted.json` and excluded every interim count. The clean rerun and packing artifacts are `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/audit_interface_borrow_solc_rewrite.py`, `interface_borrow_solc_rewrite.json`, `summarize_interface_borrow_solc_packing.py`, and `interface_borrow_solc_packing.json`.

### Resource log

- 2026-11-09 08:55–09:00 UTC: discarded partial replay checkpoint reported 74.346 s / 951,400 KiB peak RSS / one CPU; complete replay used 102.195 s / 2,129,184 KiB / one CPU; packing and run-join analysis took under 4 s / one CPU. The partial checkpoint's resource figure is retained as reported, but its result is invalid. No GPU or Colab use. No candidate or verifier run.

### Updated next step

Map or re-prove the exact rematerialization choices on Sol-C peak runs before composing them with these local borrow options. Re-run the boundary allocator after dqi-scan supplies its splice ranges; keep q855 separate until then. Continue shared multi-output recomputation on uncovered extract, unsynthesis, unextract, and residual unconvert peaks. Do not claim a global width reduction until every section has an exact composed schedule.


## 2026-11-09 09:08 UTC — synthesis shared-product residual screen is negative

- Continued the shared-recomputation search on the sole synthesis peak (run 0, lines 7,946,376–7,947,716). The exact-rematerialization ledger has ten dormant targets individually written by `CCX q12 q828 q_t`. Every target is q-token-untouched throughout the peak and both boundaries are unconditional.
- At both peak edges, tested each target as the current `q12 AND q828` product XOR an arbitrary affine combination of other q values, classical bits, and constant one. None of the ten had an exact entry or exit identity; source-disjoint capacity is zero. A second exact screen tested the saved direct-product atoms already present in each target's Boolean function, with an affine residual and live non-target q factors. It also found zero options. The latter replay checked the full current KMX SHA-256 against the profile; no arbitrary new product basis or general nonlinear network was searched.
- Artifacts: `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/audit_synthesis_shared_product_residuals.py`, `synthesis_shared_product_residuals.json`, `audit_synthesis_existing_product_features.py`, and `synthesis_existing_product_features.json`. No KMX/KMB or submission file was modified; no candidate or official verifier run. Global Q remains 892.

### Resource log

- 2026-11-09 09:06–09:08 UTC: shared q12/q828 residual replay, 15.496 s / 695,280 KiB; saved-feature replay, 10.587 s / 695,380 KiB; one local CPU process each. No GPU or Colab use.

### Updated next step

Continue the targeted shared-feature search on the repeated three-target unextract cohorts and the long extract/unsynthesis residual peaks. Keep each result local until its source formulas are exact at both edges, target uses are audited, and it composes with the applicable rematerialization schedule. The Sol-C and dqi-scan integration gaps remain open.


## 2026-11-09 09:12 UTC — unextract shared q108·q72 cohort is negative

- Continued on the repeated three-target producer cohort in unextract runs 541–548. The exact proof ledger identifies targets q841, q845, and q874, each written by `CCX q108 q72 q_t`. Replayed the current KMX with all 840 interface inputs and independent HMR outcomes through all eight peak intervals, verifying the full source SHA-256 `a1cd8aa777442287525072ec3f5681885c6d801f19379ce842a1e4c2bc56f03a`.
- Each target is untouched throughout each of the eight peaks, but at neither edge does `q_t XOR (q108 AND q72)` lie in the affine span of other current q/bit functions. Therefore this shared-product-plus-affine family yields zero options and zero source-disjoint capacity across all eight runs. This is a restricted product family; arbitrary changed-control or higher-degree recomputation was not searched. The global width peak remains 892.
- Artifact: `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/audit_unextract_shared_product_residuals.py` and `unextract_shared_product_residuals.json`. No KMX/KMB or submission file was modified; no candidate or official verifier run.

### Resource log

- 2026-11-09 09:10–09:12 UTC: 85.610 s / 2,037,920 KiB peak RSS / one local CPU process. No GPU or Colab use.

### Updated next step

Continue exact multi-output searches on long extract and unsynthesis residuals, where the shared-product cohorts screened so far do not yield usable boundary formulas. Keep cross-family composition on Sol-C and dqi-scan open until their exact mappings and splice ranges are available.


## 2026-11-09 09:22 UTC — affine-difference screens on extract and unsynthesis are negative

- In extract, q869 and q883 have an identical last-write delta in 84 residual peak runs (15–98) and both are untouched inside those peaks. Their XOR is not in the affine span of other q/bit functions at either edge in any run. Expanded the check to all 504 two-target identical-delta groups indexed in those same 84 runs; none had an affine pair identity at both edges, yielding zero zero-T borrow options and zero per-run capacity.
- Broadened the earlier unsynthesis run-42 test from q384–q407 to every q wire and classical-bit function, excluding each tested pair. All ten shared-delta targets are untouched through the peak, but none of the 45 target-pair XORs is affine at both boundaries; source-disjoint capacity remains zero. These screens reject this affine-difference family only, not higher-degree or changed-control networks.
- Artifacts: `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/audit_extract_shared_delta_pair_affine.py`, `extract_shared_delta_pair_affine.json`, `audit_extract_shared_delta_pairs_affine.py`, `extract_shared_delta_pairs_affine.json`, `audit_unsynthesis_run42_global_pair_affine.py`, and `unsynthesis_run42_global_pair_affine.json`. All used the exact base KMX SHA-256 `a1cd8aa777442287525072ec3f5681885c6d801f19379ce842a1e4c2bc56f03a`. No circuit or submission file was modified; no candidate or verifier run. Global Q remains 892.

### Resource log

- 2026-11-09 09:14–09:22 UTC: extract pair check over 84 intervals, 14.137 s / 804,844 KiB; expanded 504-pair check, 32.144 s / 805,060 KiB; unsynthesis run-42 all-pair check, 69.720 s / 1,160,076 KiB. Each used one local CPU process. No GPU or Colab use.

### Updated next step

The exact affine-difference family is exhausted for these residual cohorts. Continue with changed-control or shared nonlinear recomputation on extract and unsynthesis, then re-prove any useful base schedule against Sol-C and dqi-scan splice ranges before composing it. Keep the 12-wire target and all-section width gate open.


## 2026-11-09 09:26 UTC — stored direct-product screens are negative

- Extended the unsynthesis run-42 multi-output check to the saved direct-product feature family. For all ten targets, no exact entry or exit reconstruction exists from a product already present in the target expression with current non-target q-wire factors plus an affine q/bit residual. All ten targets are untouched in the peak, but this family yields zero options at the 887-T-per-wire cap.
- Ran the analogous saved-product screen across the 84 residual extract peaks (15–98) and their 504 shared-delta target groups. No target has a compatible direct-product-plus-affine formula at both peak boundaries; zero local options. Together with the earlier pair-XOR screen, the exact affine-difference and stored direct-product families are negative for these extract groups.
- Artifacts: `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/audit_unsynthesis_run42_direct_products.py`, `unsynthesis_run42_direct_products.json`, `audit_extract_shared_delta_direct_products.py`, and `extract_shared_delta_direct_products.json`. Both screens checked the exact base KMX SHA-256 `a1cd8aa777442287525072ec3f5681885c6d801f19379ce842a1e4c2bc56f03a`. No circuit or submission file was changed; no candidate or official verifier run. Global Q remains 892.

### Resource log

- 2026-11-09 09:23–09:26 UTC: unsynthesis run-42 product replay, 67.150 s / 1,159,964 KiB; extract 84-run stored-product replay, 14.182 s / 629,168 KiB. One local CPU process per job; no GPU or Colab.

### Updated next step

Continue beyond saved direct products to changed-control recomputation candidates on residual extract and unsynthesis peaks. Preserve the exactness, target-use, per-wire T-cost, and composition gates. Reapply any useful work after Sol-C and dqi-scan provide their exact ranges; global Q remains 892 until all section maxima are covered.


## 2026-11-09 09:44 UTC — 122 two-wire local schedules certified on Sol-C

- Revalidated the 368 saved passing one-gate CX/CCX rematerialization proofs against the exact Sol-C full rewrite by testing their source formulas at Sol-C peak edges; no base/Sol-C run-index mapping was used. The 260 distinct formulas produce at least one safe local rematerialization in 5/99 extract peaks, 0/1 synthesis, 45/134 convert, 99/310 unconvert, 33/103 unsynthesis, and 128/620 unextract peaks. Each counted target is untouched through its full peak interval and its entry/exit formula is exact at unconditional boundaries.
- Composed these Sol-C rematerializations with the independently rederived affine interface borrows. A sufficient source-disjoint check yields two-wire combinations in 34 convert and 88 unconvert peak runs. Selected one combination per run and replayed the full Sol-C stream with all 840 interface inputs and independent HMR outcomes. All 122 boundary certificates pass: both work targets clear at entry, the borrowed work value occupies the untouched interface wire during the interval, and every q/bit function is restored at exit. All selected rematerializations are CX, so added mean T is 0 for two freed work wires (0 T per wire). The report's per-peak candidates do not cover every run, so neither section maximum nor global Q has fallen; Q remains 892.
- Coverage summary (peak runs / single rematerialization runs / interface-borrow runs / certified two-wire compositions): extract 99 / 5 / 0 / 0; synthesis 1 / 0 / 0 / 0; convert 134 / 45 / 40 / 34; unconvert 310 / 99 / 99 / 88; unsynthesis 103 / 33 / 0 / 0; unextract 620 / 128 / 0 / 0. These are local exact options, not a complete width schedule. The current `LEAD_TO_AGENT.md` still has no dqi-scan splice ranges, so the 122 convert/unconvert schedules must be rechecked after that splice.
- Artifacts: `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/audit_remat_recipes_on_solc.py`, `remat_recipes_solc_portability.json`, `compose_remat_borrow_solc.py`, `remat_borrow_solc_composition.json`, `select_solc_two_wire_plans.py`, `solc_two_wire_schedule_candidates.json`, `verify_solc_two_wire_boundaries.py`, and `solc_two_wire_boundary_certificates.json`. No KMX/KMB or submission file was modified; no candidate or official verifier run.

### Resource log

- 2026-11-09 09:27–09:44 UTC: Sol-C rematerialization portability replay, 90.147 s / 2,172,532 KiB; source-disjoint composition analysis and schedule selection, 1.1 s combined; full Sol-C two-wire boundary replay, 86.711 s / 2,407,564 KiB. Each full replay used one local CPU process. An initial boundary-verifier attempt stopped after about 20M lines because its end-marker comparison used the wrong type; it certified no schedules and wrote no result. The corrected full replay verified the exact source hash and all 122 schedules. No GPU or Colab use.

### Updated next step

Extend exact coverage across the remaining Sol-C convert and unconvert peak runs, then target extract, unsynthesis, and unextract residual maxima. Keep the 12-wire goal open: the current local components cover only a subset, and dqi-scan ranges are still unavailable. Build no candidate until all section peaks have a composed schedule and the required exactness and verifier gates pass.

## 2026-11-09 10:18 UTC — Sol-C affine span is exhausted; parity expansion adds nine exact convert schedules

- Reapplied all 1,259 distinct saved entry/exit affine q/bit recipes to Sol-C without mapping old run numbers, then independently reran the complete q/bit boundary-span solver directly on all Sol-C peak boundaries. The target sets agree exactly on every one of the 1,267 non-scan peak runs: 5 extract, 45 convert, 99 unconvert, 33 unsynthesis, and 191 unextract runs have affine spills; no synthesis or scan peak does. The direct solve finds no new affine targets beyond the portable recipe set. All replays cover 840 independent interface inputs and independent HMR outcomes; Sol-C source SHA-256 is `21d685cf75e51c9af92743783872739a66d0fc14535a68437fa3e37d425d71fc`.
- Excluding those affine targets and every interface-borrow-compatible work target, the Sol-C residual index contains 38,162 peak-target records. Its exact producer-factor scan found 185 repeated CCX-factor groups; an exact producer-parity expansion priced 18 target recipes in convert runs 125–133, all for q864 and q891. At each entry and exit, each target is the product of two four-q-wire parities: q864 uses `(q38 xor q39 xor q40 xor q43)` and `(q650 xor q651 xor q652 xor q655)`; q891 uses the same first parity and `(q410 xor q411 xor q412 xor q415)`. Expanding each 4-by-4 product yields 16 CCX terms per clear or restore. Each target costs 224 mean T total, or 224 per freed wire, below the 887 budget. Both targets are untouched throughout each peak and their sources are disjoint. No interface-borrow option composes with these two recipes under the source-conflict check.
- A separate exact full-stream boundary replay verified all nine schedules: two work q values clear at entry, remain absent from interval q operands, and restore at exit from exact producer and control-parity identities. Each run saves two work wires at +448 mean T total. These nine runs do not overlap the earlier 122 certified rematerialization-plus-interface-borrow schedules, so the current local two-wire schedule set covers 131 peak runs, not every section peak. All six non-scan sections still have uncovered 52-work-wire peaks; global Q remains 892. The previously checked direct stored-product family did not expand products of q parities; this producer-derived expansion is a distinct exact family and supplies the missing Boolean distributivity step.
- Artifacts in `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/`: `boundary_affine_recipes_solc_portability.json`, `audit_peak_boundary_reconstruction_solc.py` / `solc_peak_boundary_reconstruction.json`, `index_solc_residual_write_use_subexpressions.py` / `solc_residual_write_use_subexpression_index.json`, `audit_shared_ccx_parity_reconstruction_solc.py` / `solc_shared_ccx_parity_reconstruction.json`, and `verify_solc_shared_ccx_parity_boundaries.py` / `solc_shared_ccx_parity_boundary_certificates.json`. No KMX/KMB, candidate, or submission file was modified; no official verifier was run. The index pass excludes q855 pending dqi-scan's splice ranges.

### Resource log

- 2026-11-09 09:46–10:18 UTC: affine-recipe portability replay, 90.206 s / 2,133,908 KiB; complete direct Sol-C q/bit span solve, 144.836 s / 4,789,464 KiB; corrected residual producer index, 107.898 s / 2,631,068 KiB; shared-factor parity reconstruction, 107.008 s / 2,124,788 KiB; nine-schedule full boundary replay, 91.429 s / 2,144,884 KiB. Each completed run used one local CPU process. A conditional-boundary guard initially stopped the portability draft; after excluding non-unconditional peaks it completed. The first producer-index run completed replay but hit a tuple/dict error while assembling its summary, so it wrote no result; the corrected run completed. The first boundary-certificate draft was stopped after 10M lines when its cost-field lookup did not match the artifact schema; the corrected full replay certified all nine runs. No GPU or Colab use. `/` remained at 1.5 GiB free; scratch had 855 GiB free.

### Updated next step

The direct affine family adds no Sol-C coverage; continue exact shared recomputation on residual extract, synthesis, unconvert, unsynthesis, and unextract peaks, and search for additional producer-parity factors outside the nine convert runs. Reapply any local schedule after dqi-scan provides splice ranges. Keep Q at 892 until every section maximum has an exact composed schedule and the official two-salt verifier passes.

## 2026-11-09 10:44 UTC — all residual CCX parity producers add 45 new peak-run options

- Screened Sol-C phase-control-only work targets: 1,928 targets across 184 unconvert, unsynthesis, and unextract peak intervals are used only by CZ gates. A full exact replay searched for a direct identity `q_t = q_a AND q_b` at both boundaries using q sources that are never written in the interval. It found zero recipes in all 184 intervals. This closes that direct q-pair family only; parity products were not included in this pass. Artifacts: `scan_solc_peak_control_only_targets.py`, `solc_peak_control_only_targets.json`, `audit_solc_phase_control_products.py`, and `solc_phase_control_product_options.json`.
- Broadened the exact producer-parity search from repeated CCX-factor groups to every residual dormant target whose latest producer is an unconditional CCX. Among 2,157 such target/run candidates, exact entry/exit q-span identities plus Boolean product expansion produce 174 source-disjoint clears in 54 peak runs: extract 14 runs / 32 wires, synthesis 1 / 10, convert 9 / 90, unconvert 0, unsynthesis 18 / 21, and unextract 12 / 21. Each chosen target costs at most 887 mean T per freed wire (section maxima: 875, 686, 686, 0, 280, and 868 T, respectively). The nine convert runs 125–133 overlap the earlier q864/q891 schedules and add other targets; the other 45 run keys are new relative to the 131 previously scheduled runs. These are exact boundary components; their restore placement and cross-run allocation are still open, so no section maximum or global Q reduction is claimed. q855 remains excluded pending dqi-scan's splice ranges.
- Replayed the full Sol-C source independently to certify every selected recipe: exact producer relation, exact parity representation of the producer value and controls at both boundaries, exact distributive expansion into CX/CCX terms, target absence from interval operands, clean boundaries, and no cross-target source conflicts. Source SHA-256 is `21d685cf75e51c9af92743783872739a66d0fc14535a68437fa3e37d425d71fc`. Across the existing 122 two-wire schedules, the nine q864/q891 schedules, and these 45 newly covered run keys, local exact components now touch 176 distinct peak runs. Q remains 892 because this is not yet a complete schedule.
- The first all-residual parity draft applied an unconditional producer equation to a conditional q845 producer and stopped without a result. A second draft hit an exact producer/peak mismatch at q845; the corrected search rejects such mismatches as non-options and completed. The first boundary verifier draft had a syntax error and never launched; the corrected full replay verified all 54 selected runs. No KMX/KMB, candidate, or submission file was changed; no official verifier was run.
- Artifacts: `audit_all_residual_ccx_parity_solc.py`, `solc_all_ccx_parity_reconstruction.json`, `verify_solc_all_ccx_parity_boundaries.py`, and `solc_all_ccx_parity_boundary_certificates.json` in `/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/`.

### Resource log

- 2026-11-09 10:18–10:44 UTC: Sol-C control-only structural scan, 30.027 s / 98,116 KiB; direct stable-q-pair replay, 194.875 s / 2,167,868 KiB; all-residual CCX-parity replay, 129.811 s / 2,141,904 KiB; full 54-run boundary certificate replay, 91.542 s / 2,215,572 KiB. Each completed replay used one local CPU process. The two rejected parity drafts reached about 40M lines each before stopping; their final resource summaries were not written. The syntax-only verifier draft exited before replay. No GPU or Colab use. At the 10:44 UTC `date -u` check, `/` had 1.4 GiB free and scratch had 855 GiB free.

### Updated next step

Turn the exact local recipes into non-overlapping live-range schedules: merge repeated peak occurrences for each target, delay restoration until a clean point before its first later q use, and check exact work occupancy so restoration does not recreate a 52-wire interval. Then continue the uncovered unconvert and residual section peaks. Keep the 12-wire objective and official two-salt verifier gate open; no candidate is ready.
