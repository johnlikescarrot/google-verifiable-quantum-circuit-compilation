# Prefix-fused all-input normalizer composition

The fourteen cores retain the native prefix through the prepared GF4096 source, finish the numerator measurement while that source remains prepared, and consume it directly into inv0(y). All other decoder bytes, including final pole swaps, are retained. This changes 18,628 static T to 18,487 at Q892 (saving 141 static T). Guards make the expected mean saving smaller: 46 T if each single-mask guard is uniform; the official verifier measures the actual mean.

## Exact prefix interface for all denominators

`prove_fused_prefix.cpp`, with `fused_prefix_base.hpp` extracted verbatim from the unchanged original prefix adapter, checks each literal new prefix on 4,095 fixed nonzero high coordinates with all twelve low bits symbolic, plus 4,096 zero-high low coordinates. Every other quantum input, incoming gauge and HMR outcome is symbolic. Every value, private phase and reset is checked. Each proof therefore covers all 2^24 U, including zero and both coordinate charts. The explicit adapter additionally checks U.high=inv0(y), and compares all other columns to the original prefix interface; the old numerator coefficient continues to use inv1(y).

Write F=[original U.high=0], and swap the coordinate halves of U,R,A,B when F=1, giving U=(x,y). The new prefix supplies U.low=x, U.high=inv0(y), R.low=0, R.high=chart_R.high, A.low=c=a0+x*inv1(y)*a1, A.high=chart_R.low, B=chart_B. The phase is exactly low_mask dot(a1*inv1(y)+H_gamma.low). All source chart flags except F are zero, all dirty data are preserved, and fourteen clean wires are available. Additional native clean wires in the last seven groups are preserved but are not counted as scratch.

The new consuming source costs 102 T. Its 17 T inverse-product phase uses a virtual coefficient equal to mask-weighted quantum output. The source-zero row has coefficient zero because that output was formed by multiplication with the source. `fused_small_units/virtual_character17` separately proves all 63 nonzero source values with coefficient/mask arbitrary and the zero-source/zero-coefficient row, all private outcomes symbolic; a deleted nonlinear gate rejects. The full all-U prefix proof independently covers its actual embedding.

## Every nonlinear suffix gate is bound to an exact primitive

All fourteen suffixes cost 886 T. Each composition certificate binds five scalar macros, eight 42 T scale-and-measure macros, five 42 T arbitrary-target field products, and a 10 T zero phase to their exact literal certificates under injective quantum renamings and fresh classical offsets. Every remaining nonlinear gate is one of the twelve explicit final coordinate CSWAPs. Thus every suffix T is classified: 128 inverse + 154 character + 36 inverse phase + 336 scales + 210 products + 10 zero phase + 12 swaps = 886.

The uncached 64 T inversion is newly proved for all 4,095 nonzero scalar values; its incorrect-X control rejects. The other four scalar macros reuse the independently audited universal units. Their complete masks and norm-cache maps are bound, including the retained two-bit cache for the later character. Each preserves all other quantum and input classical data and clears its temporary wires. The scale, arbitrary-target product and zero-phase proofs are fully formal ANF identities with deletion controls.

## Nonzero field and private-phase ledger

For U!=0, the selected y is nonzero; F=1 implies x=0. Set r=x/y, q=r^2+r+2048+(2048+1)F, t=1/(y*q), p=r+1+F. For F=0, absolute trace(2048)=1 makes q nonzero; for F=1, r=0 and q=1. Every inverse/character input, including v=t*q=1/y, is therefore nonzero. No zero promise is used outside this explicitly nonzero case.

The prefix already supplies 1/y without private debt. The suffix scales x, R.high and B.high by 1/y. Restoring y with the uncached inverse returns the mask debt i1 dot(1/y), and bilinear phases cancel all three scaling debts. There is no first-inverse debt or first norm cache. Scaling y by q leaves mg dot y; its inversion to t leaves i2 dot(y*q). Three low-payload scales by t leave their raw-value masks. The first inverse character at t cancels all those debts, consuming its correctly retained norm coordinates. Later v=t*q=1/y closes i1 by a direct phase and mg via the certified 36 T inverse phase. Its own measurement is repaired by the bilinear t*q phase. The last p*t scale debt is closed by the second inverse character at t. All private debts vanish for every nonzero U.

For any chart-swapped payload (v0,v1), w0=v0+r*v1 and w1=v1/y. Its result is (w1+p*w0*t,w0*t). For F=0 this is V*inv(U), since 1/y=q*t and r*p+q=2048. For F=1 it is the same field product in the original swapped frame. The denominator is (p*t,t) before the final F-controlled swap, hence inv(U). R payload moves to A, R clears, and B is squared then receives H.high. The numerator phases are low_mask dot(p*c*t) plus the proved prefix coefficient, and high_mask dot(c*t+H.high), exactly the old A*inv(U)+H_gamma coefficients. Incoming gauge is applied to inv(U). F retirement is repaired by the zero test on final D.high, since inversion preserves the high-zero chart.

## Zero instrument and cross-chart coherence

Each literal full core has a separate exact U=0 comparison against its own authenticated native core. All quantum/dirty columns and all classical live-outs agree after an explicit full-rank affine private-outcome bijection; the 24 exposed masks remain fixed. The complete private sign, including the zero-only constant character, is retained. The rank is 61, and padding/uniform normalization is recorded per group in zero_compare.json. No standalone nonzero GF64 leaf is assumed correct at zero.

The new prefix and suffix have private-mask-independent phase on every nonzero U. The zero-derived private bijection therefore also works on all nonzero columns. Completing unused or inactive private outcomes uniformly gives equal normalized Kraus matrices across zero and nonzero columns, as in current_groups/FULL_CORE_COMPOSITION_LEMMA.md. This proves cross-chart coherence, not only separate basis-slice values. The unchanged native contract is universally certified in ALL14_COVERAGE_CERTIFICATE.json; its inherited decoder defects are preserved.

All new private labels start at 101418, beyond the authenticated old caller maximum. They have no external live-outs and may be reused sequentially between these closed cores. Proof adapters and this field ledger await independent review; full official verification is separate.
