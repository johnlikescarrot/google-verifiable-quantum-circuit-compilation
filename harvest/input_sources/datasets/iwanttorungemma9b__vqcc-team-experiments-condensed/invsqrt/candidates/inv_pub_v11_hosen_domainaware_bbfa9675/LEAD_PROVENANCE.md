# invsqrt: public atakanaldemir "domain-aware inverse" (sha256 bbfa9675880e91fd43e5280a50f8ba0eeb4e0473fc98ba6284673407c927cd68)
Harvested 2026-11-07 21:30 UTC from Kaggle notebook atakanaldemir/qcc-early-measurement-and-domain-aware-inverse (run 20:43 UTC),
file domain_aware_inverse_release_v2/verified/invsqrt.kmb, used unchanged.
Construction (read in their rebuild_and_verify.py, copied here): parent = Syed V11 + Hosen42 95621d7e. A per-input value tracker
keeps, for every wire, a (can-be-0, can-be-1) bitmask over all 3,133,452 inputs; HMR outcomes are "unknown"; PUSH/POP_CONDITION
frames merge both branches. It drops CCX/CCZ/CSWAP controls that are redundant on all reachable states. This is a sound
over-approximation (it ignores correlations), so a removal it reports is exact. Exactly one change: KMX line 25929
`CSWAP q23 q6 q28` removed (q6 = q28 whenever reachable). Toffoli-like 1422 -> 1421 static; mean 1253.618 -> 1252.617.
Lineage and credits: atakanaldemir (domain compiler), on Syed Asad Ali V11 + Hosen42 (see the 95621d7e candidate's credits files,
copied here: MAOXIN_V3 / YOYO_V36 / OZER_V23 credits, APACHE-2.0, YOYO_V36_LICENSE_SCOPE).
Lead official verification (unmodified verifier, WS local, full domain 1 shot/x, batch 1022):
- salt lead-bb-a: PASS 95,958.417 (mean Tof 1252.6256, Q62, 41 rotations, worst err/tol 0.99932 at x=161)
- salt lead-bb-b: PASS 95,957.808
- their own 200,540,928-shot run: PASS 95,957.894
Exactness: inherited from invq-I's exact all-input x all-HMR certificate of 95621d7e, since the removed gate is the identity on every
reachable state; invq-I was asked (21:32) for an independent exact certificate of bbfa9675 itself.
- salt lead-bb-200m, 64 shots/x = 200,540,928 shots (WS, 21:44 UTC): PASS 95,958.023 (mean Tof 1252.6192). This is the best_costs value.
