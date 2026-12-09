# `dfthcsos` loader-layout frontier

- calibration reproduces the official frontier: `True`
- current GM: `33.625019` → target `35.60678`
- cost product must fall `x1.18744` (`15.785%`)

| brot | J | T_total | Q_total | cost | ratio | GM if only this | Δ GM |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 4 | 5 | 11970 | 390 | `2.18764e+08` | 15.339 | 34.8836 | +3.74% |
| 5 | 5 | 12270 | 395 | `2.27121e+08` | 14.774 | 34.4503 | +2.45% |
| 6 | 5 | 12570 | 400 | `2.3562e+08` | 14.242 | 34.0311 | +1.21% |
| 7 | 5 | 12870 | 405 | `2.44259e+08` | 13.738 | 33.6250 | +0.00% |

## Single levers against the target

| lever | GM | clears? |
| :-- | --: | :-- |
| dqi Q 900->900 | 33.6250 | False |
| dqi Q 900->890 | 33.8764 | False |
| dqi Q 900->880 | 34.1326 | False |
| dqi Q 900->864 | 34.5527 | False |
| dqi Q 900->850 | 34.9310 | False |
| dqi Q 900->840 | 35.2077 | False |
| dfthcsos brot 7->4 | 34.8836 | False |
| dfthcsos brot 7->5 | 34.4503 | False |
| dfthcsos brot 7->6 | 34.0311 | False |
| dfthcsos brot 7->7 | 33.6250 | False |

## Combinations

| lever | GM | clears? |
| :-- | --: | :-- |
| dqi Q->900 + brot 7->4 | 34.8836 | False |
| dqi Q->900 + brot 7->5 | 34.4503 | False |
| dqi Q->900 + brot 7->6 | 34.0311 | False |
| dqi Q->864 + brot 7->4 | 35.8459 | True |
| dqi Q->864 + brot 7->5 | 35.4007 | False |
| dqi Q->864 + brot 7->6 | 34.9699 | False |
| dqi Q->840 + brot 7->4 | 36.5255 | True |
| dqi Q->840 + brot 7->5 | 36.0719 | True |
| dqi Q->840 + brot 7->6 | 35.6329 | True |

Every row is **arithmetic on the official cost model**, not a verified archive.
Each candidate must still pass `error_1, error_2 < 0.020`, `Lambda > 49.0` and
`E_gap > 3.914898` under the official verifier before it may be submitted.
