# Progress Log (continuous sync to PR #20)

## 2026-12-04 — Infrastructure + analysis complete; builds running

### Done
- Researched competition, metric (docs/metric_reference.py), kickmix (Qualtran), leaderboard, top-10 notebooks.
- Established that Kaggle captcha-blocks ALL anonymous GitHub Actions HTTP access; notebook sources captured
  via the Arena fetch_page renderer (kaggle_downloads/00_INDEX.md). Binary outputs + submission need Kaggle API creds.
- Obtained full competition data (kickmix.so SHA c66b3216, verifiers, sample_submission, FeMoCo) from public
  GitHub mirror maxoubvd/google-quantum-ai.
- Built local scoring pipeline (scripts/score_local.py) mirroring the Kaggle metric; validated invsqrt + dqi scoring.
- Rebuilt Syed Asad Ali v12 portfolio on GitHub Actions (CPython 3.13 + exact kickmix.so):
  - invsqrt.kmb Q46 (321aff83) — exact full-domain proof PASS.
  - dqi.kmb Q889 (7cbe8ecf, 455 MB) — built, exit 0.
  - dfthcsos 15 loaders + submission.npz (6418ec8e) — exact branch proof PASS (4074 Toffolis/pass).
- Identified best-of-breed strategy + dqi J_MIN cutoff optimization lever + multi-salt robustness requirement.

### Running
- build.yml: rebuild syed + tonylica portfolios, score each + best-of combination (full dqi shots, FCIDUMP decompressed).
- evaluate.yml: baseline (sample_submission) costs for reference ratios.
- sweep.yml: dqi J_MIN ∈ {17,18,19,20,22,24} sweep, multi-salt verification, pick lowest-cost robust cutoff.

### Next
- Assemble best-of submission.zip; verify at multiple salts; refine (dqi cutoff, invsqrt/chemistry).
- Submit via Kaggle API (requires KAGGLE_USERNAME / KAGGLE_KEY repo secrets — NOT yet set).

### Key numbers
- Public notebook SOTA: 33.62344 (canonical archive, tight frontier — 0 removable Toffolis).
- LB #1 Entangled Team: 35.26648 (target). LB #2 syed3000 team: 35.03188.
- Public SOTA per-benchmark costs: invsqrt 60,127.79 (Q37); dqi 3.05e11 (Q900); dfthcsos 2.44e8 (Q405).
