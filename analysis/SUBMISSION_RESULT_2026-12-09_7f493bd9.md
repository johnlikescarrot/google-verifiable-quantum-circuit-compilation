# Submission pipeline result — 2026-12-09 (session `arena/7f493bd9`)

Task 3 of the companion request: *use GitHub Actions to generate a `submission.zip`
that achieves the highest possible score, and always submit the highest-scoring
`submission.zip` to the competition (`KGAT_…` account).*

## 1. What was executed (GitHub Actions, this branch)

| Run | Workflow | Outcome |
| :-- | :-- | :-- |
| `48324762012` | `apex_submit.yml` (mode=`optimize`, submit=`true`, 180-min budget, salts `""`, `private-1`, `private-2`, `private-3`) | All steps completed. **Selected + released the highest verified archive `f0585759e2f1`** (worst-salt GM **33.62514367311312**, `all_salts_pass=true`). Kaggle upload attempted and **rejected — HTTP 401 Unauthenticated** (dead token, §3). Release `apex-f0585759e2f1` published with `submission.zip` (151,354,909 B), `verification_summary.json`, `submission_result.json`. State + gap report committed. |
| `48326711876` | `submit_best_archive.yml` (submit=`true`) | Safety gate passed (archive pinned by passing multi-salt summary); the **Submit and poll** step failed on the same 401. Ledger refreshed and committed. |
| `48327491458` | `kaggle_auth_diag.yml` | Definitive token diagnosis (§3); note: the committed `analysis/KAGGLE_AUTH_DIAG.{json,md}` is the 14:41Z diagnosis (identical verdict on both transports). |
| `48323567403` | `download_top10.yml` | Task 2 (top-10 harvest attempt) — see `analysis/TOP10_HARVEST_2026-12-09_7f493bd9.md`. |

## 2. The highest-scoring `submission.zip` produced

`f0585759e2f1` — built by the `arena_solve` portfolio search on 2026-12-08
(official multi-salt verification, 4/4 salts PASS), re-selected, re-verified and
re-published by this session's apex run:

| Quantity | Value |
| :-- | :-- |
| Local worst-salt GM | **33.62514367311312** (best the repository has ever verified) |
| vs. incumbent submitted archive | `33.62501924877879` → **+0.00012 GM** (strict improvement, never spent a Kaggle slot) |
| Expected Kaggle score class | ≈ 33.6253 (the incumbent's `33.62501924…` scored 33.6252) |
| Record target | `35.60678` — **not achievable** with any verified or public artifact (§4) |
| Release | `apex-f0585759e2f1` (= `solve-f0585759e2f1` bytes), `submission.zip` + passing summary |

## 3. Why the submission did not land: the Kaggle token is dead

`analysis/KAGGLE_AUTH_DIAG.json` (2026-12-09T14:41Z, Actions):

* Token **present** in the secret (length 37, prefix class `KGAT`) — not a wiring problem.
* Direct Bearer REST: `competition_data_list`, `kernels_list`, `competition_metadata` → all **HTTP 401 `{"code":401,"message":"Unauthenticated"}`**.
* Official `kaggle` SDK 2.2.5: `authenticate` → `SystemExit: 1`.
* Verdict: `both_transports_failed_token_or_network_problem`.

Read-only probes have been forced into `degraded` (carried-forward) mode since
2026-12-08T18:46Z; every download and submission attempt by every parallel session
today (12+ runs) failed with 401/429. **The `KAGGLE_API_TOKEN` has expired or been
revoked on Kaggle's side.** The fix is owner-only:

1. Generate a fresh token at `kaggle.com → Settings → API → Create New Token`.
2. Update the GitHub repository secret `KAGGLE_API_TOKEN`
   (Settings → Secrets and variables → Actions, or `gh secret set KAGGLE_API_TOKEN`).
   Agent sessions cannot do this: the Actions secrets API returns HTTP 403 for the
   integration token (verified by two independent sessions today).

Once the secret is refreshed, the ready-to-run command (no rebuild needed) is:

```bash
gh workflow run submit_best_archive.yml \
  --ref main -f submit=true
```

It uploads `f0585759e2f1` (the strictly-better archive), polls to `COMPLETE`, and
records the score. The daily quota for 2026-12-09 is untouched (last recorded
submission: 2026-12-08T04:27Z).

## 4. Score honesty: what "highest possible" means today

* The verified Kaggle best remains **33.6252** (refs `59500120`…`59526548`).
* The highest locally-verified archive is **`f0585759e2f1` at 33.62514367** — the
  best score any submission from this repository could achieve right now; still
  ~5.9% GM below the requested `> 35.60678`.
* The top-10 public code frontier is a single `1×1×1` portfolio identical to the
  incumbent (`analysis/TOP10_HARVEST_2026-12-09_7f493bd9.md`); the 35.60678 record
  holder shared no code. Breaking the record requires a research result —
  `dqi` −16% Toffoli at Q=900, `dfthcsos` Λ 282→~205 at `error ≤ 0.0199`, or
  `invsqrt` Q 36→30 — each documented as closed or open-research in
  `analysis/RECORD_CEILING_PROOF_2026-12-08.md`, `MECHANISM_AUDIT_2026-12-08.md`,
  and `analysis/REPO_STUDY_2026-12-09_7f493bd9.md` §6.

**No score above the verified 33.6252 / local 33.62514 frontier is claimed.**
