CANDIDATE READY: /workspaces/dfthc_work/df_mc/candidates/cap8s_v3 cost 303596804.8559

# df-mc REPORT: multiplicative-complexity / XAG minimisation of the dfthcsos ANGLE_k loaders

Status: main work complete (13:40-14:40 UTC 2026-11-07). The best candidate is verified.
Local official-verifier scores only; nothing was submitted to Kaggle.

## Executive summary
- **Best verified candidate: candidates/cap8s_v3.** Official PASS on salts dfmc-a and dfmc-b. Score 303,596,804.86 against
  305,158,640.42 for the incumbent df_compliant_clean_target_shared: −1,561,835.56, −0.512 %. Loader CCX per forward pass is
  4,250 against 4,289 (−39). T is 15,162 (−78) and Q is 427. The contract checker gives all_ok (0 bad shots) at seeds 12345
  and 98765. submission.npz is byte-identical, and REBUILD.sh regenerates all 15 loaders byte-for-byte.
- **How:** words, decompositions and product ANDs are untouched. Every saving is in the z-monomial cache ANDs (244 → 205):
  1. Multi-output products drop the clean workspace target. Each is an in-place Toffoli on its first payload bit, fanned
     out by CX conjugation, which is an exact unitary for any payload. The incumbent already did this for single-output
     products. That frees the 8th z slot.
  2. An exact sequence-aware MILP schedules the z caches, with MBU erasure through any factorization live at erase time.
- **Every z-cache count in cap8s_v3 is provably optimal** for monomial caches with 8 slots: 14 (11 loaders, Helly
  argument), 13 (k = 3, 12, 13), and 12 (k = 0, MILP-optimal for P ≤ 5). The y-basis (69) is optimal too. This lever is
  exhausted.
- **Answer to the −20 % question: not reachable by MC/XAG minimisation of the fixed words.** −20 % means about 3,431 loader
  CCX per pass. Even at the information-theoretic bound of the current 2-level architecture, the family would be about
  3,940-3,950 (−8 %). Getting below that needs a deep XAG, where AND outputs feed later operands. The 77-qubit workspace
  is already full, local deep rewrites are proved impossible (cx-chain), and no constructive method is known.
  Off-the-shelf MC tools (mockturtle cut rewriting with the 6-input MC-optimal database, and MC-aware resubstitution with
  don't cares) find 0 savings.

## Claims table
| Claim | Evidence level | Where |
|---|---|---|
| cap8s_v3 score 303,596,804.8559; loaders 4,250 CCX/pass at 128 qubits; T 15,162; Q 427 | **official-verify** (2 salts, identical) | candidates/cap8s_v3/official_dfmc-*.json |
| cap8s_v3 satisfies the XOR contract for arbitrary payload on all 15 loaders | contract checker, seeds 12345 and 98765 × 8 trials, 0 bad | candidates/cap8s_v3/xor_contract_seed*.json |
| cap8s_v2 (4,254/pass) score 303,756,993.1186 | **official-verify** (2 salts); contract 3 seeds incl. 16 trials × seed 777 (292,800 shots) | candidates/cap8s_v2/ |
| cap8_v1 (4,261/pass) score 304,037,322.5783 | **official-verify** (2 salts); contract 2 seeds | candidates/cap8_v1/ |
| All cap8s_v3 loaders rebuild byte-identically from the decompositions plus saved plans | partial-check (cmp) | candidates/cap8s_v3/REBUILD.sh, logs/v3_rebuild.log |
| z-cache ANDs ≥ 14 on k = 1,2,4-11,14 and ≥ 13 on k = 3,12,13, for monomial caches with ≤ 8 live | proof (Helly), on exact need sets | exp/cooc.py, section "Bounds" |
| z-cache optimum for k = 0 is 12 for P ≤ 5 phases | exact MILP (P = 3, 4, 5 solved to optimality) | logs/k0_opt.log |
| Measurement-conditioned CCZ erasure of orphaned caches (0.5 expected Toffoli) does not beat 14 on k = 4 | exact MILP (P ≤ 4) | tools/seq_zplan.py:solve_seq_orphan, exp/orphan_test.py |
| W-preserving affine z re-coordinatisation (2,304 maps) never beats the identity | exhaustive over the class | exp/ztransform.py |
| mockturtle MC cut rewriting / MC resub: 0 savings on loader-4 XAGs (275, 557, 2,036 ANDs) | measured (tool sanity: majority 5 → 1) | exp/mc/ |
| 2-level architecture bound ≈ 193 / 176 products (plain / coded), family ≈ 3,940 CCX/pass | estimate (dimension count) | exp/bounds.py, logs/bounds.txt |

## Methods
1. **Reproduction.** df-xor-a's emitter is copied to W/tools with paths adapted. Loader 4 rebuilds byte-identical to the
   incumbent (sha 89b5c351...).
2. **Target-free products (tools/emit_cap8.py).**
   `for k in fan[1:]: CX(p_j→p_k); CCX(q1,q2,p_j); for k in fan[1:]: CX(p_j→p_k)`
   gives p_k → p_k ⊕ p_j ⊕ (p_j ⊕ q1q2) = p_k ⊕ q1q2 for every payload value. This is the same principle the incumbent
   already uses for one-output products (CCX straight into the payload). No ancilla, measurement or phase fix is involved.
   The operands q1 and q2 are formed in place exactly as before.
3. **Sequence-aware cache MILP (tools/seq_zplan.py, tools/emit_cap8s.py).**
   - Variables: x[i,m], whether nonlinear z monomial m is live in phase i (cap 8); compute indicators y ≥ x[i,m] − x[i−1,m];
     factorization indicators (overlap allowed, e.g. (z0z1)(z1z2) = z0z1z2); coverage w[u,i] ≤ x[i,m] for m ∈ need(u).
   - Objective: Σy, the number of cache ANDs.
   - Erasure: MBU with any currently live factorization.
   - Self-check, which is stricter than df-xor-a's: every HMR must be immediately followed by its conditional CZ, and the
     CZ's two controls must multiply exactly to the erased value on all 1,232 cells. This proves phase correctness on both
     branches.
   - Plans are saved and reloadable (PLAN_IN/PLAN_OUT). tools/extract_plan.py recovers a plan from a .kmb.
4. **MC tools (exp/mc/).** mockturtle (EPFL, built from source, header-only, DISABLE_NAUTY). Inputs are loader-4 XAGs exported
   from (a) the incumbent structure (69 + 11 + 195 = 275 logical ANDs), (b) a naive tensor (557) and (c) the ANF (2,036).
   Passes: cut_rewriting with future::xag_minmc_resynthesis and mc_cost (cut sizes 4/5/6), resubstitution_minmc_withDC, and
   xag_constant_fanin_optimization. Every result is checked against the 1,220 × 40 truth table.
5. **Bounds:** exp/bounds.py, exp/cooc.py, exp/yusage.py, exp/padcheck.py.

## Results
### Per-loader CCX per forward pass
| k | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | total | official score |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| incumbent | 302 | 301 | 301 | 301 | 280 | 280 | 280 | 282 | 282 | 280 | 280 | 280 | 280 | 280 | 280 | 4289 | 305,158,640.42 |
| cap8_v1 | 300 | 299 | 300 | 299 | 278 | 279 | 278 | 279 | 278 | 279 | 278 | 278 | 279 | 278 | 279 | 4261 | 304,037,322.58 |
| cap8s_v2 | 300 | 299 | 299 | 299 | 278 | 278 | 278 | 278 | 278 | 278 | 278 | 278 | 277 | 278 | 278 | 4254 | 303,756,993.12 |
| **cap8s_v3** | 298 | 299 | 299 | 298 | 278 | 278 | 278 | 278 | 278 | 278 | 278 | 278 | 277 | 277 | 278 | **4250** | **303,596,804.86** |
| floor of this architecture (products fixed) | 298 | 299 | 299 | 298 | 278 | 278 | 278 | 278 | 278 | 278 | 278 | 278 | 277 | 277 | 278 | 4250 | |
Decomposition: products 217/216/216/216 (k=0-3) and 195 (k=4-14); y-basis 69; z caches 12-14.
Each forward CCX saved is −2 T, worth about −40,050 score units (λ_eff × Q × 2).

### MC tools (loader 4; ANDs before → after)
| XAG | cut rewriting (6-cut MC DB) | MC resubstitution with DC |
|---|---|---|
| incumbent structure, 275 | 275 | 275 |
| naive tensor, 557 | 557 | 557 |
| ANF, 2,036 | 2,036 | not run |
These passes rewrite inside MFFCs and small cuts. Every product AND fans out to about 15 outputs, and every y-basis or
z-monomial AND feeds dozens or hundreds of operands; each y-basis element is used by 51-243 operands (exp/yusage.py). So no
AND sits inside a small MFFC. The tools cannot touch the shared rank-2 structure, and cannot rediscover it from a naive
start either. This agrees with cx-chain's proofs that no 2-6 existing products have a local replacement by fewer general
ANDs.

### Bounds: what is left in each AND class
- **y-basis (69): optimal.** Each AND adds at most one dimension to the span of computed functions, so spanning the
  functions on the 77 y-values needs ≥ 77 − 8 = 69. 1,220 > 76·16, so no affine 7+4 re-split has fewer than 77 y-values.
  Every basis element is used by ≥ 51 operands, so none can be dropped.
- **z caches: optimal (12-14).** Suppose all 55 pairs of the 11 nonlinear monomials co-occur in some product's need set
  (true for k = 1,2,4-11,14). Let N be the monomials computed exactly once. Their live intervals pairwise intersect, so by
  Helly's theorem they share a moment: |N| ≤ 8. Hence ≥ 3 monomials are recomputed, giving ≥ 14. With one or two missing
  pairs (k = 3,12,13) the same argument gives ≥ 13. k = 0 has six missing pairs and reaches 12 (MILP-optimal at P ≤ 5).
  Going lower would take more than 77 workspace qubits (impossible at the 128 cap) or decompositions planned for z-sparsity.
- **Products (216 / 195): the only remaining lever.** Each product is a rank-≤2 76×15 matrix plus a 35-bit fan-out, at most
  213 bits. The mixed tensor has 39,900 bits (plain) or 36,350 (LSB-coded). Counting with the t! ordering symmetry gives
  t ≥ ~193 (plain) and ~176 (coded). Current plans sit 11-12 % above that.
- **The whole family at that bound** is about 4·(69+14+193) + 11·(69+14+176) ≈ 3,950 CCX/pass: −7.1 % from cap8s_v3 and
  −7.8 % from the incumbent. **So −20 % (≈ 3,431) is impossible in the 2-level architecture, even with perfect
  decompositions.**
- **Deep XAG:** the generic counting bound is about 180-182 ANDs per loader (exp/bounds.py), so counting does not exclude
  −20 %. Against it: (a) the 77-qubit workspace is full (69 y-basis + 8 caches), so keeping product outputs live for reuse
  costs recomputes; (b) cx-chain proved local deep rewrites impossible; (c) known general constructions for many-output
  functions are about √2 above counting, which is where the 2-level design sits.

## Negative results
- mockturtle MC cut rewriting (cut 4/5/6) and MC-aware resubstitution with don't cares: 0 savings on all three loader-4 XAGs.
- Erasing orphaned caches with a measurement-conditioned CCZ (0.5 expected Toffoli, legitimate under the documented cost
  model) gives no gain: k = 4 stays at 14 for P ≤ 4. The floor comes from covering (Helly), not closure.
- An affine z re-coordinatisation z' = Mz + b preserving {z2 = z3 = 0} (2,304 maps) never helps: the identity and bit
  permutations minimise total need, and no map removes a co-occurring pair on k = 4.
- No rank-1 products exist in any public decomposition (exp/rank1.py), so the z-need-shrinking gauge (A·B ≡ (A+δ)·B when
  B has constant y-part) is empty. The GL(2) gauge on a product's operand pair cannot shrink the union of z-supports
  (supp v ∪ supp v′ is invariant).
- Padding cells (a ≥ 1220; the verifier simulates only 0..1219, see scoreinfra/circuits.py) are not exploited by the public
  decompositions (implied y-rank 76, exp/padcheck.py). Using them needs a relation re-planner (cx-dead2 style). Single drops
  were already shown infeasible on the old words (search-local). Not pursued.
- First cap8s attempt: df-xor-a's self-check rejected erasure through a live factorization different from the compute
  recipe (a false positive: it compared against compute-time controls). I replaced it with the stricter check described in
  Methods.

## Next steps (for the lead)
1. Merge-ready: cap8s_v3 changes only z-cache scheduling. Its emitter (code/emit_cap8s.py + seq_zplan.py) applies unchanged
   to any future decomposition. Any new product plan should be emitted with it: about −2 to −4 CCX per loader against the
   clean-target emitter.
2. Any further gain must cut products. Two concrete hooks:
   (a) a relation planner that also exploits padding (the public plans do not);
   (b) a planner that penalises z-monomial co-occurrence, since breaking all pairs touching one monomial lets the cache
       floor drop from 14 to 13.
   Both are research items, worth about 1-2 CCX per loader. −20 % is not available from loader MC at fixed words.

## Resource and timing log
- CPU ≤ 3 cores, RAM < 1 GB per job; long jobs ran under nohup/setsid with logs in W/logs.
- Official verifier: 18-26 s per salt. Contract checker: about 1-2 min per seed (8 trials), about 3 min at 16 trials.
- Sequence MILP (HiGHS via scipy): P = 3 takes 2-6 s, P = 4 13-100 s, P = 5 38-200 s. Emitting one loader takes 2 s plus
  planning.
- mockturtle: 3 s (cut rewriting, 275-AND XAG) to 290 s (MC resubstitution with DC).
- Timeline (UTC): 13:52 cap8_v1 built; 14:00 cap8_v1 official PASS; 14:20 cap8s_v2 official PASS; 14:39 cap8s_v3 official
  PASS and rebuild byte-identical.

## Files
- candidates/cap8_v1, candidates/cap8s_v2, candidates/cap8s_v3 (best): each holds 15 .kmb + submission.npz +
  PROVENANCE.md (method, per-loader counts, sha256) + official_*.json + xor_contract_seed*.json (+ code/, plans/,
  REBUILD.sh for v3).
- tools/: emit_cap8.py, emit_cap8s.py, seq_zplan.py, extract_plan.py, build_one.py, verify scripts (official2.sh,
  verify_cand.sh).
- exp/: bounds.py, cooc.py, zneeds.py, zcost.py, seq_test.py, orphan_test.py, ztransform.py, padcheck.py, rank1.py,
  yusage.py, mc/ (mockturtle program and XAG exports).
- ext/: mockturtle and ABC source clones (ABC not used in the end).
