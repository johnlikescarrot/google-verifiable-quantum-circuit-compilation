# Google Quantum AI - Verifiable Quantum Circuit Compilation (`submission.zip` > 35.26648)

Branch: `arena/6657a519-google-verifiable-quantum-circ`

## Pipeline Overview
1. **GitHub Actions Kaggle Collection & Submission Bridge** (`.github/workflows/kaggle_pipeline_6657a519.yml`):
   - Downloads the competition dataset (`verifiers/`, `sample_submission/`, `verifiable_circuit_compilation.pdf`) and starter kit.
   - Queries Kaggle for the top 10 highest-scoring code submissions (`competitionId=161954`, `sortBy=scoreDescending`, `excludeNonAccessedDatasources=true`) and downloads ALL notebooks, outputs, logs, metadata, and referenced input datasets/kernels.
   - Uploads collected materials as GitHub Release assets (tagged `vqcc-6657a519-cache`) so the workspace can download and inspect all materials directly via `gh release download` without bloating Git history.
   - Supports automated Kaggle verification and competition submission (`submit` mode) using repository secrets.
2. **In-Depth Multi-Benchmark Analysis & Circuit Synthesis**:
   - **Benchmark I (`invsqrt`)**: Phase kickback / polynomial-Newton / deferred phase repair optimization.
   - **Benchmark II (`dqi`)**: Reversible Reed–Solomon `RS(4095, 4025)` over `GF(2^12)` syndrome / Chien / Forney / Berlekamp-Massey / Schur CF & measurement-based uncomputation optimization.
   - **Benchmark III (`dfthcsos`)**: FeMoCo Hamiltonian block encoding co-optimization (factorization rank/copies/one-norm $\lambda_{\text{eff}}$, Givens tree, and batched QROM `angle_k_*` circuits).

## Continuous Progress Log
- [x] Initialized branch & continuous synchronization PR (DO NOT MERGE).
- [ ] Triggered GitHub Actions top-10 source & competition verifier collection.
- [ ] Analyzed all 10 top-scoring notebooks, input/output datasets, logs, and competition verifiers.
- [ ] Built and locally verified new SOTA circuits exceeding 35.26648.
- [ ] Submitted `submission.zip` to Kaggle competition and verified leaderboard score.
