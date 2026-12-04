CANDIDATE READY: /workspaces/dfthc_work/sol_inv/out/candidates/late_cleanup_lazy_v1/invsqrt.kmb cost 97468.65594379

# invsqrt decompilation and optimization report

_Last updated: 2026-11-07 22:49 UTC. Started 22:04 UTC. Initial report written within the requested 30 minutes._

## Executive summary

**Continuation in progress (22:49 UTC):** the newest staged lead benchmark is **95,849.475**, from the 21:54 lead note; the older 96,019.96 comparisons below are historical. All previous jobs were complete. A new source-dependent column-erasure screen and a pair-compressed Gidney/CDKM adder are being checked. The latter adapts the staged Sol-B generic carry checkpoint to the independent architecture; generated plans predict 26 expected Toffolis for a 21-bit short add at nine helpers, versus the old borrowed-bit family's roughly 35--48. These are **unverified component estimates**, not a circuit gain. No new READY candidate.

**Previous continuation status (22:17 UTC):** two complete **Q58 / 45-rotation** controls now pass both official full-domain salts. Exact carry-tail cuts and row reordering improve the second to **182,880.04424 / 182,880.34040**, with exact expected mean **2828.5 Toffolis**. These are negative scoring controls, not READY. Independent certificates exhaust **all 14! row orders at each of seven helper budgets**. Even the tested family's best component-only price is **100,663.63**, above the team's **96,019.96**, with all omitted stages hypothetically free; the complete generated frontier bottoms at **179,372.63, Q62** (estimate, not a new official result). Immediate quadratic erasure of used derivative/coordinate controls also fails the tested exact subset screens. No competitive architecture gain was found.

**Current priority (lead 12:50 UTC):** design and price a new qubit-lean architecture targeting cost <=88,000. The prior one-Toffoli cleanup line is stopped. Sol-B owns further incremental rewrites; the lead reports its Syed-based team candidate at about 96,585.7. The older READY artifact below remains valid evidence but is not the current team best. No new architecture gain is claimed. A complete independent **Q56 architecture now passes two official full-domain salts**, but costs **286,459.83 / 286,459.80** because it uses 354 arbitrary rotations. It is a negative-cost research control, not a READY improvement.

**New improved candidate is ready:** `out/candidates/late_cleanup_lazy_v1/invsqrt.kmb` passes two official full-domain salts at **97,468.65594 / 97,468.61301, Q62**. It stacks Sol-B's four-Toffoli hoist with a new **501/1024 = 0.4892578125 mean-Toffoli reduction** in table-aware measurement cleanup. Rotations, angles, and numerical margin are unchanged. This improves the imported 97,499.09 candidate, but remains above the 97,066 portfolio target. SHA-256: `b47198a3fc6744575f4ac7ba701f5b692335c0ba35d7c0106c2ed8996bb4322d`. The public circuit is regenerated **byte for byte** by `out/builder/build.py`, with the exact original KMB SHA-256 and zero KMX diff. Fresh unmodified official full-domain verification passes at two salts. The generator now contains recovered normalization and affine/AND lookup source, an exact phase-function model, and supported table-aware coefficient transforms. Remaining arithmetic/uncompute templates and unrestricted lookup resynthesis mean it is **not yet the complete freely refittable builder requested in Phase A**.

Substantial architecture is recovered: exact full-domain normalization maps, the synthesized 169-CCX shared lookup, 8-bit curvature/F9 and 17-bit derivative/F18 formats, the 20-bit biased low intercept/F27 schedule, exact rounded binary inner rows, the two phase streams, and a table-specialized MBU identity. The recovered parameterized integer model reproduces all 41 rotation features and every rounded 64-bit native phase on all 3,133,452 inputs. Packed guard/sign/phase-router handling is resolved numerically.

A table-independent replacement for one specialized carry repair passes two official full-domain salts. It stays Q62 but adds about 0.5 mean Toffoli, costing 97,777.69 / 97,778.22, so this is a **negative scoring result**. Its value is enabling coefficient changes that previously caused measurement-dependent half-turn errors. Exact symbolic analysis proves zero differential measurement-phase terms for a derivative-LSB change in the isolated inner/lookup/uncompute skeleton over every x and every HMR outcome; the omitted outer phase module is a separate obligation.

Joint table/angle searches completed for 3,215 affine intercept-LSB maps and 128 affine derivative-LSB maps. Neither found a gain. All 11,916 planned combined table-map pairs, 10,751 protected low-five-bit coefficient maps, and 1,343 unrestricted low-three-bit affine maps have negative numerical screens. The interrupted rounding families are now fully screened at their configured improvement thresholds. Completed output-word screens are negative. Per the newest lead priority, the current direction is arithmetic and uncompute cost reduction stacked on the imported four-Toffoli hoist. Interrupted rounding campaigns are parked; no partial numerical screen is promoted to a gain.

## Claims table

| Claim | Evidence level | Evidence / limitation |
|---|---|---|
| Replay has the exact public KMB and KMX, Q62, 47,042 operations | partial-check | Native SHA-256 equality and `cmp`; 47,065 text lines include 23 declaration lines |
| New derivative-aided coefficient exchange has Q54 peak / 52 useful live wires / 331 Toffolis | partial-check | All 65,536 leaf/active-coordinate states, every HMR coin, two native seeds; original fixed coefficient table only |
| New accumulated outer architecture uses Q58 and 45 rotations with all arithmetic/cleanup included | official-verify | `candidates/lean_accumulated_q58_control_v1/verify_accumulated-{a,b}.json`, cost about 194,480; negative control |
| Exact carry-tail cuts and row exchange save 200 expected Toffolis in that control | official-verify + partial-check exact cost | `candidates/lean_accumulated_trim_q58_v1/`, two full-domain PASS salts at about 182,880; no team improvement |
| All 14! row orders are minimized within seven fixed helper/row-add families | partial-check | `outer_row_order_certificates_check.json`: independent Gray-code truth evaluation, Python shortest path, full-domain upper bounds |
| Replayed circuit passes every x at two fresh salts | official-verify | `builder/verify_decompile-replay-{a,b}.json` |
| Replay scores 97,746.825 / 97,747.003 at those salts | official-verify | Variation is conditional-gate sampling, not a gain |
| Normalization is an exact exponent-dependent affine permutation with packed flags | partial-check | `builder/normalization.json`: all 3,133,452 states match |
| Lookup's first span has 169 CCX; 38 clean targets and 131 updates of nonzero targets | partial-check | Exact 256-address Boolean simulation; `decoder_ccx.json` |
| Curvature table is eight bits, F9, and exactly matches staged R3 curvature constants | partial-check | All 256 leaves at native checkpoints |
| Inner derivative is affine in coordinate bits 6..13 with rounded binary row increments | partial-check | All 65,536 address/active-coordinate combinations; `inner_anf.npy` |
| Intercept is split at bit 19, low accumulator width 20, F27, with +37,504 carry bias | partial-check | Native register probes, integer row model, R3 table comparison |
| Parameterized integer model reproduces all 41 features and every native rounded phase over the full domain | partial-check | Zero mismatches; `complete_phase_model_check.json`, `fixed_phase_check.json`, `numeric_model_export_check.log` |
| Generic carry repair preserves public function at two salts but raises cost by ~31 | official-verify | `candidates/generic_carry_baseline/verify_generic-{a,b}.json` |
| Generic repair removes all slope-LSB measurement-phase differences in isolated skeleton, for every x and every outcome | partial-check | Exact symbolic certificate `skeleton_difference_c1bit0_generic_full.json`; outer phase module excluded |
| 3,215 safe affine intercept maps and 128 safe affine slope maps yield no gain after angle refitting | estimate | New-feature LP screens; search logs/JSONL; not universal architectural impossibility |
| Outer intercept-bit-0/1 differential phase faults are confined to x=1,2,3 for every input and every HMR outcome | partial-check | `outer_concrete_full_rows1_off1.json`, `outer_concrete_full_rows1_2_off2.json`; exact Boolean decision diagrams, not sampled outcomes |
| All outer controls except q0..q3 return unchanged, and whole-circuit basis cleanup holds for all inputs/outcomes | partial-check | `basis_all_outcomes_full.json`; phase deliberately excluded in this check |
| New lazy table-cleanup candidate improves the imported hoist by exactly 501/1024 mean Toffoli | official-verify + partial-check exact cost | Two full-domain salts PASS at 97,468.65594 / 97,468.61301; all-address/all-outcome module equivalence and exact branch cost |

## Methods

- Read the complete pristine official verifier, its `--help`, NR reference builder, task-paper Benchmark I section, staged pm-inv ideas/report, inv-cx report/tools, and relevant Gu et al. numerical-function code. No network or credential access; verifier sources are unchanged.
- Preserve the exact native dump in `out/public.kmx`. Generate circuits through CircuitBuilder or explicit, documented reversible transformations. Keep every exploratory circuit in a separate candidate directory with provenance and SHA-256.
- Use native kickmix for full-domain basis/phase traces and exact integer target/tolerance helpers from the official verifier. Use multiple independent measurement seeds during screening. Full official runs request default domain, one shot per x, two salts, batch size 1,022, at most two workers.
- Fit changed phase-feature families with 41-angle cutting-plane LPs. These are numerical estimates until official verification. Baseline-only angle/deletion LPs and prior saturated local peepholes were not repeated as optimization directions.
- Symbolically represent independent HMR outcomes as Boolean variables, with packed input truth tables as coefficients. The isolated arithmetic skeleton remains sparse and can be exhausted over all inputs without sampling measurement outcomes.

## Results

### Exact regeneration and official baseline evidence

`out/builder/build.py` + `replay_data.json` regenerates:

`c17971aff984830dc68f4f1459cdc549fd2637dc656bc7d3d70aeabc7c8eb775`.

| Salt | Cost | Mean Toffoli | Rotation epsilon | Worst error/tolerance |
|---|---:|---:|---:|---:|
| decompile-replay-a | 97,746.8249906 | 1281.47086951 | 2.43404148e-13 | 0.9993237694 at x=161 |
| decompile-replay-b | 97,747.0031085 | 1281.47374238 | 2.43404148e-13 | 0.9993237694 at x=161 |

Each covers all 3,133,452 inputs. Both have Q62, 41 arbitrary rotations, one T, and reaction depth 795.

### Recovered architecture

See `out/builder/ARCHITECTURE.md` for registers and text boundaries. Important boundaries are 261 (normalization complete), 14,104 (shared Boolean decoder), 15,270 (linear decode), 20,599 (inner arithmetic input), 23,421 (outer arithmetic input), 31,987 (outer uncompute complete), and 36,313 (inner uncompute complete).

The normalization maps each leading exponent to a fixed affine input-bit permutation; all original x values match. The address is a seven-bit normalized mantissa bin plus exponent parity. Exponent flags occupy low bits otherwise known zero. Probing original x outside the specified domain is invalid: the normalization exploits that x21 and x20 cannot both be one.

The initial lookup is a shared Boolean network rather than a QROM with plain coefficient registers. Later nonlinear output decoding consumes its basis functions on demand, interleaved with high phasing and arithmetic. The 35 functions at boundary 15,270 occupy q22,q24,q29..q61; q25..q28 are clean.

At boundary 20,599, curvature is `[q16,q27,q14,q41,q51,q50,q21,q25]`. At boundary 23,421 the full derivative is `[q49,q32,q33,q34,q53,q35,q36,q37,q38,q39,q42,q24,q59,q43,q44,q60,q15]`. The low intercept accumulator is `[q54,q14,q55,q52,q22,q29,q45,q46,q30,q31,q58,q47,q56,q48,q16,q20,q26,q17,q19,q25]`.

For leaf a and normalized coordinate d,

`R(d) = Rbase[a] - sum(bit_i(d) * round(2*K2[a]/2^(13-i)), i=6..13)`.

All 65,536 active address/coordinate combinations have no mixed coordinate terms. Output multiplication uses rounded binary rows rather than separately rounded signed rows. For shift j>=2, the base row is `floor(R/2^j)+bit_(j-2)(R)` and the bit-dependent decrement is `round(R/2^(j-1))`; j=1 uses base floor(R/2) and decrement R; j=0 uses base R and decrement 2R. This exactly matches sampled normalized output words. Packed guard handling is now resolved by exact exponent/low-coordinate sign and flag tables; see the complete model below.

### Generic, coefficient-independent carry repair

The HMR of q20 at text line 20,674 writes b277. Its original 259-line Clifford repair assumes the original coefficient table. A slope-LSB change breaks exactly this repair in the isolated arithmetic skeleton.

`out/tools/generic_carry_repair.py` replaces it with a generic full-adder identity:

`carry = c XOR ((a XOR c) AND (a XOR sum))`.

One temporary AND, five Z/CZ terms, and MBU use the already-clean q20 and one new classical bit. The additional CCX is under b277, so its expected cost is 0.5 Toffoli. The original and modified skeletons have identical final quantum states and zero differential phase polynomials over every x and every independent HMR outcome after this replacement.

The generic baseline passes official salts `generic-a` and `generic-b`, respectively costing 97,777.6881 and 97,778.2187. Its error and synthesis margin are unchanged. This is a valid negative scoring artifact, not a candidate improvement.

## Negative results

- Unconditional intercept flips fail official verification at both salts. Bit 0 fails at x=2 / x=57; bit 1 at x=2 / x=15. Full native traces expose measurement-dependent half-turn errors only at x=2 for bit 0 and x=1,2 for bit 1, alongside ordinary numeric failures elsewhere. They remain retained as failed experiments.
- Unrepaired slope flips preserve cleanup but have widespread half-turn errors. Fresh official rejection JSONs are retained for three bits at two salts each.
- Generic carry repair removes the widespread slope measurement fault. Unconditional repaired slope variants still fail official checks from numerical errors and tiny-input assumptions; no validity/gain is claimed for them.
- Fixed-angle, independent per-leaf choice between baseline and intercept-bit-0 flip cannot improve minimum margin. A joint continuous-selector linearization reaches about 4.0194e-12 turns; 3,215 implementable safe affine maps with exact changed features all fail to improve baseline.
- The analogous derivative-LSB relaxed fit reaches about 4.3579e-12 turns; all 128 safe affine selectors over restored derivative bits fail exact changed-feature angle screens. These relaxations omit angle/selector cross terms and are not rigorous upper bounds on all discrete circuits.
- Whole-circuit measurement-ANF expansion grows at adaptive classical priority selection around lines 15,873..16,139. The isolated inner skeleton avoids this blowup and gives exact certificates, but does not yet certify the complete changed circuit.
- Direct staging of a conventional coefficient table cannot replace the 169-CCX span: its outputs are shared internal functions, and nonlinear coefficient decoding continues much later.

## Resource log

- All work stays in W and /tmp; no network. Official verifier files are unchanged.
- Long jobs use nohup and individual logs. Numerical libraries are pinned to one thread; parallel LP/verification pools use at most two workers. At most three active compute workers are used together; typical memory is under 1 GB and process virtual-memory limits are 3–6.5 GB where applicable.
- Initial exact replay and two full official salts completed near 22:11 UTC.
- Intercept phase/effect traces: ~83 s; feature traces ~52 s; 3,215-map two-worker affine search ~755 s.
- Repaired derivative full-domain two-seed/feature trace: ~57 s. The 128-map slope search took ~26 s.
- Full-domain generic-carry symbolic skeleton passes took ~6 s each; peak live polynomial-term count ~222. Both full coefficient functions and final quantum states compare exactly.
- Normalization recovery and exhaustive native state comparison took ~1.13 s.
- Low-sign/guard/phase-packing reconstruction is complete. Completed symbolic outer differential checks peak below 915 MB and take 23–29 s; whole-circuit all-outcome basis proof takes 14 s / 566 MB. Current job is a two-worker input-dependent rounding/angle search. No improved candidate verification is pending.

## Next steps

1. Price complete low-space data flows against 88,000, including every lookup reload, deferred measurement repair, exponent router, and arbitrary rotation.
2. Test splitting the derivative into a dynamic low residual and address-only coarse contribution, avoiding simultaneous storage of the full derivative and accumulator.
3. Compare streamed product phasing with accumulation; build the most promising priced complete design and run the unchanged official verifier at two full-domain salts.
4. Keep the exact public replay and supported table/compiler interfaces as regressions. Do not resume the completed negative rounding campaigns or the small lazy-cleanup line.


### 23:03 UTC — complete semantic phase model

`out/builder/numeric_model.py`, `model_data.json`, and `low_stream_model.py` reproduce every one of the public circuit's **41 arbitrary-rotation features** and **every rounded 64-bit native phase** over all 3,133,452 x values. `numeric_model.py --full-check` passes with zero mismatches. The physical 20-bit accumulator before the low phase stream also matches at every x.

The remaining guard discrepancy was resolved by distinguishing logical normalized coordinate bits from the effective low four sign controls after exponent packing. Both effective signs and router flag fields are exact 22x16 tables indexed by original exponent and low normalized coordinate; exhaustive native traces show zero within-entry variations. The guard's parity is computed from those effective signs; the upper 19 arithmetic bits use the normalized-coordinate formula. The first 15 features are an integer high-word calculation, and the next 26 come from a compact isolated basis MUX model. The fixed T/Clifford contribution is `((F>>15)&7)/8` turns. Exact 128-bit accumulation reproduces the verifier's final phase rounding.

The model also matches all native features for the tested global intercept-LSB and repaired derivative-LSB changes. A combined two-word experiment is being traced before a joint affine-map/reduced-rotation search. This is **partial-check semantic recovery**, not an officially verified improvement and not yet a replacement for the compiled lookup synthesis.

### 23:16 UTC — table-aware CircuitBuilder regeneration

`out/builder/parameterized.py --data out/builder/model_data.json` regenerates the **exact original KMB**. It reads the recovered coefficient table and supports concrete table changes in three families: affine maps of low five intercept bits, affine toggles of intercept bit 0 using other intercept bits, and affine toggles of derivative bit 0 using restored derivative bits. The derivative family automatically inserts the recovered generic carry repair. It also supports angle changes and explicit rotation deletion.

This is more than gate replay: supported table files produce corresponding circuits, with exact unsupported-change rejection. However, arbitrary curvature/width/lookup refits still require shared-lookup resynthesis, so complete unrestricted Phase A source recovery remains unfinished. CircuitBuilder arithmetic macros are in `out/builder/arithmetic.py`; the compiled lookup/schedule remains in `replay_data.json`.

Regression checks regenerate the prior intercept-flip, repaired derivative-flip, and combined-flip artifacts with **identical KMB hashes**, proving that the table-to-circuit parameterization matches independently built transformations.

The combined table search currently screens 11,916 pairs of affine maps and fits 41, 40, or 39 rotations with exact changed features. A separate single-worker search tests reversible linear maps of low five intercept bits while fixing the coefficient words used at x=1,2,3. Both use immutable candidate outputs; any promising joint-search circuit is automatically sent to two official salts. The third worker yields to that verifier. No improved candidate exists so far.


### Further stage recovery and pending exact outer-module proof

`normalization.py` and `lookup.py` now regenerate the first **14,081 executable instructions** from recovered logical stages, rather than replaying those instruction strings. The lookup data is an affine-conjugated AND/XOR straight-line program with 169 nonlinear nodes. The integrated table-aware builder still produces the original SHA-256 and identical KMX.

An MTBDD checker is queued after the current single-worker table-map batch. It treats HMR outcomes symbolically and input truth tables as terminal values, avoiding measurement-ANF expansion of adaptive priority networks. It was intended to check the outer module and then allow five free low intercept bits while protecting the x=1,2,3 coefficient leaves. That free-parameter representation exceeded practical node/time budgets. Concrete differential checks instead completed, as recorded below.


### 00:00 UTC — exact outer contracts and input-dependent rounding

The outer stage is **not a closed identity**. It reads no incoming classical bits, but exports measurement phase frames repaired later, and its streamed router changes q0..q3. Neither identity nor two unconditional SWAPs is its basis interface. All other wires return unchanged. Prior isolated-phase checks must therefore be read as differential contracts against the baseline, rather than standalone identity proofs.

A separated input-truth-table / Boolean-decision-diagram proof now compares the original outer stage with unconditional intercept bit-0 and bit-1 conjugations. It covers **all 3,133,452 inputs and all 509 independent outer HMR outcomes**. There are zero differential basis-restoration errors, dirty resets, or measurement-dependent arbitrary rotation features. Extra phase faults vanish identically outside x=1,2,3. For bit 0 only x=2 has a nonzero Boolean fault function (14 BDD nodes); bit 1 has a 20-node tiny-input frame. These are exact symbolic **partial-check** certificates, not official candidate evidence.

A separate whole-circuit basis-only proof includes all 864 independent HMR outcomes, checks that the outer entry state is measurement-independent, and proves all final input/scratch basis bits correct. It also proves late predicates q14 AND q15 = [x<4], q14 AND q15 AND q19 = [x=1], and q0 = original x parity. It deliberately makes no whole-circuit phase claim.

This enables a new family: toggle the initial accumulator's lowest bit using affine functions of stable coordinate, derivative, intercept, and exponent wires, with selector zero at x=2; reverse it at outer exit. Such selectors are finer than coefficient-only leaf maps and add no Toffoli, qubit, or rotation. A two-worker search screens single/pair/triple controls and refits 41, 40, or 39 angles; promising artifacts will be preserved and officially checked at two salts.

Completed negative numerical screens: 3,560 of 11,916 joint table-map pairs; 3,000 of 10,751 protected GL(5) affine maps; all 1,343 unrestricted affine low-three-bit maps (even before charging their proposed phase repair, no promising fit). These are finite family screens, not impossibility claims.


### 00:31 UTC — resumed on the replacement host

Restored all five omitted native phase traces (baseline; intercept bits 0 and 1, each at two seeds). The independent recovered integer model again matches every baseline rounded phase on all 3,133,452 inputs, with zero mismatches. The original exploratory intercept flips retain their known failures; restoration does not change any validity claim.

`binding_inputs.json` answers the lead's bottleneck question: 42 inputs across 26 leaves are within 0.001% of the minimum absolute margin, 619 inputs lie below twice that minimum, and 14,485 inputs across 122 leaves lie below 3.9 times the minimum. The binding set spans exponents 7 through 21. Only 22 of those 14,485 inputs are below 65,536. Tiny-input-only phase corrections cannot by themselves provide the desired margin increase. This is a full-domain native **partial-check**, not an improvement claim.

Resumed the affine rounding-bit-0, affine rounding-bit-1, and two-control rounding-bit-1 searches, one compute worker each. Added semantic resume filtering so completed selectors in both legacy and current JSONL logs are retained and skipped. Runs use nohup with persistent tool sessions and separate `resume_*` logs. All numerical libraries remain single-threaded; at most three search workers are active. No new candidate or official gain is available.


### 00:44 UTC — completed conjunction screen; tiny-input contract corrected

Completed all 2,438 originally enumerated two-control rounding-bit-1 selectors with negative numerical LP screens. The strictly safe subfamily is covered by these rejections. No candidate was produced.

An audit of the saved exact BDD roots uncovered an error in the earlier interpretation: intercept-bit-1 conjugation has a nonzero measurement-dependent frame at **x=3 as well as x=1,2** (`outer_concrete_full_rows1_2_off2_classical.json` roots 606,640,606). Bit 0 has a nonzero root only at x=2. The search now excludes all three inputs for bit 1. Stopped and restarted the affine bit-1 worker with the corrected condition; semantic resume keys retain valid numerical rejections. There was no new candidate or official gain affected by this correction.

Exact decoder analysis finds no individual AND replaceable by an affine combination of current non-target wires. Forty-six two-AND windows with a one-dimensional new truth span admit no one-AND replacement using a direct current-wire factor. A broader two-wire-factor search and three-AND windows are running. Proof checks retain every non-address incoming wire as an independent formal Boolean variable, and replacements must preserve all 62 exact basis functions in a phase-free, measurement-free span.


### 00:52 UTC — exact coefficient grids and row-truncation screens

Added a finite integer-grid coefficient optimizer with discrete cutting planes. Each selected leaf is exhaustively checked against every original input in that leaf; the process repeats until its all-input margin equals its finite-grid upper bound. The grid varies curvature by one unit, derivative base by up to eight units, and the low intercept by up to sixteen units, preserving original word widths. These remain **numerical estimates** because the unrestricted changed table is not compiled and measurement phases are not modeled for arbitrary edits.

The original 41 angles plus independently optimized leaf coefficients retain the original global minimum; subsequent full-domain angle refitting improves modeled margin to 4.79679e-12 turns. Four alternating integer-grid / angle iterations reach 4.85192e-12 and then stall. Their 40- and 39-rotation fits have negative margins. The changed table affects many leaves (112 curvature, 126 derivative, 158 intercept changes in the first grid), so no cheap lookup implementation or gain is claimed.

Curvature-LSB removal with coefficients refitted at the original angles gives a negative minimum. Angle refitting brings the even-curvature table to -2.1964e-12 turns: close but still numerically invalid. Omitting inner coordinate row 6 gives -5.72789e-12 after the first grid and angle fit; omitting rows 6 and 7 is substantially worse. Alternating refits are testing whether these restrictions can become feasible. The variant model with no omitted rows matches all 41 original feature bits and all fixed contributions across the entire domain (`numeric_variant_baseline_check.json`).

The exact decoder screens also completed: no one-AND replacement in 46 two-AND windows with either a direct-wire or two-wire-XOR first factor, or in 23 eligible three-AND windows with a direct-wire factor. These finite synthesis families do not rule out other rewrites.

Five LP-derived forced-zero selector equations reduce the unfinished affine rounding-bit-0 search from 13,163 selectors to 378 explicit solves; the other 12,785 are excluded at a necessary margin below that needed to beat the scoring threshold. The certificate is `affine_rounding_force_m3.1792.json`; this is a numerical LP screen within the stated angle bounds, not an exact algebraic impossibility claim. Search logs retain each exclusion and its witness x.


### 01:16 UTC — interrupted searches completed; output recoding screens

Completed the affine rounding-bit-0 family (17,343 selectors, including 12,785 LP-derived forced-zero exclusions), the corrected affine rounding-bit-1 family (4,339 safe selectors), and the entire originally enumerated two-control bit-1 family (2,438 selectors, a superset of the safe subfamily). No candidate passed the configured improvement threshold. Semantic resume and coverage audit distinguish current safe selectors from previously tested unsafe x=3 selectors.

Eight alternating even-curvature coefficient/angle refits now reach a **positive modeled margin of 2.64279e-12 turns** with every curvature coefficient even. This establishes numerical room for a one-bit curvature reduction, but is **not a compiled or officially verified improvement**. The arbitrary coefficient changes still require lookup and phase-frame synthesis. Eight analogous refits with inner coordinate row 6 omitted stall at -3.65622e-12; this finite refitting run remains numerically invalid.

Two concrete curvature-LSB erasure probes were preserved and tested at two official salts. Both fail (including measurement-dependent half-turn faults); neither has any claimed gain. An isolated symbolic check identifies eight differential phase terms and changed residual-word functions, so a single deferred Z is insufficient. These artifacts rule out the trivial erasure implementation, not the numerically feasible even-curvature architecture.

A new search acts on the **computed physical accumulator at boundary 25,477**, then undoes the map at boundary 28,183 after the low-phase frame repair and before arithmetic uncompute. This differs from changing initial coefficient bits. All 95 protected affine low-four-bit maps and all 10,751 protected affine low-five-bit maps have negative numerical screens, including 41/40/39-rotation options and additional low-rotation deletions. A necessary LP relaxation groups inputs sharing every unchanged phase feature, gives each group its own free phase offset, and eliminates 10,552 of the five-bit maps; the other 199 receive full feature LP screens. Identity regression reproduces every native feature and rounded phase over all inputs.

The unprotected three-bit affine family is running. Any promising result must have its tiny-input measurement frame proved and repaired before a gain is announced. A further nonlinear recoding family will charge its two added Toffolis explicitly. Exact all-input live-register span analysis finds no affine reconstruction of any tested low intercept or derivative bit from the other stable wires, so free coefficient-bit zeroing is unavailable in that interface.


### 01:46 UTC — universal output-kernel contract and a source compiler

`outer_concrete_full_rows_off0_phasefree3.json` proves the phase-kernel contract for **every x, all eight values of three free low accumulator bits, and all 509 independent outer measurements**. The low word is restored at boundary 28,183, no rotated bit depends on measurement outcomes, and all differential basis bits agree. Measurement-phase faults vanish identically outside x=1,2,3; 28 BDD nodes encode the remaining tiny-input frame.

`out/builder/output_recoding.py` now compiles **any of the 40,320 three-bit output permutations**, arbitrary refitted angles, and rotation deletions. It automatically captures needed classical outcomes and repairs the tiny-input frame using a CZ and at most two conditional CCZ gates on the already-proved late predicates. Affine conjugations minimize reversible recoding Toffolis: all permutations are exhaustively factored into 1,344 affine, 9,408 one-Toffoli, 18,816 two-Toffoli, and 10,752 three-Toffoli cases. The identity compiler produces the **original public KMB SHA-256** and Q62 / 47,042 operations.

A nontrivial swap of word states 1 and 7, with the generated phase frame, matches **every exact rounded native phase and every final basis bit** over all 3,133,452 inputs at two seeds: zero mismatches. It remains a deliberately numerically invalid regression, rejected by both official salts at x=1; no gain is claimed. This is a substantive parameterized-builder extension, but arbitrary coefficient lookup synthesis remains unfinished.

Finished all 1,343 unprotected affine three-bit output recodings and 168 protected one-Toffoli recodings with negative numerical screens. Unprotected one-Toffoli cases are still running. Fifty-one multiple-rotation deletions with an added explicit constant-phase rotation also fail their numerical screens.

A necessary large-input relaxation allowing an arbitrary eight-state output correction has margin at most 6.52800e-12 turns on the searched unwrapped angle branch. More strongly, all 70 balanced Boolean functions representing the single remaining low output bit after either lowest rotation is deleted have negative LP bounds (best -2.14610e-12). Thus arbitrary three-bit output recoding cannot remove either lowest rotation. Exact routing-affinity and collision/phase-budget witnesses exclude 38 further single deletions; rotation 17 is under a separate eight-state relaxation. The 315 possible two-bit phase-feature spaces are being bounded to avoid unnecessary permutation enumeration.


### 02:07 UTC — closed fixed recoding family; broader controlled corrections

All 315 large-input phase-feature spaces from arbitrary low-three-bit permutations have LP margin bounds below 3.492981e-12 turns. A nonlinear reversible recoding in the current compiler adds at least two Toffolis (one each direction), giving a cost lower estimate of 97,822.18 with 41 rotations, above baseline. The 1,343 nonidentity affine recodings were explicitly screened. The 70 balanced-function bounds, 38 collision/phase-budget witnesses, and the negative rotation-17 relaxation exclude every rotation deletion within the searched local angle range. Thus further enumeration of this **fixed low-three-bit permutation family** cannot produce the requested improvement. This does not exclude changing the arithmetic or using other live registers as controls.

The unfinished joint intercept/slope search has resumed from its 3,560 preserved negative results; all missing native slope/combined traces were regenerated at two seeds, with zero basis errors and zero seed-dependent phases in those restored families. The search preserves old results and stops on a promising immutable candidate for verification.

A stronger phase-kernel contract now proves the pre-phase state is measurement independent and that **all 62 wires return unchanged through boundaries 25,477..28,183**, even when the lowest three word bits are free parameters. This exposes coordinate and derivative wires as valid reversible correction controls. `output_recoding.build_toggle` supports such affine controls, exact tiny-input phase repair, and rotation refits; its identity also gives the original KMB SHA-256. The running `postsum_rounding_b2_protected` family uses these new controls on computed word bit 2, rather than merely permuting three word states or changing initial coefficients. It contains 7,495 protected selectors with up to three controls.

Both current searches use a small necessary LP first, then the original dense active set, then the complete domain for any promising fit. This changes screening cost, not the required correctness or evidence standard. The original interrupted families have a fresh semantic coverage audit: 17,343 affine bit-0, 4,339 safe affine bit-1, and all 1,972 safe conjunction selectors are covered with no missing mask/constant pair (`input_rounding_search_audit.json`).


### 02:38 UTC — completed controlled corrections and new angle branch

Protected computed-word affine toggles are complete for bits 2, 3, and 4: respectively 7,495, 7,527, and 7,424 selectors, each using up to three stable controls. All are negative within the stated local angle bounds. The protected two-control conjunction family for bit 3 also completed all 3,062 selectors without a candidate. Bit 4 conjunctions and a wider curvature-radius-two integer-table campaign are running.

The free-word phase certificate now covers all 32 assignments of the lowest **five** accumulator bits, all 3,133,452 inputs, and all 509 independent outer HMR outcomes (`outer_concrete_full_rows_off0_phasefree5.json`). All 62 wires are stable across the certified kernel. The output compiler supports affine toggles and two-control AND toggles of any of those five bits, with exact tiny-input frame generation. Sampled wide-bit and AND native regressions have zero phase-model or basis mismatches at two seeds.

The joint intercept/slope table search finished all 11,916 planned pairs and the protected five-bit coefficient-map search finished all 10,751 maps, with no promising result. A new finite search will allow unrestricted real angle refits after globally complementing low output bits, including deletion of small-input rotations. Earlier local angle bounds do not exclude large sign/complement rebases, so their negative results are not reused for this search. These remain estimates until official two-salt verification.

## HANDOFF FOR PARALLEL AGENT

Recommended independent direction: **compile the numerically feasible even-curvature refit into a 62-qubit lookup/arithmetic schedule**, concentrating on shared lookup resynthesis and reducing curvature width. I will not pursue lookup resynthesis in the next hours; I am exploring reversible corrections using existing live registers and unrestricted rotation fits.

Start with `out/builder/ARCHITECTURE.md`, `parameterized.py`, `lookup.py`, `lookup_program.json`, `arithmetic.py`, `replay_data.json`, `numeric_model.py`, and `numeric_variants.py`. The best even-curvature table is `out/builder/even_joint_iter8_fitted41_table.json`; its exact numerical full-domain margin is about 2.64279e-12 turns with 41 rotations. Its coefficients differ on many leaves and are **not compiled**. `out/tools/refit_leaf_grid.py`, `fit_numeric_table_angles.py`, and `alternate_numeric_family.py` reproduce/refine these estimates. All necessary tables and source are in out; temporary feature arrays can be regenerated.

Contracts: Q<=62; normalization follows the original valid input domain; shared decoder outputs are internal Boolean functions consumed again by later nonlinear coefficient decoding, not ordinary coefficient registers. Preserve arbitrary-angle feature independence from HMR outcomes, original input/scratch cleanup, and exact phase for **every** measurement outcome. Outer 23421..31987 changes q0..q3 and exports phase frames, so it is not an identity. Generic carry repair at 20674 fixes one coefficient-specific identity at +0.5 mean Toffoli, but does not certify arbitrary table edits. The trivial curvature-LSB erasure probes fail official checks and have eight differential symbolic terms; their artifacts are useful negative evidence. Every gain requires immutable candidate/provenance and full official checks at two salts.


### Post-interpolation derivative interface and completed wider screens

The unbounded-angle global output-XOR search completed **32 masks x 136 rotation-deletion choices = 4,352 numerical screens**, with no promising candidate. It includes 41 rotations, every single deletion, all pairs from the fourteen selected small-input rotations, and the three pairs of lowest rotations. These negatives apply to the stated unwrapped phase branch, not all modular representations. `output_xor_native_regression.json` confirms byte-exact identity, agreement with each single-bit compiler, and zero phase/basis mismatches for four multi-bit masks at two seeds (1,024 inputs each).

The protected bit-4 conjunction search completed all **3,016** selectors, negative. Four wider-radius coefficient/angle iterations retain 4.85191634e-12 turns; the larger curvature neighborhood did not escape the previous solution. `completed_table_maps_audit.json` confirms complete semantic coverage of all 11,916 joint pairs and 10,751 coefficient GL(5) maps, with no missing IDs.

An extended whole-circuit basis proof exports measurement-independent states at 20,599, 23,421, 31,987, and 36,313, and confirms 26 wires return unchanged across the complete inner/outer bracket. The raw derivative coordinate-selector search completed all 483 protected affine selectors with up to three controls and unrestricted angle coefficients, negative; extension through five controls is running. Such raw edits still need the +0.5-Toffoli generic carry repair.

A more favorable interface changes the derivative **after** curvature interpolation, at 23,421, then reverses the map at 31,987. `outer_concrete_full_rows_off0_toggleq49.json` certifies the unconditional derivative-LSB differential contract on every input and all 509 outer HMR outcomes: no dirty resets, no rotated-bit measurement dependency, no basis/restoration errors, and differential measurement phase identically zero outside x=1,2,3. Its 34-node BDD records the remaining tiny-input faults. Consequently a selector on any other restored q4..q61 wire that is zero at those three inputs can control the edit with **zero added Toffolis and no generic inner carry repair**. `outer_derivative.py` and `postinner_model.py` implement this interface; numerical native regression and controlled-selector angle searches are the next checks.


### 02:47 UTC — certified derivative rounding and exact tiny repairs

The post-interpolation differential contracts also pass for derivative bits 1 and 2 (`toggleq32` and `toggleq33` certificates): all inputs, every outer HMR outcome, zero restoration/dirty/rotated-bit-dependency errors, and phase faults confined to the three tiny inputs. `phase_frame` now imports these direct fault BDDs as well as the free computed-word BDD. `outer_derivative.py` automatically captures and repairs their tiny frames. Repaired native model checks at all three bits have zero mismatches and zero basis errors at two seeds of 1,024 inputs (`postinner_native_regression_b{0,1,2}_repaired.json`). These are compiler regressions, not numerically valid invsqrt candidates.

All **5,867** protected raw-derivative affine selectors through five controls are now negative with unrestricted real angle coefficients; all **7,495** protected computed-output-bit-1 affine selectors are also negative under unrestricted coefficients. Protected post-interpolation selector searches for bits 0,1,2 are running (zero added Toffolis); promising numerical results are compiled immutably and automatically sent through two official salts. A free-three-bit derivative contract is the next proof attempt, intended to enable simultaneous reversible low-word maps.

`parameterized.py` additionally accepts the mutually exclusive `output_xor`, `output_toggle`, and `postinner_toggle` data keys, alongside the earlier `output_recode`. Coefficient edits combined with these new transforms remain rejected until a combined proof exists. The default replay and existing supported coefficient behavior are retained.


### 2026-11-07 05:55 UTC — resumed session and saved-state audit

Read mission, hard rules, lead notes, report, architecture, current numerical/compiler sources, and the pristine official verifier. No live workers survived the previous session. Saved logs are ahead of the previous report: protected post-interpolation affine selectors for derivative bits 0,1,2,3 completed 4,339 / 4,395 / 4,395 / 4,339 screens, and all 1,343 nonidentity affine three-bit derivative permutations completed. They found no promising model at their configured score threshold. Bit 4 stopped near index 4,170 of 4,393 and is resuming with semantic filtering. The free-three-bit derivative certificate and repaired simultaneous-permutation native regressions are present, with zero mismatches in all six sampled regressions. These remain partial-check compiler evidence and numerical negative screens, not official gains.

Next: finish/audit the saved campaigns, then broaden the derivative correction family using the existing all-outcome contract. Keep the independent even-curvature lookup direction reserved as in the handoff above.


### 2026-11-07 06:01 UTC — completed derivative audit; broader reversible families

The interrupted protected bit-4 batch is complete. `completed_postinner_audit.json` confirms all 21,861 planned protected affine selectors for bits 0..4, plus all 1,343 affine three-bit permutations, with exact ID and semantic-key coverage and only negative numerical screens. No candidate or gain was found.

Extended `outer_derivative.build_toggle` to two-control conjunctions, with the exact tiny-input phase frame and both added CCX gates charged. Ten native model/basis regressions (five bits, two seeds, 1,024 inputs each) have zero mismatches (`postinner_and_native_regression.json`). The unprotected conjunction campaign includes all four polarities and charges any deferred CCZ repairs; nonlinear three-bit derivative recodings are being screened separately. Both are numerical searches with automatic immutable compilation and official two-salt validation for any promising fit.

A joint MILP searches arbitrary affine selectors, linking each input branch to the wire coefficients with integer parity equations. A first run exposed loose integer feasibility tolerances with large big-M constants; its identity proposals were rejected by the independent full-domain continuous fit, and no correctness or infeasibility claim is drawn from them. The tightened bit-0 run found two finite-set selectors, both rejected by full-domain fitting, then timed out without an incumbent at 361 inputs. This is an inconclusive bounded-angle search, not an exclusion of arbitrary affine selectors.

Added `outer_derivative.build_mask_toggle` for a shared affine control that toggles multiple low derivative bits simultaneously, using the existing free-three-bit all-outcome certificate. Native regression and a protected 3/5/6/7-mask campaign are next. No generic inner carry repair or added Toffoli is required apart from any explicitly charged tiny-input frame.


### 2026-11-07 11:03 UTC — new base and arithmetic priority

Read the new lead notes, imported Sol-B report/candidate/rewrite/liveness source, saved builder state, and the complete pristine official verifier. No surviving experiment workers were found. The prior rounding searches are lower priority under the new division of labor and are not resumed merely to finish enumeration. Sol-B owns gate/schedule retiming, local product reuse, and Q61. This session targets arithmetic-level uncomputation.

A concrete new interface is identified: at boundary 36,313 every live quantum wire q14..q61 except the preserved q23 flag depends **only on the 8-bit leaf address**. This was checked against all 3,133,452 saved all-outcome input states, with no within-address variation; `lookup_uncompute_entry_truth.npy` stores the exact 256-entry functions. The late interval 36,313..46,817 reads 58 incoming classical bits, writes no bit read after its endpoint, contains 54 static CCX, and returns the normalization interface. It can potentially be replaced by erase-and-repair using a compact address-monomial basis. A 4+4 split needs at most 22 computed nonlinear monomials, with free conditioned Z/CZ phases and MBU cleanup; actual original mean cost and reusable existing functions must be priced before any gain claim. An all-address/all-independent-outcome symbolic phase contract is running in `lookup_phase_contract.py`.


### 2026-11-07 11:25 UTC — priced lookup contract; new split-adder family

The late lookup contract completed (`lookup_phase_contract.json`): all 256 addresses, 58 independent incoming classical variables, every internal outcome; its phase is exactly linear in those 58 incoming variables, has no internal-outcome dependency, and restores precisely eight address wires. An exact Boolean expectation gives **6.9931640625 mean CCX** in the original interval, despite 54 static instructions (`lookup_phase_original_cost.json`). The proposed fixed meet-in-the-middle basis needs 11 new nonlinear monomials, so it is rejected on price before building. Exact quadratic erasure can remove at most three of the ten remaining coefficient functions while retaining the existing high-half monomial basis (57 reachable subsets); all 58 incoming phase functions themselves have free quadratic representations. These are partial-check contracts/finite synthesis results, not a gain.

Implemented a split-adder experiment that removes the lowest ripple carry consistently in the first outer signed addition, its complement inverse, and its MBU repair. The concrete artifact `truncated_outer13_probe` removes two unconditional CCX plus one measurement-conditioned CCX, saving an **estimated 2.5 mean Toffolis** before any phase-frame cost. Two sampled native seeds have zero cleanup errors and identical phases, but both official salts reject it: one at x=61 numerically, the other at x=3 with a half-turn MBU fault. No gain is claimed. Exact full-domain/all-outcome differential checking isolates the phase fault entirely to x=1,2,3; all basis restoration and rotated-data independence checks pass.

A stronger free-carry proof (`affine_outer13_carry_full.json`) permits an arbitrary replacement carry bit on every input, proves zero differential measurement phase outside those three tiny inputs, and exports controls that are unchanged at all six compute/repair substitution sites. This enables affine replacement carries, with matching linear Z/NEG MBU repairs, **without adding a quantum wire, rotation, or Toffoli**. Matching the original carry at x=1..4 avoids all tiny frames. The first 920 selectors with up to three stable controls are numerically negative; the through-five-control family is running with immutable compilation and official two-salt validation for any promising fit. Four global replacements (0, R_LSB, 1, 1 XOR R_LSB), plus the low-operand-bit replacement, fail full-domain angle fits.

A separate arithmetic-level MBU screen examined 45 complete measurement-conditioned nonlinear repair scopes against 17,357 independent sampled trajectories. None of the measured functions was quadratic in the surviving quantum values; no replacement was made (`mbu_quadratic_screen.json`). This is a finite screen, not an impossibility proof. All jobs use one numerical thread each; proof peak RSS was about 1 GB. Official verifiers remain unchanged.


### 2026-11-07 11:42 UTC — exact rounding deletion and balanced search

Recovered all thirteen signed-row rounding partial products in outer rows 0..12. Each has exactly two CCX occurrences (forward/complement-inverse) and two matching local CZ MBU repairs. `rounding_carry.py` now emits zero/affine replacements with source-line edits and explicit phase repairs. Each changed row removes **two unconditional CCX**; the native prefix gives exact changed accumulator words/features for numerical fitting.

For the lowest row, the full-domain/all-509-outcome differential proof is **identically zero phase**, with no restoration, dirty reset, or rotated-data dependency errors (`roundcarry_drop0_full.json`). Its angle-refitted numeric margin is negative, -2.3872e-12 turns, so no valid candidate/gain results. A combined universal low-intercept-bit contract for this changed arithmetic also passes outside x=1,2,3 (`roundcarry_drop0_freeintercept1_full.json`). All 4,394 protected through-three-control initial-intercept corrections on this new arithmetic are negative at the score threshold; they were not conflated with the older unchanged-arithmetic map searches.

The first 26 single-row families (zero and sign-bit replacements) are screened. Two sign-bit replacements have positive modeled margins: row 0, 6.37569e-13; row 1, 3.33010e-13. They are numerically feasible estimates but **uncompetitive after the exact rotation-synthesis formula**, and have no gain claim. Other affine substitutes are running. Every observed single-row word change is within one unit; exponent/phase-router flags are unchanged on all 3,133,452 inputs. This enables an additive numerical search for balanced multirow replacements; exact combined native checks, all-outcome phase proof, any required tiny frame, and two official salts remain mandatory before claiming a gain.

The current finite balanced search covers **14,040 combinations** of two through four different rows, with zero/sign-bit replacement at each. The broader first-carry affine family has 30,686 protected through-five-control selectors and is still running. A follow-on balanced search prices one explicit extra guard-bit rotation (42 rotations total), intended to recover precision while removing more arithmetic. These are estimates until compiled and officially verified. An official two-salt queue for the immutable raw single-row experiments is scheduled after their one-worker generation queue completes.


### Exact expected branch prices

`exact_classical_cost.py` symbolically follows every classical dependency and HMR scope, then averages the canonical BDD over independent fair X-basis outcomes. It gives the public mean Toffoli count exactly as **1343720441 / 1048576 = 1281.4716730117798**, and the imported hoisted circuit as **1339526137 / 1048576 = 1277.4716730117798**. Both have exactly one T and 41 arbitrary rotations. This is a partial-check mathematical cost calculation, independently supported by the official measured means; it is not fresh target verification. New row replacements save exactly two unconditional Toffolis each; the first-carry family saves exactly 2.5 before any extra tiny frame. Existing numerical screens used 1281.4725 as an approximation, a conservative difference of about 0.0513 score units, and a >0.5-unit buffer below the imported score.


### 2026-11-07 12:38 UTC — OFFICIAL IMPROVEMENT: lazy table-aware cleanup

`out/candidates/late_cleanup_lazy_v1/` is complete and ready for independent verification. Both official full-domain runs pass all 3,133,452 inputs, at salts `lazy-cleanup-a,b`, with scores **97,468.65594379 / 97,468.61300712**. Q62, 41 arbitrary rotations, one T, and rotation epsilon **2.434041480874084e-13** are unchanged. The recovered exact expected mean is **1339013113 / 1048576 = 1276.9824151992798** Toffolis, versus imported hoist 1277.4716730117798. Expected score at the officially verified margin is **97,468.54082347**; the reported salt scores include normal gate-count sampling variation.

The new arithmetic-level schedule first applies 58 incoming quadratic phase functions, freely recodes the ten remaining derivative-table bits, and chooses an exact quadratic MBU repair for each measured coefficient. Each of the seven recovered AND helpers is materialized only on the first outcome that requests it. Helper cleanup uses its original affine fanins and conditional MBU, then the eleven high-address monomials are erased. The module costs **1665/256 = 6.50390625** mean CCX instead of **7161/1024 = 6.9931640625**; the exact gain is **501/1024**, or **30.333984375** score units at Q62. This is a structural expectation, not a sampling fluctuation.

`out/builder/late_cleanup_lazy.py` is a new semantic CircuitBuilder stage, generated from function equations rather than replaying the 10,504-line late template. `late_cleanup_lazy_v1_proof.json` / the candidate's `module_proof.json` prove zero basis or phase difference over all 256 addresses, all 58 independent incoming classical variables, and every new HMR outcome; the 256-address entry functions were previously checked across the full original input domain. The post-pass re-applies the exact Sol-B hoist. The candidate retains the complete generated plan, provenance, SHA-256, both official JSONs, and exact expected-cost JSON.

A validation predecessor, `late_cleanup_closure7`, also passes two official full-domain salts at 97,499.06777 / 97,499.42424. Its unconditional seven-helper module is slightly more expensive in exact expectation (+0.423828125 score relative to the imported hoist), despite one favorable sampled score. It is explicitly a negative-cost validation artifact.

Completed numerical branches are negative at their stated thresholds: 30,686 protected through-five-control first-carry maps; all 104 single-row affine rounding replacements; 4,394 joint row-0/intercept maps; 14,040 zero/sign-row combinations, and the corresponding guard-rotation family; refined best-two-mode searches (duplicates skipped semantically). The additive word model passes a full-domain four-change native check and six independent-seed multi-change checks with zero word/flag mismatches. All 105 raw rounding artifacts have two official FAIL JSONs. Cubic MBU screens found no replacements among 31 nonlinear scopes, including parity factors and a third factor affine in all surviving wires; these are finite screens.

New exact lattice analysis also closes the unchanged-arithmetic modular-angle loophole. The 41-feature anchor matrix has determinant 127,809; its cyclic alias group is exhausted with a conservative exact valid-to-valid tolerance bound. Inputs x=24 and x=25 eliminate every nonzero alias. Any other valid angle vector, modulo integer turns, lies in one unwrapped neighborhood with total phase displacement below **1.95e-5 turns** (`rotation_phase_branch_certificate.json`). This is a partial-check mathematical result; LP feasibility/optimality remains separately labeled. Three numerically feasible but uncompetitive rounding variants have no feasible single rotation deletion in the new unrestricted-angle unwrapped screens, with and without the added guard rotation.

Next active direction: an exact dynamic program lets the next coefficient measurement and helper subset depend on the helpers already materialized. It searches both the original coefficient basis and the new free recoding, aiming to improve the verified lazy schedule further. A 128-trial recoding-basis search did not beat its 1665/256 mean. No promise of reaching the remaining target gap is made.


### 2026-11-07 13:05 UTC — new architecture mission; previous jobs closed

Re-read the mission, hard rules, complete saved report, lead notes (including the superseding 12:50 mission), recovered architecture/source, imported Sol-B options/report, Syed package notes, and the complete official verifier. No previous compute jobs survived. Both saved adaptive cleanup dynamic programs completed at exactly 1665/256 mean Toffolis: neither the original nor recoded coefficient basis beats the verified lazy cleanup. These finite fixed-helper searches are closed and will not consume the new architecture effort.

`out/tools/decompile_coefficient_dag.py` extracts independent pure-address DAGs for K2, derivative base, and the low intercept from the public stream. Every extracted word agrees with the separately recovered numerical table on all 256 addresses. This uses a coordinate-zero/zero-outcome extraction trajectory and is not a full new-stage phase contract. The current-register-span variant has 203 / 270 / 245 ANDs in the individually pruned groups. Its exact address-function cut-rank analysis (`price_coefficient_dag.py`, `coefficient_function_dag_current_prices.json`) still peaks at 63--64 total qubits when the eight address bits and the 15 other normalization wires are preserved. Consequently simply pruning and rescheduling these extracted coefficient DAGs is rejected as the proposed width reduction. This does not exclude a differently synthesized table network.

The next comparison is between low-residual/coarse-derivative factorization and streamed product phasing. A complete price must include reloading the initial accumulator by **integer addition**, rather than mistakenly treating XOR lookup into a nonzero product as an addition; it must also include exponent routing and the additional synthesis bill of separately phased contributions.


### 2026-11-07 13:36 UTC — complete Q56 architecture, officially verified negative result

`out/candidates/lean_factored_q56_v2/` passes the pristine official verifier on all **3,133,452 inputs at each of two salts**, with **Q56**, 354 arbitrary rotations, no T, and scores **286,459.83157295 / 286,459.79600834**. SHA-256 `82103caf7eaadbafe5bd5b942be0bfa63a94f09e3ba0f7d7ac4a79c5ac86a350`. Exact expected mean Toffolis are **4829/2 = 2414.5**, independently agreeing with both official measured means. Worst error/tolerance is 0.9508779223 at x=218,532. This is a complete low-space, numerically valid alternative architecture, but **a decisive negative scoring result**. It is not marked CANDIDATE READY.

The new builder (`out/builder/lean_factored.py`) uses its own exact normalization, independent coefficient lookup/phase repair, signed curvature arithmetic, and no outer accumulator. It phases the untruncated outer product, with per-leaf intercept refits. That numerical model passed the entire domain before circuit construction (minimum margin 3.1316218607e-12 turns). The 20-bit outer accumulator is replaced by temporary product controls; the cost moves into rotations. A cyclic phase scaler (`lean_phase.py`) implements `R*2^s = rotl_w(R,s) + (2^w-1)*(rotl_w(R,s) mod 2^s)` with threshold predicates, avoiding ten extended word wires. Normalized-coordinate divisibility proves 98 overflow/product controls identically zero and they are omitted. All temporary ANDs use immediate exact MBU. The doubled residual's known-zero low bit is reused during curvature reload to eliminate the first prototype's Q57 peak.

`lean_arithmetic.py` is a new table-independent semantic inner kernel. Initialising `A=2*(Rbase-C*1024)-sum(increments)` and adding `(1-2*d_i)*increment_i` yields exactly twice the public derivative residual. This avoids controlled quantum adders. **272 universal local BDD proofs** cover all tested operand widths, carry-in values, both addition/subtraction, every input and every independent MBU outcome. Two native seeds exhaust all **65,536 leaf/active-coordinate combinations**, with zero phase or basis errors. Forward cost is **87 Toffolis**, standalone peak Q38, or Q56 with the 26-wire normalization interface. These are partial-check local proofs; whole-circuit official evidence is separately above.

The complete coefficient builder accepts separate table and intercept-refit files. Changed curvature uses generic ANF lookup instead of the original interpolated curve helper, so it has no hidden original-table MBU assumption. Explicit register-bound assertions remain. Default source regeneration retains the exact verified Q56 KMB hash. This does **not** complete the original request for a freely refittable builder at the public's original cost: the new generic implementation is much more expensive.

A finite new precision search refits curvature, derivative base and intercept in the full-product model. At full derivative precision, a +/-4 curvature and +/-8 derivative grid raises modeled margin to **9.62206e-12 turns** over the entire domain. Removing one derivative bit is feasible on only 221/256 leaves in the narrow grid; removing two on 33/256, and three on 0/256. They are negative numerical family screens, not proofs against other rounding schedules. Wider derivative and even/four-divisible-curvature grids are running. This is a different arithmetic model from the completed public XOR/rounding-selector campaigns.

| Priced design | Width / cost | Evidence and disposition |
|---|---:|---|
| Direct full-product phasing, complete new circuit | Q56; 2414.5 mean Toffolis + 2700.8526 T/4; expected score 286,459.7455 | Two official full-domain PASS salts; reject as a scoring approach |
| Same circuit with every Toffoli hypothetically free | Q56 x 2700.8526 = 151,247.7455 | Lower price within this fixed rotation set/margin; already exceeds 88,000, so further local Toffoli work cannot rescue it |
| Pure-address pruning of extracted coefficient DAGs | Q63--64 in the fixed-order cut analysis | Exact 256-entry table/cut checks; reject this scheduling of these DAGs |
| Q56 design preserving the lead's current synthesis/Toffoli efficiency | C <= 1571.4286 required | Budget, not a built design; allows only about +13.6 C over the lead-reported Syed team base |
| Q54 / Q52 / Q50 at cost 88,000 | C <= 1629.6296 / 1692.3077 / 1760 | Budgets; respective overhead about +71.8 / +134.5 / +202.2 over the lead-reported base |

Next direction must retain arithmetic accumulation and a small rotation set. Two possibilities under investigation are an in-place multiplication by the naturally odd signed coordinate (which trades the separate derivative/accumulator for one reversible word), and an affine coarse-derivative representation plus a small dynamic residual. Neither has a priced competitive complete circuit yet. A streamed lookup into a nonzero product must implement integer addition; a plain XOR lookup is not interchangeable with it. All new files and evidence remain inside W; at most three single-thread workers run together; verifier files are unchanged.

### 2026-11-07 16:18 UTC — resumed; integrating the shared column-stream result

Re-read the mission, saved report and tools, all lead notes through 14:48, and the complete pristine official verifier and CLI. Read `invq_share/README.md` and the invq-d arithmetic/feature contracts. No old experiment workers survived. The emitted `lean_factored_even_q55_v1` artifact had not received official verification; a durable two-salt full-domain queue is now finishing that experiment (two workers, single-thread numerical libraries). Its 354-rotation price is already uncompetitive; verification will close a correctness experiment, not establish a gain.

**Integration ownership:** this line evaluates reversible outer-column arithmetic and its combination with the independent low-space inner builder. It does not duplicate the lead's lookup (`invq-L`), high-phase (`invq-H`), or exponent (`invq-c`) lines. The shared column-stream numerical result is useful but has an additional unresolved obligation: dropping a finalized sum bit after rotating it requires exact measurement-phase repair. A classical carry recurrence and a bound on its live bits alone do not supply that repair. In particular, the outgoing carry and current source addends need not reconstruct the incoming carry's discarded low bit. The quoted 353-CCX compressor subtotal excludes this history/cleanup work and is not the price of an executable quantum module. No global Q52 or 41-rotation circuit is claimed here.

The next concrete kernel is a bounded-space signed adder, trading the inner builder's ten carry wires for more gates. This can lower the complete independent builder's inner-stage peak before the outer stream is integrated. All gate/width estimates will be emitted from executable kernels and independently checked for basis and phase correctness before they enter a complete architecture price.


### 2026-11-07 16:30 UTC — finished even-curvature verification; priced carry-space trade

The previously emitted `lean_factored_even_q55_v1` is now **official-verify PASS at both full-domain salts**: **297,133.09861 / 297,132.77091**, Q55, 354 rotations, all 3,133,452 inputs per salt. The exact expected mean is **2770.5 Toffolis**; the model margin is 8.21261966e-12 turns and the official worst error/tolerance is 0.8315481874. The smaller curvature word does not pay for generic lookup synthesis. This closes the pending correctness experiment as a negative scoring result. Its original immutable KMB/hash and provenance are retained.

`mixed_arithmetic.py` now implements the staged Gu/Gidney/CDKM space dial in native kickmix, plus a capped clean-carry prefix and exact borrowed-bit multi-control tail. **2,100 universal local BDD proofs** cover every input, arbitrary borrowed-bit values, and every independent HMR outcome. Eight inner-kernel settings also pass two-seed exhaustive 65,536 leaf/active-coordinate checks with zero forward, inverse, scratch, or phase errors (`mixed_arithmetic_proof.json`). Borrowed wires are restored, never reset or measured. The default old complete builder still regenerates the exact verified Q56 SHA-256.

| Inner kernel | Complete normalization-plus-inner peak | Forward Toffolis | Evidence |
|---|---:|---:|---|
| Original measured carries | 56 | 87 | Prior universal/native checks; complete old circuit official PASS |
| CDKM operands, original carry-only tails | 56 | 130 | Universal/local plus exhaustive native check; no space gain |
| Borrowed tail, zero clean tail carries | 47 | 574 | Universal/local plus exhaustive native check |
| Borrowed tail, two clean carries | 49 | 333 | Same |
| Borrowed tail, four clean carries | 51 | 200 | Same |
| Borrowed tail, six clean carries | 53 | 143 | Same |

**These local peaks are not complete circuit peaks.** Emitting seven complete schedules with tail budgets 0..6 leaves their global peak at **Q56**, because curvature reload and coefficient lookup independently reach that width. Their static Toffolis range from 3,711 down to 2,553, and every version retains the uncompetitive 354 rotations. The component arithmetic is valid; this particular combination is rejected on price. `bounded_tail_architecture_prices.json` records actual generated complete-circuit resources, rather than a sum of optimistic local widths.

`column_cleanup_audit.json` supplies a small exact audit of the missing stream contract: even with identical current addends and outgoing carry, different incoming carries can produce different discarded sum bits. Thus HMR of that sum requires a source-dependent phase repair or retained history. This does **not** exclude a full streamed quantum implementation, since the original input wires remain available; it prevents treating the classical 5-bit carry recurrence/353-CCX subtotal as an already priced quantum construction.

A new numerical family is running: a 16-bit derivative with independently floor/ceil-rounded curvature slices, instead of the prior fixed nearest-rounding rule. Each MILP incumbent is checked using exact uint64 arithmetic over every original input in its leaf; time limits are recorded without infeasibility claims. Early leaves have positive margins. A feasible table would still need a price for its row-rounding flag functions and an emitted arithmetic/phase circuit; there is no new candidate or gain claim yet. Numerical libraries and the MILP solver are restricted to one thread.


### 2026-11-07 16:40 UTC — Q53 complete circuit passes; a better consumed-curvature kernel

The new transposed schedule is built end to end as `out/candidates/lean_transposed_q53_v1/`. It is **official-verify PASS on all 3,133,452 inputs at each of two salts**, Q53, 354 rotations, scores **293,585.77055 / 293,585.67306**, exact expected mean **2838.5 Toffolis**. SHA-256 `5ac48c898a04e52e2a33c58f350dc1c6463e4c981742a8bea4e51f0d021e7519`. Its complete phases equal the original full-product Q56 architecture, with the same worst error/tolerance 0.9508779223. The smaller width is real, but lookup and rotation cost keep this a negative scoring result, not READY.

**Useful component for integration:** `transposed_inner.py` rewrites the inner product around h=d>>6. For curvature bit j, the exact decrement factor is `C_j=(h>>(6-j))+bit(h,5-j)` for j<6, C6=h, C7=2h. `sum C_j = 4h-floor(h/64)`. Prebias the doubled residual by minus this sum and add `(1-2*K_j)*C_j`, consuming K bits in descending order. Each consumed K bit is measured immediately with its address-only phase frame exported to the existing shared ANF repair. Its freed wire becomes carry workspace for later rows. The inverse uses the same descending order and consumption discipline because the integer rows commute.

The best local frontier is now **Q49 / 142 forward Toffolis**, **Q51 / 127**, **Q52 / 121**, or **Q53 / 116**, including the 26-wire normalization interface and prebias. This materially improves the previously tested borrowed-tail tradeoff at the same width. `transposed_inner_check.json` checks the algebraic identity over all 65,536 (K,h) pairs and two-seed native phase-frame/basis correctness for all table/coordinate pairs in nine carry settings and both directions. Its constituent adders have the separate all-input/all-outcome BDD proofs. The complete Q53 two-salt result above independently validates the integrated address-only phase repair. Global coefficient lookup still sets a Q53 floor in this builder; it is not a Q49 complete circuit.

A broader exact coefficient family also succeeds numerically: **all 256 leaves admit a 16-bit derivative** if each rounded curvature slice can choose floor/ceil independently. `free_inner_exact_drop1.json` exhausts 6,538,290 bounded (curvature, rounding-pattern, derivative-base) choices, checks every x in each leaf, and achieves a positive full-domain minimum margin **1.39347648e-12 turns**. This is a different rounding family from the earlier fixed-nearest negative screen. Dropping two derivative bits succeeds on only **47/256** leaves; dropping three on **0/256**, within these finite bounds. No gate-cost gain is claimed: the extra rounding functions must be synthesized and may cost more than the saved bit. A wider 16-bit grid is running to see whether its synthesis margin can match or exceed the public model.

The initial MILP campaign returned solver errors/time limits for ten leaves and was not treated as an infeasibility proof. Exact integer interval enumeration recovered positive fits on all ten in 1.45 seconds, then exhausted the full 256-leaf family in under three seconds. Future work uses that exact enumerator, rather than spending more time on MILP tolerances. Full official verification remains reserved for compiled circuits; numerical tables alone have no official validity or gain claim.


### 2026-11-07 17:05 UTC — bounded lookups and closed width-refit subfamilies

`capped_lookup.py` supplies a genuine XOR-lookup contract with a hard clean-helper cap. It retains the usual ANF temporary-AND prefix, then emits exact borrowed-bit multi-controlled X updates directly into the target for deeper terms. `capped_lookup_check.json` proves all eight helper-cap settings symbolically over **44 independent input bits** (address, arbitrary nonzero target, and arbitrary borrowed bits) and **every HMR outcome**, with zero basis/phase faults. Two native seeds provide a separate finite regression. No verifier source changed.

The complete transposed builder can reach **Q52 with 2887 static Toffolis**, compared with verified Q53 / 2851, by capping lookup helpers at six and using four Gidney prefix carries. Tighter caps become expensive: Q51 / 3169 static, Q50 / 4600 static. These are emitted resource estimates with the unchanged 354 rotations, **not newly verified improvements**. Changing the residual/coarse split alone fails to lower the whole peak because the enlarged coarse-word lookup then takes the space saved in the residual. `capped_transposed_architecture_prices.json` and `transposed_block_architecture_prices.json` retain the priced grids.

The wider exact 16-bit coefficient search (curvature +/-16, derivative-base +/-64) has the same minimum margin, 1.39347648e-12 turns. An independent vectorized recheck matches all 256 recorded leaf minima, passes all 3,133,452 exact target/tolerance entries, and confirms the derivative word really is at most 16 bits. The chosen rounding functions have **no affine or quadratic expression** in the available eight address bits and eight curvature bits; this is an exact finite expression-family test, not a lower bound on general synthesis cost. Fixed floor/ceil/nearest rules were then exhausted independently per exponent parity: all 2187 rules fail at unchanged curvature; allowing curvature +/-4 still leaves zero valid rules for the odd-exponent half (115 survive on the other half). Thus those cheap rules do not compile the full numerical fit.

A new bounded search chooses affine address-controlled XOR edits to a few curvature bits and the seven rounding flags. Such edits would use only X/CX gates and no extra flag register. Exact per-leaf feasibility tables are computed over every original input before the affine-rule screen. Two curvature edit bits are ruled out by leaf 60 within these coefficient bounds; three-bit edits and affine rounding rules are being evaluated. Nonzero stochastic-search energy will be recorded as inconclusive, never as an impossibility result.

Another architecture audit found that the seven mantissa address bits are recoverable exactly from the derivative's bits 6..16 plus exponent parity over all 65,536 table/coordinate states. This would allow a reversible address erasure/restoration around outer arithmetic, but the straightforward don't-care BDD uses 471 shared nodes (656 if outputs recompute independently), before reversible scheduling. That implementation is rejected on price: its two oracle calls are far beyond the roughly 175-Toffoli exchange budget for seven qubits. This is a useful injectivity fact, not a competitive address-erasure circuit.


### 2026-11-07 17:10 UTC — exact rule obstructions and reproducible handoff

The four-bit affine curvature/rounding family is now **exhausted with no solution**, using exact extension from nine independent address vectors. A separate tiny certificate checks every one of four assignments to the first four constrained basis addresses and identifies an implied-address violation (`affine_quantized_rounding_c3_obstruction.json`). This independently checks the three-bit family's exclusion; it does not rely on the preceding annealing run.

A stronger result supersedes further cheap quadratic enumeration. Several coefficient-feasibility tables force individual output bits. Gaussian elimination against all 37 degree<=2 address monomials yields explicit XOR contradictions: a curvature-edit output has a 16-address contradiction, and two rounding-edit outputs have 12- and 16-address contradictions. `forced_rounding_degree2_certificate.json` records the actual input sets, forced values and zero feature XOR / unit value XOR. Therefore **no degree<=2 address rule at all** can select valid coefficients from this bounded four-bit-edit family. This does not exclude other coefficient bounds or general architectures. Separate exact screens also close 28 one-quadratic-term models, 378 two-term models, 56 single-cubic-term models and 70 single-fourth-degree-term models; none hit a node limit or found a solution. These cheap width-refit branches are closed.

`out/ARCHITECTURE_HANDOFF.md` now gives a concise API/width contract and prices for the useful consumed-curvature kernel and capped lookup. In particular, its Q49 figure excludes a separately held coarse word; its load-after-consumption schedule is part of the width claim. Lookup reload and phase-frame work remain explicitly included in complete circuit prices, and the shared column-stream cleanup remains unbuilt.

Final regeneration audit (`session_20261107_final_audit.json`) reproduces the exact saved KMB hashes of the original Q56, even-curvature Q55, and new Q53 complete circuits. Each has two full-domain official PASS JSONs. All saved candidate binaries remain unchanged, and the official verifier SHA-256 is still `ddef520dec6b68d1cf0a6f328ddd36d79eb84570b9192cf3f7acaf073f06733a`. No new competitive circuit or score gain was found in this continuation.


### 2026-11-07 17:24 UTC — continuation audit and inverse-address programs

Re-read the mission/hard rules, all lead notes, saved report/handoff, current builder and arithmetic proofs, shared invq-d stream contracts, and the complete unchanged official verifier/CLI. No computation survived the preceding session, and the final saved audit already closed all emitted full-domain verification jobs. Existing candidate binaries and their official evidence remain unchanged.

The shared stream's 32-source paper count is not directly the independent builder's interface: that builder retains eight address wires and additional normalization/residual state. Reducing a 20-bit accumulator locally does not by itself give a Q52 complete architecture. Expired sum-bit measurement phases and actual source liveness remain integration obligations.

`synthesize_inverse_address.py` tests a fresh representation of the previously audited inverse: XOR/AND programs with affine terminal functions, affine cofactor differences, complement sharing, and exact freedom only on unreachable derivative codes. All 180 variable-order trials finish; the best program has **301 shared ANDs / 430 independently recomputed ANDs**, versus the old 471/656 Shannon-node counts. Every cared code is checked independently. `inverse_address_xag_best.json` preserves the program. These are **partial-check Boolean synthesis counts**, excluding reversible pebbling, fanin materialization and two oracle calls; no width or score gain is claimed.

`synthesize_sequential_address.py` additionally allows each erased low address bit to use all higher address bits still present. It exhausts minimal separating derivative projections and tests enlarged prefix projections and eight synthesis orders each. The seven emitted Boolean programs total **339 ANDs** and agree on every reachable code; this tested sequential family is rejected on the rough seven-qubit exchange budget before any new full-circuit build. It does not exclude other inverse syntheses. Only one numerical thread per search was used; searches ran through nohup with logs in `out/logs/`.


### 2026-11-07 17:44 UTC — word fanout, curvature scheduling, and a useful address contract

**Completed official controls.** `lean_word_fanout_q51_v1` passes every x at two salts, scores **284,547.06086 / 284,546.74033**, Q51, expected mean **2878.5** Toffolis. `lean_curve_first_q51_v1` also passes every x at two salts, scores **278,120.90774 / 278,121.05468**, Q51, expected mean **2752.5**. Both have 354 rotations and the unchanged full-product-model margin/worst input; these remain negative scoring research controls, not READY improvements. Their separate binaries, hashes, sources and provenance are retained.

`capped_lookup.py` now conjugates a single multi-controlled X by a CNOT fanout from an output pivot. This updates an entire XOR word with one nonlinear operation even for arbitrary incoming target values. Six helpers now cost exactly the same 247 Toffolis as seven for the tested dense 8-to-28-bit lookup; five cost 250, versus the former per-output expansion. All eight cap settings pass independent 44-input/all-HMR BDD certificates and two native seeds. The complete emitted frontier is `word_fanout_architecture_prices.json`. This is a lookup primitive gain, not an officially verified submission gain.

The forward curvature-first schedule exploits the exact original interpolation before allocating the initial residual. Bounded-space prebias then runs with curvature still live. Direct ANF reload is retained for the inverse: interpolating while the residual is live raises the whole peak to Q56, so the apparently cheaper symmetric schedule is rejected on width. The asymmetric Q51 version saves exactly 126 expected Toffolis against the word-fanout Q51 control and has the two official PASS results above. `curve_first_forward_architecture_prices.json` records every emitted dial setting.

**New direction superseding the two-oracle inverse price.** HMR-erasing an address does not require an immediate inverse-function phase oracle. Keep the outcome, leave its phase frame pending while the address is absent, restore the address once from unchanged derivative data after outer workspace is released, then apply Z under that outcome. Thus **only ONE inverse oracle** is required. `address_suspension.py` uses the monotonic derivative intervals to restore high address bits with parity/prefix-dependent thresholds. Threshold constants are chosen inside actual inter-leaf gaps; the comparator needs only 9 or 10 derivative bits for the first three levels.

| Suspended high mantissa bits | Restore method | Local total Q including the full 26-wire normalizer and 17 derivative bits | Toffolis added | Live sources while address is absent |
|---:|---|---:|---:|---:|
| 1 | Affine-threshold ripple | 53 | 9 | 42 |
| 2 | Affine-threshold ripple | 55 | 20 | 41 |
| 3 | Affine-threshold ripple | 58 | 34 | 40 |
| 3 | Hybrid threshold materialization | 55 | 45 | 40 |
| 4 | Hybrid threshold materialization | 56 | 80 | 39 |
| 5 | Hybrid threshold materialization | 56 | 131 | 38 |
| 6 | Hybrid threshold materialization | 58 | 218 | 37 |
| 7 | Hybrid threshold materialization | 59 | 375 | 36 |

The materialized variant loads a threshold word, uses that same word for MAJ carries, reverses the comparator, then HMR-erases the threshold and repairs its small prefix-dependent phase with shared Z/CZ monomials. It trades more Toffolis for substantially less restoration storage. `address_suspension_check.json` proves the complete erase/restore channel on all **1,387 reachable derivative/parity codes and every independent measurement outcome**, and separately checks all **65,536 leaf/active-coordinate combinations at two native seeds**. Unread coordinate and low derivative bits are preserved. There are zero basis or phase faults in all ten settings.

These are **partial-check local component prices**, not complete Q56/Q58 claims. The caller must release outer workspace before restoring the address and restore before uncomputing the derivative. The independent doubled-residual builder retains two more wires than the local 17-bit derivative interface. A whole `lean_suspend4_q58_control_v1` circuit has been emitted and is running two official full-domain salts to validate this integration. It has 354 rotations and is knowingly uncompetitive; its role is physical regression evidence. The earlier 301-AND general inverse and 339-AND sequential-XAG families remain valid finite-family counts, but do not exclude these cheaper monotonic-threshold constructions.

The still-open complete-circuit problems are low-space coefficient loading/high phasing and exact outer-bit cleanup with a small rotation set. Merely inserting suspension into the current 354-rotation control does not lower its global peak or make it competitive. No verifier source was modified, no network was used, and at most three single-thread compute workers ran concurrently.


### 2026-11-07 18:02 UTC — complete Q48 control; packed flags and cheaper predicates

`lean_packed_q48_v3` is **official-verify PASS** on all **3,133,452 inputs per salt**, at **250,193.29135150 / 250,192.66788575**, **Q48**, exact expected mean **2511.5 Toffolis**, 354 rotations. SHA-256 `b80ff5bb132d52a72ab7ec6db5730507f2808568b3b338acf41a649e506a7757`. It has exactly the same full-product numerical phase model and synthesis margin as the earlier controls. It is still decisively uncompetitive with the public/team circuit; no READY or competitive gain is claimed.

`packed_exponent.py` frees three wires while coefficient lookup and inner arithmetic run. For shift s, bits below 2s of the normalized coordinate are zero. Store code `[s1, s2 XOR s3, s0 AND(s1 OR s2 OR s3), s3]` in the low coordinate positions, retain one `[s>0]` flag, HMR the four binary shift flags and defer their measurement phases. The decoder restores the flags exactly and clears the code before numerical phasing. Repack before inverse inner arithmetic, then decode and remove the remaining nonzero flag before denormalization. Both complete cycles together cost **29 Toffolis**. `packed_exponent_check.json` proves every allowed shift/low-coordinate combination (29 states) and every independent HMR outcome, with separate two-seed native checks.

The first packed artifact has actual **Q50**, despite its provisional `lean_packed_q48_v1` folder name. Its actual resources are explicit in parameters/provenance. It passes two official full-domain salts. Reusing the doubled derivative's known-zero bit as predicate workspace and synthesizing predicates only on valid shift values 0..10 gives actual **Q48** in `lean_packed_q48_v2`, also two-salt PASS at about 258,833. The third version applies this exact predicate simplification to both intercept phase chunks as well, saving **270 Toffolis** across the three scaler calls. All ten changed threshold functions have independent exact input/target/all-HMR checks (`bounded_predicates_check.json`). These are finite-domain simplifications of values proved valid by the normalizer, not verifier-dependent assumptions. Saved historical source snapshots distinguish all three immutable binaries.

The four-address-bit suspension integration control also completed: `lean_suspend4_q58_control_v1` is official two-salt full-domain PASS, **320,934.60448 / 320,934.39787**, Q58, exact expected mean 2832.5 Toffolis. This independently validates deferred address measurement frames through full product phasing and subsequent derivative uncomputation. It is a negative scoring control. All standalone suspension settings and their local width contracts remain as listed above.

A new exact coefficient-space observation now targets the independent builder's lookup peak. Seventeen low intercept bits plus five mantissa address bits and parity provide 23 Boolean features; their affine/quadratic feature matrix has **rank 256** on the full leaf table. Thus every remaining intercept bit and both omitted address bits has an exact quadratic expression in those features. Loading 17 bits first, HMR-releasing two address bits, and generating the last three coefficient bits can use the released slots. Their measurement phases can later be repaired using only conditioned Clifford phases of quadratic factors; the address bits can be restored before the loaded coefficient inputs are erased. A one-worker exact-form/nullspace search is running to reduce multiplication ranks. Circuit emission and full phase/width proofs are next; the observation alone is not a complete architecture price or gain.

The unmodified official verifier still hashes to `ddef520dec6b68d1cf0a6f328ddd36d79eb84570b9192cf3f7acaf073f06733a`. All current verification queues are complete. No network or credential paths were used. Sources, parameter tables, proofs, expected-cost JSONs, logs and official JSONs for the new controls are under out. The updated `ARCHITECTURE_HANDOFF.md` identifies the new reusable components and their integration conditions.


### 2026-11-07 18:34 UTC — generic quadratic lookups and an input-consuming coefficient stream

**Completed new official controls.** `lean_quadratic_lookup_q52_v1` passes all 3,133,452 inputs at both salts, **244,782.48735 / 244,782.14885**, Q52, expected **2006.5 Toffolis**, 354 rotations. SHA-256 `263884d78fcae34283ff7e82bf796009d7ba8c2816bf5c4b10bcad8bea7d023f`. `lean_quadratic_b8_q51_v1` also passes both salts, **235,484.86510 / 235,485.07180**, Q51, expected **1916.5 Toffolis**, 354 rotations. SHA-256 `85b6bc2f93ff6aac8b0973401580daaa17bb0cd19cd000259c2421a9e713dd42`. They remain negative scoring controls; the fixed synthesis contribution alone still exceeds the mission target. No public/team score gain is claimed.

**New general clean-output lookup compiler.** Seventeen inexpensive AND-encoded functions of the eight address bits provide a full-rank quadratic truth span. The first nine functions are quadratic in the original address. `compile_quadratic_lookup.py` replaces encoded functions one by one with target coefficient bits. Each removed function is HMR-erased and corrected by a quadratic phase in surviving values. Quadratic phase repairs are Clifford-only, so they add **zero Toffolis**. Two affine factors are exposed directly on existing quantum wires through reversible CNOT frames; no fanin ancillas are necessary. Once all desired bits exist, the remaining simple address functions have free quadratic measurement repair.

The actual lookup contract is **newly allocated clean outputs**, not arbitrary incoming XOR targets. Input/address data and all other external data are restored. `quadratic_lookup.py` emits the saved programs. Each program has a separate all-address/all-independent-HMR phase/basis certificate and two native arbitrary-external-data regressions.

| Lookup | Toffolis | Maximum work wires beyond the preserved source interface |
|---|---:|---:|
| 8-bit curvature | 89 | 18 |
| 12-bit initial doubled residual, block 10 | 128 | 18 |
| 11-bit initial doubled residual, block 8 | 118 | 18 |
| First 14-bit intercept phase chunk | 157 | 18 |
| Second 13-bit intercept phase chunk | 119 | 18 |

The complete Q52 circuit saves exactly **505 mean Toffolis** against the verified packed Q48 control, trading four qubits. The emitted parameter grid (`quadratic_lookup_architecture_prices.json`) then selects coarse block 8, residual width 11, Gidney prefix 5 and prebias tail 5. This lowers the complete peak to Q51 and saves another 90 mean Toffolis; the exact two-salt result is above. No optimistic local width is substituted for a generated complete-circuit price.

The 15-node/seven-safe and 16-node/eight-safe random encoding families were independently screened for 6,000 trials each: their best quadratic ranks are 232 and 253, not full rank. These finite random screens do not prove impossibility. Seventeen nodes/nine safe features give rank 256 immediately and are the validated current encoding.

**Staged coefficient loader completed.** `staged_intercept.py` first loads 17 coefficient bits, releases two address bits, then computes three additional coefficient bits and later restores those address bits quadratically. Its complete component costs **294 Toffolis**, including all restoration, at Q62 with a 23-wire packed normalization interface plus a 17-bit derivative. A 15-bit prefix additionally releases both extra doubled-residual wires; its exact component price is **321 Toffolis / Q62** with the actual 12+7-bit residual/coarse interface. Both have all-leaf/all-HMR certificates and arbitrary-external-data native checks. The integrated `lean_staged_lookup_q62_control_v1` passes both official full-domain salts at **343,067.82714 / 343,068.14440**. This is validation of the primitive, not a competitive submission.

**Next input-consuming lookup.** The generic quadratic compiler can also replace original address wires with coefficient bits. A 20-bit intercept program consumes three mantissa address bits. Their HMR phases are repaired immediately from the full-rank surviving encoding. Later it releases three high coefficient bits, reconstructs the original physical address slots, and retains 17 low coefficient bits for the caller's shared table repair. A quadratic bridge releases the doubled residual's known-zero bit and its address-dependent extra carry while the intercept is live. The source/20-bit-word evaluation peak is **Q58**; complete address/residual restoration peaks at **Q59**, and total additional component work is **257 Toffolis**. `consuming_intercept_check.json` covers all 256 leaves, both independent coarse/borrowed inputs, every HMR outcome and two native arbitrary-data seeds, with zero faults. It supplies a real 20-bit accumulator beside the original derivative, rather than assuming free coefficient streaming. `lean_consuming_lookup_q59_control_v1` is now undergoing official two-salt integration. It is an explicitly noncompetitive physical control with 354 rotations.

The remaining scoring bottleneck is a complete low-rotation outer evaluator. These lookup results remove concrete coefficient-storage barriers, but do not themselves implement the expired-bit cleanup of the paper column stream or justify its 353-CCX subtotal. A small-rotation complete circuit must still include every outer arithmetic, routing and measurement-repair gate. The public READY artifact remains unchanged. All official verifiers remain pristine; new work uses only staged files and at most three single-thread compute workers.


### 2026-11-07 18:39 UTC — consuming lookup integration PASS

`lean_consuming_lookup_q59_control_v1` is now **official-verify PASS** at both full-domain salts: **292,896.85715 / 292,896.73506**, Q59, mean **2263.5 Toffolis**, 354 rotations, SHA-256 `6764827cca6ef9ad22cb7710cfc735b881a4430f5ee3c674530685cfd6e0f9b6`. It validates the full input-consuming lookup, original physical address restoration, doubled-residual reconstruction and deferred final coefficient phases inside the complete numerical circuit. It is a negative scoring control, not READY.

Both latest complete controls (`lean_quadratic_b8_q51_v1` and `lean_consuming_lookup_q59_control_v1`) regenerate byte for byte from saved historical source/table snapshots. The first seven new continuation controls also have the earlier source-regeneration audit; existing KMBs were never replaced. The input-consuming local component's proof is on 1,024 exact table/coarse/borrowed states and every HMR coin, plus two arbitrary-external-data native seeds. Its 257 Toffolis include coefficient generation, all address/residual restoration, and every nonlinear operation; quadratic measurement corrections add only Clifford gates.

The next executable comparison is the outer arithmetic space/gate frontier. A real 20-bit intercept and 17-bit derivative now fit beside packed coordinate/flags with three address bits absent. Pricing still must include carry workspace, sign-control decoding from packed coordinate slots, the exact phase router, and reverse arithmetic. No complete 41-rotation lower-Q result is claimed yet.


### 2026-11-07 21:34 UTC — derivative-aided lookup; low-rotation outer model

Re-read the mission/hard rules, lead notes through 19:59, saved report/handoff, builder and shared arithmetic contracts, and the complete pristine official verifier/CLI. No unfinished verification jobs or surviving workers were found. The 18:46 saved joint coefficient inverse audit was ahead of the report: all eight address functions are quadratic in the 20 pure low-intercept bits and 17 computed derivative bits over every leaf/active-coordinate pair. No network or credential paths are used in this continuation; the lead's network-sync suggestions conflict with the mission hard rules and are not executed.

`screen_derivative_lookup_span.py` verifies that the derivative and the first **12** saved address-encoding functions suffice to generate every intercept bit quadratically on all **65,536** states. Prefixes 0..11 do not fit any of the 20 target bits in this tested encoding. This is a finite-family screen, not a lookup lower bound. The same screen finds that the two highest derivative bits can be reconstructed from the pure intercept, low 15 derivative bits and active coordinate; it does not permit dropping those source bits during arithmetic after the intercept changes.

`compile_derivative_lookup.py` and `derivative_lookup.py` now emit a full exchange schedule. The lookup replaces all eight address wires and 12 encoded functions with 20 coefficient bits. Every removed function receives an immediate Clifford-only quadratic measurement correction; no measurement phase is deferred while the addresses are absent. After the caller reverses the arithmetic, the program exchanges eight coefficient bits back for the original physical address wires, reconstructs the doubled-residual interface, and exports the 12 retained table bits for the caller's usual address-only final repair. Actual component resources are **Q54 / 331 Toffolis**, with **52 live wires** during evaluation (14 coordinates, one packed-exponent flag, 17 derivative bits, 20 intercept bits). These figures include all lookup/address/residual restoration nonlinear work, but exclude the caller's eventual 12-bit table-frame repair and outer evaluator. `derivative_aided_lookup_check.json` proves exact basis/phase equality on every leaf/active-coordinate state and every one of 29 independent HMR coins. Two native seeds additionally vary all six low coordinate bits and the independent external flag. This is **partial-check component evidence**, not official submission verification.

The original 354-rotation controls are superseded as the active numerical direction. `screen_cyclic_outer.py` constructs a new 45-feature phase family: 15 shifted high-intercept bits, 19 bits of the cyclically rotated low accumulator, ten exact overflow corrections, and the guard-bit feature. A cutting-plane LP followed by a complete scan of all **3,133,452** exact target/tolerance pairs reaches **3.2099271924e-12 turns** minimum margin (worst x=221), with modeled synthesis **T/4 = 324.6070** including the fixed T. The actual rounded outer accumulator lies in **[33, 934709]**, within 20 bits. `cyclic_outer_w19_fit.json` saves exact rational candidate angles and the finite-domain numerical evidence. This is an **estimate** until its circuit phases and official targets are verified. It removes the fixed 354-rotation scoring obstruction, but arithmetic gate count and global width still need executable pricing.

A useful exact arithmetic identity is now being implemented: with the public rounded increments `I_j = round(2R/2^j)`, `sum_j I_j = 4R - floor(R/4096)`. Thus `2*(Y+37504) + sum_j (1-2*d_j)*I_j = 2*V + bit_12(R)`. The extra low bit can be cleared by one CNOT from R[12], so dividing the doubled signed-row sum by two reproduces the original V without a long controlled prebias increment. Forward/inverse gate schedules and independent proofs are next.

All new numerical jobs use one thread and durable nohup logs under `out/logs/`; at most three compute workers are allowed. The verifier SHA-256 remains `ddef520dec6b68d1cf0a6f328ddd36d79eb84570b9192cf3f7acaf073f06733a` (the exact hash is rechecked before final reporting). No new READY improvement is claimed.


### 2026-11-07 21:49 UTC — complete Q58 / 45-rotation architecture PASS

`lean_accumulated_q58_control_v1` passes the unchanged official verifier at both salts `accumulated-a,b`, **3,133,452 inputs per salt**, at **194,480.28479499 / 194,480.35368897**, **Q58**, **45 arbitrary rotations and one T**. Exact expected mean is **6057/2 = 3028.5 Toffolis**; SHA-256 **5817c31266db505a62be4981d1140363e66ed4a7e8e22491586709d7221a4f5c**. This is an explicitly negative scoring research control. It is the first independently generated architecture here to remove the 354-rotation obstruction, but remains about twice the team score. It is not READY.

The circuit uses the new Q54 derivative-aided lookup with the +37,504 intercept bias folded into its table. An exact doubled signed-row sum exposes the original rounded 20-bit accumulator. Packed coordinate sign controls are decoded only for the four affected low rows, so the exponent flags stay suspended during arithmetic. The flags are restored for phasing, and the original 20-bit word is restored before the coefficient/address exchange. Every normalization, lookup, arithmetic, cyclic overflow, table-frame repair and inverse step is included in the reported official score. Separate immutable source/table snapshots and native regressions accompany the binary.

`outer_arithmetic.py` supplies a new exact short-word addition dial: fill some high operand positions with arbitrary borrowed data, add the extended word, then subtract its borrowed high part. This replaces the earlier quadratic-cost dirty-MCX tails by a linear-cost pair of ordinary measured/CDKM adders. **216 universal BDD proofs** include arbitrary borrowed bits and every independent HMR outcome; separate exhaustive R-word/coordinate-coefficient identities and two native seeds at three carry budgets reproduce the public rounded rows. The emitted outer frontier is still unfavorable: unmasked-coordinate local Q57 uses **682 forward Toffolis** (1364 forward/reverse); Q62 uses 537 (1074 both ways). The complete circuit also pays packed-sign decoding and all other stages. These are actual emitted counts, not evidence that every bounded-space multiplier needs this many gates.

The preserved nonzero-shift flag `g` makes all ten shift-threshold predicates quadratic on s=0..10. `cyclic_phase.py` therefore emits the low 30-feature scaler with only two helper wires, rather than the earlier cubic-predicate extra helper. The complete circuit peak drops from the first generated Q59 price to actual Q58. Its 45 rational angles are fitted independently against every exact target/tolerance pair. No target-verifier code was modified, and numerical/cost/proof jobs stayed within the three-worker cap.

The price closes this particular generic row-add architecture as a scoring candidate. Further small scaler/adder rewrites cannot bridge its roughly **98,460** score deficit. The next research target is the long high-carry tail itself: recover a shared coefficient representation or evaluator whose arithmetic updates only a narrow dynamic residual. The broad low-rotation kernel is retained as a correctness reference, not repeatedly verified without changes.


### 2026-11-07 22:17 UTC — carry trimming verified; entire row-order family priced out

**Completed second official control.** `lean_accumulated_trim_q58_v1` passes every input at both official salts, **182,880.04423984 / 182,880.34039884**, Q58, 45 rotations, one T. Exact expected mean is **5657/2 = 2828.5 Toffolis**, exactly **200 fewer** than the first accumulated control. SHA-256 **54efd647bfb3900c4da8de4c4ee5b5e729fcf0d5b67eac75ed43f044f5aff52d**. Both complete controls regenerate byte for byte from their saved historical source/table snapshots. Their numerical feature map, official synthesis margin and worst error/tolerance are unchanged. This is an improvement of a negative research control only, not a public/team score gain.

The signed additions commute modulo the 21-bit doubled word. Exact full-domain scans show that several early additions never change the high accumulator bits. The best Q58 order starts **1,0,2,3,...,13**; the first two additions need only **16 and 14 target bits**, and the next three only 17. The emitted reversible adders can therefore omit those unreachable carry/borrow tails. Reverse arithmetic applies the same widths in reverse order. Every trimmed row is checked on all 3,133,452 valid original inputs; its local adder and measurement-phase identities remain universal. This domain restriction comes from the actual function specification, independent of salt.

**Global order certificate, not just a greedy search.** For any processed-row subset the integer state is independent of the order used to reach it. `optimize_outer_row_order.py` searches the resulting 16,384-state DAG. Input subsets provide lower bounds; complete-domain checks add violating inputs until the lower bound equals a checked path. Across budgets 56..62, every optimum is reached and independently rechecked by `check_outer_order_certificates.py`, which uses a Gray-code truth evaluator and a separate Python shortest-path recurrence. This covers **87,178,291,200 orders per budget**. An initial small-sample 80-iteration run did not converge and made no optimum claim; the refined, larger-sample runs all complete.

| Outer helper-budget peak | Actual complete Q | Optimal forward row-adder Toffolis | Exact expected whole-circuit Toffolis | Complete expected score | Component-only price* |
|---:|---:|---:|---:|---:|---:|
| 56 | 58 | 623 | 2944.5 | 189608.21 | 115977.21 |
| 57 | 58 | 594 | 2886.5 | 186244.21 | 112613.21 |
| 58 | 58 | 565 | 2828.5 | 182880.21 | 109249.21 |
| 59 | 59 | 536 | 2770.5 | 182611.31 | 107710.81 |
| 60 | 60 | 507 | 2712.5 | 182226.42 | 106056.42 |
| 61 | 61 | 472 | 2642.5 | 180993.53 | 103554.03 |
| 62 | 62 | 435 | 2568.5 | 179372.63 | 100663.63 |

*The component-only price includes both optimal signed-row adder sweeps, the complete 331-Toffoli coefficient exchange, forward normalization and the fixed 45-rotation synthesis bill. Every other stage is assigned zero cost. This is a conservative price within this **fixed implementation family**, not a lower bound on other multipliers, phase encodings, coefficient loaders or normalizers. All complete frontier counts come from generated circuits and exact classical-branch averaging; only the two separately archived Q58 controls have official target-verifier JSONs. The tiny final-decimal difference between modeled and official synthesis is below the displayed precision.

**Two further concrete compression directions screened.** `audit_transposed_outer_release.py` tests immediate Clifford-only HMR repair of each used derivative control in ascending, descending and single-first transposed-product schedules. All **51 post-row** quadratic-expression tests fail on exact valid-input subsets, even while every other derivative and coordinate bit is retained. Four pure-table derivative-control fits remain subset-only observations; they do not survive their tested product update and are not promoted to usable release contracts. `audit_outer_coordinate_release.py` similarly tests coordinate bits 4..13 after their signed rows, with all 21 accumulator bits, all derivative bits, the nonzero-shift flag and every other coordinate available. All **30 post-row** quadratic fits fail, including each possible single-first row. These finite exclusions do not rule out cubic repairs, retained carry witnesses or a different state representation.

The short-intercept screen finds that low prefixes of 8..17 biased intercept bits do not quadratically recover any address bit from the 17-bit derivative in the tested interface; prefixes 18 and 19 do recover the omitted table/address functions. Thus simply phasing away a large high-coefficient chunk is not a free storage cut under the current quadratic exchange contract. The direct signed-row adder family, all its row reorderings at these budgets, and the tested immediate quadratic control-release variants are now closed as scoring leads.

`cyclic_phase_check.json` independently proves the low 30-feature scaler for **every 20-bit word, all eleven shifts and every HMR outcome**, with two exact-rational native regressions. Its 29-state packed-coordinate check establishes the four effective low-row sign masks. The two coefficient-loader variants (unbiased and +37,504 biased) each have full 65,536-state/all-HMR component certificates. None of these component claims assumes sampled measurement outcomes.

**Continuation audit and resource log.** All launched synthesis, proof, pricing and full-domain verification jobs are complete. New saved candidate binaries were never replaced. At most three single-thread compute workers ran together; the largest DP truth workspace was below 1 GB, with the total below the 8 GB cap. No network or credential files were used. The unchanged official verifier still hashes to **ddef520dec6b68d1cf0a6f328ddd36d79eb84570b9192cf3f7acaf073f06733a**. The historical READY artifact remains intact; no new candidate beats the lead's 96,019.96 benchmark.


### 2026-11-07 22:49 UTC — continuation audit and paired carry direction

Re-read prompt/hard rules, report/handoff, all staged lead notes, shared architecture contracts, and the pristine official verifier. The latest staged team comparison is **95,849.475** (21:54 note); prior controls remain much worse. No old job was incomplete. The new `audit_column_reachable_cleanup.py` tests source-dependent quadratic erasure on valid inputs, including arbitrary deferred address-only phases and explicit incoming-carry witnesses. Its first internal model formed rounded decrement words before bit extraction, hiding extra source carries; that version was corrected before any result claim. The revised model expands +2R -(R>>13) -R[12] and every shifted/rounding product directly into source bits. Every evaluated V word is independently compared with the recovered original signed-row model. The current run is logged in `out/logs/audit_column_reachable_cleanup.log`; full-domain checking is required for positive fits.

The new `checkpoint_arithmetic.py` is a genuinely different bounded-space adder family from the seven previously exhausted borrowed-bit row-add families. Two adjacent Gidney steps finish their sum bits, HMR-release their lower carry, and keep their upper carry. Its later repair costs one Toffoli on a fair HMR branch (expected 1/2). Tail and first-step cases use direct three-affine-factor CCZ phases, avoiding an additional quantum helper. CDKM positions further reduce the retained-carry budget. This adapts the identity from `sol_b/tools/carry_checkpoint.py`; it does not claim a new discovery of that identity or a public-circuit score gain. Universal basis/phase proofs, native regressions, actual branch prices, and complete architecture pricing are next. Existing saved binaries and verifier files are unchanged.
