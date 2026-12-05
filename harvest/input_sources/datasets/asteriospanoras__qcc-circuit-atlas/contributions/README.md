# Contributions: our own public results

Everything here was first published in a public version of one of our notebooks (linked). Each item has a README with
what it is, the exact gain, how it was verified, where it was first public and the credits of the file it builds on;
`index.json` has the same as data (paths relative to the dataset root), and `receipts/` holds the official-verifier
receipts. The circuit and factorization files are in the atlas store (`kmx/invsqrt/`, `factorizations/`), so they
are listed once in `circuits.csv` like every other public file.

| Task | Contribution | File | Gain | First public |
|---|---|---|---|---|
| invsqrt | [Splice of public 62-qubit circuits](invsqrt/README.md) | `9c708f7b9abc` | -0.196 % cost | [LB 25.367 \| Verified Portfolio + DQI Readout Fix](https://www.kaggle.com/code/asteriospanoras/lb-25-367-verified-portfolio-dqi-readout-fix) version 4 |
| invsqrt | [Dead-write fix (CCX -> HMR + CZ)](invsqrt/README.md) | `e46d90c36d1b` | -0.0584 % cost | [QCC 27.30 \| Public Frontier + Free CZ Fix in invsq](https://www.kaggle.com/code/asteriospanoras/qcc-27-30-public-frontier-free-cz-fix-in-invsq) version 5 |
| DQI | [Readout-window transplant](dqi/README.md) | `245527f68413` | -48 Toffolis per shot | [LB 25.367 \| Verified Portfolio + DQI Readout Fix](https://www.kaggle.com/code/asteriospanoras/lb-25-367-verified-portfolio-dqi-readout-fix) version 1 |
| chemistry | [Refit of W, H2_I](chemistry_refits/README.md) | `2913ca130f71` | lambda_eff -4.24e-04 (-0.00090 % cost) | [QCC 27.3122 \| Frontier + Finer Chemistry Refit](https://www.kaggle.com/code/asteriospanoras/qcc-27-3122-frontier-finer-chemistry-refit) version 2 |
| chemistry | [Refit of W, H2_I](chemistry_refits/README.md) | `54bc3e71807e` | lambda_eff -3.14e-05 (-0.00007 % cost) | [QCC 27.3122 \| Frontier + Finer Chemistry Refit](https://www.kaggle.com/code/asteriospanoras/qcc-27-3122-frontier-finer-chemistry-refit) version 4 |
| chemistry | [Refit of W, H2_I](chemistry_refits/README.md) | `5a75386681c8` | lambda_eff -1.45e-05 (-0.00003 % cost) | [QCC 27.3122 \| Frontier + Finer Chemistry Refit](https://www.kaggle.com/code/asteriospanoras/qcc-27-3122-frontier-finer-chemistry-refit) version 5 |

```python
import sys; sys.path.insert(0, "/kaggle/input/qcc-circuit-atlas/tools")
import atlas_io as A
c = A.contribution("invsqrt_dead_write_fix"); print(c["official"], A.resolve(c["path"]))
```
