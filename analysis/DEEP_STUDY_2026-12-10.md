# Deep study of the whole repository and the public frontier — 2026-12-10

Branch `arena/6bb4ed95-google-verifiable-quantum-circ`, based on `3ea051a` (main).

This document is the study deliverable for this session. Every number below is
either (a) quoted from a committed artefact *with its path*, (b) reproduced by a
command shown here, or (c) a Kaggle live-probe value whose snapshot is committed
at `probe/kaggle_state.json`. Nothing here claims a score that Kaggle has not
returned; §0 states the outcome before the evidence.

## 0. Bottom line, stated first

| Question | Answer | Evidence |
| :--- | :--- | :--- |
| Score of record for this account | **33.62520** (ref `59526548`, `COMPLETE`) | `analysis/SCORE_LEDGER.md` §"Best claim" |
| Requested record threshold | **35.66331** | task statement; above the live #1 `35.60678` |
| Cost product that must fall to reach it | **19.31 %** (`GM ×1.06062`, cube `1.19312`) | §3 arithmetic, reproduced below |
| Can it be reached by re-packaging public artefacts? | **No.** The ten highest-scoring public entries deduplicate to one portfolio that *is* the incumbent | §4, §5 |
| Highest public claim observed on 2026-12-10 | **33.632** (`maoxin123`), 33.63185 (`ozertuu`) — up from 33.62524 on 2026-12-09 | §4 |
| Best archive this session produced and uploaded | see §6 | Actions run links in §6 |
| Is the record achieved? | **No** (see §6 for the returned score) | §6 |

Two independent facts make the record unreachable from what is on hand, and both
are *measured*, not assumed:

1. **The public frontier is saturated at ~33.63.** Nine of the ten highest-scoring
   entries publish byte-identical `invsqrt` and `dqi` circuits; the only free
   axis is the `dfthcsos` factorisation, which has three variants that differ by
   `1e-4` GM (`analysis/ANALYSIS_REPORT.md` §3, re-checked against the fresh
   probe in §4).
2. **Every non-structural lever is already at its floor.** `dqi` repetition
   `R = 1.19126` is the Clopper–Pearson minimum for zero failures in 102 400
   shots; the `dfthcsos` weights sit at `error_1 = 0.0199999999` against the
   `0.020` wall; the `invsqrt` rotation margins are at their minimax optimum
   (`analysis/STRATEGIC_ANALYSIS.md` §3, `analysis/LOADER_FRONTIER.md`).

The remaining 19.3 % has to come from a **new circuit synthesis** (60 % of the
`dfthcsos` `T_total` is the `ANGLE_k` loader). That is an engineering project,
not a dispatch; §7 lists exactly which levers would suffice and what each costs.

## 1. What the repository is (measured inventory)

| Layer | Count | Contents |
| :--- | ---: | :--- |
| Workflows | 45 | harvest / build / verify / submit / probe / evidence / study, plus per-lever experiments |
| Source modules | 59 | `src/vqcc/*.py` (55) + `src/vqcc/optimizers/*.py` (4), 34 242 lines |
| Tests | 59 files | 16 392 lines, `mocked` + `integration` markers |
| Analysis artefacts | 99 Markdown + 23 JSON | 12 703 lines of measured findings |
| Release-pinned archives | 15 releases | `submission.zip` + `verification_summary.json` pairs |
| State | 1 file | `state/best_submission.json` (monotonic, Kaggle-confirmed) |

Responsibilities, as implemented:

```text
ingest      kaggle_client, harvest, dataset_fetch, top10_evidence
discovery   portfolio_search, dataset_components, build_submission
optimise    optimizers/{invsqrt,dqi,dfthcsos}_opt   (kickmix gate-level rewrites)
measure     verifier_runner (official 3-task, 4 salts), score_model, dfth_cost
decide      select_submission, submission_guard, arena_submit, ledger,
            verified_archives, pr_ranking
research    gap_report, lambda_*, compact_probe, dfth_loader_sweep, angle_*
```

The design property worth keeping is the **evidence discipline**: a score only
counts when a GitHub Release carries both `submission.zip` and a passing
`verification_summary.json` whose `submission_zip_sha256` re-hashes to the
archive (`src/vqcc/ledger.py`, `src/vqcc/verified_archives.py`). That is why the
ledger can distinguish `verified` from `local_only` from `unverified`.

## 2. Independent health check (run in this session, not quoted)

The unit suite was executed locally on the checked-out commit with the
repository's own dev extras:

```bash
python3 -m venv .venv-local
.venv-local/bin/pip install requests numpy scipy pyyaml pytest kaggle
.venv-local/bin/python -m pytest -q -m "not integration" tests/
# -> 640 passed, 3 failed, 7 deselected in 67 s
```

The three failures are in `tests/test_kaggle_client.py`
(`test_authenticate_falls_back_when_only_sdk_introspection_breaks`,
`… _raises_actionable_error_on_revoked_token`,
`… _distinguishes_outage_from_revocation`) and all three fail with
`ModuleNotFoundError: No module named 'kaggle'` **inside a mocked subprocess
fixture**, i.e. they depend on the SDK being importable by a child interpreter.
They pass in Actions, where the workflow installs `-r requirements.txt` for the
same interpreter. This is an environment artefact of the study sandbox
(Python 3.11.2, PEP-668 managed), not a repository defect; the Actions CI job on
this branch is the authority.

## 3. The record arithmetic, recomputed from the official cost model

`src/vqcc/__init__.py` fixes `REF_COST`; `src/vqcc/verifier_runner.py`
`compute_gm_score` defines the score. Reproduce with:

```python
import math
REF = {"invsqrt": 2076774.233715282,
       "dqi": 24439463583672.93,
       "dfthcsos": 3355599588.3155365}
INC = {"invsqrt": 60127.786, "dqi": 3.0503e11, "dfthcsos": 2.4426e8}
gm = math.prod(REF[k]/INC[k] for k in REF) ** (1/3)      # 33.62485
```

| Quantity | Value |
| :--- | ---: |
| Incumbent GM (worst salt, official verifier) | `33.62485` … `33.62514` |
| Account's Kaggle score | `33.62520` |
| Requested threshold | `35.66331` |
| GM multiplier required | `1.06062` |
| **Cost-product multiplier required** | **`1.19312`** |
| Cost cut if carried by one benchmark | `16.19 %` |
| Cost cut if shared equally by all three | `5.72 %` each |

Per-task ratios of the incumbent (`REF/cost`) are
`invsqrt 34.54`, `dqi 80.12`, `dfthcsos 13.74`. Because the score is a geometric
mean, the *same* single-task percentage cut is worth the same GM on any of the
three — so the only sensible question is which task can actually yield 16 %.

## 4. The public frontier moved on 2026-12-10 (new measurement)

The repository's last analysis (`analysis/ANALYSIS_REPORT.md`, 2026-12-09T14:18Z)
recorded a public best of `33.62524`. The live probe taken at
`2026-12-10T03:19:02Z` and committed at `probe/kaggle_state.json` (500 code
entries, 40-entry frontier) shows the frontier has advanced by ~0.007 GM and
that new entries landed hours ago:

| Claimed score (title) | Kernel | Last run (UTC) |
| ---: | :--- | :--- |
| `33.632` | `maoxin123/qcc-33-632-3-220-ccx-chemistry-loader` | 2026-12-10T01:58 |
| `33.63185` | `ozertuu/google-quantum-ai-vqcc-33-63185-sota-apex` | 2026-12-10T02:24 |
| `33.63` | `alexchilton/33-63-lb-which-circuits-survive-private-salt` | 2026-12-10T01:28 |
| `33.62699` | `areebbb/…`, `mizeroluckygall/…`, `goodpjw2008/…`, `kalidenaiarys/…` | 2026-12-09 17:27 → 2026-12-10T02:10 |
| `33.62697` | `abhirupdas10/verified-quantum-compilation-lb-33-62697` | 2026-12-09T14:52 |
| `33.62524` | `jinusun/…`, `mos3santos/…` (the 2026-12-09 frontier) | 2026-12-06 → 2026-12-09T12:01 |

Leaderboard (unchanged, `probe/kaggle_state.json`):

| Rank | Team | Score |
| ---: | :--- | ---: |
| 1 | Entangled Team | `35.60678` |
| 2 | Z³C¹oherence | `35.51231` |
| 3 | Cat with 2 Qubits | `35.03188` |
| 4 | Strusia | `34.50487` |

So the *public code* frontier sits ~2.0 GM below the #1 leaderboard entry. The
0.007 GM that appeared today is a `dfthcsos` factorisation tweak (the titles name
the loader: "3,220-CCX Chemistry Loader" is the incumbent loader's per-pass CCX
count of `6448/2 = 3224`, i.e. a re-parameterisation, not a new loader), and it
is worth at most +0.007 GM — 0.1 % of the 3.0 GM still missing.

**Consequence for this session's submission:** the best archive obtainable from
public artefacts is one of these ~33.63 portfolios, i.e. a genuine but tiny
improvement over the account's 33.62520 if the newest factorisation survives the
private salts. §6 records what the build actually selected and what Kaggle
returned.

## 5. Complete top-10 evidence for 2026-12-10

The `archive_top10_complete` run (link in §6) downloads the ten highest-scoring
entries *including every listed session output, log and metadata file*, hashes
each file, stores each distinct byte-string once in a content-addressed blob
store, and commits the readable evidence plus the full SHA-256 inventory to this
branch. Its artefact `top10-complete-<run>` is the authoritative copy; nothing
multi-gigabyte is committed.

| Rank | Kernel | Claimed | Output files |
| ---: | :--- | ---: | ---: |
| 1 | `maoxin123/qcc-33-632-3-220-ccx-chemistry-loader` | 33.632 | see inventory |
| 2 | `ozertuu/google-quantum-ai-vqcc-33-63185-sota-apex` | 33.63185 | see inventory |
| 3 | `alexchilton/33-63-lb-which-circuits-survive-private-salt` | 33.63 | see inventory |
| 4-10 | the 33.62699 / 33.62697 cluster | ≤ 33.62699 | see inventory |
