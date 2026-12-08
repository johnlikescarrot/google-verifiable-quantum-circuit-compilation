# Repository study + record status — 2026-12-08

Branch `arena/205cca08-google-verifiable-quantum-circ`, based on `97ebd29` (merge of PR #52).
This document is the *study* deliverable: what the repository does end to end, what the
top-10 harvest actually contains, what the official metric pays for, and what the honest
position on the `35.60678` / `35.49916` targets is. It is written to be checkable: every
number below is either quoted from a committed artefact or recomputable with a command from
§7.

## 1. What the repository is

A three-stage research/competition pipeline for the Kaggle Featured competition
`google-verifiable-quantum-circuit-compilation` (`competitionId=161954`), plus a large body
of measured analysis.

| Area | Files | What it does |
| :--- | :--- | :--- |
| Harvest | `src/vqcc/kaggle_client.py` (54 KB), `harvest.py`, `analyze_entries.py` | Bearer-token Kaggle client: paginates `kernels_list(sortBy=scoreDescending)`, lists each kernel's session outputs, streams only the interesting blobs (submission.zip, `*.kmb`, `*npz`, receipts), SHA-256 dedups across kernels, writes `analysis/top10_manifest.json` + `analysis/ANALYSIS_REPORT.md`, builds a <450 MB Actions bundle. |
| Build | `build_submission.py` (35 KB), `optimizers/{invsqrt,dqi,dfthcsos}_opt.py` (82/44/144 KB), `dfth_cost.py`, `dfth_lambda.py`, `chemistry_challenger.py` | Discovers candidate `invsqrt.kmb`/`dqi.kmb`/`dfthcsos/` triples, runs task-specific optimizers, packs `submission.zip`, and multi-salt verifies with the official `kickmix` verifiers. |
| Verify | `verifier_runner.py` (28 KB), `score_model.py` (27 KB), `gap_report.py` | Runs the three official verifier scripts under several salts, reproduces the exact cost formula (`Q·(T_CCX + (T_T + n_rot·(0.56·log2(1/ε)+5.3))/4)`, `R(ε₊)·Q²·T`, `λ_eff·T·Q`), and inverts the GM to "which lever must move how much". |
| Submit | `submission_guard.py` (54 KB), `arena_submit.py`, `select_submission.py`, `submit_archive.py` | Monotonic guard + unconditional uploader + "pick the best verified Release" selector; all polling until the score is terminal. |
| Sync | `repo_sync.py` (22 KB) | Secret/size-scanned commits back to `main`, Release-attached archives (151 MB zips never enter git). |
| Truth (new) | `ledger.py`, `verified_archives.py` | Reconciled score ledger and Release audit; see §6. |

14 workflows exist before this PR (`ci`, `diag_tests`, `download_top10`, `build_and_optimize`,
`build_verify_submit`, `submit_and_sync`, `submit_verified_archive`, `arena_submit_pipeline`,
`harvest_top10`, `chemistry_challenger`, `deep_frontier`, `fetch_run_log`, `probe_kaggle`,
`run_probe_verifiers`). Two more are added here: `truth_refresh.yml` and
`submit_best_archive.yml`.

## 2. The ten highest-scoring code entries — what they really contain

`analysis/top10_manifest.json` (fetched 2026-12-07T17:41Z, 3.47 GB downloaded, all ten entries
`output_status: ok`) deduplicates to:

| Component | Unique artefacts | Notes |
| :--- | ---: | :--- |
| `invsqrt.kmb` | **1** (`19ac00a3…`) | referenced by 9 of 10 kernels; `Q=36`, 1 433 CCX, 33 rotations, cost 60 127.79 |
| `dqi.kmb` | **1** (`0af13d33…`) | 9 of 10 kernels; `Q=900`, `T=316 116`, cost 3.050e11 — itself a byte-redraw of `3fb3bafb` (8 bytes differ) |
| `dfthcsos` weights | **3** (`738527f3…`, `556125f9…`, `bebd5348…`) | 15 angle files identical across kernels (`f4c95d1e…` = maoxin123 loader 11, 238 Toffoli/pass) |

Claimed scores in the manifest range `21.37712 … 33.62521`. Only `dennis6886` (21.37712,
fused-DQI reproduction) is materially different; `ghazarosbarseghyan91` publishes an EDA
notebook. The Kaggle code-list API returns **no numeric score** for these entries, so the
"top 10 by score" ordering is approximate — `analysis/FRONTIER_STATUS_2026-12-07.md` §"Limits"
records this correctly, and the new `vqcc.probe_kaggle.probe_competition_kernels` captures the
raw listing (including `score: null`) so future sessions can see that for themselves.

**Consequence:** the recombination search space for a submission is `1 × 1 × 3`. A portfolio
builder can only select among artefacts; with one candidate per task, selection is a no-op.
The public frontier is therefore a single number — `33.62521` — and this account has already
submitted an archive at that frontier (`33.62520`, ref `59482755`).

## 3. Where the cost actually is (verifier-exact)

Measured per-task state of the frontier archive (`analysis/PER_TASK_BREAKDOWN.md`,
`analysis/GAP_TO_RECORD_2026-12-07.md` §2, both reproduced by `vqcc.score_model`):

| Task | Cost | Ratio (ref/cost) | Structure | Saturated constraint |
| :--- | ---: | ---: | :--- | :--- |
| `invsqrt` | 60 127.79 | 34.5393 | `Q=36`, 1 433 Toffoli (1 670 eq.), 33 rotations | scratch must return to `|0⟩`, tol `2^-24/√x` |
| `dqi` | 3.050e11 | 80.1223 | `Q=900` (840 syndrome + 60 workspace), `T=316 116` | `ε₊<1/16`, 0 failed shots of 102 400 |
| `dfthcsos` | 2.4426e8 | 13.7379 | `Q_total=405`, `T_total=12 870`, `λ_eff=46.8615` | `error_1,error_2 < 0.020`, `Λ>49`, `E_gap>3.914898` |

`GM = (34.5393 · 80.1223 · 13.7379)^(1/3) = 33.625`.

Two facts that the repository has measured and that I re-derived from source:

1. **The DQI repetition factor cannot be improved.** `ε₊` is a one-sided Clopper-Pearson bound
   at `δ = 2^-128`; with `k` failed shots out of `n = 102 400`:

   | k | ε₊ | R(ε₊) | GM |
   | ---: | ---: | ---: | ---: |
   | 0 | 8.6606e-4 | **1.191260** | **33.62501** |
   | 1 | 9.1042e-4 | 1.196731 | 33.57369 |
   | 2 | 9.4882e-4 | 1.201388 | 33.53026 |

   Zero failures is optimal, and it is the state of every public artefact. (An earlier
   hypothesis in `GAP_ARITHMETIC` that `R(1 failure) < R(0)` is wrong — rechecked here.)
2. **Every numerical lever is exhausted.** Rotation LP retuning gains `4e-6` GM
   (`invsqrt`), the `λ_eff` refit lineage ground 9 ppm over 14 generations
   (`analysis/PUBLIC_FRONTIER_MAP_2026-12-07.md` §2), and all four `dfthcsos` gates sit within
   `5e-7`–`8e-8` of their walls, so cheaper factorizations were infeasible by ~4.7× in the
   round-5/6 sweeps.

## 4. The arithmetic of the two targets

| Target | GM multiplier | Cost-product multiplier | Single-task cost cut (others fixed) |
| ---: | ---: | ---: | ---: |
| `35.49916` (LB #1, 2026-12-07) | ×1.0557 | ×1.1766 | −15.01 % |
| `35.60678` (requested) | ×1.0589 | ×1.1875 | −15.80 % |

Holding two tasks fixed, the required moves are: `invsqrt` `Q 36→30` (breaches the 22-qubit
`x` register + clean-scratch rule), `dqi` `Q 900→876`, or `dfthcsos` `T·Q −15.8 %`. Or, spread
evenly, **−5.3 % on each of the three**.

The record holders (35.49916 / 35.43960 / 35.03188) are therefore running circuits that exist
in no public notebook: rank #3 alone is +4.2 % GM above the public plateau, i.e. a 13 % cost
product they have never published. Fourteen refit generations and six optimiser rounds in this
repository did not move any benchmark by more than 2.8 %.

## 5. Honest status of "a record-breaking submission.zip"

I cannot produce one, and the reason is arithmetic rather than effort:

* recombining the top-10 gives exactly the current archive (33.6252 on Kaggle);
* every *numerical* lever is provably saturated (§3);
* every *structural* lever that could reach the target (`dqi` workspace 900→~830, `invsqrt`
  36→30, a new `dfthcsos` factorization family) requires synthesising a circuit that does not
  exist yet — a research project measured in days of `kickmix` work, needing the competition
  binaries, which are only reachable from Actions with the `KAGGLE_API_TOKEN` secret.

What a session *can* do — and what this PR does — is make every claim falsifiable and make the
next submission as cheap and as safe as possible:

1. the pipeline can always upload the best verified archive (`submit_best_archive.yml`, dry-run
   by default, `submit=true` to spend a slot);
2. the archive is refused unless a passing multi-salt summary pins its SHA-256 and it contains
   the full portfolio (§6);
3. the committed ledger states exactly which score came from Kaggle, which from the local
   verifier, and whether the target is achieved.

## 6. What this PR adds

| File | Purpose |
| :--- | :--- |
| `src/vqcc/ledger.py` | Reconciles `probe/kaggle_state.json` with `state/best_submission.json` and the verified-Releases list into `analysis/SCORE_LEDGER.{json,md}`. A claim is `verified` only when its archive SHA-12 matches a Release whose summary passes and whose zip hashes to that summary; `local_only` numbers are never compared with the leaderboard. |
| `src/vqcc/verified_archives.py` | Audits Releases: candidate-tagged, carries both `submission.zip` and `verification_summary.json`, summary parses with `all_salts_pass: true`, and (optionally) the zip re-hashes to the summary's hash. Ranks archives by verified worst-salt GM. |
| `src/vqcc/probe_kaggle.py` | Now also captures competition metadata, the full paginated code-entry listing (with the raw `score` field, `null` included), and the disk budget of `downloads/` — the three things every earlier "download failed" report lacked. |
| `.github/workflows/truth_refresh.yml` | Scheduled + dispatchable: probe → Release audit → ledger → commit. Never submits, never touches quota. |
| `.github/workflows/submit_best_archive.yml` | Build-or-reuse → **safety gate** (multi-salt pass, SHA-256 pin, archive contains `invsqrt.kmb` + `dqi.kmb`) → `arena_submit` (dry-run unless `submit=true`) → ledger refresh → Release + commit of `analysis/rounds/submission-<run>.json`. |
| `tests/test_ledger.py`, `tests/test_verified_archives.py` | 29 tests pinning reconciliation and audit rules (stale state must lose, a lying summary must be rejected, a draft/non-candidate Release must be ignored). |
| `tests/test_probe_kaggle.py` | +6 tests for pagination, `429` handling, metadata fallback and disk accounting. |

Verification: `PYTHONPATH=src pytest -q -m "not integration" tests/` → **245 passed,
1 skipped**.

## 7. Reproduction

```bash
# study numbers
PYTHONPATH=src python -m vqcc.score_model --target 35.49916
python -m json.tool analysis/top10_manifest.json | head -40
python -m json.tool analysis/PER_TASK_BREAKDOWN.md   # tables quoted in §3

# truth
gh workflow run truth_refresh.yml --ref <branch>            # probe + audit + ledger
gh workflow run submit_best_archive.yml --ref <branch> \
  -f source=release -f submit=false                         # dry run, shows the gate
gh workflow run submit_best_archive.yml --ref <branch> \
  -f source=release -f submit=true                          # spends one daily slot
```

## 8. What would actually break the record (handoff)

In priority order, each with the file that must change:

1. **`dqi` workspace** — `Q 900 → ~830` is exactly the record. `dqi_opt.py` already measures
   `protected_syndrome_qubits=840`, `peak_live=60` (round `47904874968`), so the problem is
   explicitly gate re-scheduling of the 60 workspace qubits, not compaction. Cost is `Q²`.
2. **`dfthcsos` factorization family** — a new `(U, words)` at the frontier shape `(9,127,45)`
   that breaks the 46.86 one-norm plateau of the *current word table*, or a cheaper loader
   family; score candidates with `dfth_cost.py` (`λ_eff·T·Q`, already verifier-exact).
3. **`invsqrt` zero/one-ancilla synthesis** — `Q 36 → 23` (22 `x` + 1 phase) would be +18 % GM;
   `build_compact_invsqrt_circuit` is the testbed but does not reach it today.

Any of these must arrive with an official-verifier PASS across ≥3 salts **and** a completed
Kaggle submission before it is called a record. Until then the ledger will keep printing
`Target achieved (verified only): NO`, which is the correct reading of the evidence.

## 11. Addendum (2026-12-08, after re-landing on current `main`)

`main` moves fast — parallel sessions force-pushed it while this branch was being written, and a
merge was lost in the process. Two things were re-checked against the current `main` (`d01c2f4`):

**Already landed, so not re-added here:** the ledger / verified-archives modules and
`truth_refresh.yml`; the `invsqrt`/`dqi`/`dfthcsos` metadata + paginated code-entry + disk-budget
probe endpoints; 429-aware backoff in `probe_kaggle._get` and `arena_submit.with_rate_limit_backoff`;
`TARGET_GM_SCORE = 35.60678` (with `PRIOR_TARGET_GM_SCORE = 35.49916` retained).

**Re-landed here because they were missing on `main` and each one loses information:**

| Fix | Why it matters |
| :--- | :--- |
| `probe_kaggle.merge_reports` / `probe_is_degraded` + atomic write in `main()` | retry backoff still gives up eventually; without the merge a fully rate-limited run overwrites a good `probe/kaggle_state.json` with error payloads. The report is now tagged `degraded=true` and `carried_forward_from=<timestamp>`. |
| `arena_submit.reconcile_pending_refs` | an upload whose *poll* failed keeps a real `ref` and no score. This is not hypothetical: ref `59526230` (this branch's own live upload, sha `dec6310e`) was recorded `poll_failed` and only became `33.62520` on the next run because of this function. Without it the ledger under-reports the account's best score forever. |

Both are covered by tests (`tests/test_probe_kaggle.py`, `tests/test_arena_submit.py`).

**Delivery-harness evidence on current `main`:** `submit_best_archive.yml` (dry run) selects the
best verified Release, passes the four-salt + SHA-256 + portfolio-completeness gate, and spends
nothing; `truth_refresh.yml` runs green end to end (probe → Release audit → ledger → commit). The
only upload path that consumes quota requires `submit=true` explicitly.

**Score position is unchanged:** best verified Kaggle score `33.62520` (refs `59500120`,
`59501251`, `59502377`, `59526230`), leaderboard #1 `35.60678`, so the target is still
`1.05893×` GM = `−15.78 %` cost-product away, and `analysis/SCORE_LEDGER.md` keeps printing
`Target achieved (verified only): NO`.
