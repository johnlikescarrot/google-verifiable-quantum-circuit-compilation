AUDIT PASS

# G15 bit-sliced Kraus proof engine — soundness audit

## Executive summary

I found no unsoundness in the Boolean-ANF arithmetic or the modeled KMX gate transitions. The requested C++ self-test, bounded range, and injected-X control behaved as expected. Selected denominators also passed the independent scalar checker and 384-shot Kickmix simulation, including `U=1`, `U=4096`, generic values, and `U=2^24-1`. The full census was not rerun.

The pass is conditional on the supplied extracted core and interface being the intended boundary. The engine proves the core KMX against the stated contract; it does not derive the extraction boundary, prove the separate final 24 pole-controlled swaps, or cover `U=0`. Current C++/Python/core/config SHA256 values match the census manifest. The bundle currently contains only the manifest and `zero_high.json`, so this audit does not certify completion of all census shards.

## Claims table

| Claim | Evidence level | Result |
|---|---|---|
| XOR, AND, Boolean idempotence, and monomial union implement lane-wise Boolean ANF | Code inspection, 6,400-assignment self-test, 64-value range | Pass |
| Coefficient masks keep 64 denominator cases independent | Code inspection and range run `4096..4160` | Pass |
| Conditional classical gates and pathwise HMR value/phase semantics are modeled correctly | Transition review plus independent Kickmix simulation on random full states/outcomes | Pass for the stated contract |
| All 89 reset sites are checked as no-ops on their active branches | Exact ANF `support(cond * target)==0`, count invariant, selected proofs | Pass |
| GF(2^24) field tables and tower formulas match Kickmix GF(2^12) | Exhaustive comparison of all 16,777,216 base-field products, plus selected inverse identities | Pass |
| Full 16M census is complete | No rerun; worker shard results are absent from this bundle | Not assessed |

## Methods

- Inspected `prove_g15_batched.cpp`, the scalar Python checker, the extracted KMX core, proof config, interface hypothesis, and manifest.
- Compiled the supplied C++ checker and ran `--self-test`, `4096 4160`, and the same range with `fault-control`.
- Ran batched proofs for a zero-high range, zero-low value, generic values, `U=1`, and `U=2^24-1`; ran scalar exact proofs for six selected values.
- Compared the configured GF(2^12) multiplication table against Kickmix for every ordered pair, then tested selected GF(2^24) inverse identities.
- Simulated the extracted KMX core in Kickmix on 384 random full states, with 64 shots each at six selected U values, arbitrary dirty non-work qubits, random classical inputs, and seeded HMR outcomes.
- Injected a contract-relevant CZ removal, CCX-control change, and reset removal in isolated copies under `out/audit_mutations/`; active proof inputs were not changed.

## Results

### ANF and bit slicing

Each polynomial is a sorted list of `(monomial, coefficient-mask)` pairs. Monomial variables occupy sorted 12-bit chunks; multiplication unions chunks and deduplicates repeated variables (`x*x=x`). Multiplication intersects coefficient masks, which is Boolean AND independently in each U lane. Addition XORs masks for equal monomials and drops zero coefficients. `times(p,p)==p` uses the Boolean-ring identity; general products also merge idempotent variables through `join`. The code rejects degree overflow rather than accepting an incomplete polynomial.

Each active lane holds one fixed 24-bit U value. All other quantum inputs, first-read classical values, 24 gauge bits, and 325 measurement outcomes are symbolic variables; their coefficient masks span the active lanes. Thus equality is tested lane-by-lane while retaining the same symbolic-input quantification in each lane. The self-test reported `SELF_TEST_PASS 6400 assignments x64 coefficient lanes`; the requested range proved 64/64 values.

### Conditional gates, outcomes, and resets

Nested `PUSH_CONDITION` scopes and per-op `if bN` guards multiply into one Boolean predicate. X/CX/CCX, SWAP/CSWAP, and classical stores are expanded as Boolean updates under that predicate. Each HMR allocates a fresh unconstrained outcome bit `m`, adds phase `cond*m*old_source`, resets the source only on the active branch, and writes `m` to its classical destination while preserving the old destination value if the condition is false. Diagonal gates add their operand product to the phase ANF. The source has 314 unscoped HMRs and 11 HMRs under a classical condition scope. The simulator cross-check includes random HMR branches: 315 of 325 measured-output rows varied across shots.

Scope limitation: the ANF contains branch values and signs, but not the HMR normalization coefficient `2^{-k/2}` for a path with `k` active measurements. That coefficient is fixed by the KMX operations, not checked by this engine. This is sufficient for the advertised value/phase/dirty-wire contract. It is not, by itself, a proof of equality of full Kraus instruments if a proposed rewrite changes the conditional measurement schedule. Minimal exposure: for `q0=0` and an unobserved `b1`, `PUSH_CONDITION if b0; HMR q0 b1; POP_CONDITION` has the same q-value and phase whether `b0=0` or `b0=1`, while active branches have two outcomes of amplitude `1/sqrt(2)` and inactive branches have no measurement. A value/phase-only comparison cannot certify those weights.

At every R, the engine checks that `cond * target` has empty ANF support before applying the reset update. Empty support is exact here: canonical ANF is zero for every symbolic assignment and every lane. This is the required “acts only on zero” property. The checker also requires exactly 89 R instructions and 325 HMR instructions. Removing the first R was rejected by the operation-count invariant; that reset is itself a certified no-op, so the rejection is structural rather than evidence of a behavioral difference.

### Field map and core contract

The configured base field is GF(2^12) with polynomial modulus `0x1053`, primitive element `2`; config log/exp multiplication matched Kickmix over all 4096² element pairs. The outer representation is `a0 + a1*β`, with `β² + β + 2048 = 0`; `trace(2048)=1`, so this quadratic is irreducible. Product and inverse are:

```text
(a0+a1β)(b0+b1β) = (a0b0 + 2048a1b1) + (a0b1 + a1b0 + a1b1)β
n = u0² + u0u1 + 2048u1²
U⁻¹ = (u0+u1)/n + (u1/n)β, for U != 0
```

The interface/config maps agree, including complemented physical input bits for `U.high`. The H0 offset is `H0(gamma15) = H0.low + (30+β)H0.high`, i.e. low part `H0.low + 30*H0.high` and high part `H0.high`. With `D=U⁻¹`, the checked value contract is `R→0`, `U→D`, `N=R·D`, `L=(B·D)²+H0.high`, and `N0=A·D+H0(gamma15)`; all other quantum wires are preserved except clean work wires 852, 869, and 888, which remain zero. The phase contract is

```text
phase = gauge·D XOR outgoing_low·N0.low XOR outgoing_high·N0.high
```

All 384 simulation shots had zero value and phase errors. The scalar checker reported exact zero phase difference and no value mismatches for U values `1`, `4096`, `4097`, `0x123457`, `0x123000`, and `0xFFFFFF`.

### Fault tests

- Requested injected-X control: rejected with `COUNTEREXAMPLE_POLYNOMIAL`, all 64 lanes flagged.
- Removing `CZ q878 q850 if b99433` at source line 54922906: rejected at U=4096.
- Changing `CCX q863 q854 q852` to `CCX q864 q854 q852` at source line 54910475: rejected at U=4096.
- Removing `R q888` at source line 54910305: rejected by the 89-reset count check.

## Negative results and limitations

- A first attempted CZ removal (`CZ q852 q856 if b99126`) and a first CCX-control change (`q848` to `q849`) were accepted at U=4096. These are ineffective mutation candidates for that tested slice, not counterexamples to the checker; this is why gate mutations must be selected for an actual contract effect. A 41-position CZ scan and 61-position CCX scan found the effective mutations listed above.
- The reset-removal check is a count guard. Since certified R gates are no-ops on the allowed states, removing a reset can preserve behavior; rejection here confirms structural accounting, not that every reset is behaviorally necessary.
- The checker’s trust boundary is the supplied KMX/config/interface. Current core/config/source hashes match the manifest and the config indices match the interface JSON, but the checker does not itself authenticate extraction provenance. A different source slice or wrong intended boundary would require a new audit.
- The exact proof domain is `U != 0`, with q852/q869/q888 clean at core entry. It covers the extracted core through line 54960583; the final 24 pole-controlled swaps are outside this core proof.
- No algebraic or gate-transition unsound assumption was found for the stated branchwise value/phase/dirty-wire contract. Treating that as full Kraus-operator equality would be an unsound extension; conditional HMR weights need separate verification. The interface formula and extraction boundary also remain external hypotheses to this engine.

## Resource log

- C++ compile: 4.9 s; self-test: <0.1 s.
- Requested 64-U proof range: 0.023 s; injected-X failure: 0.031 s.
- Additional bounded batched proofs: <0.05 s each; scalar selected-U proofs: 1.2 s total.
- Exhaustive base-field multiplication-table comparison: 15.2 s.
- 384-shot Kickmix simulation and three isolated mutation tests: <1 s.
- No 16M census run; no active proof output was overwritten.

## Next steps

Sol-C can use the engine for the universal nonzero-U census, subject to checking every worker shard is complete, nonoverlapping, and tied to the manifest hashes. Keep the result labeled as a proof of the extracted core contract; validate the separate trailing pole swaps and extraction provenance before making an end-to-end correctness claim.
