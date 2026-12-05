# Credits (no circuit in this package is ours)
All three tasks use the public Apache-2.0 release by Syed Asad Ali (syed3000), notebook "VQCC Own-Circuit Portfolio Notebook" (latest output), verified locally with the unmodified official verifiers:
- invsqrt (62 qubits, cost 96,957.87): lineage mrmeows (team selenium) -> Akmal Xodarev (busyaprime) -> yoyobar, with Syed Asad Ali's rewrites.
- dqi (892 qubits, 395,332 mean Toffolis, cost 3.7471e11, 0 failures at default salt): Syed Asad Ali's decoder on Agniv Banerjee (SomeJoint)'s kit, Ali Haydar Ozdag's flag-carry idea, jday96314's continued-fraction decoder as ancestor.
- dfthcsos (427 qubits, 14,966 Toffolis, lambda_eff 46.8926, cost 299,666,607): Lera (marculera) compact-group DF-THC, Ahmed Berat Ozer's progressive rounding, Syed Asad Ali's (8,143,44) table and loader compiler, Heliosli's weight-refit idea.
Local geometric mean 25.01 (invsqrt 21.42x, dqi 65.22x, chemistry 11.20x).
Only code of ours: assemble.py (hash pinning + metric preflight).
Prize note: hosts require a generator that rebuilds the exact circuits; this package does not provide one.
