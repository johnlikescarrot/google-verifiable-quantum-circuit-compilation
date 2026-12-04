Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.

# The searches that found the fusion generator's selected inputs

`build.py` (one level up) needs none of this to regenerate the circuit; the selected rewrites and fitted angles are
already in `lineage/`. These are the discovery programs and their validated outputs:
- `window_search/`: the LLM-assisted local-window rewrite search (16-17 Nov) that found the Stack-3 / Stack-4 rewrites,
  with its task lists, validators, logs and validated results (the raw run archive and the large exact-fact tables are
  omitted for size).
- `evolve_cuts/`: the 43-qubit cut and evolve searches (20 Nov) that found the final cuts (cleanup retirement, growing
  coefficient accumulators), with their full-verifier receipts.
