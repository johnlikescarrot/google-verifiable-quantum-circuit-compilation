# Operating protocol

Goal: produce a `submission.zip` scoring **> 35.26648** (public LB #1 at
2026-12-04), continuously, on branch
`arena/f1555d03-google-verifiable-quantum-circ`, PR #2, never merged.

## One-turn budget rule

Every turn must finish with a *pushed, self-describing state*, so that a
"tool-call limit reached" interruption loses nothing:

1. do the work in small scripted steps (`scripts/*.py`), not ad-hoc commands;
2. run the heavy step inside GitHub Actions (`vqcc.yml`), which commits its
   report back to the branch (`scripts/ci_commit.sh`);
3. end the turn by pushing and updating `docs/STATE.md` (what is known, what is
   next).

## Score model

    score = (REF_invsqrt/cost_invsqrt * REF_dqi/cost_dqi * REF_dfthcsos/cost_dfthcsos)^(1/3)
    REF_invsqrt = 2,076,774.233715282      cost = Q * (Toffolis + T/4)
    REF_dqi     = 24,439,463,583,672.93     cost = R(eps+) * Q^2 * Toffolis
    REF_dfthcsos= 3,355,599,588.3155365     cost = lambda_eff * T * Q

Reference ratios worth knowing (verified locally or documented publicly):

| build date | invsqrt | dqi | dfthcsos | GM |
|---|---|---|---|---|
| baseline | 1.0 | 1.0 | 1.0 | 1.0 |
| 2026-11-19 frontier (`e39b1396`/`ecf908fe`/`6ef06081`) | 27.9 | 70.8 | 11.4 | 28.23 |
| 2026-11-21 frontier (`d2148a7c`/`4b572141`/`fc4b4c01`) | 34.1 | 80.1 | 13.3 | 33.10 |
| 2026-11-29 frontier (`fb9f8e5a`/`6f292c66`/`6a16f180`) | 34.2 | 79.9 | 13.5 | 33.29 |
| public notebooks 2026-12-04 | (33.62344 set: `19ac00a3`/`3fb3bafb`/`f5edd890`) | | | 33.62 |
| LB #1 (Entangled Team) | | | | 35.27 |

## Verification is the gate

A member only enters a submission after

* `scripts/verify_submission.py` returns `status: PASS`;
* dqi is judged on many salts (a failed shot costs ~0.46% on that task): the
  file hash + salt decides failures, so 10-20 salts give the expected value;
* the full-run cost is reproduced (not the quick mode).

## Attribution

Every public circuit used is recorded with author chain + licence in
`docs/SOURCES.md` (the competition rules and the upstream Apache-2.0/CC0 notices
require this).
