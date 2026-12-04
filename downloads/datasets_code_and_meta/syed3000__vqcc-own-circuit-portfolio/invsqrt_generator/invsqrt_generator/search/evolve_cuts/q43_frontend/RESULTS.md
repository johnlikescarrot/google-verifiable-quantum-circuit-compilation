# Q43 coefficient and cleanup experiments

The parent circuit for this work is the hand-tuned 34-rotation Q43 release with KMB fingerprint `7a4e3d7b`. Its locally recorded full Rust score is 73,293.64087242473. This directory contains component proofs and negative searches. Full Rust promotion remains with the parent project.

## Even coefficient

The frozen 64-bin coefficient interpolator supplies 13-bit `D(v)`. Of its 4,096 roots, 2,080 have odd coefficients. Every root has an even neighboring value and seed that preserves the fixed-angle accuracy over the legal input interval and the physical top-bit erasure on the full normalized mantissa range. The files `rounding/even_care.json` and `rounding/interpolate_margins.npz` record the choices. The numerical model reconstructs the original phase SHA-256 exactly.

Among nearest neighbors of an odd coefficient with the original seed, only five roots require a seed adjustment even when direction is free. The concentrated difficulty is computing the rounding direction. After admitting seed offsets, 235 roots force the higher coefficient and 256 force the lower one.

A native 64-bin interpolator can select legal coefficients at every root using three fractional guard bits and per-root seed adjustments. Its internal coefficient then spans 15 bits and its final output holds 12. Restricting the selection to a practical minimum phase margin of 18,000,000 units of one turn divided by 2^64 still leaves four tiles uncovered by simple per-tile, one-bit seed predicates. Two guard bits and free per-root seed choices leave two uncovered roots even at bare numerical acceptance.

Across every physically accepted option in `D(v)-4 ... D(v)+4` and native seed offsets in `-2 ... +2`, the best attainable minimum fixed-angle margin is 24,555,868 units, versus the incumbent's 28,660,648. This charges at least 1.06 extra expected-Toffoli equivalents at 34 rotations. Specializing actual forward and inverse arithmetic at D0=0 removes exactly five expected Toffolis before implementation of the refit. The resulting allowance is about 3.94 Toffolis.

## Native cuts with full conditional cleanup simulation

- The scripts in `off/` tested 4,166 literal single-gate or paired deletions against actual target tolerance as well as restoration. Seventeen survived the first 256 trajectories and all failed on another 3,072.
- Suppressing single gates under an existing HMR flag gave three remaining rules at 3,072 trajectories and none at 12,288.
- Flipping the output after each of 804 paid reversible updates measures the trajectories that depend on the original update. Free affine replacements fitted on those trajectories yielded six provisional sites. All failed an independent 4,096 trajectories. The conditioned version rejected its remaining 17 rules at 6,144 trajectories. None of 306 tested paired, inverse-correlated updates admitted a joint affine replacement in the screened family.
- For the original coefficient/seed circuit, root 3,445 limits the fixed-angle minimum margin. Even allowing independent XOR corrections of all three low coefficient bits and all three low seed bits at every root, the unchanged choice is the only way to retain its existing margin.

## The coefficient-load Boolean circuit

The actual forward loader contributes 26 independent nonlinear truth functions of six address bits. Collectively its intercept and slope output requires 20 independent directions beyond the constant and six input bits. Whole-domain checks found 59 additional (intercept, slope) bin records within the original local fitting window. Even if all bins can refit jointly, deleting any one of the original 26 truth functions makes at least one output unrecoverable from a free linear readout. Deleting any pair and adding one arbitrary Boolean function is likewise insufficient within that table family. See `rounding/helper_table.json` and `rounding/rank_exchange.json`.

For the fixed table, a single rank-reducing exchange affects at least five original nonlinear functions. Its smallest support comprises operation indices 2021, 2038, 2151, 2522 and 2806. The fixed outputs span dimension 27 including the inputs and constant. Their enclosing native chart has dimension 33. Exactly 63 candidate hyperplanes in that chart have dimension 32 and contain all the outputs. Exhaustive closure under arbitrary ANDs and free affine functions stalls between dimensions 7 and 15 on every one of those 63 hyperplanes. A 25-AND synthesis therefore requires intermediate functions outside the original chart. The exact closure implementation and per-hyperplane records are in `rounding/close_chart.cpp` and `rounding/closure.log`.

## Verified normalization cuts

The 11-position even-bit shift now works in the polynomial residues modulo \(X^8+1\) and \(X^2+X+1\), plus a highest coefficient. Updating the two residues needs 12 controlled swaps and three controlled additions. One more controlled addition recovers the highest coefficient. The previous forward shift used 17 paid gates. On the Q43 circuit starting at `4baa7e25`, the replacement scored **73,219.739209** in full Rust verification. The unchanged odd lane costs 15 paid gates.

For the inverse, the two lanes share an exponent predicate. The highest input bits obey \(x_{20}\mathbin{\mathrm{XOR}}x_{21}=[k=0]\) throughout the allowed range. Measuring their joint parity in the residue representation allows the phase correction to use only Z/CZ. One controlled addition restores both highest bits from the surviving coordinate and the exponent. The complete inverse costs 32 paid gates, including generation and retirement of the extra exponent selector. The previous inverse costs 34.

| Branch | KMB SHA-256 prefix | Full Rust score | Width | Fine rotations | Shots |
|---|---|---:|---:|---:|---:|
| Q43, forward and joint inverse | `1a7ac49c` | 73,133.703561 | 43 | 34 | 200,540,928 |
| Q42, joint inverse port on `2c830349` | `a436a746` | 73,560.671989 | 42 | 34 | 200,540,928 |

The Q43 forward state comparison and the joint inverse state comparison each cover all 3,133,452 legal integers. The inverse comparison also tests the measurement-phase repayment. Rebuilders, full verification records and native boundary checks are under `normalization/`, in particular `crt_route.py`, `joint_high.py`, `joint_high_early/` and `joint_high_q42_gdebt/`.

## Three-digit inverse square root

The native restoration of the first three root digits has eight unconditional arithmetic Toffolis and one half-rate CCZ, apart from the unchanged exponent helper. Seven arithmetic ANDs suffice to reproduce its output on all 192 upper-byte patterns. The search found seven such straight-line formulas in 93,000 candidate charts. For every formula, the joint arithmetic chart has dimension 16 and quadratic phase restoration stalls at dimension 11. Even arbitrary cubic phase combinations stall at dimensions 12–14. For these seven formulas, no single degree-four or lower correction followed by quadratic restoration completes the circuit. This rejects the proposed savings under those cleanup strategies. See `normalization/inverse3_many.log`, `normalization/erase_closure.py` and `normalization/erasure_bounds.json`.

## Root-11 coefficient transport population

The 64-row fitted table can consume all five low root bits in place. Four signed scratch bits start at −1. In the two exceptional bins the starting word is −r₀. The carry out of each signed slope row is exactly the untouched next residual sign on every one of the 2,048 roots. The external C word has 14 bits, and only the six upper root bits remain alongside it.

| Component | Width | Forward or decode | Inverse or encode | Scope |
|---|---:|---:|---:|---|
| First limb-based loader | 43 | 305.0 | 335.5 | Outer C preparation and retirement |
| Nine-bit low intercept | 43 | 206.0 | 271.5 | Outer C preparation and retirement |
| In-place address truth-chart transport | 42 | 170.0 | 155.5 | Outer C preparation and retirement |
| Joint monomial banks and carry-witness fit, explicit parity | 43 | 147.5 | 146.5 | Outer C preparation and retirement, p=v₀ XOR v₁ retained |
| Inverse-first middle pair | 43 | 150.0 | 350.0 | Four additional independent numerator wires occupied |

Combining the last two pairs costs 794.0 expected coefficient Toffolis at width 43 before other Fusion stages. The outer symbolic proof covers all 2,048 coefficients and every transcript of 97 HMR owners. The middle proof covers all 2,048 reconstructed roots and every transcript of 148 HMR owners at four spectator patterns. The two ports have native KMX and KMB and explicit wire layouts in `root11_loader/q42_c-3_parity/` and `root11_loader/middle_q43/`. They are component measurements. No full Fusion score has been calculated from them.
