# Frontier status audit — 2026-12-07

This is a snapshot of available evidence, not a new optimization or submission.

## Observed results

- The read-only Kaggle probe from Actions run [47841868425](https://github.com/johnlikescarrot/google-verifiable-quantum-circuit-compilation/actions/runs/47841868425), timestamped 2026-12-07 14:26 UTC, records a leaderboard high of **35.49916** and a completed account submission, ref `59482755`, scoring **33.62520**. The latter is identified in the probe as archive SHA prefix `40861bdd6de0`.
- Actions build [47801417125](https://github.com/johnlikescarrot/google-verifiable-quantum-circuit-compilation/actions/runs/47801417125) produced candidate release `candidate-38c9c78a3a5d`; `analysis/PER_TASK_BREAKDOWN.md` reports worst-salt local GM **33.62502**. This is a local verifier result, not a Kaggle score for that archive. The verified account score above must not be attributed to it.
- Raising GM from 33.62520 to 35.49916 requires approximately **5.573%** higher GM or **17.668%** higher product of the three reference-to-submission cost ratios, assuming the same scoring formula. Strictly exceeding the target requires more.

## Limits of the existing top-10 analysis

`analysis/top10_manifest.json` records 10 entries fetched on 2026-12-07 04:51 UTC. `fetch_top_kernels` asks the Kaggle API for `sort_by="scoreDescending"`, but its per-entry `claimed_score` is extracted heuristically from notebook titles, notebook text, and logs; it is not an authenticated leaderboard score. The recorded claimed scores are not even in descending order. The read-only probe's code-list entries report null score fields. Thus the manifest does not establish that these are the 10 highest-scoring competition submissions. One entry records `empty_output`, and the deduplicated Actions bundle is size-limited rather than a complete preservation of all downloaded files. See the manifest for individual files and errors.

## Operational cautions

- The existing download workflow pushes analysis to `main`; the build and submit workflows explicitly check out `main`, and the submit workflow can change repository state and submit to Kaggle. Dispatching them from a different branch does not isolate their effects to that branch.
- The checked-in `state/best_submission.json` has stale local-best/archive fields relative to the probe and candidate release. The submit guard should not be interpreted as proof of a higher Kaggle score, and the private scoring salt cannot be reconstructed from the listed local salts.
- A new candidate must be verified, compared with the best available archive, submitted to Kaggle, and confirmed complete before any claim of improvement. None of these results establishes a score above 35.49916.
