# Completing a future full-core equivalence proof

The zero-private-mask checker provides a comparison route for a new full
normalizer. It does not itself establish that a new core handles nonzeroU.

For a fixed node, use the same physical quantum interface, proven clean
inputs and24 exposed classical output bit IDs. Require the new circuit's
other classical writes to be caller-invisible or to fresh IDs beyond the
authenticated caller maximum101417.

1. Prove the new core's nonzeroU value/phase contract for every nonzeroU,
   every other quantum input and every measurement outcome. This is the
   contract in `interfaces.json`: its phase depends on the incoming gauge
   and24 exposed outcomes, and is independent of every private outcome.
   Prove all newR operations act onzero and every dirty quantum input is
   restored. The existing original-core certificates supply the old side.
2. Run `compare_zero_kraus.py` on that exact new literal core. It proves
   all zero-slice quantum values and constructs an explicit invertible
   affine private-outcome change, fixing the24 exposed outcomes. The
   checker retains the constant input monomial: it compares complete
   branch phases, rather than discarding branch-global signs onU=0.
3. Keep this single affine private-outcome map for allU. Its coefficients
   are fixed by the two literal circuits and never depend on quantum
   inputs. At every nonzeroU, both programs' phases are independent of
   private masks, so the same private relabeling leaves the established
   nonzero formula unchanged. The exposed masks stay fixed.

Every instruction guard/scope must be classical and native-valid. The
classical state equations depend only on initial classical values and
fresh source-event outcomes; changing the quantum valueU does not change
these formal equations. In particular, exposed bits identified as single
fresh HMR outcomes are the same source-event variables on both charts.

Pad the smaller set of private outcomes with uniform private dummy labels
and refine inactive conditionalHMR branches as in
`ZERO_REFERENCE_KRAUS_LEMMA.md`. Both completed instruments now have the
same branch amplitude2^(-N/2). The same affine outcome map gives identical
computational basis maps and identical full phases at U=0 and at every
nonzeroU. Thus each completed Kraus matrix agrees on every basis column,
including the U coordinate. Linearity proves the full instrument equality
also for superpositions involving bothzero andnonzeroU and for entangled
outside states. Forgetting private refinement labels yields the required
quantum/exposed-classical interface equality.

A new full candidate still needs the exact source splice, unchanged caller
interfaces and retained pole swaps, width/T accounting, two official full
salts and all required provenance. Neither the partial nonzero slices nor
the zero reference by itself is sufficient.
