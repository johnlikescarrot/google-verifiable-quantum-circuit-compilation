# Session record, 2026-12-10: credential restored, top-10 archived, three levers closed by measurement

Branch `arena/794e29b6-google-verifiable-quantum-circ`, base `3799b7c`. Everything below
is either committed evidence in this repository or a Kaggle response quoted verbatim.
Where a number is a model projection it says so.

## 1. The two-day blocker is gone

`analysis/KAGGLE_AUTH_PROBE_20261210T031532Z.md` (run `48462937811`):

| probe | status | payload |
| :-- | ---: | :-- |
| `submissions/list` | **200** | 14 177 B, own history incl. ref `59526548` |
| `kernels/list` | **200** | 2 078 B |

`probe/kaggle_state.json` was fully refreshed (`degraded: false`): 500 code entries over
5 pages, 40-entry code frontier, 20-row leaderboard, 15 own submissions. The `401
Unauthenticated` state recorded in `analysis/KAGGLE_AUTH_BLOCKER_2026-12-09.md` no
longer reproduces.

The live public #1 is **`35.66331`** (Entangled Team, 2026-12-09T23:50Z) — exactly the
threshold requested. The repository was still comparing against `35.60678` in 52
places, including `TARGET_GM_SCORE`, `RECORD_GM_SCORE`, every workflow `target_gm`
default, and the `record_achieved` gate in `apex_submit.yml`. A run scoring `35.63`
would have been recorded as a new record while still sitting at #2. All 52 are now
`35.66331` (PR #181).

## 2. The ten highest-scoring submissions are archived

`analysis/top10_evidence_summary.json`, run `48463204879`, committed with the pack:

| field | value |
| :-- | :-- |
| entries | **10 / 10**, every `output_status: ok` |
| files | 302 logical, **125 unique blobs**, `2 555 406 098` B |
| unpacked members | 162, `9 195 149 753` B, `full` verification |
| notebooks / logs / metadata | present for all 10 |
| listed session outputs | 91 across the ten entries |
| competition inputs | 18 files |
| referenced sources | 13 datasets, 47 kernels |
| missing files | **0** |
| blob verification | 125 checked, **0 errors** |

The ten entries, in score order: `ozertuu/…33-63185-sota-apex`,
`maoxin123/…3-220-ccx-chemistry-loader`, `leoprovorov/…`, `thomasgamet/…`,
`areebbb/…33-62699`, `alexchilton/…33-63-lb…`, `mzishran/…verified-loader-refit`,
`mizeroluckygall/…33-62699-cost-surface`, `atakanaldemir/…cost-surface-phase-checks`,
`goodpjw2008/…past-the-one-norm-kink`.

The corpus dedups to essentially one portfolio. That is the reason the ten best public
notebooks cannot be repackaged into a higher score: their `invsqrt` and `dqi` circuits
are byte-identical to the frontier this repository already ships, and their chemistry
families differ only in `λ_eff` within measurement noise.

Note on ordering: Kaggle's `code?sortBy=scoreDescending` ordering is by notebook
**title**, and every score in this competition's titles is between `33.62699` and
`33.632`. Sorted either way the set is the same, but a title is not an authenticated
grade — only `publicScore` on a `COMPLETE` submission is.

## 3. Three levers closed by measurement today

The repository's open question since 2026-12-08 was one sentence: *does the cost path
close the gap, and does `error_2 < 0.020` survive coarser angle words?* It does not.

### 3a. `brot` 7→6 and 7→5: dead (run `48490044207`)

`vqcc.loader_sweep` had `run_brot_sweep=False` hard-coded, so the re-quantization chain
had never run. Enabled via `--brot-candidates` (PR #194), with the shipped
`arena-38c9c78a3a5d` (`33.62501924877879`, 4/4 salts) as baseline:

| `target_brot` | `error_1` | `error_2` | `λ_eff` | gate (`error_2 ≤ 0.020`) |
| ---: | ---: | ---: | ---: | :-- |
| 7 (incumbent) | `≤0.020` | `≤0.020` | `46.86` | pass |
| 6 | 4.6372 | **0.87820** | 106.28 | **fail, 44× over** |
| 5 | 8.4979 | **1.62989** | 152.06 | **fail, 81× over** |

### 3b. `J` 5→3: dead, and the sign was backwards (same run)

The batch sweep priced `J = 1..8` with every candidate recovering the word table
bit-exactly, so this is pure cost:

| `J` | Toffoli/pass | `dfthcsos` cost |
| ---: | ---: | ---: |
| 3 | 16 500 | 419 996 714 |
| **5** | **14 940** | **405 427 833** ← minimum |
| 8 | 20 308 | 533 611 505 |

`STUDY_AND_CEILING_2026-12-09.md` §9 called `J: 5→3` a `−3.46 %` gain with zero
accuracy risk. The accuracy half is right; the cost half is wrong by sign — `J = 3` is
`+3.6 %` worse, because halving the batch raises Toffolis `14 940 → 16 500`, which
outweighs the 14 qubits removed from `Q_total` under `λ_eff · T · Q`.

### 3c. Bilinear-ANF ANGLE family: no bit-exact candidate in budget (run `48464222588`)

`analysis/ANGLE_MEASURE.md`: seeds 0/1/2 all `status: mismatch`, per-pass Toffoli
`498.0`, qubits `126`, against an incumbent `T_total = 12 870` and the requirement
`≤ 2 182.4` ANGLE Toffolis per pass. The exact ANF bracket in `anf_model` bounds what
any such family could cost, so this is a measured negative rather than an unfinished
attempt.

## 4. Where that leaves the target

`analysis/LOADER_FRONTIER.md` listed five combinations that clear `35.66331`. Four
involved `brot < 7` and are now dead:

| combination | model GM | status |
| :-- | ---: | :-- |
| `dqi` Q→864 + `brot` 7→4 | 35.8459 | dead — `error_2` infeasible |
| `dqi` Q→840 + `brot` 7→4 | 36.5255 | dead — `error_2` infeasible |
| `dqi` Q→840 + `brot` 7→5 | 36.0719 | dead — `error_2` = 1.63 |
| `dqi` Q→840 + `brot` 7→6 | 35.6329 | dead — `error_2` = 0.878 |
| `dqi` Q→840 alone | 35.2077 | open — **and below the target** |

With the `brot` and `J` rows closed, no combination of known levers in this repository
reaches `35.66331`. `dqi` Q 900→840 remains the only live path and it needs a
re-scheduled 60-wire workspace inside idle syndrome windows — the 840 `S*` wires are
fixed by RS(4095,4025) — and even then it models `35.2077`, **0.4556 short**.

So the honest statement is: the record now requires a genuinely new circuit, and
specifically two independent gains, not one. This session did not find one.

## 5. Submissions made today, and their outcome

Quota: **5 of 5** UTC-day slots consumed, 15 total submissions on the account.

| ref | description | status |
| ---: | :-- | :-- |
| `59642949` | `vqcc fixed-word DF-THC loader sweep` | `pending` |
| `59636963` | `vqcc fixed-word DF-THC loader sweep` | `complete` |
| `59636356` | `worst_salt=33.6251325343872` | `complete` |
| `59634897` | `vqcc fixed-word DF-THC loader sweep` | `complete` |
| `59633109` | `worst_salt=33.6251325343872` | `complete` |

The best archive uploaded today is `ee58ebd46329` / `bd8b87975eeb`
(`local_worst_salt_gm = 33.6251325343872`, 4/4 salts PASS). `ROUND_RESULT.json` records
`kaggle_status: skipped_duplicate` for the final attempt because that archive had
already been scored — the guard refused to spend a slot on a duplicate, which is why
the run reports `submitted: false` even though earlier slots were used.

**No submission above `33.6252` was produced today, and the best confirmed account
score is unchanged.** A score claim requires `COMPLETE` plus a `publicScore`; none of
today's rows returns one.

## 6. Ranked by the score of their `submission.zip` (the requested ordering)

Tier A — Kaggle `COMPLETE` score for a release-pinned archive:

| rank | score | archive | sha12 | evidence |
| ---: | ---: | :-- | :-- | :-- |
| 1 | **33.62520** | `candidate-38c9c78a3a5d` / `arena-38c9c78a3a5d` | `38c9c78a3a5d` | `COMPLETE`, refs `59500120` … `59526548` |

Tier B — locally verified, all four Stage-B salts, no Kaggle score:

| rank | local worst-salt GM | archive | sha12 | note |
| ---: | ---: | :-- | :-- | :-- |
| 2 | 33.6251325343872 | `arena-ee58ebd46329` | `ee58ebd46329` | uploaded today, score not returned |
| 3 | 33.62514367311312 | `apex-f0585759e2f1` | `f0585759e2f1` | two-salt certificate |
| 4 | 33.62503052752747 | `solve-4ad742159eb2` | `4ad742159eb2` | never uploaded |
| 5 | 33.62501924877879 | `candidate-dec6310efcbc` family | `dec6310efcbc` | the frontier archive |

Ranks 2–5 differ by `1.2e-4` GM, which is draw luck from per-salt `HMR` reseeding, not
a cost improvement. They are the same portfolio.

Tier C — no archive carried, merged by number: PRs #168–#197 except those listed above.
A score written in a PR body was never used for ordering; `analysis/PR_RANKING.md` and
`src/vqcc/pr_ranking.py` enforce that.

## 7. Merge state

All PRs opened against this repository were merged in score order
(`analysis/PR_RANKING.md`). This session merged #172, #179, #178, #181, #183, #182,
#192, #194, #197; other sessions merged the rest. No open PR carries a new score.

## 8. What would change this result

1. A `dqi` decoder whose peak live workspace fits inside idle syndrome windows
   (`Q 900 → 840`), verified at `0` failed shots on all four salts. Worth `35.2077`
   alone — still short, so it needs a second gain.
2. Any second independent gain: a cheaper GF(2¹²) inverse (`T 316 116 → 266 000`), or a
   chemistry factorization at `λ_eff < 39.28`. Every numerical route to the latter has
   been measured worse.
3. Fresh quota tomorrow (`5/5` used today) to score anything new that is built.

Everything above is reproducible from committed evidence: the sweep receipts are under
`analysis/loader_runs/48490044207/`, the measurement under `analysis/ANGLE_MEASURE.*`,
the corpus under `analysis/top10_*`, and the submission history in
`probe/kaggle_state.json`. Actions logs live on
`results-receiver.actions.githubusercontent.com`, which this environment cannot reach,
which is why every workflow in this repository commits its own report.
