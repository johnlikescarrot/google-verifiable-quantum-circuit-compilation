# invsqrt: public maoxin123 (sha256 1c5b1ee282904faf4c1a09d2a440577de1866c47462ff7df9714768f9ed2a56a)
Harvested 2026-11-08 ~11:25-11:36 UTC from Kaggle notebook maoxin123/lb-25-14-public-frontier-refit-chem-weights
(submission.zip, /mnt/storage/vqcc_scratch/harvests/harvest_1108_1136), used unchanged. Notebook's own claim: PASS 95,368.949, Q62.
Structure (lead KMX diff vs parent 7c10edba): 262 changed lines around kmx 29,155-29,370 (wires q28/q40/q50): +92/-38 CX,
+29/-9 CZ, +24/-8 HMR, +12/-8 CCX, 10 new PUSH_CONDITION/POP_CONDITION blocks (classically controlled Clifford fixups on
measured bits) -> mean Toffoli 1244.118 -> 1243.118 (-1.0), max 1409, Q62, 41 rotations, worst err/tol 0.99932 unchanged.
Parent credits copied from candidates/inv_pub_hosen_v6_q25_7c10edba (Hosen42, kirilltym, ozertuu, atakanaldemir, Syed V11,
maoxin123, mrmeows -> busyaprime -> yoyobar). New edit: maoxin123.
Lead official verification (unmodified verifier, WS, full domain, batch 2044):
- lead-1c-a PASS 95,368.947 | lead-1c-b PASS 95,368.854 (1 shot/x, 3,133,452 shots)
- lead-1c-200m (200,540,928 shots) PASS 95,368.925
Exact BDD certificate (invq-I certify_inv_v11_exact.py --full, lead2/certs/inv_1c5b1ee2; copy exact_cert_full.json): all 3,133,452 x,
all 874 HMR outcomes: basis_errors 0, rotation_mismatches 0, dirty_resets 0. Clifford phases are covered only by verifier sampling.
Gain vs 7c10edba: -62.05 (-0.065 % invsqrt).
