# Provenance: gauge_affine_screen_best

## Construction

- Factorization source: `/home/user/work/bundle/public_best/dfthcsos/submission.npz`, R8/B143/C44/brot8.
- Gauge source: `/home/user/work/out/candidates/gauge_public_c44_jacobi8/`; each pairwise orthogonal column rotation was applied identically to W and H2_I, preserving the represented operator and all angle words.
- Loader source: compliant cap8s loaders from the gauge candidate, with affine low-address coordinate conjugates applied to k2, k8, and k10. The address transformation is `z_old = M z_new XOR offset`, implemented reversibly before each loader and undone afterward.
  - k2: columns `[2,4,8,9]`, offset `8`.
  - k8: columns `[1,2,4,8]` (identity), offset `1`.
  - k10: columns `[1,3,4,8]`, offset `1`.
- The full affine screen enumerated all 322,560 maps for each loader. The exact sequence-aware planner was run on identity plus the top two proxy-ranked maps. These three maps each reduce the emitted loader by one Toffoli/pass; all 15 emitted loaders use at most 128 qubits.
- Emitter: `/home/user/work/out/qat/affine_z_emit.py`; exact address self-check compares all emitted address deltas against the original word-derived delta table.

## Verification

- Official verifier: PASS at salts `dfqat-a`, `dfqat-b`, `dfqat-c`, 78,080 shots each. Score `303476373.1071605`; T=15,156, Q=427, lambda_eff=46.89347462535772.
- XOR contract: all 15 loaders PASS at 8 trials each for seeds 12345 and 98765; zero bad output, phase, selection, or workspace shots.
- Loader Toffolis per pass: 4,247 (8,494 total across 2 passes in the XOR contract run).

## Files

This directory contains the submission, 15 `.kmb` loaders, emitter/planner data, three official verifier JSONs, two XOR-contract JSONs and logs, and `SHA256SUMS`.

## Extended Jacobi refinement

This variant begins from the exact synchronized `gauge_affine_screen_best` archive and applies a further 4-sweep seed-3 pass, 4-sweep seed-4 pass, 12-sweep seed-5 pass, 20-sweep seed-6 pass, and 100-sweep seed-7 pass using the same pairwise orthogonal Jacobi procedure and 41-point angular grid. Seed 7 converged pairwise by sweep 42; sweeps 42 through 100 accepted no rotations. These right-orthogonal rotations preserve the represented factorization and leave `angle_words` unchanged, so the same 15 compliant affine loaders are reused.

The exact evaluator reports Lambda `282.80736371978145`, `lambda_eff=46.89347427818901`, errors `0.019999997997995712` and `0.019999999780221114`, `T=15,156`, and `Q=427`, for score estimate `303476370.86041934`. The local unmodified official verifier passed `default`, `robust-a`, and `robust-b` at 78,080 shots each. The arbitrary-payload XOR contract passed all 15 loaders at 8 trials for seeds 12345 and 98765. Logs and summary are in `verify_local_*.json`, `xor_local_seed*.log`, and `verification_local_summary.json`.
