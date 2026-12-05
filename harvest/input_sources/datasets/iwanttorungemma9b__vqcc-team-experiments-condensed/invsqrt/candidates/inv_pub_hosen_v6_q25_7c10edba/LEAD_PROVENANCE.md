# invsqrt: public Hosen42 v6 (sha256 7c10edbac5835e441fe8f40782bd7dbc7b36834718c3a4e3509607a9d2a454d3)
Harvested 2026-11-08 07:22 UTC from Kaggle notebook hosen42/vqcc-our-submission (run 05:35 UTC), used unchanged.
Structure (lead KMX diff vs 13b5bf7a): exactly the edit Hosen42 describes: wire q25 is zero after HMR q25 b0 (kmx line 34801) and
is only written (2 CCX + 9 CX) until its single read CCX q25 q49 q16 (line 35174); its value there is
1^q14^q15^q28^q40^q48^q48&(q28^q40), so the 11 writes are deleted and the value is recomputed just before the read with 1 CCX
(CX q28 q40; CCX q48 q40 q25; CX q28 q40; CX q14/q15/q28/q40/q48 q25; X q25). Mean Toffoli 1245.118 -> 1244.118.
Parent 13b5bf7a credits (Hosen42 carry erasure, kirilltym port, ozertuu, atakanaldemir, Syed V11, maoxin123, mrmeows ->
busyaprime -> yoyobar lineage) are copied from candidates/inv_pub_hosen_carry_erasure_domainaware_13b5bf7a. New edit: Hosen42.
Lead official verification (unmodified verifier, WS, full domain, batch 2044):
- lead-7c-a PASS 95,430.991 | lead-7c-b PASS 95,430.941 (1 shot/x)
- lead-7c-200m (200,540,928 shots, 142 s on 12 workers) PASS 95,430.974; mean Toffoli 1244.118, Q62, 41 rotations,
  worst err/tol 0.99932 (unchanged)
Exactness over ALL HMR outcomes: sampled by the verifier (200M shots); not separately certified.
