# Full-repository study — 2026-12-09

Scope: every tracked file in `johnlikescarrot/google-verifiable-quantum-circuit-compilation`
at `main` = `8497d38` (base of branch `arena/e7d25ade-google-verifiable-quantum-circ`).
Every number below is either (a) quoted from a committed artefact, (b) recomputed in this
session from `src/vqcc/score_model.py`, or (c) fetched from the GitHub API. Nothing is a
leaderboard claim unless it carries a Kaggle `ref` + `COMPLETE` status.

---

## 0. Executive summary

| Question | Answer (measured) |
| :--- | :--- |
| What is this repository? | A ~20k-line Python research/competition pipeline (38 modules, 31 workflows, 458 tests, 54 analysis documents) for Kaggle competition `google-verifiable-quantum-circuit-compilation` (`competitionId=161954`). |
| Best Kaggle-confirmed score of this account | **`33.62520`** — refs `59500120`, `59501251`, `59502377`, `59525514`, `59525614`, `59526230`, `59526421`, `59526548`, all `COMPLETE` (probe 2026-12-08/09). |
| Best *locally* verified archive | `38c9c78a3a5d…` / `dec6310efcbc…`, worst-salt GM `33.62501925`, 4/4 salts PASS. |
| Public leaderboard high (probe 2026-12-09T14:17Z) | **`35.60678`** (Entangled Team, 2026-12-08T01:49:55Z); #2 `35.51231` (Z³C¹oherence). The board is otherwise unchanged since 2026-12-08. |
| Target requested | `> 35.60678` — requires the product of the three task costs to fall by `×0.84215` (`−15.785%` on one benchmark, or `−5.57%` on each). |
| Can the public top-10 reach it? | **No.** The ten highest-scoring public code entries deduplicate to **1** `invsqrt` artefact, **1** `dqi` artefact and **1–3** `dfthcsos` families — the same portfolio already submitted at `33.62520`. Their best claimed score is `33.62524`. |
| Is the record reachable by refit? | **No** — proven in `analysis/RECORD_CEILING_PROOF_2026-12-08.md` (three independent routes: `H2_I` endpoints, weight perturbation vs gate headroom, re-solve vs one-norm/mass). |
| What *would* reach it | New circuit synthesis on at least one benchmark: `invsqrt` `Q 36→≤30` (or `C 1670→≤1407`), `dqi` `Q 900→≤826` / `T 316116→≤266217`, or `dfthcsos` `T·Q 5.21e6→4.39e6` / `Λ 282→201` at the same errors. |
| What this session ships | (1) this study; (2) a stage workflow that re-verifies the best Release archive with the official verifiers at full shot counts and force-submits it (always-submit policy, quota-aware); (3) a top-10 **deep-download** harness + analysis → `submission.zip` pipeline; (4) a corpus re-audit; (5) PR-per-stage, merged and ordered by measured score. |

---

## 1. Repository inventory (measured)

```
repo                    18 MB working tree, 7.3 MB git objects, PUBLIC, default branch `main`
src/vqcc                38 modules, 20,055 lines
src/vqcc/optimizers     4 modules, 6,562 lines (invsqrt 2,164 / dqi 1,054 / dfthcsos 3,296 / __init__ 572)
.github/workflows       31 workflows, 6,988 lines
tests                   44 files, 458 test functions (450 non-integration, 8 integration-gated)
analysis                54 markdown notes + 20 JSON/report artefacts + 106 log files
conversations           47 prior session transcripts (transcript.jsonl each)
harvest / probe / state harvest_report.json, kaggle_state.json, best_submission.json
```

### 1.1 Module map (by responsibility)

| Layer | Modules | What they actually do |
| :--- | :--- | :--- |
| Kaggle I/O | `kaggle_client` (1,435 L), `probe_kaggle` (409 L) | Bearer-token REST client; `kernels.KernelsApiService` pagination, per-kernel session-output listing, `competitions.CompetitionApiService/DownloadDataFile`, SHA-256 dedup, `<450 MB` evidence bundle; read-only leaderboard/own-submission/code-frontier probe. |
| Harvest | `harvest` (634 L), `analyze_entries` (485 L), `circuit_anatomy` (586 L) | Rank public kernels, pull only the interesting blobs, dedup to a consensus portfolio, stream `.kmb` v2 headers/opcode histograms, render `ANALYSIS_REPORT.md` / `CIRCUIT_ANATOMY.md`. |
| Build | `build_submission` (844 L), `optimizers/*` | Stage-A pre-screen (default salt, bounded shots) → optimizers → Stage-B multi-salt verify → pack `submission.zip`; hard `incumbent_gm` floor. |
| Score model | `score_model` (679 L), `gap_report` (289 L), `metric_sensitivity` (517 L) | Bit-exact re-implementation of the official cost formulas (`2.3e-9` / `0.0` / `1.3e-6` relative), GM inversion, per-lever feasibility. |
| Chemistry | `dfth_cost`, `dfth_lambda`, `lambda_frontier` (782 L), `lambda_refit` (495 L), `lambda_gauge` (492 L), `lambda_lever` (295 L), `chemistry_challenger` (980 L) | Re-derive `SpinFreeData_V1` `(R,B,C,brot)`, exact `lambda_h1/h2` split, `H2_I` families, `W` refits, error/gap probing. |
| Portfolio | `portfolio_search` (833 L), `portfolio_rank` (257 L), `select_submission` (157 L), `release_picker` (224 L), `finalize_submission` (583 L) | Cross-product candidate space, official-basis ranking, "highest verified Release" selection with SHA-256 pinning. |
| Submit | `arena_submit` (493 L), `submission_guard` (1,465 L), `submit_archive` (221 L) | Quota-aware always-submit uploader with duplicate protection, 429 backoff, poll-to-terminal; conservative monotonic guard variant. |
| Truth | `ledger` (510 L), `verified_archives` (260 L), `evidence` (675 L), `reconcile_state` (238 L) | Reconciles `verified` / `unverified` / `local_only` claims, audits Release assets against SHA-256. |
| Ops | `repo_sync` (676 L) | Secret-pattern + 95 MiB size gate before any commit. |

### 1.2 Workflow map (31 files)

Grouped by intent — the repository grew many overlapping pipelines across sessions:

| Intent | Workflows |
| :--- | :--- |
| Harvest / study | `download_top10`, `harvest_top10`, `deep_frontier`, `frontier_study`, `frontier_scout`, `deep_frontier`, `top10_ingest` |
| Build / verify | `build_and_optimize`, `build_verify_submit`, `compact_probe`, `chemistry_challenger`, `dfth_feasibility`, `lambda_frontier_search`, `lambda_gauge`, `local_frontier_probe`, `metric_sensitivity`, `kickmix_lab`, `run_probe_verifiers` |
| Submit | `arena_submit_pipeline`, `apex_submit`, `record_attempt`, `submit_and_sync`, `submit_best_archive`, `submit_verified_archive`, `arena_solve` |
| Truth / evidence | `truth_refresh`, `evidence_ledger`, `harvest_record_evidence`, `probe_kaggle`, `arena_probe_env`, `fetch_run_log` |
| CI | `ci` (3.13 + 3.14 unit, 3.13 integration), `diag_tests` |

Observed consequence (GitHub API, this session): several `download_top10` / `deep_frontier`
runs queue behind a **shared** `KAGGLE_API_TOKEN` and a repo-wide concurrency group, and the
`arena-submit-pipeline` group was historically shared across all `arena/*` branches. Both are
documented and partially fixed in-repo (branch-scoped groups).

---

## 2. The competition, exactly

Source of truth: `analysis/METRIC_INTERNALS_2026-12-07.md` (hosts' metric notebook + official
verifier sources) and `src/vqcc/score_model.py` (reproduced costs).

```
GM = ( REF_invsqrt / C_invsqrt · REF_dqi / C_dqi · REF_dfthcsos / C_dfthcsos ) ^ (1/3)
```

| Benchmark | Cost `C` | Reference `REF_COST` | Acceptance gates |
| :--- | :--- | ---: | :--- |
| `invsqrt` | `Q · (T_CCX + (T_T + n_rot·(0.56·log2(1/ε)+5.3))/4)` | `2,076,774.2337` | `x` 22 qubits, scratch clean, phase `≤ 2^-24/√x`, `ε>0` |
| `dqi` | `R(ε₊) · Q² · T` | `24,439,463,583,672.93` | `Z_POW` forbidden, syndrome restored, `ε₊ < 1/16` (δ=2^-128), `R` floor `1.191260` at zero failures |
| `dfthcsos` | `λ_eff · T_total · Q_total` | `3,355,599,588.3155` | `error_1, error_2 < 0.020`, `Λ > 49.0`, `E_gap > 3.914898`, `Q ≤ 128` per sub-circuit |

Each benchmark contributes exactly `−1/3` of `d log GM / d log C`. A relative cut `f` on one
task multiplies GM by `f^(-1/3)`; a cut of `−15.785%` on any single task, or `−5.57%` on all
three, reaches `35.60678` from `33.62502` (recomputed this session).

Salt semantics (`METRIC_INTERNALS §2`): the draw is seeded from `--salt` **and the SHA-256 of
the submitted bytes**. Semantically identical circuits with different bytes face a different
draw; DQI `R` is a one-sided Clopper–Pearson bound, so one failed shot in 102,400 costs
≈ `0.05` GM. This is why every upload must be byte-pinned and why re-drawing a frontier
artefact is not a score.

---

## 3. The verified frontier (what actually exists)

`state/best_submission.json` + `analysis/SCORE_LEDGER.md` + `analysis/rounds/*.json`:

| Task | Cost | Ratio `REF/C` | Q | Toffoli | Notes |
| :--- | ---: | ---: | ---: | ---: | :--- |
| `invsqrt` | `60,127.786` | `34.5393` | `36` | `1,433.25` + 33 rotations (`1,670.22` TEQ) | rotation LP at equioscillation optimum |
| `dqi` | `3.050268e11` | `80.1223` | `900` | `316,115.87` | 0 failed shots (R at floor), 840 syndrome + 60 ancilla |
| `dfthcsos` | `2.442588e8` | `13.7379` | `405` | `12,870` | `λ_eff 46.8615`, `Λ 282.425`, `E_gap 3.914898`, errors `0.0199995` |

`GM = (34.5393 · 80.1223 · 13.7379)^(1/3) = 33.625019` — matches Kaggle `33.62520` to `2e-5`.

### 3.1 Gap arithmetic to `35.60678` (recomputed 2026-12-09)

```
GM multiplier needed      35.60678 / 33.62501925 = 1.058937
cost-product multiplier   1.058937^3             = 1.187437
single-task cost factor   1/1.187437             = 0.842151 (-15.785%)
```

| Task | Current cost | Single-task target | Physical meaning |
| :--- | ---: | ---: | :--- |
| `invsqrt` | `60,127.79` | `≤ 50,636.6` | `Q ≤ 30.3` (impossible: 22-qubit `x` + clean scratch), or `TEQ 1670 → 1407` (a new decoder) |
| `dqi` | `3.0503e11` | `≤ 2.5688e11` | `Q ≤ 826` (below the 840 syndrome qubits) or `T ≤ 266,217` |
| `dfthcsos` | `2.4426e8` | `≤ 2.0570e8` | `Λ: 282.4 → 200.9` at the same `T·Q`, or `T·Q: 5.21e6 → 4.39e6` |

Sensitivity (recomputed): `−1%` on any one task `= +0.34%` GM; deleting **one** `invsqrt` CCX
at `Q=36` `= +0.0067` GM; deleting **all 33** rotations `= +1.75` GM; `dqi Q 900→899` `= +0.025` GM.

---

## 4. Lever closure (what is proven dead)

`analysis/RECORD_CEILING_PROOF_2026-12-08.md`, `SESSION_CHECKPOINT_2026-12-08.md`,
`DERIVATIVE_GAP_2026-12-08.md`, `LAMBDA_*` series, `W_JOINT_LEVER_2026-12-08.md`:

| Lever | Measurement | Verdict |
| :--- | :--- | :--- |
| `dfthcsos` `Λ` refit (`H2_I = α·s`) | best feasible `α = −0.44` → `Λ 284.5`, `λ_eff 67.6` (worse); `H2_I = 0` destroys `E_gap` (8e-8 headroom) | closed both directions |
| weight perturbation of incumbent | a single `w` sign flip moves `error_2` by `43–46%` vs `5e-9` available headroom (`~10⁷×`) | closed |
| new Gram family at identical resources | decorrelated dictionary: residual `2.5e-16` at `‖w‖₁ 81.95`; correlated: `3.2e-14` at `‖w‖₁ 306.85` (`~14×` worse in the `λ_h2` term) | closed |
| longer / interleaved loader | `T_total` upward-closed in word-table length; `(9,105,45)` and `(8,118,45)` refits infeasible (`error_1 ≈ 0.09`) | closed |
| `dqi` `R` lever | already at the zero-failure Clopper–Pearson floor `1.191260` | closed |
| `invsqrt` rotation re-tuning | LP at equioscillation optimum; measured gain `~4e-6` GM | closed |
| `dfthcsos` `(R,B,C,brot)` sweep | `(9,127,45,7)` is the accuracy-feasible optimum (`SESSION_OUTCOME_2026-12-08.md §2.3`) | closed |

Remaining open levers are **synthesis** problems, not numerics: `invsqrt` qubit/decoder
rewrite, `dqi` ancilla compaction (`Q→≤858` worth `+3%` GM alone), `dfthcsos` cheaper loader
`(T·Q)` at fixed errors. The repo's `optimizers/*` implement exactly these sweeps, and prior
rounds regressed to `GM 14.11` whenever the optimizer path replaced the frontier portfolio —
hence the hard `incumbent_gm=33.62502` floor in `build_submission`.

---

## 5. The public code frontier (the requested "top 10 by score")

`analysis/top10_manifest.json` (fetched `2026-12-08T18:05Z`), `harvest/harvest_report.json`,
`FRONTIER_STATUS_2026-12-08.md`:

| Rank | Kernel | Claimed | Files | Unique `inv`/`dqi`/`dft` |
|---:|---|---:|---:|---|
| 1 | `evgendvorkin/google-quantum-ai-deep-eda-with-analogies` | 22.00900 | 2 | 1/1/1 |
| 2 | `dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction` | 21.37712 | 2 | 1/1/1 |
| 3 | `areebbb/qai-trim-the-loader-tune-the-circuit-33-62524` | 33.62524 | 2 | 1/1/1 |
| 4 | `alexchilton/33-63-lb-which-circuits-survive-private-salt` | 33.62172 | 1 | 1/1/1 |
| 5 | `ozertuu/google-quantum-ai-vqcc-33-62524-sota-apex` | 33.62524 | 20 | 1/1/2 |
| 6 | `mzishran/google-quantum-ai-stress-tested-chemistry-refit` | 33.62524 | 2 | 0/0/0 (outputs empty) |
| 7 | `mizeroluckygall/quantum-circuits-33-62524-guarded-dqi-refit` | 33.62524 | 4 | 0/0/0 |
| 8 | `ranjeet258/qcc-final-verified-v31` | 33.62524 | 3 | 0/0/0 |
| 9 | `ghazarosbarseghyan91/vqcc-eda-errors-ablation-explainability-etc` | 33.29009 | 1 | 1/1/1 |
| 10 | `goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62524` | 33.53035 | 2 | 1/1/1 |

Deduplicated by SHA-256 (`ANALYSIS_REPORT.md §3`):

* `invsqrt` — **one** artefact `19ac00a3612d…` (Q=36, 35,426 ops) across 7 entries.
* `dqi` — **one** artefact `d856de9bbe02…` / `0af13d330e75…` family (Q=900, 1,014.6 MB) across 7 entries.
* `dfthcsos` — **3** `submission.npz` hashes (`738527f3…`, `556125f9…`, `bebd5348…`) with the same 15-file `angle_k_*` family.
* Every artefact family is therefore search space `1 × 1 × ≤3`, whose best element is the archive already on Kaggle at `33.62520`.
* Claimed scores top out at `33.62524` — i.e. **+0.00004** over this account, and `−5.57%` short of the record.

Note on provenance: the Kaggle code-list API returns **no numeric score** (`score: null`); the
"score-descending" list is therefore ordered by votes/recency and the `claimed_score` column is
parsed from notebook text. This is stated in `EVIDENCE_LEDGER.md` and repeated here so the
ranking is never mistaken for leaderboard evidence.

Two Releases (`solve-f0585759e2f1`, `solve-4ad742159eb2`) carry portfolios at local
worst-salt `33.62514367` / `33.62503053` — i.e. `+0.0001` GM, inside draw noise. Neither has a
Kaggle score.

---

## 6. Operational findings from this session

| Finding | Evidence | Consequence for the plan |
| :--- | :--- | :--- |
| Sandbox egress is limited to GitHub/PyPI; `kaggle.com` is unreachable locally | `curl https://www.kaggle.com` → `SSL_ERROR_SYSCALL` | all Kaggle work must be dispatched through Actions; local work is analysis-only |
| Actions **artifact blobs** are served from `productionresultssa*.blob.core.windows.net` and are not retrievable locally | `gh api .../artifacts/<id>/zip` → `Get "https://productionresultssa18.blob..."` EOF | evidence must be persisted in **git** or **Releases**, not artifacts |
| Release **asset** downloads hit the same blob host and can fail locally | `gh release download record-dec6310efcbc -p verification_summary.json` → EOF | same rule: commit compact JSON to git |
| Many parallel `arena/*` sessions share one Kaggle token and one repo | `gh run list`: ≥5 `download_top10` in `in_progress` simultaneously, all `arena/*` | workflows must be patient (429 backoff), branch-scoped concurrency, and idempotent |
| `TARGET_GM_SCORE` bookkeeping is repeated across workflows and docs | `grep -rn 35.60678 src .github analysis` | new work should read the score from one place (`vqcc.TARGET_GM_SCORE`) |
| `probe/kaggle_state.json` on `main` is `degraded: true`, carrying leaderboard/submissions from 2026-12-08T18:46Z | latest committed probe | treat "today's quota" as unknown; always let `arena_submit` re-read live history |

---

## 7. What this session executes (phase plan)

| Phase | Deliverable | Why it maximizes the score |
| :--- | :--- | :--- |
| S1 | `analysis/STUDY_2026-12-09_REPO.md` (this file) + `.github/workflows/stage1_submit_verified.yml` | Re-verifies the best Release archive with the **official** verifiers at full shot counts (102,400 DQI shots) across all four salts and **always submits** it, publishing `best-submission.zip` as a Release. This is the highest verified artefact in existence in this repository and the mandatory baseline for any "highest score to date" claim. |
| S2 | `.github/workflows/stage2_top10_harvest.yml` | Downloads the ten highest-scoring public code entries **deeply** (notebooks, metadata, logs, every output blob incl. `submission.zip`, referenced datasets/kernels), packs the consensus portfolio, verifies it on all salts, and submits only if it beats the S1 result. |
| S3 | `analysis/CORPUS_REAUDIT_2026-12-09.md` | Re-audits all 54 analysis documents + 47 transcripts for unexecuted/broken levers, contradictions and stale claims; pins the exact synthesis work the record needs. |
| S4 | `analysis/SUBMISSION_REGISTRY.md` | One table: every archive, its SHA-256, local GM, Kaggle ref/score, ordering, and the PR that introduced it. |

**Honesty gate (unchanged):** a score is `verified` only when Kaggle returns `COMPLETE` with a
numeric public score for an archive whose SHA-256 is pinned by a passing multi-salt summary.
`> 35.60678` is **not** claimed anywhere in this repository today, and no document here
asserts otherwise.

---

## 8. Reproduction

```bash
# score arithmetic for the record target
PYTHONPATH=src python -m vqcc.score_model --target 35.60678

# exact per-lever feasibility + gap table
PYTHONPATH=src python -m vqcc.gap_report --summary artifacts/verification_summary.json --target 35.60678

# unit tests (local, no competition binaries needed)
PYTHONPATH=src pytest -q -m "not integration" tests/       # 450 passed, 7 deselected

# read-only Kaggle probe (needs KAGGLE_API_TOKEN)
python -m vqcc.probe_kaggle --out probe/kaggle_state.json --top 60

# official multi-salt verification of a packed archive (full shots)
python -m vqcc.verifier_runner --work-dir . --submission-zip artifacts/submission.zip \
  --salts ",private-1,private-2,private-3" --stage B --summary-out artifacts/verification_summary.json
```
