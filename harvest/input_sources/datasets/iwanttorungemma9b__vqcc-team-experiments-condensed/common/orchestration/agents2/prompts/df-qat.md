## Mission df-qat (task dfthcsos): quantization-aware GPU refits to SHRINK the fixed cost model (brot, C, B), 4 GB sandbox
Facts (score = lambda_eff x T_total x Q_total):
- Team best compliant: 303,596,805 (bundle/df_mc_tools; public words R8 B143 C44 brot8 J5).
- T_total 15,162 = angles 8,500 + inner prep 4,095 + Givens 2,250 + outer prep 317. Q 427 = persistent 124 + inner temp 303.
- The heuristic part follows from the shape, by formulas in bundle/verifiers/dfthcsos/scoreinfra/costs_prepare.py:
  - Givens = 2*(N-1)*(2*brot-1), i.e. 2,250 at brot 8 and 1,950 at brot 7;
  - inner prep is proportional to R*C*ceil((B+1)/16);
  - persistent includes J*brot.
- **brot 7 would give** Givens -300, about 12 % fewer loader word bits (35 instead of 40 per loader), and persistent -5 qubits:
  roughly -6 to -9 % on the score. Earlier evidence: naive rounding of the public 8-bit words to 7 bits gives error_2 = 0.29 Ha
  (gate 0.020), but that was NOT a quantization-aware refit.
- **C 44 -> 40-43**: inner prep falls (R*C 352 -> 320 at C=40 saves about 370 T, -2.4 %). The public words at C43 give
  error_2 0.0213 (just over the gate), again without a joint refit of U and W.
Mission: GPU quantization-aware training of the full factorization (U / basis vectors via Givens angles, W, H2_I).
- Use straight-through or annealed rounding to b-bit angles, with the exact verifier metrics as constraints:
  error_1, error_2 <= 20 mHa, Lambda > 49, E_gap rule (scoreinfra/dfthc_math.py); evaluate exactly with the verifier's
  evaluate_dfthc_angle_words.
- Targets in priority order: (a) brot 7 at C44; (b) C 40-43 at brot 8; (c) both.
- Report the minimal achievable error_2 per (brot, C) with lambda_eff, and the predicted score with the REAL compliant loader cost:
  emit with bundle/df_mc_tools (emit_cap8s.py; new words need new product decompositions via a planner, see bundle/df_compiler
  and bundle/ours/prev_codex_bundle.tgz).
- Verify: xor_contract (2 seeds x 8 trials) + official verifier 3 salts.
- GPU: Modal via bundle/vqcc_modal.py, sizes g (L4/A10G/T4) or ga (A100). The lead installs credentials. Max 2 jobs. Log GPU-hours.
Coordinate: df-sparse2 does word-sparsity co-design and df-arch does loader architectures; read their REPORTs via LEAD_NOTES.
Bar: < 303,596,805 with xor_contract PASS.

## Context (2026-11-07 13:00 UTC) — dfthcsos under the XOR-oracle contract (read carefully)
- Score = lambda_eff x T_total x Q_total (lower is better). Team goal GM > 25.8 (needs large gains). dfthcsos is now the most
  uncertain task because of an integrity finding: the task paper (Eq. 72, "Each angle oracle is self-inverse") and the verifier README
  define ANGLE_k as the XOR oracle |a>|z> -> |a>|z XOR delta[k,a]> for ARBITRARY payload z, but the official verifier only feeds
  z = batch[k-1] / batch[k]. ALL low-cost public families violate the contract (Heliosli/Syed-v9 public best 299.67M: loaders 1-14;
  our own v2c 305.65M: all 15; public_hw16: 6 loaders; old Quantum1 set 311.47M: loaders 7, 13). Known mechanism: Lera's
  tensorqrom.build_circuit(scratch=True) borrows each word's top bit as cache ("holds only for incoming words in the signed gauge ...
  not a general XOR oracle"); coded/Syed loaders may use further payload tricks. **This team only accepts loader families that pass
  bundle/xor_contract/xor_contract.py (README there; >= 8 trials, 2 seeds) AND the official verifier at 3 salts.**
- Free resources: angle workspace inside the 128-qubit ANGLE cap is free in Q_total (Q_total = persistent + J*brot +
  max(outer_temp, inner_temp=303, angles_temp)), so compliance needs no scored qubits, only careful use of the 77 non-public qubits.
- The lead's local agent is measuring the honest compliant baseline (Heliosli words with scratch disabled); you will get the number in
  LEAD_NOTES. Do not wait for it.
- Your previous outputs are in /home/user/work/prev_<your old name>/out/ (tools, decompositions, emitters) — reuse them.
- Delivery: candidates in out/candidates/<name>/ (15 angle kmb + submission.npz, official verifier JSONs x3 salts, xor_contract JSON,
  PROVENANCE.md with sha256), `CANDIDATE READY: <path> cost <x> (xor_contract PASS)` at the top of REPORT.md.
