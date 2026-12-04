## Mission pm-inv (task invsqrt): mine Gu et al. 2610.22367 (hhl-angle, gaussian, coulomb-potential) + function-evaluation literature
## for ideas that cut OUR invsqrt cost Q x (Toffolis + T/4)
Public best: bundle/public_best/invsqrt.kmb = 97,746.89 (Q 62, mean Toffolis 1281.47, T/4 = 295.09 from 41 rotations at eps 2.434e-13
each; rotation T = 0.56 log2(1/eps) + 5.3; worst |err|/tol 0.99932 at x = 161). Read the invsqrt section of the task PDF
(/home/user/quantum-competition/verifiable_circuit_compilation.pdf) and the verifier (/home/user/quantum-competition/verifiers/invsqrt/).
Many local levers are exhausted (angle LP, rotation deletion, 61-qubit liveness, window resynthesis, peephole) — see bundle/ours and
LEAD_NOTES. Score sensitivities: Q 62 -> 61 alone = +1.6 % on invsqrt (would beat our overall target); -16 Toffoli-eq = -1 %.
Questions: how does hhl-angle (a reciprocal / arcsine-type function of a register, 1,348 T at 115 Q) compute its function — Newton
iterations, piecewise polynomials, QROM/table + interpolation, bit-serial algorithms, MBU, phase-kickback tricks? What do gaussian and
coulomb-potential (1/r) do? Transfer each to 1/sqrt(x) with OUR precision/tolerance spec and estimate Q x (T + T_rot/4) for an
alternative architecture (e.g. fewer qubits at somewhat more Toffolis: Q 50 at 1,600 Toffoli-eq beats us). Related literature:
Häner et al. (piecewise polynomial quantum arithmetic), Poirier (exp/Gaussian evaluation), Bhaskar et al. (Newton for inverse sqrt),
Gidney windowed arithmetic & halving addition cost, Babbush et al. kickmix paper (2026), fast inverse-sqrt bit tricks, CORDIC-like
shift-add schemes, digit-recurrence (non-restoring) square root, and the phase-rotation output encoding of this task. Build and
evaluate alternative circuits (kickmix CircuitBuilder) with the official verifier (reduced shots that cover every x, several salts).
## Common to all paper-mining agents (pm-dqi, pm-inv, pm-chem)
Goal: break our plateau with NEW, TRANSFERABLE ideas from the literature, then prototype the best ones. Gate-level surgery on the
heavily optimized public circuits has saturated (many agents found 0–0.01 %); leaders are ~1.7x ahead of the public portfolio, which
implies algorithmic / architectural differences. Your job is to find them.
Primary source (read it FIRST, fully): Gu, Kemeny, Yelin, Lukin, "Discovering state-of-the-art quantum circuits with large language
models", arXiv:2610.22367 (2026), and its code https://github.com/andigu/uncompute (Apache-2.0; `git clone --depth 1`; LaTeX source:
`curl -L -o p.tgz https://arxiv.org/e-print/2610.22367`). It uses the SAME kickmix circuit model (classical reversible gates, X-basis
measurement-based uncomputation, diagonal phases) and a Toffoli x qubit cost. Its tasks include dqi-reed-solomon (5.1e6 -> 4.4e5 T,
Q 1938 -> 1837), dqi-hermitian, hhl-angle (1.6e4 -> 1,348 T, Q 300 -> 115), coulomb-potential, gaussian, chemistry-fe2s2 (5.5e4 -> 1.5e4 T,
Q 139 -> 126), lattice-gauge-plaquette, modinv-point-add (divsteps / euclidean). For each relevant task read its circuit.py / builder
code, meta.json, results, liveness plots: extract the concrete TRICKS (not just the headline numbers). Also read the paper's discovery
methodology (search loop, mutation operators, evaluator, what made the LLM search succeed) — we want to copy what works.
Then follow references and related work that matter for YOUR task (arXiv listings/abstract pages are fine to fetch; local copies of
the competition seed paper 2610.23832, Zhu–Sundaram–Low 2406.18030 QROM/QLUT design space, THC 2011.03494, 2211.01133 are in
/home/user/work/bundle/papers/). Optional tool: kickmix-engine (Rust re-implementation of kickmix + verifiers, Apache-2.0, claims
5–10x speed): `pip install --user https://github.com/manwithacat/kickmix-engine/releases/download/v0.5.0/kickmix_engine-0.5.0-cp312-abi3-manylinux_2_28_x86_64.whl`
— use it ONLY for fast screening; every claim must come from the unmodified official verifier.
Deliverables (in /home/user/work/out/):
1. IDEAS.md (within 2 h, keep updating): ranked table — idea, source (paper section / repo file / reference), where it applies in OUR
   circuit (section, kernel, line ranges if known), mechanism, estimated saving (Toffolis / qubits) with the arithmetic shown, risks,
   cheapest decisive test. Rank by expected score gain x probability / cost. Mark ideas already tried by us (see LEAD_NOTES,
   EXPERIMENT negatives in bundle/ours) as such.
2. Then PROTOTYPE the top 1–3 ideas yourself (reduced instance / kernel testbed / exact checker), with official-verifier evidence
   where possible; CANDIDATE READY protocol as in BRIEFING if you get a full-size gain.
3. REPORT.md as usual (executive summary first). Keep the paper notes concise; copy no large files into out/ (> 5 MB).
Licensing: credit authors; public code is Apache-2.0; do not publish anything.
