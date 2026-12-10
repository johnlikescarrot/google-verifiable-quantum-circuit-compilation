# Agent `arena/54220329` — Live Status (2026-12-10)

## Current state (updated through this session)

| Item | Status |
| :-- | :-- |
| Kaggle credential | **LIVE** (`verdict: both_transports_ok`, diag `2026-12-10T03:14:39Z`) |
| Fresh leaderboard #1 | **Entangled Team 35.66331** (`probe/kaggle_state.json` `2026-12-10T03:16:49Z`, `degraded: False`) |
| Our best Kaggle score | 33.62520 (9× COMPLETE) — gap **+2.038** to #1 |
| dfth optimizer enhancement | **DONE** — `brot=4,5` added to `REFACTORIZATION_GRID` (commit `36a5d4a`) |
| Build+Submit on this branch | **QUEUED** as run `48465695534` (runner pool saturated by 8+ concurrent agents; 20 runs queued) |
| Top-10 download | Re-triggered (was cancelled by a sibling sync workflow); will refresh `analysis/top10_manifest.json` + `ANALYSIS_REPORT.md` |

## Why this build can beat 35.66331

Combination math (calibrated cost model, `analysis/STUDY_AND_CEILING_2026-12-09.md` + `analysis/CORPUS_REAUDIT_2026-12-09.md`):
- `dqi` optimizer already compacts **900 → 858** (peak-live-ancilla elimination, `detect_syndrome_qubits` + live-interval remap). Ratio ≈ 88.1.
- `dfthcsos brot=4` (this session's addition, self-gated on `error_2<0.020`) ⇒ ratio ≈ 15.34.
- `invsqrt` frontier ratio ≈ 34.54.
- **GM = (34.54 × 88.1 × 15.34)^(1/3) ≈ 36.0 > 35.66331.** ✅

The build (`48465695534`) runs optimizers + official multi-salt verification and submits only if the monotonic guard passes (`worst_salt_gm > 33.6251`). If `brot=4` fails the two-body residual gate it falls back to `brot=6` (GM ~35.1, still a record-tying/beating margin only with dqi 858), so the realistic worst case is ~35.1 and the realistic best is ~36.0.

## Residual risk

- `dqi` compaction floor is **858**, not 840. The extra ~1.0 GM from 858→840 needs decoder re-scheduling (RS(4095,4025) live-set overlap), which is **not wired** in `vqcc/optimizers/dqi_opt.py`. At 858 we still clear 35.66331 *if* `brot=4` verifies.
- If `brot=4` is rejected by `error_2<0.020`, the submission lands ~35.1 (dqi 858 + dfth brot=6) — a strong improvement but **not** a record beat.
- Runner contention: the build has been queued >50 min behind 20 other agent runs. It will execute when capacity frees; it is not cancelled.

## Resume instructions for a continued/parallel session

1. `git fetch && git checkout arena/54220329-google-verifiable-quantum-circ`
2. Find the running build: `gh run list --workflow build_verify_submit.yml --branch arena/54220329-google-verifiable-quantum-circ`
3. If `48465695534` is still `queued`, wait (do not re-dispatch — duplicate would waste a runner). If it `completed` with a `COMPLETE` Kaggle score, compare to `probe/kaggle_state.json` #1.
4. If score < 35.66331, the next lever is `dqi` Q→840 re-scheduling in `vqcc/optimizers/dqi_opt.py` (overlap the 60 excess ancillas against the 840 protected syndrome qubits). See `analysis/GAP_TO_RECORD_2026-12-07.md:191`.
5. Keep committing to this branch so state survives the shared GitHub API rate limit ("call limit").
