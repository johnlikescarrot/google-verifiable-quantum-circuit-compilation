# Gap analysis

- Current GM: **`33.62532`**  →  target **`35.60678`** (gap `+1.98146`)
- Product of costs must shrink **`1.1874x`** (i.e. `5.56%` on each benchmark)
- All salts pass: `True` · worst-salt GM `33.6251325343872` · zip `ee58ebd46329`
- DQI workspace: peak live ancillas **`60`** at line `82357112` (protected `840`, `10973` generations, longest span `12348700` lines)

| Benchmark | Cost | Ratio | Cost budget | Must remove | Primary lever |
| :--- | ---: | ---: | ---: | ---: | :--- |
| `invsqrt` | `60,127.738` | `34.5394` | `56,781.724` | `3,346.0` | toffoli_equivalents |
| `dqi` | `305,019,062,659.021` | `80.1244` | `288,045,231,750.741` | `16,973,830,908.3` | qubits |
| `dfthcsos` | `244,258,684.729` | `13.7379` | `230,666,073.250` | `13,592,611.5` | lambda_eff_times_toffoli |

## Cheapest way to reach each budget

### `invsqrt`
- drop 2.00 qubits (cost is linear in Q; now 36)
- drop 92.9 Toffoli-equivalents of 1433.2 (= 33 rotations removed and/or CCX)

### `dqi`
- Q 900 -> 874.60 satisfies the whole dqi share alone (cost is quadratic in Q)
- T 316108 -> 298517 Toffoli (linear; needs a cheaper decoder)
- workspace peak = 60 live ancillas at line 82357112 under the current gate order: Q cannot fall below 900 (protected + peak) without re-scheduling gates, only renumbering — longest span 12348700 lines across 10973 generations

### `dfthcsos`
- lambda_eff 46.86153 -> 44.25376 with T*Q fixed (error_1=0.019999999995000226, error_2=0.01999999999784085 leave no headroom)
- loader T*Q must fall by 5.56% (fewer CCX per angle word, same words)

