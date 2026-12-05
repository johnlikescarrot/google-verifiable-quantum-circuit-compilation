## Mission inv-hi (task invsqrt): Toffoli cuts in the shared lookup and the high-phase stage
Region: lines 261-14,104 (shared lookup: 169 CCX in a 313-entry affine AND/XOR straight-line program, lookup.py/lookup_program.json
in bundle/sol_decomp) and 15,270-20,599 (high-intercept phase stage: 70 CCX + 14 CCZ + 37 CSWAP, 15 arbitrary rotations), plus their
uncompute counterparts if they are local. Ideas: a lower-AND-count straight-line program for the SAME 256-address Boolean outputs
(exact truth tables: truth_14104.json, truth_15270.json, decoder_ccx.json) — this is an exact multiplicative-complexity problem
(SAT/ILP/heuristic AND-count minimization of a multi-output Boolean function with free XORs; keep the output contract consumed later,
or change the contract together with its consumers); recomputing a cheap function at its use instead of keeping and later
uncomputing it; removing the CSWAPs of the high phase stage by an equivalent conditional-phase formulation (a CSWAP whose only purpose
is routing a value to a rotated wire can sometimes be replaced by conditioning the phase); MBU instead of reversible uncompute.
Keep Q = 62 and all 41 rotation features unchanged.
