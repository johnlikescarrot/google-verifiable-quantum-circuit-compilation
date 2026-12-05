# invsqrt: public Syed V11 + Hosen42 measure-first rewrite (sha256 95621d7ee3e13d91d27b2ee8627cd96d861a2ce696a0fa3afee2e1e01465316d)
Harvested 2026-11-07 18:15 UTC from Kaggle notebook maoxin123/lb-25-09-syed-circuits-refit-chem-weights (run 14:11 UTC; byte-identical
in kirilltym/quantum-circuits-pi-gauge-weight-refinement). The file is used unchanged.
Lineage and credits: see MAOXIN_V3_CREDITS.md, YOYO_V36_CREDITS.md, OZER_V23_CREDITS.md, YOYO_V36_LICENSE_SCOPE.md and APACHE-2.0.txt.
Syed Asad Ali (V11 inverse decode refinements), Hosen42 (write-only-run measurement rewrite), maoxin123 and kirilltym (packaging), on the
mrmeows -> busyaprime -> yoyobar lineage.
Lead official verification (unmodified verifier, Modal vqcc-agent-runner size l):
- salt lead-mx-a, full domain 1 shot/x: PASS 96,019.782
- salt lead-mx-b, full domain 1 shot/x: PASS 96,019.733
- salt lead-mx-200m, 64 shots/x = 200,540,928 shots: PASS 96,019.961; Q62, mean Toffoli 1253.618, 41 rotations, eps 2.434e-13,
  worst err/tol 0.99932 (x=161).
Exactness over ALL HMR outcomes is NOT yet certified (only sampled). Sol-B was asked to run its exact all-outcome certificate.
UPDATE 19:15 UTC: invq-I exact symbolic certification PASS (exact_cert_full_invqI.json): basis restored for all 3,133,452
inputs across all 869 independent HMR outcomes; all 41 rotation feature guards match the decompiled integer model on every
input/outcome; no dirty reset. The all-outcome exactness caveat is resolved.
