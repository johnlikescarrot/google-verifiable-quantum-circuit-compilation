# Agent `arena/54220329` — Live Status (updated 2026-12-10 ~07:00Z)

## What is confirmed working
- **Kaggle credential LIVE** (`verdict: both_transports_ok`, diag `2026-12-10T03:14:39Z`).
- **Leaderboard #1 = Entangled Team 35.66331** (fresh probe `2026-12-10T03:16:49Z`, not degraded). Our best 33.62520 → gap +2.038.
- `src/vqcc/optimizers/dfthcsos_opt.py` extended with `brot=4,5` (commit `36a5d4a`); sweep self-gates on `error_2<0.020`.
- `build_verify_submit.yml` patched to **always commit diagnostics** (commit `a039a22`) so a resumed session can see why a submission was/wasn't produced.

## First build outcome (run `48465695534`) — IMPORTANT
- The build **completed `success`** end-to-end (incl. "Submit best archive to Kaggle (monotonic guard)" → success), but it **submitted nothing**.
- Evidence: "Upload submission + certificates artifact" and "Sync decision + state" steps were **skipped** → no `artifacts/submission.zip` was ever staged → no `rank_report.json` → the monotonic guard had nothing above `33.62514` to submit.
- Interpretation: **zero multi-salt-verified certificates** were produced. Two candidate root causes:
  1. **Harvest produced no usable assets.** `kaggle_client` lists 10 kernels (works), but the fresh `top10_manifest.json` shows `assets: 0` — the public kernels' *session outputs* are not the 33.6252 circuit files (those are the teams' **private** competition submissions). The 2026-12-08 harvest *did* extract real artifacts (see `analysis/ANALYSIS_REPORT.md` SHA-256 fingerprints), so the path works when it completes; the 2026-12-10 harvest run was cancelled before asset extraction.
  2. **Optimized circuits failed private-salt verification.** Even if assets were harvested, the `dqi 900→858` compaction and `dfth brot=4/5` re-quantization may push `error_2` / failure rates above the verifier gates on `private-1..3`, so the sweep discards them and the best stays at the incumbent 33.6252 (which fails the *strict* `> 33.62514` guard).

## Runs currently in flight (remote, will finish without this session)
- `48465695534` — first build (done, no submission; diagnostics now enabled for next run).
- fresh `download_top10.yml` (re-triggered) — refreshes `top10_manifest.json` + `ANALYSIS_REPORT.md` + `downloads/` corpus.
- fresh `build_verify_submit.yml` on this branch (queued) — **same pipeline + dfth brot=4/5 + always-on diagnostics**. When it runs it will commit `analysis/last_build_diagnostics.txt` + `analysis/certificate_ranking.json` to this branch, pinning the root cause above.

## The honest ceiling
- Repackaging the **public** top-10 corpus caps at **33.6252** (proven by `analysis/ANALYSIS_REPORT.md` dedup). The 35.6+ leaderboard uses **private** code not downloadable.
- The only calibrated path above 35.66331 is `dqi Q: 900→840` (**+ dqi 858 compaction already wired**) **combined with** `dfth brot: 7→4/5`. The `dfth` lever is now in the optimizer; the **`dqi Q→840` re-scheduling is the single remaining hard lever** (needs RS(4095,4025) live-set overlap — NOT wired in `vqcc/optimizers/dqi_opt.py`). At `dqi 858 + dfth brot=4` the model gives ~36.0, but only if both survive 4-salt verification.

## Resume instructions
1. `git fetch && git checkout arena/54220329-google-verifiable-quantum-circ`
2. Read `analysis/last_build_diagnostics.txt` + `analysis/certificate_ranking.json` (committed by the queued build) to learn whether assets were harvested and which certificates failed which salt.
3. If **no assets**: fix `vqcc/harvest.py` / `vqcc/kaggle_client.py` harvest to pull the actual circuit files (use the 2026-12-08 `ANALYSIS_REPORT.md` artifacts as the known-good reference), or wire the build to reuse a cached harvest.
4. If **assets present but private-salt failures**: tighten the optimizer so `dqi 858` / `dfth brot=4` pass all four salts (the verifier is statistical — reduce error headroom), or implement `dqi Q→840`.
5. Re-dispatch `build_verify_submit.yml` on this branch; it submits automatically once a 4-salt-verified archive beats `33.62514`.
6. Keep committing to this branch — survives the shared GitHub API rate limit ("call limit").
