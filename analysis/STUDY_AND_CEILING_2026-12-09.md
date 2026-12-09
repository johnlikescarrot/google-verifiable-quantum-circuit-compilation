# Repository study, corrected ceiling arithmetic, and the binding blocker (2026-12-09)

Branch `arena/71dc79c9-google-verifiable-quantum-circ`. Everything below is either a
file fact in this repository, an arithmetic identity of the official cost model, or a
GitHub Actions observation whose log/report is committed alongside it.

**Headline, stated first and without hedging:** no archive in this repository, in the
public top-10 corpus, or synthesised by any tool in this repository verifies above
`33.62521`. The Kaggle-confirmed best remains **`33.62520`** (nine `COMPLETE`
submissions). The requested `> 35.60678` is **not achieved and not claimed**. As of
today the Kaggle credential is unauthenticated, so no download, verification or
submission is possible at all until it is rotated — see §7.

---

## 1. What this repository is

A three-benchmark circuit-compilation competition harvester built on GitHub Actions:

| Layer | Module | What it does |
| :-- | :-- | :-- |
| Kaggle I/O | `vqcc.kaggle_client` | competition bundle, top-N kernel outputs, pagination, 429 backoff |
| Harvest | `vqcc.harvest`, `vqcc.portfolio_search` | SHA-256 dedupe of every published artifact, cross-product portfolio space, per-component official verification |
| Optimisers | `vqcc.optimizers.{invsqrt,dqi,dfthcsos}_opt` | gauge sweeps, SLSQP weight refits, ANF loader compilation, `brot`/`J` re-quantisation, `H2_I` collapse |
| Verification | `vqcc.verifier_runner` | the official three verifiers, multi-salt, strict margins |
| Packaging | `vqcc.build_submission`, `vqcc.dfth_cost` | portfolio packing and the verifier-exact `dfthcsos` cost model |
| Submission | `vqcc.submission_guard`, `vqcc.arena_submit` | monotonic gate, 5/day quota, poll to terminal |
| Evidence | `vqcc.ledger`, `vqcc.verified_archives` | Kaggle score ↔ Release SHA-12 ↔ verification summary reconciliation |

`451` unit tests (`PYTHONPATH=src pytest -m "not integration" tests/`) pass on the
branch with the changes in this PR.

## 2. The metric, exactly

```
GM = ( REF_invsqrt/C_invsqrt · REF_dqi/C_dqi · REF_dfthcsos/C_dfthcsos )^(1/3)   higher is better
REF = { invsqrt: 2076774.233715282, dqi: 24439463583672.93, dfthcsos: 3355599588.3155365 }
```

Measured on the frontier portfolio (`analysis/PER_TASK_BREAKDOWN.md`, re-priced here):

| task | cost | ratio | shape |
| :-- | --: | --: | :-- |
| `invsqrt` | `60 127.786` | `34.539` | `Q=36`, 1433 Toffoli-like, 1670 Toffoli-equivalents |
| `dqi` | `305 026 837 208` | `80.122` | `R·Q²·T` with `R=1.19126` (zero-failure floor), `Q=900`, `T=316 116` |
| `dfthcsos` | `244 258 788` | `13.738` | `λ_eff·T·Q` with `λ_eff=46.8615`, `T=12 870`, `Q=405` |

`GM = 33.625024`. Reaching the target needs the **cost product** to fall `×1.18744`
(`−15.785 %`), i.e. any one of:

| single-task route | threshold |
| :-- | --: |
| `invsqrt` alone | `60 127.8 → ≤ 50 636.6` (`−15.785 %`) |
| `dqi` alone | `3.05027e11 → ≤ 2.56878e11` (`−15.785 %`) |
| `dfthcsos` alone | `2.44259e8 → ≤ 2.05703e8` (`−15.785 %`) |
| all three | `−5.57 %` each |

## 3. Why the public corpus cannot be recombined past 33.6252

`analysis/top10_manifest.json` plus three independent harvests (2026-12-07, 12-08,
12-09) agree: the ten highest-scoring public entries **dedupe to one portfolio**.

| task | unique artifacts | measured spread |
| :-- | --: | :-- |
| `invsqrt` | 2 | `60 127.786` vs `60 127.751` → `6e-7` |
| `dqi` | 3 | `5.131e11` vs `5.1309e11` → `1.8e-5` (byte-level re-draws of one decoder) |
| `dfthcsos` | 5 | two byte-identical copies + three re-packagings |

Two entries are materially worse (`21.38`, `33.29`). A portfolio builder can only
*select*, so `33.62521` is a hard ceiling for any repackaging of public artifacts —
this is measured, not assumed, and `vqcc.portfolio_search` re-measures it on every run.

## 4. Two defects in this repository's own reasoning (found and fixed here)

Both defects pushed the analysis toward "every lever is closed". Neither is a
scoring bug; both are *reasoning* bugs, and one of them silently disabled the largest
remaining measured lever.

### 4.1 `dfthcsos` cost model priced the wrong loader

`vqcc/dfth_cost.py` derived the loader width from the word size:

```python
j = math.ceil(n_angles / brot)      # legacy: J = ceil(75/brot)
```

`J` is not a function of `brot`. It is the number of angle columns per ANGLE circuit,
a **free design knob** that the official `costs_prepare.register_layout` recovers from
the submitted family. The shipped frontier is `J = 5`, `brot = 7`.

Feeding the real layout into the official price reproduces the verifier exactly:

```
T_total = 2·3224 + 6422 = 12870
Q_total = 83 (heuristic persistent) + 5·7 (word registers) + max(287, 128−10−35)
        = 83 + 35 + 287 = 405                      ← measured
legacy model: 83 + 77 + max(287, 128−10−77) = 447   ← +10.4 % error
```

`vqcc.dfth_cost` now threads `batch_size` explicitly, pins
`FRONTIER_MEASURED`/`frontier_layout_from_measurement()` as a **calibration identity**
(reproduces `12870 × 405` to the integer), and prices the `(brot, J)` plane with
`loader_sweep`. `vqcc.portfolio_search` recovers `J` from the submitted family.

### 4.2 The `brot` sweep deleted the circuits and never rebuilt them

`portfolio_search._brot_sweep` did:

```python
purge_angle_files(dest)            # remove the stale angle_k_*
angles = list_angle_files(dest)    # ... and immediately assert they exist
if not angles:
    print("::warning::brot{target}: re-quantised family produced no angle files")
    continue
```

The stale circuits prepare the *old* word table, so they genuinely cannot be reused —
but nothing wrote a replacement. Every candidate died on that line. Proof, from the
archived run log (`diag/run-logs:analysis/RUN_LOG_48036341183.txt`, run `48036341183`):

```
[dfthcsos brot] 27ee56ef7383 src_brot=76 model ranking: brot=3:1.6334e+08, brot=4:1.8279e+08, ...
##[warning]brot3: re-quantised family produced no angle files
##[warning]brot4: re-quantised family produced no angle files
...
ranked 24 portfolios; best GM on salt '' = 33.62503
```

Eight dfthcsos families × four targets = 32 attempts, **zero** verifications, while the
job stayed green and printed a confident model ranking. The sweep has been shipped as
"measured" in earlier analysis notes; it measured nothing.

`_synthesize_angle_family` now regenerates the family (the repository's bilinear-ANF
compiler first, the competition's reference builder second), rejects any circuit over
the 128-qubit cap, and re-prices the candidate from the synthesised family's own mean
Toffoli count.

### 4.3 What the corrected arithmetic says

With the calibrated model and the incumbent's `λ_eff`:

| `brot` | `J` | `T_total` | `Q_total` | `dfthcsos` cost | ratio | GM if only this changed |
| --: | --: | --: | --: | --: | --: | --: |
| 7 (shipped) | 5 | 12 870 | 405 | `2.4426e8` | 13.738 | 33.625 |
| 6 | 5 | 12 570 | 400 | `2.3562e8` | 14.242 | 34.031 |
| 5 | 5 | 12 270 | 395 | `2.2712e8` | 14.774 | 34.450 |
| 4 | 5 | 11 970 | 390 | `2.1876e8` | 15.339 | 34.884 |

`brot = 4` alone is `+3.7 %` GM, i.e. **`+8 %` of the 15.785 % cost-product gap**.

The honest caveat, which the earlier notes got right for the wrong reason: the
incumbent's `error_2 = 0.0199999999` sits `1e-10` under the `0.020` wall, so a coarser
word table probably breaks the two-body residual. **That is now a measurable question
rather than an assumption** — one official verification per target, and the synthesis
path is wired. It is the single highest-value unmeasured quantity in this repository.

## 5. Where the remaining `−15.785 %` can actually come from

Ranked by `|Δ log cost|` per unit of engineering, using the delegates the metric is
linear in:

| lever | mechanism | GM if only this | verdict |
| :-- | :-- | --: | :-- |
| `dqi` `Q: 900 → 840` | cost `∝ Q²`; 840 syndrome qubits are protected, `≈60` workspace qubits are the peak live set | **35.21** | arithmetic closes the gap alone; requires re-scheduling the decoder's live set (the 840 wire count is fixed by RS(4095,4025)) |
| `dfthcsos` `brot: 7 → 5` | Givens `2(N−1)(2brot−1)` + persistent `J·brot` | 34.45 | needs `error_2 < 0.020` at 5-bit words — **unmeasured**, now measurable |
| `dfthcsos` `λ_eff: 46.86 → 39.46` | `Λ: 282 → 200.9` at the `E_gap` floor | 35.61 | needs a better DF-THC factorisation; every `H2_I` route was measured *worse* (`analysis/W_JOINT_LEVER_2026-12-08.md`) |
| `invsqrt` `Q: 36 → 30` | cost `∝ Q` | 36.4 at `Q=31` | the shipped compact synthesiser is `22.7×` *more* expensive (`analysis/COMPACT_PROBE.md`) |
| `dqi` `T: 316 116 → 266 000` | cost `∝ T` | 35.2 | needs a cheaper GF(2¹²) inverse; the Chien/Forney loop dominates |

Combinations, all from the calibrated model:

```
dqi Q→840                      → 35.2077   (short by 0.40)
dfth brot 7→5                  → 34.4503   (short by 1.16)
dqi Q→840  +  dfth brot 7→5    → 36.0719   ← clears the target
dqi Q→864  +  dfth brot 7→6    → 34.9699   (short)
```

So the earlier "ceiling proof" documents (`analysis/RECORD_CEILING_PROOF_2026-12-08.md`,
`analysis/MECHANISM_AUDIT_2026-12-08.md` §5) are correct about the *refit* path — no
reweighting of the stored tables reaches the target — but they overstate the case as a
global ceiling: the **cost** path is open, and it is open in two independent places at
once. What is required is a circuit/scheduling project (`dqi`) plus one feasibility
measurement (`dfthcsos` `brot`), not a numerical refit.

## 6. What this PR changed

| Change | Why |
| :-- | :-- |
| `vqcc.dfth_cost`: `batch_size`/`J` threaded through `word_registers`, `total_costs`, `search_configs`; new `FRONTIER_MEASURED`, `frontier_layout_from_measurement()`, `loader_sweep()` | the model could not express the shipped layout, so every `brot` and `J` conclusion was biased |
| `vqcc.portfolio_search`: `_loader_layout()` reads `J` from the family; `_dfthcsos_official_cost(batch_size=…)`; `_synthesize_angle_family()` | the `brot` sweep never verified anything |
| `tests/`: calibration identity, `J`-vs-`brot` independence, sweep-regenerates regression, corrected legacy assertions | pins the two defects |
| `.github/workflows/kaggle_auth_probe.yml` | one-question credential diagnosis, commits its own evidence, never submits |
| `.github/workflows/ledger_evidence.yml` | commits live readiness (free quota slots, degraded flags, ledger) so the state is readable without Actions logs |
| `analysis/SUBMISSION_INVENTORY_2026-12-09.md` | every `submission.zip` in the repository with SHA-12, local GM and verification state, ranked |

## 7. The binding blocker: the Kaggle credential is dead

`analysis/KAGGLE_AUTH_PROBE_20260909T143819Z.md` (run `48325964924`, committed by the
workflow) records:

```json
{"submissions_list":  {"status": 401, "body_head": "{\"code\":401,\"message\":\"Unauthenticated\"}"},
 "kernels_list":      {"status": 401, "body_head": "{\"code\":401,\"message\":\"Unauthenticated\"}"}}
```

`KAGGLE_API_TOKEN` is present in the Actions secret store but rejected. Consequences,
each observed today rather than inferred:

1. `vqcc.probe_kaggle` degrades on every section, so `probe/kaggle_state.json` is
   carried forward from the last good probe — `today_count = 5` refers to
   **2026-12-08**, not today.
2. `download_top10` / `arena_solve` cannot download competition binaries, so no
   official verification can run (their logs show the essentials step failing).
3. `arena_submit` cannot upload, so no score can be produced or confirmed.

**Nothing else blocks a submission.** Rotating `KAGGLE_API_TOKEN`
(Settings → Secrets and variables → Actions) restores harvest → verify → submit →
ledger end to end; the pipeline is otherwise wired and unit-tested.

## 8. Truthful status

| claim | value | evidence class |
| :-- | :-- | :-- |
| Best Kaggle score for this account | `33.62520` | `COMPLETE`, refs `59500120/59501251/59502377/59525514/59525614/59526230/59526421/59526548` |
| Best verified local worst-salt GM | `33.62501925` | 4/4 salts PASS, Release `candidate-38c9c78a3a5d` |
| Highest-score `submission.zip` in the repository | `38c9c78a3a5d` / `dec6310e…` (151 417 397 B) | see `analysis/SUBMISSION_INVENTORY_2026-12-09.md` |
| Leaderboard #1 (public) | `35.60678` (Entangled Team) | carried-forward probe, 2026-12-08T18:46Z |
| Requested target `> 35.60678` | **NOT achieved** | no archive above `33.62521` exists in the corpus |
| Today's submissions | **0** (unauthenticated, and 0 free slots in the last truthful snapshot) | auth probe + carried-forward probe |

A record claim requires all three of: an official-verifier `PASS` on the exact archive
across salts, a `COMPLETE` Kaggle submission, and `public_score > 35.60678` returned by
Kaggle. None of the three exists today, and the third is unreachable until §7 is fixed.

---

## 9. Addendum: reconciling `analysis/STRUCTURAL_LEVERS_2026-12-09.md` §3.1

A parallel session's document (merged to `main` as `2953a15`) reaches a different
conclusion about the same quantity, and a reader will meet the contradiction, so it is
settled here with arithmetic rather than authority.

### Their claim

> **`J` is already minimal.** `word_registers(7) = (11, 2)`, i.e. `J = ⌈75/7⌉ = 11` with 2
> padding words. `angles_persistent = J·brot = 77`, so `brot` and `J` trade qubits 1:1 and
> the minimum of `J·brot` over feasible `(J, brot)` with `J·brot ≥ 75` is exactly 77.

and, separately:

> `Q_total` from the measured **405** to a predicted **447** … a 10.4 % `Q` overstatement

They attribute the 405-vs-447 gap to `angle_qubits` modelling. It is not.

### The arithmetic that decides it

`Q_total = outer_persistent + inner_persistent + J·brot + max(inner_temp, angles_temp)`
with the measured `outer+inner persistent = 40 + 43 = 83`, `inner_temp = 287`,
`angle_qubits = 128`, `selection = 10`. Solving `Q_total = 405`:

| `J·brot` | `angles_temp = 118 − J·brot` | `max(287, angles_temp)` | `Q_total` |
| --: | --: | --: | --: |
| 77 (their `J = 11`) | 41 | 287 | `83 + 77 + 287 = 447` |
| **35** (`J = 5`) | **83** | **287** | `83 + 35 + 287 = 405` ← the measurement |
| 21 (`J = 3`) | 97 | 287 | `83 + 21 + 287 = 391` |

`J·brot = 35` is the **unique** solution: while `J·brot ≤ 83` the `angles_temp` term is
hidden under `inner_temp = 287`, so `Q_total = 370 + J·brot` moves 1:1 with the word
registers. `405` therefore says the shipped archive carries **35** word qubits, i.e.
`J = 5` words of `brot = 7` bits — not 77.

### Consequences

1. The `447` figure was never an `angle_qubits` artefact; it was the `ceil(75/brot)`
   derivation of `J` placing 77 word qubits in a submission that has 35. §4.1 of this
   document fixes that (`batch_size`, `FRONTIER_MEASURED`, calibration test).
2. **The `J` lever is open, and it is the only one with zero accuracy risk.** Reducing
   the loader width does not touch `angle_words`, `U`, `W`, `H2_I`, `Λ` or `E_gap` — the
   verifier recovers the *same* words either way (their §3.2 point is exactly right about
   why). `J: 5 → 3` is `−3.46 %` on `dfthcsos` cost (`Q_total 405 → 391`) *if* the
   re-synthesised family keeps its mean per-shot Toffoli count; the repository already
   ships the machinery to build and price those families (`ANF_J_SWEEP`,
   `_sweep_reference_family`, and now `_synthesize_angle_family`).
3. Their lever-1 ceiling argument ("the loader is the whole record") is therefore even
   stronger than they stated: the loader has *two* independent knobs (`brot`, which
   carries accuracy risk, and `J`, which does not), and the repository's sweep had been
   silently failing on both.
