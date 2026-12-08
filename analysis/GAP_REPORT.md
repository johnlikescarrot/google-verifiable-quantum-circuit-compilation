# Gap analysis

- Current GM: **`33.62502`**  →  target **`35.60678`** (gap `+1.98176`)
- Product of costs must shrink **`1.1874x`** (i.e. `5.57%` on each benchmark)
- All salts pass: `True` · worst-salt GM `33.62501924877879` · zip `dec6310efcbc`

| Benchmark | Cost | Ratio | Cost budget | Must remove | Primary lever |
| :--- | ---: | ---: | ---: | ---: | :--- |
| `invsqrt` | `60,127.786` | `34.5393` | `56,781.264` | `3,346.5` | toffoli_equivalents |
| `dqi` | `305,026,837,208.251` | `80.1223` | `288,050,008,243.417` | `16,976,828,964.8` | qubits |
| `dfthcsos` | `244,258,787.432` | `13.7379` | `230,664,115.910` | `13,594,671.5` | lambda_eff_times_toffoli |

## Cheapest way to reach each budget

### `invsqrt`
- drop 2.00 qubits (cost is linear in Q; now 36)
- drop 93.0 Toffoli-equivalents of 1433.3 (= 33 rotations removed and/or CCX)

### `dqi`
- Q 900 -> 874.60 satisfies the whole dqi share alone (cost is quadratic in Q)
- T 316116 -> 298522 Toffoli (linear; needs a cheaper decoder)

### `dfthcsos`
- lambda_eff 46.86155 -> 44.25338 with T*Q fixed (error_1=0.01999950000691173, error_2=0.019999500001899456 leave no headroom)
- loader T*Q must fall by 5.57% (fewer CCX per angle word, same words)

