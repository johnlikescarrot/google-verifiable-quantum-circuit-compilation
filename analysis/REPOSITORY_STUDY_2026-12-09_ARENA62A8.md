# Entire-repository study — 2026-12-09

Branch: `arena/62a8b7bc-google-verifiable-quantum-circ`
Base: `8497d383296e2bb1d4abc784e33bb80b58bf3b19`
Competition: `google-verifiable-quantum-circuit-compilation` (`competitionId=161954`)
Requested record: **`public_score > 35.60678`**

## 1. Executive conclusion

The repository is a substantial, tested research pipeline, not a single solver. It can
download the public competition corpus, build and verify candidate portfolios, select the
best byte-pinned archive, submit it to Kaggle, poll the result, and publish evidence.

The evidence in the checkout does **not** support a score above `35.60678`:

| Evidence class | Best value | Archive / reference | Meaning |
| :--- | ---: | :--- | :--- |
| Kaggle `COMPLETE` public score | **33.6252** | refs `59500120`, `59501251`, `59502377`, `59525614`, `59526421`, `59526548` | Real leaderboard result for this account |
| Best local two-salt screening GM found | **33.62514367311312** | `solve-f0585759e2f1` | Higher local screen, but only 2/4 salts; not submittable |
| Best fully verified four-salt archive | **33.62501924877879** | `record-dec6310efcbc` | All four salts pass; same portfolio already scored 33.62520 on Kaggle |
| Requested target | **35.60678** | public #1 observed 2026-12-08 | Not achieved |

The gap is `1.058931x` in GM, or `1.187418x` in the product of the three task costs.
That is a **15.784% cost-product reduction**: 15.784% on one task, or 5.57% on each.
No archive in the repository, public top-10 corpus, or prior Actions results verifies at
that level.

This study therefore does three honest things:

1. preserves and audits the complete public top-10 download rather than silently dropping
   large outputs;
2. attempts the remaining exact numerical search (`W` razor-edge refit) on the best
   verified archive through GitHub Actions and fails closed if verifier inputs are absent;
3. attempts unconditional submission of the highest fully verified archive and records
   Kaggle's real response.

A record is claimed only if the exact ZIP passes all four local salts, Kaggle returns
`COMPLETE`, and `public_score > 35.60678`.

## 2. Complete repository inventory and architecture

The audit inventoried every tracked area and parsed all historical transcripts:

| Area | Inventory | Role |
| :--- | ---: | :--- |
| `src/vqcc/` | 55 Python modules, ~1.29 MB | acquisition, analysis, optimization, verification, submission, evidence |
| `tests/` | 54 test files, ~0.59 MB | 573 mocked tests pass after integration with current main on Python 3.11 |
| `.github/workflows/` | 43 workflows | probe, harvest, research probes, build, verify, submit, ledger, sync |
| `analysis/` | 171 tracked files, ~1.57 MB | timestamped measurements, manifests, logs, reports |
| `conversations/` | 45 transcripts, 6,077 JSONL records, ~11.74 MB | historical agent memory; all records parsed with zero JSON errors |
| `state/`, `probe/`, `harvest/`, `artifacts/` | small JSON evidence | current claims, dated Kaggle observations, selection and finalization receipts |
| Releases | ZIP + verification summary + reports | byte-pinned candidate archives; large binaries intentionally not in Git |

Historical transcripts were treated as leads, not authority. Claims were cross-checked
against code, tests, manifests, verification summaries and dated Kaggle observations.

### Data flow

```text
Kaggle code list (sortBy=scoreDescending)
  -> kaggle_client.py
  -> notebook + metadata + log + every output file
  -> safe SHA-256 dedup / ZIP unpack
  -> top10_manifest.json
  -> analyze_entries.py / circuit_anatomy.py / harvest.py
  -> candidate component pools
  -> portfolio_search.py / optimizers/*
  -> official verifier_runner.py on four salts
  -> submission.zip + verification_summary.json
  -> select_submission.py / verified_archives.py
  -> arena_submit.py -> Kaggle -> COMPLETE public score
  -> state/best_submission.json + SCORE_LEDGER + Release + PR
```

### Module map

| Responsibility | Modules |
| :--- | :--- |
| Kaggle transport and download | `kaggle_client.py`, `probe_kaggle.py`, `auth_diag.py`, `comp_bundle.py` |
| Corpus analysis | `analyze_entries.py`, `circuit_anatomy.py`, `harvest.py`, `frontier_study.py` |
| Exact metric arithmetic | `score_model.py`, `dfth_cost.py`, `dfth_lambda.py`, `metric_sensitivity.py` |
| Circuit optimization | `optimizers/invsqrt_opt.py`, `optimizers/dqi_opt.py`, `optimizers/dfthcsos_opt.py` |
| Portfolio construction | `build_submission.py`, `portfolio_search.py`, `portfolio_rank.py`, `select_submission.py` |
| Official-verifier adapter | `verifier_runner.py`, `frontier_probe.py`, `compact_probe.py` |
| DF-THC research | `lambda_frontier.py`, `lambda_gauge.py`, `lambda_refit.py`, `lambda_lever.py`, `razor_refit.py`, `loader_frontier.py`, `loader_sweep.py`, `chemistry_challenger.py` |
| Upload and safety | `arena_submit.py`, `submission_guard.py`, `submit_archive.py`, `finalize_submission.py` |
| Evidence and sync | `ledger.py`, `evidence.py`, `verified_archives.py`, `reconcile_state.py`, `repo_sync.py`, `top10_evidence.py` |

## 3. Competition contract and grader-exact arithmetic

A submission contains `invsqrt.kmb` (or `.kmx`), `dqi.kmb` (or `.kmx`), and
`dfthcsos/` with contiguous `angle_k_*` circuits plus `submission.npz`.

```text
GM = (REF_invsqrt/C_invsqrt · REF_dqi/C_dqi · REF_dfthcsos/C_dfthcsos)^(1/3)

C_invsqrt  = Q · (T_ccx + (T_t + n_rot·(0.56·log2(1/eps)+5.3))/4)
C_dqi      = R(eps_+) · Q² · T
C_dfthcsos = lambda_eff · T_total · Q_total
lambda_eff = sqrt(E_gap · (2·Lambda − E_gap))
```

`score_model.py` reproduces the official verifier costs with relative errors
`2.31e-9`, `0`, and `1.26e-6` for the three tasks. Hard gates include restored
inputs/scratch/syndrome, phase accuracy, DQI failure bounds, DF-THC
`error_1,error_2 < 0.020`, `Lambda > 49`, `E_gap > 3.914898`, and per-ANGLE
`Q <= 128`.

Verification is salted and partly seeded by the submission hash. A local score is a
screening estimate; only Kaggle's completed score is a leaderboard result.

## 4. Measured frontier and per-task bottlenecks

The verified frontier portfolio has:

| Task | Cost | Ratio | Structure | Remaining lever |
| :--- | ---: | ---: | :--- | :--- |
| `invsqrt` | 60,127.786 | 34.5393 | `Q=36`, 1,433.25 CCX, 33 rotations | new lower-width/lower-Toffoli synthesis |
| `dqi` | 3.05026837208e11 | 80.1223 | `Q=900` = 840 syndrome + 60 ancilla, `T=316,115.87`, zero failed shots | re-schedule/re-synthesize decoder; `Q²` makes width valuable |
| `dfthcsos` | 2.44258787432e8 | 13.7379 | `T=12,870`, `Q=405`, `lambda_eff=46.8615` | new factorization or cheaper ANGLE loader at identical accuracy |

For the target, one task must become 15.784% cheaper, or all three 5.57% cheaper.
Small byte redraws, archive recompression, notebook score labels and portfolio
recombination do not change this arithmetic.

## 5. Public top-10 corpus: what it can and cannot provide

The latest checked-in harvest (`analysis/top10_manifest.json`, fetched
2026-12-08T18:05Z) downloaded **10 entries and 3,210,956,152 bytes** before this
session's refresh. After deduplication it contained:

* one frontier `invsqrt` artifact;
* one frontier `dqi` artifact family;
* three `dfthcsos` families, of which only one is on the 33.625 frontier.

The code-list API does not return an authoritative numeric leaderboard score for
most notebooks. `sortBy=scoreDescending` is used as requested, but scores extracted
from titles/logs are explicitly heuristic. The analysis report keeps that distinction.

The practical consequence is unchanged: the public corpus offers essentially one
frontier portfolio. Recombining ten copies of the same components cannot create the
missing 18.74% cost-product improvement.

### Completeness fix made in this PR

The old bundler excluded `submission.zip` whenever it had been unpacked, then also
deprioritized the large unpacked `dqi.kmb`. That could make the downloadable evidence
bundle incomplete even though the runner had downloaded everything.

The new bundler:

1. preserves compressed output archives first;
2. represents their unpacked members through the preserved ZIP instead of copying a
   second ~1 GB `dqi.kmb`;
3. deduplicates identical archives by SHA-256;
4. records every top-10 file as a direct file, deduplicated blob, or archive member;
5. fails the workflow if any top-10 file is unrepresented;
6. commits the manifest, report and coverage audit to the dispatched branch.

The candidate builder now materializes unique preserved archives on demand, so a
restored evidence bundle remains directly usable by `build_submission.py`.

The capped optimizer bundle keeps its artifact below GitHub's quota while preserving
all logical content. Current `main` also contains `archive_top10_complete.yml`, a
content-addressed counterpart that stages every distinct file once, verifies every
blob, uploads a 30-day complete evidence pack, and commits only text/media plus
restoration manifests. For the user's literal "all associated files" requirement,
that complete workflow is the authoritative harvest path; auxiliary dataset/kernel
sources are explicitly enabled in the execution plan.

### Current live-execution blocker: Kaggle rejects the repository token

The read-only probe at `2026-12-09T14:47:46Z` is degraded and carried every Kaggle
section forward from `14:43:46Z`. The independent credential diagnosis at
`14:43:26Z` found the `KAGGLE_API_TOKEN` secret present (37 characters, `KGAT`
prefix) but rejected by both transports:

| Transport | Calls | Result |
| :--- | :--- | :--- |
| Direct Bearer REST | competition data, kernels, metadata | HTTP `401 Unauthenticated` |
| Official Kaggle SDK 2.2.5 | `authenticate()` | `SystemExit: 1` |

This is not an archive or score failure. Until the repository owner refreshes the
Kaggle token, Actions cannot fetch the ten entries, competition verifier inputs, or
upload any archive. The sandbox has no local Kaggle token and the GitHub integration
token receives HTTP 403 from the Actions secrets API, so this session cannot repair
the secret itself. The workflows are dispatched to record the real failure rather
than claiming a download or submission that did not happen.

## 6. Research results, including superseded claims

Several early notes are historically useful but mathematically superseded. The table
below states the current evidence boundary.

| Lever | Measured result | Status |
| :--- | :--- | :--- |
| InvSqrt rotation minimax LP | gain about `4e-6` TEQ | saturated |
| InvSqrt rotation dropping | collapses safety margin / raises cost | closed |
| Fresh compact InvSqrt synthesis | best built design `Q=40`, static cost `1,366,800` vs frontier `60,128` (22.7x worse); smaller builds failed | closed for this family |
| DQI repetition factor | zero failed shots puts `R=1.191260` at the Clopper-Pearson floor | saturated |
| DQI gate cancellation | 107,890 lines cancelled, verifier `T` unchanged | closed |
| DQI ancilla layout | peak live ancilla 60; protected syndrome 840 | structural work required |
| DQI byte redraw | some public redraws have 1–2 failed shots; luck is not a cost lever | not a record path |
| DF-THC `H2_I` collapse | `Lambda` falls, but `E_gap` rises and `lambda_eff` gets worse | closed |
| DF-THC compact refits | `(9,105,45)`, `(8,118,45)`, `(9,104,42)`, `(8,118,40)` reach `error_1 ~0.094` vs `<0.020` | infeasible |
| DF-THC coarse `brot` | the old sweep deleted angle circuits and verified nothing; corrected synthesis is now wired. Model-only `brot=4` gives GM `34.8836`; official feasibility is unmeasured | open, not a verified gain |
| Public portfolio recombination | one component per task at the frontier | no-op |
| DF-THC `W` razor-edge refit | exact gate-screened direction search added; Actions measurement pending | **measured separately; see `RAZOR_REFIT.md`** |

### Important correction to older notes

`LAMBDA_FRONTIER_*.md` and `LAMBDA_GAUGE.md` contain an early estimated split
(`lambda_h1=211.459`, `lambda_h2=70.965`). The later verifier-exact measurement in
`LAMBDA_SENSITIVITY.json` gives:

```text
Lambda   = 282.4251188879868
lambda_h1 = 13.910962222513692
lambda_h2 = 268.5141566654731
lambda_eff = 46.86154756156029
```

The exact split supersedes the estimate. Older prose that treats `Lambda` as an
independent knob is also superseded: `E_gap` moves with the weights, and
`lambda_eff`, not `Lambda` alone, is score-bearing.

The checkout also contains inconsistent intermediate `h2_scan` rows whose "now" point
does not equal the verified incumbent. They must not be used as candidate evidence.
The new razor search evaluates candidates with the exact model and requires every gate;
only an official four-salt archive verification can promote a result to a submission.

Current `main` also corrects two loader-search defects: `J` (angle columns per ANGLE
circuit) is an independent layout knob rather than `ceil(75/brot)`, and the `brot`
sweep now regenerates angle circuits instead of deleting them and verifying nothing.
The calibrated model says `brot=4` alone would reach GM `34.8836`; combined with a
DQI width reduction to `Q=864` it would reach `35.8459`. Those are arithmetic
projections, not verified archives. The fixed-word loader sweep is the focused
Actions path for testing them once Kaggle authentication is restored.

## 7. Pipeline issues found and fixed in this PR

1. **Stale probe data looked current.** A degraded probe carried forward
   `my_submissions`, including an old `today_utc`/`today_count`. The probe now records
   `section_probed_at_utc`; the ledger exposes `evidence_freshness` and suppresses stale
   quota fields.
2. **Branch harvests did not commit their analysis.** `download_top10.yml` now commits
   the fresh manifest, report and bundle audit to the dispatched branch, not only `main`.
3. **The bounded bundle could omit large outputs.** Compressed archives are now
   preserved and coverage is audited/fail-closed.
4. **The active solver branch lacked later portfolio-search improvements.** DQI
   compaction/redraw, realtime logs, DF-THC verification caps and explicit progress
   reporting are ported from the measured `b7637629` work.
5. **The remaining exact `W` search was not on this branch.** `razor_refit.py`, its
   tests and the isolated Lambda-gauge workflow are included, with the best verified
   archive selected by default.

## 8. Submission and PR policy

PRs are ordered by the score of the archive they carry:

1. **PR 1 — score `n/a`:** repository study, evidence-completeness and freshness
   hardening, solver/research tooling. No score claim.
2. **PR 2 — score from Kaggle:** fresh top-10 harvest, exact `W` probe, highest verified
   archive submission receipt, refreshed ledger and Release evidence.

The uploader requires a Stage-B summary covering exactly `""`, `private-1`,
`private-2`, `private-3`, `all_salts_pass=true`, and a matching ZIP SHA-256. The
requested solve workflow now defaults to all four salts and always submits the
selected archive, including an archive already present in submission history; only
Kaggle's hard daily quota remains authoritative. Upload failures fail the job rather
than being converted into a successful no-op.

No local estimate, notebook title, release title or stale probe field is promoted to
a leaderboard score.

## 9. Validation and reproduction

The post-change mocked suite passes on the sandbox's Python 3.11 runtime:

```text
573 passed, 7 deselected
```

Competition-binary integration remains the responsibility of the Python 3.13
Actions workflows; the local suite does not claim to replace it.

```bash
# mocked suite (no competition binaries required)
PYTHONPATH=src python -m pytest -q -m "not integration" tests/

# exact target arithmetic
PYTHONPATH=src python -m vqcc.score_model --target 35.60678 --markdown

# fresh complete top-10 harvest + content-addressed evidence pack (GitHub Actions)
gh workflow run archive_top10_complete.yml --ref arena/62a8b7bc-google-verifiable-quantum-circ \
  -f limit=10 -f download_aux_sources=true -f retention_days=30

# four-salt solve that always submits the best verified archive (GitHub Actions)
gh workflow run arena_solve.yml --ref arena/62a8b7bc-google-verifiable-quantum-circ \
  -f kernels=10 -f salts=',private-1,private-2,private-3'

# exact W/H2_I gauge and razor-edge search on the higher local screening archive
gh workflow run lambda_gauge.yml --ref arena/62a8b7bc-google-verifiable-quantum-circ \
  -f release_tag=solve-f0585759e2f1 -f target_gm=35.60678

# always submit the best fully verified four-salt archive and poll Kaggle
gh workflow run submit_best_archive.yml --ref arena/62a8b7bc-google-verifiable-quantum-circ \
  -f source=release -f release_tag=record-dec6310efcbc -f submit=true
```

## 10. Evidence index

| Claim | Primary evidence |
| :--- | :--- |
| Account best and submission history | `probe/kaggle_state.json`, `state/best_submission.json`, `analysis/SCORE_LEDGER.*` |
| Best local screening archive (2/4 salts) | Release `solve-f0585759e2f1` and its `verification_summary.json` |
| Best fully verified archive (4/4 salts) | Release `record-dec6310efcbc` and its `verification_summary.json` |
| Exact score arithmetic | `src/vqcc/score_model.py`, `analysis/OPTIMIZATION_PLAN.md` |
| Public corpus contents | `analysis/top10_manifest.json`, `analysis/ANALYSIS_REPORT.md`, `analysis/top10_bundle_report.json` |
| Circuit bottlenecks | `analysis/PER_TASK_BREAKDOWN.md`, `analysis/CIRCUIT_ANATOMY.md`, `analysis/MECHANISM_AUDIT_2026-12-08.md` |
| Closed InvSqrt/DQI levers | `analysis/COMPACT_PROBE.*`, `analysis/PORTFOLIO_SEARCH_RESULT_2026-12-08.md` |
| DF-THC exact sensitivity | `analysis/LAMBDA_SENSITIVITY.json`, `analysis/LAMBDA_MEASURED_2026-12-08.md` |
| Superseded / negative Lambda routes | `analysis/RECORD_CEILING_PROOF_2026-12-08.md`, `analysis/LAMBDA_REFIT_2026-12-08.md` |
| Corrected loader layout / open `brot` path | `analysis/LOADER_FRONTIER.*`, `analysis/STUDY_AND_CEILING_2026-12-09.md`, `src/vqcc/loader_sweep.py` |
| This session's exact W search | blocked: `analysis/lambda_gauge.json` records missing official verifier sources; no razor report was produced |
| This session's Kaggle result | `analysis/SESSION_EXECUTION_2026-12-09_ARENA62A8.md`; submit run `48330710260` failed before a receipt existed |
