## Mission inv-rot (task invsqrt): fewer arbitrary rotations or a larger synthesis margin
The rotation stage costs T/4 = 295 Toffoli-eq: 41 arbitrary Z_POW rotations (15 high-phase on half-turns 2^-17..2^-3, 26 low-stream
starting near 2^-35), eps = pi*min_margin/n_rot, T per rotation = 0.56 log2(1/eps) + 5.3 (Clifford angles free, T angles 1 T).
Removing ONE rotation at unchanged margin saves ~7.2 Toffoli-eq (-446 cost = the whole remaining gap). Doubling min_margin saves 5.74.
Public min margin 3.18e-12 turns (worst |err|/tol 0.99932 at x=161; binding x = 52,229; 5,294 x below 1e-11, 130,753 below 2e-11).
Negatives so far: the public angles are already max-min-LP optimal; ~10k table/rounding/affine maps; dropping inner coordinate row 6
(-3.66e-12); 128-leaf refit tables. Fresh directions (your judgement wins):
1. Make the largest-angle arbitrary rotation(s) exact Clifford+T (half-turn multiples of 1/4) by absorbing the residual into the
   remaining rotations / table constants, re-run the max-min LP with that angle fixed; also try fixing several top angles.
2. Merge two rotations: when two rotated features are combined classically-cheaply (e.g. one is a known function of the other on the
   reachable domain, or their weighted sum can be carried into one bit by an existing carry) rotate once.
3. Drop the lowest-weight low-stream rotation(s) and compensate with an exact constant/bias change in the table or accumulator
   (numeric_model.py gives exact features for all x) — LP over the remaining angles plus the bias.
4. Fix the binding x (52,229 and the low-margin set) with an exact tiny arithmetic change that is Toffoli-free (e.g. a different
   rounding constant folded into an existing addition), then re-run the LP.
Deliver as a full circuit built on hoist_v1 (only Z_POW angles / constants change), official-verified at >= 2 salts.
