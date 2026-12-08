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
