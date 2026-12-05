# Sources and credits

- **dfthcsos** — factorization and angle words: Ahmed Berat Özer's 8-bit (R, B, C) = (4, 255, 128) release
  (https://www.kaggle.com/datasets/ahmedberatozer/vqcc-v8-components; mrmeows' 8-bit factorization lineage and one-body
  tool, kozykappa's joint refine code; earlier lineage Dmitrii Gluzdov, anazemcev / Artem1410, Michael Rustad), words
  unchanged. Five-word (J = 5) loader schedule: first published by Vladislav Lavrentev / lightningv08
  (https://www.kaggle.com/code/lightningv08/bezout-schur-5-word-qrom); we reached the same 15-circuit build independently
  and reproduce its cost to the Toffoli. Exact lookup compiler and its GF(2) plan format: mrmeows
  (https://www.kaggle.com/datasets/mrmeows/qcc-1375-open-circuits, Apache-2.0) with marculera's four-address loaders. Ours:
  the deeper plan search that finds 220–221-product decompositions per circuit.
- **dqi** — the continued-fraction Schur decoder is jday96314's (https://github.com/jday96314/QuantumAI, round 6,
  `initial_experiments/6/agent14`); the repository states no licence and its author has said it was made public by
  accident, so its code is not reused here — only the compiled circuit as published in Kaggle notebook outputs, with credit.
  883-qubit build by alex chilton (https://www.kaggle.com/code/alexchilton/toffolis-go-18-3-schur-dqi-at-883-qubits);
  Bézout conversion and mask projection spliced in by Ahmed Berat Özer from mrmeows' round17 (Apache-2.0; lineage Dmitrii
  Gluzdov, SomeJoint / Agniv Banerjee, ViberTeam, manwithacat, Phuc Thai). File taken unchanged from Özer's notebook
  https://www.kaggle.com/code/ahmedberatozer/quantum-ai-df-thc-group-compression (v8 output).
- **invsqrt** — mrmeows' 63-qubit structural build (https://www.kaggle.com/datasets/mrmeows/qcc-1375-open-circuits,
  Apache-2.0), in the line of busyaprime, Phuc Thai (DePie), Dmitrii Gluzdov, marsyas, Sumit Chongder, Rudra Bhaskar,
  anazemcev / Artem1410, kozykappa, Mizero and lightningv08. File unchanged.
- **Organizers** — task definitions, verifiers and kickmix (Google Quantum AI / Qualtran, competition data).
