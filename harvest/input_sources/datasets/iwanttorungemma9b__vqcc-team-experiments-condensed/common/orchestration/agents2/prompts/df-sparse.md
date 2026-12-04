## Mission df-sparse (task dfthcsos): co-design the factorization so its angle words are CHEAP to load compliantly (GPU refits)
Why this line: compliant loaders are 8,522 of T_total 15,184 (56 %). A 20 % loader cut reaches the team goal (GM 25.8) almost
alone. But the lead's local logic-synthesis agent PROVED that minimizing AND gates for the FIXED public words is capped at about
-9 %: all infra is at its floor, and the products are within 10-12 % of their architecture bound. The remaining lever is
THE WORDS THEMSELVES. Change the factorization so that the angle-word tables have far fewer GF(2) monomials, keeping
error_1, error_2 <= 20 mHa and the Lambda/E_gap rules, and with lambda_eff not much worse.
Levers, your judgement wins:
1. **Angle sparsity.** A THC basis vector whose Givens decomposition has many exactly-zero angles yields zero words. Zero words
   contribute no monomials. Promote sparsity with an L1/group penalty on the Givens angles during the refit, and choose the
   Givens tree (tree_edges is an input of the verifier) so that it is compatible with the sparsity pattern.
2. **Low-entropy words.** Fewer distinct values per angle position, words shared across addresses, or angles snapped to cheap
   8-bit patterns while the refit compensates.
3. **Smaller tables.** Fewer basis vectors B, or fewer groups R, at the same error, found by heavy multi-start GPU optimization.
   Stay inside the cost-model sweet spot: B in 129..256 keeps the inner temp at 303.
4. Joint refit of W/H2_I after every word change. Note E_gap is fixed by the symmetry shift; lambda_eff ~ sqrt(Lambda).
Price every word table with the REAL compliant pipeline, not proxies:
- run a product/ANF planner on the new words (bundle/ours/prev_codex_bundle.tgz has the earlier planners and the exact loader
  checker);
- emit with the df-xor-a compliant emitter (bundle/df_compiler/: README, tools, emit_clean_target_shared/emit_compliant);
- run xor_contract.py (2 seeds x 8 trials) and the official verifier at 3 salts.
Start with a cheap screen that is correlated with the real cost: exact GF(2) ANF monomial counts per loader via the Moebius
transform over the 11 address bits, with don't-cares at padding. Calibrate it against the public words (4,261/pass now).
GPU: bundle/vqcc_modal.py with size g (L4/A10G/T4) or ga (A100), JAX + optax + torch available. Max 2 concurrent jobs. Log the
GPU-hours. The previous df-coded agent's legacy-emitter co-design negatives are in bundle/ours; read them, then go beyond them.
Bar: < 304,037,322.58 with xor_contract PASS.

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
