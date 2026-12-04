Lead merge 2026-11-07 23:46 UTC (WS): df-xor-a relaxed_affine_k0k2k8k10_v1 loaders (15 angle_k_*.kmb, unchanged,
4,246 Tof/pass) + submission.npz from public Kaggle notebook isabe11am00re/qcc-v66s33w-submission (run 23:18 UTC, npz sha 29418b6c).
That npz has angle_words, U, tree_edges, brot, H1_I, Hsym_lower byte-equal to ours; only W, H2_I, offset_W differ (a refit by
isabe11am00re). Its own loaders are the public non-compliant ones (xor_contract fails 14/15) and are NOT used.
Lambda 282.78961289, lambda_eff 46.89198913 (was 46.89347428); error_1 19.99999977 / error_2 19.99999978 mHa; E_gap 3.91489816.
Lead checks on these exact 16 files: official verifier salt lead-dfi-1 PASS 303,426,713.777 (T 15,154, Q 427, 78,080 shots) and
xor_contract (arbitrary payload) seed 7373 x 8 trials all_ok (8,492 Tof over 2 passes).
Credits: isabe11am00re (weight refit); public Syed Asad Ali (8,143,44) table on Lera/marculera DF-THC, Ozer progressive rounding,
Heliosli refit idea; compliant loaders by our team (df-xor-a relaxed planner, df-shape affine z conjugates).
