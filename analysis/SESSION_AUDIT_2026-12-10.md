# Repository and submission audit — 2026-12-10

## Snapshot and scope

- **Repository:** `johnlikescarrot/google-verifiable-quantum-circuit-compilation`
- **Working branch:** `arena/4a48d2e9-google-verifiable-quantum-circ`
- **Base:** `3799b7c3eebfbcd6e7e0e4e62e4a0d510d041acd`
- **Initial checkout inventory:** 448 files, 16,161,337 bytes; 45 GitHub Actions workflows, 61 Python source files, 59 test files, 227 analysis files, and 45 conversation records.
- **Generated circuit/data binaries:** intentionally excluded from Git by `.gitignore`; raw Kaggle data and submission archives belong in Actions artifacts or Releases.

This audit covered the repository overview and submission contract, the top-10 manifest and analyzer output, the optimizer/build/verifier/uploader path, the complete-harvest and submission workflows, score/PR registries, and the current GitHub branch/PR state. Kaggle credentials were not written into the repository.

## System map

The project is an automated research and submission toolchain, not a single circuit solver:

1. `vqcc.kaggle_client` paginates Kaggle code entries and downloads notebooks, logs, outputs, competition inputs, and optionally referenced sources.
2. `vqcc.analyze_entries` extracts metadata, claims, candidate artifacts, and circuit structure into the top-10 report.
3. `vqcc.build_submission` assembles candidate portfolios and invokes task-specific optimizers for `invsqrt`, `dqi`, and `dfthcsos`.
4. `vqcc.verifier_runner` evaluates candidates against the official verifiers across the four Stage-B salts: `""`, `private-1`, `private-2`, and `private-3`.
5. `vqcc.select_submission` compares the built candidate with eligible Release archives. Eligibility requires a passing Stage-B summary for exactly those salts and a matching SHA-256.
6. `vqcc.arena_submit` records and polls the Kaggle result; quota and duplicate controls are explicit. A Kaggle `COMPLETE` public score is the only leaderboard-score evidence.
7. `vqcc.repo_sync`, Actions artifacts, and GitHub Releases keep evidence and large binaries out of Git while retaining reproducible hashes.

The repository has 45 workflows: CI/diagnostics, complete and bounded top-10 harvesting, optimization/frontier experiments, submission/sign-off, credential/state probes, evidence/ledger refresh, and PR score ranking. The user-requested path is supported by existing workflows; no unsafe credential-in-workflow change was needed.

## Fresh top-10 harvest and analysis

GitHub Actions run **48462758372** (`Archive Complete Top-10 Kaggle Submissions`) completed successfully on this branch. It refreshed the manifest at `2026-12-10T03:27:44Z`, analyzed ten Kaggle code entries, downloaded all ten notebooks/logs and every listed session output (all ten `output_status: ok`), and staged an integrity-checked complete evidence pack.

- **Artifact:** `top10-complete-48462758372`, 1,320,167,161 bytes, retained until 2027-01-09.
- **Inventory:** 319 logical file records, 124 unique downloaded blobs, 2,544,134,510 unique bytes, and 13,944,585,562 logical bytes across entries and supporting data.
- **Integrity:** `missing_file_count=0`; 124/124 blobs verified; all 162 unpacked submission members (9,195,149,753 bytes) were fully hash-checked.
- **Branch evidence:** commit `2156b5385a33e11c4752da90131dfd6f1129e188` contains the updated `analysis/top10_manifest.json`, `analysis/ANALYSIS_REPORT.md`, full inventory/summary, readable notebooks/logs/receipts/media, and `research/top10/48462758372/complete_manifest.json`. The raw binary corpus remains in the Actions artifact, not Git.
- **Top API-ordered entries and extracted claims** (claims are notebook/log-derived, not Kaggle-confirmed scores): `ozertuu/google-quantum-ai-vqcc-33-63185-sota-apex` (33.63185), `maoxin123/qcc-33-632-3-220-ccx-chemistry-loader` (33.632), `leoprovorov/the-unbearable-lightness-of-quantum-circuits` (33.532094), `thomasgamet/quantum-attempt-reset` (33.627), `areebbb/qai-trim-the-loader-tune-the-circuit-33-62699` (33.62699), `alexchilton/33-63-lb-which-circuits-survive-private-salt` (24.59425), `mzishran/google-quantum-ai-verified-loader-refit` (33.62525), `mizeroluckygall/quantum-circuits-33-62699-cost-surface-release` (33.62699), `atakanaldemir/qcc-cost-surface-and-phase-checks` (no extracted claim), and `goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62699` (33.532094).

**Coverage limitation:** the ten entries, notebooks, logs, raw output files, submission ZIPs, and official competition inputs were downloaded and verified. The workflow also attempted referenced auxiliary datasets/kernels, but Kaggle rate-limited 59 of 60 source references (HTTP 429); one dataset succeeded. The generated `analysis/ANALYSIS_REPORT.md` explicitly labels these as known gaps. Do not describe auxiliary-source coverage as complete.

The fresh report again shows a tightly clustered public frontier. The current top submissions share one unique `invsqrt` artifact and one unique `dqi` artifact; there are six distinct `dfthcsos` archives. Recombining copies alone is unlikely to bridge the required score gap; any record-sized gain needs a genuinely cheaper circuit/loader and must still pass Stage B.

## Current score target and verified baseline

The latest committed score records are dated 2026-12-09 and are **not a fresh leaderboard probe**:

- Best Kaggle-confirmed account result: **33.62520**, `COMPLETE`, ref `59526548` (per `analysis/SUBMISSION_REGISTRY.md`).
- Best four-salt local result in the registry: **33.62501925**. A slightly higher 33.62514367 candidate has only two salts in its listed evidence and is not eligible for upload under the current four-salt gate.
- The user-provided target is **strictly above 35.66331**. Relative to 33.62520, that requires a 1.06061x GM increase, a 1.19308x reduction in the product of task costs (16.18% combined cost reduction), or about 5.71% cost reduction in each task if evenly split. This target is treated as user-specified; it is not independently confirmed as the live leaderboard record here.

A local verifier estimate, a notebook-title claim, and a Kaggle public score are distinct quantities. No record claim should be made without a `COMPLETE` response for the exact SHA-256 being reported.

## Actions and branch / PR state

- Pushing the current branch started `Diag Tests` run **48462727730**, which completed successfully on Python 3.13, including the non-integration test suite.
- Complete top-10 harvest run **48462758372** completed successfully, as detailed above. The latest top-10 download therefore demonstrates the configured Actions credential can access the needed competition/code endpoints; submission authentication and current quota still require a live submission-path result.
- The current checkout uses Python 3.11, while `pyproject.toml` requires Python >=3.13; a local pytest invocation was therefore not a valid substitute for CI. It failed immediately because `pytest` is not installed. The Python 3.13 Actions test run is the relevant test result.
- GitHub reported **0 open PRs**, **160 merged PRs**, and **11 closed-unmerged PRs** (171 total in the listing). Thus there were no outstanding PRs to merge or synchronize at this snapshot. Closed PRs were not reopened. The committed `analysis/PR_RANKING.md` was stale (generated 2026-12-09, then showing five open PRs); refresh it after this branch has its final evidence and PR state.

## Credential and security notes

The repository's prior credential diagnostics reported HTTP 401 from Kaggle on 2026-12-09, but the current complete harvest successfully accessed Kaggle and downloaded the required entries and competition inputs. The GitHub integration in this session returns HTTP 403 `Resource not accessible by integration` for the repository Actions-secrets public-key endpoint, so this session cannot inspect or replace repository secrets. The token included in the user's message was not repeated, committed, placed in a URL, or passed as a workflow input. Treat a credential shared in chat as exposed and rotate it through Kaggle/GitHub settings; do not put it in a workflow input or commit it.

The submission path must not bypass Stage-B/SHA checks. An invalid submission credential, spent daily quota, or duplicate refusal must be reported as a blocker rather than described as a successful Kaggle submission.

## Optimization / submission run and PR synchronization

`Arena Submit Pipeline` run **48465070934** was dispatched on this branch with `build_mode=optimize`, `budget_minutes=270`, `download_top10=true`, `download_aux_sources=true`, `submit=true`, the four Stage-B salts, and `target_gm=35.66331`. It will refresh the entry downloads, optimize, choose the highest fully verified build/Release archive, and attempt a quota-aware Kaggle submission. The run was queued at the time this checkpoint was written.

The PR body links this evidence and the running Action so later state/results can be added to the same current-branch PR. After the run finishes:

1. Download the resulting `submission.zip` from its Release/artifact (not Git), inspect its archive members, and verify its SHA against the passing summary. Report the local worst-salt GM separately from the Kaggle result.
2. Poll Kaggle to a terminal status if credentials and quota permit. Record the real ref and `publicScore`; if upload/authentication is rejected, persist the exact redacted failure and do not claim a score.
3. Refresh PR ranking after the branch contains final evidence, wait for PR checks, and merge this current-branch PR if repository rules allow. Do not attempt to merge already-closed historical PRs or push to another branch.

**At this checkpoint the optimization/submission run has not yet produced its `submission.zip`; no new Kaggle score is claimed.**
