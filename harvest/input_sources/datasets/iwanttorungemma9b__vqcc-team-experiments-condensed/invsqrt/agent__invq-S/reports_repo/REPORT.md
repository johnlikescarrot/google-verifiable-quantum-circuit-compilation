CANDIDATE READY: /home/user/work/out/candidates/invqS_lp_exactmargin/invsqrt.kmb cost 96019.48141283367 (margin 3.1765959762793117e-12 turns, eps 2.4340416054882884e-13)

# invsqrt max-margin LP over the 41 rotation angles (invq-S)

Base: W/bundle/inv_v11/invsqrt.kmb (sha 95621d7ee3e13d91d27b2ee8627cd96d861a2ce696a0fa3afee2e1e01465316d), cost 96,019.96, Q62, mean Toffoli 1253.62, 41 arbitrary rotations, verifier rotation_eps 2.434041e-13, worst err/tol 0.99932 at x=161. Credits: Syed Asad Ali V11 + Hosen42 (bundle/inv_v11).

1. Feature matrix. Built F (3,133,452 x 41 bits) via W/bundle/sol_decomp/builder/numeric_model.py (feature_code), including fixed high contribution fixed(x)=((high>>15)&7)/8, the 37504 intercept, and the low stream. Validation: current angles reproduce the verifier phase with min margin 58,597,850 raw 2^-64 units at x=52229 and worst err/tol 0.99932 at x=161.

2. LP. Unconstrained max-min over the 41 realizable rotations with a FREE global bias: max m s.t. |bias + F(x) theta - target(x)| <= tol(x) - m for all x. Cutting planes / constraint generation with HiGHS, converged to maxviol 0 raw units; m*_continuous = 58,597,852.66 raw units (3.1765959579e-12 turns) at bias 1.3269e-11 turns. Bias-free equivalent optimum exists (b=0 vertex), matching the same value. Real (quantized) min margin is 58,597,853, +3 raw units over the base.

3. Realization + verifier. Adjusted only the 41 Z_POW angles (half-turn conversion, exact Fraction arithmetic). Instruction count, qubits, measurement schedules and everything else stay unchanged. Full-domain exact integer 64-bit phase model: min margin 58,597,853 raw units at x=161, worst err/tol 0.99932. Official verifier: PASS at salt a (96,019.53) and salt b (96,019.43), full domain, 1 shot/x, Q62, 41 rotations, eps 2.4340416054882884e-13, worst x=161.

4. Deliverables: W/out/candidates/invqS_lp_exactmargin/ contains invsqrt.kmb (sha 1ae39877f2c1662602e1f36f185de26ed964d4b0e732be7c463381c9485864e3), invsqrt.kmx, rewrite_angles.py, model_data.json, lp_certificate.json, lp_tight_xs.json, PROVENANCE.md, verify_a.json, verify_b.json. Base credits: Syed Asad Ali V11 / Hosen42 (bundle/inv_v11).

LP continuous certificate: m* = 3.176595957912551e-12 turns (58,597,852.66 raw); tight/binding set = 42 x values, including 161, 198, 200, 222, 644, 3977, 12673, 13695, 52229, 54778, 58270, ... (full list in lp_tight_xs.json). Improvement over base is ~1.63e-19 turns per raw unit; the public 41-rotation angles are therefore essentially LP-optimal under this feature model.
