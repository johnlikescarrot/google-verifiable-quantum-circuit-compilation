# ANGLE loader measurement (`dfthcsos` `T_total`)

- Generated (UTC): `2026-12-10T03:49:21.030980+00:00`
- Archive source: `release:arena-ee58ebd46329`
- Archive SHA-256: `ee58ebd46329792e`
- Local worst-salt GM of the archive: `33.6251325343872`

## Record arithmetic (independent of any synthesis)

| quantity | value |
| :--- | ---: |
| required `T_total` ratio | `0.838139` |
| required ANGLE Toffolis per pass | `2182.4` |
| required ANGLE cut | `32.3070%` |

## Incumbent, measured by the official verifier model

| field | value |
| :--- | ---: |
| shape `(R,B,C)` | `[9, 127, 45]` |
| `brot` / batch | `7` / `5` |
| ANGLE circuits | `15` |
| ANGLE qubits | `128` |
| ANGLE Toffoli per pass | `None` |
| outer / inner / givens | `335` / `4137` / `1950` |
| `T_total` | `12870.0` |
| `Q_total` | `405` |

## Bilinear-ANF candidate family

- seed `0`: status `mismatch`, per-pass `498.0`, qubits `126`, match `False`
- seed `1`: status `mismatch`, per-pass `498.0`, qubits `126`, match `False`
- seed `2`: status `mismatch`, per-pass `498.0`, qubits `126`, match `False`

## Verdict

No bit-exact ANGLE family was produced inside the budget. The exact ANF bracket in `anf_model` bounds what any such family could cost, so this is a measured negative, not an unfinished attempt.
