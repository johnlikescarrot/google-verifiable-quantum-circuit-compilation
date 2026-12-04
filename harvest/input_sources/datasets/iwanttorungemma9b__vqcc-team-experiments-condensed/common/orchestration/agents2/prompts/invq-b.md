## Mission invq-b (task invsqrt): phase-additive, term-by-term streaming
Hypothesis: phases add mod 1 turn, so phi(x) = sum of independent terms. Each term can be COMPUTED, PHASED and ERASED before the
next one starts, so no two wide registers ever coexist. For phi = 2^-e * [c0(a) + c1(a) t + c2(a) t^2]:
- **Intercept**: phase it straight from a lookup (lookup bits -> rotations -> MBU unlookup).
- **Slope**: stream the product t*c1(a) column by column with a short carry register, phasing each finished column bit (rotation)
  and erasing it with MBU plus phase repair.
- **Curvature**: handle it the same way (or merge it into the slope term as t*(c1 + c2 t) if that is narrower).
Each term adds rotations: price the rotation count against eps exactly (eps shrinks as n_rot grows; T per rotation =
0.56 log2(1/eps) + 5.3). Spend the precision budget per term optimally (LP or greedy over the exact model).
- Key questions to answer quantitatively:
  - Where does the exponent shift 2^-e enter: rotation routing, or an in-place shift?
  - What is the cheapest exact erasure of a streamed column bit?
- Target Q <= 50 at C <= 1715 (or anything that beats 96,585). Deliver the priced design table first.
