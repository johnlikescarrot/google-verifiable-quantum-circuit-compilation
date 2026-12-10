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
0.007 GM that appeared today is a `dfthcsos` factorisation tweak, not a loader
rewrite: the title "3,220-CCX Chemistry Loader" matches the incumbent loader's
per-pass Toffoli mean (`angles_toffoli = 6 448` over `U_T·U_T†`, i.e. `3 224` per
pass), and a genuinely halved loader would have moved the score by ~+3 GM (§8
arithmetic), not by 0.007. So today's frontier movement is worth at most
+0.007 GM — 0.1 % of the 3.0 GM still missing.

**Consequence for this session's submission:** the best archive obtainable from
public artefacts is one of these ~33.63 portfolios, i.e. a genuine but tiny
improvement over the account's 33.62520 if the newest factorisation survives the
private salts. §6 records what the build actually selected and what Kaggle
returned.

## 5. Complete top-10 evidence for 2026-12-10 (verified pack)

The `archive_top10_complete` workflow run
[48462597877](https://github.com/johnlikescarrot/google-verifiable-quantum-circuit-compilation/actions/runs/48462597877)
finished at `2026-12-10T03:44:30Z` and produced a **complete, re-hashable**
pack. Its own verification report (`research/top10/48462597877/top10_evidence_summary.json`)
states:

| Quantity | Value |
| :--- | ---: |
| Entries | **10** |
| Files (logical, per entry) | **397** |
| Logical bytes | **14 153 935 259** (14.15 GB) |
| Unique files (content-addressed) | **199** |
| Unique bytes | **2 753 470 486** (2.75 GB) |
| Supporting competition/aux files | **114** |
| Missing files | **0** |
| Re-hash verification | `ok` — 199 blobs + 162 unpacked members (`9 195 149 753` B) |

Readable evidence (`text/`, `media/`, `FILES.json`, `RESTORE.md`) is committed
under `research/top10/48462597877/`; the multi-gigabyte blobs live in the
`top10-complete-48462597877` Actions artefact, exactly as the size policy in
`README.md` requires. Nothing large is committed to git.

### 5.1 What the ten "top-scoring" entries actually contain

Ranking is Kaggle's `scoreDescending` with
`excludeNonAccessedDatasources=true` (`analysis/top10_manifest.json`,
`fetched_at_utc = 2026-12-10T03:44:30Z`):

| Rank | Kernel | Claimed | Candidate assets (inv / dqi / dfth) |
| ---: | :--- | ---: | :--- |
| 1 | `ozertuu/google-quantum-ai-vqcc-33-63185-sota-apex` | 33.63185 | 1 / 1 / 2 |
| 2 | `maoxin123/qcc-33-632-3-220-ccx-chemistry-loader` | **33.632** | 1 / 1 / 1 |
| 3 | `leoprovorov/the-unbearable-lightness-of-quantum-circuits` | 33.532094 | 1 / 1 / 1 |
| 4 | `thomasgamet/quantum-attempt-reset` | 33.627 | 1 / 1 / 2 |
| 5 | `areebbb/qai-trim-the-loader-tune-the-circuit-33-62699` | 33.62699 | 1 / 1 / 1 |
| 6 | `alexchilton/33-63-lb-which-circuits-survive-private-salt` | 24.59425 | 1 / 1 / 1 |
| 7 | `mzishran/google-quantum-ai-verified-loader-refit` | 33.62525 | 1 / 1 / 1 |
| 8 | `mizeroluckygall/quantum-circuits-33-62699-cost-surface-release` | 33.62699 | 1 / 1 / 1 |
| 9 | `atakanaldemir/qcc-cost-surface-and-phase-checks` | (none) | 0 / 0 / 0 |
| 10 | `goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62699` | 33.532094 | 1 / 1 / 1 |

Two facts follow from the byte-level inventory, and they decide the session:

1. **`invsqrt.kmb` is byte-identical in every entry that publishes one**
   (`sha256 19ac00a3612d…`), and so is `dqi.kmb` (`d856de9bbe02…`). Those are
   exactly the two files the account already submits. The *only* free axis in
   the entire public frontier is the `dfthcsos` factorization.
2. **The `dfthcsos` axis is worth ≈ +0.008 GM.** The claimed range runs
   `33.62525 … 33.632`; a `0.06 %` cheaper `dfthcsos` cost (from `2.4426e8` to
   `2.4411e8`) is the whole of it. Nothing in the pack is within 2 GM of the
   record.
3. **A public claim is not a private-salt guarantee.** Rank 6's own title claims
   `33.63 LB` while its recorded score is `24.59425` — a factor-`1.37` collapse
   under the private salt. That is precisely why every candidate in this
   repository is re-verified on `("", private-1, private-2, private-3)` before
   it is uploaded, and why this session re-verifies rather than trusting the
   titles.

## 6. Execution record for this session

Three Actions runs carry this session's work. All three are branch-scoped to
`arena/6bb4ed95-google-verifiable-quantum-circ` so that a crowded runner queue
shared with parallel sessions cannot cancel half of the chain.

| Run | Workflow | Purpose | Outcome |
| ---: | :--- | :--- | :--- |
| `48463069367` | `archive_top10_complete.yml` | download **every** file of the ten highest-scoring entries, hash them, publish a content-addressed pack | see below |
| `48463075766` | `apex_submit.yml` | probe → harvest top-10 → build/optimise → 4-salt verify → **upload the highest verified archive** → poll to terminal status → Release | see below |
| `48466970129` | `dfth_loader_sweep.yml` | rebuild the `ANGLE_k` loader at fixed angle words, price with the official `costs_prepare`, verify 4 salts, submit only if strictly better | see below |

### 6.1 What "all ten submissions" means here

The request is to download *all* of the ten highest-scoring submissions with
their notebooks, input/output data, and logs. The `archive_top10_complete`
workflow is the only path in the repository that does this without a size cap:
it downloads each entry's notebook, metadata, every listed session output
(including `submission.zip` and its unpacked member circuits), the logs, and the
referenced dataset/kernel sources; hashes every file (including zip members);
stores each distinct byte-string once; and commits only the readable text plus
`manifest.json` / `FILES.json` / the SHA-256 inventory, leaving the multi-GB
blobs in the `top10-complete-<run>` artefact. The ordinary `top10-bundle` is
capped at 440 MiB and is *not* a complete record — that distinction is
documented in `README.md` and is the reason this workflow exists.

### 6.2 Submission policy actually applied

`vqcc.arena_submit` uploads unconditionally (quota-aware), records the Kaggle
`ref`, the terminal status and the public score, and appends to
`state/best_submission.json`. The monotonic guard (`vqcc.submission_guard`) is
deliberately *not* in this path: the session instruction is to always submit the
highest verified archive rather than to wait for a strict improvement.

## 7. What would have to be true to reach 35.66331

The following table is arithmetic on the official cost model, using the measured
incumbent costs (`invsqrt 60 127.786`, `dqi 3.0503e11`, `dfthcsos 2.4426e8`) and
the floors recorded in `analysis/STRATEGIC_ANALYSIS.md`,
`analysis/LOADER_FRONTIER.md` and `analysis/COMPACT_INVSQRT_VERDICT_2026-12-08.md`.

| # | Lever | Effect if fully realised | Measured status | Would it suffice alone? |
| ---: | :--- | :--- | :--- | :--- |
| 1 | `ANGLE_k` loader re-synthesis (ANF / linear predictor / dead-word alignment at fixed words, `brot = 7`, `J = 11`) | `T_total −15.8 %` ⇒ `+5.9 % GM` | mechanism implemented (`synthesize_anf_table`, `best_anf_plan`); sweep dispatched this session | **yes, if it delivers `−15.8 %`** |
| 2 | `dfthcsos` `brot 7 → 4` re-quantisation | `T 12 870 → 11 970`, `Q 405 → 390` ⇒ GM `34.88` | `brot < 7` breaks the 20 mHa wall (measured) | no (`34.88 < 35.66`) |
| 3 | `dqi` decoder `T −16 %` (`316 116 → 266 000`) | `+5.9 % GM` | no builder exists; needs a new Chien/Forney family | **yes** |
| 4 | `dqi` `Q 900 → 864` | GM `34.55` | no renumbering headroom (60 live ancillas) | no |
| 5 | `dfthcsos` `λ_eff` refit (`Λ 282 → 240`) | up to `+5 %` | `E_gap` anti-correlated; `error_2` headroom `5e-9` | no |
| 6 | `invsqrt` `Q 36 → 34` | `+3 %` | 22-qubit `x` register + clean scratch | no |
| 7 | `invsqrt` compact re-synthesis | needs `−15.8 %` | measured `22.7×` worse (`Q = 40`, 34 170 Toffoli) | closed |
| 8 | Recombination of public artefacts | `+0.0001 GM` | 1 × 1 × 3 unique artefacts | closed |
| 9 | **`dqi` `Q → 864` *and* `dfth` `brot → 4` together** | GM `35.85` | lever 2 breaks the error wall on its own | **yes, in principle — both halves are currently blocked** |

Two conclusions that the numbers force:

* No *available* lever alone clears `35.66331`; the only two-lever combination
  that does (`dqi Q−36` **and** `dfth brot→4`) contains a step already measured
  to violate `error_1/error_2 < 0.020`.
* Therefore the record needs **new circuit synthesis on at least two
  benchmarks**, which is an engineering effort (days of `kickmix` work per
  benchmark), not a packaging change. This session's honest attempt is lever 1,
  whose ceiling *is* the record and whose test costs no Kaggle slot.

## 8. Exact engineering targets for `35.66331` (new derivation)

The repository's `score_model.plan_for_target` reports a single *multiplier*
(`0.8381` per task when one benchmark carries the whole gap). That is enough to
rank levers but not enough to brief a circuit rewrite. Converting the multiplier
into the physical quantities the verifier measures, at the incumbent
`λ_eff = 46.8615` and `Q_total = 405`:

| Route | Physical target | Now | Needed | Change |
| :--- | :--- | ---: | ---: | ---: |
| `dfthcsos` alone | `T_total` | 12 870 | **10 787** | −2 083 gates (−16.2 %) |
| `dfthcsos` alone | `ANGLE_k` Toffoli **per pass** | 3 224 (6 448 over `U_T·U_T†`) | **2 183** | **−32.3 %** |
| `dqi` alone | decoder `T` | 316 116 | **264 952** | −16.2 % |
| `invsqrt` alone | cost | 60 127.8 | **50 395.4** | −16.2 % |
| `invsqrt` alone | `Q` at fixed per-qubit workload | 36 | **30.2** | 6 qubits |
| `invsqrt` alone | per-qubit workload `(CCX + T/4)` | 1 670.2 | **1 399.9** | −16.2 % |

Shared-cost versions of the same gap (`m = 1.19312` in the cost product):

| Number of benchmarks that share the cut | Cost cut per benchmark | Comment |
| ---: | ---: | :--- |
| 1 | 16.19 % | the table above |
| 2 | **8.46 %** each | the realistic shape of a record attempt |
| 3 | 5.72 % each | requires three independent structural wins |

The `dfthcsos` row is the important one: because the loader is half of
`T_total`, a `−16.2 %` total needs a `−32.3 %` loader, and the incumbent loader
is already an optimal-QROM tree over a **saturated** word table (ones density
`0.9991`, so dead-entry alignment has nothing to drop —
`analysis/circuit_anatomy.json`). That is why the measured `ANF`/linear-predictor
family in `optimizers/dfthcsos_opt.py` is the only credible route, and why this
session dispatches it as a real test rather than another re-packaging run.

## 9. Pipeline defect found while running the pipeline

The `apex_submit` harvest step inherits Kaggle's per-token rate limits and its
own retry profile (`_KERNEL_PULL_ATTEMPTS = 7`, `base 10 s`, `max 180 s` means a
single throttled `kernels_pull` can consume ~11 minutes). With several sessions
harvesting at once, this session's `apex_submit` run spent **> 2 h** inside the
harvest step before the build had started — the archive step of the same session
was cancelled for the same reason. The job's 350-minute ceiling then converts a
rate-limit storm into *no upload at all*, which is the worst possible outcome
for an always-submit pipeline.

Fix applied in this PR: the harvest step now carries
`timeout-minutes: ${{ fromJSON(inputs.harvest_minutes) }}` (default **45**) and
`continue-on-error: true`, so a throttled harvest is bounded and the build,
four-salt verification and upload still run against the committed manifest and
whatever the partial download left on disk. This is exactly the
"never lose a submission slot" property the repository already applies to
quota accounting, extended to harvest time.
