NO CANDIDATE YET: round 1's D1 remains the best raw-T design (roundtrip 257,391.7 T, work 57); the requested `external_normalize_paired` rewrite is built and passes (`decode_combo`, both 260,341.7 T) at 8 fewer work qubits (Q=889), a 0.65% better Q²T score than D1 but 3,246 effective T above the 250,000 line; synthesis (+8,841 T), ordinary-jet (+120 T/use) and internal (+2,876 T) excesses remain structural and the descending gauge pass cannot be dropped.

# Round 2 — reverse-excess report

Round 1's artifacts are preserved untouched in `out/round1/` (STATE, REPORT, ledger, micro-prices,
candidates D1/D2/D3). Round 2 adds `out/tools/` (fragment and strict-prefix ledgers) and `out/analysis/`
(the gauge model and the negative control). Nothing in `bundle/` was modified.

## Baselines reproduced here (`harness`)

| run | forward T | reverse T | excess | roundtrip | work qubits | result |
|---|---|---|---|---|---|---|
| extract, 64 shots, seed 3 | 65,881.0 | 117,422.7 | 51,541.7 | — | 57 | PASS 64/64 |
| both, 64 shots, seed 4 | 98,973.0 | 159,356.2 | 60,383.2 | 258,329.2 | 57 | PASS 64/64 |
| D1 `out/round1/candidates/d1_erase`, both, 64 shots, seed 4 | 98,973.0 | 158,418.7 | 59,445.7 | **257,391.7** | 57 | PASS 64/64 |
| D1 `out/round1/candidates/d1_erase`, both, 256 shots, seed 7 | 98,973.0 | 158,420.4 | 59,447.4 | **257,393.4** | 57 | PASS 256/256 |

D1 reproduced in this workspace after the round-1 folder moved (its relative path needed
`out/bundle -> ../bundle`; no round-1 file was edited). Its saving is 937.5 T, 0.36% — real, far below
the 250,000 line.

## Priority 1 — the excess nobody had examined

All numbers in this section are `harness` (strict-prefix truncation, 16 shots, seeds 7/5) unless labelled.
A truncated circuit shares its whole prefix with the full one, so consecutive truncations differ by the
measured cost of the block; 16-shot noise is about ±44 T, and the block sums reproduce the 64-shot stage
totals to that accuracy.

### 1. Synthesis: +8,841 T, attributed

| block | forward | reverse | excess |
|---|---|---|---|
| setup (`r`, border) | 42 | — | — |
| 33 × `add_tail` | 2,772 | 2,772 | 0 |
| `tail_inplace` | 743 | 959 | **+216** |
| 33-fold absorb/divide loop | 29,535 | 38,204 | **+8,669** |
| final close | — | 0 | — |
| **total** | **33,092** | **41,933** | **+8,841** |

Per fold: forward absorb 895 T, reverse absorb 1,158 T, **+263 T**.

Cause: forward absorb is a 24-bit **multiply** (99 T floor) plus eval/alias work; reverse absorb must
**divide** the head register by `value = eval_implicit(A,Q,c)`, a quantum field element, using the
zero-safe 24-bit division (369-T kernel, or the fused division in `final_decoder/synthesis.py`). 33 × 263
is the whole excess. `tail_inplace` adds 216 T because its reverse also replays a masked multiply.

D1's condition is a *classical-constant* pre-image. There is none in the fold chain: at every fold, including
the innermost (k = 0) fold, `eval_implicit` is an affine form in the quantum `d`/`q` words
(`partial_gauge/synthesis_noflag.eval_implicit`, len(A)==1 branch), never a constant. So the erase identity
does not apply. Retention is priced out: the marginal qubit at the peak costs 887 T, so holding the 24-bit
denominator (21,288 T) or even half of it (10,644 T) costs more than the 8,841 T it would save. The
synthesis excess is structural under the width cap: total forward+reverse cost 74,741 T is the price of one
multiply and one division per fold, and making the reverse a multiply would move the division into the
forward. (Exact-proof for the algebra; the 263 T split is harness.)

The cheapest available division kernel was also measured directly (`out/tools/divprobe.py`, isolated,
identical caller work):

| kernel | T | qubits | verdict |
|---|---|---|---|
| `divide_fused` (in use) | 326 | 79 | current |
| `divide_zero324` (public, zero-safe) | 324 | 98 | +19 qubits = +16,853 T priced, loses |
| `divide_lowwidth369` | 362 | 79 | +36 T per fold, loses |

So the synthesis division is already the cheapest public kernel at this width, and no swap is possible.
The 8,841 T synthesis excess is closed.

### 2. Ordinary chains gi00–07 and the jet asymmetry: why +120 T per jet is structural

Measured per-node costs (external extraction alone, forward order gi0→16 and reverse order gi16→0):

| region | forward | reverse | excess |
|---|---|---|---|
| ordinary gi0–07 (56 jets) | 16,584 | 23,456 | **+6,872** |
| homogeneous gi8–16 (216 chain steps) | 46,278 | 88,104 | **+41,826** |
| external total | 62,862 | 111,527 | **+48,665** |

The ordinary excess is 97.8% jet: 56 uses × 120 T = 6,720 T, plus +19 T per node for the local
`inverse24` (190 forward / 209 reverse) — 6,872 T in total. All 17 local inverses together contribute +323 T.

Jet kernel decomposition (`harness`, isolated fragments, unit prices measured at 16 shots):

| component | forward | reverse |
|---|---|---|
| `cached_inverse24` (PLAN24) | 170 | — |
| `norm_xor_noscratch` (24-bit norm) | — | 42 |
| `start_inverse` + `finish_inverse` (12-bit, via 6-bit) | — | 63 |
| `erase_inverse_cached` (norm/inverse phase closure) | — | 17 |
| 2 × `scale_halves` (two erased 12-bit products) | — | 168 |
| `mul_xor99_zero` (GF(2^24) multiply) | 99 | 99 |
| **total** | **269** | **389** |

Why the reverse is +120 and why it is structural: the forward can use a one-way cached inverse (170 T) and
write the product into fresh scratch (99 T). The reverse cannot mirror that: it must restore the inverse
through the norm/start/finish/erase path (42+63+17 = 122 T) **and** overwrite `v` in place with two erased
12-bit products (168 T) instead of one write into scratch (99 T). The 120 T is exactly
(42+63+17+168) − 170. These are the measured floors of the operations chosen (42 T = one 12-bit multiply,
99 T = one 24-bit multiply); it is not slack. Round 1 already measured the public alternative kernels and
all are worse (`jet_reverse_new` 418 T, `inverse24_reverse_narrow` 224 T, `inverse24_reverse19` 219 T).
The only way to remove the asymmetry is to change the **forward** inverse representation to one whose
inverse map is cheap; that trades forward cost against reverse and was not built (no such public kernel
exists; a rewrite of `forward_canonical` would be needed). (`harness` for all prices.)

### 3. Internal chain: +2,876 T, attributed

| block | reverse T |
|---|---|
| `controlled_inverse` reverse + D init/cswap | 122 |
| 33 reverse `step` + first undo | 2,772 |
| second `normal_form` + corrections | 148 |
| scalar replay up (34 × `scalar_step`) + cswap/cz | 1,398 |
| `phase_inverse34` + cswap + zero_toggle + scalar replay down (34) | 1,443 |
| **internal reverse total** | **5,883** |

Forward internal is 3,019 T (round 1 ledger), so the excess is **+2,864 T** (round-1 value 2,876; within
16-shot noise). The 33 reverse steps are exactly symmetric with forward (2,772 T both). The excess is the
scalar replay up and back down (2,841 T) plus the second `normal_form` (148 T) minus the forward's own
`normal_form`/`controlled_inverse`. D1 already erases **one** replay step (42 T). The other 33 steps per
direction have quantum pre-images, so D1 does not extend; D2 measured that generalisation at FAIL 0/64.

## Priority 2 — can the last descending pass go?

**Measured negative, two ways.**

1. Round 1's D2 (`out/round1/candidates/d2_erase_all`): erase every replay down-step by measuring the
   product and paying a bilinear phase. Result: `harness` FAIL 0/64 — value 64/64, phase 31/64. The identity
   fails wherever the pre-image is quantum.
2. This round's `out/analysis/nodown_stage.py`: delete the whole descending scalar chain and replace it with
   `hmr(D)` + free. `harness` extract seed 3, 64 shots: reverse 116,032.2 T (a 1,390.5 T saving), but
   **FAIL 0/64 — value 64/64, dirty 0/64, phase 13/64**. The pass is not only gauge erasure: it also
   uncomputes the `N` chain, so the value breaks as well. Raw JSON `out/analysis/nodown.json`,
   summary `out/analysis/nodown_summary.json`.

**Exhaustive GF(4) model (`out/analysis/gauge_model.py`).** The scalar chain builds
`D = P(h) = ∏(h_i + k_i)`, a product of L linear forms. The model enumerates all straight-line GF(4)
arithmetic circuits from leaves `{1, h_1..h_L}` with at most m multiplications (reachable polynomials are
the GF(4)-span of products of at most m+1 leaves), evaluates them on all 4^L points, and finds the smallest
m for which P is reachable. Over GF(4) for L = 2,3,4,5,6 it returns exactly **L−1** multiplications.
`L` scalar steps cost 34 × 41 = 1,394 T measured; a 12-bit multiply is 42 T. So the descending pass is
already at the (L−1)-multiply algebraic cost within one multiply: a product-tree erasure could shave at most
~42 T, and would need extra width. **No full-pass-scale gain exists.**

What the model rules out: recomputing the gauge more cheaply than L−1 field multiplications in a
multiplication/linear circuit. What it does **not** rule out: a division by the live D, a different
measurement basis, or an external clean ancilla; the measured controls above show that simply measuring D
out (or measuring each down-step) breaks value and/or phase on every shot, so any such route would have to
avoid the measured sign rather than rely on this model.

## The requested rewrite: `external_normalize_paired` (built, measured)

This round built the deferred-phase rewrite instead of only recommending it. Four public compositions were
wrapped unchanged (`out/candidates/normalize_forward/`) and measured; all pass.

| variant | forward T | reverse T | excess | total qubits (work) | result |
|---|---|---|---|---|---|
| `frozen_chart`, extract 64 | 67,832.1 | 124,383.5 | 56,551.4 | 891 (51) | PASS 64/64; +5,009.7 excess vs baseline |
| `chart_retimed`, extract 64 | 67,832.1 | 121,397.3 | 53,565.2 | 891 (51) | PASS 64/64; +2,023.5 excess |
| `decode_retimed`, extract 64 | 67,618.7 | 120,826.1 | 53,207.5 | 889 (49) | PASS 64/64; worse score than D1 |
| `decode_retimed`, both 64 | 100,707.8 | 163,192.3 | 62,484.5 | 889 (49) | PASS 64/64 |
| **`decode_combo`, extract 256** | **66,802.5** | **118,191.2** | **51,388.7** | **889 (49)** | **PASS 256/256, weighted + uniform** |
| **`decode_combo`, both 256** | **99,875.4** | **160,466.3** | **60,590.9** | **889 (49)** | **PASS 256/256, seeds 3 and 4** |

The winner is `decode_combo`: retained reverse chart (`normalize_early`/`direct_chart`/`full_core_phase`)
plus synthesis retention, with D1's `scalar_erase_second24` already injected by `decode_subs_combined` — so
the comparison stacks D1 rather than competing with it.

Raw T rises by 2,950.0 T over D1 (260,341.7 vs 257,391.7; +902.4 forward, +2,047.6 reverse), but the
stage pair drops from 57 to 49 work qubits (Q = 889 vs 897). At fixed R, Q²T is 0.9935 of D1 and 0.9899 of
the baseline: a **0.65% score improvement over D1, 1.01% over baseline**. Width-priced at 887 T/qubit, the
8 saved qubits are worth 7,096 T, so effective T is **253,245.7** — still 3,245.7 above the 250,000 line.
This is a score proposition, not a raw-T tier. Full argument, caveats and commands: `out/proposition.md`.

## Does anything combine with D1?

D1 is already inside the best rewrite: `decode_subs_combined` injects `scalar_erase_second24`, so
`decode_combo` = D1 erase + retained chart + synthesis retention. Beyond that, no further combine exists:
synthesis fold denominators are quantum at every fold, the jet asymmetry has no erasable step, and the
internal chain's remaining replay steps are quantum-pre-image (D2). The extra gain in `decode_combo` is
width, not T.

## Why no tier is reachable from this direction (measured, not estimated)

The only region large enough for the 8,329 T needed by the 250,000 line is the homogeneous replay (39,528 T
in round 1's ledger). Round 1 measured that its two routes are dead: erase-every-step fails (D2), and
recovering the chart from the forward's classical masks fails 0/48 on a direct probe (D3; values/dirt exact,
phases wrong). Round 2's ordinary/internal/synthesis excesses are each at the measured floor of the
operation they perform and together are smaller than the gap to 250,000 even if all were free.A tier
requires changing the deferred-phase contract of `external_normalize_paired` (pay the reciprocal phases in the
forward while the chart is live). Round 2 built that rewrite: `frozen_chart`, `chart_retimed`,
`decode_retimed` and `decode_combo` all pass. They confirm the contract can be changed, but the best one
(`decode_combo`) only wins on width — raw T still rises, and the Q²T gain leaves 3,246 effective T to the
250,000 line. The rewrite is therefore necessary groundwork, not sufficient by itself.

## Labels and limitations

- Baselines, D1, block ledgers, unit prices, jet decomposition, negative control: `harness` (measured with
  `bundle/tools/reverse_harness.py` or strict-prefix variants in `out/tools/`).
- The L−1 multiplication lower bound: `exact-proof` plus an exhaustive GF(4) check (`out/analysis/gauge_model.py`).
- Width pricing of retention: `paper estimate` at 887 T per marginal qubit, explicitly labelled.
- Nothing here is `official-verify`; no full-decoder integration or Kaggle submission was performed.
- Region split for ordinary/homogeneous differs from round 1 by up to ~1.3k T (round 1: +9,146/+39,528;
  here +6,872/+41,826). The external total matches (48,674 vs 48,665 T); the difference is allocation of
  prefix/local-inverse work, not a disagreement about what is spent.

## Next step

`decode_combo` is the new width-optimized branch (Q²T 0.9935 of D1). Shave 3,246 effective T from its
reverse `full_core_phase`/retained-chart cost, then validate at 8,192 shots and re-measure the full decoder
so the 8-qubit reduction is confirmed at the official peak width.
