# Repository audit — 2026-12-09

Branch: `arena/52b534e5-google-verifiable-quantum-circ`

Base recorded by Arena: `8497d383296e2bb1d4abc784e33bb80b58bf3b19`

Audit snapshot: after merging PR #125 into `main` at `1aef3c0`.

This report distinguishes measured repository/Kaggle facts from hypotheses. It
does not claim a new leaderboard score.

## 1. Scope and method

The audit inspected the working tree, Git history, source, tests, workflows,
state, existing research, and the synchronized conversation archive. Machine
readable inventories are committed alongside this report:

- `analysis/CODE_AUDIT_2026-12-09.json` — 93 Python files, 42,677 lines,
  1,688,663 bytes under `src/` and `tests/`.
- `analysis/WORKFLOW_AUDIT_2026-12-09.json` — 34 workflows and 36 jobs, with
  triggers, permissions, concurrency, and job names.
- `analysis/CONVERSATION_AUDIT_2026-12-09.json` — 45 transcripts, 6,077 steps,
  3,020 recorded tool calls, and six explicit user inputs. The audit stores
  counts and timestamps only, not transcript text.

The original request asked for a score above `35.36103`; the authenticated
leaderboard has since moved. The operative target in the current repository is
therefore **35.60678**, the latest observed #1 score.

## 2. Architecture and execution flow

| Layer | Main modules/workflows | Responsibility |
| --- | --- | --- |
| Acquisition | `kaggle_client.py`, `harvest.py`, `download_top10.yml`, `harvest_top10.yml`, `wide_harvest.yml`, `archive_top10_complete.yml` | Download competition binaries, code entries, notebooks, logs, metadata, and listed outputs. |
| Evidence | `analyze_entries.py`, `circuit_anatomy.py`, `top10_evidence.py` | Parse harvested entries, compare artifacts, inventory every file, and stage a complete content-addressed evidence pack. |
| Construction | `build_submission.py`, `optimizers/`, `chemistry_challenger.py`, `compact_probe.py` | Assemble and optimize `invsqrt`, `dqi`, and `dfthcsos` candidates. |
| Verification | `verifier_runner.py`, `metric_sensitivity.py`, `select_submission.py`, `verified_archives.py` | Run official Stage-B verifiers across four salts, rank candidates, and bind claims to archive hashes. |
| Submission | `submission_guard.py`, `arena_submit.py`, `submit_*.yml`, `apex_submit.yml` | Apply quota/monotonicity policy, upload an archive, and record Kaggle receipts. |
| Audit/sync | `ledger.py`, `repo_sync.py`, `release_selection.py`, evidence workflows | Maintain the score ledger, publish Releases, synchronize branches, and guard staged commits. |

Important policy details:

- A candidate is not a result until its full archive hash, multi-salt verifier
  evidence, and Kaggle `COMPLETE` receipt agree.
- `select_submission.py` requires Stage-B summaries for `""`, `private-1`,
  `private-2`, and `private-3`.
- `verified_archives.py` recognizes `candidate-`, `arena-`, and `submission-`
  Release prefixes. A `solve-*` Release is not automatically a verified score.
- Many workflows can publish or submit. Dispatch only the intended workflow;
  a green workflow is not evidence of an improved Kaggle score.

## 3. Top-10 evidence status

The checked-in `analysis/top10_manifest.json` was fetched at
`2026-12-08T18:05:08Z`. It contains ten entries and 39 listed output files:

- all ten entries have `output_status: ok`;
- listed outputs total **2,642,991,048 bytes**;
- SHA-256 deduplication leaves **35 unique output blobs** totaling
  **2,139,504,685 bytes**;
- identical submission ZIPs occur at ranks 1/6 and 3/7/8;
- the DQI family includes a single **1,014,611,760-byte** blob;
- the public set contains one `invsqrt.kmb` family, one DQI family, and three
  chemistry `submission.npz` families.

The ordinary `top10-bundle` is intentionally capped at 440 MiB and excludes or
deprioritizes large DQI/sample files. It is an optimizer cache, **not** a complete
archive of the ten submissions.

PR #125 added the complete counterpart and was merged. The new workflow:

1. downloads all ten entries and every listed output;
2. hashes every downloaded and unpacked file;
3. stores each distinct file once under `blobs/<sha256>/`;
4. keeps an explicit `FILES.json` mapping for every rank;
5. reuses raw ZIP blobs for unpacked members and now stream-verifies those
   members against their recorded hashes;
6. uploads the full pack as a 30-day Actions artifact; and
7. commits readable text/media evidence and manifests, never multi-gigabyte
   binaries.

The complete archive workflow was dispatched on this branch as run
**48326503991**. Its outcome was not known when this report was written. Until
it succeeds, the complete-pack claim remains pending runtime evidence.

Validation for PR #125 before merge:

- focused evidence tests: **5 passed**;
- full non-integration suite after the final evidence changes: **455 passed,
  7 deselected**;
- all 32 workflow YAML files present at that time parsed; the current audit
  parsed all 34;
- `compileall` and `git diff --check` passed.

After synchronizing the merged `main`, the current non-integration suite was
**486 passed, 7 deselected**; all 34 workflow YAML files and the three audit JSON
files parsed successfully.

## 4. Score status and mathematical gap

Latest authenticated repository probe: `2026-12-09T14:38:13Z`.

| Item | Value |
| --- | ---: |
| Observed leaderboard #1 | **35.60678** |
| Our best Kaggle-backed score | **33.6252** |
| Best Kaggle ref | `59526548` |
| Best local worst-salt GM | `33.62501924877879` |
| Local archive SHA-12 | `38c9c78a3a5d` |
| Target achieved | **No** |

From the repository's geometric-mean model, exceeding `35.60678` requires:

- GM multiplier: **1.058931×**;
- cost-product multiplier: **1.187418×**; or
- **15.784%** aggregate cost reduction.

Repackaging the public frontier cannot supply that improvement: the harvested
high-scoring entries collapse to the same three artifact families at roughly
`33.62524`. A record requires new synthesis or a materially different valid
factorization, followed by official four-salt verification and a Kaggle upload.

Existing research identifies DQI synthesis, inverse-square-root qubit
compaction, and a joint chemistry `(lambda_eff, T, Q)` refit as possible levers.
The measured compact-`invsqrt` design is not competitive (`Q=40`, 34,170
Toffoli-like gates, static cost 1,366,800). The chemistry `Lambda` lever is
razor-edge constrained by `E_gap`; naive scans either fail feasibility or do not
reduce the metric enough. These are research directions, not demonstrated record
paths.

## 5. Operational constraints and failure modes

- Local Python is 3.11; official integration requires Python 3.13 and the
  downloaded verifier binaries. Use Actions for integration evidence.
- Direct Actions artifact/log downloads from this sandbox fail because Azure
  and the Actions results receiver are outside allowed egress. Bridge bytes via
  Actions artifacts, Releases, or committed evidence; do not retry the same
  direct download.
- Kaggle's shared token has produced HTTP 429 failures when sibling harvests run
  concurrently. Serialize expensive harvests and preserve retry/backoff.
- `gh secret list` and the Actions permissions API are unavailable to the
  integration token. Workflow preflight checks are the source of truth for
  `KAGGLE_API_TOKEN`.
- Some historical reports disagree on baseline dimensions (`Q=36`/`T=12,870`
  versus `Q=37`/`T=13,108`). Reconcile any candidate against official verifier
  output rather than inheriting a report's dimensions.
- `solve-f0585759e2f1` has local GM `33.62514367311312` and no Kaggle score in the
  current ledger. Audit its archive/certificate before considering submission.

## 6. Immediate execution queue

1. Observe complete archive run **48326503991**; on success, inspect the
   committed per-entry notebooks/logs and the full artifact digest.
2. Observe build/optimization run **48322710417**. Its unit/integration step
   passed; the build/optimize/multi-salt step was still running at audit time.
3. Audit Release `solve-f0585759e2f1` without treating its local GM as a Kaggle
   result.
4. Analyze the complete top-10 notebook/log evidence for any mechanism absent
   from the current public artifact families.
5. Only submit an archive that is hash-bound, passes all four official salts,
   and clears the incumbent floor. Record the actual Kaggle receipt and score
   through a merged PR.

No submission was made by this audit, and no score above `33.6252` is claimed.
