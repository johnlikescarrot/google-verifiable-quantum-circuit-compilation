# `Lambda` measured: the `lambda_h2` reshape is the record lever (2026-12-08)

Companion and correction to `analysis/LAMBDA_FRONTIER_2026-12-08.md` and
`analysis/LAMBDA_REFIT_2026-12-08.md`. Those documents establish the load-bearing
facts — `Lambda = 282.42` sits at **5.76×** its `49.0` floor, and
`lambda_eff = sqrt(E_gap (2 Lambda − E_gap))` makes `Lambda` a pure multiplicative
cost knob with `T_total`, `Q_total` and every ANGLE circuit untouched. This note
replaces their **estimated** split of `Lambda` with the verifier's own numbers.

Every figure below is produced by `vqcc.metric_sensitivity_cli` in the
`Metric Sensitivity and Finalize` workflow (run `47986546139`) against the
unpacked `arena-38c9c78a3a5d` archive and the official
`dfthcsos/scoreinfra/dfthc_math.py`, and is stored verbatim in
`analysis/LAMBDA_SENSITIVITY.{json,md}`. The model cross-checks against
`DFTHCModel.evaluate` with **zero** relative error on `lambda_eff`, `Lambda` and
`E_gap`:

```json
"cross_check": {"lambda_eff_rel_error": 0.0, "Lambda_rel_error": 0.0, "E_gap_abs_error": 0.0}
```

## 1. The measured split is the opposite of the estimate

| part | `LAMBDA_REFIT` estimate | **measured** | share of `Lambda` |
| :--- | ---: | ---: | ---: |
| `lambda_h1 = sum_j |lambda_j|` | 211.46 | **13.911** | **4.9 %** |
| `lambda_h2 = 1/4 sum_x (l_x + |H2_I,x|)^2` | 70.97 | **268.514** | **95.1 %** |
| `Lambda` | 282.42 | **282.425** | 100 % |

The archive's `h1'` spectrum is almost perfectly balanced — 61 of 76 eigenvalues
negative, negative mass `-13.0095` against positive mass `+0.9014` — so
`sum_j |lambda_j|` is small while `lambda_h2`, a **quadratic in the per-column
mass**, carries 95 % of the one-norm.

Two sentences follow, and they change the plan:

* `LAMBDA_REFIT`'s collapse ceiling `Lambda >= lambda_h1` is **not** `211.46`; it
  is `13.911`. Collapsing `lambda_h2` alone would take `Lambda` to **4.9 % of its
  current value**, far below both the `49.0` acceptance floor and the `200.87`
  the record needs — i.e. the collapse direction is **not** the binding
  constraint. `Lambda` is bounded from **below**, so this is a
  "you cannot go too far, only not far enough" lever.
* The earlier statement that "`lambda_h1` is 74.9 % of `Lambda` and needs a
  `-5.01 %` cut" is replaced by: **`lambda_h1` is 13.9 and is not worth
  attacking at all.** 100 % of the work is `lambda_h2`.

## 2. What the record needs from `lambda_h2` alone

Holding `T_total·Q_total = 12,870 · 405 = 5,212,350` and `E_gap` at its floor:

| `Lambda` | `lambda_eff` | `dfthcsos` cost | GM | vs `35.60678` |
| ---: | ---: | ---: | ---: | :--- |
| `282.425` (now) | `46.8615` | `244,256,558` | `33.62512` | `−5.57 %` |
| `260.0` | `44.9494` | `234,290,380` | `34.09530` | `−4.25 %` |
| `240.0` | `43.1720` | `225,027,757` | `34.55683` | `−2.95 %` |
| `220.0` | `41.3199` | `215,367,130` | `35.06599` | `−1.52 %` |
| `200.87` | `39.4645` | `205,702,650` | **`35.60678`** | **on the line** |
| `180.0` | `37.3368` | `194,612,485` | `36.27068` | **`+1.86 %`** |
| `160.0` | `35.1773` | `183,356,288` | `36.99821` | `+3.91 %` |
| `49.0` (floor) | `19.1920` | `100,035,518` | `45.27876` | `+27.2 %` |

So the record needs

```
lambda_h2: 268.514 -> 187.0     (-30.4 %)
```

with `lambda_h1` untouched. Because `lambda_h2 = 1/4 sum_x (l_x + |H2_I,x|)^2`
is a **sum of 405 squares** of a non-negative quantity `l_x + |H2_I,x|`, a uniform
`-30.4 %` on every column mass is *exactly* sufficient, and the objective is
convex in the column masses individually — there is no combinatorial obstruction,
only the two gates that `H2_I` also controls.

## 3. Why the two `H2_I` modes both fail as-naive, and what to do instead

`H2_I` is the only free variable that moves `lambda_h2`, and it moves two other
things at once:

```
lambda_h2(H2_I) = 1/4 sum_x (l_x + |H2_I,x|)^2          -> minimised at H2_I = 0
E_gap(H2_I)     = UPPER - E_SOS + 1/2 sum_x W_x^2       -> 1/2 sum W^2 penalty
                  W_x = H2_I,x - s_x                     -> zero penalty at H2_I = s
```

The exact fixed-spectrum scans in `LAMBDA_SENSITIVITY.md` measure both ends:

| scan | endpoint | `Lambda` | `E_gap` | `lambda_eff` | verdict |
| :--- | :--- | ---: | ---: | ---: | :--- |
| `H2_I = alpha·s` | `alpha = 0` (now) | 282.43 | 3.915 | 46.86 | incumbent |
| `H2_I = alpha·s` | best feasible `alpha = −0.44` | 284.54 | 8.153 | 67.63 | **worse** — mass grows |
| `H2_I = 0` | `lambda_h2` floor | — | — | — | **infeasible**: `E_gap` penalty `1/2·sum s^2` is huge |

Both naive endpoints fail because they trade the *wrong* quantity: driving to
`H2_I = 0` minimises `lambda_h2` but adds `1/2 sum_x s_x^2` to `E_SOS`, and
`E_gap` is already `8 × 10⁻⁸` above its `3.914898` wall.

The feasible direction is the one neither scan parameterises: **shrink the
magnitude of `H2_I` while keeping `W = H2_I − s` small enough that
`1/2 sum W^2` does not eat the `E_gap` floor.** Concretely, for a scalar
`t in [0, 1]` the candidate family

```
l_x(t)     = sum_b |w_bx(t)|            with W_small(t) = t·W_now
H2_I,x(t)  = s_x(t) + t·W_now,x          (so W is exactly t·W_now)
column mass m_x(t) = sum_b|w| + |H2_I| -> approximately t·m_x(0) + (1-t)·|s_x|
```

interpolates from the incumbent (`t = 1`, `E_gap` penalty unchanged) towards the
`H2_I → s` end (`t = 0`, zero penalty, `lambda_h2` at `1/4 sum(l_x + |s_x|)^2`).
**The required `-30.4 %` on `lambda_h2` is a point on that line, and `E_gap`
monotonically improves along it.** That is the search `lambda_refit` should run,
and it is a refit of `W` + `H2_I` only: `U`, `tree_edges`, `angle_words`,
`Hsym_lower` and all 15 `angle_k_*` circuits stay byte-identical, so the verifier
re-derives the same `T_total = 12,870` and `Q_total = 405`.

## 4. The `E_gap` derivative, measured

```
d lambda_eff / d E_gap   = (Lambda - E_gap) / lambda_eff = +5.943257
d lambda_eff / d Lambda  = E_gap / lambda_eff            = +0.083542
d lambda_eff / d sum W^2 = -5.943257
```

Two things to read off:

1. `past_vertex = False` — with `E_gap = 3.91` and `Lambda = 282.4`, the archive
   is far on the **rising** side of the parabola. More `E_gap` is *good* here, and
   `sum W^2` is therefore **expensive**: every unit of `sum_x W_x^2` costs
   `5.94` of `lambda_eff` at the current point. This is precisely why `H2_I = 0`
   loses — it adds `sum s^2` to `sum W^2` — and why any reshuffle of `H2_I` must
   be checked against `lambda_eff`, not against `lambda_h2` alone.
2. `d lambda_eff / d Lambda = 0.0835`, i.e. **`lambda_eff` moves only `1/12` as
   fast as `Lambda`**. A `-30.4 %` cut of `Lambda` is a `-15.8 %` cut of
   `lambda_eff`, which is exactly the `x1.1874` product the record needs — the
   arithmetic in §2 is the same statement in the other parameterisation.

## 5. `beta_1`: a real lever, but the wrong side of the wall

The identity-shift scan (spectrum and eigenvectors held fixed) reports a
`7.07×` gain at `beta_1 = 0.811`, from `lambda_eff 320.5 → 45.3`. That number is
**an artefact of the fixed-spectrum approximation**, not a candidate: at
`beta_1 ≈ 0.81` every eigenvalue flips sign, so `lambda_h1 → sum(lambda_j + b)`
grows to `49.55` and `E_SOS` loses `η·b` — the scan is comparing points whose
`h1'` is not the archive's `h1'`. What survives the artefact is the **sign
structure**: the spectrum is 61/76 negative with total mass `−12.108`, so an
identity shift is genuinely worth something, but realising it requires
re-deriving `error_1` at the shifted spectrum, which needs `DFTHCModel.evaluate`
(implemented; not run here). Treat `beta_1` as the **second** lever, behind
`lambda_h2`.

## 6. Revised execution order

| # | action | expected | cost |
| ---: | :--- | :--- | :--- |
| 1 | `lambda_refit` on the **`H2_I → s` line with `W = t·W_now`** (§3), scanning `t` and re-deriving `error_1` exactly | `lambda_h2 −30.4 %` ⇒ `Lambda 200.87` ⇒ **GM 35.60678** | numerical refit, no circuit work |
| 2 | if `error_1` blocks before `t*`, the shortfall is a number (`required_lambda_h2_cut`), not an assumption | — | — |
| 3 | `beta_1` shift with a full `DFTHCModel.evaluate` re-derivation | secondary | numerical refit |
| 4 | only if both stall: `dqi Q 900 → 874` (`-5.7 %` cost, `+1.9 %` GM) | — | new decoder layout |

Nothing in this document is a submitted score. The only Kaggle-confirmed number
remains **`33.62520`** (ref `59500120`, `COMPLETE`, 4/4 local salts PASS at
`33.62501925`).
