NO CANDIDATE YET: every screened family is held above the baseline by a wire-liveness bound as well as cost ledgers (quad-256's 28-bit accumulator forces Q≈70 ⇒ ≥≈100k even with all optimistic extras at C≈1452); the only remaining idea is undemonstrated research — incumbent-grade shared-basis lookup resynthesis on a NEW table plus a Q62-preserving split accumulator — priced no better than ≈93-97k if it fully succeeds.

# invsqrt screening report — function decompositions (prompt sections 5 items 4 & 5)

All numbers below are labeled: OFFICIAL = authoritative verifier output; EXACT =
own full-domain exact-uint64 evaluation (3,133,452 x) mirroring verifier semantics;
EST = paper/ledger estimate from out/tools/ledger.py anchors.

## Verified facts (official verifier)

| What | Evidence | Result |
|---|---|---|
| Baseline reproduction | OFFICIAL, `out/logs/verify_baseline_repro.json` | PASS, score **95,368.695**, Q62, C 1538.204 (toffoli 1243.114, 41 rotations, eps 2.434e-13, worst err/tol 0.99932 at x=161), sha `1c5b1ee2...` |

(Run-to-run score jitter vs the quoted 95,368.925 is shot sampling of conditional
gates; circuit SHA matches the bundle SHA.)

## Priced architectures (stop condition 9.3 table)

| # | architecture | numeric evidence | cost evidence | C est. | score | verdict |
|---|---|---|---|---|---|---|
| 0 | baseline incumbent (row-streaming quadratic, 256 table entries) | OFFICIAL worst err/tol 0.99932 | OFFICIAL | 1538.2 | 95,368.7 | incumbent |
| 1 | psi-grid quad-256, from scratch (F1=38, I0=2, exact integer rows, retune+trims) | EXACT max err/tol **0.3777** (margin 4.33e8 units, ~7x baseline's 5.9e7) | EST ledger + **wire-wall bound Q≥70 (see below)** | 1452-1572 | ≈100k-101.6k@Q70 | worse (wire wall) |
| 2 | quad-128 (Baddr=6) at F1≥40 | EXACT 0.9721@F40 | EST ledger | ≈1747 | ≈108,000+ | worse |
| 3 | quad-64 / linear leaves | EXACT 7.63-7.78 (quad-64); linear B7 380 / B8 94 / B9 22.5 | — | — | — | numerically dead |
| 4 | cubic 32/64/128-leaf | float-fit 0.886/0.059/0.0038 | EST bounding ledger | ≥2259 | ≥140k | dead |
| 5 | Coulomb-style 2048-leaf line table | survey EXACT: only 2048 leaves pass | survey measured | decoder alone > 2046 | dead | dead |
| 6 | Booth / QLUT / adaptive dyadic leaves | survey negatives; adaptive bins now EXACT-screened (below) → net ≈0 | — | — | — | dead |

## New session-2 measurements (order of importance)

### 1. Wire wall — the quad-256 family cannot use its rotation lever at Q62

- The rotation-count lever (28-30 union positions vs the incumbent's 41, worth ≈−93 C
  at the 4.33e8 margin) requires **28 live Y-accumulator bits**: measured Y spans
  [2^27, 2^28) at the F1=38 config, so bits 27..0 all carry phase (EXACT).
- The incumbent fits its full 2^-3..2^-38 phase precision into a **20-bit accumulator**
  (V at F_y=27 with exponent-rescale MUXes) plus 41 muxed rotation positions and peaks
  at Q62, already max-tight (`stage_liveness_ancestor.json`: peaks 53-62 everywhere,
  prompt: Q55 repack costs +25 CCX/qubit).
- A 28-position rotation set cannot fit a 20-bit window (positions 20..28 overflow) ⇒
  from-scratch psi-grid needs ≈70-77 live wires: 28 (acc) + 20 (R) + ~3 (d, HMR'd) + 4
  (borrows) + 8 (addr) + 6 (flags) + 8-10 (phase frame/MBU/repair) ⇒ **Q ≥ 70**, score
  ≥ 70·1452 ≈ 101.6k even with every optimistic cost line. Robustness: even assuming
  maximal wire-sharing heroics (Q ≈ 66, i.e. 6 wires below the standard packing), the
  optimistic C ≈ 1452 still scores ≥ 66·1452 = 95.8k > baseline 95.4k — the Q penalty
  alone defeats the family for ANY achievable C in its band. Dropping the rotations to
  the incumbent's 41-position split collapses the design back onto the incumbent's
  costs and its saturating margin (0.99932, single-rotation deletion misses by
  3.34e-12 turns — outside-agent result).
- Therefore the margin→rotation lever is structurally unharvestable at Q62 in this
  family. (Session 1's ledger C≈1470-1573 assumed Q62; this replaces that assumption.)

### 2. Lookup resynthesis risk is real but calibrated (no free win either way)

- Direct-ANF AND content: my retuned table 2294 gate-occurrences vs incumbent 2764
  (per-word-union metric). Table-global distinct-monomial sharing: ≈769 CCX proven
  construction bound for either table.
- Run/interval counts (2912 vs 2345), per-bit GF(2)-affine residuals (≈116/256 both),
  and word-matrix ranks (60 vs 53, one affine word each, ≥52 nonlinear basis functions
  needed by both) show **no structural simplification my tables have that the
  incumbent's lack**. The incumbent's 169-CCX decode came from a 313-entry custom
  search program; nothing measured suggests that quality transfers to a new table
  without new research. Honest band: [169 undemonstrated, ~400 central, 769 proven].

### 3. Per-class row skipping (item 5) — worth +25 net, input-weighted

Dead-row structure remeasured exactly: d ≡ 0 mod 2^min(21−e,14) ⇒ classes e≤7 have
ALL 14 rows structurally zero (screen5 only claimed the bottom 4). But the mean must be
input-weighted (every x tested once): mean dead width = **12.04 bits of 198** (class-
weighted would be a misleading 121). Gross ≈ 54 CCX-equiv × 4.47/bit less flag
ladder/conditioning ≈ **net +25 C** — and only reachable after the wire wall is solved.

### 4. Rotation-tail pruning (screen_prune.py, EXACT)

Dropping the bottom 2-3 Y-bit rotations: ratio 0.604/0.843, margin 2.75e8/1.64e8,
28/27 rotations ⇒ rotation block 190.5 C vs 202.1 ⇒ **−11.6 C**. (ell=4 fails 1.35.)

### 5. Adaptive bins (screen_adyad.py, EXACT)

Minimum passing uniform bin count ≈ 72/parity (ratio 0.769; 64/parity fails 1.038) —
non-power-of-two, so the table floor is ~144-176 leaves, not 256. But adaptive
curvature-equalized walls (β=1.25) are WORSE than uniform at equal count, and wider
bins force k=15-16 row grids (+14-28 row width ≈ +63-125 CCX-equiv), cancelling the
lookup savings. **Net ≈ 0 to worse.**

### 6. Linear leaves — dead (EXACT): ratio 380 (256 leaves), 94 (512), 22.5 (1024).
Curvature cannot be removed at any relevant bin count; quadratic is the correct degree.

## What would have to change for goal 87,429 (or even a verified gain)

All levers measured this session are insufficient:
1. Rotation-lever (+93): blocked by the wire wall (needs ≥ +8 live wires ⇒ Q≈70 ⇒ score
   ≥100k). Only a **split-accumulator phase design that holds Q62 while extending live
   phase precision beyond 20 bits** would unlock it — the incumbent's own structure is
   already the measured optimum of that pattern at its table's margin (0.99932).
2. Parsec-lean lookup: needs incumbent-grade shared-basis synthesis (169-313-node
   search) demonstrated on a NEW table; measured proxies (runs, affine residual, rank)
   show no structural advantage to compensate the 1.24-1.35× wider tables.
3. Width cuts / retunes (−63): retune-locked at natural margin; ~1 bit/row only with a
   retune unlocked after cutting (priced, not built; still ≤ −70 total).
4. Skip (+25) and prune (+11.6): real, tiny, and wire-wall-gated.
Combined best conceivable (ALL optimistic: lookup 140, skip, prune, cuts, norm/cleanup
improved): C ≈ 1440 at **Q ≥ 70** ⇒ ≈ 100.8k — worse than the baseline. At Q62 the C
floor of this family is ≈1538 (the incumbent itself). No priced family reaches even
"strong" (90,000).

## Stop condition 9.3 status (session 2)

≥7 distinct architecture families are now rigorously priced (baseline anchor OFFICIAL;
quad-256 EXACT numeric + calibrated ledger + LIVENESS bound; quad-128/64, linear, cubic,
Coulomb, Booth/QLUT/adaptive-dyadic EXACT/EST negatives; adaptive bins EXACT). Under the
measured constraints (wire wall, lookup band, input-weighted skip, rotation prune)
**none can beat the baseline at any width without two undemonstrated research
breakthroughs** (new-table 169-grade decode synthesis; Q62-preserving phase-precision
split). Those two items are named above with their measured blocking evidence; the
exact resume commands are in `out/STATE.md`.

Destroying detail per row is in `out/EXPERIMENT_LOG.md` (sessions 1-2), machines in
`out/tools/`, raw results in `out/analysis/*.json(|l)`.
