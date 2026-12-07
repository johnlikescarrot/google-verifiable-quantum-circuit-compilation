# Google Quantum AI | Short Loader and Exact Refit

| Portfolio | Score | Evidence |
|---|---:|---|
| Ozertuu V110 | 33.62519 | Earlier reported public result |
| goodpjw2008 V8 | 33.62521 | Public result reported by the attached source |
| Our V17 | 33.62521 | Reproduction target |

Run on CPU with the competition and both datasets attached.

- [Competition data](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/data)
- [Aaron Flouro’s bundle](https://www.kaggle.com/datasets/aaronflouro/vqcc-33-62172-bundle)
- [Konrad’s DQI dataset](https://www.kaggle.com/datasets/konradbhopenottaken/qcc-light-mu-selector-dqi)

The build finds these files by size and SHA-256. The previous Ozertuu ZIP and private dataset can be detached from this draft.

---

## What moved the score

The source reports 238 Toffolis per pass for maoxin123’s loader 11, down from 239, with the same angle words. The chemistry sequence uses the loaders twice, so the full count drops from 12,872 to 12,870. At fixed coefficients and other task costs, multiplying 33.62347 by the cube root of 12,872 divided by 12,870 gives approximately **33.62521**.

The previous blend search hit the energy-gap floor and the reconstruction-error limits. This build restores the published fitted weights exactly. The coefficient delta represents a bitwise XOR applied to the pinned parent arrays. For example, a parent bit pattern ending in 0101 combined with a mask ending in 0011 gives 0110. The recovered arrays and loader replacement are checked against the source SHA-256 values.

---

## Verify and export

The chemistry check compares the fit with Aaron Flouro’s weights on the same loaders. The inverse-square-root and DQI checks evaluate the rebuilt circuits. The geometric mean below is calculated from the local verifier costs. Kaggle confirms the public score separately.

The final ZIP must contain exactly 18 files. Every member read back from the ZIP must match the file that went into the verifier run. The receipt includes the verifier reports and archive hash.

---

## Credits & References

**Syed Asad Ali** is the original builder of the inverse-square-root generator, the DQI decoder generator and the chemistry loader compiler that every circuit below descends from ([VQCC own circuit portfolio](https://www.kaggle.com/datasets/syed3000/vqcc-own-circuit-portfolio), Apache-2.0). His NOTICE asks for that acknowledgement first, and it is carried here. Thank you to everyone whose work this notebook submits:

| part | authors | source |
|---|---|---|
| invsqrt `19ac00a3` (36 qubits) | **Aaron Flouro**'s team (their "Win A" CCZ fold), on **Elias T.-H. Shieh**'s deferred phase repair and second pass, on **maoxin123**'s 36-qubit `c52e0b94`; upstream **Syed Asad Ali**, **Team ThemBones**, **Rithvik Redrouthu**, **varianceofx**, **evgendvorkin** | [Pushing the limits bundle (Apache-2.0)](https://www.kaggle.com/code/aaronflouro/pushing-the-limits-bundle-apache-2-0), dataset `aaronflouro/vqcc-33-62172-bundle` |
| chemistry table and loaders 0 to 10 and 12 to 14 | **Aaron Flouro**'s team: their own table (ThemBones-lineage parent) and loaders. Per their NOTICE, the loaders re-implement the dead-word block synthesis of our first notebook and extend it. | the same dataset |
| loader 11 `f4c95d1e` (since version 8: 238 instead of 239 Toffolis per pass, the same angle words; 3,224 per pass in all) | **maoxin123**, [QCC 33.625 \| 3,224-CCX Chemistry Loader](https://www.kaggle.com/code/maoxin123/qcc-33-625-3-224-ccx-chemistry-loader), in the loader-compiler lineage of **Syed Asad Ali** | Apache-2.0 |
| DQI `3fb3bafb` (900 qubits) | **Konrad / The Loose Goose** (selector), on **Tony Li (tonylica)**'s decoder and **Syed Asad Ali**'s generator; gate rewrites by **goodpjw2008**, **logiclab**, **evgendvorkin**, **ozertuu**; earlier **Team ThemBones**, **Atakan Aldemir**, **SomeJoint**, **James Day** | dataset `konradbhopenottaken/qcc-light-mu-selector-dqi` |
| starting weights of version 1 (version 2 starts from Aaron Flouro's own weights) | **manwithacat (James Barlow)**, HW-32 of [VQCC Hedge Wizardry](https://www.kaggle.com/code/manwithacat/vqcc-hedge-wizardry-notebook): a constrained refit of our version-50 weights (`a15f8e88`, also published by **ozertuu** in `ozertuu/quantum-sim-linalg-cache`); **jinusun**, [Slack-Tightened Chem + Audit](https://www.kaggle.com/code/jinusun/vqcc-lb-33-62317-slack-tightened-chem-audit), for showing that HW-32 left slack on the gates | Apache-2.0 |
| starting weights of version 4 | **prvsiyan**, [Verifier-Guided Quantum Circuit Optimization](https://www.kaggle.com/code/prvsiyan/verifier-guided-quantum-circuit-optimization): a refit of our version-3 table (`e7e71e75`, in dataset `prvsiyan/vqcc-frontier-components`), credited there to Syed Asad Ali, Aaron Flouro, goodpjw2008 and Areeb Ali | Apache-2.0 |
| the weights of this notebook | **goodpjw2008**: the smoothed one-norm continuation with the zero eigenvalue held, Givens gauge sweeps and OWL-QN on the exact one-norm (sections 3 and 5) | Apache-2.0 |

Earlier work by **goodpjw2008** includes the dead-word loaders, the word descent and the refits of versions 49 and 50 of [QCC | Shorter Chemistry Loaders](https://www.kaggle.com/code/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-62285). The analysis of section 1 uses the public outputs of the notebooks it names, by **alex chilton**, **Ertuğrul Özer (ozertuu)**, **manwithacat**, **Areeb Ali**, **prvsiyan**, **Atakan Aldemir**, **Asterios Panoras** and **jinusun**; the note of version 8 uses those of **maoxin123**, **Kydyrbek Kozykorpesh (kozykappa)** and **Areeb Ali**.

This notebook and its embedded weights are released under the Apache License, Version 2.0. The third-party components keep their notices and attributions above.

- **goodpjw2008** published the V8 reconstruction and embedded weights used here. [Past the One-Norm Kink](https://www.kaggle.com/code/goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62521)
- **Google Quantum AI** provides the official verifiers. [Competition evaluation](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/overview/evaluation)