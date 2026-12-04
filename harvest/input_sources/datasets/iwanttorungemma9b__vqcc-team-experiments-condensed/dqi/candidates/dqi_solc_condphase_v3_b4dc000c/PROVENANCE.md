# Conditional phase v3 provenance

Built 2026-11-09T04:21:44.973458+00:00 from saved cd71 joint_all_v2, SHA256 cd71c4822aa090ad859a826acd0d289e699f631d4c55f6337036cccce90fa671. The authenticated export SHA is a1cd8aa777442287525072ec3f5681885c6d801f19379ce842a1e4c2bc56f03a.

Only14 native normalization cores are replaced. Their first descents, scalar returns, pole tails, all other sections and every byte outside the core intervals remain unchanged. The reference core is the previously proved prefix_fused_v2, whose source package and per-group exact composition certificates are included.

Four phase-component occurrences per group change. Two GF64 classical inverse characters use the supplied mask-normalized six-executed-Toffoli circuit; two zero-character gadgets execute under their own private classical phase mask. Each changed literal normalizes byte-for-byte to its exact all-input/all-private-outcome phase proof. Input masks and all data/scratch are restored. All surrounding core bytes match the proved reference exactly. `tools/check_phase_literals.py` is a stdlib-only literal ANF audit with two rejected semantic faults.

Q remains892. StaticT increases to404889 because63 mutually exclusive classical-mask branches are included; executed meanT falls. Expected additional saving over prefix_fused_v2 is exactly177.625meanT across14 groups, plus its earlier approximately46meanT againstcd71. Free native whole-group rows measure223.3923meanT total saving versuscd71. This is an estimate for the full circuit until official measurement.

Checks:14 exact zero-Kraus comparisons;70 exact nonzero denominator slices with all other inputs/outcomes symbolic;57,344 paired native nonzero whole-group rows and1,792 constructedzero rows,0 value/phase differences. The local replacements preserve inherited decoder failures; no new failure behavior or repair is claimed.

Not CANDIDATE READY until the lead runs two full official salts. No official verifier, bundle source, or prior saved candidate was modified.

Built KMB SHA256 **b4dc000cf59658f0d0fd609980fe310478a05ecb618222bf0bde87fc05154d2f**, 555166462bytes. Full source splice compiled atQ892/staticT404889 in9.58s.
