## Mission invq-a (task invsqrt): narrow Horner datapath, one coefficient at a time
Hypothesis: the public peak comes from holding many looked-up coefficient functions at once (39 functions next to 23 input/flag
wires). Evaluate the piecewise polynomial in Horner form so that only ONE coefficient word is live at a time:
lookup(c_k) into a narrow temp -> acc = acc*t + c_k (truncated multiply-add) -> MBU-unlookup (cost ~ sqrt(rows)).
Phase the final value bit by bit, then uncompute in reverse, using MBU wherever the phase repair is cheap.
- Explore the grid: table rows 2^5..2^9 (address bits of the normalized mantissa), degree 1..4, coefficient widths, accumulator
  width, column truncation of every multiply. Watch the trade-off: fewer rows means cheaper lookups but a higher degree, i.e. more
  multiplies. Use the exact model to pick the rounding.
- Consider in-place accumulation into the low bits of the normalized input when they are no longer needed. Consider whether the
  highest-order term can be phased directly from its lookup (phase is additive), so the accumulator never holds it.
- Target Q <= 52 at C <= 1649 (or anything that beats 96,585). Deliver the priced design table first.
