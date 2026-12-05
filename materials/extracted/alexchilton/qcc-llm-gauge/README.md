LLM-iterated gauge optimiser for the DF-THC chemistry task (dfthcsos) of the Google Quantum AI circuit compilation competition.

WHAT IT DOES. The chemistry circuit's cost is roughly lambda x Toffolis. Each slice of the factor [W; H2_I] may be rotated on the right by any orthogonal matrix: that keeps the Gram matrix, so the Hamiltonian, unchanged, and leaves the angle words and the angle-loading circuits untouched. A rotation that lowers the column L1 sum lowers lambda, so the cost. gemini_gauge.py exposes optimise_gauge(a, iterations) for that.

HOW WE GOT IT. Idea (LLM iteration on the generator code against the official verifier, as in ShinkaEvolve / AlphaEvolve): Alekh. Our implementation: a task file (goal, the one function that may change, the invariants, a stop rule) and a scorer that builds the 25 chemistry circuits with the candidate and runs the competition's official dfthcsos verifier (about 80 s); score = reference cost / verified cost. The agent was Gemini in Google's Antigravity IDE, editing, scoring and keeping the best in a loop. A ShinkaEvolve run (island evolution) with a local Qwen 30B model on the same task found 0 improvements in 15 generations; Gemini's first try improved.

WHAT IT FOUND. Magmucot's optimiser was a Cayley-transform descent in three smoothing stages. Gemini replaced it with Riemannian conjugate gradient (Polak-Ribiere, restarts), longer stages with cached losses, periodic SVD re-orthogonalisation and Givens coordinate-descent sweeps.

RESULTS (official verifier, all PASS):
- Magmucot factor (65,60,30): cost 2.0394e9 -> 2.0344e9 (try 1), score 1.6454 -> 1.6508 (try 3).
- Ozer factor (32,60,30): 1.19209e9 -> 1.18600e9 (-0.51%).
- Artem's Compressed Group Compiler (same 36,861 Toffolis): 1.17492e9 -> 1.16888e9 (-0.51%), lambda 48.44 -> 48.19.
- Artem's Progressive Group Compression (same 36,022 Toffolis): 1.12815e9 -> 1.12606e9 (-0.19%). This version adds two more Gemini rounds (more stages, multiscale Givens sweeps, seeded orthogonal basin-hopping).

CREDITS. Base gauge code: Magmucot, Clean Workspace Reuse (Apache-2.0), with its upstream notices. Factors and circuits it is applied to: Ahmed Berat Ozer (DF-THC Group Compression), Artem1410 (Compressed Group Compiler, Progressive Group Compression), all Apache-2.0.

- `gauged_8229861b3ee2.npz` (2026-10-27): our gauge on heliosli's J5 chemistry (2026-10-27 version, on mrmeows's C59 table); column L1 sum 1115.572 -> 1113.763, Gram drift 3.7e-12; official verifier 3.76434e8 -> 3.76140e8.
- `gauged_e5ee2f8c9ab2.npz` (2026-10-27): our gauge on Michael Rustad's R10 C46 four-word chemistry (423 Q); column L1 sum 1128.337 -> 1125.946, Gram drift 2.3e-12; official verifier 3.69005e8 -> 3.68629e8 (-0.10 %).
- `gauged_5c352f0a199d.npz` (2026-10-27): our gauge on Ahmed Berat Ozer's v9 chemistry (431 Q, on Rustad's C46); column L1 sum 1110.794 -> 1110.784, Gram drift 6.9e-13; official verifier 3.551868e8 -> 3.551853e8 (-0.0004 %).
- `gauged_a60e21cb3804.npz` (2026-10-27): our gauge on busyaprime's weight refit of Özer's v9 chemistry; column L1 sum 1108.533 -> 1108.526, Gram drift 6.1e-13; official verifier 3.550651e8 -> 3.550641e8 (-0.0003 %).
