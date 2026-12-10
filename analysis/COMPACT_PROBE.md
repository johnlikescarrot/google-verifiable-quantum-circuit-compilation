# `invsqrt` fresh-synthesis probe

Generated `2026-12-10T05:36:47.077831+00:00` by `python -m vqcc.compact_probe`.

Static cost is `Q * (Toffoli_like + T_total/4)` -- the official `invsqrt` cost
formula evaluated on static counts (no simulation), so it is an *upper bound*
on the verifier's per-shot mean and a sound filter, not a score.

Frontier cost under comparison: `60,127.786`
(= public SOTA `invsqrt`).  GM column assumes only `invsqrt` changes.

| keep_bits | Q | Toffoli-like | static cost | vs frontier | GM if only this | status |
| ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| 33 | 40 | 34,170 | `1,366,800.000` | `22.7316x` | `11.87005` | `built` |
| 31 | - | - | - | - | - | `build_failed` |
| 30 | - | - | - | - | - | `build_failed` |
| 29 | - | - | - | - | - | `build_failed` |
| 28 | - | - | - | - | - | `build_failed` |
| 27 | - | - | - | - | - | `build_failed` |

## Verifier results

No candidate reached a real verifier run in this probe (none was within `1.05x` of the frontier static cost, or no verifier runner was supplied).

## Verdict

No design point in this sweep beats the frontier static cost, so the `invsqrt` qubit lever remains open and is bounded below by these measurements.

