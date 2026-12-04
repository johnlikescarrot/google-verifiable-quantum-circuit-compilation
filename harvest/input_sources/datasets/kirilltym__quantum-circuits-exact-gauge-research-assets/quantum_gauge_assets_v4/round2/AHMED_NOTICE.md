# Quantum AI — v10: general-XOR chemistry and exact gauge

This version fixes v9's restricted-target J5 assumption, updates the public
components, and adds our float64 augmented-coefficient gauge result.
**Full local score: 22.68441271**, versus our public v9's 21.87960. This is a
local verification result; Kaggle's grader evaluates its own samples.

The unchanged Kirill control is 22.6365445. Most of the subsequent gain comes
from **SomeJoint's xor2 update**; our gauge adds about 0.01187 over that control.
This release has **not** reached 23–24. Credits and reproduction details follow.

The notebook rebuilds all 15 chemistry circuits, proves their XOR and phase
contract for arbitrary target words, runs all three unchanged official
verifiers at full default shot counts, and then writes `submission.zip`.


## Sources and attribution

# Component provenance

- Inverse square root: busyaprime/Akmal Xodarev's 172-AND lookup on mrmeows'
  63-qubit circuit. Published at https://www.kaggle.com/datasets/busyaprime/33-qcc-v8-members
  (version 4); source lineage: mrmeows, busyaprime, Phuc Thai/DePie, Dmitrii
  Gluzdov and marsyas. Circuit unchanged, SHA-256 is pinned in the manifest.
- DQI: heliosli's 889-qubit compiled circuit, taken unchanged from the public
  qcc-circuits-live release. https://www.kaggle.com/code/heliosli/the-dataset-is-now-public-now-enjoy
  It modifies SomeJoint/Agniv Banerjee's 897-qubit decoder and 658-Toffoli jet.
  Its stated lineage includes GPT-6 Astra Pro and SomeJoint's team, Ahmed Berat
  Ozer, Alex Chilton, jday96314, mrmeows, manwithacat, Dmitrii Gluzdov,
  ViberTeam and Phuc Thai. jday96314's original QuantumAI repository states no
  license; no code from that repository is redistributed in this release.
  Only the compiled circuit already published in the Kaggle output is included.
  The source for heliosli's exact binary modifications has not been published;
  this notebook verifies the pinned binary and does not claim to rebuild it.
- Chemistry model, 15 circuits, frozen plans and full-XOR emitter: SomeJoint's
  public R8/B143/C60 xor2 release, Apache-2.0:
  https://www.kaggle.com/datasets/somejoint/qcc-our-chemistry-b143-c60-xor2
  https://www.kaggle.com/code/somejoint/quantum-circuits-22-67-local-gm-full-xor-chem
  Its stated lineage includes Michael Rustad, Ahmed Berat Ozer, busyaprime,
  lightningv08/Vladislav Lavrentev and mrmeows. Their source is preserved and
  pinned; their circuit improvements are credited to them.
- Exact augmented-coefficient gauge: Kirill Tymchishin and mrmeows' augmented
  Gram formulation. https://www.kaggle.com/code/kirilltym/quantum-circuits-exact-gauge-5-word-qrom
  Our change is a float64 CUDA Cayley search on the xor2 factorization, the
  selected orthogonal rotation, CPU reproduction, and release integration.
- Exact symbolic all-target/all-HMR proof engine: mrmeows' public cost-first
  shape-screen source in https://www.kaggle.com/datasets/mrmeows/qcc-1375-open-circuits
  Apache-2.0; copied unchanged with its source package license.
- Task definitions, cost model, simulator and official verifiers: Google
  Quantum AI / Qualtran, from the attached competition data. They are not
  bundled with this dataset and are not modified.

Our v10 scripts are Apache-2.0. Every upstream component retains its own terms.
