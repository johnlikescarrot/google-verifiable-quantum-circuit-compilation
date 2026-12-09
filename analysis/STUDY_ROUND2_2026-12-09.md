# In-depth repository study — round 2 (2026-12-09)

Scope: the **whole** repository at commit `3241a15` (519 commits, 33 Actions
workflows, 47 source modules, 43 test modules, 55 analysis notes), the
competition's official verifier tree, the ten highest-scoring public code
entries (`sortBy=scoreDescending`, `excludeNonAccessedDatasources=true`,
`competitionId=161954`), and every measured artefact this repository has ever
produced. Companion documents: `analysis/DEEP_STUDY_2026-12-09.md` (pipeline and
frontier), `analysis/STUDY_2026-12-09.md` (dedup of the public corpus),
`analysis/REPO_STUDY_2026-12-09.md` (lever-by-lever closure).

Every number is one of: (a) a Kaggle score returned for a `COMPLETE`
submission, (b) an output of the **official** verifier, or (c) a closed-form
evaluation of the official cost functions (`src/vqcc/score_model.py`, exact
against the verifier to `<= 1.3e-6` relative). Nothing here is a forecast
presented as a score.

---

## 1. What the repository is — a study, not just a pipeline

The repository is a research instrument around one Kaggle Featured competition.
Its most valuable asset is not the packer; it is the **evidence discipline**:
`analysis/SCORE_LEDGER.md` and `src/vqcc/ledger.py` classify every historical
claim as `verified` / `unverified` / `local_only`, and only a Kaggle
`COMPLETE` score whose archive SHA-12 is published in a GitHub Release with a
readable `verification_summary.json` is allowed to be compared with the
leaderboard.

```text
.github/workflows (33)        src/vqcc (47 modules, 28.3k LOC)      analysis (55 notes)
  probe_kaggle          ──►  kaggle_client ──► harvest        ─┐
  top10_ingest (new)    ──►  top10_ingest                     ├─► analysis/top10_entries/
  download_top10        ──►  analyze_entries ─────────────────┘
  arena_solve           ──►  portfolio_search ──► verifier_runner ──► submission.zip
  wide_harvest          ──►  dataset_fetch ──► dataset_components ─┘
  apex_submit / record_attempt / submit_*  ──► arena_submit ──► Kaggle (poll to COMPLETE)
  truth_refresh         ──►  ledger ◄── verified_archives ◄── GitHub Releases
```

| Layer | Modules | Responsibility |
| :--- | :--- | :--- |
| Ingest | `kaggle_client`, `harvest`, `dataset_fetch`, **`top10_ingest`** | Kaggle REST/SDK with 429 `Retry-After` backoff, SHA-256 dedup, byte/disk budgets, per-kernel **and** per-file provenance. `top10_ingest` is the new piece: it turns the per-kernel download tree into a git-committable text snapshot (notebooks, run logs, small input/output receipts) so the study is readable without a runner. |
| Discovery | `dataset_components`, `portfolio_search`, `build_submission` | Addressable `invsqrt`/`dqi`/`dfthcsos` components (including `__`-prefixed and `.xz` dataset dialects), cross-product enumeration |
| Optimisation | `optimizers/{invsqrt,dqi,dfthcsos}_opt` | Ancilla compaction, CX commutation, rotation LP, weight refits on `kickmix` circuits |
| Measurement | `verifier_runner`, `score_model`, `dfth_cost`, `metric_sensitivity` | Multi-salt official verification; closed-form reproduction of every official cost |
| Decision | `select_submission`, `submission_guard`, `arena_submit`, `ledger`, `verified_archives`, `release_picker` | Monotonic/quota gates, upload + poll, evidence-classed ledger |
| Negative results | `gap_report`, `lambda_frontier`, `lambda_refit`, `dfth_lambda`, `compact_probe`, `frontier_search`, `frontier_study` | Bound each remaining lever and record **why** it is or is not reachable |

The negative-result modules are the reason this repository is trustworthy: each
one is a falsifiable measurement (Sections 5–7).

---

## 2. The competition, stated exactly

Three benchmarks; each task scores `REF_COST / cost`, and the leaderboard is the
geometric mean over the three.

```text
GM = [ (2,076,774.2337 / C_invsqrt) * (24,439,463,583,672.93 / C_dqi)
       * (3,355,599,588.3155 / C_dfthcsos) ] ** (1/3)

C_invsqrt  = Q * (T_ccx + T_total / 4)
             rotations cost 0.56*log2(1/eps) + 5.3 T each,
             eps = pi * min_margin_units / 2**64 / n_rot

C_dqi      = R(eps_+) * Q**2 * T ,  R(eps) = ln2 / -ln(1/2 + 2*sqrt(eps))
             eps_+ = one-sided Clopper-Pearson upper bound, delta = 2**-128,
                     102,400 shots

C_dfthcsos = lambda_eff * T_total * Q_total ,
             lambda_eff = sqrt(E_gap * (2*Lambda - E_gap))
```

Hard acceptance gates (a violation rejects the task): `eps_+ < 1/16`,
**zero** failed DQI shots is optimal, `error_1 < 0.020`, `error_2 < 0.020`,
`E_gap > 3.914898`, `Lambda > 49.0`, `Q_total <= 128` per angle circuit.

Because `GM` is a product, `d(log GM)/d(log C_task) = -1/3` **exactly** for every
task (`score_model.marginal_gm`). One benchmark moving is always worth a third of
the log-gap, so the three tasks are interchangeable in log space and a `-15.78%`
cut on **one** task equals `-5.57%` on all three.

Reproduction (offline, no `kickmix`):

```console
$ PYTHONPATH=src python -m vqcc.score_model --target 35.60678
base GM 33.62496   multiplier 1.05894   product cut 1.18744
invsqrt : 60,127.8  -> 50,636.3  (x0.84215)   i.e. Q=36 needs C 1670 -> 1406.6
dqi     : 3.05027e11 -> 2.56877e11 (x0.84215) i.e. Q 900 -> 825.9 at fixed T
dfthcsos: 2.4426e8   -> 2.0570e8  (x0.84215)  i.e. lambda_eff 46.86 -> 39.46
```

---

## 3. Where this account stands (probe 2026-12-09T14:17:52Z)

| Rank | Team | Public score | Submitted |
| ---: | :--- | ---: | :--- |
| 1 | Entangled Team | **35.60678** | 2026-12-08T01:49Z |
| 2 | Z³C¹oherence | 35.51231 | 2026-12-08T07:17Z |
| 3 | Cat with 2 Qubits | 35.03188 | 2026-12-05T08:44Z |
| 4 | Strusia | 34.50487 | 2026-12-08T08:09Z |
| 5 | Quinn Gao | 34.16873 | 2026-12-06T16:49Z |
| — | **this account** | **33.62520** (ref `59526548`, `COMPLETE`) | 2026-12-08T04:27Z |

Gap: `35.60678 / 33.62520 = 1.05893x` in GM, i.e. the **cost product must fall by
1.18744x (−15.78%)**. Local multi-salt evidence for the same archive:
`arena-38c9c78a3a5d`, worst-salt GM `33.62501925`, 4/4 salts PASS.

Per-task measured costs and the constraint that binds each:

| Task | Cost | REF/cost | `Q` | Binding quantity | Status of every lever |
| :--- | ---: | ---: | ---: | :--- | :--- |
| `invsqrt` | 60,127.79 | 34.539 | 36 | 1,433 CCX + 33 rotations (235.8 of 1,670 TEQ) | rotation LP at equioscillation (+4e-6); compact `Q=40` family **measured 22.7x worse** (`COMPACT_PROBE.json`) |
| `dqi` | 3.0503e11 | 80.122 | 900 | `T=316,116`; `R` at the zero-failure floor 1.19126 | peak live ancillas 60/60; no Z-basis readout in `kickmix`, so no measurement-based decoder |
| `dfthcsos` | 2.4426e8 | 13.738 | 405 | `T*Q = 5,212,350`; `lambda_eff = 46.8615` (`Lambda=282.425`, `E_gap` floor +8e-8) | `error_1=error_2=0.0199999999` at the 0.020 wall; `brot/J` at minimum; `H2_I` sweeps measured to *raise* `lambda_eff` |

---

## 4. What the ten highest-scoring entries actually contain

Fresh ingest of the score-sorted code list. The **claim** ranking and the
**measured** ranking are different objects, and the corpus is heavily
deduplicated by SHA-256:

| Rank | Entry | Claimed | Outputs | Unique components (inv / dqi / dft) |
| ---: | :--- | ---: | :--- | :--- |
| 1 | `evgendvorkin/google-quantum-ai-deep-eda-with-analogies` | 22.00900 | ok | 1 / 1 / 1 |
| 2 | `dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction` | 21.37712 | ok | 1 / 1 / 1 |
| 3 | `areebbb/qai-trim-the-loader-tune-the-circuit-33-62524` | 33.62524 | ok | 1 / 1 / 1 |
| 4 | `alexchilton/33-63-lb-which-circuits-survive-private-salt` | 33.62172 | ok | 1 / 1 / 1 |
| 5 | `ozertuu/google-quantum-ai-vqcc-33-62524-sota-apex` | 33.62524 | ok | 1 / 1 / 2 |
| 6 | `mzishran/google-quantum-ai-stress-tested-chemistry-refit` | 33.62524 | ok | 0 / 0 / 0 |
| 7 | `mizeroluckygall/quantum-circuits-33-62524-guarded-dqi-refit` | 33.62524 | ok | 0 / 0 / 0 |
| 8 | `ranjeet258/qcc-final-verified-v31` | 33.62524 | ok | 0 / 0 / 0 |
| 9 | `ghazarosbarseghyan91/vqcc-eda-errors-ablation-explainability-etc` | 33.29009 | ok | 1 / 1 / 1 |
| 10 | `goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62524` | 33.53035 | ok | 1 / 1 / 1 |

Deduplicating 150 downloaded artifacts leaves **1 unique `invsqrt`
(`19ac00a3612d…`), 1 unique `dqi` (`d856de9bbe02…`), and 3 byte-level
`dfthcsos` re-draws**. The measured spread of the six viable `dfthcsos`
families is `1.8e-5` relative — pure draw luck on an identical circuit
(`FRONTIER_ANALYSIS_2026-12-08.md` §2–3). The combinatorial space is therefore
`2 × 3 × 5 = 30` nominal portfolios whose *measured* range is `0.0001` in GM.

Two consequences the repository records explicitly:

1. **The public corpus is one portfolio with cosmetic byte differences.** No
   recombination of it reaches `35.60678`; the best measured triple is
   `c24e7dbf / 6f292c66 / 2324e5f4 → GM 33.6251`, i.e. parity with this
   account's own archive.
2. **A public code entry's *claim* is not a measurement.** Six of the ten
   titles advertise `33.62524`, which is inside the *public*-board noise band of
   the same single portfolio; the two entries at the top of the *claim* list
   (22.009, 21.377) are worse circuits. So "top-10 by score" is not "top-10 by
   circuit" — the harvest is a corpus to verify, not a leaderboard.

Raw material for reading the entries directly (new this round):
`analysis/top10_entries/` — notebooks (`.ipynb` + flattened `.py`), run logs,
`kernel-metadata.json`, small input/output receipts, and a hash manifest of the
portfolio binaries. Produced by `python -m vqcc.top10_ingest` inside the
`Top-10 Ingest (contents into git)` workflow, which downloads exactly the ten
entries the URL in the request points at.

---

## 5. Every lever, and what falsified it

The repository's central result is a **closed** frontier. Each line below is a
measurement, not an argument.

| # | Lever | Claim it would buy | Measurement that closed it |
| ---: | :--- | :--- | :--- |
| 1 | `invsqrt` qubit compaction (`Q 36 → ~24`) | up to +14.5% GM (§5 of `GAP_TO_RECORD_2026-12-07.md`) | `compact_probe`: the family builds at `Q=40` with **34,170** Toffolis — `22.73x` the frontier's static cost (`COMPACT_PROBE.json`) |
| 2 | `invsqrt` rotation resynthesis | LP optimum | minimax LP at equioscillation, gain `4e-6` (`COMPACT_INVSQRT_VERDICT`) |
| 3 | `dqi` repetition factor `R(eps_+)` | −? | zero-failure Clopper-Pearson floor `1.19126`; **every** added failure raises `R` (corrected in `FRONTIER_ANALYSIS` §6) |
| 4 | `dqi` classical/free decoder | `T → 0` | `kickmix` has **no** Z-basis quantum→classical readout; `hmr` is X-basis. Measured from the binding docs (`MECHANISM_AUDIT`, `KICKMIX_LAB`) |
| 5 | `dqi` qubit count `900 → 830` | *is* the whole record (`GAP_ARITHMETIC`) | peak live ancillas `60/60`; `900` is layout (840 protected syndrome qubits), needs a re-scheduled decoder — not built |
| 6 | `dfthcsos` `H2_I` / `W` knob (`Lambda 282 → 201`) | −28.9% `Lambda` alone = the record (`LAMBDA_LEVER`) | `E_gap` has `8e-8` slack; a sign flip moves `error_2` by 43–46% against `5e-9` headroom; `H2_I = alpha s` best feasible point is `lambda_eff 67.6` (**worse**); the `W` refit that would work is a days-long re-solve (`RECORD_CEILING_PROOF`, `W_JOINT_LEVER`) |
| 7 | `dfthcsos` `brot` re-quantisation (`7 → 4`) | ≈ +3% GM (`FRONTIER_ANALYSIS` §5) | cheaper `T`/`Q`, but `brot < 7` changes the recovered angle words, which the official verifier rejects as a word mismatch (`FRONTIER_STATUS` §3). Swept in `arena_solve --brot-sweep` |
| 8 | `dfthcsos` smaller shape `(R,B,C)` | −53% volume at `(9,105,45)` (`dfth_feasibility`) | `error_1 ≈ 0.094` — 4.7x over the 0.020 wall, from both cold and warm starts |
| 9 | public-corpus recombination | a better portfolio | 30 portfolios span `0.0001` GM (`FRONTIER_ANALYSIS` §2) |
| 10 | dataset-published circuits (`wide_harvest`) | untapped atlases | this round's live test (Section 8) — first time the ranker sees dataset components (`dataset_components.py`, merged as PR #114) |

Read together: every *cheap* lever is measured shut, and the three surviving
paths all require a genuinely new circuit family:

1. **`dqi`** a decoder at `≈0.84 × 316,116 ≈ 266,000` mean Toffolis at `Q=900`
   (the Chien/Forney loop runs 4,095 times at ≈77 Toffolis; a cheaper
   GF(2¹²) inverse or a denominator-free phase formulation), or `Q → 826` at
   fixed `T`.
2. **`dfthcsos`** a factorisation with `Lambda ≈ 199–240` at
   `error_1, error_2 <= 0.0199` (i.e. `lambda_eff ≈ 39.5`).
3. **`invsqrt`** `Q 36 → 30` at fixed `C ≈ 1670`, or `C → 1407` at `Q=36`.

---

## 6. Control plane — why the automation itself is part of the study

The repository is shared by many parallel sessions, and that is a real
constraint, not a footnote:

| Failure mode | Evidence | Mitigation now in the tree |
| :--- | :--- | :--- |
| Kaggle `HTTP 429` on burst download | `analysis/DOWNLOAD_DIAG.txt`, `HARVEST_2026-12-08.md` | `KAGGLE_DATA_RETRY` (9 attempts, 10 s base, 120 s cap, `Retry-After` honoured), 5 s inter-kernel spacing, per-entry degradation |
| One kernel's rate limit kills the whole harvest | `output_status = listing_error` entries | entry kept with `output_error`; notebook + metadata preserved |
| A shared concurrency group cancels sibling runs | `record_attempt.yml` header (run `47982335169` cancelled in 2 min) | per-ref concurrency groups (`record-attempt-<ref>`, `apex-submit-<ref>`, `top10-ingest-<ref>`) |
| A *partial* competition cache looks warm | PR #107 | essentials are checked file-by-file (`COMPETITION_ESSENTIAL_FILES`) |
| Runner log unreadable from a sandbox | `fetch_run_log.yml` | logs bridged into `diag/run-logs` through Actions |
| Wasted daily slot on a duplicate archive | PR #104 | upload skipped when the archive cannot beat the live best |
| `43` validator steps, self-imposed margins | `FRONTIER_ANALYSIS` §3 | `margin_buffer_ok` recorded separately from the official PASS |

Daily quota is the scarce resource: **5 submissions per UTC day**, shared by
every session on this account. The probe at 14:17Z reported `today_count = 5`
for 2026-12-08 and a fresh UTC day on 2026-12-09, so this round starts with a
clear budget.

---

## 7. The arithmetic verdict

```text
GM 33.62520 -> 35.60678   =  x1.05893
product of costs must fall by 1.05893^3 = 1.18744  (-15.78%)
  = -15.78% on one benchmark, or -5.57% on all three
```

There is **no archive in the repository, and none in the public top-10 corpus,
that verifies above 33.62521**. Any statement of the form "we now score
> 35.60678" therefore requires, in this order:

1. a new circuit/factorisation (Section 5, paths 1–3) or a dataset-published
   component that measures cheaper,
2. `all_salts_pass = true` from the official verifiers across
   `["", private-1, private-2, private-3]`,
3. a Kaggle `COMPLETE` `publicScore > 35.60678` for that exact archive SHA-256.

---

## 8. What this round does (and how it is verified)

| Step | Mechanism | Status |
| :--- | :--- | :--- |
| Study the whole repository | this document + companion notes | done |
| Download the ten highest-scoring entries (notebooks, logs, inputs/outputs) **into the repo** | new `vqcc.top10_ingest` + `top10_ingest.yml` (branch + main dispatch) | wired, run 1 dispatched |
| Re-harvest with the 429-tolerant client and cross-check the claim table | `download_top10.yml` (schedule + dispatch) | live |
| Rank the union of kernel **and dataset** components with the official verifiers | `wide_harvest.yml` → `dataset_fetch` + `portfolio_search --extra-root` | live |
| Build/verify the best portfolio and **always** submit it | `arena_solve.yml` (per-ref group, `arena_submit`, poll to terminal) | live |
| Record truth | `state/best_submission.json`, `analysis/SCORE_LEDGER.*`, `probe/kaggle_state.json` | live |

Every run's outcome is written back as a small JSON/MD report and summarised in
the PR that accompanies it. **No score is claimed in this document**; the only
number that may be added later is a Kaggle `publicScore` for an archive that
first passed all salts.

---

## 9. Merge policy for this round's PRs

The request asks for the PRs to be **merged and ordered by the score of the
`submission.zip` each one carries**. Concretely:

| Tier | PR content | Order |
| ---: | :--- | :--- |
| A | carries a Kaggle `COMPLETE` archive with a score **above** the account's best (`33.62520`), verified in a Release | merged first, highest score first |
| B | carries a locally verified archive at parity (`33.6250x`, 4/4 salts) — packaging/robustness only | merged next |
| C | study / analysis / tooling only (no archive, no score claim) | merged last |

A PR is never merged on the strength of a *claimed* score in a notebook title;
only the ledger's `verified` class counts.

---

## 10. Addendum (2026-12-09 14:4xZ): the ingest ran, and what it exposed

Two facts learned after this study was first written, both measured — neither is
a forecast:

### 10.1 The ten highest-scoring entries download fine; their text output is tiny

`Top-10 Ingest (contents into git)` run
[48323940632](https://github.com/johnlikescarrot/google-verifiable-quantum-circuit-compilation/actions/runs/48323940632)
completed with `entries=10 skipped=0`. `analysis/top10_manifest.json` (on `main`)
records all ten entries with `output_status = ok`, a notebook **and** a run log
each. The complete uploaded artifact is **41 KB**: the entries publish their
circuits only inside `submission.zip` (the binaries are `~151 MB` each and are
git-ignored here), plus small receipts (`verification.json`, `ASTRA_HANDOFF.json`,
`receipt.json`, `dqi-verification.json`). Entry `#5`
(`ozertuu/…-sota-apex`) is the only one that also lists raw
`submission/dfthcsos/angle_k_*.kmb` members.

Consequence for the ingest order: `vqcc.kaggle_client` writes the trees but only
`analysis/top10_manifest.json` is committed, while `vqcc.top10_ingest` snapshots
`downloads/top10`. If the snapshot step finds no `top10/` tree (the client's other
entry point can lay the same directories out directly under `downloads/`), it now
falls back to discovering every `kernel-metadata.json` under `--search-root`
(ignoring `_unpacked/`), so the run cannot silently produce an empty index. This
was the one gap between "downloaded" and "readable in the repo"; it is closed.

### 10.2 The Kaggle credential is the live blocker — a 401, not a plumbing bug

`vqcc.kaggle_auth` was added because `Arena Solve` 48322633098 died in 1 s inside
`KaggleApi.authenticate()` with *"Authentication required"* while
`KAGGLE_API_TOKEN` was present in the environment. A dedicated diagnosis
(`analysis/KAGGLE_AUTH_DIAG.json`, PR #132, workflow run 48324342931) then settled
the cause:

| Transport | Result |
| :--- | :--- |
| REST (`Authorization: Bearer <token>`) — `competition_data_list`, `kernels_list`, `competition_metadata` | **HTTP 401 `{"code":401,"message":"Unauthenticated"}`** on all three, in 0.05–0.16 s |
| `kaggle` SDK `2.2.5` → `KaggleApi.authenticate()` | `SystemExit: 1` (`kaggle_api_extended.py:1509`) |
| token shape | present, length 37, prefix `KGAT` |

So the failure is **credential rejection, not model plumbing**: the 37-character
`KGAT…` token in the repository secret is not accepted by Kaggle. It also explains
why every probe since 2026-12-09T14:17Z is `degraded` with *all* sections
carried forward, and why `state/best_submission.json` still carries the
2026-12-08 numbers:

| Probe | Fresh? | Note |
| :--- | :--- | :--- |
| 2026-12-08T05:42Z (`5a1ca48`) | **yes** | last fully successful probe |
| 2026-12-09T14:17Z / 14:29Z | no | `carried_forward_from` = all sections |

What that costs, exactly:

* `Download and Analyze Top 10` answered `entries=10 skipped=0` from its
  **manifest** (it degrades) but its competition-data / output listings are
  429/401-limited, so `unpacked 0 archives` and no circuit bytes landed.
* `Arena Solve` and `Wide Harvest` die in *Download competition essentials*
  before verification, so they cannot build an archive at all.
* `arena_submit` cannot upload: a submission needs the same credential.

This is the first time in this repository's history that the blocker is a **revoked
or expired account token** rather than a rate limit. Two mitigations are in the
tree and independent of the token:

1. **Stale-quota safety** — a carried-forward snapshot keeps
   `my_submissions.today_utc = 2026-12-08` with `today_count = 5`; read
   literally, "5/5 used today" would have suppressed uploads for the whole new
   UTC day. `vqcc.evidence.latest_snapshot_age_seconds` /
   `snapshot_is_stale` now make the upload gates treat a stale snapshot's
   live-best comparison as advisory instead of blocking.
2. **Credential agreement** — `vqcc.kaggle_auth.ensure_kaggle_credentials()`
   writes the token to `~/.kaggle/access_token` (0600, `$HOME` only) before any
   SDK call, and a redacted preflight step in five workflows logs which
   credential source the SDK will use. If the secret is replaced with a valid
   token, the pipelines work without touching the code again.

**What only the account owner can do**: regenerate a Kaggle API token
(`kaggle.com/settings/api`, then `gh secret set KAGGLE_API_TOKEN`) — or paste it
in chat — and the next `Arena Solve` / `Wide Harvest` dispatch will harvest,
verify across salts and upload for real.
