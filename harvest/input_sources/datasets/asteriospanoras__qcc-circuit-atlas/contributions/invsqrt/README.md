# Our invsqrt contributions

## 1. Splice of public 62-qubit circuits: `9c708f7b9abc`

**What.** A shortest-path search over "clean cuts" of the public 62-qubit invsqrt circuits (a cut where the condition
stack is empty and no classical bit written before it is read after it; two circuits can be joined at cuts where
their qubit state and phase agree on every sampled input). The cheapest path joins 16 pieces of 7 public circuits.
Tools: `tools/splice_dp.py` (search) and `tools/build_splice.py` (writes the kmx).

**Gain (official verifier).** score 93,555.26 (Toffoli 1213.865, 62 qubits,
worst error/tolerance 0.9993237694056958) against 93,739.35 for the best single
circuit `94b29cc52689` (Toffoli 1216.834): **-0.196 % cost**.

**Verified.** Official invsqrt verifier, PASS, in our receipts `out21`, `out23`, `out27` (`contributions/receipts/`).
**First public:** [LB 25.367 | Verified Portfolio + DQI Readout Fix](https://www.kaggle.com/code/asteriospanoras/lb-25-367-verified-portfolio-dqi-readout-fix) version 4 (output of 2026-11-11 UTC).
**File:** `kmx/invsqrt/9c708f7b9abc.kmx` (kmx text; sha256 `9c708f7b9abc7c7e6719f6e258a3881945e9ee1fd4fd7009fe37367ca1ef20d1`). Pieces and their sources: `9c708f7b9abc_splice.json`.

| # | Piece of | Body lines [start, end) | Found in (one public source) |
|---:|---|---|---|
| 1 | `034c7c2a54d5` | 0 - 69 | [guruprasaathas111/quantum-circuit-visualizer-diagnostic-guide-0](https://www.kaggle.com/code/guruprasaathas111/quantum-circuit-visualizer-diagnostic-guide-0) |
| 2 | `13b5bf7a18bc` | 81 - 83 | [kamalkadakara/gq26-q2-public-25137](https://www.kaggle.com/code/kamalkadakara/gq26-q2-public-25137) |
| 3 | `26ebf39df3b1` | 71 - 92 | [auriclee/25-23800-one-small-step](https://www.kaggle.com/code/auriclee/25-23800-one-small-step) |
| 4 | `94b29cc52689` | 118 - 479 | [atakanaldemir/quantum-circuits-iso-gap-dqi-h5](https://www.kaggle.com/code/atakanaldemir/quantum-circuits-iso-gap-dqi-h5) |
| 5 | `034c7c2a54d5` | 235 - 421 | [guruprasaathas111/quantum-circuit-visualizer-diagnostic-guide-0](https://www.kaggle.com/code/guruprasaathas111/quantum-circuit-visualizer-diagnostic-guide-0) |
| 6 | `5ec4f516164c` | 515 - 36611 | - |
| 7 | `034c7c2a54d5` | 36245 - 36409 | [guruprasaathas111/quantum-circuit-visualizer-diagnostic-guide-0](https://www.kaggle.com/code/guruprasaathas111/quantum-circuit-visualizer-diagnostic-guide-0) |
| 8 | `5ec4f516164c` | 36867 - 36869 | - |
| 9 | `6c6a734dbcb6` | 36857 - 36859 | [atakanaldemir/qcc-shared-products-and-controlled-refits](https://www.kaggle.com/code/atakanaldemir/qcc-shared-products-and-controlled-refits) |
| 10 | `94b29cc52689` | 36549 - 36553 | [atakanaldemir/quantum-circuits-iso-gap-dqi-h5](https://www.kaggle.com/code/atakanaldemir/quantum-circuits-iso-gap-dqi-h5) |
| 11 | `13b5bf7a18bc` | 53614 - 53616 | [kamalkadakara/gq26-q2-public-25137](https://www.kaggle.com/code/kamalkadakara/gq26-q2-public-25137) |
| 12 | `034c7c2a54d5` | 36419 - 36423 | [guruprasaathas111/quantum-circuit-visualizer-diagnostic-guide-0](https://www.kaggle.com/code/guruprasaathas111/quantum-circuit-visualizer-diagnostic-guide-0) |
| 13 | `13b5bf7a18bc` | 53620 - 53622 | [kamalkadakara/gq26-q2-public-25137](https://www.kaggle.com/code/kamalkadakara/gq26-q2-public-25137) |
| 14 | `26ebf39df3b1` | 36634 - 36636 | [auriclee/25-23800-one-small-step](https://www.kaggle.com/code/auriclee/25-23800-one-small-step) |
| 15 | `ac540b8eff24` | 46889 - 46897 | - |
| 16 | `034c7c2a54d5` | 36437 - 36477 | [guruprasaathas111/quantum-circuit-visualizer-diagnostic-guide-0](https://www.kaggle.com/code/guruprasaathas111/quantum-circuit-visualizer-diagnostic-guide-0) |

"Body lines" index the kmx text after its REGISTER / APPEND_TO_REGISTER header; classical bits are renumbered when
the pieces are joined. Credits: the authors of these circuits (see `circuits.csv`: WCao24's 44-CSWAP normaliser
`94b29cc5`, Thomas Gamet's early prefix `5ec4f516` and the public 62-qubit line they build on).

## 2. Dead-write fix: `e46d90c36d1b`

**What.** In Atakan Aldemir's `dcde70780434` (46 qubits) the Toffoli `CCX q16 q20 q21` (op 3292) writes a qubit that is
only X-measured afterwards (`HMR q21 b61`, op 3403). Measuring first and applying the phase classically,
`HMR q21 b61; CZ q16 q20 if b61`, is the same operation with one Toffoli fewer on every shot.

**Recipe** (ops numbered from 0 over every kmx line except APPEND_TO_REGISTER, REGISTER, INFO_TAG, DEBUG_PRINT):
take `kmx/invsqrt/dcde70780434.kmx`, replace op 3292 by `HMR q21 b61` + `CZ q16 q20 if b61`, delete op 3403, and convert
the text with kickmix (`Circuit.from_file(path, format="kmx").to_file(out, format="kmb")`): the .kmb has sha256
`e46d90c36d1beb3ce7731a3e0b5c3659b3cda7f5f290b73c6c34513d96c005b6`. The resulting text is `kmx/invsqrt/e46d90c36d1b.kmx` (sha256 of the text `69872bf5557a94e4a7425c9470b7a0451958e18276f2be178b5b0ee27dddb1b1`).

**Gain (official verifier).** score 78,719.53 (Toffoli 1479.7500, 46 qubits,
33 rotations, worst error/tolerance 0.9986660009092673) against
78,765.51 for `dcde7078` (Toffoli 1480.7497; official record in Atakan Aldemir's public
output): **-0.0584 % cost**, about +0.005 leaderboard points.

**Verified.** Official verifier PASS in receipts `out33`, `out35`, `out37`, `out39`, `out40`; `tools/kmsim.py` over all 3,133,452 inputs:
worst ratio 0.9986660009092673, exact mean Toffoli 1479.75516650646, inputs restored,
no dirty ancilla. Found with `tools/qccscope` (motif A3, dead write).
**First public:** [QCC 27.30 | Public Frontier + Free CZ Fix in invsq](https://www.kaggle.com/code/asteriospanoras/qcc-27-30-public-frontier-free-cz-fix-in-invsq) version 5 (output of 2026-11-14 UTC); also in version 4 of that notebook (not submitted).
Base file credits: Atakan Aldemir (`dcde7078`, *quantum-circuits-iso-gap-dqi-h5*) on the public 46-qubit line of Syed Asad
Ali and Ali Haydar Özdağ and the authors they credit.
