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

**Coverage limitations:** the ten entries, notebooks, logs, raw output files, and their listed submission ZIPs were downloaded and hash-verified. All 18 essential official competition input files were reported missing for this run, so it is not a complete competition-bundle download. The workflow attempted referenced auxiliary datasets/kernels, but Kaggle rate-limited 59 of 60 source references (HTTP 429); one dataset succeeded. The generated `analysis/ANALYSIS_REPORT.md` explicitly labels these as known gaps. Do not describe either essential-input or auxiliary-source coverage as complete. A separate earlier pack from run `48462597877` is also retained under `research/top10/48462597877/` and includes a different supporting-source inventory; do not combine per-run counts.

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
- At the initial repository snapshot, GitHub reported **0 open PRs**, **160 merged PRs**, and **11 closed-unmerged PRs** (171 total). After other active branches opened work, PRs **#180** and **#181** were open alongside this branch's PR **#182**. The first two had `CONFLICTING` mergeability against the advanced base; they were not merged or rewritten from this branch. PR #182 must be refreshed after the merge synchronization and final evidence. The committed `analysis/PR_RANKING.md` is stale; refresh it from verifiable `submission.zip` evidence rather than PR titles or local estimates.

## Credential and security notes

The repository's earlier credential diagnostics reported HTTP 401 from Kaggle on 2026-12-09. The 2026-12-10 top-10 Actions harvest could retrieve code entries and outputs, but this does not prove upload authorization, and its latest run reported all 18 essential competition input files missing. The GitHub integration in this session returns HTTP 403 `Resource not accessible by integration` for the repository Actions-secrets public-key endpoint, so this session cannot inspect or replace repository secrets. No credential value was copied into this audit, committed, placed in a URL, or passed as a workflow input. Treat any credential shared in chat as exposed and rotate it through Kaggle/GitHub settings; do not put it in a workflow input or commit it.

The submission path must not bypass Stage-B/SHA checks. An invalid submission credential, spent daily quota, or duplicate refusal must be reported as a blocker rather than described as a successful Kaggle submission.

## Optimization / submission run and PR synchronization

`Arena Submit Pipeline` run **48465070934** was dispatched on this branch with `build_mode=optimize`, `budget_minutes=270`, top-10/auxiliary downloads enabled, `submit=true`, the four Stage-B salts, and `target_gm=35.66331`. It remained queued and was cancelled before any workflow step ran. It produced no build, `submission.zip`, verifier result, or Kaggle submission; do not treat it as a failed optimization or a score result.

While the run was queued, `origin/main` advanced to `b67a9d4` with additional scoring/auth diagnostics, source-integrity changes, an earlier top-10 evidence pack (`48462597877`), and submit/build workflow changes. These changes were merged into this current branch. The four conflicting top-level top-10 files were resolved in favor of the later `48462758372` snapshot; the earlier evidence remains separately preserved under `research/top10/48462597877/`. The main-repository changes also add the newer SHA-pinned build handoff, ranking logic, and tests. One upstream test file contains synthetic token-shaped fixtures; new stream-integrity tests were split into a separate test module so the repository's staged-secret scanner can continue to reject token-like literals.

PR **#182** is this branch's PR. PRs **#180** and **#181** are separate open branches that GitHub last reported as conflicting with the then-current base. No other branch was edited. Do not merge a conflicting PR or claim a score based on its title/body. The local merge work and PR checks still need a post-push validation. At the last successful poll, sign-off run **48462750592** was still re-verifying the selected archive across salts; a later status query hit GitHub API rate limiting (HTTP 403), so its final outcome is unknown.

Next actions:
1. Push the synchronized current branch and let its Python 3.13 Actions tests finish; local Python 3.11 has no pytest installed and cannot substitute for CI.
2. Recheck sign-off run **48462750592** and any new Action artifact/Release after API limits clear. Only inspect a resulting `submission.zip` after matching its SHA-256 to the passing four-salt summary.
3. Refresh PR ranking from exact archive SHA and Kaggle terminal status, not PR titles, code-entry claims, or local estimates. Submit the highest eligible archive through the guarded path when no active attempt/quota conflict exists.
4. Merge this PR only after required checks pass. Merge other open PRs only once their conflicts are resolved and checks/evidence support the merge; keep all local work on this branch.

**No current-branch optimization `submission.zip`, new Kaggle submission, or score above the user target is confirmed.**
