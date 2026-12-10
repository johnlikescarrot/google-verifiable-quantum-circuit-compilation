# google-verifiable-quantum-circuit-compilation

Automated research, optimization, multi-salt verification, Kaggle submission, and repository synchronization pipeline for the Kaggle Featured Competition [`google-verifiable-quantum-circuit-compilation`](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation).

## Current campaign checkpoint (2026-12-10)

The requested threshold is **strictly above 35.66331**, not a verified score.
The fresh top-10 public Code archive completed; its supporting-source gaps,
Actions artifact link, full-repository inventory, submission/build run IDs and
resumption commands are recorded in
[`analysis/CAMPAIGN_2026-12-10_4dc15452.md`](analysis/CAMPAIGN_2026-12-10_4dc15452.md).
Never pass Kaggle credentials as plaintext workflow inputs: use the
`KAGGLE_API_TOKEN` repository/environment secret only.

## Architecture

The pipeline is organized into three automated stages executed on GitHub Actions (`ubuntu-latest`, Python `3.13` for `kickmix/kickmix.so` ABI compatibility):

```text
.
├── .github/workflows/
│   ├── ci.yml                     # Unit tests (Python 3.13 & 3.14) + integration tests (Python 3.13)
│   ├── download_top10.yml         # R1: Download & analyze top-10 Kaggle code entries
│   ├── archive_top10_complete.yml # R1a: Preserve every top-10 file in a content-addressed artifact
│   ├── build_and_optimize.yml     # R2: Optimize circuits, multi-salt verify, package submission.zip
│   └── submit_and_sync.yml        # R3/R4: Monotonic guard, Kaggle submit/poll, Release & repo sync
├── src/vqcc/
│   ├── __init__.py                # Shared constants (COMPETITION_SLUG, REF_COST, TARGET_GM_SCORE, quotas)
│   ├── kaggle_client.py           # Kaggle Bearer API client, top-10 fetcher & disk-budget manager
│   ├── top10_evidence.py          # Complete SHA-256 inventory + content-addressed top-10 archive
│   ├── analyze_entries.py         # Notebook/log/output analyzer -> analysis/ANALYSIS_REPORT.md
│   ├── verifier_runner.py         # Official 3-task multi-salt verifier adapter & GM calculator
│   ├── optimizers/                # Targeted optimizers for invsqrt, dqi, and dfthcsos
│   ├── build_submission.py        # Portfolio builder & submission.zip packager
│   ├── submission_guard.py        # Monotonic worst-salt guard, daily quota guard & Kaggle submit/poll
│   ├── compact_probe.py           # Fresh-synthesis invsqrt probe (the one unmeasured lever)
│   └── repo_sync.py               # Size-safe (<95 MB) & secret-safe git sync, Releases, --pull-local
├── analysis/                      # Synced top-10 manifest and analysis report
├── state/
│   └── best_submission.json       # Monotonic submission state & Kaggle history
└── tests/                         # Unit & integration test suite
```

## Security & GitHub Secret Setup (`KAGGLE_API_TOKEN`)

**This repository is `PUBLIC`.** Never commit Kaggle credentials (`KGAT_*` tokens), `.kaggle/` files, `.env` files, or large competition binaries (`*.kmb`, `*.npz`, `*.fcidump`, `submission.zip`) to git.

Configure the Kaggle Bearer token strictly as a GitHub Actions Repository Secret:

1. In GitHub: **Settings -> Secrets and variables -> Actions -> New repository secret**
   - **Name:** `KAGGLE_API_TOKEN`
   - **Value:** your `KGAT_*` Kaggle API token
2. Or via GitHub CLI (using a PAT with `repo` and `workflow` scopes):
   ```bash
   gh secret set KAGGLE_API_TOKEN
   ```
3. All workflows pass `KAGGLE_API_TOKEN` exclusively via `${{ secrets.KAGGLE_API_TOKEN }}` runtime environment variables and never echo it to logs. `repo_sync.py` scans every staged diff and file for token patterns before committing and rejects any staged file larger than `95 MiB`.

## Workflows

| Workflow | Trigger | Purpose |
| :--- | :--- | :--- |
| `download_top10.yml` | `workflow_dispatch` / schedule | Downloads competition inputs, top-10 notebooks/outputs/logs (with `nextPageToken` pagination & SHA-256 deduplication), generates `analysis/top10_manifest.json` and `analysis/ANALYSIS_REPORT.md`, uploads `< 450 MB` `top10-bundle` artifact, and commits `analysis/` with `[skip ci]`. |
| `archive_top10_complete.yml` | `workflow_dispatch` | Downloads all ten entries and every listed output, hashes all files (including unpacked members), uploads a complete content-addressed `top10-complete-<run>` artifact, and commits readable notebooks/logs/receipts plus the full inventory to the dispatched branch. Never submits to Kaggle. |
| `build_and_optimize.yml` | `workflow_run` (`download_top10`) / `workflow_dispatch` | Runs targeted optimizers for `invsqrt`, `dqi`, and `dfthcsos`, verifies candidates across multiple salts (`""`, `private-1`, `private-2`, `private-3`), packages `artifacts/submission.zip`, and emits `artifacts/verification_summary.json`. |
| `arena_submit_pipeline.yml` | `workflow_dispatch` | Optionally refreshes the top-10 and referenced sources, builds or reuses the best verified archive, uploads it to Kaggle by default, and publishes a bounded evidence bundle. |
| `apex_submit.yml` | `workflow_dispatch` | Runs the probe → optional top-10 harvest (with optional referenced datasets/kernel sources) → build-or-reuse → highest fully verified selection → Kaggle submit/poll path in one job; submission is enabled by default. |
| `chemistry_challenger.yml` | `workflow_dispatch` | Selectively downloads chemistry metadata and only the referenced public parts, verifies candidate assemblies with the official verifier, and submits only an exact archive that passes every salt and beats the baseline. |
| `submit_and_sync.yml` | `workflow_run` (`Build and Optimize Submission`) / `workflow_dispatch` | Downloads `verification-summary` and `submission.zip` (artifact or Release), runs `vqcc.submission_guard`, submits to Kaggle only on strict monotonic improvement, polls until `COMPLETE`/`ERROR`, uploads `submission.zip` to GitHub Release `submission-<sha12>`, and commits `state/best_submission.json` + `README.md` with `[skip ci]`. |
| `kaggle_auth_diag.yml` | `workflow_dispatch` | Records the exact HTTP status of four Kaggle endpoints plus the `kaggle` SDK's `authenticate()` outcome into `probe/kaggle_auth_diag.json`, so a revoked credential is distinguishable from a 429 storm. Never submits. |
| `compact_probe.yml` | `workflow_dispatch` / `push` (probe module) | Builds the fresh-synthesis `invsqrt` family (`vqcc.compact_probe`), prices each `keep_bits` design with the official cost formula from static counts, verifies the competitive ones with the official verifier, and records `analysis/COMPACT_PROBE.{json,md}`. Never submits, so it cannot consume a daily slot. |
| `ci.yml` | `push` / `pull_request` (`main`) | Runs mocked unit tests across Python `3.13` and `3.14`, plus Python `3.13` integration tests when competition binaries are present. |

## Complete top-10 evidence vs. optimizer bundle

The ordinary `top10-bundle` is a **bounded optimizer input**, not a complete
archive: files are prioritised and anything beyond 440 MiB is skipped.  Use the
complete workflow when the requirement is to preserve every submitted file:

```bash
gh workflow run archive_top10_complete.yml --ref <branch> \
  -f limit=10 -f download_aux_sources=true -f retention_days=30
```

The resulting `top10-complete-<run>` Actions artifact contains:

- `blobs/<sha256>/<filename>` — every distinct downloaded notebook, log,
  metadata file, receipt, raw output, and submission ZIP exactly once;
- `entries/<rank>_<owner>__<slug>/FILES.json` — an explicit mapping for all ten
  entries, including byte-identical submissions that share a blob;
- `supporting/` — readable competition-input and auxiliary dataset/kernel
  files; `supporting_files` and `supporting_sources` in the manifest distinguish
  downloaded files from sources skipped by the configured budget;
- `text/` and `media/` — readable copies also committed under
  `research/top10/<run>/`; and
- `manifest.json`, `RESTORE.md`, and a verification report.

Unpacked submission members are inventoried with their SHA-256 and mapped to the
raw ZIP that contains them, so a 1 GB DQI circuit is not stored twice.  Re-run
the integrity check with:

```bash
PYTHONPATH=src python -m vqcc.top10_evidence verify \
  --stage-dir artifacts/top10_complete
```

## Verification & Monotonic Submission Guard

Stage B selects among all verified candidate triples by maximizing the minimum geometric-mean score across tested salts (then prefers the best default-salt score). This is more faithful to the portfolio objective than independently minimizing each task's worst-salt cost; the chosen counts and scores are included in the verification summary.

Kaggle evaluates submissions using a private `--salt` seed and enforces a strict limit of **`5` submissions per UTC day**. `src/vqcc/submission_guard.py` prevents wasted quota and score regressions:

1. **Multi-Salt Gate:** Requires `all_salts_pass == true` in `artifacts/verification_summary.json` across `["", "private-1", "private-2", "private-3"]` and verifies `submission.zip` SHA-256 integrity.
2. **Monotonic Gate:** Requires `worst_salt_gm_score > best_local_worst_salt_gm_score` and `submission_zip_sha256 != best_submission_sha256`.
3. **Daily Quota Protection:** Syncs live history from `competition_submissions` to count today's UTC submissions. Reserves `2` of the `5` daily slots unless `worst_salt_gm_score > 35.60678` (`TARGET_GM_SCORE`, the latest public record observed on 2026-12-08) or `delta >= 0.005` (`MIN_SUBMISSION_DELTA`), or `--force-reserve` is explicitly supplied.
4. **Confirmed Polling:** Polls Kaggle submission history with bounded backoff until `COMPLETE` or `ERROR` before updating `state/best_submission.json`.

## Two-Way Repository Synchronization (`R4`)

GitHub Actions commits updated `analysis/`, `state/best_submission.json`, and `README.md` back to `main` (and attaches `submission.zip` to GitHub Releases under `submission-<sha12>` to stay within GitHub's 100 MB git object limit and 500 MB Actions artifact quota).

To synchronize your local workspace with the latest remote commits and Release metadata:

```bash
PYTHONPATH=src python -m vqcc.repo_sync --pull-local
```

To also download the best Release assets (`submission.zip` and `verification_summary.json`) into `artifacts/`:

```bash
PYTHONPATH=src python -m vqcc.repo_sync --pull-local --download-release
```


## Truthful score ledger (`ledger` / `verified_archives`)

Scores in this repository come from three different places, and they are not interchangeable:

| Source | Meaning |
| :--- | :--- |
| Kaggle `publicScore` of a `COMPLETE` submission | a real leaderboard number |
| `worst_salt_gm_score` in a release `verification_summary.json` | the local multi-salt verifier's estimate |
| `claimed_score` in `analysis/top10_manifest.json` | heuristic text extraction from notebook titles/logs |

`src/vqcc/ledger.py` reconciles the first (from `probe/kaggle_state.json`) with
`state/best_submission.json` and the list of *verified* Releases produced by
`src/vqcc/verified_archives.py` (a Release counts only when it carries both
`submission.zip` and a passing `verification_summary.json`, and the zip re-hashes to
the summary's `submission_zip_sha256`). The result is committed as
`analysis/SCORE_LEDGER.json` + `analysis/SCORE_LEDGER.md`, where every claim is tagged
`verified`, `unverified` or `local_only`.

Two workflows drive it:

| Workflow | Trigger | Purpose |
| :--- | :--- | :--- |
| `truth_refresh.yml` | schedule (6 h) / dispatch | probe Kaggle -> audit Releases -> rebuild the ledger -> commit. Never submits. |
| `submit_best_archive.yml` | dispatch | build-or-reuse the best verified archive, run the safety gate (multi-salt pass, SHA-256 pin, `invsqrt.kmb` + `dqi.kmb` present), upload with `arena_submit`, refresh the ledger, publish the Release. **Submits by default; set `submit=false` only for an explicit dry run.** |

```bash
# rebuild the ledger locally (needs a probe report and a verified list)
PYTHONPATH=src python -m vqcc.ledger --probe probe/kaggle_state.json \
  --state state/best_submission.json --verified-json artifacts/verified_archives.json
```

## Local Testing

Run the full mocked unit test suite on Python 3.13 or 3.14:

```bash
PYTHONPATH=src pytest -v -m "not integration" tests/
```

<!-- SYNC_STATUS_START -->
## Submission & Sync Snapshot

Last synchronized **2026-12-09T15:40Z**. The ledger
(`analysis/SCORE_LEDGER.md`) is the authority; this block only restates it.

| Metric | Value |
| :--- | :--- |
| Competition | `google-verifiable-quantum-circuit-compilation` |
| Target GM Score | `> 35.60678` |
| Best Verified Kaggle Score | `33.6252` (ref `59526548`, COMPLETE) |
| Best Local Worst-Salt GM (4/4 salts) | `33.62501925` (archive `dec6310efcbc`) |
| Highest local GM (2 salts, not submittable) | `33.62514367` (`f0585759e2f1`) |
| Best Verified Archive SHA-256 | `dec6310efcbc…` |
| GitHub Release Tag | `record-dec6310efcbc` |
| Target Achieved | `NO` |
| Recorded Submissions | `11` COMPLETE — 9 at `33.6252`, 2 early at `27.32`/`28.10` |
| Kaggle credential state | **`401 Unauthenticated`** — the `KAGGLE_API_TOKEN` Actions secret must be re-issued |
| Last Checked (UTC) | `2026-12-09T15:39:00Z` |

Every Kaggle endpoint answers `401 {"code":401,"message":"Unauthenticated"}` for a
present, well-formed `KGAT…` token (`analysis/KAGGLE_AUTH_PROBE_*.md`), so no
harvest, no build from public artefacts and **no submission** is possible: the
failure is a credential, not a rate limit. Re-issue the token at
<https://www.kaggle.com/settings/api> and update the `KAGGLE_API_TOKEN` secret; the
schedules resume on their own.

Two 2026-12-09 dispatches of `Submit Best Archive` passed selection and the safety
gate and failed at upload, with the reason now persisted on the branch:
`analysis/rounds/SUBMIT_FAILURE_48336895599.md` (the highest-GM archive has only a
two-salt summary) and `analysis/rounds/SUBMIT_FAILURE_48337989172.md` (`401`).

The target is a dated observation: the last authenticated leaderboard read
(2026-12-08) showed `35.60678` (Entangled Team), `35.51231` and `35.03188`.
`analysis/STUDY_AND_CEILING_2026-12-09.md` and `analysis/LOADER_FRONTIER.md` show
what would have to be *built* to exceed it, and why re-packaging cannot.
<!-- SYNC_STATUS_END -->

## Current state (2026-12-09)

* **Blocker:** the `KAGGLE_API_TOKEN` Actions secret is inactive (`401
  Unauthenticated` on every endpoint since 2026-12-08T18:46Z). Diagnose with
  `gh workflow run kaggle_auth_diag.yml`; the result is committed as
  `probe/kaggle_auth_diag.json`. Re-issue the token in Kaggle settings and update
  the secret to resume.
* **Study:** `analysis/REPO_STUDY_2026-12-09_arena9a20a08b.md` (whole repository, scoring
  contract, evidence chain, 12-lever audit, corrections to earlier notes) and
  `analysis/SESSION_2026-12-09.md` (what this session ran and why it stopped).
* **Pipeline fixes:** a degraded probe no longer reports a previous day's quota
  as today's, and the Release picker no longer selects an archive the uploader
  will refuse for incomplete salt coverage.
**2026-12-09 status:** `KAGGLE_API_TOKEN`
is rejected by Kaggle (`401 Unauthenticated` on both the official SDK's token
introspection and the direct Bearer REST path, measured in run `48326345819` and
independently by three `Kaggle Auth Diagnosis` runs). Uploads cannot start until the
token is rotated or `KAGGLE_USERNAME`/`KAGGLE_KEY` are set. The upload code path itself
was also repaired in this session (it aborted on the Kaggle CLI login banner before
trying the bearer transports), and the highest verified archive remains `dec6310efcbc`
at GM `33.625019` / Kaggle `33.62520`.

The target is based on the read-only Kaggle probe from 2026-12-08T03:49:47Z, which
observed a public leaderboard high of `35.60678` (GitHub Actions run
[47981756498](https://github.com/johnlikescarrot/google-verifiable-quantum-circuit-compilation/actions/runs/47981756498)).
This is a dated observation, not a guarantee that the leaderboard has not changed since.
