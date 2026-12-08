# The `brot` lever on `dfthcsos`: mechanism, exact model, and its ceiling

2026-12-08. Everything below is reproduced by `src/vqcc/dfth_cost.py`:

```bash
PYTHONPATH=src python -m vqcc.dfth_cost --measured-T 12870 --measured-Q 405
```

## 1. Why `brot` is the only *unchanged-weights* lever left

`dfthcsos` scores `λ_eff · T_total · Q_total`
(`analysis/METRIC_INTERNALS_2026-12-07.md` §5). Of the three factors:

| factor | what moves it | status |
| :--- | :--- | :--- |
| `λ_eff` | the weight refit at fixed angle words | **exhausted** — 9 ppm over 14 generations; `error_1 = error_2 = 0.0199999999` against the `0.020` wall, `E_gap`/`Λ` at their floors |
| `T_total` | `2·angles_loader + outer + inner + 2(N−1)(2·brot−1)` | loader 11 at 238 CCX/pass is the public best; `J=11` is the minimum for `brot=7` |
| `Q_total` | `persistent + J·brot + max(temp, angles_temp)` | `J·brot = 77` words at `brot=7` |

The Givens term is the one component that is *linear in `brot` with a known slope*:
`2(N−1)(2·brot − 1)` with `N = 76`, so **every bit of `brot` removes exactly
`2·75·2 = 300` Toffolis** from `T_total`.

## 2. The exact model, anchored on the measured baseline

`dfth_cost.total_costs` models `T_total` and `Q_total` from `(R, B, C, brot)` and the
loader's mean Toffolis, but its absolute `Q_total` is **447**, not the official **405**
(the official `heuristic_costs` splits state-preparation persistence differently).
`brot_lever` therefore applies the **model deltas** to a measured anchor. Anchored on
the shipped frontier (`λ_eff = 46.861527858`, `T = 12,870`, `Q = 405`) it reproduces the
verified cost `244,258,684.73` to `5e-9` relative error:

| `brot` | `J` | pad | `ΔT` | `ΔQ` | `T_total` | `Q_total` | cost | cost gain | GM |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 7 (shipped) | 11 | 2 | — | — | 12,870 | 405 | 244,258,685 | — | — |
| 6 | 13 | 3 | −300 | +1 | 12,570 | 406 | 239,154,059 | **+2.09 %** | ×1.00706 |
| 5 | 15 | 0 | −600 | −2 | 12,270 | 403 | 231,721,352 | **+5.13 %** | ×1.01772 |
| 4 | 19 | 1 | −900 | −1 | 11,970 | 404 | 226,616,725 | **+7.22 %** | ×1.02530 |

`Q_total` barely moves because `J·brot` is only 77 words of a 405-qubit block
encoding, and `brot=6` even costs one word of padding (`J·brot = 78`).

**Ceiling.** The full `brot → 1` limit is `ΔT = −1,800` (a `−14 %` cost cut, `×1.05`
GM) and that limit is *unreachable*: the published `angle_words` use the full
`brot = 7` range. At `brot = 4` the quantization error is `2^-3` turns per rotation,
which is far outside the `error_1/error_2 < 0.020` gate at `λ_eff ≈ 46.9`. So the
realistic contribution of this lever, if the errors stay feasible at `brot = 6`, is
`+0.7 %` GM — not the `+5.6 %` the record needs.

## 3. Why it was silently unmeasurable before today

`optimize_dfthcsos`'s `brot` sweep called `requantize_angle_words` and wrote the new
`angle_words` **into `submission.npz`**, but never rewrote `angle_k_*.kmb`. The
official verifier derives `U` from the *circuits*
(`recover_words_from_circuits`), so every candidate was measured at `brot = 7` no
matter what the npz said. The sweep could therefore only ever report "no improvement"
— which is exactly what round `47844209231` recorded.

The sweep now materialises the family at the candidate `brot`
(`build_angle_k_family` + `write_kmx_family`), writes the matching npz, and spends one
official multi-salt verification on it. That converts `brot` from an unmeasurable knob
into a real, priced, verifier-gated candidate.

## 4. What this does and does not buy

* It buys a *measured* answer to "is a coarser word register feasible?", worth up to
  `×1.0253` GM (`dfthcsos` ratio `13.74 → 14.09`) if `brot = 4` were feasible, which the
  error gates make very unlikely, and `×1.0071` if only `brot = 6` is.
* It does **not** close the record gap. `35.60678` needs the cost product `×1.18765`;
  the entire `brot` lever, taken to an impossible `brot → 1`, is `×1.05` on one task,
  i.e. `×1.016` on the geometric mean.
* The honest ranking of remaining levers is unchanged from
  `analysis/GAP_TO_RECORD_2026-12-07.md` §5: `invsqrt` `Q 36 → 23` (`+18.3 %`), `dqi`
  `Q 900 → 840` (`+4.6 %`), and a new `dfthcsos` factorization family (`+5.5 %`). Each
  is a synthesis project; none is a parameter search.

---

# Addendum: why the `invsqrt` compact-synthesis lever (lever 1) cannot be cheap

`vqcc.compact_probe` exists to finally measure `build_compact_invsqrt_circuit`
(`Q <= 40`, from-scratch Chebyshev fixed-point `M^-1/2`), which every round has
skipped. `GAP_TO_RECORD_2026-12-07.md` §5 prices lever 1 as `Q: 36 -> 23` for
`+18.3 %` GM. That price assumes `T_eq` stays at `1670`. It cannot:

the compact design is **precision-bound by the reference tolerance itself.**
`chebyshev_fixed_point_model` evaluates the exact acceptance rule
(`max_rel_err < 2^-24 = 5.96e-8`, the verifier's `tol(x) = 2^-24/sqrt(x)` in
relative terms) over the whole input range:

| `keep_bits` | `max_rel_err` | `tol_ratio` (`err / 2^-24`) | verdict |
| ---: | ---: | ---: | :--- |
| 33 | `5.64e-08` | `0.946` | feasible (the design's default) |
| 31 | `5.86e-08` | `0.984` | feasible, 4 % margin |
| 30 | `7.14e-08` | `1.198` | **infeasible** |
| 29 | `9.22e-08` | `1.547` | infeasible |
| 28 | `1.28e-07` | `2.150` | infeasible |
| 27 | `1.76e-07` | `2.950` | infeasible |
| 26 | `3.31e-07` | `5.549` | infeasible |
| 25 | `5.70e-07` | `9.558` | infeasible |

So the compact family's arithmetic budget is `keep_bits ∈ {31, 33}`, and the
circuit length is dominated by the ~`keep_bits`-deep Toffoli circuits that carry
the polynomial coefficients (`w0..w3 = keep_bits, -4, -8, -12`). A `Q = 36 -> 23`
design therefore does **not** come with `T_eq = 1670`; it comes with whatever the
`keep_bits ~ 31` loader costs, which is the thing `compact_probe.yml` measures.

Consequence for the budget arithmetic: lever 1 is only profitable if

```
23/36 * T_eq_compact / 1670  <  (35.60678/33.6252)^-3 = 0.8421
=> T_eq_compact < 2,140 toffoli-equivalents   (a -28 % allowance vs today's 1670 * 36/23)
```

i.e. the compact circuit needs `Q <= 23` **and** `T_eq <= ~2,140` (it can afford to
be 28 % *longer* in toffoli-equivalents than the frontier, but not more). That is the
bar `compact_probe` now reports against, and it is a much more informative number than
"`Q` dropped".

## Corrected target arithmetic for 35.60678

`analysis/ROUND_2026-12-08_TARGET_3560678.md` quotes `1.18744x` for the required
cost-product multiplier. The exact value from the Kaggle-confirmed baseline
(`33.62520`) is

```
(35.60678 / 33.62520)^3 = 1.187652
```

i.e. **`-15.80 %`** on a single task or **`-5.57 %`** on each of the three. Both
documents agree to 2e-4 relative; this addendum records the exact figure so the gap
reports do not drift.
