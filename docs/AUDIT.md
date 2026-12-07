# Repository & Competition Audit (2026-12-07)

This document records the state of the repository, the competition, and the plan used by the
`arena/209e759e-google-verifiable-quantum-circ` work branch. It is written to be re-read on every
round so that no round repeats a dead end.

## 1. Competition facts (verified from public pages)

| Item | Value |
| :--- | :--- |
| Slug / id | `google-verifiable-quantum-circuit-compilation` / `161954` |
| Metric | geometric mean of `REF_COST / cost` over `invsqrt`, `dqi`, `dfthcsos` (higher is better) |
| Public SOTA (notebooks) | `33.62521` (plateau for ~2 weeks) |
| Private/public LB #1 | `35.49916` (**Entangled Team**) — this is the mark to beat |
| LB #2 / #3 | `35.43960` / `35.03188` |
| Our best Kaggle score | `33.6252` (ref `59482755`, archive `40861bdd6de0`) |
| Remaining time | "a month to go" at the time of writing |

Key public-notebook lineage (all `~33.625`): `ozertuu` (SOTA apex), `kozykappa` (tightness audit),
`alexchilton`, `areebbb`, `mzishran`, `mizeroluckygall`, `goodpjw2008`, `maoxin123` (3224-CCX
chemistry loader), `lestep`, `prvsiyan`, `atakanaldemir`, `ghazarosbarseghyan91`, `evgendvorkin`.

## 2. Where the score actually comes from

Per-task best-known numbers at `33.62502` (from `analysis/PER_TASK_BREAKDOWN.md`):

| Task | cost | ratio | params | binding constraints |
| :--- | ---: | ---: | :--- | :--- |
| `invsqrt` | 60,127.79 | 34.54 | Q=36, 1433 Toffoli-equiv | `tol(x) = 2^-24/sqrt(x)`, `eps > 0` |
| `dqi` | 3.050e11 | 80.12 | Q=900, T=316,116 | zero failed shots, `eps_+ < 1/16` |
| `dfthcsos` | 2.4426e8 | 13.74 | Q_total=405, T=12,870, lambda_eff=46.86 | `error_1/error_2 < 0.020`, `Lambda > 49`, `E_gap > 3.914898`, `max_k Q <= 128` |

To reach `35.49916` the product of the three ratios must rise by
`(35.49916/33.62502)^3 = 1.1758` (+17.6%). Because the metric is a *product*, a single-task win of
17.6% is equivalent to 5.5% on all three tasks.

Levers, ranked by structure of the cost formulas:

1. **`dqi` = `R(eps_+) * Q^2 * T`** — quadratic in total width `Q`. `Q=900` today with `m=840`
   codeword positions (`q`+`e` registers) plus `n=60` syndrome registers; `T=316k` is the
   synthesised decoder. Any reduction of the *executed* width (reset-aware compaction, reusing
   `M_j` outcome bits as scratch, or lowering `b`) is quadratic. `R(eps)` is pinned at `~1.0`
   because `eps_+ -> 0`; the only slack is `Q^2 * T`.
2. **`dfthcsos` = `lambda_eff * T_total * Q_total`** — `Q_total=405` (angle qubits 128 max plus
   prepare registers), `T_total=12,870` (3,224 CCX/pass), `lambda_eff=46.86`. All accuracy gates are
   saturated at the current weight fit, so gains must come from *different* factorisations/loaders,
   not from tuning this one.
3. **`invsqrt` = `Q * (T_CCX + (T_T + n_rot * (0.56 log2(1/eps) + 5.3)) / 4)`** — `Q=36` is near
   the information-theoretic minimum (22 input + ~14 scratch). Rotation-synthesis cost is only
   `33 * ~9 T / 4 ~ 74` of `~1670` Toffoli-equiv, so the real target is **Toffoli count** (1433).

## 3. Repository state (verified)

- Branch `main` at `04408b2`; only 12 commits; history starts 2026-12-05.
- Workflows: `download_top10.yml`, `build_and_optimize.yml`, `submit_and_sync.yml`, `ci.yml`.
- Round-5 build (`47801417125`, 2h41m) reached `worst_salt_gm_score = 33.62502` and published
  Release `candidate-38c9c78a3a5d` (GM `33.62502`). `state/best_submission.json` still records the
  *older* live best (`33.6252`, ref `59482755`) with `best_local_worst_salt_gm_score = 28.09535`,
  i.e. the guard is comparing against a stale local baseline.
- Kaggle submission history read earlier from the API: best `28.09535` (2026-11-16), then
  `59482755 -> 33.6252`. Five submissions per UTC day are allowed.

## 4. Environment constraints of the agent sandbox (important)

- Outbound network is restricted to `github.com`, `codeload.github.com`, `api.github.com`,
  `registry.npmjs.org`, `pypi.org`, `files.pythonhosted.org`.
- Consequence: **artifacts, logs, Release assets and Kaggle file downloads cannot be pulled into
  the sandbox** (all redirect to `*.blob.core.windows.net` / `release-assets.githubusercontent.com`).
- `pip install kickmix` **works** (PyPI), and the sandbox runs Python 3.11, so circuits can be
  generated and simulated locally once the verifier logic is available.
- Therefore: heavy compute and all Kaggle I/O happen on GitHub Actions, and results are brought
  back by **committing small text files to the branch** (`competition/`, `reports/`).

## 5. Plan

1. **PR A — evidence bridge**: workflow downloads the competition package on Actions and commits the
   official verifier sources + CLI help + environment report back to the branch. This makes the
   exact scoring code available for local reproduction and removes all guesswork from cost formulas.
2. **PR B — local verifier harness**: a faithful, offline implementation of the three verifiers'
   *scoring* paths (cost formulas, acceptance gates) plus a `score_archive.py` that reproduces the
   public LB number from a `submission.zip`. Add tests against the published reference costs.
3. **PR C — optimization round(s)**: research workflows that emit measured candidates (JSON +
   `submission.zip`) and prove `all_salts_pass`; the best archive is submitted through the existing
   monotonic guard, and the repo sync records the new score.
4. Every PR carries the `submission.zip` it produced (via Release tag `candidate-<sha12>`), and PRs
   are merged in descending order of verified score.

## 6. Guard rails

- Never commit `KGAT_*` tokens, `.kmb`/`.npz` binaries, `downloads/`, or `artifacts/`.
- Never submit an archive that has not passed all four salts locally (`""`, `private-1`,
  `private-2`, `private-3`) with `error_1/error_2 <= 0.0199999`, `E_gap >= 3.91489800001`,
  `Lambda >= 49.00001`.
- Respect the 5-per-UTC-day Kaggle limit; keep two slots in reserve unless the candidate clears
  `35.36103` with a real margin.

## 7. Round log (append-only)

### Round 1 — evidence + capability build (PR A, PR B)

- **PR A** (`tools/bridge`, `evidence_bridge.yml`): the bridge ran successfully and committed the
  unmodified competition verifier sources (4,252 lines) plus a competition listing and environment
  report into `competition/` and `reports/`. It also publishes a `competition-bundle` artifact so
  downstream workflows no longer need to hit Kaggle's download endpoint.
- **PR B** (`tools/local_verify`, `tools/research`, `research.yml`): offline scorer and research
  pipeline. Verified locally:
  - `pip install kickmix` works on Python 3.11 and loads the competition's `sample_submission/invsqrt.kmb`
    (260 qubits, 7,735 static Toffolis, 61,160 operations).
  - 256 simulated shots of that circuit take 2 ms, so the 200M-shot official run is ~25 min of CPU
    on the 2-core sandbox and a few minutes on a 4-core runner.
  - The official `SpinFreeData_V1` model reproduces the documented baseline exactly
    (`846 + 9461 + 3450` Toffolis, `90` persistent and `544` temporary qubits).
- **Kaggle rate limit**: `competition_download_file` returns HTTP 429 on every fresh runner (the
  repository has been downloading this ~1.1 GB package for days). The research workflow therefore
  reuses the bridge's `competition-bundle` artifact first and only falls back to Kaggle.
- **Harvest**: `vqcc.kaggle_client.run_download(limit=10)` pulls the ten highest-scoring code entries
  (notebooks, logs, output files) and `tools/research/research.py discover` deduplicates them into
  `work/candidates/{invsqrt,dqi,dfthcsos}`; `reports/candidates.json` records SHA-256s.
