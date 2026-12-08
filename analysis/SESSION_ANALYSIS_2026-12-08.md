# Session analysis — 2026-12-08 (branch `arena/c141ffa7-google-verifiable-quantum-circ`)

Purpose: a single, self-contained analysis of (a) the entire repository as merged at
`97ebd29`, (b) the fresh top-10 Kaggle code harvest requested for this session, and
(c) the concrete plan used to produce and always-submit the highest-scoring
`submission.zip` this pipeline can defend.

## 1. What the repository is

An automated, three-stage research + verification + submission pipeline for the Kaggle
Featured Competition `google-verifiable-quantum-circuit-compilation` (`competitionId=161954`):

| Stage | Workflow | What it does |
| :--- | :--- | :--- |
| R1 download | `download_top10.yml` | Kaggle Bearer client pulls competition inputs + the 10 highest-scoring code entries (notebooks, outputs, logs, aux sources), dedupes by SHA-256, writes `analysis/top10_manifest.json` + `analysis/ANALYSIS_REPORT.md`, uploads a `<450 MB` `top10-bundle` artifact |
| R2 build | `build_and_optimize.yml` / `arena_submit_pipeline.yml` (optimize mode) | `vqcc.build_submission` discovers the candidate pool, runs per-task optimizers (`invsqrt_opt`, `dqi_opt`, `dfthcsos_opt`), verifies every candidate across salts `["", "private-1", "private-2", "private-3"]` with the official verifiers, ranks by worst-salt geometric-mean score, packages `artifacts/submission.zip` |
| R3 submit | `submit_and_sync.yml` / `arena_submit_pipeline.yml` (always-submit) | monotonic + daily-quota guard (R3) or unconditional upload (arena), polls Kaggle to `COMPLETE`, records `state/best_submission.json`, publishes a `submission-<sha12>` Release, syncs `README.md` |

Supporting source (all under `src/vqcc/`): `kaggle_client.py` (auth, top-k fetch, disk
budget, 429 retry), `analyze_entries.py`, `verifier_runner.py` (official 3-task adapter +
GM calculator), `score_model.py` (closed-form grader, ≤1.3e-6 rel. error), `gap_report.py`,
`portfolio_rank.py`, `submission_guard.py` (multi-salt + monotonic + quota gates),
`arena_submit.py` (always-submit), `select_submission.py` (picks the highest verified
archive across the build and all Releases), `repo_sync.py` (size/secret-safe sync),
`harvest.py`, `probe_kaggle.py`, `chemistry_challenger.py`, `circuit_anatomy.py`,
`dfth_cost.py`, `dfth_lambda.py`, plus a 20+ file mocked test suite (`ci.yml`).

## 2. Exact scoring model (from `analysis/METRIC_INTERNALS_2026-12-07.md`, verified against official verifier sources)

```
GM = ( REF_invsqrt/C_invsqrt · REF_dqi/C_dqi · REF_dfthcsos/C_dfthcsos )^(1/3)   # higher is better

C_invsqrt  = Q · (T_CCX + (T_T + n_rot·(0.56·log2(1/eps) + 5.3))/4)
C_dqi      = R(eps_+) · Q² · T          # R = ln2 / -ln(1/2 + 2√eps_+), eps_+ = Clopper-Pearson bound (δ=2⁻¹²⁸)
C_dfthcsos = lambda_eff · T_total · Q_total
```

Hard gates (violation = 0): invsqrt 22-qubit `x` register + clean scratch + tol `≤ 2⁻²⁴/√x`;
dqi syndrome restored, no `Z_POW`, `eps_+ < 1/16`; dfthcsos `error_1, error_2 < 0.020`,
`Lambda > 49.0`, `E_gap > 3.914898`, `max_k Q ≤ 128`.

Reference costs: `2,076,774.2337` / `24,439,463,583,672.93` / `3,355,599,588.3155`.

## 3. Where the account stood at session start (state merged at `97ebd29`)

| Quantity | Value | Source |
| :--- | ---: | :--- |
| Best Kaggle public score | `33.62520` (ref `59500120`, `COMPLETE`) | `state/best_submission.json` |
| Best local worst-salt GM | `33.62501925` (4/4 salts PASS) | release `arena-38c9c78a3a5d` |
| Public code frontier | `33.62521` (~30 notebooks tied within 2e-5) | `analysis/ANALYSIS_REPORT.md` |
| Leaderboard record (2026-12-07 probe) | `35.49916` (Entangled Team) | `probe/kaggle_state.json` |
| Session target | `> 35.60678` | companion request |

Required cost-product multiplier vs. our archive: `(35.60678/33.62502)³ ≈ 1.1929`
(+19.3 % product, i.e. −6.1 % cost on each of the three tasks, or −16.1 % on one).

## 4. Why the record cannot come from repackaging (measured, re-verified this session)

The top-10 harvest deduplicates to **one** `invsqrt.kmb` (`19ac00a3…`), **one** `dqi.kmb`
(`0af13d33…`, a byte re-draw of `3fb3bafb`) and ≤3 `dfthcsos` families
(`738527f3287c…` frontier, `556125f9099b…`, `bebd534847fd…`, spread ≤0.002 GM).
Every notebook claiming ≥33.623 ships the same three objects. Therefore:

* selection/recombination search space = `1 × 1 × 3`; its best element is our incumbent;
* all parameter levers are saturated at the acceptance walls (LP rotation margin at
  equioscillation; dqi `R` at the zero-failure Clopper-Pearson floor `1.191260`;
  `error_1 = error_2 = 0.0199999999` vs `0.020`; `E_gap`/`Lambda` at floors; live-ancilla
  peak exactly 60 → `Q=900` has zero renumbering headroom);
* the three mathematically sufficient structural levers (invsqrt `Q 36→23` zero-ancilla
  synthesis; dqi `Q 900→830` decoder re-scheduling; a new dfthcsos word-table/loader
  family) each require synthesising circuits that exist in no public artefact.

Honest ceiling of this session's pipeline: **public-SOTA parity (≈33.6252x)** unless a
newly harvested notebook ships a structurally better circuit (checked every harvest) or a
structural optimizer breakthrough lands inside the build.

## 5. Fresh harvest (this session)

R1 run `47985679261` (success) and the arena run's own download (manifest
`fetched_at_utc = 2026-12-08T05:53:41Z`, `downloaded_bytes = 4.14 GB`,
10/10 entries with output). The code leaderboard reshuffled since 12-07:

| Rank | Entry | Claimed | Notes |
| ---: | :--- | ---: | :--- |
| 1 | `prvsiyan/verifier-guided-quantum-circuit-optimization` | 33.62502 | **new at #1** — ships 1 invsqrt, **2 dqi, 5 dfthcsos** candidates |
| 2 | `kozykappa/vqcc-33-62521-sota-apex-tightness-audit` | 33.62521 | frontier portfolio |
| 3 | `dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction` | 21.37712 | distinct `556125f9099b` dfthcsos |
| 4–8 | areebbb / alexchilton / ozertuu / mzishran / mizeroluckygall | 33.623–33.625 | frontier reproductions |
| 9–10 | ghazarosbarseghyan91 / lestep | 33.29 | `empty_output` this round |

Dedup (report §3): **1 unique invsqrt** (`19ac00a3…`), **2 unique dqi**
(`0af13d33…` frontier + `3fb3bafb…` byte re-draw from prvsiyan), **5 unique
dfthcsos families** — three brand-new (`c31683db370d…`, `27ee56ef7383…`,
`91b65cdf2bee…`, all from prvsiyan) alongside the frontier `738527f3287c…` and
`556125f9099b…`. This is a strictly larger recombination space than 12-07
(`1×1×3` → `1×2×5`); the build's Stage A/B verifies every unique family across
all four salts and keeps only what passes the hard gates with the best
worst-salt GM. Best public claimed score remains **33.62521**.


## 6. Build, verification and always-submit outcome

Arena pipeline run `47997457289` (dispatched 05:51 UTC, `build_mode=optimize`,
`budget_minutes=240`, salts `""`,`private-1..3`, `target_gm=35.60678`):

| Stage | Result |
| :--- | :--- |
| Unit tests | **PASS** (210 passed, 1 skipped) after the concurrency-contract fix |
| R1 download (cache-first) | **PASS** on attempt 1 — the pre-download cache restore removed the cold `DownloadDataFile` 429 surface that killed runs `47989243969`/`47993110492` |
| Fresh analysis commit | `d89b23c` pushed to the branch (manifest + report, `fetched_at_utc 2026-12-08T05:53:41Z`) |
| Build + multi-salt verify | **completed** — all four salts verified; the hard monotonic gate (`--incumbent-gm 33.62502`) did **not** pass the build: the selected archive is the incumbent release `candidate-dec6310efcbc`, `sha256 dec6310efcbca2b7…`, worst-salt GM **`33.62501924877879`**, bytes `151,417,397` |
| Kaggle upload | **`skipped_quota`** — `today_submissions_before = 5`, `max_daily_submissions = 5`: all five UTC-2026-12-08 slots were consumed by concurrent sessions (live best before upload: **`33.6252`**, ref `59526548`) |

Interpretation: the enlarged candidate pool (2 dqi, 5 dfthcsos families incl. three
brand-new `prvsiyan` families) verified clean but produced **no worst-salt GM above the
incumbent** — the12-07 saturation map (§4) still holds: every acceptance wall remains
pinned, and the public frontier is unchanged at `33.62521`. The highest-scoring archive
this repository can defend remains `dec6310efcbc` (local `33.625019` / Kaggle `33.62520`).
The upload itself was rejected only by the daily quota, not by the archive: the
always-submit path must be re-run when the UTC day rolls over (00:00 UTC 2026-12-09),
which `Arena Submit Pipeline` with `build_mode=reuse` does in ~15 minutes by selecting
the highest verified release across all sessions and uploading it unconditionally.

## 7. Operational notes for this session

* Shared concurrency groups caused cross-session cancellations of queued runs; this
  branch scopes `download_top10`, `probe_kaggle` and `arena_submit_pipeline` groups per
  `github.ref_name` (main keeps the shared groups) — commit `e4284b8`.
* Kaggle API returned sustained `HTTP 429` to probes and the first R1 attempt because
  many sessions share one account token; retries with backoff are built into the client
  and the workflow (4 passes × 45 s-step backoff).
* Local `gh` calls hit the shared GitHub REST rate limit; polling was deliberately
  batched into long intervals.
