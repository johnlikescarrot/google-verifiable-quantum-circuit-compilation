## Mission inv-cl (task invsqrt): find a structurally better invsqrt circuit (fewer qubits and/or Toffolis)
Start from /home/user/work/bundle/public_best/invsqrt.kmb (cost 97,746.90 = 62 qubits × 1576.56 Toffoli-eq; 41 rotations).
Download and study the public builder lineage: Kaggle notebook yoyobar/lb-22-99-invsqrt-101-62-qubits (and others you find with
`kaggle kernels list --competition google-verifiable-quantum-circuit-compilation -s invsqrt`), the reference paper
arXiv:2308.12352 (phasing by beta/sqrt(x)), and the task PDF. Leaders are far ahead (overall 27–29), so a much better invsqrt
design likely exists. Exchange rates: 1 qubit = 1.6 % of cost = 25.4 Toffoli-eq; 1 rotation ≈ 7.2 Toffoli-eq.
Directions: qubit reduction (62 → 60 or below: in-place arithmetic, measurement-based uncomputation, register reuse, fewer
Newton/polynomial intermediate bits); cheaper arithmetic (lower-precision first stage + correction, table-lookup/QROM hybrids
using the x structure x = |nu − nu'|², exploit that tol(x) = 2^-24/sqrt(x) is RELATIVE, so precision needs vary with x's
magnitude — e.g. floating-point-style normalisation); fewer rotations. Another agent (inv-cx) works on angle/margin refits of the
existing circuit — you focus on construction changes. Build with kickmix, test exhaustively over all x (1 shot per x, several
salts), then official-verify. Deliver per the briefing.
