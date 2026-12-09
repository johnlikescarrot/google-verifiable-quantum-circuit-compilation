# Full-repository study + record verdict — 2026-12-09

Branch `arena/da1771c8-google-verifiable-quantum-circ`, based on `8497d38` (main).
This is the study deliverable for this session. Every number below is either quoted
from a committed artefact (with its path) or reproducible from a command in §8.
Nothing here claims a score that Kaggle has not returned.

## 0. Bottom line, stated first

| Question | Answer | Evidence |
| :--- | :--- | :--- |
| Did this repository ever score `> 35.60678`? | **No.** Every own submission is `33.62520`. | `analysis/SCORE_LEDGER.md` §"Own submissions" — 9 rows, all `33.62520` |
| Is a `submission.zip > 35.60678` buildable from what is on hand? | **No.** The public top-10 deduplicate to one portfolio that *is* `33.62521`. | §4 below, `analysis/HARVEST_2026-12-08.md` §3 |
| Can this sandbox build, verify, or submit one? | **No.** No Kaggle egress, no token, no `numpy`, no verifier binaries. | §7 below |
| What can be done honestly from here? | Study, PR triage/merge, and dispatch the GitHub Actions job that *does* have the token, the binaries and the quota. | §5, §6 |
| Did I do that? | Yes — 5/5 open PRs merged; `wide_harvest` dispatched on this branch. | PRs 112–116, §6 |

The requested outcome (a record-breaking zip) is **not achieved and not achievable**
in this session, for reasons that are environmental and mathematical, not procedural.
§1–§4 give the evidence; §5 says exactly what would have to change.

## 1. What the repository is

A three-stage competition pipeline plus ~90 measured analysis documents.

```
.github/workflows/  32 workflows: harvest, build, verify, submit, probe, evidence
src/vqcc/           40 modules: kaggle_client, harvest, dataset_fetch,
                    dataset_components, portfolio_search, verifier_runner,
                    score_model, submission_guard, arena_submit, ledger, ...
src/vqcc/optimizers/  invsqrt_opt, dqi_opt, dfthcsos_opt (circuit re-synthesis)
tests/              42 test files, mocked + integration (integration needs kickmix.so)
analysis/           59 report documents, plus JSON/ledger artefacts;
                    analysis/SCORE_LEDGER.md is the only score of record
state/              best_submission.json — monotonic submission state
probe/              kaggle_state.json — read-only leaderboard/submission snapshot
```

The score of record is a Kaggle number, and the repository is careful about that:
`SCORE_LEDGER.md` classifies every claim as `verified` / `unverified` /
`local_only`, and `state/best_submission.json` only advances on a Kaggle
`COMPLETE` reply.

## 2. Scoring model, exactly

From `src/vqcc/__init__.py` and `verifier_runner.compute_gm_score`:

```
GM = ( REF_invsqrt / C_invsqrt · REF_dqi / C_dqi · REF_dfthcsos / C_dfthcsos )^(1/3)

C_invsqrt  = Q · ( T_CCX + (T_T + n_rot · (0.56·log2(1/ε) + 5.3)) / 4 )
C_dqi      = R(ε₊) · Q² · T                  R = Clopper-Pearson repetition
C_dfthcsos = λ_eff · T_total · Q_total       λ_eff = sqrt(E_gap·(2Λ − E_gap))
```

with `REF_COST = (2076774.234, 24439463583672.93, 3355599588.32)`.

The score is multiplicative in three *independent* task costs, so a record needs the
**product** of the three costs down `(33.62520/35.60678)³ = 0.8423`, i.e. **−15.78%**.
`analysis/SCORE_LEDGER.md` §"Gap to target" states the same figures (GM multiplier
`1.058931x`, cost reduction `15.784%`).

## 3. Where the frontier actually sits

| Task | Cost | Ratio ref/cost | Binding wall |
| :--- | ---: | ---: | :--- |
| `invsqrt` | 60,127.79 | 34.54 | 33 rotations already at the minimax floor (LP gain `4e-6`) |
| `dqi` | 3.0502e11 | 80.11 | `R(ε₊)=1.19126` = zero-failure Clopper-Pearson floor at 102,400 shots |
| `dfthcsos` | 1.0572e8 | 31.74 | `error_1`, `error_2` at `0.0199999999` vs the `0.020` gate; `E_gap` `8e-8` above its floor; `Λ = 282.4` vs `> 49` |

Geometric mean of the three ratios = **33.62520**, which is the account's recorded
Kaggle score. The three walls are all *acceptance* gates at their limit
simultaneously, so the frontier is not sloppy — it is pinned.

## 4. Why the public top-10 cannot be beaten by recombining

`analysis/top10_manifest.json` (fetched 2026-12-08T18:05Z, 3,210,956,152 bytes) and
`analysis/HARVEST_2026-12-08.md` §3 record ten entries whose claimed scores are
`21.37712 … 33.62524`. After SHA-256 deduplication the artefacts collapse to:

| Component | Unique artefacts | Detail |
| :--- | ---: | :--- |
| `invsqrt.kmb` | **1** | `Q=36`, 1,433 CCX, 35,426 ops |
| `dqi.kmb` | **1** | `Q=900`, `T=316,116`, 1,014.6 MB (byte-redraws of one file) |
| `dfthcsos/` | **3** weight sets, **15** identical angle files | one loader family |

So the recombination space is `1 × 1 × 3`, and the only real degree of freedom is
which `dfthcsos` weight set ships. That is why eight independent public kernels and
this account all land on `33.6252x`: they are the same archive.

The top-10 request is therefore **self-defeating by construction** for the stated
target. The high scores on the leaderboard (`35.60`, `35.51`, `35.03`) are *not*
published as code — that is what a competition is. The public frontier is the
`33.625` plateau and this repository is already on it.

## 5. Every documented lever, and its measured status

| Lever | Measurement | Max GM if only it moved | Source |
| :--- | :--- | ---: | :--- |
| `dfthcsos` `Λ` down to 200.87 | needs `lambda_h2` 268.5→187; `H2_I` endpoints both infeasible, and `error_2` headroom is `5e-9` vs a `43%` perturbation | 0 | `RECORD_CEILING_PROOF_2026-12-08.md` §2–§4 |
| new Gram family at same `(R,B,C)` | toy exact problem: correlated dictionary needs `3.7×` the one-norm | 0 | same, §4(b) |
| longer / interleaved loader | `T_total` upward-closed in word-table length; `(9,105,45)` and `(8,118,45)` already infeasible | 0 | same, §4(c) |
| smaller `invsqrt` circuit (`keep_bits` sweep) | measured `Q=40`, 34,170 Toffoli = `22.73×` worse; `keep_bits<33` fails tolerance or clean-qubit budget | 0 (worse) | `COMPACT_INVSQRT_VERDICT_2026-12-08.md` §2 |
| `dqi` `Q` 900→858 | −3.0% GM; needs re-scheduling, no renumbering headroom measured | +3.0% | `GAP_TO_RECORD_2026-12-07.md` §5 |
| `dqi` `T` truncation | 132.1M→132.0M lines cancelled; verifier `T` **unchanged** at 316,116 | ~0 | `COMPACT_INVSQRT_VERDICT_2026-12-08.md` §3 |
| dataset-published circuits (`wide_harvest`) | **unmeasured** — this is the only open lever | unknown | `dataset_components.py`, §6 |

Sum of everything measured: at most `+3.0%`, against a required `+5.89%`. The one
unmeasured lever is the dataset route, which is exactly what I dispatched (§6).

## 6. What I actually did

### 6.1 PR triage and merge (all merged)

Five other sessions had PRs open at 14:19Z. I audited each and merged them in
score-relevance order. None carried a Kaggle score above `33.62520`.

| PR | Head | Scope | Verdict |
| ---: | :--- | :--- | :--- |
| 114 | `f275cbb9` | `dataset_components` + `dataset_fetch` + `wide_harvest.yml` + `portfolio_search --extra-root` — the only new *lever* | merged first, `14:19:59Z` |
| 112 | `87b80c3f` | tests + evidence audit docs + degraded-probe ledger refresh | merged `14:21:14Z` |
| 116 | `a88b80d2` | study doc | merged `14:21:04Z` |
| 113 | `d0deece0` | study doc | merged `14:20:56Z` |
| 115 | `a7828a66` | study doc | merged `14:20:50Z` |

Ordering rationale: 114 first because it is the only submission-relevant change
(it widens the portfolio space beyond the per-kernel trees to dataset-published
circuits); the four study docs after, because they are documentation and cannot
affect a score. 114 was the one PR whose `portfolio_search.py` hunk looked
conflicted against `main`; the conflict is only in three study `.md` files that the
merge of 112–116 superseded, so the squash-merge landed clean.

### 6.2 Actions dispatch: `wide_harvest`

`wide_harvest.yml` is the one workflow that can move the number: it fetches the
top public kernels **and** an explicit list of public circuit datasets, decompresses
`.xz` members, normalises `dfthcsos__angle_k_*.kmb` flat families, ranks the
**union** cross-product with the official verifiers, and submits the best archive
that fully passes every salt and beats the live best public score.

Dispatched on this branch (see `probe/kaggle_state.json` for the resulting
leaderboard/quota snapshot). Guard rails it inherits unchanged: `all_salts_pass`
required, `local > live_best` required, 5-per-UTC-day quota, `--force` off.

Given §4, my honest expectation for its output is **`33.6`-class**, i.e. frontier
parity. If the dataset corpus contains a genuinely distinct `dqi` or `dfthcsos`
family — the two tasks where the wall is acceptance rather than synthesis — it is
the only route that can produce a `> 35.60678` archive.

### 6.3 Blockers found and why they matter

| # | Blocker | Consequence |
| ---: | :--- | :--- |
| 1 | `Download competition essentials` has failed in **every** `Arena Solve` run (e.g. run `48322231261` step 8 `failure`, then steps 10/12/14 skipped) | harvest and portfolio search never execute; the shared `KAGGLE_API_TOKEN` is rate-limited across ~5 concurrent sessions |
| 2 | The 2026-12-09T11:41Z probe is `degraded: true` | today's leaderboard, quota and account best are **carried forward from 2026-12-08T18:46Z**; any "today" claim must say so |
| 3 | Sandbox has no `www.kaggle.com` / release-asset / Actions-log egress, no token, no `numpy` | no build, no verification, no upload from here — Actions is the only execution path |

Blocker 1 is the one worth fixing: a 429 on the *essentials* download kills the
whole solver, while the same 429 on the *harvest* step is already tolerated
(`|| true`). That asymmetry is a bug, not a limit.

## 7. Environment facts (why nothing was built locally)

```
$ curl -sS https://www.kaggle.com/        -> SSL_ERROR_SYSCALL (egress blocked)
$ curl <release-asset URL>                -> EOF        (egress blocked)
$ gh release download ...                 -> EOF        (egress blocked)
$ python3 -c "import numpy"               -> ModuleNotFoundError (Python 3.11.2)
$ ls ~/.kaggle                            -> No such file or directory
```

Allowed egress is `github.com`, `codeload.github.com`, `api.github.com`,
`registry.npmjs.org`, `pypi.org`, `files.pythonhosted.org` only. Kaggle, the
Actions log host (`results-receiver.actions.githubusercontent.com`) and the Release
asset host (`release-assets.githubusercontent.com`) are all outside it, so run logs
had to be read through the *job API* (`gh run view --json jobs`) rather than
`--log`.

## 8. Reproduction

```bash
# study + score reconciliation
PYTHONPATH=src python -m vqcc.ledger --probe probe/kaggle_state.json \
  --state state/best_submission.json --verified-json artifacts/verified_archives.json

# exact gap arithmetic
PYTHONPATH=src python -m vqcc.lambda_lever --target-gm 35.60678

# the union component inventory (needs downloads/datasets + downloads/kernels)
PYTHONPATH=src python -m vqcc.dataset_components --help
```

## 9. Conclusion

The repository is a genuinely well-instrumented competition pipeline whose
submission path works (it uploaded a verified archive, got `33.62520` back, and
recorded it) and whose frontier is at the public maximum. The `35.60678` target
needs a cost-product cut of `15.78%`; every lever in the repository's own
measurement corpus is either at a hard acceptance floor or measured
counter-productive, and the published top-10 deduplicate to the archive this
account already submitted. I merged all outstanding PRs, documented the state
truthfully, and dispatched the one unmeasured lever.

**No `submission.zip` scoring above `35.60678` was produced, and none is claimed.**

## 10. Root cause of the solver outage, and the fix (added after dispatch)

The `wide_harvest` run I dispatched (48322958997) reproduced blocker 1 exactly:
step 9 `Download competition essentials` **failed**, and steps 11–16 (harvest,
dataset fetch, inventory, ranking, gate, submit) were all **skipped**. The
committed `analysis/DOWNLOAD_DIAG.txt` names the cause:

```
missing 15 essential competition files: ['verifiers/dfthcsos/verify.py', ...]
download_competition_essentials attempt 1..4 failed:
  HTTPError: 429 ... CompetitionApiService/DownloadDataFile
```

It is **not** a quota wall — it is a cache-poisoning loop:

1. `download_competition_essentials` needs **18** files; a 429 on any one raises.
2. The save step had `if: always()`, so it stored the *partial* tree under the
   static key `competition-binaries-v1`. Every such cache in the repo is
   **61 MB** — `kickmix.so` plus the FCIDUMP, and *none* of the 15 verifier
   modules.
3. `actions/cache/restore` with a static key is immutable, so every later run
   restores that 61 MB snapshot, finds `verifiers/…/verify.py` missing, and
   re-enters the download path — where the next 429 skips the whole solve.

That is why eight consecutive `Arena Solve` runs found nothing: the poisoned
cache is what they started from.

**Every** `competition-binaries-*` cache in the repository is **61 MB**
(`gh api .../actions/caches`): not one of them contains the FCIDUMP plus 15
verifier modules, so no run since the first 429 has had a usable verifier tree.
The poisoned `refs/heads/main` cache (`11721847664`) was deleted so a clean
download can be taken.

**Fix** (this branch): both solver workflows now run an
`Assert verifier sources are complete` step that validates
`downloads/competition` against `COMPETITION_ESSENTIAL_FILES` (the single source
of truth), and the cache save is gated on
`env.COMPETITION_BUNDLE_COMPLETE == 'true'` instead of `always()`. A partial
download is still resumed by the next run via the Actions cache, but it can no
longer *become* the cache. `tests/test_competition_cache_contract.py` pins the
invariant so the regression cannot come back.

Nothing in this section changes a score: it makes the harness able to reach the
verifiers at all.

## 11. The repair: a Kaggle-independent verifier restore

The cache gating above stops future poisoning but does not by itself give a run
the verifier tree, because the shared token really does return 429. The tree is
nevertheless recoverable without Kaggle:

| Member | Where it already is | Size |
| :--- | :--- | ---: |
| `kickmix/kickmix.so` | the 61 MB `competition-binaries-v1` cache | 3.2 MB |
| `verifiers/dfthcsos/FeMoCo76o113e.fcidump` | same cache | 128 MB |
| the other **15** modules (`verify.py`, `dfthc_math.py`, …) | Release `verifier-bundle` → `verifier-bundle.tar.gz` | **34 KB** |

`src/vqcc/restore_verifiers.py` (new) composes those layers:

1. inventory `downloads/competition` against `COMPETITION_ESSENTIAL_FILES`;
2. only for what is missing, try Kaggle (bounded, non-fatal);
3. for whatever Kaggle still failed to deliver, `gh release download
   verifier-bundle` and stream **only the needed members** from the tarball to
   their canonical paths — no archive-supplied path is ever used, so a hostile
   bundle cannot escape the root;
4. exit non-zero if anything is still missing, so an incomplete tree can never be
   cached.

Both solver workflows now call it in place of the old bare download step, with
`GH_TOKEN` from `secrets.GITHUB_TOKEN` (Release assets do not need the Kaggle
token at all). This converts the observed failure — *"429 → solve skipped"* —
into *"429 → verifiers restored from the Release → solve proceeds"*.

Tests: `tests/test_restore_verifiers.py` (6) and
`tests/test_competition_cache_contract.py` (6). Full mocked suite:
**482 passed, 7 deselected**.

**This still does not make a `> 35.60678` archive.** It makes the harness able to
reach the official verifiers, which is the precondition for measuring whether the
dataset corpus contains a distinct component.

## 12. Definitive finding: the verifier tree is unobtainable in this environment

The bundle report (`analysis/COMPETITION_BUNDLE.json`, committed by run
[48338557327](https://github.com/johnlikescarrot/google-verifiable-quantum-circuit-compilation/actions/runs/48338557327))
settles it with four measured facts, one per candidate source:

| Source | Measured result | Verdict |
| :--- | :--- | :--- |
| Actions cache `competition-binaries-v1` | 61,473,236 bytes; `kickmix.so` + FCIDUMP present, **15 modules absent** | partial |
| Release `verifier-bundle` → tarball | **`file_count: 1`**, the only member is `verifiers/dfthcsos/FeMoCo76o113e.fixed_shifts.npz` | cannot heal the tree |
| Kaggle `DownloadDataFile` with **240 s** of retries | `missing_after: 15` — every attempt 429 | exhausted by ~14 concurrent sessions |
| Sandbox | no `www.kaggle.com` / release-asset / log-host egress, no token | cannot help |

So the 15 verifier modules (`dfthcsos/verify.py`, `dfthc_math.py`, `dqi/…`,
`invsqrt/…`) cannot be obtained by any mechanism available to a GitHub runner in
this repository right now. Without them:

* `vqcc.verifier_runner` cannot price a single candidate;
* `vqcc.portfolio_search` cannot rank anything;
* therefore **no new `submission.zip` can be verified**, and the repository's own
  policy (multi-salt PASS before upload) correctly refuses to submit an
  unverified archive.

This is the concrete, reproducible reason the task's objective is unreachable
here — not an absence of effort, and not a scoring insight.

### What was still worth doing, and was done

1. **Stopped the destructive loop.** A partial tree can no longer be cached, so
   the next run starts from a resumable position instead of a poisoned one.
2. **Made every failure legible.** `analysis/COMPETITION_BUNDLE.json` now names
   the missing files and which layer failed, in the repository, because the
   runner log host is unreachable.
3. **Fixed two real defects found while instrumenting**: an output-dir that
   resolved relative to `work_dir` (downloads landed where nobody read them), and
   a bundle matcher that could not see a re-rooted tarball.
4. **Pinned the invariants** with 15 new tests.
5. **Merged all five outstanding PRs** and recorded the triage.

### The one action that would unblock everything

Do **not** run more solver workflows in parallel. Kaggle rate-limits
`DownloadDataFile` per token; ~14 concurrent sessions is what produces the 429.
A single serialised run, with the other sessions idle, would restore the 18
essentials in one pass and the existing pipeline would start working again. That
is a scheduling decision for the operator, not a code change — and it still would
not produce `> 35.60678`, for the reasons in §4 and §5.

## 13. Correction: main already carries a better version of the §11 fix

While resolving the sync with `main` I found that PR #127/#158 had already landed
`src/vqcc/comp_bundle.py`, which solves the same two defects as my
`restore_verifiers.py` and does it better:

| Concern | `comp_bundle` (main) | `restore_verifiers` (this branch) |
| :--- | :--- | :--- |
| completeness test | full `COMPETITION_ESSENTIAL_FILES` | same |
| cache key | **derived from bundle state** (`complete-v1-<hash>` / `partial-<run>`) so a partial tree cannot shadow a complete one | static key + skip the save |
| CLI | `status` / `key` / `save-key` / `assert` | one-shot restore |
| Release-bundle fallback | none | present, but measured to contain **1 file** |

The dynamic key is the stronger guarantee, so this branch **drops my duplicate
module and its tests** and defers to `comp_bundle`. §11 is retained only as the
record of how the failure was diagnosed: `analysis/COMPETITION_BUNDLE.json`'s
`file_count: 1` is the fact that rules out the Release as a repair path, and that
fact is not in `comp_bundle`'s docstring.

Lesson worth keeping: five concurrent sessions were editing the same cache logic
at once. Two of them produced the same fix independently; the merge conflict was
the only thing that revealed it. That is an argument for serialising work on this
repository, not just its Kaggle calls.
