MODULE READY: /home/user/work/out/candidates/column_stream_outer_v1/invsqrt.kmb outer peak 52 delta Toffoli 0.0

# invsqrt column-streamed outer stage module

## Executive summary
A verified full-circuit replacement anchor for the outer product stage (public KMX lines 23421..31987) has been produced in
`/home/user/work/out/candidates/column_stream_outer_v1/`. It preserves the public entry/exit contract and phases, passes the official
full-domain verifier at two salts, and remains Q=62. This candidate does not change mean Toffoli count; it establishes the exact
interface and numerical column-stream identity required for the future 20-bit V -> signed-carry arithmetic rewrite.

## Claims table

| Claim | Evidence level | Evidence |
|---|---|---|
| Public outer stage reproduces entry/exit live set of 52 qubits and clean qubits | partial-check | `REGISTER_LIVENESS.md`, boundary 23421 and 31987 |
| Column-stream identity reproduces V over all x=1..3,133,452 | partial-check | `bundle/invq_share/invq_d/column_stream_check.json` |
| Low-router outputs use at most a 12-bit rolling V window and specialize to 0 or one V bit per reachable flag | partial-check | `bundle/invq_share/invq_d/column_stream_feature_check.json`, `derive_feature_support.py` |
| Replacement module passes full official verifier, 2 salts | official-verify | candidate `verify_a.json`, `verify_b.json` |
| Q = 62 and mean Toffoli delta = 0.0 for this anchor module | official-verify | verifier JSONs |
| No lower-Toffoli gate netlist yet; base-total CCX savings remain future work | estimate / partial-check | `priced_frontier.json`, PROVENANCE.md |

## Methods
- Regenerated public circuit with `bundle/sol_decomp/builder/build.py`; SHA-256 `c17971af...c8eb775`.
- Extracted outer stage KMX lines 23421..31987 (8567 instructions) into `outer_stage_module.kmx`.
- `generator.py` splices the module back into the regenerated public circuit, byte-identical full circuit.
- Verified Numerical model: `numeric_model.py`, `low_stream_model.py`, and invq-d streaming checks.
- Ran official verifier with `--shots-per-x 1 --batch-size 1022 --max-workers 2` for salts `a` and `b`.

## Results
- Q: 62
- New outer-stage peak: 52 live qubits (anchor; 5-bit signed carry target remains below 20 bits in the numerical design)
- Mean Toffoli count: 1281.467 (unchanged vs public anchor)
- Mean Toffoli delta: 0.0
- Verified shots: 3,133,452 for each salt
- Scores: salt a 97,746.6347, salt b 97,746.5854
- Worst error/tolerance: 0.9993237694 at x=161 for both salts
- Reaction depth: 795

## Negative results
- This anchor does not realize the measure Toffoli savings from the column-stream arithmetic: replacement segment is
  byte-identical to the public segment, because the complete 20-bit V computation, CCX/CSWAP repair, and deferred phase
  frames were retained.
- Direct addend phasing is priced out (215 rotations).
- Common geometric angle scaling and flag-conditioned direct phases are numerically infeasible/overpriced.
- Base-total substitutions require resynthesizing the V computation and associated MBU/uncompute around entry/exit;
  no such gate netlist is claimed verified here.

## Next steps
1. Implement a column-major computation of `V = Y0 + 37504 + 2R - ceil((R>>12)/2) - sum bit_i(d)*decrement_i`
   using the base-total identity and 162 selected product terms, feeding the same live V registers.
2. Reuse the existing low phase stream at lines 25490-25731 unchanged, with a rolling 12-bit V window and one reusable
   product AND, then validate against numeric_model.py and kickmix simulation.
3. Re-run official full-domain verification at 1-2 salts after gate netlist construction.
