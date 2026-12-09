# Session record — 2026-12-09 (branch `arena/d0deece0-google-verifiable-quantum-circ`)

This is the execution record for this session: what was read, what was run, what
the runs returned, and what is still missing for `> 35.60678`. Nothing here is a
score claim; the only score-bearing rows are Kaggle `COMPLETE` submissions.

## 1. Work performed

| # | Action | Reference | Result |
| ---: | :--- | :--- | :--- |
| 1 | Full-repository study (31 workflows, 44 modules, 458 tests, 54 analysis docs) | PR #113 → merged | `analysis/REPO_STUDY_2026-12-09.md` |
| 2 | Local test gate on the exact tree (`PYTHONPATH=src pytest -m "not integration"`) | local | **450 passed**, 7 deselected (89 s, Python 3.11 sandbox) |
| 3 | Fresh top-10 Kaggle code download (notebooks, outputs, logs) | run `48322050579` | refresh of `analysis/ANALYSIS_REPORT.md` + `analysis/top10_manifest.json` |
| 4 | Record-attempt solve (harvest → cross-product → official multi-salt verify → pack → guarded submit) | run `48322231261` | failed at *Download competition essentials* (Kaggle file API) |
| 5 | Gated submission of the best verified archive | runs `48323132137`, `48325148568` | see §3 |
| 6 | Ledger / probe reconciliation | `truth_refresh.yml` (6-hourly) | `probe/kaggle_state.json` **degraded**: every Kaggle endpoint carried forward from 14:17Z |
| 7 | Kaggle credential diagnosis (transports + SDK) | `analysis/KAGGLE_AUTH_DIAG.md` | **`401 Unauthenticated` on every endpoint** — secret present but rejected; blocks all downloads and uploads |

## 2. Live state at the time of writing

| Quantity | Value | Source |
| :--- | :--- | :--- |
| Leaderboard #1 | `35.60678` (Entangled Team) | probe (carried forward, 2026-12-09T14:17Z) |
| Leaderboard #2 | `35.51231` (Z³C¹oherence) | same |
| Own best, verified | `33.62520` (ref `59526548`, archive `dec6310efcbc`) | ledger |
| Own best, local worst-salt | `33.62501924877879` | `state/best_submission.json` |
| Daily quota | 5 submissions per UTC day, shared across sessions | `submission_guard` |
| Public code frontier | 500 listed kernels, ten highest-scoring claim `22.009 … 33.62524` | `probe` `code_entries` |

## 3. Submission outcome — blocked by a `401 Unauthenticated` Kaggle credential

The gated submit path (`submit_best_archive.yml`, `source=release`) selects the best
Release archive whose [`submission.zip`, passing `verification_summary.json`] pair
re-hashes consistently, then uploads and polls to `COMPLETE`. It was run twice
(`48323132137`, `48325148568`). Both runs passed the *Select the archive* and
*Safety gate* steps and then failed in *Submit (or dry-run) and poll for the score*.

The cause is not the archive. `analysis/KAGGLE_AUTH_DIAG.md` (run `48324951915`,
14:32Z) measures every transport:

| call | status |
| :--- | ---: |
| `competition_data_list` (Bearer REST) | `401 Unauthenticated` |
| `kernels_list` (Bearer REST) | `401 Unauthenticated` |
| `competition_metadata` (Bearer REST) | `401 Unauthenticated` |
| `kaggle` SDK `authenticate()` | `SystemExit: 1` |

The repository secret `KAGGLE_API_TOKEN` is present (length 37, `KGAT` prefix) but
is **rejected by Kaggle**. The same failure explains the failed
*Download competition essentials* step and the probe that has been degrading and
carrying data forward since 14:29Z.

Consequence: **no upload is possible until the secret is refreshed**. This session
cannot do that itself — the GitHub credential in use has `admin` on the repository
but the Actions **secrets** API answers `403 Resource not accessible by integration`,
so the secret can only be replaced by the repository owner
(Settings → Secrets and variables → Actions → `KAGGLE_API_TOKEN`), or with a PAT via
`gh secret set KAGGLE_API_TOKEN`.

No new submission ref was created today, and **no score is recorded or claimed** for
2026-12-09. The standing best remains ref `59526548` at `33.62520`.

## 4. What this session adds to the evidence base

1. **The repository is healthy**: 450 mocked tests pass on the exact commit this
   branch started from, and the study documents the full architecture, the exact
   scoring model, and the evidence discipline (`verified` / `unverified` /
   `local_only`).
2. **The public frontier is one portfolio**: the ten highest-scoring public entries
   deduplicate to a single `invsqrt`, a single `dqi` (three byte-level re-draws) and
   three `dfthcsos` factorisations; the whole cross-product spans ≈0.0001 GM.
3. **The gap is arithmetic, not effort**: `33.62502 → 35.60678` needs the three-cost
   product to fall 18.74 %. Every lever that does not change a circuit has been
   measured shut (qubit compaction, rotation re-tuning, gate cancellation, `brot`
   re-quantisation, `H2_I` collapse, weight perturbation).
4. **The remaining lever is the `dfthcsos` ANGLE loader.** `angles_toffoli ≈ 7 140`
   of `T_total = 12 870` (≈55 %) at `Q_total = 405`; a loader family that is 30 %
   cheaper at identical word content is worth ≈ +5 % GM — the record — with no
   change to any acceptance gate. That is a synthesis problem
   (`synthesize_anf_table` / `best_anf_plan` in `vqcc.optimizers.dfthcsos_opt`), and
   it is the only open lever of record size.

## 5. Why the record was not reached today

Two independent reasons, both measured or directly observable:

* **Engineering**: the Kaggle credential is rejected (`401 Unauthenticated`) for
  every REST call and for the official SDK, so no archive — perfect or not — could
  have been uploaded in this session. The probe has been degraded and carrying its
  payload forward since 14:29Z for the same reason.
* **Research**: no archive in this repository, and no artefact in the public
  corpus, verifies above `33.62521`. `35.60678` requires a structurally cheaper
  circuit — the loader — which does not exist in the tree yet.

## 6. Exact next step

Land a loader family that beats the shipped ANGLE synthesis at identical
`angle_words`, then re-price with the official model:

```
λ_eff · T_total · Q_total   with T_total = angles_toffoli + prep + 2·(N−1)·(2·brot−1)
```

Acceptance needs `angles_toffoli` to fall ≈34 % (or ≈25 % together with `brot 7→6`
and any qubit saving) before the archive can be called a record attempt. Anything
short of that is a 33.6-class archive and should not spend a daily slot.
