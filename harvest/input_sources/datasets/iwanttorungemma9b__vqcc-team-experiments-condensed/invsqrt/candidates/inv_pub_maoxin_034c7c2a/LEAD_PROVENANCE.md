invsqrt 034c7c2a (lead harvest 2026-11-09 10:27 UTC, WS). Public file, byte-identical in two public sources:
- maoxin123 notebook lb-25-1498-combined-invsqrt-refit-chem (version 1, Apache-2.0 code; each circuit keeps its authors' terms):
  13b5bf7a + Hosen42's v6 q25 CCX merge + maoxin's conditional-uncompute edits (made with ChatGPT's help, as credited there).
- heliosli dataset qcc-circuits-live (file invsqrt.kmb, sha256 034c7c2a54d51e13aff6e62ec4c14997d3968b6c11122146c57290b1a1b8c7e2).
Lineage credits: ozertuu (13b5bf7a, v15), atakanaldemir, kirilltym, Syed Asad Ali, Hosen42, maoxin123. See HELIOSLI_CREDITS.md.
Lead checks (unmodified official verifier ws_bundle/verifiers/invsqrt, 1 shot/x, batch 4):
  lead-034c-a PASS 95,345.715 | lead-034c-b PASS 95,345.443 (Toffoli 1242.74, 41 rotations, Q62, worst err/tol 0.99932).
  Exact BDD certificate (certify_inv_v11_exact.py --full, all 3,133,452 x and all 874 HMR outcomes): 0 basis errors,
  0 rotation mismatches, 0 dirty resets (exact_cert_full.json). KMX conversion reproduces 1c5b1ee2's certified KMX hash e7eb4386.
Versus 1c5b1ee2 (95,368.925 at 200M shots): -23.4 (-0.0245 %).
