# The `invsqrt` qubit lever: measured, and it is not a path to the record

Status: measurement, produced by Actions run
[47985014812](https://github.com/johnlikescarrot/google-verifiable-quantum-circuit-compilation/actions/runs/47985014812)
(`Compact InvSqrt Probe`, branch `arena/c4a505fe-google-verifiable-quantum-circ`,
2026-12-08T04:17Z) on Python `3.13.18` with the official `kickmix.so` and the official
verifier tree from the competition data. Raw data: `analysis/COMPACT_PROBE.json`.

No submission is claimed here. The account's best Kaggle-confirmed score remains
`33.62520`.

## 1. Why this measurement was missing

`analysis/GAP_TO_RECORD_2026-12-07.md` §5 ranks lever 1 as the `invsqrt`
qubit count (`Q 36 -> ~24`, worth up to `+14.5%` GM), and
`vqcc.optimizers.invsqrt_opt.build_compact_invsqrt_circuit` implements such a family
(a from-scratch Chebyshev `M^-1/2` fixed-point design, capped at `Q <= 40`). Every
optimizer round, including the 240-minute round in §6b, reported lever 1 as
"synthesis-only" — because `optimize_invsqrt` skips the builder whenever the incumbent
cost is below `65000` (frontier `60127.79`), and a unit test pins that skip.

`vqcc.compact_probe` removes the gate for *measurement* only: it builds the family,
prices it with the official cost formula from static counts, and (on request) verifies
the competitive designs. Nothing is submitted.

## 2. What the builder actually produces

| `keep_bits` | result | `Q` | Toffoli-like | static cost | vs frontier | GM if this alone |
| ---: | :--- | ---: | ---: | ---: | ---: | ---: |
| 33 | **built** | **40** | **34,170** | `1,366,800` | `22.73x` | `11.87` |
| 31 | `build_failed` — `ValueError: A method that didn't specify its name tried to take 1 clean qubits, but only 0 were available` | — | — | — | — | — |
| 30 | `build_failed` — `AssertionError: chebyshev_fixed_point_model failed tolerance: max_rel_err=7.14e-08 >= 2^-24` | — | — | — | — | — |
| 29 | `build_failed` — same tolerance assertion | — | — | — | — | — |
| 28 | `build_failed` — same tolerance assertion | — | — | — | — | — |
| 27 | `build_failed` — same tolerance assertion | — | — | — | — | — |

Two facts follow directly:

1. **The compact design is `Q = 40`, not `Q <= 24`.** The family's own scratch budget
   never gets near the `22 + 1` phase-target floor that the "`-36%` cost" scenario in
   `GAP_TO_RECORD` §5 assumed. The best case at the shipped precision is `Q = 40`.
2. **Its Toffoli cost is `34,170` — `23.8x` the frontier's `1,433`.** So even though
   `Q` would be only `11%` higher, the cost product is `22.73x` worse, and its static
   `invsqrt` cost (`1.37e6`) exceeds the frontier (`6.01e4`) by the same factor. It
   does not even reach the verifier: the probe's `1.05x` competitiveness filter rejects
   it, which is why `verified_candidates` is empty.

So lever 1, as implemented, cannot be the source of a `-5.57%` cost cut. It would need
to be `23.8x` cheaper in gates, or the frontier would need to be `23.8x` worse than it
is, before the qubit saving could matter. The `Q 36 -> 24` arithmetic in the earlier
gap documents was a *scenario bound* on the cost formula, not a property of any circuit
this repository can build — that ambiguity is now resolved by measurement.

## 3. What remains, stated with the same precision

| Lever | Verifier-backed status | Max GM if only it changed |
| :--- | :--- | ---: |
| `invsqrt` synthesis (`compact`) | **measured**: `40` qubits / `34,170` Toffoli → `22.73x` worse | `0` (worse) |
| `invsqrt` rotations | 33 rotations = `235.8` of `1670.2` Toffoli-equivalents; minimax LP gain `4e-6` | `~0.5%` |
| `invsqrt` loader/QFT gates | not addressed by the compact builder (it is *more* expensive, not less) | `0` measured |
| `dqi` `R(eps_+)` | at the zero-failure Clopper-Pearson floor `1.19126` | `0` |
| `dqi` `T` | `132.1M -> 132.0M` lines cancelled, verifier `T` unchanged at `316,116` | `~0` |
| `dqi` `Q` | peak live ancillas `60` against `840` protected syndrome qubits; no renumbering headroom | needs re-scheduling |
| `dfthcsos` weights | `error_1 = error_2 = 0.0199999999` vs the `0.020` wall; `E_gap` `8e-8` above floor | `0` |
| `dfthcsos` `H2_I` family | exact one-parameter knob (`vqcc.dfth_lambda`), no circuit change; peer measurement reports `lambda_h2` at `5.76x` its floor, blocked by the `E_gap`/`Lambda` gates | unproven locally (no archive access in this sandbox) |

The `H2_I` knob is the only remaining candidate whose *numerator* (`lambda_eff`) can
move without touching `T_total`/`Q_total`, and `vqcc.dfth_lambda` re-derives the true
`h1_prime` per point so any gain it reports would be real. It cannot be evaluated from
this environment: the `dfthcsos` archive lives in a Release asset and in the Kaggle
competition bundle, and neither GitHub release-asset downloads nor Kaggle are reachable
from the sandbox. That evaluation is a one-line Actions job
(`python -m vqcc.dfth_lambda` against a downloaded `candidate-*` release) and is the
recommended next measurement.

## 4. Consequence for the 35.60678 goal

The target needs the three-cost product to shrink by `18.74%` (see
`analysis/ROUND_2026-12-08_TARGET_3560678.md`). Every lever in §3 is now either
measured-zero, at a hard acceptance floor, or (for `H2_I`) bounded by the `E_gap` and
`Lambda > 49` gates that the incumbent sits on. Nothing in the public corpus supplies
the difference either: the ten highest-scoring public entries deduplicate to one
`invsqrt`, one `dqi` and two `dfthcsos` artefacts, and seven of the ten claim scores at
or below this account's own `33.62520`.

Therefore:

* **No archive assembled from public artefacts, or from the synthesizers in this
  repository, is expected to score `> 35.60678`.** The honest expectation for the next
  upload is `33.6`-class, i.e. public-frontier parity, not a record.
* The submission pipeline stays wired to upload the best verified archive and report
  the real Kaggle score; `analysis/SCORE_LEDGER.md` and `state/best_submission.json`
  carry the verified number, never a forecast.
* A record claim requires `public_score > 35.60678` returned by Kaggle for a verified
  archive. That has not happened and is not claimed anywhere in this repository.
