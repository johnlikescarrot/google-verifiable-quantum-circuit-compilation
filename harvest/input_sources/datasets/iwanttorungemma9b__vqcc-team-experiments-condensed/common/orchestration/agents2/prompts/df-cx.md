## Mission df-cx (task dfthcsos): cut loader Toffolis of the public best candidate with our soft-word levers
Public best: /home/user/work/bundle/public_best/dfthcsos/ (299,672,192.42; lambda_eff 46.89352; loaders
[297,291,291,291,270,270,270,270,270,270,271,271,272,274,274] = 4152; Q 427). Each loader Toffoli removed = −2 T_total =
−0.01336 % ≈ −40.0 k. Our own best (305.65 M, different loader family, λ 47.17) and its methods are in bundle/ours/
(WRITEUP_final.md, LEAD_NOTES_prev.md, prev_codex_bundle.tgz with tools: exact loader checker exact_circuit_check.py, relation
planners, soft-word pricing/refit scripts). What gained for us: (a) "near-free" word changes — words whose Givens parent amplitude
is ~0 (squared 1e-33..3e-32) change nothing in accuracy but create GF(2) relations that cut products; (b) priced non-dead word
changes (shadow price of error_2 ≈ 1,892 score units per µHa) + W/H2_I refit, enabling LSB-block rank drops (20 → 18) that remove
products; (c) dead words (amplitude exactly 0) and padding cells a ∈ [1220,1232) as don't-cares.
First understand the public loaders' construction (download the public notebooks: syed3000/vqcc-own-circuit-portfolio-notebook,
kirilltym/quantum-circuits-four-loaders-eight-toffolis, kirilltym/quantum-circuits-pi-gauge-weight-refinement,
maoxin123/lb-24-94-chem-weight-refit-on-syed-loaders; note the npz has an `offset_W` key and W rank 44), find which of our levers
transfer, and apply them (start with the loader with most slack, e.g. 297/291 plain loaders and 272–274 coded ones). Exhaustively
check every changed loader (all 1220 addresses, both measurement outcomes) and official-verify (salts "", robust-a, robust-b).
Another agent (df-cl) works on lambda_eff/weights; coordinate through REPORT.md (state which batches/words you change).
