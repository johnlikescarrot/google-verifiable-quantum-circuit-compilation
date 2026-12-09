# Submission inventory, ranked by score (2026-12-09)

Every `submission.zip` this repository has published, with its SHA-12 (from the GitHub
Release asset digest, which is the authoritative byte identity), size, local
multi-salt GM and Kaggle outcome. This is the ordered record the task asked for:
"organise the PRs by the score of their `submission.zip`".

## Rank 1 — the highest-scoring archive in the repository

| field | value |
| :-- | :-- |
| Release | `apex-f0585759e2f1` (also `solve-f0585759e2f1`) |
| SHA-256 | `f0585759e2f17833f25e8386d67f9196660bcf51922ed714eab5f235269232e8` |
| SHA-12 | `f0585759e2f1` |
| bytes | `151 354 909` |
| local worst-salt GM | `33.62514367311312` |
| Kaggle public score | **not available** — the archive was never uploaded (see below) |
| verification | `verification_summary.json` published with it (`apex`, 2026-12-09T14:22Z) |

Its local GM (`33.625144`) is `1.2e-4` above the `33.625019` frontier — the same
portfolio with a different `dqi` byte-level re-draw. That difference is **draw luck, not
a cost improvement** (`analysis/METRIC_INTERNALS_2026-12-07.md` §2: the verifiers reseed
every `HMR` from archive hash + salt, and the private board draws again). It cannot move
a leaderboard position.

## Rank 2 — the archive Kaggle actually scored

| field | value |
| :-- | :-- |
| Release | `candidate-38c9c78a3a5d`, `arena-38c9c78a3a5d` |
| SHA-256 | `38c9c78a3a5d6707a50e8d3033d0c948b703c23ba1482b0a5c4e9b4cd06cee56` |
| bytes | `151 417 397` |
| local worst-salt GM | `33.62501924877879` (4/4 salts PASS) |
| **Kaggle public score** | **`33.62520`, `COMPLETE`**, refs `59500120`, `59501251`, `59502377`, `59525514`, `59525614`, `59526230`, `59526421`, `59526548` |

This is the only archive in this repository with a Kaggle-confirmed score.

## Rank 3 — equivalent-cost re-draw

| field | value |
| :-- | :-- |
| Release | `solve-4ad742159eb2` |
| SHA-256 | `4ad742159eb2d16fa053086986522e34b5941a7eb3a35a59ed71e035c841e927` |
| local worst-salt GM | `33.62503052752747` |
| Kaggle | not uploaded |

## Rank 4 — same portfolio, different packaging

`candidate-dec6310efcbc`, `arena-dec6310efcbc`, `apex-dec6310efcbc`,
`record-dec6310efcbc` — local GM `33.62501924877879`, SHA-12 `dec6310efcbc`
(`151 417 397` B family). One of them (ref `59526548`) scored `33.62520`.

`candidate-40861bdd6de0` / `arena-40861bdd6de0` — local GM `33.62501924877879`,
SHA-12 `40861bdd6de0`, scored `33.62520` (ref `59501251`).

`candidate-8744fbde8247` — local GM `33.62502`, SHA-12 `8744fbde8247`, uncorroborated.

## Rank 5 and below — regressions, never submitted

| Release | local GM | why it is worse |
| :-- | --: | :-- |
| `solve-656b555c0cd8` | `28.27354` | optimizer path replaced the frontier `dfthcsos`; the DQI cost was priced at reduced shot count (`analysis/FRONTIER_ANALYSIS_2026-12-08.md` §3) |
| `solve-449b5f74cdd3` | `28.27339` | same |
| `candidate-73b2fb191fd2`, `candidate-638e1a28eec2` | `14.10863` | optimizer regression (`analysis/REGRESSION_73b2fb19_2026-12-07.md`) |
| `solve-fb98d58f55cc` | `0.0` | build produced no valid archive |

## Why Rank 1 was not submitted, and what is queued

`apex-f0585759e2f1` was published at `2026-12-09T14:22Z`. The submission attempt in the
same window failed with Kaggle `401 Unauthenticated`
(`analysis/SESSION_RESULT_2026-12-09_F409.md`), and an independent read-only probe
confirms the credential state with committed evidence:
**`analysis/KAGGLE_AUTH_PROBE_*.md` → `{"code":401,"message":"Unauthenticated"}`** on
both `submissions/list` and `kernels/list`.

So the correct ordering of the archives is above, and the correct submission action is:

| step | owner | status |
| :-- | :-- | :-- |
| 1. rotate `KAGGLE_API_TOKEN` | repo admin (Settings → Secrets → Actions) | **blocked** — the agent's GitHub integration gets `403` on the secrets API |
| 2. dispatch `Submit Best Archive (gated + recorded)` with `submit=true`, `source=release` | Actions | ready; `vqcc.select_submission` picks Rank 1/2 class automatically |
| 3. poll to `COMPLETE`, then `vqcc.ledger` | Actions | ready |

Expected outcome, stated in advance: a `33.6`-class upload, i.e. public-frontier parity,
**not** a record. `analysis/STUDY_AND_CEILING_2026-12-09.md` §5 shows what would have to
be *built* to exceed `35.60678`.
