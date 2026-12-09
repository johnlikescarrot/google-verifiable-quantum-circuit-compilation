# Research status and evidence limitations — 2026-12-09

This is an audit of the checked-in pipeline and its existing reports, not a claim
that every notebook or binary was independently re-evaluated in this session.
The competition slug in this repository is **google-verifiable-quantum-circuit-compilation**;
the URL in the request uses a different spelling.

## Repository map and evidence

* `src/vqcc/kaggle_client.py`, `harvest.py`, and the download workflows fetch
  code, inputs and outputs; `analyze_entries.py` produces the manifest/report.
* `build_submission.py`, `optimizers/`, and `verifier_runner.py` construct and
  verify candidates; `portfolio_rank.py` and `select_submission.py` select them.
* Submission workflows and `submission_guard.py` / `arena_submit.py` implement
  different policies: some enforce improvement/quota checks, others try to
  submit regardless. Inspect the actual workflow before dispatching it.
* `analysis/` contains many earlier experiments. Their conclusions should be
  treated as hypotheses/measurements with their stated conditions, not proofs of
  global optimality. In particular, a toy refit or failed sweep does not rule
  out all new circuit designs.
* `tests/` contains mocked and integration tests; integration depends on the
  official downloaded binaries and the required Python version. Git excludes
  large competition files and submission archives.

The last checked-in top-10 manifest was fetched **2026-12-08 18:05 UTC** with
`scoreDescending` and 10 entries; it records 3,210,956,152 downloaded bytes and
`ok` output status for all ten. Actual code-list response score fields are not
provided in that manifest, while scores extracted from titles/logs are heuristics;
the ranking should not be equated with the competition leaderboard. The report
`ANALYSIS_REPORT.md` lists seven matching invsqrt and dqi binaries and three
chemistry families, with three notebooks having no extracted candidate. This is
not a proof that every referenced input or output has been preserved. The
successful Actions run **48124829254** produced a size-capped bundle, not a
complete 3.21 GB archive, expiring on 2026-12-09 18:05 UTC. It cannot establish
that all notebooks, logs, data and auxiliary sources remain retrievable.

## Score and gap

The most recent *successful* Kaggle probe whose data is retained in the
repository is from **2026-12-08 18:46 UTC**. The 2026-12-09 11:41 probe was
**degraded** and carried leaderboard and submission data forward; it cannot
establish today's leaderboard, quota, or account best. The carried-forward
records show Kaggle submission `59526548` COMPLETE at **33.62520** and the
observed top score **35.60678**. `solve-f0585759e2f1` is a later release with
local GM 33.62514367311312, **not** a Kaggle score; any multi-salt and archive
integrity claims must be checked from its certificate and bytes before use.

For constant references and the repository's geometric-mean model, exceeding
35.60678 from 33.62520 requires a score multiplier greater than 1.058931 and a
product of the three costs below `(33.62520 / 35.60678)^3` of the baseline,
i.e. a reduction greater than about **15.784%**. A small change to the current
frontier is therefore insufficient. Earlier work proposes DQI circuit synthesis,
smaller inverse-square-root circuits, or a new chemistry factorization/loader;
none is demonstrated here as a record-breaking candidate.

## Execution risks and follow-up

* Scheduled run **48291227356** failed on 2026-12-09 at competition-input download
  before harvest/build/submission; Actions marked the later steps skipped. The
  sandbox cannot fetch hosted Actions logs directly, so the error cause is not
  established by the job status alone.
* A workflow's green status or locally estimated score is not a Kaggle result.
  Require full archive hash, verifier results, actual upload receipt and a
  `COMPLETE` public score to substantiate a result. Never fabricate a PR score.
* Run a fresh top-10 harvest and record missing/oversized files and limitations;
  preserve full permitted inputs/outputs separately rather than assuming the
  capped short-lived bundle contains everything. Validate any new candidate
  against official verifiers before submitting, and reconcile its actual
  submission receipt and score through a PR.
* The target is not achieved by the documented Kaggle results. No claim is made
  that this audit generated a record-breaking archive.
