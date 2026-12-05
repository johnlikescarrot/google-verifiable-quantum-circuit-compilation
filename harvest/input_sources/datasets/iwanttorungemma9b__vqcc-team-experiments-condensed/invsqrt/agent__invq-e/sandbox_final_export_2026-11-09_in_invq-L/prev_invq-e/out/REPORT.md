# invq-e: digit recurrence at minimal width

No candidate KMB has been built. The paper screen is **estimate**; the fixed-point Newton phase model has an exact all-input inequality check (**partial-check**), but no circuit or official verification.

## Executive summary

The lowest-cost fully modeled numeric stream is a 7-bit table seed followed by two residual-updated Newton corrections. Its exact fixed-point model passes over all 3,133,452 inputs with `|err|/tol < 0.85`. Truncating the shrinking residual products cuts the estimated product work substantially, but its optimistic peak is still 197 Q and its forward-only cost floor gives Q*C about 291,081. A hybrid that assumes 18 high digits arrive for free has a lower 144,894 floor before pricing that seed, but even its free-seed floor misses the target. No branch survives the paper score screen, so I did not build a KMB.

A fresh one-correction sweep tested 240 seed/address/rounding combinations. It found full-domain floating-model passes at address widths 12–14. Two leading rows now pass exact squared-inequality checks on all 3,133,452 inputs: the 12-bit midpoint seed has observed `|err|/tol=0.91733` and a certified `<0.93` bound; the 13-bit relative-minimax seed has observed `0.35377` and a certified `<0.40` bound. Their one-hot table implementation costs at least 4,094/8,190 tree Toffolis and flag qubits, so this does not rescue the architecture. I am pricing output-bit HMR streaming for restoring division, which can remove the 36-bit phase buffer but leaves the arithmetic and reverse passes.

I also priced the published residual recurrence for reciprocal square root, radix 2 and radix 4. It uses a small-digit update rather than a full multiply, but keeps the signed digit prefix, residual, scaled divisor product, and shrinking scale word. With Q30 internal precision its radix-4 schedule uses 194 qubits before phase output and 240 at the 36-position phase stage. Its three word updates per radix-4 digit cost about 3W carry Toffolis before digit selection and controlled-multiple generation, so it also misses. `sqrt` followed by reciprocal and the direct restoring inequality recurrence are wider still. The packaged model and sweeps are under `out/invq_e/`.

## Claims table

| Claim | Evidence level | Result |
|---|---|---|
| Q26 fixed-point Newton output meets tolerance for every x | partial-check | Exact integer inequalities prove `|err|/tol < 0.57` for all 3,133,452 x; float64 scan max is 0.56388858 at x=1,030,213. |
| 36 phase rotations fit the verifier synthesis budget | estimate | Exact ratio bound gives min margin > `43/2,971,244,953,600` turns; using this conservative lower bound prices T/4 at 246.92. |
| Conventional restoring inverse-square-root does not fit Q<=48 | estimate | The literal residual/prefix/product recurrence peaks at 174 Q with separate x and M, or 152 Q when normalized in place while retaining the four-bit exponent. |
| Published radix-4 reciprocal-square-root recurrence is qubit-heavy | estimate | Its Q30 signed-digit history schedule is 194 Q before phase output; a two-word on-the-fly conversion schedule peaks at 240 Q with the 36-bit phase word. |
| Materialized table-seeded Newton misses the score target | estimate | A 7-bit seed, two updates and exact full products peak at 211 Q and require thousands of partial-product Toffolis before adder carries and cleanup. |
| Residual-updated truncated Newton is the lowest fully modeled numeric stream | partial-check / estimate | Its integer model proves `|err|/tol < 0.85`; the optimistic register schedule is Q197 with Q*C floor about 291,081. |
| High-digit seed plus radix-2 correction misses even with a free seed | estimate | The 18-digit seed + eight-correction-digit floor is Q186 and Q*C=144,894 before seed evaluation and cleanup. |
| One-correction high-address Newton tables meet tolerance on every x | partial-check | Exact squared inequalities pass all 3,133,452 x for 12-bit Q20 midpoint (`|err|/tol < 0.93`) and 13-bit Q20 relative-minimax (`<0.40`) seeds with one near-rounded Newton step. |
| One-correction tables are ruled out by their direct one-hot implementation | estimate | The 12-bit seed requires at least 4,094 tree Toffolis and 4,094 flag wires; the 13-bit variant needs 8,190 of each. These exceed the score and width envelope before arithmetic. |
| No candidate currently beats 96,585 | partial-check | All priced buildable forms exceed the target under the stated macro estimates; no KMB or official verification exists. |

## Methods

### 1. Paper designs and first-pass prices

The input is `x[22]`, restored at the end. Normalize to `M[22]` in [1,4), plus exponent `s[4]` where `x=M*2^(2s)`, `s=0..10`. Retaining `s` costs four bits; it cannot be represented by one Boolean flag. The output phase is `t(M)*2^-s` for `t=1/sqrt(M)` in [1/2,1). The normalized significand needs 26 bits for 2^-24 relative accuracy; a fixed-point output needs 36 fractional positions because at maximum x, `2^-24/sqrt(x)` is about 3.4e-11 turns.

#### A. Restoring inverse-square-root, radix 2

Use the exact integer residual `R_k = 2^(2k+20) - M_int*P_k^2`, where `M_int/2^20` is the 22-bit normalized mantissa in [1,4) and `P_k` is the k-bit prefix of `t*2^k`. For candidate bit b, `P_(k+1)=2P_k+b` and `R_(k+1)=4R_k-b*M_int*(4P_k+1)`; accept b=1 exactly when the trial residual is nonnegative. The final residual magnitude is O(2^(k+23)), so a signed `R[k+24]` is safe. To update without a full fresh multiply, keep `B_k=M_int*P_k` (`k+22` bits): `B_(k+1)=2B_k+b*M_int`, then form the next residual from `4R_k`, `4B_k`, and `M_int`.

Register list at digit k: input `x[22]`; normalized `M[22]`; exponent `s[4]`; prefix `P[k]`; signed residual `R[k+24]`; product state `B[k+22]`; trial digit `b[1]`; carry/borrow `c[1]`. Peak at k=26 is 22+22+4+26+50+48+1+1 = **174 Q** when x and M are separate. Normalize in place and retain `s[4]` to get **152 Q** for this register schedule. To use 36 fixed-position rotations, retain `Yphase[36]` while the prefix and residual states remain live; that phase stage peaks at **186 Q** (`M[22],s[4],P[26],R[50],B[48],Yphase[36]`). A fresh multiply instead of `B` raises the peak further.

Per digit k, `B` update is a controlled 22-bit add (about 21 CCX with a ripple carry); residual update is a signed add/subtract over k+24 bits (about k+23 CCX). Thus the forward arithmetic price is about `k+44` CCX per digit, summing to 1,495 over digits 1..26, **before** reversible comparison, trial correction, and uncomputation. Estimate only; exact costs depend on using the recovered carry macros. Emit 26 normalized bits and phase them under 11 possible exponent classes (at most 286 non-Clifford rotation features including the leading bit), or convert to 36 fixed-point positions and use 36 rotations. The 26 prefix digits are required by the simple reverse recurrence. HMR can erase the current trial target after its last use with measurement-conditioned phase repair, but does not eliminate the prefix/product state required by later residual updates.

#### B. Published reciprocal-square-root digit recurrence, radix 2/4

Use the recurrence in Takagi, Matsuoka & Takagi (2003), described in the [IEICE paper](https://globals.ieice.org/en_transactions/fundamentals/10.1587/e86-a_1_221/_p) and with an implemented radix-4 data path in the [DTU thesis](https://www2.imm.dtu.dk/pubdb/edoc/imm4665.pdf). Set `d=M/4` in [1/4,1), so `p=1/sqrt(d)=2/sqrt(M)` in [1,2), and the required phase value is `p*2^-(s+1)`. With radix r and signed digit `p_(j+1)`, keep

```text
P[j] = P[0] + sum_i p_i r^-i
w[j] = 1/2 * r^j * (1 - d*P[j]^2)
D[j] = d*P[j]
C[j] = 1/2 * r^-(j+1) * d
p_(j+1) = SEL(r*w[j], D[j])
w[j+1] = r*w[j] - p_(j+1)*D[j] - p_(j+1)^2*C[j]
D[j+1] = D[j] + 2*p_(j+1)*C[j]
C[j+1] = C[j]/r
```

Radix 2 needs 26 digits; radix 4 needs 13 signed digits for 26 output bits, after an initialization step whose seed cost is omitted below. For the radix-4 priced schedule use Q30 fixed-point internals: normalized mantissa `M[22]` plus exponent `s[4]`; conventional output prefix `P[27]` (or signed digit history `G[39]`); `D[32]` (two integer/sign bits plus 30 fractional); `C[28]` (unsigned, less than 1/8); carry-save residual `WS[32], WC[32]`; current signed digit `p[3]`; carry/scratch `[2]`. The digit-history schedule peaks at 22+4+39+32+28+32+32+3+2 = **194 Q**. If using on-the-fly conventional conversion with the two live words `Q[27], QM[27]` instead of `G[39]`, peak is **209 Q**. For 36 fixed-position rotations, the phase stage retains `M,s,Q,QM,D,C,WS,WC,Yphase[36]` and drops the current digit and carry scratch, for a peak of **240 Q**. A binary non-carry-save residual drops 32 wires but raises the Toffoli cost of the multioperand update.

Per radix-4 digit, the residual needs two 32-bit add/subtracts and D needs one 32-bit add: about 96 CCX in the forward direction using the recovered one-CCX-per-carry macros. Controlled generation of `pD` and `p^2C` adds about 92 Toffoli-like gates (two selectors over D and one over C); digit selection adds several more. Estimate **about 190–210 Toffoli-like gates per digit forward**, with a similar order for reversible cleanup. Radix 2 uses about 26 digits, with the same three word updates (about 96 carry Toffolis/digit) but cheaper digit selectors. Output digits can be phased immediately, but the signed digits or `Q/QM` prefix remain live for inverse recurrence. Measuring a digit before reversing does not remove its information; the HMR correction must restore the phase while later reverse steps still need that digit. With exponent-aware signed-digit phasing there are up to 286 rotations; converting to fixed positions uses 36 rotations but adds the output conversion/live width. This recurrence is far above both the Q48 cost envelope and the 96,585 baseline.

#### C. `sqrt` then reciprocal

Normalize M in place and retain `s[4]`. A 26-fraction-bit restoring square root computes `S[27]` from the 22-bit Q20 mantissa using a 54-bit shifted radicand; the final remainder has 28 bits. Its peak is `M[22]+s[4]+S[27]+R_s[28]+carry[1]=82 Q`. For reciprocal division, retain `S[27]`, quotient `Q[27]`, remainder `R_d[28]`, M and s for eventual reversal: `M[22]+s[4]+S[27]+Q[27]+R_d[28]+carry[1]=109 Q`. The phase-output stage retains M, s, S, Q and the division remainder plus `Yphase[36]`, for **144 Q**. There are 27 root digits and 26 quotient digits. The root trial add has active width k at digit k, about k carry Toffolis/digit (378 total); division costs about 27 carry Toffolis/digit (702 total), before trial restore/select logic. A full reverse roughly doubles it. Phase the final quotient, then reverse division followed by square root. MBU can erase per-step carry targets but the root and quotient digits remain necessary to reverse the recurrence.

#### D. Table seed + one or two Newton steps

The full-domain model selects a 7-bit table address over M in [1,4), a minimax seed rounded to 7 fractional bits, and two Q26 Newton updates with nearest rounding of the correction and final multiply. The output is rounded to 26 significand bits, shifted into a 36-position fixed-point phase word, and phased one position at a time. Exact integer inequalities prove `|err|/tol < 0.57` for every x; observed max is 0.56388858, and the exact bound gives min margin > `43/2,971,244,953,600` turns. At 36 rotations this prices T/4 at 246.92 conservatively (245.30 from the measured numerical minimum).

Exact width for a straightforward full-product reversible implementation, with normalization in `M[22]`, separate packed exponent `[4]`, one carry `[1]`, and a clean one-hot table lookup:

| Stage | Live arithmetic registers | Q |
|---|---|---:|
| Table seed | `M[22], s[4], Y0[8], flags[126]` | 160 |
| Newton 1, first product | `M[22], s[4], Y0[8], S0=Y0^2[16], U0=M*S0[38], C0[27], carry[1]` | 116 |
| Newton 1, output product | `M[22], s[4], Y0[8], C0[27], V0=Y0*C0[35], Y1[27], carry[1]` | 124 |
| Newton 2, first product | `M[22], s[4], Y1[27], S1=Y1^2[54], U1=M*S1[76], C1[27], carry[1]` | **211** |
| Newton 2, output product | `M[22], s[4], Y1[27], C1[27], V1=Y1*C1[54], Y2[27], carry[1]` | 162 |
| Fixed-point phase word | `M[22], s[4], Y2[27], Yphase[36]` | 89 |

The exact peak of this priced schedule is **211 Q**. The 126 table flags are the one-hot tree; computing and reversing it is 252 CCX, or the reverse half may be replaced by MBU only with the required phase repair. Full-schoolbook partial-product counts are 64+352+216 for Newton 1 and 729+1188+729 for Newton 2 (3,278 CCX partial products), excluding carry additions and cleanup; this already exceeds the budget by a wide margin. Truncating low multiplier columns can trade accuracy for fewer products, but the exact 3,278 count is the full-product reference price, not an optimized truncated count. After applying the 36 phases, reverse the phase-word shift/copy, reverse Newton 2 using `Y1`, reverse Newton 1, recompute the seed table to erase `Y0`, uncompute the one-hot flags, and undo normalization. A measured output copy can be HMR-erased with a phase repair, but the retained Newton input values still have to be reversed.

The residual update is the Goldschmidt-style alternative priced below: propagate the small relative residual alongside the approximation instead of recomputing `M*y^2` after each step. This saves many product columns because the residual magnitude shrinks, while the extra residual state keeps the peak high. The exact integer model and paper estimate below cover this route directly.

#### D2. Residual-updated, truncated Newton

Use the relative residual `δ=1-M*y^2`, stored at Q26, and update it through `δ'=(3δ^2+δ^3)/4`; update the approximation through `y'=y*(1+δ/2)`. The model rounds each `δ^2`, `δ^3`, `δ'`, and y product to nearest at Q26. The 7-bit minimax table seed is Q7. The exact model in `out/invq_e/model_residual_newton.py` proves strict tolerance and the stronger `|err|/tol < 0.85` for all x. The measured maximum ratio is 0.8417624 at x=1,016,665; the conservative global margin bound `3/594,248,990,720` turns gives T/4=254.57 for 36 rotations.

The residual shrinks from at most 1,214,464 Q26 units to at most 16,583 units, so the later products can be truncated to the output columns. The priced full-product register schedule is:

| Stage | Live arithmetic registers | Q |
|---|---|---:|
| Seed lookup | `M[22], s[4], Y0[8], flags[126]` | 160 |
| Initial residual | `M[22], s[4], Y0[8], Y0^2[16], M*Y0^2[38], δ0[22], carry[1]` | 111 |
| First approximation | `M[22], s[4], Y0[8], F0[27]` (encodes `1+δ0/2`), `V0[35], Y1[27], carry[1]` | 124 |
| Residual correction scratch | `M[22], s[4], Y0[8], F0[27], Y1[27], δ0^2[16], P03=δ0^2*δ0[38], δ0^3[10], carry[1]` | 153 |
| Second approximation | `M[22], s[4], Y0[8], F0[27], Y1[27], F1[27], V1[54], Y2[27], carry[1]` | **197** |
| 36-position phase output | `M[22], s[4], Y0[8], F0[27], Y1[27], F1[27], Y2[27], Yphase[36]` | 178 |

The retained-column partial-product estimate is 971 CCX before adder carries: 416 for the initial `Y0^2` and `M*Y0^2`; 216 for `Y1`; 153 columns at or above the Q26 result position for `δ0^2`; 66 for `δ0^3`; and 120 for the `Y1*δ1` correction. Lower columns can affect the rounding carry, so they need a correction network or additional products; that extra work is omitted and this is an optimistic floor, not a priced exact truncated multiplier. Add 252 CCX for compute/reverse of the 7-bit one-hot seed and T/4=254.57 for phase synthesis. This gives the optimistic C floor 1,477.57 and Q*C=291,081, before lower-column carry corrections, arithmetic carry work, cleanup, sign handling and any extra scratch. Reverse after phase: uncompute `Y2` using `Y1,F1`, reverse the residual correction using `F0`, reverse `Y1` using `Y0,F0`, recover `δ0` from `M,Y0`, then uncompute the table. Residual updates reduce product count but do not reach the 96,585 target.

#### E. Polynomial/table seed + low-digit residual hybrid

Give the hybrid the optimistic assumption that a table/polynomial seed has already supplied 18 exact high digits and the residual recurrence only needs eight more. It still needs the 152-Q in-place A state at the late digits: normalized mantissa and exponent 26, full prefix 26, residual 50, `M*P` state 48, trial digit and carry 2. At phase output, with trial scratch released but `Yphase[36]` added, it peaks at 186 Q. The remaining radix-2 updates cost `sum(k+44, k=19..26)=532` forward CCX before selection, seed evaluation, and reverse; adding the fixed-position phase cost gives C≥779, Q*C≥144k. The seed and cleanup only raise this. A radix-4 residual stage uses fewer digits but its `D/C/w` state is at least 194 Q before phase output. This hybrid is priced out; a different narrow polynomial evaluator is the separate polynomial-streaming assignment.

The known arithmetic macros in `bundle/sol_decomp/builder/arithmetic_program.json` price one ripple carry step at 1 CCX and MBU carry release at 0 CCX; the recurrence prices above use those measured macro costs and add estimates for controlled multiples/selection. Other Toffoli counts are partial-product estimates, not measured candidate costs. The table below gives optimistic forward-only C and Q*C prices. It omits seed/uncompute overhead for the hybrid, multiply carries and product cleanup for Newton, trial selection/restore and reverse cost for the recurrences. Every row is already over the 96,585 baseline.

| Paper design | Q | Optimistic C floor | Optimistic Q*C | Evidence |
|---|---:|---:|---:|---|
| Restoring inverse-square-root radix 2 with phase stage | 186 | 1,742 = 1,495 forward carry CCX + 247 phase | 324,012 | estimate |
| Published inverse-square-root radix 4 with phase word | 240 | 2,717 = 13×190 forward Toffoli-like + 247 phase | 652,080 | estimate |
| `sqrt` then reciprocal with phase stage | 144 | 1,327 = 1,080 forward carry CCX + 247 phase | 191,088 | estimate |
| Residual-updated truncated Newton with phase stage | 197 | 1,477.57 = 971 truncated partial products + 252 QROM + 254.57 phase | 291,081 | partial-check / estimate |
| Table seed + two Q26 Newton steps | 211 | 3,777 = 3,278 partial products + 252 QROM + 247 phase | 796,947 | estimate |
| 18-digit seed + 8 radix-2 correction digits with phase stage | 186 | 779 = 532 correction carry CCX + 247 phase | 144,894 | estimate |

Q48 allows C<=1787 for the team goal, and beating the current 96,585 baseline requires Q*C<96,585. The listed architectures miss even with optimistic forward-only prices. No circuit is generated from these forms.

### 2. Exact numerical model

`out/invq_e/model_iterative.py` evaluates normalized M, table seed lookup, two Newton updates and final output rounding using integer bit operations. It scans the full domain for table addresses 5–12 bits, 1–3 updates, seed fraction precisions 4–28, multiple table rounding schemes, and floor/nearest truncations. The selected setting is address width 7, minimax row seed, seed Q7, two updates at Q26, nearest correction and nearest final product. A 7-bit-address Q25 variant with nearest rounding at the `z`, correction and product stages also passes strict tolerance; its exact `<0.92` bound gives measured max ratio 0.87459 and conservative T/4 259.14. Its phase margin is weaker than Q26, so Q26 remains the priced setting. The Q26 output word is the rounded 26-bit significand shifted to 36 fixed-point phase positions.

`out/invq_e/certify_domain.py` checks all 3,133,452 outputs with integer inequalities. For each x>1 it compares `word^2*x` against exact rational squared limits and proves both strict tolerance and the stronger bound `|err|/tol < 57/100`; x=1 is the exact one-turn phase, represented by zero modulo one turn. The scan reports max ratio 0.5638885799 at x=1,030,213. Minimum remaining margin is 1.8055379066e-11 turns (x=3,132,126), evaluated to 80 decimal digits; a conservative global lower bound certified from the 0.57 ratio inequality is `43/2,971,244,953,600` turns. With 36 rotations this yields epsilon `1.2629244476e-12` and T/4 `246.913` under the supplied verifier formula. These are numerical model claims only; QROM and product phase-repair behavior are not circuit-checked.

`out/invq_e/model_residual_newton.py` separately evaluates the residual recurrence and proves strict tolerance and `|err|/tol < 0.85` by exact integer inequalities over the same domain. Its measured maximum ratio is 0.8417624048; its certified global margin lower bound is `3/594,248,990,720` turns, giving T/4=254.571. Both numerical models use integer-exact datapath operations; float64 is used only to report observed error extrema.

### 3. Build and verification

No generator or KMB was built because the priced full-product architecture peaks at 211 Q and has thousands of partial-product Toffolis; the other paper designs are still worse after phase synthesis. No basis cleanup or official verifier was run. The exact numerical model is not a reversible-circuit proof.

### 4. Follow-up screen: one Newton correction

`out/invq_e/sweep_one_step.py` scans 240 combinations: address widths 7–14, seed precision 6–20, midpoint or relative-minimax table words, and one Q28 `nearall` Newton update. Thirty-six rows have floating-observed ratio below 0.95. `certify_domain.py` then checks exact squared inequalities for the 12-bit Q20 midpoint and 13-bit Q20 relative-minimax rows over every x. Both strict tolerance and conservative relative-error bounds pass; their certified `T/4` estimates are 260.11 and 244.49 respectively using those conservative bounds.

At address width b, the current one-hot QROM construction uses `2^b-2` CCX and flags. Thus b=12 and b=13 require 4,094 and 8,190 respectively, before the single Newton product work. This kills the straightforward one-hot implementation on both Q and C. It does not rule out a separate compact-polynomial/table circuit, which is outside this digit-recurrence branch.

## Results

No candidate. The 7-bit-seed/two-Newton numeric function passes the exact all-x phase inequality, but it is not a circuit and has no official verification claim.

## Negative results

- Literal restoring inverse-square-root recurrence: peak 174 Q with separate x/M; 152 Q with in-place normalization and the retained four-bit exponent, or 186 Q during fixed-position phase output. Estimated forward arithmetic is about 1,495 CCX before trial selection and full cleanup.
- Published radix-4 reciprocal-square-root recurrence: Q194 with signed digit history before phase output (Q209 with two on-the-fly conversion words; Q240 with the phase word), about 190–210 Toffoli-like operations per forward digit before exact cleanup/phase repair.
- `sqrt` then reciprocal: Q109 at the division stage and 144 Q during fixed-position phase output; estimated forward arithmetic is 1,080 carry Toffolis before trial selection and reverse arithmetic.
- Standard Newton sweep: Q26 output model passes exact tolerance for selected settings; straightforward reversible full-product implementation peaks at 211 Q and 3,278 raw partial-product CCX before carry additions and cleanup.
- Residual-updated Newton: exact model passes with max observed ratio 0.84176 and a certified `<0.85` bound. Its truncated product estimate drops to 971 partial-product CCX but still has an optimistic phase-stage peak of 197 Q and cost above 291k.
- A Q25 output model also passes exact tolerance with all three rounding stages enabled, but its conservative phase synthesis estimate is T/4 259.14 versus 246.91 for Q26, before counting any arithmetic savings.
- A lower-precision seed or fewer Newton steps fail the exact full-domain tolerance check; see `newton_sweep.json`, `seedfrac_sweep.jsonl`, and `fraction_sweep.jsonl`.

## Resource log

- 2026-11-07: read `/home/user/work/bundle/BRIEFING.md`, current lead notes, recovered architecture, and arithmetic-model sources.
- 2026-11-07: re-read `/home/user/work/bundle/LEAD_NOTES.md` after its mtime changed at 13:55 UTC. No new invsqrt instruction affected this branch.
- 2026-11-07: full-domain NumPy integer-model sweeps; exact Python integer inequality checks for selected settings. No long jobs or official verifier jobs launched.
- 2026-11-07: added a separate full-domain residual-updated Newton model and exact `<0.85` phase bound; paper priced its register schedule and retained-column product floor. No circuit or verifier job launched because the optimistic cost remains above 291k.
- 2026-11-07: scanned 240 one-correction high-address seed variants over every input. 36 pass the observed 0.95 error-ratio screen; two strongest rows pass exact squared-inequality tolerance and ratio-bound checks on all inputs. The one-hot table resource count rules out a build under this implementation.

## Next steps

1. Lead may use the all-x numerical variant and priced recurrence registers as a starting point for a low-space truncated multiplier or MBU build.
2. Any build must revisit exponent-shift phase streaming and prove all measurement-outcome repairs; the numerical model alone does not cover them.
3. Current result is a priced negative for the conventional iterative families in this scope; no candidate is ready for lead verification.
