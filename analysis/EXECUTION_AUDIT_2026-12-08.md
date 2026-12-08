# Repository and competition execution audit — 2026-12-08

## Scope and evidence boundary

This audit follows the checked-out `arena/8d954ee2-google-verifiable-quantum-circ` branch at base commit `97ebd294684e269e8ea138a8326d1dd2f9fc2bb1`. It covers the repository's README, Actions workflows, tracked analysis/state/manifest files, `src/vqcc` implementation and optimizer modules, tests, plus the recorded Kaggle probe and submission evidence. The tracked top-10 analysis and manifest are preserved in `analysis/ANALYSIS_REPORT.md` and `analysis/top10_manifest.json`; this audit does not re-label heuristic notebook/title score extraction as authoritative Kaggle scores.

The workspace has no downloaded competition binary inputs, `kickmix.so`, or candidate archives; those files are intentionally excluded by `.gitignore`. Kaggle competition data and submission endpoints are not directly accessible from this sandbox. Thus, no new verifier run, archive build, Kaggle upload, or score is claimed here. GitHub Actions is the configured route for those operations, using the repository's `KAGGLE_API_TOKEN` secret without copying credentials into source or logs. The current GitHub CLI credential cannot enumerate Actions secret values/metadata (the secrets API returned HTTP 403); the action's own preflight step is the only safe check of whether the required secret is configured.

## Competition contract and score model

The deliverable is a zip containing `invsqrt.kmb` (or `.kmx`), `dqi.kmb` (or `.kmx`), and `dfthcsos/` with contiguous `angle_k_0...angle_k_n` circuits and `submission.npz`. Each benchmark must pass its official verifier. The overall score is the geometric mean of each reference-cost/submission-cost ratio, so a change in one task multiplies the product of all three ratios:

- **invsqrt:** `Q × (Toffoli + T/4)` including the verifier's priced rotation synthesis. Width, restored input/scratch and per-input phase accuracy are acceptance conditions.
- **dqi:** `R(ε₊) × Q² × T`. The syndrome restoration and phase contract are checked over 102,400 shots; failures increase cost and exceeding the failure bound rejects the task.
- **dfthcsos:** `λ_eff × T_total × Q_total`. The factorization, angle circuits and rotation tree are jointly validated; the strict approximation/normalization/energy gates and 128-qubit ANGLE cap apply.

The relevant source of implementation detail is `analysis/METRIC_INTERNALS_2026-12-07.md`, with score arithmetic in `src/vqcc/score_model.py`. A local multi-salt score is a screening estimate, not a Kaggle leaderboard result. Submission-hash-seeded randomized tests mean byte changes re-draw some verifier shots; only completed Kaggle scoring can establish the public score.

## Repository architecture reviewed

- **Data acquisition:** `src/vqcc/kaggle_client.py` paginates competition code entries, retrieves notebook/output material and referenced data sources, hashes/deduplicates files, and safely unpacks archives. `download_top10.yml`, `harvest_top10.yml`, `probe_kaggle.yml`, and companion diagnostics expose this through Actions.
- **Notebook/output analysis:** `src/vqcc/analyze_entries.py`, `src/vqcc/harvest.py`, and `src/vqcc/circuit_anatomy.py` produce the manifest, comparisons, and circuit inventory. `analysis/ANALYSIS_REPORT.md` currently says ten entries were analyzed and reports a highest *claimed/extracted* score of 33.62521. It also records shared circuit hashes and candidate counts. This is not proof that the ten entries are numerically ordered by verified score: the code-list API did not provide authoritative scores and extraction is heuristic.
- **Optimization/build:** `src/vqcc/optimizers/{invsqrt_opt,dqi_opt,dfthcsos_opt}.py` implement task-specific circuit transformations and searches. `src/vqcc/build_submission.py` discovers a candidate pool, runs optimizers, verifies candidate combinations on the configured salts, selects a portfolio, and packages a zip. `src/vqcc/select_submission.py` compares a built archive to releases only if each has a valid all-salts-passing summary with matching archive identity.
- **Verification/scoring:** `src/vqcc/verifier_runner.py`, `src/vqcc/score_model.py`, and `src/vqcc/dfth_cost.py` adapt verifier runs and calculate benchmark/portfolio costs. The full verifier integrations require the competition download and compatible Python/runtime binaries, not present in this checkout.
- **Upload/state/sync:** `src/vqcc/arena_submit.py` uses the Actions secret, checks the live daily limit, uploads, polls a terminal Kaggle status, and records a result. `src/vqcc/submission_guard.py` is the stricter monotonic/quota path. `src/vqcc/repo_sync.py` is responsible for size/secret-safe GitHub release and repository-state synchronization.
- **Tests:** the mocked/unit suite exercises client, parsing, score arithmetic, candidate selection, safety checks, submission/guard logic, and helpers. Python 3.11 sandbox result: `210 passed, 1 skipped, 6 deselected` with integration tests excluded. This is not a substitute for the competition-binary verifier run under the Actions Python 3.13 environment.

## Existing top-10 result and optimization limit

The recorded top-10 comparison indicates extensive duplication rather than ten independent frontier solutions: one shared `invsqrt` family, one shared `dqi` family, and a small number of `dfthcsos` variants. The repository's own `analysis/GAP_TO_RECORD_2026-12-07.md`, `analysis/CAN_RECOMBINATION_BREAK_THE_RECORD.md`, and `analysis/COMPETITION_STUDY_2026-12-07.md` document previous multi-salt sweeps that did not improve the strongest archive. Their recorded structural bottlenecks are the `dqi` width-squared term and the need for a new feasible `dfthcsos` factorization/loader; small parameter retuning and recombination alone did not close the product-cost gap.

The latest checked-in authenticated snapshot, `probe/kaggle_state.json` (probed 2026-12-07), listed a public high score of **35.49916**, a second-place score of **35.43960**, and this account's best completed score as **33.62520**. `state/best_submission.json` associates the account's then-current best with submission ref `59500120`, archive digest `38c9c78a…`, and a `COMPLETE` public score of 33.6252. These are timestamped prior observations, not a live leaderboard check. The user's requested **35.60678** target is 0.10762 above that observed high and is not supported by any result currently recorded in this checkout.

The old candidate archive is not present locally. The best available exact zip should therefore be selected from a verified GitHub Release/Actions artifact in Actions, not reconstructed or guessed. A new candidate must pass the configured salts, and its ZIP digest must match the verification summary, before it is considered. For a score claim, the workflow must also produce a Kaggle submission reference whose polling result is `COMPLETE` and whose returned public score exceeds the prior best.

## Actions / PR execution notes

The repository already contains `Arena Submit Pipeline` (`.github/workflows/arena_submit_pipeline.yml`), which can optionally download the ten code entries and competition data, optimize/build, multi-salt verify, select the strongest verified release, submit, poll, and upload its artifacts. Its `build_mode=optimize`, `download_top10=true`, full four-salt list, and `submit=true` options cover the requested path. Do not interpret a successful dispatch as a score result: inspect its workflow summary, downloadable artifacts, and submission reference. The optimization job has a long runtime and the Kaggle scoring stage can take tens of minutes.

The ordinary download workflow commits refreshed analysis only on `main`; on a research branch it emits a branch artifact. A branch dispatch should therefore not be assumed to have changed `main`. Release creation remains repository-wide even when dispatched from a branch, and an unconditional submit workflow can consume one of the account's limited daily submissions. The first full pipeline dispatch (Actions run `47981750666`) passed its credential preflight and unit tests but failed in the download stage; it produced no archive and submitted nothing. The standalone top-10 run (`47982232095`) was cancelled while queued behind a repository-wide concurrency lock. This PR scopes that workflow's lock by ref before retrying, so parallel research refs do not replace its pending run.

## Validation performed

```text
PYTHONPATH=src .venv/bin/python -m pytest -q -m 'not integration' tests/
210 passed, 1 skipped, 6 deselected
```

No ZIP is included in this PR: no competition binaries or locally verifiable archive were available, and inventing a ZIP or reporting an unverified score would not meet the competition's acceptance contract.
