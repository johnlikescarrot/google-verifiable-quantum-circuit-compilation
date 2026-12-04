# VQCC v23: verified three-task portfolio

Files for version 23 of the notebook
[Quantum AI - DF-THC Group Compression](https://www.kaggle.com/code/ahmedberatozer/quantum-ai-df-thc-group-compression).
The notebook finds every file by its SHA-256 (`pins.json`) and reruns the unmodified official verifiers.
The starting point is maoxin123's [LB 24.94](https://www.kaggle.com/code/maoxin123/lb-24-94-chem-weight-refit-on-syed-loaders) with Atakan Aldemir's [17-product DQI file](https://www.kaggle.com/code/atakanaldemir/qcc-17-product-dqi-reuse-at-892-qubits); each task carries one small exact change.

| Task | File | Ratio (salt `notebook-verification`) |
|---|---|---:|
| invsqrt | `invsqrt.kmb`: [yoyobar](https://www.kaggle.com/code/yoyobar/lb-22-99-invsqrt-101-62-qubits)'s `c17971af` with one phase block moved to free gates. | 21.2469 |
| dqi | `dqi.kmb.xz`: Atakan Aldemir's 17 product reuses with [MAIDANG](https://www.kaggle.com/code/daifanhao/lb-24-94096-c44-and-exact-dqi-product-reuse)'s four chains rebuilt on them. | 65.2151 |
| dfthcsos | `dfthcsos/`: [Syed Asad Ali](https://www.kaggle.com/code/syed3000/vqcc-own-circuit-portfolio-notebook)'s (8, 143, 44) table and loaders, maoxin123's weights refit further. | 11.1978 |

Geometric mean in our local run: **24.9416**.

`*_verify.json` hold the official verifier records of these exact files. `angle_circuits_proof.json` is our exact proof of the fifteen angle circuits on these words. `edits/` holds the recipes and proofs of our changes to invsqrt and DQI. Their `apply.py` scripts still carry the paths of our machine and need a base file; the output SHA-256 is in `pins.json`. `CREDITS.md` names every upstream author.
