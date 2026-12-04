# Seven-dimensional multi-boundary phase skip

This is the strongest variant of the same phase-family rewrite. Do not stack it with `phase_c_kernel` or `phase_c_deferred`; choose one variant.

Source c17971af: mrmeows/team selenium → busyaprime → yoyobar and Syed Asad Ali, with the full public lineage in `CANDIDATE.json`. This implementation extends Malachi W. Moody/Syed's reachable-domain phase reductions and yoyobar's classical mask selection. New scripts and proofs were independently written.

The original KMX27565–28001 family restores every basis wire and applies phase q18*q21*L. Its 19 classical coefficients are uniform and independent (rank19). The exact prefix DAG proves the relevant entry values independent of all measurement outcomes; a full-domain pass shows q18*q21 is active exactly on x4..15. `body_proof.json` proves the original ladder for every classical mask and every quantum data assignment.

Seven independent phase patterns on these twelve inputs are available as free Z/CZ sums: two at original KMX46888 and five at KMX46942. The five latter identities are proved on x1..15 after proving their root supports history-free and zero elsewhere. The two earlier identities are proved by exact DAG specialization/SAT on x1..63 and dyadic classes6..20. For the last legal dyadic class, factor the two sums as

```
Q0 = q15 * (1 XOR q5 XOR q7)
Q1 = (q16 XOR q18) XOR q6*q15
     XOR q9*(q14 XOR q17 XOR q18)
     XOR q13*(q14 XOR q16 XOR q17 XOR q60).
```

The four coefficients are globally history-free; full-domain truth tables show all vanish for x>=2^20. Thus these phases vanish there for every outcome, regardless of the other data-wire values. All 158 partition checks pass. The late identities, original-family proof and full 524288-mask projection together prove the complete edit for all x and every measurement outcome.

A rank5 classical selector tests whether the requested pattern lies in the seven-dimensional free subspace. Selected masks skip the original CCZ ladder; their projected Z/CZ sums are applied at the two later boundaries. Other masks keep the original body. Both versions preserve every basis value and measurement probability, and the phase is equal on each history. No qubits, rotations or T gates are added.

16384 masks are selected, of which16383 previously cost one CCZ. Exact expected saving: **16383/524288 = 0.0312480926513671875 Toffolis/shot**. Expected cost saving:1.937381744384765625; expected portfolio gain approximately+0.00016478. Official measured differences are recorded separately and include the binary-dependent measurement draw.

Recipe touches the original phase family, adds free phase gates before original lines46888 and46942, and uses new classical bits b65000..b65013. It matches the original body and both later anchors. Any stack that changes the quantum functions at these three boundaries requires rerunning the domain/history proof; angle-only edits preserve them. Other exact local rewrites that preserve all basis values at these boundaries can be stacked. Use `--bitbase` for namespace conflicts, then verify the new combined binary.

Reproduce from the agent directory with `build_phase_kernel.py`, `prove_phase_body.py`, `late_phase_quotient.py`, `prove_deferred_basis.py`, `prove_multisite_extra.py` (bounded partition attempt), `prove_multisite_support.py` (completes the last partition), `audit_exact_engine.py`, and `build_multisite_candidate.py`. `apply.py` regenerates the circuit using only `site.json` and Kickmix. Proof files include exact truth-table hashes and all-outcome partition results.
