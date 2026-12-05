WORK IN PROGRESS: exact width audit; no candidate yet.

# Executive summary

2026-11-07 23:47 UTC — Started Sol-A / dqi-width. Read lead notes and prior DQI reports. The supplied best is immutable SHA-256 e8b717389cb9b7c0bf61751ae0791aee436f5759e7aaf32cce6fa354c43a1290, Q892, static T395552. Analyze this circuit directly; public section streams and old sampled width scratch are hints, not correctness certificates. First exact conservative liveness profile is complete; no lower-width candidate yet.

# Claims table

| Claim | Evidence level | Status |
|---|---|---|
| Best circuit has 840 syndrome wires + 52 work wires | official-verify, supplied lead records | Starting reference |
| Current-best section offsets are available | partial-check | `out/profiles/exact128/sections.json`; reverse offsets differ from archived sections |
| Exact conservative zero/liveness pass reaches width52 in all six non-scan sections | partial-check | Full-symbolic affine vectors over opaque nonlinear atoms; `out/profiles/exact128/` |
| Earlier HMR/R by support commutation alone lowers global peak | partial-check | Negative:13,094 nonzero-work erasures can move, but all six peaks remain52 |
| Exact local quadratic recomputation identities exist at sampled peak boundaries | partial-check |20 symbolic snapshots, full-vector identity replay; `out/profiles/quadratic_spills.json`; global schedule not built |
| A lower-width exact replacement exists | estimate | Open |

# Methods

Build exact conservative symbolic liveness, distinguish syntactic operand demand from live data, and identify peak intervals by section. Any borrowed storage must have a circuit-level zero/recomputation proof. Price complete changes at 887 added mean T per removed wire, then verify with the unmodified official verifier (at most two workers).

# Results

Current-best serialization has 58,340,730 KMX lines and 58,286,585 native operations. First operation is KMX line54,146 (native index0). Section offsets are recorded precisely in `out/profiles/exact128/sections.json`.

| Section | Peak operand/live demand | Operations at peak | Peak runs | Longest peak run |
|---|---:|---:|---:|---:|
| extract | 52 / 52 | 155,328 | 99 | 129,177 |
| synthesis | 52 / 52 | 1,343 | 1 | 1,343 |
| convert | 52 / 52 | 2,810,412 | 159 | 371,756 |
| scan | 51 / 51 | 156,975 | 4,025 | 39 |
| unconvert | 52 / 52 | 2,437,274 | 315 | 91,392 |
| unsynthesis | 52 / 52 | 111,766 | 100 | 2,679 |
| unextract | 52 / 52 | 371,418 | 386 | 129,435 |

These are conservative symbolic occupancy bounds, not sampled state zeros. There are no provably zero syndrome wires at the first peak in any section. Events record each proven-zero/unknown transition for all892 wires. Branch handling assumes unknown predicates true locally and only retains exact unchanged expressions at the merge; epoch resets discard identities while preserving constants. Product matches compare full bit vectors (hashes only nominate matches). Existing lead scratch is sampled and does not certify borrowability.

Lead23:44 note reports a baseline correctness gap for valid error weights0–17. Width rewrites will prove exact equivalence to baseline on their local interfaces; those proofs cannot establish whole-decoder correctness where baseline already fails. Repair belongs with lead/Sol-C and should be composed before claiming universal decoder correctness.

2026-11-07 23:53 UTC — Exact support-commutation screen finds36,979 potentially earlier top-level HMR/R instructions, including13,094 with a nonzero work value. Hoisting can remove48,513 peak-52 operations, but5,839,028 remain; every non-scan section still peaks52. Splitting reused classical HMR outputs into fresh outcome bits permits additional moves:13,596 nonzero-work hoists, but5,314,631 peak operations remain and all six maxima stay52. No candidate was emitted.

Exact opaque-product algebra finds affine or direct quadratic recomputation identities at each of20 selected peak starts. The hardest extraction examples need six direct product terms to restore a bit; synthesis and some conversion/unextract starts admit one-term identities. An X-basis erasure of q=f(other wires), with f quadratic, is repaired using classical-conditioned CZ and Z gates at0T; restoration costs the number of direct products. This is a local identity only: a legal interval must avoid every use of the removed q and must restore from available factors at its end. Several conversion starts have many affine relations (0T local removal), but source-factor availability and physical parity-view synthesis must be certified.

2026-11-08 00:01 UTC — Completed backward next-touch audit for all1,060 peak52 runs. Every run has a nonzero work wire untouched through the whole run; `out/profiles/peak_dormant.json`. Full metadata gives55,120 peak/wire rows in `out/profiles/peak_work_liveness.csv` (birth/last write/last nonlinear write, counts, next touch and dormancy). These are exact syntactic lineage facts, paired with the conservative zero-state proof.

Twenty selected peak starts and ends were solved independently. Exact two-boundary spill certificates exist at15/20 intervals, with cheapest restore T in0,1,3,6,12. Three cheap1T spills cover extract's129,177-operation longest peak independently: q888/q890/q891 are untouched for the entire interval. The other14-bit–type extraction peak bursts admit12T dormant restores rather than the6T active-bit restores seen at the start. Five selected intervals lack a direct quadratic dormant certificate, all in conversion. These misses are search-family negatives, not impossibility results. `out/profiles/interval_spill_certificates.json` stores all currently established local options, not a full allocation plan.

2026-11-08 00:23 UTC — Native local MBU/restore checks pass for15 interfaces,15,360 shots across two measurement seeds; `out/profiles/native_spill_check.json`. These supplement the full-vector algebraic certificates; no full-Q schedule is established. Added `PROFILE_METHOD.md` explaining which zero/dormancy assertions are exact and which liveness counts are conservative. Explicit constant/complement product reductions give arrays identical to the initial pass.

Lead00:22 supplied the requested public877Q source package at `out/lead_results/public_877q_narrow/`. Continue with the actual narrowing identity and attempt section-local interface matching. Lead asked that findings/coordination remain in REPORT.md, and LEAD_REQUESTS.md contain actual outstanding requests only (each edit wakes lead).

Coordination detail: q887 is quantum-untouched on KMX6,702,668–52,078,630. Its producer is a twelve-bit zero test near6,583,186. A simple reconstruction as the zero predicate of the parked synthesis word is rejected by34/65,536 uniform-syndrome samples. No cheap exact reconstruction is established.

# Negative results

Prior reports rule out repeating local rank-41 GF12, rank-98 GF24 direct splices, GF8 rank5, alternative classical decoders, and isolated Toffoli deletions. Released lean-v3 is not a byte-matching builder for current best.

2026-11-08 00:07 UTC — Flag-branch exclusive-packing screen found no usable pair at the20 selected starts, even allowing affine parity combinations of dormant syndrome/work bits. The screen proves flag-multiplication identities only from visible exact products with a currently stored flag (or its complement); it does not include deeper field identities or relations forgotten at epoch resets. No conclusion about the whole architecture follows.

Fresh-outcome HMR hoisting remains insufficient after removing the classical-output reuse restriction. No whole-circuit Q change follows from the current local spill certificates.

2026-11-08 00:21 UTC — Rejected q848 constant-zero hypothesis on valid inputs. It is zero at the first convert peak on65,536 uniform arbitrary-syndrome trajectories, but the all-zero valid syndrome gives q848=1 on256/256 independent measurement lanes. Exhaustive64-entry truth tables of native inverse12 scalar KMX12,318,244–12,318,831 identify q848 as zero(q13..q18), retained through12,319,185. Thus deleting it would violate the hard all-valid-input rule. Source factor/inverse are completed by the flag during its long dormant interval, so simply recomputing it from the completed factor would also be incorrect. Artifacts: `flag_screen_data_12477556.npz`, `scalar_flag_truth.json`, `zero_input_first_convert_peak.json`. Lead relayed this to dqi-fix. No zero-branch repair is claimed.

# Resource log

| UTC | Work | Resource/result |
|---|---|---|
| 2026-11-07 23:42–23:44 | Read lead notes, reports, verifier contract, scratch code | Local read only; no baseline changes |
| 2026-11-07 23:44 | Export best KMB to temporary KMX | 5.9s; `/tmp/sol_dqiw/best.kmx` |
| 2026-11-07 23:45 | Exact conservative symbolic liveness | 30.7s incl JIT;128 uint64 words/vector;193,280 zero-state transitions |
| 2026-11-07 23:46 | Per-section histogram/run summary | Seven sections; artifacts in `out/profiles/exact128/` |
| 2026-11-07 23:48–23:50 |20 symbolic snapshots with product definitions |28s, peak1.53GB; temporary arrays under `/tmp/sol_dqiw/spill_snapshots128/` |
| 2026-11-07 23:50 | Early-erasure support screen |3.8s; full native stream; no global width improvement |
| 2026-11-07 23:51–23:53 | Affine/quadratic spill identity solve |20 exact symbolic peak-boundary interfaces; no emitted candidate |
| 2026-11-07 23:54 | Hoists with fresh classical HMR output bits |3.85s; no global width improvement |
| 2026-11-07 23:56 | All-peak backward next-use audit |3.31s;1,060 peak runs |
| 2026-11-07 23:59 | Endpoint snapshots and spill reconstruction formulas |28.2s;1.53GB peak;15/20 selected intervals have certificates |
| 2026-11-08 00:00 | Syntactic metadata for each peak/wire pair |55,120 CSV rows |
| 2026-11-08 00:08–00:12 | Uniform-syndrome flag screens |65,536 shots each, prefix through synthesis / first convert peak;14.6s /17.7s |
| 2026-11-08 00:14 | Exhaustive scalar zero-predicate truth table |64 six-bit inputs,128 repeats, two seeds; predicate identified |
| 2026-11-08 00:17 | Valid all-zero syndrome probe |256/256 q848=1;1.51s |
| 2026-11-08 00:22 | Native local spill primitive checks |15,360 shots,15 interfaces;2.59s |

# Next steps

1. Read the newly delivered public877Q narrowing package and port its consuming/in-place identity to matching current-best interfaces. q887 retirement remains an independent possible target, with no proved cheap reconstruction.
2. Merge short peak bursts before pricing spills: extract99 runs become21 groups at128-op gap, unconvert315 become90, unsynthesis100 become36. Recompute once per group where a dormant target and endpoint formula survive.
3. Full local phase/synthesis checker passes16,384 exhaustive affine-product cases and10,752 phase-expansion random cases; see `out/profiles/spill_gates_check.json`. Preserve the exact algebraic argument in `out/profiles/SPILL_PROOF.md`.
4. Seek a complete profitable schedule, then build Q-reallocated native KMB and run two full official salts. No candidate or verifier request yet.
