# Full repository examination + execution plan — 2026-12-10 (arena/0b4f7da6)

Session request: examine the entire repository, download **all ten** highest-scoring
Kaggle code entries through GitHub Actions, analyse them in depth, generate a
`submission.zip` via GitHub Actions aiming to beat **35.66331**, always submit the
highest-scoring archive, and keep every change synchronized through merged,
score-ranked Pull Requests.

Everything below is a file fact, an arithmetic identity of the official cost model,
or a GitHub Actions observation with its run ID. Nothing claims a Kaggle score that
Kaggle has not returned.

---

## 1. Repository examination (whole tree)

448 tracked files at `a3c0c75` (base `3ea051a`, rebased onto `origin/main`):

| Layer | Modules / files | Role |
| :--- | :--- | :--- |
| Grader model | `score_model`, `dfth_cost`, `dfth_lambda`, `metric_sensitivity` | exact closed-form re-implementation of the three official cost functions; reproduces the official verifiers to ≤1.3e-6 relative |
| Kaggle I/O | `probe_kaggle`, `kaggle_client`, `arena_submit`, `submission_guard`, `submit_archive`, `kaggle_auth` | read-only probe, top-10 downloader, always-submit uploader, monotonic + quota guard |
| Optimizers | `optimizers/{invsqrt,dqi,dfthcsos}_opt` (≈274k lines) | LP/minimax rotation re-tuning, gate cancellation, ancilla compaction, ANF loader synthesis, Gram-gauge one-norm refit |
| Verification | `verifier_runner`, `verified_archives`, `evidence`, `ledger` | official 3-task multi-salt verifier adapter; Release audit; truthful score ledger |
| Analysis | `analysis/` (≈200 documents), `probe/`, `state/`, `harvest/` | frontier studies, ceiling proofs, gap arithmetic, submission history |
| Workflows | 47 files in `.github/workflows/` | harvest, archive, build, verify, submit, diagnose, rank, sync |
| Tests | `tests/` (74 files, 451+ unit tests) | mocked unit suite on Python 3.13/3.14 + integration when binaries present |

Scoring contract (from `analysis/OFFICIAL_RULES_DIGEST.md`, calibrated against the
official `verifiers/` tree):

```
GM = ( REF_invsqrt/C_invsqrt · REF_dqi/C_dqi · REF_dfthcsos/C_dfthcsos )^(1/3)   higher is better
REF = { invsqrt: 2 076 774.2337, dqi: 24 439 463 583 672.93, dfthcsos: 3 355 599 588.3155 }
```

Incumbent frontier portfolio (every number below is a measured verifier result):

| task | cost | ratio | shape |
| :--- | ---: | ---: | :--- |
| `invsqrt` | 60 127.786 | 34.5394 | Q=36, 1433 Toffoli-like, 1670 Toffoli-equivalents |
| `dqi` | 305 026 837 208 | 80.1223 | R·Q²·T, R=1.19126 (zero-failure floor), Q=900, T=316 116 |
| `dfthcsos` | 244 258 787 | 13.7379 | λ_eff·T·Q, λ_eff=46.8615, T=12 870, Q=405 |

`GM = 33.62502` (Kaggle-confirmed 33.62520 across nine COMPLETE submissions).

## 2. Live state measured today (2026-12-10T03:1xZ)

* **Kaggle credential: RESTORED.** `analysis/KAGGLE_AUTH_DIAG.json` generated
  `2026-12-10T03:14:39Z` on sibling branches records `verdict: both_transports_ok`
  (REST 200 on competition data / kernels / metadata; SDK `authenticate` ok).
  The 2026-12-08→09 `401 Unauthenticated` blocker is gone; the `KAGGLE_API_TOKEN`
  secret has been rotated by the repository administrator.
* **Probe: fresh, not degraded.** `probe/kaggle_state.json`
  (`probed_at_utc 2026-12-10T03:16:49Z`, `degraded: false`) shows:
  * leaderboard **#1 = 35.66331** (Entangled Team, submitted 2026-12-09T23:50Z) —
    exactly the threshold this session must beat;
  * #2 Z³C¹oherence 35.57662, #3 Cat with 2 Qubits 35.03188;
  * our best: **33.62520** (ref 59526548, COMPLETE);
  * **today's quota: 0 of 5 used** (UTC day 2026-12-10);
  * code frontier top claims: 33.63185 / 33.632 — the public code ceiling.
* **Top-10 corpus:** `analysis/ANALYSIS_REPORT.md` (10 entries analysed) dedupes to
  **one portfolio**: 1 unique `invsqrt` (`19ac00a3…`), 1 unique `dqi`
  (`d856de9b…`), 3 `dfthcsos` weight sets (`738527f3…` frontier-grade, `b34ade9a…`,
  `c355cb09…`). Recombination is measured dead: the 30 nominal portfolios span
  0.0001 in GM; the hard public-repackaging ceiling is 33.62521.

## 3. The gap to 35.66331, exactly

```
33.62502 → 35.66331  = ×1.060618 in GM
cost product must fall ×1.193162  (−16.186 %)
```

Because `d log GM / d log C_b = −1/3` for every benchmark, the budget is
interchangeable in log space (even split ≈ −5.75 % each).

## 4. What is measured closed (do not re-litigate)

1. **Recombination cannot reach it** — §2 above (three independent harvests agree).
2. **`invsqrt` fresh compact synthesis is 22.7× worse** (`COMPACT_INVSQRT_VERDICT`);
   rotations exhausted (33 rotations = 14.1 % of TEQ; minimax LP gain ~4e-6).
3. **`dqi` `R` is at its zero-failure floor** (8.66e-4 → 8.91e-4 on the first failed
   shot); renumbering cannot lower Q (840 protected + 60 peak-live = 900).
4. **`dqi` measurement-based cleanup impossible** (`MECHANISM_AUDIT`: `hmr` is an
   X-basis measurement; syndrome cannot be copied to classical bits).
5. **`dfthcsos` refit path dead** (`W_JOINT_LEVER`, `RECORD_CEILING_PROOF`): every
   `H2_I` route measured worse; `error_1/error_2` sit ~1e-10 under the 0.020 wall.
6. **Two reasoning defects were found and fixed on 2026-12-09** (`STUDY_AND_CEILING`):
   the cost model priced `J` as `ceil(75/brot)` (it is a free knob), and the `brot`
   sweep purged angle files without rebuilding them — so every earlier "brot
   measured" claim measured nothing.

## 5. The open levers (ranked, all arithmetic on the calibrated model)

| lever | mechanism | GM if only this | status |
| :--- | :--- | ---: | :--- |
| `dfthcsos brot 7→4` (or `J` re-layout) | Givens `2(N−1)(2·brot−1)` + persistent `J·brot` | 34.884 | **unmeasured feasibility — the single highest-value experiment**; synthesis path fixed on 12-09 |
| `dqi Q 900→840` | cost ∝ Q² | 35.208 | needs decoder re-scheduling (peak live 60 → overlapped) |
| `invsqrt Q 36→34` | cost ∝ Q | ~35.0 | needs bit-level compaction of the shipped circuit |
| `dqi Q→840 + brot→5` | combination | **36.072** | clears 35.66331 |
| `dqi Q→864 + brot→4` | combination | **35.846** | clears 35.66331 |
| dfthcsos volume −29 % shapes `(1,96,36) brot4 J19` (T·Q 3.69e6 vs 5.21e6) | loader family | ≈37.7 if feasible | arithmetic only; must pass `error_1,error_2 < 0.020` |

`analysis/dfth/volume_sweep_*.txt` enumerates shapes to −29 % T·Q; the binding
constraint is official verification, not arithmetic.

## 6. GitHub Actions executed this session (branch `arena/0b4f7da6-google-verifiable-quantum-circ`)

| # | Workflow | Run | Purpose |
| ---: | :--- | :--- | :--- |
| 1 | Kaggle Auth Diagnosis | 48463524331 | fresh credential evidence, committed to this branch |
| 2 | Archive Complete Top-10 Kaggle Submissions | 48463664567 | **all ten** entries: notebooks, logs, outputs, submission ZIPs, aux sources, content-addressed artifact (30-day retention) |
| 3 | Build and Optimize Submission | 48464200136 | optimizer pass + 4-salt official verification + `artifacts/submission.zip` + `verification_summary.json` (target_gm 35.66331, allow_release=true) |
| 4 | DF-THC Fixed-Word Loader Sweep | 48464441883 | rebuild the `ANGLE_k` loader family against baseline `candidate-ee58ebd46329`, verify 4 salts, submit if strictly better |
| 5 | Arena Solve | 48464734619 | harvest 10 kernels → cross-product portfolios → 4-salt verify → **brot sweep 6,5,4,3** (the open lever) → always-submit best |

After these complete: `submit_best_archive` (source=best verified Release,
submit=true, target 35.66331) guarantees the day's quota carries the
highest-scoring archive even if the research runs come back negative.

## 7. Honest success criterion

A record is claimed only when Kaggle returns `publicScore > 35.66331` with status
`COMPLETE` for the exact archive whose SHA-256 is recorded in
`state/best_submission.json` and a Release `verification_summary.json`. Local
worst-salt GM is a forecast. The current verified best is **33.62520**; the
repository, the public corpus and every measured lever say the plateau is real and
that breaking it requires one of the §5 measurements to come back feasible.

## 8. PR synchronization & ranking

* This branch was rebased onto `origin/main` (`a3c0c75`) before any work and will be
  pushed + opened as a PR, with CI and `PR Ranking (merge order by submission.zip
  score)` runs attached.
* Ranking rule (`src/vqcc/pr_ranking.py`): tier A (Kaggle COMPLETE score for a
  release-pinned archive) → tier B (locally verified, all salts pass) → tier C
  (study/tooling); inside a tier, higher score first, then lower PR number.
  Scores written in PR prose are reported but never used for ordering.
* Every session's changes flow through merged PRs so an interrupted session can
  resume from the merged state instead of a lost branch.
