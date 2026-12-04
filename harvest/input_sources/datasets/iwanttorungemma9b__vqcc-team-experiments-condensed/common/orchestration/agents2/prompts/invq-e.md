## Mission invq-e (task invsqrt): iterative / digit-recurrence algorithms at minimal width
Consider algorithms that produce y = 1/sqrt(x) one digit (or a few digits) at a time from a residual, phase each digit as soon as
it is final, and keep only the residual plus a short state:
- restoring / non-restoring inverse-square-root recurrences, SRT-style radix-2/4;
- the "square root then reciprocal" variants;
- a short-precision table seed followed by one or more Newton or Goldschmidt steps, done in place and truncated, with the phase
  applied on the fly;
- hybrids: polynomial seed for the high bits, recurrence for the low bits.
For each, give the exact width (register list per step), the Toffolis per digit, the digits needed for 2^-24 relative precision,
and how the digits are uncomputed. Digits are needed later for the residual's uncomputation, unless MBU plus a cheap phase repair
removes them. Kill bad branches on paper fast, then build the best one.
Target Q <= 48 at C <= 1787 (or anything that beats 96,585).
