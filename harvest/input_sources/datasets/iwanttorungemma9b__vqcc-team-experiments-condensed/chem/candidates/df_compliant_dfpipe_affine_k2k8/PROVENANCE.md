# Provenance: dfthcsos_cap8s_affine_k2k8_v1

- Source submission: `out/candidates/dfthcsos_z_affine_k2k8_v1/submission.npz`; the angle words are unchanged.
- Every loader was re-emitted with the lead's target-free, sequence-aware cap8s emitter. Loaders 2 and 8 retain the previously verified affine z maps and their exact 13-cache phase plans; all other loaders use the lead's saved phase plans where available, with the exact sequence planner for the remaining loaders.
- The emitter's full-grid GF(2) simulation checks each loader on all 1,220 valid addresses, both measurement branches, and clean workspace. Per-loader operations are in `build_stats.json`.
- Submission NPZ SHA-256: `c8a18f28481f1654ea1d5725232f80a1aca6a95b1673a48a70c3662d845610d9`.
- - XOR contract: PASS, 8 trials each at seeds 12345 and 98765, all 15 loaders.
- Official verifier: PASS at default, robust-a, and robust-b salts.
- Official score: 303516638.0058087111; lambda_eff=46.893508286611; T=15158, Q=427; ANGLE Toffolis/pass=4248.
- Verifier submission SHA-256: `5dab1dff27241c2cba242fae683275179844b5b62ec44d8fa870fa7a139a3c62`.
