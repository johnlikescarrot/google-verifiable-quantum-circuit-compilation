# Measured frontier: the loader is the only lever, and `brot` is its floor

Generated 2026-12-10 on `arena/cad541e5`. **Everything below is a measurement made in
this session with the official verifier algebra** (`verifiers/dfthcsos/scoreinfra/*`,
FCIDUMP SHA-256 `e5a48af7…`, fixed shifts `7b7facf6…` — both re-hashed and matched),
not a forecast.

## 1. `brot` is pinned at 8 bits by the accuracy wall — proven, not assumed

The competition's shipped `dfthcsos` word table (`third_party/syed3000-…/submission.npz`,
`angle_words` integers in `[0, 255]`, i.e. **8-bit** words) was re-priced at every
`brot ≥ 8` by re-interpreting the *same* integer table at a wider word width, and at
every `brot < 8` by re-quantising it. Official gates: `error_1, error_2 ≤ 0.020`,
`Λ > 49`, `E_gap > 3.914898`.

| `brot` | `error_1` (mHa) | `error_2` (mHa) | `Λ` | `E_gap` | `λ_eff` | gates |
| ---: | ---: | ---: | ---: | ---: | ---: | :-- |
| 2 | 63 859.7 | 16 207.8 | 807.01 | 527.95 | 757.23 | **fail** |
| 3 | 46 864.9 | 7 097.6 | 525.60 | 246.55 | 445.41 | **fail** |
| 4 | 20 746.9 | 3 493.1 | 381.19 | 102.13 | 259.68 | **fail** |
| 5 | 9 443.2 | 1 682.3 | 323.02 | 43.96 | 162.69 | **fail** |
| 6 | 4 150.5 | 778.0 | 297.58 | 18.52 | 103.34 | **fail** |
| 7 | 2 175.6 | 423.0 | 289.06 | 10.00 | 75.37 | **fail** |
| **8 (shipped)** | **19.61** | **20.00** | **282.97** | **3.9149** | **46.907** | **PASS** |
| 9 | 117 965.7 | 18 261.9 | 844.95 | 565.90 | 797.54 | fail |
| 12 | 621 441.3 | 410 917.2 | 1 607.63 | 1 328.57 | 1 583.23 | fail |
| 16 | 754 997.9 | 521 175.4 | 1 758.34 | 1 479.28 | 1 736.05 | fail |

The drop from `brot = 8` to `brot = 7` is a factor of **111×** in `error_1` and **21×**
in `error_2`: this is a cliff, not a slope. `brot = 8` sits ~2 % and ~0.006 % under the
two acceptance walls (`19.61` vs `20.0`, `19.9988` vs `20.0`), so it is the only feasible
word width, and any re-quantisation below it is rejected outright.

**Consequence 1.** The model table in `analysis/SESSION_2026-12-10_cad541e5.md` §3 that
priced `brot 7→4` (GM 34.88) and `brot 7→3` (GM 38.13) is *infeasible*: those costs are
real but the circuits are rejected, so the score is `0`, not `34.88`/`38.13`. That table
is retained only as the score-if-feasible, and this file is the correction.

**Consequence 2.** Raising `brot` is also a loss: at `brot = 8` the loader shrinks
(`T_total 12870 → 11838`) but `Q_total` jumps `405 → 697` because `Λ` — hence the
initial rotation ancilla `β(N−1)` — rises with the one-norm of the wider word table.
Net cost `2.4426e8 → 3.8666e8`, GM `33.62502 → 28.85161`. Wider words are strictly worse.

## 2. So the only levers left are shape `(R,B,C)` and the loader's per-pass Toffoli count

At the feasible `brot = 8` word table and the verified incumbent `λ_eff = 46.8615`, the
`dfthcsos` cost is `λ_eff · T_total · Q_total`, and the record `35.66331` needs

```
cost product × 1.19389  (i.e. −16.23 %),  equivalently GM × 1.06081.
```

Two independent ways to get it inside `dfthcsos` alone:

| route | requirement | measured status |
| :--- | :--- | :--- |
| loader re-synthesis at fixed words/`brot` | per-pass Toffoli `3224 → 2182` (**−32.3 %**) | the ANF/linear-predictor compiler exists (`ANF_J_SWEEP`, `best_anf_plan`); never yet run with `kickmix` present, which PR #168 fixed |
| factorisation refit `(R,B,C)` | e.g. `(8,143,44)` already gives `T_total 12810` vs `12870` and `Q_total 415` vs `405` — a −0.4 % cost change | the `W`/`H2_I` refit machinery exists (`razor_refit`, `dfth_lambda`); the frontier is measured to be pinned by the `error_1/error_2` walls |

Loader budget curve (official cost model, incumbent shape, `J = 5`, `brot = 7`):

| loader Toffoli / pass | Δ vs now | `T_total` | `GM` |
| ---: | ---: | ---: | ---: |
| 3 224 (now) | +0.0 % | 12 870 | 33.62502 |
| 2 800 | −13.2 % | 12 022 | 34.39773 |
| 2 600 | −19.4 % | 11 622 | 34.78792 |
| 2 400 | −25.6 % | 11 222 | 35.19643 |
| 2 300 | −28.7 % | 11 022 | 35.40804 |
| **2 182.5** | **−32.3 %** | **10 787** | **35.66332** ← record |
| 2 000 | −38.0 % | 10 422 | 36.07489 |

## 3. Why the remaining `dqi` lever is closed too

`C_dqi = R(ε₊)·Q²·T` with `Q = 900`, `T = 316 116`, `R` at the zero-failure floor
`1.191260`. A −16.23 % `dqi`-only route needs `Q ≤ 826` (a decoder with 74 fewer wires)
or `T ≤ 264 783`. The measured live-ancilla peak is `60/60` with `840` protected syndrome
wires, so there is no renumbering headroom; a shallower RS(4095, 4025) decoder is new
circuit synthesis, not a transformation of the existing one.

`C_invsqrt = Q·(Toffoli + T/4)` with `Q = 36`, `1433` Toffoli-like, `33` rotations at the
equioscillation optimum. The fresh-synthesis probe measured the only alternative at
`Q = 40`, `34 170` Toffoli-like — **22.7× worse** (`COMPACT_PROBE.json`).

## 4. What this means for the record claim

`35.66331` requires a **new `dfthcsos` loader with 32 % fewer per-shot Toffolis at the
same 8-bit word table**, or a genuinely shallower `dqi` decoder. Neither is reachable by
selecting, re-packaging, re-scheduling for gauge, or re-quantising anything that exists in
the public corpus or in this repository. The `dfth_loader_sweep` run dispatched this
session is exactly the right experiment for the first route, and its result — pass or
fail — is the honest deliverable.

## 5. Reproduction

```bash
# the brot cliff (needs the official verifier tree + FCIDUMP + kickmix)
PYTHONPATH=src python - <<'PY'
import numpy as np
from scoreinfra import dfthc_math as M
from scoreinfra.reference import load_fixed_shifts, load_reference, check_fcidump
ref = load_reference(check_fcidump()); fs = load_fixed_shifts()
sub = np.load("downloads/.../dfthcsos/submission.npz"); p = {k: np.array(sub[k]) for k in sub.files}
S = M.symmetric_from_lower(p["Hsym_lower"], 76); b1 = float(fs["H1_I"]) - 0.5*np.trace(S)
w = p["W"]; W = p["H2_I"] - w.sum(axis=1)
for brot in (7, 8, 9):
    words = p["angle_words"] if brot == 8 else np.round(p["angle_words"] * 2.0**(brot-8))
    print(brot, M.evaluate_dfthc_angle_words(words, w, W, S, b1, ref, brot=brot,
               tree_edges=p["tree_edges"], energy_upper=-22140.27335))
PY

# the loader budget curve
PYTHONPATH=src python - <<'PY'
from vqcc.dfth_cost import total_costs
for T in (3224, 2800, 2400, 2182.5, 2000):
    c = total_costs(R=9, B=127, C=45, brot=7, angle_toffoli_per_pass=T, angle_qubits=128, batch_size=5)
    print(T, c["T_total"], c["Q_total"], c["T_times_Q"])
PY
```
