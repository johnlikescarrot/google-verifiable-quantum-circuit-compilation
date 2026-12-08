# The only joint lever: why `W` and not `H2_I`

Generated while closing the `H2_I` direction by measurement
(`analysis/LAMBDA_REFIT_2026-12-08.md` §8). This note exists because "cut
`Lambda`" was the campaign's target for a day and turned out to be the wrong
objective; this is the algebraic statement of what the right one is.

## 1. Where the two score quantities actually come from

Reading `vqcc/lambda_frontier.py::LambdaModel.evaluate` — the definitions, not
an approximation:

```
Lambda = lam_h1 + lambda_h2
lambda_h2 = 1/4 * sum_x ( |w_x|_1 + |H2_I,x| )^2

hw      = H2_I - sum_b w_b                        (the "big" weight vector)
E_SOS   = ecore - N*beta1 - (lam_h1 - sum_evals) - 1/2 * sum_x hw_x^2
E_gap   = UPPER - E_SOS
lambda_eff = sqrt( E_gap * (2*Lambda - E_gap) )
```

with `lam_h1 = sum_j |lambda_j|` of `h1'`, and `h1'` itself a function of the
`W`-contraction `coef = sum_c w_bc * hw_c`.

## 2. The asymmetry that decides everything

Differentiate the two objectives with respect to a weight change:

```
d(Lambda) = d(lam_h1)  +  d(lambda_h2)
d(E_gap)  = d(lam_h1)  -  d(sum_evals)  +  1/2 * d(sum_x hw_x^2)
```

* `lam_h1` appears in **both**, with the **same sign** — so a `lam_h1` cut
  lowers `Lambda` and `E_gap` together. That is *favourable* only if `E_gap` has
  headroom; on the frontier it has **none** (it is at its floor), so the sign
  that matters is that `lam_h1` is the only term in `Lambda` that is **not**
  tied to `sum_x hw_x^2`. That decoupling is what allows `Lambda` to fall while
  `E_gap` rises.
* `H2_I` never touches `lam_h1`. It moves only `lambda_h2` (via the one-norm)
  and `hw` (via the two-norm). On the frontier those two move in **opposition**,
  and §8 measured the consequence: `Lambda` falls `-48.9 %` while `E_gap` rises
  `+276 Ha`, and `lambda_eff` gets worse.

That is the whole reason the campaign's remaining work is a `W` refit and not an
`H2_I` sweep.

## 3. What a `W` refit has to achieve

Requirement, holding `E_gap` at its floor and lowering `Lambda` through a `W`
move (the only move that lowers both, per §2). Computed directly by
`gm_score` with `dfthcsos_cost = lambda_eff * T * Q`:

| `Lambda` | `lambda_eff` | GM | vs `35.60678` |
| ---: | ---: | ---: | :--- |
| `282.42` (frontier) | `46.8615` | `33.62502` | short |
| `250` | `44.0695` | `34.32063` | short |
| `228` | `42.0698` | `34.85603` | short |
| **`200.87`** | **`39.4645`** | **`35.606775`** | **exact crossing** |
| `190` | `38.3710` | `35.94184` | ahead |

So `200.87` is confirmed to the sixth decimal — but note *what* it is: the
`Lambda` at which `GM == 35.60678` **given `E_gap` stays at the floor**. It is
not a `lambda_eff` target (the `lambda_eff` there is `39.4645`, not `40.63`); the
two are different scalings of the same geometric-mean identity and conflating
them is an easy error. The `Lambda` ladder above is the operative one. The earlier document's error was not the number
`200.87`; it was assuming `E_gap` would stay at the floor while `Lambda` was cut
by an `H2_I` move. Under a `W` move that coupling is favourable instead of
adverse, because `d(lam_h1) < 0` helps both.

## 4. What this does NOT claim

* It does **not** claim such a `W` exists. The `Lambda` ladder below assumes
  `E_gap` is *held* at its floor, which requires `sum_x hw_x^2` and
  `(lam_h1 - sum_evals)` to move in exactly compensating amounts — plausible
  because both respond to the same `W`, but unproven. `h1'`'s spectrum is what it is;
  whether a smaller `lam_h1` is reachable at fixed `h1'` fidelity (`error_1 <
  0.02`) is an empirical question.
* It does **not** provide a number for `d(lam_h1)`. That needs the reference
  integrals, which is why `apply_proxy_shift` is explicit that its `lambda_h1`
  is an estimate.
* It does **not** reopen `H2_I`. That direction is measured closed.

## 5. Where the refit must run

`build_and_optimize.yml` already carries `refactorize_dfthcsos_compact` and
runs in the environment where `downloads/competition` exists. The Lambda
workflow (`lambda_frontier_search.yml`) cannot do it: its Kaggle file fetches are
429-throttled and `verifiers/dfthcsos/verify.py` has never entered the cache
(confirmed again in run `20261208T055537Z` — `verify_py: false`,
`kickmix_so: true`, `fcidump_bytes: 128128348`).

## 6. Test that pins §2

`tests/test_lambda_refit.py::test_lam_h1_is_the_only_shared_lever` asserts the
sign structure symbolically: a `lam_h1` decrement lowers both `Lambda` and
`E_gap`, while an `H2_I`-only move cannot change `lam_h1` at all. If either
definition in `lambda_frontier.py` is edited so the coupling changes, that test
must fail rather than let the campaign chase `H2_I` again.

## 7. The boundary, stated plainly (correction to §3)

§3's phrase "lower `Lambda` while keeping `E_gap` at its floor" is the right
algebra but understates the situation. `E_gap = 3.914898` **is** the acceptance
floor (`E_gap > 3.914898` is required to pass), so:

* `E_gap` **cannot decrease** — any candidate that lowers it fails the gate
  outright. This kills the "cut `lam_h1`, it helps both" intuition: there is no
  room for `E_gap` to fall.
* `E_gap` **must not increase** either, because at fixed `Lambda` a higher
  `E_gap` is a *loss*: `lambda_eff|(Lambda, E_gap+5) = 70.40` vs `46.86`.

So the only admissible direction is a **razor edge**: `E_gap` must remain within
a hair of `3.914898` while `Lambda` falls. That is a constrained problem, not a
free descent, and it is why the campaign has found so little slack: the archive
is pinned to a boundary in **both** coordinates.

| Direction | `Lambda` | `E_gap` | admissible? | `lambda_eff` |
| :--- | :--- | :--- | :--- | :--- |
| incumbent | `282.42` | `3.9149` | yes | `46.8615` |
| `H2_I -> 0` (measured) | `144.42` | `279.92` | yes, but bad | `50.0067` |
| `Lambda` down, `E_gap` down | `-` | `< floor` | **no — gate fails** | `nan` |
| `Lambda` down, `E_gap` held | `200.87` | `3.9149` | yes | `39.4645` |
| `Lambda` down, `E_gap` up | `-` | `> floor` | yes, but the gain shrinks | — |

The record therefore needs a `W` refit that reduces `Lambda` by `29 %` while
moving `E_gap` by **less than `1e-6` relative**. That is a much sharper
statement of the difficulty than "cut `Lambda`", and it is the honest one.
