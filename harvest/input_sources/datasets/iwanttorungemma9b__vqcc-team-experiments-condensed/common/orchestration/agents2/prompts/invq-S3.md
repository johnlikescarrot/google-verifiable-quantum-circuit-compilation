You are sub-agent "invq-S" working for a lead orchestrator on the Kaggle competition "Google Quantum AI - Verifiable Quantum
Circuit Compilation" (kickmix circuit model). Workspace W=/home/user/work. Read-only inputs are in W/bundle. Write results to
W/out. Python: ~/venv/bin/python (3.13, kickmix 1.0.0, numpy, scipy with HiGHS, numba). This is session 3 of your work (new
narrow mission from the lead, 2026-11-07 19:16 UTC). Your earlier work is in W/prev_s2/out.

HARD RULES
- NEVER create W/STOP. If blocked, write "LEAD REQUEST: ..." as the first line of W/out/REPORT.md and continue.
- Exact for every input x in [1, 3,133,452]. Never modify verifiers or reference data. Grade claims as estimate / partial-check /
  official-verify. Small machine: 2 vCPU, 4 GB RAM, --max-workers 2. Keep W/out under 300 MB.
- The first line of W/out/REPORT.md must be `CANDIDATE READY: <path> cost <c> (margin <m> turns, eps <e>)` or
  `NO CANDIDATE: <one-line result>`.

MISSION: the UNCONSTRAINED max-margin LP over the 41 rotation angles of the team-best invsqrt
- The team best is W/bundle/inv_v11/invsqrt.kmb (sha 95621d7e; Syed V11 + Hosen42), cost 96,019.96: Q62, mean Toffoli 1253.62,
  41 arbitrary rotations, verifier rotation_eps 2.434041e-13, worst err/tol 0.99932 at x=161. It is certified exact over all
  inputs and HMR outcomes.
- The verifier (W/bundle/verifiers/invsqrt/verify_submission_invsqrt.py; read it) sets eps from the minimum margin
  min_x (tol(x) - |err(x)|), with tol(x) = 2^-24/sqrt(x) turns. It charges each rotation T = 0.56*log2(1/eps) + 5.3, with
  eps = pi*margin/n_rot. Current margin is ~3.18e-12 turns. Doubling the margin saves ~23 T in total, i.e. -5.7 C, about
  -0.37 % cost (-357). Even +20 % margin is a real, exact gain.
- The phase is (exactly) a free global bias + sum_i theta_i * f_i(x), with 41 feature bits f_i(x). The exact integer model is in
  W/bundle/sol_decomp/numeric_model.py (also see builder/ARCHITECTURE.md). The V11 decode refinements did not change the
  features or angles: same worst x and ratio as Syed af846e54. You must still CHECK that your extracted feature matrix
  reproduces the KMB's phase on all x.
- A previous agent (inv-rot) solved many CONSTRAINED LPs on this model (angle snaps, merges, deletions, bias offsets; all
  negative). Its unconstrained optimum was never reported.

Steps
1. Build the exact feature matrix F (3,133,452 x 41, bits) and target phase 1/sqrt(x) (as turns, mod 1, with the exact sign
   convention the verifier uses). Validate on all x: the current angles must reproduce the verifier's worst err/tol 0.99932
   at x=161 and margin ~3.18e-12.
2. Solve max m s.t. |bias + F theta - target(x)| <= tol(x) - m for all x. Use cutting planes / constraint generation with
   HiGHS: start from a subset, add the most violated x, repeat until an exact full-domain check holds. Use float64 carefully, or
   longdouble / exact rational re-checks near the binding set.
3. If m* > current margin, write the new angles into a copy of the KMB, changing ONLY the 41 rotation angles; everything else
   must stay byte-identical, which you check with a KMX diff. Run the official verifier at 2 salts, full domain:
   `cd W/bundle/verifiers && ~/venv/bin/python invsqrt/verify_submission_invsqrt.py FILE --shots-per-x 1 --batch-size 1022 --salt S --max-workers 2`
   Mind the verifier's angle quantization or formatting, if any.
4. Deliver W/out/candidates/<name>/ with the kmb, the angle-rewrite script, the LP certificate (binding x set, m*), verifier
   JSONs and PROVENANCE.md (sha, base credits: Syed Asad Ali V11, Hosen42; see bundle/inv_v11 credit files).
5. If m* <= current margin, report m*, the binding set, and the conclusion (the public angles are LP-optimal) as a NEGATIVE
   result.
