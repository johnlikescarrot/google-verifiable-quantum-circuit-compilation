## Mission df-perm (task dfthcsos): cut angle-loader Toffolis with FREE row permutations of the public-best word table
Public best: /home/user/work/bundle/public_best/dfthcsos/ (299,672,192.42 = λ_eff 46.89352 × T_total 14,966 × Q 427; R,B,C = 8,143,44;
15 loaders [297,291,291,291,270,270,270,270,270,270,271,271,272,274,274] = 4,152; each forward loader Toffoli = −0.01336 % ≈ −40 k).
KEY FACT (lead checked the verifier code): the score is EXACTLY invariant under (a) any permutation of the 143 two-body rows b within a
group ρ, applied together to the angle_words rows (address 76 + ρ·143 + b), the U rows, and the b index of W (= lowercase w, (R,B,C));
(b) any permutation of the 8 groups ρ (permute U/angle_words blocks, W[ρ], H2_I[ρ]); (c) any permutation of the 76 one-body rows (the
verifier matches them to h1' eigenvectors one-to-one by |overlap|; check this on the official verifier before relying on it).
X^(ρc) = Σ_b w_b u_b u_bᵀ, λ, error_1/2, E_gap all unchanged. But the LOADERS depend on which address holds which word: address a = 16y + z
(76.25 y-blocks of 16 z-values); all y-functions are free (CNOT) after the 69 y-basis ANDs, z-structure is what costs (11 z-monomials;
products (A(y)⊕a(z))(B(y)⊕b(z)); padding cells a ∈ [1220,1232) and dead words are don't-cares). So rows can be re-ordered to create GF(2)
relations / lower the coded LSB-block ranks at ZERO accuracy cost — a lever nobody seems to have used.
Plan: (1) build the exact loader-cost model / planner for a given table (tools: bundle/df_coded_tools/ = scripts of agent df-coded which
re-emits the public loaders exactly and prices relations; bundle/df_c43_tools/ = exact error_2 model + exact loader checker exact_check.py
+ patch_emit.py; bundle/ours/prev_codex_bundle.tgz = our wave-1 relation planners); (2) search permutations (swaps of rows within a group
across y-blocks / z-positions, group order, one-body order) that reduce products for some loader without increasing others — note one
row's 15 batches feed all 15 loaders, so a swap changes every loader at those two addresses; (3) re-plan / re-emit only the affected
loaders, exact-check all 1,220 addresses × both passes × all HMR outcomes, then official-verify (salts "", robust-a, robust-b) with the
permuted submission.npz (permute U, W, H2_I and angle_words consistently; keep tree_edges, brot). Other agents df-cx (plain loaders 0–3)
and df-coded (coded loaders 4–14) change WORDS; you change ORDER only — keep your candidate based on the unmodified public words so the lead
can combine later, and report the permutation explicitly (perm.npy).
Environment notes for this sandbox: python3 (3.12) has kickmix 1.0.0 + numpy in the user site; pip install --user scipy if needed. The
dfthcsos official verifier with its reference FCIDUMP is in bundle/verifier_dfthc/dfthcsos/ (FCIDUMP is xz-compressed: `xz -dk` it in place
first; run from bundle/verifier_dfthc: `python3 dfthcsos/verify.py DIR [--salt S]`).
