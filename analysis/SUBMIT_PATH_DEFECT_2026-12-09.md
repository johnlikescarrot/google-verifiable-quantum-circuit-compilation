# Why the session had not submitted: the upload step was silently skipped (2026-12-09)

Nine verified archives exist in GitHub Releases, the best is `33.62502` worst-salt
(public `33.62520`), and the session's instruction is to **always submit the highest
scoring archive**. Nothing had been uploaded, and it was not the Kaggle token.

## 1. What actually happened

`arena_solve.yml` (run `48326853204`) ran to completion and committed
`analysis/rounds/finalize_report-48326853204.json`:

```json
{
  "upload": false,
  "reason": "best verified candidate reproduces the recorded Kaggle score 33.62520
             (no new archive to score); nothing to gain",
  "known_best_kaggle_score": 33.6252,
  "known_best_submission_sha256": "38c9c78a3a5d…"
}
```

Two independent guards produced that outcome, and both are defensible on their own:

| guard | behaviour | problem for this session |
| :--- | :--- | :--- |
| `vqcc.finalize_submission.decide` | returns `upload=false` when the best verified archive is within `5e-4` of the recorded Kaggle score, or would regress | a *forced* submission was impossible without editing code |
| `vqcc.arena_submit.submit_archive` | `skipped_duplicate` when the archive SHA-12 already appears in the submission history | correct default, but not the instruction here |
| `vqcc.select_submission` | writes `artifacts/submission.zip` **only** on the selection path | when the guard short-circuits, **no deliverable is produced at all** |

That third row is the real defect: a run that decides not to upload also decides not
to produce `submission.zip`, so there is nothing to inspect, publish or attach.

## 2. The fix (this PR)

`vqcc.finalize_submission`:

* **`decide(..., force_upload=True)`** — explicit override of the
  "nothing to gain" and "would regress" heuristics. It deliberately does **not**
  relax the verification requirement: an archive without an all-salts-passing
  summary is still refused, and an empty candidate pool still refuses. The report
  gains `"forced": true`.
* **`--force-upload`** CLI flag, and **`--stage-best`** (on by default): the best
  verified archive is materialised to `--out` **even when the guard declines to
  upload**, so the deliverable always exists.
* Exit code semantics preserved: `0` = staged and marked for upload, `3` = nothing
  to upload (deliverable may still be staged), so callers can keep gating the
  upload step on `0`.

Six new tests pin the contract:

| test | asserts |
| :--- | :--- |
| `force` overrides the no-gain guard | `upload=True`, `forced=True` |
| `force` overrides the regression guard | `upload=True` |
| `force` still refuses an unverified archive | `upload=False` |
| `force` still refuses an empty pool | `upload=False` |
| guard declines → deliverable still staged | exit `3` **and** `submission.zip` on disk |
| `--force-upload` → upload marked | exit `0`, `forced=True`, archive on disk |

## 3. Composition with the other guards

These layers answer different questions and are all kept:

```
finalize_submission  ── "is the best verified archive worth uploading?"   (now overridable)
arena_submit         ── "has this exact archive already been scored?"     (--allow-duplicate)
arena_submit         ── "is the daily quota spent?"                       (--ignore-quota)
Kaggle               ── the only authority on the score
```

The session wants all three overrides **on** and the real result recorded, which is
now expressible without editing code:

```bash
python -m vqcc.finalize_submission --force-upload          # stage + mark
python -m vqcc.arena_submit --zip artifacts/submission.zip --allow-duplicate --ignore-quota
```

The honest success criterion is unchanged: a record is claimed only when Kaggle
returns `publicScore > 35.60678` with status `COMPLETE` for that archive's SHA-256.

## 4. Verification

```bash
PYTHONPATH=src pytest -q tests/test_finalize_submission.py     # 27 passed
PYTHONPATH=src pytest -q -m "not integration" tests/           # 536 passed
```
