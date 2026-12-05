# best/ — files used by the notebook "QCC | Atlas Toolkit + In-Notebook Chemistry Refit"

Both files were already verified with the unchanged official verifiers and submitted to the competition (local GM 28.05956).

| File | What | Origin / credit |
|---|---|---|
| `invsqrt_44q_resolved_angles_090009609ee6.kmb` | Syed Asad Ali's v13 44-qubit invsqrt (`47b31838`, packaged by Ertuğrul Özer in his notebook 28.056) with the 34 non-Clifford rotations **re-solved by the exact phase-margin LP**: 29 angle literals change, every other op is identical. Min phase margin 22,067,537 -> 22,102,972 units, cost 75170.13 vs 75170.62. | Circuit: Syed Asad Ali (Apache-2.0, `SYED_NOTICE.txt`, `SYED_LICENSE.txt`). Angle LP: ours |
| `chem_lera_c44_refit25.npz` | The `submission.npz` of marculera's dataset `marculera/dfthc-c44-build` (8,143,44 table, 14,712-Toffoli loaders) with `W` and `H2_I` refitted at fixed words for 25 minutes by `tools/refit` (lambda_eff 46.92764 -> 46.92495; all gates keep >= 1.5e-9 Ha). The 15 `angle_k_*.kmb` loaders are NOT included: take them from `marculera/dfthc-c44-build` (origin of the table, words and loaders). | Table, words, loaders: Lera (marculera), Apache-2.0, `MARCULERA_NOTICE.txt`, `MARCULERA_LICENSE.txt`. Refit: ours, method after prvsiyan |

Lineage (Apache-2.0 section 4): keep the NOTICE files with any redistribution of these files, and name `marculera/dfthc-c44-build` as the origin of the chemistry table.
