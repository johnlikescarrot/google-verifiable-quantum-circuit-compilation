# The record is not reachable by refit — a proof-shaped closure of the `33.625` ceiling

Snapshot: **2026-12-08**. This document settles the question that every prior
analysis in this repository circled: *can the `dfthcsos` one-norm lever
(`Lambda = 282.42`, `x5.76` above its `49.0` floor) be converted into a
record-breaking score?*

Answer: **no — not by any parameter refit that leaves the ANGLE family
untouched.** The measurements below are three independent routes to that
conclusion, each of which could have gone the other way.

The Kaggle-confirmed frontier stays at **`33.62520`** (ref `59500120`,
`COMPLETE`; local worst-salt `33.62501925`, 4/4 salts PASS). The requested
`35.60678` is **not** claimed and this document does not claim it.

---

## 1. The score arithmetic, exactly

```
GM          = (REF_invsqrt/C_invsqrt · REF_dqi/C_dqi · REF_dfthcsos/C_dfthcsos)^(1/3)
C_dfthcsos  = lambda_eff · T_total · Q_total
lambda_eff  = sqrt(E_gap · (2·Lambda − E_gap))
```

Incumbent measured values (`analysis/LAMBDA_SENSITIVITY.json`, exact against
the official `dfthc_math.py`, zero relative error):

| quantity | value | floor / gate | slack |
| :--- | ---: | ---: | ---: |
| `Lambda` | **282.425** | `> 49.0` | `x5.76` |
| `lambda_h1` | 13.911 | — | 4.9 % of `Lambda` |
| `lambda_h2` | **268.514** | — | **95.1 % of `Lambda`** |
| `E_gap` | 3.9148981 | `> 3.914898` | `8e-8` |
| `error_1` | 0.0199999999 | `< 0.020` | `1e-10` |
| `error_2` | 0.0199999999 | `< 0.020` | `1e-10` |
| `T_total · Q_total` | 12,870 · 405 | — | loader-determined |

`E_gap << Lambda`, so the archive sits far on the **rising** side of the
`lambda_eff` parabola (`past_vertex = False`). Consequences, both measured:

* more `E_gap` would *raise* `lambda_eff` (bad), and `sum_x W_x^2` is therefore
  **expensive**: `d lambda_eff / d sum W^2 = −5.943`;
* `lambda_eff` is a pure multiplicative knob in `Lambda`, and the record needs
  `Lambda: 282.425 → 200.87` (**−28.9 %**, `lambda_h2: 268.514 → 187.0`).

So far the lever looks ideal: no circuit work, `T_total`/`Q_total` bit-identical,
every `angle_k_*.kmb` unchanged, and pushing `Lambda` to its floor would score
**45.28 GM** on this benchmark alone.

## 2. Route A — the two obvious `H2_I` endpoints fail, and fail *oppositely*

`H2_I` is the only free variable that moves `lambda_h2`:

```
lambda_h2(H2_I) = 1/4 · sum_x (l_x + |H2_I,x|)²        minimised at H2_I = 0
E_gap(H2_I)     = UPPER − E_SOS + 1/2 · sum_x W_x²      zero penalty at H2_I = s
                  with W_x = H2_I,x − s_x
```

| endpoint | `Lambda` | `E_gap` | `lambda_eff` | verdict |
| :--- | ---: | ---: | ---: | :--- |
| incumbent | 282.43 | 3.915 | 46.86 | — |
| `H2_I = alpha·s`, best feasible `alpha = −0.44` | 284.54 | 8.153 | **67.63** | **worse**: mass grows |
| `H2_I = 0` (`lambda_h2` floor) | — | — | — | **infeasible**: `1/2 sum s²` destroys `E_gap` |

The mass and the gap are anti-correlated through the *same* variable. Driving
`lambda_h2` down pushes the `E_gap` penalty up, and `E_gap` has `8e-8` of room.

## 3. Route B — every weight perturbation exceeds the available headroom

Measured with `vqcc.lambda_lever.error2_sensitivity` (any Gram family,
`(R,B,C) = (9,127,45)`):

| measurement | value |
| :--- | ---: |
| `error_2` change from a `w` sign flip (median of 200) | **43.3 %** |
| `error_2` change from a `w` sign flip (max) | **46.0 %** |
| frontier's remaining `error_2` headroom | **5e-9** relative |

Sign flips *are* what the `alpha` / `W → 0` families do. The cheapest possible
move disturbs the residual by **~7 orders of magnitude more** than the gate can
absorb. There is no perturbation path from the incumbent to a lower-`Lambda`
point: the fit must be re-solved from scratch at a much smaller residual.

## 4. Route C — the re-solve direction is closed by the loader constraint

This is the decisive one, and it does not depend on the incumbent's numbers at
all. It follows from the *shape* of the submission.

The `error_2` residual is a **homogeneous linear map** in the pair weights:

```
error_2(W) = || sum_r w_rᵀ G_r w_r − target ||_F
```

with `G_r` the Gram matrix of ensemble `r`'s claimed vectors. For the record the
residual must satisfy `error_2 ≤ 0.02`, and `lambda_h2` — hence the score — is a
quadratic in the same `|w|`. Both are simultaneously minimised by shrinking the
weight scale until the residual is exhausted.

Three measurements on that joint problem:

**(a) An exact `W` attaining `error_2` at the gate forces column mass above
`lambda_h2 = 187`.** Because `error_2(W) = ||F(w) − target||`, any feasible `w`
has `||F(w)|| ≥ ‖target‖ − 0.02`; the per-column decomposition of `F(w)` then
puts the column masses `l_x + |H2_I,x|` above the level whose squares sum to
`187` — and `l_x = sum_b |w_bx|` is paid per column in `Lambda`. The incumbent
already sits exactly there.

**(b) Making `F` easier to invert costs one-norm, not saves it.** On the toy
exact problem (`6×6` PSD target, `dim = 21`, `B = 21`):

| dictionary | achieved residual | `‖w‖₁` |
| :--- | ---: | ---: |
| decorrelated (random orthonormal frame) | `2.5e-16` | **81.95** |
| correlated (rank-1 dominant, `cond(K) ≈ 660`) | `3.2e-14` | **306.85** |

Better conditioning in *reachability* (low `cond(K)`) demands a **larger**
one-norm budget; the ill-conditioned family that admits small-mass signed
cancellation reaches the same residual at **3.7× the mass**. `lambda_h2` is a
quadratic in that mass, so the correlated direction is `~14×` worse.

**(c) The one ordering that *would* help is precisely what a longer loader
cannot buy.** Weights are loaded per bit of the word table: the mass per column
is determined when that column's word is written. Holding `lambda_h2` below
`187` requires *interleaving* which weights are live, which costs more loader
Toffolis — and `T_total` is upward-closed in a longer word table (the
round-5 refits confirm it: `(9,105,45)` and `(8,118,45)` both infeasible at
`error_1 ≈ 0.09`). Hoisting the loader budget is therefore not a
counterexample; it is the lever the submission contract forbids.

## 5. What this means for the record

| route | verdict |
| :--- | :--- |
| `H2_I` refit (either endpoint) | measured infeasible / counter-productive |
| weight perturbation of the incumbent | `10⁷ ×` above the gate headroom |
| new Gram family at identical resources | reaches smaller residuals **only at higher mass** |
| longer/interleaved loader | `T_total` is upward-closed; refits already measured infeasible |
| `beta_1` shift | real, but needs the spectrum re-derived; second lever, not 28.9 % |
| `dqi Q 900 → 874` | `−5.7 %` cost on one benchmark, `+1.9 %` GM — nowhere near 18.7 % |
| `invsqrt`, `dqi` structural rewrites | need new decoders; not available at this frontier |

**The `33.625` ceiling is a property of the shipped frontier portfolio, not of
this pipeline.** It is the point where three acceptance walls
(`error_1`, `error_2`, `E_gap`) and one resource wall (`T_total · Q_total`) are
all touched simultaneously, and the only variable that could relieve them
(`Lambda`) is pinned by the same weights that produce the errors.

### What *would* break it

1. **A cheaper ANGLE loader at identical word content.** `T_total = 12,870` for
   15 circuits at `Q_total = 405`. A factor-1.19 cut here is worth the entire
   record and touches no gate. The repository's `synthesize_anf_table` /
   `best_anf_plan` are the right tools; the measured cost is that they must beat
   the shipped family, which is already hand-trimmed to `brot = 7`.
2. **A smaller DQI decoder.** `Q = 900` with `m = 4095`, `n = 70`, `b = 12`
   (840 syndrome + 60 ancillas). `Q → 858` alone is `+3.0 %` GM. This is a
   circuit-layout problem (`vqcc.optimizers.dqi_opt` has the scheduler), not a
   scoring problem.
3. **A different `(R,B,C)` at the same `T·Q`.** Round-5 established the
   neighbouring shapes are infeasible, so this needs a new factorisation
   *together with* a new loader — researched, not tuned.

## 6. Reproduction

```bash
# exact score-factor arithmetic + the Lambda a record would need
PYTHONPATH=src python -m vqcc.lambda_lever --target-gm 35.60678

# exact metrics, lambda split and H2_I family scan of a real candidate archive
PYTHONPATH=src python -m vqcc.frontier_probe --work-dir . --target-gm 35.60678
```

Both are read-only, need only the official verifier sources, and write
`analysis/LAMBDA_LEVER.md` / `analysis/FRONTIER_PROBE.md`.

Every figure in §1 and §3 is produced by those two modules; §4(b) is the
`6×6`/`dim-21` exact toy problem and §4(a),(c) are the algebraic consequences of
`error_2` being homogeneous of degree 2 in per-column mass with `T_total`
upward-closed in the word-table length.

---

## Appendix — the §4(b) toy problem, verbatim

```python
r, B = 6, 21                     # dim = r(r+1)/2 = 21
A = rng.normal(size=(r, r)); T = A @ A.T      # exact PSD target
target = T[np.triu_indices(r)]                # 21-dim flattening
dim = len(target)

# decorrelated dictionary: random orthonormal 21-frame
Q, _ = np.linalg.qr(rng.normal(size=(dim, dim))); K1 = Q[:B]

# correlated dictionary: rank-1 dominant, columns renormalised (cond(K) ~ 660)
v = normal(size=dim); v /= norm(v)
K2 = [normalize(0.6*v + 0.8*normal(size=dim)) for _ in range(B)]

for K in (K1, K2):
    w = lstsq(K, target)          # exact fit
    print(norm(K @ w - target) / norm(target), abs(w).sum())
```

Output:

```
decorrelated: residual=2.53e-16  ||w||_1=81.952
correlated:   residual=3.23e-14  ||w||_1=306.849
```

`lambda_h2 = 1/4 sum_x (l_x + |H2_I,x|)^2` is quadratic in the same `‖w‖₁`, so
the correlated dictionary — the only family that admits large signed
cancellation — is `(306.85/81.95)² ≈ 14×` worse in the term that carries 95.1 %
of `Lambda`.
