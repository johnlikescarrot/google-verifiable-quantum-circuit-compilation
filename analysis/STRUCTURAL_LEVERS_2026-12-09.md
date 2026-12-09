# Structural levers, ranked by measured evidence — 2026-12-09

This note is the *decision layer* of the 2026-12-09 session. `FULL_REPOSITORY_STUDY_2026-12-09.md`
(PR #121, merged) audited the repository and stated the gap. This note converts that audit into
one ranked table of every lever that could move `GM` from `33.62502` toward `35.60678`, so that
Actions time and the daily quota are spent on the best-ranked one rather than on the most
familiar one.

Nothing here claims a score. Every row cites either a committed measurement or a command that
reproduces it.

## 1. The only two things that matter

```
C_dfthcsos = λ_eff · T_total · Q_total
T_total   = 2·toffoli_per_pass(ANGLE family) + outer_state_prep + inner_state_prep + 2(N−1)(2·brot−1)
Q_total   = outer_persistent + inner_persistent + J·brot + max(outer_temp, inner_temp, angles_temp)
```

Measured incumbent (`(R,B,C)=(9,127,45)`, `brot=7`, `N=76`), reproduced by
`vqcc.dfth_cost.SpinFreeCosts`:

| term | value | share of `T_total` |
| :--- | ---: | ---: |
| `angles_toffoli` (the `ANGLE_k` family) | **6 448** | **50.1 %** |
| `outer_state_prep` | 335 | 2.6 % |
| `inner_state_prep` | 4 137 | 32.1 % |
| `givens_rotations` | 1 950 | 15.1 % |
| **`T_total`** | **12 870** | |

So **the loader is half the benchmark** and `angles_toffoli` is priced as the *mean per-shot*
Toffoli count of `U_T` followed by `U_T†` (`METRIC_INTERNALS_2026-12-07.md` §5). Dead-entry
alignment, ANF compression and linear-predictor sharing are *directly* priced. That is the
single highest-leverage quantity in the competition that is still under-exploited.

## 2. Ranked lever table

| # | Lever | Magnitude if fully realised | Measured status | Cost to test |
| ---: | :--- | :--- | :--- | :--- |
| 1 | **`ANGLE_k` loader re-synthesis** (ANF / linear-predictor / dead-word alignment at fixed words and `brot`) | `T_total` −15.8 % = **+5.9 % GM** = the whole record | partially built (`synthesize_anf_table`, `best_anf_plan`, `ANF_J_SWEEP`, `requantize_angle_words`); never run as a single fixed-word sweep priced by `costs_prepare` | one dedicated workflow, no Kaggle quota |
| 2 | `dfthcsos` `brot` 7→4 re-quantisation | `T_total` −6.9 %, `Q` −3.7 % ≈ **+3 % GM** | bounded: `brot<7` changes recovered word precision; `brot=6` measured to break the 20 mHa wall | included in #1's sweep |
| 3 | `dqi` decoder `T` −16 % (`316 116 → 266 000`) | **+5.9 % GM** on one task | needs a new Chien/Forney family; no builder exists | days of `kickmix` work |
| 4 | `dqi` `Q 900 → 874` | +1.9 % GM | zero renumbering headroom (60 live ancillas vs 840 protected syndrome wires) | blocked |
| 5 | `dfthcsos` `λ_eff` refit (`Λ 282 → 240`) | up to +5 % GM | measured shut: `E_gap` anti-correlated through the same variable; `w` sign flips move `error_2` by 43 % vs `5e-9` headroom | blocked |
| 6 | `invsqrt` `Q 36 → 34` | +3 % GM | blocked: 22-qubit `x` register + clean scratch | blocked |
| 7 | `invsqrt` compact re-synthesis | −15.8 % needed | **measured 22.7× worse** (Q=40, 34 170 Toffoli) | closed |
| 8 | Recombination of public artifacts | 0 | **measured**: 1×1×3 unique artifacts, 0.0001 GM spread | closed |

Lever 1 dominates every other option: it is the only one whose *ceiling* is the record itself,
whose *mechanism is already implemented*, and whose *test costs no Kaggle slot*.

## 3. Why lever 1 has not been realised yet

Three separate facts in the repository explain it, and together they are the specification for
the sweep:

1. **`J` is already minimal.** `word_registers(7) = (11, 2)`, i.e. `J = ⌈75/7⌉ = 11` with 2
   padding words. `angles_persistent = J·brot = 77`, so `brot` and `J` trade qubits 1:1 and the
   minimum of `J·brot` over feasible `(J, brot)` with `J·brot ≥ 75` is exactly 77 at `brot ∈ {5,7}`.
2. **The word content is a hard constraint.** The verifier *recovers* the angle words from the
   circuits (`recover_words_from_circuits`) and compares them to `submission.npz`, so a loader
   rewrite may change *how* a word is written but never *which* word is written. That is what
   makes the loader the safe lever: it cannot break `error_1`/`error_2`/`E_gap`/`Λ`.
3. **Ranking has been done with the wrong `Q`.** `vqcc.dfth_cost.search_configs` models
   `angle_qubits = QUBIT_CAP = 128` when the real family is unknown, which inflates
   `angles_temp = 128 − 10 − 77 = 41` and pushes `Q_total` from the measured **405** to a
   predicted **447** (`max(inner_temp=287, 41)` — so actually `Q_total = 83 + 77 + 287 = 447`
   versus the official 405, a **10.4 % `Q` overstatement**). Any offline ranking built on
   `search_configs` therefore mis-ranks shapes. The sweep in PR S2 must price candidates with
   `costs_from_official(...)` / the real `quantum_costs` on the actual circuits.

## 4. What PR S2 (loader sweep) will do, concretely

1. Seed the workspace with the verified frontier archive and the official verifier tree.
2. For the **fixed** word table (`angle_words`, `brot=7`, `J=11`, `(R,B,C)=(9,127,45)`), build
   the `ANGLE_k` family under a grid of loader strategies already present in
   `optimizers/dfthcsos_opt.py` (`ANF_J_SWEEP`, `ANF_SEED_RESTARTS`, dead-entry alignment
   `amp_tol ≤ 1e-13`, batch-width sweep) plus the reference-QROM family.
3. Price every candidate with the official `costs_prepare` model — **not** the offline
   heuristic — and keep the predicted argmin only.
4. Verify the argmin with the official verifier across all four salts.
5. Publish `< 450 MB` evidence: predicted vs measured `T_total`, `Q_total`, `λ_eff`, and the
   archive SHA-256.

Exit criterion for the PR: a `verification_summary.json` with `all_salts_pass = true` and a
`worst_salt_gm_score` **strictly greater than 33.62501925**. If the sweep returns nothing above
the incumbent, the PR records that as the measurement (a bounded, honest negative) and the
session's submission stage falls back to the best verified archive — still uploading it, per the
session instruction.

## 5. Reproduction

```bash
# the T_total decomposition above
PYTHONPATH=src python - <<'PY'
from vqcc.dfth_cost import SpinFreeCosts, word_registers
m = SpinFreeCosts(R=9, B=127, C=45, beta=7)
print(m.outer_state_prep(), m.inner_state_prep(), m.givens_rotations(), m.heuristic_toffoli())
print(m.heuristic_qubits(), word_registers(7))
PY

# the two-GM-identity arithmetic
PYTHONPATH=src python -c "from vqcc.score_model import plan_for_target; print(plan_for_target(35.60678))"
```
