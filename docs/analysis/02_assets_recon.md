# Asset reconnaissance (credential-free, 2026-12-04)

## Local environment (ready)
- Python venv `.venv` with **kickmix 1.0.0** (PyPI cp311 .so), numpy 2.4.6, scipy 1.17.1.
- kickmix gives circuit build + classical simulation primitives. It does NOT ship the competition
  task verifiers or reference circuits (those are Kaggle competition data only).

## Community GitHub repos cloned to local_scratch/repos/ (gitignored)
| Repo | Size | Useful contents |
|---|---|---|
| allu0786ansari/Google-Quantum-AI---Verifiable-Quantum-Circuit-Compilation | 30M | `docs/02_verifiers_findings.md` (full cost model), `results/*_full_verify.json`, submission notebook building from ahoirg dataset. Frontier era 24.49/24.94 (older). |
| zikuanqi/google-verifiable-quantum-circuit-compilation | 8.7M | docs + arXiv PDF, kernels, scripts, src. No committed verifiers/circuits. |
| Inzainos/quantum-circuit-compilation | 127M | active chemistry effort; `data/invsqrt-sweep/invsqrt-public-v34.kmx`; v5 audit reports. Team score ~4.9 (different approach). |
| quantumlib/Qualtran (sparse: kickmix) | small | kickmix simulator source + testdata .kmx. No task verifiers. |

## Where the strong assets live (require Kaggle auth)
- **33.62344 frontier submission.zip (151 MB, 18 members)**: ozertuu/google-quantum-ai-vqcc-33-62344-sota-apex V106 notebook OUTPUT; forked by kozykappa, areebbb, alexchilton, etc.
- **Competition data** (verifiers/, reference circuits, FeMoCo tensors, sample_submission): Kaggle competition download.
- **ahoirg/qcc-reproducible-circuit-assets** and **heliosli/qcc-circuits-live** Kaggle datasets: older frontier circuit assets.
- Top-10 notebook outputs (variants: Fused DQI, One-Norm Kink Refit, Chemistry Refit, Hybrid V36).

## Conclusion
Credential-free prep is complete (environment + cost model + recon). The verifiers, frontier
circuits, competition data, and submission ALL require Kaggle API credentials, which are NOT
present in repository secrets (confirmed by workflow run 47363531813 and prior-session probes).
**Blocking input needed: repository secrets KAGGLE_USERNAME + KAGGLE_KEY.**
