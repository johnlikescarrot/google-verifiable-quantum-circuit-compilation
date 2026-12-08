# Session outcome — 2026-12-08 (branch `arena/87f1c5d7`)

## 1. What was executed

| Item | Result |
| :-- | :-- |
| Top-10 Kaggle code download via Actions | Attempted three times; Kaggle returned **HTTP 429** every time (shared `KAGGLE_API_TOKEN` across parallel sessions). One run's log is preserved in `analysis/RUN_LOG_47982182022.txt` on `diag/run-logs`. |
| Competition essentials (kickmix + verifiers + FCIDUMP) | Downloaded on the runner; only `kickmix.so` survived the run (the essentials fetch is also rate-limited). |
| Compiled-extension introspection | **Complete** — `analysis/KICKMIX_LAB.md` / `.json` dump the full `kickmix` binding surface and the `OperationStatistics` API. |
| Mechanism audit | Complete — `analysis/MECHANISM_AUDIT_2026-12-08.md`. |
| Best-archive submission | Ref **59525614**, status **COMPLETE**, public score **33.6252** (submitted 2026-12-08T04:04Z by the repository pipeline; re-confirmed by the Kaggle probe at 04:51Z). Archive `38c9c78a3a5d…`, 4/4 local salts PASS. |
| Record (`> 35.60678`) | **Not achieved.** No archive in the repository, and no public top-10 artefact, verifies above 33.62521. |

## 2. New facts established this session

1. `kickmix` exposes no Z-basis quantum→classical readout. `hmr(target, output)`
   is an **X-basis** measurement (docstring from the binding: "Measures each
   target qubit in the X basis … and resets"), and `bit_store` writes only
   Python constants into bits with classical controls. Therefore:
   * the dqi syndrome cannot be snapshotted into the free classical bits, so the
     reverse EEA (≈ half of `T = 316 116`) cannot be replaced by
     measurement-based cleanup;
   * a decoder made of free classical logic cannot read quantum data, so the
     `T ≈ 0` route is closed as well.
   Both are documented with the exact binding texts in
   `analysis/MECHANISM_AUDIT_2026-12-08.md`.
2. `OperationStatistics` exposes `num_toffoli_like`, `num_t_like`,
   `num_non_clifford`, `num_z_pow` — the cost model counts exactly the
   `CCX`/`CCZ`/`CSWAP` executed per shot, so "conditioning on a measured bit"
   (already used by the frontier's `del_*` uncomputation) and `Z_POW` policy are
   as documented, with no further slack.
3. Recomputing the shipped `SpinFreeData_V1` over a `(R, B, C, brot)` grid
   confirms the `dfthcsos` frontier `(9, 127, 45, brot=7)` is the
   accuracy-feasible cost optimum: every cheaper shape either lowers `C`/`B`
   (breaking the 20 mHa two-body wall) or lowers `brot` (breaking the recovered
   word table). Reported in the audit note.

## 3. Where the record has to come from

The three remaining paths are research results, not repackaging:

1. **dqi** −16% mean Toffoli at `Q = 900` (4 095 Chien/Forney positions at
   ≈77 Toffolis each; a cheaper GF(2¹²) inverse or a denominator-free phase
   formulation).
2. **dfthcsos** `Λ: 282 → ≈205` at `error_1, error_2 ≤ 0.0199` (the merged
   `lambda` refit path, PR #90) — a better DF-THC factorisation of FeMoCo.
3. **invsqrt** `Q: 36 → 30` at `C ≈ 1670`, or `C → 1400` at `Q = 36`.

Anything claiming `> 35.60678` must be verified by the official verifiers across
salts **and** submitted and polled to `COMPLETE` before the number is recorded.
