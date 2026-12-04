# invsqrt: public ozertuu apex-1 (sha256 13b5bf7a18bce52a19c17e929869b852c0a1bb58d1d49bd7781570cc9ca762c9)
Harvested 2026-11-07 22:37 UTC from Kaggle notebook ozertuu/25-091-sota-multi-task-quantum-frontier-apex-1 (run 22:23 UTC), used unchanged.
Structure (lead KMX diff): = kirilltym/quantum-circuits-pi-gauge-weight-refinement (run 22:10) invsqrt 29505732 + the identity
CSWAP q23 q6 q28 removal (atakanaldemir domain compiler). 29505732 = Syed V11 + Hosen42 95621d7e + Hosen V4/V5 "carry-erasure"
transformation, 92 hunks transcribed by kirilltym (CARRY_PORT_CREDITS.md). Static Toffoli-like 1422 -> 1404; mean 1253.62 -> 1245.12.
Credits: Hosen42 (carry-erasure method), kirilltym (port), ozertuu (packaging), atakanaldemir (domain compiler), Syed Asad Ali V11,
maoxin123 and the mrmeows -> busyaprime -> yoyobar lineage (credits files copied from the kirilltym package).
Lead official verification (unmodified verifier, WS, full domain, batch 1022):
- lead-oz-a PASS 95,492.730 | lead-oz-b PASS 95,493.034 (1 shot/x)
- lead-oz-200m (200,540,928 shots) PASS 95,492.978; mean Toffoli 1245.118, Q62, 41 rotations, worst err/tol 0.99932 (x=161)
- parent 29505732 (no CSWAP removal): lead-kt-a PASS 95,554.947.
Exactness over ALL HMR outcomes: NOT yet certified (sampled by the verifier only); Sol-B / invq-I asked at 22:41 UTC.
