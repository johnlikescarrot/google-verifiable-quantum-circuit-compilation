# Record target 35.60678 — measured gap and execution plan (2026-12-08)

This note supersedes the 35.49916 arithmetic for the current session target.
It does **not** claim the record: no archive in this repository, and no public
top-10 artefact, has been verified above 33.62521.

## Authenticated baseline

| Quantity | Value | Source |
|---|---:|---|
| Best Kaggle-confirmed score (this account) | 33.6252, ref 59500120, COMPLETE | `state/best_submission.json` |
| Best local worst-salt GM | 33.62501925 (4/4 salts PASS) | same |
| Public top-10 frontier | 33.62521 (1× invsqrt, 1× dqi, ≤3× dfthcsos families) | `analysis/ANALYSIS_REPORT.md` |
| Session record target | **35.60678** | user instruction, 2026-12-08 |

Per-task measured costs: invsqrt 60,127.79 (ratio 34.54, Q=36),
dqi 3.0503e11 (ratio 80.12, Q=900, T=316,116),
dfthcsos 2.4426e8 (ratio 13.74, Q_total=405, T=12,870, λ_eff 46.86).
Reproduced by `PYTHONPATH=src python -m vqcc.score_model --target 35.60678`.

## What 35.60678 requires

- GM multiplier: 35.60678 / 33.62502 = **1.05894×**
- Cost-product multiplier: **1.18744×** (product of the three costs must fall 15.78%)
- Equal split: each task cost ×0.94434 (−5.57%)
- Single-task route (others fixed): that task's cost ×0.84215 (−15.78%), e.g.
  - invsqrt 60,127.79 → ≤ 50,636.6, or
  - dqi 3.0503e11 → ≤ 2.5688e11 (Q 900 → ~826 at fixed T,R), or
  - dfthcsos 2.4426e8 → ≤ 2.0570e8.

## Why recombination alone cannot reach it (measured, not assumed)

The top-10 harvest deduplicates to one invsqrt artefact, one dqi artefact and
three dfthcsos families; every ≥33.623 notebook ships the same portfolio.
Selection over a 1×1×3 pool is a no-op beyond 33.62521. All cheap levers are
saturated (see `analysis/GAP_TO_RECORD_2026-12-07.md` §5–6b): dqi R is at the
zero-failure Clopper–Pearson floor, dfthcsos error_1/2 sit 5e-7 below the
0.020 wall with E_gap/Λ at floors, invsqrt rotation re-tuning gains ~4e-6.

A record archive therefore requires a newly synthesised circuit family for at
least two benchmarks (dqi ancilla re-scheduling Q→≤858 plus a −5.6% dfthcsos
loader, or equivalent). This session executes the strongest available
mechanical path and reports its true Kaggle score:

1. `arena_submit_pipeline.yml` (dispatch on this branch): fresh top-10
   download, full optimizers, multi-salt verification
   (`""`, `private-1..3`), `select_submission` picks the highest verified
   archive among the build and all prior Releases.
2. `vqcc.arena_submit` always uploads that archive to Kaggle (quota-aware),
   polls to COMPLETE/ERROR, and records the real score.
3. The archive is published as a GitHub Release `arena-<sha12>` and as the
   `arena-submission` Actions artifact; code/analysis sync via PR to `main`.

## Honesty gate

`record_achieved` may only be written when Kaggle returns
`public_score > 35.60678` for a COMPLETE submission whose exact SHA-256 was
multi-salt verified locally. Anything else is reported as the measured score
with the remaining gap above.

## Execution outcome (2026-12-08)

- `build_and_optimize` runs 47981812915 / 47982734042: failed at Kaggle
  download/backfill with HTTP 429 (many parallel sessions rate-limiting the
  shared Kaggle account); diagnostics committed to this branch.
- `submit_verified_archive` run 47983394039 submitted release
  `arena-38c9c78a3a5d` (sha256 38c9c78a…, worst-salt GM 33.625019, 4/4 salts
  PASS). Its poll step reported failure, but the read-only probe
  (run 47989512710, 2026-12-08T04:51Z) confirms Kaggle ref **59525614**,
  status COMPLETE, **public score 33.62520**.
- Probe also confirms the live record is now **35.60678** (Entangled Team)
  and that 2026-12-08's quota is exhausted (5/5, including parallel-session
  submissions of the same frontier at 04:19–04:27Z, then pending).
- **Record NOT achieved**: 33.62520 < 35.60678. No higher verified archive
  exists in this repo or the public top-10; closing the remaining 1.18744×
  cost-product gap requires new circuit synthesis (see above), not another
  upload of the frontier portfolio.
