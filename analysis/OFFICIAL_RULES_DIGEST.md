# Official rules, verifier behaviour and score mechanics — digest

Compiled from the competition's own files (the `verifiers/` tree and
`kickmix` bundle fetched by `vqcc.kaggle_client.COMPETITION_ESSENTIAL_FILES`)
and from this repository's transcriptions of them
(`score_model.py`, `dfth_cost.py`, `dfth_lambda.py`, `metric_sensitivity.py`).
Every formula below is the grader's, not a model of it: `score_model`
reproduces all three official costs from the verifiers' measured counters to
`<= 1.3e-6` relative, and `metric_sensitivity` matches `dfthc_math.py` at zero
relative error.

---

## 1. What is submitted

`submission.zip` — a single archive with exactly these members (no extra files,
no directory entries; `pack_submission_zip` enforces the member set and a CRC
re-read):

```
invsqrt.kmb                       kickmix v2 circuit (Q qubits, ops stream)
dqi.kmb                           kickmix v2 circuit
dfthcsos/submission.npz           U (N + R*B, N), W (R, B, C), H2_I (R, C),
                                  H1_I, Hsym_lower (N(N+1)/2), tree_edges (N-1, 2)
dfthcsos/angle_k_<n>.kmb          one ANGLE circuit per tree edge, n = 1..N-1
```

`N = 76` (FeMoCo, 76 spatial orbitals), so a complete `dfthcsos` family has
`75` angle circuits. `kickmix` v2 `.kmb` layout: magic
`d750c7d5c329d326e3cc9f6834f2b8bf`, a header with `num_qubits` / `num_bits` /
`num_ops`, then an ops stream. `Q` is the circuit's declared width; only qubits
that are actually allocated count.

---

## 2. The three benchmarks and their exact costs

```text
GM = ( REF_invsqrt / C_invsqrt · REF_dqi / C_dqi · REF_dfthcsos / C_dfthcsos ) ** (1/3)

REF_invsqrt  = 2,076,774.233715282
REF_dqi      = 24,439,463,583,672.93
REF_dfthcsos = 3,355,599,588.3155365
```

### 2.1 `invsqrt` — `C = Q · (T_ccx + T_total / 4)`

* `T_ccx` = number of Toffoli-like operations (`CCX`, `CCZ`, `CSWAP`) **executed
  per shot** (`OperationStatistics.num_toffoli_like`), i.e. the mean over all
  shots, not a static gate count.
* `T_total` = `T`-like count, but each *rotation* is priced at
  `0.56·log2(1/ε) + 5.3` synthesis `T`'s instead of its `Z_POW`, where

  ```text
  ε = π · min_margin_units / 2**64 / n_rot
  ```

  and `min_margin_units` is the smallest distance (in `2**-64` turns) between any
  requested rotation angle and the closest dyadic multiple, over the whole
  circuit. **One ε for all `n_rot` rotations** — so adding a rotation shrinks
  every rotation's budget, and removing one helps twice.
* Division by `4` = `T_PER_TOFFOLI`, the exchange rate between the two units.

### 2.2 `dqi` — `C = R(ε₊) · Q² · T`

```text
R(ε)   = ln 2 / −ln( 1/2 + 2·√ε )          (repetition factor)
ε₊     = one-sided Clopper–Pearson upper bound at δ = 2**−128, n = 102,400 shots
```

* The decoder's syndrome must be **restored** (`S` bit-identical at the end) and
  the circuit must contain **no `Z_POW`** — any un-managed rotation is rejected.
* `Q` enters **squared** and `T` linearly, so qubits are worth twice their face
  value.
* `ε₊` is *strictly increasing* in the number of failed shots: `0 → 8.660587e−4`
  (`R = 1.191260`), `1 → 9.104198e−4` (`R = 1.196731`). Zero failures is
  strictly optimal and `R` is already at its floor.

### 2.3 `dfthcsos` — `C = λ_eff · T_total · Q_total`

```text
λ_eff      = sqrt( E_gap · (2·Λ − E_gap) ),   0 < E_gap ≤ 2Λ
Λ          = λ_h1 + λ_h2
λ_h1       = Σ_j |λ_j|                       (eigenvalues of h1′)
λ_h2       = 1/4 · Σ_x ( Σ_b |w_bx| + |H2_I,x| )²
E_SOS      = ecore − η·β₁ − (λ_h1 − Σ_j λ_j) − 1/2 · Σ_x W_x²
W_x        = H2_I,x − Σ_b w_bx
E_gap      = E_upper − E_SOS

T_total    = angles_toffoli + outer_prep + inner_prep + 2·(N−1)·(2·brot − 1)
Q_total    = outer_persistent + inner_persistent + J·brot
             + max(outer_temp, inner_temp, angles_temp),   J = ceil(75 / brot)
```

`(R, B, C)`, `brot`, `N = 76` and `χ = 10` are read by
`scoreinfra/costs_prepare.py`; the accuracy side (`error_1`, `error_2`, `Λ`,
`E_gap`) is computed by `scoreinfra/dfthc_math.py` from `U`, `W`, `H2_I` and the
reconstructed ANGLE words.

---

## 3. Acceptance gates (a violation rejects the task)

| Task | Gate | Slack in the incumbent |
| :--- | :--- | :--- |
| `invsqrt` | `x` register width `22`, scratch returned clean, `max_rel_err ≤ 2**−24 / √x` over the sampled `x`, `ε > 0` | rotation LP at equioscillation, `+4e−6` |
| `dqi` | syndrome restored, no `Z_POW`, `ε₊ < 1/16`, zero failed shots in practice | `R = 1.191260` (floor) |
| `dfthcsos` | `max_k Q ≤ 128`, `error_1 < 0.020`, `error_2 < 0.020`, `Λ > 49.0`, `E_gap > 3.914898` | `error_1 = error_2 = 0.0199999999`; `E_gap` `+8e−8`; `Λ = 282.4` (`×5.76`) |

The repository keeps a **stricter** self-imposed margin
(`error_1, error_2 ≤ 0.0199999`, `Λ ≥ 49.00001`, `E_gap ≥ 3.91489800001`) for
archives it *synthesises*, and records the official PASS separately
(`margin_buffer_ok`) for frozen public artifacts — a distinction that once cost
5 of 5 `dfthcsos` candidates (`FRONTIER_ANALYSIS_2026-12-08.md` §3).

---

## 4. Salts — why every archive is verified four times

The verifier takes `--salt <seed>`. The salt changes the random draws used by
the benchmarking (sampled `x` values for `invsqrt`, simulation shots for `dqi`,
sample selection for `dfthcsos`), so a cost measured under one salt is a
*sample* of the score. Kaggle grades with a private, unpublished salt.

This repository therefore:

1. verifies every candidate on `["", "private-1", "private-2", "private-3"]`;
2. ranks candidates by the **worst** salt's GM (then by the default salt), which
   is the minimax position against an unknown grading seed;
3. refuses to submit unless `all_salts_pass` is true for the exact
   `submission_zip_sha256` being uploaded.

Measured salt sensitivity on the frontier portfolio: worst-salt GM
`33.62501925` vs default-salt `33.62501925` — i.e. the frontier is salt-stable to
`< 1e−9`, which is why `33.62520` reproduced on nine separate Kaggle refs.

---

## 5. Submission mechanics

| Rule | Value | Consequence |
| :--- | :--- | :--- |
| daily quota | `5` per UTC day, account-wide | the account is shared by every session; the guard reserves 2 slots unless the candidate clears `35.60678` or `Δ ≥ 0.005` |
| archive size | `submission.zip` of ~151 MB (`dqi.kmb` alone ~96 MB) | never committed to git; published as a Release asset (`< 100 MB` git limit is why) |
| grading latency | minutes to ~45 min | every upload is polled to a terminal status before a score is recorded |
| public vs private | the leaderboard shows the public split | a public `33.62520` is evidence of the *public* component only; the private rank is what decides prizes |

---

## 6. What moves the score, exactly

`GM` is a product, so `d(log GM)/d(log C_task) = −1/3` for every task. With the
incumbent costs:

| Task | Cost | REF/cost | Share of `log GM` |
| :--- | ---: | ---: | ---: |
| `invsqrt` | 60,127.79 | 34.539 | `+1.1803` |
| `dqi` | 3.05027e11 | 80.122 | `+1.4604` |
| `dfthcsos` | 2.44259e8 | 13.738 | `+0.8727` |

Required to reach `35.60678`: `×1.05893` in GM ⇒ **cost product × 0.84215**
(−15.78 %), i.e. **−5.57 % on all three** or **−15.78 % on one**:

```text
invsqrt : 60,127.79  -> 50,636.34    (Q=36 ⇒ C: 1670.2 -> 1406.6)
dqi     : 3.05027e11 -> 2.56877e11   (Q: 900 -> 825.9 at fixed T)
dfthcsos: 2.44259e8  -> 2.05702e8    (λ_eff: 46.8615 -> 39.4644)
```

Local derivatives worth quoting in any design discussion:

```text
dλ_eff/dE_gap   = +5.943     (E_gap is 8e−8 above its floor: raising it is *bad*)
dλ_eff/dΛ       = +0.0835    (Λ must FALL to 200.87 for the record)
dλ_eff/dΣ W²    = −5.943     (shrinking the weights raises λ_eff at this operating point)
```

---

## 7. The "verifiable" half of the competition

The competition name is literal: each task is graded by re-executing the
submitted circuit/state with the official `kickmix` simulator and checking both
the *resource counts* and the *semantics*:

* `invsqrt`: samples `x`, runs the circuit, compares each amplitude against
  `1/√x` at `2**−24/√x`, and requires the scratch registers to return to zero
  (a dirty ancilla is a rejection, not a cost).
* `dqi`: simulates 102,400 shots of the decoder against a reference decoder,
  requires zero mismatches and requires the syndrome register to be restored.
* `dfthcsos`: rebuilds the ANGLE word table from the submitted circuits (so the
  words must belong to the circuits), recomputes `h1′`/`h2′` from `U`, `W`,
  `H2_I`, and checks `error_1`, `error_2`, `Λ`, `E_gap` and the per-circuit
  qubit cap.

Consequences that repeatedly decided this repository's design space:

1. **A cheap circuit that is not semantically identical is worthless.** The
   `dfthcsos` `brot < 7` lever saves ~3 % of `T·Q` but changes the recovered
   words, and the verifier rejects the mismatch (`FRONTIER_STATUS` §3).
2. **Uncomputation is not optional.** `invsqrt`'s scratch-clean rule and `dqi`'s
   syndrome-restore rule prevent "compute and throw away" freebies.
3. **No classical readout exists.** `kickmix` exposes no `Z`-basis
   quantum→classical copy (`hmr` is `X`-basis; `bit_store` writes only Python
   constants under classical control), which is why a "free classical decoder"
   for `dqi` cannot be built (`MECHANISM_AUDIT_2026-12-08.md`).
