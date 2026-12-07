# Session outcome — what was done, what the score is, and what remains

UTC 2026-12-07, branch `arena/a2f37224-google-verifiable-quantum-circ`.
Everything below is reproducible from this repository; no claim exceeds its evidence.

## 1. Submitted archive (Kaggle-verified)

| Field | Value |
| :--- | :--- |
| Archive | `submission.zip`, release `arena-38c9c78a3a5d` / `candidate-38c9c78a3a5d` |
| SHA-256 | `38c9c78a3a5d6707a50e8d3033d0c948b703c23ba1482b0a5c4e9b4cd06cee56` |
| Local verification | worst-salt GM `33.62501925` across `""`, `private-1..3` (all PASS) |
| Kaggle submission | ref `59500120`, status `COMPLETE`, **public score `33.6252`** |
| Submitted at | 2026-12-07T16:26:01Z, `arena_submit_pipeline` run `47859461786` |
| Requested record | `35.49916` — **not achieved** |

The upload is real and recorded in `state/best_submission.json` and the README sync
block. Two earlier attempts failed *before* uploading (the 150-min build was cancelled;
then `reuse` mode died fetching competition binaries), which is why
`arena_submit_pipeline.yml` now has a `build_mode=reuse` fast path that selects the
highest verified release and uploads it in under an hour.

## 2. Analysis delivered (merged PRs)

| PR | Content |
| :--- | :--- |
| #6 | `vqcc.score_model`: exact closed-form grader, reproduces all three official costs (2.3e-9 / 0 / 1.3e-6 rel. error) and inverts the geometric mean into a lever budget |
| #6 | `vqcc.gap_report` + workflow wiring: per-task shortfall, job summary, release notes, `target_gm` input |
| #6 | `invsqrt_opt.search_drop_sets`: rotation-drop search over a strict superset of the old prefix order |
| #27 | the above rebased onto `main` with the fast-submit workflow |
| #28 | reuse-mode fix (no competition binary fetch) — the fix that made the upload possible |
| #39 | Kaggle-confirmed submission recorded (ref `59500120`) |
| #40 | DQI draw-sensitivity: one failed shot already costs `-0.15%` GM (`33.625 -> 33.574`) |

## 3. Why the record is not reachable by repackaging

The ten highest-scoring public entries dedupe to **one** `invsqrt`, **one** `dqi` and
**two** `dfthcsos` artefacts — the public frontier *is* our archive. Reaching
`35.49916` needs a `1.1767x` shrink of the cost product (`5.28%` per benchmark), and
every cheap lever is provably closed:

- **dqi `R`**: already at the zero-failure Clopper-Pearson floor `1.19126`; one failure
  is strictly worse, so there is no headroom.
- **invsqrt rotations**: 33 rotations cost 235.8 of 1670.2 Toffoli-equivalents (14.1%);
  the LP margin is at its equioscillation optimum, and even the new superset drop search
  finds only ~1-2 rotations.
- **dfthcsos weights**: `error_1 = error_2 = 0.0199999999` against a `0.020` wall with
  `E_gap`/`Lambda` at their floors.

What remains is circuit synthesis: dqi `Q 900 -> 864` (`+2.79%` alone), a `-5.28%`
dfthcsos loader at identical angle words (`+1.8%`), or an `invsqrt` `-15%` cut (which
still lands at `35.4968`, short of the record). Two of those are required together.

## 4. Next actions (in order)

1. `build_and_optimize.yml` run `47869176675` is executing the structural optimizers
   (dfthcsos J/brot sweeps, dqi ancilla scheduling, invsqrt loader). Its release, if its
   worst-salt GM exceeds `33.62502`, is the next submit candidate; otherwise the existing
   archive stands.
2. Only upload a new archive when its local worst-salt GM is strictly higher **and** the
   DQI draw shows 0 failed shots on all salts.
3. Any archive claiming the record must be verified, submitted, and polled to
   `COMPLETE` with `public_score > 35.49916` before the claim is written down.
