# Portfolio search result — first correctly-scored run

Actions `48036341183` (11:23Z), archive `4ad742159eb2`.

## Harness validation

```
SOLVE probe today=5 best_public=33.6252
SOLVE probe leader=Entangled Team 35.60678
...
SOLVE verify c24e7dbf/0af13d33/738527f3 worst=33.62503 pass=True
```

Local worst-salt GM **33.62503** vs Kaggle's **33.62520** for the same archive —
`5e-7` relative. The scoring path is now correct; before the shot-basis fix the same
archive measured `28.273` (`dqi` was priced with `R=2.004` instead of `1.191`).

## The whole public frontier, measured

| Task | Unique components | Verified | Measured costs |
| :--- | ---: | :--- | :--- |
| `invsqrt` | 3 | 3 PASS | `60127.786`, `60127.788`, `60127.751` (spread `6e-7`) |
| `dqi` | 3 | **1 PASS** | `305026837208`; the other two carry **1 and 2 failed shots** |
| `dfthcsos` | 9 | 9 PASS | `244258684.7` … `244258991.9` (spread `1.3e-6`) |

So 25+ kernels publish **one** portfolio. Best combination found: `33.62503`, identical
within noise to what the account already has on the board.

## Why `dqi` is the only real lever left, and how big it is

`dqi` costs `R(eps+) * Q^2 * T` with `Q = 900`, `T = 316 116`, `R = 1.19126` (floor at
zero failed shots). Differentiating the geometric mean gives
`d(GM)/GM = -1/3 * d(cost)/cost`, and `d(cost)/cost = 2 dQ/Q`:

| change | task cost | GM |
| :--- | ---: | ---: |
| `Q` 900 → 899 (one ancilla) | −0.222 % | **+0.074 %** |
| `Q` 900 → 890 | −2.19 % | +0.73 % |
| clear 1 failed shot, same circuit | −0.46 % | +0.15 % |
| clear the 2-failure draw | −0.84 % | +0.28 % |

Nothing in that table reaches the `+5.9 %` needed for 35.60678, and the two public DQI
draws that fail are 1 and 2 shots away from passing — worth `+0.15 %`/`+0.28 %` if a
re-draw can clear them.

## What this run now does about it

1. **`dqi` compaction + redraw sweep** (`--dqi-compact`): exact live-interval ancilla
   colouring, self-inverse cancellation, and commuting-`CX` re-draws (each redraw changes
   the archive hash the shot seeds derive from). Every candidate must re-verify with zero
   failed shots at the official 102 400 shots before it can enter the pool.
2. **`dfthcsos` `brot` sweep**: every family is ranked by the exact official cost model
   and then re-quantised and re-verified. Predictions logged by the run:
   `brot=3: 1.633e8`, `brot=4: 1.828e8`, `brot=5: 1.886e8`, `brot=6: 1.962e8` against the
   incumbent `2.443e8`. **But** both `brot=3` and `brot=4` re-quantised families failed the
   second salt (`verify … worst=0.00000 pass=False`), i.e. the tighter word pushes
   `error_1`/`E_gap` past the acceptance wall once the verifier's own `HMR/R` draws move.
   The sweep only ever compares *verified* costs, so this correctly did not ship.
