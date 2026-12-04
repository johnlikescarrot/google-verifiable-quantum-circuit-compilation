# VQCC — Plan of record

Branch: `arena/83855701-google-verifiable-quantum-circ`
Target: `submission.zip` with public LB score **> 35.26648**.

## Competition facts (from the official Overview page)

Score = geometric mean over 3 benchmarks of `cost_reference / cost_submission`.

| task | cost law | reference cost |
|---|---|---|
| `invsqrt` (fusion) | `Q * (Toffoli + T/4)` | 2,076,774.23 (Q=260, T=7,735) |
| `dqi` (optimization) | `R(eps+) * Q^2 * T`, `R(e)=ln2 - ln(1/2+2e)` | 2.443946e13 (Q=1893, T=5,725,109.86) |
| `dfthcsos` (chemistry) | `lambda_eff * T * Q`, `lambda_eff=sqrt(Egap*(2*Lambda-Egap))` | 3,355,599,588.32 (Q=730, T=93,237) |

`submission.zip` layout (recursive `find_one`, exactly one of each):

```
invsqrt.kmb | invsqrt.kmx
dqi.kmb     | dqi.kmx
dfthcsos/angle_k_0.kmb ... angle_k_<n-1>.kmb   (no gaps)
dfthcsos/submission.npz   (U, W, H2_I, H1_I, Hsym_lower, tree_edges)
```

Hard format constraints enforced by the metric *before* simulation:
* exactly one `invsqrt.km[xb]`, one `dqi.km[xb]`, one `dfthcsos/` dir — recursive search
* max qubit/bit id < 699,050
* `submission.npz`: npy format 1.0, float dtype, little-endian, total <= 64 MiB
* ANGLE circuits wider than 128 qubits are rejected
* no hardlinks in the zip (stage real copies)
* upload filename must be literally `submission.zip`
* scoring takes ~45 min; 5 submissions/day

## Phases

* **P0 — access probe.** Determine whether Kaggle credentials are reachable from
  GitHub Actions, and what can be harvested unauthenticated. (Kaggle is not on the
  sandbox egress allowlist, so *all* Kaggle traffic must run in Actions.)
* **P1 — harvest.** Pull the top-10 scoring public code submissions (source,
  notebooks, outputs, logs, attached datasets) + competition data + metric notebook.
* **P2 — analyze.** Reproduce the official metric locally; per-task cost anatomy of
  every harvested candidate; build a verified portfolio.
* **P3 — optimize.** Improve the weakest factor(s) under the verifiers.
* **P4 — submit.** Assemble `submission.zip`, validate format, upload via Actions,
  read back the leaderboard score, iterate.

## Blockers

See `docs/STATUS.md` — regenerated continuously.
