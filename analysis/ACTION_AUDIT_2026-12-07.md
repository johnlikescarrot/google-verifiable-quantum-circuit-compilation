# Competition Pipeline Audit — 2026-12-07

## Scope

Reviewed the tracked repository contents: the top-10 analysis and manifest, the Kaggle downloader/analyzer, candidate portfolio builder, all three task optimizers, official-verifier adapter, submission guard, repository synchronization code, GitHub Actions workflows, tests, and the repository's recorded submission state. The existing `ANALYSIS_REPORT.md` contains the per-entry notebook/output analysis and task-specific optimization bottlenecks; this note records the independently observable Actions outcome for this audit.

## Top-10 acquisition and analysis

- GitHub Actions run **47751564054** (“Download and Analyze Top 10 Kaggle Entries”) completed successfully.
- `analysis/top10_manifest.json` records **10 ranked entries**, with notebooks/output status and extracted candidates; `analysis/ANALYSIS_REPORT.md` details their claimed scores and common circuit techniques.
- The report's highest public claimed score is **33.62521**. Multiple top entries reuse identical `invsqrt`, `dqi`, and DF-THC assets; the strongest bottleneck is DF-THC cost/loader design, not another small rotation retune.

## Build and verification evidence

- GitHub Actions run **47801417125** (“Build and Optimize Submission”) completed successfully, including its Python 3.13 tests, build, multi-salt verification step, verification-summary upload, and candidate-release publication.
- Its candidate is recorded as **GM 33.62502** in release `candidate-38c9c78a3a5d`. A second candidate release, `candidate-40861bdd6de0`, is also recorded at GM 33.62502.
- This does **not** establish a score above 35.49916 (or the repository's earlier 35.36103 target). The repository reports a best local worst-salt score of **28.09535** and does not contain a verified archive above either threshold.

## Submission attempt and observed state

- Dispatched the existing “Submit Best Archive and Sync Repo” workflow against source build run **47801417125**, with its normal monotonic/quota guard enabled (not forced and not dry-run).
- Workflow run **47842015599** completed successfully. The synchronized `state/best_submission.json` afterwards still reports: best Kaggle score **33.6252** (ref **59482755**), best local worst-salt score **28.09535**, no best-submission SHA, no submission release tag, and an empty recorded-submissions history.
- Therefore, this audit cannot claim that the candidate was submitted or accepted by Kaggle. The workflow completed, but its final state records no new submission. The guard is designed to require a valid multi-salt pass and a strict improvement before submission; the available state does not expose the precise rejection reason.

## Validation and limits

- Local mocked/unit tests: **88 passed, 1 skipped, 6 deselected** (Python 3.11 environment; integration tests were excluded).
- The build Actions run reports successful Python 3.13 integration/test step execution.
- The sandbox can query GitHub Actions metadata but cannot fetch Actions log/artifact blobs, and direct Kaggle access is outside this environment's permitted outbound hosts. Consequently, the archived ZIP contents and the detailed submit-guard decision could not be independently inspected here.
- A Kaggle API credential was included in the request text. It was not copied into this repository or used by this audit; because it has been exposed in chat, revoke/rotate it and keep any replacement only in the repository's Actions secret store.

## Conclusion

The repository already has an automated top-10 → optimize/verify → guarded-submit pipeline, and Actions have successfully produced candidate archives. The evidence available in repository state supports a best candidate score of 33.62502, not the requested record-breaking threshold; no accepted new Kaggle submission is recorded. Do not describe this result as record-breaking or submitted without a Kaggle submission reference and score confirming it.
