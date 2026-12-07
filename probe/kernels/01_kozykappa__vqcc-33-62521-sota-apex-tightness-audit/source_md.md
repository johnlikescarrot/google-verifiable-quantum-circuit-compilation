# VQCC 33.62521 | SOTA Apex + Tightness Audit (credited fork)

**A credited fork** of *Google Quantum AI VQCC 33.62521 SOTA Apex* by **ozertuu**. The staged files (invsqrt `19ac00a3`, DQI `0af13d33`, chemistry `738527f3`), their SHA checks, the official chemistry verification and `submission.zip` are **unchanged**, so this notebook scores the parent's 33.62521.

**What moved since 33.62347:**
* **Chemistry:** 3,224 Toffolis per pass (one fewer than the 3,225 measured below), 12,870 per block, cost **244,258,684.73** after the latest weight refit (both errors at 19.99999996 mHa; 307.2 cheaper than the first 3,224-Toffoli refit at 244,258,991.93).
* **DQI:** a new draw, `0af13d33`.

**What this fork changes:**
* **Lean:** the dashboard figure is removed.
* **Exhaustive Toffoli audit** of invsqrt `19ac00a3` over all 3,133,452 inputs and two measurement seeds, plus a rotation minimax check (report only).
* A final SHA-256 check stops the run with an error if `submission.zip` changed after the parent's cell wrote it.

## Where the frontier was tight (measured by kozykappa on the 33.62341 to 33.62347 files)
* **Chemistry loaders: 0 of 3,225 Toffolis locally removable.** All 15 loaders simulated on all 1,219 addresses, forward and reverse, as the verifier runs them. The cut to 3,224 needed loader re-synthesis, not local cleanup.
* **Weights:** nine tight-margin refits all came out 2.3 to 18.7 cost units worse; C = 44 or 43 breaks 20 mHa.
* **invsqrt `19ac00a3`:** 1,762 Toffoli gates, 1,433.25 run per shot, 48 never run, nothing else removable; rotation minimax leaves about 0.00014.
* **Re-draws:** an invsqrt CX swap scored 33.62343 against 33.62344 on the board. On the DQI, one extra failed shot costs about 0.05, so DQI re-draws are a lottery with a large downside.

**Inputs:** the competition data and `ozertuu/quantum-sim-linalg-cache` (the same as the parent).


---

## Parent notebook description (ozertuu's original text)

### Google Quantum AI VQCC 33.62521 SOTA Apex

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


---

## Added in this fork: audit of the invsqrt (report only, submission.zip unchanged)


---

### This fork
The lean cleanup, the tightness findings and the report-only audit are this fork's additions, by **kozykappa**. Every circuit and the portfolio belong to **ozertuu** (this notebook and `ozertuu/quantum-sim-linalg-cache`) and the upstream authors: Syed Asad Ali (original builder), Aaron Flouro (invsqrt `19ac00a3` and the shorter chemistry loaders), Elias T.-H. Shieh (deferred phase repair), maoxin123, goodpjw2008 (loaders, refits, DQI draws), evgendvorkin, tonylica, LogicLab and konradbhopenottaken / The Loose Goose (DQI). Apache-2.0.
