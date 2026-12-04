# Why we do not scrape Kaggle directly

The task asks for the top-scoring public notebooks of

    https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/code
        ?competitionId=161954&sortBy=scoreDescending&excludeNonAccessedDatasources=true

and for a `submission.zip` uploaded back to the competition.  Both actions need
Kaggle.  Measured facts about the two environments we have:

| environment | kaggle.com page GET | `/api/v1/...` | credentials |
|---|---|---|---|
| agent sandbox (this machine) | blocked by egress proxy (`000`) | blocked | none |
| GitHub Actions `ubuntu-24.04` | 200 (HTML) | **401 Unauthenticated**; internal RPC returns a **reCAPTCHA challenge page** | none (no repository secrets) |

So:

* `kaggle kernels list/output/pull` and `kaggle competitions submit` both need
  `KAGGLE_USERNAME` + `KAGGLE_KEY` (or a `KGAT_` token).  The repository has no
  such secret and the platform does not expose one to the agent.
* Anonymous scraping is explicitly defeated by Kaggle's bot protection, and
  automating around it would breach Kaggle's terms.

**What we do instead.** Every circuit that matters is public domain (Apache-2.0
/ CC0) and is mirrored on GitHub together with its provenance.  The agent
harvests the mirrors, re-verifies every member with the *official* verifiers,
and assembles submissions from the strongest verified members.  See
`docs/SOURCES.md` and `data/assets/inventory.json`.

To actually upload, a repository secret with Kaggle credentials must be added by
the human owner (then `scripts/kaggle_submit.py` works from Actions); the
workflow for that is already in place and inert until the secret exists.
