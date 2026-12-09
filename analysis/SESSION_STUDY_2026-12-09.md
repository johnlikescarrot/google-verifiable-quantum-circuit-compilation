# Session study — 2026-12-09 (`arena/a472c2d0`)

An end-to-end reading of this repository, the competition it automates, the ten
highest-scoring public code entries, and a precise statement of what stands
between the current archive (`33.62520`) and the requested record
(`> 35.60678`). Everything below is either read out of this checkout, measured
by a workflow in this repository, or derived from the official cost formulas
that `src/vqcc/score_model.py` re-implements to `1e-9`.

---

## 1. What the repository is

A *pipeline*, not a solver. It exists to run the same four steps repeatedly and
truthfully: harvest public artifacts → build/optimise a portfolio → verify it
against the official verifiers under several salts → submit and record the real
Kaggle score.

| Layer | Contents | Role |
| :--- | :--- | :--- |
| `.github/workflows/` | 33 workflows (32 before this session's `kaggle_auth_diag`) | harvest, build, verify, submit, probe, ledger, CI |
| `src/vqcc/` | 40 modules + 4 `optimizers/` | Kaggle client, verifier adapter, cost model, builders, guards |
| `analysis/` | 56 reports (+ this one) | the repository's measured memory (what was tried, what failed) |
| `conversations/` | 47 transcripts | prior agent sessions (12 MB) |
| `tests/` | 41 files, 454 unit tests | mock-based; graded in CI on Python 3.13 and 3.14 |
| `state/`, `probe/`, `harvest/` | small JSON | truthful score history, Kaggle snapshot, harvest summary |

Two properties of the codebase are worth calling out because they are unusual
and they are what makes the outputs trustworthy:

1. **The cost model is grader-exact.** `vqcc.score_model` re-implements
   `C_invsqrt`, `C_dqi` and `C_dfthcsos` in closed form and reproduces the
   official verifier's numbers for the shipped archive to `1e-9` relative
   error. Every "what would it take" statement in this repository is
   arithmetic on that model, not a guess.
2. **Scores are classified by provenance.** `vqcc.ledger` tags every claim
   `verified` / `unverified` / `local_only`. A Kaggle `publicScore` on a
   `COMPLETE` submission is the only thing called a score; the multi-salt
   verifier's GM is called an estimate.

## 2. The competition, precisely

Three independent tasks, one submission, geometric mean of reference-to-cost
ratios:

```
GM = ( REF_invsqrt/C1 · REF_dqi/C2 · REF_dfthcsos/C3 )^(1/3)      higher = better

C_invsqrt  = Q · ( T_ccx + (T_t + n_rot·(0.56·log2(1/ε) + 5.3))/4 )
             ε = π · min_margin_units / 2^64 / n_rot
C_dqi      = R(ε₊) · Q² · T          R(ε) = ln2 / −ln(½ + 2√ε),  ε₊ = CP(δ=2⁻¹²⁸)
C_dfthcsos = λ_eff · T_total · Q_total,   λ_eff = √(E_gap·(2Λ − E_gap))

REF = { invsqrt: 2 076 774.2337, dqi: 24 439 463 583 672.93, dfthcsos: 3 355 599 588.3155 }
```

Acceptance walls (any violation rejects the task ⇒ the submission scores 0):

| Task | Structure | Gates |
| :--- | :--- | :--- |
| `invsqrt` | 22-qubit `x`, scratch returned to \|0⟩ | phase within `2⁻²⁴/√x` on all 3 133 452 inputs |
| `dqi` | 840 syndrome + 60 ancilla = 900 qubits | `S0..S69` restored, `E0..E4094` phase `(−1)^popcount`, `ε₊ < 1/16`, 102 400 shots |
| `dfthcsos` | ≤128 qubits per ANGLE circuit | `error_1, error_2 < 0.020`, `Λ > 49.0`, `E_gap > 3.914898` |

Verification is **fuzz simulation seeded by `sha256(submission bytes) + secret
salt`**: every shot re-draws all `HMR`/`R` outcomes. So a private-salt failure
zeroes a submission, which is exactly why the public frontier converges on one
archive whose margins are tight but salted-safe, and why everyone forks it.

## 3. Measured state of this account

| Quantity | Value | Provenance |
| :--- | ---: | :--- |
| Best Kaggle `publicScore` | **`33.62520`** | `COMPLETE`, refs `59500120`…`19526548` |
| Best local worst-salt GM | `33.62501924877879` | multi-salt verifier (4 salts) |
| Archive SHA-256 | `38c9c78a3a5d…` / `dec6310efcbc…` | both re-hashed to the same score |
| Best better-local candidate | `33.62514367311312` | Release `solve-f0585759e2f1` (unverified by Kaggle) |

Per-task, from run `47801417125` (worst of four salts):

| task | cost | ratio | structure |
| :--- | ---: | ---: | :--- |
| `invsqrt` | 60 127.79 | 34.54 | Q=36, 1 433 Toffoli, 33 rotations |
| `dqi` | 3.0503e11 | 80.12 | Q=900, T=316 116, 0 failed shots |
| `dfthcsos` | 2.44259e8 | **13.74** | Q_total=405, T_total=12 870, λ_eff=46.86 |

`(34.54 · 80.12 · 13.74)^(1/3) = 33.625`. The `dfthcsos` ratio is the outlier and
therefore the only meaningful lever.

## 4. The ten highest-scoring public entries

The manifest was refreshed on 2026-12-08 (`analysis/top10_manifest.json`,
`sortBy=scoreDescending`, `excludeNonAccessedDatasources=true`,
3 210 956 152 bytes across notebooks + outputs + logs). Deduplicating the binary
artifacts across all ten entries yields:

* **1** unique `invsqrt.kmb` (`19ac00a3…`),
* **1** unique `dqi.kmb` (`0af13d33…`),
* **3** `dfthcsos` families, only one of which belongs to the 33.62 frontier.

The ten entries are not ten solutions; they are ten re-publications, audits and
credit chains around one portfolio. Claimed scores top out at `33.62524`
(`areebbb`, `ozertuu`, `mizeroluckygall`, `goodpjw2008`), i.e. `4e-5` above this
account's measured `33.62520` — within leaderboard-rounding noise, not a lever.

Consequence: a builder can only **select** among artifacts, and with one
candidate per task selection is a no-op. The public corpus is a hard ceiling of
≈`33.6252`.

## 5. What `> 35.60678` actually requires

| target | GM multiplier | product-of-costs multiplier | equal split | single task |
| ---: | ---: | ---: | ---: | ---: |
| 35.60678 | ×1.05894 | ×1.18745 | −5.57 % each | **−15.79 %** |

Only one lever in the entire repository's gap analysis is sufficient on its own
(`analysis/LAMBDA_FRONTIER_LATEST.md`), because `Λ` is the only gate with slack:

| lever | required value | verdict |
| :--- | ---: | :--- |
| `dfthcsos` `Λ` | 282.42 → **200.87** (λ_eff 46.86 → 39.46) | numerical refit of `W`; no circuit change |
| `dfthcsos` `T·Q` | 5 212 350 → 4 389 583 | needs a cheaper ANGLE loader (−16 %) |
| `dqi` qubits | 900 → 826 | impossible: 840 syndrome qubits are structural |
| `dqi` Toffolis | 316 116 → 266 217 | needs a new decoder circuit |
| `invsqrt` qubits | 36 → 30.3 | impossible: `x` alone is 22 |
| `invsqrt` Toffoli-eq | 1 670 → 1 407 | rotations are only 14 % of the budget |

`λ_eff` at the `Λ = 49` floor would be `19.19`, i.e. a GM of **45.28**. The
record needs only a third of that move, which is why "Λ → 200.87" is the whole
campaign.

## 6. Why that refit has not been achieved publicly — and why it is not a code bug

`analysis/RECORD_CEILING_PROOF_2026-12-08.md` closes the direction with three
independent measurements:

1. **The two obvious `H2_I` endpoints fail, oppositely.** `H2_I = α·s` at the
   best feasible `α = −0.44` *raises* `Λ` to 284.54 and λ_eff to 67.63; `H2_I = 0`
   destroys `E_gap`, which sits `8e-8` above its floor.
2. **Every weight perturbation is ~10⁷× above the headroom.** A single sign flip
   moves `error_2` by 43 % (median of 200 trials) against a remaining relative
   headroom of `5e-9`.
3. **A re-solve is closed by the loader constraint.** `error_2` is homogeneous of
   degree 2 in per-column mass and `Λ` is quadratic in the same mass; on an exact
   toy problem the decorrelated dictionary needs `‖w‖₁ = 81.95` while the
   correlated (small-mass cancellation) family needs `306.85`, i.e. `14×` worse
   in the term carrying 95 % of `Λ`. Holding `Λ < 187` requires interleaving
   weight words, which lengthens the loader, and `T_total` is upward-closed in
   word-table length (round-5 refits `(9,105,45)` and `(8,118,45)` both came back
   infeasible at `error_1 ≈ 0.09`).

So `33.625` is a property of the shipped frontier portfolio: three acceptance
walls (`error_1`, `error_2`, `E_gap`) and one resource wall (`T·Q`) are touched
simultaneously, and the only variable that could relieve them is pinned by the
same weights that produce the errors. Beating it needs a **new circuit family**
(new DQI decoder, new ANGLE loader, or a new DF-THC factorisation) — a research
result requiring `kickmix.so`, the verifier sources and `FeMoCo76o113e.fcidump`
at run time, not a tuning change.

Note that the leaderboard leaders at `35.60` sit exactly where "Λ → 200" predicts
(λ_eff 46.86 → 39.4 is a ×1.19 cost-product gain = ×1.059 GM = `35.61`), so the
gap is one specific refit or one specific loader improvement, not a mystery.

## 7. What this session found that is new: the Kaggle credential is revoked

Every harvest, build, verify and submit today failed at the first Kaggle call.
`analysis/KAGGLE_AUTH_DIAG.md` (run [48324342931](https://github.com/johnlikescarrot/google-verifiable-quantum-circuit-compilation/actions/runs/48324342931))
settles the cause with both transports side by side:

| transport | result |
| :--- | :--- |
| direct Bearer REST `competitions/data/list` | **HTTP 401** |
| direct Bearer REST `kernels/list` | **HTTP 401** |
| direct Bearer REST `competitions/list` | **HTTP 401** |
| official `kaggle` SDK `authenticate()` | `SystemExit(1)` (token not confirmed) |

Both transports rejecting the same token means the repository secret
`KAGGLE_API_TOKEN` is **expired or revoked** — not a code defect, not a rate
limit, and consistent with `probe/kaggle_state.json` degrading to
`carried_forward_from: 2026-12-08T18:46:14Z` (its last honest fetch).

Two secondary findings, both now fixed or documented:

* the SDK reports this as `exit(1)`, a `BaseException` that every
  `except Exception` in the pipeline misses, so the log shows an interactive
  "kaggle auth login" banner instead of "your token is stale";
* the SDK's token *introspection* gate is a third point of failure under
  concurrency — `src/vqcc/kaggle_client.authenticate()` now retries it with
  backoff and, when only introspection is broken, rebuilds the SDK client from a
  token the REST API has just accepted (HTTP 200), raising an explicit
  "rotate your token" error on 401/403 and an explicit "network outage" error
  otherwise. 4 new unit tests; 454 unit tests pass.

## 8. Execution log for this branch

| # | action | result |
| :--- | :--- | :--- |
| 1 | repository study (this document) | committed |
| 2 | `download_top10.yml` (10 entries, aux sources) on this branch | **failed**: Kaggle 401 at the first data call; trace committed to `analysis/DOWNLOAD_DIAG.txt` |
| 3 | `arena_solve.yml` (harvest 25 kernels → verify → select) | **failed**: same 401 at `download_competition_essentials` |
| 4 | `kaggle_auth_diag.yml` (new) | **ran**: verdict `both_transports_failed_token_or_network_problem`; see §7 |
| 5 | auth resilience + tests | 454 passed locally |
| 6 | submission | **blocked**: no Kaggle upload is possible until the secret is rotated |

## 9. Exact resume path (one action, then one dispatch)

1. Rotate the token at <https://www.kaggle.com/settings/api> and store it as the
   repository secret `KAGGLE_API_TOKEN`
   (*Settings → Secrets and variables → Actions → KAGGLE_API_TOKEN → Update*).
   The agent's installation token cannot write repository secrets (HTTP 403 on
   `actions/secrets/public-key`), so this one step cannot be automated.
2. Dispatch **`apex_submit.yml`** on this branch with
   `mode=reuse download_top10=true` — it probes, harvests the ten entries,
   builds/verifies the portfolio over four salts, selects the highest verified
   archive, **always uploads it**, and polls to a terminal score.
3. Or, for a full research pass rather than the known frontier, dispatch
   **`arena_solve.yml`** with `kernels=25 max_portfolios=60 submit=true`.

The honest expectation for that run is `≈33.6252`, i.e. the public ceiling.
`> 35.60678` requires the research result described in §6; the pipeline is
ready to verify and submit it the moment such an archive exists.

## 10. Reproduction

```bash
# cost-model arithmetic and the target inversion
PYTHONPATH=src python -m vqcc.score_model --target 35.60678 --markdown

# which Kaggle transport is broken, without spending a submission slot
python -m vqcc.auth_diag --out analysis/KAGGLE_AUTH_DIAG.json

# unit suite (mock-based, no competition binaries)
PYTHONPATH=src pytest -q -m "not integration" tests/     # 454 passed
```

---

## Postscript — reconciled with `main` after the parallel sessions merged

`main` moved a long way while this branch was open (PRs #138 and others, from the
other Arena sessions working the same competition). Three of their findings matter
here and are consistent with §7:

1. **The upload path fails identically.** `analysis/SUBMIT_FAILURE.md` records
   `arena_submit exit=1` with the same interactive banner — the same 401 that
   `analysis/KAGGLE_AUTH_DIAG.md` isolates to the credential, not to the code.
2. **A cache bug was masking the credential bug.**
   `analysis/CACHE_POISONING_2026-12-09.md` documents `competition-binaries-v1`
   being saved with `if: always()` under a static key plus a two-file
   completeness gate, so truncated trees were restored and verification died
   later with `FileNotFoundError`/`ModuleNotFoundError`. Fixed on `main`; it is
   why several 2026-12-09 verification runs failed "for no reason".
3. **`analysis/SUBMISSION_REGISTRY.md` ranks every archive.** Nothing in it
   exceeds `33.62520`. The highest archive *by local GM* that has never been
   submitted is **`apex-f0585759e2f1` (`f0585759e2f1`, 33.62514367, 2 salts)** —
   `1.24e-4` above the submitted `38c9c78a3a5d`/`dec6310efcbc`
   (`33.62501925`, 4 salts). That is the first archive to upload once the token
   is valid, and it should be re-verified over four salts first; on the
   leaderboard it is expected to land on the same 4-decimal value.

So the ordering for the resume path in §9 becomes: rotate the secret → dispatch a
four-salt verification of `apex-f0585759e2f1` → upload it only if it passes every
salt → then spend the remaining slots on any genuinely new archive, never on
re-uploading a known `33.62520`.
