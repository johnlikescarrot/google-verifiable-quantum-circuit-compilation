CANDIDATE READY: /home/user/work/out/candidates/affine4_relaxed_cache_k0_isabe_jacobi cost 303426713.7695 (xor_contract PASS)
# df-arch: compliant loader architecture search

## Executive summary

An exact relaxed z-cache lifetime planner found an additional verified saving on ANGLE_0: its optimal four-phase schedule reduces cache computes from 12 to 11 while requiring a valid factorization at compute, erasure, and final cleanup. Stacked with the exhaustive low-four-bit affine conjugations on ANGLE_2/8/10, forward loader Toffolis fall to 4,246. The newer isabe11am00re `W/H2_I/offset_W` refit is stacked with these compliant loaders. An exact pairwise Jacobi copy-gauge pass then lowers the official score to 303,426,713.7695 (`lambda_eff` 46.89198912546992). The accepted package passes the arbitrary-payload XOR contract at two seeds × 8 trials and the official verifier at three salts. The k=4 loader remains 195 shared products + 69 y-basis ANDs + 14 z-cache ANDs. The all-loader relaxed cache sweep is complete; no other loader improves.

The requested hybrid unary/ANF sweep h=1..6 bottoms at 1,275 ANDs; extending to h=7 and exhaustively translating the address lowers this to 1,234 (shift 12). The best of 495 one-Toffoli address shears is 1,262 including encode/decode. Padding-independent hybrid bounds bottom at 390 for h=1..6; the h=7 full-leaf controlled terms alone exceed 1,100. The in-cap direct QROM/QROAM formula bottoms at 650 Toffolis (k=2, 50 scratch qubits). These routes are uncompetitive with 278.

I rebuilt the known cap8s_v3 family, byte-identical across all 15 loaders and its submission NPZ. It passes the bundled XOR-contract checker at 2 seeds × 8 trials and the official verifier at `default`, `robust-a`, and `robust-b`; score is 303,596,804.8559. This satisfies the numeric bar, but is a verified fallback baseline, not a new architecture result. Candidate artifacts are in `out/candidates/cap8s_v3_rebuilt/`.

Deep XAG remains the only priced architecture with a theoretical route below 278: the bundled counting bound is 180–182 ANDs. That is a bound only. Local MC/XAG rewrites found no savings. Exact K=9/K=7/K=8 searches and CEGIS through K=13 timed out without a full-table witness or proof. A K=12 CEGIS search using one counterexample per refinement reached 62 sample addresses and then timed out; the last sample still had 1,124 full-table mismatches.

Follow-up scheduling and coordinate-cut experiments also found no new loader. An exact liveness certificate shows that every pair among the 69 y-basis values and 11 nonlinear z masks for k=4 is directly used by a common product; any no-recompute schedule therefore needs 80 simultaneous scratch slots, over the 77-slot cap. Recomputing y-basis values to make z-cache slots trades at least one added AND per slot for at most one saved cache AND. Of the 330 coordinate 7/4 partitions, only six preserve the minimum 77 active y rows. A canonical basis factorization costs 1,140 products; fixed-fanout mixed-tensor transport costs 630–1,084 on the other five and ties the original split at 195. These are exact construction prices, not lower bounds on arbitrary tensor decompositions.

The fixed-fanout transport was extended to row-conditional affine shears, prefix-preserving Toffoli shears, and parity-controlled Toffoli shears. The 252 single-linear shears cost 388–397 products; 128 random dense shears have best 749; 70 prefix-preserving Toffolis have best 195 before two encode/decode Toffolis; and 128 parity-controlled shears tie at 195 before encoding. An output-basis anneal (32 restarts, 25,000 row-XOR proposals each) did not beat the standard output-bit basis's 290-product rank estimate. None improves the 195-product source plan.

Continuation completed an exact fixed-fanout screen of all 2,046 coordinate partitions p/q=1/10 through 10/1, plus zero completion, one-CNOT, random GL, and nonlinear address encodings. No result beats 195 products with workspace-feasible infrastructure; the best low-product extreme cuts need hundreds of basis ANDs. An exact GF(2) span audit also found all 195 product functions independent modulo the full free y/z-function space, so the existing product list has no removable XOR redundancy. An exhaustive low-address affine-conjugation screen later found a verified 3-Toffoli/pass gain. Follow-up exact clique and gauge screens closed the currently compatible cache-refit family without another saving.

Continuation after the final acceptance rerun added three closure checks: the six GL(2,2) gauges of each fixed rank-2 mixed matrix cannot break any of the 55 nonlinear z-mask pairs; the 12 invalid padding cells cannot lower any of the 195 active fixed-fanout matrix ranks below 2; and an optimistic 40-bit-stripe SELECT-SWAP estimate is 2,166 Toffoli-leading terms under 77 workspace qubits. Exact deep-XAG searches show k=4 output bit 0 needs more than two ANDs; K=3 timed out both before and after operand-swap symmetry breaking. These results leave global alternate-fanout synthesis or a materially different deep-XAG method as the open routes; no new candidate was produced.

The all-loader affine screen was subsequently closed with a clique lower-bound sweep over every affine map and exact planner refinements of every possible low-cache-bound class. Only k=0/2/8/10 had maps whose clique lower bound could beat the current count; k=0's 48 candidates reduce to two planner-equivalence classes, both optimal at 12, while k=2/8/10 reach their 13-cache lower bounds. A per-product GL(2,2) gauge refit across all 15 original decompositions and the three winning affine loaders left each need score unchanged and found no lower returned cache plan. The deep-XAG route remains open, but current bounded searches are time-limited rather than infeasibility proofs.

Latest continuation (2026-11-08 04:57 UTC): exhaustive pricing of the 16,384 independent batch-boundary commutations found no useful schedule, and a longer legal-commutation anneal that improved its rank surrogate emitted at 5,152 Toffolis/pass (official score 339,708,171.16). Global AREF=0.02 masked-bit completion has no improving one- or sampled two-bit move. A new exact rowwise Givens sign gauge gives 2^1220 zero-error representations. Two exact-rank coordinate passes and a 5,000-step gauge anneal accepted no improving move; every anneal proposal preserved the 4,519 rank price. A random half-gauge plus AREF=0.02 mask co-design also had no improving one-bit move or annealed completion. The current best package remains unchanged and was freshly rechecked: SHA manifest valid, XOR contract passes at two seeds, and official verification passes at three salts. Deep-XAG remains unresolved; the latest two-thread K=3 exact search also timed out without a witness or proof.

Latest resumed continuation (2026-11-08 05:58 UTC): exact weight-7/8 fanout-chain sweeps and the 64 best-map two-shear compositions found no cheaper loader. Normalized exact XAG SAT proves output bit 0 needs at least 4 ANDs, but K=4 timed out after 601 solver seconds without a witness or proof. The accepted candidate was freshly checked: all 41 manifest entries pass, arbitrary-payload XOR contract passes at seeds 314159/271828 with 8 trials each, and official verification passes at default / robust-a / robust-b with score 303,426,713.76954746. Candidate files remain unchanged.

## Claims table

| Claim | Evidence | Status |
|---|---|---|
| k=4 rank-2 compliant baseline uses 278 ANDs: 195 products + 69 y-basis + 14 z-cache | Rebuilt with bundled emitters/plans; all 15 KMB hashes match the published cap8s_v3 provenance | Verified fallback baseline; not a new architecture |
| cap8s_v3 rebuild satisfies the arbitrary-payload XOR contract | Bundled checker, unmodified; official scoreinfra; seeds 12345 and 98765 × 8 trials; 0 bad shots | PASS; evidence in `out/candidates/cap8s_v3_rebuilt/xor_contract.json` |
| cap8s_v3 rebuild passes the official verifier at 3 salts | Official competition `verify.py`, default / robust-a / robust-b, 78,080 shots each | PASS; score 303,596,804.8559; candidate JSONs included |
| Hybrid unary/ANF h=1..6 exact zero-padding architecture counts are 3,059 / 2,037 / 1,527 / 1,400 / 1,337 / 1,275 | Exact k=4 words, Möbius transforms, shared monomial accounting; `research/dfarch_k4_architecture_prices.json` | Architecture screen; no circuit emitted |
| Hybrid cost remains above 278 for any padding completion within this model | Full-leaf rank + monomial basis lower bounds: best h is 3 at 390 ANDs | Lower-bound evidence; padding cannot alter full leaves |
| 32 random affine re-encodings do not help the hybrid model | Screened GL(11,2) maps; best zero-padding lower estimate 1,751 ANDs | Bounded negative |
| Every one-Toffoli triangular address shear was screened | 495 maps `a_i ^= a_j&a_k`; best zero-padding estimate including encode/decode 1,262 | Bounded negative |
| Every XOR translation of the 11-bit address was screened for hybrid h=1..7 and pure ANF | 2,048 shifts; best hybrid 1,234 at h=7, shift 12; pure ANF minimum after submonomial closure 2,036 | Exact finite-family screen; not competitive |
| One-Toffoli nonlinear address conjugates | 256 random full GL(11,2) conjugates: best 1,247 including encode/decode; 256 y-preserving conjugates: best 1,236 | Bounded screens; neither competitive |
| QROM output expansion cannot beat 278 in the priced parameter range | QROM compute formula gives best in-cap point k=2: 650 Toffolis and 50 scratch qubits; k=4 costs 425 but needs 129 scratch qubits | Formula price from bundled QROM paper; no circuit emitted |
| Deep XAG can reach 180–182 ANDs | Counting bound in task prompt and bundled DF-MC report | Lower bound only; no synthesis |
| Streaming y-basis values can free scratch for all 11 z masks without recomputation | Exact direct-use analysis: all 2,346 y/y, 55 z/z, and 759 y/z pairs share a product sink; interval Helly forces 80 simultaneous live values | Impossible under 77 scratch slots for this decomposition |
| Recomputing y-basis values can reduce total ANDs by freeing z-cache slots | Each released slot costs at least one extra y-basis AND; one additional z slot can save at most one recomputation among 11 masks | No net saving in this trade for the fixed decomposition |
| An alternate bit-permuted 7/4 cut reduces the simple exact product plan | Exact screen of all 330 coordinate cuts; six preserve 77 y rows, each canonical y-basis/z-ANF plan has 1,140 products | Negative for this canonical construction; not a lower bound on all decompositions |
| Fixed-fanout rank-2 transport improves alternate minimum-support cuts | Exact transformed-table checks on all six cuts; product counts 1,084 / 672 / 672 / 630 / 630 / 195 | No gain; fixed-fanout construction, not a tensor-rank lower bound |
| Row-conditional affine address shears reduce k=4 product count | 252 single-linear shears (388–397), 128 random dense shears (best 749); all exact checks pass | Bounded negative; identity map remains best at 195 |
| Prefix-preserving nonlinear shears reduce total products | 70 raw Toffoli shears (best 195 before +2 wrapper Toffolis); 128 parity-controlled samples all tie at 195 before wrapper | No net product saving; nonlinear conjugation adds encode/decode cost |
| Invertible linear output basis reduces product rank | 32 annealing restarts × 25,000 row-XOR proposals; best estimate stayed 290 vs 195 for source plan | Bounded local-search negative; basis gates omitted |
| Changing rank-2 factor bases exposes shared rank-one products across fan-outs | 32 randomized local searches over six GL(2,2) factorizations for each of 195 fanouts; all retained 390 rank-one terms and 195 products; exact reconstruction passes | Bounded negative for this factor-basis neighborhood |
| Shared Shannon/Davio recursion gives a compact deep-XAG | 34 variable orders (natural, reverse, 32 random); best exact shared-DAG count 2,918 ANDs | Bounded negative; zero completion and no workspace/liveness optimization |
| Fixed-fanout rank-2 transport improves under coordinate split changes | 2,046 cuts across p/q=1/10..10/1, exact mixed-tensor reconstruction each; minimum 195 products at the natural 4/7 and 7/4 orientations | Bounded negative for this extension/fanout construction; not a lower bound on arbitrary decompositions |
| Address re-encoding lowers rank-2 product count | 56 cross-block CNOTs, 128 random GL maps, all 495 coordinate Toffoli shears, 128 two-shear maps, and 128 conjugated-Toffoli maps | Bounded negative; minimum with wrapper costs is no better than 197 products |
| The 195 source products contain removable linear redundancy modulo free y/z functions | Exact GF(2) rank audit: free basis rank 92, free-plus-products rank 287; all 195 products have nonzero fanout | No deletion possible within this product-function family; alternative/deeper products are not bounded |
| An invertible basis change among the 195 global fanout matrices can reduce product count | Exact GF(2) rank 195 for the 195 active 76×15 mixed matrices; 5 additional fanout rows are zero. Each nonzero matrix costs at least one product in any such basis | Lower bound 195 within invertible recombinations of the current grouped matrix family; this does not bound new nonlinear product functions |
| Equivalent GL(2,2) gauges of the 195 rank-2 factors can lower the k=4 z-cache floor | All 195 factor matrices × six exact gauges; best of 16 coordinate-descent restarts retains all 55 co-occurrence pairs; a separate per-pair audit finds at least one matrix that requires each pair in all six gauges | No cache reduction within independent GL(2,2) factor-basis changes; exact Helly floor remains 14 |
| Arbitrary padding completion can reduce the k=4 fixed-fanout product count or z-cache needs | Exact GF(2) ranks of 200 fixed-fanout matrices on the 75 fully valid rows y=1..75: 195 have rank 2 and 5 have rank 0; all 55 mask pairs have gauge-invariant witnesses | No reduction within this fixed fanout basis or its six factor gauges; other fanout bases and deep XAG remain open |
| Two composed distinct quadratic y-controlled z translations improve k=4 rank-2 cost | All 41,041 unordered pairs of 287 distinct maps, exact table reconstruction for every pair; minimum 328 products before cache cost, versus 209 baseline | Exact finite-family negative; JSONL and postcheck in `research/dfarch_yz_shear_quadratic_pairs*` |
| Striped SELECT-SWAP fits the 77-work-qubit loader budget at useful Toffoli cost | Optimistic paper leading-term screen over bus widths 1..40 and powers-of-two lambda; best is 14-bit bus, lambda=4, estimated workspace 67, 2,166 compute-copy-uncompute Toffoli-leading terms | Formula estimate only; far above 278 ANDs and no emitter built |
| k=4 output bit 0 has a small deep-XAG circuit | Exact full-valid-address SAT: K=2 UNSAT (12,264 variables, 21,960 clauses, 6,100 XOR rows); K=3 timed out after 173.1 s | K=2 lower bound for this one output only; timeout is inconclusive and says nothing about full multi-output loader |
| Low-address affine conjugation improves three compliant loaders | All 322,560 GL(4,2)×translation maps screened per loader; exact sequence-aware cache MILP; exact circuit self-check | ANGLE_2/8/10 each save one cache AND; final candidate passes XOR contract at two seeds and official verifier at three salts |
| Affine-conjugated candidate has score 303,476,663.6589 | Official verifier at default / robust-a / robust-b, 78,080 shots each; 4,247 loader Toffolis per forward pass; T=15,156, Q=427 | **Official-verify PASS**; candidate artifacts and SHA-256 manifest in `out/candidates/affine4_cache_k2_k8_k10/` |
| Affine-conjugated candidate satisfies the arbitrary-payload XOR contract | Bundled checker, seeds 12345 and 98765 × 8 trials on all 15 loaders; 146,400 shots per seed, zero errors | **PASS**; logs and JSON in candidate directory |
| No further cache reduction exists in the screened GL(4,2)×offset family on current decompositions | Exhaustive co-occurrence clique lower bound for all 322,560 maps × 15 loaders; exact MILP on every strict-improvement class | k=2/8/10 attain 13; k=0's 48 possible maps reduce to two exact planner classes at 12; no other loader has a lower bound below its baseline |
| GL(2,2) rank-2 factor gauge refit further reduces a current loader's cache count | 8 restarts × 3 coordinate passes on all 15 original decompositions and affine k=2/8/10; exact residual separability and sequence-aware MILP | No reduction: need scores unchanged and no returned plan is below baseline; some four-phase MILPs timed out with baseline incumbents |
| Relaxed retained-cache lifetime reduces k=0 z-cache computes | Exact MILP over P=3/4/5; each new cache has a compute-time factorization, each dropped cache has an erasure-time factorization, and the final set is closed; exact emitter replay | P=4 and P=5 optimal at 11 versus 12 baseline; emitter builds 297-Toffoli, 128-qubit k=0 loader |
| Sparse, affine, and one-gate nonlinear address maps improve k=4 rank-2 loader cost | Exact sparse shear set through weight 4 (12,950 maps including identity), all 2,304 low-z affine automorphisms, all 32 one-Toffoli low-z maps and 1,024 pairs, and all 294 domain-preserving y-controlled Toffoli shears; exact table reconstruction and cache clique floors | Bounded exact negative: no priced map beats the 209 baseline; see continued screen section for each family and wrapper cost |
| Affine low-four-bit maps improve relaxed k=0 beyond 11 caches | The 48 maps whose clique bound is 11 reduce to two exact planner-equivalence classes; relaxed MILP solves P=3/4/5 for each class | Both classes are optimal at 11 for P=4/5; identity already reaches the floor |
| Relaxed five-phase caching improves the k=4 loader | Extended exact MILP solve, P=5, 600-second limit; optimal incumbent and dual bound both 14.0022 | Optimal at 14 cache computes, equal to baseline; no k=4 saving |
| Affine + relaxed-cache candidate passes arbitrary-payload XOR contract | Unmodified bundled checker, seeds 314159 and 271828 × 8 trials on all 15 loaders; zero bad shots (146,400 shots/seed) | **PASS**; fresh candidate evidence in `out/candidates/affine4_relaxed_cache_k0/` |
| Affine + relaxed-cache candidate passes official verifier | Official verifier, `default`, `robust-a`, `robust-b`; 78,080 shots each | **PASS**, score 303,436,616.59319645, T=15,154, Q=427; manifest passes |
| A newly discovered deep loader architecture passes both acceptance checks | No deep-XAG or alternative global product decomposition emerged | No deep architecture claim; affine conjugation improves the existing compliant construction |
| Independent Givens boundary swaps lower the accepted loader total | Exhaustive 16,384 schedule screen; changed loaders use an explicitly labeled greedy-rank price | No nonidentity schedule beats 4,246 under the mixed exact/proxy price |
| Longer legal Givens commutations lower the official score | 16 × 50,000 adjacent disjoint-edge proposals; exact 15-loader emission, two XOR-contract seeds, and three official salts | **Negative, fully checked probe**: 5,152 loader Toffolis/pass and score 339,708,171.1637 |
| AREF=0.02 amplitude-masked word completion reduces the rank price | 33,242 allowed bits; exhaustive single-toggle marginals, 8 × 20,000 annealing steps, and 300,000 two-toggle samples | No improvement: all tested marginal/pair price deltas are nonnegative |
| Rowwise Givens sign gauge creates exact table freedom | Tree incidence solution toggles 54 angles; every row decodes to plus/minus its original vector within 7.8e-16 | Exact 2^1220 projector-equivalent tables; tested all-alt, random, parity, one-row, and k=4 pair neighborhoods do not reduce rank price |
| Full-address rowwise gauge search reduces the exact mixed-rank product price | Two shuffled coordinate passes over all 1,220 row choices; 5,000 simulated-annealing proposals with exact rank updates across all 15 loaders | No improvement from 4,519; all 5,000 proposals had zero price delta; no changed table selected |
| Joint rowwise gauge and amplitude-mask completion reduces rank price | Random exact half-row gauge, 33,242 AREF=0.02 free bits, exhaustive one-toggle scan and 4 × 20,000 annealing proposals | No improvement from 4,519; best completion changed zero bits, no compiler or score claim |
| Two-thread K=3 XAG synthesis finds a full-table witness | Exact 1,220-address k=4 output bit 0; 22,053 variables / 43,920 clauses / 8,540 XOR rows | Timeout after 151.1 reported solve seconds; inconclusive, no model or proof |
| Current best candidate still passes acceptance | Fresh SHA manifest, XOR contract at seeds 314159/271828 × 8 trials, official verifier at default / robust-a / robust-b | **PASS** at 303,426,713.76954746; candidate files unchanged |
| Weight-7 global fanout chain completions lower the 195-product price | Exact enumeration of all 1,110 supports; 53.25M DP states, 337,920 terminals; no external prefix collisions; 400 chain prices cross-checked | No completion at 195 or fewer products; 195 products + 14 cache remains |
| Weight-8 global fanout chain completions lower the 195-product price | Exact enumeration of 23,629 minimal supports and exact MST rank-cost for all 28 pair edges/support | Every completion costs at least 200 products; no outside-prefix collisions |
| k=4 output bit 0 has a 3-AND XAG | Normalized CryptoMiniSat full-table model: 22,128 variables, 44,238 clauses, 8,540 XOR rows; 179.22 solver seconds | UNSAT; with K=2 result, this bit needs at least 4 ANDs. Single-output only; not a loader-wide bound |
| Two composed y-controlled address shears reduce the k=4 product/cache price | All 64 ordered pairs among the eight maps that individually tie at 195; exact table reconstruction and cache clique floor | Every pair remains 195 products + 14 cache; four wrapper Toffolis make total lower bound 213 |
| Latest accepted candidate package remains intact and passes acceptance | 41-file SHA256SUMS; XOR contract seeds 314159/271828 × 8 trials; official default / robust-a / robust-b | **PASS**; 303,426,713.76954746; 4,246 loader Toffolis/pass; T=15,154; Q=427 |

## Methods

Loader k=4 was reconstructed from `bundle/df_compiler/candidate_late/submission.npz`: delta is angle batch 4 XOR batch 3, 40 output bits over 1,220 valid addresses. Invalid 11-bit addresses were treated as don't-cares. The exact price script and JSON are under `out/research/`.

For hybrid unary/ANF, each h-bit prefix partitions the address into leaves; within a leaf, the 40 residual truth tables are Möbius transformed to ANF. A single controlled monomial AND is charged per nonconstant residual term in that leaf, shared across all output bits. Each nonlinear residual monomial is formed once and reused across leaves. Prefix flags use a binary unary tree, deriving a sibling flag by CX after one AND. The reported 1,275 ANDs at h=6 use zero completion for the partial leaf. The workspace model keeps the active flags and all required residual monomials live; h=5 uses 77 slots and h=6 uses 65. These are optimistic counts: further phase scheduling, dirty-ancilla use, or compute/erase overhead can only add cost.

A separate padding-independent bound uses only fully valid leaves. It charges (i) the output span rank beyond the free constant per leaf, (ii) the prefix-flag span rank, and (iii) the residual nonlinear monomial ANDs required by those full leaves. Its minimum across h is 390 ANDs, at h=3. Thus the hybrid ANF family misses the current 278-AND k=4 baseline even if the invalid addresses are completed optimally.

Affine re-encoding sampled 32 random invertible 11-bit linear maps; all such maps cost no Toffolis. The nonlinear screen exhaustively tested the 495 one-gate involutions `a_i ^= a_j & a_k`; each costs two Toffolis per oracle for encode and decode. Both screens used the same zero-padded ANF support model, so their scores are bounded screens rather than complete emitters.

For QROM/QROAM, the bundled QROM resource formula is `ceil(d/k)+m(k-1)` Toffolis with temporary storage `m(k-1)+ceil(log2(d/k))`, for d=1,220 entries and m=40 payload bits. A clean compute-copy-uncompute implementation can use the corresponding inverse formula; however, even the most optimistic direct-XOR k=2 compute price, 650 Toffolis, exceeds 278. The Zhu–Sundaram–Low SELECT-SWAP tradeoff needs at least bλ bus qubits; with b=40, λ=2 exceeds the 77 workspace-qubit cap before router storage. λ=1 is the QROM regime and has linear-in-N cost.

## Results

### All-loader affine low-address conjugation

The new screen enumerated all 20,160 invertible 4×4 binary matrices and all 16 offsets, for 322,560 maps per loader across all 15 loaders. For each map, every saved z-factor truth table was pulled back through the affine permutation, transformed into ANF, and its nonlinear monomial support measured. The product co-occurrence graph was used to shortlist maps that could break the all-pairs z-cache clique floor. Exact sequence-aware cache planning on the best shortlisted maps found one fewer z-cache compute for k=2, 8, and 10, with no gain on k=0, 3, 12, or 13. The remaining loaders retained the complete 11-mask co-occurrence graph in this decomposition.

| k | affine map `z_old = M z_new XOR b`, rows of M | z-cache ANDs | forward ANDs | exact cache plan |
|---:|---|---:|---:|---|
| 2 | `[8,4,2,1]`, b=8 | 13 (14 baseline) | 298 (299) | P=4, optimal 13 |
| 8 | `[8,4,2,1]`, b=1 | 13 (14 baseline) | 277 (278) | P=4, optimal 13 |
| 10 | `[12,4,2,1]`, b=1 | 13 (14 baseline) | 277 (278) | P=4, optimal 13 |

The wrappers are CNOT/X affine maps on the selection bits, applied before and undone after each affected loader. The transformed decomposition is checked against the pulled-back word table, then the emitted full circuit is self-checked against the original words on every valid address, including restoration of the selection register and clean workspace. The other twelve loaders are byte-identical to cap8s_v3. The total is 4,247 forward angle Toffolis, giving official T=15,156 and score 303,476,663.6589. Candidate: `out/candidates/affine4_cache_k2_k8_k10/`; screen and exact planner artifacts: `research/dfarch_affine4_screen.json` and `research/dfarch_affine4_refine.json`.

The final acceptance checks pass: the unchanged XOR-contract checker reports zero errors at seeds 12345 and 98765 (8 trials each), and the unchanged official verifier passes at `default`, `robust-a`, and `robust-b`, 78,080 shots each. The candidate SHA-256 manifest passes.

### k=4 architecture price

| Architecture / parameter | ANDs per loader | Workspace / evidence |
|---|---:|---|
| Compliant rank-2 products (cap8s_v3) | **278** | 195 product + 69 y-basis + 14 z-cache; 128 angle qubits |
| Hybrid unary + ANF, h=1 | 3,059 | zero padding; optimistic live-set estimate exceeds 77 |
| h=2 | 2,037 | same |
| h=3 | 1,527 | same |
| h=4 | 1,400 | same |
| h=5 | 1,337 | 77 live slots |
| h=6 | **1,275** | 65 live slots |
| h=7 (exploratory extension) | 1,245 | 79 unary-tree ANDs + 1,155 controlled terms + 11 residual products; 88 all-live slots, so scheduling not established |
| h=7, address XOR shift 12 | **1,234** | 79 unary-tree ANDs + 1,144 controlled terms + 11 residual products; no emitter built |
| Pure ANF, best XOR translation | 2,036 | minimum over all shifts after charging all required nonlinear submonomial products |
| One-Toffoli shear conjugated by random GL(11,2) | 1,247 | best of 256, includes 2 address encode/decode Toffolis |
| One-Toffoli z shear preserving y projection | 1,236 | best of 256 structured maps, includes 2 encode/decode Toffolis |
| Deep XAG | 180–182 lower bound | no synthesized circuit; current k=4 is 278 |
| Direct QROM, expansion k=1 | 1,220 | 11 temporary qubits |
| Direct QROM/QROAM, k=2 | 650 | 50 temporary qubits; optimistic arbitrary-payload price |
| k=4 | 425 | 129 temporary qubits, exceeds cap |
| k=8 | 433 | 288 temporary qubits, exceeds cap |

Hybrid full-leaf lower bound under optimal invalid-address completion: h=1: 1,048; h=2: 573; h=3: 390; h=4: 443; h=5: 740; h=6: 1,239. The h=3 minimum is still 112 ANDs above the compliant baseline.

The underlying 32-GL(11,2) affine screen had median minimum 1,999 and best 1,751. The exhaustive one-shear screen had median minimum 1,277 and best 1,262 including its two encoding Toffolis. Both remain far above 278.

The bundled `df_mc_tools` result provides additional evidence on deep circuits: mockturtle MC cut rewriting and MC-aware resubstitution returned 0 savings for the current 275-AND k=4 XAG, a naive tensor XAG, and a 2,036-AND ANF XAG. Its 2-level counting bound is about 193 plain / 176 coded products, which corresponds to roughly 3,940–3,950 forward ANDs across the 15-loader family. That rules out the 20% target within the existing two-level architecture but does not rule out deep XAG synthesis.

## Negative results

- **Hybrid unary/ANF:** all h=1..6 cost at least 1,275 in the computed model. Full-leaf rank bounds remain ≥390 after allowing arbitrary invalid-address completions. h=5 and h=6 fit the simple live-set estimate but remain over 4× the current loader.
- **Hybrid unary/ANF h=7 extension:** zero-padded binary-tree price is 1,245 ANDs (79 prefix-tree, 1,155 controlled leaf terms, 11 residual nonlinear monomials). The full-leaf controlled terms alone total 1,140 on the 76 complete y rows; no invalid padding can reduce those terms. The 77 flags plus 11 residual monomials exceed 77 if kept live together, and no lower-space schedule was built.
- **Affine re-encoding:** 32 random GL(11,2) maps gave no useful hybrid split; the best was 1,751 ANDs. This sample is not exhaustive over GL(11,2).
- **Free address translations:** exhaustively tested all 2,048 XOR shifts. The best h=1..7 hybrid count is 1,234 at h=7, shift 12 (79 prefix-tree + 1,144 controlled terms + 11 residual nonlinear monomials). Per-h minima are 2,232 / 1,722 / 1,468 / 1,341 / 1,278 / 1,248 / 1,234 at shifts 1,020 / 508 / 252 / 124 / 60 / 28 / 12. Pure ANF bottoms at 2,036 after charging the downward closure of its required monomials. The exact enumeration and witness breakdown are in `research/dfarch_translation_screen.json`.
- **One-Toffoli conjugated nonlinear re-encoding:** 256 random `L^-1 · Toffoli · L` maps with translations gave best 1,247 ANDs including the two Toffolis to encode and undo. A targeted 256-sample block-triangular family preserving the 7-bit y projection (`y'=My y`, `z'=Mz z XOR P y`) did slightly better at 1,236, still over 4× the compliant loader. JSONs: `research/dfarch_conjugated_toffoli_screen.json` and `research/dfarch_y_preserving_toffoli_screen.json`.
- **One-Toffoli nonlinear re-encoding:** all 495 triangular shears were tested; best was 1,262 ANDs including encode/decode.
- **Select-SWAP / QROAM:** at most λ=1 for the 40-bit bus under 77 scratch qubits; QROM expansion k=2 is the best in-cap formula point at 650 Toffolis. No compliant emitter was built because this price is already above 278.
- **Local XAG rewriting:** the bundled MC-aware rewriting/resubstitution result is zero savings. It is local and does not search the global deep-XAG family.

## Resource log

- Work and results are under `/home/user/work`.
- Main exact screen: `out/research/dfarch_price.py`; JSON results: `out/research/dfarch_k4_architecture_prices.json`.
- Verified fallback candidate is `/home/user/work/out/candidates/cap8s_v3_rebuilt`: 4,250 forward ANDs/pass, score 303,596,804.8559, XOR contract PASS at 2 seeds × 8 trials, official PASS at 3 salts. It is byte-identical to the bundled cap8s_v3 family.
- No external submission or publication was made.

## Next steps

1. Continue with a materially different multi-output nonlinear factorization or stronger deep-XAG synthesis; current output-basis, K=3 SAT, and K=5–7 CEGIS screens did not produce a lower loader. Treat all SAT timeouts as inconclusive.
2. Keep `/home/user/work/out/candidates/affine4_relaxed_cache_k0_isabe_jacobi` as the verified local best: 303,426,713.7695, 4,246 forward loader Toffolis/pass, maximum 128 qubits/angle, two-seed XOR-contract and three-salt official PASS. The latest lead correction says lambda is pinned to within about 0.23%; prioritize T×Q and loader costs over further lambda-only gauge tuning.





### Complete quadratic y-controlled z-translation pair screen (2026-11-08 00:43 UTC)

The 41,041 unordered pairs of the 287 distinct domain-preserving primitive maps are complete. An independent postcheck verifies every unordered pair appears exactly once and all 41,041 transformed product tables reconstruct the valid k=4 delta table. The smallest pair uses 328 products; none is at or below 209, so no cache pricing can beat the existing 195-product + 14-cache baseline. Evidence: `research/dfarch_yz_shear_quadratic_pairs.jsonl`, `.json`, and `_postcheck.json`. The experiment's final summary print initially referenced a removed legacy key and exited after writing the complete summary; the script is corrected, and the independent postcheck validates the saved full run.

### Isabe11am00re weight-refit stack and acceptance rerun (2026-11-08 00:30 UTC)

I stacked `/home/user/work/bundle/df_isabe_npz/submission.npz` onto the unchanged, compliant `affine4_relaxed_cache_k0` loader set, preserving the old candidate directory. The NPZ SHA-256 is `29418b6ca403c418a5535a31f2f6483e6f79e2b3fd8ba65465c071b44f31b375`; an exact array comparison confirms only `W`, `H2_I`, and `offset_W` differ from the prior NPZ. This public refit is credited to isabe11am00re; its loaders were not used.

The new package at `out/candidates/affine4_relaxed_cache_k0_isabe_refit/` passes the official verifier at `default`, `robust-a`, and `robust-b` (78,080 shots each), with score 303,426,713.7768467, lambda_eff 46.8919891266, T=15,154, Q=427, and 4,246 loader Toffolis/pass. The unchanged compliant circuits pass the bundled arbitrary-payload XOR checker for all 15 loaders at seeds 314159 and 271828 × 8 trials (146,400 shots per seed, zero errors). Every package file is listed in the recomputed `SHA256SUMS`. The loader gain and refit contribution are orthogonal; this is the current verified local best.

The current lead note requests a Jacobi pairwise gauge refit on this NPZ and reporting the resulting lambda_eff. I implemented exact cyclic pair rotations on the 44 copy columns, minimizing each pair over all L1 sign regions; the direct-start result and random-start refinements are recorded below.





### Complete single-cube y-controlled z-shift screen (2026-11-08 00:54 UTC)

All 4,230 distinct cube predicates of degree 0 through 7 were enumerated, including only those shifts preserving the partial y=76 address row. Every transformed k=4 product table reconstructs exactly. Product counts range from 195 to 397. Only the two degree-zero constant shifts reach 195 products; each has cache lower bound 14, so both tie the baseline total of 209. No other cube map has 209 or fewer products. Evidence: `research/dfarch_yz_shear_cubes.py`, `.jsonl`, `.json`. This closes the single-cube family exactly; higher-order combinations are the current follow-up.





### Basis-controlled linear z-shear screen (2026-11-08 01:05 UTC)

The exact screen covered all 2,044 distinct maps `z_i ^= g(y) (u·z)` for each existing nonconstant y feature, target bit, and allowed z parity. Every transformed table reconstructs exactly. Product counts range from 299 to 391 before charging the two Toffolis to compute and undo the controlled transvection; none is at or below 207, and no cache bound can make the total competitive with 209. This is an exact bounded negative for one-feature controls. Evidence: `research/dfarch_yz_controlled_cnot.py`, `.jsonl`, `.json`, and `_postcheck.json`.

### Seeded higher-order cube-composite screen (2026-11-08 01:03 UTC)

I sampled 6,000 XOR combinations of 2–20 distinct single-cube predicates (seed 20261108), with exact transformed-table reconstruction for every sample. The smallest uses 341 products, and none is at or below 209, so no cache pricing is needed. The sampled higher-order extension is a bounded negative. Evidence: `research/dfarch_yz_shear_random_composites.py`, `.jsonl`, `.json`, and `_postcheck.json`.



### Random XOR controls for basis-controlled linear shears (2026-11-08 01:16 UTC)

A seeded sample generated 5,936 distinct Boolean controls as XORs of 2–20 existing nonconstant y features, then selected a valid target/parity for each `z_i ^= g(y)(u·z)` map. Every transformed product table reconstructs exactly. Counts range from 302 to 391 products; none is at or below 207 before the two-Toffoli wrapper, and cache pricing was never triggered. This is a bounded random-control negative; the constant feature and larger support sizes remain to check. Evidence: `research/dfarch_yz_controlled_cnot_random_g.py`, `.jsonl`, `.json`, `_postcheck.json`.



### Constant-inclusive and dense XOR controls for linear z shears (2026-11-08 01:30 UTC)

The next 5,469 unique control maps sampled XOR supports from size 2 through 77 over the full 77-feature y basis, including the constant feature. All maps pass exact valid-table reconstruction. Product counts range from 294 to 391; none is at or below 207 before the two-Toffoli wrapper, and no cache bound is needed. This closes another bounded random control sample, not the full nonlinear-control space. Evidence: `research/dfarch_yz_controlled_cnot_const_large.py`, `.jsonl`, `.json`, and `_postcheck.json`.

### Pairwise Jacobi refit on the isabe11am00re NPZ (2026-11-08 00:48 UTC)

For each of the eight rho blocks, I treated the 143 lowercase weights and `H2_I` as 144 coefficient rows across 44 ensemble-copy columns. Applying the same orthogonal copy transform to both preserves the copy Gram matrix, hence the represented tensor/identity contractions and SOS gap. The Jacobi coordinate step chooses the globally minimizing rotation angle for each column pair by enumerating all absolute-value sign-change intervals of the scorer's squared-L1 objective. A direct-start cyclic run reached 30 sweeps, reducing `lambda_H2` from 269.22706269939744 to 269.2270626858861; per-rho Gram matrices differ by at most 3.6e-14.

The candidate at `out/candidates/affine4_relaxed_cache_k0_isabe_jacobi/` passes the official verifier at `default`, `robust-a`, and `robust-b` (78,080 shots each), reporting lambda_eff 46.89198912546992 and score 303,426,713.76954746, with T=15,154, Q=427. The two XOR-contract runs (seeds 314159 and 271828 × 8 trials) pass all 15 loaders with zero errors. Its manifest validates all 41 packaged files. This is a numerically tiny but officially confirmed reduction of 0.0073 in score from the isabe-refit stack. Evidence: `research/dfarch_jacobi_copy_gauge.py`, `research/dfarch_jacobi_copy_gauge_refined.py`, `research/dfarch_jacobi_isabe_refined_summary.json`, and the candidate directory.

Three Haar-random copy-gauge escape starts each completed 60 exact Jacobi sweeps. They ended at lambda_H2 335.9916, 337.3379, and 332.8670, all worse than the direct-start result 269.2270626858861. This is a bounded negative for these random initializations; no alternate candidate was retained. Full per-sweep histories are in `research/dfarch_jacobi_multistart.json`.

### Expanded zero-Toffoli y-controlled address re-encoding (2026-11-07 23:55 UTC)

The 77 compiler y-features (seven address bits, 69 existing AND outputs, and the constant) form an invertible 77×77 evaluation basis on y=0..76. Any Boolean `P(y)` on those rows can therefore be XORed into a z selection bit using only CNOT/X gates after the y-basis ANDs are computed, then undone before those ANDs are erased. This reuses the current 69-AND infrastructure and adds no Toffoli or qubit. The 304 exact one-coordinate shifts with `P(76)=0` all reconstruct the transformed table; the identity remains best at 195 products/cache lower bound 14, while the 304 nonidentity cases use 303–340 products. The two additional low-z translations on the partial row y=76 are included in the follow-up pair search. Exact evidence: `research/dfarch_yz_shear_arbitrary.py/.json/.stdout`; basis inversion is also checked in the script.

This integration changes the price of the prior 294 y-controlled two-literal shears: their predicate is a function of y and can use the same basis, so their wrapper cost is zero when integrated into the loader. All 294 still have cache lower bound 14; eight tie 195 products (209 total), and all others use at least 384 products. The old standalone `+2 Toffolis` estimate was conservative for this integrated circuit. A local emitter copy now applies a y-controlled shift from the existing basis before the product body and undoes it before y-basis erasure. One 195-product shear was emitted at 278 Toffolis and 128 qubits; the exact simulation checked every address, selection restoration, and clean workspace. The packaged 15-loader smoke set, with the wrapped loader substituted at k=4, passes the bundled arbitrary-payload checker at seeds 314159 and 271828 × 8 trials (146,400 shots per seed; zero errors) and the official verifier at a fresh salt (78,080 shots). It scores 303,436,616.5932 with 4,246 angle Toffolis/pass, tying the current candidate; this is an implementation/correctness result, not a cost improvement.

I am now exact-screening all unordered pairs of 287 distinct domain-preserving primitive predicates (the 294 logical shears collapse to 285 maps on the 77-row domain, plus the two y=76 low-z shifts), 41,041 composed maps total. Every pair is passed through the exact rank-2 refactor and full valid-table check; cache bounds are computed whenever the product count can tie or beat 209. Evidence is being streamed to `research/dfarch_yz_shear_quadratic_pairs.jsonl` with a checkpoint summary in `.json`. The scan completed all 41,041 distinct-map pairs. Independent JSONL validation confirms 41,041 unique unordered pairs, exact valid-table reconstruction for every row, and minimum 328 products (before any cache cost); zero pairs can tie the 209 baseline. The experiment is a bounded exact negative, and the next screen is all 4,230 distinct single-cube shifts.

### Deep-XAG LSB SAT attempt (2026-11-07 15:16 UTC)

A fresh 9-AND XAG encoding for the five k=4 LSB delta functions was built from the exact 1,220 valid rows. The model has 435,589 variables and 1,593,164 CNF clauses; each operand/output is an arbitrary affine XOR of address bits and earlier AND outputs. CaDiCaL searched this model under a 600-second wall timeout. The model constrains every valid address and leaves invalid addresses free. A SAT result would be independently replayed against all rows before being recorded.

**Outcome update (2026-11-07 15:22 UTC):** CaDiCaL received the 600-second interrupt while still searching and returned no model or proof. It used roughly 540 MiB RSS. This is a bounded timeout, not evidence of SAT or UNSAT. The exact CNF and log are retained as `research/sat_lsb_xag.py` and `research/sat_lsb_xag_k9.log`.

The five LSB functions use 13 of the 195 existing product rows, and every one of those rows also feeds another output bit. Therefore a standalone LSB-only circuit cannot remove any existing product; a useful result must permit a joint refactor of other output bits too.

### XOR-native deep-XAG search (2026-11-07 15:23 UTC)

Installed `pycryptosat` locally under `out/research/vendor` and replaced parity-chain CNF with native XOR rows plus CNF selector-product constraints. The target is the five LSB functions at payload bit positions 0, 8, 16, 24, and 32, on all 1,220 valid addresses. Script: `research/sat_xag_crypto.py`. The exact 9-AND search returned `TIMEOUT` after 869.9 seconds wall time at its 600-second solver limit; it built 176,073 variables, 461,160 clauses, and 28,060 native XOR constraints. No SAT/UNSAT evidence. The JSON is `research/sat_xag_crypto_k9_b_0_8_16_24_32.json`, and stdout is in `research/sat_xag_crypto_k9_lsbs.log`.

**Outcome update (2026-11-07 15:42 UTC):** Both the 435k-variable direct-CNF encoding and the smaller XOR-native encoding timed out on the same five-output K=9 problem. The target extraction was cross-checked against `loader_spec.delta_bits` and matches exactly. Next, search a single output bit with K=7 to see whether the multi-output constraint is the bottleneck; even a SAT result there would be a synthesis slice, not a loader saving by itself.

Single-output follow-up (2026-11-07 15:44 UTC): the k=4 payload bit 0 target was searched with K=7 using the same native-XOR encoding. Formula size: 85,629 variables, 204,960 clauses, 18,300 native XOR rows. It returned `TIMEOUT` after 857.4 seconds wall at the configured 600-second solver limit. No model or proof; JSON is `research/sat_xag_crypto_k7_b_0.json`, log `research/sat_xag_crypto_k7_bit0.log`.

Single-output K=8 follow-up (2026-11-07 16:03 UTC): payload bit 0 was searched with 107,628 variables, 263,520 clauses, and 20,740 XOR constraints. It returned `TIMEOUT` after 855.8 seconds wall at the configured 600-second solver limit. No model or proof; JSON `research/sat_xag_crypto_k8_b_0.json`, log `research/sat_xag_crypto_k8_bit0.log`.

`research/dfarch_conjugated_toffoli_screen.py` sampled 256 one-Toffoli shears conjugated by random GL(11,2) maps and address translations. Best hybrid cost was 1,247 including the two Toffolis to encode and undo.

`research/dfarch_y_preserving_toffoli_screen.py` sampled 256 structured conjugates with `y' = My y` and `z' = Mz z XOR P y`, preserving the 77-row y projection. Best hybrid cost was 1,236 including encode/decode; no emitter was built because the price is far above 278.

Counterexample-guided follow-up (2026-11-07 16:19 UTC): a native-XOR CEGIS search for the five k=4 LSB outputs first tried a 64-address seed; that solve timed out after 43.96 seconds wall before a sample circuit. A 16-address seed solved and found 1,164 counterexamples, but the next solve timed out after adding 32 rows (48 total). With only 8 counterexamples per round, three sample circuits were found at 16, 24, and 32 rows; the next solve timed out at 40 rows after 65.2 seconds wall. No candidate passed the full-table replay and no UNSAT proof was obtained. JSON/logs: `research/sat_xag_cegis_k9_b0_8_16_24_32*.json` and `research/sat_xag_cegis_k9_n16*.log`.

The K=10 and K=11 CEGIS follow-ups both timed out at 40 rows after three sample circuits. K=10 had 1,170 / 1,154 / 1,147 full-table mismatches; K=11 had 1,178 / 1,164 / 1,147. No full-table witness. JSON/logs `research/sat_xag_cegis_k10_n16_c8.json` and `research/sat_xag_cegis_k11_n16_c8.json`, plus matching `.log` files.

K=12 CEGIS with eight-counterexample batches timed out at 48 rows under the four-thread, 60-second configuration. K=13 with the same setup also timed out at 48 rows. Neither produced a full-table witness or proof. Results/logs: `research/sat_xag_cegis_k12_n16_c8_t4.{json,log}` and `research/sat_xag_cegis_k13_n16_c8_t4.{json,log}`.

A refinement-policy variant uses one counterexample per round (same K=12 five-output target, 16-row seed, four threads, 60-second per-solve cap). It produced 45 sample circuits through 61 rows; the next solve timed out at 62 rows. The last sample disagreed on 1,124 of 1,220 addresses. Log: `research/sat_xag_cegis_k12_n16_c1_t4.log`; JSON: `research/sat_xag_cegis_k12_b0_8_16_24_32_n16_c1_t4.json`. No candidate resulted.

The target extraction for both SAT models matches `loader_spec.delta_bits` exactly. The known cap8s_v3 family is packaged separately as a verified fallback; no new XAG circuit resulted.

### Rebuilt candidate and three-salt verification (2026-11-07 16:40 UTC)

`out/candidates/cap8s_v3_rebuilt/` contains the 15 cap8s_v3 loaders and `submission.npz`, byte-identical to all published SHA-256 values in `bundle/df_mc_tools/PROVENANCE.md`. Per-loader AND counts are 298, 299, 299, 298, 278, 278, 278, 278, 278, 278, 278, 278, 277, 277, and 278 (sum 4,250). All loaders use 128 qubits.

The bundled `xor_contract.py` was run unchanged with the official competition `scoreinfra` preloaded from the Kaggle Data-tab verifier files. Seeds 12345 and 98765, 8 trials each, all 15 loaders: PASS, 292,800 total shots, zero word/phase/selection/workspace errors. The official verifier passed at `default`, `robust-a`, and `robust-b`, 78,080 shots each, score 303,596,804.8558826. The verifier entrypoint SHA-256 is `0775be7a528922367caebe9e4d051d6199811f1aefeaa4b793eaaa4621b8ec9d`; official `scoreinfra` module hashes and reference-integral hash are recorded alongside it in `research/official_verifier_sha256.txt`.

This is the existing lead-verified architecture rebuilt and independently rechecked; it clears the numeric score threshold, but it does not answer the assignment's request for a new architecture or approach the 20% loader reduction.

### Exhaustive affine translation screen (2026-11-07 16:02 UTC)

Enumerated all 2,048 zero-Toffoli address translations `a' = a XOR s`, pricing h=1..7 hybrid unary/ANF and pure ANF on the exact 1,220 valid k=4 rows. Invalid transformed addresses use a zero completion; the ANF price charges the downward closure of nonlinear masks so every intermediate monomial is counted. The h=1..6 counts match the earlier support screen for every shift. The best hybrid is h=7, shift 12, at 1,234 ANDs (79 prefix tree, 1,144 controlled monomials, 11 residual products). Per-h minima and shifts are in the Negative results section; pure ANF never beats 2,036. Artifact: `research/dfarch_translation_screen.py` and `.json`. This finite address-translation family is closed as uncompetitive.

### Exhaustive bit-permutation re-encoding screen (2026-11-07 15:19 UTC)

Enumerated all 1,485 choices of high-bit subsets for h=1..6 (all address-bit permutation partitions, in ascending coordinate order). The best count at each h exactly tied the original top-bit split: 3,059; 2,037; 1,527; 1,400; 1,337; 1,275. No split reduced the k=4 hybrid ANF price. Results are in `research/dfarch_bitperm_screen.json`. This closes bit permutation as a useful hybrid re-encoding lever; general affine mixing was only sampled, and the 495 one-Toffoli shears were exhaustive.

### Scratch-sharing schedule and alternate affine cuts (2026-11-07 17:15 UTC)

The k=4 product sequence was re-screened for y-basis streaming. For each of the 69 y-basis ANDs and 11 nonlinear z masks, direct product uses were computed exactly. All 2,346 y/y pairs, 55 z/z pairs, and 759 y/z pairs share at least one product sink. Thus the corresponding 80 intervals intersect pairwise for every possible product ordering; Helly's theorem forces one point at which all 80 values are live. The 77-qubit workspace cannot hold the all-once schedule. This direct-use argument does not depend on how the z masks are factored for compute or erasure. Certificate and exact sink counts: `research/dfarch_liveness_helly_k4.json`; the interval-order anneal and curves are in `research/dfarch_y_liveness_k4.json` and `research/dfarch_yz_liveness_k4.json`.

The y-basis alone is also a 69-interval clique. Recomputing y-basis outputs to gain scratch slots cannot beat the z-cache trade: each freed slot requires at least one extra y-basis AND, while one extra z slot can save at most one recomputation among the 11 masks. Under the fixed k=4 decomposition this exchange has no positive Toffoli margin.

Address-cut follow-up enumerated all 330 coordinate 7/4 partitions. Six map the 1,220 valid addresses onto the same contiguous 0..1219 domain with 77 occupied y rows and the same 69-AND y-basis floor. A direct canonical expansion yields 1,140 rank-one cross terms. Fixed-fanout rank-2 transport then produced 1,084 / 672 / 672 / 630 / 630 / 195 products on those cuts, all exact on valid addresses. This closes the old-fanout construction for these cuts, but not general tensor-rank synthesis. Artifacts: `research/dfarch_affine_partition_screen.json`, `research/dfarch_affine_product_decomp.json`, and `research/dfarch_affine_rank2_transport.json`.

### Final candidate recheck (2026-11-07 17:22 UTC)

Re-ran the packaged cap8s_v3 candidate after the architecture screens. Official verification passes at empty/default salt, `robust-a`, and `robust-b` (78,080 shots each), all at 303,596,804.8558826. The unchanged bundled XOR-contract checker passes on all 15 loaders for seeds 12345 and 98765, 8 trials each (292,800 loader shots total, zero errors). Fresh outputs are `out/candidates/cap8s_v3_rebuilt/official_rerun_*.json` and `xor_contract_rerun_seed*.log`. This remains a verified fallback baseline, not a newly discovered architecture.

### Mixed-tensor transport and re-encoding follow-up (2026-11-07 17:45 UTC)

The corrected full-grid rank-2 transport reconstructs the 40-bit k=4 delta table exactly for all six minimum-support coordinate cuts. It contracts transformed mixed tensors by the existing output fan-outs, absorbs the exact free residual, factors each GF(2) matrix, pairs rank-one terms, then checks the resulting products against every valid address. Products are 1,084 / 672 / 672 / 630 / 630 / 195; the 195 result is the original split. The five alternate cuts are negative for this fixed-fanout family, not certified tensor-rank lower bounds. Script and outputs: `research/dfarch_affine_rank2_transport.py`, `.json`, and `research/affine_rank2_transport/`.

On the original 7/4 split, 252 single-linear row shears (all 63 nonzero linear forms orthogonal to row 76 on each of four z bits) cost 388–397 products. A deterministic sample of 128 dense row shears had a best of 749. All exact checks pass. For prefix-preserving nonlinear maps, 70 raw Toffoli shears had eight cases at 195 products and the rest at 377–397; the two address encode/decode Toffolis make even a tie a net loss. In a separate 128-sample parity-control Toffoli screen, every decomposition tied at 195 products before encode/decode. These rank counts omit the possibility that arbitrary new y/z truth-table factors need additional basis gates, so they are a generous architecture screen. Artifacts are `research/dfarch_affine_shear_rank2_{single,random,toffoli,parity}.json` and matching logs.

An output XOR-basis local search performed 32 annealing restarts with 25,000 elementary row-XOR proposals each. The ordinary output-bit basis has a mixed-slice estimate of 290 products, and no searched basis lowered it; the existing multi-output fan-out decomposition remains at 195. This screen is not exhaustive over GL(40,2), and it omits basis-generation costs. Script/result: `research/dfarch_output_basis_rank.py` and `.json`.

### Global fan-out and recursive Shannon follow-ups (2026-11-07 17:52 UTC)

To look for cancellations hidden by the fixed fan-out factorization, each of the 195 rank-2 mixed matrices was refactored through all six GL(2,2) changes of its rank-one pair. Across 32 randomized coordinate-descent restarts, no identical `(y,z)` rank-one factors appeared across output fan-outs, and every restart stayed at 390 rank-one terms / 195 products. The saved best decomposition passes the exact valid-address free-residual checker. This is a bounded search over factor bases, not a global tensor-rank proof. Artifacts: `research/dfarch_rank1_crossgroup_merge.py`, `.json`, and `research/rank1_crossgroup_merge/best_decomp.npz`.

A separate deep-XAG construction used Shannon/Davio recursion `f = f0 XOR x*(f0 XOR f1)` and memoized identical cofactor functions and nonlinear differences across all 40 output bits. Among 34 variable orders (natural, reverse, 32 random), the best zero-padded 11-bit table cost is 2,918 ANDs; randomized orders were 3,725–4,455. This is not competitive with the hybrid or rank-2 loader, even before workspace scheduling. Script/result: `research/dfarch_shannon_shared_dag.py` and `.json`.

### Continued work: all coordinate split sizes (2026-11-07 17:57 UTC)

The earlier exact rank-2 transport tested the 7/4 split only on its six minimum-support bit partitions. I started a broader screen over every coordinate split size p/q = 3/8 through 8/3 and every bit subset. The screen extends the source's 69 y-basis recipes and free y/z residual over all 2,048 addresses, so the natural 7/4 cut reproduces the 195-product source plan exactly. For each cut it checks exact mixed-tensor reconstruction, factors each source fanout matrix over GF(2), and records the product count plus a constructive ANF-basis scratch estimate. Script: `research/dfarch_all_split_rank_screen.py`; results will be checkpointed to `research/dfarch_all_split_rank_screen.json` after each split size.

**Split-screen outcome:** all 1,914 cuts with p/q = 3/8 through 8/3 completed with exact mixed-tensor reconstruction. Minimum product counts by p are 297, 195, 585, 585, 195, and 297, respectively. The only 195-product cuts are the natural 4/7 and 7/4 orientations; the 4/7 factor basis needs 11+69 monomial ANDs before cache scheduling, so it cannot improve the known 69+14 infrastructure cost. The four extreme sizes (1/10, 2/9, 9/2, 10/1; 132 additional cuts) also completed: the best total product-plus-monomial estimate for p=1/10 is 435, p=2/9 is 547, and p=9/2 is 753. Some p=1/10 cuts reach 169 products, but their factor-function closure requires 601 monomial basis gates. All split data are in `research/dfarch_all_split_rank_screen.json` and `research/dfarch_extreme_split_rank_screen.json`.

The alternative zero completion (all invalid 11-bit addresses set to zero) was checked over all 330 7/4 bit partitions. Its best fixed-fanout rank-2 construction uses 425 products plus a 131-gate ANF basis estimate, versus 195 products for the tailored valid-address extension. Exact screen: `research/dfarch_zero_pad_rank2_screen.json`.

The address re-encoding screen includes all 56 one-CNOT cross-block maps and 128 seeded random invertible GL(11,2) maps with random affine offsets. The CNOT family bottoms at 388 products. The random GL sample bottoms at 1,453 products; the best mixed-tensor reconstruction is exact but uncompetitive. Artifacts: `research/dfarch_cnot_rank2_screen.json` and `research/dfarch_gl_rank2_screen.json`. The exhaustive 495-map single-Toffoli shear screen also completed; each map was charged two additional Toffolis for compute and undo.

The 495 single-coordinate Toffoli shears finished with minimum 195 products; the best uses two extra Toffolis to encode/decode, so it is a net loss before cache costs. A seeded 128-sample two-shear composition screen also bottoms at 195 products and is charged four wrapper Toffolis. JSONs: `research/dfarch_shear_rank2_screen.json` and `research/dfarch_two_shear_rank2_screen.json`.

### Continued work: affine and nonlinear address encodings (2026-11-07 18:35 UTC)

| Screen | Coverage | Result |
|---|---:|---|
| Coordinate split p/q | 2,046 bit subsets, p=1..10 | Per-p minimum products: 169, 250, 297, 195, 585, 585, 195, 297, 250, 169. The p=1/10 169-product witnesses need 601 monomial basis gates; the best p=1/10 product-plus-basis estimate is 435. Only natural 4/7 and 7/4 orientations reach 195 products. |
| Zero completion | All 330 7/4 bit cuts | Minimum 425 products; the source-tailored extension remains much better at 195. |
| One-CNOT cross-block maps | All 56 | Minimum 388 products. |
| Random GL(11,2) with affine offsets | 128, seed 20261107 | Minimum 1,453 products. |
| Coordinate Toffoli shears | All 495 maps `a_i ^= a_j & a_k` | Minimum 195 products; two wrapper Toffolis raise it to 197. |
| Two-shear nonlinear maps | 128, seed 20261108 | Minimum 195 products; four wrapper Toffolis raise it to 199. |
| Conjugated Toffoli maps `L^-1 T L` | 128, seed 20261109 | Minimum 474 products; two wrapper Toffolis raise it to 476. |

All 2,046 coordinate partitions and all sampled/reversible maps exactly reconstructed the transformed mixed tensor. These counts are exact only for the fixed output-fanout transport and selected source extension; the ANF basis values are constructive upper estimates, not lower bounds. Artifacts: `research/dfarch_all_split_rank_screen.py`, `dfarch_all_split_rank_screen.json`, `dfarch_extreme_split_rank_screen.json`, `dfarch_zero_pad_rank2_screen.json`, `dfarch_cnot_rank2_screen.json`, `dfarch_gl_rank2_screen.json`, `dfarch_shear_rank2_screen.json`, `dfarch_two_shear_rank2_screen.json`, and `dfarch_conjugate_toffoli_rank2_screen.json`.

No new loader resulted. The existing `/home/user/work/out/candidates/cap8s_v3_rebuilt` remains the verified fallback at 303,596,804.8559: XOR-contract PASS at two seeds × eight trials and official PASS at default, `robust-a`, and `robust-b` (78,080 shots each). The candidate files were not modified during these screens. The remaining theoretical path below the two-level bound is a global deep-XAG/tensor synthesis method; prior exact SAT/CEGIS attempts timed out without a full-table witness.

### Continued work: exact product-span audit (2026-11-07 18:42 UTC)

I checked whether the 195 products from the best saved rank-2 cross-fanout factorization contain an XOR dependency after allowing the full free y/z-function space. Exact Gaussian elimination over truth tables on all 1,220 valid addresses gives free-basis rank 92 and free-plus-products rank 287, so the 195 products contribute 195 independent dimensions. Every product has nonzero output fanout, and the existing decomposition passes the exact loader-table check. Thus no product can be deleted while retaining these same product functions and changing only output XOR/free-function coefficients. This is not a lower bound against new nonlinear products or deeper XAG synthesis. Script and result: `research/dfarch_product_span_audit.py` and `.json`.

The cap8s_v3 candidate was not modified. Its full SHA-256 manifest still passes. No new architecture emerged; the open route is a constructive global deep-XAG/tensor synthesis that finds different nonlinear product functions, since same-family coefficient refitting has now been screened directly as well.

### Final acceptance rerun (2026-11-07 18:45 UTC)

Re-ran the unchanged bundled XOR-contract checker on all 15 loaders with 8 trials at seeds 12345 and 98765; both seeds pass with zero word, phase, selection, workspace, or address errors. Re-ran the official verifier at `default`, `robust-a`, and `robust-b`; all three pass at score 303,596,804.8559 with 78,080 shots. Fresh logs and verifier JSON are under `research/dfarch_final_xor_seed*.log` and `research/dfarch_final_official_*.json`. The candidate SHA-256 manifest passes again. These checks reconfirm the existing fallback only; they do not constitute a new architecture result.

### Continued work: z-cache factor gauges and padding completion (2026-11-07)

I tested whether the equivalent rank-2 factor gauges can change cache-mask co-occurrence. The search enumerated all six GL(2,2) factor bases for each of 195 rank-2 mixed matrices and ran 16 deterministic coordinate-descent restarts (four passes each). Every run retained all 55 pair edges; its best aggregate need score matched the source gauge (55 pairs, 436 pair incidences, 453 mask uses, maximum need size 5). The best exact materialization remains 195 products. The screen is in `research/dfarch_zcache_gauge_search.py` / `.json` / `.log`.

A per-pair certificate is stronger than the bounded search: for each of the 55 pairs of nonlinear z masks, at least one source mixed matrix needs both masks under all six of its gauges. Thus no independent per-matrix GL(2,2) choice can remove any edge from the co-occurrence graph. The exact witness lists are in `research/dfarch_zcache_pair_invariance.py` and `.json`; the mask supports use the bundled `emit_cap8s.needed_monos` calculation.

For padding, all valid addresses fill y=0..75; the 12 don't-care cells are only at y=76, z=4..15. In the fixed output-fanout representation, exact GF(2) row-rank checks show all 195 active mixed matrices already have rank 2 on the first 75 fully specified rows. Five additional fanout groups are zero. Therefore no choice of padding can make an active matrix rank below 2, and each continues to require at least one product. Since those 75 rows also pin each active matrix's two-dimensional z-factor space, any rank-2 completion can change only its coefficients within that same factor plane; the six-gauge pair certificate then preserves the 14-cache floor. This closes padding-only changes for the current fanout basis, not for different fanout bases. Artifact: `research/dfarch_padding_rank_cache_invariance.py` and `.json`.

### Continued work: SELECT-SWAP stripe price

The earlier 650-AND direct-QROM estimate used a 40-bit bus. I screened a SELECT-SWAP variant that splits the output into clean bus stripes so the bus plus 11 address qubits can fit within the 77 loader workspace qubits. Using the paper's optimistic leading terms `N/lambda + b*lambda` for a `b`-bit bus, with a second lookup to uncompute after copying into arbitrary payload, the best point is `b=14`, `lambda=4`: estimated workspace 67 and 2,166 Toffoli-leading terms for the 40-bit word. This is only an asymptotic-formula screen, not an exact emitter or gate count; even this optimistic estimate is far above 278. Artifact: `research/dfarch_qroam_stripe_price.py` and `.json`.

### Continued work: small deep-XAG exact search

The exact XOR-native SAT encoder was made self-contained by adding its local vendored CryptoMiniSat path. For k=4 output bit 0, a full 1,220-address K=2 model returned UNSAT after 3.68 s (12,264 variables, 21,960 clauses, 6,100 XOR constraints). K=3 had 22,053 variables, 43,920 clauses, and 8,540 XOR constraints; it timed out after 173.1 s wall time at the configured 120-second solver limit. No sample circuit or full loader resulted. This is a lower bound for one output at K=2 only; the timeout is not an infeasibility result. Script/log/result: `research/sat_xag_crypto.py`, `research/sat_xag_crypto_k2_bit0.log`, `research/sat_xag_crypto_k2_b0.json`, `research/sat_xag_crypto_k3_bit0.log`, and `research/sat_xag_crypto_k3_b0.json`.

### Continuation status and next direction

The exhaustive low-address affine conjugation screen produced a verified improvement, now packaged in `out/candidates/affine4_cache_k2_k8_k10/`. It saves three forward cache ANDs across ANGLE_2/8/10 and passes both acceptance tests. The full GL(4,2)×offset clique sweep and exact low-bound planner refinements are complete for the current decompositions. The compatible GL(2,2) gauge refit found no additional cache reduction. A larger architecture gain still needs changed global fanouts or a constructive deep-XAG method.

### Final re-verification after continuation (2026-11-07 19:16 UTC)

The candidate SHA-256 manifest passes again. The bundled arbitrary-payload XOR-contract checker passes on all 15 loaders at seeds 12345 and 98765, eight trials per seed, 146,400 shots per seed, zero errors. The unchanged official verifier passes at `default`, `robust-a`, and `robust-b`, each with 78,080 shots and score 303,596,804.8558826. Fresh evidence is in `research/dfarch_continuation_xor_seed*.log` and `research/dfarch_continuation_official_*.json`. These are repeat checks of the existing fallback; no new architecture or candidate is claimed.

### Resource log addendum

The z-cache gauge search used about 132 s CPU. The exact padding-rank, per-pair invariance, and QROAM-stripe formula screens each completed in about 1 s or less. The k=4 bit-0 SAT check used 3.7 s for K=2 and 173.1 s wall for the K=3 timeout. The three official salt reruns took about 52 s total; each 8-trial XOR-contract seed completed in a few seconds. No GPU/Modal time or external service was used.

### Continued work: exhaustive low-address affine conjugation (2026-11-07 19:44 UTC)

Enumerated all 322,560 affine maps of the low four selection bits for each of the 15 saved public decompositions. For each map, transformed all 104 distinct z-factor functions into ANF, formed exact product monomial support sets, and counted the product co-occurrence graph. The full per-loader screen is `research/dfarch_affine4_screen.json`; input extraction and implementation are `research/dfarch_affine4_prepare.py` and `dfarch_affine4_screen.cpp`. A factor-support shortlist was then sent through the exact sequence-aware MILP at 3 and 4 phases (`research/dfarch_affine4_refine.py`, `.json`). ANGLE_2, 8, and 10 each have an optimal 4-phase plan with 13 cache ANDs instead of 14. The best tested maps for k=0, 3, 12, and 13 did not improve their existing cache counts. No k=4 affine map breaks its complete product co-occurrence graph in this transported decomposition.

The three winning decompositions were emitted with explicit affine CNOT/X wrappers. The emitter's exact 1,220-address check confirmed each resulting circuit implements the original delta and restores selection/workspace. Packaged candidate `out/candidates/affine4_cache_k2_k8_k10/` retains the other 12 cap8s_v3 loaders and original `submission.npz`. Its SHA-256 manifest passes; the unchanged arbitrary-payload checker passes at seeds 12345 and 98765 × 8 trials (146,400 shots per seed, zero errors); and the official verifier passes at `default`, `robust-a`, and `robust-b` (78,080 shots each), score 303,476,663.65886796, T=15,156, Q=427. This is a verified refinement of the compliant baseline, not a deep-XAG architecture.

The exact cache screen used about 1 second wall for the C++ exhaustive sweep. Seven top-map MILP refinements used up to 30 seconds per phase-count solve; the three candidate maps compiled in about 20 seconds total. Contract checks used a few seconds per seed; official salts took about 15 seconds each. No external service or GPU was used.

### Full affine clique closure (2026-11-07 20:09 UTC)

The exhaustive GL(4,2)×offset support sweep was followed by an exact pairwise-co-occurrence clique lower bound over every map for every loader (`research/dfarch_affine4_all_clique.json`). Only k=0, 2, 8, and 10 admit any map whose cache lower bound is strictly below its baseline. For k=2/8/10 the best lower bound is 13 and the emitted candidate reaches 13. For k=0, 48 maps reach a lower bound of 11; after quotienting the planner input by z-bit permutations, these are two exact planner-equivalence classes, and both sequence-aware MILPs are optimal at the existing count 12. No affine map can improve the current cache count for the remaining eleven loaders. This closes cache-count gains from the entire low-four-bit affine family on the saved decompositions.

The unchanged candidate manifest was rechecked after this work (`sha256sum -c` passes). It remains the best result at 4,247 forward loader Toffolis/pass, official score 303,476,663.6589, and the prior two-seed XOR-contract / three-salt official evidence. No external submission or publication was made.

### Deep-XAG operand-symmetry follow-up (2026-11-07 20:15 UTC)

I repeated the full 1,220-address k=4 output-bit-0, K=3 CryptoMiniSat search with an exact lexicographic `A <= B` selector constraint on every AND gate, removing the commutative operand-swap symmetry without excluding any circuit. The model used 22,128 variables, 44,223 CNF clauses, and 8,540 native XOR constraints. It timed out after 264.3 seconds with no model or proof, so symmetry breaking did not resolve the search. K=2 remains UNSAT for this output only; neither K=3 timeout is an infeasibility result. Script and log/result: `research/sat_xag_crypto_sym.py`, `research/sat_xag_crypto_sym_k3_b0.log`, and `research/sat_xag_crypto_sym_k3_b0.json`.

### All-loader compatible GL(2,2) gauge refit (2026-11-07 20:23 UTC)

Across the targeted seven cases and the remaining eight originals (k=1,4,5,6,7,9,11,14), I refit every per-fanout rank-2 matrix through all six GL(2,2) bases and used 8 deterministic coordinate-descent restarts (3 passes). This covers all 15 original decompositions and the affine winners k=2,8,10. Every best gauge kept the exact same four-part need score as its source gauge (pair count, pair incidence, total masks, maximum need size). For each best assignment, the 77×16 residual remained exactly separable into free y/z functions, and product needs plus residual z masks were passed to the sequence-aware cache MILP. No returned plan was below baseline: k=0 stays at 12, k=3/12/13 and affine k=2/8/10 stay at 13, while the other eight stay at 14. Four-phase optimality was reached for k=0,2,4,8,10,12; the other four-phase solves returned baseline-count incumbents at the 45-second limit. This is a bounded local gauge search, not exhaustive over all simultaneous assignments. No new KMB was emitted. Artifacts: `research/dfarch_gauge_pair_screen_all.py`, `.json`, `.log`, `research/dfarch_gauge_refit_search.py`, `.json`, `.log`, `research/dfarch_gauge_refit_remaining.py`, `.json`, `.log`.

### Two-output deep-XAG sub-block SAT (2026-11-07 20:30 UTC)

To test the brief's sub-block route, I synthesized k=4 output bits 0 and 8 jointly with at most five AND gates, using all 1,220 valid addresses and the operand-swap symmetry break. These outputs share six rows in the current decomposition. CryptoMiniSat timed out after 281.0 seconds with no model or proof (55,209 variables, 128,645 clauses, 14,640 native XOR rows). This remains an inconclusive sub-block search; even a SAT circuit would need a joint fanout refit because no current product row feeds only this two-bit subset. Artifact: `research/sat_xag_crypto_sym_k5_b0_8.json` and `.log`.

### Resource log addendum (2026-11-07 20:30 UTC)

The full gauge refit used about 7 minutes of CPU across the 15 base loaders and three affine winners. The symmetry-broken single-output K=3 SAT run used 264.3 seconds; the symmetry-broken two-output K=5 run used 281.0 seconds. No GPU, Modal job, network download, or external service was used.

### Restart continuation: nonlinear shear cache price and deep-XAG refinement (2026-11-07)

I resumed from the report/checkpoint state, reread the mission, briefing, lead notes, and this report, and confirmed no SAT or verifier process had survived. A follow-up exact cache-price screen revisited the eight prefix-preserving coordinate Toffoli shears that tie the k=4 195-product rank-2 plan. For each, I rebuilt the transformed product decomposition, verified all 1,220 valid rows, included z-monomials needed by the free residual, and evaluated the 11-mask pairwise-clique lower bound. Every shear uses all 11 nonlinear masks with clique size 11, so the exact cache lower bound remains 14 (the baseline), before charging two wrapper Toffolis. No MILP was needed because the lower bound already rules out a cache reduction. Artifacts: `research/dfarch_toffoli_cache_screen.py`, `.json`, and `.log`. An initial attempted import of the broader 495-map list stopped at a non-prefix-preserving map; I corrected the screen to the eight domain-preserving equal-product maps and recorded only that complete screen above.

I also solved exact GF(2) evaluation systems for ANF extensions of every k=4 output bit on the 1,220 valid addresses, increasing the allowed degree from 0 upward. The five LSB outputs (bits 0, 8, 16, 24, 32) first admit degree-7 extensions; 20 other outputs first admit degree 9 and 15 first admit degree 10. No output admits degree at most 6. This is an exact algebraic-degree profile of the partial truth tables, not an AND-count bound or a loader. Artifact: `research/dfarch_valid_domain_anf_degree.json`.

A full-table CryptoMiniSat run for k=4 output bit 0, K=3, with useful/nonconstant-gate constraints but without operand-swap symmetry breaking timed out at 602.3 s (22,053 variables, 43,929 clauses, 8,540 native XOR rows). This is not a lower-bound result. The exact evidence is `research/sat_xag_crypto_useful_k3_b0_no_operand_order.json` and `.log`.


An alternate one-counterexample-per-refinement CEGIS policy then ran for K=3/bit 0 with a 16-row seed and 30 s per solve. It added 48 single-row counterexamples through 65 rows; sample circuits continued to disagree on 564–588 valid rows. The next solve timed out. Both useful-gate CEGIS policies therefore hit their solve-time wall around 65–72 rows without a full-table witness or proof; the multi-counterexample policy reached more addresses, while the one-counterexample policy kept individual rounds shorter. Results/logs: `research/sat_xag_cegis_useful_k3_b0_n16_c8_t1.json`, `research/sat_xag_cegis_useful_k3_b0.log`, `research/sat_xag_cegis_useful_k3_b0_n16_c1_t1.json`, and `research/sat_xag_cegis_useful_c1_k3_b0.log`.

A second exact full-table run with the same gate-use/nonconstant constraints added the operand-swap symmetry break for K=3/bit 0, with a 600 s limit. It also timed out without a model or proof. This is the corrected run from `research/sat_xag_crypto_useful.py`; its output is `research/sat_xag_crypto_sym_useful_k3_b0.{json,log}`. It remains a standalone output probe and requires a joint fanout replacement to demonstrate any loader saving.

### Higher-weight global fanout dependency screen (2026-11-08)

I extended the exact fanout-relation screen through support weight 7. A 3+4 meet-in-the-middle enumeration found all 1,110 distinct seven-vector XOR-zero supports among the 195 active output fanouts after checking all 58,409,520 four-subsets. For each support, a pruned dynamic chain search covered every order and orientation that could produce at most 195 products; the lower bound permits rank-zero output matrices and counts every possible outside-fanout collision. No proper prefix of any support collides with an outside fanout. The search visited 53,247,810 states, pruned 44,670,720, reached 337,920 terminal completions, and found no completion at 195 or fewer products; baseline remains 195 products plus 14 cache ANDs. The chain-price formula matched the reference transvection simulator on 400 random paths across 100 supports. This closes the weight-7 chain-completion family only; general fanout basis changes and deep XAG remain open. Evidence: `research/dfarch_global_fanout_weight7_supports.json`, `research/dfarch_global_fanout_weight7_ties.json`, `research/dfarch_global_fanout_weight7_dp.py`, and logs.

### Weight-8 global fanout relation screen (2026-11-08)

I enumerated all minimal weight-8 XOR-zero supports by sorting all 58,409,520 four-subset fanout XORs, then matching disjoint equal-XOR pairs. This found 23,629 unique minimal supports. None has a proper prefix collision with an outside fanout. For each support, all 28 pairwise mixed-matrix XORs were ranked exactly; every chain completion has seven such pair matrices, so the minimum spanning-tree cost is a lower bound on its product count. The MST sum is 13 for 374 supports and 14 for 23,255; therefore every chain completion costs at least 200 products, above 195. This closes the weight-8 chain-completion family and leaves the previously verified best unchanged. Artifacts: `research/dfarch_global_fanout_weight8_enum.cpp`, `research/dfarch_global_fanout_weight8_supports.json`, and `research/dfarch_global_fanout_weight8_mst.py/.json`.

As a broader diagnostic, the 195 source mixed matrices have 21 rank-cost-1 pairwise XOR edges and 18,894 rank-cost-2 edges, with no rank-cost-0 pairs. The rank-cost-1 graph's largest components have size 3. Thus any no-collision chain relation using at least 7 source matrices needs at least two cost-2 edges, giving at least 196 products. The exact weight-7 and weight-8 screens additionally checked relation supports and all possible outside-prefix collisions.

### Final resumed continuation (2026-11-08 05:58 UTC)

I pursued the next deep-XAG route with a normalized encoding that fixes each AND operand's affine constant to zero; the constant can be absorbed into free XOR forms over inputs and earlier gates. The full 1,220-address k=4 bit-0 model with useful-gate and commutative-operand constraints has 22,128 variables, 44,238 clauses, and 8,540 native XORs. CryptoMiniSat returned UNSAT for K=3 after 179.22 solver seconds. Together with the prior K=2 UNSAT result, this establishes a four-AND minimum for that output bit under the exact XAG model. It is not a lower bound for the joint 40-output loader and does not change its price. Evidence: `research/sat_xag_crypto_normalized.py`, `.json`, and `.log`.

I extended the same normalized bit-0 encoding to K=4. The 34,388-variable, 73,640-clause, 10,980-XOR model timed out after 600.99 solver seconds with no witness or proof. The result does not establish a five-AND minimum; it shows the normalized exact search still does not produce even a per-output circuit at K=4. Evidence: `research/sat_xag_crypto_normalized.py`, `research/sat_xag_crypto_normalized_k4_b0_600.json`, and `research/sat_xag_crypto_normalized_k4_b0_600.log`.

I then exhaustively composed all ordered pairs of the eight domain-preserving y-controlled shears that individually tie the 195-product rank-2 plan. All 64 transformed tables reconstruct exactly; every one retains 195 products and cache-clique lower bound 14. The two-gate address encoding requires four wrapper Toffolis, so every priced pair totals 213 versus the no-reencoding 209. This closes that composition family. Evidence: `research/dfarch_y_controlled_toffoli_pairs.py`, `.json`, and `.log`.

The accepted package was rechecked after these experiments. Its 41-file SHA-256 manifest passes. The XOR-contract checker passes for all 15 loaders at seeds 314159 and 271828 (8 trials, 146,400 shots per seed, zero errors). The official verifier passes at `default`, `robust-a`, and `robust-b`, 78,080 shots each, with score 303,426,713.76954746, T=15,154, Q=427, and lambda_eff=46.89198912546992. The submission NPZ and candidate files were not modified. Evidence: `research/dfarch_continuation_recheck/`.

#### Continuation resource log

The cache-shear screen completed in 1.2 s CPU across eight exact decompositions. The degree-profile elimination completed in about 1.5 s with low memory. The useful-gate SAT search reached its 600 s limit after formula construction in 0.05 s, using about 71 MiB RSS; no model or proof resulted. No candidate files changed and no external service was used.

### Continued work: relaxed cache retention and affine basis screen (2026-11-07)

I screened 257 invertible affine 11-bit address re-encodings (identity plus 256 seeded maps) for zero-completion ANF support of the five degree-7 LSB outputs. Identity remained best: output-bit supports `[358, 422, 438, 424, 376]`, total 2,018; no sampled map reduced any LSB support. This is a bounded support screen, not an XAG lower bound. The exact record is `research/dfarch_xag_affine_basis_screen.json`.

The symmetry-broken useful-gate exact K=3 SAT searches for k=4 output bits 0 and 32 both finished with `TIMEOUT` (602.25 and 630.29 solver seconds; 22,128 variables, 44,232 clauses, 8,540 native XORs each); neither produced a model or proof. Both are standalone output probes and cannot by themselves retire shared product gates. Artifacts: `research/sat_xag_crypto_sym_useful_k3_b0.json/.log` and `research/sat_xag_crypto_sym_useful_k3_b32.json/.log`.

A new lead note at 21:07 UTC described a relaxed z-cache lifetime idea: retained masks may outlive the availability of their original compute factors, provided each newly computed mask has a valid factorization at compute, every mask being erased has a valid factorization immediately before erasure, and the final live set is closed for cleanup. I implemented that exact MILP and independently replayed those three conditions on every returned schedule in `research/dfarch_relaxed_cache_plan.py`.

The first test on the unmodified k=0 decomposition returns an optimal 11-cache plan in four phases, versus the old 12-cache plan. The P=3 model is optimal at 12; P=4 and P=5 are optimal at 11 (P=4 lower-bound objective 11.0032). Feeding the P=4 plan to the bundled emitter builds k=0 with 217 product CCXs + 69 y-basis CCXs + 11 cache CCXs = 297 Toffolis, 128 qubits. The emitter's exact simulation checks all 1,220 valid addresses, selection restoration, clean workspace, and MBU factor controls. Stacked with the earlier affine k=2/8/10 loaders, this candidate passes the arbitrary-payload contract at seeds 314159 and 271828 × 8 trials and the official verifier at `default`, `robust-a`, and `robust-b`, all at 303,436,616.59319645 (78,080 shots each). The SHA-256 manifest passes. Package: `out/candidates/affine4_relaxed_cache_k0/`; plan and exact relaxed planner: `research/dfarch_relaxed_k0.json` and `research/dfarch_relaxed_cache_plan.py`.

The complete relaxed-plan sweep covered all 15 base loaders and the k=2/8/10 affine winners, with P=3/4/5 and a 45-second cap per MILP. Checkpoint JSON/log: `research/dfarch_relaxed_all.json` and `.log`. The previous affine candidate was also independently rechecked at new seeds 314159 and 271828 and all three official salts; the newer k=0 relaxed candidate supersedes it.

Separately, I expanded all 48 affine k=0 maps with strict clique lower bound 11. Quotienting their relaxed-planner inputs by z-bit permutations yields two exact equivalence classes of 24 maps each. Both class representatives solve optimally at 11 cache computes for P=4 and P=5, so no affine k=0 map in this lower-bound class beats the identity relaxed plan. Other k=0 maps have a strictly higher clique lower bound. Results and log: `research/dfarch_relaxed_affine_k0_classes.json` and `.log`.

The unmodified k=4 loader's harder five-phase relaxation was allowed a 600-second solve budget. HiGHS proved the 14-cache incumbent optimal (dual objective 14.0022) in 244 seconds, so this relaxed schedule does not save a cache compute for the mission's k=4 target. Evidence: `research/dfarch_relaxed_k4_p5_long.json` and `.log`.

#### Resource log addendum

The affine support screen took 2.81 s. The exact relaxed k=0 cache solves used about 39 s total across P=3/4/5; emission and exhaustive table self-check completed in under 1 s. The all-loader relaxed planner completed all 17 decomposition variants. The two SAT probes each used one CPU; no external service or publication was used.


### Relaxed-cache all-loader sweep closeout (2026-11-07 21:41 UTC)

The exact relaxed-lifetime MILP finished all 17 decompositions: 15 original loaders plus the affine winners for k=2, 8, and 10, at P=3/4/5. It found no plan below the known cache count. The k=0 base decomposition remains the only reduction (12 to 11). Affine k=2/8/10 return 13, matching their exact count floor. Many 45-second P=4/P=5 solves on unchanged original loaders time out with the existing count; this is not being treated as a proof by solver status alone.

The independent exhaustive GL(4,2)×offset co-occurrence screen supplies the relevant floor: for each unchanged original loader other than k=0, no affine map has a clique lower bound below its current cache count; the identity map is included. The lower bound is `used nonlinear masks + max(0, largest pairwise-co-occurring mask clique − 8)`, valid for any phase schedule because all masks in a clique must be simultaneously live at some product use. It therefore rules out another cache-compute saving within these saved product/factor needs despite the MILP timeouts. The longer k=1 P=4 solve proved the existing count 14 optimal; its P=5 solve timed out at 600 s with incumbent 14, also consistent with the clique floor. Exact artifacts: `research/dfarch_relaxed_all.json/.log`, `research/dfarch_relaxed_k1_long.json/.log`, and `research/dfarch_affine4_all_clique.json`.

At the time of this note, the referenced Jacobi-148 artifact was not present. The subsequent 23:46 lead note supplied a different public weight-refit artifact under `bundle/df_isabe_npz/`; that is now stacked and independently verified as recorded below. The older affine-only and pre-refit candidate directories remain preserved.


### Valid-domain-preserving y-to-z shear search (2026-11-07 22:00 UTC)

I searched the zero-Toffoli affine family `z_new = z_old XOR P(y)` with `P(76)=0`, which preserves all 1,220 valid addresses and uses only CNOTs. Each trial refactored the exact k=4 mixed table under the transformed coordinates while retaining the current output fanouts. The identity uses 195 products / 390 rank-one terms; all 24 single-basis neighbors cost 388–397 products, and the best of 192 seeded random maps costs 586. Eight annealing refinements from the best random starts bottomed at 395 or worse. The saved best is the identity, and the saved decomposition passes the exact table check. This is a bounded negative for this local search, not a lower bound on the full 2^24 family. Script/results: `research/dfarch_yz_shear_anneal.py`, `.json`, and `_single_neighborhood.json`.

The next exact screen was over all 2,304 affine low-z maps `z_new = M z_old XOR b` that preserve the partial final address row, with a fresh rank-2 refactor after each map. Every map retained 195 products / 390 rank-one terms. The subsequent exact co-occurrence scan found 11 used masks, all 55 pair edges, and cache lower bound 14 for every map. Artifacts: `research/dfarch_low4_retopology.py/.json` and `research/dfarch_low4_cache_lb.py/.json`.

### Continued exact address-map screens (2026-11-07 22:30 UTC)

The sparse linear y-to-z shear search completed through coefficient weight four: all 12,950 maps with up to four selected coefficients in `z <- z XOR P(y)`, `P(76)=0`, were exactly refactored and cache-priced. Identity remains best at 195 products and cache lower bound 14. The 10,626 weight-four maps alone have minimum 388 products, and every one has cache lower bound 14. Evidence: `research/dfarch_yz_shear_sparse.py/.json/.log` and `research/dfarch_yz_shear_weight4_parallel.py/.json/.log`.

I then tested all 294 single y-controlled Toffoli shears `z_t ^= (y_i=p_i) AND (y_j=p_j)` that preserve the 1,220-address domain. Every transformed mixed table passes the exact product-table reconstruction. The cache lower bound is 14 for all 294. Eight maps tie 195 products, making their priced lower bound 211 after two Toffolis to apply and undo the address map; the other maps have 384 or more products and price at least 400. This one-gate family cannot beat the 209-product-plus-cache baseline. Evidence: `research/dfarch_y_controlled_toffoli.py/.json`.

The earlier exact k=4 screens also close the 32 one-Toffoli low-z maps and all 1,024 ordered pairs of those maps: products remain 195, the cache lower bound remains 14, and wrapper charges make totals 211 and 213. Their results are in `research/dfarch_low4_toffoli_cache.py/.json` and `research/dfarch_low4_two_toffoli_cache.py/.json`. I also composed all 64 ordered pairs among the eight y-controlled maps that individually tie 195 products; every composition retains 195 products and cache lower bound 14. Distinct pairs price at 213 with four wrapper Toffolis; equal gates cancel to identity and recover the 209 baseline. Evidence: `research/dfarch_y_controlled_toffoli_pairs.py/.json`.

At this historical checkpoint, the local best was `affine4_relaxed_cache_k0` at 303,436,616.5932. The later isabe11am00re refit stack is recorded in the acceptance section above. The exact composition screen over all 2,304 low-z affine maps and each of the eight y-controlled shears that individually tie 195 products remains complete: all 18,432 combinations retain 195 products and cache lower bound 14. Evidence: `research/dfarch_affine_y_toffoli_compose.py/.json/.log`.

I then switched to a changed global fanout basis. The grouped k=4 table has 200 fanout vectors, of which five carry zero mixed matrices; the remaining 195 mixed matrices are linearly independent over GF(2) in the 76×15 mixed space. Therefore every invertible basis recombination of these 195 active components retains 195 nonzero matrices and costs at least one product per component. The exact certificate is `research/dfarch_global_fanout_matrix_rank.py/.json`.

The 195 exact output-fanout groups admit 37,830 oriented elementary transvections. An exact one-move price scan finds no strict product-count reduction; 42 moves tie at 195 products, while 37,788 rise to 196. All 42 tie decompositions retain cache lower bound 14. Sixteen 30,000-step annealing restarts also bottom at 195 products; their exact checked best decomposition remains at 195 products and cache lower bound 14. Eight neutral-plateau walks visited 192 states in total (25 unique states per walk); every visited state exactly reconstructs the table at 195 products and cache lower bound 14. A random sample of 512 +1-product moves also retains cache lower bound 14, so each prices at 210.

The full exact cache-bound sweep is now complete for all 37,788 +1-product moves. Every candidate reconstructs the valid-address table exactly; 37,785 have cache lower bound 14 and three have lower bound 13. The best total lower bound is 209, tying the existing exact 195+14 plan. Its exact changed-matrix decomposition has 196 products; the cache value 13 is a clique lower bound, not an exact schedule, so this closes the one-move neighborhood without claiming an exact 13-cache circuit. The fast constructor matched the original full materializer row-for-row on eight sampled moves. Evidence: `research/dfarch_global_fanout_cache_full_fast.py/.log/.json`; earlier pair/plateau/sample evidence remains in `research/dfarch_global_fanout_transvections.py/.json/.log`, `research/dfarch_global_fanout_plateau.py/.json/.log`, and `research/dfarch_global_fanout_cache_sample.py/.json/.log`. Existing single-/two-output deep-XAG SAT probes time out and do not establish infeasibility.

The next exact search generalizes the zero-Toffoli `z <- z XOR P(y)` re-encoding. The compiler's 77 y-features—seven selection bits, 69 computed y-basis values, and a constant—form an invertible basis for all functions on the 77 live y rows. Thus any row-dependent z translation with `P(76)=0` can be applied and undone using CNOT/X wrappers that reuse existing y-basis computations; it need not be limited to the previously screened linear-in-y shear family. This claim is scoped to z translations and the current y domain. Each transformed product table and cache bound is checked exactly. The first expansion is the complete 304-coordinate one-shift neighborhood (one z bit on one of the 76 complete y rows); results will be recorded under `research/dfarch_yz_shear_arbitrary_*`.


### Local perturbation Jacobi closeout and lead-pivot update (2026-11-08)

Six deterministic simultaneous-Givens perturbations were each followed by 20 exact cyclic pairwise sign-region-minimization sweeps. End `lambda_H2` values were 269.3543174, 269.3009952, 269.5304244, 269.7368562, 270.2547726, and 270.7559351. None beats the direct-start 269.2270626859. The best artifact is byte-identical to the accepted direct-start NPZ (SHA-256 `5ca60cf3c0a4154928a0d94a5a03c379726764336a28d79f653a27d1444b87b0`); no candidate or score changed. Full trajectories are in `research/dfarch_jacobi_local_perturb.json`.

The newest lead note (01:24 UTC) establishes a factorization-independent `lambda_eff >= 46.786` and says only about 0.23% lambda improvement remains. Further copy-gauge-only work is therefore deprioritized. The next experiment follows its compiler request: a reusable table-to-loader path benchmarked on the current words and three random re-quantizations of perturbed vectors.


### Generic word-table compiler, output-basis optimization, and deep-XAG follow-up (2026-11-08)

`research/dfarch_generic_loader_compiler.py` accepts `angle_words` and `tree_edges` at the active J=5, brot=8 dimensions. It replays the accepted table's affine/relaxed-cache family at exactly 4,246 forward Toffolis/pass. For new words it creates exact z-ANF/y-basis decompositions, emits all 15 KMB loaders, checks every valid address and the 128-qubit cap, and supports arbitrary payload XOR.

I generated three deterministic, reference-branch re-quantizations by perturbing decoded vectors at RMS 9.91e-9, 9.88e-7, and 9.93e-5, then inverse-encoding on the submitted Givens tree and rounding at 8 bits. They change 1,375, 1,381, and 9,612 angle cells; maximum vector round-trip errors after quantization are 1.10e-7, 1.05e-5, and 1.12e-3. A direct z-ANF/y-basis compile uses 18,300 Toffolis/pass on each.

I then added `research/dfarch_generic_output_basis.py`: an invertible CNOT basis on the 40 payload bits, exact transvections over the 40 output slices, and paired monomial rank-one terms. The output-basis circuits wrap the transformed table with the inverse CNOT network. All 45 loaders pass exact emitter checks and the arbitrary-payload XOR contract at seeds 314159 and 271828 × 8 trials (zero errors; max 128 qubits). Total Toffolis/pass are 5,679, 5,675, and 5,701 on the three perturbed tables. Six additional 20,000-step restarts on the first set reproduce 5,679; the local output-basis search did not move. The accepted word table still compiles to 4,246 with its cached affine/relaxed plan. The perturbed NPZs were cost probes only; W was not refit, and no score is claimed.

For the accepted structured k=4 loader, the same output-basis compiler finds 255 products + 80 infrastructure = 335 Toffolis at 126 qubits, worse than the accepted 195 products + 83 infrastructure = 278. Thus the product-basis transvections do not improve this loader. Earlier principal-branch re-encoding pilot artifacts are preserved under `research/generic_loader_benchmark_principal_branch_pilot/`; the reported three-set benchmark above uses reference-aligned re-quantization.

The deep-XAG follow-up focused on output bits 22 and 23, the highest-overlap pair in the source decomposition (102 shared source product rows). A symmetry-broken useful-gate full-table K=3 SAT search timed out after 180.6 s (25,803 variables, 55,212 clauses, 9,760 XOR rows). CEGIS K=5 and K=6 each found sample fits before timing out after counterexamples; K=7 timed out on its initial 64-row sample. No full-table circuit or proof resulted. Artifacts: `research/sat_xag_crypto_sym_useful_k3_b22_23.json`, `research/sat_xag_cegis_k5_b22_23_n64_c16_t1.json`, `research/sat_xag_cegis_k6_b22_23_n64_c16_t1.json`, and `research/sat_xag_cegis_k7_b22_23_n64_c16_t1.json`. All timeouts remain inconclusive.

The best candidate remains `/home/user/work/out/candidates/affine4_relaxed_cache_k0_isabe_jacobi` at score 303,426,713.7695, forward ANGLE cost 4,246, 128 qubits/angle, three official salts and two XOR-contract seeds. The next architecture work is a different multi-output nonlinear factorization or a stronger deep-XAG synthesis method; output-basis linear recombination and this SAT/CEGIS neighborhood did not produce a loader improvement.

### Continued architecture search: rank-based output basis and rowwise z translations (2026-11-08)

I re-ran the official verifier on the unchanged accepted package at `default`, `robust-a`, and `robust-b`; all three returned PASS with score 303,426,713.76954746, T=15,154, Q=427, and 78,080 shots. Fresh JSON and logs are under `research/dfarch_final_acceptance_recheck/`.

A separate output-basis screen priced each transformed 76×15 mixed output slice by its exact GF(2) matrix rank, with one Toffoli per rank-two term. On k=4, the standard output basis costs 295 products, greedy CNOT transvections reach 254, and 24 annealing runs (12×20,000 proposals from the direct basis and 12 from the greedy basis) reach 253. Exact rank-one cross-output gauge optimization over this best basis still costs 253: 16 randomized starts found no duplicate y/z factors or lower fanout pairing. These are exact construction prices for this basis family, all above the accepted 195 products; no candidate was emitted. Artifacts: `research/dfarch_rank2_output_basis.py/.json` and `research/dfarch_rank2_crossgroup_basis.py/.json`.

I also completed the 1,140-map one-row vector neighborhood `z_new = z_old XOR d` at one of y=0..75, with every nonzero 4-bit d. Each transformed source decomposition was exactly checked on all 1,220 addresses and refactored. Product prices range from 303 to 367, with the minimum 303, so none can compete with the 195-product source. This expands the earlier 304 single-coordinate neighborhood to all multi-bit translations localized on one row. Results: `research/dfarch_yz_shear_multibit_rows.py/.json`.

The follow-up was a random-start/local-anneal screen over the full arbitrary rowwise family `P:{0..75}→GF(2)^4`, `z_new=z_old XOR P(y)`, whose zero-Toffoli wrappers use the existing complete y-feature basis. This is an address re-encoding of the same words, not a word refit.

The arbitrary rowwise search completed 256 random starts over support sizes 2..76 and eight 100-step categorical anneals from the best starts. Random starts bottomed at 352 products; the best annealed table is 329 products (one active y row), all exactly checked. No map approaches 195. Artifacts: `research/dfarch_yz_shear_random_rows.py/.json/.log`.

I then tested exact tensor-nullspace gauges that add the same matrix to fanout components whose output vectors XOR to zero. A rank-two increment chosen to cancel one component requires the remaining fanouts to be spanned by components whose matrix sums stay rank≤2; across all 195 targets there are no such witnesses. A broader rank-one-increment screen enumerated 1,170 unique y⊗z increments from the six GL(2,2) gauges, found no fanout dependency among the compatible groups (at most 19 groups), and therefore no rank-preserving move to price. These are scoped exact screens of additive kernel gauges, not a lower bound on general tensor decompositions. Evidence: `research/dfarch_fanout_nullspace_elimination.py/.json` and `research/dfarch_fanout_rankone_kernel_gauge.py/.json`.

The accepted candidate passed fresh arbitrary-payload contract runs at seeds 13579 and 24680, eight trials each, all 15 loaders, 146,400 shots per seed with zero errors. Together with the fresh three-salt official rerun and the 41-file SHA manifest check, the packaged candidate is re-verified. No circuit or submission NPZ was modified. The next unclosed architecture direction is a constructive global multi-output XAG/tensor factorization that changes the nonlinear product family itself; the finite output-basis, rowwise-translation, and additive fanout-kernel neighborhoods above did not find one.

### Amplitude-mask don't-care loader price probe (2026-11-08 02:53 UTC)

I followed the newest lead note by deriving the per-entry free-low-bit masks from the decoded Givens parent amplitudes, then testing loaders 0 and 14 at AREF 0.01 and 0.02. Globally these masks free 2.607% and 4.541% of all angle-word bits. For a selected loader, the current-batch angle entries alone account for 0.098%/0.137% of its 40×1220 output bits on loader 0, and 5.051%/8.607% on loader 14.

First completion rule: set each allowed current angle bit equal to the preceding batch bit (zero for loader 0), so the corresponding loader output bit becomes zero. The exact generic rank-two/output-basis compiler self-checks all 1,220 addresses and clean workspace. On loader 0 its Toffolis rise 366→367 at AREF 0.01 and 366→367 at AREF 0.02. On loader 14 they rise 340→360 at both thresholds. These costs are for the generic rank compiler, whose original-table cost is already above the accepted compiler's 278 (loader 14) and 297 (loader 0); the completion does not approach the current candidate.

Second, I audited whether any subset of the accepted decomposition's existing product terms can be absorbed entirely into the allowed free output cells. For each threshold and loader, the product-effect columns restricted to fixed output bits have full rank: 217/217 for loader 0 and 195/195 for loader 14. No single term or pair has a legal support-only-on-free-cells difference; the smallest fixed-cell violation counts are 214/394 for loader 0 and 199/359 for loader 14. Therefore no nonempty combination of the current product list can be deleted by choosing these free bits. This exact result is limited to the current product functions; it does not exclude a new factorization or a joint W refit.

No weighted-table refit was available in this subtask, so these are architecture prices only and no score is claimed. The accepted NPZ hash is unchanged. Artifacts: `research/dfarch_dontcare_zero_completion.py`, `research/dfarch_dontcare_zero_completion/summary.json`, `research/dfarch_dontcare_product_drop.py`, and `research/dfarch_dontcare_product_drop.json`.

I then searched completions directly in the best per-output matrix-rank basis. For each permitted loader bit I evaluated its exact rank-cost change; six shuffled coordinate passes and two 5,000-pair sweeps accepted no bit on loaders 0 or 14 at either threshold. The output-basis compiler re-emits the unmodified table at 366 Toffolis for loader 0 and 340 for loader 14, and the search found no cheaper exact completion. The completion-independent fixed-row rank screen also leaves all 40 identity-basis slices on loader 0 at rank 15; on loader 14 it gives per-output product floors 294 (identity) / 254 (current greedy basis) at AREF 0.01 and 275 / 235 at AREF 0.02. These are scoped per-output rank prices and do not bound cross-output product sharing. A basis-search relaxation that unions free source bits independently per transformed output became trivial (zero floor), so it is not used as an architecture bound. Evidence: `research/dfarch_dontcare_rank_search.py`, `research/dfarch_dontcare_rank_search/summary.json`, `research/dfarch_dontcare_fixedrow_rank.py`, and `research/dfarch_dontcare_fixedrow_rank.json`.

The cache-specific check found no nonzero intersection between the permitted-cell subspace and the 92-dimensional free y/z residual space, separately for every output bit on loaders 0 and 14 at both thresholds. Thus no masked change can preserve the current product list while only changing its free residual; this closes cache-only changes under these masks for the saved decompositions. Exact nullspace checks: `research/dfarch_dontcare_free_function.py` and `research/dfarch_dontcare_free_function.json`.


### Exhaustive two-step neutral fanout-basis continuation (2026-11-08 03:12 UTC)

I extended the exact global fanout-transvection search by taking each of the 42 neutral first moves from the 195-product basis (all 42 induce distinct states), then scanning every oriented transvection from each resulting state. This covers 1,588,860 second moves: 1,587,096 increase the rank-based product price by one, and 1,764 are neutral. Every nonpositive continuation was fully materialized and checked against the exact k=4 table, then priced with the cache-clique lower bound. All 1,764 remain at 195 products and a 14-cache lower bound, for total lower bound 209; no continuation beats the exact 195+14 baseline. This closes the two-move neighborhood when the first move is neutral, not all two-move sequences. Artifacts: `research/dfarch_global_fanout_two_neutral.py` and `research/dfarch_global_fanout_two_neutral.json`. The accepted package and NPZ are unchanged.

The next architecture route remains a product-function-changing multi-output synthesis or a stronger deep-XAG method. Existing SAT searches were time-limited, so I am continuing by auditing the available encodings and solver setup for a more useful bounded synthesis target.


### Continued global fanout and deep-XAG probes (2026-11-08 03:45 UTC)

I exhaustively continued the fanout-transvection neighborhoods. From each of the three one-move states whose product-plus-cache lower bound was 209 (196 products + 13 cache), all second transvections were scanned. The 135 non-increasing continuations were exactly materialized and table-checked; 132 have 196 products, three return to 195, and their cache lower bounds are 13 or 14. Every total lower bound is at least 209. Evidence: `research/dfarch_global_fanout_cache13_followup.py/.json`.

I then searched higher-order fanout dependencies. The 195 fanout vectors have rank 35; there are no pair-sum collisions, no disjoint weight-4 relations, one weight-5 relation, and 43 weight-6 relations. All 960 chain transforms of the weight-5 relation and all 495,360 chain transforms of the weight-6 relations price at 198 or 199 products. Representative weight-5 and weight-6 transforms exactly reconstruct the k=4 table. Since the same residual requires all 11 nonlinear z masks, these states have total lower bound at least 69 y-basis + 198 products + 11 z-cache = 278, tying the current loader. Evidence: `research/dfarch_global_fanout_dependency_sweep.py/.json` and `research/dfarch_global_fanout_minimal_dependency.py/.json`.

For the unique weight-5 relation, I enumerated all 322,560 invertible 5×5 GF(2) completions with its dependency as the zero-fanout row. Product counts range from 198 to 205; none reaches 195, so that full completion family cannot lower the loader's product-plus-infra count. For each of the 43 weight-6 dependencies, I also checked every completion whose five surviving mixed matrices each cost one product; none satisfies the basis-completion constraint. This last check is scoped to rank-cost-one surviving matrices, not higher-rank completions that collide with external fanouts. Evidence: `research/dfarch_global_fanout_dependency_gl5.py/.json` and `research/dfarch_global_fanout_dependency_lowrank_complete.py/.json`.

I compared the earlier K=5, bits-22/23 CEGIS probe with vendored CaDiCaL using a CNF encoding of the parity rows. It fit the initial 64-row sample, but replay found 576 full-table mismatches. After adding 16 counterexamples, the 80-row formula had 11,774 variables and 41,360 clauses; CaDiCaL did not finish within an approximately 173-second external cap. This is inconclusive and produced no full-table circuit. The adapter records that this build does not support limited solves or its PySAT interrupt hook. Evidence: `research/sat_xag_cegis_pysat.py`, `research/dfarch_sat_cadical_k5_b22_23.json`, and `.log`.

No loader or submission words changed. The accepted candidate remains the official and XOR-contract verified best. The only still-promising architecture direction is a substantially stronger product-function-changing deep-XAG synthesis method; the tested output-basis and low-weight fanout-dependency neighborhoods did not improve it.


### Deep-XAG CEGIS follow-up (2026-11-08 03:52 UTC)

I tried increasing the CEGIS counterexample batch on the K=5 output-bit pair 22/23. With 64 initial rows and 64 counterexamples per refinement, the first model exposed 538 full-table mismatches; the 128-row solve timed out after 67.8 seconds. Adding all 538 mismatches at once reached 602 rows, then CryptoMiniSat exited with an internal `delete_gausswatch()` assertion (exit 134). This is a solver failure, not an infeasibility result. Evidence: `research/sat_xag_cegis_useful_k5_b22_23_n64_c64_t1.json` and `research/dfarch_sat_crypto_k5_b22_23_all_ce.json/.log`.

I also added safe syntactic constraints excluding removable AND gates whose operand is constant or whose two affine linear parts are equal. The K=5 pair fit its initial 64-row sample, with 577 mismatches over the full table; the 80-row refinement timed out after 61.7 seconds. This tightened encoding did not produce a full-table circuit. Evidence: `research/sat_xag_cegis_nonaffine.py` and `research/sat_xag_cegis_nonaffine_k5_b22_23_n64_c16_t1.json`.

Together with the CaDiCaL CNF comparison, the currently tested CEGIS encodings do not reach a full-table witness. The accepted loader and submission NPZ remain unchanged.


### Additional SAT-engine comparison (2026-11-08 04:01 UTC)

I ran the same K=5, bits-22/23 CNF parity model through Glucose 4 and MapleChrono. Glucose did not return a model for the initial 64-row sample within 100 seconds. MapleChrono fit that sample, found 611 full-table mismatches, and timed out on the 80-row refinement at 100 seconds. PySAT Kissat 4.0.4 cannot be used with this incremental encoder: its wrapper aborts when CEGIS adds a row because incremental solving is unsupported. None produced a full-table circuit. Evidence: `research/sat_xag_cegis_glucose5_k5_b22_23.json/.log`, `research/sat_xag_cegis_kissat_k5_b22_23.json/.log`, and `research/sat_xag_cegis_maplechrono_k5_b22_23.json/.log`.

The alternate solver tests leave deep-XAG synthesis unresolved and still promising in theory, but the available bounded encodings do not produce a usable loader. The accepted compliant candidate remains unchanged.


### Continued architecture search: Givens commutation and amplitude-mask co-design (2026-11-08 04:42 UTC)

#### Exhaustive independent boundary swaps

All 14 swaps at the boundaries between 5-edge angle batches have disjoint Givens endpoints. I exhaustively priced all 16,384 subsets. For unchanged tables the screen uses the accepted exact KMB costs; for changed tables it uses 80 infrastructure Toffolis plus the greedy output-basis rank-product price. The unchanged schedule is best at 4,246; the next schedule is 4,361, and every other nonidentity schedule is higher. This is a mixed exact/proxy screen, not a proof that no refactored decomposition could improve a swapped table. Artifact: `research/dfarch_tree_boundary_swaps.py` and `research/dfarch_tree_boundary_swaps/screen.json`.

#### Longer adjacent disjoint-edge commutations

I then allowed adjacent swaps anywhere in the 75-edge sequence, checking the two current tree edges for disjoint endpoints at every move. A 16-restart, 50,000-proposal-per-restart anneal reduced the exact identity-output rank surrogate from 4,519 to 4,488. Its saved 75-edge schedule has an adjacent-swap certificate and decodes every row to the original vectors with zero measured fp64 difference. The stronger greedy output-basis rank price worsens from 5,130 to 5,152. I emitted all 15 loaders anyway: each exact all-address emitter check passes and the maximum width is 128, but the forward count is 5,152. The research package passes the arbitrary-payload XOR checker at seeds 12345 and 98765 (8 trials, 146,400 loader shots per seed), and the official verifier at default / robust-a / robust-b, each with 78,080 shots. All salts score 339,708,171.1637 (T=16,966, Q=427), far above the accepted score. This closes the tested annealing schedule as a negative, not the full space of legal commutation orders. Artifacts: `research/dfarch_tree_commutation_anneal/`.

#### Global amplitude-mask bit completion

The AREF=0.02 mask exposes 33,242 angle bits, 4.5413% of all table bits. Using the exact per-output mixed-matrix product price `sum ceil(rank/2)`, an exhaustive one-toggle pass found 29,977 neutral changes and 3,265 changes costing +1; none lowers the 4,519 baseline. Eight seeded 20,000-step anneals accepted no improvement. A separate seeded sample of 300,000 distinct two-toggle combinations found only deltas 0, +1, or +2 (241,580 / 54,675 / 3,745); no two-bit completion reduces the price. This is a global angle-word mask screen, while prior `dfarch_dontcare_*` results checked selected loader-local completions and current-product deletion. Neither prices a new global tensor factorization or a joint QAT weight refit. Artifacts: `research/dfarch_masked_word_anneal.py`, `search_aref_0.02.json`, and `pair_screen_aref_0.02.json`.

### New exact representation freedom: rowwise Givens sign gauge

For each tree edge, toggling both endpoint signs in the intermediate diagonal gauge maps its Givens angle from `theta` to `(-1)^(g_p XOR g_c) theta + pi*t` while keeping the sequence a pure Givens product. The tree incidence matrix has a unique edge-toggle solution for final gauge `-I`; here it toggles 54 of 75 angles. That alternate sequence maps every decoded row to its global negative, so its rank-one projector is identical. Each address row can choose the original or alternate sequence independently, yielding 2^1220 exact projector-preserving angle tables without consuming the approximation budget.

The constructed alternative decodes to plus/minus the original row with maximum component error 7.77e-16. The identity and all-alternate tables both price at 4,519 under the independent-output rank objective. On loader k=4, all 743,590 pairs of row-gauge toggles leave that objective exactly unchanged; a shuffled single-row pass also finds no decreasing move. Twelve seeded random mixtures and eleven address-bit mask patterns, priced by greedy output-basis ranks across all loaders, all lose to the base table (best nonidentity price 5,243 versus 5,130). Thus the representation freedom is exact and reusable, but these tested completions did not lower the compiler price. No mixed gauge table was emitted as a candidate. Artifacts: `research/dfarch_rowwise_givens_sign_gauge.py`, `analysis.json`, `pair_screen_k4.json`, and `random_mixture_screen.json`.

I expanded this from the k=4 pair scan to the exact per-output rank price across all 15 loaders. Two shuffled coordinate passes over all 1,220 row choices accepted no flip. A 5,000-proposal simulated anneal visited mixed gauges, but every proposed row flip had exactly zero rank-price delta; its best table remained the original at 4,519. This shows the independent-output rank objective is invariant along the sampled walk, although it does not prove invariance for every gauge assignment or for the compiler's greedy output-basis objective. Evidence: `research/dfarch_rowwise_givens_sign_gauge/full_rank_descent.log`, `analysis.json`, and `research/dfarch_rowwise_gauge_anneal.py` / `anneal_rank_price.json`.

I then co-designed the same gauge freedom with the AREF=0.02 amplitude mask using a seeded random half-row gauge. All 33,242 allowed angle-bit toggles (4.5413% of all angle bits) have one-toggle price deltas 0 or +1 (29,977 / 3,265), matching the base-table screen. Four 20,000-proposal masked completions bottom at 4,519, with zero changed bits in the best state. The sampled gauge/mask combination therefore offers no rank-price reduction; it does not test a joint weight refit. Its exact gauge table, mask search script, logs, and result are under `research/dfarch_masked_gauge_co_design/`.

### Deep-XAG threaded follow-up and current-candidate recheck

I reran the exact full-valid-address k=4 output-bit-0 K=3 XAG model with CryptoMiniSat using two threads. The unchanged formula has 22,053 variables, 43,920 clauses, and 8,540 native XOR rows; it timed out after 151.1 seconds of reported solve time without a model or proof. This remains inconclusive and does not establish a lower bound. Evidence: `research/sat_xag_crypto_threaded.py` and `research/sat_xag_crypto_threads2_k3_b0.json`.

Finally, the accepted candidate directory's full SHA-256 manifest passed. Fresh XOR-contract runs at seeds 314159 and 271828 passed all 15 loaders (8 trials each, zero bad word / phase / selection / workspace shots). Fresh official runs at default, robust-a, and robust-b all passed at score 303,426,713.76954746, T=15,154, Q=427, with 78,080 shots each. Logs and JSONs: `research/dfarch_final_best_recheck/`. The candidate and submission NPZ were not changed.

#### Continuation resource log

The exact boundary-swap price screen used about 5 seconds; the longer legal-commutation anneal used about 19 seconds, and exact generic emission plus acceptance checks used about 62 seconds. AREF=0.02 masked-word annealing used about 70 seconds and the 300,000-pair screen about 190 seconds. The exhaustive k=4 row-gauge pair scan used about 110 seconds; random-mixture pricing used about 11 seconds. The full-address gauge coordinate descent used 77 seconds; its 5,000-step anneal used 160 seconds. The gauge/mask co-design screen used 40 seconds. The two-thread XAG attempt used about 151 solver seconds. The accepted candidate recheck used about 53 seconds. The only added runtime dependency is SciPy 1.18.1 installed in `/home/user/work/venv` for the compliant phase planner; the system Python and candidate files were not modified. The weight-7 DP used about 96 seconds; the C++ weight-8 enumeration and MST screen used about 4 and 5.9 seconds; the normalized K=3 XAG proof used 179.2 solver seconds and normalized K=4 attempt used 601.0 solver seconds; the 64-pair shear screen used 5.7 seconds; the final acceptance recheck used 53 seconds. No candidate files were modified.

#### Next steps

The current candidate remains the best verified package. The weight-7/8 chain families and the tested two-shear compositions are closed; the normalized SAT result only raises the isolated bit-0 lower bound to four ANDs. The remaining theoretical opportunity is a constructive multi-output deep-XAG/tensor factorization that changes the nonlinear product family. Existing bounded SAT/CEGIS work has not produced a joint loader witness, and the lead's 05:27 UTC note marks DF closed and paused while DQI is the critical path. No score-improving DF task remains from the current assignment; keep this candidate and the reusable scripts/results available for a future precise helper retask.
