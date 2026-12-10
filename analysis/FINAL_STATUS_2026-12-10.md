# Session 2026-12-10 — final status

Everything below is a measured result with a run id, not a plan.

## 1. Kaggle is authenticated again

`probe_kaggle.yml` run `48462705270`, 2026-12-10T03:14:01Z:
`meta.source=/competitions/list`, `userHasEntered=true`, `teamCount=4522`. `analysis/KAGGLE_AUTH_BLOCKER_2026-12-09.md` is closed by evidence.

## 2. The record is now 35.66331

| Rank | Team | Score | Submitted (UTC) |
| ---: | :--- | ---: | :--- |
| 1 | Entangled Team | **35.66331** | 2026-12-09T23:50:50Z |
| 2 | Z³C¹oherence | 35.57662 | 2026-12-09T23:32:36Z |
| 3 | Cat with 2 Qubits | 35.03188 | 2026-12-09T19:36:54Z |

`TARGET_GM_SCORE` / `RECORD_GM_SCORE` now track it; `35.60678` is kept as
`PREVIOUS_TARGET_GM_SCORE` so older notes stay reconcilable.

## 3. `submission.zip` — submitted, scored, and honestly reported

| Item | Value |
| :--- | :--- |
| Kaggle ref | `59633109` (`COMPLETE`) |
| Archive | `ee58ebd46329` (release `apex-ee58ebd46329`, 151,428,147 B) |
| Kaggle `publicScore` | **33.57394** |
| Local worst-salt GM | 33.6251325343872 |
| Incumbent that still wins | `59526548` at **33.62520** |

Four archives were submitted today (refs `59633109`, `59634897`, `59636356`,
`59636963`); all four scored `33.57394`. The account's best confirmed score is
unchanged at **33.62520**. The fifth daily slot was deliberately not spent on a
known `0.051` regression — see §4.

## 4. The finding that matters more than a submission: the local verifier is biased

Local `33.62513` vs Kaggle `33.57394` on four independent submissions is a
`0.0512` over-prediction — `~250x` the `2e-4` agreement that
`GAP_TO_RECORD_2026-12-07.md` §1 relied on to justify "local measurements can be
trusted as forecasts". Full evidence and the two candidate causes are in
`analysis/VERIFIER_FIDELITY_GAP_2026-12-10.md`.

Consequence, implemented: `finalize_submission.decide()` used a `5e-4`
"public-score rounding" band when comparing a **local** GM with a **Kaggle**
score. It now requires `LOCAL_VERIFIER_OPTIMISM = 0.06` of headroom, so the exact
archive that lost `0.051` is refused instead of uploaded.

## 5. The complete top-10 corpus was downloaded

| Item | Value |
| :--- | :--- |
| Workflow | `archive_top10_complete.yml` run `48494475844` |
| Download + analysis + inventory + upload | **all succeeded** |
| Artifact | `top10-complete-48494475844`, **1,568,612,545 B**, not expired |
| Contents | every notebook, log, metadata file, output and `submission.zip`, content-addressed under `blobs/<sha256>/`, per-entry `FILES.json` mappings, unpacked-member inventory |
| Only failing step | `Commit readable evidence ... to this branch` — a non-fast-forward push after the downloads finished, so nothing about the corpus is missing |

The same ten entries were already analysed and committed on 2026-12-09 as
`analysis/ANALYSIS_REPORT.md` + `analysis/top10_manifest.json`.

A second archive run was started on `main` after this branch merged
(`48501220391`), with the per-run `kernels_pull` retry budget
(`VQCC_KERNEL_PULL_BUDGET_S=900`) that stops the 4-hour-timeout failure that
killed run `48462947569`.

## 6. Two harvest defects found and fixed

1. **The top-10 snapshot ages out within a day.** `kernels_list` was only queried
   with `sortBy=scoreDescending`; a notebook re-run on the evening of 2026-12-09
   claimed `33.63185` and was never downloaded. `--recently-updated N` (default 3
   in `download_top10.yml`, 3 in `apex_submit.yml`) reserves slots from
   `sortBy=dateRun`, prepends them and dedups by ref.
2. **A rate-limited harvest died at the job timeout.** Run `48462947569` spent
   ~35 minutes sleeping on 429s and was cancelled at 4 h with every kernel
   skipped. The retry budget is now per run, not per kernel.

## 7. Pull requests

PR **#195** (`arena/b5e35638-google-verifiable-quantum-circ` -> `main`) was
merged at 2026-12-10T08:04:26Z after CI passed on Python 3.13 and 3.14. The
branch was merged up from `main` first (resolving `src/vqcc/__init__.py`,
`src/vqcc/pr_ranking.py`, `download_top10.yml` and two test files) so the
verifier-fidelity gate, the harvest fixes and main's `include_closed` ranking
coexist.

`analysis/PR_RANKING.md` now ranks merged PRs by the archive they shipped:

| # | PR | Tier | Score | Evidence |
| ---: | :--- | :---: | ---: | :--- |
| 1 | #116 | B | 33.62514 | release `solve-f0585759e2f1` (+31 byte-identical re-runs) |
| 2 | #72 | B | 33.62502 | release `arena-38c9c78a3a5d`, ref `59500120` (+58 re-runs) |

## 8. Honest ceiling on the record

`35.66331` needs a `1.19310x` cost-product cut (`5.7154%` off each task):
`invsqrt` 2 fewer qubits or 33 fewer rotations, `dqi` `Q: 900 -> 874.6`,
`dfthcsos` `5.56%` of `T*Q`. No archive in this repository, and none of the ten
archived public kernels, verifies above `~33.626`. The gap cannot be closed by
packaging, selection, or scheduling — it needs a new circuit, and the local
verifier must first be re-calibrated at the official shot counts
(`dqi_shots=102400`) before anyone can trust a `+0.06` local margin again.

673 unit tests pass (`pytest -m "not integration"`).
