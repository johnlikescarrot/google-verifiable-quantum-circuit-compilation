# Repository and competition assessment — 2026-12-10

## Executive outcome

The repository already contains a complete top-10 collection pipeline, analysis, optimizers, multi-salt verifiers, submission packaging, submission guards, evidence ledgers, and PR ranking. The committed evidence documents a full 10-entry top-code harvest from 2026-12-08 (3,210,956,152 bytes; notebooks and 39 output files, with auxiliary inputs), but the raw corpus is **not in this checkout**. Its manifest and analysis are present; the large raw files are kept as Actions artifacts/cache, not committed to Git.

The best release-pinned local archive identified in the repository is `submission-f0585759e2f1`, SHA-256 `f0585759e2f17833f25e8386d67f9196660bcf51922ed714eab5f235269232e8`, locally verified at worst-salt GM `33.62514367311312`. This is **not a Kaggle score**. The strongest Kaggle-confirmed score in the committed ledger is `33.62520` for other archive bytes (`38c9c78a3a5d` / `dec6310efcbc` family). No committed evidence demonstrates a score above the user's requested `35.66331` threshold.

Submission is currently blocked by the previously measured Kaggle credential failure: the 2026-12-09 diagnostics recorded HTTP 401 `Unauthenticated` for both REST and official SDK, and repository notes say the Actions secret must be rotated by an administrator. I did not submit an unverified or lower-scoring archive. The current local checkout has no `submission.zip`, and downloading the known best Release archive from this sandbox failed because the signed GitHub release-asset request returned EOF. GitHub Actions is the intended route to retrieve/build artifacts.

## Repository inventory

At this checkout (`3ea051a`, branch `arena/f77e7a17-google-verifiable-quantum-circ`):

- 448 tracked files, about 17 MiB total working-tree data.
- 93 Python source/test files, approximately 42,677 lines (from the committed code audit).
- `src/vqcc/` contains Kaggle API/download and evidence tooling, score/verifier models, dataset and kernel harvest, candidate search and task-specific optimizers, state/ledger/release selection, submission guarding, and PR ranking.
- `.github/workflows/` contains the harvest, full-archive, build/verify, submission, evidence, diagnosis, and ranking workflows.
- `analysis/` holds research and provenance reports; `state/` and `probe/` keep monotonic submission and Kaggle probe state.
- The checkout contains zero tracked `.zip`, `.kmb`, `.npz`, `.fcidump`, or `.ipynb` competition payloads. It therefore cannot independently rebuild or locally verify a candidate without Actions artifacts or competition inputs.

The checkout is clean and currently points at the base commit. Python available in this sandbox is 3.11.2, below the project's `>=3.13` requirement; `pytest` is not installed. The CI associated with the currently open study PR was still running when inspected, so I do not report a local full-suite pass.

## Top-ten harvest and what is actually present

`analysis/top10_manifest.json` and `analysis/ANALYSIS_REPORT.md` document the prior 10-entry collection. The manifest reports a 2026-12-08 capture of 3,210,956,152 bytes and the analysis records 10 entries, 39 output files and the associated competition/supporting data. The entries' public claims reach 33.62524, but titles/notebook logs are not independently verified leaderboard scores.

After hashing/deduplication, the documented frontier is one `invsqrt` artifact, one `dqi` artifact, and three `dfthcsos` weight sets (one frontier-grade set). Thus recombining the collected frontier artifacts does not create a new task circuit family; the recorded public portfolio ceiling is about 33.6252. The raw corpus can be restored from the complete Actions artifact workflow; the files are not present locally and should not be misrepresented as newly downloaded in this turn.

The complete archive workflow is `.github/workflows/archive_top10_complete.yml`; it inventories every downloaded item and unpacked submission member by SHA-256 and uploads a content-addressed artifact. GitHub's Actions history already showed several top-10 archive runs concurrently on other Arena branches on 2026-12-10, as well as prior failures during the documented Kaggle 401/429 period. Starting more duplicate downloads would add traffic without improving the corpus evidence.

## Score mechanics and target arithmetic

The repository's scoring model is the geometric mean of the three reference-to-candidate cost ratios:

`GM = ((R_invsqrt/C_invsqrt) * (R_dqi/C_dqi) * (R_dfthcsos/C_dfthcsos))^(1/3)`.

The cost product required for a target score scales as the cube of the score ratio. From the ledger's Kaggle-confirmed baseline `33.62520`:

| Target | Required ratio increase in product of reference/candidate ratios | Required total candidate-cost product reduction |
|---:|---:|---:|
| 35.60678 (last observed public record in committed ledger, stale) | 1.187418x | 15.784% |
| 35.66331 (user-requested threshold; not live-verified here) | 1.193082x | 16.183% |

A three-salt or four-salt local verification result is a screening result, not a Kaggle public score; only Kaggle `COMPLETE` results linked to the exact archive bytes count as a public score. The user's threshold `35.66331` differs from the last committed probe record `35.60678`. Because current Kaggle reads are unauthenticated, this report treats `35.66331` as the goal specified by the user, not a verified current leaderboard value.

The repo's own studies report that the public top-10 corpus cannot close this gap by recombination. Reaching it requires a genuinely new feasible circuit/portfolio, and a candidate must pass all official verifier salts before it can be safely selected for submission.

## Submission archive inventory and ranking

The committed inventory ranks `f0585759e2f1` first by *local worst-salt GM* (`33.62514367311312`). It is important not to confuse that with the Kaggle-confirmed `33.62520` for other archive bytes. The current releases list also includes more recent verified candidate releases in the same ~33.6250 class, but none of their titles establish a higher Kaggle score. No archive at or above 35.66331 is recorded.

The release-download attempt for `submission-f0585759e2f1` reached GitHub's API but failed at the signed release asset URL with EOF, matching the sandbox's documented restricted egress. Therefore no `submission.zip` was fabricated or opened locally. The release is still available to a GitHub Actions job with artifact access.

## PR state and data-integrity caveat

At inspection, the GitHub repository had one open PR (#171), a documentation-only full study, with CI and PR-ranking jobs in progress. The ranking workflow completed successfully for that PR; its evidence tier is expected to be non-score-bearing until it contains a release-pinned archive. The PR is not an archive score and should not be ranked by a number in its title/body.

The proposed study in #171 contains statements that conflict with repository evidence and should be corrected before merging: it says all PRs are merged although #171 itself is open; it describes the incumbent archive's local 33.62514 as a newer SOTA without clearly distinguishing Kaggle-confirmed status; several task frontier values/baselines do not agree with the canonical `analysis/ANALYSIS_REPORT.md` and score ledger (notably its `dfthcsos` ratio/cost discussion); and it makes broad claims about top-entry architecture without tying them to the manifest's artifact hashes. A truthful PR ranking must use release-pinned archive evidence, not PR prose.

This assessment intentionally does not merge #171 while its checks are unresolved and its documented numerical inconsistencies remain. It also does not attempt to merge already-merged or closed pull requests; their history is retained in GitHub.

## Operational status / next actions

1. **Top-10 bytes:** retrieve/restore the full `top10-complete-*` Actions artifact or run the archive workflow when Kaggle access is healthy. Existing manifests are evidence of the prior completed collection, not a local raw-data copy.
2. **Build the archive:** use the existing build-and-optimize workflow, which can restore the verified incumbent and runs official multi-salt verification. Keep the generated zip and its verification summary as paired artifacts.
3. **Submit:** first repair `KAGGLE_API_TOKEN` (or configure supported legacy credentials) in repository Actions secrets. Prior diagnosis was 401, not merely a daily-quota 429. Then submit only the best byte-identified archive that passes verification and the monotonic guard; poll until Kaggle returns `COMPLETE`.
4. **Record and rank:** tie every claimed score to the exact SHA-256 and Kaggle submission reference, update the score ledger, and rank open PRs by the verified archive evidence.
5. **Do not claim a record:** none of the evidence available in this checkout proves a score above 35.66331. The highest credible result is the documented 33.6252 Kaggle plateau; a new optimizer result must be measured rather than inferred.
