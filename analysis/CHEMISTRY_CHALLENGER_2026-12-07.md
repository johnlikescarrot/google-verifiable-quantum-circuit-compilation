# Chemistry-parts challenger results — 2026-12-07

## Outcome

No verified chemistry improvement was found, and no new submission was made.

| Actions run | Commit | Result |
|---|---|---|
| [47846937582](https://github.com/johnlikescarrot/google-verifiable-quantum-circuit-compilation/actions/runs/47846937582) | `de47560` | `assembly_best` officially PASS at `244258684.73074841`; no improvement over the verified baseline. |
| [47848169275](https://github.com/johnlikescarrot/google-verifiable-quantum-circuit-compilation/actions/runs/47848169275) | `ddf9f44` | Ten complete compatibility assemblies were generated; none was predicted to beat the baseline. Candidate verification was skipped. |
| [47849580251](https://github.com/johnlikescarrot/google-verifiable-quantum-circuit-compilation/actions/runs/47849580251) | `2febcfe` | Loader-overhead-aware model confirmed that all ten leading compatibility assemblies reconstruct the baseline cost. Candidate verification was skipped. |

The workflow failures after the challenger step are intentional improvement-gate failures (`No fully verified chemistry improvement was found; submission skipped.`), not verifier failures.

## Cost-model correction

The compatibility catalogue's `cheapest_toffoli` values describe the angle-loader portion. Chemistry scoring also includes state-preparation and Givens-rotation Toffolis:

```text
T_total = 2 * angle_toffoli_per_pass + fixed_overhead_toffoli
```

The verified baseline has `T_total = 12,870` and angle loaders costing `6,448` Toffolis per pass, so the fixed overhead is:

```text
12,870 - 2 * 6,448 = 6,422 Toffolis
```

Before this correction, compatibility candidates appeared to cost approximately `122.4 million`, which incorrectly treated the entire chemistry circuit as angle loading. With the overhead included, the best ten compatibility assemblies predict costs from `244,258,684.7469` through `244,258,787.4325`, all at or above the verified baseline `244,258,684.7307`.

Every one of those ten assemblies has 15 contiguous angle slots, 6,448 angle-loader Toffolis per pass, 12,870 total Toffolis, and the same `lambda_eff` to floating-point precision. They are factorization/loader variants of the baseline circuit, not cheaper circuits. The candidate-prediction annotation contains their factorization paths and exact predicted values.

## Alternative word tables

The overhead-aware ranking also inspected the alternative catalogue tables:

| Table | Angle Toffolis/pass | Total Toffolis | Predicted cost |
|---|---:|---:|---:|
| `T00` (`dde29d5731fa`) | 6,448 (baseline) | 12,870 | `244,258,684.73` |
| `T01` (`923126e06548`) | 6,608 | 13,030 | `247,552,540.04` |
| `T02` (`a5554aa000af`) | 6,608 | 13,030 | `247,552,781.25` |
| `T03` (`f56a3b431d31`) | 6,608 | 13,030 | `247,554,556.75` |
| `T04` (`4bfe357f5a88`) | 6,608 | 13,030 | `247,555,712.77` |
| `T05` (`dfaeecbe6aa1`) | 6,608 | 13,030 | `247,556,472.78` |
| `T06` (`f140f30b3c43`) | 6,608 | 13,030 | `247,558,515.88` |
| `T07` (`154bacc8f6f6`) | 6,608 | 13,030 | `247,559,399.08` |
| `T08` (`3fc77a1ff45b`) | 6,608 | 13,030 | `247,561,726.89` |
| `T18` (`fcd9bff71a02`) | 6,666 | 13,088 | `248,675,632.87` |
| `T19` (`6ab0a248cc91`) | 6,668 | 13,090 | `248,713,633.43` |

The alternative tables cost approximately 1.35–1.82% more despite their slightly higher `lambda_eff`; selecting them cannot improve the score.

## Verification policy

Challenger screening uses `strict_margins=False` because the wrapper's additional error margin rejects the official float values `0.019999999960002852` and `0.019999999962316405` even though the raw official verifier returns `PASS`. Normal build and submission verification remain strict. Any proposed candidate still has to pass the unchanged official verifier on every configured salt and beat the baseline before release or submission.

## Evidence and next direction

The challenger report, result JSON, CSV schemas, candidate predictions, table predictions, and candidate results are emitted as compact Actions annotations and uploaded as the `chemistry-challenger-evidence` artifact. The next useful optimization must change the circuit family or factorization rather than retry the already-rejected `assembly_best` or these equivalent compatibility assemblies. The record-target levers remain the structural `invsqrt`, `dqi`, and `dfthcsos` changes quantified in `OPTIMIZATION_PLAN.md` and `GAP_TO_RECORD_2026-12-07.md`.
