## Mission invq-f (task invsqrt): approximation design-space SERVICE for all qubit-lean lines
Every qubit-lean invsqrt design faces the same precision subproblem: the register WIDTHS (coefficient words, accumulator,
local coordinate, truncation points) determine Q, and they are fixed by the error budget tol(x) = 2^-24/sqrt(x) turns over all
3,133,452 x. Other agents (invq-a..e, Sol-A, inv-arch) each re-derive this. Build the shared answer.
1. An exact integer evaluator (numpy/numba, all x, minutes not hours) for a parameterized approximation family:
   - segment address = (exponent class, top b mantissa bits), with b in 4..10;
   - polynomial degree 1..4 in the local coordinate t;
   - per-coefficient word widths and per-product column truncation, with rounding constants;
   - output phase bits kept, i.e. the rotation set and n_rot;
   - an optional "phase streaming" mode: each term rounded and phased separately, its own rotation set, no shared accumulator.
   It returns worst |err|/tol, min margin (turns), eps, T/4 for the rotations, and the widths actually needed.
2. Coefficient fitting per segment (minimax / LP), then greedy width minimization: shrink each width while feasible, keeping a
   margin that leaves rotation synthesis affordable.
3. A results table (CSV + JSON) over the grid: rows, degree, total coefficient bits per row, max simultaneous live bits under
   (a) Horner and (b) phase-streamed evaluation, n_rot, eps, T/4.
   Also: the minimal widths when the exponent shift is applied (i) by de-normalizing the value or (ii) by routing phase bits.
4. Publish a reusable tool: out/tools/approx_eval.py with a README, plus out/approx_table.csv.
   The lead will distribute it to the other lines. Keep it exact: no sampling of x.
Start with the public family (256 rows, quadratic, 14-bit t) as the control. It must reproduce the public 41-feature model's
error and margin (bundle/sol_decomp/builder/numeric_model.py). Deliver the table early and refine.
