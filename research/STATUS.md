# Status — 2026-12-04

## Hard blockers (measured, not guessed)

| # | Blocker | Evidence |
|---|---|---|
| 1 | **No Kaggle credentials exist in this repo.** `KAGGLE_USERNAME` / `KAGGLE_KEY` are empty strings in Actions. | `research/probe/REPORT.md` (committed by `kaggle-probe` run 47363398647) |
| 2 | **My GitHub token cannot write Actions secrets** (`HTTP 403` on `actions/secrets/public-key`), so I cannot install them. | `gh secret set` output |
| 3 | **Actions logs and artifacts are unreadable** from this sandbox: `results-receiver.actions.githubusercontent.com` and `objects.githubusercontent.com` are not in the egress allowlist. Only `git push` from a runner works — hence every result is committed back to this branch. | egress probe; all `gh run view --log` calls return EOF |
| 4 | The dev sandbox has **2 CPUs / 3 GB**; one full `invsqrt` verification takes ~19 min. Heavy verification belongs in Actions. | measured |

Consequence of 1–2: **no Kaggle download and no Kaggle submission can be performed by me.**
Both need a credential only the account owner can add.

## What I *can* do, and did

The competition **data** (verifiers, `kickmix`, reference submission) is Apache-2.0 and is mirrored on
GitHub. `scripts/fetch_competition_data.sh` pulls it at run time into `work/comp/` (git-ignored).

```
scripts/score_submission.py   local replica of the official Kaggle metric
scripts/analyze_circuit.py    instant offline structural analysis of .kmb/.kmx
```

**The local scorer is validated.** On the host reference submission it reproduces the reference
`invsqrt` cost exactly:

```
baseline invsqrt: 2076774.233715      (script)
ledger ground truth: 2076774.233715   (independent participant ledger)
```

Since the reference scores exactly 1.0 under every salt, a candidate's score is the geometric mean of
`reference_cost / candidate_cost`.

## Leaderboard reality check

Public leaderboard (top 3): Entangled Team **35.26648**, Cat with 2 Qubits 35.03188, Z³C¹oherence 34.38385.

The **score-sorted public Code listing tops out at 33.62344** — every one of the top-10 public notebooks
publishes the *same* three circuits and lands on 33.62. So the notebooks the task points at are a
distillation of one shared public portfolio, and they are ~1.6 points below the target.

Per-task gains behind 33.62 (from independent verified ledgers, cross-checked against the local baselines
`invsqrt 2.0768e6`, `dqi 2.4439e13`, `dfthcsos 3.3556e9`):

| task | cost | gain (×) | share of GM |
|---|---|---|---|
| invsqrt | 1.34e5 | ~15.5 | ~2.49 |
| dqi | 3.6e11 | ~67.5 | ~4.07 |
| dfthcsos | 3.4e8 | ~9.85 | ~2.14 |

geometric mean of those three ≈ **27.9**, which is the classic public portfolio, *not* 33.62 — the top
notebooks have since moved past it. The margin from 33.62 → 35.27 is **+4.8% on the geometric mean**,
i.e. ~+15% on the *product* of the three costs. No single re-shuffle of public members produces that.

## Where the gains can still come from

* **invsqrt** is qubit-dominated (`score = Q × Toffoli-equivalents`). The reference uses Q=260. The best
  public files are Q≈139–200. Published audits report the `x` restore/synthesis path is already tight;
  the lever is *width*, and `+4.8%` GM needs ~15% off one cost only if the other two stay flat.
* **dqi** cost is `R(ε₊)·Q²·T`. Q=889 is the public floor and `Q²` dominates; ε₊ is salt-dependent, so
  a file that draws a failing salt loses ~1% but never enough to matter. T is the only soft lever.
* **dfthcsos** is the *best* lever: it is the smallest gain (9.85×) and is heuristic-model driven
  (`brot`, `R`, `B`, `C`, `J`) plus an ANGLE-circuit Toffoli count. `brot` trades accuracy against the
  Givens Toffoli count directly.

## Next actions

1. Build circuits **from source** — public binaries do not exist on GitHub (checked 14 repos; only
   reference/weak files are published). Vendored Apache-2.0 generators for invsqrt and dqi are available
   (`manwithacat/vqcc-quantum-voodoo` vendors Syed Asad Ali's v12 generators unchanged).
2. Verify every candidate locally at the public salt with `scripts/score_submission.py`.
3. Assemble `submission.zip` and hand the user a one-command submission path once credentials exist.
