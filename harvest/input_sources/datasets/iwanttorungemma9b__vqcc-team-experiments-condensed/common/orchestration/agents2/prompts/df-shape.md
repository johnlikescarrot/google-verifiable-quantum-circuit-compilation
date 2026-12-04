## Mission df-shape (task dfthcsos): re-optimize the global shape under COMPLIANT loader costs
With compliant loaders the cost landscape changes. Re-evaluate, with exact verifier cost functions (scoreinfra/costs_prepare.py
SpinFreeData_V1 for state-prep T and qubits; Givens 2(N-1)(2 brot-1); compliant loader costs from a cost model calibrated on real
compliant builds), the choice of batch width J, brot, the shape (R, B, C) of W, and whether fewer rows (76 + R*B) can still pass the
20 mHa gates after refitting. Your earlier J4/J6 builds lost against NON-compliant loaders; redo the comparison against compliant
ones. Produce a ranked table of shapes by predicted score, then build and verify the best one (xor_contract + official). The lead
can run heavy refits (L-BFGS / Adam on GPU) on Modal if you specify the job.
