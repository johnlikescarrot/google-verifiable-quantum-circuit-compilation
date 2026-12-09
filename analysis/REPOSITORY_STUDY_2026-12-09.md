# Whole-repository study and competition status — 2026-12-09

## Executive summary

This repository is a research and automation system for Kaggle competition `google-verifiable-quantum-circuit-compilation` (`competitionId=161954`). It already contains the full workflow chain for harvesting public code artifacts, extracting and comparing circuit candidates, optimizing and packaging a submission, running the competition verifiers over multiple salts, uploading to Kaggle, and recording the result.

The most recent committed evidence is clear about the objective:

- The current Kaggle leaderboard leader observed by the read-only probe is **35.60678** (probe time `2026-12-09T11:41:57Z`); the requested threshold is strictly greater than that.
- The account's best completed Kaggle score in that probe is **33.62520**, ref `59526548`.
- The best verified local archive estimate is **33.62501924877879**. This is a verifier estimate, not a Kaggle score.
- The available top-10 harvest is broad (10 entries, 3,210,956,152 downloaded bytes in the recorded run), but its best public claimed score is only **33.62524**. The score claims are text/receipt extractions, not authoritative per-entry Kaggle scores.
- Therefore this checkout does **not** contain evidence of a `submission.zip` scoring above 35.60678. The repo's own analysis says that copying/recombining the public frontier is insufficient; the score gap requires a newly synthesized or substantially improved circuit family. No result should be described as a record until the exact archive passes official verification and Kaggle returns a `COMPLETE` public score strictly above 35.60678.

The requested high-level tasks map to existing workflows. The exact production job is `Apex Submit (branch-scoped, single job)` (`.github/workflows/apex_submit.yml`): it can probe, harvest, optimize/build, verify, select an archive, submit and poll, and publish evidence. The workflow's fallback can submit an existing verified Release if a new build fails; that may repeat a known score and does not establish that a new score has been achieved. Submission limits and the shared Kaggle token make duplicate concurrent submissions a real operational risk.

## 1. Scope and evidence boundary

This review covers the checked-out tree at base commit `8497d383296e2bb1d4abc784e33bb80b58bf3b19`: project documentation/configuration, all tracked Python package modules, the test suite, the Actions workflow definitions, analysis reports, harvest manifest, score ledger, state, and probe snapshot. Large downloaded competition binaries and generated archives are intentionally excluded by `.gitignore`; this checkout does not include the 3+ GB downloaded harvest bundle or a current `submission.zip`.

This study relies on committed, timestamped evidence rather than assuming that workflow names or local predicted scores prove a live competition result. In particular, `analysis/SCORE_LEDGER.{json,md}` is newer than the README's embedded sync snapshot, so the ledger/probe are the appropriate score evidence. The README snapshot dated 2026-12-07 is stale and should not be mistaken for the latest account state.

## 2. Repository map

| Component | Main paths | Responsibility |
|---|---|---|
| Competition client and harvest | `src/vqcc/kaggle_client.py`, `src/vqcc/harvest.py`, `src/vqcc/probe_kaggle.py` | Authenticated Kaggle API access, paginated code listing, retry/backoff for throttling, session outputs and referenced sources, safe extraction, digesting/deduplication, and read-only competition/account snapshots. |
| Notebook/output analysis | `src/vqcc/analyze_entries.py`, `src/vqcc/circuit_anatomy.py`, `analysis/top10_manifest.json`, `analysis/ANALYSIS_REPORT.md` | Extracts notebook text, logs and receipts; identifies candidate files, basic circuit structure, duplicate hashes and techniques; writes reports and manifests. Extracted score claims are heuristic. |
| Build and search | `src/vqcc/build_submission.py`, `src/vqcc/optimizers/{invsqrt_opt,dqi_opt,dfthcsos_opt}.py`, `src/vqcc/portfolio_search.py`, `src/vqcc/portfolio_rank.py` | Locates candidates, transforms/sweeps task circuits, constructs portfolio combinations, and packages candidate archives. |
| Metric and official verification | `src/vqcc/verifier_runner.py`, `src/vqcc/score_model.py`, `src/vqcc/dfth_cost.py`, `src/vqcc/gap_report.py` | Runs official task verifiers when the competition bundle is available, parses their output, calculates the competition's geometric-mean score and produces task-level gap reports. |
| Submission and safety | `src/vqcc/arena_submit.py`, `src/vqcc/submit_archive.py`, `src/vqcc/submission_guard.py`, `src/vqcc/select_submission.py`, `src/vqcc/release_picker.py` | Submits and polls, selects verified archives, applies digest/salt/quota/monotonic checks on guarded paths, and records terminal Kaggle responses. These paths have different policies: the Apex workflow is deliberately unconditional after archive selection, while guarded workflows can refuse a submission. |
| State, evidence, and sync | `src/vqcc/ledger.py`, `src/vqcc/verified_archives.py`, `src/vqcc/reconcile_state.py`, `src/vqcc/evidence.py`, `src/vqcc/repo_sync.py` | Reconciles Kaggle result, local verifier estimate, and verified Release evidence; publishes small reports/state safely; keeps large zips out of git. |
| Research modules | `src/vqcc/{compact_probe,frontier_probe,frontier_search,frontier_study,lambda_candidate,lambda_frontier,lambda_gauge,lambda_lever,lambda_refit,metric_sensitivity,kickmix_lab,chemistry_challenger}.py` and `src/vqcc/tools/` | Experiments with circuit families, cost proxies, chemistry factorizations, parameter refits and measured feasibility. Several require the official competition binaries and cannot be validated from this checkout alone. |
| Workflows | `.github/workflows/*.yml` | CI, diagnostics, harvesting, optimization, probing, verifier experiments, gated/unconditional submissions, Releases and ledger refreshes. See §5. |
| Tests | `tests/` | Mocked client, parser, scoring, optimizer, verifier adapter, ledger, archive safety and workflow helper contracts. The full verifier integration requires the competition bundle/runtime. |

Security/size conventions: `.gitignore` excludes `.kaggle/`, environment files, `.kmb`, `.kmx`, `.npz`, `.fcidump`, `.so`, `submission.zip`, downloads, and generated artifacts. The README documents `KAGGLE_API_TOKEN` as an Actions secret and repository sync code as size/secret checked. Do not copy tokens or large competition binaries into commits or logs.

## 3. Scoring model and bottleneck

The competition's score is the geometric mean of three reference-cost ratios:

```text
GM = ((REF_invsqrt / cost_invsqrt)
    * (REF_dqi / cost_dqi)
    * (REF_dfthcsos / cost_dfthcsos)) ** (1/3)
```

The checked-in reference costs and scoring model are in `src/vqcc/__init__.py` and `src/vqcc/score_model.py`. The task costs documented in `analysis/ANALYSIS_REPORT.md` are:

- `invsqrt`: `Q * (T_CCX + (T_T + n_rot * (0.56*log2(1/eps) + 5.3))/4)`; the input-width, clean-scratch and approximation constraints are hard gates.
- `dqi`: `R(eps_+) * Q^2 * T`; syndrome restoration, no `Z_POW`, a strict failure bound and verifier shot tests are hard gates.
- `dfthcsos`: `lambda_eff * T_total * Q_total`; approximation/energy/normalization constraints and the per-angle qubit cap are hard gates.

Using the latest local verified estimate, the requested threshold is about **1.05894x** higher in GM than the incumbent. Since GM is inversely proportional to the cube root of the cost product, the product of all three costs must fall by about **15.785%** (or more) to exceed 35.60678. This arithmetic does not imply that a valid circuit meeting the gates exists.

Previous repo studies identify the incumbents as structurally constrained: the DQI repetition factor is at its zero-failure floor for the measured public candidate; small rotation/refit retuning does not yield the required gap; and a candidate portfolio assembled from duplicated public artifacts cannot synthesize a new lower-cost circuit. These are empirical/model-backed findings in the archived studies, not an impossibility theorem for all future circuit families. The sensible path to a new record is a verifiable structural improvement, not repeated repacking of the same frontier artifacts.

## 4. Top-10 harvest: what is and is not established

`analysis/top10_manifest.json` records a Kaggle `scoreDescending` query with `limit=10`, fetched at `2026-12-08T18:05:08Z`; it records **3,210,956,152 bytes** across competition files and harvested material. All ten listed entries have `output_status: ok` in this manifest, and the report analyzes their notebooks/logs/receipts and outputs. The manifest has 10 entries, in the reported order:

| Listed rank | Kernel | Extracted/claimed score | Output files |
|---:|---|---:|---:|
| 1 | `evgendvorkin/google-quantum-ai-deep-eda-with-analogies` | 22.00900 | 2 |
| 2 | `dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction` | 21.37712 | 2 |
| 3 | `areebbb/qai-trim-the-loader-tune-the-circuit-33-62524` | 33.62524 | 2 |
| 4 | `alexchilton/33-63-lb-which-circuits-survive-private-salt` | 33.62172 | 1 |
| 5 | `ozertuu/google-quantum-ai-vqcc-33-62524-sota-apex` | 33.62524 | 20 |
| 6 | `mzishran/google-quantum-ai-stress-tested-chemistry-refit` | 33.62524 | 2 |
| 7 | `mizeroluckygall/quantum-circuits-33-62524-guarded-dqi-refit` | 33.62524 | 4 |
| 8 | `ranjeet258/qcc-final-verified-v31` | 33.62524 | 3 |
| 9 | `ghazarosbarseghyan91/vqcc-eda-errors-ablation-explainability-etc` | 33.29009 | 1 |
| 10 | `goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62524` | 33.530348 | 2 |

Important qualification: the API's code listing order is requested as score-descending, but the numeric `claimed_score` shown above is extracted from titles, notebook text, or receipts; it is **not** an authoritative score returned for each code entry. Do not use the table as an official leaderboard. `analysis/ANALYSIS_REPORT.md` summarizes deduplication as one unique `invsqrt`, one unique `dqi`, and three distinct `dfthcsos` families in this harvest. The repeated `submission.zip` files and associated output files are evidence to inspect, not proof of new official scores. The repo's `.gitignore` correctly leaves the large binaries in the Actions/download artifact rather than tracking them.

The persisted manifest is the result of a prior successful harvest, not evidence that a new harvest was completed in this turn. The dedicated `Download and Analyze Top 10 Kaggle Entries` workflow is the supported way to refresh it; it also uploads a bounded top10 bundle and handles retries for Kaggle 429 throttling. A harvest run should be considered complete only after its run concludes successfully and its artifact/manifest has all ten records, not merely because a dispatch was accepted.

## 5. Actions audit and execution policy

The workflow inventory includes, among others:

- **Harvest/probe:** `download_top10.yml`, `harvest_top10.yml`, `probe_kaggle.yml`, `truth_refresh.yml`.
- **Build/verify/research:** `build_and_optimize.yml`, `build_verify_submit.yml`, `arena_submit_pipeline.yml`, `apex_submit.yml`, `deep_frontier.yml`, `frontier_study.yml`, `lambda_frontier_search.yml`, `local_frontier_probe.yml`, `compact_probe.yml`, `chemistry_challenger.yml`, plus task/diagnostic workflows.
- **Submit/synchronize:** `submit_and_sync.yml`, `submit_verified_archive.yml`, `submit_best_archive.yml`, `submit_best_archive`/gated variants, and `apex_submit.yml`.
- **CI:** `ci.yml` runs mocked tests; integration tests are conditional on the official bundle.

`apex_submit.yml` consolidates the user's requested end-to-end behavior into a single dispatch: read-only probe, optional top-10/source harvest, competition essentials, optimize and multi-salt verification, best archive selection, optional Kaggle upload/poll, artifact/Release publication, and state sync to the dispatched ref. It defaults to submission enabled. By contrast, `submit_best_archive.yml` applies a verified-archive and submission-safety gate, and `submit_and_sync.yml` enforces a monotonic/quota policy. An operator must not confuse these workflows: unconditional submission can consume a daily Kaggle slot even if it only re-submits an existing score.

Operational findings already recorded by this repo include Kaggle HTTP 429 responses under shared-token contention, a five-per-UTC-day submission ceiling in the configured safety logic, concurrent agents racing Actions/API limits, and long-running verifications. The appropriate safeguards are one harvest at a time, one deliberate submit workflow at a time, full digest-linked verification evidence, and poll-to-terminal status before updating score claims. The current committed probe is marked `degraded: true`; its leaderboard/account snapshot is dated and should not be represented as a fresh live check without a new successful probe.

## 6. Result ledger: observed score versus estimate

The latest committed score ledger (`analysis/SCORE_LEDGER.md`, generated `2026-12-09T11:42:14Z`) reports:

| Evidence | Value | Meaning |
|---|---:|---|
| Public leaderboard leader | 35.60678 | Latest recorded public Kaggle score; dated probe evidence. |
| Best account submission | 33.62520, ref `59526548` | Kaggle `complete` result. |
| Best verified local archive | 33.62501924877879, SHA-12 `38c9c78a3a5d` | Multi-salt local verifier estimate pinned to a verified Release. |
| Top-10 claimed frontier | 33.62524 | Notebook/receipt extraction; not per-entry Kaggle authority. |
| Strict requested target | `> 35.60678` | Not achieved in the committed ledger. |

The account history shows repeated completed submissions at 33.62520, including multiple SHA variants. Re-uploading an unchanged or lower archive cannot be described as an improvement, and a local verifier estimate above a target would still not establish the Kaggle public score. To prove the user-specified objective, keep the exact ZIP SHA-256 in the verification summary and Release, obtain a Kaggle submission reference, poll it to `COMPLETE`, and check Kaggle's returned public score is **strictly greater than 35.60678**.

## 7. Repository quality and limitations

- The project has meaningful unit coverage for score arithmetic, Kaggle client pagination/retries, analysis, archive selection, submit state and safety validation. CI on Actions is the source of truth for the declared Python 3.13+ runtime; the local sandbox in this checkout has no `pytest` module installed, so a local pytest result is not claimed here.
- Integration correctness depends on competition assets and the `kickmix` extension. Passing mocked tests alone does not certify actual circuit acceptance or score.
- Score metadata has multiple provenance classes. The ledger correctly distinguishes Kaggle-completed score, verified local estimate and heuristic claimed score; preserve that distinction in future PRs, logs and release notes.
- Generated archives/data belong in Actions artifacts or Releases, not Git objects. Manifests and small textual analyses are appropriate tracked outputs; very large harvest bundles are not.
- The repository has accumulated multiple overlapping workflows. For future execution, prefer the documented end-to-end path and avoid firing equivalent submitters concurrently. The separate workflows are useful for diagnosis/research, but make concurrency and quota discipline essential.

## 8. Reproducible review pointers

```text
README.md                                  project architecture and secret/size conventions
analysis/top10_manifest.json              10-entry harvest metadata and downloaded byte count
analysis/ANALYSIS_REPORT.md               notebook/output comparison and candidate deduplication
analysis/SCORE_LEDGER.{json,md}            latest committed Kaggle/local/leaderboard evidence
probe/kaggle_state.json                   timestamped probe (currently marked degraded)
state/best_submission.json                account submission history and best-known state
src/vqcc/kaggle_client.py                 harvest/API implementation
src/vqcc/build_submission.py               candidate discovery, optimizer orchestration, packaging
src/vqcc/verifier_runner.py                official verifier adapter and multi-salt summary
src/vqcc/arena_submit.py                   uploader/poller used by the Apex path
src/vqcc/submission_guard.py                monotonic/quota-gated submission path
.github/workflows/apex_submit.yml           one-job full harvest/build/submit pipeline
.github/workflows/download_top10.yml         dedicated top-10 harvest workflow
.github/workflows/build_and_optimize.yml     optimizer and multi-salt candidate build workflow
.github/workflows/ci.yml                     automated test workflow
```
