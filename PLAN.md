# VQCC — Verifiable Quantum Circuit Compilation: Agent Plan

## Goal
Build `submission.zip` scoring **> 35.26648** (current public LB #1, "Entangled Team") for
Kaggle competition `google-verifiable-quantum-circuit-compilation` (id 161954), and submit it.

## Score
`Score = geomean_b( baseline_cost_b / cost_b )` over 3 benchmarks:
- `invsqrt`  (Fusion): cost = Q x C, C = Toffolis + T/4.  n_p = 10.
- `dqi`      (Comb. opt.): cost = R(eps+) x Q^2 x T, R(eps)=ln2 - ln(1/2+2eps). RS(4095,4025) GF(2^12).
- `dfthcsos` (Chemistry): cost = lambda_eff x T x Q, lambda_eff = Egap(2*Lambda - Egap). FeMoCo76o113e.
  ANGLE circuits must be <= 128 qubits. submission.npz holds U,W,H2_I,H1_I,Hsym_lower,tree_edges.

## Current state (researched 2026-12-04)
- Public notebook SOTA plateau: **33.62344** (top ~8 notebooks all tie).
- LB #1 = 35.26648 (private notebooks). Target: beat it (~+4.9% over public SOTA).
- Kaggle API secrets (KAGGLE_USERNAME/KAGGLE_KEY) are **NOT** configured in repo Actions secrets
  (confirmed by probe). Public notebook SOURCE + OUTPUT files are downloadable without auth via
  Kaggle web endpoints (kernels/scriptcontent, kaggleusercontent.com). Competition DATA (verifiers,
  kickmix.so, benchmarks) requires auth + rules acceptance.
- kickmix C++/pybind11 source is public: github.com/quantumlib/Qualtran/tree/main/kickmix (buildable).

## Steps
1. [x] Research competition, metric, kickmix, leaderboard, top notebooks.
2. [ ] GitHub Actions workflow: download top-10 scoring notebooks (source .ipynb, output files incl.
       submission.zip, logs, input list, metadata) WITHOUT auth; commit small files to PR, large as artifacts.
3. [ ] In-depth analysis of all 10 notebooks: extract per-benchmark costs, optimization techniques,
       identify the frontier and where improvements are possible.
4. [ ] Build kickmix from source; reconstruct/obtain verifiers; set up local cost evaluation.
5. [ ] Optimize each benchmark beyond public SOTA; assemble submission.zip; verify locally.
6. [ ] Submit via GitHub Actions + Kaggle API (requires KAGGLE credentials as repo secrets).
7. [ ] Keep ALL progress synced to this PR. NEVER merge.

## Constraints
- Sandbox egress: github.com, pypi.org, npmjs only. Kaggle reachable via fetch_page tool + GH Actions runners.
- GitHub per-file limit 100 MB; submission.zip ~151 MB -> store as Release asset / Actions artifact, hash in PR.
- Work ONLY on branch arena/100778a2-google-verifiable-quantum-circ. Never merge the PR.
