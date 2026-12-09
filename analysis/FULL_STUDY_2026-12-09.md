# Full Repository Study — google-verifiable-quantum-circuit-compilation (2026-12-09)

**Branch:** `arena/a7828a66-google-verifiable-quantum-circ` (base `c9bb9fd` on `main`)
**Competition:** `google-verifiable-quantum-circuit-compilation` (`competitionId=161954`)
**Target:** `submission.zip` with Kaggle `publicScore > 35.60678` (current #1: Entangled Team, 35.60678, 2026-12-08T01:49Z)
**Account best (verified):** `33.62520` (ref `59526548`, `dec6310efcbc`, COMPLETE) — local worst-salt `33.62501925`
**Quota:** 5 submissions / UTC day. Probe `2026-12-09T14:17Z` shows `today_utc=2026-12-08, today_count=5/5` (stale date; fresh probe dispatched this session to confirm 2026-12-09 quota).

This document is the in-depth study of the **entire repository** requested in the session brief. It is derived solely from files in the checkout at `c9bb9fd` plus the committed probe/ledger state. No Kaggle data was fetched from the sandbox (outbound hosts are `github.com`, `codeload.github.com`, `api.github.com`, `registry.npmjs.org`, `pypi.org`, `files.pythonhosted.org` only); all Kaggle access is via GitHub Actions with the `KAGGLE_API_TOKEN` secret (`KGAT_*` bearer, never committed).

---

## 1. What the repository is

A **pipeline, not a solver**: an automated research → optimization → multi-salt verification → Kaggle submission → repository-sync loop for the Kaggle Featured Competition. It runs on GitHub Actions (`ubuntu-latest`, Python `3.13` for `kickmix.so` ABI), authenticates to Kaggle with a bearer token, downloads the competition bundle + the 10 highest-scoring public code entries, deduplicates their binary artefacts, runs targeted circuit optimizers, verifies candidates with the official `kickmix` verifiers across multiple salts, packages `submission.zip`, submits it, polls to a terminal status, and commits the evidence back to `main` (plus a GitHub Release for the binary).

```
.github/workflows/   31 workflows (see §3)
src/vqcc/             38 modules + optimizers/ (invsqrt, dqi, dfthcsos) + tools/
analysis/             54 markdown reports + JSON manifests, lambda_runs/, dfth/, rounds/
conversations/        45 agent-session transcripts (repo memory, ~12 MB)
tests/                41 test files (mocked unit + integration markers)
state/                best_submission.json (monotonic truthful history)
probe/                kaggle_state.json (leaderboard + own submissions + code frontier)
harvest/              small JSON harvest summaries (binaries never committed)
artifacts/            finalize_report.json (local; submission.zip never committed)
```

| Module | Role |
|:--|:--|
| `kaggle_client.py` | Kaggle Bearer-API client: competition files, top-N code entries (notebook + output blobs), `nextPageToken` pagination, SHA-256 dedup, disk budget, safe unzip, 429 backoff |
| `analyze_entries.py` | Notebook/log/output analyzer → `analysis/ANALYSIS_REPORT.md` + circuit anatomy |
| `verifier_runner.py` | Official 3-task multi-salt verifier adapter & GM calculator (`DEFAULT_SALTS = ("", "private-1", "private-2", "private-3")`) |
| `build_submission.py` | Portfolio builder & `submission.zip` packager (discovery/dedup, optimizer orchestration, portfolio selection) |
| `optimizers/invsqrt_opt.py` | LP minimax rotation re-tuning, greedy dropping, ancilla compaction, compact Chebyshev synthesis |
| `optimizers/dqi_opt.py` | Self-inverse cancellation, live-interval ancilla compaction, commuting-gate re-draw |
| `optimizers/dfthcsos_opt.py` | Gram evaluator, gauge rotation, SLSQP/OWL-QN refits, ANF loader synthesis, `brot`/`J` sweeps, `H2_I` collapse |
| `score_model.py` | Closed-form grader re-implementation (rel. err ≤1e-9) + target inversion |
| `submission_guard.py` | Monotonic worst-salt guard, daily quota guard, Kaggle submit/poll |
| `arena_submit.py` | Unconditional (quota-aware) upload path — the “always submit” requirement |
| `select_submission.py` | Ranks built candidate vs every Release asset by verified worst-salt GM, fail-closed |
| `ledger.py` / `verified_archives.py` | Truthful score ledger (`verified` / `unverified` / `local_only`) |
| `repo_sync.py` | Size-safe (<95 MB) & secret-safe git sync, Releases, `--pull-local` |
| `compact_probe.py` | Fresh-synthesis `invsqrt` probe (the one unmeasured lever) |
| `probe_kaggle.py` | Read-only leaderboard / submissions / code-frontier snapshot |

---

## 2. Competition mechanics (grader-exact)

Leaderboard score (higher is better) is the geometric mean of reference-to-submission cost ratios:

```
GM = ( REF_invsqrt/C_invsqrt · REF_dqi/C_dqi · REF_dfthcsos/C_dfthcsos )^(1/3)

C_invsqrt  = Q · ( T_ccx + (T_t + n_rot·(0.56·log2(1/eps)+5.3))/4 ),  eps = pi·min_margin/2^64/n_rot
C_dqi      = R(eps_+) · Q^2 · T,  R(eps)=ln2/−ln(1/2+2√eps),  eps_+ = CP upper bound, delta=2^-128
C_dfthcsos = lambda_eff · T_total · Q_total,  lambda_eff = sqrt(E_gap·(2·Lambda−E_gap))
```

| Benchmark | `REF_COST` | Hard gates (violation ⇒ cost rejected ⇒ whole submission 0) |
|---|---:|---|
| `invsqrt` | 2,076,774.23 | `x` width 22, scratch back to \|0⟩, per-input phase ≤2⁻²⁴/√x, `eps>0` |
| `dqi` | 24,439,463,583,672.93 | No `Z_POW`, syndrome `S` restored, `eps_+ < 1/16` |
| `dfthcsos` | 3,355,599,588.32 | `max_k Q ≤128`, `error_1,error_2 <0.020`, `Lambda>49.0`, `E_gap>3.914898` |

Verification is fuzz simulation seeded by `sha256(submission bytes) + secret salt`; the private board re-draws, so bytes matter and multi-salt verification (`"", private-1..3`) is the faithful proxy.

**Verified baseline** (official verifiers, worst of 4 salts, Actions run `47801417125`):

| Task | Cost | Ratio | Structure |
|---|---:|---:|---|
| invsqrt | 60,127.79 | 34.54 | Q=36, 1,433.25 CCX, 33 rotations (235.8 TEQ) |
| dqi | 3.0503e11 | 80.12 | Q=900 (840 syndrome + 60 ancilla), T=316,115.87, R at floor 1.19126 |
| dfthcsos | 2.4426e8 | 13.74 | Q_total=405, T_total=12,870, lambda_eff=46.8615 |

`GM = (34.54·80.12·13.74)^(1/3) = 33.62502` locally; Kaggle-confirmed `33.62520`.

**Gap to 35.60678:** product of costs must shrink **1.1874×** (GM ×1.05894). Equal split: **−5.57% per task**. Single-task: **−15.78%** (e.g. dqi Q 900→≤826 at equal T; invsqrt −263.6 TEQ; dfthcsos −15.78% of `lambda_eff·T·Q`).

---

## 3. Workflows (31)

| Workflow | Trigger | Purpose |
|:--|:--|:--|
| `download_top10.yml` | dispatch / schedule | Downloads competition inputs + top-10 notebooks/outputs/logs (pagination + SHA-256 dedup), writes `analysis/top10_manifest.json` + `ANALYSIS_REPORT.md`, uploads `<450 MB` `top10-bundle` artifact, commits `analysis/` `[skip ci]` |
| `build_and_optimize.yml` | dispatch | Runs targeted optimizers, verifies across salts, packages `artifacts/submission.zip` + `verification_summary.json` |
| `arena_submit_pipeline.yml` | dispatch | Optionally refreshes top-10, builds or reuses best verified archive, **uploads by default**, publishes evidence bundle |
| `apex_submit.yml` | dispatch | Probe → optional harvest → build-or-reuse → highest verified selection → submit/poll in one job; **submit enabled by default** |
| `submit_best_archive.yml` | dispatch | Build-or-reuse best verified archive, safety gate (multi-salt pass, SHA-256 pin, `invsqrt.kmb`+`dqi.kmb` present), upload, ledger refresh, Release. **Submits by default** |
| `submit_and_sync.yml` | workflow_run / dispatch | Monotonic guard, Kaggle submit/poll, Release `submission-<sha12>`, commits `state/` + `README.md` |
| `probe_kaggle.yml` | dispatch | Read-only leaderboard / submissions snapshot → `probe/kaggle_state.json` |
| `truth_refresh.yml` | schedule (6h) / dispatch | Probe → audit Releases → rebuild `analysis/SCORE_LEDGER.{json,md}`. Never submits |
| `compact_probe.yml` | dispatch / push | Fresh-synthesis `invsqrt` family, static pricing, verification of competitive designs. Never submits |
| `ci.yml` | push / PR (`main`) | Mocked unit tests (Py 3.13 & 3.14) + integration (Py 3.13) |
| `chemistry_challenger.yml`, `deep_frontier.yml`, `harvest_top10.yml`, `harvest_record_evidence.yml`, `record_attempt.yml`, `arena_solve.yml`, `build_verify_submit.yml`, `submit_verified_archive.yml`, `frontier_*`, `lambda_*`, `kickmix_lab.yml`, `dfth_feasibility.yml`, `metric_sensitivity.yml`, `local_frontier_probe.yml`, `run_probe_verifiers.yml`, `evidence_ledger.yml`, `fetch_run_log.yml`, `diag_tests.yml`, `arena_probe_env.yml` | dispatch | Research / diagnostic / evidence variants (same safety contracts) |

All Kaggle-touching workflows pass `KAGGLE_API_TOKEN` exclusively via `${{ secrets.KAGGLE_API_TOKEN }}` and never echo it. `repo_sync.py` scans every staged diff for token patterns and rejects files >95 MiB. Binaries (`*.kmb`, `*.npz`, `*.fcidump`, `*.so`, `submission.zip`, `downloads/`, `artifacts/`) are git-ignored.

---

## 4. Top-10 code entries — content and why recombination cannot help

`analysis/top10_manifest.json` (2026-12-08) + `analysis/ANALYSIS_REPORT.md` analyse the 10 highest-scoring public entries (3.47 GB harvested). Deduplication yields:

* **1** unique `invsqrt` (`19ac00a3…`)
* **1** unique `dqi` (`d856de9b…` / `0af13d33…` depending on manifest vintage)
* **3** `dfthcsos` families (`738527f3…`, `b34ade9a…`, `c355cb09…`), only the first on the 33.62 frontier

| Rank | Kernel (`owner/slug`) | Claimed | Votes | Outputs |
|---:|---|---:|---:|---:|
| 1 | `evgendvorkin/google-quantum-ai-deep-eda-with-analogies` | 22.009 | 145 | 2 |
| 2 | `dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction` | 21.377 | 65 | 2 |
| 3 | `areebbb/qai-trim-the-loader-tune-the-circuit-33-62524` | 33.625 | 102 | 2 |
| 4 | `alexchilton/33-63-lb-which-circuits-survive-private-salt` | 33.622 | 119 | 1 |
| 5 | `ozertuu/google-quantum-ai-vqcc-33-62524-sota-apex` | 33.625 | 111 | 20 |
| 6 | `mzishran/google-quantum-ai-stress-tested-chemistry-refit` | 33.625 | 28 | 2 |
| 7 | `mizeroluckygall/quantum-circuits-33-62524-guarded-dqi-refit` | 33.625 | 58 | 4 |
| 8 | `ranjeet258/qcc-final-verified-v31` | 33.625 | 8 | 3 |
| 9 | `ghazarosbarseghyan91/vqcc-eda-errors-ablation-explainability-etc` | 33.290 | 24 | 1 |
| 10 | `goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62524` | 33.530 | 64 | 2 |

Ten entries resolve to **one portfolio** — the current archive. Selection among them is a no-op; the public frontier (`33.62521`) is a hard ceiling of the corpus, `1.056×` short of the record in GM (`1.187×` in cost product). This session therefore **re-downloads the current top-10 via Actions** (the frontier may have moved since 2026-12-07) and runs the structural optimizers — it does not claim a record from the old harvest.

---

## 5. Why every local lever is already saturated (measured, not assumed)

| Lever | Evidence in-repo |
|:--|:--|
| invsqrt rotation re-tuning (LP minimax) | Margin is the equioscillation optimum; gain `4.06e-6` TEQ |
| invsqrt greedy dropping | Every drop collapses `min_margin` and raises cost |
| invsqrt qubit compaction | Already `compact_ancilla_qubits_reset_aware`; 36→35 is −2.8%, needs ≤1-ancilla synthesis |
| invsqrt fresh synthesis (`compact_probe`) | **Measured** (run `47985014812`): best `keep_bits=33` → Q=40, 34,170 Toffoli, static cost 1,366,800 (`22.73×` frontier `60,127.79`); `keep_bits≤31` build-fail (clean-qubit / tolerance). GM if alone: `11.87`. **Not a path to the record.** |
| dqi repetition R | 0 failed shots across salts ⇒ R at Clopper-Pearson floor `1.19126` |
| dqi ancilla compaction | Live-interval colouring exact; peak live = 60 of 900 |
| dqi gate cancellation | Adjacent + windowed self-inverse at fixpoint; verifier T unchanged at 316,116 |
| dfthcsos weight refits (gauge, SLSQP, OWL-QN) | `error_1/2` pinned at `0.0199995` vs `0.020` wall; gauge rejected (`gram_drift=0`) |
| dfthcsos compact refits `(9,105,45)`, `(8,118,45)`, `(9,104,42)`, `(8,118,40)` | Infeasible: `error_1≈0.094`, `error_2≈0.19–0.20` — 5–10× over gate |
| dfthcsos `Lambda` lever (`Lambda=282.42`, `5.76×` floor) | **Proof-shaped closure** (`RECORD_CEILING_PROOF_2026-12-08.md`): `H2_I` endpoints fail oppositely; weight perturbations exceed headroom by `10⁷×`; re-solve direction closed by loader constraint (correlated dictionary needs `3.7×` mass for same residual; `lambda_h2` quadratic ⇒ `~14×` worse). Record needs `Lambda→200.87` (−28.9%) — unreachable by refit leaving ANGLE family untouched. |

Closing the remaining `18.7%` cost product requires a **new circuit family** for at least two benchmarks (cheaper ANGLE loader at identical words; smaller DQI decoder `Q→858` = +3.0% GM; different `(R,B,C)` with new loader). That is a research result needing `kickmix` ABI + verifier sources + `FeMoCo76o113e` integral + hours of multi-salt simulation per candidate — none in this checkout; workflows download them at run time.

---

## 6. Truthful score ledger

Scores come from three places, not interchangeable:

| Source | Meaning |
|:--|:--|
| Kaggle `publicScore` of a `COMPLETE` submission | Real leaderboard number |
| `worst_salt_gm_score` in a Release `verification_summary.json` | Local multi-salt verifier estimate |
| `claimed_score` in `analysis/top10_manifest.json` | Heuristic text extraction from notebook titles/logs |

`src/vqcc/ledger.py` reconciles the first (from `probe/kaggle_state.json`) with `state/best_submission.json` and verified Releases (`verified_archives.py`: Release counts only with both `submission.zip` + passing summary whose SHA-256 re-hashes to the zip). Result: `analysis/SCORE_LEDGER.{json,md}` with every claim tagged `verified` / `unverified` / `local_only`.

Current ledger (`2026-12-09T11:42Z`): best claim `33.6252` (`verified`, ref `59526548`, `dec6310efcbc`); best local-only `33.62501925` (`38c9c78a3a5d`); target achieved `NO`. Leaderboard top: `35.60678` (Entangled Team), `35.51231` (Z³C¹oherence), `35.03188` (Cat with 2 Qubits).

---

## 7. What this session does (GitHub Actions, PR-synced)

To avoid the tool-call-limit failure mode, every task lands as a **pull request** on this branch, merged in **descending order of the verified `submission.zip` score** they carry:

1. **PR-1 — Study (this file):** full-repository study + gap arithmetic. No submission.zip; merged last (score = study).
2. **PR-2 — Top-10 harvest:** `download_top10.yml` (`max_kernels=10`, aux sources on) → fresh `analysis/top10_manifest.json` + `ANALYSIS_REPORT.md` + `top10-bundle` artifact. Committed `[skip ci]`.
3. **PR-3 — Build + verify + submit:** `arena_submit_pipeline.yml` (`build_mode=optimize`, `download_top10=true`, `budget_minutes=270`, `target_gm=35.60678`, salts `,private-1,private-2,private-3`, `submit=true`) → `artifacts/submission.zip` + `verification_summary.json` → unconditional Kaggle upload → poll to `COMPLETE` → Release `arena-<sha12>` + `state/best_submission.json`. **Merged first** (highest verified score).
4. **PR-4 — Ledger refresh:** `truth_refresh.yml` → `analysis/SCORE_LEDGER.{json,md}` reconciling the new Kaggle score.

Honest success criterion: a record is claimed **only** when Kaggle returns `public_score > 35.60678` with `COMPLETE` for the exact submitted archive. A local worst-salt GM, however high, is a forecast. If the optimizer run lands below the record, the real score is reported as-is and `analysis/GAP_REPORT.md` shows the remaining shortfall per task.

---

## 8. Reproduction

```bash
# unit suite (mock-based, no competition binaries needed)
PYTHONPATH=src python -m pytest -q -m "not integration" tests/

# grader-exact arithmetic and lever budgets
PYTHONPATH=src python -m vqcc.score_model --target 35.60678 --markdown

# state probe (needs the Actions secret; run via probe_kaggle.yml)
KAGGLE_API_TOKEN=… PYTHONPATH=src python -m vqcc.probe_kaggle --out probe/kaggle_state.json
```

---

## 9. Session execution log

| Step | Workflow | Run ID | Status (2026-12-09T14:20Z) |
|:--|:--|:--|:--|
| Probe | `probe_kaggle.yml` | `48322468544` | queued (runner queue shared across parallel Arena sessions) |
| Top-10 download | `download_top10.yml` (`max_kernels=10`, aux=true) | `48322483927` | in_progress |
| Build + verify + submit | `arena_submit_pipeline.yml` (`build_mode=optimize`, `budget=270`, `target=35.60678`, `submit=true`) | `48322523538` | queued |
| Ledger refresh | `truth_refresh.yml` | _to dispatch after submit_ | pending |

**PR merge order (descending verified `submission.zip` score):**

| Order | PR | Score basis | State |
|---:|---|---|---|
| 1 | #112 — Audit evidence (historical 33.62520) | `33.62520` verified (ref `59526548`) | MERGED `725df02` |
| 2 | #115 — This study (PR-1) | study-only (no zip) | MERGED `fee22db` |
| 3 | #113 — Study + harvest | study-only | MERGED `2b3a0f9` |
| 4 | #116 — Study + harvest + submit | study-only | MERGED `08db68f` |
| 5 | #117 — Docs study | study-only | MERGED `69a3957` |
| 6 | _next PR_ — Actions results (top-10 manifest + submission evidence) | highest verified `submission.zip` from run `48322523538` | pending Actions completion; **merged first** among remaining |

All PRs open at session start (`#112`, `#113`, `#115`) plus parallel-session PRs (`#114`, `#116`, `#117`) are now merged. The next PR (Actions results) will be merged first among any remaining PRs because it carries the highest verified `submission.zip` score.

*The `submission.zip` itself is never committed to git (`.gitignore`); it lives as an Actions artifact + GitHub Release asset (`arena-<sha12>`). The real Kaggle `publicScore` is recorded in `state/best_submission.json` + `analysis/SCORE_LEDGER.md` after polling to `COMPLETE`.*
