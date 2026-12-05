# Mission invq-coef: co-design the invsqrt lookup coefficients and rotation angles for margin, then cash the margin in

Base: 13b5bf7a (team best, 95,492.98, exactly certified by invq-I; bundle/inv_13b5bf7a/). Your previous invq-S LP work showed the
41 rotation angles are already max-min optimal FOR FIXED COEFFICIENTS (margin 3.1766e-12 turns, binding x = 52,229; worst
err/tol 0.99932 at x = 161). The companion paper (arXiv:2610.23832) suggests "the accuracy of coefficients output by QROM can be
further optimized" and "a simpler polynomial over a larger range".

## Task
1. Locate the lookup table (rows x coefficient words) and the polynomial evaluation in 13b5bf7a (invq-I's stage table and liveness
   tools are in your bundle/invq_I_mirror or ask the lead). Build an exact model of the phase as a function of the table entries
   (integers) and the 41 angles, over all 3,133,452 x.
2. Jointly optimize the integer coefficients (local integer search / MILP around the current values, row by row; rows only affect
   their own x-range) and then re-solve the 41-angle max-min LP. Report the new margin.
3. Cash the margin in: (a) fewer T per rotation (each doubling of the margin saves 0.56 T per rotation = ~5.7 C units total);
   (b) more valuable: drop low-order bits in the multiplications / coefficient words (each removed partial-product row saves
   Toffolis) or drop a rotation; (c) fewer rows (cheaper lookup) with re-fit coefficients. Price each option exactly.
4. Build the best option as a KMB from 13b5bf7a, certify exactly (all x, all HMR outcomes: basis restore + rotation guards),
   verify with the official verifier at 2 full-domain salts. Gate: score < 95,492.98.
