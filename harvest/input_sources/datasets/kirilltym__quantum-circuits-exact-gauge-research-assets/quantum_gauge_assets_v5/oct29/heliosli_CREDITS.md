# Sources and credits

- **invsqrt** — Akmal Xodarev's (busyaprime) file from https://www.kaggle.com/datasets/busyaprime/33-qcc-v8-members
  (version 4, Apache-2.0; notebook https://www.kaggle.com/code/busyaprime/lb-22-33981-22x-cheaper-than-google-s-circuits),
  byte for byte: mrmeows' (team selenium) 63-qubit build (https://www.kaggle.com/datasets/mrmeows/qcc-1375-open-circuits,
  Apache-2.0) with busyaprime's re-synthesised main lookup. Lineage as they name it: Akmal Xodarev (busyaprime), Phuc
  Thai (DePie), Dmitrii Gluzdov, marsyas.
- **dqi** — generated from SomeJoint's (Agniv Banerjee's team) Apache-2.0 source for the 897-qubit decoder with
  GPT-6 Astra Pro's 658-Toffoli jet (https://www.kaggle.com/code/somejoint/quantum-circuits-22-34-local-gm-897-qubit-dqi),
  **modified by heliosli**. Lineage as its authors name it: GPT-6 Astra Pro and SomeJoint's research team; Ahmed Berat
  Özer; Alex Chilton's 883-qubit Schur decoder, based on jday96314's QuantumAI decoder
  (https://github.com/jday96314/QuantumAI); mrmeows, Ahmed Berat Özer and manwithacat (mask projection); Dmitrii
  Gluzdov, Agniv Banerjee (SomeJoint), ViberTeam, Phuc Thai (DePie).
- **dfthcsos** — SomeJoint's (Agniv Banerjee's team) R = 8, B = 143, C = 60 factorization and angle circuits from
  https://www.kaggle.com/datasets/somejoint/qcc-our-chemistry-b143-c60-xor2 (Apache-2.0; notebook
  https://www.kaggle.com/code/somejoint/quantum-circuits-22-67-local-gm-full-xor-chem): the factors and angle words of the
  factorization file. Lineage as that notebook names it: Michael Rustad, Ahmed Berat Özer,
  Akmal Xodarev (busyaprime), Vladislav Lavrentev (lightningv08), mrmeows. All fifteen angle circuits are ours,
  on SomeJoint's design.
  The table weights (W, H2_I) are ours, starting from Kirill Tymchishin's (kirilltym) from the output of
  https://www.kaggle.com/code/kirilltym/quantum-circuits-exact-gauge-5-word-qrom (Apache-2.0), built on
  Ahmed Berat Özer's coefficients from https://www.kaggle.com/code/ahmedberatozer/quantum-ai-df-thc-group-compression,
  and using avazaku's Apache-2.0 code from https://www.kaggle.com/code/avazaku/gauge-prox-sign-copy-qrom.
- **Organizers** — task definitions, verifiers and kickmix (Google Quantum AI / Qualtran, competition data).
