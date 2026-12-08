# `Lambda` lever — feasibility of the dfthcsos one-norm campaign

Generated: `2026-12-08T04:23:49.973529+00:00`

## 1. The lever is numerically sufficient

| quantity | incumbent | needed for the record | floor |
| :--- | ---: | ---: | ---: |
| `Lambda` | `282.42` | `200.87` | `49.0` |
| `lambda_eff` | `46.8615` | `39.4644` | `19.1920` |

`E_gap` is floored at `3.914898`, so `lambda_eff` scales as `sqrt(2 Lambda E_gap)`.
A `-28.9%` cut in `Lambda` delivers the whole `x1.1874` product gain on its own — no new ANGLE family, no change to `T_total` or `Q_total`.

The acceptance floor is `49.0`, so the formal headroom is `x5.76`. Pushing `Lambda` all the way to the floor would score `45.2787` GM on this benchmark alone (record reachable alone: **True**).

## 2. But it is not reachable by perturbing the incumbent

| measurement | value |
| :--- | ---: |
| Gram off-diagonal RMS | `0.1147` |
| `error_2` change from a `w` sign flip (median) | `43.3%` |
| `error_2` change from a `w` sign flip (max) | `46.0%` |
| gate headroom of the frontier | `5.00e-09` relative |

The frontier's `error_2` is pinned within ~5e-7 *relative* of its gate while the
cheapest possible move (flipping weight signs, which is what the `W -> 0`/`Alpha`
families do) shifts the residual by tens of percent. Every such probe either
breaks the 20 mHa gate or lands in a worse `(Lambda, E_gap)` corner.

## 3. What the campaign therefore has to be

1. **A new Gram family, not a refit.** Same `(R, B, C) = (9, 127, 45)`, same `brot = 7`,
   same `Q_total = 405`, but re-synthesised angle words whose Gram residual is several
   times smaller than the incumbent's, leaving room to shrink `sum_x W_x^2` (which is
   what holds `E_gap` up) and with it `lambda_h1`.
2. **`error_1` is the binding wall for any weight change** — it is the norm of the
   reconstructed `h1'` against the quantised eigenvalue expansion, and it sits at
   `0.0199999999`. Any `W` move trades against it directly.
3. **`E_gap` must not fall**: it has `8e-8` of slack, so the `W` shrink that lowers
   `Lambda` cannot be bigger than the `sum W^2` term currently contributing to `E_gap`.

Read together: the `Lambda` lever is *large but gated by three walls that are all
already touched*. Converting it into score needs a genuinely better factorisation at
the same resource counts, which is why every closed-form route in this repository
terminates at `33.62502`.

Lambda carries 5.76x headroom and a -28.9% cut is exactly sufficient for 35.60678, so the lever is numerically sufficient but NOT reachable by perturbing the incumbent: the frontier's error_2 is pinned within 5e-7 relative of its gate while sign/scale recombinations of w move the residual by tens of percent. The campaign must therefore re-solve the factorisation (new Gram/word family at the same (R,B,C), brot and qubit count) to a residual several times smaller than the incumbent's, which is a synthesis problem, not a refit.
