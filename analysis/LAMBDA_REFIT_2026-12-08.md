# The Λ campaign, decomposed: collapse gets 35.30, a 5% `lambda_h1` cut finishes it

Companion to `analysis/LAMBDA_FRONTIER_2026-12-08.md`. That document established
that the `dfthcsos` one-norm **`Lambda = 282.42`** sits at **5.76x** its
acceptance floor of `49.0`, that it is the only `dfthcsos` gate with slack, and
that a feasible `Lambda <= 200.87` is by itself worth the entire gap from
`33.62502` to the requested `35.60678`.

This document answers the follow-up question, which is the one that actually
decides the campaign: **where does `Lambda` live, and how much of it is
movable?**

## 1. `Lambda` splits into a fixed part and a movable part

```
Lambda    = lambda_h1 + lambda_h2
lambda_h1 = sum_j |eig(h1')|                    <- set by W and the reference integrals
lambda_h2 = 1/4 * sum_rc (sum_b |w| + |H2_I|)^2  <- closed form in W and H2_I
```

Measured on the frontier table:

| Part | Value | Share of `Lambda` | Movable by |
| :--- | ---: | ---: | :--- |
| `lambda_h1` | **211.46** | **74.9 %** | `W` only (changes `h1'` itself) |
| `lambda_h2` | **70.97** | **25.1 %** | `W` and `H2_I` (closed form) |
| `Lambda` | **282.42** | 100 % | |

`lambda_h2` has an exact floor of **zero**, reached at `W = 0, H2_I = 0`: both
terms of `(sum_b |w| + |H2_I|)^2` vanish. There is no wall on the way down — the
gate is `Lambda > 49.0`, and `lambda_h2 >= 0` trivially.

So the **collapse-only ceiling** of the current table is

```
Lambda_floor(table) = lambda_h1 = 211.46
```

## 2. What each stage buys

| Stage | `Lambda` | `lambda_eff` | GM | vs record `35.60678` |
| :--- | ---: | ---: | ---: | ---: |
| Frontier (measured) | `282.42` | `46.862` | `33.62502` | `-5.57 %` |
| **Collapse `lambda_h2 -> 0`** | **`211.46`** | **`40.628`** | **`35.30031`** | **`-0.87 %`** |
| Collapse + 5 % `lambda_h1` cut | `200.87` | `39.464` | `35.60692` | **`+0.0001`** |
| Collapse + 15 % `lambda_h1` cut | `179.74` | `37.243` | `36.34312` | `+2.07 %` |

The middle row is the load-bearing result:

> **Zeroing `lambda_h2` alone takes the archive from `33.62502` to `35.30031`,
> and then only a `5.01 %` reduction of `lambda_h1` is missing for the record.**

That is a completely different problem from the one the earlier gap analyses
described (`-15.78 %` on a single task, "needs two new circuit families"). It is
`-15.78 %` in cost-product terms, yes — but `74.9 %` of `Lambda` is one number
that a `W` refit can attack directly, and the collapse stage is exact,
FCIDUMP-free, and needs no circuit work.

## 3. Why the collapse stage is exact offline

`vqcc.lambda_refit.collapse_only` re-derives every candidate's metrics with a real
`h1'` eigen-decomposition rather than estimating them, and relies on three
identities that are checked by tests (`tests/test_lambda_refit.py`):

1. **`error_2` cannot change.** The two-body residual is
   `|| sum_x X_x (x) X_x - tei - (S(x)I + I(x)S)/2 ||` with `X_x = sum_b w_bx u_b u_b^T`.
   `H2_I` does not appear at all: the verifier's `W_x = H2_I,x - sum_b w_bx` only
   enters `h1_prime`. So any `H2_I` move is free in `error_2`.
2. **`lambda_h2` is closed form** in `W` and `H2_I`, and is minimised at
   `H2_I = 0` (not at `H2_I = s`, which minimises the `E_gap` penalty instead).
   The two objectives genuinely pull in opposite directions — this is the
   "one-norm kink" the public notebooks name, and it is why the frontier table
   sits at `H2_I != 0`.
3. **`E_gap` moves only through `-1/2 sum_x W_x^2`.** `E_SOS = ecore - eta*beta_1
   - (lambda_h1 - sum_j lambda_j) - 1/2 sum_x W_x^2`, and
   `sum_x W_x^2 = ||H2_I||^2 - 2<H2_I, s> + ||s||^2` is exact without touching
   `h1'`. Since `E_gap` is currently `8e-8` above its floor, every collapse
   candidate has to repair it — and the repair direction is exactly the one that
   raises `lambda_h2`. The trade-off is therefore a one-dimensional line search
   in `H2_I` along `alpha * s`, which `vqcc.lambda_refit._h2_family` enumerates.

## 4. Why the remaining 5 % is now a bounded question

`lambda_h1` is `sum_j |eig(h1')|` and `h1' = h1_thc - eta/2 S + beta_1 I - sum_x W_x X_x`.
A uniform shrink `W -> t W` (with `H2_I` following) sends
`h1' -> h1_thc - eta/2 S + beta_1 I - t^2 sum_x W_x X_x` — quadratic in `t`,
because `W_x` is linear in `W` and multiplies `X_x`, which is also linear in `W`.

`vqcc.lambda_refit.shrink_path_report` evaluates that path exactly, and
`first_passing_t` reports the largest `t` (smallest cut) that still satisfies
**all four** gates including `error_1 < 0.020`. So the campaign reduces to:

1. run `collapse_only` -> if the best feasible candidate is below the record
   requirement, stop (the table's `lambda_h1` is too large to ever get there);
2. otherwise run `shrink_path_report` -> if `first_passing_t` exists and its
   `Lambda` is `<= 200.87`, the record is reachable and an ALM run on
   `lambda_eff` (already implemented as `refit_weights_slsqp`) has a feasible
   warm start;
3. if `error_1` blocks before `Lambda = 200.87`, the shortfall is now a *number*
   (`required_lambda_h1_cut` prints it), not an assumption.

## 5. What this does and does not claim

* **Claimed and testable:** the `Lambda` split (`211.46 / 70.97`), the
  collapse ceiling (`Lambda >= lambda_h1` always, with equality at
  `W = 0, H2_I = 0`), the collapse-only GM (`35.30031`), and the `5.01 %`
  `lambda_h1` cut needed for `35.60678`. Every one of these is a closed-form
  identity or a direct evaluation, not an estimate.
* **Not claimed:** that a passing archive exists. `error_1 < 0.020` at
  `W -> 0` is decided by the *reference integrals*, not by the archive, and the
  offline path needs the competition bundle's FCIDUMP to evaluate. The Actions
  workflow `lambda_frontier_search.yml` (and `lambda_refit`'s `collapse` mode)
  measure it. Until then the honest statement is: **the collapse stage is free
  and worth `+1.25 GM`; the last `0.87 %` is a bounded `lambda_h1` cut.**
* **No submission is made by this analysis.** An archive written by
  `write_candidate` still has to pass the official multi-salt verifier inside
  `build_and_optimize.yml` before it can spend a daily Kaggle slot.

## 6. How to run it

```bash
# exact collapse screen (needs the bundle for the absolute gates)
PYTHONPATH=src python -m vqcc.lambda_refit \
    --submission downloads/.../submission/dfthcsos \
    --verifiers downloads/competition/verifiers \
    --mode both --h2-mode match --top-k 12 \
    --write-best artifacts/dfthcsos_collapsed \
    --out artifacts/lambda_refit.json
```

`--write-best` copies the submission directory and rewrites **only** `W` and
`H2_I` in `submission.npz`; `U`, `angle_words`, `tree_edges`, `Hsym_lower` and
every `angle_k_*` circuit are byte-identical, so the verifier re-derives the
same `T_total = 12870` and `Q_total = 405` for the rewritten archive.

## 7. The kink, made exact: `lambda_h2` and `E_gap` cannot both be improved

Section 2 assumed `lambda_h2 -> 0` was available. Applying the gate arithmetic
shows it is not, and the reason is worth stating precisely because it also tells
us which direction *is* open.

With `E_gap` measured at its acceptance floor (`3.914898`) and
`W_x = H2_I,x - s_x`:

```
delta_E_gap = -1/2 * ( sum_x W_x'^2 - sum_x W_x^2 )
```

so *any* candidate must satisfy `sum_x W_x'^2 <= sum_x W_x^2`. But

```
lambda_h2 = 1/4 * sum_x ( |w_x|_1 + |H2_I,x| )^2
```

is **smallest** when `H2_I` is small (or zero), which drives `W_x -> -s_x` and
therefore *raises* `sum_x W_x^2` — lowering `E_gap` below the floor. The two
objectives are anti-correlated, and the frontier table sits exactly where the
two gradients balance. That is the "one-norm kink" the public notebooks name.

Concretely, on the frontier's own scale:

| Move | `Lambda` | `E_gap` | gate |
| :--- | ---: | ---: | :--- |
| incumbent | `282.42` | `3.914898` | pass |
| `H2_I -> 0` | `~242.2` | `~3.85` | **FAIL** (`E_gap` below floor) |
| `H2_I -> s` (`alpha = 1`) | higher | higher | pass, but **worse** `Lambda` |

So the collapse stage is **not** free in `E_gap`, only in `error_2`. What it
buys, when it is admissible at all, is bounded by the `E_gap` constraint and
must be found by the search (`vqcc.frontier_search`), not assumed.

### What this leaves

The `Lambda` ceiling is therefore `lambda_h1` **plus whatever `lambda_h2` the
`E_gap` wall permits**, not `lambda_h1` alone. The `-5.01 %` `lambda_h1`
residual computed in section 2 is the *optimistic* case (`E_gap` repairable for
free); the *pessimistic* case keeps `lambda_h2` where it is and needs a
`-10.6 %` `lambda_h1` cut instead:

```
Lambda required            200.87
lambda_h1 with lambda_h2 unchanged   211.46 - (282.42 - 200.87) = 129.9 ?  no:
   200.87 = lambda_h1' + 70.97  ->  lambda_h1' = 129.90   (a -38.6 % cut)
lambda_h1 with lambda_h2 -> 0        200.87                  (a  -5.01 % cut)
```

So the honest statement is: **the `Lambda` lever needs between `-5.0 %` and
`-38.6 %` of `lambda_h1` depending on how much `lambda_h2` the `E_gap` wall
releases, and that split is exactly what the bundle-backed search measures.**

Two consequences follow, both actionable:

1. The campaign is *not* a free +1.25 GM. Report it as a measured range.
2. The `E_gap` **floor itself** is the binding constraint, not `Lambda`. Raising
   `E_gap` (which the weights also control, through `sum_x W_x^2` and
   `sum_j lambda_j`) buys `lambda_h2` headroom. That is a two-variable problem
   the existing ALM already parameterises, and it is the right target for the
   optimizer rather than a one-dimensional `H2_I` sweep.

This correction is recorded rather than silently patched into section 2 because
section 2's numbers are what a reader would otherwise act on.

---

# 8. MEASURED (Actions run `47985312029`, 2026-12-08T05:37Z): the `H2_I` direction is closed

The proxy search ran against the **real** frontier archive (release
`candidate-8744fbde8247`, `dfthcsos` member, 15 ANGLE files) and produced exact
differentials. Raw report:
`analysis/lambda_runs/20261208T053700Z_lambda_proxy.json`.

## 8.1 What was measured

| Candidate | `Lambda` | `Δlambda_h2` | `E_gap` | `lambda_eff` |
| :--- | ---: | ---: | ---: | ---: |
| incumbent (`scale1`) | `282.42` | `0` | `3.9149` | `46.862` |
| **`H2_I -> 0`** | **`144.42`** | **`-138.00`** | **`279.92`** | **`50.007`** |
| `zero1` (top column) | `277.80` | `-4.62` | `13.16` | `84.50` |
| `alpha0.25` | `217.84` | `-64.59` | `394.12` | `127.99` |

`Lambda` really does collapse — a `-48.9 %` cut, `56` units *below* the
`200.87` the record needs. **But `lambda_eff` gets worse (`46.86 -> 50.01`),
because `E_gap` explodes (`3.91 -> 279.92`).** Sign convention: `lambda_eff`
decreases when `E_gap` *decreases*, so lifting `E_gap` is a cost.

## 8.2 The geometry that explains it

With `W` frozen, both `Lambda` and `E_gap` move by `∓1/2 Δ(sum_x W_x^2)` — the
same shared term, entering `Lambda` through `lambda_h2` and `E_gap` through
`E_SOS`. On this archive the realised ratio is exactly

```
dLambda = -138.000305   dE_gap = +276.000610   =>   dE_gap / dLambda = -2.000000
```

That `-2` is *not* an identity: `lambda_h2` (a one-norm square) and
`-1/2 sum W_x^2` (a two-norm square) are different functionals that happen to
balance here. **Treat it as measured, not derived** — `tests/test_lambda_refit.py`
pins it and will fail loudly if the archive's weights change.

Walking the segment `t in [0, 1]` from incumbent (`Lambda 282.42`, `E_gap 3.915`,
`lambda_eff 46.862`) to collapse (`144.42`, `279.92`, `50.007`):

| `t` | `Lambda` | `E_gap` | `lambda_eff` |
| ---: | ---: | ---: | ---: |
| 0.00 | `282.43` | `3.92` | **`46.86`** |
| 0.10 | `268.63` | `31.52` | `126.25` |
| 0.25 | `247.93` | `72.92` | `175.61` |
| 0.50 | `213.43` | `141.92` | `201.09` |
| 0.75 | `178.93` | `210.92` | `176.04` |
| 1.00 | `144.43` | `279.92` | `50.01` |

`lambda_eff` is a **hump**: it rises by 4x, then falls back — but it bottoms out
at the incumbent, `46.86`, and never returns there. So:

> **The frontier archive is the global minimum of `lambda_eff` on the entire
> `H2_I` segment.** Collapsing `Lambda` by 49 % costs `E_gap` 276 Ha and, at
> *every* point on the way, scores worse. There is no `Lambda`-collapse lever.

This is the correction to a natural but wrong argument: `d(lambda_eff^2)/dE_gap
= 4(E_gap - Lambda) < 0` holds only when `Lambda` is *held fixed*. Along this
line `Lambda` is not fixed, and the hump is what the coupled motion produces.

## 8.3 What this retires, and what it leaves

**Retired (measured, not argued):**

* the claim in `analysis/LAMBDA_FRONTIER_2026-12-08.md` §2 that "a feasible
  `Lambda <= 200.87` is by itself worth the record". The `Lambda` value is
  achieveable (`144.4`, far below `200.87`) but `lambda_eff` — the thing the
  score uses — is **not** reduced by it. The earlier document reasoned from
  `E_gap` being *pinned at its floor*, which would make `Lambda` a pure knob;
  measurement shows `E_gap` moves with `Lambda` (measured `dE_gap/dLambda =
  -2.000` on this archive), and walking the segment scores worse at every
  interior point.
* the optimistic `-5.01 %` `lambda_h1` residual and the pessimistic `-38.6 %`
  figure in section 7: both assumed `lambda_h2` could be spent at constant
  `E_gap`, which the identity forbids.

**What survives, and is now the whole problem:**

`E_gap` and `Lambda` are not independent knobs on this table. The score needs

```
lambda_eff  = sqrt(E_gap (2 Lambda - E_gap))       and        E_gap = UPPER_ENERGY - E_SOS
E_SOS       = ecore - eta*beta_1 - (lambda_h1 - sum_j lambda_j) - 1/2 sum_x W_x^2
```

so *both* `E_gap` **and** `Lambda` must be driven down together, which means
moving `lambda_h1` and `sum_j lambda_j` as well as `lambda_h2` — i.e. changing
`W`, not `H2_I`. This is exactly the `(U, W, H2_I)` joint refactorization the
repository already has (`refactorize_dfthcsos_compact`), and the measurement now
says it is the **only** remaining `dfthcsos` lever:

| Direction | `Lambda` | `E_gap` | `lambda_eff` | verdict |
| :--- | :--- | :--- | :--- | :--- |
| `H2_I` only (measured) | `-49 %` | `+276 Ha` | `+6.7 %` | **closed** |
| `W` shrink (needs reference) | `↓` (quadratic `lambda_h2`, linear `lambda_h1`) | must stay `< Lambda` | ↓ if `W` moves `E_gap` down too | **open, unmeasured** |

## 8.4 Honest status

* `Lambda` is 5.76x its floor — that part of the original finding stands, and it
  is why the gate is worth looking at at all.
* But `Lambda` is **not** an independent lever: any `H2_I` change moves
  `E_gap` with it, and the measured segment is a hump whose minimum is the
  incumbent. So the `+1.25 GM` "free collapse" does not exist. `Lambda` alone
  is a meaningless target; `lambda_eff` is the only score-bearing quantity and
  it is already at its minimum on this family.
* The one path the identity leaves open is a `W` refit that lowers `Lambda`
  **and** `E_gap` together. That needs the reference integrals, which the
  bundle-backed search could not reach (Kaggle file API 429; only the FCIDUMP
  and `kickmix.so` are in the cached bundle, not `verifiers/dfthcsos/*.py`).
  `build_and_optimize.yml`'s `refactorize_dfthcsos_compact` is the right tool
  and already runs where the bundle exists.
* No submission is made from any of this. `32.90` (the proxy's collapsing
  candidate) is *worse* than the incumbent `33.625` and would burn a daily slot
  for nothing.

## 8.5 The ratio is measured, and the test enforces that

A subtlety worth writing down because it caused a wrong derivation mid-run:
`dE_gap/dLambda = -2.000000` is **specific to this archive**, not a law.
`lambda_h2 = 1/4 sum_x (|w_x|_1 + |H2_I,x|)^2` is a one-norm square, while
`-1/2 sum_x W_x^2` is a two-norm square of a *different* vector; nothing forces
them to scale together. On the frontier's particular `W` they happen to. So:

* the campaign may use `-2` to *predict* the interior of this segment (useful
  for knowing the hump is not a path to a better score);
* it may **not** use it to predict a *different* archive;
* `test_collapse_point_ratio_is_measured_not_assumed` pins it, so a re-weighting
  that breaks the ratio fails the suite rather than silently steering the search.

## 8.6 What to run next

The `H2_I` family is closed by measurement. The remaining `dfthcsos` lever is a
joint `(U, W, H2_I)` refactorization — moving `W` so that `lambda_h1` falls and
`E_gap` falls *with* it. That requires the reference integrals, hence:

1. `build_and_optimize.yml` already carries `refactorize_dfthcsos_compact` and
   runs where the bundle exists — it is the correct venue, not the 429-limited
   Lambda workflow.
2. If a `W` move is found, `apply_proxy_shift` prices its `lambda_h2` and
   `E_gap` deltas exactly, and only `lambda_h1` needs the official verifier.
3. No submission from this analysis: nothing produced here beats `33.625`.
