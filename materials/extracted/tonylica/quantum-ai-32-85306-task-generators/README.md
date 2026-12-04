# Quantum AI 32.85306 task generators

Build the three tasks independently or recreate the submission using the editable sources in this dataset. Each build checks its outputs against the SHA-256 hashes of the 32.85306 release. The build can run offline.

Use CPython 3.13 on x86-64 Linux with NumPy installed. The dataset includes the matching Kickmix compiler. Allow 3 GiB of writable disk for the full build, including DQI assembly and the resulting ZIP. Run commands from the directory containing `generate.py` and choose a new, writable output path. On Kaggle, use a path under `/kaggle/working`.

```bash
python generate.py all --output build
```

The result is `build/submission.zip` plus the 18 individual files. The ZIP uses deterministic compression and timestamps. The reference hashes in `expected_sha256.json` identify the scientific contents.

| Build one task | Outputs |
| --- | --- |
| `python generate.py invsqrt --output build-inv` | `invsqrt.kmb` |
| `python generate.py dqi --output build-dqi` | `dqi.kmb` |
| `python generate.py chemistry --output build-chem` | 15 ANGLE circuits and `submission.npz` in `dfthcsos/` |

The task directories document the editable inputs, the build steps and which parts were recovered from released circuits. The coefficient data preserves the selected Chemistry fit. The release score identifies the original package. The generator verifies file identity.
