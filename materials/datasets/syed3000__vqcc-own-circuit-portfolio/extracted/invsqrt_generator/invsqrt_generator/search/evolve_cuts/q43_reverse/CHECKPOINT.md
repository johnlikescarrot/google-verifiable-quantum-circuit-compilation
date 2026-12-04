# Q43 inverse-divider cleanup

The release benchmark is 73,296.31. This branch starts from the fully verified `7a4e3d7b` at 73,293.640872. The angle section retains 34 rotations and every accepted candidate has 43 wires. The six scores below are read from the default-salt Rust receipts in their respective directories. Each passed 200,540,928 shots, including cleanup, with the same worst error/tolerance ratio of 0.9969164058.

| Successive change | KMB prefix | Rust score |
| --- | --- | ---: |
| Merge an upstream cubic with two mutually exclusive quartic branches and rebuild a measured arithmetic witness | `46025f9f` | 73,282.849566 |
| Lease a redundant input wire across the later product on sector b8007 | `31fe6cf4` | 73,277.465952 |
| Extend that lease to sector b8005 | `03cb629b` | 73,272.136779 |
| Retire q31 at its native HMR when both later uses are disabled | `c29a19df` | 73,269.406165 |
| Extend that conditional retirement to the other two sectors | `277db440` | 73,266.710856 |
| Retime the b8006 quartic into the naturally clear q8 at row 18,693 | `4baa7e25` | 73,262.727452 |

The latest rebuild is `early_phase.py`. It takes the `7a4e3d7b` KMX and an output directory as optional arguments. Its dependencies in this folder implement the earlier edits in order. The `early_phase_native` directory contains the complete KMX, KMB, sample-equivalence certificate, and full Rust receipt. The earlier `3017288e` experiment scored 73,293.677831 and was discarded. Its two guard bits are mutually exclusive, so pooling them saves zero expected Toffolis.

The later lease pays one restoration when b193 requires the original q31 in a carry. Otherwise the original q31 has only two Xs, one affine update, and a classically guarded diagonal use before its native HMR. The generator omits the affine update on this path and rebuilds the wire with one CCX only if the guarded diagonal use occurs. When both uses are disabled, q31 reaches HMR at zero and its label is pinned to zero. The current measured improvement over the release is 33.58. The 70,274 target remains 2,988.73 lower.

## Two inverse branches sharing an existing divider product

Three exact overlays on the independently optimized Q43 normalization parent passed the same full Rust check. The scores below reflect both that parent and the subsequent inverse edits.

| Step | KMB prefix | Rust score |
| --- | --- | ---: |
| Replace the b366 inverse product with the native CCX at original row 17,305 | `f13a150c` | 73,127.054998 |
| Change the b367 quartic basis and retire its product at the same native gate | `715906f9` | 73,120.300194 |
| Repay both old target phases across the two time slices with Clifford gates | `39eb4fc0` | 73,112.172736 |

The rebuild order from `q43_frontend/normalization/joint_high_early/invsqrt.kmx` is `retire170.py --both`, `retire171.py`, then `clifford_retire.py`. Each script also accepts a compatible KMX containing its preceding edits. The last full test used 43 wires, 34 rotations and 1,451.717810 average Toffolis. It passed all 200,540,928 shots at the unchanged worst ratio 0.9969164058. Its score is 184.14 below the submitted benchmark and 2,838.17 above 70,274.

A carry reuse audit tested 138 matching products for a movable Clifford storage direction and 118 short source-destination pairs with direct single-wire perturbations, permitting nonlinear intermediate behavior. It found no reusable witness under those constructions. A separate multiple-time Clifford fit found no free repayment among the selected high-cost HMR sites in a 1,000-row window with rank capped at 1,700. These are bounded screens.

The repeated carry-block audit also screened unsigned carry phase repayment across the whole remaining circuit. For each selected high-cost HMR it included single-wire phases at 6,364 distinct later data signals, followed by adjacent two-wire phases in the ripple, and separately included free cross-time S identities. None of the tested lookups yielded a replacement. The three-T search over 63 synthetic carry sites likewise found no item within the tested distance and rank cap. Three perturbations of the paid product near row 17,762 disappear from the computational wires after 38 to 109 source rows, but leave an unpaid measurement phase. All three were excluded. These checks used project-local simulation only and produced no newer scoring delivery.
