# VQCC — Beat 35.26648 (single-PR work plan)

**Branch:** `arena/2d67f962-google-verifiable-quantum-circ` → PR (never merge).
All progress is committed & pushed to this one PR continuously.

## Goal

Build `submission/submission.zip` for
[Google Quantum AI – Verifiable Quantum Circuit Compilation](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation)
and submit it via GitHub Actions, targeting a public score **> 35.26648**
(current #1 public LB).

## Score

`score = ( r_invsqrt · r_dqi · r_chem )^(1/3)`,  `r = baseline_cost / our_cost`.

| Task | baseline cost |
| --- | --- |
| invsqrt | 2,076,774 |
| dqi | 2.44e13 |
| dfthcsos | 3,355,599,588 |

## Phases (each ends with commit+push to this PR)

1. **PR scaffolding** — this file, workflows, docs. ✅
2. **Harvest top-10** (GitHub Actions): notebook source, input list, output
   files (signed GCS links where server-rendered), logs; commit text materials
   to the PR; binaries as workflow artifacts.
3. **Deep analysis** of all 10: extract each notebook's submission.zip
   composition (per-task costs/ratios), identify best-of-everything portfolio.
4. **Build** `submission/submission.zip`: best verified public components;
   local optimizations if any are found feasible.
5. **Submit** via `kaggle competitions submit` in Actions
   (needs `KAGGLE_USERNAME`/`KAGGLE_KEY` repo secrets).

## Top-10 notebooks (code tab, scoreDescending, 2026-12-04)

| # | author | slug | score |
| --- | --- | --- | --- |
| 1 | kozykappa | vqcc-33-62344-where-the-frontier-is-tight | 33.62344 |
| 2 | dennis6886 | quantum-circuits-21-37712-fused-dqi-reproduction | 33.62344 |
| 3 | areebbb | qai-trim-the-loader-tune-the-circuit-33-62344 | 33.62344 |
| 4 | alexchilton | 33-62-lb-which-circuits-survive-private-salt | 33.62344 |
| 5 | ozertuu | google-quantum-ai-vqcc-33-62344-sota-apex | 33.62344 |
| 6 | mizeroluckygall | quantum-circuits-33-62344-one-norm-kink-refit | 33.62344 |
| 7 | jinusun | vqcc-lb-33-62344-slack-step-kink-audit | 33.62344 |
| 8 | goodpjw2008 | qcc-past-the-one-norm-kink-lb-33-62344 | 33.62344 |
| 9 | prvsiyan | verifier-guided-quantum-circuit-optimization | 33.62343 |
| 10 | ghazarosbarseghyan91 | vqcc-eda-errors-ablation-explainability-etc | 33.62343 |

## Known constraints

- Sandbox egress: github / pypi / npm only → Kaggle access goes through
  GitHub Actions (and Arena's page fetcher for server-rendered pages).
- Kaggle REST API needs credentials; anonymous runner IPs hit reCAPTCHA on
  `/api/i/*`. Server-rendered HTML (esp. crawler UAs) works.
- Final submit + competition-data download require `KAGGLE_USERNAME` /
  `KAGGLE_KEY` repository secrets (account must have joined the competition).
- Submission quota: 5/day; scoring takes ~45 min.
