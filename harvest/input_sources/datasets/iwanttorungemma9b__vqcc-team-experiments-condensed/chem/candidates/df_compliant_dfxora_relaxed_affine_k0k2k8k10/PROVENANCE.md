# Relaxed-cache affine clean-target ANGLE family

Candidate construction emits 4,246 ANGLE Toffolis per forward pass at 128 qubits per angle. It begins from the exact public-word cap8s_v3 decompositions, reduces loader 0 from 12 to 11 z-cache computes with a relaxed sequence planner, then applies the exhaustive affine wins on loaders 2, 8, and 10. Official verifier PASS at default, robust-a, and robust-b: score 303436616.59319645, T=15154, Q=427, 78,080 shots each. The XOR contract checker passes 8 trials for all 15 loaders at seeds 12345 and 98765 (292,800 samples, zero failures).

The relaxed planner requires a valid monomial factorization when a cache is newly computed, when a cache is erased, and for final cleanup. It allows a retained cache to remain live after its compute-time factors expire. The exact emitter checks all 1,220 valid addresses, arbitrary payload XOR, selection restoration, phase correction, and clean workspace.

The build copies the 4,250-Toffoli parent, emits k0 from `plans/relaxed_plan_k0.json`, and emits k2/k8/k10 from their saved affine plans. Run `./REBUILD.sh`, then rerun the XOR-contract checker and official verifier salts. Verification JSONs are added after those checks. The family is derived from the public Heliosli words; see `affine_transforms.json`, `build_stats.json`, and `research/` for maps, counts, and search bounds.
