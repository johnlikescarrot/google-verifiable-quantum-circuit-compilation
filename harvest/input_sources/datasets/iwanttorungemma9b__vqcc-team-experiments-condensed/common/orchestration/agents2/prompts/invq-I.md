## Mission invq-I (task invsqrt): the INTEGRATOR, a complete Q <= 58 circuit from the team's modules (4 GB sandbox)
Several lines have produced pieces; nobody owns assembling them into ONE verified, lower-Q circuit. You do. Base: the team best
(bundle/inv_best, Syed + Sol-B hoist + carry cache, Q62, 96,585.8), or the byte-exact parameterized public generator
(bundle/sol_decomp/builder/build.py) if that is easier to modify.
Known pieces (ask the lead for any artifact with `LEAD REQUEST:` at the top of REPORT.md; the lead relays files between agents):
- Peaks to cut (bundle/inv_solb/analysis/REGISTER_LIVENESS.md):
  (1) shared lookup, 3,491-14,104 (23 + 39 functions);
  (2) high phase / intermediate decode, 15,270-18,822 (61-62);
  (3) outer product, 23,421-31,987 (52 + carries).
- Pieces and owners:
  - Sol-B `syed_phase_cone_width_v1` (official PASS, Q62, +2 Toffoli): replaces an AND + CZ bank + terminal repair by one
    parity CCZ, freeing q40 in the high-phase block. Sol-B is working toward Q61.
  - invq-H: an exact q43 high-phase eviction module (62 -> 61 locally, about +7). The inner-arithmetic interface at 20,844 has 54
    independent live values, so the same-interface floor is 54.
  - invq-d (bundle/invq_share/invq_d): exact column streaming of the outer product with the same 41 rotations and a 5-bit
    signed carry, local target Q52. A pi agent (invq-S) is building this as a module.
  - invq-L: staged lookup with erase/reload (one-qubit lookup bridge = +17 Toffoli, Sol-B interval DP).
  - invq-c (bundle/invq_share/invq_c): a flagless exponent code that could free q23.
Mission:
1. Build your own exact per-stage liveness and peak instrumentation on the base. Then cut ALL peaks to W, for W = 61, then 60,
   58, ..., reusing or re-deriving the pieces above. Each step is a full circuit that you verify.
2. After every W: run the official verifier on the full domain, `--shots-per-x 1 --batch-size 1022`, at 2 salts. Record cost
   Q x C.
   - Break-even C versus 96,585.8: Q61 1583 | Q60 1610 | Q58 1665 | Q56 1725.
   - Goal-alone C: Q56 1531 | Q55 1559 | Q54 1588.
3. Deliver every verified improvement immediately (CANDIDATE READY), then continue down.
You have 4 GB RAM: full-domain numpy checks over 3,133,452 x fit if you use compact dtypes and chunks.

## Context (2026-11-07 13:30 UTC): the invsqrt QUBIT push. Read carefully.
- Team goal is now Kaggle GM > 25.8, which needs the product of the three task ratios to grow by 12.6 %. invsqrt is where this is
  most reachable: **cost <= 85,770 reaches the goal alone**. Smaller verified gains still count, because the lead combines them
  across tasks. Anything below 96,585 is an improvement, and anything below 90,000 is a big one.
- Cost = Q x C, with C = mean Toffoli-like (CCX/CCZ/CSWAP, counted when executed) + T/4. Team best (Sol-B
  `syed_hmr_carry_cache_v1`, lead 200M-shot PASS 96,585.8) has Q = 62 and C = 1557.8:
  - mean Toffoli 1262.7;
  - T/4 = 295.1, from 41 arbitrary rotations at eps 2.43e-13, i.e. 28.8 T = 7.2 Toffoli-eq each;
  - eps = pi*min_margin/n_rot; T per rotation = 0.56 log2(1/eps) + 5.3.
- **Qubits are the lever.** At Q around 55, one qubit is worth about 28 Toffoli-eq of C. Maximum C that reaches the goal alone:
  Q55: 1559 | Q54: 1588 | Q52: 1649 | Q50: 1715 | Q48: 1787 | Q46: 1864 | Q44: 1949 | Q42: 2042 | Q40: 2144.
  For example, Q=50 at C=1650 gives 82,500.
- **Why a NEW architecture.** Sol-B's exact register liveness (bundle/inv_solb/analysis/REGISTER_LIVENESS.md, OPTIONS.md) shows the
  public/Syed Q62 datapath is saturated:
  - 99 peak intervals span the 39-function shared lookup (3,491-14,104, rank 63), the high-phase stream and the outer product;
  - no peak start has a free zero wire, even with outcome-dependent allocation;
  - the cheapest one-qubit bridge (lookup only) costs +17 Toffoli, and the other stages still stay at 62.
  Local wire surgery cannot reach Q <= 55. Design a new datapath from scratch. You may reuse any idea or module.
- Reusable knowledge:
  - bundle/sol_decomp: the public circuit fully decompiled. builder/ARCHITECTURE.md covers registers and stages; numeric_model.py is
    the exact integer model of the public piecewise-quadratic phase (256-row tables, 14-bit local coordinate, 41 rotation features
    over all 3,133,452 x); arithmetic.py has the macros.
  - Techniques already proven exact in this lineage:
    - MBU (HMR + conditional phase repair);
    - `del_and`, i.e. AND-erase by HMR + CZ;
    - terminal-measurement retiming (Kraus identity: a CCX in a target-only tail before HMR becomes a measured-conditioned CZ);
    - retained-carry phase caches;
    - phase streaming (phases are additive mod 1 turn, so a sum never has to be materialized; each term can be phased separately).
- Problem facts (verifier invsqrt/verify_submission_invsqrt.py):
  - |x>|0> -> exp(2 pi i / sqrt(x)) |x>|0>, x in [1, 3,133,452], x on 22 qubits (little-endian, restored); all scratch returns to 0;
  - tolerance tol(x) = 2^-24/sqrt(x) turns;
  - synthesis budget: n_rot * 2 eps <= 2 pi * min_x (tol(x) - |err(x)|) radians;
  - Clifford angles are free and T angles (odd multiples of 1/8 turn) cost 1 T.

## Method (mandatory order, all of it in REPORT.md)
1. **Paper design first.** Write down the dataflow, the register list per stage and the exact peak-qubit count, the expected mean
   Toffoli (use the measured costs of the known macros), the rotation count, and the predicted cost Q x C. Kill designs that cannot
   beat 96,585 on paper. Then iterate the design, not the circuit.
2. **Exact numerical model.** Build an integer, bit-exact Python model of your arithmetic over ALL 3,133,452 x: worst |err|/tol
   below 1 and min margin, so that eps follows. Optimize the table, rounding and truncation choices on this model (an LP over the
   rotation angles, as the public did, is allowed).
3. **Build** with a reproducible generator script (kickmix), check exactly (basis cleanup on all x, every HMR outcome or
   symbolically), then run the official verifier on the full domain with `--shots-per-x 1 --batch-size 1022` at >= 2 salts (Modal
   via bundle/vqcc_modal.py if available; otherwise locally with small workers).
4. **Deliver.** At the TOP of REPORT.md write `CANDIDATE READY: <path to invsqrt.kmb> cost <x> (Q <q>, C <c>)`. Put the kmb, the
   generator, the verifier JSONs and PROVENANCE.md (sha256, design summary) in out/candidates/<name>/.
   Also deliver a **priced paper design** even when it is not built yet; the lead may assign the build to someone else.
- Rigor: exact for every x and every measurement outcome, never salt-dependent, never exploiting a verifier gap. Grade every claim
  as estimate / partial-check / official-verify.
- Other qubit-reduction lines run in parallel. Do not duplicate them, but borrow freely from their REPORTs if the lead shares them:
  - Sol-A: qubit-lean redesign of the public datapath, target Q56;
  - inv-arch: streamed in-place polynomial evaluator, target Q~42;
  - Sol-B: Q reductions inside the Syed datapath;
  - invq-a: narrow Horner datapath with coefficient-at-a-time lookups;
  - invq-b: phase-additive term-by-term streaming;
  - invq-c: exponent/normalization handling without a wide de-normalization;
  - invq-d: rotations-for-qubits trade;
  - invq-e: digit-recurrence / iterative algorithms.
