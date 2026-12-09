# Repository studies — 2026-12-09 (two sessions, merged)

Part 1 is the full-repository study from branch `arena/d0deece0`; Part 2 is the
in-depth study + lever inventory from branch `arena/1397c159` (this PR series).
Both describe the repository at base `8497d38`; neither claims a new score.

---

## Part 1 — Full-repository study

# In-depth repository study — 2026-12-09 (branch `arena/1397c159-google-verifiable-quantum-circ`)

Scope: a complete study of the repository `johnlikescarrot/google-verifiable-quantum-circuit-compilation`
at base `8497d38`, its accumulated measured analysis (45 prior session transcripts in
`conversations/`, ~60 dated reports in `analysis/`), the competition state it records, and the
falsifiable plan this session executes. Every number below is either quoted from a committed
artefact or reproducible with the command given beside it.

---

## 1. What the repository is

An automated research → build → verify → submit → sync pipeline for the Kaggle Featured
Competition **`google-verifiable-quantum-circuit-compilation`** (`competitionId=161954`), plus a
substantial body of verifier-exact measurement. It is authenticated with the `KGAT_…` bearer
token exposed to GitHub Actions as the `KAGGLE_API_TOKEN` secret (never committed).

| Layer | Files | Role |
| :--- | :--- | :--- |
| Harvest | `kaggle_client.py`, `harvest.py`, `analyze_entries.py` | Kaggle Bearer API: `kernels_list(sortBy=scoreDescending)`, per-kernel session outputs (notebooks, logs, output blobs), `nextPageToken` pagination, SHA-256 dedup, disk-budget manager, safe unzip; writes `analysis/top10_manifest.json` + `ANALYSIS_REPORT.md` |
| Build | `build_submission.py`, `optimizers/{invsqrt,dqi,dfthcsos}_opt.py`, `dfth_cost.py`, `dfth_lambda.py`, `chemistry_challenger.py` | Candidate discovery/dedup → task optimizers (rotation/gate retune, qubit compaction, gauge/weight refits, joint `(U,W,H2_I)` re-factorization `refactorize_dfthcsos_compact`, ANF loader synthesis) → `submission.zip` packaging |
| Verify | `verifier_runner.py`, `score_model.py`, `gap_report.py`, `metric_sensitivity*.py` | Official `kickmix` verifiers under multiple salts; closed-form cost model reproducing the grader to ≤1e-9; target-inversion ("what must move how much") |
| Λ campaign | `lambda_frontier.py`, `lambda_refit.py`, `lambda_candidate.py`, `lambda_gauge.py`, `lambda_lever.py`, `dfth_lambda.py`, `frontier_search.py` | The `dfthcsos` one-norm lever: exact `LambdaModel` (zero relative error vs official `DFTHCModel`), `H2_I` collapse screen, **`W`-shrink path (`shrink_path_report`) + constrained ALM (`refit_with_reference`)** |
| Solve/search | `portfolio_search.py`, `portfolio_rank.py`, `frontier_probe.py`, `frontier_study.py`, `kickmix_lab.py`, `circuit_anatomy.py`, `compact_probe.py` | Cross-product portfolio search over harvested artefacts; compiled-extension introspection; fresh-synthesis probes |
| Submit | `submission_guard.py`, `arena_submit.py`, `select_submission.py`, `submit_archive.py`, `release_picker.py` | Monotonic worst-salt guard + daily-quota reserve; **unconditional quota-aware uploader** (`arena_submit`); fail-closed "best verified Release" selectors |
| Truth | `ledger.py`, `verified_archives.py`, `probe_kaggle.py`, `reconcile_state.py`, `evidence.py` | Read-only Kaggle probe, Release audit, reconciled `analysis/SCORE_LEDGER.{json,md}` (claims tagged `verified`/`unverified`/`local_only`) |
| Sync | `repo_sync.py` | Secret-scanned, size-capped (<95 MiB) commits; Releases `submission-<sha12>` carry the 151 MB zips outside git; `--pull-local` |

Tests: 38 files under `tests/` (mocked units on Python 3.13/3.14 + integration markers).

## 2. Competition mechanics (grader-exact)

```
GM = (REF_invsqrt/C_invsqrt · REF_dqi/C_dqi · REF_dfthcsos/C_dfthcsos)^(1/3)

C_invsqrt  = Q · (T_CCX + (T_T + n_rot·(0.56·log2(1/ε) + 5.3))/4)      REF = 2,076,774.2337
C_dqi      = R(ε₊) · Q² · T,  R(ε)=ln2 / −ln(½+2√ε)                    REF = 2.443946358367293e13
C_dfthcsos = λ_eff · T_total · Q_total,  λ_eff = √(E_gap·(2Λ−E_gap))   REF = 3,355,599,588.3155
```

Acceptance gates (violation ⇒ cost rejected ⇒ score 0):

| Task | Gates |
| :--- | :--- |
| `invsqrt` | `x` width 22, scratch clean (`|0⟩`), per-input phase tol `≤ 2⁻²⁴/√x`, `ε > 0` |
| `dqi` | syndrome `S` restored, **no `Z_POW`**, `ε₊ < 1/16` (δ = 2⁻¹²⁸) |
| `dfthcsos` | `error_1, error_2 < 0.020`, `Λ > 49.0`, `E_gap > 3.914898`, `max_k Q ≤ 128` |

Verification is fuzz simulation seeded by `sha256(submission bytes) + secret salt` — the private
board re-draws salts, so multi-salt local verification ("", `private-1..3`) is the right proxy.
Kaggle quota: **5 submissions / UTC day**. Scoring takes ≈45 min per submission.

## 3. Score state (as of `probe/kaggle_state.json`, 2026-12-09T11:42Z)

| Quantity | Value | Evidence class |
| :--- | :--- | :--- |
| Leaderboard #1 | **35.60678** — *Entangled Team* (2026-12-08T01:49Z) | verified (probe) |
| Leaderboard #2–#10 | 35.51231 (Z³C¹oherence) … 34.10444 (SuperPosition) | verified (probe) |
| Our best Kaggle score | **33.6252** (9 × COMPLETE refs, latest `59526548`) | verified |
| Our best local worst-salt GM | 33.62501925 (4/4 salts PASS, archive `38c9c78a3a5d…`) | local_only |
| Public code frontier (top-10 harvest) | 33.62524 claimed | unverified |
| Target | **> 35.60678** | user instruction |

`score_model --target 35.60678` gap arithmetic:

| | GM multiplier | cost-product | equal split | single-task cut |
| :--- | :--- | :--- | :--- | :--- |
| 35.60678 | ×1.058931 | ×1.187418 | −5.57% each | **−15.78%** one task |

## 4. The top-10 code universe (why recombination is saturated)

`download_top10` fetches the 10 highest-scoring kernels **with notebooks, logs and output
blobs** (3.47 GB, `analysis/top10_manifest.json`); `ANALYSIS_REPORT.md` analyses them.
Dedup by SHA-256 across all ten entries:

| Component | Unique artefacts | Note |
| :--- | :---: | :--- |
| `invsqrt.kmb` | **1** (`19ac00a3…`) | Q=36, 1 433 CCX-eq, 33 rotations, cost 60,127.79 |
| `dqi.kmb` | **1** (`0af13d33…` / `d856de9b…` byte-redraw) | Q=900 (840 syndrome + 60 ancilla), T=316,116, cost 3.050e11 |
| `dfthcsos` weights | **3** (`738527f3…` frontier family; `b34ade9a…`, `c355cb09…`) | 15 `angle_k_*` circuits identical across kernels |

Every notebook claiming ≥ 33.623 ships the **same** portfolio (1×1×1, family `738527f3`).
Recombination space = `1 invsqrt × 1 dqi × 3 dfthcsos` → selection ceiling **33.62521**.
The Kaggle code-list API returns `score: null` for these entries, so "top 10 by score" ordering
is approximate — noted honestly in `FRONTIER_STATUS_2026-12-07.md` §Limits.

## 5. Lever inventory — measured status (the heart of the study)

| # | Lever | Best case | Status (evidence) |
| :---: | :--- | :--- | :--- |
| 1 | `invsqrt` qubit compaction Q 36→~23 | +18% GM | **DEAD** — `COMPACT_INVSQRT_VERDICT_2026-12-08.md`: the fresh-synthesis family builds at **Q=40 / 34,170 Toffoli** (22.7× worse than frontier); never reaches the verifier |
| 2 | `invsqrt` rotation re-tune | +0.5% | **DEAD** — minimax LP gain 4e-6 (noise); rotations are 14% of the budget |
| 3 | `dqi` measurement-based uncompute (halve T) | GM ~42 | **DEAD** — `MECHANISM_AUDIT_2026-12-08.md`: `hmr` is X-basis only; syndrome cannot be snapshotted to classical bits; `bit_store` writes constants only |
| 4 | `dqi` R(ε₊) refit | — | **DEAD** — at the zero-failure Clopper–Pearson floor (1.19126) |
| 5 | `dqi` ancilla elimination Q 900→840 | +4.6% GM | **OPEN** — needs decoder re-scheduling ("no renumbering headroom" in current layout) |
| 6 | `dqi` −16% mean Toffoli/position (4,095 Chien/Forney × ≈77 Toffoli; cheaper GF(2¹²) inverse) | **+5.97% GM (record alone)** | **OPEN** — research synthesis |
| 7 | `dfthcsos` `H2_I` refit (`Λ` knob, no circuit change) | +34% GM at Λ=49 | **DEAD** — `LAMBDA_REFIT_2026-12-08.md` §8 measured: every `H2_I` move drags `E_gap` with it (hump; minimum = incumbent) |
| 8 | `dfthcsos` `W`-shrink family `W→t·W`, `H2_I→t·H2_I` (Λ 282→200.87 ⇒ GM 35.61, `E_gap` improves monotonically) | **record alone** | **OPEN — unmeasured** — `LAMBDA_MEASURED_2026-12-08.md` §3, §6.1; implemented (`lambda_refit.shrink_path_report` + `refit_with_reference` ALM); needs the bundle-backed runner |
| 9 | `dfthcsos` `β₁` identity shift | secondary | **OPEN** — requires full `DFTHCModel.evaluate` re-derivation (implemented, not run) |
| 10 | `dfthcsos` joint `(U,W,H2_I)` re-factorization (`refactorize_dfthcsos_compact`) | record alone | **OPEN** — the build optimizer's venue; runs where the competition bundle exists |
| 11 | Portfolio re-selection among public artefacts | +0.002 GM | **EXHAUSTED** — produced 33.62502 |
| 12 | Compact `dfthcsos` shapes (9,105,45)/(8,118,45) | −15% product | **DEAD** — `error_1 ≈ 0.094` vs 0.020 wall (4.7× infeasible) |

Measured frontier archive (official verifiers, worst of 4 salts):

| Task | Cost | Ratio | Structure |
| :--- | ---: | ---: | :--- |
| invsqrt | 60,127.786 | 34.5393 | Q=36, 1 433.25 CCX-eq, 33 rotations |
| dqi | 3.05027e11 | 80.1223 | Q=900, T=316,115.87, 0 failed shots |
| dfthcsos | 2.44259e8 | 13.7379 | Q_total=405, T_total=12,870, λ_eff=46.8615 (Λ=282.425 at 5.76× the 49 floor; E_gap 8e-8 above its floor) |

`GM = (34.5393 × 80.1223 × 13.7379)^(1/3) = 33.62595` model / **33.62502** verifier / **33.62520** Kaggle.

## 6. The razor edge on `dfthcsos` (why lever 8 is the prize)

`λ_eff = √(E_gap(2Λ − E_gap))`, measured derivatives at the incumbent:
`dλ_eff/dE_gap = +5.943`, `dλ_eff/dΛ = +0.0835`. The archive is pinned in **both**
coordinates: `E_gap` sits 8e-8 above its acceptance floor and Λ is 5.76× above its own.
`λ_h2` carries **95.1%** of Λ (λ_h1 = 13.911). The record needs **Λ 282.425 → ≈200.87**
(λ_h2 −30.4%) with `E_gap` moving < 1e-6 relative.

`LAMBDA_MEASURED` §3 parameterises the one feasible family:

```
W(t) = t·W_now,  H2_I(t) = t·H2_I_now  (so s(t)=t·s_now keeps W = H2_I − s consistent)
```

along which the required −30.4% of `λ_h2` **exists as a point and `E_gap` improves
monotonically** (moving *away* from its floor). `lambda_refit.shrink_path_report`
implements exactly this scan (`h2_mode="match"`); `refit_with_reference` then runs a
constrained L-BFGS-B ALM on `(W, H2_I)` minimising `λ_eff` s.t. `error_1, error_2 < 0.019999`,
`E_gap > 3.914899`, `Λ > 49.0001`. If a passing `t*` exists, the ANGLE circuits and
`T_total·Q_total = 5,212,350` stay byte-identical and the verifier re-derives the same loader
cost — **a pure `submission.npz` rewrite scoring 35.6+.**

## 7. Workflow inventory (26 workflows)

| Group | Workflows | Concurrency scope |
| :--- | :--- | :--- |
| Harvest | `download_top10`, `harvest_top10`, `chemistry_challenger` | per-ref / global / global |
| Build | `build_and_optimize`, `build_verify_submit`, `arena_solve`, `arena_submit_pipeline`, `apex_submit` | per-run / per-branch / **global** / per-branch / per-branch |
| Λ campaign | `lambda_frontier_search`, `lambda_gauge`, `metric_sensitivity`, `dfth_feasibility`, `frontier_scout`, `frontier_study`, `deep_frontier`, `kickmix_lab`, `compact_probe`, `local_frontier_probe` | per-branch |
| Submit | `submit_and_sync`, `submit_best_archive`, `submit_verified_archive` | per-branch |
| Truth | `probe_kaggle`, `truth_refresh`, `evidence_ledger`, `harvest_record_evidence`, `record_attempt`, `fetch_run_log`, `diag_tests`, `ci` | — |

Guardrails: `submission_guard` (monotonic worst-salt gate + 2-of-5 daily slot reserve unless
> 35.60678 / Δ ≥ 0.005 / `--force-reserve`); `arena_submit` (unconditional, quota-aware upload
with `--allow-duplicate`); `repo_sync` (secret scan + 95 MiB cap); ledger honesty tags.

## 8. This session's dispatches (all on `arena/1397c159-…`, synced to `main` via PRs)

| Run | Workflow | Purpose | User req |
| :--- | :--- | :--- | :--- |
| `48322865251` | Download and Analyze Top 10 Kaggle Entries | Fresh download of all 10 highest-scoring code submissions (notebooks, logs, outputs) + aux sources | #2 |
| `48323787857` | Build, Verify and Submit Best Archive | Harvest consensus + pipeline build + optimizers (incl. `refactorize_dfthcsos_compact`) + 4-salt verify + guarded submit (`--force-reserve`) | #2/#3/#4 |
| `48323791528` | Arena Submit Pipeline (`build_mode=reuse`, `allow_duplicate=true`) | **Always-submit** path: upload the highest verified archive to Kaggle unconditionally and poll to terminal | #4 |
| `48324182293` | Lambda Frontier Search (`run_refit=true`, `h2_mode=match`, `submit=true`) | Execute the open lever 8 (W-shrink t-family + ALM refit); submit its verified candidate | #3/#4 |
| next | Build and Optimize (`source_run_id=48322865251`) | Full optimizer round on the fresh harvest; multi-salt verification of every candidate | #3 |

PR policy (user req #5): every work package lands on `main` through a PR whose title carries the
score of its `submission.zip`; PRs are merged and ordered by those scores.

## 9. Honest bottom line

1. The repository is a mature, well-instrumented pipeline whose accumulated measurement
   **closes** every cheap lever (§5: 8 of 12 dead/exhausted) and isolates the record path to
   genuine synthesis: the `dfthcsos` `W`-shrink family (lever 8, unmeasured but implemented),
   the `(U,W,H2_I)` re-factorization (lever 10), and the `dqi` decoder re-layout (levers 5–6).
2. Recombination of any public artefact tops out at **33.62524**; the account's verified best is
   **33.6252**; the record to beat is **35.60678** (cost-product −15.78%).
3. Every claim of a record must pass three gates before it is recorded: official multi-salt
   verification of the exact bytes, a COMPLETE Kaggle submission of those bytes, and the
   leaderboard number. This session's pipelines enforce exactly that, and `arena_submit`
   guarantees the upload step is never silently skipped.

## 10. Reproduction

```bash
# gap arithmetic
PYTHONPATH=src python -m vqcc.score_model --target 35.60678
# ledger rebuild (probe + state + verified releases)
PYTHONPATH=src python -m vqcc.ledger --probe probe/kaggle_state.json \
  --state state/best_submission.json --verified-json artifacts/verified_archives.json
# the open lever's feasibility scan (needs the competition bundle)
PYTHONPATH=src python -m vqcc.lambda_refit --archive <unpacked> --report shrink
```

---

## Part 2 — Session study, lever inventory and dispatch plan (`arena/1397c159`)

# Full-repository study — 2026-12-09

Scope: every tracked file of this repository at commit `8497d38` (branch
`arena/d0deece0-google-verifiable-quantum-circ`, branched from `main`), cross-checked
against the live Kaggle probe (`probe/kaggle_state.json`, 2026-12-09T11:41Z) and the
Actions history. This is a *description of what exists and what it measures*, not a
score claim: the only number that counts as a score below is one that Kaggle returned
for a `COMPLETE` submission.

---

## 1. Executive summary

| Question | Answer |
| :--- | :--- |
| What is this repository? | An end-to-end research + optimisation + submission pipeline for the Kaggle competition `google-verifiable-quantum-circuit-compilation` (`competitionId=161954`), driven entirely by GitHub Actions. |
| How big is it? | 31 workflows, 44 Python modules (`src/`, ~27.4k LOC), 458 test functions (~13.3k LOC), 54 analysis documents. |
| Where does it stand? | Best Kaggle-confirmed score **33.62520** (ref `59500120`, `COMPLETE`, 4/4 local salts PASS). Live leaderboard #1 **35.60678** (Entangled Team, 2026-12-08). |
| What is missing? | The three-cost product must fall **18.74 %** (`1.058936³`). Every lever reachable by repackaging, refitting or re-quantisation has been measured and closed; the gap needs at least one **structurally cheaper circuit** (new `dqi` decoder, new `dfthcsos` loader/factorisation, or new `invsqrt` arithmetic). |
| What is trustworthy here? | `analysis/SCORE_LEDGER.md` + `state/best_submission.json`: each score is tagged `verified` / `unverified` / `local_only`, and a release only counts as verified when its `submission.zip` re-hashes to the SHA-256 inside a passing `verification_summary.json`. |

---

## 2. The scoring model (as the verifiers implement it)

Leaderboard score is the geometric mean of reference-to-submission cost ratios over
the three benchmarks (lower cost is better):

```
GM = ( REF_invsqrt   / C_invsqrt
     · REF_dqi       / C_dqi
     · REF_dfthcsos  / C_dfthcsos )^(1/3)
```

| Benchmark | `REF_COST` | Cost formula | Hard gates |
| :--- | ---: | :--- | :--- |
| `invsqrt` | 2 076 774.2337 | `Q · (Toffolis + T/4 + n_rot·(0.56·log2(1/ε)+5.3))` | `x` 22 bits restored, scratch clean, phase within `2^-24/√x`, `ε > 0` |
| `dqi` | 24 439 463 583 672.93 | `R(ε₊) · Q² · T` | no `Z_POW`, 840-bit syndrome restored, `ε₊ < 1/16` |
| `dfthcsos` | 3 355 599 588.3155 | `λ_eff · T_total · Q_total` | `max_k Q ≤ 128`, `error_1, error_2 < 0.020`, `Λ > 49`, `E_gap > 3.914898` |

Two consequences drive the whole repository:

1. **Q enters linearly (invsqrt), quadratically (dqi) and linearly (dfthcsos).** Qubit
   trimming is the highest-leverage move, and it is the one the public frontier has
   already saturated (36 / 900 / 405).
2. **Costs are measured by simulating the submitted circuit with `kickmix`** — the
   score is a property of compiled gate counts, not of a file header. That is why the
   pipeline never trusts a hand-written cost: every candidate is re-run through the
   official verifier (`src/vqcc/verifier_runner.py`).

---

## 3. Architecture

```
probe_kaggle ──► harvest ──► portfolio_search ──► build_submission ──► arena_submit
   (read-only)   (top-N      (cross-product,      (multi-salt gate,     (monotonic +
                  kernel      official verify,     packaging)            quota guard,
                  outputs)    rank by worst salt)                        poll to COMPLETE)
                                   │
                                   └──► ledger / verified_archives / repo_sync / Releases
```

### 3.1 Ingestion
* `kaggle_client.py` — Bearer-token client, paginated code listing (`nextPageToken`),
  SHA-256 dedup, disk budget, competition-essentials fetch (`kickmix.so`, verifier
  sources, `FeMoCo76o113e.fcidump`).
* `harvest.py` — pulls the N highest-scoring public kernels' **output** artifacts,
  unpacks `submission.zip` → `invsqrt.kmb`, `dqi.kmb`, `dfthcsos/`, hash-dedups.
* `analyze_entries.py` — notebook/log/output analyser → `analysis/ANALYSIS_REPORT.md`
  and `analysis/top10_manifest.json` (claimed scores are explicitly *heuristic text
  extraction*, never treated as leaderboard numbers).

### 3.2 Optimisation (`src/vqcc/optimizers/`)
| Module | Benchmark | What it does |
| :--- | :--- | :--- |
| `invsqrt_opt.py` | `invsqrt` | Cutting-plane LP minimax re-tuning of the 33 rotations, greedy rotation dropping against the shared-ε tolerance, self-inverse gate cancellation, ancilla compaction, from-scratch Chebyshev `M^-1/2` builder (`build_compact_invsqrt_circuit`). |
| `dqi_opt.py` | `dqi` | Chien/Forney scheduler analysis, ancilla live-range study, byte-level re-draw sweep, gate cancellation. |
| `dfthcsos_opt.py` | `dfthcsos` | DF-THC weight refit (SLSQP + augmented Lagrangian), orthogonal-gauge optimisation, compact refactorisation, dead-word alignment, re-quantisation, and a **bilinear-ANF `ANGLE_k` loader compiler** (`synthesize_anf_table` → `best_anf_plan` → `build_anf_angle_k_family`) with exact NumPy truth-table verification. |

Supporting numeric modules: `dfth_cost.py` (verbatim port of the official
`SpinFreeData_V1` cost model, with an equality assertion against the official module
when the bundle is present), `dfth_lambda.py` (exact `λ_eff` algebra and the one free
`H2_I` knob), `metric_sensitivity.py`, `lambda_*.py` (the Λ lever, in five
independent instruments), `score_model.py` (closed-form score model).

### 3.3 Selection, verification, submission
* `portfolio_search.py` — builds the full `invsqrt × dqi × dfthcsos` cross-product
  from unique components, screens with reduced shots, then verifies the survivors with
  the official verifiers; ranks by **worst-salt** GM (max-min), not by mean.
* `verifier_runner.py` — official 3-task adapter across salts `["", "private-1",
  "private-2", "private-3"]`, parses the real per-task costs, computes the exact GM.
* `build_submission.py` — orchestrates optimisers, applies the multi-salt gate and
  packs `submission.zip` (the only permitted layout: `invsqrt.kmb`, `dqi.kmb`,
  `dfthcsos/`).
* `submission_guard.py` / `arena_submit.py` — monotonic guard (score must strictly
  improve, archive must be new), daily-quota guard (5/UTC-day, 2 slots reserved unless
  the gain is material), then poll to `COMPLETE`/`ERROR` before recording.
* `ledger.py` + `verified_archives.py` — reconcile live Kaggle data with
  `state/best_submission.json` and the Release inventory; tag every claim.

### 3.4 Workflows (31)
Grouped by role:

| Role | Workflows |
| :--- | :--- |
| Truth / probe | `probe_kaggle`, `truth_refresh`, `evidence_ledger`, `fetch_run_log`, `arena_probe_env`, `local_frontier_probe` |
| Ingestion / study | `download_top10`, `harvest_top10`, `harvest_record_evidence`, `frontier_study`, `frontier_scout`, `deep_frontier`, `circuit anatomy`-driven `frontier_study` |
| Optimisation | `build_and_optimize`, `arena_solve`, `compact_probe`, `lambda_gauge`, `lambda_frontier_search`, `dfth_feasibility`, `chemistry_challenger`, `metric_sensitivity`, `kickmix_lab` |
| Submission | `arena_submit_pipeline`, `apex_submit`, `build_verify_submit`, `submit_best_archive`, `submit_verified_archive`, `submit_and_sync`, `record_attempt` |
| Hygiene | `ci`, `diag_tests` |

All workflows that touch Kaggle pass `${{ secrets.KAGGLE_API_TOKEN }}` only as a
runtime env var; `repo_sync.py` refuses to stage anything that matches a token pattern
or exceeds 95 MiB.

---

## 4. The evidence chain, and why it matters

Three kinds of numbers circulate in a competition repository and they are not
interchangeable:

| Source | Meaning | Trust |
| :--- | :--- | :--- |
| Kaggle `publicScore` of a `COMPLETE` submission | a real leaderboard result | `verified` |
| `worst_salt_gm_score` in a Release `verification_summary.json` | local multi-salt verifier estimate | `local_only` |
| `claimed_score` in `analysis/top10_manifest.json` | text scraped from a notebook title/log | `unverified` |

`analysis/SCORE_LEDGER.md` (regenerated by `truth_refresh.yml` every 6 h) is the single
place where these are reconciled. At the time of writing: one verified claim
(33.62520), twelve own submissions listed, target **not** achieved.

Known traps the repository already encodes:

* a public notebook's title is marketing, not a measurement — the ten top-scoring
  entries claim `22.009 … 33.62524` while their *artefacts* all measure ≈33.6251 locally;
* semantically identical circuits with different bytes get a different salt draw
  (`salt ⊕ SHA-256(file)`), so a one-byte edit is a re-draw, not an improvement;
* a single failed `dqi` shot costs ≈0.05 GM through `R(ε₊)`, so "zero failures" beats
  micro-optimising `T`;
* GitHub Release assets and Actions artifacts are *not* readable from a restricted
  sandbox — every measurement must therefore run inside Actions and be committed as
  small text/JSON.

---

## 5. What has actually been measured (and closed)

| Lever | Measurement | Verdict |
| :--- | :--- | :--- |
| Recombination of public artifacts | 50 kernels → 2 `invsqrt`, 3 `dqi`, 5 `dfthcsos` unique components → 30 portfolios spanning **0.0001 GM** | closed: public code is one portfolio with cosmetic byte differences |
| `invsqrt` qubit lever | from-scratch compact build: `Q=40` at **23.8×** the frontier's Toffoli cost (best `keep_bits=33`; tighter precisions fail their own tolerance assertion) | closed as implemented |
| `invsqrt` rotations | 33 rotations = 235.8 of 1670.2 Toffoli-equivalents; LP gain ≈4e-6 | saturated |
| `dqi` gate cancellation | 132.1M → 132.0M lines cancelled; verifier `T` unchanged at 316 116 | ~0 |
| `dqi` Q | 840 protected syndrome qubits + 60 peak live ancillas; no renumbering headroom in a re-schedule | needs a new decoder |
| `dfthcsos` weights / `H2_I` | `error_1 = error_2 = 0.0199999999` against a 0.020 wall; `E_gap` 8e-8 above its floor; `Λ = 282.4` is 5.76× its floor but pinned by the same weights that produce the errors | closed for parameter refits |
| `dfthcsos` `brot` re-quantisation | `brot 7→4` would cut `T` 6.9 % and `Q` 3.7 %, but `brot=6` already breaks the 20 mHa wall after word recovery | closed |
| `dfthcsos` shapes `(R,B,C)` | official `SpinFreeData_V1` grid: `(9,127,45,7)` is the accuracy-feasible cost optimum; `B=105` pushes `error_2` to ≈0.19 | closed |

The engineering result of these measurements is a **verified 33.62502 frontier**
(`invsqrt 34.539×`, `dqi 80.122×`, `dfthcsos 13.738×`), which Kaggle reproduces to
four decimals (33.62520). The local verifier is therefore trustworthy at the 1e-4
level, which is what makes the negative results above credible.

---

## 6. Arithmetic of the remaining gap

```
GM 33.62502 → 35.60678          = ×1.058936
product of the three costs must  = ÷1.18748   (−15.78 %)
```

| Task | Cost | To close 18.74 % on this task alone | Realistic partial move |
| :--- | ---: | :--- | :--- |
| `invsqrt` | 60 127.79 | `Q 36 → 30` at fixed `C`, or `C 1670 → 1406` | `Q 36 → 34` = −5.6 % (not demonstrated) |
| `dqi` | 305 026 837 208 | `T 316 116 → 266 200` at `Q=900`, or `Q 900 → 826` | `Q 900 → 875` = −5.6 % (needs re-schedule) |
| `dfthcsos` | 244 258 787 | `λ_eff 46.86 → 39.5` (`Λ ≈ 200`) or `T·Q −15.8 %` | `brot`/loader = ≈−3 % (partially measured) |

Five of the six partial moves would have to land simultaneously to beat 35.60678.
That is why the honest expectation for the next upload is a 33.6-class archive.

---

## 7. What a record archive must contain (three research paths)

1. **A cheaper `dqi` decoder.** The Chien/Forney loop runs 4 095 positions at ≈77
   Toffolis each, dominated by one GF(2¹²) inversion per position. A division-free
   (e.g. log/antilog table) inversion, or a decoder that does not iterate all 4 095
   positions, is the only visible −16 %.
2. **A better `dfthcsos` factorisation.** `Λ: 282 → ≲240` at `error_1, error_2 ≤
   0.0199` with `E_gap` at its floor, or a shape with the same accuracy at lower
   `T·Q`. This is a purely classical numerical problem (tensor factorisation of the
   FeMoCo two-body tensor) — the most tractable of the three, and the only one whose
   denominator (`λ_eff`) can move without touching a circuit.
3. **A cheaper `invsqrt` arithmetic decomposition.** `Q 36 → 30` at `C ≈ 1670`, or
   `C → 1400` at `Q = 36`. The shipped build is a Chebyshev fixed-point `M^-1/2`;
   the compact builder in this repository is 23.8× worse in gates, so this needs a
   different decomposition, not a re-parameterisation.

Each is a research result. None can be produced by repackaging the public corpus, and
none may be claimed without the official verifiers across salts **and** a Kaggle
`COMPLETE` result above 35.60678.

---

## 8. Engineering risks handled by the repository

| Risk | Mitigation in-tree |
| :--- | :--- |
| Kaggle 5/day quota burn | `submission_guard` reserves 2 slots unless the gain is ≥0.005 GM or the score beats the record; `arena_solve` skips uploads whose local GM does not beat the live best |
| Duplicate uploads | SHA-256 monotonic gate; "already scored archive" skip in `arena_solve` |
| Kaggle 429 storms with parallel sessions | Retry-after-aware backoff in `probe_kaggle`/`kaggle_client` |
| GitHub 100 MB object limit | 95 MiB staging guard; `submission.zip` published as a Release asset, never committed |
| Actions artifact quota | `<450 MB` bundle caps; evidence bundles bounded |
| Python ABI for `kickmix.so` | Python 3.13 pinned in every workflow; 3.14 only for mocked unit tests |
| Silent verifier drift | `dfth_cost.costs_from_official` asserts equality against the official module; `metric_*` tests pin the formulas |
| Self-imposed buffer hiding real passes | `strict_margins` now records `margin_buffer_ok` instead of failing a genuinely PASSing public artifact (this bug alone cost 16 % of reported GM in an earlier run) |

---

## 9. Recommendations

1. Keep the verified frontier as the submission baseline; never trade a real 33.6252
   for an unverified forecast.
2. Attack path 2 first (`dfthcsos` factorisation): it is classical numerics, it has no
   circuit-synthesis dependency, and a −10 % `λ_eff` is worth ≈+1.2 GM on its own.
3. Run every new family through the *cheap* screen (reduced shots) and only then the
   multi-salt official verify — a full 3-task × 4-salt verification is hours of runner
   time.
4. Keep the ledger honest: a "record" entry is created only from a Kaggle
   `COMPLETE` row, never from a local estimate.

---

## Appendix — inventory at `8497d38`

* `src/vqcc/` — 44 modules (3 optimisers, 5 Λ instruments, 6 evidence/ledger tools,
  8 submission tools, ingestion + probe + sync).
* `tests/` — 40 files, 458 test functions, mocked unit tests on 3.13 & 3.14 plus
  integration tests gated on the competition binaries.
* `analysis/` — 54 documents + 10 JSON evidence files (ledger, sensitivity, probe,
  anatomy, frontier studies).
* `.github/workflows/` — 31 workflows, all `KAGGLE_API_TOKEN`-gated where relevant.
* `state/best_submission.json` — 15 recorded submissions, best 33.62520.
* `probe/kaggle_state.json` — leaderboard (20 rows) + own submissions (15) at
  2026-12-09T11:41Z.
