# Can recombination break 35.49916? Measured answer: no — and what would

Status: analysis of the merged evidence (2026-12-07, after PRs #6, #9, #10 and the
parallel frontier audits). Nothing here is a new submission; every figure is either
reproduced by `src/vqcc/score_model.py` or quoted from an authenticated probe/build.

## 1. The leaderboard context is now known exactly

| Rank | Score | Note |
| ---: | ---: | :--- |
| #1 | `35.49916` | the requested record |
| #2 | `35.43960` | |
| #3 | `35.03188` | |
| #4 | `34.16873` | |
| public code | `33.62521` | ~30 tied notebooks within `2e-5` |
| our account | `33.62520` | ref `59482755` |
| our local worst-salt | `33.62502` | release `candidate-38c9c78a3a5d`, 4/4 salts PASS |

Our local verifier agrees with Kaggle to `2e-4`, so local numbers are usable
forecasts. The gap to #1 is `+5.57%` in GM, i.e. the **product of the three costs
must shrink by 17.66%**.

## 2. Why the top-10 harvest cannot close it

`analysis/ANALYSIS_REPORT.md` and `analysis/top10_manifest.json` deduplicate the ten
highest-scoring code entries to:

* **1** unique `invsqrt.kmb` (`19ac00a3612d...`) — all eight scoring kernels reference it,
* **1** unique `dqi.kmb` (`0af13d330e75...`) — same,
* **2** unique `dfthcsos` factorizations (`738527f3287c`, `2324e5f4447d`), and 15 angle
  files whose hashes are identical across kernels.

Recombination therefore has a search space of size `1 x 1 x 2`, and the best element of
it is exactly the archive we already hold (`33.62521` public). Buying the record from
the public frontier is arithmetically impossible: the frontier *is* our portfolio.

## 3. Where the 17.66% has to come from

Because `GM` is a geometric mean, `d(log GM)/d(log cost) = -1/3` for every benchmark
(`vqcc.score_model.marginal_gm`, verified to `1e-6`). Options, holding the rest fixed:

| Route | Physical change | Cost cut | GM result | Feasible? |
| :--- | :--- | ---: | ---: | :--- |
| invsqrt qubits | `Q 36 -> 30` at equal gates | `-16.7%` | `35.43` | breaks the 22-qubit `x` register + clean-scratch rule |
| invsqrt gates | `-15%` Toffoli-equivalents (`-250` TEQ) | `-15.0%` | `35.50` | rotations are only 14.1% of the budget (235.8 TEQ), the rest is the loader/QFT |
| **dqi qubits** | **`Q 900 -> 864`** (36 ancillas) | `-8.0%` | `+2.79%` alone | circuit rewrite; quadratic pay-off |
| dqi errors | `R` below the zero-failure floor | — | — | **impossible**: floor is `1.19126` at 102400 shots |
| dfthcsos weights | `lambda_eff 46.86 -> 44.39` | `-5.28%` | `+1.8%` alone | **impossible**: `error_1=0.0199999999` vs the `0.020` wall, `E_gap`/`Lambda` at floors |
| dfthcsos loader | `-5.28%` of `T*Q` | `-5.28%` | `+1.8%` alone | needs fewer CCX per angle word at identical words |

No single available lever reaches `+5.57%`; the record needs **two** of the structural
ones (e.g. dqi `-8%` **and** dfthcsos loader `-8%`, or invsqrt `-15%` alone).

## 4. What this turn actually changed

1. `vqcc.score_model` — exact closed-form grader (reproduces all three official costs to
   `<= 1.3e-6` relative) plus the lever inversion used above.
2. `vqcc.gap_report` — per-task shortfall against any target, wired into
   `build_and_optimize.yml` so every build emits `analysis/GAP_REPORT.md`,
   `artifacts/gap_report.json`, job summary and release notes.
3. `vqcc.optimizers.invsqrt_opt.search_drop_sets` — the rotation-drop search now evaluates
   a strict superset of the historical prefix order, so its rotation T-count can never be
   worse. Two new tests pin the behaviour and re-derive the verifier cost model.

## 5. Honest bottom line

`submission.zip` cannot exceed `35.49916` by recombining public artefacts, and no
parameter re-fit is left that moves any benchmark by more than `~2.8%`. Reaching the
record requires synthesising a **new** circuit for at least two benchmarks — an
engineering effort measured in days of `kickmix` work, not a re-packaging run. The
pipeline in this repository (`arena_submit_pipeline.yml`) will upload whatever the
builders produce and report the real Kaggle score, and it must not claim a record until
`public_score > 35.49916` is returned by Kaggle.

## 6. Upload evidence (2026-12-07T16:26Z)

The `arena_submit_pipeline.yml` `build_mode=reuse` dispatch (run
[47859461786](https://github.com/johnlikescarrot/google-verifiable-quantum-circuit-compilation/actions/runs/47859461786))
reused release `candidate-38c9c78a3a5d` and uploaded it to Kaggle:

```json
{
  "sha256": "38c9c78a3a5d6707a50e8d3033d0c948b703c23ba1482b0a5c4e9b4cd06cee56",
  "today_submissions_before": 1,
  "submitted": true,
  "submission_ref": 59500120,
  "status": "COMPLETE",
  "public_score": 33.6252,
  "transport": "kaggle_api"
}
```

So the repository's best archive is now a **Kaggle-confirmed `33.62520`**
(`state/best_submission.json`, `README.md` sync block, release `arena-38c9c78a3a5d`).
The record stands at `35.49916`, a `+5.57%` GM gap that — per sections 2–3 — cannot be
closed by repackaging: it needs new circuits.
