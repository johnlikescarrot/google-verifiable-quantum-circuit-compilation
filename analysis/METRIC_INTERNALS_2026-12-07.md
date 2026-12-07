# Metric internals — exact scoring semantics (2026-12-07)

Source: the hosts' published metric notebook (`kaggle.com/code/metric/google-quantum-ai-metric`,
Apache-2.0, read 2026-12-07) cross-checked against the official verifier sources shipped in the
competition data (`verifiers/invsqrt/verify_submission_invsqrt.py`, `verifiers/dqi/verify_submission_dqi.py`,
`verifiers/dfthcsos/verify.py`, `verifiers/dfthcsos/scoreinfra/*`, Apache-2.0 mirrors). This document
records only semantics that those sources state directly.

## 1. Top-level score

* The orchestrator scores two leaderboard splits. Each split has one row per benchmark with a
  secret `seed_salt` (≥ 32 chars) and the `baseline_cost` its reference submission scored under
  that salt.
* `generate_standard_submission` verifies every benchmark **once per split**, in randomised order
  so failure timing cannot reveal which split failed. Each benchmark returns a `cost` (lower is
  better); `score()` returns `GM = (∏ baseline_cost / cost)^(1/3)` over the rows.
* A failed verification of any benchmark raises `ParticipantVisibleError` → the whole submission
  fails (0), matching the "one failed task zeros the submission" question in discussion 764874.
* `verification_shot_divisor` exists **for testing only** and must stay 1 on Kaggle; it divides
  the dqi and dfthcsos shot counts (not invsqrt) and changes their costs.

## 2. Salt seeding (why byte-level re-draws exist)

Each verifier merges its `--salt` with the **SHA-256 of the submitted file's bytes** to seed the
shot draws (`HMR`/`R` outcomes in `km.Simulator`). Consequences, publicly confirmed in
goodpjw2008's *Past the One-Norm Kink* notebook:

* Semantically identical circuits with different bytes (e.g. one swapped pair of commuting CX)
  face a different test draw. The public frontier's DQI `0af13d33` is exactly such a re-draw of
  Konrad's `3fb3bafb` (8 bytes differ).
* DQI cost carries the repetition factor `R(ε₊)`, a one-sided Clopper-Pearson bound from the
  failed shots; one failed shot in 102,400 costs ≈ 0.05 GM. With 0 failed shots the factor sits at
  its floor `R(1 − δ^(1/102400)) ≈ 1.191260`.
* Mean Toffoli-per-shot counts also fluctuate slightly between draws, worth ±3e-5 GM. The private
  board draws again, so draw luck does not transfer; only expected (0-failure, low-mean-T)
  behaviour does.

## 3. Benchmark I — `invsqrt` (verify_submission_invsqrt.py)

* Instance: `n_p = 10`, `width = 22`, `max_x = 3 (2^10 − 2)^2 = 3,133,452`, `β = 1`,
  `precision_bits = 24`, `shots_per_x = 64` (≈ 2·10^8 shots).
* Acceptance per shot `x`: `x` register restored, all scratch back to `|0>`, tracked phase within
  `tol(x) = 2^-24 / sqrt(x)` turns of `β/√x` (mod 1), compared in 2^-64-turn fixed point.
* Cost: `score = Q · C`, `C = Toffolis + T/4`, `Q = circuit.num_qubits`.
  * Toffoli-like = `CCX`, `CCZ`, `CSWAP` mean per shot.
  * `Z_POW`: Clifford angles free; T angles cost 1 T; any other angle costs
    `0.56 log2(1/eps) + 5.3` T with **one shared eps** chosen as the largest that fits the
    residual tolerance `2π min_x (tol(x) − |error(x)|)`, split evenly across `n_rot` rotations
    (worst case `n_rot · 2 eps` radians).
* Only the register `x` (22 named qubits) may exist besides scratch; scratch must be clean.

## 4. Benchmark II — `dqi`

* `ProblemSpecDQI.benchmark_instance(num_shots = 102,400)` (`DEFAULT_NUM_SHOTS`; batches of
  `DEFAULT_BATCH_SIZE`), RS(4095, 4025) over GF(2^12): syndrome `S` (840 bits) must be restored.
* Cost `R(ε₊) · Q² · T` with `R(ε) = ln 2 − ln(1/(2 + 2ε))`-family repetition factor and `ε₊`
  the one-sided upper confidence bound of the shot failure rate (0 failed shots → floor
  ≈ 1.191260). `eps_+ < 1/16` acceptance; `Z_POW` is forbidden in dqi submissions.

## 5. Benchmark III — `dfthcsos` (verify.py + scoreinfra)

* `score = lambda_eff · T_total · Q_total`, all from the submission's **factorization + word
  table + ANGLE family**; the reference integrals are fixed (FeMoCo76o113e, N = 76, the shipped
  `FeMoCo76o113e.fcidump`), and the shift `(S, beta_1)` is fixed (`FeMoCo76o113e.fixed_shifts.npz`).
* Metrics (`scoreinfra/dfthc_math.py`, matched exactly by `vqcc.optimizers.dfthcsos_opt.DFTHCModel`):
  * `error_1 = ||h1p_qrom − h1p||` (eigenvalues of `h1'` quantised onto the word-table basis),
    `error_2` = two-body residual Frobenius norm; acceptance **`< 0.020` each** (20 mHa, Qaggle
    Eq. 48), equality fails.
  * `Lambda = lambda_h1 + lambda_h2` (LCU one-norms), acceptance **`> 49.0`**, equality fails.
  * `E_gap = energy_upper − E_SOS`, acceptance **`> 3.914898` Ha**, equality fails.
  * `lambda_eff = sqrt(E_gap · (2 Lambda − E_gap))` — the score factor, no separate floor.
  * `energy_upper` is a verifier constant (`UPPER_ENERGY`, −22140.27335 Ha per discussion 764874).
* `T_total = angles_toffoli + outer_state_prep + inner_state_prep + givens_rotations`
  (`SpinFreeData_V1`, `chi = KEEP_BITS = 10`, `beta = brot`, shapes `(R, B, C, N)`):
  * `angles_toffoli` = **mean Toffoli-like gates per shot** of the ANGLE_k family over the
    forward `U_T` and reverse `U_T†` passes (kickmix simulation via
    `recover_words_from_circuits`) — so loader synthesis quality is directly priced.
  * `givens_rotations = 2 (N − 1) (2·brot − 1)`.
* `Q_total = outer_persistent + inner_persistent + max(outer_temporary, inner_temporary, angles_temporary)`
  with `angles_persistent = batch_size · brot` and `angles_selection_qubits = |selection|`;
  ANGLE workspace is shared with the state preparations (the ANGLE family runs sequentially).
* Hard acceptance: every ANGLE_k circuit `num_qubits <= QUBIT_CAP = 128`; the npz must hold
  exactly `U (R,B,N)`, `W (R,B,C)`, `H2_I (R,C)`, `H1_I (scalar)`, `Hsym_lower (2926,)`,
  `tree_edges (75, 2)` with `npz` arrays ≤ `MAX_NPZ_BYTES = 2^26` bytes, .npy format 1.0 only;
  parents in `tree_edges` listed before children.
* `circuit.num_registers` limits: invsqrt 1, dqi `n + m` (= 77), dfthcsos `QUBIT_CAP`;
  qubit/bit ids must stay `< 2^30/1536`.

## 6. Consequences for optimisation

1. **dfthcsos product, not λ_eff alone**: a candidate shape `(R, B, C)` changes `T_total` and
   `Q_total` through `SpinFreeData_V1`; acceptance of any refactorization must compare the full
   product `λ_eff · T · Q` (our build already scores candidates with the verifier cost).
2. **The loader is priced by mean per-shot Toffolis**; dead-word alignment and ANF/linear-predictor
   compression translate directly into cost.
3. **invsqrt**: the single shared rotation `eps` couples all rotations — dropping a rotation
   raises the synthesis precision budget of the rest; greedy dropping + minimax LP re-tuning
   (already implemented) is the correct local move.
4. **dqi**: zero failed shots across salts is worth more than any T micro-gain (a single failure
   ≈ 0.05 GM); byte-level re-draws only resample the same distribution.
