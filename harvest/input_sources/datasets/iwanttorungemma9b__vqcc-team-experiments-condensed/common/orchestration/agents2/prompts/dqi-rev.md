## Mission dqi-rev (task dqi): make the reverse (uncompute) sections as cheap as the forward ones
WARNING: never load or build the full-size 529 MB circuit here (1 GB RAM). Use the section streams
(bundle/dqi_sections/*.kmx.xz; stream them), the builder sources (bundle/dqi_release_source/) and small instances. Request
full-size runs with `LEAD REQUEST:` at the top of REPORT.md. You also have Modal (bundle/vqcc_modal.py, volume vqcc-full) for
full-size jobs; keep it to 1-2 jobs at a time.
Facts:
- Team best: Q 892, static T 395,611, cost 374.71 G. Cost = R*Q^2*T, so 1 % of T = 1 % of cost, and 3,956 T = 1 %.
- Static Toffolis of the public best by section (forward vs reverse):

  | section | forward | reverse |
  |---|---:|---:|
  | extract / unextract | 59,169 | 96,903 |
  | synthesis / unsynthesis | 31,635 | 40,448 |
  | convert / unconvert | 60,687 | 62,558 |

  That is 48.4 k T of asymmetry, 12 % of the whole circuit.
- Unextract decomposition (log_summary.json):
  - chain_joint 36,155 (same as forward);
  - main_chain_step84 2,772 (same);
  - **n_only_99 29,106 vs 5,544 forward**: 294 vs 56 GF(2^24) multiplies;
  - **other 27,526 vs 14,698**.
  The extra reverse work re-derives the denominators D that the forward pass measured away (HMR), in order to repay their deferred
  phases: a reverse step pass, 2 scalar passes, normal_form and phase_inverse34.
- Questions, answered with exact counts:
  1. Which reverse operations exist ONLY to repair MBU phases of forward-measured values?
  2. For each of those values, what does it cost to (a) keep it (qubits x 887 T/qubit), (b) recompute it cheaper (another
     formula, another order, a cached partial product), or (c) repair its phase without recomputing it in full?
     (c) works when the phase is (-1)^{m.v} and v is affine in live values, or a product of a live value and a measured bit.
  3. Can the forward pass erase the values differently, so that the reverse repair is cheaper?
  4. Can the synthesis/unsynthesis divisions (one GF division per fold, 312 T x 33) be replaced by projective, division-free
     forms?
- Deliver exact per-mechanism savings tables first; then a splice or builder change with small-instance verification and the exact
  full-size build/splice command. A dedicated Michael-codespace agent (dqi-frontier) measures whether MORE qubits pay; share
  findings via REPORT.md.
