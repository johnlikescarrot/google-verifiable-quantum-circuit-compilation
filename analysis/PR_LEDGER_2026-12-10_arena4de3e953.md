# PR ledger — 2026-12-10 session arena/4de3e953

Rule (repository convention): every task ships as a PR; PRs merge in order of the
verified score of the archive they produce (archive-less PRs first, they unblock the
rest); every score is either a Kaggle `publicScore` for a `COMPLETE` submission or a
local worst-salt GM from a passing `verification_summary.json`. No forecast is a score.

| Order | PR | What it ships | Archive it produces | Score of that archive | Status |
| ---: | --- | --- | --- | --- | --- |
| 1 | [#184](https://github.com/johnlikescarrot/google-verifiable-quantum-circuit-compilation/pull/184) | masked `kaggle_token` dispatch-input transport + target constant | none (transport) | — | **closed by the owner** ("conflicting workflow edits adding plaintext kaggle_token inputs") |
| 2 | [#189](https://github.com/johnlikescarrot/google-verifiable-quantum-circuit-compilation/pull/189) | owner-compliant cleanup: all credential inputs removed (secret-only wiring, strict contracts restored), dispatch-only stage triggers, session record + checkpoint | none (transport) | — (tier C) | **merged** 2026-12-10T04:43Z |
| 3 | [#190](https://github.com/johnlikescarrot/google-verifiable-quantum-circuit-compilation/pull/190) | this ledger + run receipts hand-off | none (docs) | — | merged on sight |

## Score ranking of the archives referenced by this session (unchanged measured frontier)

| Tier | Archive | Score | Evidence |
| --- | --- | --- | --- |
| A | `38c9c78a3a5d` | **33.62520** | Kaggle `publicScore`, ref `59526548`, `COMPLETE` |
| B | `f0585759e2f1` | 33.62514367 | local worst-salt GM (2-salt summary; stage1 re-verifies at 4 salts) |
| B | `dec6310efcbc` | 33.62501925 | local worst-salt GM, 4/4 salts |

Record target `> 35.66331` (user-asserted, 2026-12-10): **not reached** by any archive in
this repository or the public top-10 corpus (code-tab claims top out at 33.632).
`analysis/ROUND_2026-12-10_3566331.md` gives the per-task cuts required.

## In-flight rounds (runs, not code; queued on repo-wide runner starvation)

`48464568959` (complete top-10 archive) · `48464573761` (apex optimize+submit) ·
`48465066708` (stage1 always-submit) · `48465069748` (stage2 harvest+submit).
Their receipts land as follow-up PRs in this ledger, ranked by the archive score each
produces. Resume rules: `state/arena_checkpoint.json` and
`analysis/SESSION_2026-12-10_arena4de3e953.md`.
