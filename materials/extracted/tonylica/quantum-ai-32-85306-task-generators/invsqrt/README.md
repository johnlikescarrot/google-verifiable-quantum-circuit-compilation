# Invsqrt generator for 32.85306

From this directory, point `PYTHONPATH` at the competition Kickmix SDK and choose a writable output file. The release build uses Python's standard library and Kickmix. Inputs resolve relative to `build.py`.

```bash
PYTHONPATH=../runtime/kickmix python -B build.py /kaggle/working/invsqrt.kmb
```

The CLI checks SHA-256 before writing. The expected result is 216,408 bytes, 24,387 instructions and 39 qubits, with SHA-256 `68eb8c13ebc75c5e443ed5a8c6357c2c77e6676c499ed1324108bf025faf1489`. For circuit edits, `build_circuit()` returns the Kickmix circuit before the release checksum check.

| Source | Role in the build |
| --- | --- |
| `base_v90.kmx` | Editable assembly recovered from the published v90 Invsqrt program. It includes the register declaration, arithmetic and cleanup. Reassembly reproduces v90 exactly. [v90 dataset](https://www.kaggle.com/datasets/tonylica/quantumai-latest/versions/90) |
| `divider.py`, `angles.json` | Port of Geremie Yeo's v50 divider rewrite with the original fitted exponents. It moves a rotation into the even remainder, reinstates the low carry in both directions and updates the leftover bit. A reversed gate sequence locates the undo point found by the original state search. [v50 checkpoint](https://www.kaggle.com/datasets/yeoyunsianggeremie/google-quantum-ai-checkpoints/versions/50) |
| `carry.py`, `lend29.py` | The carry schedule was reconstructed by comparing v90 and v220. It borrows q29 for the carry chain and restores it after measurement cleanup. Jack's original transplant code binds the surrounding gates and measurement bits. Applied alone, it reproduces v220 exactly. [v220 dataset](https://www.kaggle.com/datasets/jackvd/quantum-ai-bests/versions/220) |
| `build.py` | The local phase repair was recovered from the merged gate sequence. It saves the q38 measurement in b1800, clears b100, applies four controlled-Z gates immediately and applies the fifth when the q29 product is available. |

The included v50 generator can independently rediscover the divider's undo point across all 3,133,452 legal inputs. Its portability edits use a local simulator import and keep reference arrays in memory. To reproduce the v50 intermediate with NumPy 2 installed, run the following from this directory.

```bash
python -B v50/apply_best.py base_v90.kmx /kaggle/working/v50.kmx angles.json
```
