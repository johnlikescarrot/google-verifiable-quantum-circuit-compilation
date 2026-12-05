## Mission inv-norm (task invsqrt): cheaper normalization and normalization reversal
Region: lines 23-261 (normalization: 19 CCX + 52 CSWAP = 71 Toffoli-like) and 36,313-47,065 (uncompute / normalization reversal:
62 CCX + 9 CCZ + 53 CSWAP = 124, 55 of them conditional) — public kmx numbering; find them in the hoist_v1 kmx.
normalization.py (bundle/sol_decomp) regenerates the forward normalization exactly: leading-zero prefix chain, parity/counter,
exponent-dependent conditional reflection (CSWAP network), packed flags, MBU loops. x has structure: x <= 3,133,452 < 2^22, x21 and
x20 are never both one. Ideas: a cheaper barrel/reflection network using the reachable-domain structure (only exponents that occur,
only bit patterns that occur), sharing the leading-zero chain between forward and reverse, measurement-based uncomputation of the
prefix chain/counter instead of reversible reversal, reversing only what the later stages actually disturbed, merging the reverse
normalization with the last uncompute steps (36,313+) so fewer CSWAPs are needed. Keep Q = 62 and all features unchanged.
