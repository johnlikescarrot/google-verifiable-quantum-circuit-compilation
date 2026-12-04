# VQCC Competition Plan & Progress Log

Competition: [Google Quantum AI - Verifiable Quantum Circuit Compilation](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation)

**Goal:** build `submission.zip` scoring **> 35.26648** (current #1 public LB) and submit it via GitHub Actions.
**Constraint:** all progress continuously synced to the same PR; PR must NEVER be merged.

## Competition facts
- Score = geometric mean over 3 tasks of `baseline_cost / our_cost`:
  - `invsqrt`: cost = Q x C, C = Toffolis + T/4 (baseline ~2,076,774)
  - `dqi`: cost = R(eps+) x Q^2 x T (baseline ~2.44e13)
  - `dfthcsos`: cost = lambda_eff x T x Q (baseline ~3.356e9); ANGLE circuits must be <= 128 qubits
- Submission zip: `invsqrt.kmb|.kmx`, `dqi.kmb|.kmx`, `dfthcsos/angle_k_{0..n-1}.kmb|.kmx` + `dfthcsos/submission.npz` (U, W, H2_I, H1_I, Hsym_lower, tree_edges)
- Verifiers fuzz-test with salted-hash-seeded inputs (Fiat-Shamir): no overfitting possible; circuits must be genuinely correct.
- Scoring takes ~45 min per submission; 5 submissions/day limit.
- kickmix library: https://github.com/quantumlib/Qualtran/tree/main/kickmix (pip: `kickmix`)

## Leaderboard snapshot (2026-12-04)
| Rank | Team | Score |
|---|---|---|
| 1 | Entangled Team | 35.26648 |
| 2 | Cat with 2 Qubits | 35.03188 |
| 3 | Z3C1oherence | 34.38385 |
| 4 | Md Boktiar Mahbub Murad | 34.16254 |
| 5 | Quinn Gao | 34.14833 |

Top public notebooks (scoreDescending, all ~33.62344): see `docs/analysis/00_top_notebooks.md`.

## Strategy
1. **Download via GitHub Actions** (sandbox has no kaggle.com access; Actions runners do):
   top-10 kernels by score (source + metadata + outputs + logs), competition data (verifiers,
   baselines, sample submission), leaderboard, our submission history, referenced datasets.
2. **Analyze** all downloaded materials locally; extract per-task circuits from notebook outputs.
3. **Verify** candidate circuits locally with official verifiers + kickmix.
4. **Mix best per-task components** (score is geometric mean => best-of-each dominates any single notebook).
5. **Optimize further** to close the 33.62 -> 35.27+ gap (~4.9% overall): targeted improvements
   (dfthcsos one-norm/lambda_eff refit, dqi decoder, invsqrt phasing) guided by local verification.
6. **Submit via GitHub Actions**, poll score, iterate. Never merge the PR.

## BLOCKER (action required from repo owner)
Kaggle API credentials are **not** present in repository secrets. Confirmed by workflow run
47363531813 ("No Kaggle credentials found") and prior-session probes. GitHub Actions runners
have full internet and CAN push results back to this PR (verified), but every Kaggle operation
(download top-10 kernel outputs, competition data/verifiers, and submit) needs authentication.

**Add these repository secrets** (GitHub → Settings → Secrets and variables → Actions):
- `KAGGLE_USERNAME` — your Kaggle username
- `KAGGLE_KEY` — the API key from https://www.kaggle.com/settings/api ("Create New Token" downloads kaggle.json)
(Alternatively a single secret `KAGGLE_JSON` containing the full kaggle.json contents.)
You must also have accepted the competition rules on Kaggle (Join Competition).
Once added, re-run the "Kaggle download bridge" workflow (or push a change to triggers/download.json).

## Progress log
- [x] 2026-12-04: Repo scaffold, workflows, PR #15 opened.
- [x] Local verification environment ready: kickmix 1.0.0 + numpy + scipy in .venv.
- [x] Cost model + verifier behavior documented (docs/analysis/01_cost_model.md).
- [x] Community repo recon (docs/analysis/02_assets_recon.md); frontier composition understood.
- [x] Download workflow run #1 attempted → blocked on missing Kaggle credentials (synced to PR).
- [ ] Kaggle credentials added → download top-10 kernels + competition data.
- [ ] Extract & locally verify best per-task circuits.
- [ ] Best-of mix submission (~33.62) then optimize to > 35.26648.
- [ ] Final submission > 35.26648.
