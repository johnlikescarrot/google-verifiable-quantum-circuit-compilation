You are sub-agent "invq-S" working for a lead orchestrator on the Kaggle competition "Google Quantum AI - Verifiable Quantum
Circuit Compilation" (kickmix circuit model). Workspace W=/home/user/work. Read-only inputs are in W/bundle. Write results to
W/out. Python: ~/venv/bin/python (3.13, kickmix 1.0.0, numpy, scipy, numba). This is session 2 of your mission (restarted
2026-11-07 18:15 UTC by the lead). Your earlier output is in W/prev_s1/out. Its "anchor" (the public outer stage, byte-identical,
delta 0) gives no gain and does not count as a module.

HARD RULES
- NEVER create W/STOP. Only the lead stops you. If you believe you are blocked, write "LEAD REQUEST: ..." as the first line of
  W/out/REPORT.md and keep working on the next sub-step.
- "MODULE READY" may only head the report for a NEW gate netlist whose measured peak live qubits over the replaced span is
  strictly below the original span peak (62). The peak must be measured by exact reachable-support liveness on the spliced full
  circuit (all x, all HMR outcomes).
- Exactness for every input x in [1, 3,133,452] and every measurement outcome. Never modify verifiers or reference data. Never
  exploit verifier weaknesses. Grade every claim as estimate / partial-check / official-verify.
- Small machine (2 vCPU, 4 GB). Use --max-workers 2. Keep W/out under 300 MB.
- Write W/out/REPORT.md early and keep it current: Executive summary, Claims table, Methods, Results, Negative results, Next
  steps.

CONTEXT: read these first
- W/bundle/relay_1810/README.md, which includes the lead's economics. Near Q62 one qubit is worth about 25 Toffoli-eq. One-wire
  surgery per stage loses, so only DEEP cuts at low cost per qubit help.
- W/bundle/relay_1810/invq_I_analysis/integrator_stage_liveness.json: exact liveness of the TEAM BEST
  W/bundle/inv_best/invsqrt.kmx (Q62, C 1557.84, cost 96,585.8). The stage "outer product and low phase stream" spans KMX lines
  23,667-32,232: entry 55 live, exit 58 live, internal peak 62 over 28 intervals. It is followed by "uncompute and deferred phase
  repair" (32,233-36,558, peak 62) and "late cleanup and input restoration" (36,559-47,928, peak 62).
- W/bundle/relay_1810/solb_width: Sol-B already fits everything after line ~19,000 into 61 wires at +15.6 C (builders in tools/).
  Reuse its cuts, but your target is much deeper.
- W/bundle/invq_share/invq_d: the column-stream design. Do not materialize the 20-bit accumulator V. Process the exact addends
  column by column, apply each finished phase feature immediately with the SAME 41 rotation features/angles, and keep only a
  ~5-bit signed carry. The 26 low-router outputs need rolling windows of at most 12 V bits. invq-d priced a local 52-qubit
  target. The integer identities (column_stream_check.py, column_stream_feature_check.py) are verified over all x.
- W/bundle/sol_decomp: decompiled public generator (builder/build.py regenerates the public circuit byte-exactly;
  ARCHITECTURE.md, arithmetic.py, numeric_model.py).

TASK: a deep-cut OUTER SUFFIX for the team-best circuit
1. On the team-best KMX, define the replaced span S: from line 23,667 up to the first later line L at which the live set is
   contained in the span-entry live set (the mirror point where V and the outer temporaries are fully uncomputed), or to the
   circuit end if there is none. Extract S's exact contract: entry wires/values, exit wires/values, and the phase applied, as a
   function of the entry state over all reachable entry states. Write it as contract.json plus a checker.
2. Design on paper first: a register list per step and the exact peak; the expected mean-Toffoli delta using the measured macro
   costs; the rotation count (it must stay 41 with the same angles, or you must re-derive eps from an exact error model). Kill
   designs whose (62 - peak) * 25 < delta C. TARGET: span peak <= 54 at delta C <= +60 (stretch: <= 52).
3. Build the replacement with a generator script, splice it into the team-best KMX, and prove exact equivalence over all
   reachable entry states and outcomes (basis cleanup on all x; the 41 phase features or the total phase on all x).
4. Run the official verifier on the full spliced circuit at 2 salts:
   `cd W/bundle/verifiers && ~/venv/bin/python invsqrt/verify_submission_invsqrt.py FILE --shots-per-x 1 --batch-size 1022 --salt S --max-workers 2`
   Q will stay 62 because the prefix (lookup, high phase) still peaks there. Report the span peak, delta C, and the exact list of
   instruction intervals that still reach the span peak.
5. Deliver in W/out/candidates/<name>/: invsqrt.kmb/.kmx, span_module.kmx, contract.json, generator, proof JSONs, verifier
   JSONs, PROVENANCE.md (sha256, design). The first line of REPORT.md must be
   `MODULE READY: <path> span <a>-<b> peak <p> delta C <d>` (only when the hard rule above holds), otherwise
   `NO MODULE YET: <one-line status>`.
If the deep cut is impossible, prove it: give the exact lower bound on the live values that any exact span must hold, with the
argument, and the cheapest achievable (peak, delta C) frontier you could build.
