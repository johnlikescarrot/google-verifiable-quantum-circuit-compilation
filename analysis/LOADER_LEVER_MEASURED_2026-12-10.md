# The loader lever, measured end-to-end (2026-12-10)

This closes the last open lever with numbers. Everything here was measured **in this
session** on the official verifier tree, the official FCIDUMP
(`e5a48af7…`, 128 128 348 B), the official fixed shifts (`7b7facf6…`) and the
competition's own `kickmix` simulator. No forecasting.

## 1. The shipped loader has no slack, and the repo's alternative is 2.8× worse

The eight-bit word table of the public frontier (`angle_words`, `1 220 × 75`, integers in
`[0, 255]`) was compiled into an ANGLE family by two independent builders and priced by
the verifier's own `recover_words_from_circuits` (which is what the grader runs):

| builder | `J` | circuits | angle qubits | Toffoli (fwd+dag) | per pass | verdict |
| :--- | ---: | ---: | ---: | ---: | ---: | :--- |
| **shipped family** (the archive's own `angle_k_*.kmb`) | 5 | 15 | **126** | **6 444** | **3 222** | the incumbent |
| repo bilinear-ANF `build_anf_angle_k_family` | 5 | 15 | 126 | 17 940 | 8 970 | **2.78× worse** |
| repo bilinear-ANF | 6 | 13 | 126 | 20 358 | 10 179 | 3.16× worse |
| repo bilinear-ANF | 8 | — | — | — | — | GF(2) synthesis fails (A=1220, D=61) |
| repo bilinear-ANF | 15 | — | — | — | — | no scratch qubits (`max_temp = −3`) |
| competition reference QROM `build_angle_k_family` | 5 | 15 | 61 | 36 540 | 18 270 | 5.67× worse |
| reference QROM | 8 | 10 | 85 | 24 360 | 12 180 | 3.78× worse |
| reference QROM | 10 | 8 | 101 | 19 488 | 9 744 | 3.02× worse |
| reference QROM | 15 | 5 | 141 | 12 180 | 6 090 | **rejected**: `141 > QUBIT_CAP = 128` |

The shipped family is already *better than the official reference synthesizer by 5.7×*.
Its qubit count (126) is 2 below the hard cap of 128 — the builder has already spent the
workspace budget. **There is no published or in-repo loader that beats 3 222 Toffolis per
pass**, and the requirement from `LOADER_IS_THE_ONLY_LEVER_2026-12-10.md` is 2 182.5, i.e.
1.48× better than the best thing that exists anywhere in the public corpus.

**The `brot` cross-check.** `brot = 8` is the accuracy cliff (see the companion note): at
`brot = 7` the *same* words fail `error_1` by 111×. So the loader cannot be shrunk by
narrowing the words either — that was the other branch of the lever.

## 2. Why `Q_total` cannot absorb it

`Q_total = 118 (persistent) + max(outer_temp 90, inner_temp 287, angle_temp 81) = 405`.
The binding term is the **inner state-preparation temporary workspace (287 qubits)** from
`SpinFreeData_V1`, not the loader. Shrinking the ANGLE family from 126 qubits to 61 would
leave `Q_total` at 405; only a *factorisation* change moves it, and a factorisation change
is a `W`/`H2_I` refit — measured shut (`analysis/W_JOINT_LEVER_2026-12-08.md`).

## 3. So the cost product is pinned at 5 212 350, and the record needs a new algorithm

`C_dfthcsos = λ_eff · T_total · Q_total = 46.8615 · 12 870 · 405 = 2.4426e8`, and every
factor is at a measured wall:

| factor | value | wall |
| :--- | ---: | :--- |
| `λ_eff` | 46.8615 | `E_gap` at its floor `3.914898`; `H2_I → 0` measured **worse** (`50.0067`) |
| `T_total` | 12 870 | loader at 3 222/pass, already 5.7× better than the official builder; needs 2 182.5 |
| `Q_total` | 405 | inner-prep temporary 287 pins it; loader reduction cannot help |

The record therefore needs one of:

1. an ANGLE loader at **≤ 2 182 Toffolis/pass** (a new synthesis algorithm, not a
   re-packaging — 1.48× better than anything published);
2. a `dqi` decoder at `Q²·T ≤ 2.15e11` (from `2.56e11`), i.e. `T: 316 116 → 265 300`;
3. a `W` refit that cuts `Λ 282.4 → 200.9` while holding `E_gap` at its floor.

All three are research problems measured in days. None is reachable by selecting,
re-packaging or re-quantising anything that exists in the public corpus or in this
repository — which is why every route in this repository converges on `33.625` and why
the public corpus converges on `33.632`.

## 4. Reproduction

```bash
# the loader comparison (needs kickmix + the official verifier tree + the FCIDUMP)
PYTHONPATH=src python - <<'PY'
import numpy as np
from vqcc.optimizers.dfthcsos_opt import build_anf_angle_k_family
from dfthcsos.example_submission.angle_k_reference_circuit import build_angle_k_family
from scoreinfra.circuits import recover_words_from_circuits
words = np.load(".../dfthcsos/submission.npz")["angle_words"]
for name, fam in (("anf", build_anf_angle_k_family(words, 8, 5)),
                  ("ref", build_angle_k_family(words, 8, 5))):
    _, layout, tof = recover_words_from_circuits(fam, num_vectors=1220, num_angles=75,
                                                shots_per_address=1, seed=7)
    print(name, "per_pass", tof / 2, "qubits", max(c.num_qubits for c in fam))
PY

# the Q_total decomposition
PYTHONPATH=src python -c "
from vqcc.dfth_cost import SpinFreeCosts
m = SpinFreeCosts(R=9, B=127, C=45, beta=7)
print(m.outer_qubit_cost(), m.inner_qubit_cost(), m.heuristic_qubits())"
```
