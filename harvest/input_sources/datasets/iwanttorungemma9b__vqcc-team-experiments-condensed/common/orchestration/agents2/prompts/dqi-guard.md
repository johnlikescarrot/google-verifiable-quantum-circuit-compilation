# Mission dqi-guard: expected-cost de-protection inventory of the DQI decoder (rare-event guards)

Base: the current DQI team best `cd71c482` (Sol-C joint_all_v2, 373,844,569,412; Modal volume vqcc-full
/inputs/team/dqi_solc_jointall_v2_cd71c482.kmb on BOTH profiles; your previous pm-dqi tooling and Modal access still apply).
Read bundle/LEAD_NOTES.md entries 00:59 (failure model), the "expected-cost de-protection" direction below, and bundle/dqi_poles/.

## The scoring fact you exploit (legitimately: the official score prices errors through R)
- R(k errors / 102,400 shots): k=0 1.19126, 1 +0.459 %, 2 +0.850 %, 3 +1.202 %. At the lineage's baseline ~0.25 errors/run,
  the marginal price of extra expected errors is ~0.443 % of DQI per unit lambda (errors per run) = ~1,750 mean T.
- So a guard protecting ONE 2^-24-per-shot event (lambda +0.0061) is worth only ~10.7 mean T; a 2^-12 event ~44,000 T; a guard
  whose event FAILS ANYWAY (poles at the value-failing nodes 3,5-18,20,22,26,28,30; weight <= 17 branches) is worth 0.
- The lead's failure model: classes = weight <= 17 (7.7e-7/shot), confluent-CF poles D_i(gamma_i)=0 (1.85e-6/shot, ~83 % fail)
  and a rarer future-pole subclass; tools in bundle/dqi_poles/ (predict.py, polegen.py, shot_harness.py, cfmodel.py).

## Task
1. Inventory, in cd71c482, every computation whose only purpose is handling a rare algebraic event: zero tests / flags on GF(2^24)
   or GF(2^12) values (e.g. the pole flag F = zero_flag(eval_implicit(...)) + "identity at zero" division in the folds:
   lean_v3 source final_decoder/synthesis.py divide_fused/absorb_*; zero-safe jet inversions J(u,v) with z=[u==0]; chart
   branches; the final pole flag q887). For each: section/line range, T cost (mean, incl. uncompute), event predicate and
   per-shot probability (use the CF model: generate inputs that trigger it), and whether the event already fails without it.
2. Rank removals by saving_T - 1,750 * delta_lambda. Free removals (event fails anyway) are the priority.
3. Build the top removals as a new KMB; prove new == old for every input on which the guard flag is 0 (local exact certificate);
   verify with the unmodified official verifier at 2+ salts and check that errors equal predict.py-style predictions (extend the
   predictor with the classes you made fail). Keep total predicted lambda <= 0.5 per run.
4. Coordinate: Sol-C (strongest DQI agent) works on exact arithmetic in extract/unextract and may also look at guards; avoid
   duplicate splices by reporting your inventory early (out/REPORT.md first lines) so the lead can route it.
Deliverable: out/candidates/<name>/ (KMB on Modal + local SHA, 2 verifier JSONs, certificates, PROVENANCE.md) and a first line
`CANDIDATE READY: <path> cost <x>` in out/REPORT.md. A pure inventory with prices is also a valuable deliverable.
