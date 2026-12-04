## Mission df-arch (task dfthcsos): a NEW compliant loader ARCHITECTURE (the only remaining route to -20 % loader Toffolis)
Facts:
- The 15 ANGLE_k loaders cost 4,254-4,261 Toffolis per forward pass, about 8,500 of T_total 15,184 (56 %).
- A 20 % loader cut reaches the team goal (GM 25.8) almost alone.
- The lead's logic-synthesis agent proved the current architecture is nearly exhausted for the public words:
  - infra (69 y-basis ANDs, 13-14 z-cache ANDs) is at its floor under the 77-qubit workspace;
  - the products (rank-2 ANDs of affine forms of the 11 address bits, fanned out to the 40 payload bits) are within 10-12 % of
    their architecture bound;
  - mockturtle MC cut-rewriting finds 0 savings.
  So -20 % needs a DIFFERENT construction.
Candidates to price exactly, per loader, before building:
1. **Hybrid unary iteration + ANF.**
   - Unary-iterate over the top h address bits: a 2^h-leaf tree costs about 2^h Toffolis, and each leaf flag is an AND.
   - Inside each leaf, load the residual words as a low-degree ANF of the remaining 11-h bits, controlled by the leaf flag; a
     controlled monomial costs one AND with the flag.
   - Exploit the fact that leaves can share sub-products (the words are smooth in the address).
   - Sweep h = 1..6.
2. **Deep XAG.** Products of affine forms of earlier AND outputs (multiplicative depth >= 2), searched with SAT/ILP on
   sub-blocks of outputs. The counting bound for deep circuits is about 181 ANDs per loader, against about 284 now.
3. **Select-swap / QROAM variants inside the 77 free qubits.** Price them with clean, compliant erasure.
4. **Address re-encoding.** The selection register can be transformed reversibly (an affine or nonlinear permutation of the 11
   address bits, applied and undone with Cliffords or cheap gates) so that the words become lower-degree functions of the NEW
   coordinates. Note: row PERMUTATIONS of the words were searched before (negative); invertible address re-encodings inside the
   circuit are a different, wider family.
5. Anything else you find in the QROM/QROAM literature (Zhu-Sundaram-Low 2406.18030 is in bundle/papers).
Constraints (non-negotiable): the XOR-oracle contract |a>|z> -> |a>|z XOR W_k(a)> for ARBITRARY payload z and every valid address,
with selection unchanged, clean workspace and no phase error, for every measurement outcome. Check with
bundle/xor_contract/xor_contract.py (2 seeds x 8 trials), then the official verifier at 3 salts. At most 128 qubits per angle.
Inputs:
- bundle/df_compiler/: the current compliant compiler, the exact public decompositions, the best family's provenance and
  per-loader costs.
- the words: submission.npz in candidate_late/, or recover them from the circuits via scoreinfra.circuits.
- Start with loader k=4 (current cost about 280) and report the per-loader AND count of each architecture first.
Bar: < 303,797,040 (the current lead-verified best) with xor_contract PASS.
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
