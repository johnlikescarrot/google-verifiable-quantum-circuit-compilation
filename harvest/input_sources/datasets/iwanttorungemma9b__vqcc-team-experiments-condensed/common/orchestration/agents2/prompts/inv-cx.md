## Mission inv-cx (task invsqrt): lower the official invsqrt cost below 97,746.90 (target ≤ 97,050)
Start from /home/user/work/bundle/public_best/invsqrt.kmb (public best, by yoyobar lineage; dump it to text with kickmix
`Circuit.to_file(path, format='kmx')` to study it). Cost = Q × (Toff + T/4), Q = 62. Exchange rates: 1 qubit = 1.6 % = 25.4
Toffoli-equivalents; one non-Clifford rotation ≈ 28.76 T ≈ 7.2 Toffoli-eq at the current eps.
Levers, in priority order:
1. Rotation-synthesis margin. The verifier sets eps = pi·min_margin/n_rot with min_margin = min over x of (tol(x) − |err(x)|)
   (turns); T per rotation = 0.56·log2(1/eps) + 5.3. Now min_margin ≈ 3.18e-12 turns, set by ONE region (x = 161, |err|/tol =
   0.99932), while tol(max_x) = 3.37e-11. Raising min_margin ×F saves 0.56·log2(F)·41/4 Toffoli-eq (F = 4 → 11.5 = 0.73 %).
   The final phase is affine in the 41 rotation angles: theta(x) = theta0(x) + Σ_r a_r·z_r(x) with z_r(x) ∈ {0,1} the value of the
   rotated qubit. Extract z_r(x) for all x (e.g. a copy of the circuit with dyadic probe angles 2^-(k+r) and exact phase readout
   via `sim.read_shot_phase`, 1 shot per x; check determinism over HMR outcomes), then solve an LP (cutting planes over the
   ~3.1 M x values) that maximizes the min absolute margin over the existing rotation angles (keep Clifford/T angles fixed).
   Also consider fixing the few worst x by tiny arithmetic changes, or dropping the last rotations if margin allows.
2. Fewer rotations (41): coarser bits as T/Clifford, merged rotations, different phase-application scheme — each saves ≈ 7.2.
3. Toffoli reductions (mean 1281.5 vs max 1475 — measurement-based uncomputation), and a qubit reduction 62 → 61 (worth 25.4).
Deliver verified candidates as described in the briefing (several salts; `--shots-per-x 1`/2 full-x sweeps; the lead runs 200 M).
