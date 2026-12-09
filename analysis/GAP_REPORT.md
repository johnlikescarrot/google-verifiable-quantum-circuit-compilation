# Gap analysis

- Current GM: **`33.62514`**  →  target **`35.60678`** (gap `+1.98164`)
- Product of costs must shrink **`1.1874x`** (i.e. `5.57%` on each benchmark)
- All salts pass: `True` · worst-salt GM `33.62514367311312` · zip `f0585759e2f1`

| Benchmark | Cost | Ratio | Cost budget | Must remove | Primary lever |
| :--- | ---: | ---: | ---: | ---: | :--- |
| `invsqrt` | `60,127.751` | `34.5394` | `56,781.441` | `3,346.3` | toffoli_equivalents |
| `dqi` | `305,023,758,054.954` | `80.1231` | `288,048,166,341.093` | `16,975,591,713.9` | qubits |
| `dfthcsos` | `244,258,684.731` | `13.7379` | `230,664,872.462` | `13,593,812.3` | lambda_eff_times_toffoli |

## Cheapest way to reach each budget

### `invsqrt`
- drop 2.00 qubits (cost is linear in Q; now 36)
- drop 93.0 Toffoli-equivalents of 1670.2 (= 33 rotations removed and/or CCX)

### `dqi`
- Q 900 -> 874.60 satisfies the whole dqi share alone (cost is quadratic in Q)
- T 316113 -> 298520 Toffoli (linear; needs a cheaper decoder)

### `dfthcsos`
- lambda_eff 46.86153 -> 44.25353 with T*Q fixed (error_1=0.019999999960002852, error_2=0.01999999996231642 leave no headroom)
- loader T*Q must fall by 5.57% (fewer CCX per angle word, same words)

