# Frontier status and re-verification — 2026-12-08 (UTC)

Authenticated read-only probe of the Kaggle competition (`probe/kaggle_state.json`,
`vqcc.probe_kaggle`, Actions run `47981756498`, 2026-12-08T03:49:47Z), plus a
re-harvest of the ten highest-scoring public code entries
(`vqcc.harvest`, Actions run `47981759340`, 2026-12-08T03:56:57Z).

## 1. The record moved: 35.49916 → 35.60678

| Rank | Team | Public score | Submitted (UTC) |
| ---: | :--- | ---: | :--- |
| 1 | Entangled Team | **35.60678** | 2026-12-08T01:49:55Z |
| 2 | Z³C¹oherence | 35.43960 | 2026-12-07T02:23:00Z |
| 3 | Cat with 2 Qubits | 35.03188 | 2026-12-05T08:44:27Z |
| 4 | Strusia | 34.18427 | 2026-12-07T23:55:47Z |
| 5 | Quinn Gao | 34.16873 | 2026-12-06T16:49:20Z |
| … | this account | **33.62520** | 2026-12-07T17:00:46Z (ref `59502377`) |

The target in every earlier document (`35.49916`) is stale: the mark to beat is now
`35.60678`. That is `+5.892%` in GM over our best completed submission, i.e. the
**product of the three task costs must shrink by `(35.60678/33.62520)^3 = 1.18765`**
(`-15.80%` on one task, or `-5.56%` on each of the three).

The account has used **0 of 5** submissions in the current UTC day, and the account's
best score is unchanged at `33.62520` (`state/best_submission.json`).

## 2. Re-harvest of the public code frontier: still one portfolio

The 2026-12-08 re-harvest downloaded 52 distinct artifacts from the ten
highest-voting public entries (`harvest/harvest_report.json`). Deduplicated by SHA-256:

| Asset | SHA-256 | Size | Support |
| :--- | :--- | ---: | ---: |
| `submission/invsqrt.kmb` | `19ac00a3612d…` | 300,783 B | 2 entries |
| `submission/dqi.kmb` | `0af13d330e75…` | 1,014,609,960 B | 2 entries |
| `submission/dfthcsos/submission.npz` | `738527f3287c…` | 1,855,560 B | 1 entry |
| `submission/dfthcsos/angle_k_*.kmb` (15 files) | 15 distinct hashes | ~330 KB each | 1 entry |

`harvest/selection.json` reports `ready=false` with the single blocker
`missing usable dfthcsos/submission.npz`, caused by the API returning **zero output
files** for ranks 8–10 (`ghazarosbarseghyan91`, `lestep`, `goodpjw2008`) in this pass;
the loader and npz rows above were still recovered from ranks 1–7. The conclusion is
unchanged from every previous harvest:

* **1** unique `invsqrt`, **1** unique `dqi`, **1** `dfthcsos` factorization at
  `support >= 1`. The public frontier is a single portfolio, and it is the same one
  this repository already ships at `33.62520`.
* Deduplication therefore offers a search space of roughly `1 × 1 × 1`; there is no
  public artifact that recombines to anything above `33.62521`.

## 3. Where the remaining 15.8 % has to come from

From `analysis/GAP_TO_RECORD_2026-12-07.md` (unchanged arithmetic) and the metric
internals in `analysis/METRIC_INTERNALS_2026-12-07.md`:

| Task | Cost | Ratio | Binding limit | Exhausted levers |
| :--- | ---: | ---: | :--- | :--- |
| `invsqrt` | 60,127.79 | 34.5393 | `Q=36`, 1,433 CCX + 33 rotations (235.8 TEQ) | rotation LP at equioscillation optimum; 2 gates cancelled |
| `dqi` | 3.050e11 | 80.1223 | `Q=900` (840 syndrome + 60 ancilla), `T=316,116` | `R` at the zero-failure floor 1.19126; peak live ancillas = 60 with zero renumbering headroom |
| `dfthcsos` | 2.4426e8 | 13.7379 | `Q_total=405`, `T_total=12,870`, `λ_eff=46.8615` | weights pinned at `error_1=error_2=0.0199999999` vs the 0.020 wall; `E_gap`/`Λ` at floors |

A new observation from reading `dfth_cost.SpinFreeCosts` on 2026-12-08: for the shipped
shape `(R,B,C)=(9,127,45)` the heuristic qubit split is `persistent=83`, `temporary=287`
where the 287 comes almost entirely from the **inner** state preparation
(`temp_qroam = ⌈log2(RC·⌈(B+1)/2^k2⌉)⌉ + (2^k2 − 1)·b2` at `k2=4`, `b2=18`). Because
`Q_total = persistent + J·brot + max(temp, analysis_temp)` and `T_total` contains the
same `inner_state_prep()` term (`4,137` of `6,422` heuristic Toffolis), the inner
state-prep `(B, k2)` pair is the only *unchanged-weights* lever that moves `T` and `Q`
simultaneously. It is, however, gated by `error_1`/`error_2` at the 0.020 wall, and the
round-5 compact refits `(9,105,45)`, `(8,118,45)`, `(9,104,42)`, `(8,118,40)` were all
infeasible (`error_1 ≈ 0.09`). This is recorded so that no future round mistakes the
`brot`/`J` sweep for a new lever: `J` is already at its minimum `J=11` (`brot=7`,
`n_angles=75`), and `brot < 7` changes the *angle word precision*, which the official
verifier recovers from the circuits and therefore rejects as a word mismatch.

## 4. What this session does

1. Re-probes and re-harvests the frontier (done, §1–§2).
2. Rebuilds and multi-salt verifies the frontier portfolio with the optimizers enabled
   on this branch (`build_and_optimize.yml`, 270-minute budget, salts
   `""`,`private-1..3`), publishing `artifacts/submission.zip` plus
   `verification_summary.json` and a `candidate-<sha12>` Release.
3. Uploads the best verified archive to Kaggle through `vqcc.arena_submit`, which —
   unlike `vqcc.submission_guard` — never silently declines to submit, and records the
   returned `public_score` truthfully in `state/best_submission.json`.
4. Keeps `target_gm` at `35.60678` everywhere so gap reports and release notes quote
   the real mark.

No claim of a record is made anywhere in this session unless Kaggle returns
`public_score > 35.60678` for an archive that first passed all four local salts.
