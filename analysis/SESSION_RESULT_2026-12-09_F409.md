# Repository review and Actions attempt — 2026-12-09

## Outcome (not a record claim)

- Best previously confirmed Kaggle score: **33.62520**.
- Requested target: strictly **greater than 35.60678**. Not achieved.
- Actions run: https://github.com/johnlikescarrot/google-verifiable-quantum-circuit-compilation/actions/runs/48321971984
- Dispatch: top-10 download enabled, referenced auxiliary sources enabled, optimization enabled, 150-minute budget, four salts, submission enabled, duplicates allowed.
- Upload failed with Kaggle's **Authentication required** message. No submission reference or public score was returned.
- Selected archive recorded in failure evidence: `dec6310efcbca2b7f4505b71d1caff08d3e0703b9a760afa1a1ca8c0c1833cd0`, 151,417,397 bytes. Selection does not demonstrate a new build or fresh verification.
- The download step was best-effort and retained a manifest dated 2026-12-08. A green step therefore does **not** demonstrate a fresh, complete top-10 harvest.
- The run uploaded `arena-submission-and-top10-evidence` as an Actions artifact. Release publication was skipped after upload failure.
- Attempt to update `KAGGLE_API_TOKEN` using GitHub's encrypted secret API was denied HTTP 403 (integration permissions). No credential was written into repository files.

## Review scope and findings

Reviewed repository structure, README, package requirements, task constants, score and best-state ledgers, top-10 manifest, probe snapshot, scoring model, official-verifier adapter, historical optimization/feasibility reports, and download/build/submission workflow paths. This is not a claim that every line of every repository file was reviewed.

The architecture separates harvesting (`kaggle_client`), artifact analysis (`analyze_entries`), task optimization and portfolio packaging (`build_submission`, `optimizers`), salted verification (`verifier_runner`), release selection (`select_submission`), quota-aware submission (`arena_submit`, `submission_guard`), and synchronization (`repo_sync`). Competition binaries and integral data are downloaded on Actions, not available in this checkout. The local test suite uses mocks for those integrations.

Historical reports consistently find a public-artifact plateau around 33.625, although their corpus dates and unique-component counts differ. Those reports do not prove a global optimum. Fresh harvesting and genuinely cheaper circuits remain necessary to establish improvement. The requested target requires roughly a 15.8% reduction in the product of the three costs relative to the recorded baseline. Repackaging duplicate archives does not supply that reduction.

## Reporting defect fixed

`fetch_top_kernels` previously marked any nonempty output-record list as `ok`, even if every record contained a download error. It now reports `partial_output`, counts listed and failed files, persists skipped kernel records in the manifest, and clears stale skipped-kernel state on subsequent fetches.

`analyze_entries` now surfaces known harvest gaps, including legacy manifests incorrectly marked `ok`, missing notebook paths, entry-count shortfalls, skipped kernels, and failed/skipped auxiliary sources. Absence of recorded gaps is explicitly not independent proof of all-file completeness. The change does not bypass resource guards, imply that unavailable logs exist, or treat claimed notebook scores as verified leaderboard scores.

## Validation

`PYTHONPATH=src .venv/bin/pytest -q -m 'not integration' tests/`

**453 passed, 7 deselected** on Python 3.11. Production Actions uses Python 3.13; official competition integrations are not validated by these mock tests.

## Remaining blocker

The repository's Kaggle credential must be repaired in Actions secrets before another download/upload attempt can be meaningful. The current GitHub integration cannot update that secret. After repair, rerun the pipeline on this branch, inspect coverage warnings, verify the selected archive's SHA and salted summary, submit it, and record the terminal Kaggle result. No successful submission or score above the target should be inferred from this attempt.
