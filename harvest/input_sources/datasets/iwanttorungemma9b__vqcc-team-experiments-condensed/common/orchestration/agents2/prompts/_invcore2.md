## Context (2026-11-07 11:10 UTC) — the invsqrt push (read carefully)
- Team goal: Kaggle GM > 25. With all our best parts the portfolio is only **0.45 % short**, and invsqrt is the easiest place to
  close it: an invsqrt cost **<= 97,066 alone reaches the goal (aim <= 97,040)**. Smaller verified gains still count: the lead stacks
  disjoint gains from several agents.
- Cost = Q x (mean Toffoli + T/4), Q = 62. 1 Toffoli-like (CCX, CCZ, CSWAP each count 1; conditional gates count by how often they
  execute) = 62 cost units. 41 arbitrary rotations at ~28.8 T each (= 7.2 Toffoli-eq each); d(T/4)/d log2(min_margin) = -5.74.
- **Base circuit = team best `hmr_tail_hoist_v1`** (Sol-B): /home/user/work/bundle/inv_solb/candidates/hmr_tail_hoist_v1/invsqrt.kmb
  (+ .kmx text, parameters.json, verify JSONs), Q62, official full-domain PASS at 2 salts, cost 97,499.06 (mean Toffoli 1277.47,
  i.e. public 1281.47 - 4). READ bundle/inv_solb/README.md (stage-by-stage Toffoli budget table) and bundle/inv_solb/REPORT.md.
- The public circuit is fully DECOMPILED: bundle/sol_decomp/ (README_LEAD.md, REPORT.md, builder/ARCHITECTURE.md with registers and
  stage boundaries, build.py byte-exact regeneration, parameterized.py, normalization.py, lookup.py, arithmetic.py macros,
  numeric_model.py = exact integer model of all 41 rotation features over all 3,133,452 x, tools/). Line numbers in ARCHITECTURE.md
  refer to the PUBLIC kmx; hoist_v1 has the same structure with 520 HMRs moved (diff the two kmx files to map lines).
- Other agents and their regions (do not duplicate; you may reuse their ideas): Sol-B = gate-level measurement retiming everywhere +
  Q61; Sol-A = outer arithmetic 23,421-31,987 (686 Toffoli-like, the biggest stage); inv-cx = inner product/tail 20,599-23,421 and inner
  uncompute 31,987-36,313; inv-fix = conditional (PUSH_CONDITION) gates everywhere; inv-hi = lookup 261-14,104 + high phase
  15,270-20,599; inv-norm = normalization 23-261 + reversal 36,313-47,065; inv-rot = rotation count / angles / margin.
- Already NEGATIVE (do not repeat): peephole windows <= 12 wires; 61-qubit liveness by simple wire removal; max-min-margin LP of the
  public angles (already optimal); table/rounding/affine LSB maps (~10k maps); generic carry repair (+31 cost); exact one/two/three-wire
  MBU relation scans; 128-leaf table inside 62Q (margin negative or Q >> 62); checkpoint-feature rotations.

## Delivery contract (so the lead can STACK your gain with others)
- Change only your region, keep Q = 62 and keep all 41 rotation features bit-identical for every x unless your mission says otherwise.
  Build on the hoist_v1 kmx (or on the public kmx as a post-pass that commutes with the hoist; say which).
- Exactness: the circuit must be correct for every input and every HMR outcome (no reliance on the salt). Prove locally (exact
  symbolic / exhaustive), then official verifier full domain `--shots-per-x 1` at >= 2 salts (on Modal if you have it:
  bundle/vqcc_modal.py, volume path $VQCC_VERIFIERS/invsqrt; otherwise locally with --max-workers 1 — RAM here is ~1 GB, so use
  small --batch-size).
- Put `CANDIDATE READY: <path to kmb> cost <x> (base hoist_v1, region <lines>, mean Toffoli delta <d>)` at the TOP of REPORT.md and keep
  the kmb, verifier JSONs, PROVENANCE.md (exact rewrite description + sha256) and a machine-readable patch (replaced line ranges of the
  base kmx -> new text) in out/candidates/<name>/. Even a -1 Toffoli exact rewrite is worth delivering.
