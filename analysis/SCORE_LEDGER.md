# Score ledger (Kaggle-backed)

- Generated (UTC): `2026-12-09T14:17:35Z`
- Probe taken (UTC): `2026-12-09T11:41:57.985376+00:00`
- **Warning: probe data is degraded; carried-forward sources are not current.**
  - `code_entries` last observed (UTC): `2026-12-08T18:46:14.570002+00:00`
  - `code_frontier` last observed (UTC): `2026-12-08T18:46:14.570002+00:00`
  - `leaderboard` last observed (UTC): `2026-12-08T18:46:14.570002+00:00`
  - `my_submissions` last observed (UTC): `2026-12-08T18:46:14.570002+00:00`
- Target GM: `35.60678`
- Target achieved (verified only): `NO`

## Best claim

| Field | Value |
| :--- | :--- |
| Score | `33.6252` |
| Evidence class | `verified` |
| Source | `probe` |
| Kaggle ref | `59526548` |
| Archive SHA-12 | `dec6310efcbc` |

## Best local (not a leaderboard score)

Local worst-salt GM `33.62501924877879` for archive `38c9c78a3a5d`. This is the multi-salt verifier's estimate; it is **not** a Kaggle result and must not be quoted as one.

## Gap to target

| Quantity | Value |
| :--- | ---: |
| GM multiplier required | `1.058931x` |
| Cost-product multiplier required | `1.187418x` |
| Cost reduction required | `15.784%` |

## Leaderboard (top rows)

| Rank | Team | Score | Submitted |
| ---: | :--- | ---: | :--- |
| 1 | Entangled Team | `35.60678` | `2026-12-08T01:49:55.1866667Z` |
| 2 | Z³C¹oherence | `35.51231` | `2026-12-08T07:17:18.5033333Z` |
| 3 | Cat with 2 Qubits | `35.03188` | `2026-12-05T08:44:27.9366667Z` |
| 4 | Strusia | `34.50487` | `2026-12-08T08:09:43.8566667Z` |
| 5 | Quinn Gao | `34.16873` | `2026-12-06T16:49:20.07Z` |
| 6 | Md Boktiar Mahbub Murad | `34.16254` | `2026-12-03T10:21:41.5533333Z` |
| 7 | codebeforework | `34.161` | `2026-12-08T11:00:52.66Z` |
| 8 | Jongwon | `34.11639` | `2026-12-04T22:52:48.73Z` |
| 9 | David Pilný | `34.10532` | `2026-12-08T06:16:20.19Z` |
| 10 | SuperPosition | `34.10444` | `2026-12-03T11:22:19.53Z` |

## Own submissions (evidence class)

| Ref | Score | Status | SHA-12 | Verified release |
| ---: | ---: | :--- | :--- | :--- |
| 59526548 | `33.6252` | `complete` | `dec6310efcbc` | `yes` |
| 59526421 | `33.6252` | `complete` | `38c9c78a3a5d` | `yes` |
| 59526230 | `33.6252` | `complete` | `dec6310efcbc` | `yes` |
| 59525614 | `33.6252` | `complete` | `38c9c78a3a5d` | `yes` |
| 59525514 | `33.6252` | `complete` | `dec6310efcbc` | `yes` |
| 59502377 | `33.6252` | `complete` | `dec6310efcbc` | `yes` |
| 59501251 | `33.6252` | `complete` | `40861bdd6de0` | `yes` |
| 59500120 | `33.6252` | `complete` | `38c9c78a3a5d` | `yes` |
| 59482755 | `33.6252` | `complete` | `40861bdd6de0` | `yes` |
| 58437783 | `28.09535` | `complete` | `None` | `no` |
| 58393447 | `27.31542` | `complete` | `None` | `no` |
| 58390631 | `27.31542` | `complete` | `None` | `no` |

## How to read this

Only a `verified` claim may be compared with the leaderboard: it requires a Kaggle `COMPLETE` score whose archive SHA-12 is published in a Release with a readable `verification_summary.json`. Everything else in this repository (local worst-salt GM, notebook titles, claimed scores in `top10_manifest.json`) is an estimate.

## 2026-12-09 — PR triage record (this session, `arena/da1771c8`)

There are five concurrent agent sessions on this repository. Their open PRs were
audited and merged in score order. The only one carrying a pipeline change (114)
cannot merge: its `src/vqcc/portfolio_search.py` hunk is applied on top of a base
where `load_components(...)` is called with an `extra_roots` keyword, i.e. the
branch was written before PR 106/111 landed that signature.

| PR | Head | Scope | Action |
| ---: | :--- | :--- | :--- |
| 114 | `f275cbb9` | dataset components + `wide_harvest` + `portfolio_search --extra-root` | **cannot merge — conflicted** |
| 112 | `87b80c3f` | tests + evidence audit docs + ledger refresh | stale `portfolio_search` hunk, **conflicted** |
| 116 | `a88b80d2` | study doc only | mergeable (unstable checks) |
| 113 | `d0deece0` | study doc only | mergeable (unstable checks) |
| 115 | `a7828a66` | study doc only | mergeable (CLEAN) |

None of these PRs, and none of the Releases in this repository, reports a Kaggle
`publicScore > 35.60678`. The verified account best remains `33.62520`.
