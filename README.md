# Google Quantum AI — Verifiable Quantum Circuit Compilation (Kaggle 161954)

Target: a `submission.zip` scoring **> 35.26648**.

**Read [`research/STATUS.md`](research/STATUS.md) first.** Short version: the scoring machinery is
reproduced and validated end-to-end here, but two steps of the literal request are blocked by
credentials I cannot obtain, and the score target is not reachable by recombining public material.

## What is in this repository

| Path | What it does | Status |
|---|---|---|
| `scripts/score_submission.py` | Local replica of the official Kaggle metric (v10) driving the **official verifiers** | **validated**: reproduces all three reference costs to 13–14 sig. figs, and predicts a non-trivial candidate (invsqrt 390,005.06 PASS, 5.325×) |
| `scripts/fetch_competition_data.sh` | Pulls the Apache-2.0 competition data (`verifiers/`, `kickmix/`, `sample_submission/`) from a GitHub mirror, since the dev sandbox cannot reach kaggle.com | works; data is git-ignored, never redistributed |
| `scripts/build_circuits.sh` | Builds `dqi` and `invsqrt` **from vendored generator sources**, applying the QV-DQI-1 inverse pass | **works**: the dqi generator emits the exact expected `7cbe8ecf…` (455,590,024 B) in 136 s on a runner |
| `scripts/make_submission.py` | Assembles `submission.zip` and runs the metric's own file validators on it | **works**: 13-member archive, passes `read_circuit`/`read_npz` |
| `scripts/dfthc_from_circuits.py`, `dfthc_probe.py` | Recover the angle words exactly as the verifier does; re-evaluate metrics at reduced `brot` | used to **measure** that `brot` headroom is zero |
| `scripts/ci_run.py`, `ci_run.sh`, `step.sh`, `.github/workflows/ci.yml` | Run arbitrary long/high-memory work on an Actions runner and commit results back | works; this is the only transport, because Actions logs and artifacts are unreachable from the sandbox |
| `vendor/` | Apache-2.0 generator sources, unmodified, with NOTICE | provenance in `research/ANALYSIS.md` |
| `research/ANALYSIS.md` | In-depth analysis of the ten top notebooks, the metric, and the frontier | — |

## What has been produced and verified

A **complete `submission.zip`**, built and scored end to end on an Actions runner with the official
verifiers (`research/ci/last_log.txt`):

```
invsqrt   PASS  80,162.73            (reference 2,076,774.23)   25.907x   built here from source
dqi       PASS 362,295,196,037.06    (reference 24,439,463,583,672.93)  67.457x   built here from source
dfthcsos  PASS   3,336,160,974.98    (reference  3,355,599,588.32)   1.006x   public archive

archive: 51,869,179 bytes, 13 members
SCORE (geometric mean of the three improvements) = 12.06858
```

`invsqrt.kmb` and `dqi.kmb` are byte-identical to their publishers' hashes (`321aff83…`, `7df2940d…`),
so the build is deterministic. The archive cannot be committed here (competition rule B.4.b), but it is
regenerated in ~20 minutes by `bash scripts/step.sh`.

**It does not beat 35.26648.** With these two legs fixed at 25.91x and 67.46x, the target needs a
dfthcsos gain of

```
35.26648^3 / (25.907 * 67.457) = 25.10x   ->  dfthcsos cost 1.337e8
```

and the best public chemistry submission is 2.490e8, so that is **1.86x better than anything public**.
The other direction is worse: the best public invsqrt (34.54x) and dqi (79.76x) with the best public
chemistry (13.47x) give `(34.54*79.76*13.47)^(1/3) = 33.35`, which is the 33.62-archive score itself.

## The three findings that matter

1. **The ten top-scoring public notebooks are one archive, nine times over.** They are credited forks
   of `ozertuu/...sota-apex` and all reproduce the same 151,341,059-byte zip, whose 18 members are
   pinned by SHA-256 in public. Downloading them adds a single archive, not ten ideas.

2. **"Downloading and recombining" cannot reach the target.** The archive's own members give
   ≈33.37–33.62; LB#1 is 35.26648. Closing that gap is **+4.9 % on the geometric mean = +15.4 % on the
   product of the three costs**, i.e. ~13.3 % off one task. Published audits of the scored archive find
   *zero* removable Toffolis in the chemistry loaders and only draw noise in invsqrt.

3. **The most promising lever is provably closed.** I measured the dfthcsos `brot` trade with the
   official verifier: the reference sits at `error_2 = 18.64` of a `20 mHa` gate, and `brot-1` takes it
   to 29.80 (rejected). One bit down doubles the rounding error and blows both accuracy gates.

## To finish the job

Only an account owner can do these two things; everything downstream already works.

```bash
# 1. make the Kaggle key available to Actions (repo Settings -> Secrets -> Actions)
gh secret set KAGGLE_USERNAME     # or add via the GitHub UI
gh secret set KAGGLE_KEY

# 2. add the download + submit steps to scripts/step.sh, then push:
#    kaggle competitions download -c google-verifiable-quantum-circuit-compilation
#    kaggle kernels output <ref> -p ...        (per notebook from the score-sorted listing)
#    kaggle competitions submit -c <comp> -f submission.zip -m "..."
bash scripts/ci_run.py scripts/step.sh
```

Then every run is reproducible: data fetch → build from source → verify at the official sizes
(3,133,452×64 shots, 102,400 shots, 64 shots/address) → package → self-check → submit.

## Citation and licences

Competition data and verifiers: Apache-2.0, © Google LLC. Vendored circuit generators: Apache-2.0,
© 2026 Syed Asad Ali (v12 portfolio) and © 2026 James Barlow (Quantum Voodoo); their NOTICEs are kept
verbatim in `vendor/`. Competition-data redistribution restrictions (rule B.4.b) are the reason no
competition data, notebook outputs or logs are committed.
