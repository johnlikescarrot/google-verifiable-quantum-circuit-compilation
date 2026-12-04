# Overnight Window Rewrite Results

**Summary**
- **Windows tried**: 136 / 136 (all 137 windows in `tasks.json` except `W02975`, which was skipped per instructions)
- **Valid strictly-cheaper rewrites confirmed by `check_one.py`**: 5 (`W02898`, `W03456`, `W03438`, `W02950`, `W02955`)
- **Total expected-Toffoli saving**: **1.000** sum across the 5 valid windows (`0.25 + 0.25 + 0.25 + 0.125 + 0.125`; note `W02950` [lines 19898-19911] contains `W02955` [lines 19901-19911], so splicing non-overlapping windows saves **0.875** expected Toffolis across 4 disjoint circuit sites)

WINDOW_ID | old expected cost | best new expected cost | status | proposals file | one-line idea
--- | --- | --- | --- | --- | ---
W02898 | 0.75 | 0.5 | valid | proposals/W02898.txt | Absorb terminal CCZ q30 q15 q8 into CCX q30 q8 q16 via free CZ commutator [CCX, CZ] = CCZ
W03456 | 3.5 | 3.25 | valid | proposals/W03456.txt | Conditionally retain carry c1 in q10 when entry bit b163=0 (using dead bits) to uncompute c2 with free CZ instead of CCX
W03438 | 3.5 | 3.25 | valid | proposals/W03438.txt | Conditionally retain carry c1 in q10 when entry bit b163=0 (using dead bits) to uncompute c2 with free CZ instead of CCX
W02950 | 0.5 | 0.375 | valid | proposals/W02950.txt | Precompute q15 linear target and absorb CCZ q21 q15 q7 into CCX q21 q7 q36 via free CZ conjugation
W02955 | 0.25 | 0.125 | valid | proposals/W02955.txt | Precompute q15 linear target and absorb CCZ q21 q15 q7 into CCX q21 q7 q36 via free CZ conjugation
W02782 | 6.0 | 6.0 | not_cheaper | proposals/W02782.txt | Cancel duplicate CX pair; symplectic rank of q26 over (entry, q19, 2 HMR ancillas) proved >= 3 (total >= 6 CCX)
W00571 | 8.0 | 8.0 | not_cheaper | proposals/W00571.txt | All 5 intermediate carries observed via live HMR phase kickbacks; 8 CCX minimal on 192 reachable states
W01781 | 7.0 | 7.0 | not_cheaper | proposals/W01781.txt | All 4 HMR phase kickbacks uncancelled on live bits; 7 CCX minimal on 536 reachable states
W00900 | 5.0 | 5.0 | not_cheaper | proposals/W00900.txt | Degree-4 carry into q19 requires 4 CCX plus 1 CCX for q0 on 55 unique 8-qubit reachable states
W02847 | 5.0 | 5.0 | not_cheaper | proposals/W02847.txt | Exhaustive chain+tree 4D Grassmannian check on 47 6-qubit states proves q34 requires 4 CCX (+1 CCX for q8)
W03876 | 2.75 | 2.75 | not_cheaper | proposals/W03876.txt | Degree-3/3/5 HMR uncomputation ladder plus 0.25-weight CCZ on m2=0,b150=1; phase degree tight on 766 qubit states
W00139 | 8.0 | 8.0 | not_cheaper | proposals/W00139.txt | Two degree-4 OR-tree ripple steps plus live q36 carry; 8 CCX minimal
W03402 | 4.0 | 4.0 | not_cheaper | proposals/W03402.txt | Slice-affineness + 1-AND check over all 2^13 linear forms proves q7 requires 3 CCX (+1 CCX for q19)
W03505 | 3.0 | 3.0 | not_cheaper | proposals/W03505.txt | Exact GF(2) symplectic rank of q31 quadratic form over nullspace on 43 reachable states is 3
W02794 | 3.0 | 3.0 | not_cheaper | proposals/W02794.txt | Cancel duplicate CX pair; symplectic rank of q26 over entry wires on 95 reachable states is 3
W03862 | 2.0 | 2.0 | not_cheaper | proposals/W03862.txt | 4-step degree-3 conditional phase + HMR uncomputation ladder (4 x 0.5 = 2.0); phase lb ignored by linear bound
W03868 | 2.0 | 2.0 | not_cheaper | proposals/W03868.txt | 4-step degree-3 conditional phase + HMR uncomputation ladder (4 x 0.5 = 2.0); phase degree tight
W03873 | 1.5 | 1.5 | not_cheaper | proposals/W03873.txt | 3-step degree-3 conditional phase + HMR uncomputation ladder (3 x 0.5 = 1.5); phase degree tight
W02545 | 1.5 | 1.5 | not_cheaper | proposals/W02545.txt | Degree-3 (if b269, 0.5) + degree-4 (if m2, 1.0) HMR carry uncomputation; q8 proved degree >= 4 in surviving wires
W03207 | 1.5 | 1.5 | not_cheaper | proposals/W03207.txt | Degree-3 (0.5) + degree-4 (1.0) HMR carry uncomputation; q26 proved degree >= 4 in surviving wires
W03273 | 1.5 | 1.5 | not_cheaper | proposals/W03273.txt | Degree-4 (if b102, 1.0) + degree-3 (if m3, 0.5) HMR carry uncomputation; phase degree tight
W02836 | 1.5 | 1.5 | not_cheaper | proposals/W02836.txt | Degree-3 (0.5) + degree-4 (1.0) HMR carry uncomputation; q36 proved degree >= 4 in surviving wires
W02583 | 1.5 | 1.5 | not_cheaper | proposals/W02583.txt | Isomorphic to W02545: degree-3 (0.5) + degree-4 (1.0) HMR carry uncomputation
W03242 | 1.5 | 1.5 | not_cheaper | proposals/W03242.txt | Isomorphic to W02836: degree-3 (0.5) + degree-4 (1.0) HMR carry uncomputation
W02621 | 1.5 | 1.5 | not_cheaper | proposals/W02621.txt | Isomorphic to W02545: degree-3 (0.5) + degree-4 (1.0) HMR carry uncomputation
W02507 | 1.5 | 1.5 | not_cheaper | proposals/W02507.txt | Isomorphic to W02836: degree-3 (0.5) + degree-4 (1.0) HMR carry uncomputation
W02697 | 1.5 | 1.5 | not_cheaper | proposals/W02697.txt | Isomorphic to W02545: degree-3 (0.5) + degree-4 (1.0) HMR carry uncomputation
W02659 | 1.5 | 1.5 | not_cheaper | proposals/W02659.txt | Isomorphic to W02836: degree-3 (0.5) + degree-4 (1.0) HMR carry uncomputation
W02735 | 1.5 | 1.5 | not_cheaper | proposals/W02735.txt | Isomorphic to W02545: degree-3 (0.5) + degree-4 (1.0) HMR carry uncomputation
W03271 | 1.5 | 1.5 | not_cheaper | proposals/W03271.txt | Isomorphic to W02836: degree-3 (0.5) + degree-4 (1.0) HMR carry uncomputation
W02773 | 1.5 | 1.5 | not_cheaper | proposals/W02773.txt | Isomorphic to W02545: degree-3 (0.5) + degree-4 (1.0) HMR carry uncomputation
W03299 | 1.5 | 1.5 | not_cheaper | proposals/W03299.txt | Isomorphic to W02836: degree-3 (0.5) + degree-4 (1.0) HMR carry uncomputation
W00173 | 7.0 | 7.0 | not_cheaper | proposals/W00173.txt | Degree-3 carry into q19 (2 CCX) + degree-4 OR-tree carry into q18 (5 CCX); 7 CCX minimal
W00993 | 7.0 | 7.0 | not_cheaper | proposals/W00993.txt | 5 live-bit HMR carries + 2-CCX q8 output proved symplectic rank 2 via W01008 subwindow
W00532 | 7.0 | 7.0 | not_cheaper | proposals/W00532.txt | Extends W00527 (proved 2-AND tight by one_and_possible) with 5 independent live carries
W00564 | 6.0 | 6.0 | not_cheaper | proposals/W00564.txt | 6-CCX ripple carry with q26=0=>q27=1; q26=1 branch retains full degree-3 carry chain
W00589 | 6.0 | 6.0 | not_cheaper | proposals/W00589.txt | 6-CCX ripple carry with 4 live HMR phase kickbacks; all carries full rank on 192 states
W00122 | 5.0 | 5.0 | not_cheaper | proposals/W00122.txt | Degree-3 carry into q19/q21 (2 CCX) + degree-4 OR-tree into q20 (3 CCX) on 48 states
W01793 | 4.0 | 4.0 | not_cheaper | proposals/W01793.txt | Degree-4 q40 + degree-3 q41 + independent q0*q8 into q19 requires 4 CCX
W01005 | 4.0 | 4.0 | not_cheaper | proposals/W01005.txt | Extends W01008 (proved 2-AND tight) with 2 live HMR-observed carries
W00529 | 4.0 | 4.0 | not_cheaper | proposals/W00529.txt | Extends W00527 (proved 2-AND tight) with 2 independent CCX outputs q26 and q41
W00908 | 4.0 | 4.0 | not_cheaper | proposals/W00908.txt | 4 CCX computing degree-3 outputs q19, q0, q29 on 110 reachable states
W01784 | 4.0 | 4.0 | not_cheaper | proposals/W01784.txt | Two 2-CCX ripple stages with live HMR kickbacks on b356 and b357
W02790 | 3.0 | 3.0 | not_cheaper | proposals/W02790.txt | 1-AND check of q26 over (entry, q7*q21) proved False on 95 states; requires 3 CCX
W02177 | 3.0 | 3.0 | not_cheaper | proposals/W02177.txt | Degree-3 q0 requires 2 CCX plus independent CCX into q21 on 188 reachable states
W02797 | 3.0 | 3.0 | not_cheaper | proposals/W02797.txt | Cancel duplicate CX pair; exact symplectic rank of q26 is 2 (+1 CCX for q8 = 3)
W01994 | 2.0 | 2.0 | not_cheaper | proposals/W01994.txt | Proved 1-AND impossible on 20 reachable states (refined lower bound = 2.0)
W01008 | 2.0 | 2.0 | not_cheaper | proposals/W01008.txt | Proved 1-AND impossible on 100 reachable states (refined lower bound = 2.0)
W00527 | 2.0 | 2.0 | not_cheaper | proposals/W00527.txt | Proved 1-AND impossible on 53 reachable states (refined lower bound = 2.0)
W03399 | 2.0 | 2.0 | not_cheaper | proposals/W03399.txt | Proved 1-AND impossible on 131 reachable states (refined lower bound = 2.0)
W02851 | 2.0 | 2.0 | not_cheaper | proposals/W02851.txt | Proved 1-AND impossible on 47 reachable states (refined lower bound = 2.0)
W03134 | 2.0 | 2.0 | not_cheaper | proposals/W03134.txt | Proved 1-AND impossible on 636 reachable states (refined lower bound = 2.0)
W02980 | 2.0 | 2.0 | not_cheaper | proposals/W02980.txt | Phase on b985=1 proved degree 4 on 1292 reachable states (requires 2 x 0.5 + 1.0 = 2.0)
W01998 | 2.0 | 2.0 | not_cheaper | proposals/W01998.txt | Proved 1-AND impossible on 12 reachable states (refined lower bound = 2.0)
W03866 | 1.0 | 1.0 | not_cheaper | proposals/W03866.txt | 2-step degree-3 conditional CCZ + HMR uncomputation ladder (2 x 0.5 = 1.0)
W03323 | 1.0 | 1.0 | not_cheaper | proposals/W03323.txt | Two degree-3 conditional carry uncomputations (2 x 0.5 = 1.0); both proved degree >= 3
W03274 | 1.0 | 1.0 | not_cheaper | proposals/W03274.txt | Two degree-3 conditional carry uncomputations (2 x 0.5 = 1.0); both proved degree >= 3
W03324 | 1.0 | 1.0 | not_cheaper | proposals/W03324.txt | Two degree-3 conditional carry uncomputations (2 x 0.5 = 1.0); both proved degree >= 3
W03863 | 1.0 | 1.0 | not_cheaper | proposals/W03863.txt | Isomorphic to W03866: 2-step degree-3 conditional CCZ + HMR ladder (1.0)
W03860 | 1.0 | 1.0 | not_cheaper | proposals/W03860.txt | 2-step degree-3 conditional CCZ + HMR ladder (1.0) on 128 states
W03869 | 1.0 | 1.0 | not_cheaper | proposals/W03869.txt | Isomorphic to W03866: 2-step degree-3 conditional CCZ + HMR ladder (1.0)
W02894 | 0.75 | 0.75 | not_cheaper | proposals/W02894.txt | Degree-4 pure phase on all 32 5-qubit states with 0 HMR provably requires 3 Toffolis
W02901 | 0.75 | 0.75 | not_cheaper | proposals/W02901.txt | Degree-4 pure phase on all 32 5-qubit states with 0 HMR provably requires 3 Toffolis
W02938 | 0.75 | 0.75 | not_cheaper | proposals/W02938.txt | Mutually exclusive b8004/b8005 degree-4 phase branches (2 x 0.375 = 0.75)
W02882 | 1.125 | 1.125 | not_cheaper | proposals/W02882.txt | Fold entry constant b360=1; OR-merged b9103 carry + m2 CCZ already expected-cost optimal
W02415 | 5.5 | 5.5 | not_cheaper | proposals/W02415.txt | 5-CCX carry chain + 0.5-cost CCZ fixup; anc=0 pigeonhole prevents retaining c1 across c3
W02287 | 5.5 | 5.5 | not_cheaper | proposals/W02287.txt | Isomorphic to W02415: 5-CCX carry chain + 0.5-cost CCZ fixup with anc=0
W02576 | 4.5 | 4.5 | not_cheaper | proposals/W02576.txt | 4-CCX carry chain + 0.5-cost CCX uncomputation; anc=0 prevents retaining c1 across c3*q20
W02690 | 4.5 | 4.5 | not_cheaper | proposals/W02690.txt | Isomorphic to W02576: 4-CCX carry chain + 0.5-cost CCX uncomputation with anc=0
W03292 | 4.5 | 4.5 | not_cheaper | proposals/W03292.txt | 4-CCX carry chain + 0.5-cost CCX uncomputation; anc=0 prevents retaining c1 across c3
W02383 | 3.5 | 3.5 | not_cheaper | proposals/W02383.txt | 3-CCX carry step + 0.5-cost CCZ fixup for pre-window carry q36; causally optimal
W02860 | 3.5 | 3.5 | not_cheaper | proposals/W02860.txt | 3-CCX carry step + 0.5-cost CCZ fixup; anc=0 pigeonhole (9 wires < 7 inputs + 3 carries)
W02346 | 3.5 | 3.5 | not_cheaper | proposals/W02346.txt | Isomorphic to W02383: 3-CCX carry step + 0.5-cost CCZ fixup for pre-window carry
W02271 | 3.5 | 3.5 | not_cheaper | proposals/W02271.txt | Isomorphic to W02383: 3-CCX carry step + 0.5-cost CCZ fixup for pre-window carry
W02321 | 3.5 | 3.5 | not_cheaper | proposals/W02321.txt | Isomorphic to W02383: 3-CCX carry step + 0.5-cost CCZ fixup for pre-window carry
W02461 | 3.5 | 3.5 | not_cheaper | proposals/W02461.txt | Isomorphic to W02383: 3-CCX carry step + 0.5-cost CCZ fixup for pre-window carry
W02808 | 3.5 | 3.5 | not_cheaper | proposals/W02808.txt | Isomorphic to W02860: 3-CCX carry step + 0.5-cost CCZ fixup with anc=0
W02365 | 3.5 | 3.5 | not_cheaper | proposals/W02365.txt | Isomorphic to W02860: 3-CCX carry step + 0.5-cost CCZ fixup with anc=0
W02503 | 3.5 | 3.5 | not_cheaper | proposals/W02503.txt | 3-CCX carry step + 0.5-cost CCX uncomputation; anc=0 prevents retaining entry carry q19
W02541 | 3.5 | 3.5 | not_cheaper | proposals/W02541.txt | Isomorphic to W02503: 3-CCX carry step + 0.5-cost CCX uncomputation with anc=0
W03203 | 3.5 | 3.5 | not_cheaper | proposals/W03203.txt | 3-CCX carry step + 0.5-cost CCX uncomputation; in-place MAJ non-bijective without ancilla
W03267 | 3.5 | 3.5 | not_cheaper | proposals/W03267.txt | Isomorphic to W03203: 3-CCX carry step + 0.5-cost CCX uncomputation with anc=0
W02731 | 3.5 | 3.5 | not_cheaper | proposals/W02731.txt | Isomorphic to W02503: 3-CCX carry step + 0.5-cost CCX uncomputation with anc=0
W03339 | 3.5 | 3.5 | not_cheaper | proposals/W03339.txt | Isomorphic to W03203: 3-CCX carry step + 0.5-cost CCX uncomputation with anc=0
W03761 | 3.5 | 3.5 | not_cheaper | proposals/W03761.txt | Disjoint 0.5-cost CCZ on (q10,q26,q41) + 3-CCX AND-tree on (q22,q23,q24) over all 128 states
W02424 | 2.5 | 2.5 | not_cheaper | proposals/W02424.txt | 2-CCX carry step + 0.5-cost CCZ fixup for pre-window carry q36 (sub-carry wiped prior to window)
W02296 | 2.5 | 2.5 | not_cheaper | proposals/W02296.txt | Isomorphic to W02424: 2-CCX carry step + 0.5-cost CCZ fixup for pre-window carry
W02619 | 2.5 | 2.5 | not_cheaper | proposals/W02619.txt | 2-CCX carry step + 0.5-cost CCX HMR uncomputation of pre-window degree-3 carry q34
W02834 | 2.5 | 2.5 | not_cheaper | proposals/W02834.txt | Isomorphic to W02619: 2-CCX carry step + 0.5-cost CCX HMR uncomputation of q19
W03240 | 2.5 | 2.5 | not_cheaper | proposals/W03240.txt | 2-CCX carry step + 0.5-cost CCX HMR uncomputation of degree-3 carry q26
W02771 | 2.5 | 2.5 | not_cheaper | proposals/W02771.txt | Isomorphic to W02619: 2-CCX carry step + 0.5-cost CCX HMR uncomputation
W02657 | 2.5 | 2.5 | not_cheaper | proposals/W02657.txt | Isomorphic to W02834: 2-CCX carry step + 0.5-cost CCX HMR uncomputation
W03321 | 2.5 | 2.5 | not_cheaper | proposals/W03321.txt | Isomorphic to W03240: 2-CCX carry step + 0.5-cost CCX HMR uncomputation
W03759 | 1.5 | 1.5 | not_cheaper | proposals/W03759.txt | Disjoint 0.5-cost CCZ on (q10,q26,q41) + 1-CCX AND on (q22,q24) over all 64 states
W02863 | 1.5 | 1.5 | not_cheaper | proposals/W02863.txt | 1-CCX carry + 0.5-cost CCZ fixup on disjoint pre-window wires (q6,q12,q27)
W02813 | 1.5 | 1.5 | not_cheaper | proposals/W02813.txt | 1-CCX carry + 0.5-cost CCZ fixup on disjoint pre-window wires (q6,q13,q27)
W02386 | 1.5 | 1.5 | not_cheaper | proposals/W02386.txt | 1-CCX carry + 0.5-cost CCZ fixup on pre-window carry q19 (sub-carry wiped prior to window)
W02368 | 1.5 | 1.5 | not_cheaper | proposals/W02368.txt | 1-CCX carry + 0.5-cost CCZ fixup on disjoint pre-window wires (q14,q39,q41)
W02274 | 1.5 | 1.5 | not_cheaper | proposals/W02274.txt | Isomorphic to W02386: 1-CCX carry + 0.5-cost CCZ fixup for pre-window carry
W02324 | 1.5 | 1.5 | not_cheaper | proposals/W02324.txt | Isomorphic to W02386: 1-CCX carry + 0.5-cost CCZ fixup for pre-window carry
W02464 | 1.5 | 1.5 | not_cheaper | proposals/W02464.txt | Isomorphic to W02386: 1-CCX carry + 0.5-cost CCZ fixup for pre-window carry
W02349 | 1.5 | 1.5 | not_cheaper | proposals/W02349.txt | Isomorphic to W02386: 1-CCX carry + 0.5-cost CCZ fixup for pre-window carry
W02815 | 1.5 | 1.5 | not_cheaper | proposals/W02815.txt | Entry-gated 0.5-cost CCZ on pre-window carry + disjoint 1-CCX output into q8
W02839 | 1.5 | 1.5 | not_cheaper | proposals/W02839.txt | 3-CCX degree-4 carry chain into q36 under 0.5 outer weight (3 x 0.5 = 1.5)
W02506 | 1.5 | 1.5 | not_cheaper | proposals/W02506.txt | 1-CCX into q9 + 0.5-cost CCX HMR uncomputation of degree-3 carry q26
W03206 | 1.5 | 1.5 | not_cheaper | proposals/W03206.txt | 1-CCX carry + 0.5-cost CCX HMR uncomputation of degree-3 carry
W03270 | 1.5 | 1.5 | not_cheaper | proposals/W03270.txt | 1-CCX carry + 0.5-cost CCX HMR uncomputation of degree-3 carry
W03459 | 1.5 | 1.5 | not_cheaper | proposals/W03459.txt | Subwindow of W03456 starting after c1 HMR; 0.5-cost CCX uncomputation of q31 unavoidable without c1
W03441 | 1.5 | 1.5 | not_cheaper | proposals/W03441.txt | Subwindow of W03438 starting after c1 HMR; 0.5-cost CCX uncomputation of q31 unavoidable without c1
W03357 | 1.5 | 1.5 | not_cheaper | proposals/W03357.txt | b72-gated degree-3 phase block (0.5) + disjoint-control CCX into q13 (1.0)
W03343 | 1.5 | 1.5 | not_cheaper | proposals/W03343.txt | b78-gated degree-3 phase block (0.5) + disjoint-control CCX output (1.0)
W02696 | 1.5 | 1.5 | not_cheaper | proposals/W02696.txt | Isomorphic to W02544: 1-CCX + 0.5-cost CCX HMR uncomputation of degree-3 carry
W02582 | 1.5 | 1.5 | not_cheaper | proposals/W02582.txt | Isomorphic to W02506: 1-CCX + 0.5-cost CCX HMR uncomputation of degree-3 carry
W03298 | 1.5 | 1.5 | not_cheaper | proposals/W03298.txt | Isomorphic to W03270: 1-CCX + 0.5-cost CCX HMR uncomputation of degree-3 carry
W02734 | 1.5 | 1.5 | not_cheaper | proposals/W02734.txt | Isomorphic to W02506: 1-CCX + 0.5-cost CCX HMR uncomputation of degree-3 carry
W03342 | 1.5 | 1.5 | not_cheaper | proposals/W03342.txt | Isomorphic to W03270: 1-CCX + 0.5-cost CCX HMR uncomputation of degree-3 carry
W02544 | 1.5 | 1.5 | not_cheaper | proposals/W02544.txt | 1-CCX + 0.5-cost CCX HMR uncomputation of degree-3 carry q36
W03859 | 1.5 | 1.5 | not_cheaper | proposals/W03859.txt | CSWAP q22 q1 q3 (1.0) + 0.5-cost CCZ uncomputation of degree-3 q23 on q0=1 slice
W03882 | 1.0 | 1.0 | not_cheaper | proposals/W03882.txt | CCX q17 q26 q0 + CCZ q0 q35 q40 gives degree-4 phase q17*q26*q35*q40 (requires 2 Toffolis)
W02906 | 0.75 | 0.75 | not_cheaper | proposals/W02906.txt | Residual cubic phase q16*q7*q8 + q30*(q7+q8)*(q16+W) has slice rank 2 (+1 CCX = 3 Toffolis)
W02937 | 0.375 | 0.375 | not_cheaper | proposals/W02937.txt | Degree-4 pure phase q7*q17*q18*q21 on 31/32 5-qubit states with 0 HMR requires 3 Toffolis
W02941 | 0.375 | 0.375 | not_cheaper | proposals/W02941.txt | Degree-4 pure phase q7*q17*q18*q21 on 60/64 6-qubit states with 0 HMR requires 3 Toffolis
W02924 | 0.75 | 0.75 | not_cheaper | proposals/W02924.txt | CCX u v c + CCZ u v c with 0 HMR and anc=0 cannot produce u*v*c_in from 1 CCX
W02921 | 0.75 | 0.75 | not_cheaper | proposals/W02921.txt | Degree-4 phase q0*q7*q21*q32*(b170^b360) + live q8 requires CCX + conditional CCZ
W02885 | 0.75 | 0.75 | not_cheaper | proposals/W02885.txt | 1-CCX carry (0.5) + 0.25-weight CCX HMR uncomputation of degree-3 carry q26
W02909 | 0.75 | 0.75 | not_cheaper | proposals/W02909.txt | Degree-3 phase block on b359&b173 (0.25) + 2 live CCX outputs on b359&m2 (0.50)
W02925 | 0.75 | 0.75 | not_cheaper | proposals/W02925.txt | Degree-3 phase block on b359&b201 (0.25) + 2 live CCX outputs on b359&m2 (0.50)
W02908 | 0.75 | 0.75 | not_cheaper | proposals/W02908.txt | Remove empty condition blocks; CCZ shares target wire q7 of CCX with 0 HMR and anc=0
W02959 | 0.75 | 0.75 | not_cheaper | proposals/W02959.txt | Isomorphic to W02909: degree-3 phase block (0.25) + 2 live CCX outputs (0.50)
W02972 | 0.75 | 0.75 | not_cheaper | proposals/W02972.txt | Cancel duplicate CX; degree-4 phase on b361&b159 requires conditional CCZ after CCX
W02930 | 0.25 | 0.25 | not_cheaper | proposals/W02930.txt | Merge mutually-exclusive b368/b369 CCZs via idle ancillas q8,q19 (static 2->1, exp 0.25 unchanged)
W02956 | 0.25 | 0.25 | not_cheaper | proposals/W02956.txt | Mutually-exclusive b366/b367 degree-3 CCZ branches (0.125 + 0.125 = 0.25)
W02948 | 0.25 | 0.25 | not_cheaper | proposals/W02948.txt | CCX q21 q7 q36 + CCZ q36 q18 q17 produces degree-4 phase q7*q17*q18*q21 (requires 2 Toffolis)
W02953 | 0.25 | 0.25 | not_cheaper | proposals/W02953.txt | Disjoint cubic phase q17*q18*q36_in cannot lie in [CCX q21 q7 q36, CZ] commutator ideal
W02944 | 0.25 | 0.25 | not_cheaper | proposals/W02944.txt | Isomorphic to W02948: degree-4 phase q7*q17*q18*q21 requires 2 Toffolis
W02947 | 0.25 | 0.25 | not_cheaper | proposals/W02947.txt | Disjoint cubic phase q0_in*q7*q18 cannot lie in [CCX q21 q17 q0, CZ] commutator ideal
