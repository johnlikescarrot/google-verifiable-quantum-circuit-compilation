# inv-cl — invsqrt structural redesign (task invsqrt)

_Last updated: 2026-11-06 (initial). Agent: inv-cl. Status: ACTIVE investigation._

## Executive summary
Goal: beat the public-best invsqrt circuit (Q=62, C=1576.5627 Toffoli-eq, 41 rotations,
cost **97,746.90**) with a structurally different construction that uses fewer qubits and/or
fewer Toffolis. Target to help the portfolio cross 25.0: invsqrt cost **≤ 97,050**.

Key leverage (exchange rates): 1 qubit ≈ 1576 cost (1.6%) ≈ 25.4 Toffoli-eq; 1 rotation ≈ 7.2
Toffoli-eq (but fewer rotations also enlarges per-rotation eps, super-linear benefit).
- **Q 62→61 at equal C already beats target** (61×1576.56 = 96,170 < 97,050).
- Alternatively ~11 fewer Toffoli-eq (×62) also suffices.

## Claims table (evidence levels: estimate / partial-check / official-verify)
| # | claim | cost | evidence | status |
|---|-------|------|----------|--------|
| — | baseline reproduced | 97,746.90 | official JSON (provided) | confirmed |

_No improvement candidate yet._

## Problem recap
Apply `|x>|0> -> exp(2πi·β/√x)|x>|0>` for all x in [1, 3,133,452], β=1, width=22 (little-endian,
restored), all scratch back to |0>. Tolerance **relative**: tol(x)=2^-24/√x turns. Cost = Q×(mean
Toffolis + T/4). Rotation T-cost = 0.56·log2(1/eps)+5.3, eps shared = π·min_margin/2^64/n_rot.

Baseline = yoyobar v33 (NR: normalize→cubic initial guess→1 Newton step→denormalize→per-bit phase),
derived from reference `nr_reference_circuit.py`. 62 qubits = 22 (x) + 40 (scratch, ≈ phase reg F=40).

## What the baseline actually is (decoded from public lineage)
The public-best invsqrt (Syed Asad Ali, continuing mrmeows/team-selenium → busyaprime 63Q →
yoyobar/GPT-6-Astra 62Q) is **NOT** the paper's Newton–Raphson. It is a **semi-log table +
degree-2 Horner quadratic + two-pass phase (41 rotations)**:
- Normalize x to mantissa M∈[1,2); flags give the shift; `e` = parity, `s` = half the shift.
  `1/√x = 2^(s-10)·y`, `y = 2^((e-1)/2)/√M ∈ (0.5,1]`.
- An **8-bit semi-log lookup** addressed by `e` + high mantissa bits loads a centered quadratic
  (K0,K1,C2); low bits form δ with **all ±1 digits**, so each Horner row is a plain add/sub, not a
  controlled multiply. Evaluate `R=K1−C2·δ`, `y=K0−R·δ`. Two multiplications total, no Newton.
- Coefficient decode = algebraic three-product decodes, **169 AND gates**. Carries uncomputed by
  X-basis measurement + conditional CZ (Gidney). Then phase y1 bit-serially, two passes, 41 rotations.
- Heavily micro-optimized: exact ≤12-wire window resynthesis (7 windows 3→2 Toffolis), measurement
  cleanup, proven rewrites on rare inputs. Precision-tight (worst err 0.99932·tol) and fully
  qubit-packed (all 62 qubits live throughout — confirmed by liveness analysis → no free repack).
- **Builder source is private** (only the .kmb binary + prose are public). So parameter-tweaking
  the existing builder is not an option; a structural change means building from scratch.

Cost decomposition: C=1576.56 = 1281.47 Toffolis + 295.09 (rotations). Rotations are 19% of cost.
Reference NR builder (available): 260Q, 7735 Toffolis, 37 rotations, worst err 2^-25.07.

## Methods
- Env: uv + py3.13 venv at ~/venv, kickmix 1.0.0, numpy 2.5.4, scipy. Verified kickmix loads the
  baseline (62 q, 1475 static Toffolis, reaction depth 795).
- Build with kickmix CircuitBuilder; test exhaustively over all x with reduced shots
  (`--shots-per-x 1/2`, several `--salt`); lead runs full 200M-shot verify.

## Directions under investigation
1. **Qubit reduction** (highest leverage): shrink phase/output register F below 40 via FP-style
   normalization; register reuse; measurement-based uncomputation; fewer NR intermediate bits.
2. **Fewer rotations**: reduce genuine-rotation phase bits; exploit relative tol so low phase bits
   fall under tolerance for large s.
3. **Cheaper arithmetic**: lower-precision first stage + correction; table/QROM hybrid using
   x=|nu−nu'|² structure.

## Negative results
1. **Data-conditioned rotations: impossible.** The verifier prices the *mean per-shot executed*
   rotation count (`num_z_pow(level≥4)`). Idea: condition low-weight phase rotations on the shift
   `s` so each shot executes only its ~24 significant phase bits (→ mean ~25 vs baseline 41, a ~7%
   cost win). **Blocked:** kickmix `push_condition` needs a classical `km.b`; "a classical bit
   cannot be coherently conditioned on a qubit." The only measurement is `hmr` = X-basis (random
   outcome on computational states), usable for measurement-based uncomputation corrections, NOT
   for deterministic data branching. Confirmed empirically: z_pow on |0> still counts; baseline
   static rotations (41) == mean (41), i.e. rotations are data-independent and can't be gated on x.
2. **Approximation structure is pinned.** Semi-log quadratic needs an 8-bit table (e + 7 high
   mantissa bits, k=7): k=7 → worst approx err 2^-27 (≈3 bits margin); k=6 → 2^-24.03 (no margin,
   fails). Baseline already uses exactly k=7. Larger-table+linear or smaller-table+cubic are worse
   on the lookup-vs-multiply tradeoff. No structural approximation win available.
3. **Flat single-pass phasing uses fewer rotations (ref NR = 37) than baseline's two-pass (41),**
   but requires materializing the full ~37-bit y1 register during bit-serial phasing, which costs
   >62 qubits. Baseline's two-pass trades +4 rotations for qubit savings — a cost-optimal choice.
4. **Community convergence:** every top public portfolio (Alex, Heliosli, yoyobar) ships the
   *identical* invsqrt file `c17971af…` (62Q/1576.56). No one has publicly beaten it; the
   mrmeows→busyaprime→yoyobar/GPT-6-Astra→Syed lineage converged here. Builder source is private.
   Strong evidence invsqrt is a hard, converged target; the 27–29 leaders likely gain in dqi/chem.

## Resource log
- Set up env, read verifier + reference circuit + baseline. ~0.3 h.

## Next steps
- Dissect baseline .kmb register/qubit usage and z_pow (rotation) placement.
- Download yoyobar notebook + arXiv:2308.12352 to learn the exact builder.
- Prototype a reduced-F / fewer-rotation builder; exhaustively check error over all x.
