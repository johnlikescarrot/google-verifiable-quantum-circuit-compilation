## Mission invq-H (task invsqrt): cut the HIGH-PHASE / intermediate-decode peaks (61-62 -> <= 52) on the Syed base
After the lookup, the Syed/public circuit keeps 35 lookup functions live, and peaks again at:
- 15,270-18,822: the high-phase stream, about 30 peak intervals at rank 62-63;
- 18,340: the intermediate output decode (62 live).
The lookup peak (invq-L) and the outer product (invq-d column streaming) are handled by other lines.
- Bundle: inv_best/, inv_solb/analysis (REGISTER_LIVENESS.md: 15,270 = 58 live, 15,640 = 61, 18,340 = 62, 20,599 = 54;
  q50/q51/q40/q57/q41/q25/q26 = high-intercept bits; q28 = streamed phase wire), sol_decomp/ (ARCHITECTURE.md, numeric_model.py).
- Ideas, your judgement wins:
  - phase the high intercept straight from the address-only functions (phase is additive), so the decoded intercept copy is
    never needed;
  - stream the intermediate decode in pieces;
  - recompute instead of retaining;
  - re-route the exponent-dependent rotations with swap networks on single bits rather than words;
  - fold the 15 high-phase rotations into fewer wires.
- Map the live set at every peak start to logical values (Sol-B's partition is a good start). Design a replacement stage with an
  exact interface to the inner arithmetic at boundary 20,599. Price it per width target W in 52..61 (Pareto table: W, delta
  Toffoli, delta rotations) and build the best W <= 54 module with exact checks on all x and all HMR outcomes.
Target: W <= 52 at <= +40 mean Toffoli-eq. Deliver the module, the price and a splice recipe.
