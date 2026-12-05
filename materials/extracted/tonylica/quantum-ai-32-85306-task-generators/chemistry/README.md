# Chemistry generator for 32.85306

From this directory, build with Python 3.13, NumPy and the pinned Linux competition SDK. Use a writable output directory. The command creates it if needed and writes the fifteen `angle_k_*.kmb` files and `submission.npz` directly inside it.

```bash
export PYTHONPATH="$(cd ../runtime/kickmix && pwd)"
python build.py ./out
(cd out && sha256sum -c ../SHA256SUMS)
```

The builder resolves its inputs relative to `build.py` and works offline. For a separate SDK installation, set `PYTHONPATH` to the directory containing the competition `kickmix.so`. The builder checks its SHA-256. The released files were reproduced with Python 3.13.6 and NumPy 2.5.4.

## Loader sources

Edit `loaders_kmx/angle_k_N.kmx` to change the gates or register declarations for loader N. The builder assembles each source with Kickmix.

| Loader indices | Source level |
| --- | --- |
| 0, 1, 2, 3, 8, 9, 10, 11, 12 | Original KMX from `chem/loaders_kmx` in the [ThemBones milestone generators v2](https://www.kaggle.com/datasets/danishlynxthembones/vqcc-thembones-milestone-generators/versions/2). |
| 4, 5, 6, 7, 13, 14 | Editable KMX disassembled from the six compiled replacements distributed in the [Almond Labs notebook](https://www.kaggle.com/code/almondlabs/almond-labs-qcc-31-69054-demonstrable-advantage). |

## Numerical inputs

Each array has a decimal text file in `parameters/`. Three-dimensional arrays use one row per (pool, leaf) pair in C order, with the last index across columns. Indices start at zero.

| File stem | NPZ shape | Type | Input |
| --- | --- | --- | --- |
| `H1_I` | scalar | float32 | ThemBones assembly table |
| `Hsym_lower` | (2926,) | float32 | ThemBones assembly table |
| `U` | (9, 127, 76) | float64 | ThemBones assembly table |
| `tree_edges` | (75, 2) | int64 | ThemBones assembly table |
| `angle_words` | (1219, 75) | int64 | ThemBones assembly table, before Almond edits |
| `W` | (9, 127, 46) | float64 | Almond's released fitted weights |
| `H2_I` | (9, 46) | float64 | Almond's released fitted weights |

The five ThemBones inputs come from `chem/table/asm_words.npz`. The two fitted arrays and the 409 overrides in `angle_word_edits.tsv` come from the Almond notebook's parameter assembly cell. Each override gives a row, column and replacement seven-bit word. To change an overridden cell, edit its replacement value. Changes to angle words may also require changes to the corresponding loader circuits.

On each build, the script reads the numerical inputs, applies the overrides, and serializes seven little-endian NPY arrays into a timestamp-fixed, uncompressed ZIP in filename order. The reconstruction starts from the released fit coefficients and circuit instructions. `SHA256SUMS` records the expected outputs for the distributed inputs.

All 16 rebuilt files matched the 32.85306 reference byte for byte. The original local Chemistry verifier passed its default 78,016 shots with 405 task qubits, 13,430 Toffolis and cost 255,214,794.20557788.
