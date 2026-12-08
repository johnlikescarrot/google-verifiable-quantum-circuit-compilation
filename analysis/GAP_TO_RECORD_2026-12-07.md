# Gap to the record: measured decomposition (2026-12-07)

Purpose: state precisely, from verifier-backed measurements and authenticated Kaggle API
data, what separates this repository's best portfolio from the requested record
(`> 35.49916`) and what would have to change to close it.

Everything below is reproduced by `src/vqcc/score_model.py` (the merged closed-form
grader model; see also `analysis/OPTIMIZATION_PLAN.md`):

```bash
# per-task shortfall for the record
PYTHONPATH=src python -m vqcc.score_model --target 35.49916
# and, from a round's measured summary, the same arithmetic on measured costs
PYTHONPATH=src python -m vqcc.score_model --target 35.49916 --json
```

## 1. Authenticated state (read-only Kaggle probe, Actions run `47841868425`, 2026-12-07T14:26Z)

| Quantity | Value | Source |
| :--- | :--- | :--- |
| Leaderboard #1 | `35.49916` (Entangled Team, submitted 2026-12-07T04:24Z) | `probe/kaggle_state.json` |
| Leaderboard #2 / #3 / #4 | `35.43960` / `35.03188` / `34.16873` | same |
| Our best completed submission | `33.62520`, ref `5948----`, 2026-12-07T07:58Z | same |
| Local worst-salt GM of that archive | `33.62502` (all 4 salts PASS) | release `candidate-38c9c78a3a5d` |
| Submissions used today (UTC) | 1 of 5 | same |
| Public code frontier | `33.62521` max, ~30 notebooks tied within `2e-5` | same |

The local verifier is faithful: local `33.62502` vs Kaggle `33.62520` is a `2e-4` agreement,
so local measurements can be trusted as forecasts of leaderboard movement.

## 2. Portfolio decomposition

Measured costs, `ratio = REF_COST / cost`, from `analysis/PER_TASK_BREAKDOWN.md`
(Actions run `47801417125`):

| Task | Cost | Ratio | Structure | Binding constraint |
| :--- | ---: | ---: | :--- | :--- |
| `invsqrt` | `60,127.79` | `34.5393` | `Q=36`, `1433` Toffoli (`1670.2` eq.), `33` rotations | scratch must be clean, `tol <= 2^-24/sqrt(x)` |
| `dqi` | `3.050e11` | `80.1294` | `Q=900` (840 syndrome + 60 ancilla), `T=316,116` | zero failed shots, `eps_+ < 1/16` |
| `dfthcsos` | `2.4426e8` | `13.7378` | `Q_total=405` over 15 `angle_k` circuits, `T=12,870`, `lambda_eff=46.86` | `error_1,error_2 < 0.020`, `Lambda > 49`, `E_gap > 3.914898`, `max_k Q <= 128` |

`GM = (34.5393 * 80.1294 * 13.7378)^(1/3) = 33.62595` (measured archive: `33.62502`).

## 3. What the record requires

| Target | GM multiplier | Cost-product multiplier | Single-task cost cut if the other two are fixed | Equal split per task |
| :--- | ---: | ---: | ---: | ---: |
| `35.03188` (#3) | `x1.04181` | `x1.13075` (+13.08%) | `-11.56%` | `-4.00%` |
| `35.43960` (#2) | `x1.05394` | `x1.17069` (+17.07%) | `-14.58%` | `-5.12%` |
| `35.49916` (#1) | `x1.05571` | `x1.17660` (+17.66%) | `-15.01%` | `-5.27%` |

Concretely, holding the other two tasks fixed, one of these must happen:

- `invsqrt` cost `60,127.79 -> <= 51,102.8` (e.g. `Q: 36 -> 30` at unchanged gate count, or `-15%` Toffoli),
- `dqi` cost `3.050e11 -> <= 2.592e11` (e.g. `Q: 900 -> 864`, which removes 36 of the 60 ancillas), or
- `dfthcsos` cost `2.4426e8 -> <= 2.0760e8` (e.g. `T_total` or `Q_total` each `-15%`).

## 4. Why recombination cannot reach it

The top-10 harvest deduplicates to **one** unique `invsqrt` artefact, **one** unique `dqi`
artefact and **three** `dfthcsos` families across all ten entries
(`analysis/ANALYSIS_REPORT.md` §3). Every notebook claiming `>= 33.623` ships the same
three objects (family `738527f3287c`); the two extra families (`556125f9099b`,
`bebd534847fd`) come only from the `21.37712` and `33.29009` entries, and the
frontier-adjacent families differ by `0.002` GM. A portfolio builder can only
select among artefacts; with a single candidate per task, selection is a no-op. The public
frontier is `33.62521`, i.e. `0.00001` above our archive, and `1.0557x` short of the record.

Therefore a record-breaking archive cannot be produced by downloading, deduplicating,
re-verifying or re-packaging public artefacts, no matter how the pipeline is organised.
`analysis/ANALYSIS_REPORT.md` §5 already reached the same conclusion from the other
direction: all four `dfthcsos` acceptance constraints and the `invsqrt` rotation budget are
saturated at the frontier.

## 5. Ranked levers (expected GM impact, measured or bounded)

| # | Lever | Best case | GM impact | Evidence / status |
| ---: | :--- | :--- | ---: | :--- |
| 1 | `invsqrt` qubit compaction `Q: 36 -> 23` (22 input + 1 phase target, zero scratch) | `-36.1%` cost | `+18.3%` | Requires a different synthesis, not a rewrite: the shipped circuit already passes `compact_ancilla_qubits_reset_aware`; only a `<= 1`-ancilla algorithm gets there. |
| 2 | `dqi` full ancilla elimination `Q: 900 -> 840` | `-12.96%` cost | `+4.6%` | `dqi` cost is `R(eps_+) * Q^2 * T`; dropping the 60 ancillas is worth more than any `T` reduction of the shipped decoder. Not observed in any public artefact. |
| 3 | `dfthcsos` joint `(lambda_eff, T, Q)` reduction | `-15%` product | `+5.5%` | Round-5 compact refits `(9,105,45)` / `(8,118,45)` were infeasible (`error_1 ~ 0.09`, `error_2 ~ 0.19` vs `0.020`); a new factorization is needed. |
| 4 | `invsqrt` rotation-precision relaxation | `n_rot=33`, `eps 2^-30 -> 2^-24` | `+0.5%` | Bounded: the whole rotation term is `<= 182` of `1670` equivalent Toffoli. Measured LP re-tune gain: `4e-6`. |
| 5 | Portfolio re-selection among public artefacts | `0.002` GM across the frontier `dfthcsos` families | `+0.002%` | Already performed by `build_submission.py`; this is what produced `33.62502`. |

Levers 1-3 are research problems, not pipeline problems: each needs a circuit family that
does not exist in any public artefact today. Levers 4-5 are already exhausted and their
combined ceiling is `~0.5%`, i.e. `33.79` at best.

## 6b. Round evidence: the levers are empirically saturated (run `47844209231`)

A full branch round (240 min budget, optimizers enabled, salts `""`, `private-1`,
`private-2`, `private-3`) re-measured the frontier with the official verifiers:

| Task | Cost | Ratio | Verifier status | Optimizer outcome |
| :--- | ---: | ---: | :--- | :--- |
| `invsqrt` | `60,127.786` | `34.5393` | PASS, `Q=36`, 1433.25 Toffoli | `4.06e-6` Toffoli-equivalent gain (noise); 2 gates cancelled, qubits 36 -> 36 |
| `dqi` | `305,026,837,208` | `80.1223` | PASS, `Q=900`, `T=316,116`, 0 failed shots | no cost change |
| `dfthcsos` | `244,258,787.43` | `13.7379` | PASS, `Q_total=405`, `T=12,870`, `lambda_eff=46.8615` | `no_improvement`; gauge rejected (`gram_drift=0`, `lambda_eff` unchanged); OWL-QN refit infeasible; compact refits `(9,105,45)` `error_1=0.0943`, `(8,118,45)` `error_1=0.0938`, `(9,104,42)` `error_1=0.0943` — all far above the `0.020` gate |

Worst-salt GM `33.625019`, all four salts PASS, archive
`dec6310efcbca2b7f4505b71d1caff08d3e0703b9a760afa1a1ca8c0c1833cd0` (151,417,397 bytes).
The `dfthcsos` accept gate leaves exactly `5e-7` of `error_1`/`error_2` headroom
(`0.0199995` vs `0.020`) and `E_gap` sits `8e-8` above its floor, so every cheaper
factorization tried is infeasible by a factor of ~4.7 — this is a hard boundary, not a
search that needs more time.

The 240-minute round therefore confirms §5: no combination of an off-the-shelf optimizer,
a gauge rotation, a weight refit, or a compact re-factorization closes a `17.66%`
cost-product gap. Reaching `35.49916` requires a newly synthesized circuit family for at
least two of the three benchmarks.

## 6. Honest bottom line

- The best archive this repository can assemble and defend is the current frontier
  (`33.62502` locally / `33.62520` on Kaggle): that is **public-SOTA parity**, rank ~60-100.
- `35.49916` is `+5.571%` GM and `+17.66%` cost-product away. Nothing in the public corpus
  supplies it, and no reorganisation of the existing artefacts can manufacture it.
- Any future claim of a record must be backed by (a) an official-verifier PASS on the exact
  archive across multiple salts, (b) a completed Kaggle submission, and (c) the leaderboard
  number. None of those three exist for a `> 35.49916` archive today.

## 7. Session delta (2026-12-07 14:43–15:05 UTC)

- **Fresh top-10 harvest** (Actions run `47843695807`, manifest commit `ade0833`):
  10/10 entries carry output; the leaderboard gained `lestep/vqcc-hybrid-v36` (claimed
  `33.29009`, uses the shared `738527f3287c` dfthcsos family); `invsqrt` and `dqi` still
  deduplicate to a single artefact each; public frontier unchanged at `33.62521`.
- **Authenticated probe unchanged** (run `47841868425`, 14:26Z): record `35.49916` (#1),
  `35.43960` (#2), `35.03188` (#3); our best Kaggle score `33.62520` (ref `59482755`);
  `1 of 5` daily submission slots used. The `+17.66%` cost-product requirement is unchanged.
- **Analysis wave merged**: PRs `#1`, `#3`–`#14` landed on `main` (including the closed-form
  `score_model`, the always-submit `arena_submit_pipeline`, verifier-source probe
  `run_probe_verifiers.yml`, and the selective `chemistry_challenger`); `#2` closed.
  PR `#15` adds the complementary `analysis/STRATEGIC_ANALYSIS.md` + `circuit_anatomy`
  measurements.
- **Always-submit path exercised**: `arena_submit_pipeline` run `47847008652` dispatched on
  `arena/f0cd317d-…` (fresh download + optimizers, budget 150 min, salts `,private-1`,
  `submit=true`) to bypass the monotonic guard and consume a daily slot with the current
  frontier archive; result pending at time of writing.

## 8. Reproduction

```bash
# 1. authenticated state
KAGGLE_API_TOKEN=... PYTHONPATH=src python -m vqcc.probe_kaggle --out probe/kaggle_state.json

# 2. gap arithmetic (closed-form grader model + per-task shortfall)
PYTHONPATH=src python -m vqcc.score_model --target 35.49916

# 3. the round that produced the measured portfolio
gh workflow run build_and_optimize.yml --ref <branch> -f budget_minutes=120 \
  -f run_optimizers=true -f source_run_id=<latest download run>
```

## 9. Research-pipeline cross-check (2026-12-07 22:26 UTC)

Read-only review of the concurrent Research Pipeline on `arena/209e759e`
(`reports/measure.log`, `reports/invsqrt_analysis.json`, runs `47910878056` /
`47913515746`). Findings that bound the levers above:

- **`invsqrt` structural scan is not a new lever.** The raw top-10 artefact
  (`19ac00a3…`, `Q=36`, 1,762 toffoli-like) still carries 702 dead branches /
  6,254 cancellable gates, but the shipped archive already ran the same passes
  (§6b: 2 gates cancelled, `4.06e-6` gain). The scan re-measures the harvest
  input, not our output; shipped verifier `T=1,433.25` stands. Lever 1 remains
  synthesis-only.
- **`dqi` raw stats confirm the shipped deltas are tiny.** Harvested top-10 dqi
  (`0af13d33…`): `Q=900`, 318,962 toffoli-like, 132,046,043 ops, reaction depth
  40,915; shipped verifier `T=316,116` is only −0.9 % below the raw file — the
  optimizer's cancellation budget is spent. Any further `T` cut needs a
  different decoder compilation, not more cancellation.
- **`dfthcsos` cost-model sweep does not beat the shipped portfolio.** The sweep
  ranks by volume `T×Q` against a *model* "current" `(R9,B127,C45,β11)`
  `V=10,470,636` (model `Q=822`) — which is not the shipped config (β7, exact
  `T=12,870 × Q=405 → V=5,212,350`). Sweep best `(R5,B129,C45,β8)` has
  `V=5,980,414`, i.e. **1.147× the shipped volume**; to beat shipped cost
  `2.4426e8` it would need `λ_eff < 40.84` (ours `46.8615`), which the sweep
  never evaluates. No `dfthcsos` lever demonstrated; the phase's baseline is
  misaligned with the archive and should be re-anchored on `β7` before any
  conclusion is drawn from its `1.75×` "improvement" ratio.
- **Pipeline failure signature (for triage):** the `Measure exact component
  costs` step exits 128 when `git add -f reports/dfth_costs.json` runs and the
  sweep never wrote that file (`dfth_costs.main` prints JSON to stdout but only
  writes the file when passed an out path `ci_measure.py` does not supply).
  `measure.log` still carries the full sweep payload, so the data is usable
  despite the red step.
- **`dqi` peak = 60 confirmed (branch round `47904874968`, report
  `analysis/rounds/build-47904874968.json`).** The stream optimizer ran
  (`streaming_kmx_attempted=true`, 90 GB free, 132,100,188 → 131,992,298 lines,
  107,890 gates cancelled, 6 redraws) and produced `qubits_after=900` against
  `protected_syndrome_qubits=840` — i.e. **peak live ancillas = 60, zero
  renumbering headroom**. Lever 2 is therefore strictly a *gate re-scheduling*
  problem (shrink the simultaneous-live window of the 60 workspace qubits, or
  place workspace into idle syndrome windows); no compaction/renumbering pass
  can move `Q` below 900 as the gates stand. The cancelled 107,890 lines were
  Clifford-only (verifier `T` unchanged at 316,116) and the round selected
  `baseline` for `dqi`.
- **Branch round `47904874968` outcome (2026-12-07 22:25 UTC):** all four salts
  PASS, worst-salt GM `33.625033` — a `+1.3e-5` delta over the local floor
  `33.62502`, produced solely by the `invsqrt` optimizer's rotation-margin
  re-tune (baseline `60127.7864` → `60127.7686`, artefact `74b018f7`, gain
  `4.06e-6` — noise, not a lever). `dfthcsos`: `no_improvement` again (gauge
  rejected, refit infeasible, jsweep "no finite lambda_eff"). Kaggle best stays
  `33.62520`, so a `33.625033` main build must NOT be submitted —
  `submission_guard` compares against synced Kaggle state, not the local floor.
- **Pending datum:** main build `47905282137` (build step started 20:03 UTC)
  runs the same post-PR#47 code and should reproduce `33.625033`; its
  `submit_and_sync` will fire on completion (workflow_run, main, success) and is
  expected to be rejected by the guard (`33.625033 < 33.62520`). Watch for that
  rejection — it must not consume the last daily quota slot.
