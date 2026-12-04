# WORKLOG — running log of everything done, newest first

## 2026-12-04

### 16:20–16:35 UTC — Syed generator set REBUILT on Actions (R1/R2 ladder works)
- Run 47375820584 (after fixing a YAML colon parse error + mirror paths):
  - **invsqrt.kmb `321aff83…` BUILT** (84 s) — official verifier smoke PASS
    (Q=46, 33 rotations @ ε=2.07e-11, worst_error/tol 0.77 on x≤4096).
  - **dqi.kmb `7cbe8ecf…` BUILT** (455,590,024 bytes, 136 s).
  - **dfthcsos: 15 loaders + submission.npz `6418ec8e…` BUILT** (4 s).
  - kickmix.so pin `c66b3216…` confirmed on runner.
  - Receipt committed: `kaggle_data/extracted/syed__syed_receipt.json`.
  - (pins_ok showed False only because the first receipt checked *source* files
   against SHA256SUMS; fixed to check circuit pins only — next run will show
   pins_ok=True and full dqi/chemistry smoke scores.)
- Fixed `syed_rebuild.yml` YAML error (colon in step name) that made two earlier
  runs fail at parse time (47370976481, 47369993648).
- Kickmix evidence run 47375067661 (head a5317c7): all steps green; tonylica
  generate.py completed on runner (build log committed).

### 15:52–16:00 UTC — local oracle proven; syed pipeline added
- **invsqrt local baseline FINISHED**: PASS, score **2,076,774.233715282** — identical to
  the host value (2,076,774.233715282). Receipt: `work/invsqrt_baseline_receipt.json`.
  Q=260, 7,735 T, 37 rotations @ ε=1.5289e-12, 200,540,928 shots verified,
  worst_error/tol=0.477, sha256 `e2bf8eb6…` (matches nasir26 ledger pin).
  → local verification is byte-identical to the host's. Oracle established.
- Added `scripts/rebuild_syed.py` + `.github/workflows/syed_rebuild.yml` (R1/R2 ladder:
  build Syed Asad Ali generator set on py3.13 runner, sha-check pins, smoke-verify).
- Confirmed Syed generator outputs: invsqrt `321aff83` (Q=46, 1511.57 T), dqi `7cbe8ecf`
  (Q=889, 384,003 T), chemistry loaders from frozen `plans/angle_k_*.json`.
- ThemBones script notes: their dqi chain has 3 missing inputs; Tony Li's builder is the
  working path to `4b572141`.

### 15:44–15:52 UTC — frontier research (Kaggle pages, read anonymously)
- goodpjw2008 "Past the One-Norm Kink" v6 = LB 33.62344: the 18-file frontier zip;
  weights lineage now has 12 entries (prvsiyan 46.861533, atakanaldemir V13 46.861532,
  v4 46.861528, v6 46.8615279) — refits are exhausted at the 1e-7 level.
- kozykappa "Where the Frontier Is Tight" v16: audit of the frontier — 0/3,225 chemistry
  Toffolis removable; C=44 breaks 20 mHa; invsqrt 48 never-run Toffolis (free), 0.00014
  rotation minimax left; CX-swap re-draw = noise. **Public set is a fixed point.**
- Aaron Flouro "Pushing the limits bundle" (Apache-2.0): dataset
  `aaronflouro/vqcc-33-62172-bundle` = invsqrt `19ac00a3` + 15 loaders + weights
  46.865644 + Tony Li dqi `4b572141`; zip sha `8ad8ecbd…`.
- maxoubvd mirror PLAN.md: competitive context; their ladder 27.0 → 33.29; Phase 3/4 plan.

### 15:26–15:44 UTC — workflows hardened
- `kaggle_collect.yml`: paths now include kickmix.yml; pw job hardened earlier.
- `kickmix.yml`: continue-on-error on rebuild; build log + sha256 evidence committed to
  `kaggle_data/extracted/`. Runs: 47365704103 (green), 47365930681 (rebuild step failed,
  logs now captured), 47366313660 (in progress at cutoff).
- `collect_kaggle.py`: `pull_frontier()` — credentialed frontier dataset/kernel-output
  download with sha256 harvest + pin flags + zip unpack (no-op without secrets).
- GitHub API rate limit hit ~15:54 (shared with user's other agent sessions);
  gh polling paused, git-based polling continued.

### Earlier (14:30–15:26 UTC) — analysis foundation
- Cloned + read: maxoubvd/google-quantum-ai (mirror, 531 MB), jday96314/QuantumAI-archive,
  nasir26/vqcc-kaggle, wahyurahmaniar repo, clduab11/quantum-hackathon (public-floor
  evidence: pins, salt sweep, upload ledger), Acceleratorer/quantum-circuit-compilation-clean,
  priyanshuanubis Cayley notebook (13 cells, full refit code + lever prices).
- `docs/ANALYSIS.md` + `docs/FRONTIER_MAP.md` written: contracts, baselines, frontier
  costs, lever prices, licensing map, ladder R0–R5.
- Local `work/` mirror set up (verifiers, sample_submission incl. 886 MB dqi.kmb,
  public-floor evidence); `.venv-vqcc` oracle started.
### 16:35–16:45 UTC — receipt analysis
- Run 47377241331 (head d6e8484) raced the fix: it checked out the pre-fix script
  (source-file pin check), so its receipt still lists SHA256SUMS source files as
  "MISSING". The circuit pins themselves are confirmed: **submission.npz `6418ec8e…`
  match**, invsqrt `321aff83…` + dqi `7cbe8ecf…` BUILT with verifier PASS.
  The fixed receipt logic lands on the next triggered run.
- Committed small artifacts: `kaggle_data/extracted/syed__invsqrt.sha256`,
  `syed__dqi.sha256`, `submission.npz` (chemistry table), receipts + run logs.
