# Stage N (compliant), built 2026-11-08 11:5x UTC. SUBMITTED 2026-11-08 12:21 UTC as Kaggle ref 58127384 (user "Go submit"). Kaggle 25.06315.
Local honest GM 25.06316 (local result, not a Kaggle score); stage M Kaggle 25.05756 (= local 25.05757).
submission.zip sha256 348eed9438f243dd09d03c1ed5bf0d6e00af4f38781bec717ceee26eae3f1f93, 18 files + dfthcsos/ dir entry, same member
names and order as stage M, zip round trip sha-identical.
- invsqrt 1c5b1ee2 (maoxin123: 7c10edba + Toffoli blocks moved under PUSH_CONDITION on measured bit b308): lead-1c-a 95,368.947 |
  lead-1c-b 95,368.854 | lead-1c-200m (200,540,928 shots) PASS 95,368.925 (Q62, mean Tof 1243.118, 41 rot, worst err/tol 0.99932);
  exact BDD certificate over all x and all 874 HMR outcomes: 0 basis / 0 rotation / 0 dirty (lead2/certs/inv_1c5b1ee2).
  Candidate: candidates/inv_pub_maoxin_1c5b1ee2.
- dfthcsos: the same 15 compliant loaders (byte-identical to stage M; xor_contract all_ok) + npz fd4d4d00 (maoxin123 refit):
  official PASS 303,421,133.307 (lambda_eff 46.89112671). Candidate: candidates/df_compliant_dfxora_relaxed_npzfd4d4d00.
- dqi cd71c482: hardlink of stage M's dqi.kmb (byte-identical; 0 errors at Kaggle's seed in stage M).
Changes vs stage M: invsqrt -0.065 %, DF -0.0015 % (npz 29418b6c -> fd4d4d00). Expected Kaggle gain vs M: +0.022 % GM (~+0.0056).
