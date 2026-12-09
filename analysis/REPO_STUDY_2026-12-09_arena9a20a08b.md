# Repository study — 2026-12-09 (branch `arena/9a20a08b`)

An end-to-end study of `johnlikescarrot/google-verifiable-quantum-circuit-compilation`:
what every layer of the repository does, how a score is proved, what the ten
highest-scoring public Kaggle entries actually contain, and — stated as
arithmetic rather than opinion — why the requested `> 35.60678` is not reachable
from the artefacts this repository can assemble.

Every number below is either reproduced by `src/vqcc/score_model.py` (which
matches the official verifier costs to ≤ 1.3e-6 relative), read out of a
committed artefact, or quoted from an authenticated Kaggle probe. Where an
earlier note in this repository is wrong, §9 says so and shows the correction.

> **Status of the record claim.** The best Kaggle-confirmed score for this
> account is **`33.62520`** (ref `59526548`, `COMPLETE`, archive `dec6310efcbc`,
> 151,417,397 bytes, 4/4 local salts PASS at worst-salt GM `33.62501925`). The
> leaderboard high captured by the last authenticated probe is `35.60678`
> (Entangled Team, submitted 2026-12-08T01:49Z). **No archive above `33.62520`
> exists in this repository, and nothing in this document claims one.**

---

## 1. Executive summary

| Question | Answer | Evidence |
| :--- | :--- | :--- |
| What is the repository? | A research + automation pipeline for Kaggle competition `161954`, 27.4 kLOC of Python in 42 modules, 31 Actions workflows, 453 passing unit tests | `src/vqcc/`, `.github/workflows/`, `pytest -m "not integration"` |
| What is the verified best score? | `33.62520` public (`dec6310efcbc`) | `probe/kaggle_state.json`, `analysis/SCORE_LEDGER.md`, `state/best_submission.json` |
| How far is the target? | GM × **1.058933**, i.e. the three-cost product must fall **18.7436 %** | §7, `vqcc.score_model.plan_for_target(35.60678)` |
| Can the public top-10 close it? | **No.** Ten entries deduplicate to 1 `invsqrt` + 1 `dqi` + 2–3 `dfthcsos` families whose frontier variants agree to ~0.002 GM | §6, `analysis/top10_manifest.json` |
| Are the cheap numerical levers open? | **No.** Rotations, repetition factor, one-norm, `E_gap` and all four `dfthcsos` gates are measured at their walls | §8 |
| What *would* break it? | A cheaper ANGLE loader, a smaller DQI decoder, or a better DF-THC factorisation — each a multi-day circuit-synthesis project | §9 |
| What did this session do? | Fresh probe + top-10 harvest + full build/verify/submit dispatch, a measured quota-accounting bug fixed with tests, and this study | §10 |

---

## 2. Repository map

The code is organised in seven layers. Line counts are from this checkout.

### 2.1 Harvest and analysis

| Module | LOC | Role |
| :--- | ---: | :--- |
| `kaggle_client.py` | 1,435 | Bearer-token Kaggle client: paginated `kernels_list(sortBy=scoreDescending)`, `nextPageToken` handling, 429 backoff with `Retry-After`, SHA-256 dedup, disk budget (10 GB total / 1.5 GB per source / 440 MB bundle), competition-essentials downloader (kickmix + verifiers + FCIDUMP, ~135 MB, resumable) |
| `analyze_entries.py` | 485 | Notebook/log/output analyzer → `analysis/ANALYSIS_REPORT.md` (per-entry technique matrix, artefact dedup) |
| `harvest.py` | 634 | Higher-level harvester: classifies assets, sniffs `.kmb`/`.npz` headers, fingerprints artefacts, selects a portfolio by consensus, stages a directory |
| `probe_kaggle.py` | 409 | Read-only probe: leaderboard, own submissions, code frontier, competition metadata, disk; degrades by *carrying forward* the last good section |

### 2.2 Verification and scoring

| Module | LOC | Role |
| :--- | ---: | :--- |
| `verifier_runner.py` | 714 | Adapter for the three official verifier scripts; exact CLI/PYTHONPATH/cwd semantics; salts `""`, `private-1..3`; parses per-task cost JSON; computes the GM |
| `score_model.py` | 679 | Closed-form reimplementation of the three official cost functions + Clopper–Pearson repetition bound + lever inversion (`plan_for_target`) |
| `gap_report.py` | 289 | Per-task shortfall against any target; emitted into every build |
| `metric_sensitivity.py` | 517 | Exact `dfthcsos` sensitivity (`dλ_eff/dW`, `dΛ/d` mass) against the verifier's own `dfthc_math.py` |
| `dfth_cost.py` | 322 | Verifier-exact `dfthcsos` resource model over `(R, B, C, brot)` grids |
| `dfth_lambda.py` | 462 | Exact metric algebra in archive variables (`U`, `W`, `H2_I`) and the `H2_I` refit |
| `circuit_anatomy.py` | 586 | Structural dump of a candidate circuit (gate census, qubit roles, loader shape) |

### 2.3 Optimizers

| Module | LOC | What it actually changes |
| :--- | ---: | :--- |
| `optimizers/invsqrt_opt.py` | 2,164 | LP/minimax rotation retune, rotation-drop search, qubit compaction, the compact Chebyshev `M^-1/2` synthesizer |
| `optimizers/dqi_opt.py` | 1,054 | Line cancellation, live-interval ancilla compaction, commuting-instruction re-draw |
| `optimizers/dfthcsos_opt.py` | 3,296 | DF-THC evaluator, gauge choice, OWL-QN weight refit, compact refactorisation, Bilinear-ANF loader compiler, `J`/`brot`/`H2_I` sweeps |

### 2.4 Build, pack, select

| Module | LOC | Role |
| :--- | ---: | :--- |
| `build_submission.py` | 844 | Portfolio discovery → optimizer orchestration → multi-salt verification → `submission.zip`; refuses to publish below `--incumbent-gm` |
| `portfolio_search.py` | 833 | Exhaustive `invsqrt × dqi × dfthcsos` cross-product, official verification, packing |
| `portfolio_rank.py` | 257 | Certificate-driven ranking; the score a Release claims must match its own summary |
| `release_picker.py` | 224 | Choose the highest *locally verified* Release asset |
| `select_submission.py` | 157 | Final selection before an unconditional upload |
| `finalize_submission.py` | 583 | Idempotent: make the best-scoring verified archive the submitted one |

### 2.5 Guard, submit, record

| Module | LOC | Role |
| :--- | ---: | :--- |
| `submission_guard.py` | 1,465 | Monotonic gate, duplicate-SHA gate, live 5/day UTC quota gate with 2-slot reserve, Kaggle submit + poll to terminal status |
| `arena_submit.py` | 493 | Direct uploader for an already-verified zip (the "always submit" path) |
| `submit_archive.py` | 221 | Submit a previously verified zip and record the outcome |
| `reconcile_state.py` | 238 | Reconcile `state/best_submission.json` with live history |

### 2.6 Truth layer

| Module | LOC | Role |
| :--- | ---: | :--- |
| `ledger.py` | 510 | Reconcile probe + state + verified Releases → `analysis/SCORE_LEDGER.{json,md}`; tags every claim `verified` / `unverified` / `local_only` |
| `verified_archives.py` | 260 | A Release counts as verified only if it carries both `submission.zip` and a passing `verification_summary.json` whose SHA-256 matches the zip |
| `evidence.py` | 675 | Machine-derived evidence ledger for the gap to the record |
| `repo_sync.py` | 676 | Size-safe (< 95 MB) and secret-safe (`KGAT_*` scan) commits, Release management, `--pull-local` |

### 2.7 Research probes (the "what would break the record" layer)

`compact_probe.py` (544), `frontier_probe.py` (503), `frontier_search.py` (521),
`frontier_study.py` (671), `lambda_candidate.py` (200), `lambda_frontier.py` (782),
`lambda_gauge.py` (492), `lambda_lever.py` (295), `lambda_refit.py` (495),
`chemistry_challenger.py` (980), `kickmix_lab.py` (306),
`tools/lambda_search_runner.py` (237).

### 2.8 Tests and CI

42 test files, 458 test functions, 453 passed + 7 integration-deselected on this
checkout (run locally on Python 3.11 with `PYTHONPATH=src`; CI runs 3.13 and
3.14). The suite pins the properties that matter for score integrity: verifier
cost formulas, GM arithmetic, the monotonic guard, the quota guard, Release
verification, ledger reconciliation, and source-integrity checks that no
credential pattern is committed.

---

## 3. Workflow map (31 workflows)

All workflows share one repository secret, `KAGGLE_API_TOKEN`, and pass it by
runtime env only. Nothing prints it; `repo_sync` re-scans staged diffs.

| Group | Workflows |
| :--- | :--- |
| Truth (never submit) | `truth_refresh` (6 h cron), `probe_kaggle`, `evidence_ledger`, `reconcile_state`, `harvest_record_evidence` |
| Harvest | `download_top10`, `harvest_top10`, `deep_frontier`, `frontier_study`, `frontier_scout`, `chemistry_challenger` |
| Build & verify | `build_and_optimize`, `build_verify_submit` (6 h cron), `compact_probe`, `metric_sensitivity`, `lambda_gauge`, `lambda_frontier_search`, `dfth_feasibility`, `local_frontier_probe`, `run_probe_verifiers` |
| Submit | `apex_submit`, `arena_submit_pipeline`, `submit_best_archive`, `submit_verified_archive`, `submit_and_sync`, `record_attempt` |
| Ops / diagnostics | `ci`, `diag_tests`, `fetch_run_log` (log bridge for sandboxes that cannot reach `results-receiver`), `arena_probe_env`, `kickmix_lab`, `arena_solve` |

Two operational facts this study confirms the hard way:

1. **Concurrency groups are branch-scoped** (`...-${{ github.ref_name }}`). Earlier
   sessions lost every dispatch in ~8 s because a shared group let a parallel
   session evict the run.
2. **The Kaggle token is shared across parallel agent sessions.** When three
   sessions harvest simultaneously, `ListSubmissions` and `kernels/list` return
   HTTP 429 and a run degrades to carried-forward data — exactly what the
   14:18Z probe on this branch did (§10.2).

---

## 4. The competition contract, exactly

### 4.1 Submission

`submission.zip` must contain:

```
invsqrt.kmb | invsqrt.kmx
dqi.kmb     | dqi.kmx
dfthcsos/angle_k_0.kmb … angle_k_{n-1}.kmb
dfthcsos/submission.npz   (U, W, H2_I, H1_I, Hsym_lower, tree_edges)
```

Each task is run by its own official verifier. Verification is *fuzz testing*:
every shot is simulated classically, seeded from `SHA256(archive bytes) + secret
salt`, so any byte change re-draws every measurement outcome. A single failing
task zeroes the whole submission.

### 4.2 Costs

```
invsqrt   C = Q · ( T_CCX + ( T_T + n_rot · (0.56·log2(1/ε) + 5.3) ) / 4 )
dqi       C = R(ε₊) · Q² · T ,   R(ε) = ln2 / (−ln(½ + 2√ε))
dfthcsos  C = λ_eff · T_total · Q_total ,   λ_eff = √( E_gap · (2Λ − E_gap) )
```

| Task | Reference cost | Acceptance gates |
| :--- | ---: | :--- |
| `invsqrt` | 2,076,774.2337 | 22-qubit `x` register; scratch returned to `|0⟩`; phase error ≤ `2^-24/√x` for every tested input; `ε > 0` |
| `dqi` | 24,439,463,583,672.93 | syndromes restored; exact `(-1)^Σpopcount` phase; 102,400 shots; `ε₊ < 1/16` (`δ = 2^-128`); no `Z_POW` |
| `dfthcsos` | 3,355,599,588.3155 | ≤ 128 qubits per ANGLE circuit; `error_1, error_2 < 0.020`; `Λ > 49.0`; `E_gap > 3.914898` |

### 4.3 Score

```
GM = ( REF_inv/C_inv · REF_dqi/C_dqi · REF_dft/C_dft )^(1/3)
```

Because it is a geometric mean, `∂ log GM / ∂ log C_b = −1/3` *exactly* for every
benchmark. Three consequences drive every decision:

* the three tasks are interchangeable in log space, so −15.79 % on one task is
  worth −5.57 % on all three;
* a percentage of `T·Q` (dfthcsos) or `Q²` (dqi) is worth the same wherever it
  is found;
* `dqi`'s quadratic dependence on `Q` makes its 900-qubit width the most
  leveraged single integer in the whole submission.

### 4.4 Measured frontier (the state every lever is measured against)

| Task | Cost | Ratio | Structure |
| :--- | ---: | ---: | :--- |
| `invsqrt` | 60,127.79 | 34.5393 | `Q = 36`, 1,433.25 Toffoli (1,670.22 Toffoli-equivalent), 33 rotations |
| `dqi` | 305,026,837,208 | 80.1223 | `Q = 900` (840 syndrome + 60 workspace), `T = 316,116`, 0 failed shots, `R = 1.19126` (Clopper–Pearson floor) |
| `dfthcsos` | 244,258,685 | 13.7379 | `Q_total = 405`, `T_total = 12,870`, `λ_eff = 46.8615`, `error_1 = error_2 = 0.0199999999`, `E_gap` 8e-8 above its floor |
| **GM** | | **33.62502** | locally, worst of 4 salts; Kaggle `33.62520` |

The highest *local* number in the repository is `33.62514367` for
`solve/apex-f0585759e2f1` — but that archive was verified on two salts only, so
it is not submittable and is not a leaderboard claim. The distinction matters:
a two-salt archive is cheaper to verify, not better.

Local↔Kaggle agreement is `2e-4`, so local verification is a usable forecast.

---

## 5. The evidence chain (what "verified" means here)

The repository separates three kinds of score, and never mixes them:

| Source | Meaning |
| :--- | :--- |
| Kaggle `publicScore` of a `COMPLETE` submission | a real leaderboard number |
| `worst_salt_gm_score` in a Release's `verification_summary.json` | the local multi-salt verifier's estimate |
| `claimed_score` in `analysis/top10_manifest.json` | regex-extracted from notebook titles/logs — a claim, not a score |

A claim is `verified` only when a Kaggle `COMPLETE` score's archive SHA-12 also
appears in a Release that carries both `submission.zip` and a passing summary,
and the zip re-hashes to the summary's `submission_zip_sha256`
(`vqcc/verified_archives.py`, `vqcc/ledger.py`). The result is committed as
`analysis/SCORE_LEDGER.md`. Today it reads:

```
best claim           33.6252   verified   probe   ref 59526548   sha dec6310efcbc
best local           33.62501924877879    (not a leaderboard score)
target achieved      NO
```

Eleven own submissions have been made; nine `COMPLETE` at `33.6252`, two early
ones at `28.09535` / `27.31542`. The three same-score archive variants
(`38c9c78a`, `dec6310e`, `40861bdd`) are byte-different redraws of the same
portfolio; Kaggle scores them identically, which is itself evidence that the
public frontier is a single point.

---

## 6. The ten highest-scoring public entries — what they contain

`analysis/top10_manifest.json` records the harvest (`sortBy=scoreDescending`).
The code-list API returns `score: null` for every entry, so "top by score" is
approximate; the manifest's `claimed_score` is regex-extracted and is used only
for ordering, never as a leaderboard number.

Deduplicated by SHA-256, the ten entries contain:

| Component | Unique artefacts | Notes |
| :--- | ---: | :--- |
| `invsqrt.kmb` | **1** (`19ac00a3…`) | referenced by every scoring kernel; `Q = 36`, 1,433 Toffoli, 33 rotations |
| `dqi.kmb` | **1** (`0af13d33…`) | `Q = 900`, `T = 316,116`; itself a byte-redraw of `3fb3bafb` (8 bytes differ) |
| `dfthcsos` families | **2–3** (`738527f3…`, `b34ade9a…`, `c355cb09…`) | frontier variants agree to ≈0.002 GM; 15 `angle_k_*` files identical across kernels |

**Search space for recombination: `1 × 1 × 3`.** Its best element is the archive
this account already holds — the public plateau is `33.62521`, this account has
`33.62520`, a difference of `1.7e-4` GM (two loader Toffolis plus a `λ_eff`
margin spend). Recombination is therefore a *no-op*, not a strategy.

This is the single most important negative result in the repository, and it is
measurable: `analysis/CAN_RECOMBINATION_BREAK_THE_RECORD.md`,
`analysis/HARVEST_2026-12-08.md`, `analysis/FRONTIER_STUDY.md`.

---

## 7. Gap arithmetic to `35.60678`

Produced by `PYTHONPATH=src python -m vqcc.score_model --target 35.60678`:

| Quantity | Value |
| :--- | ---: |
| Current GM | 33.6250240 |
| Target GM | 35.6067800 |
| Required GM multiplier | ×1.058933 |
| Required cost-product multiplier | **×1.1874362** |
| Equal split across three tasks | **−5.5657 % each** |
| Single-task cut, others fixed | **−15.784 % on one benchmark** |

Per-task budgets, two ways:

| Task | Cost now | Budget if all three share the cut | Budget if it is the only lever |
| :--- | ---: | ---: | ---: |
| `invsqrt` | 60,127.79 | ≤ 56,781.27 | ≤ 50,636.56 (`Q 36 → 30.32`) |
| `dqi` | 305,026,837,208 | ≤ 288,050,048,836 | ≤ 256,878,499,880 (`Q 900 → 825.9`) |
| `dfthcsos` | 244,258,685 | ≤ 230,664,051 | ≤ 205,702,571 |

The record is therefore a 15.8 % structural cut somewhere, or a 5.57 % cut
everywhere. Nothing at the level of "tune a parameter" produces 5.57 %.

---

## 8. Lever audit — every candidate, with the measurement that closes it

| # | Lever | Best measured effect | Verdict | Closed by |
| ---: | :--- | :--- | :--- | :--- |
| 1 | `invsqrt` rotation retune (LP/minimax) | +4e-6 GM | exhausted | rotations are 235.8 of 1,670.2 Toffoli-equivalents; LP gain measured |
| 2 | `invsqrt` rotation drop | cannot be worse than prefix order | exhausted | `search_drop_sets` superset search |
| 3 | `invsqrt` `Q 36 → 24` | — | **infeasible** | 22-qubit `x` register + clean-scratch rule; compact synthesizer's best is `Q = 40` at **34,170** Toffoli (22.7× the frontier cost) |
| 4 | `dqi` repetition `R(ε₊)` | `R = 1.19126` at 0 failures / 102,400 shots | at floor | `R(1 failure) = 1.19673` is *worse*; 0 failures is optimal |
| 5 | `dqi` `T` line cancellation | 132.1 M → 132.0 M lines cancelled, verifier `T` unchanged at 316,116 | ≈0 | `analysis/COMPACT_INVSQRT_VERDICT` §3 |
| 6 | `dqi` `Q 900 → 826` | — | **unbuilt** | needs a decoder with 74 fewer live qubits; peak workspace is 60 against 840 protected syndrome qubits, so renumbering has no headroom. **This is the best remaining single-task route.** |
| 7 | `dqi` classical readout of the syndrome | would halve `T` (GM ≈ 42) | **impossible** | `hmr` is X-basis only; `bit_store` writes python constants with classical control; no Z-basis readout exists (binding texts in `analysis/MECHANISM_AUDIT_2026-12-08.md`) |
| 8 | `dfthcsos` `Λ` by `H2_I` | `Λ` falls 48.9 % but `E_gap` rises +276 Ha | counter-productive | mass and gap are anti-correlated through the same variable |
| 9 | `dfthcsos` weight perturbation | a single sign flip moves `error_2` by 43 % (median) | 10⁷× over the gate | headroom is 5e-9 relative |
| 10 | `dfthcsos` new Gram family at same resources | smaller residual only at 3.7× the mass | worse | `Λ` is quadratic in the same `‖w‖₁`: ~14× worse in the term carrying 95 % of `Λ` |
| 11 | `dfthcsos` cheaper ANGLE loader | `T_total = 12,870` at 1,219 addresses × 35 bits × 15 circuits | **unbuilt** | needs < 6,448 Toffolis at identical word content; the shipped Bilinear-ANF family is already hand-trimmed to `brot = 7` |
| 12 | Cross-task portfolio swap | public space is `1 × 1 × 3` | no-op | §6 |

Two of the twelve have real magnitude (#6, #11); both are circuit-synthesis
projects, not parameter fits.

**A thirteenth lever is not a lever at all but a source**: public *datasets*. The
top-10 harvest only sees circuits that the ten highest-scoring notebooks happen
to reference (`kaggle_client` caps each source at 1.5 GiB / 3 minutes), while the
public circuit atlases — several GB, with dozens of `invsqrt`/`dqi`/`dfthcsos`
families each — were always skipped as `skipped_budget` before any verifier saw
them. `src/vqcc/dataset_fetch.py` (added on `main` in parallel with this study)
downloads named datasets under explicit budget and feeds them to the portfolio
search. It cannot synthesise a new decoder, but it *can* discover a better
existing one, which is the cheapest remaining way to move any benchmark. It is
blocked today by the same 401 (§10.2).

---

## 9. Corrections to earlier notes in this repository

A study that only repeats previous conclusions is not worth committing. Three
statements in the existing analysis corpus are either imprecise or wrong, and
the exact numbers are worth having:

1. **"`dqi` `Q 900 → 874` is a route to the record."** It is not. `Q 874` cuts
   the `dqi` cost by `1 − (874/900)² = 5.72 %`, worth `+1.94 %` GM = `34.28`,
   because `dqi` enters as `Q²`. The record via `dqi` alone needs
   **`Q ≤ 825`** (a 74-qubit reduction). Several notes quote `874` in a sentence
   whose surrounding arithmetic is the single-lever case, which is a factor-2
   error in the required qubit saving.
2. **"The `Λ` lever would score 45.28 GM if pushed to its floor."** True but
   vacuous: the floor is unreachable because `E_gap` and `Λ` are driven by the
   same weights and `E_gap` has `8e-8` of headroom. `analysis/RECORD_CEILING_PROOF_2026-12-08.md`
   already establishes this; the 45.28 figure should never appear without it.
3. **"5/5 submissions used today" in `probe/kaggle_state.json`.** This is a
   reporting bug, not a quota fact: when the probe degrades, the previous
   `my_submissions` block is carried forward *including* its `today_utc` /
   `today_count`. After the UTC day rolls over the field advertises yesterday's
   spent slots. The guard itself counts correctly from live records, but every
   human-readable summary is wrong. Fixed in this PR (§10.3).

---

## 10. What this session executed

### 10.1 Fresh top-10 download

Dispatched `download_top10.yml` on this branch (`max_kernels=10`,
`download_aux_sources=true`) at 14:16Z. The download step stalled under Kaggle
HTTP 429 (three agent sessions were harvesting concurrently on the same
`KAGGLE_API_TOKEN`); it was cancelled at ~14:19Z and folded into the apex run
below, which performs the same harvest inside its single job and commits the
manifest to this branch.

### 10.2 Read-only probe (14:18Z) and the root cause it exposed

`probe_kaggle.yml` on this branch completed but fully degraded: every endpoint
returned an error, so `probe/kaggle_state.json` is carried forward from the
11:41Z snapshot (which itself carries 2026-12-08T18:46Z). The carried data still
shows the leaderboard at `35.60678` / `35.51231` / `35.03188` / `34.50487` /
`34.16873`, this account's best at `33.6252` (ref `59526548`), and 40 code-frontier
kernels with `score: null` — the same API gap §6 describes.

A dedicated diagnostic (`kaggle_auth_diag.yml`, §10.5) then established that the
errors are **not** rate limiting. The `KAGGLE_API_TOKEN` secret is present and
well formed (`KGAT…`, 37 chars) but every endpoint answers
`401 {"code":401,"message":"Unauthenticated"}`, and `kaggle==2.2.5`'s
`KaggleApi().authenticate()` exits 1 because token introspection reports the
token inactive. The last genuinely successful Kaggle call was
**2026-12-08T18:46Z**. Re-issuing the secret is a repository-owner action; no
workflow change can work around it.

### 10.3 Quota-accounting fix (`vqcc/probe_kaggle.py`)

`merge_reports` now recomputes a carried-forward `my_submissions` block's
`today_utc` / `today_count` from its own item list for the *current* UTC date,
and marks the block `today_recomputed: true` so no reader mistakes a derived
count for a fresh API answer. `probe_my_submissions` shares the same helper.
Three new tests pin the behaviour: a yesterday snapshot on a fresh day reads
`0/5`, a snapshot containing a submission from today counts it, and a fresh
section is never marked as recomputed. Full suite: **453 passed, 7 deselected**.

This matters operationally: it is the difference between "five slots free this
morning" and "5/5 used yesterday, so skip the upload".

### 10.4 Build, verify and submit (`apex_submit.yml`, run `48322430148`)

Dispatched at 14:19Z (`mode=optimize`, `download_top10=true`,
`budget_minutes=150`, `submit=true`): probe → top-10 harvest → build/optimize →
multi-salt verify → select the highest verified archive → **upload to Kaggle and
poll**. The run completed in four minutes, and every short-circuit is
instructive:

1. **harvest**: `unpacked 0 archives` — the token 401s, so `entries=10` are the
   committed manifest's metadata only;
2. **build**: `BuildSubmissionError: All candidates failed Stage A verification
   for task 'invsqrt'` — no candidate circuits to verify;
3. **selection**: fell back to the best Release and chose
   `solve-f0585759e2f1`, local GM **`33.62514367`**, the highest local GM in the
   repository (a redraw of the same portfolio: `+3.7e-6` relative);
4. **upload**: refused —
   `summary must show all four required Stage B salts ['', 'private-1',
   'private-2', 'private-3'] passing`, because that archive was verified on two
   salts only. A real selector/submitter inconsistency, fixed in §10.6.

The prediction in the previous revision of this document — that no better
archive exists in the reachable artefact set — held: the best the pipeline could
find was a statistical twin of the `33.625` portfolio.

### 10.5 Kaggle auth diagnosis (`kaggle_auth_diag.yml`)

New workflow: it queries four endpoints with the raw Bearer header, records
status / `Retry-After` / body head for each, then asks `kaggle` to authenticate
and records the exception, committing the result to `probe/kaggle_auth_diag.json`.
It prints only the token's presence, length and prefix class — never the secret.
This is what separates "wait for the 429 window" from "someone must re-issue the
credential", a distinction earlier sessions could not make because Actions logs
are unreachable from the agent sandbox and the probe only records "degraded".

### 10.6 Selector/submitter consistency (`fix(select)`)

`release_picker` ranked Releases by `worst_salt_gm_score` and ignored the salt
set, while `vqcc.arena_submit` requires all four Stage-B salts. It now exposes
`REQUIRED_SALTS`, `summary_salts` and `covers_required_salts`; `pick_best` and
`resolve_best_release` drop summaries that miss a required salt by default, and
`--allow-partial-salts` keeps the research path. Six new tests; selection can no
longer return an archive the uploader will refuse.

---

## 11. Reproduction

```bash
# exact gap arithmetic and per-task budgets
PYTHONPATH=src python -m vqcc.score_model --target 35.60678

# what the current archive is missing, task by task
PYTHONPATH=src python -m vqcc.gap_report --summary artifacts/verification_summary.json \
  --target 35.60678 --out analysis/GAP_REPORT.md

# rebuild the truth ledger from a probe + state + Release audit
PYTHONPATH=src python -m vqcc.ledger --probe probe/kaggle_state.json \
  --state state/best_submission.json --verified-json artifacts/verified_archives.json

# unit suite (no competition binaries needed)
PYTHONPATH=src pytest -q -m "not integration" tests/
```

---

## 12. Limits of this study

* The ten public entries are ranked by `claimed_score` (regex) because the
  Kaggle code-list API returns `score: null` for all of them; the true ordering
  by public LB is unknown and may differ.
* `invsqrt`/`dqi` structural claims (#3, #6, #11) are feasibility arguments with
  measured components, not proofs. A different circuit architecture could still
  exist; what is proved is that *no parameter move of the shipped circuits*
  reaches the target.
* The record numbers `35.60678` / `35.51231` are a dated observation
  (2026-12-09T11:41Z snapshot), not a live guarantee.
* This study cannot execute Kaggle-side work from the agent sandbox (only
  `github.com` / `api.github.com` / `pypi.org` are reachable); every Kaggle
  interaction described here ran on GitHub Actions.
