# In-depth repository study — 2026-12-09 (branch `arena/7f493bd9`)

An end-to-end study of `johnlikescarrot/google-verifiable-quantum-circuit-compilation`,
performed at commit `c9bb9fd` (main, 2026-12-09) by session `arena/7f493bd9`. Every
score claim below is tagged with its evidence class, following the ledger rules
(`analysis/SCORE_LEDGER.md`): **verified** (Kaggle `COMPLETE` + published archive),
**local** (official multi-salt verifier estimate), or **claimed** (notebook text).

---

## 1. What this repository is

An automated research-and-submission pipeline for the Kaggle Featured Competition
[`google-verifiable-quantum-circuit-compilation`](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation)
(competition id `161954`). The competition asks for a **portfolio of three quantum
circuit artifacts**, each packaged in the Kaggle-Multi-Binary (`.kmb`) / npz format
produced by the `kickmix` circuit SDK:

| Task | Artifact | Official cost formula | Reference cost (`REF_COST`) |
| :-- | :-- | :-- | ---: |
| `invsqrt` | `invsqrt.kmb` | `Q · (T_CCX + (T_T + n_rot·(0.56·log2(1/eps)+5.3))/4)` | 2,076,774.23 |
| `dqi` | `dqi.kmb` | `R(eps₊) · Q² · T` | 2.4439e13 |
| `dfthcsos` | `submission.npz` + `angle_k_*.kmb` | `lambda_eff · T_total · Q_total` | 3.3556e9 |

The leaderboard score is the **geometric mean** of the three reference-to-submission
cost ratios (higher is better). Kaggle grades with a private `--salt`, and the account
gets **5 submissions per UTC day**.

Everything the repository does is organized around three loops:

1. **Harvest** — download the 10 highest-scoring public code entries (notebooks,
   outputs, logs) plus the competition's own binaries and verifiers
   (`vqcc.kaggle_client`, `vqcc.harvest`, `vqcc.analyze_entries`,
   `vqcc.portfolio_search`).
2. **Build & verify** — optimize circuits, recombine portfolios, and verify every
   candidate with the *official* verifier scripts across multiple salts before it
   can be considered (`vqcc.build_submission`, `vqcc.verifier_runner`,
   `vqcc.optimizers/*`, `vqcc.score_model`).
3. **Submit & sync** — an always-submit, quota-aware uploader with a monotonic guard,
   plus truthful score bookkeeping and two-way repo sync
   (`vqcc.arena_submit`, `vqcc.submission_guard`, `vqcc.ledger`,
   `vqcc.verified_archives`, `vqcc.repo_sync`).

## 2. Repository map (282 tracked files)

```text
.github/workflows/   33 workflows (see §4)
src/vqcc/            38 modules + optimizers/ (3 optimizer suites, 27k LOC total)
analysis/            65 study/audit documents + JSON evidence (the research memory)
conversations/       46 prior-session transcript folders (untracked context)
state/               best_submission.json — monotonic submission state
probe/               kaggle_state.json — read-only Kaggle snapshots
harvest/             selection.json / harvest_report.json — artifact harvest state
artifacts/           finalize_report.json (zips live in GitHub Releases, not git)
tests/               40 test modules; `pytest -m "not integration"` is the CI gate
```

Notable design rules, enforced by code and CI:

* **No secrets in git.** The Kaggle token (`KGAT_*`) is a repository Actions secret
  `KAGGLE_API_TOKEN`; `repo_sync.verify_staged_safe` scans every staged diff for
  token patterns and rejects files > 95 MiB.
* **No score without evidence.** `vqcc.ledger` reconciles three score sources (Kaggle
  poll, local multi-salt verifier, notebook-claimed) and tags each claim
  `verified` / `local_only` / `unverified`.
* **No regression submissions.** `vqcc.submission_guard` gates uploads on strict
  monotonic worst-salt improvement and reserves 2 of 5 daily slots;
  `vqcc.arena_submit` implements the companion request's "always submit" policy as an
  unconditional quota-aware upload that still records truthful outcomes
  (`skipped_quota`, `skipped_duplicate`, …).

## 3. The three benchmarks, as measured

From `analysis/FRONTIER_STATUS_2026-12-08.md`, `analysis/GAP_REPORT.md`, and
`analysis/METRIC_INTERNALS_2026-12-07.md` (all measured against the official
verifiers, not modeled):

| Task | Cost | Ratio vs REF | Binding constraint |
| :-- | ---: | ---: | :-- |
| `invsqrt` | 60,127.79 | 34.54 | `Q=36` qubits; 1,433 CCX + 33 rotations (235.8 Toffoli-equivalent); rotation LP already at equioscillation optimum |
| `dqi` | 3.050e11 | 80.12 | `Q=900` (840 syndrome + 60 ancilla, zero renumbering headroom); `T=316,116` Toffoli; `R` at the zero-failure floor 1.19126 |
| `dfthcsos` | 2.4426e8 | 13.74 | `Q_total=405`, `T_total=12,870`, `lambda_eff=46.86`; `error_1 = error_2 = 0.0199999999` (1e-10 under the 0.020 wall); `E_gap` 8e-8 over its floor |

Product of ratios ⇒ **GM 33.62502** local (worst-salt `33.62501924877879`),
Kaggle-confirmed **33.6252** (`COMPLETE`, refs `59500120`…`59526548`, archive
SHA-12 `38c9c78a3a5d` / `dec6310efcbc`, 4/4 salts PASS).

## 4. The automation surface (33 workflows)

| Group | Workflows | Role |
| :-- | :-- | :-- |
| Core pipeline | `download_top10` → `build_and_optimize` → `submit_and_sync` | R1–R4 staged pipeline on `main` |
| One-shot apex | `apex_submit` (single job, 350 min) | probe → top-10 harvest → build/optimize → select best verified → **always submit** → Release + state commit |
| Solve loop | `arena_solve`, `arena_submit_pipeline`, `submit_best_archive`, `submit_verified_archive`, `build_verify_submit` | portfolio cross-product search, build-or-reuse, gated submission |
| Research | `frontier_*`, `lambda_*`, `metric_sensitivity`, `compact_probe`, `kickmix_lab`, `chemistry_challenger`, `dfth_feasibility`, `deep_frontier`, `local_frontier_probe` | lever-by-lever measurement studies |
| Bookkeeping | `truth_refresh` (6 h cron), `evidence_ledger`, `harvest_record_evidence`, `record_attempt` | keep `probe/`, `analysis/EVIDENCE_LEDGER`, `analysis/SCORE_LEDGER` truthful |
| Ops | `ci`, `diag_tests`, `fetch_run_log` | tests + the log bridge (run logs live on a host outside the sandbox egress allowlist, so `fetch_run_log` re-commits them to the `diag/run-logs` branch) |

Key operational facts learned from the run history:

* **Shared Kaggle token across parallel sessions.** Multiple `arena/*` sessions
  dispatch the same workflows concurrently; Kaggle answers with HTTP 429 bursts.
  The downloader was hardened for this (9 attempts / 10 s base / 120 s cap,
  `Retry-After` honored, per-entry degradation instead of abort — PR #65).
* **Quota discipline.** 2026-12-08 burned all 5 slots re-confirming 33.6252; the
  guard now prevents that. As of the 2026-12-09T14:17Z probe the leaderboard is
  unchanged (record `35.60678`, Entangled Team) and no 2026-12-09 submissions are
  recorded.
* **Sandbox egress is allowlisted** to github/api.github.com + registries; all
  Kaggle traffic therefore happens *on Actions runners*, which is why every task in
  this repository is expressed as a workflow dispatch.

## 5. What the top-10 public code contains (the decisive harvest result)

`analysis/top10_manifest.json` (2026-12-08T18:05Z) + `analysis/ANALYSIS_REPORT.md`
+ `harvest/selection.json`, deduplicated by SHA-256:

* `invsqrt.kmb` — **1 unique artifact** (`19ac00a3612d…`) shared by 7 of 10 entries.
* `dqi.kmb` — **1 unique artifact** (two hashes at different times, same circuit).
* `dfthcsos` — **3 unique factorizations**, but only `738527f3287c…` (the one this
  repo already ships) is accuracy-feasible at the frontier; the other two belong to
  lower-scoring entries (21.3 / 33.29-class).
* Best *claimed* public score: **33.62524** (notebook titles — heuristic).

**Conclusion (measured, repeated across 4 independent harvests): the public code
frontier is a single portfolio, byte-identical to what this repository already
submits at 33.6252.** The teams above 34 — let alone the 35.60678 record — have
published no notebooks. There is nothing in the top-10 code to recombine into a
higher score; the download is a confirmation step, not a source of improvement.

## 6. Why the record (35.60678) is not reachable by repackaging

Three closure documents, each independently measured:

1. `RECORD_CEILING_PROOF_2026-12-08.md` — the `dfthcsos` one-norm lever (Λ 282→201)
   is closed: `E_gap`/`error_2` headroom is 5e-9 relative while the cheapest
   weight perturbation moves the residual by ~43%; the loader constraint pins
   `lambda_h2 ≥ 187` for any exact fit.
2. `MECHANISM_AUDIT_2026-12-08.md` + `KICKMIX_LAB.md` — `kickmix` exposes no
   Z-basis readout (`hmr` is X-basis only), so measurement-based dqi cleanup
   (≈half of `T=316,116`) and a classical decoder are both structurally closed.
3. `CAN_RECOMBINATION_BREAK_THE_RECORD.md` + `FRONTIER_STATUS_2026-12-08.md` —
   the public artifact space is `1 × 1 × 1`; the search space of recombinations
   is a single point (33.62521), i.e. exactly the incumbent.

The remaining paths are genuine research results: **dqi** −16% mean Toffoli at
`Q=900` (cheaper GF(2¹²) inverse), **dfthcsos** Λ 282→~205 with `error ≤ 0.0199`
(a better DF-THC factorization of FeMoCo), or **invsqrt** `Q: 36→30` at
`C≈1670` (fresh synthesis; `compact_probe` measured the family and found none
cheaper than the incumbent — `COMPACT_INVSQRT_VERDICT_2026-12-08.md`).

## 7. Where the frontier actually moved (local, unsent)

The `arena_solve` loop (portfolio cross-product search + official verification)
produced one strictly-better local archive on 2026-12-08 *after* the quota was
spent, never uploaded:

| Release | SHA-12 | Local worst-salt GM | Kaggle |
| :-- | :-- | ---: | :-- |
| `solve-f0585759e2f1` | `f0585759e2f1` | **33.62514367311312** | never submitted |
| `solve-4ad742159eb2` | `4ad742159eb2` | 33.62503052752747 | never submitted |
| incumbent (`arena-38c9c78a3a5d`) | `38c9c78a3a5d` | 33.62501924877879 | 33.6252 (verified) |

`f0585759e2f1` is the highest-scoring **verified-archive** candidate in the
repository (+0.00012 GM over the incumbent). It is the best available
`submission.zip` today and the correct thing for an always-submit pass to upload.

## 8. What this session executes (see PRs)

1. **PR #1 — this study.**
2. **PR #2 — top-10 re-harvest** via `download_top10.yml` dispatched on this
   branch (GitHub Actions performs all Kaggle I/O), with the fresh manifest and
   report analyzed and committed.
3. **PR #3 — build + always-submit** via `apex_submit.yml` on this branch:
   probe → top-10 harvest → optimize/verify → select the highest verified archive
   (fresh build or `solve-f0585759e2f1` fallback) → unconditional Kaggle upload with
   poll-to-terminal → Release + state commit. The PR records the real Kaggle score.

The requested `> 35.60678` is **not claimed** by this session unless a verified
Kaggle `COMPLETE` score says so; §5–§6 document why that would require a research
result that no public artifact or repo lever currently provides.
