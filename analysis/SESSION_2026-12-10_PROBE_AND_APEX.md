# Session 2026-12-10 — token restored, apex run, and what the record actually requires

Purpose: record the measurable state at the start of this session, so the next
session can resume from here instead of re-deriving it. Every number is either a
Kaggle response, an official-verifier output, or arithmetic on those two.

## 1. The 2026-12-09 authentication blocker is resolved

`probe_kaggle.yml` run `48462705270` (branch
`arena/b5e35638-google-verifiable-quantum-circ`) authenticated successfully at
`2026-12-10T03:14:01Z` and wrote `probe/kaggle_state.json`:

| Field | Value |
| :--- | :--- |
| `meta.source` | `/competitions/list` (real API answer, not a placeholder) |
| `teamCount` | `4522` |
| `userHasEntered` | `true` |
| `my_submissions.today_count` | `0` of `5` (fresh UTC day) |
| `my_submissions.count` | `15` |

So `analysis/KAGGLE_AUTH_BLOCKER_2026-12-09.md` is closed by evidence, not by
assumption. The correct cheap probe is `probe_kaggle.yml`; it costs no submission
slot.

## 2. The target moved: the record is now `35.66331`

| Rank | Team | Score | Submitted (UTC) |
| ---: | :--- | ---: | :--- |
| 1 | Entangled Team | **35.66331** | 2026-12-09T23:50:50Z |
| 2 | Z³C¹oherence | 35.57662 | 2026-12-09T23:32:36Z |
| 3 | Cat with 2 Qubits | 35.03188 | 2026-12-09T19:36:54Z |

The `35.60678` figure quoted in older notes (`TARGET_GM_SCORE`,
`analysis/GAP_TO_RECORD_2026-12-07.md`) is no longer the leaderboard top. Any
workflow literal still comparing against `35.60678` is comparing against rank 3's
neighbourhood, not the record; `src/vqcc/__init__.py:TARGET_GM_SCORE` should be
raised to `35.66331` in a follow-up PR so the monotonic gates stop treating a
rank-2-class archive as "record pace".

## 3. Our confirmed position is unchanged

| Quantity | Value | Source |
| :--- | ---: | :--- |
| Best Kaggle `publicScore` | `33.62520` | ref `59526548`, `COMPLETE` |
| Archive SHA-12 | `dec6310efcbc` | same submission |
| Best local worst-salt GM | `33.62514367` | release `submission-f0585759e2f1` |
| Gap to current record | `1.0607x` GM, `1.1934x` cost-product | arithmetic |

## 4. The public frontier moved too — and it is *not* the ten kernels we archived

The ten kernels captured by `download_top10.yml` /
`archive_top10_complete.yml` on 2026-12-09 top out at a claimed `33.62524`
(`analysis/ANALYSIS_REPORT.md` §2), and they deduplicate to **one** `invsqrt`,
**one** `dqi` and **three** `dfthcsos` artefacts (§3). That is why
re-harvesting them cannot move the score: selection among one candidate per task
is a no-op.

The live code frontier on 2026-12-10 is different. `probe/kaggle_state.json`
(`code_frontier`, 40 rows) now lists notebooks published *after* the archived
set, several of which claim more than `33.62524`:

| Claimed (title text) | Kernel |
| ---: | :--- |
| `33.63185` | `ozertuu/google-quantum-ai-vqcc-33-63185-sota-apex` (updated 2026-12-10T02:24Z) |
| `33.632` | `maoxin123/qcc-33-632-3-220-ccx-chemistry-loader` |
| `33.62699` | `areebbb/...33-62699`, `mizeroluckygall/...33-62699`, `goodpjw2008/...33-62699`, `kalidenaiarys/...33-62699` |

A title claim is **not** a verified score (`vqcc.ledger` rule), but it is a
pointer: the `ozertuu` SOTA-apex notebook was re-run after our archive was cut
and is the only public entry claiming a `+0.0066` step. Two facts follow:

1. The top-10 snapshot aged out within ~24 h. Ranking kernels by
   `scoreDescending` is not the same as ranking by *recency*; the harvest query
   should also sweep `sortBy=updatedAsc/Desc` for the newest re-runs, otherwise a
   newer, better artefact family is never downloaded.
2. `maoxin123`'s title names a concrete lever — a **3,220-CCX chemistry
   loader** — which is the `dfthcsos` `W`-refit/loader-width lever already
   identified as lever #2 in `analysis/DEEP_STUDY_2026-12-09.md`, not the
   `invsqrt` qubit-compaction lever.

## 5. What this session dispatched

| Run | Workflow | Branch | Inputs | Purpose |
| ---: | :--- | :--- | :--- | :--- |
| `48462932540` | `apex_submit.yml` | `arena/b5e35638…` | `mode=optimize`, `download_top10=true`, `download_aux_sources=true`, `submit=true`, `budget_minutes=200` | probe → harvest top-10 → build/optimize → 4-salt verify → **always upload** → Release + state commit |
| `48462947569` | `archive_top10_complete.yml` | `arena/b5e35638…` | `limit=10`, `download_aux_sources=true`, `retention_days=30` | preserve every file of the ten highest-scoring entries as a content-addressed `top10-complete-<run>` artifact |

`apex_submit.yml` is the only workflow that satisfies "always submit" without a
second dispatch: its `Upload the archive to Kaggle` step is gated on
`inputs.submit` (default `true`) and runs `vqcc.arena_submit` with
`--poll-timeout 2400`, then reconciles with the live history.

## 6. Honest ceiling

No archive in this repository or in the ten archived kernels verifies above
`~33.626`. Crossing `35.66331` needs a `1.1934x` cost-product cut, i.e. new
circuits, not a new packaging of the existing ones. The three measured levers
remain (in the order the evidence supports):

1. `invsqrt` qubit compaction `Q: 36 → 23` (`-36%` cost, `+18%` GM) — the only
   lever large enough on its own.
2. `dqi` ancilla elimination `Q: 900 → 840` (`-13%` cost, `+4.6%` GM).
3. `dfthcsos` loader width / `Lambda` refit via `W` (`-15%` cost class,
   `+4.6%` GM) — the `3,220-CCX loader` claim above is this lever.

The pipeline can *ship* a record archive the moment such a circuit exists; it
cannot *synthesise* one from public artefacts, and this document does not claim
otherwise.
