# Session status — 2026-12-08 (branch `arena/80777b57-google-verifiable-quantum-circ`)

This note records only what was **measured** in this session. Nothing here is a
score claim.

## 1. Where the score actually is

Measured by `vqcc.evidence` from the repository's own published
`verification_summary.json` files (`analysis/EVIDENCE_LEDGER.md`):

| task | measured cost | ratio (ref/cost) | Q | Toffoli | draw spread (min..max) |
| :--- | ---: | ---: | ---: | ---: | :--- |
| `invsqrt` | `60127.7` | `34.539371` | `36` | `1433.25` | `60127.7 .. 60127.8` |
| `dqi` | `3.05027e+11` | `80.122339` | `900` | `316115.87` | identical across all salts |
| `dfthcsos` | `2.44259e+08` | `13.737887` | `405` | `12870` | `2.44e8 .. 3.31e9` (see §3) |

- Measured local GM: **`33.62502832`**.
- Leaderboard record (read-only probe, 2026-12-08 04:51 UTC): **`35.60678`**
  (`Entangled Team`); our account's best completed submission is **`33.6252`**.
- Gap: the **product of the three cost ratios must grow `x1.18744`**
  (`-15.78%` on one task, `-5.55%` on each of the three).

## 2. What was fixed in this session

| Change | Why it matters |
| :--- | :--- |
| `vqcc.evidence` + Evidence Ledger workflow | Replaces drifting prose numbers with per-file/per-field provenance; `null` when unmeasured. First run already caught a 13.5x `dfthcsos` regression (§3). |
| `arena_submit`: duplicate-archive guard | On 2026-12-08 **5/5 daily slots were spent, three of them on the same `33.625` archive** (refs `59526230`, `59526421`, `59526548`). A repeat upload cannot move the score; it is now `skipped_duplicate` unless `--allow-duplicate`. |
| Lambda campaign plumbing | The first two search runs did no science: a *partial* cache hit left `verifiers/dfthcsos` missing, then `ModuleNotFoundError: kickmix`. Both are now detected precisely (`require_kickmix`, essentials checklist, `verifier-bundle` Release). |
| `build_and_optimize` dead `workflow_run` trigger | The job-level `if` could never be satisfied by a `workflow_run` event, producing ~40 `skipped` runs/day. |
| `circuit_anatomy` renderer | `analysis/CIRCUIT_ANATOMY.md` was a `KeyError: 'num_bits'` traceback, so the measured `dqi` width was never published. |

## 3. The one published regression

One candidate Release ships a `dfthcsos` cost of `3.30661e+9` instead of
`2.44259e+8` — the untrimmed `(65,60,60)` baseline family rather than the
`(9,127,45)`/`brot=7` frontier. It must never be selected for submission; the
ledger now reports it, and `vqcc.select_submission` ranks by verified local GM.

## 4. Why the record is still not reached

No archive above `33.625` exists in this repository. The three single-lever
routes are exhausted or impossible on their own:

- `invsqrt Q 36 -> 30.3`: impossible (`x` register alone is 22 qubits + clean scratch).
- `dqi Q 900 -> 825.9`: impossible (840 syndrome qubits must live).
- `dqi T -15.8%` / `dfthcsos T*Q -15.8%`: needs new circuits, not a repack.

The only identified lever that is arithmetically sufficient **without** a circuit
change is the `dfthcsos` one-norm:

```
Lambda = lambda_h1 + lambda_h2 = 211.46 + 70.97 = 282.425   (x5.76 the 49.0 floor)
lambda_eff = sqrt(E_gap * (2*Lambda - E_gap)) = 46.8615     (E_gap pinned at 3.914898)
```

Verified independently in this session:

| `Lambda` | `lambda_eff` | `dfthcsos` cost | GM |
| ---: | ---: | ---: | ---: |
| `282.425` (now) | `46.8615` | `2.4426e8` | `33.62502` |
| `211.460` (collapse `lambda_h2 -> 0`) | `40.5014` | `2.1108e8` | `35.30028` |
| `200.870` (collapse + 5% `lambda_h1`) | `39.4645` | `2.0053e8` | `35.60678` |

So **collapsing `lambda_h2` alone is worth `+1.675 GM`, and a further `5.01%`
cut of `lambda_h1` is the whole record.** Whether `error_1 < 0.020` survives the
`W` refit is the open question, and it can only be answered against the reference
FCIDUMP.

## 5. What is blocking that campaign (environmental, not scientific)

1. **Kaggle daily quota is exhausted** for 2026-12-08 (`5/5`), so no upload can be
   made in this session regardless of archive quality. The next UTC day resets it.
2. **The competition bundle cannot be fetched reliably from Actions right now.**
   Three attempts ended in: partial cache hit (`verifiers/` absent), then
   `ModuleNotFoundError: kickmix`, then an essentials fetch that could not
   complete. `vqcc.lambda_refit` / `vqcc.frontier_search` need `kickmix.so`, the
   `dfthcsos` sources, the fixed shifts and the 128 MB FCIDUMP; the code side is
   now published to the `verifier-bundle` Release by `build_and_optimize.yml`,
   leaving only the two Kaggle-only binaries.
3. `build_and_optimize.yml` dispatches on this repository are being cancelled by
   queue contention (multiple concurrent sessions share the workflow), which is
   why the bundle publication has not yet run.

## 6. Next actions, in order

1. When `verifier-bundle` exists, dispatch `lambda_frontier_search.yml` with
   `run_refit=true`. Read `artifacts/lambda_refit.json`:
   `collapse_only` gives the feasible `Lambda` floor for this table; if it is
   `<= 211.46`, the archive is worth `35.30028` before any `lambda_h1` work.
2. If `first_passing_t` (shrink path) reaches `Lambda <= 200.87` with
   `error_1 < 0.020`, stage that `submission.npz` (only `W`/`H2_I` change; every
   `angle_k_*.kmb`, `T_total=12870`, `Q_total=405` stay identical), run the
   official multi-salt verifier, and only then submit — one slot, one new SHA.
3. Never upload an archive whose SHA prefix already appears in the submission
   history (now enforced), and never upload a candidate whose measured
   `dfthcsos` cost is the `3.31e9` baseline family.
