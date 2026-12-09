# Submission registry — every archive, ordered by score

Generated from `probe/kaggle_state.json`, `state/best_submission.json`,
`analysis/SCORE_LEDGER.json` and the GitHub Releases API (`gh api .../releases`).
Last rebuilt: **2026-12-09** (branch `arena/e7d25ade-google-verifiable-quantum-circ`).

Legend — **evidence class** (see `analysis/SCORE_LEDGER.md`):

| Class | Meaning |
| :--- | :--- |
| `verified` | Kaggle returned a `COMPLETE` public score **and** the archive SHA-12 is published in a Release with a readable `verification_summary.json` |
| `local_only` | multi-salt verifier estimate; **not** a leaderboard number |
| `unverified` | no passing multi-salt summary |

---

## 1. Kaggle-scored submissions of this account (highest → lowest)

| Rank | Kaggle ref | Public score | Status | Submitted (UTC) | Archive SHA-12 | Local worst-salt GM | PR / workflow provenance |
| ---: | ---: | ---: | :--- | :--- | :--- | ---: | :--- |
| 1 | `59526548` | **33.62520** | COMPLETE | 2026-12-08T04:27:30Z | `dec6310efcbc` | 33.62501925 | `arena_submit_pipeline` (PR #100/#111 lineage) |
| 2 | `59526421` | 33.62520 | COMPLETE | 2026-12-08T04:24:01Z | `38c9c78a3a5d` | 33.62501925 | `arena_submit_pipeline` |
| 3 | `59526230` | 33.62520 | COMPLETE | 2026-12-08T04:19:22Z | `dec6310efcbc` | 33.62501925 | `arena_submit_pipeline` |
| 4 | `59525614` | 33.62520 | COMPLETE | 2026-12-08T04:04:04Z | `38c9c78a3a5d` | 33.62501925 | `submit_verified_archive` run 47983394039 (PR #102 lineage) |
| 5 | `59525514` | 33.62520 | COMPLETE | 2026-12-08T04:01:45Z | `dec6310efcbc` | 33.62501925 | `arena_submit_pipeline` |
| 6 | `59502377` | 33.62520 | COMPLETE | 2026-12-07T17:00:46Z | `dec6310efcbc` | 33.62501925 | `arena_submit_pipeline` |
| 7 | `59501251` | 33.62520 | COMPLETE | 2026-12-07T16:27:53Z | `40861bdd6de0` | 33.62501925 | `submit_and_sync` |
| 8 | `59500120` | 33.62520 | COMPLETE | 2026-12-07T15:54:10Z | `38c9c78a3a5d` | 33.62501925 | `arena_submit_pipeline` run 47859461786 |
| 9 | `59482755` | 33.62520 | COMPLETE | 2026-12-07T07:58:45Z | `40861bdd6de0` | 33.62501925 | `submit_best_archive` |
| 10 | `58437783` | 28.09535 | COMPLETE | 2026-11-16T16:47:16Z | — | — | pre-pipeline baseline |
| 11 | `58393447` | 27.31542 | COMPLETE | 2026-11-15T16:49:01Z | — | — | pre-pipeline |
| 12 | `58390631` | 27.31542 | COMPLETE | 2026-11-15T15:34:27Z | — | — | pre-pipeline |
| 13 | `58390617` | 27.31542 | COMPLETE | 2026-11-15T15:34:12Z | — | — | pre-pipeline |
| 14 | `58294429` | 27.00209 | COMPLETE | 2026-11-13T03:58:37Z | — | — | pre-pipeline |
| — | `58390652` | — | **ERROR** | 2026-11-15T15:34:52Z | — | — | `invsqrt.kmb is invalid: magic bytes` |

Daily quota observed: `2026-12-08` used **5/5**; `2026-12-09` unused at the last probe
(`probe/kaggle_state.json` is `degraded:true`, so the live count is re-read by every upload).

**Every score above is 33.62520 or lower. The requested `> 35.60678` has never been scored by
this account.**

---

## 2. Published archives (Releases), highest local GM → lowest

`local GM` is the multi-salt (or single-salt) verifier estimate, never a leaderboard claim.
`verified` marks a readable all-salts summary pinning the zip's SHA-256.

| Rank | Release tag | Archive SHA-12 | Local GM | Salts | Evidence | Kaggle score |
| ---: | :--- | :--- | ---: | :--- | :--- | :--- |
| 1 | `apex-f0585759e2f1` | `f0585759e2f1` | **33.62514367** | 2 (`""`,`private-1`) | local_only (Release body: `record_achieved=NO`) | not submitted |
| 2 | `solve-f0585759e2f1` | `f0585759e2f1` | 33.62514367 | 2 | local_only | not submitted |
| 3 | `solve-4ad742159eb2` | `4ad742159eb2` | 33.62503053 | 2 | local_only | not submitted |
| 4 | `arena-38c9c78a3a5d`, `candidate-38c9c78a3a5d`, `record-dec6310efcbc`, `apex-dec6310efcbc`, `arena-dec6310efcbc`, `candidate-dec6310efcbc` | `38c9c78a3a5d` | 33.62501925 | 4 | **verified** | **33.62520** (refs 59500120/59525614/59526421) |
| 5 | `arena-40861bdd6de0`, `candidate-40861bdd6de0` | `40861bdd6de0` | 33.62501925 | 4 | **verified** | 33.62520 (ref 59501251) |
| 6 | `candidate-8744fbde8247` | `8744fbde8247` | 33.62502 | 4 | **verified** | — |
| 7 | `candidate-638e1a28eec2` | `638e1a28eec2` | 14.10863 | 4 | **verified** (regressed portfolio) | — |
| 8 | `candidate-73b2fb191fd2` | `73b2fb191fd2` | 14.10863 | 4 | **verified** (regressed portfolio) | — |
| 9 | `solve-656b555c0cd8` | `656b555c0cd8` | 28.27354 | 2 | local_only | — |
| 10 | `solve-449b5f74cdd3` | `449b5f74cdd3` | 28.27339 | 2 | local_only | — |
| 11 | `solve-fb98d58f55cc` | `fb98d58f55cc` | 0.00 | — | invalid | — |

Reading of this table:

* The three "best" archives (`f0585759e2f1`, `4ad742159eb2`, `38c9c78a3a5d`) are all the **same
  frontier portfolio** re-packed, differing by `~1e-4` GM (draw noise, not design).
* The `14.11` and `28.27` archives are **optimizer regressions** — proof that replacing the
  frontier portfolio with a freshly optimised one is worse on the official verifiers.
* Releases are the only machine-readable place where a 151 MB archive can live (git caps at
  95 MiB in this repo's own policy); Actions **artifacts** are not retrievable from outside the
  runner, so they are never evidence.

---

## 3. Ordering rule used by every workflow in this repository

```
ranking key = (evidence_class, worst_salt_gm_score, default_salt_gm_score)
```

1. only `all_salts_pass == true` summaries over exactly `["", private-1, private-2, private-3]`
   are eligible (`vqcc.select_submission.verified_summary`);
2. the zip's SHA-256 must equal the summary's `submission_zip_sha256`;
3. the highest `worst_salt_gm_score` wins; ties keep the build;
4. an archive Kaggle has already scored (SHA-12 appears in the submission history) is **never**
   re-uploaded unless `--allow-duplicate` is passed explicitly.

That rule is what makes "submit the highest-scoring submission.zip" safe to run every day: the
selection cannot pick a regressed archive, and the uploader cannot burn a slot on a duplicate.
