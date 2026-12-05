# NOTICE

Ours: the W and H2_I arrays of `dfthcsos__submission.npz` (our refit of public weights at fixed words and fixed
circuits), and `atlas.json` / `atlas.npz` (figure data computed by us). The other files and the other five npz arrays
are other authors' public circuits and data, unchanged: `invsqrt.kmb` (manwithacat), `dqi.kmb` (the team behind the
dataset iwanttorungemma9b/vqcc-team-experiments-condensed), the angle files k = 1, 2, 3 (maoxin123), the other 12 angle files and the
table and words (Lera, marculera). The arrays `chem_W_before` and `chem_H2I_before` in `atlas.npz` are the W and H2_I
of the public npz ff5e05ee: prvsiyan's refit, shipped here unchanged for the before/after
figure. All are used under the competition rules (section 6b: every submission is licensed under the competition's
open-source licence) and the licences their notebooks and datasets state; they keep their authors' own notices, and
their authors are named in README.md and provenance.json. LICENSE (Apache 2.0) covers this dataset's own text and
our parts.

## Licences as our read of 11 November 2026 found them

- manwithacat (James Barlow): Apache-2.0 (dataset metadata); Apache 2.0 (notebook page)
- the team behind the dataset vqcc-team-experiments-condensed (uploader: i want to run gemma 9b, iwanttorungemma9b): Apache-2.0 (dataset licence field); its description: own code, notes and circuits Apache-2.0, files derived from public notebooks keep their authors' terms
- SomeJoint (Agniv Banerjee), Syed Asad Ali, Ali Haydar Ozdag, Ertugrul Ozer (ozertuu), Kirill Tymchishin (kirilltym), yoyobar, Atakan Aldemir, James Day (jday96314): not stated per author in our read; the dataset's description says files derived from public notebooks keep their authors' terms
- maoxin123: Apache 2.0 (notebook page); this author's text: the code is Apache-2.0, each circuit keeps its authors' terms
- Lera (marculera): Apache-2.0 (her LICENSE and NOTICE, carried in NOTICE.md)
- prvsiyan: Apache-2.0 for the refit code and the npz (this author's credits table); Apache 2.0 (notebook page); the dataset's licence field reads "other"
- Heliosli: Apache 2.0 (notebook page); Apache-2.0 (dataset metadata)
- kawh1111: Apache 2.0 (notebook page, our read of 10 Nov); not stated for V9 in our read of 11 Nov
- Alex Chilton (alexchilton): Apache 2.0 (notebook page, our read of 10 Nov)
- Atakan Aldemir (atakanaldemir), Ertugrul Ozer (ozertuu): Apache 2.0 (notebook pages, our read of 10 Nov)
- Gengsr, Hosen42 (Md. Hamid Hosen), Syed Asad Ali (syed3000), mrmeows, yoyobar: Apache 2.0 (notebook pages)
- The hosts (Google Quantum AI, Kaggle): as published by the hosts (verifier LICENSE.txt in the competition data)

## NOTICE of marculera/dfthc-c44-build, carried unchanged

Twelve of the angle files and the table and words of the npz come from Lera's dataset. Her NOTICE as her dataset
version 3 carried it (our copy: 3,707 bytes, SHA-256 687f6943c630c1b9; licence file
cfc7749b96f63bd3 = Apache License 2.0) reads as below. Her dataset version 4, where loaders 4, 5 and 6 come
from, also holds a LICENSE and a NOTICE (3,707 bytes by its file list); we did not download them.

```
DF-THC 11.2x: (8, 143, 44) table and loaders
Copyright 2026 marculera (Kaggle)

Licensed under the Apache License, Version 2.0 (see LICENSE). The weights and words in submission.npz were trained and
rounded by us from the competition's FeMoCo Hamiltonian, with no public weights or tables. The arrays H1_I and
Hsym_lower are the hosts' fixed shifts, as published in the starter kit
(sohier/verifiable-circuit-compilation-starter-kit). No file here is copied from another dataset.

The build rests on public work, credited below as ideas; no code or data of the people named ships here. Each source
keeps its own terms (some Apache-2.0, some "other"). The public code our pipeline adapts is Apache-2.0:
ahmedberatozer's group-compression notebook code, and the kernel-relation search in qwertykeypadapple's src/
(Apache-2.0 per its NOTICE.md).

The table
- Seed: the clustered (8, 143, 45) seed of marculera/dfthc-compact-pipeline, built from the Hamiltonian; its NOTICE
  lists the public work it adapts. Everything after the seed is new here.
- Exact gauge refinement of the offsets W: adapted from chemistry_refine.py of ahmedberatozer's group-compression
  notebook (Apache-2.0), which credits kozykappa's column rotations and anazemcev's effective-norm method.
- One-body rows refreshed from the decoded two-body part: the role of mrmeows' refresh_one_body8.py (own code).
- Staged progressive rounding: ahmedberatozer (vqcc-v8-components); L-BFGS stages: michaelrustad.
- Sign mixing D(w) as the quantity that sets the one-norm: ahmedberatozer (group compression).
- Rounding: syed3000's public notes on his own (8, 143, 44) table (vqcc-own-circuit-portfolio); our implementation is
  independent.
- Joint (w, W) refit at fixed words: phucthaiv02 (qcc-verified-portfolio-df-thc-retraining-study); refit up to the
  gates: heliosli, busyaprime; a constrained refit at fixed words developed independently the same week and the
  alternating gauge rotations of his refit tool: James Barlow (manwithacat, Hedge Wizardry HW-03); zero-weight active
  sets: maoxin123.

The words
- Coded low bits, one affine pattern per block of 16 addresses, on bit 0 of every word and in some circuits on bit 1
  too: somejoint (qcc-our-chemistry-b143-c60-xor2, Apache-2.0).
- Codes on XOR directions of the five words of a batch, at bits 1 and 2: ours.

The loaders
- Signed Givens gauge (a word's top bit equals the bit below): kozykappa, Kozykorpesh and Sumit Chongder.
- Exact lookup emitter design: mrmeows (qcc-1375-open-circuits). ANF loading of the batch deltas: the banked QROM of
  kozykappa, Kozykorpesh and Sumit Chongder (via ahmedberatozer's banked_lab.py). Borrowed top bit: heliosli. Padding
  rows as don't-cares: James Barlow (manwithacat, HW-18/19). Five words per circuit: heliosli, lightningv08.
- pi-gauge helper encoding (a word's top bit holds a low address monomial): Atakan Aldemir.
- Five-block low-monomial plans: syed3000, read from his published circuits; his notes describe exact matroid-parity
  pair selection. The parity count here uses Lovasz's rank formula (L. Lovasz, Matroid matching and some applications,
  J. Combin. Theory Ser. B 28, 1980).
- From gengsr's published loaders (vqcc-25-2268-portfolio, Apache-2.0), read from the circuits: the
  four exact word forms (theta, theta + pi, -theta, pi - theta), the low-block partition used here, the product
  pattern that lets a loader with five dirty words fit in 128 qubits, and the class count that showed our plans had
  room. Our layout program, cache scheduling and planner are our own code.
- Kernel-relation search in an earlier loader family: qwertykeypadapple.

The hosts: the official verifier, kickmix and the starter kit.
```
