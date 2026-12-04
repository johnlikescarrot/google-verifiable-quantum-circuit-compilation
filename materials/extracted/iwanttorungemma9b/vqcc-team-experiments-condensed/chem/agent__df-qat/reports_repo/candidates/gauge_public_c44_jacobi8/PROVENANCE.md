# Provenance: gauge_public_c44_jacobi8

## Construction

- Source: `/home/user/work/bundle/public_best/dfthcsos/submission.npz` (SHA256 `1025cce6767c82dc5804b77e95e5066abfbf783832aa5879ca47b40e7bdfd244`), R8/B143/C44/brot8.
- Applied four pairwise orthogonal-coordinate sweeps to W and H2_I, then four additional sweeps starting from the first verified candidate. Each 2×2 column rotation was applied identically to W[r] and H2_I[r]. This preserves the represented operator and angle_words exactly.
- The total eight-sweep run lowers Lambda2 from 269.24871242947074 to 269.2481746514447. The exact evaluator returns error_1=0.01999999799799299, error_2=0.019999999780221118, Lambda=282.8073678782408, E_gap=3.9148987009975826, lambda_eff=46.89347462535772.
- Rebuilt cap8s loaders are byte-identical to `gauge_public_c44`; they cost 4,250 Toffolis per pass and use 128 qubits.

## Verification

- Official verifier: PASS at salts `dfqat-a`, `dfqat-b`, and `dfqat-c`, 78,080 shots each. Score 303596514.1891507 (T=15162, Q=427).
- XOR contract: all 15 loaders PASS at 8 trials each, seeds 12345 and 98765; zero bad output, phase, selection, or workspace shots.
- Improvement against the team bar 303596804.8559: 290.6667493 score units.

## Files

The directory contains the submission, all 15 `.kmb` loaders, emitter stats/plans, structured verifier and XOR-contract JSON, raw XOR text logs, and `SHA256SUMS`.
