# Provenance

Experimental component; it passes correctness checks but does not improve the full task score.

- Base is public Syed V11 + Hosen42, SHA-256 `95621d7ee3e13d91d27b2ee8627cd96d861a2ce696a0fa3afee2e1e01465316d`; source credit is recorded in `bundle/LEAD_NOTES.md`.
- Decompiled source SHA-256: `8c72c9fa63e1df911ecf1266ed40909ec8167cca14dc500385c0af5a132ecf36`.
- Generator: `build_candidate.py`; relation formulas: `RELATIONS.json`; exact identity evidence: `RELATION_CHECKS.json`.
- Candidate KMB SHA-256: `0335d0d587e0bac84f5f60af3605a871e0e8a07d3cdd8601d389a22295252152`. Added cost is +45 CCX, no extra arbitrary rotations. Replacement interval peak is 59 (body peak 59); unmodified decode leaves full Q62.
- The full-domain basis proof covers 872 independent HMR outcomes, with no final errors or dirty resets. The official verifier passes two salts, with scores 98809.533675 and 98810.149391 at Q62. Both scores are worse than the current base cost 96,019.96.
