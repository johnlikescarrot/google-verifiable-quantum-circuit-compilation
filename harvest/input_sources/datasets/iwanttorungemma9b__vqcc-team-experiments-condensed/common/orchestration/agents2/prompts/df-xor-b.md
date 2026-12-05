## Mission df-xor-b (task dfthcsos): co-design the WORDS for cheap compliant loaders
The angle words are free variables within the error gates (error_1, error_2 <= 20 mHa; lambda_eff recomputed). Properties of the
WORDS (not of the payload) that make XOR loaders cheaper are legitimate: e.g. coded/affine bits on 16-address blocks, low-rank delta
tables, soft/dead words (near-zero Givens amplitudes, padding cells), rounding choices, row/edge permutations. Find word tables that
minimize the compliant loader cost x lambda_eff, rebuild the loaders as genuine XOR oracles (no payload assumptions), refit W/H2_I
if words change, and verify (xor_contract + official). Coordinate: df-xor-a builds the compliant compiler; you may use your own
emitter too. Report the trade-off curve (loader Toffolis vs lambda_eff / error budget).
