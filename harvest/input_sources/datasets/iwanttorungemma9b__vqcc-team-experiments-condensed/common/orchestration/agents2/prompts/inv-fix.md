## Mission inv-fix (task invsqrt): cut the MEAN Toffoli count through the conditional (classically controlled) gates
There are ~271 static Toffoli-like gates inside PUSH_CONDITION/POP_CONDITION blocks (195 in outer arithmetic, 55 in the uncompute /
normalization reversal, 14 in high phase, 7 in inner uncompute), e.g. ~100 CCZ phase fix-ups of measurement-based uncomputation.
They count by execution frequency (mean 1277.47 vs static 1471 on hoist_v1). Your region is EVERY conditional gate in the circuit.
Ideas (your judgement wins; price each exactly first):
1. Merge fix-ups: two conditional phase fix-ups with the same (or algebraically related) phase polynomial f conditioned on different
   classical bits m1, m2 apply (-1)^{(m1 XOR m2) f}: compute m1 XOR m2 into one classical bit (BIT_INVERT under PUSH_CONDITION) and
   apply one CCZ instead of two -> saves 0.5 mean per merge. Generalize: collect all pending phase fix-ups as a phase polynomial over
   (classical bits x quantum monomials), defer them past Cliffords, cancel/merge identical monomials, re-synthesize.
2. Re-express a cubic (CCZ) fix-up as quadratic (CZ) when one control is classically known or recomputable in that branch, or when
   the measured value can be chosen (by a Clifford change of what is measured) so the fix-up phase has lower degree.
3. Branch reshaping: conditional work that executes with probability p counts p; move work from frequent to rare branches, or
   condition on rarer events, while staying exact for every outcome.
4. Anything else exact that lowers the mean Toffoli count of conditional blocks.
Measure the per-block execution frequency first (instrument a full-domain run), and build an exact certificate for every rewrite.
