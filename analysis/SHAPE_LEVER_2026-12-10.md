# The shape lever: measured, priced, and armed (2026-12-10)

## 1. Where the remaining gain is

`C_dfthcsos = λ_eff · T_total · Q_total`. Section-by-section this session closed the
other three doors (`LOADER_IS_THE_ONLY_LEVER_2026-12-10.md`,
`LOADER_LEVER_MEASURED_2026-12-10.md`, `PUBLIC_TOP10_2026-12-10.md`): the loader is
already 5.7× better than the official builder and there is nothing better anywhere; the
`brot` axis is a cliff at 8 bits; the public corpus composes to `33.63164`.

The **shape** `(R, B, C)` is the last factor that is not at a measured wall. Pricing every
candidate with the *official* `SpinFreeData_V1` at the shipped loader (3 222 Toffolis per
pass, 126 angle qubits, `J = 5`) and the verified incumbent `λ_eff = 46.8615`:

| shape `(R,B,C)` | `T_total` | `Q_total` | `T·Q` | vs incumbent | GM if feasible | `A = N+R·B` |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `(9,127,45)` incumbent | 12 866 | 405 | 5 210 730 | — | 33.6250 | 1 219 |
| **`(2,127,45)`** | **9 993** | **398** | **3 977 214** | **−23.7 %** | **36.797** | **330** |
| **`(3,127,45)`** | 10 412 | 400 | 4 164 800 | −20.1 % | 36.236 | 457 |
| **`(4,100,40)`** | 10 457 | 400 | 4 182 800 | −19.7 % | 36.184 | 476 |
| **`(4,120,40)`** | 10 637 | 400 | 4 254 800 | −18.4 % | 35.979 | 556 |
| **`(4,127,45)`** | 10 830 | 400 | 4 332 000 | −16.9 % | 35.764 | 584 |
| `(6,127,45)` | 11 675 | 404 | 4 716 700 | −9.5 % | 34.764 | 838 |
| `(8,100,45)` | 12 054 | 404 | 4 869 816 | −6.6 % | 34.396 | 876 |
| `(8,118,45)` | 12 450 | 404 | 5 029 800 | −3.5 % | 34.027 | 1 020 |

Why the product falls: in `SpinFreeData_V1`, `inner_state_prep` is
`RC·⌈(B+1)/2^k⌉ + 2^k·b2 + …` and its temporary workspace
`⌈log2(RC·⌈(B+1)/2^k⌉)⌉ + (2^k − 1)·b2` — both grow with `R·C`, which is why the shipped
shape pays `4 137` inner Toffolis and `287` temporary qubits. `T_total`'s remaining
`27 %` is `2(N−1)(2·brot−1)` Givens, independent of the shape, so the reachable range is
`−24 %` at `R = 2`.

**Six of the eight cheap shapes have `A = N + R·B ≤ 1024`**, i.e. a 10-bit `selection`
register instead of the incumbent's 13 bits. That is a structural gain the incumbent
shape does not have, and it makes the joint refit better conditioned (smaller pair-space
eigenproblem, warmer start).

## 2. What blocks it, stated exactly

A shape change means re-factorising the *Hamiltonian*, not re-packaging a circuit:

* `U` becomes `(N + R·B, N) = (330…584, 76)` instead of `(1 219, 76)`;
* `W` becomes `(R, B, C)` and `H2_I` becomes `(R, C)`;
* `error_1 = ‖h1' − h1'‖` and `error_2 = ‖Σ X⊗X − tei − S⊗I − I⊗S‖` must both stay
  `≤ 0.020`, and `E_gap` must stay `> 3.914898` with `Λ > 49`.

`vqcc.optimizers.dfthcsos_opt.refactorize_dfthcsos_compact` already implements exactly
this joint fit (pair-space `M_sym` eigendecomposition, alternating `(U, W, H2_I)`,
Givens quantisation on `tree_edges`, `REFIT_MARGIN_*`-guarded). What it never did is
*try the cheap shapes*: `REFACTORIZATION_GRID` was ordered by warm-startability from the
incumbent and contained no `R < 8` shape at all, even though `R = 2` is priced 24 %
cheaper.

## 3. What this branch changes

`REFACTORIZATION_GRID` now leads with the eight measured-cheap shapes (cheapest first),
keeping every previous probe. The ordering contract test was rewritten to assert the
*measured* property instead of the old warm-start heuristic: the leading run must be
strictly cheaper under the official cost model, and every leading shape must fit the
10-bit selection budget.

```bash
PYTHONPATH=src pytest -q tests/test_optimizers.py -k refactorization
```

The refit is expensive (pair-space eigendecomposition plus alternating least squares), so
it runs under the existing budget guard in `optimize_dfthcsos`; each shape that comes back
`feasible` is written as a candidate submission and then re-verified end-to-end by the
official verifier across all four Stage-B salts before anything is submitted.

## 4. Honest expectation

Every GM in §1 is the score *if the refit is feasible*. The `error_1/error_2` walls at
`0.020` are tight (the incumbent sits at `19.9995` and `19.9995` mHa), and a rank-2
truncation of a 2 926-dimensional pair space may not reach that accuracy. The value of
running it is that the answer is then *measured*: either a feasible `(2…4, ·, ·)`
refactorisation lands a `35.76`–`36.80`-class archive, or the grid records the exact gate
that blocked it — which is the last unmeasured statement in this repository about where
the 35.66331 wall actually is.
