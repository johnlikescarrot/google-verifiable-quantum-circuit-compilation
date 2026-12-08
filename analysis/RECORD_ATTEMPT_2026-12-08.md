# Record attempt session — 2026-12-08 (UTC), branch `arena/b49434f3-google-verifiable-quantum-circ`

## 1. Authenticated state at session start (Actions probe, 2026-12-08T03:54Z)

| Quantity | Value | Source |
| :--- | :--- | :--- |
| Leaderboard #1 (record to beat) | **`35.60678`** (Entangled Team, submitted 2026-12-08T01:49:55Z) | `probe/kaggle_state.json` (Actions run `47982312048`, `47982234327`) |
| Leaderboard #2 / #3 / #4 | `35.43960` / `35.03188` / `34.18427` | same |
| Our best completed submission | `33.62520` (refs `59482755`, `59500120`, `59501251`, `59502377`, all 2026-12-07) | same |
| Our best local worst-salt GM | `33.62501924877879` (4/4 salts PASS, sha `38c9c78a3a5d…`) | `state/best_submission.json` |
| Submissions used today (UTC 2026-12-08) | `0 of 5` at 03:54Z | same probe |
| Public code frontier | `33.62521` claimed max; top-10 dedupe to 1 `invsqrt` + 1 `dqi` + 2–3 `dfthcsos` artefacts | `analysis/ANALYSIS_REPORT.md` §3 |

The record moved from `35.49916` (2026-12-07 probes) to **`35.60678`** early on
2026-12-08, so every target default in this repository has been updated in this
session (`vqcc.TARGET_GM_SCORE`, `gap_report` CLI default, both workflow
`target_gm` defaults, README).

## 2. Gap arithmetic for the new record (reproduced locally)

```
GM multiplier        = 35.60678 / 33.62502 = 1.058937   (+5.894%)
Cost-product gain    = 1.058937^3           = 1.187437   (+18.744%)
Equal per-task cut   = 1 - 1.187437^(1/3)   =  5.566%   on each of invsqrt/dqi/dfthcsos
Single-task cut      = 1 - 1/1.187437       = 15.785%   if the other two are unchanged
```

Concretely, holding two tasks fixed, one of these must happen:

| Task | Current cost | Required cost | Physical meaning |
| :--- | ---: | ---: | :--- |
| `invsqrt` | `60,127.79` | `<= 50,625` | e.g. `Q 36 -> 30` at equal gates, or −15.8% Toffoli-equivalents |
| `dqi` | `3.0503e11` | `<= 2.5667e11` | e.g. `Q 900 -> 854` (quadratic: `R·Q²·T`) |
| `dfthcsos` | `2.4426e8` | `<= 2.0558e8` | −15.8% of `lambda_eff · T_total · Q_total` |

## 3. Why recombination still cannot reach it (carried forward, re-verified)

`analysis/CAN_RECOMBINATION_BREAK_THE_RECORD.md` and the fresh top-10 manifest
dedupe the ten highest-scoring code entries to a search space of size
`1 (invsqrt) × 1 (dqi) × 2–3 (dfthcsos)`. The best element of that space is the
archive this repository already ships (`33.62502` local / `33.62520` Kaggle).
All cheap levers are empirically saturated (round `47904874968`, `47844209231`):

- `dqi` `R` is at the zero-failure Clopper-Pearson floor `1.191260`;
- `invsqrt` LP margin is at its equioscillation optimum (rotation retune ≈ `4e-6` TEQ);
- `dfthcsos` `error_1/error_2 = 0.0199999999` against the `0.020` wall, `E_gap`/`Lambda` at floors;
- peak-live dqi ancillas = `60` with zero renumbering headroom (lever is gate re-scheduling only).

A `> 35.60678` archive therefore requires **new circuit synthesis for at least two
benchmarks** — not a re-packaging run. This session's pipeline runs re-measure the
frontier with the official verifiers and will submit the best archive that exists.

## 4. Actions executed this session (GitHub Actions only; the sandbox cannot reach Kaggle or Actions blob storage)

| Step | Workflow | Run / ref | Status |
| :--- | :--- | :--- | :--- |
| R1 download of the 10 highest-scoring code entries | `download_top10.yml` dispatched on `main` (plus earlier branch attempts) | `47982997729` | queued → committed `analysis/top10_manifest.json` + `analysis/ANALYSIS_REPORT.md` to `main` on success |
| Fresh top-10 harvest (peer run reused as build input) | `download_top10.yml` | `47981689537` (success, 03:54Z) | `top10-bundle` + `branch-top10-analysis` artifacts |
| R2 build + multi-salt verify (`target_gm=35.60678`, optimizers on, salts `""`,`private-1..3`, `allow_release=true`) | `build_and_optimize.yml` dispatched on this branch with `source_run_id=47981689537` | `47983670500` | queued/running at time of writing; commits `analysis/rounds/build-<id>.json` and publishes `candidate-<sha12>` release |
| R3/R4 always-submit | `arena_submit_pipeline.yml` (`build_mode=reuse`, `submit=true`) | dispatched after the build | selects the highest verified release via `vqcc.select_submission` and uploads unconditionally (quota-aware), then a read-only probe records the Kaggle score |

Note: concurrent sessions on this account cancelled several early dispatches
(`probe-kaggle` / `repo-sync-main` contention) and Kaggle returned HTTP 429 to
burst traffic; dispatches were retried and the successful peer run `47981689537`
was reused as the build input so R2 does not depend on a contested download.

## 5. Honest expected outcome

- Best obtainable `submission.zip` today: the verified frontier portfolio,
  worst-salt GM ≈ `33.62502`–`33.62503`, Kaggle public score ≈ **`33.62520`**
  (local↔Kaggle agreement historically `2e-4`).
- The record `35.60678` needs `+18.74%` cost-product; nothing in the public
  corpus supplies it (see §3). Any future record claim must show
  (a) official-verifier PASS across salts on the exact archive,
  (b) a `COMPLETE` Kaggle submission, and (c) `public_score > 35.60678`.
- This document and the PR that carries it update the repository's target
  constants to the new record and record the measured gap; they do not claim a
  record.
