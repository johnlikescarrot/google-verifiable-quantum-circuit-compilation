# invsqrt: Sol-B v11_hosen_carry_cache_v1 + atakanaldemir domain-aware CSWAP removal (sha256 3d28bec65de39391dd01da773b02fd13816219ccc32adeec05927d17918b97c2)
Lead stack, 2026-11-07 21:53 UTC (WS).
1. Parent: Sol-B (team, codespace) v11_hosen_carry_cache_v1, KMB 971b3973 (files in solb_parent_971b3973/): public Syed V11 + Hosen42
   95621d7e, 541 unconditional HMRs retimed across target-only X/CX/CCX writes (outcome-conditioned NEG/Z/CZ corrections), plus six
   retained-carry measurement-phase caches, each certified on all 3,133,452 inputs x all independent HMR outcomes (-1.75 mean Toffoli).
   Sol-B exact basis + 41-feature audit over 875 outcomes: no errors, no dirty resets. Sol-B official: 95,910.944 / 95,911.641.
   Lead official salt lead-sb-a: PASS 95,911.287.
2. Lead applied atakanaldemir's domain compiler (their rewrite() unchanged, wrapper domain_compile.py): exactly one change,
   KMX line 26825 `CSWAP q23 q6 q28` removed (identity on every reachable state, the same gate as in bbfa9675). Static 1416 -> 1415.
Lead official verification of this exact file (unmodified verifier, full domain, batch 1022):
- lead-sd-a PASS 95,849.352 | lead-sd-b PASS 95,849.734 (1 shot/x)
- lead-sd-200m (64 shots/x, 200,540,928 shots) PASS 95,849.475; mean Toffoli 1250.868, Q62, 41 rotations, worst err/tol 0.99932 (x=161).
Exactness: Sol-B's all-outcome certificates of the parent + a sound domain removal. Sol-B asked to rerun its exact audit on this file.
Credits: Sol-B (team) retiming + caches; atakanaldemir (domain compiler); Syed Asad Ali V11 + Hosen42 and the public lineage
(credits files copied).
