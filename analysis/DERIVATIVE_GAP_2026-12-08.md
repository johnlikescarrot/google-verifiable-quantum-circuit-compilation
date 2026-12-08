# The record target, measured in derivatives (2026-12-08)

Session target: **`35.60678`**. Best Kaggle-confirmed score in this repository:
**`33.62520`** (ref `59500120`, `COMPLETE`, archive `38c9c78a3a5d`, 4/4 salts PASS
locally at worst-salt GM `33.62501925`).

This note does three things the previous notes do not:

1. states the gap in **derivative** form, so "saturated" becomes a number;
2. ranks the remaining levers by what one unit of change is actually worth;
3. separates what is **arithmetically impossible** from what is merely
   **unbuilt**.

Every figure is reproduced by `vqcc.score_model` / `vqcc.metric_sensitivity`
(the latter is exact against the verifier's own `dfthc_math.py`, see
`tests/test_metric_sensitivity.py`).

## 1. The gap

```
GM = (REF_invsqrt/C_invsqrt · REF_dqi/C_dqi · REF_dfthcsos/C_dfthcsos)^(1/3)
```

| quantity | value |
| :--- | ---: |
| current GM | `33.62501925` |
| target GM | `35.60678` |
| required GM multiplier | `1.058933` |
| required **cost-product** multiplier | `1.058933^3 = 1.187443` |
| equal split across three tasks | `-5.57%` each |
| single-task route | `-15.78%` on one benchmark |
| headroom (target ÷ actual top of the board) | `+0.30%` over `35.49916` |

The shift from `35.49916` to `35.60678` is itself `+0.30%` GM, i.e. the
cost-product multiplier moves from `1.17668` to `1.18744`: `+0.9%` more cost
reduction than the previously published target required.

## 2. Per-benchmark derivatives

For each benchmark `GM = (… · REF_b/C_b · …)^(1/3)`, so

```
d(log GM) / d(log C_b) = -1/3          (exactly, all three b)
```

which is why the three tasks are interchangeable in log space and why a
`-15.78%` cut on **one** task is equivalent to `-5.57%` on **all three**.

| task | measured cost | ratio | Q | gate margins |
| :--- | ---: | ---: | ---: | :--- |
| `invsqrt` | `60,127.79` | `34.5393` | 36 | rotations 33, `min_margin_units 58,803,290` |
| `dqi` | `3.05027e11` | `80.1223` | 900 | `R = 1.191260` = zero-failure floor |
| `dfthcsos` | `2.44259e8` | `13.7379` | 405 | `E_gap 3.914898`, `Lambda`, `error_1/2 < 0.020` |

### 2.1 `invsqrt` — closed, and provably so

`C = Q · (CCX + T/4)`, `Q = 36`, 33 rotations worth `235.8` Toffoli-equivalents
of `1670.2` total (`14.1%`). The single shared rotation `eps` is
`pi·min_margin/2^64/n_rot`, so dropping a rotation raises every other rotation's
synthesis budget: the whole rotation budget is worth `0.14%` of the cost.
Reaching `-15.78%` here would need `-263` Toffoli-equivalents out of a
`1,670` budget whose `1,433` CCX are the loader and the QFT. That is a
re-synthesis of the algorithm, not a tuning step.

### 2.2 `dqi` — the only lever with the right magnitude, and it is quadratic

`C = R(ε₊) · Q² · T`.

* `R` is at its floor. `R(1 − 2^−128^(1/102400)) = 1.19126046` is the **smallest
  possible** value with zero failed shots, and the bound is non-monotone at
  `k = 0` (one failure *lowers* `ε₊` to `≈2e-5`, `R ≈ 1.026`). So `R` is not a
  lever in expectation — but it is also not the lever the earlier notes claimed:
  **one failed shot in 102,400 costs ≈ 0.15% GM**, not 0.05.
* `Q` enters **squared**: `-36` qubits is `-8.0%` cost, i.e. `+2.79%` GM alone.
* For the equal-split `-5.57%`, `Q` must fall by `26` qubits (`900 → 874`);
  for the single-task route, by `70` (`900 → 830`).

The circuit is `m = 4095`, `n = 70`, `b = 12`: 4,095 `e`-register qubits plus
840 syndrome qubits plus 60 ancillas, `T = 316,116`. **This is the only place in
the competition where a single structural change has record-sized magnitude.**

### 2.3 `dfthcsos` — three independent knobs, and the derivative says which one is live

`C = lambda_eff · T_total · Q_total`, measured `lambda_eff = 46.8615`,
`T_total = 12,870`, `Q_total = 405`.

The metric is exactly

```
Lambda     = lambda_h1 + lambda_h2
lambda_h1  = sum_j |lambda_j|                       (spectrum of h1')
lambda_h2  = 1/4 sum_x (sum_b |W_bx| + |H2_I,x|)^2
E_SOS      = ecore - eta*beta_1 - (lambda_h1 - sum_j lambda_j) - 1/2 sum_x W_x^2
E_gap      = UPPER_ENERGY - E_SOS
lambda_eff = sqrt(E_gap (2 Lambda - E_gap))
```

so the exact partials at the measured point are

```
d lambda_eff / d E_gap   = (Lambda - E_gap) / lambda_eff     " negative if E_gap > Lambda
d lambda_eff / d Lambda  = E_gap / lambda_eff                " positive, always
d lambda_eff / d sum W^2 = -(Lambda - E_gap) / lambda_eff    " E_SOS carries -1/2 sum W^2
```

Two consequences that the "all constraints saturated" claim misses:

1. **`E_gap` has a floor, not a ceiling.** The verifier requires
   `E_gap > 3.914898` and nothing else; `lambda_eff` is a parabola in `E_gap`
   with its maximum at `E_gap = Lambda` and is decreasing for `E_gap > Lambda`.
   Whether "gap at floor" is good or bad depends on which side of
   `E_gap = Lambda` the archive sits — and that is a measurable sign, not a
   matter of interpretation. `metric_sensitivity.sensitivity()` returns it.
2. **Driving `W -> 0` (`H2_I -> s`) raises `E_gap` by `1/2 sum W^2`** while
   moving `lambda_h2` from `1/4 sum(l_x + |H2_I,x|)^2` to `1/4 sum(l_x + |s_x|)^2`.
   The two effects push `lambda_eff` in **opposite** directions; the winning
   side is decided by `d lambda_eff/d E_gap` versus the column-mass change. The
   `H2_I = 0` point is the `lambda_h2` floor but is *off* the `H2_I = alpha·s`
   line, so it must be scored separately — `h2_zero_scan()` does exactly that
   and reports which family wins under the strict margins
   (`error ≤ 0.019995`, `Lambda ≥ 49.0001`, `E_gap ≥ 3.9149`).

Neither knob touches a single circuit gate, so **if either wins, the archive's
`T_total`/`Q_total` — the whole denominator — is unchanged.**

For the record-sized routes on `dfthcsos`:

| route | needs | status |
| :--- | ---: | :--- |
| `lambda_eff` alone | `46.8615 → 39.46` (`-15.78%`) | needs `Lambda` at the `49.0` floor **and** a gap shift; the spectrum `sum |lambda_j|` is a property of `U`/`W`, so this is a refit, not a tweak |
| loader `T_total` alone | `12,870 → 10,839` | the ANGLE family is already `2×3,224`; `-2,031` Toffolis at identical angle words is a new XOR-oracle family |
| `Q_total` alone | `405 → 341` | `405` is `persistent 83 + J·brot 75 + max(temp 287, angle_temp)`; the 287 is the inner-state QROM temporary, already `k2`-optimised |

## 3. What is impossible versus what is unbuilt

| claim | verdict |
| :--- | :--- |
| "recombination of the top-10 can beat 35.49916" | **impossible.** The ten entries dedupe to 1 `invsqrt` (`19ac00a3…`), 1 `dqi` (`0af13d33…`), 2 `dfthcsos` npz families and 15 identical angle files. The pool is `1×1×2`; its best element *is* the current archive. |
| "`dqi` `R` can be pushed lower" | **impossible by construction.** `1.19126046` is the zero-failure Clopper–Pearson value; it is reached already. |
| "`invsqrt` rotation tuning closes the gap" | **impossible.** The entire rotation budget is `0.14%` of the cost. |
| "`dfthcsos` gates are saturated, so nothing is left" | **not established.** The gates bound `Lambda` and `E_gap` from *below only* (`error_1/2` from above). `lambda_eff` is non-monotone in `E_gap`, so saturation of a floor says nothing about the derivative's sign. This is what `metric_sensitivity` measures. |
| "`dqi` `Q 900 → 874`" | **arithmetically sufficient** (`-5.7%` cost) and **unbuilt**. 26 of 900 qubits, all in layout (syndrome packing, ancilla sharing), zero effect on `T`. |

## 4. Execution order

1. `Metric Sensitivity and Finalize` → `analysis/LAMBDA_SENSITIVITY.{json,md}`:
   the sign and magnitude of `d lambda_eff/d E_gap`, the `H2_I` family winner,
   and the `beta_1` scan, on the *actual* archive.
2. `Build and Optimize Submission` → structural optimizers
   (`dqi` ancilla scheduling, `dfthcsos` loader/`brot`/`J` sweeps) with four-salt
   verification.
3. Whatever wins is staged by `vqcc.finalize_submission`, uploaded by
   `vqcc.arena_submit`, and only counts as a record if Kaggle returns
   `public_score > 35.60678` on a `COMPLETE` submission whose exact SHA-256 was
   multi-salt verified locally.

No score in this document is claimed beyond the `33.62520` Kaggle already
returned.
