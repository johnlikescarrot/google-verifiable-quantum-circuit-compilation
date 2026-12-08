# Full repository study + record attempt (2026-12-08, branch `arena/a252a518`)

Scope: a complete read of the repository at `97ebd294` (base of this branch), the competition
state recorded in it (probe snapshot, submission history, Releases, Actions runs), and a
precise, falsifiable statement of what this session did, measured, and could not do.
Everything below is derived from files in the checkout or from data those files record.

---

## 1. What the repository is

A pipeline (not a solver) for the Kaggle competition
`google-verifiable-quantum-circuit-compilation` (`competitionId=161954`), authenticated with
the `KGAT_…` bearer token exposed to Actions as the `KAGGLE_API_TOKEN` secret.

```
.github/workflows/   14 workflows (download/harvest, build+verify, submit+sync, probe, CI,
                     chemistry challenger, deep frontier, arena submit pipeline, diag)
src/vqcc/            20 modules + optimizers/ (invsqrt, dqi, dfthcsos)
analysis/            ~20 timestamped reports, top-10 manifest, probe-derived gap arithmetic
conversations/       47 transcripts of prior agent sessions (12 MB: this repo's memory)
tests/               22 files, 210 unit tests + integration markers
state/               best_submission.json (truthful score history)
probe/               kaggle_state.json (leaderboard, own submissions, code frontier)
harvest/             small JSON harvest summaries (binaries never committed)
```

| Module | Role |
| :-- | :-- |
| `kaggle_client.py` | Kaggle Bearer-API client: competition files, top-N code entries (notebook + output blobs), `nextPageToken` pagination, SHA-256 dedup, disk budget, safe unzip |
| `verifier_runner.py` | Adapter around the official `kickmix` verifiers; multi-salt runs, GM computation, summary writer |
| `build_submission.py` | Candidate discovery/dedup, optimizer orchestration, portfolio selection, `submission.zip` packaging |
| `submission_guard.py` | Monotonic worst-salt gate, daily-quota accounting, submit + poll to terminal |
| `arena_submit.py` | Unconditional (quota-aware) upload path — the "always submit" requirement |
| `select_submission.py` | Ranks built candidate vs every Release asset by verified worst-salt GM, fail-closed |
| `score_model.py` | Closed-form re-implementation of the three official cost functions (rel. err ≤ 1e-9) + target-inversion planner |
| `dfth_cost.py`, `dfth_lambda.py` | Verifier-exact `dfthcsos` `T_total`/`Q_total` model and `λ_eff` algebra in archive variables |
| `optimizers/*` | Rotation/gate re-tuning, qubit compaction, gauge/weight refits, compact re-factorization, ANF loader synthesis |
| `repo_sync.py` | Secret-safe (<95 MB) commit/push, Release publish, `--pull-local` |

## 2. Competition mechanics (verified against the repo's own reproduction)

```
GM = ( REF_invsqrt/C_invsqrt · REF_dqi/C_dqi · REF_dfthcsos/C_dfthcsos )^(1/3)

C_invsqrt  = Q · ( T_ccx + (T_t + n_rot·(0.56·log2(1/ε)+5.3))/4 )
C_dqi      = R(ε₊) · Q² · T        R(ε)=ln2 / −ln(½+2√ε),  ε₊ = CP upper bound, δ=2⁻¹²⁸
C_dfthcsos = λ_eff · T_total · Q_total,   λ_eff = √(E_gap(2Λ−E_gap))
```

`score_model.reproduce_baseline()` reproduces the official verifier numbers of the shipped
archive to ≤1e-9 relative error, so the arithmetic below is grader-exact.

Hard gates (any violation ⇒ task cost rejected ⇒ whole submission scores 0): `invsqrt`
22-wire `x` register, scratch back to |0⟩, per-input phase within `2⁻²⁴/√x`; `dqi` syndrome
`S` restored, no `Z_POW`, `ε₊ < 1/16`; `dfthcsos` `error_1, error_2 < 0.020`, `Λ > 49.0`,
`E_gap > 3.914898`, `max_k Q ≤ 128`. Verification is fuzz simulation seeded by
`sha256(submission bytes) + secret salt`, so bytes matter and the private board re-draws.

Measured state of the shipped frontier archive (Actions run `47801417125`, worst of 4 salts):

| task | cost | ratio (ref/cost) | structure |
| :-- | --: | --: | :-- |
| invsqrt | 60,127.786 | 34.5393 | Q=36, 1433.25 CCX, 33 rotations, min margin 58,803,290·2⁻⁶⁴ |
| dqi | 3.0503e11 | 80.1223 | Q=900 (840 syndrome + 60 ancilla), T=316,115.87, 0 failed shots |
| dfthcsos | 2.44259e8 | 13.7379 | Q_total=405, T_total=12,870, λ_eff=46.8615 |

`GM = 33.62502` locally; the account's best Kaggle public score is `33.62520`. The record
named in this session's brief is **`35.60678`** (the repo's earlier target `35.49916` is the
leaderboard #1 score recorded in `probe/kaggle_state.json`).

| target | GM multiplier | product-of-costs multiplier | equal split per task | single task |
| --: | --: | --: | --: | --: |
| 35.49916 | ×1.05571 | ×1.17660 | −5.27% each | −15.01% |
| 35.60678 | ×1.05894 | ×1.18744 | −5.57% each | −15.78% |

## 3. Top-10 code entries — content, and why recombination cannot help

`analysis/top10_manifest.json` downloads the 10 highest-scoring entries with their outputs
(3.47 GB); `analysis/ANALYSIS_REPORT.md` analyses them. Deduplicating the binary artefacts
across all ten entries yields:

* **1** unique `invsqrt` (`19ac00a3…`),
* **1** unique `dqi` (`0af13d33…`),
* **3** `dfthcsos` families (`738527f3…`, `556125f9…`, `bebd5348…`), only the first on the
  33.62 frontier; the others belong to the 21.38 and 33.29 entries.

Ten top entries therefore resolve to one portfolio. A builder can only *select* among
artefacts; with one candidate per task, selection is a no-op and the public frontier
(`33.62521`) is a hard ceiling of the corpus — `1.056×` short of the record in GM, `1.187×`
short in cost product.

## 4. Why every local lever is already saturated (evidence in-repo)

| Lever | Findings recorded in the repository |
| :-- | :-- |
| invsqrt rotation re-tuning (LP minimax) | margin is the equioscillation optimum; retune gain `4.06e-6` TEQ |
| invsqrt greedy rotation dropping | every drop collapses `min_margin` and raises cost |
| invsqrt qubit compaction | already `compact_ancilla_qubits_reset_aware`; 36→35 is −2.8%, needs ≤1-ancilla synthesis |
| dqi repetition R | 0 failed shots across salts ⇒ `R` already at the Clopper-Pearson floor `1.19126` |
| dqi ancilla compaction | live-interval colouring exact; peak live ancillas = 60 of 900 |
| dqi gate cancellation | adjacent + windowed self-inverse cancellation at fixpoint; no cost change |
| dfthcsos weight refits (gauge, SLSQP, OWL-QN) | `error_1/2` pinned at `0.0199995` vs the `0.020` wall; gauge rejected (`gram_drift=0`) |
| dfthcsos compact refits `(9,105,45)`, `(8,118,45)`, `(9,104,42)`, `(8,118,40)` | infeasible: `error_1 ≈ 0.094`, `error_2 ≈ 0.19–0.20` — 5–10× over the gate |

Closing the remaining `18.7%` cost product requires a **new circuit family** for at least two
benchmarks. That is a research result that needs the `kickmix` ABI, the verifier sources, the
`FeMoCo76o113e` integral file and hours of multi-salt simulation per candidate — none of
which exist in this checkout; the workflows download them at run time.

## 5. What this session does on GitHub Actions

1. **Probe** (`probe_kaggle.yml`) — read-only leaderboard / own-submission / code-frontier
   snapshot committed to `probe/kaggle_state.json` on this branch: current record, remaining
   daily quota, this account's best score.
2. **Study + fix** (this PR) — `src/vqcc/circuit_anatomy.py` no longer crashes when a `.kmb`
   is parsed through the kickmix-fallback path (the committed `analysis/CIRCUIT_ANATOMY.md`
   is currently a `KeyError: 'num_bits'` traceback); the anatomy report renders for both
   header shapes.
3. **Top-10 download & analysis** (`download_top10.yml`, `deep_frontier.yml`) — refresh the
   manifest, notebooks, logs and unpacked archives; regenerate `ANALYSIS_REPORT.md` and
   `CIRCUIT_ANATOMY.md`.
4. **Build + multi-salt verify + always-submit** (`arena_submit_pipeline.yml`,
   `build_mode=optimize`) — rebuild the portfolio from freshly harvested artefacts, run the
   optimizers, verify across salts `""`, `private-1..3`, select the highest verified archive
   among build and Releases (`select_submission.py`), upload it unconditionally with
   `vqcc.arena_submit`, and poll to a terminal status so the recorded number is real.
5. **PR queue** — each work unit lands as a PR on this branch; PRs are merged in descending
   order of the verified score of the `submission.zip` they carry.

## 6. Honest expectation

§2 and §4 say the same thing: **the highest score this pipeline can produce and defend is the
public frontier, `≈33.625`.** `35.60678` needs a structurally cheaper `dqi` (`Q²`), `invsqrt`
(Q / Toffoli) or `dfthcsos` (`Λ`↔`E_gap`) family that does not exist in the public corpus.
This session therefore re-measures the frontier with the official verifiers, keeps the best
verified archive, **always uploads** it, and records the real Kaggle score so the repository's
history stays truthful. A `> 35.60678` claim requires (a) an official-verifier PASS on an
exact archive across salts, (b) a completed Kaggle submission, and (c) the leaderboard number.

## 7. Reproduction

```bash
# unit suite (mock-based, no competition binaries needed)
PYTHONPATH=src python -m pytest -q -m "not integration" tests/   # 210 passed, 1 skipped

# grader-exact arithmetic and lever budgets
PYTHONPATH=src python -m vqcc.score_model --target 35.60678 --markdown

# state probe (needs the Actions secret)
KAGGLE_API_TOKEN=… PYTHONPATH=src python -m vqcc.probe_kaggle --out probe/kaggle_state.json
```
