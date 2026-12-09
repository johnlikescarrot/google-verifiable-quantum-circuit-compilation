# Open pull requests ranked by the score of their `submission.zip`

Generated `2026-12-09T14:55:41.616041+00:00` for `johnlikescarrot/google-verifiable-quantum-circuit-compilation`.

Ordering rule: tier `A` (Kaggle `COMPLETE` score for a release-pinned
archive) before tier `B` (locally verified archive, all salts pass) before
tier `C` (study/tooling, no archive); inside a tier, higher score first,
then lower PR number. A score written in a PR body is **not** used for
ranking — it is reported only to expose an overstatement.

| # | PR | Tier | Score | Kind | Evidence |
| ---: | :--- | :---: | ---: | :--- | :--- |
| 5 | #127 `arena/b7ce44be-google-verifiable-quantum-circ` | B | 33.62514 | local | release `solve-f0585759e2f1`, sha12 `f0585759e2f1` |
| 6 | #131 `arena/62a8b7bc-google-verifiable-quantum-circ` | B | 33.62502 | local | release `arena-38c9c78a3a5d`, sha12 `38c9c78a3a5d`, ref `59500120` |
| 7 | #139 `arena/84fe31b6-google-verifiable-quantum-circ` | B | 33.62502 | local | release `arena-38c9c78a3a5d`, sha12 `38c9c78a3a5d`, ref `59500120` |
| 8 | #140 `arena/71dc79c9-google-verifiable-quantum-circ` | B | 33.62502 | local | release `arena-38c9c78a3a5d`, sha12 `38c9c78a3a5d`, ref `59500120` |
| 9 | #141 `arena/a472c2d0-google-verifiable-quantum-circ` | B | 33.62502 | local | release `arena-38c9c78a3a5d`, sha12 `38c9c78a3a5d`, ref `59500120` |

## Merge order

1. PR #127 — research: exact ANF bound on the dfthcsos loader + measurable submit round (target 35.60678)
2. PR #131 — [score n/a] Entire-repository audit + complete top-10 evidence + exact W-refit probe
3. PR #139 — docs(study): in-depth repository study 2026-12-09 (84fe31b6) — baseline 33.62520, target >35.60678
4. PR #140 — fix(dfthcsos): price loader width J separately from brot; regenerate the brot sweep; add calibration, evidence and study
5. PR #141 — docs(study): reconcile the 2026-12-09 study with main's cache-poisoning fix and submission registry (no score claim)

Tier `C` rows are merged last because they carry no archive: merging them
first would only add review surface for zero score.
