## Mission inv-window (task invsqrt): exact window resynthesis of the public invsqrt circuit beyond 12 wires
Circuit: /home/user/work/bundle/public_best/invsqrt.kmb (cost 97,746.90 = 62 × (1,281.47 mean Toffolis + 1,180.4 T / 4); 1,475 static
Toffolis, 41 rotations). The public lineage already ran an exhaustive search over every window of ≤ 12 wires (exact truth tables including
phases) and found 7 windows where 3 Toffolis became 2. Your job: push this further. (a) Windows of 13–18 wires using structured (not
brute-force) resynthesis: for a window, compute its exact action as a reversible map + phase polynomial (ANF / GF(2) algebra over the
window's input wires, using that many wires are constant or affine functions of others at that point — derive those relations by
simulation over all x), then minimize the number of AND gates needed (multiplicative complexity: shared products, rank arguments,
quadratic-form canonical forms). (b) Exploit global invariants: wires that are provably constant/affine on all 3,133,452 inputs at a point
make Toffolis reducible (check by full simulation, several HMR seeds). (c) Measurement-based uncomputation where a Toffoli still
uncomputes an AND. Every saved Toffoli removes 62 from the cost (0.063 %); 11 Toffoli-equivalents ≈ 0.71 % reaches the team goal.
Prove each rewrite on all inputs and all measurement outcomes, verify with the official verifier (`--shots-per-x 1`, several salts;
verifiers in /home/user/quantum-competition/verifiers), report exact numbers. Coordinate through REPORT.md: other agents (inv-cx, inv-q61)
also work on this circuit (inv-q61 on removing a qubit) — list every window you change with line ranges.
