# State

Updated: 2026-12-04 (session 1)

## Where we are

* Competition is live: 4,165 teams, LB #1 = **35.26648** (Entangled Team),
  our target is to beat that with a verified `submission.zip`.
* Kaggle is **not reachable with credentials** from either the sandbox or
  Actions (see `docs/KAGGLE_ACCESS.md`).  Public notebook *outputs* are
  mirrored on GitHub, and the official bundle (kickmix + verifiers) is
  mirrored too.  Everything else is done locally/in Actions with the **official
  verifiers** so the numbers we quote are the numbers Kaggle would produce.
* Sandbox reproduces the reference exactly: `invsqrt` baseline cost
  `2076774.233715282`, PASS (see `docs/VERIFIED.md`).

## Verified public frontier (ratio per task)

| task | best public member (sha8) | Q | T (Toffolis) | ratio |
|---|---|---|---|---|
| invsqrt | `19ac00a3` (2026-12-04 notebooks) | 36 | ~1,433 | ~60,128 |
| dqi | `3fb3bafb` (2026-12-04 notebooks) | 900 | — | 305.028e9 cost |
| dfthcsos | `f5edd890` loaders + `27ee56ef` weights | 405 | 3,225/pass | ~2.48e8 |

## Next actions

1. `inventory` job: fetch all public assets, rebuild the inventory.
2. Reproduce the 33.62 set locally (3 tasks) and confirm the cost numbers.
3. Search for the missing deltas: dqi (biggest lever: Q^2), chemistry loaders,
   invsqrt phases — see `docs/ANALYSIS.md`.
4. Assemble the strongest triple, gate it on multiple salts, ship
   `submission.zip` (upload needs a Kaggle secret from the owner).
