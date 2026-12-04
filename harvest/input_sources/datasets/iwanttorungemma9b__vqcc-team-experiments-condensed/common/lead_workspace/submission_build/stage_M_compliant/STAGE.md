# Stage M (compliant), built 2026-11-08 07:29 UTC. SUBMITTED 2026-11-08 08:35 UTC as Kaggle ref 58121119 (user "go"). Kaggle 25.05756.
Local honest GM 25.05757 (local result, not a Kaggle score); stage L 25.05215 local (never submitted); stage K 24.96355 Kaggle.
submission.zip sha256 a58f0ab64077ab14b478232c7c6654b4435069e813236b7e7ae82bc516f61a74, 18 files + dfthcsos/ dir entry, same member names and order as stage L, zip round trip sha-identical.
- invsqrt 7c10edba (Hosen42 v6 = 13b5bf7a with the q25 one-CCX recompute): lead-7c-a 95,430.991 | lead-7c-b 95,430.941 |
  lead-7c-200m (200,540,928 shots) PASS 95,430.974 (Q62, mean Tof 1244.118, 41 rot, worst err/tol 0.99932); exact BDD certificate
  over all 3,133,452 x and every HMR outcome (invq-I certify_inv_v11_exact.py --full): 0 basis errors, 0 rotation mismatches,
  0 dirty resets (lead2/certs/inv_7c10edba). Candidate: candidates/inv_pub_hosen_v6_q25_7c10edba.
- dqi cd71c482 and dfthcsos (relaxed compliant loaders + npz 29418b6c; xor_contract all_ok) byte-identical to stage L.
Changes vs stage K (last submitted): DQI e8b71738 -> cd71c482 (-0.22 % DQI) and invsqrt 13b5bf7a -> 7c10edba (-0.065 %).
Expected Kaggle gain vs K: about +0.09 % GM (DQI Kaggle-seed errors can move it either way).
