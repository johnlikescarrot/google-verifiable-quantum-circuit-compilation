# Our chemistry refits (W, H2_I at fixed angle words)

Three public outputs of [QCC 27.3122 | Frontier + Finer Chemistry Refit](https://www.kaggle.com/code/asteriospanoras/qcc-27-3122-frontier-finer-chemistry-refit). Each file is the
base file with **only `W` and `H2_I` changed** (U, H1_I, Hsym_lower, tree_edges and angle_words are byte-identical), so
the base file's 15 loader circuits stay valid. Made with `tools/refit` (GRG, our numpy port of prvsiyan's
`refit_grg.py`). The files are in the atlas store: `factorizations/<sha12>.npz`.

| File | Base | lambda_eff base | lambda_eff ours | change | error_1 | error_2 | E_gap | official chem score | notebook version (output UTC) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| `2913ca130f71` | `3f864a7aeaa4` | 46.90701390 | **46.90658951** | -4.24e-04 | 0.019999998000 | 0.019999998499 | 3.9148980015 | 294,988,786.87 | v2 (2026-11-14) |
| `54bc3e71807e` | `e52b7cddcecc` | 46.90589415 | **46.90586278** | -3.14e-05 | 0.019999998000 | 0.019999998500 | 3.9148980015 | 294,984,216.56 | v4 (2026-11-14) |
| `5a75386681c8` | `f4f2db444dd4` | 46.90566055 | **46.90564601** | -1.45e-05 | 0.019999998000 | 0.019999998510 | 3.9148980015 | 294,982,853.36 | v5 (2026-11-14) |

Metrics: `python -m refit eval FILE` (the verifier's own math; equal to the official receipts to the last digit).
Gates: error_1 < 0.02, error_2 < 0.02, E_gap > 3.914898 (all with >= 1e-9 slack). The official chemistry score is
lambda_eff x Toffoli x qubits (14,728 x 427 with these loaders), so the cost falls in proportion to lambda_eff.
Machine-readable: `refits.csv`, `../index.json`. Receipts: `../receipts/`.

Credits: maoxin123 (v27 table, coded words and loaders), Atakan Aldemir (base weights `e52b7cdd`, `f4f2db44`),
Heliosli, prvsiyan (refit method, Apache-2.0), Lera (marculera) and the DF-THC authors they credit.
