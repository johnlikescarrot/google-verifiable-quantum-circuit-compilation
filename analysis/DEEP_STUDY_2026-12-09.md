# Deep study of `google-verifiable-quantum-circuit-compilation` — 2026-12-09

Scope: the whole repository (29 workflows, 40 source modules, 40 test modules), the
competition's official verifier tree, the ten highest-scoring public code entries, and
every measured artefact this repository has produced. Every number below is either
(a) a Kaggle result returned for a `COMPLETE` submission, (b) an official-verifier
output, or (c) a closed-form evaluation of the official cost functions
(`src/vqcc/score_model.py`, reproduced against the verifier to `<= 1.3e-6` relative).
Nothing in this document is a forecast presented as a score.

---

## 1. What the repository is

A three-stage, Actions-driven pipeline for one Kaggle competition, plus a large body of
negative results ("measured, not assumed") that constrain where a better score can come
from.

```text
.github/workflows (29)          src/vqcc (40 modules)                analysis/ (70+ notes)
  download_top10 ──► harvest ──► kaggle_client  ─┐
  build_and_optimize ─────────► optimizers/*     ├─► verifier_runner ─► submission.zip
  submit_and_sync ────────────► submission_guard ┘        │
  arena_solve / wide_harvest ─► portfolio_search ─────────┘
  truth_refresh ──────────────► ledger ◄── verified_archives ◄── GitHub Releases
```

| Layer | Modules | Responsibility |
| :--- | :--- | :--- |
| Ingest | `kaggle_client.py`, `harvest.py`, `dataset_fetch.py` *(new)* | Kaggle API with 429/`Retry-After` backoff, SHA-256 dedup, byte/disk budgets, per-kernel and per-dataset provenance |
| Discovery | `dataset_components.py` *(new)*, `portfolio_search.py`, `build_submission.py` | Turn files into addressable `invsqrt`/`dqi`/`dfthcsos` components, enumerate the cross-product |
| Optimisation | `optimizers/{invsqrt,dqi,dfthcsos}_opt.py` | Gate-level rewrites on `kickmix` circuits (ancilla compaction, CX commutation, rotation LP, weight refits) |
| Measurement | `verifier_runner.py`, `score_model.py`, `dfth_cost.py`, `metric_sensitivity.py` | Run the **official** verifiers under several salts; reproduce their costs in closed form |
| Decision | `select_submission.py`, `submission_guard.py`, `arena_submit.py`, `ledger.py`, `verified_archives.py` | Monotonic/quota gates, Kaggle upload + poll, evidence-classed score ledger |
| Research (negative results) | `gap_report.py`, `lambda_frontier.py`, `lambda_refit.py`, `dfth_lambda.py`, `compact_probe.py`, `frontier_search.py` | Bound every remaining lever, and record why it is or is not reachable |

### 1.1 The evidence discipline is the repository's real asset

`ledger.py` + `verified_archives.py` refuse to call anything a score unless a GitHub
Release carries both `submission.zip` **and** a passing `verification_summary.json` whose
`submission_zip_sha256` re-hashes to the archive. Consequently every historical claim is
tagged `verified` / `unverified` / `local_only` in `analysis/SCORE_LEDGER.md`. This study
keeps that convention: the only leaderboard number this account owns is **33.62520**.

---

## 2. The competition, stated exactly

Three benchmarks, each scored as `REF_COST / cost`, geometric mean over the three:

```text
GM = [ (2,076,774.2337 / C_invsqrt) * (24,439,463,583,672.93 / C_dqi)
       * (3,355,599,588.3155 / C_dfthcsos) ] ** (1/3)

C_invsqrt  = Q * (T_ccx + T_total / 4)
             T_total counts rotations at 0.56*log2(1/eps) + 5.3 T each,
             eps = pi * min_margin_units / 2**64 / n_rot

C_dqi      = R(eps_+) * Q**2 * T ,  R(eps) = ln2 / -ln(1/2 + 2*sqrt(eps))
             eps_+ = one-sided Clopper-Pearson at delta = 2**-128, 102,400 shots

C_dfthcsos = lambda_eff * T_total * Q_total ,  lambda_eff = sqrt(E_gap(2*Lambda - E_gap))
```

Hard gates (a violation scores `inf` / rejection): `eps_+ < 1/16`,
`error_1 < 0.020`, `error_2 < 0.020`, `E_gap > 3.914898`, `Lambda > 49`,
`Q_total <= 128` per angle circuit, and zero failed DQI shots.

Because `GM` is a product, `d(log GM)/d(log C_task) = -1/3` exactly for every task
(`score_model.marginal_gm`). One task moving is always worth a third of the log-gap.

### 2.1 Where this account actually stands (probe 2026-12-09T14:15:55Z)

| Rank | Team | Public score | Submitted |
| ---: | :--- | ---: | :--- |
| 1 | Entangled Team | **35.60678** | 2026-12-08T01:49Z |
| 2 | Z³C¹oherence | 35.51231 | 2026-12-08T07:17Z |
| 3 | Cat with 2 Qubits | 35.03188 | 2026-12-05T08:44Z |
| 4 | Strusia | 34.50487 | 2026-12-08T08:09Z |
| 5 | Quinn Gao | 34.16873 | 2026-12-06T16:49Z |
| — | **this account** | **33.62520** (ref `59526548`, COMPLETE) | 2026-12-08T04:27Z |

Gap: `35.60678 / 33.62520 = 1.05893x` in GM, i.e. the **cost product must shrink by
1.18741x (−15.78%)**; equivalently −5.57% on each of the three benchmarks, or −15.78% on
one. Verified quota state at probe time: **0 of 5** submissions used on 2026-12-09.

### 2.2 Per-task measured costs and binding constraints

| Task | Cost | REF/cost | Binding quantities | Exhausted levers |
| :--- | ---: | ---: | :--- | :--- |
| `invsqrt` | 60,127.79 | 34.539 | `Q=36`, 1,433 CCX + 33 rotations (235.8 of 1,670 TEQ) | rotation LP at equioscillation optimum (+4e-6); compact `Q=40` family is 22.7x worse (`COMPACT_PROBE.json`) |
| `dqi` | 3.0503e11 | 80.122 | `Q=900` (840 syndrome + 60 ancilla), `T=316,116` | `R` at the zero-failure Clopper-Pearson floor 1.19126; peak live ancillas 60/60, no renumbering headroom; Z-basis readout does not exist in `kickmix` |
| `dfthcsos` | 2.4426e8 | 13.738 | `T*Q = 5,212,350`, `lambda_eff = 46.8615` (`Lambda=282.425`, `E_gap` floor +8e-8) | `error_1=error_2=0.0199999999` at the 0.020 wall; `brot/J` at minimum; `H2_I` sweeps measured to raise `lambda_eff` |

Cross-check: `PYTHONPATH=src python -m vqcc.score_model --target 35.60678` reproduces the
GM to 1e-9 from those three numbers, and reproduces all three official costs from the
verifier's own measured counters to `<=1.3e-6` relative — so the arithmetic in this
document is the grader's arithmetic, not a model of it.

### 2.3 The `Lambda` lever, resolved

`Lambda = lambda_h1 + lambda_h2` with `lambda_h2 = 1/4 sum_x (|w_x|_1 + |H2_I,x|)^2`
carrying 95.1% of the one-norm (measured by `metric_sensitivity`, cross-checked at zero
relative error against `DFTHCModel.evaluate`). Collapsing `lambda_h2` needs
`Λ: 282.4 → 200.87` for the record, but every feasible direction measured on 2026-12-08
either raises `sum_x W_x^2` (which costs `d lambda_eff/d sum W^2 = -5.94` at the current
operating point, `past_vertex = False`) or breaks `error_1`. The proxy search's best
feasible candidate had `lambda_eff 50.0` — **worse** than the incumbent 46.86.
Conclusion recorded in `analysis/W_JOINT_LEVER_2026-12-08.md`: the remaining work is a
`W` refit (which lowers `lambda_h1` and `Lambda` together), not an `H2_I` sweep. That is
a research task measured in days of numerical work, not a packaging run.

---

## 3. What the ten highest-scoring public code entries contain

Fresh ingest (`download_top10.yml`, 2026-12-08T18:05Z) of the score-sorted code list,
with `excludeNonAccessedDatasources=true`:

| Rank | Entry | Claimed | Files | inv / dqi / dft |
| ---: | :--- | ---: | ---: | :--- |
| 1 | `evgendvorkin/google-quantum-ai-deep-eda-with-analogies` | 22.009 | — | EDA (no submission) |
| 2 | `dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction` | 21.377 | 2 | 1 / 1 / 1 |
| 3 | `areebbb/qai-trim-the-loader-tune-the-circuit-33-62524` | 33.62524 | 10 | 1 / 1 / 1 |
| 4 | `alexchilton/33-63-lb-which-circuits-survive-private-salt` | 33.62172 | 1 | 1 / 1 / 1 |
| 5 | `ozertuu/…-33-62524-sota-apex` | 33.62524 | 20 | 1 / 1 / 2 |
| 6 | `mzishran/…-stress-tested-chemistry-refit` | 33.62524 | 4 | 1 / 1 / 1 |
| 7 | `mizeroluckygall/…-guarded-dqi-refit` | 33.62524 | 4 | 1 / 1 / 1 |
| 8 | `ranjeet258/qcc-final-verified-v31` | 33.62524 | — | 1 / 1 / 1 |
| 9 | `ghazarosbarseghyan91/vqcc-eda-errors-ablation-explainability-etc` | 33.29009 | 0 | none |
| 10 | `goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62524` | 33.530 | — | 1 / 1 / 1 |

Deduplicated by SHA-256 the public corpus is **one** `invsqrt` (`19ac00a3612d…`, `Q=36`,
35,426 ops), **one** `dqi` family (`0af13d330e75…`, `Q=900`, 1,014.6 MB) and **three**
`dfthcsos` factorizations. The best element of a `1 x 1 x 3` space is the archive this
account already ships at `33.62520/33.62521`. **The public *code* frontier is exhausted by
construction** — no ranking of it can cross 35.6, and every previous session's collapse to
33.625 is the same arithmetic.

---

## 4. The gap this study found: dataset-published circuits were invisible

Public **code** (notebooks) is one publication channel. The other is public **datasets**,
and this is where multi-gigabyte circuit atlases live. Reading the ingest and ranking code
side by side shows three independent reasons those never entered the search:

| # | Defect (before this branch) | Consequence |
| ---: | :--- | :--- |
| 1 | `portfolio_search.collect_components` scanned only `downloads/harvest` and `downloads/top10` — never `downloads/datasets` | every dataset component downloaded was discarded before ranking |
| 2 | Dataset members are `dqi.kmb.xz`, `invsqrt.kmb.xz` | no `lzma`/`.xz` support anywhere in `src/vqcc` → unreadable even if scanned |
| 3 | Flat, prefixed dfthcsos families (`dfthcsos__submission.npz` + `dfthcsos__angle_k_<k>.kmb`) | `_group_dfthcsos` required a `dfthcsos/` directory with canonical names → family never grouped |
| 4 | `DEFAULT_MAX_SOURCE_BYTES = 1.5 GiB`, `max_aux_seconds = 180` | the four largest atlases were recorded as `skipped_budget` / `skipped_time_budget` (e.g. `prvsiyan/vqcc-verified-best-of-circuits-1106a`, 6.45 GB) |

What the previously-ignored sources are, from the committed manifest:

| Dataset | Bytes | Status in the last harvest |
| :--- | ---: | :--- |
| `evgendvorkin/proba-2` | 1.02 GB | downloaded, ignored by the ranker |
| `heliosli/qcc-circuits-live` | 26.9 MB | downloaded (`dqi.kmb.xz`), ignored |
| `maoxin123/qcc-dqi-392k-toffoli-decoder` | 11.3 MB | downloaded (`dqi.kmb.xz`), ignored |
| `syed3000/vqcc-own-circuit-portfolio` | 1.07 GB | `skipped_time_budget` at 180 s |
| `prvsiyan/vqcc-verified-best-of-circuits-1106a` | 6.45 GB | `skipped_budget` (per-source cap) |

This is the only *structural* search-space expansion left that needs no new circuit
synthesis: the DQI cost is `R * Q^2 * T`, so a single atlas `dqi` with `Q = 864` instead
of 900 would be worth `(900/864)^(2/3) = +2.75%` GM (≈ `34.55`), and `Q = 840` would be
`+4.66%` (≈ `35.19`) — with a dfthcsos `T*Q` or `Lambda` improvement on top of that being
enough to cross. Whether such a component exists is a measurement, not an assumption, and
it is now measurable.

### 4.1 What this branch changes

* `src/vqcc/dataset_components.py` *(new)* — canonicalises dataset member names onto the
  four names the submission format accepts, groups flat `dfthcsos__` families by prefix
  (so two atlases in one directory never merge), and inflates `.xz` members lazily under a
  byte cap and a free-disk guard.
* `src/vqcc/dataset_fetch.py` *(new)* — fetch an explicit list of dataset refs with a
  per-source and total byte budget and a receipt (`analysis/DATASET_FETCH.json`), instead
  of inheriting the 1.5 GiB / 180 s guards meant for opportunistic side downloads.
* `src/vqcc/portfolio_search.py` — new `--extra-root` (repeatable, defaults to
  `downloads/datasets` + `downloads/kernels`), canonical name normalisation at staging
  time, `--max-xz-mb` guard. The cross-product now spans every published component.
* `.github/workflows/wide_harvest.yml` *(new)* — probe → essentials → kernel harvest →
  dataset fetch → union ranking with the official verifiers across
  `"" / private-1 / private-2` → gated submission of the best fully verified archive.
* `tests/test_dataset_components.py` — 20 tests pinning name mapping, family separation,
  `.xz` guards and canonical staging (32 pass together with `test_portfolio_search.py`).

---

## 4.2 Second blocker: the Kaggle token stopped authenticating

Runs [48322557816](https://github.com/johnlikescarrot/google-verifiable-quantum-circuit-compilation/actions/runs/48322557816)
and 48323956769 die at the first Kaggle call with, verbatim:

```text
Authentication required to call the Kaggle API.
```

The secret exists (Actions prints `KAGGLE_API_TOKEN: ***`) but Kaggle rejects the
value, so competition-file downloads, top-kernel harvests, dataset fetches and
uploads all fail today. `analysis/KAGGLE_AUTH_BLOCKER_2026-12-09.md` records the
scope, the evidence and the one-line fix (regenerate the token, `gh secret set
KAGGLE_API_TOKEN`). It also records what still works without it: GitHub Release
selection, layout validation, canonical archive staging, and republishing
`submission.zip` — which is what `signoff_best_archive.yml` does.

## 5. Execution log for this session (2026-12-09)

| Step | Run / ref | Result |
| :--- | :--- | :--- |
| Read-only probe | `probe_kaggle.yml` 48321616364 | leaderboard 35.60678 / 35.51231 / 35.03188; own best 33.62520 (ref 59526548); 2026-12-09 quota untouched |
| Top-10 code ingest | `download_top10.yml` 48321660379 | see §3 — the code frontier re-deduplicates to the same portfolio |
| Wide harvest (datasets + kernels) | `wide_harvest.yml` 48322557816 / 48323956769 | **blocked**: Kaggle rejects the stored token (see §4.2); the workflow now retries four times and falls back to the `verifier-bundle` Release for the verifier tree |
| Best-archive sign-off | `signoff_best_archive.yml` (dispatched on this branch) | selects the highest passing local GM Release, validates layout, re-verifies when the bundle is cached, republishes `submission.zip` as `submission-<sha12>`, then attempts the upload and logs Kaggle's answer |

## 6. Honest assessment against the 35.60678 target

1. **No public code artefact can reach it.** Proven by deduplication (§3) and by the
   score arithmetic (§2.1): the best public portfolio *is* this account's portfolio.
2. **No in-repo optimiser can reach it.** Every lever is either at a hard acceptance
   floor (`R`, `error_1/2`, `E_gap`, `brot/J`) or measured to be negative
   (`compact invsqrt` 22.7x worse, `H2_I` sweeps worsening `lambda_eff`).
3. **The one unexplored search space is dataset-published components** (§4). Its upside is
   real but *improvement-shaped*, not record-shaped: a `Q=864` dqi is +2.8%, a `Q=840` dqi
   is +4.7%, and only the simultaneous dqi **and** dfthcsos gains cross 35.60678.
4. Therefore the archive this session submits is the **highest fully verified** one
   available, and its Kaggle score is reported as measured. If it is still ≈33.625, the
   gap to the record is stated as `+5.89%` GM / `1.187x` cost product, with the three
   concrete research requirements that would close it (§2.2), not as an achieved record.

## 7. PR ledger for this session

| PR | Content | Archive it produces | Score |
| ---: | :--- | :--- | :--- |
| #1 | Study + dataset-component tooling + tests + `wide_harvest.yml` | none (tooling only) | — |
| #2 | First `wide_harvest` result: ranking over datasets ∪ kernels, verified archive, Release `wide-<sha12>` | `submission.zip` (sha256 in the Release) | Kaggle score in `state/best_submission.json` |

Merges are ordered by the *verified* score of the archive each PR produces (tooling first,
because it produces none); the table is updated as runs land, so it stays the ordering,
not a narrative.
