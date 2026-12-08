# The `Lambda` campaign, measured: the lever is real but the direction is closed

**Branch:** `arena/122eb94e-google-verifiable-quantum-circ`
**Runs:** `Lambda Frontier Search` 47998977519 (success) / 47997326766 (success)
**Reports:** `analysis/lambda_runs/20261208T060602Z_lambda_search.json`,
`analysis/lambda_runs/20261208T060602Z_lambda_refit.log`

This note is the first *trustworthy* measurement of the `dfthcsos` `Lambda` lever
in this repository. Previous notes (`LAMBDA_FRONTIER_2026-12-08.md`,
`LAMBDA_MEASURED_2026-12-08.md`, `LAMBDA_LEVER.md`) established the arithmetic
but **could not run the search**: every attempt died in the loader. The five bugs
that caused that are fixed in this branch (see the PR description), and the
search now reproduces the verifier's own numbers.

## 1. The model is now verifier-exact

Reading the base metrics off the shipped frontier archive:

| quantity | measured | verifier / prior record | agreement |
| :--- | ---: | ---: | :--- |
| `Lambda` | `282.42488304` | `282.425` | exact |
| `lambda_h1` | `13.91085946` | `13.911` | exact |
| `lambda_h2` | `268.51402358` | `268.514` | exact |
| `E_gap` | `3.914898000021` | `3.914898` | `2.1e-11` above the floor |
| `lambda_eff` | `46.86152786` | `46.8615` | exact |
| `error_1` | `0.019999999960` | `< 0.020` | headroom `4.0e-11` |
| `error_2` | `0.019999999963` | `< 0.020` | headroom `3.7e-11` |

`error_2` is the number that mattered. Before this branch the search reported
`12.18` for it, which marked **every** candidate infeasible and would have been
read as "the lever does not work". It is now `0.019999999963` — matching the
verifier and confirming the `t=1.0` incumbent sits on the gate, not outside it.

## 2. The search result: exactly one feasible point

24 candidates screened, 10 exact-checked, **1 feasible**:

| label | `Lambda` | `lambda_eff` | `error_1` | `error_2` | `E_gap` | feasible |
| :--- | ---: | ---: | ---: | ---: | ---: | :--- |
| **`scale1` (incumbent)** | **282.42** | **46.862** | **0.0200** | **0.0200** | **3.9149** | **YES** |
| `scale0.9` | 371.4 | 320.4 | 9.02 | 2.31 | 183.6 | no |
| `alpha1` (`H2_I = s`) | 536.0 | 535.9 | — | — | 540.9 | no |
| `scale0` / `alpha0` | 144.4 | 50.01 | — | — | 279.9 | no |
| `zero1` | 277.8 | 84.50 | — | — | 13.16 | no |

The best feasible candidate is the archive we already have. `lambda_eff` cannot
be improved by any screened move.

## 3. The `W`-shrink path moves the wrong way — and this is the decisive part

`lambda_refit --mode shrink` walks `W -> t*W` with `H2_I -> t*H2_I` (`h2_mode=match`),
i.e. along the direction `LAMBDA_MEASURED_2026-12-08.md` §3 predicted would
interpolate *towards* a feasible `-30.4%` `lambda_h2` cut while `E_gap` "monotonically
improves":

| `t` | `Lambda` | `lambda_eff` | `error_1` | `error_2` | `E_gap` | passes |
| ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| **1.00** | **282.4** | **46.86** | **0.0200** | **0.0200** | **3.91** | **YES** |
| 0.95 | 327.2 | 230.78 | 4.66 | 1.19 | 95.3 | no |
| 0.90 | 371.4 | 320.42 | 9.02 | 2.31 | 183.6 | no |
| 0.80 | 452.6 | 439.86 | 16.98 | 4.39 | 346.0 | no |
| 0.60 | 586.3 | 585.69 | 30.42 | 7.80 | 613.5 | no |
| 0.50 | 638.9 | 633.87 | 35.42 | 9.14 | 718.6 | no |

`first_passing_t = 1.0`. **Every step away from the incumbent is worse on all
four axes simultaneously** — `Lambda` up, `lambda_eff` up, `error_1` up,
`error_2` up, `E_gap` up. The shrink path is not a path to the record; it leaves
the feasible set immediately and never returns.

The reason is now measurable rather than argued: `lambda_h2 = 1/4 sum_x (|w|_x + |H2_I,x|)^2`
is a sum of squares of a **non-negative** quantity. A *uniform* rescale of `W`
does not shrink the column mass in the way the interpolation assumed, and the
`E_gap` term `1/2 sum_x W_x^2` that the shrink was supposed to buy moves `E_gap`
*up*, which is not the binding direction (`past_vertex = False`). The predicted
"free" `-30.4%` on `lambda_h2` does not exist along this line.

## 4. What this settles, and what it rules out

Settled:

* The `Lambda` lever is **arithmetically** still sufficient: `Lambda 200.87`
  would score `35.60678`, and `Lambda = 49` would score `45.28`.
* It is **not reachable by any refit of the stored numbers.** `W`, `H2_I`
  rescaling, `alpha*s` families and top-column zeroing are all exhausted; the
  incumbent is the unique feasible point in a 34-candidate neighbourhood.

Ruled out (do not retry):

* `H2_I = alpha*s` sweeps — reported gains are always *worse* `lambda_eff`
  (`LAMBDA_MEASURED` §3 already flagged this; now confirmed exactly).
* Uniform `W -> t*W` shrink in any of the three `h2_mode`s — passes only at `t=1`.
* Treating the earlier "collapse ceiling is `lambda_h1 = 13.9`" as headroom: the
  collapse direction is not binding, but reaching it costs `error_1` and `error_2`
  far outside the `0.020` gates.

## 5. Consequence for the record

Obtaining `> 35.60678` therefore requires a **new `dfthcsos` factorization** —
a Gram/word family whose `error_1` and `error_2` residuals are several times
smaller than the incumbent's at the *same* `(R, B, C) = (9,127,45)`, `brot = 7`,
`Q_total = 405`, so that the column masses can be shrunk without touching the
gates. That is a synthesis problem, exactly as `LAMBDA_LEVER.md` concluded — but
it is now a *measured* conclusion from a search that ran, not an inference from a
search that crashed.

The same reasoning applies to the other two benchmarks: `invsqrt` needs a
`Q 36 -> ~24` re-synthesis and `dqi` needs `Q 900 -> ~826`, both below their
structural floors. **No archive above the Kaggle-confirmed `33.62520` exists**, and
the public top-10 corpus deduplicates to a hard ceiling of `33.62521`.

The honest status is unchanged: the requested `35.60678` is not achievable by
selecting, recombining or refitting any of the artifacts this account or the
public corpus holds. What changed today is that five loader bugs no longer stand
between a future campaign and its first real measurement.
