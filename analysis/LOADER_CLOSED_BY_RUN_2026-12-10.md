# The loader lever is closed by an Actions run (2026-12-10)

Run **48467059286** — `DF-THC Fixed-Word Loader Sweep` on
`arena/cad541e5-google-verifiable-quantum-circ`, with `kickmix` present (the defect that
had silently skipped this whole leg in every earlier run, e.g. `48386883176`) — completed
and recorded the first **measured** verdict on the repository's remaining "record lever".

Committed evidence: `analysis/loader_runs/48467059286/{loader_sweep.log,
loader_sweep_report.json, verification_summary.json, best_submission.json}`.

## 1. Result

| quantity | value |
| :--- | ---: |
| baseline `dfthcsos` cost (shipped archive) | `244 258 787.43` |
| optimizer's best `dfthcsos` cost | `244 258 787.43` |
| improved? | **no** |
| worst-salt GM of the re-verified archive | `33.62501924877879` |
| all four salts pass | **yes** |
| published | **no** (monotonic gate: no strict improvement) |

The weights/gauge leg returned `no_improvement`; the `jsweep`, `brot` and `collapse`
legs were skipped because no candidate produced a finite `lambda_eff` that beat the
incumbent.

## 2. The ANF loader sweep, priced by the official cost model

Every `J` was synthesised, verified (`status: PASS`) and priced:

| `J` | ANGLE Toffolis | `dfthcsos` cost | vs shipped (`244.26e6`) |
| ---: | ---: | ---: | ---: |
| 1 | 24 300 | `5.4276e8` | **2.22× worse** |
| 2 | 18 696 | `4.5199e8` | 1.85× worse |
| 3 | 16 500 | `4.1999e8` | 1.72× worse |
| 4 | 15 732 | `4.1319e8` | 1.69× worse |
| **5** (best ANF) | 14 940 | `4.0543e8` | **1.66× worse** |
| 6 | 16 562 | `4.4375e8` | 1.82× worse |
| 7 | 17 578 | `4.7124e8` | 1.93× worse |
| 8 | 20 308 | `5.3361e8` | 2.18× worse |

This matches the offline measurement in `LOADER_LEVER_MEASURED_2026-12-10.md` (ANF at
`J = 5` priced at 17 940 Toffolis for the 8-bit table, 2.78× the shipped 6 444). The
official verifier, the repo's own optimiser and the independent offline rebuild all
agree: **the shipped ANGLE family is the best loader that exists, by a factor of 1.66**.

## 3. What the archive this run produced can and cannot do

Its `dfthcsos` member is byte-identical in cost to the incumbent
(`244 258 787.43249878`), and it carries this account's `dqi` (`305 026 837 208`, zero
failed shots — *better* than the public frontier's `307 617 949 593`) and the public-optimal
`invsqrt` (`60 127.79`). So it is the shipped `33.62502` portfolio, re-verified four-salt,
and correctly refused by the monotonic gate rather than burning a Kaggle slot on a
non-improvement.

## 4. Consequence for the record target

Three of the four possible levers are now *measured* to be closed or at a wall:

| lever | verdict | evidence |
| :--- | :--- | :--- |
| public-corpus recombination | closes at **33.63164** | `PUBLIC_TOP10_2026-12-10.md` |
| `brot` re-quantisation | cliff at 8 bits; `brot ≤ 7` fails `error_1` by 111× | `LOADER_IS_THE_ONLY_LEVER_2026-12-10.md` |
| ANGLE loader re-synthesis | every builder 1.66–5.7× worse | this file + `LOADER_LEVER_MEASURED_2026-12-10.md` |
| `(R,B,C)` re-factorisation | priced **36.80 / 36.24 / 36.18 / 35.98 / 35.76** if feasible; grid now armed | `SHAPE_LEVER_2026-12-10.md` |

The shape refit is the only route left with a *model* score above the record, and this
branch has now put the eight measured-cheap shapes at the head of
`REFACTORIZATION_GRID` so the joint refit actually tries them
(`feat(dfthcsos): lead the refactorization grid …`, `Build and Optimize Submission` run
48489595036). Whether a rank-2..4 truncation of the 2 926-dimensional pair space can hold
`error_1` under `0.020` is the one question this repository has not yet answered — and it
is now queued.
