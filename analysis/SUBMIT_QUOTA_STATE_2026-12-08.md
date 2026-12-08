# Submission state, 2026-12-08 05:08Z: the account is out of Kaggle quota

Evidence: `analysis/SUBMIT_FAILURE.md` (written by the pipeline itself on Actions run
`47990951966`, branch `arena/c4a505fe-google-verifiable-quantum-circ`) and the
`arena_submit` result JSON it persisted.

```json
{
  "sha256": "dec6310efcbca2b7f4505b71d1caff08d3e0703b9a760afa1a1ca8c0c1833cd0",
  "archive_bytes": 151417397,
  "local_worst_salt_gm_score": 33.62501924877879,
  "today_submissions_before": 5,
  "max_daily_submissions": 5,
  "live_best_kaggle_score_before": 33.6252,
  "live_best_kaggle_ref_before": 59526548,
  "submitted": false,
  "status": "skipped_quota",
  "error": "5/5 submissions already used today (UTC)"
}
```

What this establishes, and what it does not:

1. **The upload path works.** It reached Kaggle, read the account's live submission
   history (best `33.6252`, ref `59526548`), and selected the verified archive with the
   right bytes (`sha dec6310e…`, `151,417,397` B, local worst-salt GM `33.625019`).
2. **Nothing could be submitted.** Kaggle allows 5 submissions per account per UTC day
   and all 5 were used (refs `59526421`, `59526230`, `59525614`, `59525514`, and one
   more, all logged by the account's own probe and this pipeline). The quota is
   per-account, so no branch, workflow or archive can bypass it; it resets at
   `00:00 UTC` (2026-12-09T00:00Z).
3. **No new score of any kind was produced.** The best Kaggle-confirmed score remains
   `33.62520` (refs `59500120` / `59501251` / `59502377`, all `COMPLETE`). The
   `35.60678` target is not achieved and is not close.

## Why every "always submit" dispatch looked broken

`vqcc.arena_submit` returns exit code `1` for `skipped_quota`, so the workflow step went
red with `Process completed with exit code 1`. Combined with the fact that Actions step
logs and artifacts sit in Azure blob storage that is not reachable from the analysis
environment, the failure looked like a pipeline defect rather than an exhausted quota.

Two fixes landed with this document:

* the submit step now tees the uploader's output, annotates the tail, appends it to the
  job summary, and — on failure — writes `analysis/SUBMIT_FAILURE.md` back to the branch
  (`ci(submit): persist the upload rejection reason on the branch`);
* `arena_submit` gained `--quota-skip-exit-code` and the pipeline passes `0`, so a spent
  quota reports "nothing to upload today" instead of a red build, while a rejected or
  erroring upload still fails (`fix(submit): a spent daily quota is not a build failure`).

## What is queued for the next UTC day

The verified, reusable archive is release `candidate-dec6310efcbc` /
`arena-dec6310efcbc` (`33.625019` local, `4/4` salts). After the quota resets, a single
`arena_submit_pipeline` dispatch with `build_mode=reuse` will upload it and poll to
`COMPLETE`. Expected outcome, stated in advance: a `33.6`-class score, i.e. parity with
the public frontier — **not** a record. `analysis/COMPACT_INVSQRT_VERDICT_2026-12-08.md`
records why the only unmeasured structural lever is now measured and closed.
