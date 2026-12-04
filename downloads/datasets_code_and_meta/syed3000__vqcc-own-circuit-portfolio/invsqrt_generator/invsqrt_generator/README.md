# Build the 43-qubit inverse square root circuit

Syed Asad Ali’s compiler starts with the 12-bit root and 25-bit divider workspace. The program builds the native gates for the root, numerator, divider, phase rotation and cleanup. It then replays the owner’s selected circuit optimizations in order. Run from a fresh destination with CPython, NumPy, SciPy and the competition’s `kickmix` Python module.

```sh
python -B build.py --out /path/to/new-directory
```

The output includes `invsqrt.kmb` and `build_receipt.json`. The receipt records SHA-256 for the generated intermediates and the final binary. The source package contains fitted numerical inputs and four selected local window rewrites. The initial arithmetic and every predecessor circuit used by a later pass are generated during this run.

| Stage | Generated binary | Inputs and changes |
| --- | --- | --- |
| Original Q43 | `38a1ccdc78e0` | `syed_source.zip` contains the owner’s 30-stage compiler, arithmetic tables, numeric witnesses, native packing code and one 45-operation arithmetic macro. `prepare.py` relocates the historical inputs and writes an audit of obsolete comparison-only dependencies. |
| Stack-4 with refitted angles | `fd12a9f4c195` | `owner_lineage.py` applies the selected four local rewrites, the parity payment and the integer rotation fit from Stack-4. The first three stages also have independent hash checks. |
| F13 | `3671564e` | F01–F04, F12 and F13 use the owner’s phase fits, encoded ring walk and cleanup transformations. `lineage/origins.json` gives the archived origin of the compiler inputs. |
| F16+ | `b9f7d2700bb8` | F15 combines two cubic phase predicates. F16 schedules the carry work. F16+ retains a helper across a measurement. |
| Final | `70fe5f79d56b` | `finish_f16.py` applies the majority cut, early phase payments, forward and inverse normalization, three conditional cleanup passes and two growing-width coefficient accumulators. Each pass has a separate digest. |

Full default-salt Rust Kickmix measured **72,440.3509518131** with 43 qubits, 34 generic rotations and 1,436.0941 mean Toffolis. Input restoration, clean scratch and phase tolerance passed on all 200,540,928 shots. The worst error-to-tolerance ratio was 0.9969164 at input 13,994. The compiled SHA-256 is `70fe5f79d56bd48cd8fc9602757a0520b4d11859967627906cccb3dec25b7692`.

The original credits are in `NOTICE` and in the historical sources. The package includes the selected fitted parameters and search results for deterministic circuit generation. Repeating the search that first discovered each parameter is optional.
