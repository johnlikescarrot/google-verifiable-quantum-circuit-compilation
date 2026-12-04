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
