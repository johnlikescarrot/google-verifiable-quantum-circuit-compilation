# Sources and credits (CAND_28.10)

invsqrt and chemistry are public Apache-2.0 work, used unchanged; dqi is public Apache-2.0 work with one exact gadget substitution. Syed Asad Ali is named first as the original builder of the
invsqrt generator line and the DQI decoder line, as his NOTICE requires (copy in SYED_ASAD_ALI_NOTICE).

- invsqrt.kmb (sha256 f2cdab0b...): Syed Asad Ali's 46-qubit inverse-square-root generator line (Apache-2.0); 64-row table
  by Ali Haydar Ozdag (ahoirg); 44-qubit rescheduling by maoxin123 (notebook qcc-v27-a-44-qubit-invsqrt-on-the-28-09-frontier);
  angle refit by Ertugrul Ozer (ozertuu); measured-CZ / dead-write ideas by Asterios Panoras and James Barlow (manwithacat).
- dqi.kmb (sha256 66b4f18b...): Syed Asad Ali's v13 decoder (46446af1, Apache-2.0) with all 41 unguarded GF(2^24)
  nested-norm closing gadgets replaced by a norm-preserving tower closing (N^-1 = conj(N) * C^-1, C = N_6(N); patch written by a
  second agent working for our team, stress-tested by us on every input class), transplanted on the same wires. The continued-fraction decoder idea traces
  to James Day (jday96314, QuantumAI-archive, Apache-2.0); earlier lineage as in Syed's NOTICE (Ertugrul Ozer cutoff, Areeb Ali retention).
- dfthcsos/ (npz sha256 f6e12f02...): Lera's (marculera) (8,143,44) table and coded-word loaders (dfthc-c44-build, Apache-2.0)
  with boristown's weight refit; lineage as credited there (Syed Asad Ali, Ahmed Berat Ozer, Atakan Aldemir, ozertuu, prvsiyan,
  busyaprime, Heliosli, James Barlow / manwithacat, maoxin123).

Our own verification (unchanged official verifiers, WSL, 2026-11-16): invsqrt PASS 75,006.37653863191 (44 q, worst 0.99956);
dqi 66b4f18b PASS 890 q, 367,877.55 T, default salt 0 value / 0 phase errors (score 347,128,304,010.81), census 409,600 shots
seed 20261114 0/0; chemistry byte-identical to CAND_28.095 (PASS 294,762,732.97757906). Formula overall 28.10154; leaderboard
28.10154 (2026-11-16).
Tasks, kickmix and verifiers: Google Quantum AI / Qualtran.
