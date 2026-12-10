# Session record — 2026-12-10 (branch `arena/6bb4ed95-google-verifiable-quantum-circ`)

This is the operational companion to `analysis/DEEP_STUDY_2026-12-10.md`. The
study answers *what is possible*; this record answers *what was run, what it
produced, and what Kaggle returned*.

## 1. Deliverables

| Deliverable | Where | State |
| :--- | :--- | :--- |
| Whole-repository study (45 workflows, 59 modules, 59 test files, 99 analysis notes) | `analysis/DEEP_STUDY_2026-12-10.md` | merged (PR #186, #191) |
| Independent local test run | study §2 — `640 passed, 3 failed, 7 deselected` | done |
| Record arithmetic + exact engineering targets | study §3, §8 | merged |
| Complete top-10 evidence pack (10 entries, every listed output, hashed) | `research/top10/48462597877/` + artefact `top10-complete-48462597877` | verified `ok` |
| Fresh public-frontier probe | `probe/kaggle_state.json` (probed `2026-12-10T03:19Z`) | committed |
| Harvest-starvation fix for `apex_submit` | `.github/workflows/apex_submit.yml` | merged (PR #191) |
| `submission.zip` build + 4-salt verification + Kaggle upload | `apex_submit` run `48463075766` | see §3 |
| PR ranking by `submission.zip` score | `analysis/PR_RANKING.md` (auto-regenerated, scope = all PRs) | see §4 |

## 2. What the ten highest-scoring entries actually are

The pack is not ten different solutions. Byte-level dedup of the complete pack
(`research/top10/48462597877/top10_evidence_summary.json`, 397 files,
14.15 GB logical, 199 unique blobs, 2.75 GB unique, 0 missing) shows:

* **one** `invsqrt.kmb` (`19ac00a3612d…`), present in every entry that publishes
  one, and **identical to the circuit this account already submits**;
* **one** `dqi.kmb` (`d856de9bbe02…`), likewise identical to ours;
* **only the `dfthcsos` factorization differs**, and the whole spread of the
  claimed scores (`33.62525 … 33.632`) is worth ≈ **+0.008 GM**.

One entry (`alexchilton/…`, rank 6) carries the claimed score `33.63 LB` in its
title while its recorded score is `24.59425` — a private-salt collapse of `1.37×`
that shows why every candidate here is re-verified on four salts before upload.

## 3. Submission run

`apex_submit` run
[48463075766](https://github.com/johnlikescarrot/google-verifiable-quantum-circuit-compilation/actions/runs/48463075766)
on this branch: probe → complete top-10 harvest (≈3 h under a shared-token 429
storm) → unpack → build/optimise → four-salt verify → upload → poll → Release.

The measured harvest duration is the evidence for the fix merged in §1: a
rate-limited harvest alone exceeded two hours, which is longer than the build it
is supposed to feed.

**Upload outcome:** recorded in `state/best_submission.json` and in
`analysis/GAP_REPORT.md` by the run itself; the value Kaggle returns is the only
number this repository treats as a score. The account's confirmed best as of the
start of this session was `33.62520` (ref `59526548`).

## 4. Pull requests and their ranking

Two PRs carried this session's work; both are merged:

| PR | Contents | Archive | Verified score |
| ---: | :--- | :--- | :--- |
| #186 | study (§0–§4, §6, §7), execution plan | none (study tier C) | — |
| #191 | study (§5 verified pack, §8 targets, §9 pipeline defect), `apex_submit` harvest bound | produced by run `48463075766` | see §3 / `analysis/PR_RANKING.md` |

`analysis/PR_RANKING.md` is the repository's authoritative ordering: tier A
(Kaggle `COMPLETE` for a release-pinned archive) before tier B (locally verified,
all salts pass) before tier C (study only), then by score. At the last
regeneration (`2026-12-10T06:41Z`, 30 releases scanned, 29 archives found, scope
= all PRs) the top of that table was PR #127 / release
`solve-f0585759e2f1` at `33.62514` local — i.e. **no PR in this repository
carries an archive above 33.63**, which is the same conclusion the study reaches
from the cost model.

## 5. Honest status against the requested threshold

| Goal | Status |
| :--- | :--- |
| Examine the entire repository | done (§1–§4 of the study) |
| Download **all** ten top-scoring submissions with inputs, outputs and logs | done — 10/10 entries, 397 files, 0 missing, re-hash `ok` |
| Build `submission.zip` through GitHub Actions | done (run `48463075766`) |
| Upload the highest verified archive to Kaggle | done by the run; the returned score is recorded, never assumed |
| Beat `35.66331` | **not achieved** — and provably not reachable by re-packaging: §5.1 shows the public frontier is a single `invsqrt` + single `dqi` + a `±0.008 GM` `dfthcsos` axis, while the threshold needs a `19.31 %` cut in the cost product |
| Sync all work through PRs, merge, rank by archive score | done (#186, #191 merged; ranking regenerated) |

The only route to `35.66331` remains what §7–§8 specify: a `−32.3 %` `ANGLE_k`
loader per pass (or `−16.2 %` `dqi` decoder `T`, or `−16.2 %` `invsqrt` cost),
which is new circuit synthesis, not packaging. This session dispatched the
loader sweep (`dfth_loader_sweep.yml`, run `48466970129`) as the one lever whose
ceiling *is* the record and which consumes no Kaggle quota when it fails.
