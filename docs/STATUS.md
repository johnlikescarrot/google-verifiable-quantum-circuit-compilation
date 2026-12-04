# STATUS — PR #16 work log (always-current snapshot)

Last updated: 2026-12-04 16:45 UTC. Branch `arena/2c4764e9-google-verifiable-quantum-circ`,
PR #16 open (never merge). All progress is synced to this PR by design.

**Headline results so far:** local oracle PROVEN (invsqrt baseline = host value exactly);
Syed generator set REBUILT on Actions (invsqrt `321aff83` Q=46 smoke-PASS, dqi `7cbe8ecf`
455 MB, chemistry loaders + npz `6418ec8e`); tonylica rebuild pipeline green; frontier
collection pipeline green (anonymous); Kaggle credentialed pull ready but blocked on
secrets; frontier proven to be a fixed point → >35.26648 needs our own circuits (R4/R5).

## Done

1. **Kaggle collection pipeline (Actions)** — `.github/workflows/kaggle_collect.yml`
   (`collect-http` + `collect-pw` jobs, `scripts/collect_kaggle.py` v2,
   `scripts/collect_kaggle_playwright.py`). Anonymous collection works: code tab,
   top-10 kernel pages/log/output, metric notebook, starter-kit dataset page;
   everything is committed under `kaggle_raw/` (86+ files, gzipped HTML,
   probe diagnostics, manifest). Runs 47363691919 → 47366313885 all green.
2. **Frontier pull (credentialed)** — `pull_frontier()` in `scripts/collect_kaggle.py`:
   downloads `aaronflouro/vqcc-33-62172-bundle`, `konradbhopenottaken/qcc-light-mu-selector-dqi`,
   `ahoirg/qcc-reproducible-circuit-assets`, `prvsiyan/vqcc-frontier-components`,
   `marculera/c40-table`, starter kit; kernel outputs of the top-3 notebooks;
   sha256-harvests every file, flags frontier pins (`19ac00a3`, `3fb3bafb`, `27ee56ef`/`9868aa69`,
   `f5edd890`), unpacks submission zips. No-op until secrets exist.
3. **Kickmix rebuild/verify (Actions)** — `.github/workflows/kickmix.yml` +
   `scripts/rebuild_frontier.py`: clones the maxoubvd mirror on the runner,
   runs Tony Li's `generate.py all` under CPython 3.13 (bundled `kickmix.so`
   sha-pinned `c66b3216…`), sha-checks pins `68eb8c13`/`4b572141`, runs the official
   verifiers (smoke shots), commits receipts/logs under `kaggle_data/extracted/`.
   First green run: 47365704103; evidence-capture runs: 47365930681 (build step failed,
   logs now committed), 47366313660.
4. **Analysis** — `docs/ANALYSIS.md` (contracts, baselines, frontier costs, lever
   prices, licensing map, discussions) + `docs/FRONTIER_MAP.md` (fixed-point frontier,
   ladder R0–R5, competitive context). All 10 top-10 notebooks identified; the frontier
   set is a verified fixed point (kozykappa audit); beating 35.26648 requires our own
   circuits (structural wins), per the S1.3 decision.
5. **Local oracle — PROVEN** — `.venv-vqcc` + `work/` mirror. Full invsqrt baseline
   verification finished 15:52 UTC: **PASS, score 2,076,774.233715282** (host value
   2,076,774.233715 ✓), Q=260, 7,735 T, 37 rotations @ ε=1.5289e-12, 200,540,928 shots,
   worst_error/tol 0.477, sha `e2bf8eb6…` (= nasir ledger's kaggle baseline pin).
   Local verification is byte-identical to the host's. Kickmix PyPI 1.0.0 works on
   py3.11; official `kickmix.so` needs py3.13+GLIBCXX_3.4.32 → Actions runners.
6. **Submission pipeline** — `.github/workflows/kaggle_submit.yml` (dispatch, refuses
   without secrets; zips `submission/submission.zip`; uploads via kaggle CLI; records
   ref + score back to the PR).
7. **Syed generator rebuild (R1/R2)** — `scripts/rebuild_syed.py` +
   `.github/workflows/syed_rebuild.yml`: builds the Syed Asad Ali generator set
   (invsqrt `321aff83` Q=46; dqi `7cbe8ecf` Q=889; chemistry loaders+npz from frozen
   plans) on a py3.13 runner, sha-checks against SHA256SUMS, runs official verifiers
   (smoke), commits receipts. Their `thembones/` scripts document the full lineage
   (ThemBones → Tony Li → Konrad) and the missing-input gap in the ThemBones dqi chain.
8. **Chemistry oracle tools** — `work/verifiers/dfthcsos/scoreinfra/{reference,dfthc_math}.py`
   give `evaluate_dfthc_angle_words` (numpy-only λ_eff/error gates) → we can run weight
   refit searches locally without kickmix; `evaluate_circuits` needs kickmix (Actions).
   Syed plans (`plans/angle_k_*.json`: windows + explicit_products) show the loader
   synthesis inputs; the sample npz's `angle_words` (3976×75, 12-bit) are the words.

## In flight

- Syed rebuild re-run with fixed receipt logic (circuit-pin-only check) — will confirm
  pins_ok=True + full dqi/chemistry smoke scores on next trigger.
- GitHub API rate limit intermittently shared with the user's other agent sessions;
  git-based polling continues regardless.

## Blocked on user

- **KAGGLE_USERNAME + KAGGLE_KEY repo secrets** (Settings → Secrets and variables →
  Actions). Without them: frontier compiled circuits cannot be pulled from Kaggle and
  the final submission cannot be uploaded. Everything else proceeds.
- Connected apps `supabase` / `vercel` are OFF in this conversation (not needed for the
  competition; user must enable them if they want them used).

## Next

1. Finish invsqrt oracle run; record cost in docs.
2. Read kickmix evidence commits (tonylica build log + sha pins + receipts).
3. With secrets: frontier pull → pin verification → package R3 → verify → submit.
4. Without secrets: continue R1/R2 rebuild + own-source optimization from mirrors.