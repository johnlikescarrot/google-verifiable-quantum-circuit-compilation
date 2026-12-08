# Session checkpoint — 2026-12-08 (branch `arena/583d9b73-google-verifiable-quantum-circ`)

Read this first when resuming. It says exactly where the work stands, what is
proven, what is still unmeasured, and what the next action is.

## 1. The finding this session adds

The repository's previous gap analyses concluded that **every** `dfthcsos`
acceptance gate is saturated, so the record needs two newly synthesised circuit
families. Three of the four gates are indeed walls. The fourth is not:

| Gate | Frontier value | Wall | Slack |
| :--- | ---: | ---: | --- |
| `error_1` | `0.0199999999` | `0.020` | `1e-10` |
| `error_2` | `0.0199999999` | `0.020` | `1e-10` |
| `E_gap` | `3.91489808` | `3.914898` | `8e-8` |
| **`Lambda`** | **`282.42`** | **`49.0`** | **`x5.76` the floor** |

Prior documents state "`Lambda` at its floor". The archive scores **282.42**.

Consequences, all closed-form (`vqcc.lambda_frontier`):

| Quantity | Value |
| :--- | ---: |
| frontier GM | `33.62502` |
| required cost-product shrink for `35.60678` | `x1.1874` (`-15.78 %`) |
| `Lambda` that delivers it alone | **`200.87`** |
| `lambda_h1` (eigenvalue one-norm, movable only by `W`) | `211.46` (74.9 %) |
| `lambda_h2` (closed form, floor zero) | `70.97` (25.1 %) |
| GM if `lambda_h2 -> 0` | **`35.30031`** |
| `lambda_h1` cut then still missing | **`5.01 %`** |

So the campaign is: zero `lambda_h2` (free in `error_2`, exact in `E_gap`), then
take `-5.01 %` off `lambda_h1` with a `W` refit. That is a *different and much
smaller* problem than "-15.78 % on a task, needs two new circuits".

## 2. What is proven, offline, without the bundle

* `Lambda = lambda_h1 + lambda_h2` and the `282.42 / 211.46 / 70.97` split.
* The `Lambda <-> lambda_eff <-> GM` arithmetic, including the `200.87`
  bisection (`tests/test_lambda_frontier.py`).
* `error_2` is invariant under any `H2_I`, and `E_gap` moves only through
  `sum_x W_x^2 = ||H2_I||^2 - 2<H2_I,s> + ||s||^2`
  (`tests/test_lambda_refit.py`).
* `write_candidate` rewrites **only** `W` and `H2_I`; `U`, `angle_words`,
  `tree_edges`, `Hsym_lower` and every `angle_k_*` circuit round-trip
  byte-identically, so `T_total = 12870` and `Q_total = 405` are re-derived
  unchanged.
* 257 tests pass (`PYTHONPATH=src pytest -q -m "not integration" tests/`).

## 3. What is **not** measured yet

`error_1` under a `W` shrink needs the reference integrals (`oei`/`tei`/`S`) and
the verifier's `energy_upper`, i.e. the competition bundle's 45 MB FCIDUMP. That
is what `lambda_frontier_search.yml` measures. It has been launched six times
and failed four times on bundle plumbing, each time for a reason now fixed and
unit-tested:

| Run | Failure | Fix |
| :--- | :--- | :--- |
| `47983315909` | `No module named dfthcsos.scoreinfra` — loader invented a module path | call `dfthcsos.verify.load_reference/load_inputs` |
| `47983415426` | verifier tree absent — full-bundle endpoint 429s | `download_competition_essentials` |
| `47983942754` | `No module named kickmix` | `_ensure_bundle_paths` adds `<bundle>/kickmix` |
| `47984451313` | same, runner still hardcoded a path | `VerifierPaths.discover(".")` |
| next | `load_reference() missing 'fcidump'` | `_call_with_fcidump` inspects the signature |

Runs currently queue for 10+ minutes behind heavy contention (several sibling
sessions dispatch to this repository), and Actions logs/artifacts are **not
retrievable** for it, which is why the workflow now commits everything to
`analysis/lambda_runs/`.

## 4. Next action, exactly

```bash
gh workflow run lambda_frontier_search.yml \
  --ref arena/583d9b73-google-verifiable-quantum-circ \
  -f record_gm=35.60678 -f top_k=10 -f run_refit=true
```

Then read, in order:

1. `analysis/lambda_runs/<stamp>_lambda_search.log` — traceback if anything failed;
2. `analysis/lambda_runs/<stamp>_lambda_refit.json` — `collapse.best_lambda`,
   `shrink.first_passing_t`;
3. `analysis/lambda_runs/<stamp>_collapse_verify.json` — official verifier verdict.

Decision rule:

* If `collapse.best` exists and `best_lambda <= 200.87` → the record path is
  open; run `build_and_optimize.yml` with the staged `dfthcsos`, then let
  `arena_submit_pipeline.yml` upload the verified archive.
* If `shrink.first_passing_t` gives `Lambda > 200.87` → the record needs the
  `lambda_h1` residual too; report the exact `required_lambda_h1_cut` and stop
  claiming the lever is sufficient.
* If neither → `Lambda` is capped by `error_1`; record the measured floor, which
  converts "assumed impossible" into "measured impossible" and points at the
  `invsqrt` qubit compaction next.

## 5. PR state

PR **#71** on this branch is green on CI and contains everything above. The
branch is the session branch; every commit is already pushed.

---

# UPDATE 06:20Z — the `H2_I` direction is CLOSED by measurement

## What changed since the table above

The Kaggle file API stayed 429-throttled (`verify.py` never entered the cache;
only the FCIDUMP `128,128,348 B` and `kickmix.so` did), so the bundle-backed
search never ran. Instead the workflow now runs an **archive-only proxy search**
immediately after unpacking the release — no FCIDUMP, no `kickmix`, no Kaggle
quota — and it *did* run (run `20261208T053700Z`, report at
`analysis/lambda_runs/20261208T053700Z_lambda_proxy.json`).

## The result, and it is a negative one

`H2_I -> 0` on the real frontier archive:

| | `Lambda` | `E_gap` | `lambda_eff` | GM |
| :--- | ---: | ---: | ---: | ---: |
| frontier | `282.42` | `3.9149` | `46.8615` | `33.618` |
| `H2_I -> 0` | `144.42` | `279.92` | `50.0067` | `32.905` |

`Lambda` collapses `-48.9 %` — `56` units below the `200.87` the record needs —
**but the score gets worse.** `E_gap` rises by 276 Ha, and `lambda_eff` rises
with it. Walking the segment in between, `lambda_eff` is a hump peaking at
`201` (t=0.5); it bottoms out at the incumbent and never returns.

> **The frontier archive is the global minimum of `lambda_eff` on the whole
> `H2_I` line.** There is no `Lambda`-collapse lever.

## Decision rule: **do not open the collapse branch**

The rule in the original checkpoint was: *open if `best_lambda <= 200.87`*.
`best_lambda` **is** `144.42`, so the letter of the rule says open. **The rule is
wrong and is hereby retired**: it gated on `Lambda` alone, and `Lambda` is not
the score-bearing quantity. The correct gate is `lambda_eff < 46.8615`, which no
`H2_I`-only candidate reaches. Sections 8.1–8.6 of
`analysis/LAMBDA_REFIT_2026-12-08.md` carry the derivation and the measured
segment; `tests/test_lambda_refit.py` pins the ratio (`-2.000`) and the hump.

## Consequence for the record target

`35.60678` remains **unreached and unreachable from the `dfthcsos` `H2_I` knob.**
The only `dfthcsos` lever left is a joint `(U, W, H2_I)` refactorization that
moves `W`, because only `W` enters `lambda_h1` as well as `lambda_h2` and
`E_gap`. That needs the reference integrals, which live behind the 429.

| Path | Needs | Status |
| :--- | :--- | :--- |
| `H2_I` collapse | nothing | **closed (measured, worse)** |
| `W` refit (`refactorize_dfthcsos_compact`) | reference integrals | open, venue is `build_and_optimize.yml` |
| other families (`dqi`, `invsqrt`, `brot`) | own verifiers | unchanged from §1 |

## No submission

Nothing in this update beats `33.62502`, so no daily slot was spent. The
standing rule (submit the highest-scoring archive) is unaffected: there is no
new archive to submit.

## Suite

`398 passed, 7 deselected` (`PYTHONPATH=src pytest -q -m "not integration" tests/`).
