# Gap analysis

- Current GM: **`33.62532`**  →  target **`35.66331`** (gap `+2.03799`)
- Product of costs must shrink **`1.1931x`** (i.e. `5.71%` on each benchmark)
- All salts pass: `True` · worst-salt GM `33.6251325343872` · zip `13a9b0b334f7`

| Benchmark | Cost | Ratio | Cost budget | Must remove | Primary lever |
| :--- | ---: | ---: | ---: | ---: | :--- |
| `invsqrt` | `60,127.738` | `34.5394` | `56,691.719` | `3,436.0` | toffoli_equivalents |
| `dqi` | `305,019,062,659.021` | `80.1244` | `287,588,650,548.635` | `17,430,412,110.4` | qubits |
| `dfthcsos` | `244,258,684.729` | `13.7379` | `230,300,443.893` | `13,958,240.8` | lambda_eff_times_toffoli |

## Cheapest way to reach each budget

### `invsqrt`
- drop 2.06 qubits (cost is linear in Q; now 36)
- drop 95.4 Toffoli-equivalents of 1433.2 (= 33 rotations removed and/or CCX)

### `dqi`
- Q 900 -> 873.91 satisfies the whole dqi share alone (cost is quadratic in Q)
- T 316108 -> 298044 Toffoli (linear; needs a cheaper decoder)

### `dfthcsos`
- lambda_eff 46.86153 -> 44.18361 with T*Q fixed (error_1=0.019999999995000226, error_2=0.019999999997840853 leave no headroom)
- loader T*Q must fall by 5.71% (fewer CCX per angle word, same words)

