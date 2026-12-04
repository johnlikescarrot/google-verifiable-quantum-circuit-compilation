# Stage E (compliant), built 2026-11-07 18:32 UTC. NOT SUBMITTED; the user decides any Kaggle submission.
Local honest GM 24.98538 (local results, not a Kaggle score).
- invsqrt.kmb sha 95621d7e... (public Syed V11 + Hosen42, unchanged; credits in candidates/inv_pub_v11_hosen_95621d7e). Lead official:
  200,540,928 shots PASS 96,019.961; 2 full-domain salts 96,019.782 / 96,019.733.
- dqi.kmb sha 36da4d7c... (pm-dqi Syed 2c94a1d5 + our 34 disjoint exact hunks). Lead official 102,400 shots, 0 errors:
  374,670,308,372 / 374,670,322,599.
- dfthcsos/ = df-pipe dfthcsos_cap8s_affine_k2k8_v1 (compliant cap8s emitter, affine z on loaders 2 and 8). Official salt
  lead-stageE PASS 303,516,638.006; xor_contract PASS (seed 6262 x8, and earlier 4747 x8, df-pipe 12345/98765), loader Toffoli
  8,496.
- Zip round trip: all 18 files sha-identical to MANIFEST.sha256.
Known caveat: invsqrt exactness over ALL HMR outcomes is sampled (200M shots), not yet certified by an exact all-outcome check
(Sol-B and invq-I are running it).
