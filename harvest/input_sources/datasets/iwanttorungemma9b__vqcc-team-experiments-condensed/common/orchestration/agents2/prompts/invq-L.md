## Mission invq-L (task invsqrt): cut the LOOKUP peak (62 -> <= 52) on the Syed base
The Syed/public circuit's first and longest peak is the shared lookup:
- 23 normalized input/flag wires plus 39 address-only Boolean functions of the 8-bit leaf address are live at once
  (boundary 3,491-14,104, rank 63);
- after it, 35 functions stay live through the high-phase stream.
Everything else (the outer product: invq-d column streaming, local Q52) is being cut elsewhere, so this peak now decides
whether a sub-56 circuit exists.
- Bundle: inv_best/ (team best, Q62, 96,585.8); inv_solb/ (Sol-B's exact liveness: analysis/REGISTER_LIVENESS.md, OPTIONS.md,
  rank_liveness, lookup_backward.json, tools); sol_decomp/ (decompiled lookup.py, ARCHITECTURE.md).
- Known prices:
  - early HMR + quadratic repair + reload with interval-DP 5-AND reloads costs +17 Toffolis for ONE qubit through the lookup;
  - target-word-only eviction costs +77;
  - an assumed 4-AND reload gives +6 (unbuilt).
Mission:
1. Map which of the 39 functions each consumer needs and WHEN: high-phase stream, inner arithmetic, outer, uncompute.
2. Design a staged lookup. Compute only the functions the next consumer needs, erase them by MBU (exact phase repair), and
   reload later from the 8 address bits.
3. Find the minimum-cost schedule (DP / ILP over erase-reload decisions) for each lookup-stage width target W in 52..61.
   Use the real AND costs of the shared monomial basis.
4. Report the Pareto table (W, delta Toffoli) and build the best W <= 54 module with an exact interface:
   - the same outputs at each consumer boundary, so it can be spliced into the Syed circuit;
   - check it exactly on all addresses and all HMR outcomes.
Target: W <= 52 at <= +60 mean Toffolis. Even W = 58 at +30 is useful as a stepping stone. Deliver the module, the price and a
splice recipe. A full circuit is only needed if all other peaks are also below W; otherwise the lead and Sol-A integrate.
