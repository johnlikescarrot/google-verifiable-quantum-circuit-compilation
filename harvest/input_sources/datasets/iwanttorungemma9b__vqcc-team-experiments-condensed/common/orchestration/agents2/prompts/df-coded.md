## Mission df-coded (task dfthcsos): cut Toffolis of the CODED angle loaders 4–14 of the public best by priced word changes
Public best: /home/user/work/bundle/public_best/dfthcsos/ (299,672,192.42 = λ_eff 46.89352 × T_total 14,966 × Q 427; loaders
[297,291,291,291,270,270,270,270,270,270,271,271,272,274,274]). Each forward loader Toffoli removed = −2 T_total = −0.01336 % ≈ −40.0 k.
Ownership: YOU own coded loaders 4–14 and word batches 4–14 (loader k depends on batches k−1 and k; loader 4 also depends on batch 3,
which another agent (df-cx) owns — do not change batch-3 words). df-cx owns plain loaders 0–3 / batches 0–3.
What another agent already recovered about the public loaders (df-cx): 217 products in loader 0, 216 in 1–3, 195 in 4–14; five carried
low monomials are bit7 XOR bit6 (masks 3,5,6,9,10); helpers disappear progressively (batch 10 loses 5, batch 12 loses 3, batch 13 loses 9,10);
true infrastructure cost 80 (loader 0), 75 (1–9), 76 (10), 75 (11), 77 (12), 79 (13–14); five triple blocks per loader; feature ranks 434 (0),
432 (1–3), 390 (coded); near-dead mask (parent² < 1e-30) has 1,385 cells: per batch [6,6,4,51,61,87,34,84,120,109,135,207,124,185,172].
Tools (bundle/df_c43_tools/, from a finished local agent): core.py + moves.py = exact error_2/λ model (matches the official error_2 to 1e-13),
fast weight solver and EXACT single-word-move pricing (it screened all 167,506 ±1 moves); patch_emit.py = insert extra products before a
loader's first HMR at 1 Toffoli per pair of changed cells (loaders 1–14; exact-checked on 7, 8, 14), exact_check.py = generalized exact
loader checker (all 1,220 addresses, both passes, all HMR outcomes), loader_sim.py, window_scan.py. Our wave-1 methods and tools:
bundle/ours/WRITEUP_final.md, bundle/ours/LEAD_NOTES_prev.md, bundle/ours/prev_codex_bundle.tgz (relation planners, LSB-rank tools).
Levers that worked for us (wave 1): near-free word changes (parent amplitude ~0) that create GF(2) relations and remove products; priced
non-dead word changes (error_2 shadow price ≈ 1,892 score units per µHa; re-fit W/H2_I afterwards) that drop a coded loader's LSB-block rank
(20 → 18) and remove products; dead words and padding cells a ∈ [1220,1232) as don't-cares. Net gain must stay positive after the weight
refit (one loader Toffoli ≈ 21 µHa of error_2 budget). Every changed loader: exact check, then official verify (salts "", robust-a, robust-b).
