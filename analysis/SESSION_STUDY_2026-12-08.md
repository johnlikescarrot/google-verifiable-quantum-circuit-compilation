# Full repository study — 2026-12-08 (branch arena/122eb94e)

Snapshot: **2026-12-08 UTC**, branch `arena/122eb94e-google-verifiable-quantum-circ`
branched from `97ebd29` (merge PR #52). This document records a line-by-line study
of the **entire** repository at
`https://github.com/johnlikescarrot/google-verifiable-quantum-circuit-compilation`
and the execution plan for the companion request:

1. download the 10 highest-scoring Kaggle code entries (notebooks, inputs/outputs, logs)
   from `competitionId=161954&sortBy=scoreDescending&excludeNonAccessedDatasources=true`,
2. analyse them, generate the highest-scoring `submission.zip` (target `> 35.60678`,
   record `35.49916`),
3. **always** submit that archive to Kaggle,
4. synchronise all work via PRs, merging in descending order of the contained
   `submission.zip` score.

## 1. Repository layout (complete)

```
.
├── .github/workflows/           # 14 workflows (see §3)
├── src/vqcc/                    # 20 modules + optimizers/ (see §4)
├── analysis/                    # 18 reports + top10_manifest.json + rounds/
├── conversations/               # 47 transcript.jsonl (prior agent sessions)
├── harvest/                     # harvest_report.json + selection.json
├── probe/kaggle_state.json      # last authenticated Kaggle probe (2026-12-07T19:06Z)
├── state/best_submission.json   # monotonic best archive + Kaggle history
├── tests/                       # 22 test files (mocked unit + integration)
├── pyproject.toml / requirements.txt / .gitignore / README.md
```

`README.md` describes a three-stage Actions pipeline (R1 download → R2 build/verify →
R3/R4 submit/sync) on `ubuntu-latest` + Python 3.13 (kickmix ABI). The live sync block
in `README.md` and `state/best_submission.json` agree:

| Metric | Value |
|---|---|
| Best verified Kaggle score | **33.6252** (ref `59500120`, COMPLETE, 2026-12-07T16:26Z) |
| Best local worst-salt GM | **33.62501925** (salts `""`, `private-1..3`, all PASS) |
| Best archive SHA-256 | `38c9c78a3a5d6707…` (release `arena-38c9c78a3a5d`) |
| Record to beat | **35.49916** (Entangled Team) — user target `> 35.60678` |
| Daily quota | 5/UTC day (4 used 2026-12-07 per probe) |

## 2. Competition mechanics (exact)

`Score = (REF_invsqrt/C_invsqrt · REF_dqi/C_dqi · REF_dfthcsos/C_dfthcsos)^(1/3)`,
`REF = {invsqrt: 2076774.2337, dqi: 24439463583672.93, dfthcsos: 3355599588.3155}`.

| Task | Cost | Baseline | Ratio | Binding gates |
|---|---|---|---|---|
| `invsqrt` | `Q·(T_CCX + (T_T + n_rot·(0.56·log2(1/ε)+5.3))/4)` | 60,127.79 (Q=36, 1433 CCX, 33 rot) | 34.54 | 22-qubit `x`, scratch→|0⟩, phase `2^-24/√x`, 3,133,452 inputs |
| `dqi` | `R(ε₊)·Q²·T`, `R=ln2/−ln(½+2√ε)` | 3.050e11 (Q=900, T=316,116, ε₊=8.66e-4, 0 fails) | 80.12 | syndrome `S0..S69` restored, `ε₊<1/16`, no `Z_POW`, 102,400 shots |
| `dfthcsos` | `λ_eff·T_total·Q_total` | 2.4426e8 (Q=405, T=12,870, λ_eff=46.86) | 13.74 | `error_1,2<0.020`, `Λ>49`, `E_gap>3.914898`, `max_k Q≤128` |

Verification is fuzz testing seeded by `SHA256(archive)+secret salt`: any byte change
re-draws all `HMR`/`R` outcomes. `vqcc.score_model` reproduces all three official costs
to ≤1.3e-6 relative (invsqrt 2.3e-9, dqi 0, dfthcsos 1.26e-6) and proves
`d(log GM)/d(log cost) = −1/3` per benchmark. Closing 33.625→35.49916 needs the cost
**product** down **17.66%** (5.28% per task, or 15.0% on one task). The user target
35.60678 needs **+18.6%** product gain.

## 3. Workflows (all 14)

| Workflow | Trigger | Purpose |
|---|---|---|
| `ci.yml` | push/PR (main) | mocked unit tests py3.13+3.14 + integration py3.13 |
| `download_top10.yml` | dispatch/schedule/push | R1: competition inputs + top-10 (pagination, SHA-256 dedup), `ANALYSIS_REPORT.md`, `<450MB` bundle, commit `analysis/` |
| `build_and_optimize.yml` | workflow_run(download)/dispatch | R2: optimizers + 4-salt verify + `submission.zip` + `verification_summary.json` + gap report |
| `submit_and_sync.yml` | workflow_run(build)/dispatch | R3/R4: monotonic guard, Kaggle submit/poll, Release `submission-<sha12>`, commit state+README |
| `arena_submit_pipeline.yml` | dispatch | **always-submit** single-point pipeline (reuse/optimize, no guard) — the user's "ALWAYS SUBMIT" path |
| `deep_frontier.yml` | dispatch | branch-safe top-10 + circuit anatomy, commits to dispatched branch |
| `harvest_top10.yml` | dispatch | harvest top-kernel outputs, consensus portfolio, JSON reports |
| `build_verify_submit.yml` | dispatch/schedule | harvest + pipeline build + certificate ranking + guarded submit |
| `chemistry_challenger.yml` | dispatch | selective chemistry-parts challenger (metadata + referenced parts only) |
| `probe_kaggle.yml` | dispatch | read-only leaderboard/submissions/code-frontier probe → `probe/kaggle_state.json` |
| `submit_verified_archive.yml` | dispatch | submit a named Release archive + poll |
| `fetch_run_log.yml`, `diag_tests.yml`, `run_probe_verifiers.yml` | dispatch/push | diagnostics |

Key detail: `download_top10.yml` and `deep_frontier.yml` both run
`python -m vqcc.kaggle_client --limit 10` (the requested top-10) and
`python -m vqcc.analyze_entries`. `arena_submit_pipeline.yml` with
`build_mode=optimize, submit=true` is the only workflow that both builds **and**
unconditionally uploads.

## 4. Source modules (`src/vqcc/`)

| Module | Role |
|---|---|
| `__init__.py` | `COMPETITION_SLUG/ID`, `REF_COST`, `TARGET_GM_SCORE=35.49916`, quotas |
| `kaggle_client.py` (54k) | Bearer client, `fetch_top_kernels` (scoreDescending, competition-source filter — the API rejects `excludeNonAccessedDatasources=true` with 400), `download_competition_files`, aux sources, bundle prep, budget guards |
| `analyze_entries.py` (21k) | notebook/log/output analyser → `ANALYSIS_REPORT.md` (claimed scores are heuristic, not LB-verified) |
| `verifier_runner.py` (28k) | official 3-task multi-salt adapter, strict margins (`error≤0.0199999`, `E_gap≥3.91489800001`, `Λ≥49.00001`), GM calculator |
| `build_submission.py` (35k) | candidate pool discovery, Stage A/B screening, joint worst-salt portfolio selection, `stage_submission_dir`/`pack_submission_zip`, monotonic gate |
| `submission_guard.py` (55k) | monotonic + quota guard, Kaggle submit/poll, state sync |
| `arena_submit.py` (10k) | **always-submit** uploader (bypasses guard, quota-aware, polls to COMPLETE) |
| `submit_archive.py` (7k) | explicit named-archive submitter |
| `select_submission.py` (5k) | pick highest verified archive among build + Releases |
| `portfolio_rank.py` (9k) | rank verification certificates |
| `harvest.py` (23k) | top-kernel asset harvest + consensus selection |
| `chemistry_challenger.py` (37k) | selective public-parts retrieval + verify |
| `score_model.py` (27k) | closed-form grader + lever inversion |
| `gap_report.py` (12k) | per-task shortfall vs target |
| `dfth_cost.py` (12k) / `dfth_lambda.py` (17k) | verifier-exact dfthcsos cost/lambda algebra |
| `circuit_anatomy.py` (23k) | read-only circuit census (see bug §6) |
| `probe_kaggle.py` (5k) | read-only Kaggle probe |
| `repo_sync.py` (22k) | size-safe (<95MB) + secret-safe git sync, Releases |
| `optimizers/` | `invsqrt_opt` (LP minimax rotation retune + drop search + compaction), `dqi_opt` (cancellation + ancilla scheduling, peak=60), `dfthcsos_opt` (gauge/OWL-QN/refit + ANF loader + refactorization grid) |

## 5. What the top-10 actually contains (measured)

`analysis/top10_manifest.json` (2026-12-07T17:41Z, 3.47 GB downloaded):

| Rank | Ref | Claimed | Status |
|---|---|---|---|
| 1 | `kozykappa/vqcc-33-62521-sota-apex-tightness-audit` | 33.62521 | ok |
| 2 | `dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction` | 21.37712 | ok |
| 3 | `areebbb/qai-trim-the-loader-tune-the-circuit-33-62521` | 33.62521 | ok |
| 4 | `alexchilton/33-63-lb-which-circuits-survive-private-salt` | 33.62347 | ok |
| 5 | `ozertuu/google-quantum-ai-vqcc-33-62521-sota-apex` | 33.62521 | ok |
| 6 | `mzishran/google-quantum-ai-short-loader-and-exact-refit` | 33.625024 | ok |
| 7 | `mizeroluckygall/quantum-circuits-33-62521-one-norm-kink-loader` | 33.625024 | ok |
| 8 | `ghazarosbarseghyan91/vqcc-eda-errors-ablation-explainability-etc` | 33.29009 | ok |
| 9 | `lestep/vqcc-hybrid-v36` | 33.29 | ok |
| 10 | `goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62521` | 33.625024 | ok |

Deduplication: **1** unique `invsqrt.kmb` (`19ac00a3…`), **1** unique `dqi.kmb`
(`0af13d33…`), **2** `dfthcsos` families (`738527f3…`, `2324e5f4…`). Recombination
search space is `1×1×2`; its best element **is** the current archive (33.62521 public).
`analysis/CAN_RECOMBINATION_BREAK_THE_RECORD.md` proves repackaging cannot reach
35.49916: every cheap lever is saturated (dqi `R` at floor 1.19126, invsqrt margin at
equioscillation optimum, dfthcsos errors at 0.0199999999 vs 0.020 wall). The record
needs **two structural** moves (e.g. dqi `Q 900→864` **and** dfthcsos loader −8%).

## 6. Bug found during study (fixed in this PR)

`analysis/CIRCUIT_ANATOMY.md` currently contains a traceback:
`KeyError: 'num_bits'` in `circuit_anatomy.render_markdown`. Root cause:
`render_markdown` assumes every `kmb` dict has the v2-header keys
(`num_bits`, `num_ops`, `two_operand_ops`, `opcode_histogram`), but
`_kmb_via_kickmix` (the fallback for small legacy `.kmb` files) returns
`{file_bytes, num_qubits, via, operation_statistics}`. The fix renders both shapes
(v2 header vs kickmix fallback) and never raises on a missing key.

## 7. Execution plan for this session (2026-12-08)

1. **PR #1 (this PR):** this study + anatomy fix + refreshed probe inputs.
2. **Actions — download:** dispatch `download_top10.yml` (limit 10, aux true) and
   `deep_frontier.yml` (limit 10) on this branch → fresh `top10_manifest.json`,
   `ANALYSIS_REPORT.md`, `CIRCUIT_ANATOMY.md` (notebooks, outputs, logs).
3. **Actions — build:** dispatch `build_and_optimize.yml` (optimizers on, 270 min,
   salts `,private-1,private-2,private-3`) and/or `arena_submit_pipeline.yml`
   (`build_mode=optimize, submit=true`) → `submission.zip` + multi-salt verification.
4. **Actions — submit:** the arena pipeline **always** uploads the best verified
   archive and polls to COMPLETE; record the real public score in
   `state/best_submission.json` + README sync block.
5. **PRs:** every work unit lands as a PR; merge in descending order of the
   verified worst-salt GM of the contained `submission.zip`.

Honest expectation (from §5): the public frontier caps at 33.62521. The Actions
build will attempt the structural optimizers (dqi scheduling, dfthcsos loader,
invsqrt rotation trade) and submit whatever verifies best — the pipeline must not
claim `> 35.49916` (let alone `> 35.60678`) until Kaggle returns
`public_score` above the target for the exact archive.
