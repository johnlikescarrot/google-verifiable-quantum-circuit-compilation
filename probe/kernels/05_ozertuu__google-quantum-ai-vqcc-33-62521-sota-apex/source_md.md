# Google Quantum AI VQCC 33.62521 SOTA Apex

> **100% Transparent, Offline-Reproducible & Verifier-Checked SOTA Portfolio**  
> Powered by public dataset [`ozertuu/quantum-sim-linalg-cache`](https://www.kaggle.com/datasets/ozertuu/quantum-sim-linalg-cache).

### Portfolio Summary (Public LB: **33.62521**)

| Task | Circuit / Artifact | SHA-256 Prefix | Key Metric | Official Verifier Score |
| :--- | :--- | :--- | :--- | ---: |
| **Chemistry (`dfthcsos`)** | 15 Angle Loaders + Refitted `W` | `738527f3` | $T = 13,108$, $Q = 405$, $\lambda_{\text{eff}} = 46.8615278580$ | **244,258,684.73** |
| **Inverse Sqrt (`invsqrt`)** | 37-Qubit Optimized Circuit | `19ac00a3` | $T_{\text{eq}} = 1,639.42$, $Q = 37$, 200.5M shots | **60,127.79** |
| **DQI (`dqi`)** | 900-Qubit Rewritten DQI (5-salt PASS) | `0af13d33` | $T = 316,113.35$, $Q = 900$, `0` phase errors | **305,026,837,208.25** |

### Progression Milestones
`33.25906` → `33.28959` → `33.29000` → `33.29008` → `33.29012` → `33.29022` → `33.31053` → `33.31065` → `33.31068` → `33.31090` → **33.62521**


---

### Credits & Acknowledgments
- **Chemistry (`dfthcsos`)**: `goodpjw2008` (word-descent & shorter chemistry loaders) and `maoxin123`.
- **Inverse Square Root (`invsqrt`)**: `maoxin123` & `evgendvorkin` (37-qubit `60,658.40` circuit).
- **DQI (`dqi`)**: `tonylica`, `LogicLab`, and `konradbhopenottaken` (`6f292c66`, verified across 5 independent salts).
- **Public Cache**: [`ozertuu/quantum-sim-linalg-cache`](https://www.kaggle.com/datasets/ozertuu/quantum-sim-linalg-cache) — kept public for full community reproducibility.
