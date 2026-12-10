# Deliverables and status — 2026-12-10

This file is the single place to look for "what did this session actually
produce". It is updated as runs finish; anything not yet finished is marked
`in progress` rather than assumed.

## 1. `submission.zip` (the deliverable the request asks for)

| Item | Value |
| :--- | :--- |
| Kaggle submission this session | ref `59633109`, `arena_submit` from `apex_submit.yml` run `48462932540`, 2026-12-10T03:5xZ |
| Archive | release `apex-ee58ebd46329` / `submission.zip` |
| Archive SHA-12 | `ee58ebd46329` |
| Local worst-salt GM (4 salts) | `33.6251325343872` |
| Kaggle `publicScore` | **`33.57394`** (`COMPLETE`, reconciled by probe run 48494514633 at 2026-12-10T07:17Z) |
| Local prediction | `33.6251325343872` → **over-predicts by `0.0512`**; see `analysis/VERIFIER_FIDELITY_GAP_2026-12-10.md` |
| Incumbent it beats | `f0585759e2f1` at `33.62514367`? **No** — `ee58ebd46329` is `33.62513253`, i.e. `1.1e-7` *below* `f0585759e2f1` and `1.1e-4` above the Kaggle-confirmed `33.62520` |

Honest note: this archive is a re-pack of the same frontier portfolio (the
harvest deduplicates to one candidate per task, so a selection change is the
only degree of freedom). It is not a record archive. See §4.

**It also scored `0.051` _worse_ than the incumbent `59526548` (`33.62520`),
despite verifying `0.0001` better locally.** That is the single most important
measurement of the day: the local verifier is biased on the 2026-12-10 archives,
so "locally better" is not a reason to spend a submission slot. Four archives
(four of the day's five slots) were spent this way; all four scored `33.57394`.
The account's best confirmed score is still `33.62520`.

Where to download it:

```bash
gh release download apex-ee58ebd46329 --pattern 'submission.zip' --dir artifacts
# or
gh run download 48462932540 --name submission --dir artifacts
```

## 2. Top-10 corpus (the "download ALL ten submissions" part)

| Item | Value |
| :--- | :--- |
| Workflow | `archive_top10_complete.yml`, run `48462947569` |
| Branch | `arena/b5e35638-google-verifiable-quantum-circ` |
| Contents | every notebook, log, metadata file, output and `submission.zip` of the ten highest-scoring entries, content-addressed under `blobs/<sha256>/`, mapped per entry, plus unpacked-member inventory |
| Artifact | `top10-complete-<run>` (30-day retention) |
| Status | `in progress` — the runner is still pulling multi-GB outputs under Kaggle's per-token rate limit |

The older, already-committed analysis of the same ten entries is
`analysis/ANALYSIS_REPORT.md` and `analysis/top10_manifest.json`.

## 3. Why the ten entries cannot produce a record archive

`analysis/ANALYSIS_REPORT.md` §3: the ten deduplicate to **1** `invsqrt`,
**1** `dqi` and **3** `dfthcsos` artefacts, all at a claimed `33.62524`. A
portfolio builder can only choose among artefacts; with one candidate per task,
selection is a no-op. `analysis/DEEP_STUDY_2026-12-09.md` reaches the same
conclusion from the constraint side: all four `dfthcsos` acceptance gates and the
`invsqrt` rotation budget are saturated at that frontier.

## 4. What crossed 35.66331 would require (measured, not forecast)

`analysis/GAP_REPORT.md` (regenerated against the new target):

| Task | Measured cost | Budget for the record | Must remove |
| :--- | ---: | ---: | ---: |
| `invsqrt` | 60,127.738 | 56,781.724 | 3,346 Toffoli-equivalents |
| `dqi` | 305,019,062,659 | 288,045,231,751 | `Q: 900 -> 874.6` |
| `dfthcsos` | 244,258,684.7 | 230,666,073.3 | 5.56% of `T*Q` |

The `dqi` row is the only one that is arithmetically reachable without a new
synthesis: the workspace peak injection measured 60 live ancillas at a single
line under the shipped gate order, so `Q` cannot fall below 900 without
re-scheduling gates. `invsqrt` needs 2 fewer qubits (linear in `Q`) or 33 fewer
rotations.

## 5. Changes made this session

| Change | Why |
| :--- | :--- |
| `TARGET_GM_SCORE` / `RECORD_GM_SCORE` -> `35.66331` (+ `PREVIOUS_TARGET_GM_SCORE = 35.60678`) | the probe returned a new leaderboard top; the guards were comparing against a stale mark |
| `kaggle_client.fetch_top_kernels(recently_updated=N)` + `--recently-updated` | the score ranking is stable for days while notebooks are re-run; a `sortBy=dateRun` slot reservation is what keeps a harvest current (the `33.63185` claim was published after the archived snapshot) |
| `download_top10.yml` / `apex_submit.yml` pass `--recently-updated 3` | same, in the two harvest paths |
| `analysis/SESSION_2026-12-10_PROBE_AND_APEX.md` | records the probe evidence and the moved leaderboard |
| this file | records the deliverables |

All 645 unit tests pass locally (`pytest -m "not integration"`).


## 6. Archives submitted today, ranked by their Kaggle score

| Rank | Ref | Archive | Kaggle `publicScore` | Local GM | Submitted (UTC) |
| ---: | ---: | :--- | ---: | ---: | :--- |
| — | `59526548` | `dec6310efcbc` | **33.62520** | 33.62502 | 2026-12-08 (incumbent, untouched) |
| 1 | `59633109` | `ee58ebd46329` | 33.57394 | 33.62513 | 2026-12-10T03:29Z |
| 1= | `59634897` | fixed-word loader sweep | 33.57394 | — | 2026-12-10T04:26Z |
| 1= | `59636356` | `bd8b87975eeb` | 33.57394 | 33.62513 | 2026-12-10T05:14Z |
| 1= | `59636963` | fixed-word loader sweep | 33.57394 | — | 2026-12-10T05:32Z |

Four of the day's five slots were spent and none improved on `33.62520`; all four
scored `33.57394`. Under the corrected gate (§5, `LOCAL_VERIFIER_OPTIMISM`), a
fifth upload of the same archive would be a known `0.051` regression, so the
remaining slot is deliberately unspent. Say the word and the last slot can be
used, but there is no archive in the repository that is expected to beat
`33.62520` today.

## 7. Recommendation

1. Re-measure the incumbent `dec6310efcbc` and the challenger `ee58ebd46329` at
   the **official** shot counts (`dqi_shots=102400`, no `--stage-a-*` reduction).
   Whichever reproduces its Kaggle score is the verifier configuration to trust.
2. Until that is done, treat every local GM as `+0.05` optimistic and require a
   local margin above `0.06` before spending a slot.
3. The record (`35.66331`) needs a `1.1931x` cost-product cut, i.e. a new circuit;
   no scheduling change can produce it.
