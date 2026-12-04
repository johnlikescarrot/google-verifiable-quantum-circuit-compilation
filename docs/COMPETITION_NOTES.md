# Competition notes — cost models and measured numbers

Everything below was computed with the competition's own metric code
(`verifiers/dfthcsos/scoreinfra`, `verifiers/invsqrt/verify_submission_invsqrt.py`,
`verifiers/dqi/verify_submission_dqi.py`) inside this repository's pipeline.

## Reference costs (exact, from the hosts' own files)

| Task | Reference cost | Source |
|---|---:|---|
| invsqrt | 2,076,774.233715282 | verifier output on the sample circuit |
| dqi | 24,439,463,583,672.93 | `thembones/…/qcc_verify.py`, `tools/gate.py` |
| dfthcsos | 3,355,599,588.3155365 | verifier output on the sample submission |

## Our archive (validated)

| Task | Q | T | cost | ratio |
|---|---:|---:|---:|---:|
| invsqrt `68eb8c13` | 39 | 1,581.95 T-eq (1,339.87 + 33 rotations) | 61,696.203 | 33.661 |
| dqi `4b572141` | 900 | 316,131.22 | 3.0504e11 | 80.118 |
| dfthcsos `3f95076d` | 405 | 13,430 (6,500 heuristic + 6,930 angles) | 255,214,794.21 | 13.148 |
| **geometric mean** | | | | **32.85306** |

## invsqrt cost model (verbatim from the verifier)

```
score = Q * (Toffoli + T/4)          # T here is the *priced* T-gate count
priced T per rotation gate:
   Clifford angle (0, 1/4, 1/2 turns)            -> 0 T, free
   phi < 1/4                                     -> 0.56*log2(1/eps) + 5.3 T, eps shared
   other                                         -> 0.56*log2(1/eps) + 5.3 T, eps shared
eps = pi * min_margin / 2**64 / n_rot        # worst-case leftover tolerance / #rotations
```
Consequence measured on our circuit: 33 rotations priced at 1.0 T total (eps = 1.24e-13), and
`t_count = 1.0` because the single non-Clifford angle in this design is the constant 0.5/1.0
(Z_POW q33 0.5 is Clifford; the 1.999… exponent is Clifford mod 1). So the T term is not the
lever — **Q and the raw Toffoli count are**, and the 39-qubit layout is 1,339.87 mean Toffolis.

Grid snaps (quarters/eighths/thirds) all FAIL the phase test, so the tiny Z_POW exponents carry
real phase information; see `docs/GAP_ANALYSIS.md` §6.

## dfthcsos cost model (verbatim)

```
score = lambda_eff * T_total * Q_total
T_total = angles_toffoli(family) + outer_state_prep + inner_state_prep + givens_rotations
Q_total = (heuristic persistent + angles persistent) + max(heuristic temp, angles temp)
angles_toffoli = 2 * K * 1,385 per circuit ... K = ceil(75 / J), 1,385 = A - 2 with A = N + R*B
gates:  error_1 <= 0.020, error_2 <= 0.020, Lambda > 49.0 (strict), E_gap > 3.914898 (strict),
        angle circuits <= 128 qubits
```

Measured for our archive: heuristic 6,500 (outer 337, inner 4,213, Givens 1,950) + angles 6,930
= 13,430; Q = 118 persistent + 287 temp = 405; `angles_qubits` = 128 (exactly at the cap).

The angle family in our archive costs 2 Toffolis per address visit (`init_and` + `del_and`
measured by the simulator; CX-only loads are free), which is the constant factor behind
`angles_toffoli ≈ 2 * K * (A - 2)`.

## `J` trade (fixed word table, fixed factor)

Computed table (`J` = words per batch, `K = ceil(75/J)`, selection 12 qubits):

| J | K | angles T | T_total | angles Q | Q_total | ratio |
|---:|---:|---:|---:|---:|---:|---:|
| 5 | 15 | 119,220 | 125,720 | 156 | 274 | 2.08 |
| 10 | 8 | 63,584 | 70,084 | 142 | 260 | 3.93 |
| 15 | 5 | 39,740 | 46,240 | 156 | 274 | 5.65 |
| 25 | 3 | 23,844 | 30,344 | 212 | 330 | 7.14 |
| 38 | 2 | 15,896 | 22,396 | 296 | 414 | 7.71 |
| 75 | 1 | 7,948 | 14,448 | 548 | 666 | 7.43 |

Cost is minimised near `J = 38` (2 circuits), but even that is only ratio 7.7 against the
incumbent's 13.15 — the shipped 15×5 layout at Q 405 wins because Q enters linearly and the
temporary workspace is shared with the state preparations. **Q is the binding resource in this
task, not Toffolis.**
