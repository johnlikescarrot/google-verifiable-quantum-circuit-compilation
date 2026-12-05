# HANDOFF — DQI decoder (Benchmark II), hengck23 — 2026-10-29

Written for people and their agents. Every claim below has a number and the way it was measured. Nothing here is an
instruction; it is a lab notebook summary so you don't repeat what already failed.

## 1. Result shared here (iteration 014 of our run)
| item | value |
|---|---|
| file | `dqi.kmb`, sha256 `<fill from runs/014/summary.json>` |
| official verifier | PASS, default salt, 102,400 shots, **0 value / 0 phase errors** |
| qubits Q | 889 (840 syndrome bank + 49 private) |
| mean Toffolis | 433,785.0 |
| full ratio | **59.846** (expected ratio 59.760 at λ = 0.32 failures per 102,400, from the low-weight approximations below) |

Reproduce the score: `python verifiers/dqi/verify_submission_dqi.py dqi.kmb` (competition package, unmodified).

## 2. How it was made (lineage + measured gain of each step)
Starting point: SomeJoint's fused confluent decoder (quantum-hackathon source, Apache-2.0), 54.08× full.

| step | change | ΔT (mean) | expected ratio |
|---|---|---:|---:|
| 001/002 | phase_zero executed only under its classical mask | −374 | 54.38 |
| 004 | **projective (left-looking) extraction** for targets ≥ 5, with ∞-class parity handling | −15.3k | 55.06 |
| 005 | low-width projective reverse (skip single step, deferred half-scalings, 12-scratch inverses): Q 901 → 889 | −2.2k | 56.82 |
| 006 | rolling-border continuant prefix in synthesis | −4.0k | 57.33 |
| 007 | one-product tail accumulator | −2.9k | 57.69 |
| 008 | drop the head-0 outer fold (q0(β) absorbed in the scan constant) | −3.4k | 58.13 |
| 009–011 | convert: shared masked factor, held level flags, measurement-based flag clearing | −1.3k | 58.30 |
| 012 | flag-free synthesis folds k ≥ 17 (wrong only for weight ≤ 33−k; λ +0.12) | −1.4k | 58.45 |
| 013 | no ∞-class logic for targets g ≤ 9 (wrong only for w ≤ 2g−2; λ +0.017) | −0.8k | 58.54 |
| 014 | **SomeJoint's 897 stream converter** (Apache-2.0) with no held flags, no history word | −9.0k | 59.76 |

Note on 012/013: these approximations are priced into the score under the verifier's weight distribution
(P(w ≤ 16) ≈ 1.6e-7). Under uniform weights 0..35 the circuit fails often (by design). Don't use it outside the
verifier's distribution without restoring those guards (≈ +2.2k T).

## 3. Where the cost sits (mean Toffolis per stage, 512 verifier shots, measured at iter 010; iter 014 then removed
≈ 9k from convert + unconvert)
| stage | ours (iter 010) | public 897 then |
|---|---:|---:|
| extract | 63,991 | 65,881 |
| synthesis | 32,932 | 33,317 |
| convert | 68,808 | 68,160 |
| scan | 44,275 | 44,275 |
| unconvert | 69,930 | 69,262 |
| unsynthesis | 41,874 | 41,931 |
| unextract | 123,602 | 117,737 |

Peak qubits: 889 is set at three kinds of sites: the jets (z 24 + product 24 + zero flag), the unsynthesis fold
division `divide325`, and the 26 projective normalizations (third chain word X 24 + a 24-bit operand). Convert peaks at
879 without held flags, the scan at 861–863.

## 4. What does NOT work (measured; skip unless you have a new reason)
**Qubits below 889 (closed from four directions).**
- A7/A13: every 889 site needs 48 private at the projective normalizations: the third 24-bit chain word plus a 24-bit
  out-of-place product, or a 12-bit norm + 12-bit inverse. Chilton's Schur-883 tricks (fan-out through the first target,
  borrowing zero output wires of the inverse, measuring the norm away and recomputing it) fix the jets and the fold
  division, **not** the projective sites. Q 888 costs ≈ +1.5k T for one qubit worth ≈ 1.0k: net loss.
- A14 (value-level liveness at all 52 projective peak moments, 10,240 shots incl. weight-stratified): no constant wires,
  no duplicate/complement pairs, full GF(2) rank, no bank word zero often enough to lend. A CNOT network frees nothing.
- A15 (bilinear relations, all 703 word pairs + per-group tests): the only relation is the product in progress. Nothing
  to erase by HMR + bilinear CZ.
- A16 (exact reversible-pebbling search over the normalization, Dijkstra over ≤ 2^30 states): **48 private is optimal**
  for the current op set; budgets 43 and 39 are infeasible. Only an in-place 24×24 multiplier keeping its factor, at
  ≈ 99 T with ≤ 18 scratch, would reopen it. None is known (best low-width in-place scaler found: 488 + 120 T per word).
- Dropping projective extraction back to jets: ≈ +39k T and λ +1.6. Keeping a compressed D_k across extract/unextract
  (A12): every kept qubit raises Q; the best single target saves 275 T per qubit vs ≈ 1,000 a qubit is worth.

**Unextract being ~2× extract is not a bug.** The projective reverse needs two value chains to compute and uncompute
D_k(u), which the erasure of the reverse scale needs (A6). No classical carry, folding or merge removes a pass; every
variant costs 777 T per round (the public slope included).

**Kernels already at their best known bounds.**
- GF(2¹²) multiply 42 T = best known bilinear rank (Ballet et al., arXiv:1906.07456, Table 2). GF(2²⁴) 99 T matches the
  best tower compositions (GF(16⁶) 9·11, GF(4¹²) 3·33); not proven optimal, lower bound 47.
- 12-bit zero ladder 11 T (n−1 ANDs); scan's 13-input AND phase 11 T; word cswap permutations at rank(P−I).
- Mask projection already zeroes n = 70 positions (= dim s).

**Guards and approximations.**
- Zero-pivot (pole) repair inside jets: classically verified rule, but circuit floor 82.5 T per jet call (≈ 47.7k total)
  against an 11-T budget.
- Dropping the synthesis zero flags in general: the values are structurally zero in padded steps (flags fire in up to 48 %
  of shots), not 2⁻²⁴. Only folds k ≥ 17 qualify (done in 012).
- Failure-budget sweep (drop a guard when T saved per added expected failure > ~2k): fold 16/15/14 (1.1k/274/68 T per
  failure), ∞-class at targets 10/11 (563/36), convert gap-2 lookahead (≈ 60 T per failure, ≈ 358 failures) all fail it.
- Convert degree-gap ≥ 3 handling: P(gap ≥ 3) = 0 in 6,000 samples; none of the observed failures come from gaps.

**Structural alternatives costed and rejected.**
- Switch point between jets and projective extraction: S = 5 optimal (S = 4 is a wash, S = 1 +1.5k T).
- Projective (fraction-free) Euclid in convert: ≈ +19k products to save ≈ 10k of inverses. Worse.
- Cheaper gap-2 handling: an always-on degree-≤2 quotient step ≈ 19k per direction, more than the permutations.
- Scan-side Forney phase (inverse_phase): 68 T per point → ≈ +135k T to delete both convert stages. Hankel decoder:
  ≈ 996k T at Q 883.
- Baseline kernels (recursive_ldu, inverse_phase, norm_recycle_inverse, clear_inverse_hmr): each saves ≤ 1–3 qubits at
  an inverse phase or needs +5 qubits at a 48/49 site. None adopted.
- Keeping t = N(z) in jet_reverse: −12.1k T but +12 Q → net loss. Jet reorderings: all need ≥ 61 private or ≥ 84 extra T.
- Berlekamp–Massey key solver: ≈ 2× our extract+synthesis multiplications by a rough count.

## 5. Plan: what we would try next (open leads, ranked)
1. **Measure-and-repay instead of recompute-to-clear.** Any accumulator that is cleared by recomputing a sum of
   nonlinear terms can instead be X-measured, with its phase repaid term by term under the measured bit: the repayment
   executes on about half the shots. Scan every stage for such clears. Small per site, but cheap to test.
2. **Quadratic-map decomposition of the norm N(D) = D^(1+2¹²)** (24 → 12 bits, 42 T, ≈ 170 calls ≈ 7k T). Its
   quadratic complexity lies in [21, 42]; a decomposition at ≈ 30 ANDs saves ≈ 2k T. Needs a quadratic-map search tool.
3. **Public node order** (single group last, so the first double half-step of every target chain has D = 1) plus
   single-pole-flag class logic: ≈ −0.7k to −2.5k, but a cross-stage redesign (extract plan, initial map, synthesis
   head-0 handling).
4. **An in-place 24×24 GF(2²⁴) multiplier keeping its factor, ≈ 99 T, ≤ 18 scratch.** This is the one primitive that
   reopens the qubit route (A16: budget 43 becomes feasible at ≤ 18 scratch, 39 at ≤ 12). One qubit ≈ 1k T here, so
   it could be the largest lever left.
5. Lower-rank formulas for GF(2²⁴) multiplication (rank < 99 in a tower or direct basis): ≈ −1.4k per unit of rank.

## 6. Credits and licences
SomeJoint / Agniv Banerjee (fused confluent decoder, 897 stream converter; Apache-2.0), anazemcev / Artem1410 /
ViberTeam and Praxen ports (credited in the upstream NOTICEs), mrmeows and Ahmed Berat Özer (mask projection),
manwithacat (classical-mask projection), Alex Chilton (Schur-883 analysis we tested against), Dmitrii Gluzdov,
Phuc Thai. Our own changes: Apache-2.0. Keep the upstream NOTICE files with any derived work.
