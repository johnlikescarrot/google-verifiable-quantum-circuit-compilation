# Sources and credits

Portfolio `v98_25_23789` — assembled and fully verified locally by ibillxia (team biubiu666).
Official public score **25.23789** (submission ref 58192870, 2026-11-10): the geometric mean of the
three task improvements over the starter baselines listed in `QCC_RELEASE_MANIFEST.json`.
All 18 files are byte for byte the submitted `submission.zip` contents; the manifest pins each
file's sha256 and size (for `dqi.kmb`, sha256 and size are those of the uncompressed circuit;
it is stored xz-compressed as `dqi.kmb.xz`).

- **invsqrt** — the 62-qubit file 26ebf39d, byte for byte, as shipped in maoxin123's notebook
  https://www.kaggle.com/code/maoxin123/lb-25-227-combined-invsqrt-refit-chem (version 3):
  gengsr's 46-CSWAP input shifter on maoxin123's file c6519219 (made with ChatGPT's help, as
  credited there), on the file 13b5bf7a shipped in ozertuu's notebook and the public invsqrt
  lineage credited there: Atakan Aldemir (atakanaldemir), Kirill Tymchishin (kirilltym),
  Hosen42, syed3000 (Syed Asad Ali), mrmeows (team selenium), busyaprime (Akmal Xodarev),
  yoyobar. Measured locally with the official verifier, full run: **94,537.58956** (PASS).

- **dqi** — the 892-qubit file 368d2d1c, byte for byte, from heliosli's public dataset
  https://www.kaggle.com/datasets/heliosli/qcc-circuits-live (portfolio `v104mx_mx6_ay3`):
  heliosli's update of the file e9f54be3 shipped in atakanaldemir's (Atakan Aldemir) notebook
  https://www.kaggle.com/code/atakanaldemir/qcc-terminal-readout-and-phase-folds (version 1):
  their seven phase folds and same-slot outcome schedule on the 48 controlled-swap readout
  replacements published in ozertuu's notebook
  https://www.kaggle.com/code/ozertuu/25-22676-i-m-better (version 70; the identity documented
  in kirilltym's notebook
  https://www.kaggle.com/code/kirilltym/quantum-circuits-conditional-uncompute-audit,
  version 5), whose file 4e9b50b1 is loaded there from isabe11am00re's public dataset
  https://www.kaggle.com/datasets/isabe11am00re/qcc-v84337cb049akt21-circuits; that file is a
  further update of the decoder 337cb049 shipped in kirilltym's (Kirill Tymchishin) notebook
  https://www.kaggle.com/code/kirilltym/quantum-circuits-pi-gauge-weight-refinement
  (version 21), which is their composition on the decoder 77bace9d shipped in ozertuu's
  notebook (version 5), from Ahmed Berat Özer's (ahmedberatozer) dataset
  https://www.kaggle.com/datasets/ahmedberatozer/vqcc-v23-portfolio, credited there to Atakan
  Aldemir and daifanhao (MAIDANG), on syed3000's (Syed Asad Ali) decoder line, which builds on
  SomeJoint's 892-qubit work and Ali Haydar Özdağ's (ahoirg) idea, and cites Khattar & Gidney
  (2024). Local pooled measurement (patched verifier, 3 salt series × 25 batches × 4096
  shots): T̄ 395,303.70, K = 1/307,200, k = 0 cost **374,685,870,601**. The official draw for
  these exact bytes is k = 0, confirmed by heliosli's own v104 board score 25.22688 and by
  this portfolio's board score.

- **dfthcsos** — marculera's (Lera) (8, 143, 44) DF-THC build, byte for byte: table weights,
  angle words and all 15 angle circuits, from her public dataset
  https://www.kaggle.com/datasets/marculera/dfthc-c44-build and her kernel
  "DF-THC 11.2x: Codes on the XOR of Five Words"
  (https://www.kaggle.com/code/marculera/df-thc-11-2x-codes-on-the-xor-of-five-words):
  codes on XOR directions of the five words of a batch at bits 1–2, layered on per-word bit-0
  codes — 44 copies per group saving 79 Toffolis. Measured locally with the official verifier,
  full run: cost **299,102,624.43** (PASS), λ_eff 46.9235, T 14,928, Q 427; error_2 margin
  +5.65e-6, E_gap margin +1.07e-4 Ha — far wider than the ~2e-10 margins of the (9, 143, 4x)
  loader family. Her NOTICE, as shipped in her dataset:

  > DF-THC (8, 143, 44) own table and loaders
  > Copyright 2026 marculera (Kaggle)
  >
  > Licensed under the Apache License, Version 2.0 (see LICENSE). The weights and words in
  > submission.npz were trained and rounded by our own pipeline (not published) and derive
  > from the competition's FeMoCo Hamiltonian; no public weights or tables go in. The arrays
  > H1_I and Hsym_lower are the hosts' fixed shifts, as published in the starter kit
  > (sohier/verifiable-circuit-compilation-starter-kit). No file here is copied from another
  > dataset.
  >
  > This dataset holds results only (the table and the circuits); the pipeline that made them
  > is not published here. The build rests on public work. Ideas are credited here; no code or
  > data of the people named is shipped. Credit is not a license statement: the sources named
  > keep their own terms (some are Apache-2.0, some "other"). Where our unpublished pipeline
  > adapts public code, that code is Apache-2.0: ahmedberatozer's group-compression notebook
  > code, and the kernel-relation search in qwertykeypadapple's src/ (Apache-2.0 per its
  > NOTICE.md).
  >
  > The table
  > - Seed: the clustered (8, 143, 45) seed of marculera/dfthc-compact-pipeline, built from
  >   the Hamiltonian (the same start as that pipeline's (8, 143, 45) table), whose NOTICE
  >   lists the public work it adapts. The training from that seed to this table, the rounding
  >   and the coding of the words are our own and not published.
  > - Exact gauge refinement of the offsets W: adapted from chemistry_refine.py of
  >   ahmedberatozer's group-compression notebook (Apache-2.0), which credits kozykappa's
  >   column rotations and anazemcev's effective-norm method.
  > - One-body rows refreshed from the decoded two-body part: the role of mrmeows'
  >   refresh_one_body8.py (own code).
  > - Staged progressive rounding: ahmedberatozer (vqcc-v8-components); L-BFGS stages:
  >   michaelrustad.
  > - Sign mixing D(w) as the quantity that sets the one-norm: ahmedberatozer (group
  >   compression).
  > - Rounding: syed3000's public notes on his own (8, 143, 44) table
  >   (vqcc-own-circuit-portfolio); our implementation is independent.
  > - Joint (w, W) refit at fixed words: phucthaiv02
  >   (qcc-verified-portfolio-df-thc-retraining-study); refit up to the gates: heliosli,
  >   busyaprime; a constrained refit at fixed words developed independently the same week and
  >   the alternating gauge rotations of his refit tool: James Barlow (manwithacat, Hedge
  >   Wizardry HW-03); zero-weight active sets: maoxin123.
  >
  > The words
  > - Coded low bits, one affine pattern per block of 16 addresses, on bit 0 of every word
  >   and in some circuits on bit 1 too: somejoint (qcc-our-chemistry-b143-c60-xor2,
  >   Apache-2.0).
  > - Codes on XOR directions of the five words of a batch, at bits 1 and 2: ours.
  >
  > The loaders
  > - Signed Givens gauge (a word's top bit equals the bit below): kozykappa, Kozykorpesh
  >   and Sumit Chongder.
  > - Exact lookup emitter design: mrmeows (qcc-1375-open-circuits). ANF loading of the batch
  >   deltas: the banked QROM of kozykappa, Kozykorpesh and Sumit Chongder (via
  >   ahmedberatozer's banked_lab.py). Borrowed top bit: heliosli. Padding rows as
  >   don't-cares: James Barlow (manwithacat, HW-18/19). Five words per circuit: heliosli,
  >   lightningv08.
  > - pi-gauge helper encoding (a word's top bit holds a low address monomial): Atakan
  >   Aldemir.
  > - Five-block low-monomial plans: syed3000, read from his published circuits; his notes
  >   describe exact matroid-parity pair selection. The parity count here uses Lovasz's rank
  >   formula (L. Lovasz, Matroid matching and some applications, J. Combin. Theory Ser. B
  >   28, 1980).
  > - From gengsr's published loaders (vqcc-25-2268-portfolio, Apache-2.0), read from the
  >   circuits: the four exact word forms (theta, theta + pi, -theta, pi - theta), the
  >   low-block partition used here, the product pattern that lets a loader with five dirty
  >   words fit in 128 qubits, and the class count that showed our plans had room. Our layout
  >   program, cache scheduling and planner are our own code.
  > - Kernel-relation search in an earlier loader family: qwertykeypadapple.
  >
  > The hosts: the official verifier, kickmix and the starter kit.

- **Organizers** — task definitions, verifiers and kickmix (Google Quantum AI / Qualtran,
  competition data).
