# Session checkpoint — 2026-12-10 (arena/cbe3b70d-google-verifiable-quantum-circ)

## Scope completed in this session
- Examined the full repository structure (`src/vqcc/`, 46 workflows, 42 test files, `analysis/`, `state/`, `harvest/`, `probe/`, `research/`, `artifacts/`, commit/PR history).
- Reviewed the live score/evidence state: `state/best_submission.json`, `analysis/SCORE_LEDGER.md`, `analysis/top10_manifest.json`, `analysis/ANALYSIS_REPORT.md`, and the latest study/ceiling reports.
- Patched 10 workflow files to accept an optional masked `kaggle_api_token` workflow_dispatch input (fallback when `KAGGLE_API_TOKEN` secret is missing/stale). No credentials committed.
- Dispatched the requested GitHub Actions runs on this branch (see below).
- Created this checkpoint so the run can resume from the interruption point.

## Repository / evidence snapshot (read-only findings)
- Competition: `google-verifiable-quantum-circuit-compilation` (Kaggle Featured, 161954). Submission = `submission.zip` with `invsqrt.kmb`, `dqi.kmb`, `dfthcsos/submission.npz` + `angle_k_*.kmb`.
- Score formula: `GM = ((REF_inv/C_inv) * (REF_dqi/C_dqi) * (REF_dft/C_dft))^(1/3)`.
- Reference costs: invsqrt `2076774.2337`, dqi `24439463583672.93`, dfthcsos `3355599588.3155`.
- Best verified Kaggle public score (ledger): **33.6252** (refs 59526548/59525614/59526230/59526421/59525514/59502377/59501251/59500120/59482755, all COMPLETE). Best verified 4-salt local archive is `dec6310efcbc` (worst-salt GM 33.62501924877879).
- Highest local GM (NOT 4-salt submittable): `f0585759e2f1` worst-salt GM 33.62514367311312 (2-salt only).
- Target requested by user: **> 35.66331**. Ledger target (last observed): 35.60678 (#1 Entangled Team). Gap from 33.62520 to 35.60678 is ×1.058931 GM / ×1.187418 cost-product / 15.784% cost reduction; to 35.66331 the gap is slightly larger.
- Top-10 manifest (2026-12-09T14:18:28Z) already contains 10 entries; public top entries dedupe to essentially one portfolio (invsqrt 1 unique, dqi 1 unique, dfthcsos 3 unique). This means public-artefact recombination alone cannot reach the target; structural improvements (dfthcsos ANGLE loader/ANF synthesis, invsqrt synthesis) are required.

## GitHub Actions dispatched (this branch)
A fresh Kaggle token provided in the Arena task was passed as a **masked** `kaggle_api_token` workflow input (not committed).

| Workflow | Run | Purpose | Status at dispatch |
|---|---:|---|---|
| Archive Complete Top-10 Kaggle Submissions | [48463655109](https://github.com/johnlikescarrot/google-verifiable-quantum-circuit-compilation/actions/runs/48463655109) | Download ALL 10 highest-scoring code entries + every output/log/metadata, content-addressed evidence pack | queued |
| Apex Submit (branch-scoped, single job) | [48463658691](https://github.com/johnlikescarrot/google-verifiable-quantum-circuit-compilation/actions/runs/48463658691) | Probe + download top10 + build/optimize + select highest verified archive + submit to Kaggle | queued |
| Final Push (measure ANGLE loader -> verify -> submit -> record) | [48463683678](https://github.com/johnlikescarrot/google-verifiable-quantum-circuit-compilation/actions/runs/48463683678) | Measure ANGLE loader lever, verify, submit highest-scoring archive, record result | queued |
| Diag Tests (push-triggered) | [48463628044](https://github.com/johnlikescarrot/google-verifiable-quantum-circuit-compilation/actions/runs/48463628044) | CI diag on push | queued |

## How to resume if interrupted
1. Check the four runs above. If a run failed due to auth (401), re-dispatch with a fresh masked `kaggle_api_token` input (or rotate the `KAGGLE_API_TOKEN` repo secret).
2. If `archive_top10_complete` is partial, re-run it (idempotent/content-addressed).
3. If `apex_submit` failed before upload, re-run `apex_submit.yml` (`mode=optimize`, `download_top10=true`, `submit=true`) or fall back to `submit_best_archive.yml` (`source=release`, `submit=true`).
4. If `final_push` found a cheaper bit-exact ANGLE family but did not submit, re-run with `submit=true` (quota-aware).
5. After any COMPLETE Kaggle score, run `truth_refresh.yml` / refresh the score ledger and rank PRs by verified submission.zip score.
6. Merge PRs in score-ranked order (verified Kaggle score first, then verified local 4-salt GM, then unverified/pending, then docs-only).

## PR ranking rule (requested)
- Tier A: Kaggle COMPLETE publicScore for a release-pinned archive (verified). Highest first.
- Tier B: locally verified archive (all required salts pass) with no Kaggle score yet. Highest worst-salt GM first.
- Tier C: no submission.zip score / docs-only / infrastructure-only.
- Merge order: A desc, then B desc, then C (newest/most actionable first). Never rank by claimed title/body score alone.

## Known blocker / risk
- The repo secret `KAGGLE_API_TOKEN` was reported stale (401) in prior probes; this session passed a fresh token as masked workflow input. If the input was not accepted by the runner context or the token is invalid, runs will fail at auth/preflight — re-dispatch with a valid token.
- Kaggle daily quota is 5 submissions/UTC day; concurrent submit workflows may race. The pipelines include quota/duplicate guards, but operators should confirm only the intended highest-scoring archive is submitted.
- Reaching >35.66331 likely requires a structural circuit improvement (not just repackaging). The ANGLE loader measurement (`final_push`) is the main measured lever.
