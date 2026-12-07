# Per-task breakdown of current best build (Actions run 47801417125, worst-salt GM 33.62502)

| Task | cost | ratio (ref/cost) | qubits | Toffoli | notes |
|---|---:|---:|---:|---:|---|
| invsqrt | 60,127.79 | 34.54 | 36 | 1433 (equiv 1670) | 33 rotations; rotation tuning saves only ~4e-6 |
| dqi | 3.050e11 | 80.12 | 900 | 316,116 | cost ~ R*Q^2*T; 3% fewer qubits = ~6% dqi = ~2% GM |
| dfthcsos | 2.4426e8 | 13.74 | 405 | 12,870 | lambda_eff 46.86, error_1/2 pinned at 0.0199995, E_gap 3.914898 (all constraints tight) |

GM = (34.54 * 80.12 * 13.74)^(1/3) = 33.625. Target >35.49916 from the current 33.62502 build needs about a 1.1767x combined cost-ratio gain (15.02% lower product of task costs); the top public claim of 33.62521 implies essentially the same gap.
Round-5 `(9,105,45)` / `(8,118,45)` compact refits were infeasible (error_1 ~0.09, error_2 ~0.19-0.20 vs 0.020 limit).
dfthcsos has the lowest ratio and all constraints saturated: a gain there must come from lower lambda_eff*T*Q
(different factorization/loader), not from refitting the current one.
