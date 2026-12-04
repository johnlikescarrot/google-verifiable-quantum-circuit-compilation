## Mission pm-chem (task dfthcsos): mine Gu et al. 2610.22367 (chemistry-fe2s2, coulomb, gaussian) + QROM / state-prep / rotation-
## loading literature for ideas that cut OUR dfthcsos cost lambda_eff x T_total x Q
Public best: bundle/public_best/dfthcsos/ = 299,672,192.42 (lambda_eff 46.89352, T_total 14,966 = 2 x 4,152 angle-loader Toffolis +
6,662 fixed state-prep/Givens model, Q 427; R,B,C = 8,143,44; brot 8; J 5; 15 angle loaders, each forward loader Toffoli = -0.0134 %).
The verifier prices state prep with a fixed formula (scoreinfra/costs_prepare.py SpinFreeData_V1; Q = 124 persistent + 303 temporary
from the inner state prep; angle circuits capped at 128 qubits: 11 selection + 40 persistent + 77 temporary), so the levers are
(i) the angle-loader circuits (ANGLE_k kmb, Boolean functions of the 11-bit address -> 8-bit words), (ii) the factorization itself
(lambda via weights/rows under the error_1/error_2/E_gap gates; R=6/7 proven infeasible, C=43/42, brot 7, J 4 all negative),
(iii) exact free symmetries (row/group permutations — agent df-perm). Read bundle/ours/WRITEUP_final.md and the verifier
SCORING_README (bundle/verifier_dfthc/dfthcsos/) first.
Questions: what does chemistry-fe2s2 change to go 5.5e4 -> 1.5e4 T (QROM variant, select-swap, unary iteration, rotation synthesis,
phase-gradient adders, Givens/Majorana rotation loading, data compression of the table)? Which of those apply to our angle loaders
(a QROM-like table of 1,220 x 8-bit words split into 15 loaders under a 128-qubit cap; multiplicative-complexity view: each loader
Toffoli is an AND in an XOR-AND network of the address bits) — e.g. multiplicative-complexity minimization (mockturtle/ABC XAG
rewriting, exact MC synthesis of small functions), better word encodings, sharing products across loaders, dirty-qubit QROM
(Low–Kliuchnikov–Schaeffer), Berry et al. 2019 sparse/low-rank qubitization tricks, Zhu–Sundaram–Low QLUT trade-offs, and the
competition seed paper's own DF-THC block-encoding notes (bundle/papers/2610.23832/GH_notes). Tools: bundle/df_coded_tools/
(exact re-emission + pricing of the public loaders), bundle/df_c43_tools/ (exact error model, exact loader checker), verifier in
bundle/verifier_dfthc/ (FCIDUMP xz-compressed: `xz -dk` first). Coordinate with df-cx (plain loaders 0–3), df-coded (coded loaders
4–14), df-perm (row permutations) via LEAD_NOTES; propose cross-cutting ideas to the lead.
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
