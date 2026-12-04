## Mission gfinv (task dqi): cheaper inversion / norm kernels for the DQI circuit

Context (dqi task): public-best DQI circuit (Q 892 = 840 syndrome I/O + 52 work; static Toffolis 395,675; our verified best 395,633 after
small edits; cost ∝ Q²·T). The circuit is built from a few arithmetic KERNELS repeated hundreds of times: GF(2^12) multiplications at 42
Toffolis (e.g. "main_scalar42"; synthesis fold products are k×42: 27,678 = 659×42 in synthesis, 25,536 = 608×42 in unsynthesis), GF(2^24)
multiplications at 99 Toffolis ("n_only_99": 56×99 in extract, 294×99 in unextract; chain products; multiply-by-conjugate 99 in each
unsynthesis division), inverse kernels (inverse12: products 25 / norm 15 / scalar 18 Toffolis; inverse24 norm 42 …), steps of 84, etc.
99 = 9 × 11 is the standard composition GF(2^24) = GF(16)^6 (μ_2(4) = 9, μ_16(6) = 11 by interpolation); 42 = 6 × 7 = GF(8)^4.
So a lower BILINEAR RANK (multiplicative complexity) formula for a kernel saves Toffolis at EVERY occurrence: 42 → 41 ≈ −1,300+ Toffolis
(≈ −0.35 %), 42 → 40 ≈ −0.7 %, 99 → 97 ≈ −0.4 % — the team goal needs ≈ 2,800 (0.71 %), and gains add up.
Testbed: /home/user/work/bundle/dqi_sections/ = the six arithmetic sections of the public best as text (extract, synthesis, convert,
unconvert, unsynthesis, unextract .kmx.xz; full-circuit line ranges in section_lines.txt; stream them, never load all lines as Python
objects; the full circuit is 529 MB and does not fit here). Official verifiers (dqi, invsqrt) in /home/user/work/bundle/verifiers_small/
(run from that dir); python3 (3.12) already has kickmix 1.0.0 + numpy (user site); install scipy etc. with pip --user if needed.
Method: (1) locate every occurrence of your kernel class in the sections (pattern of CCX between CNOT layers; same control/target
structure), cluster occurrences by exact gate pattern up to qubit relabeling; (2) extract the exact bilinear map of one representative
by simulating it standalone in kickmix (inputs a, b registers, output register; check linear layers are invertible) — note the field basis
used (tower / polynomial / normal); (3) search for a lower-rank decomposition of that bilinear tensor over GF(2) (literature first: search
arXiv/papers for the best known bounds on μ_2(n) and for rank decompositions of GF(2^n) multiplication — e.g. Barbulescu–Detrey–Estibals–
Zimmermann "Finding optimal formulae for bilinear maps", Cenk–Özbudak, Ballet et al., Chudnovsky–Chudnovsky algorithms; then flip-graph /
local search (Kauers–Moosbauer style) or SAT on the tensor, in any basis reachable by free invertible linear maps on a, b and the output);
(4) emit a replacement kernel with the SAME interface and no extra scratch qubits (products realized in place by CNOT preprocessing on
a/b between Toffolis), prove it equal to the original (exhaustively if 2^(2n) is small, else algebraically + ≥ 10^6 random tests), and
produce a splice set: for every occurrence, full-circuit half-open line range + sha256 of the original segment + replacement text. The
lead applies it to the full circuit and runs the official verifier. Write `LEAD REQUEST: …` at the top of REPORT.md when ready.
Coordinate through REPORT.md with the other kernel agents (gf12, gf24, gfinv) and do not edit lines another agent claims.
Your kernel class: inverse12 (products 25, norm 15, scalar 18), inverse24 (products/norm/scalar), the 42-Toffoli 24-bit norm, phase_inverse34-like fix-ups; e.g. better addition chains / Itoh–Tsujii schedules, norm maps with fewer ANDs, merged norm+inverse, shared subproducts.
