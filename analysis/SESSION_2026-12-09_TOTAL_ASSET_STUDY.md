# 2026-12-09 session — total-asset study, the record arithmetic, and the one open lever

Branch: `arena/b7ce44be-google-verifiable-quantum-circ` (from `main` @ `8497d38`).

This document studies **every asset in the repository** — 30 workflows, 40 modules in
`src/vqcc/` (≈27 k lines), the three optimizers, 450 unit/integration tests, all prior
`analysis/*.md` conclusions, `probe/kaggle_state.json`, `state/best_submission.json`,
`analysis/SCORE_LEDGER.{json,md}`, the release inventory — and re-derives the record
arithmetic from the competition's published scoring code rather than from prior prose.
It then states precisely which of the remaining levers is still open, what it is worth,
and what this session executes.

Nothing here claims a score. The only admissible record evidence is a Kaggle
`COMPLETE` `publicScore > 35.60678` returned for a verified archive.

---

## 1. Verified state at session start (Kaggle-backed)

| quantity | value | evidence |
| :--- | ---: | :--- |
| best Kaggle `publicScore` on this account | `33.62520` | refs `59500120`, `59502377`, `59525514`, `59525614`, `59526230`, `59526421`, `59526548` (all `COMPLETE`) |
| best local worst-salt GM | `33.62501924877879` | releases `arena-38c9c78a3a5d`, `record-dec6310efcbc`, 4/4 salts PASS |
| live #1 on the leaderboard | `35.60678` (Entangled Team, 2026-12-08T01:49Z) | probe 2026-12-09T11:41Z |
| own submissions used 2026-12-08 (UTC) | `5/5` | probe `my_submissions.today_count` |
| own submission quota 2026-12-09 (UTC) | **`0/5` used at session start** | 2026-12-08 is the last day with records |

## 2. The exact arithmetic of the target

```
GM   = ( REF_inv/C_inv · REF_dqi/C_dqi · REF_dft/C_dft )^(1/3)
C_inv = Q · (T_CCX + (T_T + n_rot(0.56 log2(1/ε) + 5.3))/4)
C_dqi = R(ε₊) · Q² · T
C_dft = λ_eff · T_total · Q_total,      λ_eff = sqrt(E_gap (2Λ − E_gap))
```

Incumbent measured triple (`analysis/PER_TASK_BREAKDOWN.md`, re-verified here):

| task | cost | ratio `REF/cost` |
| :--- | ---: | ---: |
| `invsqrt` | `60,127.79` | `34.5393` |
| `dqi` | `3.0503e11` | `80.1215` |
| `dfthcsos` | `2.4426e8` | `13.7378` |
| **GM** | | **`33.62485`** (Kaggle `33.62520`, local worst-salt `33.62502`) |

To reach `35.60678` the **cost product must shrink by `×0.8421`** (`−15.79 %`), or
equivalently the GM multiplier must be `1.05893×`. Equivalently, one task alone:

| task | cost must fall to | i.e. |
| :--- | ---: | ---: |
| `invsqrt` | `50,636` | `−15.8 %` |
| `dqi` | `2.569e11` | `−15.8 %` |
| `dfthcsos` | `2.057e8` | `−15.8 %` |

## 3. Why every published lever is closed (re-verified from source, not prose)

| lever | mechanism | verdict |
| :--- | :--- | :--- |
| public-artefact recombination | the 10 highest-scoring kernels deduplicate to **one** `invsqrt` + **one** `dqi` + **two** `dfthcsos` npz | the frontier *is* our archive; `1×1×2` space, max `33.62521` |
| `dqi` `R(ε₊)` | zero failed shots → Clopper-Pearson floor `1.191260`; one failure is `−0.05` GM | no headroom (floor) |
| `dqi` `T` | live-interval cancellation already applied; verifier `T` unchanged at `316,116` | ~0 |
| `dqi` `Q` | 900 = 840 syndrome + 60 ancillas; `Q²` pay-off but no renumbering headroom without a new layout | `−8 %` cost needs `Q→864`, i.e. a rewritten decoder |
| `invsqrt` compact family | measured `Q=40`, `34,170` Toffoli-like → `22.73×` **worse** than the frontier (`analysis/COMPACT_PROBE.json`) | closed, measured |
| `invsqrt` rotation retune | 33 rotations = `235.8` of `1,670.2` Toffoli-equivalents; minimax LP gain `4e-6` | ~0 |
| `dfthcsos` weight refit | `error_1 = error_2 = 0.0199999999` against a `0.020` wall, `E_gap` `8e-8` above its floor | closed, measured |
| `dfthcsos` `H2_I` family | `Λ = 282.4` is `5.76×` its `49.0` floor but `lambda_h2` is quadratic in the same one-norms that produce `error_2`; every feasible `H2_I` move raises `λ_eff` | closed, measured (`RECORD_CEILING_PROOF`) |
| `dfthcsos` compaction `(R,B,C)` | the shape model prices `(1,96,36)` at `T·Q = 3.69e6` vs `5.21e6`, but `error_1` is a rank-restricted fit: `R·B = 96 < 76+…` bases cannot reach `0.020`; warm-started compact refits measured `error_1 ≈ 0.09` | closed, measured (round-5 + `dfth_feasibility`) |

## 4. The one lever that is *not* closed: the ANGLE loader (`T_total`)

This is the only quantity in the whole metric that has never been re-synthesised on the
incumbent archive, and the arithmetic says it alone can close the gap.

Decomposing the incumbent `T_total = 12,870` with the verifier's own `SpinFreeData_V1`
shape model (`(R,B,C) = (9,127,45)`, `brot = 7`, `J = 11`):

| component | Toffoli | share |
| :--- | ---: | ---: |
| `outer_state_prep` | `335` | 2.6 % |
| `inner_state_prep` | `4,137` | 32.1 % |
| `givens_rotations` (`2(N−1)(2·brot−1)`) | `1,950` | 15.2 % |
| **ANGLE family, both passes** | **`6,448`** | **50.1 %** |
| **`T_total`** | **`12,870`** | |

So **half of `T_total` is the price of synthesising 15 `angle_k_*` loading circuits** —
`3,224` Toffoli-like gates per forward pass for 75 word outputs of 10 bits, i.e.
`≈ 43` Toffolis per (word, bit) pair. A **bilinear-ANF / linear-predictor synthesis** of
the same word table can be strictly cheaper: `W = F(U)` where `U` holds `RB/N = 15`
7-bit vectors, so every output bit is a degree-≤14 Boolean function of 105 inputs with
strong linear structure (`src/vqcc/optimizers/dfthcsos_opt.py::synthesize_anf_table`).

**Sensitive quantity.** Score contribution of `dfthcsos` alone:

```
GM(f) = 33.62485 · (0.5(1−f) + 0.5)^(-1/3)        f = the fractional cut in ANGLE Toffolis
```

| ANGLE cut `f` | `T_total` | `dfthcsos` ratio | **GM** |
| ---: | ---: | ---: | ---: |
| 0 % (incumbent) | 12,870 | 13.738 | **33.625** |
| 50 % | 9,646 | 18.330 | 37.53 |
| 31.7 % | 10,826 | 16.331 | **35.607** ← target |
| 25 % | 11,258 | 15.705 | 35.08 |

**A `−31.7 %` reduction of the ANGLE Toffolis is exactly the record, holding `invsqrt`,
`dqi`, `λ_eff`, `Q_total` and every acceptance gate untouched.** That is the highest-value
open question in this repository and this session measures it.

### 4.1 The correctness requirement is *bitwise*, which makes this tractable

`dfthcsos` verifies the ANGLE family by simulating it and **recovering the word table**:

```
words  = recover_words_from_circuits(circuits)      # must equal the stored angle_words
U      = reconstruct_u_vectors(words / 2^(brot−1), tree_edges)
metrics = evaluate_words(inputs, words, tree, brot) # error_1, error_2, Λ, E_gap, λ_eff
```

Because the metric is evaluated from the **recovered words**, a re-synthesised loader has
to reproduce the table **bit-exactly** — and nothing else. It needs no new fit, no new
`error_1`, no new `Λ`: the acceptance vector is invariant under any bit-exact rewrite.
The only costs that move are `angles_toffoli` (and `angles_qubits`, which `Q_total`
reads). This is a pure compiler problem with an exact oracle:

```
read  angle_words            (75 × 10 bits, stored in every submission.npz)
emit  a circuit family       realising U ↦ (angle_words ∘ U)
check recover_words(...) == words
price operation_statistics().num_toffoli_like for the forward + reverse passes
```

### 4.2 What this session ships

1. `src/vqcc/angle_synth.py` — a **pure-NumPy** ANGLE-table synthesiser and exact static
   pricer (no `kickmix` required): GF(2) linear-basis reduction, bilinear ANF factoring of
   every output bit into `u^T A u + ℓ·u + c`, Toffoli/MCX costing, and a ranked plan
   against the incumbent's measured `3,224` per pass. It also *parses the emitted circuit
   back to a word table* so any candidate can be proven bit-exact **without a simulator**.
2. `src/vqcc/angle_measure.py` — the Actions-side measurement: resolve + download the best
   verified release, unpack `dfthcsos/`, decode the real word table, run the synthesiser,
   emit the cheapest candidate family with `kickmix.CircuitBuilder`, prove bit-equality
   with `recover_words_from_circuits`, price both passes, and score the projected GM.
3. `src/vqcc/record_round.py` — the round runner: measure → (if a verified improvement
   exists) assemble → multi-salt verify → **always submit** → record.
4. `.github/workflows/final_push.yml` — one dispatchable workflow that runs the above and
   **commits every report to this branch** (Actions logs are not reachable from the
   sandbox, so all evidence must land in git).
5. `tests/test_angle_synth.py` — pins the synthesizer against brute-force evaluation of
   every output bit on real-shaped random tables, and pins the bit-exact contract.

Reports land in `analysis/ANGLE_SYNTH.{json,md}` and, when a build exists,
`artifacts/verification_summary.json` + a Release with `submission.zip`.

## 5. Submission policy for this session

The operator instruction is explicit: **always submit the highest-scoring
`submission.zip`**. The pipeline therefore submits in both branches of the above:

* if the ANGLE re-synthesis verifies cheaper **and** passes all four salts, that archive is
  submitted (this is the only path to `> 35.60678`);
* otherwise the best *verified* archive is submitted, and its Kaggle score is recorded
  truthfully. No score above `33.62520` is claimed unless Kaggle returns it.

Daily quota is `5/UTC-day`; the 2026-12-09 window is untouched at session start.
