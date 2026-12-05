# ROUND32 compiler data

- data/selected.npz: measured W/H2_I fit at Atakan Aldemir fixed U/angle words/tree/precision (Apache-2.0).
- data/baseline_plans/plan_0..14.json: independently generated own ROUND30 feature bases, exact tail re-solve and pure residual derived from Atakan NPZ. These are our compiler data; no recovered public circuit plan is used.
- data/choices.json: our searched nullspace masks and seeds, derived from the permitted NPZ. Empty if no reduction passed.
- source/: credited SomeJoint split-ANF plan model, scheduler, streamed emitter and validation helpers; our GF(2) feature synthesis and linear matroid parity implementation.
- input_manifest.json: SHA256 pins for every compiler data/source input. payload_hashes.json pins all16 generated payloads.

No circuit binary is read as a build input. Public circuit/plan study files are absent from this package. Build audit rejects public/study reads.
