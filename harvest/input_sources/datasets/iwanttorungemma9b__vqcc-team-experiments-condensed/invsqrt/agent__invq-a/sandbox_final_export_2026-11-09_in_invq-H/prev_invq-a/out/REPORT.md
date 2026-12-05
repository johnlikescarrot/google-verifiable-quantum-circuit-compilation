# invq-a: narrow Horner datapath

| Mantissa rows | Degree | F | Exact worst `|err|/tol` | QROM roundtrip Toffoli-like (parity-specific) | Horner compute + reverse estimate | Rotations / T/4 | Other Toffoli estimate | Q lower bound | C estimate | Q×C estimate | Paper decision |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 32 | 4 | 26 | 0.90330 | 360 | 2,448 | 47 / 333.8 | 242 | 54 | 3,383.8 | 182,724 | Kill |
| 64 | 3 | 26 | 0.86626 | 576 | 1,800 | 46 / 325.3 | 242 | 56 | 2,943.3 | 164,822 | Kill |
| 128 | 3 | 26 | 0.68811 | 1,116 | 1,428 | 45 / 311.3 | 242 | 57 | 3,097.3 | 176,546 | Kill |
| **128** | **2** | **26** | **0.66670** | **837** | **1,260** | **45 / 311.1** | **242** | **57** | **2,650.1** | **151,057** | **Best priced cell; kill** |
| 256 | 2 | 26 | 0.65292 | 1,653 | 1,053 | 44 / 304.0 | 242 | 58 | 3,252.0 | 188,617 | Kill |
| **512** | **2** | **26** | **0.63696** | **3,234** | **864** | **43 / 296.5** | **242** | **59** | **4,636.5** | **273,552** | Best numeric fit; kill on price |

**Priced paper design first — no design in the requested grid clears the paper gate under measured lookup costs.** The best numerical cell is 512 rows, degree 2, F=26, but the concrete kickmix lookup macro changes its estimate from the earlier, invalid C≈1,436.5 to C≈4,636.5 (lookup-stage Q≥59; estimated score ≈273,552). The most favorable priced cell after extending offset search is 128 rows, degree 2 at a lookup-stage Q≥57, C≈2,650.1 (estimated score ≈151,057). A hypothetical shared-parity table lowers the best grid score only to ≈125,727 before pricing the parity-controlled phase and still fails the 96,585 baseline. These are paper prices, not circuit results.

The table counts a parity-specific QROM table for each coefficient, with output words held in a reusable word register. QROM costs are direct `CircuitBuilder.init_lookup` + `del_lookup` operation counts on the actual coefficient tables. The latter was measured only when the table output is unchanged; deleting a coefficient after it has been consumed by Horner arithmetic has not been proved. Horner cost uses the seed-paper anchor 1.5 Toffoli-like operations per partial-product pair per traversal, doubled for compute/phase/uncompute. The positive non-Horner allowance is 242: 71 measured forward-normalization Toffolis, 71 estimated for its inverse, and 100 estimated for exponent phase routing. `Q` is only a lower bound from the lookup macro peak: 22 input wires + one coefficient word + an address-width clean workspace (`log2(2N)` qubits); the address itself overlaps the input. Other live arithmetic and phase wires can only increase it.


The parity-specific table uses `2N` addresses (row plus exponent parity). If a parity-independent coefficient table is used and the `1/sqrt(2)` factor is instead applied in the phase stream, the optimistic pre-scale figures are: 32 rows Q≥53/C≈3,208.8/estimated score≈170,065; 64 rows Q≥55/C≈2,655.3/estimated score≈146,039; 128 rows degree 3 Q≥56/C≈2,557.3/estimated score≈143,209; 128 rows degree 2 Q≥56/C≈2,245.1/estimated score≈125,727; 256 rows Q≥57/C≈2,436.0/estimated score≈138,853; 512 rows Q≥58/C≈3,055.5/estimated score≈177,217. This is not a modeled implementation: it uses the parity-specific numerical margins and rotation budgets before the extra controlled-angle work. Even that optimistic price misses baseline. A single lookup returning all coefficient words would save table traversals but needs at least 22 + sum(coefficient widths) + address/workspace bits (over 80 qubits at the promising cells), so it does not meet the qubit target.

### Register inventory at the paper gate

For the best-priced 128-row quadratic, the normalized input is 22 wires: seven row bits, the exponent-parity bit, and fourteen local-coordinate bits logically occupy this register. The recovered normalizer's isolated module has a measured 48-qubit peak (22 data + its temporary wires). A parity-specific 256-entry coefficient lookup has an 8-bit address already within those 22 inputs, a 27-bit shared word target, and eight clean QROM workspace wires: the isolated macro peak is exactly 43 qubits, or 57 after overlapping its address with the 22 input wires. This lookup-stage peak alone exceeds 52.

The intended high-to-low evaluation then needs the fourteen local-coordinate bits, an accumulator up to nineteen bits, a narrow coefficient target (up to nineteen bits for c1/c2), reusable partial-product carry/work, and a final 27-bit c0 phase lookup after Horner has been reversed. The coefficient target cannot be deleted with the measured `del_lookup` macro after being changed by the accumulator update. Until that measurement/phase-repair operation is specified, the full-stage overlap and hence an exact end-to-end peak cannot honestly be stated. I therefore price only an exact isolated lookup-stage peak and treat the full circuit Q as unresolved and no smaller than that peak; there is no basis for claiming the earlier Q52 inventory.

## Executive summary

Mission: reduce invsqrt cost from the lead's 96,585.8 at Q62. The exact numeric Horner family passes on all 3,133,452 inputs in several cells, including a new 128-row degree-2 fit after radius-6 coefficient offsets, but measured QROM macro costs and their own workspace invalidate the earlier sub-85,770 estimate. No candidate has been built or officially verified. The current narrow-Horner design is a **negative paper result** unless a substantially cheaper coefficient generator replaces standard QROM and a coefficient-consumption MBU is proved.

## Claims table

| Claim | Evidence level | Evidence |
|---|---|---|
| 512-row, degree-2, F=26 arithmetic with searched per-row/per-parity coefficient offsets passes the official numerical phase budget on all 3,133,452 inputs; worst ratio 0.63696, minimum margin 266,755,079 units | partial-check | `out/invq-a/coeff_offsets_512_d2_f26_r2.json`, from `explore_horner.py` using official integer target/tolerance arithmetic |
| 128-row, degree-2, F=26 with radius-6 per-row/per-parity coefficient offsets passes the full official x domain; worst ratio 0.66670 and margin 253,939,683 units | partial-check | `coeff_offsets_128_d2_f26_r6.json` |
| Every displayed numerical pass cell covers the full official x domain | partial-check | Full-domain vectorized integer model; artifacts listed below |
| The standard kickmix lookup/unlookup macro counts in `lookup_macro_costs.json` are correct for the coefficient tables | partial-check | Reproducible `CircuitBuilder` operation counts; target unchanged between init and del |
| A macro lookup peak needs more than 52 qubits before Horner liveness at all displayed row counts | partial-check (for this macro) | `peak_qubits_with_address_and_target` plus 22-input address overlap; a custom dirty-ancilla implementation could change this |
| The evaluated coefficient can be erased with the measured `del_lookup` cost after it has affected the accumulator | none | Not tested or proved |
| The new circuit cleans for every input and every measurement outcome | none | No candidate |
| Candidate passes the official verifier | none | No candidate |

## Methods

The numeric model computes Taylor coefficients at 90-digit Decimal precision, rounds each word to F fractional bits, uses integer products and the specified local-coordinate truncation, applies parity/exponent scaling, then compares against the verifier's integer-`isqrt` target and tolerance for every valid x. Small per-row/per-parity integer coefficient offsets are searched, and the selected tables are rechecked over the full domain. This is a phase-function model, not a gate proof.

The arithmetic price follows the seed paper's measured in-place cubic Horner block: 1,071 Toffolis for three 17-by-14-bit products, i.e. about 1.5 Toffoli-like gates per partial-product pair for a forward traversal. The paper uncomputes after phasing; the estimate therefore prices a second traversal. For a degree-d cell, the pair count used here is `local_bits * sum(width(c_j), j=1..d)`. `normalization.py` from the recovered public builder measures 71 Toffoli-like gates forward. Inverse normalization is conservatively priced at the same count; the exponent router remains an explicit 100-Toffoli estimate.

`measure_lookup_macros.py` instantiates `init_lookup` followed by `del_lookup` for each actual coefficient table, padding narrow coefficients to the shared word width. It records instruction statistics and peak qubits. The measured lookup costs include the actual parity dimension: 2N table addresses. A standard macro pass is `N-2` Toffoli-like gates for the lookup plus the measured table-specific `del_lookup` repair (the latter is only valid when the target still equals its table value). Re-running the script regenerates `lookup_macro_costs.json` and the concise pricing script `price_horner_grid.py` regenerates `priced_grid.json`.

## Results

- Read `/home/user/work/bundle/BRIEFING.md` fully and the current 474-line `/home/user/work/bundle/LEAD_NOTES.md`, including the 13:30 invsqrt pivot and the 14:15 note that Sol-A’s Q56 full-product phase stream costs 286,460 at 354 rotations.
- Screened all 20 combinations of rows 32..512 and degrees 1..4 at F=27 over the full domain. Passing cells are (32,4), (64,3), (128,3), (256,2), (512,2); every degree-1 cell fails, as do the lower-degree cells at smaller row counts. The machine-readable sweep is `out/invq-a/grid_f27.json`.
- At F=26, c0 offsets in [-2,2] give passing models for the five minimum-degree cells. Independent per-row/per-parity offsets for all coefficients improve the numerical models at 128, 256, and 512 rows; a further radius-6 search also makes the 128-row quadratic pass (ratio 0.66670, margin 253,939,683), while the 512-row quadratic reaches ratio 0.63696 and margin 266,755,079 units at x=3,080,097. Files: `coeff_offsets_128_d3_f26.npy/json`, `coeff_offsets_128_d2_f26_r6.npy/json`, `coeff_offsets_256_d2_f26.npy/json`, `coeff_offsets_512_d2_f26_r2.npy/json`.
- Centered Taylor expansion gives the same quantized coefficient words at F=25/26. It did not improve the model.
- F=25 512-row quadratics remain over tolerance after full per-row coefficient-offset searches through radius 4 and all four floor/nearest combinations for the two product truncations. Best observed ratio is 1.14521. The F=25 128-row quadratic also fails after radius-6 coefficient offsets and both strongest multiply-rounding schedules (best ratio 1.27931); the F=25 256-row quadratic fails after radius-3 offsets (1.34688). These are negative results for the searched families, not impossibility proofs.
- Measured lookup table roundtrips are 72, 144, 279, 551, and 1,078 Toffoli-like operations per coefficient for parity-specific 64, 128, 256, 512, and 1,024-entry tables respectively. `del_lookup` alone costs 10, 18, 25, 41, and 56 respectively, about the intended square-root scale; the initialization remains linear at N−2. For the actual passing cells, the aggregate QROM totals are in the priced table. The 512-row, two-parity case therefore spends 3,234 Toffoli-like gates on three coefficient accesses alone.
- A Walsh-phase screen of unrounded c0 row functions shows that the top-magnitude Walsh terms need essentially the full row basis to reach one coefficient LSB of worst error (128 modes for 128 rows; 384 of 512 modes for 512 rows still leave 1.09 LSB). Direct phase replacement therefore loses to the removed word rotations and adds exponent controls; the screen is in `c0_walsh_screen.json`.
- A natural-order vs Gray-order `unary_iteration` probe gave identical full-table Toffoli counts at 32, 128, and 512 rows (N−2 CCX in each case); the counts are in `unary_order_costs.json`, so reordering rows alone does not compress the lookup.
- The earlier 74,698 estimate used 32 Toffolis per access and omitted the measured `init_lookup` cost. It is withdrawn. The macro-based price puts the best cell at about 151k using the lookup-stage Q minimum and before adding extra Horner liveness; the parity-shared pre-scale estimate is still above 125k.

## Negative results

- A degree-1 fit is far outside tolerance at every searched row count through 512; worst ratios range from 23.96 (512 rows) to 6,081 (32 rows) at F=27.
- F=25 for the 512-row degree-2 table does not pass after the searched coefficient offsets/truncation choices (best ratio 1.14521). The lower-degree 128-row quadratic fails at F=25 after radius-6 full coefficient-offset searches and two best rounding schedules (best ratio 1.27931); the 256-row quadratic fails at F=25 after radius-3 full coefficient-offset search (1.34688).
- Standard `init_lookup` costs `N-2` Toffoli-like gates in the measured power-of-two `N`-address cases and requires address-width clean workspace. The seed-paper square-root tradeoff would need many more workspace qubits than the ≤52 target when the coefficient word and input are live; the default macro's measured lookup-stage peak alone is Q≥54–59.
- The old paper price (Q52/C≈1,436.5) is invalid: it substituted sqrt(rows) for the measured lookup computation, assumed a 27-bit word window with in-place truncated multiply-add, and used unverified phase-routing costs. Even a parity-shared variant that removes half the table traversals fails before charging parity-controlled rotations.
- `del_lookup` has only been costed for an unmodified function value. Its use to erase a coefficient after Horner consumes it is an open correctness and cost obligation; the measured aggregate prices are optimistic about this point.

## Resource log

- Exact numerical sweeps and offset searches ran locally; no external services or credentials were used.
- Built-in kickmix macro probe: `out/invq-a/measure_lookup_macros.py`, run locally with `/home/user/work/.venv/bin/python`; output `lookup_macro_costs.json`. Unary traversal-order probe: `measure_unary_order.py` → `unary_order_costs.json`. No official verifier run because there is no circuit candidate. The isolated normalizer and lookup macro counts are the only gate-level resource checks; there is no end-to-end liveness trace.
- Local normalization macro inspection: 48-qubit module, 71 Toffoli-like operations forward (`normalization.py`); no candidate test was run.
- `LEAD_NOTES.md` is 474 lines; its 14:20 UTC update was read along with the previously read body. No Modal or GPU jobs were used.

## Next steps

1. Close this architecture unless a low-workspace coefficient generator is found: standard QROM does not meet either Q≤52 or the score gate.
2. If the lead wants a buildable continuation, first supply a concrete coefficient-read + consumed-target MBU macro, with exact qubit liveness and all-outcome phase repair; then reprice before generating a full circuit.
3. The saved exact numerical model, offset tables, lookup macro probe, and Walsh screen remain reusable for testing any cheaper coefficient generator.
