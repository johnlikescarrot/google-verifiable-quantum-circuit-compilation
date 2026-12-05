## Mission df-xor-a (task dfthcsos): the cheapest CONTRACT-COMPLIANT angle loaders for given words
Build a loader compiler whose circuits are genuine XOR oracles for arbitrary payload, for the best known words (public Heliosli
npz, in bundle/public_best or prev outputs; or any verified npz), and minimize forward Toffolis per loader within 128 qubits.
Ideas: products computed into clean workspace ancillas, fanned out by CX into word bits, erased by MBU (HMR + CZ) — no word bit used
as scratch; low/high monomial caches in genuine clean workspace (group-at-a-time if needed); shared decompositions across adjacent
batches; exact row/edge symmetries (row permutation and disjoint-edge commutation are verified score invariants); the fixed-C
counting bound analysis in your previous BRIEFING still applies to genuine XOR oracles. Report per-loader Toffolis vs the non-compliant
public numbers so the lead knows the price of compliance.
