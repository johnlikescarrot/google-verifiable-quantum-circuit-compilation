# Provenance: `public_clean_cap8s_v3_zcoord_k2_k8_k10`

This is the fully verified `public_clean_cap8s_v3_zcoord_k2_k8` family with loader10 replaced by its affine low-address coordinate conjugate. Loader2 uses columns `[2,4,8,9]`, offset 8; loader8 uses identity columns, offset 1; loader10 uses columns `[1,3,4,8]`, offset 1. Each transformed decomposition evaluates the original delta at `z_old=M z_new XOR offset`, and the circuit applies the inverse affine map to q0..q3 before the loader then restores the address afterward. Only X/CNOT address gates are used.

Each transformed loader saves one z-cache compute and one CCX against its incumbent. The family uses 4,247 forward Toffolis/pass, `T_total=15,156`, `Q_total=427`, and `lambda_eff=46.8935195217`. Official verifier score: 303476663.658867955208.

Validation: full-grid exact functional checks pass for loaders2,8,10; arbitrary-payload XOR contract passes on all 15 loaders at 8 trials for seeds 12345 and 98765; official verifier passes at default, robust-a and robust-b, 78,080 shots each.

Affine decompositions, exact plans, compiler copies, and search/price summaries are under `code/`. Base family: `/home/user/work/out/candidates/public_clean_cap8s_v3`.
