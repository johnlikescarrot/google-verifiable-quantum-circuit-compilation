# VQCC cost model & verifier behavior (working notes)

Synthesized from the competition overview, the companion paper (arXiv:2610.23832), and public
community recon (allu0786ansari working repo `docs/02_verifiers_findings.md`, accessed 2026-12-04).
The official `verifiers/` code in the competition data is the authoritative spec; we will pull it
via the Kaggle download workflow once credentials are available.

## Global
- Score = geomean over 3 tasks of `baseline_cost / our_cost`. Higher is better.
- Q = `circuit.num_qubits` (every qubit incl. inputs). Classical bits are free.
- Toffolis = mean per shot of CCX/CCZ/CSWAP **actually executed** (classical-conditioned gates
  count only on shots where they fire). Dead gates cost nothing.
- Seeds = SHA-256 of circuit (or whole dfthcsos submission) merged with a secret salt on the LB
  (Fiat–Shamir). No overfitting; circuits must be genuinely correct on the weighted input domain.

## invsqrt (Fusion Energy)
- Cost = Q × C, C = Toffolis + T/4. Only register `x` (22 qubits) allowed; all scratch must end 0.
- Every x in [1, 3,133,452], 64 shots each. Pass iff |phase error| ≤ 2⁻²⁴/√x turns (mod 1).
- Z_POW allowed: Clifford angles free; T costs 1 T; other angles cost 0.56·log2(1/ε)+5.3 T,
  ε = π·min_margin / n_rot (min_margin = worst tolerance-minus-error over x).
- Baseline: Q=260, 7,735 Toffolis, 1 T, 37 rotations → **2,076,774**.
- Public frontier `19ac00a3` (Aaron Flouro + Elias Shieh deferred phase repair): 36 qubits,
  1,762 static Toffolis, 1,433.25 executed/shot, cost ≈ 60,127.79 → ratio ≈ **34.54**.
  kozykappa audit: only 48 dead Toffolis; rotation minimax leaves ~0.00014. Tight.

## dqi (Combinatorial Optimization)
- Cost = R(ε₊) × Q² × T. Registers S0..S69 (quantum, 12b), E0..E4094 (classical, 12b). No Z_POW.
- 0 failures → ε₊ = 8.66e-4, R = 1.19. Must have ε₊ < 1/16.
- Baseline: Q=1,893, T=5,725,093 mean → **≈2.44e13**.
- GF(2¹²) multiplies ≈ 59% of all Toffolis; EEA runs full 73-position sweep on all 222 iterations.
- Older public frontier: 891 qubits, 396,922 Toffolis → ratio 65.11.
- 33.62 frontier `3fb3bafb`: 900 qubits, "The Loose Goose" six-anchor selector + goodpjw2008
  commuting-CX draw. "Fused DQI" is an active improvement front.

## dfthcsos (Quantum Chemistry, FeMoCo)
- Cost = λ_eff × T_total × Q_total; λ_eff = E_gap·(2Λ − E_gap). ANGLE circuits ≤ 128 qubits.
- Accuracy gates: error_1 ≤ 20 mHa, error_2 ≤ 20 mHa, Λ > 49.0 Ha, E_gap > 3.914898 Ha.
- Baseline: λ_eff 49.301, T_total 93,237, Q_total 730 → **3,355,599,588**.
  shape R,B,C=65,60,60; brot=12; J=8; K=10 QROM circuits over L=3,976 addresses.
- T_total = angle circuits (85%, fwd+rev) + outer/inner state prep + Givens.
- Q_total = 90 + J·brot + max(544 state-prep temp, angle temp). Angle workspace free up to 128 cap.
- QROM break-early: constant-delta segments cost 0 Toffolis; row order within (ρ,b) is free to sort.
- Naive re-rounding 12→11 bits fails accuracy 70×; words must be re-optimized at target precision.
- 33.62 frontier: 15 loaders (3,225 Toffolis/pass) + weight refit `27ee56ef`; ratio ≈ 17.
  Active fronts: "One-Norm Kink Refit", "Chemistry Refit", loader re-synthesis.

## Frontier composition (33.62344 public)
- invsqrt ratio ≈ 34.54, dqi ratio ≈ 65, chemistry ratio ≈ 17 → geomean ≈ 33.62.
- To beat 35.26648 need product of ratios > 35.26648³ ≈ 43,862 vs current ≈ 38,012 → **+15.4%**.
- The scored archive is 151,341,059 bytes, 18 members, in ozertuu "SOTA Apex" V106 notebook output.
