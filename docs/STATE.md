# State

Updated: 2026-12-04 16:25 UTC (session 1)

## Deliverable in hand

**`submission.zip`, 77,892,097 bytes, sha256 `0bd267f5…044980`, 18 members,
ALL THREE TASKS PASS with the official verifiers, geomean 32.85306.**

* Attached to the GitHub release `submission-v32.85306`
  (asset `submission.zip`), and to the `artifacts` workflow run as a workflow
  artifact (90-day retention):
  `https://github.com/johnlikescarrot/google-verifiable-quantum-circuit-compilation/releases/tag/submission-v32.85306`
* Built **from source** by the public Apache-2.0 generator kit (tonylica
  32.85306): all 18 members byte-identical to the reference hashes
  (`reports/gen_hashes.json` = ALL MATCH).
* Verified with the *unmodified* official verifiers on CPython 3.13 +
  the official `kickmix.so` (`reports/gen_verify.json`).

| task | cost | reference | ratio |
|---|---:|---:|---:|
| invsqrt | 61,696.23146663024 | 2,076,774.233715282 | 33.661282 |
| dqi | 305,041,647,011.3978 | 24,439,463,583,672.93 | 80.118449 |
| dfthcsos | 255,214,794.2056 | 3,355,599,588.3155365 | 13.148139 |
| **geomean** | | | **32.85306** |

Target is 35.26648 (LB #1), so the gap is 7.3% of score = 23.7% of task cost on
one task, or ~7.4% on all three.

## What we now know about the gap (measured, not guessed)

1. **dqi** is saturated: 900 Q, 316,131 mean Toffolis, R(eps+) 1.1913, 0 errors
   on salt ''. Public best is also ~80.1. A 23.7% cut needs a structurally
   smaller decoder (fewer 42-AND GF(2^12) multipliers) — a research project.
2. **chemistry** is loaders: 13,430 T total = 2 x 3,225 (loaders) + 6,500
   (cost-model) + rotation/Givens. The public best (13.51x) is 2.7% cheaper;
   reaching 13.24x needs loader/pass <= 2,621 (-18.7%), 13.51x needs <= 2,504
   (-22.4%). Both linear/structural loader reductions (dead words, loader chain
   DP, brot 7, smaller (R,B,C) that still fits the 20 mHa gate) are the only
   routes, and all were closed by the public frontier work we can see.
3. **invsqrt**: 39 Q, 1,339.9 Toffolis, 33 rotations, worst error/tolerance
   0.99982 (no phase budget left). Public best 36 Q / 60,128 (+2.6%). A 23.7%
   cut needs a new normalisation/table scheme.

## Tooling that now exists (all in this repo)

| script | job |
|---|---|
| `scripts/kaggle_fetch.py` | the *official* lane: list top-10 notebooks by score, pull their outputs, download competition data, submit. Degrades to `NO_CREDENTIALS` (exit 3) without secrets. |
| `.github/workflows/kaggle.yml` | runs the above; inert until `KAGGLE_USERNAME`/`KAGGLE_KEY` secrets exist (push `TRIGGER_KAGGLE`) |
| `scripts/fetch_official_bundle.py` | official kickmix + verifiers + FCIDUMP + sample submission from the public mirror (1.08 GB, checksummed) |
| `scripts/fetch_public_assets.py` | all public circuit assets + generator kits, with a hashed inventory |
| `scripts/verify_submission.py` | drives the official verifiers, prints exact costs + geomean |
| `scripts/build_submission.py` | builds a zip from a portfolio spec (exact member names) |
| `scripts/build_from_kit.py` | rebuilds the 32.85306 portfolio from source and zips it |
| `scripts/inspect_circuits.py` | static census (Q, Toffolis, registers) of any `.kmb`/`.kmx` |
| `scripts/chem_surface.py` | dfthcsos cost surface from the verifier's own model |
| `.github/workflows/{gen,verify,chem_experiments,artifacts}.yml` | the CI jobs that produced every number here |

## Next actions (in priority order)

1. **Upload**: needs Kaggle credentials as repo secrets. Then
   `TRIGGER_KAGGLE` + dispatch with `submit=true` uploads this zip, and the
   expected LB score is 32.85 (public) which would be a top-40 score today.
2. **Chemistry loaders**: the only mechanical lever left (~0.9% score per 1% of
   loader Toffolis). Look for dead words / a shorter loader chain in the
   published loader families (we censused 30 loaders; the tonylica set is
   already the cheapest of the two public families).
3. **dqi**: rank-41 GF(2^12) multiplier or a 890-Q layout (max +0.6%).
4. **invsqrt**: a 37-Q rebuilt variant (`fb9f8e5a`) is public at 60,639.93
   (+0.8% score over ours); it is *not* among the reachable circuit files, only
   referenced. If the owner can run `TRIGGER_KAGGLE`, the pull step fetches it.
