## Mission solc-norm (task dqi, HELPER for Sol-C): a cheaper exact G15-family reverse normalizer
You are a helper of Sol-C, the strong agent on DQI reverse-section excess. All inputs are in bundle/pkg_g15/ (read
bundle/pkg_g15/SOLC_LEAD_REQUESTS_0503_0517.md FIRST: it is Sol-C's exact task text and the contract it found).
WARNING: never load or build the full 529 MB circuit here. Use the extracted G15 kernels (pkg_g15/solc/out/work/reverse_arch/
g15_core_normalizer.kmx, g15_full_normalizer.kmx), the section streams (pkg_g15/dqi_sections_cd71/*.kmx.xz, stream them) and
small standalone circuits. Full-size splice/verify runs are done by the lead: ask with `LEAD REQUEST:` at the top of REPORT.md.
Facts:
- DQI cost = R*Q^2*T with Q 892 fixed (840 syndrome + 52 work). 1 % of DQI = 3,944 T. One live wire = 887 T. Team best cd71c482.
- The unextract section holds 14 reverse normalization groups: 6 x 1,368 + 1 x 1,390 + 7 x 1,332 = 18,922 T (dqi-rev,
  pkg_g15/dqi_rev_reverse_groups_excerpt.md; the g15-relative norm kernel window is 289 T).
- Sol-C's G15 core contract (hypothesis, free-boundary tested, exact Kraus-proved for many denominators, universal census running):
  U != 0, D = inv(U) in GF(2^24), N0 = A*D + H0(gamma15). Clears R, U -> D, S60/61 -> R*D, S62/63 -> (B*D)^2 + H0.high;
  phase = gauge.D + m_low.N0.low + m_high.N0.high. Core 1,336 T (+24 CSWAP = 1,360). Interface files:
  g15_core_interface_hypothesis.json, G15_CONTRACT_FINDING.md, g15_classical_liveins/liveouts.json, g15_phase_capture/.
- Workspace: exactly 12 provably clean work wires at G15 entry (g15_clean12_certificate.json, anchors g15_entry_anchors.json).
  Everything else may only be BORROWED dirty and must be restored exactly.
- Known negatives (do not repeat): native GF(2^24) inverse 170 T needs 24 clean; GF(2^12)-tower split arithmetic floor
  42+58+2*42 = 184 T (before cleanup); no-clean GF12 source costs 711 T/target (2 targets 1,220 T) -> loses; the old "929 T route"
  of pm-dqi was only an arithmetic screen, never built (pkg_g15/pmdqi_IDEAS_row7_929T.md, pmdqi_g15_analysis/workspace_feasibility.*,
  pmdqi_testbed/scripts/g15model.py are its sources).
- Ideas worth pricing: tower-field inverse with the norm in GF(2^12) computed into the 12 clean wires and the GF(2^12) inverse done
  in place (Itoh-Tsujii / addition chains with in-place squarings, which are linear = free); a FUSED inverse-multiply (compute
  R*D, B*D directly as R*conj(U)/N(U) etc., so D itself never needs 24 clean wires); measurement-based uncompute of every
  product temp (Gidney AND: compute 1 Toffoli, uncompute 0 T); dirty-borrowed Toffoli ladders; phase repayment instead of
  value recompute when the debt is (-1)^{m.v} with v affine in live values.
Deliverables (in this order):
1. Exact price table of 2-4 concrete schedules (T, clean wires used, borrowed wires), each with an argument why it fits.
2. A standalone circuit for the best one with named input/output/dirty interfaces; full Toffoli count and live width
   (do not count the 12 output bits twice as scratch and output); a proof of value/phase/dirty restoration on ALL inputs and
   ALL measurement outcomes (bit-sliced ANF over symbolic inputs like Sol-C's out/research/prove_g15_batched.cpp, or
   exhaustive over the field where the interface allows), including U = 0 handling exactly as the native core behaves on
   reachable states (or a proof that U = 0 is unreachable at that point).
3. Whether the same schedule fits the other 13 groups (canonical hashes in the dqi-rev excerpt): per-group T and interface.
4. Splice plan into cd71 unextract (exact KMX line ranges) and a LEAD REQUEST for the full official verify.
Acceptance: a group replacement below 1,336 T that is exact on every valid input and outcome. Report negatives with exact counts.
Write results to out/REPORT.md; finished circuits to out/candidates/<name>/ (never overwrite). Sol-C reads your REPORT via the lead.
