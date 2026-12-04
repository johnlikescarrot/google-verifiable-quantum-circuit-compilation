WORK IN PROGRESS: exact convert/scan/unconvert audit; no candidate yet.

# Executive summary

2026-11-08 02:29 UTC — Started Mission Sol-A / dqi-scan. Read `LEAD_NOTES.md` and `out/REPORT_width_1108.md`. Baseline is immutable `bundle/dqi_best_cd71/dqi.kmb.xz`; extract/synthesis belong to Sol-C. All edits and experiments remain under out/ or /tmp. No network or submissions. Reusing the previous exact symbolic/liveness tooling.

# Claims table

| Claim | Evidence level | Status |
|---|---|---|
| Supplied baseline has Q892 and mean T about 394416 | official-verify, user/lead supplied | Reference |
| Scan reads 35 numerator/residue words and 35 words of a monic degree-35 locator; masks are classical | partial-check, source | Mapping to actual native stream underway |
| Scan costs 11 T per unprojected point, with a classical nonzero-mask guard | partial-check, source | 4025 points, static T44275 |
| Conversion is a half-degree Bezout solve followed by a triangular Hankel map | partial-check, source | Actual lineage has later gap-chart/measured-head refinements |
| A cheaper exact complete block exists | estimate | Open |

# Methods

First recover exact native section boundaries, wire maps, and T counts. Price structural changes on that interface. Every emitted splice needs an algebraic certificate on arbitrary interface values and every measurement branch, unchanged external sections, and two full unmodified official verifier salts with at most two workers.

# Results

2026-11-08 02:38 UTC — Exact native cd71 profile is `out/scan/native_profile.json`. Its uncompressed KMB SHA256 is `cd71c4822aa090ad859a826acd0d289e699f631d4c55f6337036cccce90fa671`. Convert is KMX13265358–18957084 (60687T); scan18957085–42511024 (44275T); unconvert42511025–47756103 (62558T). Combined167520T. Hashes and byte offsets are retained for splice checks. Nested arithmetic/gap-route tags match the prior public-section counts.

Recovered the actual 70 coefficient-word wire lists from the first native scan accumulation: `out/scan/word_map.json`, replayed by `out/research/native_word_map.py`. A0=q48..59, B0=q0..11; the coefficient banks use twelve work bits `[860,871,872,867,868,869,870,866,865,842,843,847]` and exclude syndrome bits q12..23. The mapping is an exact syntactic fact, not a sampled value guess.

The source scan implements phase `dot(M_j,C(beta)/(beta*Pscan(beta)))` only where the monic locator B(beta) vanishes. Coefficient scaling through the 4095-point multiplicative cycle is Clifford-only and restores both coefficient banks. The current scan already uses this Chien recurrence, so that suggested alternative alone offers no saving.

Conversion is not a simple basis change: it computes the inverse derivative action through even/odd splitting and guarded half-degree Euclid. The source tree contains multiple generations; the lean-v3 builder is not byte-identical to the baseline, so source-only cost claims will be marked accordingly.

# Negative results

Inherited exclusions: naive direct Forney, trace splitting, Gao, half-GCD/EEA, prior local rank-41 GF12/rank-98 GF24 direct splices, repeated idle-product scans. These will not be rerun unchanged. Existing rare low-weight and CF-pole behavior must be preserved by local equivalence.

2026-11-08 02:38 UTC — Extended Sol-C's exact two-word algebra quotient screen to all 673 consecutive three-GF12-product windows in maximal pure converter runs (including arbitrary disjoint physical source supports). No two-word ring quotient matched. This closes the proposed 126T→99T substitution in this tested window family, not all aggregate arithmetic. `out/scan/ring_window_screen.json` and `out/logs/ring_window_screen.log` preserve results; runtime65.0s.

Bounded exact tensor-flip searches of GF8 scalar action on two, three, or four independent words found no reduction from ranks12,18,24 after656900623,473678364,407312312 flips respectively (55s each, one rank of slack). These are a different family from the prior single-field rank41 search. Seeds and best decompositions are in out/scan/module8*.txt; no lower bound follows.

# Resource log

| UTC | Work | Result |
|---|---|---|
| 2026-11-08 02:27–02:29 | Read lead notes, archived width report, converter and scan source | No baseline modifications; no candidate |
| 2026-11-08 02:29–02:38 | Native export/profile, coefficient map, joint arithmetic screens | Export6.5s; full profile22.6s; 673 windows65s; three55s single-core flip searches; no candidate |

# Next steps

1. Match the native final Hankel map and its actual qubit frame, rather than assuming the archived source is byte-identical. Last opaque-nonlinear-control boundary is currently KMX17729269, leaving a 5313T bilinear tail; this is a boundary hint, not a proved Hankel boundary.
2. Investigate copying small triangular blocks, applying a truncated-product tensor, then measuring copied inputs with a bilinear Clifford phase repair. Scratch availability is essential: a 256-trajectory arbitrary-syndrome scan-entry probe finds only16 zero noncoefficient qubits, and36 nonzero ones (`sampled_clean_scan.json`). Do not infer clean scratch from builder free calls in the nonmatching source. Native future-first-touch unconditional R instructions may be hoisted by exact disjoint-support commutation.
3. A one-word-copy triangular size3 block would cost99T versus126T. Dynamic programming over splits at width34 gives only204T pair saving, below the requested2000T target. Larger blocks need additional scratch, potentially available only with exact temporary-erasure identities. No candidate emitted.
4. Emit and certify a profitable splice, then run two full official salts.

2026-11-08 02:55 UTC — Read primary literature on constant-space polynomial updates. Algorithm4.3.1 in [Grenet2025](https://membres-ljk.imag.fr/Bruno.Grenet/publis/Gre25.pdf) has the same triangular-recursion structure already used by the archived Hankel source; it is not an automatic improvement. The bilinear accumulation frame in [Dumas–Grenet](https://arxiv.org/html/2307.12712v3) likewise matches the existing rank-update method. Considering the scratch/MBU modification above instead.
