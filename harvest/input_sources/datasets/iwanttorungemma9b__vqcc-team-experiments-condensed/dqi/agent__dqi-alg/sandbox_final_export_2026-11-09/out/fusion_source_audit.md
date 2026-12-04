# Source trace for conversion/synthesis fusion

Inspected the bundled `qcc-dqi-nonempty-projective-lean-source-v3` source under:

`bundle/dqi_kernel/bundle/public_source/lean_v3_source/parent/parent/parent/parent/packet/blocks/dqi/carry-q26-892/source/playbook/kit/decoder/`

Scope caveat: this is the full bundled released decoder source. The archived report notes that this lineage is not byte-identical to the hidden public-best KMB, although the selected `final_decoder` entry is the source path previously identified for the public decoder. Thus the trace identifies the intended adjacent stage and its algorithmic contract, not every gate in the public-best artifact.

## Exact boundary

In `final_decoder/decode.py`, the decoder does:

1. `A,B,undo = synthesize(...)` (line 266)
2. forward `convert_safe(A,B)` (267)
3. `scan(A,B,E,...)` (268)
4. reverse `convert_safe(A,B,True,phase_token=ct)` (269)
5. `undo()` under the `unsynthesis` section (270)
6. reverse extraction (271)

The baseline `decode.py` is consistent: after scan, it reverse-converts A,B, frees the converter scratch, and calls `unsynthesize(b,yh)` before unextracting (lines 71–77).

## Contracts

- `exp/scan/scan.py` documents that A is already residue-converted; at each root it phases from `A(beta)/(beta*P(beta))`; it restores both A and B coefficient banks.
- `exp/convert_short_hankel/kernel.py:65–92` states reverse input is completed C, applies reverse Hankel/Bezout steps, then returns the A bank. The task contract is `C·B' ≡ A (mod B)` with B restored.
- `final_decoder/decode.py:191–203` closes over synthesis fold history. `undo()` reclaims the border and reverses every saved absorb/absorb_even, then the tail and head transforms. The reverse absorb routines operate on the synthesized coefficient state and their saved history; they do not declare C as an accepted alternate input.
- The inverse absorb implementations in `final_decoder/synthesis.py` call `eval_implicit` on the polynomial bank (lines 140–156) and `full_quotient` (line 151). This is more than a fixed set of root evaluations: a replacement must supply the correct quotient-ring remainder data used by those fold updates.
- The first inverse absorb is the odd `i=1` fold: synthesis appends folds in order 33→1 and `undo()` replays 1→33. Its reverse implementation also calls `low_product` on the lower A coefficients. Later even folds invoke `full_quotient`, which consumes `A[1:]` as coefficient operands. Thus the consumer repeatedly uses polynomial coefficient banks across a fold, rather than accepting each output coefficient once and discarding it.

## Fusion requirement

The adjacent successor is **synthesis undo / unsynthesis**, not extraction. To bypass reverse conversion, a new undo path must take the scanned C bank, B, and synthesis history and produce the same restored syndrome/head state as the current `unconvert → undo` composition. It must incorporate the quotient-ring multiplication by B' somewhere in its reverse-fold schedule, and close the measurement phase token created by forward conversion. Simply skipping `unconvert` does not meet the input contract.

This is an interface/correctness result from source inspection and the exact conversion identity. It does not prove a lower bound against an integrated algorithm. The maximum direct section budget available to remove is 62,558 T; the cost and peak storage of a fused inverse are unknown.

## Fixed-point probe

For `C·B' = Q·B + A`, a generic point `c` satisfies `A(c)=C(c)B'(c)+Q(c)B(c)` in characteristic two. The quotient term vanishes at roots of B, but synthesis folds evaluate at their own fixed nodes, which are not promised roots of B. `fusion_point_eval_probe.py` confirmed this distinction on 1,024 points each for `(d,w)=(5,6),(10,8),(18,10),(35,12)`: the corrected identity always held, while the uncorrected equality at nonroot points held only 17/955, 2/993, 1/1007, and 0/1,015 times. The nine naive matches at `(35,12)` were exactly the tested roots of B. This closes only the naive evaluation substitution.

The next design must therefore rewrite the inverse odd/even absorb arithmetic to consume quotient-corrected remainder information, or give those absorbs a compact quotient/remainder representation. A one-pass coefficient stream is insufficient because the fold operations reuse broad A coefficient slices. It cannot rely on the root-only identity at generic fixed fold nodes.

`fusion_consumer_ledger.py` records the released source recurrence and loop bounds. It finds 33 reverse folds (i=1..33), 610 low-product/full-quotient rank-update rows before zero pruning, and 13,362 A-coefficient vector slots referenced. This is not a Toffoli count, a physical-live-range proof, or a full public-KMB trace; it is a source-shape warning against a single-use streaming design.
